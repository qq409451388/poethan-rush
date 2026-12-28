"""Optional actual Blender high-sample lighting review on the same V8b assets.
Not a game screenshot, and not a claim of real Beijing sun orientation."""
import bpy,sys,math,json,hashlib
from pathlib import Path
from mathutils import Vector
O=Path(sys.argv[sys.argv.index('--')+1]);O.mkdir(parents=True,exist_ok=True);s=bpy.context.scene
n=s.world.node_tree.nodes;im=next(i for i in bpy.data.images if 'hilly_terrain_01_puresky_2k' in i.name and i.packed_file);n['V4_Sky'].image=im
n['V4_Background'].inputs['Strength'].default_value=.74;n['V5_ReflectionBackground'].inputs['Strength'].default_value=.72
sun=bpy.data.objects['V6_Sun'];sun.data.energy=2.35;sun.data.angle=math.radians(2.2);sun.data.color=(1.,.96,.87)
s.view_settings.exposure=-.06
try:s.view_settings.look='AgX - Medium High Contrast'
except:pass
s.render.engine='CYCLES';s.cycles.samples=64;s.cycles.use_denoising=False;s.render.resolution_x=1440;s.render.resolution_y=810;s.render.resolution_percentage=100;s.render.threads_mode='FIXED';s.render.threads=6
rec=[]
for camera,direction in [('V6_CompanyDrive',(.22,-.79,.58)),('V8_HaixingStreetDetail',(-.32,.67,.66))]:
 s.camera=bpy.data.objects[camera];sun.rotation_euler=(-Vector(direction)).to_track_quat('-Z','Y').to_euler()
 p=O/(camera+'_lighting_review.png');s.render.filepath=str(p);bpy.ops.render.render(write_still=True);rec.append(dict(camera=camera,actual_blender_offline=True,sky=im.name,lighting='independent lighting review; not exact time or UE',samples=s.cycles.samples,pixels=[s.render.resolution_x,s.render.resolution_y],direction=direction,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),file=p.name))
(O/'lighting_review_receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
