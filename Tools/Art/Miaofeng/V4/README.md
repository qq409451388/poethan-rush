# 妙峰山 V4 / V4b / V4c：1000–1280 m 山壁美术实验
**视觉门槛未通过，不应量产、替换旧地图或直接装入正式赛道。**
以 V3 锁定重组的原 FBX 与 10,450 布置为基线，保持 11.6m 道路几何、驾驶/碰撞规则不变。

- V4：引入四组真实 CC0 Poly Haven scan 源（岩壁、苔石、蕨类、草），18 个下载文件逐一 MD5 和大小校验，28 个独立扫描子模型（其中实际使用子模型另见导出清单），沿实际锁定地形 BVH 落地 482 个实例，最小保守中心线净距 9.94m。不是下载受保护地图模型。 
- V4b：改变 terrain 混合纹理与原道路材质的局部磨损、轮迹及肩部，保留原 Wetness/SnowAmount 节点。
- V4c：按锁定道路距离/坡面法线为实际地形顶点写入 BankCover，尝试局部植被覆盖；另增 390 个原树原型的近岸灌木/下层植被实例、4 组近路岩面（根距最低13.05m，岩面保守中心线净距9.38m）。米制区域只1000–1280m。已有原始 41 FBX、10,450 实例不改。
- 实际固定相机四阶段均已完成并查看。V4/V4b/V4c 与 V3 对比：坡面略有层次/颜色/局部岩石，新增草蕨在驾驶相机中不显著，裸坡仍过多，部分岩石侧视像浮贴暗块。**明确判失败，不能以“扫描模型使用/数量增加”代替视觉质量。** 下一轮需重新设计植被覆盖的尺度、坡面结构和真实岩壁连接，不继续机械增量。
- V4c 可编辑中性 weather-ready .blend 已实际创建（新扫描材质加 Wetness/SnowAmount），但本轮仅 V4c 白天真实帧；锁定 V3 日/雨等证据独立。所有离屏显式标注，不是 UE 实机。
 
复现（本地 Blender 4.3.2）：
 
    P=Tools/Art/Miaofeng
    python3 "$P/V4/fetch_scans.py"
    blender -b <锁定V3原始场景.blend> -P "$P/V4/refine_cutbank.py" -- <本地输出/miaofeng-v4>
    blender -b <输出/miaofeng-v4/Miaofeng_V4_Cutbank.blend> -P "$P/V4/refine_terrain_shading.py" -- <本地输出/miaofeng-v4b>
    blender -b <输出/miaofeng-v4b/Miaofeng_V4b_Cutbank.blend> -P "$P/V4/vegetated_bank.py" -- <本地输出/miaofeng-v4c>
    RUSH_WEATHER_PREP_ONLY=1 blender -b <输出/miaofeng-v4c/Miaofeng_V4c_Cutbank.blend> -P "$P/render_miaofeng.py" -- <本地输出/miaofeng-v4c/weather-ready>
 
原 scan 源锁在 scans/model_lock.json：[Poly Haven CC0](https://polyhaven.com/en/license)，所有几何与贴图按合法公开模型下载，无实拍图挪作场景。实例数据/实际三角数见 scan_placements、bank_placements 和两份 geometry receipt。在 Blender 复原后生成新资产候选；引擎导入、碰撞、性能、昼夜/雨雪实时适配尚未验证。

实际参与布置的 22 个规范化 CC0 scan 原型独立 FBX 已导出并实际逐组重导（SHA256/UV/Exposure/三角面/无退化面；材质引用为文件名）。只有 FBX 与布置可重现实验，不进入运行时。BankCover 属于 terrain 场景属性，需通过 Blender 源重新计算，并非已写入原 V3 地形 FBX。新岩面/草/蕨/苔石 FBX 衍生自上面锁定的四套 CC0 模型，非自制扫描。
