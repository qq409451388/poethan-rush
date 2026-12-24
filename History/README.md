# 历史资料

- `Plans` 保存早期路线和产品计划。当前进度见 [开发计划](../Docs/Roadmap.md)。
- `Unreal` 保存 01 至 04 的试玩说明和一份早期 M4 动力模型头文件，用于对照调校。此前的 Windows 安装目录和编译缓存不在仓库中。
- `Web` 保存 01 至 04 离线网页的差异、早期物理与界面源文件。为避免重复存储几十兆的同一组贴图和车型，早期独立网页共用 [05 网页](../Web/Play/Rush-v5.html) 的原始数据。运行 `node History/Web/restore.cjs` 在 `History/Web/Rebuilt` 生成四份历史 HTML。加 `--check` 可只校验还原后的 SHA-256。

原始概念车模型和转换代码见 [CarConcept](../ArtSource/CarConcept)。使用既有网页时无需安装转换工具。如要重新转换，可在该目录运行 `npm install --no-save sharp three@0.160.1`，再运行 `node unpack.cjs`，生成 `concept-web.glb`。来源和署名见[网页资源说明](../Web/CREDITS.md)。
