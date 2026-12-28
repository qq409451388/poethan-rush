# 三亚 V6b 局部滨海热带花园深化（真实候选）
基础为 V5b 12km 全长技术候选，局部 4770–5141m 新园林和滨海步道。保持原全部道路、海岸网格位置/路宽/游戏源版本；不是三亚实测布局。热带源植物实际几何为已锁定 SharedPlants V7，局部木质构造自产，使用可复现源脚本。初版 V6 花坛偏空、树群重复，经真实离屏检查再改 V6b：27处真实抬高曲线花坛、三处实际木质海滨休息棚和栈道、短段真实绳栏；735个局部植被实际根点对真实花坛土网格射线校验，通过；增327株实际低层植物、408株真实实例加大，减少25株过度密集同树，土材从绿色改为真实沙质纹理暖深色，海水材质沿用实际深度值和波面几何，增加冷青深色和雨天波纹/粗糙度变化，海水不积雪。
- 真实三组场景FBX独立重导通过；源 FBX 及 actual placement JSON 可复现，场景级天气适配在 Blender 材质控制，不支持新增驾驶物理，不声称 UE 测试或写实通过。3组局部区域是美术样板，不代表12km全部完成最终美术。
- 局部共享道具使用 Zhongguancun/V8 的真实原型（独立可复用材质/FBX）；园林植物因非测绘仅作为气候形态近似。
复现（拥有实际 V5b 与锁定 V8 真实道具 .blend）：
    P=Tools/Art/Sanya/V6
    blender -b <Sanya_V5_Continuous_Coast_Study.blend> -P "$P/Source/refine_coastal_garden.py" -- <out> Tools/Art/Sanya/route/sanya.csv <RUSH_V8_Real_Urban_Props_Final.blend>
    blender -b <out/Sanya_V6_Coastal_Garden_Refined.blend> -P "$P/Source/refine_garden_density.py" -- <final> Tools/Art/Sanya/route/sanya.csv <out>
    blender -b <final/Sanya_V6b_Coastal_Garden_Refined.blend> -P "$P/Source/water_weather.py" -- <final>
    blender -b <final/Sanya_V6b_Coastal_Garden_Final.blend> -P Tools/Art/export_candidate_groups.py -- sanya6 <final/fbx>
    blender -b -P Tools/Art/verify_candidate_groups.py -- <final/fbx>
 
最终局部 V6b 修正（实际近景验收）：第一次木棚近景暴露长凳靠背缺支撑，已加12组实际倾斜金属后靠支撑及连接件，真实同机位重渲染后已目视确认靠背连到座椅（基础造型仍简单）。最终4组实际FBX重导通过，不用初版3组冒充最终。新修复脚本：
    blender -b <final/Sanya_V6b_Coastal_Garden_Final.blend> -P "$P/Source/fix_pergola_bench_supports.py" -- <final> <out> Tools/Art/Sanya/route/sanya.csv
    blender -b <final/Sanya_V6b_Coastal_Garden_Final2.blend> -P Tools/Art/export_candidate_groups.py -- sanya6 <final/fbx>
    blender -b -P Tools/Art/verify_candidate_groups.py -- <final/fbx>
最后真实17:15雨天海边木棚与19:45虚构雪夜驾车机位离屏渲染，海水雨天粗糙度、雪粒和陆地雪实际可见，低照度仍不达标，三亚雪天只是天气兼容示范不是当地常见天气。
