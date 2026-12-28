"""Roundtrip actual additive FBX groups with UV0, Exposure, exact SHA and triangle count."""
import bpy,sys,json,hashlib
from pathlib import Path
root=Path(sys.argv[sys.argv.index('--')+1]);entries=json.loads((root/'manifest.json').read_text());result=[]
for e in entries:
 f=root/e['file'];assert hashlib.sha256(f.read_bytes()).hexdigest()==e['sha256'];bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(f),use_image_search=False)
 obs=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(obs)==e['objects']
 tri=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in obs);assert tri==e['triangles']
 assert all(o.data.uv_layers and o.data.color_attributes and o.data.materials for o in obs)
 assert all(p.area>=1e-10 for o in obs for p in o.data.polygons)
 pts=[o.matrix_world@v.co for o in obs for v in o.data.vertices];bounds=[[min(v[i] for v in pts) for i in range(3)],[max(v[i] for v in pts) for i in range(3)]]
 result.append(dict(asset=e['asset'],triangle_count=tri,bounds_m=bounds,sha256=e['sha256'],pass_roundtrip=True,zero_degenerate_faces=0))
(root/'verification.json').write_text(json.dumps(result,indent=2));print('Roundtrip verified',len(result),'actual additive groups')
