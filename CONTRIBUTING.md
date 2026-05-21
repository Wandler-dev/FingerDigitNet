# 贡献指南

感谢你对 FingerDigitNet 项目的关注！本文档将指导你如何为项目做出贡献。

## 行为准则

本项目遵循 [Contributor Covenant](https://www.contributor-covenant.org/) 行为准则。请确保你的所有互动都是尊重和包容的。

## 如何贡献

### 报告Bug

如果你发现了bug，请提交一个Issue：

1. 使用清晰、描述性的标题
2. 描述具体行为和预期行为
3. 提供重现步骤
4. 附加截图或日志（如果适用）
5. 提及你的环境信息（OS、Python版本、PyTorch版本等）

**Issue 模板：**
```
标题: [BUG] 简要描述问题

环境:
- 操作系统: Windows 10
- Python版本: 3.9
- PyTorch版本: 2.0.0
- 其他依赖: ...

描述:
[具体描述问题]

重现步骤:
1. [第一步]
2. [第二步]
3. ...

预期行为:
[应该发生什么]

实际行为:
[实际发生了什么]

截图/日志:
[附加任何有用的信息]
```

### 提议新功能

1. 先检查是否已有相关Issue
2. 创建一个新Issue，标题以 `[FEATURE]` 开头
3. 清晰描述新功能的目的和用例
4. 讨论可能的实现方案

**Feature 模板：**
```
标题: [FEATURE] 新功能概述

目的:
[为什么需要这个功能]

描述:
[功能的详细描述]

用例:
[具体的使用场景]

可能的实现方案:
[提议的技术方案]

附加信息:
[任何其他相关信息]
```

## 开发流程

### 1. Fork 和克隆

```bash
# Fork 项目后
git clone https://github.com/your-username/FingerDigitNet.git
cd FingerDigitNet
git remote add upstream https://github.com/Wandler-dev/FingerDigitNet.git
```

### 2. 创建特性分支

```bash
git checkout -b feature/your-feature-name
# 或修复Bug
git checkout -b fix/issue-number
```

**分支命名规范：**
- 新功能: `feature/description`
- Bug修复: `fix/description`
- 文档更新: `docs/description`
- 性能优化: `perf/description`
- 代码重构: `refactor/description`

### 3. 提交更改

**编码规范：**

Python代码遵循 PEP 8：
```bash
# 安装代码检查工具
pip install flake8 black

# 检查代码风格
flake8 handwriting-recognition.py
black handwriting-recognition.py --check

# 自动格式化
black handwriting-recognition.py
```

**提交消息规范** (Conventional Commits)：
```
<type>(<scope>): <subject>

<body>

<footer>
```

**类型 (type)：**
- `feat`: 新功能
- `fix`: Bug修复
- `docs`: 文档更新
- `style`: 代码风格修改（不影响功能）
- `refactor`: 代码重构
- `perf`: 性能优化
- `test`: 测试相关
- `chore`: 构建、依赖更新等

**示例：**
```
feat(recognition): add batch prediction support

- Support predicting multiple images at once
- Improve inference performance by 2x

Closes #123
```

```
fix(ui): resolve camera initialization timeout

The camera was taking too long to initialize on some systems.
Added timeout handling and fallback mechanism.

Fixes #456
```

### 4. 测试你的更改

```bash
# 运行程序测试
python handwriting-recognition.py

# 如果修改了模型，运行模型测试
cd Model/Model
python test.py
```

确保：
- ✅ 现有功能仍然正常工作
- ✅ 新功能按预期工作
- ✅ 没有引入新的bug

### 5. 更新文档

如果你的更改影响用户使用方式，请更新相关文档：
- `README.md` - 项目概述
- `INSTALL.md` - 安装说明
- 代码注释 - 关键功能说明
- 其他 `.md` 文件

### 6. 推送到你的Fork

```bash
git push origin feature/your-feature-name
```

### 7. 创建Pull Request

1. 访问 GitHub 上的原始仓库
2. 点击 "New Pull Request"
3. 选择你的分支
4. 填写PR描述（参考下方模板）
5. 提交PR

**PR 模板：**
```markdown
## 描述

简要描述这个PR做了什么。

## 类型

- [ ] Bug修复
- [ ] 新功能
- [ ] 文档更新
- [ ] 代码重构
- [ ] 其他（请说明）

## 相关Issue

修复 #issue_number

## 更改详情

- [x] 变更1
- [x] 变更2
- [x] 变更3

## 测试

- [x] 本地测试通过
- [x] 现有功能未被破坏
- [x] 新功能工作正常

## 截图（如适用）

如果涉及UI变更，请附加截图。

## 检查清单

- [x] 我的代码遵循项目的代码风格
- [x] 我已自审我的更改
- [x] 我已添加必要的注释
- [x] 我已更新相关文档
- [x] 我的更改未生成新警告
```

## 代码审查

PR会由项目维护者审查。请耐心等待，可能会有修改意见：

- 🔴 需要修改的问题
- 🟡 建议改进的地方
- 🟢 代码审查通过

根据反馈进行修改后，推送新的提交，PR会自动更新。

## 项目结构指南

```
FingerDigitNet/
├── handwriting-recognition.py  # 主程序入口
├── Model/Model/                # 模型训练模块
│   ├── mnist_torch.py          # 训练脚本
│   ├── test.py                 # 测试脚本
│   └── lenet_mnist.pt          # 预训练模型
├── Qt/                         # Qt C++ 版本
│   ├── mainwindow.cpp
│   ├── main.cpp
│   └── handwriting-recognition.pro
└── docs/                       # 文档文件夹
```

### 修改主程序的建议

1. **新增功能** - 在相应的类中添加方法
2. **修复Bug** - 在对应的组件类中查找并修复
3. **性能优化** - 关注`HandTrackingThread`和模型推理部分
4. **UI改进** - 修改PyQt5部分的代码

### 修改模型的建议

1. 在`Model/Model/mnist_torch.py`中修改模型结构
2. 重新训练生成新的`.pt`文件
3. 在`handwriting-recognition.py`中更新模型加载代码
4. 测试新模型的推理速度和准确度

## 关键领域

我们特别欢迎以下领域的贡献：

- **性能优化** - 加速推理或改进界面响应速度
- **模型改进** - 使用更先进的架构或数据增强
- **功能扩展** - 支持更多字符识别或其他功能
- **跨平台支持** - 改进在不同操作系统上的兼容性
- **文档** - 完善文档和示例代码
- **国际化** - 添加多语言支持

## 许可证

通过贡献代码，你同意你的代码将在本项目的 MIT 许可证下发布。

## 联系方式

- **Issues**: 用于bug报告和功能请求
- **Discussions**: 用于一般讨论和问题
- **Email**: 联系项目维护者

---

再次感谢你的贡献！🎉
