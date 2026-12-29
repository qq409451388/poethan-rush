"""Automated arbitrary-hour Blender asset preview using actual weather-ready scenes.
Run: blender -b scene.blend -P Source/render_environment_v7.py -- --map zgc --hours 5.5,14.25,19.75 --weather clear --output /path
No vehicle physics, no UE runtime certification.
"""
import bpy,sys,math,random,argparse,json,csv,hashlib
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from environment_state import state
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--map',choices=['zgc','miaofeng','sanya'],required=True);p.add_argument('--hours',required=True)
p.add_argument('--weather',choices=['clear','rain','snow'],default='clear');p.add_argument('--intensity',type=float,default=1.0);p.add_argument('--camera');p.add_argument('--output',type=Path,required=True);p.add_argument('--samples',type=int,default=48);p.add_argument('--width',type=int,default=1280);p.add_argument('--threads',type=int,default=5);p.add_argument('--storm-hdri',action='store_true',help='Opt-in CC0 packed overcast sky for rain or snow, only if source exists');p.add_argument('--plowed-snow',action='store_true',help='Exact ZGC route UV mask retaining clear road centre; visual only');p.add_argument('--route-csv',type=Path,help='Optional explicit original route for portable offline asset package')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);assert a.map=='sanya','Sanya V7 only';a.output.mkdir(parents=True,exist_ok=True);s=bpy.context.scene
cams=dict(zgc='V4_Haidian_Drive',miaofeng='MF_Drive_CutBank',sanya='SY_V7_DriveReview');cam=bpy.data.objects[a.camera or cams[a.map]];s.camera=cam
s.render.resolution_x=a.width;s.render.resolution_y=round(a.width*9/16);s.render.resolution_percentage=100;s.cycles.samples=a.samples;s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.render.threads_mode='FIXED';s.render.threads=a.threads
for o in list(bpy.data.objects):
 if o.name.startswith('AUTO_Environment_'):bpy.data.objects.remove(o,do_unlink=True)
def light(name,kind,loc=(0,0,0),color=(1,1,1),energy=0):
 d=bpy.data.lights.new('AUTO_Environment_'+name,kind);d.energy=energy;d.color=color
 o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o);o.location=loc;return o
zgc_route=a.map=='zgc' and cam.name.startswith(('V6_','V7_','V8_'))
# Exact route mesh authored UV0.x is lateral metres / 2. Use a material-local
# plowing mask: compacted center snow, accumulated edges. No physics/collision effect.
if a.plowed_snow:
 assert zgc_route and a.weather=='snow','plowed mask supports exact V6/V7 route UV only'
 roadway=next(o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('ZGC_Road_Surface'))
 assert roadway.data.uv_layers and roadway.data.uv_layers.active
 mat=roadway.data.materials[0];assert mat.name.startswith('Asphalt') and mat.use_nodes
 mat=mat.copy();mat.name='V6_Plowed_Asphalt';roadway.data.materials[0]=mat
 n=mat.node_tree.nodes;l=mat.node_tree.links;val=n.get('SnowAmount');assert val
 links=[(lk.to_socket) for lk in val.outputs[0].links];assert links
 uv=n.new('ShaderNodeUVMap');uv.uv_map=roadway.data.uv_layers.active.name
 sep=n.new('ShaderNodeSeparateXYZ');l.new(uv.outputs[0],sep.inputs[0])
 ab=n.new('ShaderNodeMath');ab.operation='ABSOLUTE';l.new(sep.outputs['X'],ab.inputs[0])
 mask=n.new('ShaderNodeMapRange');mask.clamp=True;mask.interpolation_type='SMOOTHERSTEP';mask.inputs['From Min'].default_value=3.1;mask.inputs['From Max'].default_value=4.5;mask.inputs['To Min'].default_value=.12;mask.inputs['To Max'].default_value=.94;l.new(ab.outputs[0],mask.inputs['Value'])
 mix=n.new('ShaderNodeMath');mix.operation='MULTIPLY';l.new(val.outputs[0],mix.inputs[0]);l.new(mask.outputs[0],mix.inputs[1])
 for dest in links:l.new(mix.outputs[0],dest)
sun=bpy.data.objects.get('V6_Sun' if zgc_route else dict(zgc='Sun',miaofeng='MF_Sun',sanya='SY_Sun')[a.map])
if sun is None:sun=light('Sun','SUN')
moon=light('Moon','SUN',color=(.46,.61,1.));moon.rotation_euler=(-Vector((-.5,.35,.79))).to_track_quat('-Z','Y').to_euler()
lights=[]
if zgc_route:
 # V6 exact authored route lights (no old straight-block light coordinates).
 for o in list(bpy.data.objects):
  if o.type=='LIGHT' and o.name.startswith(('V6_StreetLamp','V7_StreetLamp','V8_LobbyArea','V8_EraEntryFill')):
   if (o.location-cam.location).length<300:lights.append((o,180. if o.name.startswith(('V8_LobbyArea','V8_EraEntryFill')) else 1350.))
   else:o.data.energy=0
 route=list(csv.DictReader((a.route_csv or Path(__file__).resolve().parent/'Zhongguancun/Route/route.csv').open()));q=route[8095];h=float(q['heading_rad']);X=Vector((math.cos(h),math.sin(h),0));Y=Vector((-math.sin(h),math.cos(h),0));pivot=Vector(tuple(float(q[k]) for k in ('x_m','y_m','z_m')))+Y*47
 # Source V5 Era building has active storefronts along its negative local Y facade.
 for j in range(16):
  pos=pivot+X*(-44+j*5.7)+Y*(-15.2)+Vector((0,0,3.55))
  if (pos-cam.location).length>220:continue
  o=light('EraShop','AREA',pos,(1,.77,.51));o.data.shape='RECTANGLE';o.data.size=3.5;o.data.size_y=1.3;o.rotation_euler=(-Y*.38+Vector((0,0,-1))).to_track_quat('-Z','Y').to_euler();lights.append((o,230.))
elif a.map=='zgc':
 for o in list(bpy.data.objects):
  if o.type=='LIGHT' and o.name.startswith('Lamp_'):lights.append((o,1200.))
 for j in range(16):
  o=light('Shop','AREA',(286+j*5.7,26.3,3.38),(1,.77,.51));o.data.shape='RECTANGLE';o.data.size=3.5;o.data.size_y=1.3;lights.append((o,150.))
elif a.map=='sanya':
 # Exact additional 12 km authored scene lamps, only camera-local preview.
 for o in list(bpy.data.objects):
  if o.type=='LIGHT' and o.name.startswith('SY_V5_StreetLamp'):
   if (o.location-cam.location).length<300:lights.append((o,1350.))
   else:o.data.energy=0
 route=list(csv.DictReader((a.route_csv or Path(__file__).resolve().parent.parent/'route/sanya.csv').open()));org=Vector(tuple(float(route[2500][k]) for k in ('x_m','y_m','z_m')))
 # Exact authored lamp positions, not a generic screen effect. Camera-local preview.
 for i in range(2515,4268,46):
  q=route[i];pos=Vector(tuple(float(q[k]) for k in ('x_m','y_m','z_m')))-org
  if (pos-cam.location).length>240:continue
  h=float(q['heading_rad'])
  for side in (-1,1):
   pt=pos+Vector((-math.sin(h)*side*9.48,math.cos(h)*side*9.48,6.76));o=light('StreetLamp','SPOT',pt,(1,.82,.59))
   o.data.spot_size=math.radians(105);o.data.spot_blend=.55;o.rotation_euler=Vector((math.sin(h)*side*.35,-math.cos(h)*side*.35,-1)).to_track_quat('-Z','Y').to_euler();lights.append((o,1350.))
if 'Drive' in cam.name or 'Street' in cam.name:
 q=cam.matrix_world.to_quaternion();f=q@Vector((0,0,-1));right=q@Vector((1,0,0))
 for i in (-1,1):
  o=light('Headlamp','SPOT',cam.location+f*1.4+right*i*.70+Vector((0,0,-.63 if a.map=='sanya' and cam.name.startswith('SY_V7_') else -1.34)),(1,.89,.75))
  o.data.spot_size=math.radians(67);o.data.spot_blend=.50;o.data.shadow_soft_size=.16;o.rotation_euler=(f+Vector((0,0,-.092))).to_track_quat('-Z','Y').to_euler();lights.append((o,4200.))
# A continuous world blend, with camera-visible procedural sky and original CC0 glossy HDRI
# only for maps where a packed source exists. No city photograph used as camera backplate.
previous_mist=(s.world.mist_settings.start,s.world.mist_settings.depth,s.world.mist_settings.falloff)
w=bpy.data.worlds.new('AUTO_Environment_World');s.world=w;w.use_nodes=True;n=w.node_tree.nodes;n.clear();l=w.node_tree.links
w.mist_settings.start,w.mist_settings.depth,w.mist_settings.falloff=previous_mist
sky=n.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_disc=False
daybg=n.new('ShaderNodeBackground');l.new(sky.outputs[0],daybg.inputs['Color'])
nightbg=n.new('ShaderNodeBackground');nightbg.inputs['Color'].default_value=(.028,.043,.082,1);nightbg.inputs['Strength'].default_value=.85
blend=n.new('ShaderNodeMixShader');l.new(nightbg.outputs[0],blend.inputs[1]);l.new(daybg.outputs[0],blend.inputs[2])
out=n.new('ShaderNodeOutputWorld');l.new(blend.outputs[0],out.inputs[0])
# Opt-in storm world uses locked CC0 pure-sky image only (no city backdrop).
storm=None
if a.storm_hdri and a.weather in ('rain','snow'):
 im=next((im for im in bpy.data.images if 'kloofendal_overcast_puresky' in im.name),None)
 assert im and im.packed_file,'locked packed overcast sky missing'
 tex=n.new('ShaderNodeTexEnvironment');tex.image=im
 storm=n.new('ShaderNodeMixRGB');storm.blend_type='MIX';storm.inputs[0].default_value=.94
 l.new(sky.outputs[0],storm.inputs[1]);l.new(tex.outputs[0],storm.inputs[2]);l.new(storm.outputs[0],daybg.inputs['Color'])
reflection=None
if a.map=='zgc':
 im=next((q for q in bpy.data.images if 'urban_street_01' in q.name),None)
 if im:
  t=n.new('ShaderNodeTexEnvironment');t.image=im;reflection=n.new('ShaderNodeBackground');l.new(t.outputs[0],reflection.inputs['Color'])
  ray=n.new('ShaderNodeLightPath');mix=n.new('ShaderNodeMixShader');l.new(ray.outputs['Is Glossy Ray'],mix.inputs[0]);l.new(blend.outputs[0],mix.inputs[1]);l.new(reflection.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs[0])
# Rain/snow particles are actual thin meshes in the preview camera frustum, not a 2D overlay.
def precip(kind,intensity):
 if kind=='clear' or intensity<=0:return None
 R=random.Random(42313);q=cam.matrix_world.to_quaternion();f=q@Vector((0,0,-1));right=q@Vector((1,0,0));up=q@Vector((0,1,0))
 V=[];F=[]
 for k in range(int((900 if kind=='rain' else 500)*intensity)):
  z=R.uniform(3.2,60);pos=cam.location+f*z+right*R.uniform(-.6,.6)*z+up*R.uniform(-.34,.34)*z;i=len(V)
  if kind=='rain':
   v=right*R.uniform(.002,.004);dv=Vector((.015,.02,-R.uniform(.12,.22)));V.extend([pos-v,pos+v,pos+dv+v*.5,pos+dv-v*.5]);F.append((i,i+1,i+2,i+3))
  else:
   rad=R.uniform(.009,.024);V.extend([pos+right*rad*math.cos(j*math.tau/6)+up*rad*math.sin(j*math.tau/6) for j in range(6)]);F.append(tuple(range(i,i+6)))
 mesh=bpy.data.meshes.new('AUTO_Environment_Precipitation');mesh.from_pydata(V,[],F);mesh.update();ob=bpy.data.objects.new(mesh.name,mesh);s.collection.objects.link(ob)
 m=bpy.data.materials.new(mesh.name);m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links;tr=n.new('ShaderNodeBsdfTransparent');pr=n.new('ShaderNodeBsdfPrincipled');pr.inputs['Base Color'].default_value=(.82,.86,.92,1);mix=n.new('ShaderNodeMixShader');mix.inputs[0].default_value=.19 if kind=='rain' else .65;l.new(tr.outputs[0],mix.inputs[1]);l.new(pr.outputs[0],mix.inputs[2]);o=n.new('ShaderNodeOutputMaterial');l.new(mix.outputs[0],o.inputs[0]);mesh.materials.append(m);return ob
rain=a.intensity if a.weather=='rain' else 0.;snow=a.intensity if a.weather=='snow' else 0.
receipt=[]
for hour in map(float,a.hours.split(',')):
 st=state(hour,18.3 if a.map=='sanya' else 40.0,rain=rain,snow=snow)
 for m in bpy.data.materials:
  if m.use_nodes:
   for key,v in [('Wetness',st['rain']),('SnowAmount',st['snow'])]:
    q=m.node_tree.nodes.get(key)
    if q:q.outputs[0].default_value=v
 day=st['daylight'];cloud=st['cloud'];sky.sun_elevation=max(math.radians(.5),st['elevation_rad']);sky.sun_rotation=st['azimuth_rad'];sky.dust_density=.95+1.2*cloud;sky.air_density=1.0+cloud*.20
 daybg.inputs['Strength'].default_value=(.40 if storm else st['ambient_gain']);blend.inputs[0].default_value=day
 sun.rotation_euler=(-Vector(st['sun_direction'])).to_track_quat('-Z','Y').to_euler();sun.data.energy=st['sun_energy'];warm=(1.,.73+.22*day,.48+.43*day);sun.data.color=warm
 moon.data.energy=st['moon_energy']
 if reflection:reflection.inputs['Strength'].default_value=.9*day*(1-.55*cloud)+.018*(1-day)
 for light0,power in lights:light0.data.energy=power*st['lamps']
 for mat,power in [('Office_Lit',1.8),('V6_WarmOffice',1.8),('Lamp_Diffuser',4.0),('V4_TrafficRed',.9),('V8_LobbyLight',2.2)]:
  m=bpy.data.materials.get(mat)
  if m and m.use_nodes:
   node=m.node_tree.nodes.get('Principled BSDF')
   if node:node.inputs['Emission Strength'].default_value=power*st['lamps']
 s.view_settings.exposure=(-.25 if storm else .15)+.35*(1-day)-.08*cloud
 particles=precip(a.weather,min(1,max(0,a.intensity)))
 f=a.output/f'{a.map}_{st["hour"]:05.2f}_{a.weather}.png';s.render.filepath=str(f);bpy.ops.render.render(write_still=True)
 receipt.append(dict(state=st,image=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),pixels=[s.render.resolution_x,s.render.resolution_y],samples=a.samples,storm_hdri=bool(storm),plowed_snow=a.plowed_snow,status='actual Blender offline; no UE'))
 if particles:bpy.data.objects.remove(particles,do_unlink=True)
(a.output/'auto_environment_receipt.json').write_text(json.dumps(receipt,indent=2))
