# 妙峰山 V7b 山脊轮廓修正（真实 Blender 候选）
V7 新上部森林局部样板第二机位真实离屏看见远山锯齿。以实际 Blender 相机射线定位场景米坐标约(1950,475)，该坡距原道路130m以上；仅局部远坡变形渐消，6m网格2818点实际高度变化（最大14.558m），道路70m以内所有地形点保持原高度。全9.6km原道路网格 SHA 不变；全路实际地形BVH 48005条射线最小地面净距仍0.173646m；339新森林实例及63既有实例按实际新地面重新落地。
 
实际5块替换地形 FBX 均独立重导，世界坐标与最终真正的 Blender 网格一致；内部641共享边界点接缝0m、相邻未替换原V6c边界1029点也接缝0m，ForestCover、MF_V7_ForestShade 和 MF_V7b_RidgeRepair 实际顶点色均保留。它们是5块对应 V6 地形的候选替换，不是额外叠放，旧 V7 四块候选保留历史不混用。仍未 UE 实机和最终写实验收。
 
复现：
    P=Tools/Art/Miaofeng/V7b
    blender -b <Miaofeng_V7_UpperForest_Refined.blend> -P "$P/Source/diagnose_ridge.py"
    blender -b <Miaofeng_V7_UpperForest_Refined.blend> -P "$P/Source/repair_distant_ridge.py" -- <out> Tools/Art/Miaofeng/route/miaofeng.csv <V7原产物目录>
    blender -b <out/Miaofeng_V7b_UpperForest_Refined.blend> -P Tools/Art/export_candidate_groups.py -- miaofeng7b <out/fbx>
    blender -b -P Tools/Art/verify_candidate_groups.py -- <out/fbx>
    blender -b <out/Miaofeng_V7b_UpperForest_Refined.blend> -P "$P/Source/verify_ridge_replacement_tiles.py" -- Tools/Art/Miaofeng/V6/fbx <out/fbx>
    blender -b <out/Miaofeng_V7b_UpperForest_Refined.blend> -P "$P/Source/render_ridge_final.py" -- <out>

实际 V7b 两固定机位及 14:15 雨、18:30 雪已离屏渲染复核。远坡锯齿减弱；近远植被密度不均匀，坡面和路面仍偏简单，雨雪有颗粒与反射不足；不视为最终美术验收。雨雪纯视觉，不包含驾驶物理。实际截图 SHA 见 preview_receipt.json 和 auto_weather_receipt.json。
