"""Round-trip independent hero FBX geometry and meter-space bounds."""
import bpy, json, sys, hashlib
from pathlib import Path
root=Path(sys.argv[sys.argv.index('--')+1])/'heroes'
assets=json.loads((root/'manifest.json').read_text());out=[]
for a in assets:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    p=root/a['file']
    assert hashlib.sha256(p.read_bytes()).hexdigest()==a['sha256']
    bpy.ops.import_scene.fbx(filepath=str(p))
    mesh=[o for o in bpy.context.scene.objects if o.type=='MESH']
    assert len(mesh)==a['objects']
    assert sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in mesh)==a['triangles']
    assert all(o.data.uv_layers and o.data.color_attributes and o.data.materials for o in mesh)
    pts=[o.matrix_world@v.co for o in mesh for v in o.data.vertices]
    mn=[min(v[i] for v in pts) for i in range(3)];mx=[max(v[i] for v in pts) for i in range(3)]
    assert max(map(abs,mn[:2]+mx[:2]))<100, (a['asset_id'],mn,mx)
    assert mn[2]>-.25 and mx[2]>15, (a['asset_id'],mn,mx)
    out.append(dict(asset_id=a['asset_id'],bounds_m=[mn,mx],triangle_count=a['triangles'],uv=True,exposure=True,pass_roundtrip=True))
(root/'verification.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
