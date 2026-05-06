# SeedVR GUI Launcher

一个面向 Windows 用户的 SeedVR/SeedVR2 可视化启动器。它不会修改 ByteDance-Seed 的模型代码，而是提供一个 `.exe` 友好的图形界面来执行常用流程：克隆仓库、安装依赖、下载 Hugging Face 权重、生成并运行推理命令。

> 说明：用户提到的 “seedvsr” 当前更接近 ByteDance-Seed 开源仓库 **SeedVR**。官方仓库 README 显示项目名为 SeedVR/SeedVR2，推理入口示例为 `projects/inference_seedvr2_3b.py`，并且需要 CUDA/PyTorch 等深度学习运行环境。

## 功能

- 选择 SeedVR 仓库目录、输入视频/文件夹、输出目录。
- 一键克隆或更新 `https://github.com/ByteDance-Seed/SeedVR.git`。
- 可选执行官方依赖安装命令。
- 可下载 `ByteDance-Seed/SeedVR2-3B` 或自定义 Hugging Face 模型仓库。
- 可视化配置输出宽高、随机种子、GPU 数量、sequence parallel 大小、额外参数。
- 实时显示命令输出日志，支持停止当前任务。
- 可复制最终命令，方便在 Conda、PowerShell、WSL 或远程 Linux GPU 机器上运行。

## 快速运行源码

```bat
python seedvr_gui.py
```

## 打包 Windows exe

在 Windows 机器上安装 Python 3.10+ 后执行：

```bat
build_windows_exe.bat
```

打包产物位于：

```text
dist\SeedVR-GUI.exe
```

## 重要限制

SeedVR/SeedVR2 本身是大型 CUDA 深度学习项目。这个仓库提供的是 **GUI 启动器** 和 **exe 打包脚本**，不是把模型权重、CUDA、PyTorch、Conda、Git 全部内置进 exe。实际推理仍需：

1. NVIDIA GPU 与匹配的 CUDA/PyTorch 环境。
2. Git、Python/Conda。
3. SeedVR 官方依赖与模型权重。
4. 充足显存；官方说明中 3B/7B 推理对 GPU 显存要求较高。

## 推荐使用流程

1. 启动 `SeedVR-GUI.exe`。
2. 在“SeedVR 仓库目录”选择或填写本地目录。
3. 点击“克隆/更新 SeedVR”。
4. 按你的环境选择“安装依赖”。如果你已经手动配置好 Conda/CUDA，可以跳过。
5. 点击“下载模型权重”，默认下载 `ByteDance-Seed/SeedVR2-3B` 到 `ckpts/`。
6. 选择输入视频或文件夹、输出目录，设置输出宽高。
7. 点击“开始推理”。

## 常见问题

### 为什么不直接把 SeedVR 完整打进 exe？

SeedVR 依赖 PyTorch、CUDA、flash-attn、apex 和大型模型权重。把这些全部内置进单个 exe 会非常庞大，也容易与用户显卡驱动/CUDA 版本冲突。因此本工具把 exe 做成可视化控制台，让安装与推理命令可见、可复制、可调整。

### Windows 上 flash-attn / apex 安装失败怎么办？

优先建议在 Linux GPU 机器或 Windows WSL2 CUDA 环境中部署 SeedVR。本 GUI 也可只用于生成命令，再复制到可用环境执行。

### 输入应该是视频还是文件夹？

官方推理参数名是 `--video_path`，既可选择单个视频，也可选择包含视频/帧的目录；具体支持格式以官方 SeedVR 仓库为准。
