"""Run inside Blender 4.3.2 with original V6b scene open. No original file overwrite."""
import bpy,sys,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from refine_geometry import refine
from materials import apply
from fix_ocean_underlay import repair
from scene import review_cameras,cycles_style
A=sys.argv[sys.argv.index('--')+1:];out=Path(A[0]).resolve();r=Path(A[1]).resolve();assert out.is_dir()
print('SY_V7 geometry start',flush=True)
rec=refine(r);proof=repair(r,out);rec['ocean']['shore_and_border_points']=proof['shore_and_outer_edge_points'];rec['ocean']['shore_border_max_offset_m']=proof['shore_and_outer_edge_max_offset_m'];rec['ocean']['max_wave_offset_m']=proof['max_wave_offset_m'];rec['ocean']['new_z_range']=proof['new_z_range'];rec['ocean']['underlay_clearance']=proof;print('SY_V7 geometry',json.dumps(rec)[:4000],flush=True)
(out/'geometry_receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
matreceipt=apply(out/'Textures');(out/'material_receipt.json').write_text(json.dumps(matreceipt,indent=2)+'\n');print('SY_V7 materials',len(matreceipt),flush=True)
cameras=review_cameras(r);style=cycles_style();(out/'render_settings_receipt.json').write_text(json.dumps({'render':style,'cameras':cameras},indent=2)+'\n')
for i in bpy.data.images:
 if i.source=='FILE' and i.users and not i.packed_file:
  raise RuntimeError('unpacked image '+i.name)
bpy.context.scene['SY_V7_STATUS']='editable Blender candidate with localized hero geometry; no UE or final art acceptance'
file=out/'Sanya_V7_Cycles_Coastal_Study.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
print('SY_V7 saved',file.stat().st_size,hashlib.sha256(file.read_bytes()).hexdigest(),flush=True)
