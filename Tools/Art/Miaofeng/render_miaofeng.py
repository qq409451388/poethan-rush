"""Matched real Blender camera renders. Wetness / snowfall are preview-only visual effects.
No simulation of vehicle grip. Original particle streak meshes are preview-only.
"""
import bpy,sys,math,random,os
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1])
s=bpy.context.scene
s.cycles.samples=48;s.cycles.use_denoising=False;s.render.threads_mode='FIXED';s.render.threads=int(os.environ.get("RUSH_PREVIEW_THREADS","5"))
s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100
def render(cam,name,samples=48):
    if (out/name).is_file():
        print('Retain existing frame',name,flush=True);return
    s.camera=bpy.data.objects[cam];s.cycles.samples=samples
    s.render.filepath=str(out/name)
    bpy.ops.render.render(write_still=True)
def ensure_weather(m):
    if not m.use_nodes or m.node_tree.nodes.get('Wetness'):return
    n=m.node_tree.nodes;l=m.node_tree.links;p=next((x for x in n if x.type=='BSDF_PRINCIPLED'),None)
    if not p:return
    wet=n.new('ShaderNodeValue');wet.name='Wetness';wet.outputs[0].default_value=0
    snow=n.new('ShaderNodeValue');snow.name='SnowAmount';snow.outputs[0].default_value=0
    src=p.inputs['Base Color'];rough=p.inputs['Roughness']
    col=src.links[0].from_socket if src.is_linked else tuple(src.default_value)
    rv=rough.links[0].from_socket if rough.is_linked else float(rough.default_value)
    mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';l.new(wet.outputs[0],mix.inputs[0]);mix.inputs[2].default_value=(.53,.56,.58,1)
    if hasattr(col,'node'):l.new(col,mix.inputs[1])
    else:mix.inputs[1].default_value=col
    rr=n.new('ShaderNodeMixRGB');l.new(wet.outputs[0],rr.inputs[0]);rr.inputs[2].default_value=(.37,.37,.37,1)
    if hasattr(rv,'node'):l.new(rv,rr.inputs[1])
    else:rr.inputs[1].default_value=(rv,rv,rv,1)
    geo=n.new('ShaderNodeNewGeometry');sep=n.new('ShaderNodeSeparateXYZ');l.new(geo.outputs['Normal'],sep.inputs[0])
    ramp=n.new('ShaderNodeMapRange');ramp.clamp=True;ramp.inputs['From Min'].default_value=.38;ramp.inputs['From Max'].default_value=.92;l.new(sep.outputs['Z'],ramp.inputs[0])
    uv=n.new('ShaderNodeTexCoord');noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=.75;l.new(uv.outputs['Object'],noise.inputs[0])
    mask=n.new('ShaderNodeMath');mask.operation='MULTIPLY';l.new(ramp.outputs[0],mask.inputs[0]);l.new(noise.outputs['Fac'],mask.inputs[1])
    sf=n.new('ShaderNodeMath');sf.operation='MULTIPLY';l.new(mask.outputs[0],sf.inputs[0]);l.new(snow.outputs[0],sf.inputs[1])
    mixsnow=n.new('ShaderNodeMixRGB');l.new(sf.outputs[0],mixsnow.inputs[0]);l.new(mix.outputs[0],mixsnow.inputs[1]);mixsnow.inputs[2].default_value=(.86,.90,.93,1)
    l.new(mixsnow.outputs[0],src);l.new(rr.outputs[0],rough)
for m in bpy.data.materials:
    if m.name.startswith('MF_'):ensure_weather(m)
def weather(wet,snow):
    for m in bpy.data.materials:
        if m.use_nodes:
            for k,v in [('Wetness',wet),('SnowAmount',snow)]:
                n=m.node_tree.nodes.get(k)
                if n:n.outputs[0].default_value=v
sun=bpy.data.objects['MF_Sun'];bg=s.world.node_tree.nodes['MF_Background']
sky=s.world.node_tree.nodes['MF_Sky']
def particle_mesh(kind):
    rng=random.Random(8124 if kind=='rain' else 7824)
    cam=bpy.data.objects['MF_Drive_CutBank'];q=cam.matrix_world.to_quaternion()
    f=q@Vector((0,0,-1));right=q@Vector((1,0,0));up=q@Vector((0,1,0));C=cam.location
    V=[];F=[]
    for i in range(1050 if kind=='rain' else 600):
        z=rng.uniform(2.5,65.0);a=rng.uniform(-.62,.62)*z;b=rng.uniform(-.36,.36)*z
        p=C+f*z+right*a+up*b
        if kind=='rain':
            width=rng.uniform(.002,.0045);d=Vector((.016,.026,-rng.uniform(.10,.23)));r=right*width
            k=len(V);V.extend([p-r,p+r,p+d+r*.65,p+d-r*.65]);F.append((k,k+1,k+2,k+3))
        else:
            size=rng.uniform(.009,.026)
            k=len(V);V.extend([p+right*math.cos(j*math.tau/6)*size+up*math.sin(j*math.tau/6)*size for j in range(6)]);F.append(tuple(range(k,k+6)))
    me=bpy.data.meshes.new('PREVIEW_'+kind);me.from_pydata(V,[],F);me.update()
    o=bpy.data.objects.new('PREVIEW_'+kind,me);s.collection.objects.link(o)
    m=bpy.data.materials.new('PREVIEW_Precip_'+kind);m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links
    transp=n.new('ShaderNodeBsdfTransparent');p=n.new('ShaderNodeBsdfPrincipled');p.inputs['Base Color'].default_value=(.73,.81,.90,1);p.inputs['Roughness'].default_value=.8
    mix=n.new('ShaderNodeMixShader');mix.inputs[0].default_value=.20 if kind=='rain' else .68;l.new(transp.outputs[0],mix.inputs[1]);l.new(p.outputs[0],mix.inputs[2]);outp=n.new('ShaderNodeOutputMaterial');l.new(mix.outputs[0],outp.inputs[0]);me.materials.append(m)
    return o
# Save the neutral weather-ready scene before any expensive captures.
weather(0,0);s.camera=bpy.data.objects['MF_Drive_CutBank']
if not (out/'Miaofeng_WeatherReady.blend').is_file():
    bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'Miaofeng_WeatherReady.blend'),compress=True)
if os.environ.get('RUSH_WEATHER_PREP_ONLY')=='1':
    print('Neutral weather-ready model saved; no weather render asserted',flush=True);sys.exit(0)
render('MF_Drive_CutBank','01_cutbank_day.png')
if os.environ.get('RUSH_PREVIEW_CRITICAL_ONLY')!='1':
    render('MF_Drive_Village','02_village_day.png')
    render('MF_Drive_Valley','03_valley_day.png')
    render('MF_Aerial','04_aerial_day.png',32)
# Rain: visible world-space precipitation streaks and road material wet response.
weather(.94,0);sun.data.energy=.39;sun.data.color=(.81,.88,1.);bg.inputs['Strength'].default_value=.33
for m in s.world.node_tree.nodes:
    if m.type=='MIX_RGB':m.inputs[2].default_value=(.95,1.05,1.13,1)
rain=particle_mesh('rain')
render('MF_Drive_CutBank','05_cutbank_rain.png')
bpy.data.objects.remove(rain,do_unlink=True)
# Snow: upward exposed surfaces, stochastic patch response, darker track in the driving lane.
weather(.24,1.);sun.data.energy=.8;sun.data.color=(.87,.93,1.);bg.inputs['Strength'].default_value=.49
snow=particle_mesh('snow')
render('MF_Drive_CutBank','06_cutbank_snow.png')
bpy.data.objects.remove(snow,do_unlink=True)
# Night: independent original blue moon and preview-only paired warm headlamps.
weather(0,0);n=s.world.node_tree.nodes;l=s.world.node_tree.links
for link in list(bg.inputs['Color'].links):l.remove(link)
bg.inputs['Color'].default_value=(.042,.061,.115,1);bg.inputs['Strength'].default_value=1.0;s.view_settings.exposure=.35
sun.data.energy=.14;sun.data.color=(.42,.60,1.)
cam=bpy.data.objects['MF_Drive_CutBank'];q=cam.matrix_world.to_quaternion();f=q@Vector((0,0,-1));r=q@Vector((1,0,0))
for side in (-1,1):
    d=bpy.data.lights.new('PREVIEW_Headlight','SPOT');d.energy=4800;d.color=(1.,.86,.67);d.spot_size=math.radians(67);d.spot_blend=.48;d.shadow_soft_size=.16
    o=bpy.data.objects.new('PREVIEW_Headlight',d);s.collection.objects.link(o)
    o.location=cam.location+f*1.4+r*.75*side+Vector((0,0,-1.30))
    o.rotation_euler=(f+Vector((0,0,-.10))).to_track_quat('-Z','Y').to_euler()
render('MF_Drive_CutBank','08_cutbank_night_headlamp.png',48)
