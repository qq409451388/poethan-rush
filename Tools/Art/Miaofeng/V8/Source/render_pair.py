"""Render matched fixed camera from V7b or V8. Same Cycles review lighting, exposure, lens, geometry position."""
import bpy,sys,csv
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from render_settings import setup
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]);O.mkdir(parents=True,exist_ok=True);mode=A[1]
r=np.array([[float(q[k]) for k in ('x_m','y_m','z_m','heading_rad')] for q in csv.DictReader(open(A[2]))]);r[:,:3]-=r[800,:3].copy()
s=bpy.context.scene
o=bpy.data.objects.get('MF_V8_UpperForest_40mm')
if not o:o=bpy.data.objects.new('MF_V8_UpperForest_40mm',bpy.data.cameras.new('MF_V8_UpperForest_40mm'));s.collection.objects.link(o)
setup(s,o,r,2921,-1.1,1.2,40)
if '--save-review' in A:
 bpy.ops.wm.save_as_mainfile(filepath=str((O/'Miaofeng_V8_Cycles_Art_Review_Final.blend').resolve()),compress=True)
if '--quick-oidn' in A:
 s.render.resolution_x=960;s.render.resolution_y=540;s.cycles.samples=12
 s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE'
 s.cycles.volume_step_rate=3.0
 for vl in s.view_layers:
  if hasattr(vl.cycles,'use_denoising'):vl.cycles.use_denoising=True
if '--diagnostic' in A:
 s.render.resolution_x=640;s.render.resolution_y=360;s.cycles.samples=6
s.render.filepath=str((O/f'MF_V8_Matched_{mode}.png').resolve())
bpy.ops.render.render(write_still=True)
