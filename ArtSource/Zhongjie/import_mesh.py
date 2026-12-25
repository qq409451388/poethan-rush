# UE FBX retains material slot names. Set the real MI on the mesh, including
# the Nanite fallback, instead of looking up section indices at runtime.
# Incremental authoring only. The default release rebuild imports every FBX.
selection=set(os.getenv('ZJ_MESHES','').split())
meshes=json.loads((Path(os.getenv('ZJ_REPORT',cache/'mesh_report.json'))).read_text()) if selection else {}
def mesh(path,override=None):
    n=path.stem
    if selection and n not in selection:return
    dense=n.startswith(('SM_Block','SM_ReadingWalk','SM_TailorWalk','SM_Tree','SM_Skyline','tree_small_02','SM_Hydrant','SM_Grass','SM_Grate'))
    sm=ingest(path,dense)
    slots=[]
    for index,slot in enumerate(sm.static_materials):
        m=override or str(slot.material_slot_name)
        m={'tree_small_02_trunk':'Trunk','tree_small_02_branches':'Twig','tree_small_02_leaves':'Crown','fire_hydrant':'Hydrant'}.get(m,m)
        mi=load('MI_'+m)
        assert mi,(n,m)
        sm.set_material(index,mi)
        slots.append(m)
    assert slots,n
    box=sm.get_bounding_box()
    lo,hi=([round(getattr(p,k),3) for k in 'xyz'] for p in (box.min,box.max))
    tri=sm.get_num_triangles(0)
    assert tri>0 and hi[2]>lo[2],(n,lo,hi)
    meshes[n]=dict(bounds_cm=[lo,hi],triangles=tri,slots=slots,nanite_requested=dense)
    u.log('ZJ MESH '+n+' '+str(meshes[n]))
    save(sm)
mesh(cache/'water_manhole_cover_fbx.fbx','Cover')
mesh(cache/'painted_wooden_bench_fbx.fbx','Bench')
mesh(cache/'tree_small_02_fbx.fbx')
mesh(cache/'planter_box_02_fbx.fbx','Planter')
mesh(cache/'chinese_armchair_fbx.fbx','Chair')
for path in sorted(Path(os.getenv('ZJ_GEOMETRY',cache/'geometry')).glob('SM_*.fbx')):
    mesh(path)
(Path(os.getenv('ZJ_REPORT',cache/'mesh_report.json'))).write_text(json.dumps(meshes,indent=2))
