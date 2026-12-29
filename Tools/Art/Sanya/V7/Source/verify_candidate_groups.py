"""Reimport each actual FBX in a fresh scene and verify geometry/slots/UV/color/bounds."""
import bpy,sys,json,hashlib,math
from pathlib import Path
root=Path(sys.argv[sys.argv.index('--')+1]);e=json.loads((root/'manifest.json').read_text());receipt=[]
for a in e:
 f=root/a['file'];assert hashlib.sha256(f.read_bytes()).hexdigest()==a['sha256']
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(f),use_image_search=False)
 obs=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(obs)==a['objects'],(a['asset'],len(obs))
 tri=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in obs);assert tri==a['triangles'],(a['asset'],tri,a['triangles'])
 assert all(o.data.uv_layers and o.data.color_attributes and o.data.materials for o in obs),a['asset']
 assert all(p.area>=1e-10 for o in obs for p in o.data.polygons),a['asset']
 pts=[o.matrix_world@__import__('mathutils').Vector(v) for o in obs for v in o.bound_box];b=[[min(v[i] for v in pts) for i in range(3)],[max(v[i] for v in pts) for i in range(3)]];err=max(abs(x-y) for u,v in zip(b,a['bounds_m']) for x,y in zip(u,v));assert err<.02,(a['asset'],err,b,a['bounds_m'])
 slots=sorted({m.name for o in obs for m in o.data.materials});assert slots==a['materials'],(a['asset'],slots,a['materials'])
 receipt.append(dict(asset=a['asset'],triangles=tri,objects=len(obs),bounds_error_m=err,sha256=a['sha256'],materials=slots,zero_degenerate_faces=0,pass_roundtrip=True))
 print('Reimport',a['asset'],tri,flush=True)
(root/'verification.json').write_text(json.dumps(receipt,indent=2)+'\n');print('ROUNDTRIP PASSED',len(receipt),flush=True)
