"""Render actual fixed-review camera images through Cycles, 35 mm / 1.2m above surface.
Usage: blender -b source-or-final.blend -P render_review.py -- out route.csv before|after samples comma_camera_names
Before/after share camera transform, resolution and sample count. Lighting/material changes are intended.
"""
import bpy,sys,hashlib,json,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from scene import review_cameras
a=sys.argv[sys.argv.index('--')+1:];out=Path(a[0]).resolve();route=Path(a[1]).resolve();phase=a[2];samples=int(a[3]);cams=a[4].split(',');threads=int(a[5]) if len(a)>5 else 3;out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene
if phase=='before':review_cameras(route)
s.render.engine='CYCLES';s.cycles.device='CPU';s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.cycles.adaptive_threshold=.02;s.render.threads_mode='FIXED';s.render.threads=threads;s.render.image_settings.file_format='PNG'
s.cycles.use_persistent_data=False
rec=[]
for cam in cams:
 s.camera=bpy.data.objects[cam];assert s.camera.data.lens==35
 f=out/f'{cam}_{phase}.png';s.render.filepath=str(f);t=time.monotonic();bpy.ops.render.render(write_still=True)
 rec.append(dict(phase=phase,camera=cam,location=list(s.camera.location),rotation_euler=list(s.camera.rotation_euler),lens_mm=35,camera_height_m=1.2,samples=samples,denoising='OIDN',pixels=[960,540],actual_seconds=time.monotonic()-t,status='actual Cycles offline rendering; no UE',image=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
 (out/f'render_{phase}_receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
 print('ACTUAL_RENDER',phase,cam,rec[-1]['actual_seconds'],flush=True)
