# 网页版素材与第三方组件

## 车模

两款外部车模的 GLB 元数据均标注 [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/)，简称 CC BY 4.0。品牌、商标及标志归各自权利人所有。改编版不代表原作者或品牌背书。

- `assets/models/m4.glb` 为 BMW M4 Competition M Package © [𝙎𝙍𝙏 𝙋𝙚𝙧𝙛𝙤𝙢𝙖𝙣𝙘𝙚™](https://sketchfab.com/TheRealSRT)。[原模型](https://sketchfab.com/3d-models/bmw-m4-competition-m-package-5c0a2dafb1ad408d9fc9eeef9aee531b) · [网页优化版来源与署名](https://github.com/lukaizj/car-mod-saas/blob/main/public/models/ATTRIBUTION.md)。使用压缩和精简后的网格、纹理，在游戏中调整了比例、材质、车灯和车轮动画。
- `assets/models/concept-web.glb` 为 Car Concept © 2024 Eric Chadwick, Darmstadt Graphics Group GmbH。[Khronos 资产库](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/CarConcept)。为离线运行，将 KTX2 基础层纹理解码为 PNG，并调整转向初始姿态、比例、材质和动画。Khronos 标志 © 2015 Khronos Group。3D Commerce 标志 © 2017 Khronos Group。
- 复古赛车由 `src/cars.js` 中的几何代码生成。M4 的加速参数参考[宝马公开规格表](https://www.press.bmwgroup.com/united-kingdom/article/attachment/T0439398EN_GB/611178#page=3)，驾驶表现经过游戏调校。

## 环境与音效

五张环境图由 ImageGen 生成。全景天空、路面和树木图集的提示词保存在 [assets/prompts.txt](assets/prompts.txt)。Sound 生成的发动机、轮胎和风噪音效在 `assets/sfx` 中。第五版使用发动机和轮胎音效，第六版增加风噪。

## 程序库

- [Three.js](https://github.com/mrdoob/three.js/tree/r160) 0.160.1，© 2010–2023 Three.js Authors。[MIT 许可全文](vendor/three/LICENSE)。使用压缩版运行库、GLTFLoader 和 BufferGeometryUtils 的相关代码。
- [Meshoptimizer](https://github.com/zeux/meshoptimizer) 解码器，© 2016–2022 Arseny Kapoulkine。[MIT 许可全文](vendor/MESHOPT-LICENSE.txt)。运行库来自上述 Three.js 发布包中的 `examples/jsm/libs/meshopt_decoder.module.js`。

`build.cjs` 将上述模块适配为本地 HTML 可执行的普通脚本，源码中的版权声明随文件保留。
