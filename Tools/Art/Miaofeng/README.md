# 妙峰山山路：800–1900 m 地形与森林样板 V3（未发布）

**1.1 km 视觉候选，不是整张 9.6 km 地图。** 使用 RUSH 0.1.14+D08.P08.G06.A05 原有妙峰山 ID 2 的真实运行时曲率、高度、航向与中心线，未修改驾驶参数或路线。局部米制原点为原赛道站位800 m。本作的山体、村落与植被为原创游戏布置，并非真实妙峰山测绘。道路宽 11.6 m 与原有 5.8 m 半宽一致。

## 可复现工艺

使用 Blender 4.3.2（CPU，无 Unreal）。锁定 26 个来自 [Poly Haven CC0](https://polyhaven.com/en/license) 的原始纹理图（岩面、草地、干净/旧沥青、阔叶/松针与树皮图集等）；纹理来源与 MD5/字节数见 `textures/texture_lock.json`。树冠、树干、岩石、护栏、村屋、道路和地形全部为本次原创几何；未下载第三方树网格。参考图片只用于视觉判断，不进入模型或贴图。

```sh
python3 Tools/Art/Miaofeng/fetch_textures.py Tools/Art/Miaofeng/textures
python3 Tools/Art/Miaofeng/export_course_data.py --project . --course miaofeng --output Tools/Art/Miaofeng/route/miaofeng.csv
blender -b -t 8 -P Tools/Art/Miaofeng/build_miaofeng.py -- "$PWD/outputs/miaofeng-study"
python3 Tools/Art/Miaofeng/relocate_fbx_paths.py "$PWD/outputs/miaofeng-study"
blender -b -t 2 -P Tools/Art/Miaofeng/verify_miaofeng.py -- "$PWD/outputs/miaofeng-study"
blender -b "$PWD/outputs/miaofeng-study/Miaofeng_800_1900_Study.blend" -t 8 -P Tools/Art/Miaofeng/render_miaofeng.py -- "$PWD/outputs/miaofeng-study"
```

1. 从项目 C++ 无引擎测试中的真实路径数学编译生成 CSV（源站位 CSV 精确重建验证）。
2. 采用近景 1.5m 网格及分块远景山体，按原赛道最近投影开挖路基。山侧岩层、谷侧落差、局部排水与挡土墙、村落平台及三维 W-Beam 护栏。
3. 12 个独立阔叶/松树近中景原型，按材质/原型实例化 10,450 个树木及灌木布置项，实际数量不是独立唯一模型。局部森林种群、季节色、树高、倾斜、角度、比例变化；位置见 CSV。此数量和面数需避免盲目直接导入 UE，需实例剔除、LOD/Nanite 与性能验证。
4. 真实纹理色图、ARM、法线、位移，Blender 节点着色；模型 UV、材质槽与 Exposure 顶点颜色。FBX 不含可直接运行的 Blender shader，也不烘焙所有 PBR 混合、三向投影及 alpha；UE 应复用项目的材质管线，正确重建引用。源 .blend 打包图像，FBX 源文件可重导。路径移位脚本仅改固定长度的 FBX 源文件字符串；移位后重导测试。
5. 雨雪材质控件：湿色/湿粗糙、基于法线/噪声的积雪、雪对车道中心衰减，预览几何雨雪粒子、独立晚间灯光。所有为 Blender 视觉机制，不改车辆抓地，不承诺 UE 天气。Exposure 是朝向和局部高度近似，不是真实遮挡射线。

## 验证和真实视觉审查

- 52 个地形块、41 个独立 FBX 导出组；全部重新导入核对网格、三角面、UV0、Exposure、材质槽及零退化面（见 `fbx_verification.json`）。检查 1,105 个道路采样点均无地形穿透，最低余量约 0.174 m。岩石每组最低点穿入解析地形至少 0.63 m，避免 V2 明显悬空；植被根至中心线最短距离 9.73 m。仅几何检查，非 UE 碰撞或性能测试。
- 实际 Blender 日间三处视角、鸟瞰与雨景已生成。V3 比 V1 改善重复裂缝、悬空石、村屋遮挡、纹理和植被；仍不达到写实美术验收，山壁露土过多、植被构型重复、远处体量简化、村屋差异和路肩衔接不足。雨粒子为真实预览网格但过于醒目，湿面缺真实环境反射。无 UE 游戏截图、无完整地图、无实时帧率保证。
- 待实机的独立验证项：原路径站位/切线、UE 坡面材质投影、地形/路面接缝、树实例资源与远端剔除、山体森林覆盖率、真实日夜雨雪与实际驾驶回归。
- 参考：[北京旅游网妙峰山盘山公路](https://www.visitbeijing.com.cn/article/47QlOAgXRYn)、[门头沟政府骑行路线](https://www.bjmtg.gov.cn/mtg11J205/bmdt52/202409/8bfb3565e5dd4393af8d5b5b132d7f0d.shtml)、[北京日报景区道路照片](https://xinwen.bjd.com.cn/content/s662dbb6ae4b0181b998bcb52.html)。

- 雪景实际渲染覆盖山坡和树冠，路面中心仍可辨认，但近景雪粒过大；夜景实际渲染过暗、头灯照明范围不够，均不通过视觉验收。后续应修正真实渲染而不是仅检查参数开关。
 
## 可重复组装锁定资产（02:42）
 
重新从生成器构建曾出现 10,504 而非已提交的 10,450 植被布置条目；不把重生成结果冒充原版。现以已提交 41 组实际 FBX 的 SHA256 和 vegetation_placements.csv 为权威，逐组重导并重新绑定原 Blender shader，按原 CSV 精确重装 12 个树原型及 10,450 布置项。成功生成可编辑锁定场景，证据 locked_reassembly_receipt.json。旧生成器仍可用于派生新资产；锁定版本复原使用：
 
    blender -b <本地重生成的Miaofeng_800_1900_Study.blend> -P Tools/Art/Miaofeng/reassemble_locked.py -- <仓库Tools/Art/Miaofeng绝对路径> <新的本地输出目录>
 
此步骤验证实际几何/UV/Exposure/材质槽、引用组和布置CSV，不冒充 Unreal 导入。之后使用 render_miaofeng.py 对锁定场景进行实际渲染，而非只验证参数。

03:17 已完成锁定 V3 的全部 7 张实际离屏图并查看：三个驾驶视角、鸟瞰、雨、雪、改良双头灯夜图。夜图实际路面/近侧护栏和反光提示可读，远景仍很暗；雨图降低了粒子粗度，雪粒更小、覆盖方向有区分。依然不能作为 UE 实机或 AAA 视觉验收，村落黑色路肩接缝/大面积裸坡等未通过。对应真实截图摘要位于 locked_preview_receipt.json。
