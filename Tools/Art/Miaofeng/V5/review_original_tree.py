import bpy,math,sys
from pathlib import Path
from mathutils import Vector
root=Path(sys.argv[sys.argv.index('--')+1]);out=Path(sys.argv[sys.argv.index('--')+2])
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(next(root.glob('tree_small_02/*.fbx'))),use_image_search=False)
a=root/'tree_small_02/textures'
for m in list(bpy.data.materials):
 part=m.name.rsplit('_',1)[-1];stem={'trunk':'tree_small_02_','branches':'tree_small_02_branch_','leaves':'tree_small_02_leaves_'}.get(part)
 if not stem:continue
 m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links;p=n.new('ShaderNodeBsdfPrincipled');o=n.new('ShaderNodeOutputMaterial');l.new(p.outputs[0],o.inputs[0])
 for key,non in [('diff',False),('alpha',True),('nor_gl',True),('rough',True)]:
  fs=list(a.glob(stem+key+'_1k.*'))
  if not fs:continue
  im=bpy.data.images.load(str(fs[0]),check_existing=True);im.colorspace_settings.name='Non-Color' if non else 'sRGB';t=n.new('ShaderNodeTexImage');t.image=im
  if key=='diff':l.new(t.outputs['Color'],p.inputs['Base Color'])
  elif key=='alpha':l.new(t.outputs['Color'],p.inputs['Alpha'])
  elif key=='rough':l.new(t.outputs['Color'],p.inputs['Roughness'])
  else:
   nn=n.new('ShaderNodeNormalMap');l.new(t.outputs['Color'],nn.inputs['Color']);l.new(nn.outputs[0],p.inputs['Normal'])
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=32;s.cycles.use_denoising=False;s.render.threads_mode='FIXED';s.render.threads=4;s.render.resolution_x=900;s.render.resolution_y=640;s.render.resolution_percentage=100;s.view_settings.view_transform='AgX'
w=bpy.data.worlds.new('Sky');s.world=w;w.use_nodes=True;n=w.node_tree.nodes;n.clear();l=w.node_tree.links;sky=n.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_elevation=.68;sky.sun_rotation=3.75;sky.sun_disc=False;bg=n.new('ShaderNodeBackground');bg.inputs['Strength'].default_value=.30;l.new(sky.outputs[0],bg.inputs[0]);o=n.new('ShaderNodeOutputWorld');l.new(bg.outputs[0],o.inputs[0])
d=bpy.data.lights.new('Sun','SUN');d.energy=2.25;ob=bpy.data.objects.new('Sun',d);s.collection.objects.link(ob);ob.rotation_euler=(math.radians(34),math.radians(-26),math.radians(18))
bpy.ops.mesh.primitive_plane_add(size=80,location=(0,0,-.03));o=bpy.context.object;mat=bpy.data.materials.new('GrayGround');mat.use_nodes=True;mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.16,.19,.14,1);o.data.materials.append(mat)
d=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',d);s.collection.objects.link(cam);cam.location=(0,-9,2.8);cam.rotation_euler=(Vector((0,0,2.4))-cam.location).to_track_quat('-Z','Y').to_euler();d.lens=36;s.camera=cam;s.render.filepath=str(out);bpy.ops.render.render(write_still=True)
