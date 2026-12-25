# UE FBX retains material slot names. Set the real MI on the mesh, including
# the Nanite fallback, instead of looking up section indices at runtime.
meshes={}
def mesh(path,override=None):
    n=path.stem
    dense=n.startswith(('SM_Block','SM_Tree','SM_Skyline'))
    sm=ingest(path,dense)
    slots=[]
    for index,slot in enumerate(sm.static_materials):
        m=override or str(slot.material_slot_name)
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
for path in sorted((cache/'geometry').glob('SM_*.fbx')):
    mesh(path)
(cache/'mesh_report.json').write_text(json.dumps(meshes,indent=2))
