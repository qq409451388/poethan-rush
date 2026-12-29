# RUSH 妙峰山完整 9.6km 赛道视觉资产包 · V8b 技术交付

本包覆盖原游戏完整 0–9600m 赛道，包含实际道路面和标线、两段旧源拼接道路、完整山体、近路地形、路肩/护栏/建筑与设施、植被实例，不是局部截图或单栋模型。它是可供 Unreal 导入、部署和后续完整游戏测试的视觉资产包；尚未在 UE5.9 中执行导入/出包/试玩或性能测试，不等同于已验收的发行地图。地理路线沿用项目既有虚构/设计路线，不声称真实妙峰山测绘或1:1照片复刻；没有未经确认的真实地标身份。今后新增真实建筑/地标须先获取完整可信合法参考，不能凭猜测。

## 具体交付

- 156 个可独立重导的实际 FBX 静态/原型资产，另有一个不进入场景的非对称坐标验证 FBX；总计 4,826,937 个**独立原型及静态几何三角面**，不是乘上实例后的渲染三角面计数。
- 33,391 条实际原型实例世界位置/四元数/比例，包括 12,254 棵源集合/Geometry Nodes 实例根（实际 24,737 个源子网格位姿重建）和旧直接重复对象，使用 HISM/实例化方式导入，不能逐棵复制原型几何。
- 52 个完整山体/近路地形分组（原 6m 大地形 40 个网格块、原 1.5m 细地形48块归组为12个FBX）；道路、标线、边缘及路侧几何每800m分段，全部实际源面逐一分配，最高地形及道路校验基于真实源网格 BVH。
- 实际 28,803 条覆盖全 9,601 个站点及左右道宽的道路/地形射线，最小道路到地形净距 0.17236m，路线 Z 误差最大 0.000428m，只有 2 条源道路接缝共面射线。源道路网格 SHA 保留，原碰撞及玩法逻辑仍是游戏的解析道路；本包**所有导入几何仅可作视觉**，原道路视觉应由经验证的完整 bundle 成功加载后整组替换，不能和新道路同时显示造成 z-fight。
- 71 个锁定 UE 材质纹理文件及 3 个附加源纹理文件：原合法 CC0/PBR 贴图及 V8b 原创可重复程序化材质纹理；10 个实际原 RGBA 树冠面片纹理的 Alpha 通道逐像素提取为独立灰度 RGB PNG（每通道与原 Alpha 相同），保证 masked foliage 图形。包含原沥青修补/油渍/车辙三通道原创遮罩，真实色纹理、法线、ARM 等。Cycles 节点材质、灯光和体积、合成器无法原样变成 UE 材质，适配器用源贴图及基础物理材质参数/近似地形和道路混合重建；不宣称两引擎一致。光照、天气、碰撞、玩法、车辆均留给项目的现有 UE 运行系统。

## 文件及验证

- manifest.json — schema 1 / course_id 2 / coverage_m [0,9600]；每个 FBX 的局部米制 AABB、静态 pivot 原游戏世界米、精确 SHA、材质槽；实例的 position_m、rotation_xyzw 和 scale 均由真实源场景变换分解。
- Meshes/ — 全部真实 FBX 资产及校准探针。
- Textures/ — 源材料与派生 Alpha 纹理；纹理 SHA 锁在 manifest 中，额外源贴图也有 supplemental SHA。
- instances.json — 完整真实实例位置，禁止手工修改。
- export_receipt.json — 真实全路线射线、面分桶、场景原点、路面几何及源资料证据。
- bundle_verification.json — **全部156/156 独立 Blender FBX 重导、0错误**；确认 UV、材质槽、真实三角面及局部米制 AABB；校准 AABB [0.2,0.4,0.6]→[1.1,2.3,3.7]m，最大误差约1.94e-7m，非 UE 实测。UE 导入器须进行自己的坐标和尺度验收。
- material_compatibility_receipt.json — 10 份原 Alpha 精确提取和实际源贴图 SHA 验证（71+3，以 receipt 为准）。
- preflight.py（上级目录）— 独立项目源契约、全部路径/SHA、材质和实例验证，实际通过，不能用它替代 UE Runtime 验收。
- Source/ — 完整复现脚本，原用户可编辑 V8b .blend 已作独立大文件保存，无需在本资产包重复存储。

## 可编辑源工程与复现

原始可编辑完整 9.6km V8b 场景来自 **RUSH_Miaofeng_V8b_Asphalt_Review.zip**（用户个人 ChatGPT Library 项；同一轮实际渲染和材质修订）。完整压缩包的 SHA256 为 1aabfecf0d41631489b1dcfc1c01873c15345ba927de2ccfc2096cfe3552f08f；其中 Miaofeng_V8b_Asphalt_Review.blend SHA256 为 2e4caa39cc2fca9c2d07f384387f3ec6b3b59d1e4f9fd2c8187a6bdd640ad7a6。原路线 CSV SHA256: c83a281689815707d27cd0c5e5a69840d0507f3524e5d78c9850ba3e35238535。

解包原可编辑源工程后（建模/导出用 Blender 4.3.2 + Blender Python NumPy、SciPy，Alpha 提取用 Python/Pillow）：

    B=Tools/Art/TrackBundles/Miaofeng
    ROUTE=Tools/Art/Miaofeng/route/miaofeng.csv
    blender -b <Miaofeng_V8b_Asphalt_Review.blend> -t 2 -P "$B/Source/export_full_miaofeng.py" -- <bundle-dir> "$ROUTE"
    blender -b -t 2 -P "$B/Source/verify_full_bundle.py" -- <bundle-dir> "$ROUTE"
    python "$B/Source/finalize_runtime_materials.py" <bundle-dir>
    python Tools/Art/TrackBundles/preflight.py <bundle-dir>/manifest.json

Blender 作者场景坐标原点为 route.csv 的 station 800 处 XYZ，所有世界 pivot/实例均准确加回同一原点，Y/Z 单位和四元数显式。FBX 使用 axis_forward=-Y, axis_up=Z, metric 1m; 原始游戏中为厘米时必须在 UE 导入并通过非对称轴校准后转换为100cm/m。UE Import Process 由项目的共用 TrackBundles 导入器负责，确保成批材质和原型全部加载成功才替换原视觉；若任何校验失败，不能让用户进入半成品/重叠场景。

当前未做UE引擎中的最后验收。完整长路线的真实技术资产交付不等同于已完成全长写实品质验收。上段固定机位已有 V8/V8b 原实际 Cycles 对照，但 V8b 画质仍偏风格化，植被、建筑和光照还需实机调优，不能以效果截图冒充全球 3A 或景区真实复现。

ActualBlenderCaptures/MF_V8_Matched_v8b.png 是先前 V8b 原源工程的一处实际 Blender 离屏机位，不是 UE 游戏窗口，也不能证明其它 9.6km 路段游戏画质。实际源场景唯一的本地 LIGHT 为 MF_Sun（SUN）；未发现源场景独立夜间设施灯，现有引擎车辆/环境光照逻辑保持，未虚构设施灯数据。
