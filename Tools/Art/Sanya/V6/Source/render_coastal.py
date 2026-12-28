import bpy,sys
from pathlib import Path
O=Path(sys.argv[sys.argv.index('--')+1]);s=bpy.context.scene
s.render.resolution_x=1280;s.render.resolution_y=720;s.cycles.samples=28;s.cycles.use_denoising=False;s.render.threads_mode='FIXED';s.render.threads=5
for n in ('SY_V5_GardenDrive','SY_V6_GardenWalk','SY_V6_SeasidePergola','SY_V6_GardenDrive'):
 s.camera=bpy.data.objects[n];s.render.filepath=str(O/(n+'.png'));bpy.ops.render.render(write_still=True)
