import bpy,sys
from pathlib import Path
O=Path(sys.argv[sys.argv.index('--')+1]);O.mkdir(parents=True,exist_ok=True);s=bpy.context.scene;s.render.resolution_x=1280;s.render.resolution_y=720;s.cycles.samples=28;s.cycles.use_denoising=False;s.render.threads_mode='FIXED';s.render.threads=5
for n in ('V6_CompanyDrive','V6_CompanyReverse'):
 s.camera=bpy.data.objects[n];s.render.filepath=str(O/(n+'_V7c_baseline.png'));bpy.ops.render.render(write_still=True)
