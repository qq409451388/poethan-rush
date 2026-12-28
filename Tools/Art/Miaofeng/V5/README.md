# 妙峰山 V5b：真实树模型衍生的植被 LOD 与路肩接缝修复（样板）
 
在精确锁定的 V3 41 组 FBX/10,450 布置上，放弃 V4c 仅堆小灌木而固定机位几乎不变的做法。此版仍仅 **1000–1280m 美术样板 + 原村落1365–1426m路肩修复**，未做全9.6km、未实机/最终验收。
 
## 可复现的专业树资产 LOD
 
- 使用实际 CC0 Poly Haven tree_small_02、pine_sapling_small 原始扫描/3D模型，原文件和包含的21个源文件总133.44 MB全量MD5/大小验证，树木原始形状、UV和贴图授权可追溯（trees/model_lock.json）。不是下载任意受保护游戏资产。
- 原宽叶源约206万三角面，三种松苗约12–14万三角面。利用连通岛与3D体素采样，保留实际源叶片/针叶纹理UV，枝干独立减面，两个阔叶变体和三种松苗各生成三层真正的几何LOD，保留UV0、Exposure及材质通道。第一版过于稀疏，实际独立树渲染拒收；第二版增加叶片覆盖并检查源模型与LOD对照。
- 15个实际LOD0/1/2 FBX全部独立重导通过，0退化面。近处阔叶约42.64万三角，LOD1约15.37万，LOD2约5.45万；松苗约8.05万/3.25万/1.14万。**近树LOD仍重，必须单独测性能与屏幕尺寸切换，不声称已经游戏性能达标。**
- 另以真正模型的漫反射/alpha正交离屏渲染两个方向，生成5个LOD3远景双交叉面（每组4三角），10张透明源模型衍生贴图和5组实际FBX重导通过。仅远距离候选，未接到UE视角选择、遮阴和LOD过渡，不是模型贴图作弊冒充玩家截图。
 
## 实际美术样板
 
- V5b按驾驶相机与原路距替换135个近处旧树布置、新增46个树布置（合计181，15/76/90个LOD0/1/2），保守世界AABB最小道路中心线净距7.91m、拒绝9个不安全布置。实际真实树叶形态、枝干与冠层更接近自然，绿色森林地表掩模可见，原车道11.6 m与驾驶逻辑不动。仍有显著裸坡、树种/层次、材质尺度、远山及单一视觉环境不足，不达成AAA。
- 原村落黑色路肩横向接缝增加真实竖面填补，固定机位前后实际图显示黑色裂缝被消除。填补侧向6.7m，位于原道路5.8m半宽以外，非改变行驶/碰撞规则。原村屋仍需独立造型/环境细节迭代。
- 实际审查源树、两版LOD样板、森林驾驶相机、村落修复结果；见 preview_receipt.json。FBX与PNG为真实源模型衍生资产，非AI生成图片。
 
## 构建
 
Blender 4.3.2 CPU，Python需NumPy与SciPy（云端实际验证有 numpy2.2.4/scipy1.15.3），已有实际FBX可独立使用，无需先装这两个库。源模型 FBX 下载不重复提交，树实际LOD FBX/生成的离屏alpha图片已按源锁导出。
 
    P=Tools/Art/Miaofeng
    python3 "$P/V4/fetch_scans.py" "$P/V5/trees"
    blender -b -P "$P/V5/build_tree_lods.py" -- <本地输出/tree_library>
    blender -b <输出/tree_library/Miaofeng_V5_Tree_LOD_Library.blend> -P "$P/V5/review_tree_lods.py" -- <本地输出/tree_library>
    blender -b <输出/tree_library/Miaofeng_V5_Tree_LOD_Library.blend> -P "$P/V5/build_impostors.py" -- <本地输出/impostors>
    blender -b <锁定V3天气场景.blend> -P "$P/V5/refine_forest.py" -- <本地输出/forest> <输出/tree_library/Miaofeng_V5_Tree_LOD_Library.blend>
    blender -b <输出/tree_library/Miaofeng_V5_Tree_LOD_Library.blend> -P "$P/V5/export_tree_library.py" -- <本地输出/tree_library/fbx>
    blender -b -P Tools/Art/verify_additive_candidate.py -- <本地输出/tree_library/fbx>
 
LOD alpha纹理、法线与粗糙度均源自CC0模型/真实模型渲染。天气参数保留为Blender语义，原材质复杂节点不能自动无损转成UE。此版不改正式赛道资源目录/存档，也未运行UE。
 
来源 [tree_small_02](https://polyhaven.com/a/tree_small_02)、[pine_sapling_small](https://polyhaven.com/a/pine_sapling_small)、[Poly Haven CC0](https://polyhaven.com/en/license)。

## GitHub 实际近景资产分件

两组约15MB的密集阔叶LOD0各以枝干+四个完整叶片岛FBX分件提交，10个分件全部实际重导通过；共享原点和单位、相加三角面与完整模型完全一致。合并源FBX留在独立交付包；见 combined_near_manifest.json。其他13组LOD0/1/2正常提交。分件仅为文件运输，不代表引擎内应该采用五个draw call；在正式导入流程中应合并。

V5c岩壁测试实图出现悬浮岩片、地面接合不自然，未通过视觉门槛，未进入本候选。

V5b 新森林场景实际任意时刻14:00雨及18:30雪两帧均已离屏渲染检查，见 auto_weather_receipt.json；落雪粒子、雨线及路面照明可见，远处光照偏黑、叶片积雪和湿润效果不足，仍待改进。
