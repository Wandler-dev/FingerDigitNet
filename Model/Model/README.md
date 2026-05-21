
# LeNet-MNIST-PyTorch

这是一个使用 PyTorch 实现的 [LeNet-5](http://yann.lecun.com/exdb/lenet/) 卷积神经网络，在经典手写数字识别数据集 [MNIST](http://yann.lecun.com/exdb/mnist/) 上进行训练与评估的项目。项目支持 GPU 加速、TensorBoard 可视化、模型保存与加载等功能。

---

## 🧠 模型简介

LeNet-5 是 Yann LeCun 等人提出的早期卷积神经网络架构之一，适用于灰度图像的分类任务。其基本结构如下：

- Conv1 → ReLU → MaxPool
- Conv2 → ReLU → MaxPool
- Flatten → Linear → ReLU → Linear → ReLU → Linear（输出层）

---

## 🚀 环境依赖

请使用 Python 3.8+ 和以下依赖库：

```bash
pip install torch torchvision matplotlib numpy tensorboardX
```

如果使用 GPU，请确保已安装支持 CUDA 的 PyTorch。推荐通过 [https://pytorch.org](https://pytorch.org) 选择安装命令。

---

## 📦 文件结构

```
├── train_lenet.py       # 主训练脚本
├── lenet_mnist.pt       # 训练好的模型（保存后生成）
├── LeNet/               # TensorBoard 日志目录
└── README.md            # 本说明文件
```

---

## 🏃‍♂️ 如何训练模型

直接运行以下命令：

```bash
python train_lenet.py
```

训练完成后将输出最佳测试准确率，并保存模型为：

```
lenet_mnist.pt
```

---

## 📊 可视化训练过程（TensorBoard）

训练时已自动记录日志到 `LeNet/` 目录。可使用以下命令启动 TensorBoard：

```bash
tensorboard --logdir=LeNet --port=6006
```

在浏览器访问： [http://localhost:6006](http://localhost:6006)

---

## 💾 加载模型并预测

以下是如何加载训练好的模型并用于推理的示例：

```python
from model import LeNet  # 或自行定义模型
import torch

model = LeNet()
model.load_state_dict(torch.load("lenet_mnist.pt"))
model.eval()

# 推理输入：1张28x28灰度图像
dummy_input = torch.randn(1, 1, 28, 28)
output = model(dummy_input)
predicted = torch.argmax(output, dim=1)
print(f"Predicted class: {predicted.item()}")
```

---

## 📈 模型结构可视化（可选）

可以使用 TensorBoard 记录网络结构图：

```python
from torch.utils.tensorboard import SummaryWriter
model = LeNet()
dummy_input = torch.randn(1, 1, 28, 28)
writer = SummaryWriter('LeNet')
writer.add_graph(model, dummy_input)
writer.close()
```

---

## 📝 参考资料

- LeCun, Yann, et al. "Gradient-based learning applied to document recognition." Proceedings of the IEEE (1998)
- [PyTorch 官方文档](https://pytorch.org/docs/stable/index.html)
- [MNIST 数据集](http://yann.lecun.com/exdb/mnist/)

---

## 📌 备注

本项目仅用于学习和教学目的，如需部署或迁移到其他平台（如 ONNX、Flask），可进一步拓展。
