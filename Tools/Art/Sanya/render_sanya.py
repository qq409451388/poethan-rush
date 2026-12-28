"""Offscreen actual asset renders. Original weather meshes, CC0 sky lighting.
Rain/snow are fictional visual modes in Sanya; no changes to driving physics.
"""
import bpy,sys,math,random,csv
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1])
s=bpy.context.scene
s.render.threads_mode='FIXED';s.render.threads=5;s.cycles.samples=48;s.cycles.use_denoising=False
s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100
world=s.world;n=world.node_tree.nodes;l=world.node_tree.links
sky=n['SY_Sky'];bg=n['SY_Background'];sun=bpy.data.objects['SY_Sun']
def im(name):
    existing=next((i for i in bpy.data.images if name in i.name),None)
    if existing is None:
        files=list((Path(__file__).resolve().parent/'textures').glob(name+'*.exr'))
        if len(files)!=1:raise RuntimeError('Missing or ambiguous HDRI: '+name)
        existing=bpy.data.images.load(str(files[0]),check_existing=True)
        existing.pack()
    existing.use_fake_user=True
    return existing
def render(cam,name,samples=48):
    if (out/name).is_file():return
    s.camera=bpy.data.objects[cam];s.cycles.samples=samples
    s.render.filepath=str(out/name);bpy.ops.render.render(write_still=True)
def weather(wet,snow):
    for m in bpy.data.materials:
        if m.use_nodes:
            for name,v in [('Wetness',wet),('SnowAmount',snow)]:
                node=m.node_tree.nodes.get(name)
                if node:node.outputs[0].default_value=v
def day():
    sky.image=im('kloofendal_48d_partly_cloudy_puresky')
    bg.inputs['Strength'].default_value=1.85
    sun.data.energy=3.25;sun.data.color=(1.,.96,.87)
    s.view_settings.exposure=.15
    weather(0,0)
def precipitation(kind,count):
    rng=random.Random(8107 if kind=='rain' else 8154)
    cam=bpy.data.objects['SY_Drive_Beach'];q=cam.matrix_world.to_quaternion();f=q@Vector((0,0,-1));r=q@Vector((1,0,0));u=q@Vector((0,1,0));C=cam.location
    V=[];F=[]
    for _ in range(count):
        z=rng.uniform(3.,55.);p=C+f*z+r*rng.uniform(-.58,.58)*z+u*rng.uniform(-.34,.34)*z
        if kind=='rain':
            width=rng.uniform(.002,.0045);d=Vector((.02,.015,-rng.uniform(.08,.19)));w=r*width;j=len(V)
            V.extend([p-w,p+w,p+d+w*.5,p+d-w*.5]);F.append((j,j+1,j+2,j+3))
        else:
            size=rng.uniform(.009,.030);j=len(V);V.extend([p+r*math.cos(i*math.tau/5)*size+u*math.sin(i*math.tau/5)*size for i in range(5)]);F.append(tuple(range(j,j+5)))
    me=bpy.data.meshes.new('SY_PREVIEW_'+kind);me.from_pydata(V,[],F);me.update()
    o=bpy.data.objects.new(me.name,me);s.collection.objects.link(o)
    m=bpy.data.materials.new(me.name);m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links
    tr=n.new('ShaderNodeBsdfTransparent');p=n.new('ShaderNodeBsdfPrincipled');p.inputs['Base Color'].default_value=(.75,.82,.9,1);p.inputs['Roughness'].default_value=.65
    x=n.new('ShaderNodeMixShader');x.inputs[0].default_value=.17 if kind=='rain' else .7;l.new(tr.outputs[0],x.inputs[1]);l.new(p.outputs[0],x.inputs[2])
    y=n.new('ShaderNodeOutputMaterial');l.new(x.outputs[0],y.inputs[0]);me.materials.append(m)
    return o
day()
# Preserve non-active packed weather skies alongside the day sky.
for name in ('kloofendal_overcast_puresky','hilly_terrain_01_puresky'):im(name)
s.camera=bpy.data.objects['SY_Drive_Beach']
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Sanya_WeatherReady.blend'),compress=True)
render('SY_Drive_Beach','02_beach_day_corrected.png',40)
render('SY_PierView','03_pier_day.png',40)
render('SY_Drive_Market','04_market_day.png',40)
render('SY_Drive_Wheel','05_wheel_day.png',40)
render('SY_Aerial','06_aerial_day.png',32)
# Match the daytime beach camera for rainy, hypothetical snowy and dusk states.
sky.image=im('kloofendal_overcast_puresky');bg.inputs['Strength'].default_value=1.5
sun.data.energy=.32;sun.data.color=(.88,.93,1.);s.view_settings.exposure=.12
weather(.95,0);o=precipitation('rain',650);render('SY_Drive_Beach','07_beach_rain.png',40);bpy.data.objects.remove(o,do_unlink=True)
weather(.12,1);sun.data.energy=.60;o=precipitation('snow',420);render('SY_Drive_Beach','08_beach_fictional_snow.png',40);bpy.data.objects.remove(o,do_unlink=True)
sky.image=im('hilly_terrain_01_puresky');bg.inputs['Strength'].default_value=1.0;sun.data.energy=.68;sun.data.color=(1,.66,.38)
weather(.05,0);render('SY_Drive_Beach','09_beach_dusk.png',48)
# Night proof: blue ambient environment with preview-only paired headlamps.
for link in list(bg.inputs['Color'].links):l.remove(link)
bg.inputs['Color'].default_value=(.038,.058,.115,1);bg.inputs['Strength'].default_value=.75
sun.data.energy=.12;sun.data.color=(.44,.58,1.);weather(0,0)
# Match the actual modeled street-lamp head locations, not arbitrary light blobs.
route=list(csv.DictReader((Path(__file__).resolve().parent/'route/sanya.csv').open()))
org=Vector(tuple(float(route[2500][a]) for a in ('x_m','y_m','z_m')))
for station in range(2515,4268,46):
    if not 2550<=station<=3030:continue # camera-local preview lighting scope
    row=route[station];h=float(row['heading_rad']);base=Vector(tuple(float(row[a]) for a in ('x_m','y_m','z_m')))-org
    for side in (-1,1):
        pos=base+Vector((-math.sin(h)*side*9.48,math.cos(h)*side*9.48,6.76))
        d=bpy.data.lights.new('SY_PREVIEW_StreetLamp','SPOT');d.energy=1350;d.color=(1,.82,.59);d.spot_size=math.radians(105);d.spot_blend=.55;d.shadow_soft_size=.18
        o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o);o.location=pos
        direction=Vector((math.sin(h)*side*.35,-math.cos(h)*side*.35,-1))
        o.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects['SY_Drive_Beach'];q=cam.matrix_world.to_quaternion();f=q@Vector((0,0,-1));r=q@Vector((1,0,0))
for side in (-1,1):
    d=bpy.data.lights.new('SY_PREVIEW_Headlight','SPOT');d.energy=2400;d.color=(1.,.88,.71);d.spot_size=math.radians(63);d.spot_blend=.5;d.shadow_soft_size=.13
    o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o);o.location=cam.location+f*1.1+r*.65*side+Vector((0,0,-1.35));o.rotation_euler=(f+Vector((0,0,-.06))).to_track_quat('-Z','Y').to_euler()
render('SY_Drive_Beach','11_beach_night_lampproof.png',48)
