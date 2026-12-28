# 妙峰山 V7 上部山林局部美术深化（真实 Blender 候选）
对 V6c 全长 9.6km 技术候选，选择 2600–3370m 的 0.77km 样板强化自然林层。原道路与地形顶点位置保持不变，既有800–1900m旧高细节区不改，非实际地形测绘。真实 CC0 源植物衍生网格；中近景几何，远处按距离使用已有真实源树冠交叉片或几何。北方树种只作形态近似，并非树种实测。
- 4304个新的林冠实例（非独立模型数）与449个下层植物实例，原有真实源树及草几何，树冠尺度、随机朝向、林层分区、道路全程保守AABB和实际落地射线4753次，最小净距7.18795m，根点最大误差约0.00000366m。
- 实际近景、同机位改前改后，原山体裸坡明显减轻；仍见部分裸坡、山脊轮廓程序化、护栏和标线过干净，不达最终美术。未运行 UE，实例成本与性能未验收。原山路参数不改。
- 原 V6c 地形顶点直接新增森林土色 mask；真实4个受影响地形FBX重导全部通过、与对应原 V6 tile 世界坐标逐点一致、513个共享边界点接缝0m，实际重导顶点颜色保留。只有对应 tile 替换候选，不能与原 tile 重叠加载。
复现（Blender，已有 V6c 与 SharedPlants V7 固定源 .blend）：
    P=Tools/Art/Miaofeng/V7
    blender -b <Miaofeng_V6c_Continuous_Mountain_Study.blend> -P "$P/Source/refine_upper_forest.py" -- <out> Tools/Art/Miaofeng/route/miaofeng.csv <RUSH_V7_CC0_Plant_Library_Fixed.blend>
    blender -b <out/Miaofeng_V7_UpperForest_Refined.blend> -P Tools/Art/export_candidate_groups.py -- miaofeng7 <out/fbx>
    blender -b -P Tools/Art/verify_candidate_groups.py -- <out/fbx>
    blender -b -P "$P/Source/verify_replacement_tiles.py" -- Tools/Art/Miaofeng/V6/fbx <out/fbx>
实际放置源数据见 forest_placements.json。天气仍使用原控制器，仅视觉，不添加驾驶物理。
