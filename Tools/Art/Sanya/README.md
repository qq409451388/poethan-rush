# 三亚海岸：2500–4280 m 海岸资产样板 V2（未发布）
 
**1.78 km 视觉候选，不是全长 12 km 赛道。** 从原有 RUSH 三亚 ID 1 的 C++ 路径数学复现中心线、高度、曲率，不改驾驶参数、赛事或路线。道路宽 18 m。海岸、酒店、市场、码头、摩天轮为原创布置，不声称是三亚实测复原；仅按原地标站位与滨海空间参考制作。参考 [三亚湾旅游介绍](https://www.visitsanya.com/zh/destination/%E4%B8%89%E4%BA%9A%E6%B9%BE)。

## 重建和验证
 
使用 Blender 4.3.2。材质与天空共 32 个 CC0 图像源，见 textures/texture_lock.json；[Poly Haven 许可](https://polyhaven.com/en/license)。真实的图像纹理和 HDRI，非图片生成的街景。原创几何包括连续海岸线、海水和几何浪带、沙滩、七个酒店及其他建筑、椰树、海滨步道、栏杆、码头/市场/天桥/摩天轮、远景地势。6 种椰树原型含曲度树干和叶片几何，297 个布置项，非297个独立模型。

```sh
python3 Tools/Art/Sanya/fetch_textures.py Tools/Art/Sanya/textures
python3 Tools/Art/Miaofeng/export_course_data.py --project . --course sanya --output Tools/Art/Sanya/route/sanya.csv
blender -b -t 8 -P Tools/Art/Sanya/build_sanya.py -- "$PWD/outputs/sanya-study"
python3 Tools/Art/Sanya/relocate_fbx_paths.py "$PWD/outputs/sanya-study"
blender -b -t 2 -P Tools/Art/Sanya/verify_sanya.py -- "$PWD/outputs/sanya-study"
blender -b "$PWD/outputs/sanya-study/Sanya_2500_4280_Study.blend" -t 5 -P Tools/Art/Sanya/render_sanya.py -- "$PWD/outputs/sanya-study"
```
 
- 已检查 21 个实际 FBX 分组重新导入，三角面、材质槽、UV、Exposure 顶点颜色和零退化面。路幅最大误差 0.0000691 m；椰树根距中心线最小 17.60 m。参见 geometry_receipt.json / fbx_verification.json。
- FBX 不包含可直接在 UE 运作的 Blender 节点、真实海面 shader、HDRI 日夜控制和所有程序混合。需后续重新建立 UE 资源引用、画质/碰撞/性能验收。原始建模脚本可重复生成带打包材质的 .blend。
- 视觉验收：实际白天驾驶视角、码头、市场、摩天轮和鸟瞰已经生成。V2 的椰树、蓝色海水、多种酒店体量、路肩和步道建立了可识别的海滨空间，但从实际渲染看建筑仍偏灰盒，地面与草地大片均匀空白，远山过于光滑，店面、街道细节、真实天空材质过渡和环境光仍不足。**不通过写实美术门槛，不作为量产验收。** 
- 雨、雪、昼夜为初步 Blender 材质及灯光预览机制；雪景是虚构压力测试，不代表三亚常规天气。不改变驾驶物理。雨夜雪实机效果尚未验证。
- preview_receipt.json 只记录真正完成的 Blender 离线渲染文件摘要，不是 UE 游戏截图。无 UE 打包、可玩性、帧率和全图完成保证。下一轮优先改善海岸建成环境密度、酒店首层和 PBR，并验证真实引擎导入。

- 实际同机位雨、虚构雪、暮、夜图已生成并查看。雨天路面有湿面反射，但雨滴存在感低；雪覆盖偏均匀；暮色仍过亮且色温不足；夜景首次过暗且路灯未真实照明，故不通过天气美术验收。

- 夜间第二次实际渲染已将路灯与真实几何位置对齐，22 处预览路灯点及前灯的真实光斑可见，路面可读性有提升；建筑窗户、海岸氛围、灯头自身发光与间隔照明仍需优化。该夜景只证明局部离屏方案，不是全图实时灯光。

## 锁定模型编辑场景恢复（02:44）
 
原生成器重新生成的 geometry_receipt 数值一致。为保证最终编辑场景确实来自已提交的21组FBX而非不透明的重生成，使用 Miaofeng/reassemble_locked.py 对三亚同样逐组检验 SHA256、重导和 shader 重绑定；精确 6 原型/297 椰树布置条目（原CSV），见 locked_reassembly_receipt.json。
 
    blender -b <本地重生成的Sanya_2500_4280_Study.blend> -P Tools/Art/Miaofeng/reassemble_locked.py -- <仓库Tools/Art/Sanya绝对路径> <新的本地输出目录>
 
天空、真实纹理以及原始灯光/相机由生成器场景提供；FBX与布置CSV是几何权威。仍然未达到全图和 UE 视觉验收。

02:59 已对锁定重装场景实际渲染并逐一查看 9 张图（五个白天视角、雨、虚构雪、暮、带路灯和头灯的夜）；与原 V2 构型对齐，实际截图摘要见 locked_preview_receipt.json。高层酒店侧立面仍偏空白灰盒，临海人行道和度假空间空旷，夜间照明薄弱；不能量产或声称 UE 画质验收。
