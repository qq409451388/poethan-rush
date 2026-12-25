# 中街三店 · 全天候候选

从 a5c5314 的 0.1.13+D08.P08.G05.A04 继续。在 DefaultGame.ini 中使用 0.1.14+D08.P08.G06.A05 隔离本轮构建和产出。仅限沈阳极致档。D08、P08、HUD、驾驶计时和赛道碰撞规则不变。候选仍需审核，共面、时序、雨雪、性能和用户体验分别判定。

## 三个制作单元

| 资产 ID | 地块和临街关系 | 设计与建模复核 |
|---|---|---|
| sy.zhongjie.mingyuan | 2，4261 m，19 m 面宽 | 沿用扫描套件、八角塔和双层书架。阳台石栏连成一体，处理抹灰交界。橱窗印刷品共用独立墨色图集。 |
| sy.zhongjie.fushun | 3，4283 m，21 m 面宽 | 双层木廊、起翘屋脊、瓦垄、榫架和短靠背橱架。人台按腰、肩和裙摆椭圆截面放样，里侧镜面折角。二楼为裁衣台、悬挂布样和压布杆。 |
| sy.zhongjie.shengjing | 4，4312 m，30 m 面宽 | 侧楼梯塔、北向天窗、钢托拱券和双层摄影棚。首层设无缝背景、折箱相机和反光伞，楼上有悬挂式柔光布、背景纸卷和折叠反光板。 |

[日间转角与沿街木檐](https://commons.wikimedia.org/wiki/File:Zhongjie_5.jpg)和[夜间街景](https://commons.wikimedia.org/wiki/File:Zhongjie_2.jpg)仅供审查。以沿街檐线、窄开间、转角高差、内退商铺和橱窗局部亮度为参照。店名、布景和尺寸是原创设定。下载源、作者和 CC0 许可见 [来源记录](../ArtSource/ATTRIBUTION.md) 及两份 JSON 锁。保留源站许可记录，禁止把未授权照片制成贴图。

## 文件与重建

沿用 [A04 的隔离环境和两个技能库固定提交](Mingyuan.md)。生产使用 Python 3.11 + bpy 4.3.0，审查使用独立 bpy 5.3.1 和 Pillow。两者之间只传递 .blend、FBX 及报告。UE5.9 负责实机材质与光照。旧版全街重建会写回 Content，单体迭代使用以下隔离命令。选择尚未使用的 job 和 out，禁止在旧归档上重复运行。

```sh
src=ArtSource/Zhongjie
job=Saved/review-trio
out=outputs/0.1.14
prod=Saved/Zhongjie/env/bin/python
review=Saved/G05/lab/review/bin/python
python3 "$src/fetch.py"
# 只在新缓存缺少原图集时执行。已有图集变更需要完整纹理重导。
test -s Saved/Zhongjie/Print_Diffuse.png || "$prod" "$src/print_bake.py"
"$prod" "$src/blockout.py" "$out/blender/blockout"
bash "$src/batch.sh" "$job" "$out" 2 3 4
```

- leases.json 维护版本、稳定 ID、适用地块、白模尺寸、作者、修改记录、槽位及引用。使用 ZhongjieLots.inl 的同一张地块表。每次新建目录，geometry 下每间店有结构、玻璃、铺装三个 FBX。构造脚本在米制局部坐标中工作，原点在地块临街中点，+Y 向店内，+Z 向上。写 FBX 时翻转 Y 和绕序，采用厘米，-Z 前向、Y 向上。实际方向以回读和游戏机位为准。
- 灰泥和墙体按米制 UV 采样。切分平面交叠时插值原 UV，清除不可用狭长三角。套件使用原图集，共用 UV 不可拿来烘焙唯一光照。印刷品只烘焙纸面和字色。Base Color 为 sRGB，ARM、遮罩和法线为线性，DX 法线仅在 Cycles 中翻转绿色分量。粗糙度、金属度、AO 分别读取 G、B、R。
- 导出后在 Blender 打开 FBX，保存打包贴图的可编辑源文件，渲染四个机位。独立进程禁用自动执行脚本，复查退化、面绕序、UV、贴图、导出结构和疑似穿插。seams.json 定位毫米级邻近关系。visibility.json 从 15 个候选观察位置做可见性分类，跳过透明窗，记录投影交叠面积。仅为抽样线索，保留原始 qa_check.json 失败状态。柱脚下表面、内藏接口、面向街道的表皮分别审查。
- 空白 Art 项目重导选中网格，复用未改包，重新生成共享母版与实例。结构为 Nanite 和自动回退，玻璃、窄缝铺装保留 LOD0。原始和 UE 回退三角数分别见 mesh_stats.json 与 mesh_report.json。关闭自动碰撞，运行场景组件无碰撞。UE 包时间戳和序列化 ID、FBX 元数据、GPU 采样结果可能变化。用哈希追踪当次内容，用尺寸、槽位、UV、颜色、轮廓、拓扑和回读行为判断重建一致性。
- batch.sh 可单做一间店。若基础版本尚缺另外两间的包，须先完整生成三间。脚本会停止在技术预检，保留 QA 告警。候选同步脚本只用于已核对的完整三店 job，拒绝覆盖本地已修改的包或网格报告。不会修改 Git 提交或验收状态。

## 材质与时钟

MPC_Environment 的 Rain、Snow、Daylight、Lamp 由 FRushEnvironment 统一更新。正午、夜间分别使用原有城市和月夜 HDRI，太阳与月亮独立连续旋转。默认以真实时间推进，测试回放冻结。启动参数 RushHour 为本地太阳小时，RushRate 为每秒推进的环境秒，零为冻结。RushWeather 取 clear、rain、snow，RushIntensity 在 0 至 1 之间。时钟不进入车辆或比赛积分。进入别的赛道时重置世界共享参数。

M_Masonry、M_Atlas、M_Finish、M_Clear、M_Glazing、M_Leaf、M_Crown 通过实例 Retention 指定湿色变化、持水和持雪能力。Exposure 顶点 R/G/B 分别记录朝天可达性、斜向入射和局部高度，世界空间向上法线限制积雪。玻璃与结构分开，地砖从共享顶点向各店结构投五条射线，路缘不改变可驾驶宽度。M_Carriageway 联合使用磨损、标线、低点和排水带。雨雪粒子复用三个世界空间网格，顶点着色器计算运动，仅跨路段时挪动远端网格。降水范围限制在露天车道及外沿。雪覆盖是静态响应，没有雪厚、轮迹或湿滑物理。其他旧资产缺少逐面遮挡数据，按默认暴露处理。全天候精细样板仅针对三店及相连街面。

## 验证

先编译匹配工程的 RushEditor。以下命令均不打开游戏窗口。preview.sh 将当前二进制和待审包复制到独立 Game，生成的日志、截图都在该 Game 的 outputs 目录。要在工作区复查，先运行 install_candidate.py，再省略 --project。不要把两个输出混作前后版本。

```sh
bash "$src/preview.sh" "$job"
python3 Tools/environment.py trial --project "$job/Game"
python3 Tools/environment.py trial-cycle --project "$job/Game" --cycle
# 已复核后同步到工作区，接着重跑正式候选的采集
python3 "$src/install_candidate.py" "$job" "$out"
python3 "$src/verify.py"
python3 Tests/run.py
python3 Tools/test_environment.py
python3 Tools/environment.py full
python3 Tools/environment.py full-cycle --cycle
python3 Tools/environment.py layer --diagnose unclamped --hours 18 --weather clear
python3 Tools/check_fallback.py
python3 Tools/outputs.py --capture night --mode diagnostics
python3 Tools/outputs.py --capture night --mode sequence
"$review" Tools/drive_review.py "$out" --video
ffmpeg -v error -framerate 15 -i "$out/videos/full-cycle-00-clear/cycle-%03d.png" -an -c:v libx264 -pix_fmt yuv420p -crf 17 -movflags +faststart -n "$out/videos/clock.mp4"
for frame in 203 249 437; do python3 Tools/outputs.py --capture night --isolate "$frame"; done
# 新建 Saved/review-game，独立 Cook、校验、打包和六组无读回测试
bash Tools/stage_weather_mac.sh review-game
"$review" "$src/registry.py" "$job" "$out" full
"$review" Tools/gallery.py "$out" full
python3 Tools/outputs.py
```

常规采集固定 06、12、18、00 时，三种天气，驾驶帧 203、226、249、258 和三组近中景。FOV、相机、车速、太阳和月亮强度、曝光边界和补偿见每组日志。曝光边界不等同于测得的像素曝光。循环为同一驾驶姿态每 6 分钟输出一张，地平线附近细分求值。加速回放额外加快间接光缓存和自动曝光响应，不能用其帧率代表游戏。gallery.py 校验截图哈希、姿态和构建身份，需要把两张参考图放在本地 reference 目录。registry 下每间店一份完整收据。纹理预算为全 mip RGBA8 估算，跨店共享不得相加当作 GPU 常驻。脱机时间统计要求先完成同源码 Extreme Development Cook 和 IoStore Stage，独立进程无截图，使用 185–512 帧、最近秩 P95 和峰值进程驻留。渲染线程时间含等待，不与 GPU 相加。

Cook 参数沿用[Mac Development 离线打包命令](Zhongjie-G03.md#cook-和降级)。在独立副本运行 BuildCookRun 时完整复制 Source、Config、Content、Tools 与 Rush.uproject，计时从主工作目录传入副本的 Saved/StagedBuilds。脚本比对源码、内容和配置，记录启动命令、二进制及 IoStore 目录摘要。目标作业名必须唯一。已有相同工程的独立 Cook 可在副本中运行 `python3 Tools/check_cook.py`，然后从根目录运行 `python3 Tools/environment.py perf --stage Saved/review-game/Saved/StagedBuilds` 和 `python3 Tools/weather_report.py "$out" perf`。统计脚本从原始日志重新计算帧耗时，拒绝不同时间、天气、构建或配置的混用。registry.py 还会对照隔离导入和当前已安装的中街包，要求 12 组与昼夜序列的构建身份一致。签发的是候选记录，不能自动转为正式验收。

check_fallback.py 复制游戏到全新的 Saved 子目录，复制时略过书局结构网格。仅允许预期的缺件报错，核对旧灯恢复情况、二进制和实际画面。不要在打包测量期间并发运行 UE、Blender 或视频编码。36 GB 机器同时加载多个极致档进程曾出现 Metal 内存不足。

移动阴影诊断在同一候选二进制中逐项排查。--diagnose 的结果带 diagnostic 前缀，只作为诊断。probe 关闭屏幕探针时域历史，ao 仅关闭短程 AO 历史，specular 单独排除镜面项，unclamped 恢复引擎默认的运动区域历史策略。保留正常四块轮胎接触阴影。相同机位和曝光下运行如下命令，读取尾管下方固定条带跨四行的平均灰度差峰值及原始逐行数据。单独的数字无法说明动态拖影是否可见。

```sh
"$review" Tools/temporal_check.py "$out" diagnostic-unclamped-layer-18-clear full-18-clear
```
