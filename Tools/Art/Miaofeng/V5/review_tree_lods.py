"""Real isolated geometry/foliage LOD comparisons in Blender, not a game screenshot."""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1]);s=bpy.context.scene
w=bpy.data.worlds.new('TreePreviewSky');s.world=w;w.use_nodes=True;n=w.node_tree.nodes;n.clear();l=w.node_tree.links
sky=n.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_elevation=math.radians(39);sky.sun_rotation=math.radians(215);sky.sun_disc=False
b=n.new('ShaderNodeBackground');b.inputs['Strength'].default_value=.30;l.new(sky.outputs[0],b.inputs[0]);o=n.new('ShaderNodeOutputWorld');l.new(b.outputs[0],o.inputs[0])
sun=bpy.data.lights.new('TreePreviewSun','SUN');sun.energy=2.25;sun.angle=math.radians(1.4);sun.color=(1,.94,.82);ob=bpy.data.objects.new('Sun',sun);s.collection.objects.link(ob);ob.rotation_euler=(math.radians(34),math.radians(-26),math.radians(18))
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.01));ground=bpy.context.object
m=bpy.data.materials.new('TreePreviewGround');m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.16,.19,.14,1);p.inputs['Roughness'].default_value=.9;ground.data.materials.append(m)
d=bpy.data.cameras.new('TreeReviewCamera');cam=bpy.data.objects.new(d.name,d);s.collection.objects.link(cam);s.camera=cam
s.cycles.samples=48;s.cycles.use_denoising=False;s.render.threads_mode='FIXED';s.render.threads=7
s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100
def show(prefix,sep,yy,height,lens,name):
 for o in bpy.data.objects:
  if o.type=='MESH' and o!=ground:o.hide_render=True;o.hide_set(True)
 for i in range(3):
  c=bpy.data.collections[prefix+f'_LOD{i}']
  for ob in c.objects:ob.location=(sep*(i-1),0,0);ob.hide_render=False;ob.hide_set(False)
 cam.location=(0,-yy,height);cam.rotation_euler=(Vector((0,0,height*.74))-cam.location).to_track_quat('-Z','Y').to_euler();d.lens=lens
 s.render.filepath=str(out/name);bpy.ops.render.render(write_still=True)
show('MF_V5_Broadleaf_A',4.8,16,3.2,34,'tree_01_broadleaf_LODs.png')
show('MF_V5_Pine_A',1.55,5.3,.9,35,'tree_02_pine_LODs.png')
