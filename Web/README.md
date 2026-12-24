# 疾速环线 · 网页试玩版

在 Mac 或 Windows 上，下载仓库并解压后，双击 [Rush-v6.html](Play/Rush-v6.html) 即可离线试玩。也可打开 [Rush-v5.html](Play/Rush-v5.html) 对比上一版。GitHub 的源码预览页不能直接运行游戏。

建议用支持 WebGL 2 和 WebP 的桌面浏览器。每份 HTML 都已内嵌代码、车模、图像和音效，可以单独复制。首次启动需等待浏览器解码车模。网页版本与 UE 工程独立，有各自的赛道和操控设定。

## 本地开发

用 Node.js 18 或更新版本在本目录运行以下命令。所需的浏览器运行库已放在仓库中，无需下载 npm 依赖。

```sh
node build.cjs --check
node tests/handling5.cjs
node tests/handling6.cjs
node tests/accel6.cjs
```

第一条命令只读校验，分别从源码生成 HTML 并与已保存的两份文件逐字节比较。其余三条命令测试转向、悬挂、漂移、连喷和加速。旧版 Three.js 可能打印弃用提示。

编辑后运行 `node build.cjs 6` 覆盖第六版 HTML，运行 `node build.cjs 5` 覆盖第五版。运行 `node build.cjs` 会同时生成两版。

## 源码索引

| 位置 | 内容 |
| --- | --- |
| `src/template*.html`、`src/*.css` | 菜单、仪表和页面样式 |
| `src/tracks.js`、`src/routes5.js` | 两版共享的赛道参数与路线 |
| `src/beijing.js`、`east.js`、`boulevard.js`、`coast.js`、`pass.js` | 北京、三亚、雾峰山的场景 |
| `src/cars.js`、`hdcars.js`、`skids.js` | 车身模型、车轮和漂移痕迹 |
| `src/physics5.js`、`physics6.js` | 各版车辆动力学和比赛逻辑 |
| `src/world*.js`、`road*.js`、`graphics*.js`、`game*.js` | 第五版使用无后缀文件，第六版使用以 6 结尾的文件 |
| `src/runway6.js` | 第六版试车道 |
| `assets` | 直接打包的 GLB、PNG、WAV 和环境素材生成提示词 |
| `vendor/three` | 构建用到的 Three.js 0.160.1 文件及 Meshoptimizer 解码器 |

源素材的作者、变更和许可见 [CREDITS.md](CREDITS.md)。请在再分发时保留相关署名、许可及游戏内的「制作与素材署名」页面。
