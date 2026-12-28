import bpy,sys,math
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1])
s=bpy.context.scene;s.cycles.samples=64;s.cycles.use_denoising=False
cam=s.camera;cam.location=(76,-65,3.8);cam.rotation_euler=(Vector((-1,9,31))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=24
s.render.filepath=str(out/'cec_oblique_day.png');bpy.ops.render.render(write_still=True)
sky=next(n for n in s.world.node_tree.nodes if n.type=='TEX_SKY')
sky.sun_elevation=math.radians(2)
back=next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND');back.inputs['Strength'].default_value=.16
mix=next(n for n in s.world.node_tree.nodes if n.type=='MIX_RGB');mix.inputs[2].default_value=(.25,.31,.42,1)
sun=bpy.data.objects['Sun'];sun.data.energy=.20;sun.data.color=(1,.66,.38)
m=bpy.data.materials['CEC_Office_Lit'];p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Emission Color'].default_value=(.82,.61,.34,1);p.inputs['Emission Strength'].default_value=1.5
p=bpy.data.materials['Lamp_Diffuser'].node_tree.nodes.get('Principled BSDF');p.inputs['Emission Strength'].default_value=3
s.render.filepath=str(out/'cec_oblique_dusk.png');bpy.ops.render.render(write_still=True)
