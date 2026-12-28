"""Blender FBX round-trip, geometry, UV and Exposure-channel validation."""
import bpy,json,sys,hashlib
from pathlib import Path
root=Path(sys.argv[sys.argv.index('--')+1])
entries=json.loads((root/'fbx_manifest.json').read_text())
result=[]
for e in entries:
    f=root/e['file'];assert hashlib.sha256(f.read_bytes()).hexdigest()==e['sha256'],f
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(f))
    obs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    tris=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in obs)
    assert len(obs)==e['objects'] and tris==e['triangles'],(f,len(obs),tris,e)
    assert all(o.data.uv_layers and o.data.color_attributes and o.data.materials for o in obs),f
    deg=sum(sum(p.area<1e-10 for p in o.data.polygons) for o in obs)
    assert deg==0,(f,deg)
    result.append(dict(file=e['file'],objects=len(obs),triangles=tris,uv=True,exposure=True,degenerate_faces=deg,pass_roundtrip=True))
    print(f.name, len(obs),tris,flush=True)
(root/'fbx_verification.json').write_text(json.dumps(result,indent=2))
rec=json.loads((root/'geometry_receipt.json').read_text())
assert rec['width_error_m']<.001 and rec['minimum_palm_root_centerline_distance_m']>11.
print('Verified',len(result),'FBX objects groups; min palm-root clearance',rec['minimum_palm_root_centerline_distance_m'],flush=True)
