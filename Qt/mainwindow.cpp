#include "mainwindow.h"
#include "ui_mainwindow.h"
#include <QImage>
#include <QPixmap>
#include <QColorDialog>
#include <QMessageBox>
#include <iostream>
#include <numpy/arrayobject.h> // 添加 numpy 头文件

MainWindow::MainWindow(QWidget *parent): QWidget(parent)
{
    // 初始化 UI
    videoLabel = new QLabel("摄像头画面", this);
    videoLabel->setAlignment(Qt::AlignCenter);
    canvasLabel = new QLabel("书写区域", this);
    canvasLabel->setAlignment(Qt::AlignCenter);
    probabilityLabel = new QLabel("概率分布: ", this);

    modeButton = new QPushButton("切换模式", this);
    modeButton->setCheckable(true);
    connect(modeButton, &QPushButton::clicked, this, &MainWindow::toggleDrawingMode);

    eraserButton = new QPushButton("橡皮擦", this);
    eraserButton->setCheckable(true);
    connect(eraserButton, &QPushButton::clicked, this, &MainWindow::toggleEraserMode);

    clearButton = new QPushButton("清除", this);
    connect(clearButton, &QPushButton::clicked, this, &MainWindow::clearCanvas);

    recognizeButton = new QPushButton("识别数字", this);
    connect(recognizeButton, &QPushButton::clicked, this, &MainWindow::recognizeDigit);

    colorButton = new QPushButton("选择颜色", this);
    connect(colorButton, &QPushButton::clicked, this, &MainWindow::selectColor);

    sizeSlider = new QSlider(Qt::Horizontal, this);
    sizeSlider->setMinimum(1);
    sizeSlider->setMaximum(30);
    sizeSlider->setValue(5);
    connect(sizeSlider, &QSlider::valueChanged, this, &MainWindow::updateBrushSize);

    QHBoxLayout *controlLayout = new QHBoxLayout;
    controlLayout->addWidget(modeButton);
    controlLayout->addWidget(eraserButton);
    controlLayout->addWidget(clearButton);
    controlLayout->addWidget(recognizeButton);
    controlLayout->addWidget(colorButton);
    controlLayout->addWidget(sizeSlider);

    QVBoxLayout *mainLayout = new QVBoxLayout;
    mainLayout->addWidget(videoLabel);
    mainLayout->addWidget(canvasLabel);
    mainLayout->addWidget(probabilityLabel);
    mainLayout->addLayout(controlLayout);

    setLayout(mainLayout);

    // 初始化摄像头
    std::cout << "Opening camera..." << std::endl;
    cap.open(0);
    if (!cap.isOpened()) {
        std::cout << "Failed to open camera!" << std::endl;
        QMessageBox::critical(this, "错误", "无法打开摄像头");
    }

    // 加载模型
    std::cout << "Loading model..." << std::endl;
    try {
        model = torch::jit::load(":/models/lenet_mnist.pt");
        model.eval();
        std::cout << "Model loaded successfully!" << std::endl; // 添加成功日志
    } catch (const c10::Error& e) {
        std::cout << "Failed to load model: " << e.what() << std::endl;
        QMessageBox::critical(this, "错误", "模型加载失败");
    }

    // 初始化 Python
    std::cout << "Initializing Python..." << std::endl;
    Py_Initialize();
    mediaPipeModule = PyImport_ImportModule("mediapipe");
    if (!mediaPipeModule) {
        PyErr_Print();
        std::cout << "Failed to import MediaPipe module!" << std::endl;
        QMessageBox::critical(this, "错误", "无法导入 MediaPipe 模块");
    }

    // 创建 HandTracking 对象
    std::cout << "Creating HandTracking object..." << std::endl;
    PyObject *handTrackingClass = PyObject_GetAttrString(mediaPipeModule, "HandTrackingThread");
    if (!handTrackingClass) {
        PyErr_Print();
        std::cout << "Failed to find HandTrackingThread class!" << std::endl;
        QMessageBox::critical(this, "错误", "无法找到 HandTrackingThread 类");
    }
    handTrackingObject = PyObject_CallObject(handTrackingClass, nullptr);
    if (!handTrackingObject) {
        PyErr_Print();
        std::cout << "Failed to create HandTrackingThread object!" << std::endl;
        QMessageBox::critical(this, "错误", "无法创建 HandTrackingThread 对象");
    }

    // 启动定时器
    timer = new QTimer(this);
    connect(timer, &QTimer::timeout, this, &MainWindow::updateDisplay);
    timer->start(30); // 每 30 毫秒更新一次
}

MainWindow::~MainWindow()
{
    cap.release();
    Py_Finalize();
}

void MainWindow::toggleDrawingMode(bool checked)
{
    PyObject_CallMethod(handTrackingObject, "set_drawing_mode", "O", PyBool_FromLong(checked));
    modeButton->setText(checked ? "书写模式" : "浏览模式");
}

void MainWindow::toggleEraserMode(bool checked)
{
    PyObject_CallMethod(handTrackingObject, "set_eraser_mode", "O", PyBool_FromLong(checked));
    eraserButton->setText(checked ? "橡皮擦 (开)" : "橡皮擦 (关)");
}

void MainWindow::updateBrushSize(int size)
{
    PyObject_CallMethod(handTrackingObject, "set_brush_size", "i", size);
}

void MainWindow::clearCanvas()
{
    PyObject_CallMethod(handTrackingObject, "clear_canvas", nullptr);
    probabilityLabel->setText("概率分布: ");
}

void MainWindow::recognizeDigit()
{
    PyObject *canvasObj = PyObject_CallMethod(handTrackingObject, "get_canvas", nullptr);
    if (!canvasObj) {
        PyErr_Print();
        QMessageBox::warning(this, "警告", "画布为空，请先书写数字！");
        return;
    }

    // 将 Python 的 numpy 数组转换为 OpenCV 的 Mat
    PyArrayObject *npArray = reinterpret_cast<PyArrayObject*>(canvasObj);
    int rows = PyArray_DIMS(npArray)[0];
    int cols = PyArray_DIMS(npArray)[1];
    int channels = PyArray_DIMS(npArray)[2];
    cv::Mat canvas(rows, cols, CV_MAKETYPE(CV_8U, channels), PyArray_DATA(npArray));

    // 预处理画布
    cv::Mat canvasGray;
    cv::cvtColor(canvas, canvasGray, cv::COLOR_BGR2GRAY);
    cv::Mat canvasBinary;
    cv::threshold(canvasGray, canvasBinary, 127, 255, cv::THRESH_BINARY_INV);

    // 调整对比度和亮度以更接近 MNIST 数据集
    double alpha = 1.5; // 对比度调整因子
    int beta = 0; // 亮度调整因子
    cv::Mat adjustedCanvas;
    canvasBinary.convertTo(adjustedCanvas, -1, alpha, beta);

    // 裁剪并居中数字
    std::vector<cv::Point> coords;
    cv::findNonZero(adjustedCanvas, coords);
    if (coords.empty()) {
        QMessageBox::warning(this, "警告", "未检测到书写内容！");
        return;
    }

    cv::Rect boundingRect = cv::boundingRect(coords);
    cv::Mat digitRoi = adjustedCanvas(boundingRect);

    // 填充边界以匹配 MNIST 风格
    int h = digitRoi.rows;
    int w = digitRoi.cols;
    if (h > w) {
        int diff = h - w;
        int left = diff / 2;
        int right = diff - left;
        cv::copyMakeBorder(digitRoi, digitRoi, 0, 0, left, right, cv::BORDER_CONSTANT, cv::Scalar(0));
    } else if (w > h) {
        int diff = w - h;
        int top = diff / 2;
        int bottom = diff - top;
        cv::copyMakeBorder(digitRoi, digitRoi, top, bottom, 0, 0, cv::BORDER_CONSTANT, cv::Scalar(0));
    }

    // 缩放到 20x20
    cv::resize(digitRoi, digitRoi, cv::Size(20, 20), cv::INTER_AREA);

    // 创建 28x28 黑底图像，并将 digitRoi 居中粘贴
    cv::Mat newImg = cv::Mat::zeros(28, 28, CV_8UC1);
    int xOffset = (28 - 20) / 2;
    int yOffset = (28 - 20) / 2;
    digitRoi.copyTo(newImg(cv::Rect(xOffset, yOffset, 20, 20)));

    // 转换为模型输入格式
    torch::Tensor tensor = torch::from_blob(newImg.data, {1, 1, 28, 28}, torch::kUInt8).to(torch::kFloat32);
    tensor = (tensor / 255.0 - 0.406) / 0.225;

    // 预测
    torch::Tensor output = model.forward({tensor}).toTensor();
    torch::Tensor probabilities = torch::softmax(output, 1).squeeze();
    torch::Tensor predicted = torch::argmax(output, 1);
    int digit = predicted.item<int>();

    // 显示概率分布
    QString probabilityText = "概率分布: ";
    for (int i = 0; i < 10; ++i) {
        probabilityText += QString("%1: %2  ").arg(i).arg(probabilities[i].item<float>(), 0, 'f', 2);
    }
    probabilityLabel->setText(probabilityText);

    QMessageBox::information(this, "识别结果", QString("识别的数字是: %1").arg(digit));
}

void MainWindow::selectColor()
{
    QColor color = QColorDialog::getColor();
    if (color.isValid()) {
        int r = color.red();
        int g = color.green();
        int b = color.blue();
        PyObject_CallMethod(handTrackingObject, "set_brush_color", "(iii)", b, g, r);
    }
}

void MainWindow::updateDisplay()
{
    cv::Mat frame;
    cap >> frame;
    if (frame.empty()) {
        return;
    }

    cv::flip(frame, frame, 1);

    // 调用 MediaPipe 进行手部跟踪
    PyObject *frameObj = Py_BuildValue("(ii)", frame.cols, frame.rows);
    PyObject *result = PyObject_CallMethod(handTrackingObject, "_process_hand_tracking", "O", frameObj);
    if (!result) {
        PyErr_Print();
        return;
    }

    // 更新视频显示
    QImage qImg(frame.data, frame.cols, frame.rows, frame.step, QImage::Format_BGR888);
    videoLabel->setPixmap(QPixmap::fromImage(qImg).scaled(
        videoLabel->width(), videoLabel->height(),
        Qt::KeepAspectRatio, Qt::SmoothTransformation));

    // 获取画布
    PyObject *canvasObj = PyObject_CallMethod(handTrackingObject, "get_canvas", nullptr);
    if (!canvasObj) {
        PyErr_Print();
        return;
    }

    // 将 Python 的 numpy 数组转换为 OpenCV 的 Mat
    PyArrayObject *npArray = reinterpret_cast<PyArrayObject*>(canvasObj);
    int rows = PyArray_DIMS(npArray)[0];
    int cols = PyArray_DIMS(npArray)[1];
    int channels = PyArray_DIMS(npArray)[2];
    cv::Mat canvas(rows, cols, CV_MAKETYPE(CV_8U, channels), PyArray_DATA(npArray));

    // 更新画布显示
    QImage qCanvas(canvas.data, canvas.cols, canvas.rows, canvas.step, QImage::Format_BGR888);
    canvasLabel->setPixmap(QPixmap::fromImage(qCanvas).scaled(
        canvasLabel->width(), canvasLabel->height(),
        Qt::KeepAspectRatio, Qt::SmoothTransformation));

    // 预处理画布
    cv::Mat canvasGray;
    cv::cvtColor(canvas, canvasGray, cv::COLOR_BGR2GRAY);
    cv::Mat canvasBinary;
    cv::threshold(canvasGray, canvasBinary, 127, 255, cv::THRESH_BINARY_INV);

    // 调整对比度和亮度以更接近 MNIST 数据集
    double alpha = 1.5; // 对比度调整因子
    int beta = 0; // 亮度调整因子
    cv::Mat adjustedCanvas;
    canvasBinary.convertTo(adjustedCanvas, -1, alpha, beta);

    // 裁剪并居中数字
    std::vector<cv::Point> coords;
    cv::findNonZero(adjustedCanvas, coords);
    if (!coords.empty()) {
        cv::Rect boundingRect = cv::boundingRect(coords);
        cv::Mat digitRoi = adjustedCanvas(boundingRect);

        // 填充边界以匹配 MNIST 风格
        int h = digitRoi.rows;
        int w = digitRoi.cols;
        if (h > w) {
            int diff = h - w;
            int left = diff / 2;
            int right = diff - left;
            cv::copyMakeBorder(digitRoi, digitRoi, 0, 0, left, right, cv::BORDER_CONSTANT, cv::Scalar(0));
        } else if (w > h) {
            int diff = w - h;
            int top = diff / 2;
            int bottom = diff - top;
            cv::copyMakeBorder(digitRoi, digitRoi, top, bottom, 0, 0, cv::BORDER_CONSTANT, cv::Scalar(0));
        }

        // 缩放到 20x20
        cv::resize(digitRoi, digitRoi, cv::Size(20, 20), cv::INTER_AREA);

        // 创建 28x28 黑底图像，并将 digitRoi 居中粘贴
        cv::Mat newImg = cv::Mat::zeros(28, 28, CV_8UC1);
        int xOffset = (28 - 20) / 2;
        int yOffset = (28 - 20) / 2;
        digitRoi.copyTo(newImg(cv::Rect(xOffset, yOffset, 20, 20)));

        // 转换为模型输入格式
        torch::Tensor tensor = torch::from_blob(newImg.data, {1, 1, 28, 28}, torch::kUInt8).to(torch::kFloat32);
        tensor = (tensor / 255.0 - 0.406) / 0.225;

        // 预测
        torch::Tensor output = model.forward({tensor}).toTensor();
        torch::Tensor probabilities = torch::softmax(output, 1).squeeze();

        // 显示概率分布
        QString probabilityText = "概率分布: ";
        for (int i = 0; i < 10; ++i) {
            probabilityText += QString("%1: %2  ").arg(i).arg(probabilities[i].item<float>(), 0, 'f', 2);
        }
        probabilityLabel->setText(probabilityText);
    }
}
