# RUSH SharedPlants V7 真实源模型衍生植被库（候选）
真实下载并锁定 Poly Haven CC0 源FBX与原始纹理共62文件324,283,144 bytes；来源及每个文件MD5/大小/官方下载地址见 plant_source_lock.json。未使用生成图片或生成模型冒充扫描模型。资产从源实际网格保留UV及叶片连通岛，枝干独立减面；所有素材非北京或三亚本地实测植被。
 
- Jacaranda、Island tree 01/02三种实际大树，各三层几何LOD；树木根原点与真实atlas UV保留。Jacaranda远LOD仍121703三角面，不能声称引擎性能达标，需继续减面或远景替代。
- Bermuda grass、Shrub 03、Calathea、Periwinkle、Pachira 各两个实际代表性样本。Pachira原版仅有叶片对象，实际离屏审查后明确拒绝，repair_pachira.py 以原始相同后缀茎/叶对共享地面原点重装，两部分原始几何完整保留。没有从缺失材料推断补全。
- 实际19个源衍生模型，公开29个真实FBX（大文件使用共原点对象/几何分件），独立重导通过、实际三角面1,117,373、零退化面、UV/材质/边界哈希核验。FBX是便携基础网格，完整 PBR/雨雪节点在可编辑 Blender 打包场景；没有 UE 导入/实时性能承诺。
- 实际独立模型渲染与城市/海滨场景查看；仍属样板，不等同最终美术验收。另两个外部 CC0 palm 模型测试因叶形过于风格化拒绝，不提交、不使用；三亚保留此前原创棕榈网格并配真实热带阔叶和低层植物。
 
复现（仓库根）：
    P=Tools/Art/SharedPlants/V7
    python3 "$P/download_locked.py" <raw>
    blender -b -P "$P/build_plant_library.py" -- <out> <raw> "$P/plant_source_lock.json"
    blender -b <out/RUSH_V7_CC0_Plant_Library.blend> -P "$P/repair_pachira.py" -- <raw> "$P/plant_source_lock.json" <out>
    blender -b <out/RUSH_V7_CC0_Plant_Library_Fixed.blend> -P Tools/Art/export_candidate_groups.py -- plants <fbx>
    blender -b -P Tools/Art/verify_candidate_groups.py -- <fbx>
 
来源许可 https://polyhaven.com/en/license ；源素材按锁独立下载，不把原始高模和素材包重复提交。
