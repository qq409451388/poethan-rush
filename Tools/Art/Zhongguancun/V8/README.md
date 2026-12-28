# 中关村 V8b：公司周边局部美术深化（真实候选，非游戏发布）
以 V7c 全长可编辑中关村路线为基础，重点 7790–8380m 公司楼群。真实北京楼体仅作公开外部参考的原创近似，并非实测或完整现状；门店内部、街道设施、花坛、横道均为原创情境研究。未达到最终写实标准，UE5.9 未运行。

## 实物资产与验证
- 海兴、长远天地 V8 独立模型保留 V6 外轮廓、尺度、位置，剖开原封闭首层裙楼内部，真实门窗、柱间、展柜、座椅、接待台、室内照明；海兴 144 组裙楼高层窗改为真实开口、玻璃及中梃内退，保留其余楼体；原 V6 模型不覆盖。
- 实际完整 V8b 场景替换上述两楼，其他7个命名楼的网格和矩阵原样保留，原道路网格 SHA 不变。前后两楼实际世界 AABB 最大变化见 company_v8b_receipt.json。V8局部道路2955条实际射线全通，真实横道与路面偏差约0.015m，不修改游戏碰撞或规则。垂直路缘与真实凸起盲道共1150块（实际数值见 receipt）。
- 6个真实 CC0 原型：有背长凳（源为分件装配，原始悬空部件拒用后实际接合修复）、垃圾桶两款、咖啡桌椅、盆栽、井盖。源 52 文件 86,992,315 B MD5 锁定，参考家具来源见 furniture_source_lock.json。源旧式路灯虽真实渲染，风格与现代街区不符，未放置或发布；盆栽土层136个重复索引三角面经独立重导定位后仅删除重复面。
- 32个已有街树实例改用真正几何成熟阔叶树冠（CC0形态代理，不是本地物种测绘），新增实际树池、花坛、长凳和细节源模型，位置/原始路线净距、拒绝穿插及孤立盆栽剔除有证据。
- 14独立实际 FBX（2楼、6场景组、6真实道具），均独立Blender重导、原点、网格、UV、材质槽、零退化面及SHA核验。实际 V8b 的玻璃反射、路面材质、入口/路缘改变，都是 Blender 实际渲染；不能凭截图证明 UE 可玩或3A美术。

## 可复现
1. 用私有完整 V7c 场景和 V6 独立楼模库、原 Route CSV 复现。Source/fetch_furniture.py 下载实际 CC0 lock 源；在 Blender 中依次 build_furniture_library.py、repair_bench.py、fix_plant_geometry.py、remove_duplicate_dirt.py。复现参数在各脚本入口。Source/refine_company_corridor.py 在 V7c 真实全路线场景创建 V8；Source/refine_adjacent_lobbies.py 在 V6 相邻楼库上重建裙楼，另传入 V8 真实场景补齐源材质；Source/recess_haixing_podium.py 修正海兴裙楼窗；Source/assemble_v8b_corridor.py 使用 V8 场景、原 Route CSV、V6 route_placement_receipt、修正两楼库、修正家具库及 V8 产物工作目录产生最终可编辑候选。
2. Tools/Art/export_candidate_groups.py 的 props8、zgc8hero、zgc8 三模式及 verify_candidate_groups.py 实际 FBX 重导。FBX 单物体/多物体按同一局部pivot保存；preview_placements.json 为真实 Blender 世界米制坐标的接入资料，不自动放置。
3. Source/build_preview_manifest.py 汇总已经证实的 FBX 与锁定 PBR 源纹理。UE近似材质是便携数据，不声称逐节点等效 Blender；未下载保护照片做场景背景。
 
## UE5.9 编辑器候选（云端未运行）
- 仓库中 V6 九楼、原路线接入仍为可选源码候选，V8 工程不修改正式赛道，不改版本。正常赛道选择已移除长安街和中街，历史资源保留。
- 若想在独立本地工程检验 V8 资产导入：从仓库根运行 python Tools/Art/Zhongguancun/V8/fetch_preview_textures.py（44张原始CC0纹理锁）；python Tools/Art/Zhongguancun/V8/preflight_v8.py（实际预检通过）；使用本机 UE Python 在 isolated checkout 设 ZGC_V8_STAGE=1 后执行 import_v8_preview.py。候选只向 /Game/ZhongguancunPreviewV8 作无覆盖导入，严格验证实际厘米 AABB、三角数以及材质槽，不自动替换现有场景或改变版本、比赛记录及碰撞。导入 API 未经 UE5.9 运行验证，失败应看 Saved/ZGCPreviewV8.json。
- preview_placements.json 仅供后续作者验证轴向和米到厘米坐标后使用。V6 的启动参数 -RushZgcArtV6 仍需本机实际日志 RUSH Zhongguancun V6 PBR candidate meshes 9/9；缺失任何模型/材质可能回退旧预览。V8 资产导入成功也不证明 V7 全长景观或 V8 新布局已进入游戏。以下所有图标注实际 Blender 离屏。
