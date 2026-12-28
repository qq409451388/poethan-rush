# 中关村 V6：公司相邻楼宇与真实游戏路线装配（候选）
本轮不是全8.6km建成，更不是实测街景。以当前候选的8.6km原创路线和V5b已验证数据为基础，增加海兴大厦及长远天地样板；正式游戏引擎编译、导入和效果未验证。维持原版本号，不覆盖历史、主分支或正式赛道记录。
 
## 新独立建筑
- 海兴大厦：参考真实公开外观两方向照片与楼宇资料，15层双塔相连4层裙房、浅色石材/蓝玻璃纵向角带、真实独立窗框与开洞部位、柱廊入口、屋顶红色名称；97,136三角面。
- 长远天地：参考公开外观两方向资料，21层联体建筑（3层商业裙房、18层高层），中间弧形幕墙、两翼垂直金属翼片、屋顶收边、商业入口；46,400三角面。
- 两个新 FBX 均有UV0/Exposure、材料槽及明确局部原点。两组实际独立重导通过、零退化面；真实前/后两方向 Blender 离屏图。尺寸和立面是原创近似，照片仅用于审查建筑形态，未将照片当纹理、背景或模型数据，没有真实商业品牌标志。两者的幕墙灰盒感、底商细节和颜色仍待提高。
 
## 实际路线装配
- 直接重导原始8.6km道路FBX，实际9个独立英雄楼（包括原微软双楼、丹棱SOHO、金融中心、中国电子、时代网络、远中悦来）按原始米制站距放置，海兴8100m外侧50m、长远天地8270m外侧56m（两者旋转180°正对道路）。场景刻意不是地理测绘、真实邻楼精确位置未知。9个资产三角面/哈希及材质全部按实际导入匹配，所有场景位置的保守AABB全路线最小净距17.97m，互不相交。原道路18m与赛道参数不改。
- 两段约0–682m和7790–8380m街区离屏样板，另外8个明确标注为非真实命名的原创背景体量、103棵源自真实CC0树衍生LOD2实例、72个路灯、59辆原创通用停车道具和4个公交遮棚；全部在道路之外，未作为UE碰撞体导入。其余路段只有路线和占位地面，没有完成景观。
- 对照实际车辆相机与公司办公室附近相机：相对V5b两个彼此独立的直街样板，现在实际使用游戏路线坐标；公司楼和新增两楼在同一街区可见。仍有路边空洞、重复规律、窗面与道路视觉平坦和远景不足，艺术未验收，不允许宣称GTA6级或量产。
- 新建筑沿用CC0 V5b材质图，离屏可作天气调整；UE导入近似PBR仍非完整Blender图保存。
 
## 构建与接入
在仓库根目录运行，V5b、V6均为 Blender 4.3.2 可编辑资产，树源使用V5树包：
    blender -b <Zhongguancun_V5b_WeatherReady.blend> -P Tools/Art/Zhongguancun/V6/build_adjacent.py -- <输出目录>
    blender -b <输出目录/ZGC_V6_AdjacentBuildingLibrary.blend> -P Tools/Art/Zhongguancun/V6/export_adjacent.py -- <输出目录/fbx>
    blender -b -P Tools/Art/verify_additive_candidate.py -- <输出目录/fbx>
    blender -b <输出目录/ZGC_V6_AdjacentBuildingLibrary.blend> -P Tools/Art/Zhongguancun/V6/assemble_route_review.py -- <路线输出目录> <可选Miaofeng_V5_Tree_LOD_Library.blend>
 
已提交确实存在的独立 FBX 和精确元数据。UE编辑器独立设置 ZGC_V6_STAGE=1 加载 import_v6.py，前置预检9个FBX、63材质配方、6个CC0源纹理；复用V5实际导入逻辑但独立 /Game/ZhongguancunPreviewV6 目录，不覆盖V5/旧资源。启动 -RushZgcArtV6 仅在获得9个完整带独立材质资源时选择V6；不完整则退回显式V5（若请求）或V3。V6图中的背景建筑/车/树/道路离屏道具没有加入该UE候选。未执行UE5.9、shader compile、真实游戏或场景性能测试。仅源码与8套无引擎测试通过，正向、反向样板照不能代替引擎运行。
 
公开参考（不分发照片）：
- [海兴大厦楼宇与多方向外观](https://www.xzlsd.com/office_detail/1829.html)，[15层双塔/裙房描述](https://www.office-beijing.com/office/2214.html)。
- [长远天地楼宇21层与外立面描述](https://www.changyuantiandi.cn/)，[正向曲面外观](https://www.bj.ztx0755.com/chuangyiyuan/2-1689.html)，[街角不同方向外观](https://esf.fang.com/newsecond/news/20903770.htm)。

V6公司路段实际19:45夜、13:15雨帧离屏完成并查看；采用实际路线72路灯与时代网络底商局部灯光，不复用V5旧街区灯坐标。夜间真实车灯和路灯使标线可读，底商局部发光，但高层大面积暗、雨图天空白、反射与植被天气质感仍未达标。
