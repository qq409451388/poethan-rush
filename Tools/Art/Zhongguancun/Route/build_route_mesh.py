"""Meters road candidate, independent of UE and individual building assets."""
import bpy, csv, json, sys, math
from pathlib import Path
root=Path(sys.argv[sys.argv.index('--')+1])
route=[{k:float(v) for k,v in r.items()} for r in csv.DictReader((root/'route.csv').open())]
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=1
def mat(name,col,rough):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*col,1);p.inputs['Roughness'].default_value=rough
    return m
asphalt=mat('Asphalt',(.07,.075,.08),.87); shoulder=mat('Shoulder',(.26,.27,.25),.84); curb=mat('Curb',(.38,.39,.37),.76); white=mat('LineWhite',(.72,.72,.66),.61); yellow=mat('LineYellow',(.69,.43,.07),.66)
def xyz(i,lateral,zoff=0):
    p=route[i];a=p['heading_rad']
    return (p['x_m']-math.sin(a)*lateral,p['y_m']+math.cos(a)*lateral,p['z_m']+zoff)
def strips(name,ranges,material,zoff=0):
    v=[];faces=[];uv=[]
    for start,end,lo,hi in ranges:
        offset=len(v)
        for i in range(start,end+1):
            v.extend([xyz(i,lo,zoff),xyz(i,hi,zoff)])
            uv.extend([(lo/2,i/2),(hi/2,i/2)])
        for i in range(end-start):
            j=offset+i*2;faces.append((j,j+2,j+3,j+1))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(v,[],faces);mesh.update()
    obj=bpy.data.objects.new(name,mesh);s.collection.objects.link(obj);mesh.materials.append(material)
    uv_layer=mesh.uv_layers.new(name='UV0')
    for lp in mesh.loops:uv_layer.data[lp.index].uv=uv[lp.vertex_index]
    return obj
road=strips('ZGC_Road_Surface',[(0,8600,-9,9)],asphalt)
strips('ZGC_Shoulder_Left',[(0,8600,9,11)],shoulder,-.025)
strips('ZGC_Shoulder_Right',[(0,8600,-11,-9)],shoulder,-.025)
strips('ZGC_Curb_Left',[(0,8600,10.9,11.15)],curb,.12)
strips('ZGC_Curb_Right',[(0,8600,-11.15,-10.9)],curb,.12)
strips('ZGC_CenterLines',[(0,8600,-.23,-.10),(0,8600,.10,.23)],yellow,.008)
strips('ZGC_Edge_Lines',[(0,8600,-8.85,-8.70),(0,8600,8.70,8.85)],white,.009)
strips('ZGC_Dashed_LaneLines',[(i,min(8600,i+5),x-.075,x+.075) for i in range(10,8600,15) for x in (-4.5,4.5)],white,.01)
# finish/start lines, distinct from preview buildings
strips('ZGC_Start_Finish',[(60,61,-9,9),(8540,8541,-9,9)],white,.013)
# Check triangle orientation and all sampled edge widths.
max_err=max(abs(math.dist(xyz(i,-9),xyz(i,9))-18) for i in range(len(route)))
assert max_err<1e-8
for o in s.objects:
    assert all(p.area>1e-8 and p.normal.z>0 for p in o.data.polygons),o.name
def camera(name,loc,target,lens):
    from mathutils import Vector
    d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;d.clip_end=30000;return o
meshes=list(s.objects);bpy.ops.object.select_all(action='DESELECT')
for o in meshes:o.select_set(True)
bpy.context.view_layer.objects.active=road
bpy.ops.export_scene.fbx(filepath=str(root/'zhongguancun_route.fbx'),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,bake_anim=False)
# Road-only bird's-eye technical preview (NOT a real city render).
xs=[p['x_m'] for p in route];ys=[p['y_m'] for p in route];cx=(max(xs)+min(xs))/2;cy=(max(ys)+min(ys))/2;extent=max(max(xs)-min(xs),max(ys)-min(ys))
cam=camera('TechnicalOverview',(cx,cy,extent*1.5),(cx,cy,0),35);cam.data.type='ORTHO';cam.data.ortho_scale=extent*1.17;s.camera=cam
s.world=bpy.data.worlds.new('TechnicalWorld');s.world.color=(.07,.09,.12)
s.render.engine='BLENDER_WORKBENCH';s.display.shading.light='FLAT';s.display.shading.color_type='MATERIAL';s.display.shading.background_type='WORLD';s.render.resolution_x=1200;s.render.resolution_y=1200;s.render.resolution_percentage=100
bpy.ops.wm.save_as_mainfile(filepath=str(root/'route_study.blend'),compress=True);s.render.filepath=str(root/'route_overview.png');bpy.ops.render.render(write_still=True)
doc=dict(objects=len(meshes),triangles=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes),road_width_error_m=max_err,all_upward_nonzero_faces=True,game_collision=False,notes='Independent road ribbon candidate, no landscape/buildings/bridge structures, no UE integration')
(root/'mesh_receipt.json').write_text(json.dumps(doc,indent=2));print(doc)
