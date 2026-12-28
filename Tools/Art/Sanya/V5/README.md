# 三亚 V5b 12km路线全长地形与海岸支撑（真实 Blender 候选）
V4b 原2500–4280m的1.78km样板保留，按实际游戏已有完整12km路线CSV补足0–2500m、4280–12000m原18m宽道路和两侧海岸几何，非真实三亚地理测绘或完整游戏美术。驾驶、碰撞、版本和正式赛道不改。
 
- 两段真实道路几何、中央/车道/边缘标线、路肩、海滨步道，拼接原样板。全12,001米制采样点×5横向实际BVH射线60,005次、无缺失，最大高差0.00000287m；6个准确网格边界的数值重试使用临近1cm内点，真实两网格共同端点误差<0.00015m，见 road_continuity_receipt.json。不是UE实机碰撞证明。
- 两段新增真实干湿沙滩、海岸浅水/浪花/沙地和陆侧地形共286,936三角面，连续海平面与原样板衔接。五处原创山脊岛屿模型，修改原远山岩/草质感而非实景山脉复刻。新增6个独立原创酒店候选和9个休闲膜亭，实际道路中心AABB净距均>14m，地面锚点来自实际现有/新增网格射线。另12个原英雄样板区域花坛、444路灯及公共道具。
- 5,220个实际源/原创植被实例（不是独立模型数量），使用 SharedPlants V7 已验证的真实CC0海岛树、花草、灌木及茎叶正确配对Pachira，保留已有6个原创棕榈模型；所有新植被AABB最小道路中心线净距10.7088m，拒绝162个不安全/水中/楼体冲突位置。另两种已公开CC0棕榈GLB实际离屏试验叶片过于风格化，未选用。未调用模型生成器。
- 21组实际新增FBX均独立重导通过，保留单位、局部原点、材质槽、UV、Exposure，零退化面。场景中的实例化植物/原样板及原远山修改保存在完整可编辑文件，源路线/现有历史场景不覆盖。
- 实际8张沿海路线不同白天机位与局部花坛图；全长道路和海岸已能离屏查看，新增酒店/膜亭是真实三维几何，不是背景图。但酒店幕墙/路边空旷、植被大面积稀疏、灯光反射和远山仍不达到GTA6级，花坛部分植物细根未表现充分，艺术未验收；不能冒充完整真实三亚城市/最终地图或UE实机。
 
复现（仓库根，已有V4b可编辑场景及SharedPlants V7修复库）：
    P=Tools/Art/Sanya/V5
    blender -b <Sanya_V4b_Bay_Study.blend> -P "$P/extend_coast.py" -- <out> Tools/Art/Sanya/route/sanya.csv <RUSH_V7_CC0_Plant_Library_Fixed.blend>
    blender -b <out/Sanya_V5_Continuous_Coast_Study.blend> -P "$P/verify_full_coast_road.py" -- Tools/Art/Sanya/route/sanya.csv <out/road_continuity_receipt.json>
    blender -b <out/Sanya_V5_Continuous_Coast_Study.blend> -P Tools/Art/export_candidate_groups.py -- sanya5 <out/fbx>
    blender -b -P Tools/Art/verify_candidate_groups.py -- <out/fbx>
 
已有源纹理锁/CC0来自V2/V3，使用原始真实网格与真实源模型衍生库。未运行 UE5.9，未进行实时性能、着色器和实际赛车驾驶测试。没有版本号升级，不改主分支。

实际新增环境测试：19:45 晴夜、17:15 雨天（960×540/24spp）已离屏渲染和目视核验，见 auto_weather_receipt.json；夜间建筑灯光与光雾仍不足。可任意小时和天气复用渲染器，但不是连续实机验证。
