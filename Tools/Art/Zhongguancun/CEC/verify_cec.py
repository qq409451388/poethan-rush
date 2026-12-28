import bpy,json,sys
from pathlib import Path
p=Path(sys.argv[sys.argv.index('--')+1]);m=json.loads((p/'manifest.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(p/'ZGC_DANLING_CEC_HERO.fbx'))
obs=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert len(obs)==m['objects']
assert sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in obs)==m['triangles']
assert all(o.data.uv_layers and o.data.color_attributes and o.data.materials for o in obs)
assert all(not o.name.startswith('PREVIEW') for o in obs)
degenerate=sum(sum(p.area<1.e-8 for p in o.data.polygons) for o in obs)
assert degenerate==0,degenerate
pts=[o.matrix_world@v.co for o in obs for v in o.data.vertices]
r=dict(objects=len(obs),triangles=m['triangles'],bounds_m=[[min(v[i] for v in pts) for i in range(3)],[max(v[i] for v in pts) for i in range(3)]],degenerate_faces=degenerate,uv=True,exposure=True,unreal_verified=False)
(p/'verification.json').write_text(json.dumps(r,indent=2));print(r)
