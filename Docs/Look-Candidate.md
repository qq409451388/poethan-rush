# 中街全天候画质增强 · 实验候选（未发版）

基线：4b53ddc / 0.1.14+D08.P08.G06.A05。仅精细中街启用；默认仍为原画质。
在同一二进制用 `-RushLook=enhanced` 启用实验效果，`-RushLook=baseline` 或不传参数回到旧画质。不修改车辆、天气物理、比赛规则、材质包、赛道和版本号。

效果意图：更细微的昼夜镜头响应、雨雪分别呈现偏前向/更漫散射的体积雾、湿夜光晕、克制的全局调色与边缘暗角；提高 Lumen 反射质量（2→3），保持当前运动模糊和曝光系统。全部是待验证的参数设计，不是已经确认的视觉改善。开雨/雪后不新增遮挡屏幕的后处理层，不增加额外灯具。

## 同构建 A/B
本地匹配 UE 5.9 RushEditor 编译后，Mac 按本仓库原有静音离屏流程使用全新作业名：
```sh
python3 Tools/environment.py look-base --look baseline --hours 6 12 18 0 --weather clear rain snow
python3 Tools/environment.py look-v1 --look enhanced --hours 6 12 18 0 --weather clear rain snow
```
原版与增强版使用同一构建、同一镜头和天气；核对 logs 内源/包/二进制摘要及实际 look 读回。优先对比 drive-249、fushun-close。禁止将两组混为一份美术资产注册验收。旧作业禁止覆盖。
对于驾驶中的反射和过渡，再用固定相同输入录制短画面，独立验证正常时钟黄昏过渡及打包帧时间；不得只凭静态截图断言性能、时钟或画质通过。Windows 源码自测可用 `Rush.cmd -CustomConfig=Extreme -RushHour=18 -RushWeather=rain -RushLook=enhanced`；未经 Windows 实机验证。

## 限制
独立 C++ 数值回归不能证明引擎编译、shader、实际视觉、性能或玩法验收。云端没有 UE 5.9；这些项均待本机执行，效果不通过需继续整改。
