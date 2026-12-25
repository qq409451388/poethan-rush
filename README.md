# RUSH · 疾速环线

M4 自由练车与单人计时赛车，Unreal Engine 5.9 C++ 主工程。主菜单支持鼠标选择赛道、练习、车库调校、开始驾驶和画质设置。[中街三店与全天候候选](Docs/Environment.md) · [0.1.13 明远书局](Docs/Mingyuan.md) · [0.1.12 中街整合](Docs/Zhongjie-G03.md) · [0.1.11 驾驶与计时](Docs/Driving-11.md) · [G02 / A02 实机审查](Docs/Zhongjie-10.md) · [四档画质及首版样板](Docs/Zhongjie-08.md) · [计时有效性与输入规则](Docs/Session-09.md)。

**按 5 进入训练场，F1 直达直线起点。** 按住 W，左侧显示 0–100、100–200、400 米用时和冲线速度。详见[训练场操作](Docs/Playtest-07.md)和[驾驶设计与版本计划](Docs/DrivingDesign.md)。

[历史画面 · 06 版中街续喷](Docs/Images/renewal.png)

## 快速开始

- **Mac 开发**　安装 UE 5.9 和兼容的 Xcode，在仓库根目录执行 `bash Mac.command`。要直接进入游戏窗口可用 `bash Mac.command play`。详见 [Mac 交接指南](Docs/Mac.md)。Mac 编译和无窗口物理测试已通过，画面和按键待实机验证。
- **Windows 开发**　安装 UE 5.9 和 Visual Studio C++ 工具链，双击 `Rush.cmd` 以应用保存的画质。也可右键 [Rush.uproject](Rush.uproject) 生成工程文件，编译 RushEditor 的 Development Editor / Win64 目标。进入编辑器后点击 Play。
- **离线网页**　下载仓库后双击 [Rush-v6.html](Web/Play/Rush-v6.html)，或试玩 [Rush-v5.html](Web/Play/Rush-v5.html)。网页有独立的内容和版本号。[网页源码及构建说明](Web/README.md)。
- **快速测试**　Mac 或 Windows 开发者命令行执行 `python3 Tests/run.py` 或 `py -3 Tests\run.py`。仅需 C++20 和 Python，详见[测试说明](Tests/README.md)。

运行主工程无需生成美术资源。主关卡使用引擎的 Entry。赛道、车身、灯光和 HUD 由游戏模式在运行时建立。Windows 可执行包、UE 引擎及本机缓存不参与版本控制。

## 本地版本产出

按[版本与交付约定](AGENTS.md)放入 `outputs/<短版本号>/`。运行 `python3 Tools/outputs.py` 更新本机 `outputs/index.html`，可以点开各版 Markdown、截图、视频和日志。该目录已加入 Git 忽略规则，不会随克隆下载。

编译当前 RushEditor 后，`python3 Tools/outputs.py --capture night` 或 `--capture day` 会使用极致档静音离屏采集中街主菜单、设置页及七处驾驶镜头，自动退出。已有同版本同时段的截图时会停止，避免覆盖。回放为固定步长，不能用它验收实时帧率或键盘手感。

## 试一趟长漂

主菜单点「车库调校」选择均衡运动，去妙峰山按方向和 Shift 起漂。松油再给油可以维持角度，反打回正后按提示补油接小喷。有效过弯集气，直道左右摆动不再续喷。三格按 C 或 Ctrl 用一格，大瓶按住喷射。正式完赛后再跑同配置可挑战个人最佳，G 切换幽灵车。详见[当版玩法与复核](Docs/Driving-11.md)。

[06 历史操作](Docs/Playtest-06.txt) · [05 对照说明](Docs/Playtest-05.txt) · [开发计划和五条北京新图待办](Docs/Roadmap.md) · [早期计划及归档](History/README.md)

## 项目导航

| 目录或文件 | 用途 |
| --- | --- |
| [M4Dynamics.h](Source/Rush/M4Dynamics.h) | 固定 120 Hz 的车辆动力、悬挂、漂移和小喷 |
| [VehicleConfig.h](Source/Rush/VehicleConfig.h) · [NitroSystem.h](Source/Rush/NitroSystem.h) | 前后轴、驾驶辅助、预设与氮气收支 |
| [RushTrial.cpp](Source/Rush/RushTrial.cpp) | 个人最佳存取和幽灵回放 |
| [Training07.inl](Source/Rush/Training07.inl) | 训练场、环线和各练习区的场景 |
| [TrainingGround.h](Source/Rush/TrainingGround.h) | 场地坐标、练习点和直线计时 |
| [RushMotion.h](Source/Rush/RushMotion.h) | 训练场自由移动、计时赛里程和边界处理 |
| [RushDrive.cpp](Source/Rush/RushDrive.cpp) | 键盘、镜头、碰撞及内置回归驾驶 |
| [RushTrack.cpp](Source/Rush/RushTrack.cpp) | 道路、场景及各区域的几何构建入口 |
| [RushHUD.cpp](Source/Rush/RushHUD.cpp) | 双仪表、地标、路线和帮助 |
| [Content](Content/) | 已导入 UE 的模型、材质、贴图和音效 |
| [ArtSource](ArtSource/README.md) | 模型源文件、纹理、音效、Blender 及 UE 导入流程 |
| [Web](Web/) | 可独立运行的网页、源文件、构建工具及测试 |

## 赛道

| 1 · 北京长安街 16 km | 2 · 三亚海岸 12 km |
| --- | --- |
| ![北京夜景](Docs/Images/beijing.png) | ![三亚海湾](Docs/Images/sanya.png) |
| **3 · 北京妙峰山 9.6 km** | **4 · 沈阳中街 10.5 km** |
| ![妙峰山](Docs/Images/miaofeng.png) | ![沈阳商圈](Docs/Images/street.png) |

四条路线共 48.1 公里，含 64 处地标提示。沿路 1,233 组小场景使用模块化素材组合。截图为 Windows 实机。路线和建筑经过游戏化改编，尚无电脑对手。

## 资源署名

车模与资源的授权和修改说明见 [UE 美术署名](ArtSource/ATTRIBUTION.md) 和[网页署名](Web/CREDITS.md)。随项目保留第三方库的许可文件。Noto Sans SC 用于生成部分街景招牌轮廓。
