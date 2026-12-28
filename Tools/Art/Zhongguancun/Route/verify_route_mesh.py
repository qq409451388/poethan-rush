import bpy,json,sys
from pathlib import Path
p=Path(sys.argv[sys.argv.index('--')+1]);m=json.loads((p/'mesh_receipt.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(p/'zhongguancun_route.fbx'))
obs=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert len(obs)==m['objects']
assert sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in obs)==m['triangles']
assert all(o.data.uv_layers and o.data.materials for o in obs)
assert all(p.area>1e-8 for o in obs for p in o.data.polygons)
r=dict(objects=len(obs),triangles=m['triangles'],roundtrip=True,uv=True,unreal_verified=False)
(p/'mesh_verification.json').write_text(json.dumps(r,indent=2));print(r)
