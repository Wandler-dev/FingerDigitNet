# 安装指南

本文档提供详细的安装步骤。

## 前置条件

- **操作系统**：Windows 10+, macOS 10.14+, Linux (Ubuntu 18.04+)
- **Python**：3.8+ (推荐 3.9 或 3.10)
- **摄像头**：用于手部追踪功能
- **Git**：用于克隆仓库

## Python 版本安装

### 1. 克隆仓库

```bash
git clone https://github.com/Wandler-dev/FingerDigitNet.git
cd FingerDigitNet
```

### 2. 创建虚拟环境（推荐）

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. 升级 pip

```bash
python -m pip install --upgrade pip
```

### 4. 安装依赖

```bash
pip install -r requirements.txt
```

### 5. （可选）使用 GPU 加速

如果你有NVIDIA GPU，安装GPU版本的PyTorch以获得更快的推理速度：

```bash
# CUDA 11.8
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# CUDA 12.1
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
```

访问 [PyTorch 官方网站](https://pytorch.org/get-started/locally/) 获取最新的安装命令。

### 6. 运行程序

```bash
python handwriting-recognition.py
```

## Qt 版本安装

### 1. 安装 Qt Framework

**Windows:**
- 从 [Qt 官方网站](https://www.qt.io/download) 下载 Qt Creator 和库文件
- 选择 Qt 5.15 LTS 或更新版本

**macOS:**
```bash
brew install qt5
```

**Linux (Ubuntu):**
```bash
sudo apt-get install qt5-qmake qt5-default
```

### 2. 打开项目

使用 Qt Creator 打开：
```
Qt/handwriting-recognition.pro
```

### 3. 配置构建工具

在 Qt Creator 中：
1. 点击 **Projects** → **Build & Run**
2. 选择合适的编译器（MSVC for Windows, GCC for Linux, Clang for macOS）
3. 确保 Qt 版本选择正确

### 4. 编译并运行

- 按 `Ctrl+R` 或点击运行按钮

## 常见安装问题

### 问题 1: PyTorch 安装超时

**解决方案：**
使用清华大学镜像源
```bash
pip install torch torchvision -i https://mirrors.tsinghua.edu.cn/pypi/web/simple
```

### 问题 2: OpenCV 相关错误

**解决方案：**
```bash
pip install --upgrade opencv-python
```

### 问题 3: PyQt5 显示问题（Linux）

**解决方案：**
```bash
sudo apt-get install python3-pyqt5
pip install PyQt5 --force-reinstall
```

### 问题 4: 摄像头无法打开

**解决方案：**
- 检查摄像头是否正确连接
- 确保系统未授予其他应用摄像头权限
- 尝试在 `handwriting-recognition.py` 中修改摄像头索引：
  ```python
  self.cap = cv2.VideoCapture(0)  # 尝试改为 1 或 2
  ```

### 问题 5: 模型文件缺失

**解决方案：**
- 确保 `lenet_mnist.pt` 在正确位置
- 如果文件丢失，运行以下命令重新训练：
  ```bash
  cd Model/Model
  python mnist_torch.py
  ```

### 问题 6: CUDA 相关错误

**解决方案：**
确保安装的 PyTorch 版本与你的 CUDA 版本兼容
```bash
python -c "import torch; print(torch.cuda.is_available())"
```

如果返回 `False`，请重新安装 GPU 版本的 PyTorch。

## 验证安装

运行以下命令验证所有依赖是否正确安装：

```bash
python -c "
import cv2
import mediapipe
import torch
import torchvision
from PyQt5.QtCore import Qt
print('✓ 所有依赖安装成功！')
"
```

## 更新依赖

```bash
pip install --upgrade -r requirements.txt
```

## 卸载

**虚拟环境方式：**
```bash
deactivate  # 退出虚拟环境
rm -r venv  # 删除虚拟环境文件夹（Windows: rmdir /s venv）
```

**全局安装方式：**
```bash
pip uninstall -r requirements.txt -y
```

---

如有任何问题，请提交 [GitHub Issues](../../issues)。
