# 三亚 V3 两组度假酒店与海滩前景样板（局部，未发布）
以精确重导 21 FBX、297 椰树布置的 V2 锁定可编辑场景为基础，保留原 2500–4280m 1.78km 路段，不修改驾驶物理或路线。**不是完整 12km 地图。**
 
- 2705/2795m 两组原创度假酒店，修复旧侧墙灰盒：实际窗组、独立框架、阳台、栏杆、前场、入口遮棚、立体原创店名、花盆/长椅/造型玻璃。海边追加实际遮阳伞、躺椅几何。无真实酒店商标或测绘还原。 
- 对可见酒店墙面/人行道用已锁定真实 CC0 concrete/pavement 漫反射图与微表面 bump 叠入现有材质，保留原始 Wetness/SnowAmount graph。此版不是 UE 便携完整 PBR；UV/真实法线、反射与室内 still need acceptance。
- 30 个新增网格、30,266 三角面（导出清理前），最小新增顶点道路中心线距离16.26m。只证明局部布置静态几何，非 UE 碰撞。
- 实际固定 2700m 白天机位 V2→V3 比对，酒店空白端墙已出现独立窗组、阳台和海边遮阳设施，视觉辨识更好；但仍过于规则、大片草地、光照反射/远山、商业生活设施及细节不足。**不通过 AAA/量产质量。** 
- 原样板的四态天气实际在 V2 锁定场景证明，V3 新几何使用已有 weather 材质，尚未实际渲染 V3 夜雨雪，未运行 UE。
 
复现（仓库根目录，当前仅 Blender）：
 
    python3 Tools/Art/Sanya/fetch_textures.py Tools/Art/Sanya/V3/textures
    blender -b <Sanya_V2_Locked_WeatherReady.blend> -P Tools/Art/Sanya/V3/refine_resort.py -- <本地目录/sanya-v3>
 
来源 [三亚湾旅游介绍](https://www.visitsanya.com/zh/destination/%E4%B8%89%E4%BA%9A%E6%B9%BE)、[Poly Haven CC0](https://polyhaven.com/en/license)。纹理锁包含预备地图，实际这轮使用 concrete_wall_008、concrete_pavement_02 的漫反射作为底色及 micro bump，不声称未接入通道已实现。

3 组原创新增几何 FBX 实际独立导出并重导通过（两组酒店增补与一个海滨休闲组，旧几何不覆盖），米制模型坐标属于 V2 原场景2500m局部原点。FBX路径无绝对机器路径。UE 尚未集成，不把新增 FBX 或局部材质实验当作全路段完工。
