# RUSH 独立回归测试

在包含 `Rush.uproject` 的仓库根目录运行。需要 Python 3.8 及以上和支持 C++20 的编译器。全程离线，无需安装 Unreal Engine 或第三方 Python 包。

## macOS

安装 Xcode 或其命令行工具，确保 `clang++` 和 `python3` 可用。在终端运行

```sh
python3 Tests/run.py
```

## Windows

安装 Visual Studio 2022 的「使用 C++ 的桌面开发」工作负载。打开 **x64 Native Tools Command Prompt for VS 2022**，进入仓库根目录并运行

```bat
py -3 Tests\run.py
```

如果 Python 使用 `python` 命令启动，也可执行 `python Tests\run.py`。

## 结果解读

全部通过会输出 `All RUSH checks passed.` 并返回退出码 0。编译或测试失败会返回非零退出码。脚本使用 `Tests/.checks-*` 临时目录并在退出时清理编译产物。

| 测试 | 检查范围 |
| --- | --- |
| `m4test` | 直线加速、氮气、制动、三种悬挂的转向惯性和俯仰、反打与连喷 |
| `nitrocheck` | 五套调校的能量守恒、分配、断漂再续、满仓续时和大瓶持续补给 |
| `reapplycheck` | 648 组补油条件及 18 组控角、反打、收车连喷、取消与超时 |
| `course05check` | 北京、三亚、妙峰山、沈阳四条路线的长度、弯道角度及曲率衔接、坡度、非相邻路段间距、地标里程排序与范围 |
| `training07check` | 训练场直线计时、越线插值、含氮气与无氮气、成绩锁定和无效路线、倒车、减速带、掉头、反打、三档悬挂双向环线共 6 圈 |
| `session09check` | 15–240 FPS 固定输入序列复现、短按、油门双键、失焦清理、暂停、截断、终点插值和直线成绩保护 |
| `drive11check` | 直道两种用气对照、妙峰山回头弯、起漂、失控、前后轴、辅助、镜头、碰撞与全程幽灵记录 |
| `lookcheck` | 可选画质的昼夜/天气连续响应、数值边界和非法输入防护（非 GPU 渲染测试） |

仅跑训练场可执行 `python3 Tests/run.py --test training07check`。训练场与原四条路线均通过 `RushMotion.h` 调用游戏的车辆移动逻辑。

赛道测试以 120 Hz 模拟车辆。四条赛道分别用三种悬挂跑完全程，妙峰山额外检查提前制动和更短的转向反应间隔，共 18 次。输出的 `margin` 是整趟模拟中车身到道路边界的最小估计间距，单位为米。自动驾驶逻辑用于重复测量，实际键盘操作、场景内模型碰撞及渲染效果仍需在游戏中检查。

## 单独检查氮气

macOS 运行 `python3 Tests/run.py --test nitrocheck`，Windows 运行 `py -3 Tests\run.py --test nitrocheck`。这个测试只需要车辆动力学头文件。也可以把 `nitrocheck` 换成表里的其他测试名。

测试直接输入模拟按键，覆盖三格点按、大瓶按住、喷射中分配、断漂后再续和容量限制。真实键盘与鼠标操作需单独试玩。详见[0.1.11 复核方法](../Docs/Driving-11.md)。

## 维护

测试直接引用 `Source/Rush/M4Dynamics.h`。运行时脚本从 `RushTrack.h`、`RushTrack.cpp` 和 `RushHUD.cpp` 提取赛道计算代码和地标里程，搭配 `TrackMath.h` 中的标准库类型运行。如重命名赛道表或调整这些文件的结构，请同步检查 `run.py` 中的 `extract_track`。如果有意调整性能或路线长度，请核对对应断言。

用环境变量 `CXX` 可指定编译器可执行文件名或路径，不附带参数。用 `--root` 可指定另一份包含 `Source/Rush` 的工程根目录。
