# 中关村 V7c 8.6km 道路地形/分区景观样板（离屏候选）
在 V6 的确切路线和九个参考楼宇真实模型装配基础上，不更改路线原始CSV、驾驶、碰撞、存档、版本。不是测绘北京、更不等于全地图精细美术完成。V6始牌楼和时代网络附近两段街区保留。
 
- 全8.6km生成真实4m网格地形（440,856顶点、439,527四边面），特别修复6400m下沉段旧整块地面会遮蔽道路的风险。全程每米×横向五点真实BVH地形射线43,005次，距离原道路最小0.45676m。旧占位地面仅在新候选BLEND替换。
- 30块真实地形FBX共享原始顶点，实际每块独立重导后验证440,856唯一网格点、5,928共享边界点，最大重导高差0.0m。每块局部原点与游戏局部米制转换见 fbx/terrain_tile_layout.json 和 manifest，真实贴图UV和TerrainMix保留。这些是离屏拓扑/边界证据，不是UE世界分区或碰撞性能证明。
- 两段实际高架原始坡道3520–4445m、5240–5805m的结构模型（梁、支柱、底板、栏杆）及6250–6660m下沉段真实挡墙、栏杆、基座和接缝，新增公园水体、滨水步道/原创建筑园亭、11处原创非命名建筑，分校园街区/湖畔林荫/城市外围立交。地形和建筑仍不足以真实还原北京，不标注为实际高校或公园。11处新楼均AABB道路净距>15m；其余之前9公司楼不动。
- V7b初版空旷/土色拒收。V7c使用共享库实际成熟树/草灌/花卉源模型，665棵替换、3,721个新增或替换实例，保守新植被最小AABB道路中心净距10.8356m，拒绝471个潜在冲突。地面绿化和桥梁/树冠在实际同机位改善；仍显单薄重复，远景硬，湖岸缺生态层、物理反射、真实城景与完整建筑覆盖。拒绝最终AAA美术，不大量生产泛化灰盒当成验收。
- 51个完整/分件实际FBX均独立重导通过、1,255,652三角面、零退化面、边界/UV/材质槽验证。原公司九个V6英雄楼另在V6；植被实例共享源网格，不把几千实例称独立不同模型。V7新增场景仅在Blender候选，未加入UE工程。静态几何、FBX、实际离屏图不证明适合高速度实时驾驶。
 
复现：需要V6天气可编辑路线BLEND、既有Route/route.csv、MF V5树库及SharedPlants V7修复后的真实源衍生库。下载 textures/texture_lock.json 对应真实CC0 leafy_grass/rocky_terrain六图并校验。
    P=Tools/Art/Zhongguancun/V7
    blender -b <V6_Route.blend> -P "$P/build_route_landscape.py" -- <v7b> Tools/Art/Zhongguancun/Route/route.csv "$P/textures" <Miaofeng_Tree_Library.blend>
    blender -b <v7b/ZGC_V7_GradeAware_Route_Study.blend> -P "$P/refine_landscape.py" -- <v7c> Tools/Art/Zhongguancun/Route/route.csv <RUSH_V7_CC0_Plant_Library_Fixed.blend> <v7b>
    blender -b <v7c/ZGC_V7c_Landscaped_Route_Study.blend> -P Tools/Art/export_candidate_groups.py -- zgc7 <fbx>
    blender -b -P Tools/Art/verify_candidate_groups.py -- <fbx>
    blender -b -P "$P/verify_terrain_seams.py" -- <fbx>
 
真实已渲染8个白天路线站位/空中机位，详见 preview_receipt.json。源纹理CC0，https://polyhaven.com/en/license。不提交本地outputs、不改main，无UE运行证明。
