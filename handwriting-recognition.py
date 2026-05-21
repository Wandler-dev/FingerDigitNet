import cv2
import mediapipe as mp
import numpy as np
from collections import deque
import math
import torch
import torchvision.transforms as transforms
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QLabel,
                             QPushButton, QHBoxLayout, QFrame, QSlider, QColorDialog,
                             QMessageBox, QSplitter, QGroupBox)
from PyQt5.QtGui import QImage, QPixmap, QPainter, QColor, QPen, QFont
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QObject
import sys


# 定义LeNet模型类
class LeNet(torch.nn.Module):
    def __init__(self):
        super(LeNet, self).__init__()
        self.block_1 = torch.nn.Sequential(
            torch.nn.Conv2d(1, 6, kernel_size=5, padding=2),
            torch.nn.ReLU(),
            torch.nn.MaxPool2d(kernel_size=2),
            torch.nn.Conv2d(6, 16, kernel_size=5),
            torch.nn.ReLU(),
            torch.nn.MaxPool2d(kernel_size=2),
        )
        self.block_2 = torch.nn.Sequential(
            torch.nn.Linear(16 * 5 * 5, 120),
            torch.nn.Dropout(0.2),
            torch.nn.ReLU(),
            torch.nn.Linear(120, 84),
            torch.nn.Dropout(0.2),
            torch.nn.ReLU(),
            torch.nn.Linear(84, 10),
        )

    def forward(self, x):
        x = self.block_1(x)
        x = x.view(-1, 16 * 5 * 5)
        x = self.block_2(x)
        return x


# 尝试加载模型（这里的pt文件是一个状态字典）
try:
    model = LeNet()
    model.load_state_dict(torch.load('lenet_mnist.pt', map_location=torch.device('cpu')))
    model.eval()
    print("Model loaded successfully")
except Exception as e:
    print(f"Model loading failed: {e}")
    model = None

# 图像预处理
transform = transforms.Compose([
    transforms.ToPILImage(),
    transforms.Resize((28, 28)),
    transforms.Grayscale(),
    transforms.ToTensor(),
    transforms.Normalize((0.406,), (0.225,))
])

# 手部检测初始化
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.5
)


class CanvasWidget(QLabel):
    """自定义画布小组件"""
    def __init__(self, hand_tracking, parent=None):
        super().__init__(parent)
        self.hand_tracking = hand_tracking
        self.setMinimumSize(640, 480)
        self.setAlignment(Qt.AlignCenter)  #设置组件内容的对齐方式为居中对齐
        self.drawing = False
        self.last_point = None

    def paintEvent(self, event):
        painter = QPainter(self)
        if self.hand_tracking.canvas is not None:
            h, w, ch = self.hand_tracking.canvas.shape
            bytes_per_line = ch * w
            q_img = QImage(self.hand_tracking.canvas.data, w, h, bytes_per_line, QImage.Format_BGR888)#QImage.Format_BGR888 ：图像格式，这里表示 BGR 通道顺序、每个通道 8位 （常见于 OpenCV处理的图像格式 ）。
            # 把绘画画布居中
            pixmap = QPixmap.fromImage(q_img)
            painter.drawPixmap((self.width() - pixmap.width()) // 2,
                               (self.height() - pixmap.height()) // 2,
                               pixmap)

    def mousePressEvent(self, event): #处理鼠标按下事件
        # 在手势绘画模式关闭时只允许用鼠标手写模式
        if event.button() == Qt.LeftButton and not self.hand_tracking.drawing_mode: # 判断是否按下了左键
            self.drawing = True
            self.last_point = event.pos() # 获取按下鼠标时鼠标的位置作为开始的绘画点

    def mouseMoveEvent(self, event): #处理鼠标移动事件
        # 在手势绘画模式关闭时只允许用鼠标手写模式
        if (event.buttons() & Qt.LeftButton) and self.drawing and not self.hand_tracking.drawing_mode: #判断鼠标的左键是否一直被按着（event.buttons() & Qt.LeftButton）、drawing 标志为 True，并且手势绘画模式未启用。如果条件满足，则处理鼠标移动绘图。
            if self.hand_tracking.canvas is not None: #确保画布存在
                current_point = event.pos() #获取鼠标当前位置
                # 将鼠标在窗口中的坐标转换为画布上的坐标
                canvas_x = current_point.x() - (self.width() - self.hand_tracking.canvas.shape[1]) // 2 #整除忽略小数点的小误差
                canvas_y = current_point.y() - (self.height() - self.hand_tracking.canvas.shape[0]) // 2

                # 保证计算后的坐标在画布内，避免越界
                if 0 <= canvas_x < self.hand_tracking.canvas.shape[1] and 0 <= canvas_y < \
                        self.hand_tracking.canvas.shape[0]:
                    color = (255, 255, 255) if self.hand_tracking.is_eraser else self.hand_tracking.current_color
                    thickness = self.hand_tracking.brush_size
                    cv2.line(self.hand_tracking.canvas,
                             (self.last_point.x() - (self.width() - self.hand_tracking.canvas.shape[1]) // 2,
                              self.last_point.y() - (self.height() - self.hand_tracking.canvas.shape[0]) // 2),
                             (canvas_x, canvas_y),
                             color, thickness) # line函数（画布，起点，终点）
                    self.last_point = current_point #更新起点坐标 （化直为曲）
                    self.update()

    def mouseReleaseEvent(self, event): #检查松开的键是否为左键
        if event.button() == Qt.LeftButton:
            self.drawing = False


class HandTrackingThread(QObject):#新定义一个手部跟踪线程
    """创建独立的手部跟踪线程来避免用户界面（UI）卡顿"""
    update_frame = pyqtSignal(np.ndarray, np.ndarray) # 定义信号update_frame，用于向主线程发送两个numpy数组（摄像头帧和画布图像）

    def __init__(self):
        super().__init__()
        self.running = False
        self.cap = None
        self.canvas = None
        self.drawing_mode = False  # 手写模式
        self.is_eraser = False
        self.brush_size = 5
        self.current_color = (0, 0, 0)  # BGR格式
        self.prev_point = None
        self.point_buffer = deque(maxlen=5) # 使用deque存储最近5个点，用于平滑轨迹。
        self.last_speed = 1.0

    def start_tracking(self):
        self.running = True
        self.cap = cv2.VideoCapture(0) #OpenCV的VideoCapture对象，用于读取摄像头（对应VideoCapture中的索引0）数据
        if not self.cap.isOpened():
            self.update_frame.emit(None, None) # 如果摄像头打开失败，使用emit函数发射信号通知UI
            return

        while self.running:
            ret, frame = self.cap.read() #ret是bool类型，表示是否成功读取到帧；frame代表读取一帧摄像头画面
            if not ret:
                break

            frame = cv2.flip(frame, 1) #这里是将摄像头帧数据进行翻转，这样你在摄像头前举起右手时看向摄像头也是举起右手；1代表水平翻转；0代表上下翻转；-1代表上下左右都翻转

            if self.canvas is None: # 检查画布是否已经初始化
                h, w = frame.shape[:2] # 读取这一帧摄像头画面的高度和宽度
                self.canvas = np.ones((h, w, 3), dtype=np.uint8) * 255 # 创建白色画布（255，255，255）； 这里np.ones((h,w,3),dtype=np.uint8)生成一个形状为(h, w, 3)的全1矩阵（三维数组）其中 dtype=np.uint8 指定数据类型为 8 位无符号整数（取值范围 0-255），这是 OpenCV 图像的默认格式

            if self.drawing_mode:
                self._process_hand_tracking(frame) # 如果处于绘画模式，处理手势追踪和绘图

            self.update_frame.emit(frame, self.canvas)

        #循环结束后判断摄像头是否被关闭，如果没有关闭就要释放摄像头资源（cap.release()）进行关闭
        if self.cap:
            self.cap.release()

    #设置停止追踪函数
    def stop_tracking(self):
        self.running = False

    #设置绘画模式
    def set_drawing_mode(self, mode):
        self.drawing_mode = mode

    #设置橡皮檫打开与否
    def set_eraser_mode(self, mode):
        self.is_eraser = mode

    #设置画笔的大小
    def set_brush_size(self, size):
        self.brush_size = size

    #设置画笔的颜色
    def set_brush_color(self, color):
        self.current_color = color

    #初始化画布（设置成白色画布）
    def clear_canvas(self):
        if self.canvas is not None:
            h, w = self.canvas.shape[:2]
            self.canvas = np.ones((h, w, 3), dtype=np.uint8) * 255

    #获取画布的数据内容
    def get_canvas(self):
        return self.canvas

    def _process_hand_tracking(self, frame):
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB) #将 BGR 格式转为 RGB 格式 （因为OpenCV 默认使用 BGR，但 MediaPipe 需要 RGB）
        results = hands.process(rgb_frame)

        if results.multi_hand_landmarks:#判断是否检测到至少一只手。  multi_hand_landmarks：每个元素代表一只手的21个关键点（MediaPipe标准手部模型）。
            hand_landmarks = results.multi_hand_landmarks[0] #获取第一只手关键点，包含21个关键点的归一化坐标（x, y, z ∈ [0, 1]）
            #将归一化坐标转换为图像的实际像素坐标
            h, w, _ = frame.shape
            landmarks = [(int(lm.x * w), int(lm.y * h)) for lm in hand_landmarks.landmark]

            index_tip = landmarks[8]# 食指指尖（关键点索引8）
            middle_tip = landmarks[12] # 中指指尖（关键点索引12）

            # 计算手指之间的距离
            finger_distance = math.sqrt((index_tip[0] - middle_tip[0]) ** 2 +
                                        (index_tip[1] - middle_tip[1]) ** 2)

            # 在帧上标记食指指尖位置（增强交互可视化）
            cv2.circle(frame, index_tip, 8, (255, 255, 255), -1)
            cv2.circle(frame, index_tip, 6, (0, 255, 0), -1)

            # 手指尖并拢代表开始绘画
            if finger_distance < 40:
                # 平滑处理
                self.point_buffer.append(index_tip)
                smoothed_point, self.last_speed = self._adaptive_smoothing(self.point_buffer, self.last_speed)

                #在画布（self.canvas）和当前帧上绘制线条。
                if smoothed_point and self.prev_point:
                    color = (255, 255, 255) if self.is_eraser else self.current_color
                    thickness = self.brush_size

                    cv2.line(self.canvas, self.prev_point, smoothed_point, color, thickness)
                    cv2.line(frame, self.prev_point, smoothed_point, color, thickness)

                #保存当前平滑后的坐标，供下一帧绘制使用
                self.prev_point = smoothed_point
            else:
                #当手指分开时，清空缓冲区（point_buffer）并重置prev_point，停止绘制
                self.prev_point = None
                self.point_buffer.clear()

    def _adaptive_smoothing(self, points, last_speed):
        #必须要有两个点才可以计算速度
        if not points or len(points) < 2:
            return None, last_speed

        #计算相邻两帧的欧几里得距离来表示当前的速度（其中 points[-1] 是当前帧的坐标 (x, y)；points[-2] 是上一帧的坐标 (x, y)）
        current_speed = np.sqrt((points[-1][0] - points[-2][0]) ** 2
                                +(points[-1][1] - points[-2][1]) ** 2)

        #确保最小的速度是0.1防止极端情况出现，加上 1e-5 是为了避免除数为 0
        speed_ratio = max(current_speed / (last_speed + 1e-5), 0.1)


        # 计算自适应权重
        weights = np.linspace(0.1, 1.0, len(points)) ** (1 / (speed_ratio + 1e-5)) #np.linspace(0.1, 1.0, len(points))：生成 [0.1, 0.2, ..., 1.0] 的线性权重（越新的点权重越高）
        weights /= weights.sum() # 归一化处理

        # 计算加权平均坐标并返回权重
        avg_x = int(np.dot([p[0] for p in points], weights))
        avg_y = int(np.dot([p[1] for p in points], weights))
        return (avg_x, avg_y), current_speed


class MainWindow(QWidget):
    """主窗口"""

    def __init__(self):
        super().__init__()
        # 在主线程开始前初始化手部跟踪
        self.init_hand_tracking()
        self.init_ui()
        # 检查模型的加载状态
        self.check_model_status()

    def init_ui(self):
        self.setWindowTitle("Handwritten Digit Recognition System")
        self.setGeometry(100, 100, 1200, 800)

        # 设置字体样式
        font = QFont("Arial", 12)
        self.setFont(font)

        # 创建主窗口布局
        main_layout = QVBoxLayout(self)

        # 创建可灵活拖拽分割的区域（摄像头 + 画布）
        splitter = QSplitter(Qt.Vertical)

        # 摄像头的显示区域
        video_group = QGroupBox("Camera View")
        video_layout = QVBoxLayout(video_group)

        self.video_label = QLabel("Camera Feed", self)
        self.video_label.setAlignment(Qt.AlignCenter)
        self.video_label.setMinimumSize(640, 480)
        video_layout.addWidget(self.video_label)

        splitter.addWidget(video_group)

        # 画布的显示区域
        canvas_group = QGroupBox("Drawing Canvas")
        canvas_layout = QVBoxLayout(canvas_group)

        self.canvas_label = CanvasWidget(self.hand_tracking, self)
        canvas_layout.addWidget(self.canvas_label)

        splitter.addWidget(canvas_group)

        # 设置分割后的两个画面的大小（这里是竖直分割即上面高度是 400 px而下面高度是 600 px）
        splitter.setSizes([400, 600])

        main_layout.addWidget(splitter, 1)

        # 概率密度分布的展示
        self.probability_label = QLabel("Probability Distribution: ", self)
        main_layout.addWidget(self.probability_label)

        # 创建控制面板的容器框架
        control_frame = QFrame(self)
        control_frame.setFrameShape(QFrame.StyledPanel)
        control_layout = QHBoxLayout(control_frame)

        self.mode_button = QPushButton("Switch to Remote Writing Mode", control_frame)
        self.mode_button.setCheckable(True)
        self.mode_button.clicked.connect(self.toggle_drawing_mode)
        self.mode_button.setStyleSheet("background-color: #4CAF50; color: white;")

        self.eraser_button = QPushButton("Eraser", control_frame)
        self.eraser_button.setCheckable(True)
        self.eraser_button.clicked.connect(self.toggle_eraser_mode)
        self.eraser_button.setStyleSheet("background-color: #FF5722; color: white;")

        self.clear_button = QPushButton("Clear", control_frame)
        self.clear_button.clicked.connect(self.clear_canvas)
        self.clear_button.setStyleSheet("background-color: #F44336; color: white;")

        self.recognize_button = QPushButton("Recognize Digit", control_frame)
        self.recognize_button.clicked.connect(self.recognize_digit)
        self.recognize_button.setStyleSheet("background-color: #2196F3; color: white;")

        self.color_button = QPushButton("Select Color", control_frame)
        self.color_button.clicked.connect(self.select_color)
        self.color_button.setStyleSheet("background-color: #9C27B0; color: white;")

        self.size_label = QLabel("Brush Size:", control_frame)
        self.size_slider = QSlider(Qt.Horizontal, control_frame)
        self.size_slider.setMinimum(1)
        self.size_slider.setMaximum(30)
        self.size_slider.setValue(5)
        self.size_slider.valueChanged.connect(self.update_brush_size)

        control_layout.addWidget(self.mode_button)
        control_layout.addWidget(self.eraser_button)
        control_layout.addWidget(self.clear_button)
        control_layout.addWidget(self.recognize_button)
        control_layout.addWidget(self.color_button)
        control_layout.addWidget(self.size_label)
        control_layout.addWidget(self.size_slider)

        main_layout.addWidget(control_frame)

    def init_hand_tracking(self):
        self.hand_tracking = HandTrackingThread()
        self.hand_tracking.update_frame.connect(self.update_display)

        # 开始手部跟踪
        from PyQt5.QtCore import QThread
        self.thread = QThread()
        self.hand_tracking.moveToThread(self.thread)
        self.thread.started.connect(self.hand_tracking.start_tracking)
        self.thread.start()

    def check_model_status(self):
        """检查模型加载状态并更新主线程（UI）"""
        global model

        if model is None:
            self.recognize_button.setEnabled(False)
            self.recognize_button.setToolTip("Model loading failed, recognition function unavailable")
            self.status_label = QLabel("Model loading failed. Please ensure lenet_mnist.pt exists", self)
            self.status_label.setStyleSheet("color: red;")
        else:
            self.status_label = QLabel("Model loaded successfully. Ready for digit recognition", self)
            self.status_label.setStyleSheet("color: green;")

        # 将一个状态标签 (status_label) 插入到布局中控制面板之前的位置（比如：模型成功加载和准备开始进行手写的状态显示）
        layout = self.layout()
        layout.insertWidget(layout.count() - 1, self.status_label)  # 插入到控制面板之前的位置


    #"""将手写数字的 ROI 预处理成类似 MNIST 数据集的格式（28x28 的灰度图像）"""
    def preprocess_digit(self, digit_roi):
        # 将输入的 digit_roi 图像缩放到 20x20 大小
        digit_roi = cv2.resize(digit_roi, (20, 20), interpolation=cv2.INTER_AREA)

        new_img = np.zeros((28, 28), dtype=np.uint8) # 创建一个 28x28 的纯黑色（全零）背景图像，数据类型为 uint8（8 位无符号整数，范围 0-255）
        #20x20 的数字被放置在 28x28 黑色背景的正中央，周围是 4 像素的黑色边框
        x_offset = (28 - 20) // 2
        y_offset = (28 - 20) // 2
        new_img[y_offset:y_offset + 20, x_offset:x_offset + 20] = digit_roi
        return new_img

    def preprocess_canvas(self, canvas):
        """对手写数字画布进行预处理"""
        # 将输入的 canvas（BGR 彩色图像）转换为灰度图像
        canvas_gray = cv2.cvtColor(canvas, cv2.COLOR_BGR2GRAY)

        # 对灰度图像进行二值化（黑白分割），并反转颜色（确保数字为白色，背景为黑色）
        _, canvas_binary = cv2.threshold(canvas_gray, 127, 255, cv2.THRESH_BINARY_INV) #127：阈值，大于此值的像素设为 255（白色），否则设为 0（黑色）；THRESH_BINARY_INV：反转二值化结果（原图中较亮的部分变为白色，较暗的部分变为黑色）

        # 使数字更清晰，接近 MNIST 数据集的对比度
        alpha = 1.5  # 对比度参数
        beta = 0  # 亮度参数
        canvas_binary = cv2.convertScaleAbs(canvas_binary, alpha=alpha, beta=beta)

        # 找到图像中所有非零（白色）像素的坐标 （即看看画布有没有有效数字）
        coords = cv2.findNonZero(canvas_binary)
        if coords is None or len(coords) == 0:
            return None

        # 定位数字的精确区域，用于裁剪
        x, y, w, h = cv2.boundingRect(coords)
        digit_roi = canvas_binary[y:y + h, x:x + w] #去除多余的黑色背景，只保留数字部分

        # 将裁剪后的数字区域填充为正方形
        digit_roi = self._pad_to_square(digit_roi)

        # 调用 preprocess_digit 方法，将正方形数字区域转换为 28x28 的 MNIST 格式。（缩放为 20x20，居中放置到 28x28 背景中）
        return self.preprocess_digit(digit_roi)

    #实时显示摄像头画面：将摄像头捕获的每一帧（frame）转换为Qt兼容的格式，并显示在video_label控件上。
    #动态更新手写画布：将用户手写的数字画布（canvas）处理后显示在canvas_label上，并实时识别数字。
    #同步显示识别结果：更新概率标签（probability_label）以展示模型对当前手写数字的预测结果。
    def update_display(self, frame, canvas):
        if frame is not None:
            h, w, ch = frame.shape
            bytes_per_line = ch * w
            q_img = QImage(frame.data, w, h, bytes_per_line, QImage.Format_BGR888)
            self.video_label.setPixmap(QPixmap.fromImage(q_img).scaled(
                self.video_label.width(), self.video_label.height(),
                Qt.KeepAspectRatio, Qt.SmoothTransformation))

        # 更新画布上面的内容（否则点击clear只是清除掉画布上面的数据并不会清除掉画布上面的内容）
        if canvas is not None:
            self.canvas_label.update()

            # 预处理并识别数字
            digit_roi = self.preprocess_canvas(canvas)
            if digit_roi is not None and model is not None:
                try:
                    # 用 transform 预处理方法进行转换并用 unsqueeze(0) 增加一个批次维度（从[C,H,W]变为[1,C,H,W]），因为模型需要批量输入
                    tensor = transform(digit_roi).unsqueeze(0)

                    # 预测
                    with torch.no_grad(): #禁用梯度计算
                        output = model(tensor) #将预处理后的输入数据（tensor）送入神经网络模型（model）进行前向计算（forward pass），并获取模型的预测输出（output）
                        probabilities = torch.softmax(output, dim=1).squeeze().tolist() #将 output 转化为概率分布

                    # 实时更新概率分布的显示
                    prob_text = "Probability Distribution: "
                    for i, prob in enumerate(probabilities):
                        prob_text += f"{i}: {prob:.2f}  "
                    self.probability_label.setText(prob_text)
                except Exception as e:
                    print(f"Error during recognition: {e}")
                    self.probability_label.setText("Error during recognition")

    def _pad_to_square(self, img):
        """把图像填充为正方形"""
        h, w = img.shape
        if h > w:
            diff = h - w
            left = diff // 2
            right = diff - left
            img = cv2.copyMakeBorder(img, 0, 0, left, right, cv2.BORDER_CONSTANT, value=0)
        elif w > h:
            diff = w - h
            top = diff // 2
            bottom = diff - top
            img = cv2.copyMakeBorder(img, top, bottom, 0, 0, cv2.BORDER_CONSTANT, value=0)
        return img

    def toggle_drawing_mode(self, checked):
        """在鼠标书写模式和手势书写模式之间切换"""
        self.hand_tracking.set_drawing_mode(checked) #布尔值是0时代表鼠标书写模式，布尔值是1时代表手势书写模式
        self.mode_button.setText("Switch to Mouse Writing Mode" if checked else "Switch to Remote Writing Mode")

        # 更新画布
        self.canvas_label.update()

    def toggle_eraser_mode(self, checked):
        """切换橡皮檫开关模式"""
        self.hand_tracking.set_eraser_mode(checked)
        self.eraser_button.setText("Eraser (On)" if checked else "Eraser (Off)")
        # 确保在关闭橡皮擦模式后，画笔功能能够正常恢复
        if not checked:
            self.hand_tracking.is_eraser = False

    def update_brush_size(self, size):
        """更新刷子大小"""
        self.hand_tracking.set_brush_size(size)

    def clear_canvas(self):
        """清除画布上面的内容"""
        self.hand_tracking.clear_canvas()
        self.probability_label.setText("Probability Distribution: ")

    def recognize_digit(self):
        """通过识别画布上面的数字并给出预测结果"""
        canvas = self.hand_tracking.get_canvas()
        if canvas is None or model is None:
            QMessageBox.warning(self, "Recognition Failed", "Canvas is empty or model not loaded")
            return

        digit_roi = self.preprocess_canvas(canvas)
        if digit_roi is None:
            QMessageBox.warning(self, "Recognition Failed", "No handwriting detected")
            return

        # 保存处理后的灰度数字图像
        cv2.imwrite("debug_centered.png", digit_roi)

        try:
            # 转化成模型需要的输入格式（同第438行代码）
            tensor = transform(digit_roi).unsqueeze(0)

            # 进行结果的预测
            with torch.no_grad():
                output = model(tensor)
                probabilities = torch.softmax(output, dim=1).squeeze().tolist()
                _, predicted = torch.max(output, 1)
                digit = predicted.item()

            # 建立结果消息框中的内容
            result_text = f"Recognition Result: {digit}\n\nProbability Distribution:\n"
            for i, prob in enumerate(probabilities):
                result_text += f"{i}: {prob * 100:.2f}%\n"

            # 弹出结果消息框
            QMessageBox.information(self, "Digit Recognition", result_text)

        except Exception as e:
            QMessageBox.critical(self, "Recognition Error", f"An error occurred during recognition:\n{str(e)}")
            print(f"Recognition error: {e}")

    def select_color(self):
        """选择画笔的颜色"""
        color = QColorDialog.getColor()
        if color.isValid():
            r, g, b, _ = color.getRgb()
            self.hand_tracking.set_brush_color((b, g, r))

    def closeEvent(self, event):
        """在关闭应用程序的时候清除所有内容"""
        self.hand_tracking.stop_tracking()
        self.thread.quit()
        self.thread.wait()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())