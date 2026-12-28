"""Fixed-camera offline review. Actual Blender renders, not gameplay."""
import bpy,sys
from pathlib import Path
a=sys.argv[sys.argv.index('--')+1:];out=Path(a[0]);out.mkdir(exist_ok=True,parents=True)
mode=a[1] if len(a)>1 else 'v4'
s=bpy.context.scene
s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100
s.render.threads_mode='FIXED';s.render.threads=6;s.cycles.samples=40;s.cycles.use_denoising=False
cams=['Era_Facade','Haidian_Street','Microsoft_Facade'] if mode=='base' else ['Era_Facade','Haidian_Street','Microsoft_Facade','V4_Era_Storefront','V4_Haidian_Drive']+(['V5_Yuanzhong_Study','V5_EraFront'] if mode.startswith('v5') else [])
for cam in cams:
 f=out/(mode+'_'+cam+'.png')
 if f.is_file():continue
 s.camera=bpy.data.objects[cam];s.render.filepath=str(f);bpy.ops.render.render(write_still=True)
