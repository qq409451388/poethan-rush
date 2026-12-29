# 妙峰山 V8：上段林道 Cycles 可编辑美术候选

**范围**：保留既有 V7b 9.6km 完整道路及地形；本次重点深化约 2700–3290m 路肩、边坡和远林。不是测绘还原、UE 游戏画面、UE 导入完成，也不是正式发布。原始道路/地形顶点 SHA256 逐对象复核一致；新道路周边视觉模型的中心线点距最小值 5.885m（原 11.6m 沥青面半宽 5.8m，现有道路数据不变）。该点距不能替代引擎碰撞和可玩性验证。

- 实际 Blender 4.3.2 Cycles；AgX / AgX Medium High Contrast；Nishita 15° / 0.8 太阳强度，固定40mm、站距2921m 高1.2m。使用远山局部有限雾箱、Principled Volume 内核密度0.005及边缘渐消（初次实际预览太白，移走近路雾箱），避免在整条9.6km地图上添加高密度方盒。Mist Pass 100m起/1250m深度，作为0.8系数混入，低强度 Glare、轻微暗角。
- 保留天气链路，40 既有表面 Principled BSDF 实际接入粗糙度噪波、微凹凸与色彩不均匀性；非叶片表面接入接地AO；道路独立原创三通道贴图含四道车辙带/裂缝/油污，Voronoi 进入沥青凹凸，标线叠加掉漆与灰尘。叶片/针叶/远LOD贴片使用 Principled + Translucent，混合0.3；原始 Alpha 在外层 Transparent 混合，避免透明边缘矩形。叶卡使用实际 Cycles 透射阴影而非额外 AO 造成整张卡片假遮蔽。
- 护栏实际旧柱组件识别后新增296混凝土基础/592带六边形头的螺栓；镀锌金属度1.0、噪波粗糙度0.2–0.6。新增2910路肩碎石、1746落叶和四段石质地表排水槽。槽为视觉模型，未切原地形。新增混凝土/螺栓/落叶材质同样为实际 Principled + Noise + Bump + AO。
- 初次新增426棵群集树位置，8组实际 Geometry Nodes，含五种远树原型和三种中景原型。实际低分辨率诊断后，599条有效相机地形射线定位画面中露天坡面（x1568–1787、y26–229），新增387棵五种不同真实三维LOD2树，共计813棵新增位置/13组GN；此次补林严格基于目标机位视野，根点距赛道中心最小22.031m。每棵高为9.2m的70%–130%，使用原CC0模型（远层采用原已验证的LOD3双面片）；重新载入场景的 depsgraph 确认实际实例均有真实子网格。实际BVH落地检查最大误差约3.4e-15m。尚不是全山地连续树冠，不依靠新增假树模。
- 受不破坏道路/旧树与9GB云端内存限制，在安全、未占用远坡内选中一处独立岩层露头，程序化雕塑起伏，真实 Simple Subdivision level4 和 Blender旧式 MusgraveTexture 的 8m Displace，权重渐消；改变的是岩石局部视觉覆盖网格，不会变动 V7b 的原山体。实际 evaluated 4225顶点，地表纹理加入 Pointiness 与草/裸土/岩石三纹理混合。并非对48万顶点全山体施加强度8m/level4（会破坏路基、内存超限），也未人工Sculpt，当前是局部程序化复刻，待扩量。
- 实际 FBX fbx/MF_V8_RoadsideAndRockRelief.fbx 有6个世界坐标几何组，独立重导核查含 4225顶点/8192三角面的 evaluated 岩石。Cycles程序材质、Volume/Compositor、Geometry Nodes 不等同于UE材质/光照/运行时实例系统。GN原型及点位置留在完整可编辑 .blend 和 MF_V8_gn_points.json。
- V7b天气节点仍保留，V8新材质与局部雾箱尚未全量做连续昼夜/雨雪效果的真实渲染验收。原Sun强度设0.8且不隐藏，让旧环境控制器可再次设置太阳；当前实际验收只涵盖晴天固定视角。

## 复现

在原 V7b 编辑场景和 Tools/Art/Miaofeng/route/miaofeng.csv 可用时（建模脚本需要 Blender Python 的 NumPy/SciPy；官方Linux二进制用于OIDN渲染）：

    P=Tools/Art/Miaofeng/V8
    python "$P/Source/generate_wear_texture.py" "$P/MF_V8_RoadWear_RGB.png"
    blender -b <Miaofeng_V7b_UpperForest_Refined.blend> -t 3 -P "$P/Source/prepare_mf_v8.py" -- <out> Tools/Art/Miaofeng/route/miaofeng.csv "$P/MF_V8_RoadWear_RGB.png"
    blender -b <out/Miaofeng_V8_Cycles_Art_Review.blend> -t 2 -P "$P/Source/fill_visible_ridge.py" -- <out> Tools/Art/Miaofeng/route/miaofeng.csv
    blender -b <out/Miaofeng_V8_Cycles_Art_Review_Final.blend> -t 2 -P "$P/Source/validate_scene.py" -- <out/audit.json> <out/MF_V8_art_receipt.json> <verified.blend>
    blender -b -t 1 -P "$P/Source/verify_fbx.py" -- <out/MF_V8_RoadsideAndRockRelief.fbx> <out/reimport.json>
    # 官方 Blender 4.3.2 支持 OIDN；实际比较预览使用一致 960x540 / 12 spp：
    blender -b <V7b.blend> -t 3 -P "$P/Source/render_pair.py" -- <out> before Tools/Art/Miaofeng/route/miaofeng.csv --quick-oidn
    blender -b <verified.blend> -t 3 -P "$P/Source/render_pair.py" -- <out> after Tools/Art/Miaofeng/route/miaofeng.csv --quick-oidn

分辨率960x540/12 samples为CPU质量审查图，不是发行截图。默认可编辑文件禁用OIDN，兼容不带OIDN的Debian Blender；使用官方Blender可开启。最终画质需以真实游戏渲染与视觉审查验收，不能用节点数量作通过标准。
