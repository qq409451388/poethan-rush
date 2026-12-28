"""Route-aligned Blender asset preview, not playable or geographically surveyed."""
import bpy,sys,csv,math,json
from pathlib import Path
from mathutils import Matrix,Vector
import random
root=Path(sys.argv[sys.argv.index('--')+1]);project=root.parent
rows=[{k:float(v) for k,v in r.items()} for r in csv.DictReader((project/'route-candidate/route.csv').open())]
bpy.ops.wm.open_mainfile(filepath=str(project/'route-candidate/route_study.blend'))
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=64;s.cycles.use_denoising=False;s.render.threads_mode='FIXED';s.render.threads=8
s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100
s.view_settings.view_transform='AgX'
def local_to_world(station,lateral):
    r=rows[station];a=r['heading_rad']
    return Vector((r['x_m']-math.sin(a)*lateral,r['y_m']+math.cos(a)*lateral,r['z_m'])),a
plots=[
('ZGC_DANLING_MS_WEST',75,43,-27,37,'v3'),
('ZGC_DANLING_MS_EAST',134,45,33,40,'v3'),
('ZGC_DANLING_FINANCE_STUDY',95,-46,-24,-43,'v3'),
('ZGC_DANLING_SOHO_STUDY',172,-46,71,-39,'v3'),
('ZGC_DANLING_CEC_HERO',260,54,0,0,'cec'),
('ZGC_HAIDIAN_ERA_NETWORK_STUDY',8095,47,330,38,'v3'),
('ZGC_DANLING_CONTEXT_W',10,43,-92,40,'v3'),
('ZGC_DANLING_CONTEXT_E',345,47,97,43,'v3'),
('ZGC_HAIDIAN_CONTEXT_OPP_W',240,-42,280,-40,'v3'),
('ZGC_HAIDIAN_CONTEXT_OPP_E',305,-44,344,-39,'v3'),
('ZGC_HAIDIAN_CONTEXT_OPP_FAR',367,-47,405,-46,'v3'),
('ZGC_HAIDIAN_CONTEXT_OPP_W',8030,-45,280,-40,'v3'),
('ZGC_HAIDIAN_CONTEXT_OPP_E',8094,-43,344,-39,'v3'),
('ZGC_HAIDIAN_CONTEXT_OPP_FAR',8160,-47,405,-46,'v3'),
('ZGC_HAIDIAN_CONTEXT_E',8170,47,405,37,'v3'),
('ZGC_HAIDIAN_CONTEXT_REAR',8090,91,365,79,'v3')]
placements=[]
for key,station,lateral,px,py,kind in plots:
    path=project/('cec-study/v2/cec_study.blend' if kind=='cec' else 'asset-pilot/v3/zhongguancun_study.blend')
    with bpy.data.libraries.load(str(path),link=False) as (src,dst):
        assert key in src.collections,key
        dst.collections=[key]
    col=dst.collections[0];s.collection.children.link(col);col.name=f'{key}_S{station}'
    loc,a=local_to_world(station,lateral)
    tf=Matrix.Translation(loc)@Matrix.Rotation(a,4,'Z')@Matrix.Translation((-px,-py,0))
    for obj in col.objects:
        obj.matrix_world=tf@obj.matrix_world
    placements.append(dict(asset=col.name,source_asset=key,station_m=station,lateral_m=lateral,offset_m=list(loc),heading_rad=a,location_kind='game layout, not survey'))
# Add local ground patches only; do not fake a completed map landscape.
m=bpy.data.materials.new('PreviewGround');m.diffuse_color=(.22,.245,.21,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.22,.245,.21,1);p.inputs['Roughness'].default_value=.85
n=m.node_tree.nodes;l=m.node_tree.links
co=n.new('ShaderNodeTexCoord');brick=n.new('ShaderNodeTexBrick');brick.offset=.5
brick.inputs['Scale'].default_value=1;brick.inputs['Brick Width'].default_value=.45;brick.inputs['Row Height'].default_value=.3;brick.inputs['Mortar Size'].default_value=.012
brick.inputs['Color1'].default_value=(.28,.28,.26,1);brick.inputs['Color2'].default_value=(.35,.36,.34,1);brick.inputs['Mortar'].default_value=(.13,.14,.13,1)
l.new(co.outputs['Object'],brick.inputs['Vector']);l.new(brick.outputs['Color'],p.inputs['Base Color'])
for name,station,width in [('Danling',185,650),('Haidian',8095,390)]:
    loc,a=local_to_world(station,0)
    bpy.ops.mesh.primitive_cube_add(size=1,location=(loc.x,loc.y,loc.z-.18))
    o=bpy.context.object;o.name='PREVIEW_Ground_'+name;o.dimensions=(width,168,.3);o.rotation_euler.z=a;o.data.materials.append(m)
# Extract real reusable tree meshes from V3 leaf geometry, keeping independent silhouettes,
# normals and material slots. New positions are game layout only.
path=project/'asset-pilot/v3/zhongguancun_study.blend'
with bpy.data.libraries.load(str(path),link=False) as (src,dst):dst.collections=['ZGC_TREES']
src_trees=dst.collections[0]
prototypes=[]
for tx in (-118,-96,-74,-52,-30,-8):
    ty=14.3
    meshes=[]
    for o in src_trees.objects:
        if o.type!='MESH':continue
        mesh=o.data;verts=[];faces=[];mapping={}
        for f in mesh.polygons:
            if abs(f.center.x-tx)>5.8 or abs(f.center.y-ty)>5.5:continue
            face=[]
            for vi in f.vertices:
                if vi not in mapping:
                    v=mesh.vertices[vi].co;mapping[vi]=len(verts);verts.append((v.x-tx,v.y-ty,v.z))
                face.append(mapping[vi])
            faces.append(face)
        if not faces:continue
        me=bpy.data.meshes.new('TreePrototype_'+str(tx)+'_'+mesh.name);me.from_pydata(verts,[],faces);me.update()
        for material in mesh.materials:me.materials.append(material)
        meshes.append(me)
    prototypes.append(meshes)
rng=random.Random(154)
coll=bpy.data.collections.new('PREVIEW_Avenue_Props');s.collection.children.link(coll)
for lo,hi in ((3,380),(7940,8235)):
    for side in (-1,1):
        for stn in range(lo,hi,23):
            loc,a=local_to_world(stn,side*rng.uniform(14.4,17.8))
            for k,me in enumerate(prototypes[rng.randrange(len(prototypes))]):
                o=bpy.data.objects.new('StreetTree',me);coll.objects.link(o);o.location=loc;o.rotation_euler.z=a+rng.uniform(-.5,.5);o.scale=(1,1,1)
# Road and pavement furniture; no collision, separate preview objects.
pole_material=bpy.data.materials.new('PreviewLampMetal');pole_material.use_nodes=True;pole_material.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.08,.09,.10,1)
for lo,hi in ((12,390),(7950,8235)):
    for side in (-1,1):
        for stn in range(lo,hi,39):
            loc,a=local_to_world(stn,side*12.3)
            bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=.10,depth=7.2,location=loc+Vector((0,0,3.6)))
            ob=bpy.context.object;ob.name='PREVIEW_StreetLamp';ob.data.materials.append(pole_material)
            direction=Vector((-math.sin(a)*side,math.cos(a)*side,0))
            bpy.ops.mesh.primitive_cube_add(size=1,location=loc-direction*.8+Vector((0,0,7.22)))
            ob=bpy.context.object;ob.name='PREVIEW_LampArm';ob.dimensions=(1.82,.16,.15);ob.rotation_euler.z=a+math.pi/2;ob.data.materials.append(pole_material)
# Sky/lighting: original environment for these previews, not inherited Workbench setting.
world=bpy.data.worlds.new('PreviewDay');s.world=world;world.use_nodes=True;n=world.node_tree.nodes;n.clear();l=world.node_tree.links
sky=n.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_elevation=math.radians(38);sky.sun_rotation=math.radians(230);sky.sun_disc=False
co=n.new('ShaderNodeTexCoord');noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=8;noise.inputs['Detail'].default_value=4;l.new(co.outputs['Normal'],noise.inputs[0]);r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.55;r.color_ramp.elements[1].position=.76;l.new(noise.outputs['Fac'],r.inputs[0]);mix=n.new('ShaderNodeMixRGB');l.new(r.outputs[0],mix.inputs[0]);l.new(sky.outputs[0],mix.inputs[1]);mix.inputs[2].default_value=(2.5,2.7,2.9,1);bg=n.new('ShaderNodeBackground');bg.inputs['Strength'].default_value=.40;l.new(mix.outputs[0],bg.inputs[0]);o=n.new('ShaderNodeOutputWorld');l.new(bg.outputs[0],o.inputs[0])
sun=bpy.data.lights.new('Sun','SUN');sun.energy=2.2;sun.angle=math.radians(1);sun.color=(1,.94,.82);ob=bpy.data.objects.new('Sun',sun);s.collection.objects.link(ob);ob.rotation_euler=(math.radians(38),math.radians(-35),0)
def camera(name,station,lateral,target_station,target_lat=0,z=2.1,tz=4,lens=26):
    loc,_=local_to_world(station,lateral);t,_=local_to_world(target_station,target_lat);loc.z+=z;t.z+=tz
    d=bpy.data.cameras.new(name);d.lens=lens;d.clip_end=2000;o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(t-loc).to_track_quat('-Z','Y').to_euler();return o
drive=camera('DanlingDrive',12,-3,190,10,z=2.5,tz=14,lens=24)
era=camera('HaidianDrive',7980,-3,8160,10,z=2.5,tz=10,lens=26)
s.camera=drive
(root/'placements.json').write_text(json.dumps(placements,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(root/'zhongguancun_route_preview.blend'),compress=True)
for cam,file in [(drive,'01_danling_route_preview.png'),(era,'02_haidian_route_preview.png')]:
    s.camera=cam;s.render.filepath=str(root/file);bpy.ops.render.render(write_still=True)
