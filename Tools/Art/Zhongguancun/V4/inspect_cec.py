"""Read exact slots and geometry of the unchanged, committed CEC FBX."""
import bpy,sys,json,hashlib
from pathlib import Path
out=Path(sys.argv[sys.argv.index('--')+1]);here=Path(__file__).resolve().parent;p=here.parent/'CEC/ZGC_DANLING_CEC_HERO.fbx'
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(p))
obs=[o for o in bpy.context.scene.objects if o.type=='MESH'];slots=sorted({m.name for o in obs for m in o.data.materials})
pts=[o.matrix_world@v.co for o in obs for v in o.data.vertices];bounds=[[min(v[i] for v in pts) for i in range(3)],[max(v[i] for v in pts) for i in range(3)]]
x=dict(asset_id='ZGC_DANLING_CEC_HERO',file='../CEC/'+p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bounds_m=bounds,triangle_count=sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in obs),slots=slots)
(out/'cec_import_receipt.json').write_text(json.dumps(x,indent=2));print(x)
