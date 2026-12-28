"""Actual matched offline captures; shader nodes are Blender only, not UE runtime."""
import bpy,sys,math,random
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1]);s=bpy.context.scene
s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100
s.render.threads_mode='FIXED';s.render.threads=6;s.cycles.samples=48;s.cycles.use_denoising=False
world=s.world;n=world.node_tree.nodes;l=world.node_tree.links
sky=n['V4_Sky'];bg=n['V4_Background'];sun=bpy.data.objects['Sun'];refl=n.get('V5_ReflectionBackground');refltex=n.get('V5_ReflectionEnvironment')
def im(name):return next(i for i in bpy.data.images if name in i.name)
def control(m):
 if not m.use_nodes or any(k in m.name for k in ('Glass','Office_Lit','Lamp','Interior','Traffic','Sign','Blind','Door')):return
 n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
 if p is None:return
 if n.get('Wetness'):return
 wet=n.new('ShaderNodeValue');wet.name='Wetness';wet.outputs[0].default_value=0
 snow=n.new('ShaderNodeValue');snow.name='SnowAmount';snow.outputs[0].default_value=0
 col=p.inputs['Base Color'];rough=p.inputs['Roughness'];base=col.links[0].from_socket if col.is_linked else tuple(col.default_value);r0=rough.links[0].from_socket if rough.is_linked else rough.default_value
 geo=n.new('ShaderNodeNewGeometry');noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=.45;noise.inputs['Detail'].default_value=3;l.new(geo.outputs['Position'],noise.inputs['Vector'])
 rr=n.new('ShaderNodeMapRange');rr.inputs['From Min'].default_value=.22;rr.inputs['From Max'].default_value=.70;rr.inputs['To Min'].default_value=.13;rr.inputs['To Max'].default_value=.43;l.new(noise.outputs['Fac'],rr.inputs['Value'])
 mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';l.new(wet.outputs[0],mix.inputs[0])
 if hasattr(base,'node'):l.new(base,mix.inputs[1])
 else:mix.inputs[1].default_value=base
 mix.inputs[2].default_value=(.52,.57,.62,1)
 wr=n.new('ShaderNodeMixRGB');l.new(wet.outputs[0],wr.inputs[0])
 if hasattr(r0,'node'):l.new(r0,wr.inputs[1])
 else:wr.inputs[1].default_value=(r0,r0,r0,1)
 l.new(rr.outputs[0],wr.inputs[2])
 # Snow preferentially exposed upward; occlusion and local noise reduce sheltered facade deposits.
 sep=n.new('ShaderNodeSeparateXYZ');l.new(geo.outputs['Normal'],sep.inputs[0])
 up=n.new('ShaderNodeMapRange');up.clamp=True;up.inputs['From Min'].default_value=.42;up.inputs['From Max'].default_value=.90;l.new(sep.outputs['Z'],up.inputs['Value'])
 ao=n.new('ShaderNodeAmbientOcclusion');ao.inputs['Distance'].default_value=1.4;ao.samples=8
 mul=n.new('ShaderNodeMath');mul.operation='MULTIPLY';l.new(up.outputs[0],mul.inputs[0]);l.new(ao.outputs['AO'],mul.inputs[1])
 patch=n.new('ShaderNodeMapRange');patch.inputs['From Min'].default_value=.28;patch.inputs['From Max'].default_value=.66;patch.inputs['To Min'].default_value=.25;patch.inputs['To Max'].default_value=.94;l.new(noise.outputs['Fac'],patch.inputs['Value'])
 comp=n.new('ShaderNodeMath');comp.operation='MULTIPLY';l.new(mul.outputs[0],comp.inputs[0]);l.new(patch.outputs[0],comp.inputs[1])
 if 'Asphalt' in m.name or 'Marking' in m.name:
  pos=n.new('ShaderNodeSeparateXYZ');l.new(geo.outputs['Position'],pos.inputs[0]);absY=n.new('ShaderNodeMath');absY.operation='ABSOLUTE';l.new(pos.outputs['Y'],absY.inputs[0])
  side=n.new('ShaderNodeMapRange');side.clamp=True;side.inputs['From Min'].default_value=5.8;side.inputs['From Max'].default_value=9.5;side.inputs['To Min'].default_value=.08;side.inputs['To Max'].default_value=.92;l.new(absY.outputs[0],side.inputs['Value'])
  r=n.new('ShaderNodeMath');r.operation='MULTIPLY';l.new(comp.outputs[0],r.inputs[0]);l.new(side.outputs[0],r.inputs[1]);comp=r
 fac=n.new('ShaderNodeMath');fac.operation='MULTIPLY';l.new(comp.outputs[0],fac.inputs[0]);l.new(snow.outputs[0],fac.inputs[1])
 sm=n.new('ShaderNodeMixRGB');l.new(fac.outputs[0],sm.inputs[0]);l.new(mix.outputs[0],sm.inputs[1]);sm.inputs[2].default_value=(.85,.90,.94,1);l.new(sm.outputs[0],col)
 sr=n.new('ShaderNodeMixRGB');l.new(fac.outputs[0],sr.inputs[0]);l.new(wr.outputs[0],sr.inputs[1]);sr.inputs[2].default_value=(.77,.77,.77,1);l.new(sr.outputs[0],rough)
for m in bpy.data.materials:control(m)
def weather(w,sn):
 for m in bpy.data.materials:
  if m.use_nodes:
   for k,v in [('Wetness',w),('SnowAmount',sn)]:
    p=m.node_tree.nodes.get(k)
    if p:p.outputs[0].default_value=v
def render(name):
 f=out/name
 if f.is_file():return
 s.camera=bpy.data.objects['V4_Haidian_Drive'];s.render.filepath=str(f);bpy.ops.render.render(write_still=True)
def precipitation(kind):
 rng=random.Random(5328)
 cam=bpy.data.objects['V4_Haidian_Drive'];q=cam.matrix_world.to_quaternion();f=q@Vector((0,0,-1));r=q@Vector((1,0,0));u=q@Vector((0,1,0))
 V=[];F=[]
 for i in range(900 if kind=='rain' else 520):
  z=rng.uniform(3.5,75);p=cam.location+f*z+r*rng.uniform(-.60,.60)*z+u*rng.uniform(-.34,.34)*z;i0=len(V)
  if kind=='rain':
   w=r*rng.uniform(.0018,.0043);d=Vector((.012,.024,-rng.uniform(.10,.24)));V.extend([p-w,p+w,p+d+w*.6,p+d-w*.6]);F.append((i0,i0+1,i0+2,i0+3))
  else:
   a=rng.uniform(.009,.022);V.extend([p+r*a*math.cos(j*math.tau/6)+u*a*math.sin(j*math.tau/6) for j in range(6)]);F.append(tuple(range(i0,i0+6)))
 me=bpy.data.meshes.new('V4_PreviewParticle'+kind);me.from_pydata(V,[],F);me.update();ob=bpy.data.objects.new(me.name,me);s.collection.objects.link(ob)
 m=bpy.data.materials.new(me.name);m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links
 tr=n.new('ShaderNodeBsdfTransparent');p=n.new('ShaderNodeBsdfPrincipled');p.inputs['Base Color'].default_value=(.80,.86,.92,1);p.inputs['Roughness'].default_value=.70
 mix=n.new('ShaderNodeMixShader');mix.inputs[0].default_value=.18 if kind=='rain' else .64;l.new(tr.outputs[0],mix.inputs[1]);l.new(p.outputs[0],mix.inputs[2]);o=n.new('ShaderNodeOutputMaterial');l.new(mix.outputs[0],o.inputs[0]);me.materials.append(m);return ob
weather(0,0);s.camera=bpy.data.objects['V4_Haidian_Drive']
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'Zhongguancun_WeatherReady.blend'),compress=True)
render('weather_01_day.png')
sky.image=im('kloofendal_overcast_puresky');bg.inputs['Strength'].default_value=1.0;sun.data.energy=.35;sun.data.color=(.86,.92,1.);s.view_settings.exposure=.20
if refl:refl.inputs['Strength'].default_value=.55;refltex.image=sky.image
weather(.90,0);p=precipitation('rain');render('weather_02_rain.png');bpy.data.objects.remove(p,do_unlink=True)
weather(.10,1);sun.data.energy=.70;p=precipitation('snow');render('weather_03_snow.png');bpy.data.objects.remove(p,do_unlink=True)
# Actual matched evening light: keep independent neutral scene, real lamp positions.
weather(0,0)
for link in list(bg.inputs['Color'].links):l.remove(link)
bg.inputs['Color'].default_value=(.038,.053,.10,1);bg.inputs['Strength'].default_value=.65
if refl:refl.inputs['Strength'].default_value=.025
sun.data.energy=.09;sun.data.color=(.43,.56,.90);s.view_settings.exposure=.55
for o in list(bpy.data.objects):
 if o.type=='LIGHT' and o.name.startswith('Lamp_'):
  o.data.energy=1200;o.data.color=(1,.83,.63);o.data.shadow_soft_size=.20
# Store lights align to actual sixteen bays; not baked into physical assets.
for i in range(16):
 x=286+i*5.7;d=bpy.data.lights.new('V4_PreviewShop','AREA');d.energy=150;d.color=(1,.77,.51);d.shape='RECTANGLE';d.size=3.5;d.size_y=1.3
 o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o);o.location=(x,26.3,3.38);o.rotation_euler=(0,0,0)
for name,power in [('Office_Lit',2.0),('Lamp_Diffuser',5.),('V4_TrafficRed',.8)]:
 m=bpy.data.materials.get(name)
 if m:m.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=power
cam=bpy.data.objects['V4_Haidian_Drive'];q=cam.matrix_world.to_quaternion();f=q@Vector((0,0,-1));r=q@Vector((1,0,0))
for i in (-1,1):
 d=bpy.data.lights.new('V4_PreviewHeadlamp','SPOT');d.energy=3200;d.color=(1,.89,.75);d.spot_size=math.radians(68);d.spot_blend=.55;d.shadow_soft_size=.13
 o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o);o.location=cam.location+f*1.8+r*i*.65+Vector((0,0,-1.35));o.rotation_euler=(f+Vector((0,0,-.07))).to_track_quat('-Z','Y').to_euler()
render('weather_04_night.png')
