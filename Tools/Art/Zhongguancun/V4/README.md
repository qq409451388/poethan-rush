# 中关村 V4→V5b：时代网络大厦周边 / 丹棱街高层深化样板（候选，未发布）

**本轮不宣称完整中关村地图或 GTA 级写实。** 以 0.1.14+D08.P08.G06.A05 和旧 V3 样板为基线。新独立建筑、真实 3D 几何和贴图、可复现建模源码与 FBX 验证均在本目录；原 V3 和旧赛道历史不覆盖。此处为非测绘构型研究；不使用实拍照片作建筑贴图、背景板、品牌商标或地图数据。
 
## 实际改进
 
- 时代网络大厦：参考公开楼宇照片，从旧蓝色连续玻璃带改为连续浅色瓷砖开洞墙体、真实退窗、窗框、分格、窗台、空调、屋顶红色楼名立体字、16 个原创底商的可读大字号招牌/门窗/室内/外摆。旧 V5a 过度凸出的孤立窗框已退回修正；V5b 清理新立体字退化面并实际重导通过。
- 远中悦来大厦：以公开相邻街景中米色高层、竖向窗带、层级收顶为参考，另建约 84m 非测绘高层样板，绝不声称实测楼高/投影或全量复刻；既有微软双楼、丹棱 SOHO、金融中心几何保留，部分 PBR 材质深化；中国电子大厦原版独立 FBX 保留。
- 27 个锁定 CC0 来源图像（实际 PBR/天空/反射/叶片）；建筑墙面、瓷砖、路面、石材和金属反光调整；新成熟树枝与 CC0 atlas 叶片、原创无品牌通用停车车辆/自行车、公交站、护栏、信号灯、井盖、地面细节和远景街墙。街景附属物、停车车、中央隔离栏与远景是 **离屏美术样板**，未作为竞速路线碰撞体提交，也不声称 UE 已导入这些预览道具。
- 真实固定机位 V3 / V4 / V5a / V5b 离屏 Blender 比对。V5b 更接近时代网络实际建筑白瓷砖与分离窗户特征，填充街道空洞、增加尺度参照。但仍有重复窗格、过于规整的街墙、室内暗、远景密度/真实路口几何不够、光照反射与植被仍有程序化观感。**视觉自检未达 AAA/量产/用户验收门槛。**
 
## 构建
在仓库根目录运行（Blender 4.3.2，CPU，未运行 Unreal）：

    base="$PWD/outputs/zgc-study"
    P=Tools/Art/Zhongguancun
    python3 "$P/V4/fetch_textures.py" "$P/V4/textures"
    blender -b -t 8 -P "$P/build_zhongguancun.py" -- "$base/base"
    blender -b "$base/base/zhongguancun_study.blend" -t 8 -P "$P/V4/build_v4.py" -- "$base/v4"
    blender -b "$base/v4/zhongguancun_study.blend" -t 8 -P "$P/V4/refine_v5.py" -- "$base/v5b"
    blender -b "$base/v5b/zhongguancun_study.blend" -t 6 -P "$P/V4/render_review.py" -- "$base/v5b" v5b
    blender -b "$base/v5b/zhongguancun_study.blend" -t 6 -P "$P/V4/render_weather.py" -- "$base/v5b"
    blender -b "$base/v5b/zhongguancun_study.blend" -t 2 -P "$P/V4/export_v5.py" -- "$base/v5b"
    blender -b -t 2 -P "$P/verify_heroes.py" -- "$base/v5b"
    blender -b "$base/v5b/zhongguancun_study.blend" -t 2 -P "$P/V4/material_recipe.py" -- "$base/v5b"
    blender -b -t 2 -P "$P/V4/inspect_cec.py" -- "$base/v5b"
    python3 "$P/V4/assemble_import_manifest.py" "$base/v5b"
    python3 Tests/zgc_v5_pipelinecheck.py

构建目录中原始 .blend 打包所有实际引用图像，导出 FBX 的材质图不能在 UE 自动重建全部 Blender 混合。新 FBX 去掉绝对工作区路径，纹理引用采用文件名；预览图不强制提交 git，preview_receipt.json 记录真正完成的离屏图及摘要。
 
## UE 仅候选
- 6 个 V5b 独立建筑 FBX 全部实际重导通过（含新增 远中悦来；UV0/Exposure/材质槽/三角面/米制边界），加上既有不变的中国电子大厦共 7 个可审查独立 FBX。import_manifest.json 中保守世界 AABB 道路走廊净距 22.55–57.48m，互相无 AABB 重叠；只证明静态布置几何，并非引擎碰撞/真实交通/实测站位。
- preflight_v5.py 校验 7 个 FBX SHA、54 个材质槽 recipe 及实际英雄楼使用 6 个 CC0 PBR 通道文件；import_v5.py 在单独资源路径 /Game/ZhongguancunPreviewV5 生成可审查的基础 PBR (Diffuse/Normal/ARM，GL 法线翻转 G)、玻璃、Wetness/SnowAmount 视觉参数。原 CEC 未重建，部分槽仍用旧色样。图是**近似可移植配方**，不是 Blender 完整图烘焙，也无 UE shader 编译证明。
- 只在隔离 UE 工程显式设 ZGC_V5_STAGE=1 后以 UnrealEditor-Cmd/PythonScriptPlugin 执行 import_v5.py；所有纹理和 FBX 哈希预检后才写入新资源路径，不覆盖旧资源，失败时需检查日志。启动 -RushZgcArtV5 才尝试 7 个 V5 网格；缺任何网格/自有材质便退回旧 V3 候选。有效 V5 直接保留导入材质，不再用 RushPaint 纯色色样覆盖。正常 V3 和其它赛道不变。**仅源码级接入候选，未实机编译、导入/驾驶或验证实时性能。**
- 当前 UE 材质参数仅人工视觉调节，尚未接入现有运行时昼夜雨雪系统；Blender 另有环境四态真实预览机制。中央隔离栏和停车车不进入赛道，不修改车辆物理、计时或正式记录。
- 8 套现有无引擎 C++ 回归通过；V5 静态 preflight/lot 生成/opt-in fallback 检查通过，不能代替 UE 5.9 编译和实机渲染。
 
参考： [时代网络大厦公开楼宇图片](https://www.jinglou8.com/bjxzl/?74.html)，[远中悦来公开街景](https://www.xzlsd.com/office_detail/471.html)，[人大高礼研究院微软大厦公开照片](https://gaoli.ruc.edu.cn/glxw/index.htm)，[Poly Haven CC0 许可](https://polyhaven.com/en/license)；UE graph 学习自项目既有 ArtSource/Zhongjie/material_library.py 与 climate.py（不复用被退出赛道布局）。
 
## 四态天气真实离屏检查（02:50）
 
同一驾驶相机的白天、雨、雪、夜四图均已实际渲染并逐图查看。雨天路面湿润与反射、雪条件下路肩和人行道积雪且车道中心保留可读标识、夜间真实路灯/店内/车头灯光及局部办公窗户发光已出现；但阴雨天空层次、雪遮蔽、夜间道路远处照明、真实建筑玻璃、CPU低采样噪点等仍不达标。该证据仅限 Blender 离屏；UE 中未实现/验证连续环境切换，也未改变驾驶物理。
 
任意时刻离屏流水线：Tools/Art/render_environment.py + environment_state.py 对指定时间（可任意小数小时）、纬度近似、雨/雪强度连续求太阳、天光、月光和灯具强度，并控制可编辑模型 Wetness/SnowAmount 节点。实际连续数学检查覆盖 2 个纬度×4 个气候状态×1441 分钟样本；实际渲染 05:30 / 14:15 / 19:45 三个任意时刻中关村帧均已查看，日出、日间、夜间环境及真实灯光响应可见。低采样 768×432 有明显噪声，三张样本证明离屏任意时刻参数化，不代替连续动画或 UE 实机。可复现：
 
    blender -b <Zhongguancun_WeatherReady.blend> -P Tools/Art/render_environment.py -- --map zgc --hours 5.5,14.25,19.75 --weather clear --output <本地目录> --samples 24 --width 768 --threads 3
    python3 Tests/environment_preview_check.py
 
该工具也提供妙峰山/三亚的地图相机与天气节点入口；中关村三时态已实际运行，另两地图的任意时刻工具仍需真实渲染验证。各地图原先独立四态工具证据保持原样。
