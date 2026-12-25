"""Independent metric, editable Cycles review of the actual FBXs. No game output."""
import sys
from pathlib import Path
import bpy
from mathutils import Vector
from finishes import schedule

root=Path(__file__).resolve().parents[2]
cache=root/'Saved/Zhongjie'
dest=Path(sys.argv[1]).resolve()
dest.mkdir(exist_ok=False,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene['production_version']=bpy.app.version_string
lot=int(sys.argv[2]) if len(sys.argv)>2 else 2
geo=Path(sys.argv[3]) if len(sys.argv)>3 else cache/'geometry'
names=[f'SM_Block{lot}',f'SM_Pane{lot}']+['SM_PrintWalk' if lot==2 else f'SM_Forecourt{lot}']
meshes=[]
for name in names:
    f=geo/(name+'.fbx')
    bpy.ops.import_scene.fbx(filepath=str(f))
    obj,=bpy.context.selected_objects
    assert obj.name==name and obj.data.uv_layers.active
    bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
    meshes.append(obj)
if lot==2:
    assert abs(meshes[0].dimensions.z-17.45)<.02
meshes[2].location.x={2:-1,3:1,4:0}[lot] # approach end is on screen left
# Rotate the review copy 180 degrees around Z to face the camera.
# Preserve the FBX handedness, lettering and tangent basis.
for obj in meshes:
    obj.scale.y=-1
    obj.scale.x=-1
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)


scans={a:(b,c,d) for a,b,c,d,e in schedule()}
for name,src,tint,rate in [('Stone','granite_tile',(.66,.61,.56),.5),('BlueBrick','dark_brick_wall',(.8,.9,1),.5),('Elm','wood_table',(.18,.063,.035),1),('Oak','wood_table',(.48,.26,.14),1),
        ('Cast','concrete_wall_005',(.75,.73,.68),.3),('Walk','rectangular_paving',(.78,.77,.74),.43),
        ('Lime','white_plaster_02',(.67,.61,.52),.5),('Tile','grey_roof_tiles',(.54,.58,.62),.5)]:
    scans[name]=({k:src+'_'+k for k in ('Diffuse','arm','nor_dx')},tint,rate)
solid={'Alloy':(.43,.444,.457,.23,.98),'Porcelain':(.63,.58,.51,.19,0),
       'Office':(.09,.117,.128,.24,.32),'Bronze':(.39,.215,.079,.32,.93),'Iron':(.026,.033,.036,.43,.38),
       'Patina':(.047,.121,.114,.43,.44),'Steel':(.19,.204,.217,.38,.91),
       'Canvas':(.62,.51,.34,.81,0),'Parchment':(.64,.531,.359,.75,0),
       'Jade':(.018,.103,.093,.36,.13),'Wine':(.175,.026,.014,.45,.07),
       'Shade':(.031,.086,.019,.58,0),'Tip':(.095,.168,.029,.55,0)}
def surface(m):
    m.use_nodes=True
    graph=m.node_tree
    bs=graph.nodes.get('Principled BSDF')
    def node(kind,x,y):
        n=graph.nodes.new('ShaderNode'+kind)
        n.location=x,y
        return n
    def link(src,dst,a,b):
        graph.links.new(src.outputs[a],dst.inputs[b])
    def setv(k,v):bs.inputs[k].default_value=v
    key=m.name.split('.')[0]
    if key in ('Smoke','Display','Glass'):
        setv('Base Color',(.78,.87,.89,1))
        setv('Roughness',.065)
        setv('Transmission Weight',1)
        setv('IOR',1.51)
        # Let sunlight traverse panes. This is a lighting preview, not a bake.
        mix=node('MixShader',450,100)
        link(node('LightPath',-40,560),mix,'Is Shadow Ray',0)
        link(bs,mix,0,1)
        link(node('BsdfTransparent',180,350),mix,0,2)
        link(mix,graph.nodes.get('Material Output'),0,'Surface')
    elif key=='Print':
        t=node('TexImage',-700,70)
        t.image=bpy.data.images.load(str(cache/'Print_Diffuse.png'))
        link(t,bs,0,'Base Color')
        setv('Roughness',.72)
    elif key in scans:
        files,tint,rate=scans[key]
        scale=node('VectorMath',-1230,0)
        scale.operation='SCALE'
        scale.inputs['Scale'].default_value=rate
        link(node('TexCoord',-1480,0),scale,'UV',0)
        def tex(k,y):
            t=node('TexImage',-970,y)
            t.image=bpy.data.images.load(str(cache/(files[k]+'.jpg')),check_existing=True)
            if k!='Diffuse':t.image.colorspace_settings.name='Non-Color'
            link(scale,t,0,0)
            return t
        mul=node('MixRGB',-485,330)
        mul.blend_type='MULTIPLY'
        mul.inputs[0].default_value=1
        mul.inputs[2].default_value=(*tint,1)
        link(tex('Diffuse',325),mul,0,1)
        link(mul,bs,0,'Base Color')
        split=node('SeparateColor',-570,0)
        link(tex('arm',0),split,0,0)
        link(split,bs,1,'Roughness')
        link(split,bs,2,'Metallic')
        # UE takes DX normals. Blender expects OpenGL tangent Y.
        inv=node('VectorMath',-610,-310)
        inv.operation='MULTIPLY_ADD'
        inv.inputs[1].default_value=(1,-1,1)
        inv.inputs[2].default_value=(0,1,0)
        link(tex('nor_dx',-310),inv,0,0)
        normal=node('NormalMap',-375,-330)
        link(inv,normal,0,'Color')
        link(normal,bs,0,'Normal')
    else:
        r,g,b,rough,metal=solid.get(key,(.046,.032,.023,.51,0))
        setv('Base Color',(r,g,b,1))
        setv('Roughness',rough)
        setv('Metallic',metal)
        if key in ('Pendant','Letter','SilkLamp','Opal'):
            setv('Emission Color',(1,.67,.34,1))
            setv('Emission Strength',3)
for mat in bpy.data.materials:surface(mat)

def add(data,at,look):
    obj=bpy.data.objects.new(data.name,data)
    scene.collection.objects.link(obj)
    obj.location=(-at[0],*at[1:])
    obj.rotation_euler=(Vector((-look[0],*look[1:]))-obj.location).to_track_quat('-Z','Y').to_euler()
    return obj
world=scene.world=bpy.data.worlds.new('Day study')
world.use_nodes=True
env=world.node_tree.nodes.new('ShaderNodeTexEnvironment')
env.image=bpy.data.images.load(str(cache/'urban_street_04_hdri.hdr'))
# HDRI for reflections and lighting only. Use a neutral camera backdrop.
nodes=world.node_tree.nodes
mix=nodes.new('ShaderNodeMixRGB')
mix.inputs[2].default_value=(.24,.27,.31,1)
world.node_tree.links.new(nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'],mix.inputs[0])
world.node_tree.links.new(env.outputs[0],mix.inputs[1])
world.node_tree.links.new(mix.outputs[0],nodes['Background'].inputs[0])
sun=bpy.data.lights.new('Raking sun','SUN')
sun.energy=3.6
sun.angle=.024
add(sun,(-6,-5,8),(0,0,0))
fixtures={2:[(-7.45,1.06),(-4.15,1.36),(0,2.17),(5.65,.72),(7.88,3.57)],
          3:[(x,1.8) for x in (-8.4,-4.2,4.2,8.4)],4:[(x,1.8) for x in (-12,-.5,6.25,12.75)]}
for i,(x,y) in enumerate(fixtures[lot]):
    light=bpy.data.lights.new('Reading rail %d'%i,'AREA')
    light.shape='RECTANGLE'
    light.size,light.size_y=1.32,.22
    light.energy=37
    light.color=(1,.72,.5)
    add(light,(x,y,2.98),(x,y+.4,0))
scene.render.engine='CYCLES'
scene.cycles.samples=9
scene.cycles.max_bounces=4
scene.cycles.use_denoising=True
scene.render.threads_mode='FIXED'
scene.render.threads=9
scene.render.resolution_x,scene.render.resolution_y=1024,704
scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
scene.view_settings.exposure=-.35
scene.render.image_settings.file_format='PNG'
cameras=[]
views=[('corner',(19,-25,5.4),(0,1,7.37),35),('case',(8,-5.7,1.67),(5.3,.8,1.77),33),('front',(0,-27,6),(0,0,7.86),37),
                            ('window',(-6,-6.4,1.63),(-4.4,.8,1.86),32)]
if lot!=2:
    width,depth,h=meshes[0].dimensions
    detail=4.2 if lot==3 else 6.25
    views=[('front',(0,-width*1.37,h*.38),(0,0,h*.49),38),
           ('corner',(width,-width*1.12,h*.36),(0,2,h*.46),35),
           ('side',(-width*.95,-width*.74,h*.52),(0,3,h*.46),31),
           ('window',(detail-2,-5,1.67),(detail,1.6,1.91),35)]
for name,at,target,lens in views:
    data=bpy.data.cameras.new(name)
    data.lens=lens
    cameras.append(add(data,at,target))
scene.camera=cameras[0]
bpy.ops.object.select_all(action='DESELECT')
for obj in meshes:obj.select_set(True)
bpy.context.view_layer.objects.active=meshes[0]
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(dest/{2:'Mingyuan.blend',3:'Fushun.blend',4:'Shengjing.blend'}[lot]),compress=True)
for camera in cameras:
    scene.camera=camera
    scene.render.filepath=str(dest/(camera.name+'.png'))
    bpy.ops.render.render(write_still=True)
