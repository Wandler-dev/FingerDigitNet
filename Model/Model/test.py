import torch
# 检查 CUDA 是否可用
print("CUDA 可用：", torch.cuda.is_available())
# 检查 PyTorch 绑定的 CUDA 版本
print("PyTorch 绑定的 CUDA 版本：", torch.version.cuda)
# 检查显卡名称（确认识别到 GPU）
if torch.cuda.is_available():
    print("显卡名称：", torch.cuda.get_device_name(0))