# 明远书局 · A04 / G05 候选

## 样板与取舍

以 221dffb 的 0.1.12+D08.P08.G04.A03 为基线。仅换 4261 m 南侧的 2 号地块和 4248–4272 m 的人行道。路面、驾驶、碰撞、HUD、赛事与输入未改。正常启动沿用现有版本读取路径。候选版本号用于隔离实测，用户实机验收尚未进行。

[实景与许可](../ArtSource/ATTRIBUTION.md)中的白天转角楼有突出屋顶、拱窗、短阳台、厚石柱脚、浅灰抹灰和沿街竖匾。旁边的深色木檐在轮廓、尺度与材质上形成不同层次。夜景里光主要来自店内和檐下。照片缺少测绘尺度，以下尺寸是设计值。地块面宽 19 m，首层高 4.36 m，二、三层分别高 3.91、3.51 m，八角阁顶高 17.45 m。截角面向来车，门厅内退，纸本陈列避开入口，窗后有书架与独立阅读间。右侧街边摊位靠墙摆放，保留过街方向和树池通道。工业厂房套件也做过 FBX 检查，连续等跨开间与参考不符，未带入成品。

## 复现独立美术工序

从仓库根目录运行。游戏只读取 UE 资产。原有 Python 3.11 + bpy 4.3.0 负责生产和 FBX 导出。独立 Python 3.13 + bpy 5.3.1 仅用于复核，不回存生产文件。项目内不启动 MCP 或 GUI。脚本默认工作目录为 Saved/Zhongjie。完整重建会重新生成整套二进制，建议在干净副本中运行。

```sh
bash ArtSource/Zhongjie/rebuild.sh
src=ArtSource/Zhongjie
dest=Saved/review-mingyuan
Saved/Zhongjie/env/bin/python "$src/lookdev.py" "$dest"
```

单体迭代可在完整缓存准备后只运行以下步骤。先另存上一轮 FBX、预览与 UE 资产。仅在独立 Art 工程重建时使用 ZJ_BOOKSHOP=1，ZJ_MESHES 取 SM_Block2、SM_Pane2 和 SM_PrintWalk，以空的新网格包开始，印刷品重烘后也要更新 Print_Diffuse。重载验证和 verify.py 均通过后再同步到主工程。

```sh
Saved/Zhongjie/env/bin/python ArtSource/Zhongjie/print_bake.py
PYTHONPATH=ArtSource/Zhongjie Saved/Zhongjie/env/bin/python -c "import blocks; blocks.block(2,19,2,5,'Arch','Print','明远书局')"
```

本轮使用 [EL4CTEO](https://github.com/EL4CTEO/blender-skills/tree/98ce7f7d4d5b9eea79782736cf08e671e0a7e87c) 和 [digitalkeed](https://github.com/digitalkeed/blender-agent-skills/tree/04fbfe6f4e93a9c9df623144e4ba64e43645a58b) 的 MIT 工作流，按各自项目安装方式置于 Saved/G05/lab/studio。其他机器可按上述提交检出到 Saved/G05/lab，核对安装脚本后从仓库根运行以下命令。

```sh
lab=Saved/G05/lab
node "$lab/blender-skills/cli/blender-skills.js" --project "$lab/studio" --agent codex --skills blender-core,blender-scene-setup,blender-hardsurface-modeling,blender-retopology-uv,blender-pbr-materials,blender-texture-baking,blender-environment-kits,blender-lighting-lookdev,blender-game-optimization,blender-export-pipelines,blender-asset-qa,blender-camera-framing,blender-rendering
python3 "$lab/blender-agent-skills/install.py" --agent codex --scope project --project-root "$lab/studio"
UV_PYTHON_INSTALL_DIR="$PWD/$lab/python" uv venv --python 3.13 "$lab/review"
uv pip install --python "$lab/review/bin/python" bpy==5.3.1 pillow
"$lab/review/bin/python" ArtSource/Zhongjie/audit_bookshop.py "$lab/studio/.agents/skills" "$dest"
```

- 先检查模块的接口、尺寸、材质和原点，保留原始图集。按单体方案切分墙段、构造窗洞和转角。装饰构件沿截面放样。陈列图册用独立 UV 和 Cycles EMIT 烘焙，避免把照明烘进底色。原有平铺坐标和共用图集不能直接充当唯一光照 UV。
- Blender 预览使用 DX 法线反转绿通道，UE 保持 DX。ARM 为 AO、粗糙度、金属度，非颜色数据。按印刷品、扫描物件与有墙脚沉积的砌体分别采样。Cycles 预览手动近似 UE 材质和布光，仅用于检查造型、遮挡、UV 及陈列。
- FBX 使用 -Z 前向、Y 向上，单位换算为厘米，导入法线。实体使用 Nanite，玻璃单独透明网格。窄路缘保留原始三角形，防止简化后的投影代理缺角。禁用自动碰撞，场景沿用原有无碰撞组件。mesh_report.json 中 Nanite 网格三角数来自 UE 普通 LOD 接口，原始三角数见 Blender mesh_stats.json。
- 同机位审查角楼、正面与两组橱窗。导出后重读 .blend 和 FBX，检查材质链接、缺图、尺寸、面绕序、退化 UV 和接缝。初次 QA 超过 30 万三角面，跳过穿插检查。减少书脊、壁灯、书架的内部细分后复查，保留阈值。当前 QA 仍标记 1965 对疑似近共面三角形，主要在石材拼缝、墙与隔墙接合、檐口及壁灯，不能据此认定无闪烁。

## UE 实机验证

编译 RushEditor 后执行以下命令。工具拒绝重复写已有采样。基线目录只用 0.1.12，候选目录由 ProjectVersion 决定。冻结时依次遮罩轮胎接触、投影、镜面、接触阴影、车灯、间接光等，再用同一条道路的哑光材质对照，还原 MI_Road。相关入口仅用于 RushCheck=5。

```sh
bash Mac.command build
python3 Tests/run.py
for t in day night; do
  for m in angles screenshots sequence; do python3 Tools/outputs.py --capture "$t" --mode "$m"; done
done
for frame in 203 249 437; do python3 Tools/outputs.py --capture night --isolate "$frame"; done
python3 Tools/inspect_shadows.py outputs/0.1.12 outputs/0.1.13
python3 Tools/outputs.py --capture night --mode diagnostics
python3 Tools/outputs.py --capture night --mode driving
python3 Tools/check_cook.py
bash Tools/measure_mac.sh
for t in day night; do python3 Tools/review.py 0.1.12 0.1.13 --pair "$t"; done
python3 Tools/review.py 0.1.12 0.1.13
python3 Tools/outputs.py
```

测量使用独立 Mac Development Extreme Cook 后的游戏。必须先完成本版构建和打包，脚本可接收 StagedBuilds 路径。记录游戏包摘要和测量检出提交，构建身份另记录源提交。无截图的第 185–512 帧统计 CPU、GPU 与帧间隔。每四个模拟帧取一帧的合成视频只便于检查接缝和动态变化。
