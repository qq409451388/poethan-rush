# 妙峰山 V6b 全程 9.6km 地形候选（真实 Blender 工程）
原有游戏路线，不是地理测绘或真实妙峰山等比例复刻。保留 800–1900m 既有道路和局部样板前景，补充两段道路、护栏、路肩、岩土裁切、季节适配材质及真实植被。候选不改变游戏版本、驾驶参数、正式赛道。
- 11.6m 原道路拓宽参数不变，9601原始米制采样点×5实际路面BVH射线全部命中，最大高差0.001038m（5次数值边界近点重试）；全地形48005条实际射线，路面高于地形至少0.173645m。
- 6m间隔地形480386点、478782四边面，原V5b边缘地形170336点下调，最大233.362m（原样板独立背景叠到新道路，不能直接扩展）。原独立样板文件不改。旧四片远山壳体在新场景遮挡路面，真实相机射线定位后从V6b候选移除，7个路面机位向上无物体、向下均命中路面约2.35m。原1.1km局部样板仍存。
- 13个原创农村房屋院落、全程实际护栏窗口和6,688个新树木/草本实例（不是独立模型数量）；采用妙峰山真实CC0衍生LOD与共享植物。已检查保守AABB距中心线最小7.1677m。
- 初次V6实际离屏预览发现起点巨大旧山壳和上部道路完全黑屏，V6b去除旧山壳后两处再渲染均能看到道路；仍可见局部旧坡边缘峭壁、植物悬空、房屋底部空隙、森林稀疏且材质细节不足，不通过最终美术验收。真实局部森林V5b样板更成熟。见真实预览包。地形接缝及FBX重导不是UE实机测试。
 
复现（已有 V5b 可编辑场景和共享植物/远LOD库）：
    P=Tools/Art/Miaofeng/V6
    blender -b <Miaofeng_V5b_Forest_Study.blend> -P "$P/extend_mountain.py" -- <out> Tools/Art/Miaofeng/route/miaofeng.csv <RUSH_V7_CC0_Plant_Library_Fixed.blend> <Miaofeng_V5_Tree_Impostor_Library.blend>
    blender -b <out/Miaofeng_V6_Continuous_Mountain_Study.blend> -P Tools/Art/export_candidate_groups.py -- miaofeng6 <out/fbx> <Miaofeng_V5b_Forest_Study.blend>
    blender -b -P Tools/Art/verify_candidate_groups.py -- <out/fbx>
    blender -b -P Tools/Art/verify_terrain_seams.py -- <out/fbx>
remove_legacy_shells.py 为实际调试修复脚本，更新后的extend_mountain.py已吸收旧背景壳移除。

## V6c 修正候选
V6b未通过美术审查后，实际执行修正：
    blender -b <out/Miaofeng_V6_Continuous_Mountain_Study.blend> -P "$P/repair_peripheral_and_foundations.py" -- <corrected-out> Tools/Art/Miaofeng/route/miaofeng.csv <out>
    blender -b <corrected-out/Miaofeng_V6c_Continuous_Mountain_Study.blend> -P "$P/render_corrected.py" -- <corrected-out>
V6c将旧局部样板65m以外逐渐融入新山体（不改原有路面），再降低312357个周围地形顶点，旧多部件植被按实际相同根原点分组6841处重新落地，181个新增实例随地形重新落地；13处原新农村房屋新增真实地面基础支撑。复查全路48005条真实射线最小地面余量0.173646m。上述变化不是视觉或实机通过条件；旧远山壳不再导入，原植被变动含在私有完整模型，V6c与V6b不混用。
实际V6c起点同机位新预览显示此前的垂直旧山边缘和高处漂浮树冠基本消失，新增房屋基础确实接到坡面，比V6b稳定。但农村房屋仍像原型盒子、裸坡和稀疏植被明显、远景山体和光照不足，最终拒收。对比图是三个真实Blender离屏阶段，不是生成图或UE实机。
工程坐标说明：本场景以原路线800m采样点的位置为米制原点；FBX内部使用manifest的独立局部pivot，恢复世界位置必须加上该原路坐标偏移并遵循UE轴向和100cm/米。新地形、更新旧边缘地形为候选资产，不允许与旧场景重叠同时启用；不能用预览路面替换已测试的游戏碰撞。原资料、旧FBX和原始路线保留；实际游戏未接入。

V6c 新路段实际14:15雨天（上部山路）和18:30雪夜（终点路段）使用自动环境控制器渲染，均已目视核验且未达最终美术；见auto_weather_receipt.json。并非动态实机或驾驶物理。

V6c实际 96 个FBX全部独立重导通过，2,237,322三角面，重导40地形块480386个独立格点、7176个共享边界格点，接缝最大0.0m。见fbx/verification.json及terrain_seam_verification.json。旧V6b及V6初次拒收图不与V6c证据混用。
