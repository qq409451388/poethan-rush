# 素材来源与署名

## BMW M4 Competition M Package

© [𝙎𝙍𝙏 𝙋𝙚𝙧𝙛𝙤𝙢𝙖𝙣𝙘𝙚™](https://sketchfab.com/TheRealSRT) · [原作](https://sketchfab.com/3d-models/bmw-m4-competition-m-package-5c0a2dafb1ad408d9fc9eeef9aee531b) · [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/)

项目采用 [lukaizj/car-mod-saas 的网页优化版本](https://github.com/lukaizj/car-mod-saas/blob/main/public/models/ATTRIBUTION.md)。`m4.glb` 是项目最初使用的输入文件，保留了原作者、原作地址和许可元数据。原始输入的 SHA-256 为 `1a072ff0aee180b1c13d60c0ae47c93e7c151240c532b60101449a651531b3e1`。

RUSH 将压缩网格解包为 `m4-desktop.glb`，修正比例、姿态、表面法线、轮心与材质分组，拆分车身和四轮，增加 RUSH 号牌并重制车漆、灯光与车轮动画。`UECheck/*.fbx`、主工程 `Content/M4` 和 `Source/Rush/Trim04.inl` 的车身浮雕数据均源自该模型。分发这些模型及其修改版时请保留作者署名、来源、许可链接及修改说明。商标归各自所有者。此处署名不代表汽车品牌或模型作者认可或赞助本项目。

## 解码器

`package/examples/jsm/libs/meshopt_decoder.module.js` 来自 three.js 0.160.1，保留了 meshoptimizer 的版权声明。见 [meshoptimizer 的 MIT 许可](package/examples/jsm/libs/LICENSE.meshoptimizer) 和 [three.js 的 MIT 许可](package/LICENSE)。

## 贴图与音效

天空、沥青路面、树冠、树枝、棕榈叶和建筑立面等 PNG 由 ImageGen 生成。发动机、风噪、轮胎音效由 Sound 生成，经过循环剪辑，游戏中随车速和转速混音。上方的车模许可只涉及相关车模素材。

RUSH uses Unreal® Engine. Unreal® is a trademark or registered trademark of Epic Games, Inc. in the United States of America and elsewhere.

Unreal® Engine, Copyright 1998 – 2026, Epic Games, Inc. All rights reserved.

## 沈阳中街 G02 / A02

[Poly Haven CC0](https://polyhaven.com/license)。全部源文件、作者、原始尺寸、校验值见 [sources.json](Zhongjie/sources.json)。本轮追加的素材如下。

| 素材 | 作者 | 处理 |
|---|---|---|
| [Asphalt 02](https://polyhaven.com/a/asphalt_02) | Rob Tuytel | 裂纹扫描，按车辙、路肩与修补掩码和 04、05 混合 |
| [Tree Small 02](https://polyhaven.com/a/tree_small_02) | Rico Cilliers | 分离树干、枝、叶材质，叶片透明掩码和双面透光。用于小型绿化树形参考及实景实例，无沈阳本地树种鉴定 |
| [Chinese Armchair](https://polyhaven.com/a/chinese_armchair) | Kirill Sannikov | 保留 FBX 比例和 UV，绑定木质扫描 |
| [Planter Box 02](https://polyhaven.com/a/planter_box_02) | James Ray Cock | 重绑表面，另做内部基质和丛生草 |
| [Fire Hydrant](https://polyhaven.com/a/fire_hydrant) | Gonçalo Felício | 从双样本 FBX 选取一组完整栓体、栓帽和链条，沿用原 UV |

[商务部中街立面修缮记录](https://ltfzs.mofcom.gov.cn/bxjgzyts/dfdt/art/2020/art_653d7aa0bce14828aecec884f48f5a1b.html)和[国际在线辽宁中街报道](https://ln.cri.cn/2021-05-06/5780d56a-fe4a-2072-1d2e-13db92b4a491.html)仅用于理解老字号、不同年代建筑和商业街肌理。没有导入报道照片、地图或第三方建筑模型。沿街字号、店面、橱窗、挑檐、窗廊、排水和街区布局由项目脚本制作。竖招沿用项目已有 Noto Sans SC 字形。

## 沈阳中街 G03 / A03 候选

以 c838939 的 [Poly Haven CC0 锁定清单](Zhongjie/sources.json)为源版本，沿用扫描的颜色、DX 法线、ARM、HDRI、树木与街具。未新增外部模型下载或照片贴片。原始文件哈希由 `fetch.py` 和 `verify.py` 核对。自制模块版本为本分支提交，按 [重建说明](../Docs/Zhongjie-G03.md) 导出。

- `courts.py` 定义六栋独立剖面、楼板、幕墙、楼梯、雨棚、路边服务设施和屋面，复用 `frontage.py` 自制拱券、木廊、凸窗和项目已有字号。
- `shops.py` 和 `pavement.py` 制作店内商品、装订机、布架、阅读桌、相机、表柜、影院柜台、过街设施、书箱、静置自行车和布车。自行车没有运动、交通或碰撞逻辑。
- `model.py` 的垂枝树为原创几何，使用原有树皮扫描。地面和建筑扫描仍按米制 UV 采样。
