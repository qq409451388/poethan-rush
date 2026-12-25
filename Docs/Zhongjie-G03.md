# 中街图形整合 · 0.1.12

`0.1.12+D08.P08.G04.A03` 合入图形候选 `9847ede`，沿用 `0a2f87d` 的驾驶、计时和跟车效果。玩法线已使用 G03，故本次渲染递增为 G04。保留原候选名和候选目录用于复查。写实效果和稳定 60 FPS 仍未通过。

整合版使用 `python3 Tools/outputs.py --capture night --mode driving` 复核驾驶演示，使用 `--capture night --mode sequence` 和 `--capture day --mode sequence` 复核中街。不要加 `--candidate`。结果归档至 `outputs/0.1.12/`。两条线的驾驶动力学和镜头不同，跨版本录屏不能当作同帧画面对照。

## 原 G03 / A03 图形候选记录

以下候选复现命令对应独立提交 `9847ede`。

基线 `c838939d76ad68a8c83c4ed14142fed31457ce6d`。仅继承 `48dccfa` 的 AGENTS.md。候选不递增正式版本。游戏仍显示 0.1.10，辨认候选须核对工作树、提交与采集目录。

## 检查范围

| 位置 | 观察内容 |
|---|---|
| 4201–4240 m | 旧街入口、过街线、书局侧墙与拱廊、右侧空场、夜间路面 |
| 4251–4294 m | 书局印刷间、绸缎庄样布、书店阅读桌与还书箱、停车架、树冠和玻璃 |
| 4281 m 前方 | 照相馆高窗与相机、表行转角与钟，日影边缘和夜间照明 |
| 4345–4460 m | 百货弧面、茶楼侧墙、影院售票处、旧街纵深重复 |
| 4520 m 至出口 | 两端铺面、照明切换、车漆连续反射、门店与远处旧街接缝 |

六个重点地块从 `ZhongjieLots.inl` 取位置、退界、宽度和店名。平面与上部结构分别由 `courts.py` 绘制，进入该分支后直接返回，不生成通用楼体。X 沿本地开间，Y 朝店内，Z 从人行道算起，全用米制。左侧按原地块转 180 度。商店内沿灯带坐标与 `Zhongjie.inl` 中的室内灯对应。外部素材及原始哈希见 [授权清单](../ArtSource/ATTRIBUTION.md)。

## 重建和核验

已有 Content 可直接编译。重做源资产在独立目录执行 `bash ArtSource/Zhongjie/rebuild.sh`。UE 重导同名 FBX 可能保留废弃材质槽，先移开暂存工程的旧包。只复制经过检查的交付包。严禁把 Cook、临时环境、工作文件或 outputs 提交。

```sh
bash Mac.command build
python3 Tests/run.py
python3 ArtSource/Zhongjie/verify.py
for mode in screenshots angles sequence timing; do
    for t in day night; do
        python3 Tools/outputs.py --candidate --capture "$t" --mode "$mode"
    done
done
python3 Tools/outputs.py --candidate --capture night --mode diagnostics
for t in day night; do
    Saved/Zhongjie/env/bin/python Tools/review.py 0.1.10 G03-A03 --pair "$t"
done
Saved/Zhongjie/env/bin/python Tools/review.py 0.1.10 G03-A03
python3 Tools/outputs.py
```

定点基线用同机独立编译 c838939 后原版的 `Tools/outputs.py --capture`。网页需要基线的 screenshots 和 logs，生成并排视频还需要基线同段的 videos/frames 以及 sequence 日志，脚本比较原始帧名、里程和车速。测量依赖 Pillow，视频需要 FFmpeg。九个固定帧包括菜单与设置。连续采样用第 156 到 536 帧，每四帧一次，不带声音。六个侧视机位只在 RushCheck=5 配合 ZJAngles 下启用，车辆仍按原脚本前进，侧视图不用于计算反射随车变化。

## Cook 和降级

在 Mac Development 中用同一极致配置编译游戏和 Cook。下例用文件模式保留包清单，避开 Zen 存储连接。不要与同工作树的 Editor 采集同时刷新 AssetRegistry。

```sh
ue="/Users/Shared/Epic Games/UE_5.9/Engine"
bash "$ue/Build/BatchFiles/RunUAT.sh" BuildCookRun -project="$PWD/Rush.uproject" \
    -noP4 -platform=Mac -clientconfig=Development -customconfig=Extreme \
    -build -cook -stage -pak -iostore -compressed -unattended -utf8output \
    -NoSplash -NoSound -RenderOffscreen \
    -AdditionalCookerOptions="-NoSplash -NoSound -RenderOffscreen -MetalOffscreenOnly -NoLoadingScreen -DisablePlugins=AndroidFileServer,ModelContextProtocol -ini:Game:[/Script/UnrealEd.ProjectPackagingSettings]:bUseZenStore=False -CustomConfig=Extreme"
python3 Tools/check_cook.py
bash Tools/measure_mac.sh
```

原来的专用 Cook 条目位于 `Config/Custom/Extreme/DefaultGame.ini`。只有启动参数时，UAT 不会据此把自定义渲染 ini 放进包。新增默认必烘焙目录及 `[Staging]` 的单文件允许项。打包日志需要出现 `Including config file` 并指向 Extreme/DefaultEngine.ini。

文件核对仅证明 Cook 产物存在。还要核对实际打包运行中的 RHI、极致档参数、资源缺失和 `ZJ scene ready=1`。缺件测试使用一次性工程副本，把副本的 SM_Block2 移出 Content，再启动同样的静音离屏回放。核对 `ready=0`、街区内原灯 16/16 和实际截图。

## 并行合并检查

- `RushTrack.h/.cpp` 仅涉及布景构建返回值及旧街视觉实例提交。沿用现有几何、随机流和无碰撞注册。
- `RushDrive.h/.cpp` 涉及场景加载结果、纹理预取时间、轮下投影、灯材质、天空位置和 RushCheck=5 采集。保留玩法分支驾驶与 Tick、测试规则。
- `RushScene.cpp` 负责天空、材质、局部灯及接触投影。`Ambient05.inl` 仅按实际加载结果控制原景物可见性。`DefaultGame.ini` 仅合入打包目录和渲染配置允许项。整合时由发布方定版本。
- 实测结果、失败过程和未通过项在本机 `outputs/G03-A03/README.md`。本分支不代表用户验收或跨分支回归。
