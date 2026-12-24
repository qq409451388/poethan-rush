# RUSH 05 美术源文件

主工程已包含可直接使用的 `.uasset`。这里提供重做模型或修改贴图、材质和音效所需的源文件，见[素材来源与署名](ATTRIBUTION.md)。以下命令在本目录的 PowerShell 中运行。

## 重新生成 UE 资源

准备 Windows 版 Unreal Engine 5.9，并将环境变量 `UE_ROOT` 指向包含 `Engine` 子目录的引擎安装目录。辅助工程会启用 PythonScriptPlugin。随附的 FBX 可直接导入。

```powershell
.\Rebuild.ps1 -EngineRoot $env:UE_ROOT
```

可选 `-Part Model` 只导入车辆，`-Part Art` 只构建材质、贴图和声音。脚本仅在辅助工程中生成资源。确认效果后关闭编辑器，将对应目录复制到主工程的同名位置。

| 辅助工程输出 | 主工程目标 | 内容 |
| --- | --- | --- |
| `UECheck/Content/M4/` | `../Content/M4/` | 车身和四轮，共 5 个静态网格 |
| `Art/Content/RushArt/` | `../Content/RushArt/` | 11 张贴图、3 个循环音效和 30 个材质 |

`Art/create.py` 导入音效和基础贴图并构建基础材质。`build04.py` 与 `build05.py` 依次复用前置脚本的辅助函数。导入器会复用已有的贴图和声音，替换 PNG 或 WAV 后请先将辅助工程的 `Art/Content/RushArt/` 移出工程，再从头构建。主工程直接使用编辑器的“重新导入”时，可能需要重新选择本目录下的 PNG、WAV 或 `UECheck/` 下的 FBX。重新导入后 UE 可能在资源内记录本地源文件路径，发布前请检查导入元数据。

## 从 GLB 重新导出 FBX

仅修改车模时需要这一步。构建时使用了 Node.js 24 和 Blender 4.5.18 LTS。解码器已随附，Blender 自带 Python 和 NumPy。`blender` 命令应指向 Blender 可执行文件。

```powershell
node .\unpackcar.cjs
blender --background --factory-startup --python-exit-code 1 --python .\UECheck\export_m4.py
node .\trim04data.cjs
```

前两条命令会重写 `m4-desktop.glb` 和 `UECheck/` 里的五个 FBX。最后一条命令校验车身浮雕与主工程源码是否匹配。只有确认车身几何需要更新时才使用 `node .\trim04data.cjs --write` 更新 `../Source/Rush/Trim04.inl` 的两个数据数组。随后用 `Rebuild.ps1 -Part Model` 完成导入。模型拆分依赖当前 GLB 的物件编号、材质槽和轮心布局，更换模型时需修改脚本。

## 原始输入对照

| 用途 | 文件 |
| --- | --- |
| 路面、天空 | `road.png`、`sanya.png`、`beijing.png` |
| 树冠、棕榈、阔叶与枝条 | `Forest04.png`、`Palm04.png`、`trees.png`、`Branch05.png` |
| 建筑立面与夜景 | `Arcade05.png`、`District05.png`、`Office05.png`、`Shops05.png` |
| 发动机、风噪、轮胎打滑 | `engine.wav`、`air6.wav`、`skid.wav` |
