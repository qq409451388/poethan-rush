# 三亚 V7 · Cycles 滨海真实局部深化候选
基础：实际可编辑三亚 V6b Final2，12 km 路线不改。几何重点 4770–5141 m、原有虚构 ParkResort 酒店候选（约4930 m，非真实具名物业）及主线照明底座；材质覆盖原场景使用的 57 份表面材质。并非测绘复刻、最终写实验收或 UE 游戏运行。

## 复现（Blender 4.3.2）
需要原 V6b Final2 .blend（上一版本完整包）与原 route/sanya.csv。原 V6b 已打包所有源植物和 CC0 图像；本版不需要额外联网获取纹理。
```sh
python Source/generate_maps.py Textures                    # 原创 RGB 车辙/裂缝/油渍图，沙滩脚印法线图
blender -b <original-V6b.blend> -P Source/produce_v7.py -- . route/sanya.csv
blender -b Sanya_V7_Cycles_Coastal_Study.blend -P Source/verify_v7.py -- . route/sanya.csv
blender -b Sanya_V7_Cycles_Coastal_Study.blend -P Source/export_v7_candidate_groups.py -- sanya7 FBX
blender -b -P Source/verify_candidate_groups.py -- FBX
# 使用带 OpenImageDenoise 的官方 Blender 4.3.2，保留相同焦距/相机变换、尺寸和样本数
blender -b <original-V6b.blend> -P Source/render_review.py -- ActualBlenderCaptures route/sanya.csv before 12 SY_V7_DriveReview,SY_V7_ShoreReview
blender -b Sanya_V7_Cycles_Coastal_Study.blend -P Source/render_review.py -- ActualBlenderCaptures route/sanya.csv after 12 SY_V7_DriveReview,SY_V7_ShoreReview
```
## 实施与测试
- Cycles CPU / AgX / AgX Medium High Contrast；Nishita 45°，太阳强度1.2（独立方向太阳，同步方向，避免太阳圆盘重复计算）、局部离岸有界体积雾 cube 密度0.003（1100×360×36m，中心2250,-120,14m）；真实 Mist pass 混合、轻 Glare、暗角。驾驶/岸边/建筑验收镜头 35mm，地面以上 1.2m。渲染组合效果用对照图验收，旧图不冒充新结果；相同机位、镜头、尺寸及样本数，V6b 使用其原照明，V7 使用新照明/材质及几何，属于综合艺术效果比较不是纯几何消融试验。首轮真实 .003 同质雾罩住道路，出现严重蓝白雾幕，实际目视拒绝并保留于 Rejected_HomogeneousFog；第二轮把同密度雾放至海面远处，在前景保留真实阳光。棕榈环纹首轮过于规整强烈，降为自然浅环保留实际源树皮。
- Noise→Roughness、Noise/Voronoi→真实 Bump，实际旧湿度/积雪控制保留；叶材 Principled / Translucent 0.30，透明 atlas 的原 alpha 放在混合后保证轮廓；Cycles 自身路径追踪阴影，地面/设施/叶材的 AO 节点连接至基色，玻璃、海水、泡沫不使用乘法 AO 以避免错误发黑；体积雾为 Principled Volume，不按表面材质要求处理。
- 自制 18m×72m 车辙/裂缝/油污 RGB 图、标线掉漆/灰尘/摩擦、Voronoi 路面凹凸。基于真实道路 UV 对齐，吹沙边缘遮罩；路肩 64 个排水篦子、374 处路缘石缝；新增 522 个实际灯柱底座、76 个绳栏底座。所有新增网格顶点距道路中心最小 9.11984m，未侵犯 18m 道路；三道路和原沙滩/地形/人行道网格坐标 hash 前后一致。
- 海面在原 4280–12000m 水网有真实 Ocean Modifier（Resolution 和 Viewport Resolution 16，Wave Scale 0.5），Geometry Nodes 仅沿原岸线和网格端点衰减原始高度；实际评估 54,054 顶点，最大波动约0.556m，零 XY 改变，12,007 岸线/外缘/端点变化 ≤0.00000036m。原近岸连接保留。原远海平面会切过实际波谷，已替换为 8m 网格远海衬底；按 12,586 个实际波谷面最低高度压低 17,422 处网格节点，保留原世界范围与边缘。保守验证最坏衬底高度 − 实际上层面的最低高度为 -0.01505m，无穿插；新水面和衬底需配对替换。原始水深颜色、雨天粗糙度保留，海水不积雪；增加细波纹。湿沙基色乘0.8，名义 roughness0.15 + 0.12–0.18 微差异，雨雪参数保留；高度+噪声驱动浅滩泡沫，沙纹及脚印法线为新原创图。
- 原六种棕榈原型确有独立弯度和不同树冠/叶片拓扑，不是仅一个模型改缩放；新增棕榈环纹、纤维噪波和透光。仍存在路侧远景植被分布稀疏/重复，未达到 GTA 级别。
- 虚构 ParkResort 现有实际窗网格定位 118 个深度 0.15m 的框、15 个有托架/格栅的空调、9 组 Juliet 护栏、5 个屋顶设备和 5 处有支撑遮阳棚；玻璃 IOR1.45、0.05 为粗糙度中心，墙面污迹。保护原墙体/其他建筑。
- 木纹实际方向纹理 + Bump 强度 .30，roughness 中心 .65；金属盐蚀/锈迹；12 把有真实曲布/支撑的躺椅、6 遮阳伞、3 救生圈站和3 个垃圾桶、78 贝壳、18 处海草。局部样板，不能推断完整海岸已达到此细节密度。
- 独立重开和递归节点链路检查通过 57 材质；所有新增 21 个网格对象无原生退化面。6 个候选 FBX 实际导出并独立重导，444,448 tris，几何/UV/颜色/材质槽/边界通过。海面 FBX 为 Ocean 和 Geometry Nodes 的静态 evaluated 快照，远海衬底是对应替换资源，仅供验证，它不是含动态 Ocean 的 UE 资产。程序化 Cycles 材质、体积和合成图仍在 .blend/source；FBX 不保证材质图可直接在 UE 中保真。未安装 UE5.9，无 UE 运行、碰撞/帧率或 Windows 试玩验收；没有修改驾驶物理或游戏版本。

## 自动时段 / 雨雪视觉
```sh
blender -b Sanya_V7_Cycles_Coastal_Study.blend -P Source/render_environment_v7.py -- --map sanya --hours 14.25 --weather rain --camera SY_V7_DriveReview --samples 12 --width 960 --threads 3 --output ActualBlenderCaptures/rain
```
新脚本从同名 Wetness/SnowAmount 节点驱动原视觉控制，支持 1.2m 新驾驶机位的真实灯光位置（头灯约0.57m）并保留新的场景 Mist 距离。默认晴日美术评审固定 45°，自动时段切换时太阳高度由实际时段决定。本轮实际天气复验按截图及回执为准，不把脚本本身视为实测通过。

## 本轮实际像素审查结果
最终 2 组固定机位 960×540 / 12 samples / OIDN 均成功渲染，哈希与机位变换、焦距等匹配。驾驶画面中重雾问题修复，路面出现裂缝等细节、灯柱底座及酒店局部外窗可见，仍较平坦干净；岸边近景新伞、木纹/棕榈浅环与实际波纹可见，绿植仍稀疏、整体仍非照片级。**局部美术改进有限，不判定最终写实合格**。不再把初版拒收雾图作为最终效果；实际图、拒收图以及哈希都在 ZIP。V7 天气图本轮尚未重新渲染，不以 V6b 旧图充当本版结果。
