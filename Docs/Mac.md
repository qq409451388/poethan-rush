# 在 Mac 上继续开发

先完整克隆项目。仓库内已经带有贴图、车模、材质和音效的 UE 文件。常规开发可以直接编译主工程，不必重新导入原始素材。

```bash
git clone https://github.com/qq409451388/poethan-rush.git
cd poethan-rush
```

## 先试网页

```bash
open Web/Play/Rush-v6.html
```

网页保持单独的版本线。沈阳中街和 PC 的最新物理逻辑在 UE 主工程中。

## 编译 UE 主工程

1. 安装完整 Xcode 并打开一次，完成组件安装。通过 Epic Games Launcher 安装与工程匹配的 Unreal Engine 5.9。先核对 [Epic 的 macOS 开发要求和 Xcode 兼容性](https://dev.epicgames.com/documentation/en-us/unreal-engine/macos-development-requirements-for-unreal-engine)。
2. 在仓库根目录运行 `bash Mac.command`。脚本检查开发环境并编译 RushEditor，成功后打开主工程。首次编译和着色器缓存需要时间。
3. 工程使用引擎的 Entry 空关卡。点击编辑器的 Play 后，RushMode 在运行时生成赛道、汽车和 HUD。也可以在终端运行 `bash Mac.command play` 启动独立游戏窗口。只编译用 `bash Mac.command build`。

脚本查找的默认引擎位置是 `/Users/Shared/Epic Games/UE_5.9`。安装在其他目录时，把 UE_ROOT 指向包含 Engine 文件夹的位置。

```bash
UE_ROOT="/Volumes/Games/UE_5.9" bash Mac.command play
```

如提示 Xcode 不可用，先检查 `xcode-select -p`、`xcodebuild -version` 和 `xcrun --find clang++`。在 Xcode 设置中选择完整的命令行工具。首次启动若卡在着色器编译，可先运行下方的独立测试。

## 快速确认修改

```bash
python3 Tests/run.py
node Web/build.cjs --check
node History/Web/restore.cjs --check
```

第一项需要 Python 和支持 C++20 的编译器，覆盖车手输入、M4 物理、四条路线和训练场直线计时。后两项需要 Node.js 18 或更新版本。编辑 Web 源码后按 [网页说明](../Web/README.md) 重新构建。

## 交接边界

06 版在 Windows 上验证过。07 版已在 M3 Max、UE 5.9.0、Xcode 27.3 下编译 RushEditor 并通过独立测试。仅后台调试时运行 `bash Mac.command build` 和 `python3 Tests/run.py`。07 的 Metal 实际画面、中文字体、键盘输入和打包仍待验证。建议先在编辑器用三亚和沈阳对照 [Windows 参考截图](Images/)，再检查分辨率和帧时间。Windows 的美术批处理脚本依赖 PowerShell 与 Win64 编辑器路径，常规开发无需执行。
