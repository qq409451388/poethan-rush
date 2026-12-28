import bpy,sys
from pathlib import Path
O=Path(sys.argv[sys.argv.index('--')+1]);s=bpy.context.scene
s.cycles.use_denoising=False;s.render.resolution_x=960;s.render.resolution_y=540;s.cycles.samples=24;s.render.threads_mode='FIXED';s.render.threads=5
for n in ('MF_V6_FoothillDrive','MF_V6_UpperForest','MF_V6_VillageApproach','MF_Drive_CutBank','MF_V6_HighRidge','MF_V6_SummitVillage','MF_V6_FinishDrive','MF_V6_Aerial'):
 s.camera=bpy.data.objects[n];s.render.filepath=str(O/(n+'.png'));bpy.ops.render.render(write_still=True)
