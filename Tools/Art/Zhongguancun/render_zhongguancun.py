import bpy, math, sys
from pathlib import Path
out=Path(sys.argv[sys.argv.index('--')+1])
s=bpy.context.scene
s.render.resolution_x=1280
s.render.resolution_y=720
s.render.resolution_percentage=100
s.cycles.samples=64
s.cycles.use_denoising=False
s.render.threads_mode='FIXED'
s.render.threads=8
def render(camera,name):
    s.camera=bpy.data.objects[camera]
    s.render.filepath=str(out/name)
    bpy.ops.render.render(write_still=True)
render('Era_Facade','01_era_day.png')
render('Microsoft_Facade','02_microsoft_day.png')
render('Danling_Street','03_danling_day.png')
render('Haidian_Street','04_haidian_day.png')
sky=next(n for n in s.world.node_tree.nodes if n.type=='TEX_SKY');back=next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND')
sky.sun_elevation=math.radians(2);back.inputs['Strength'].default_value=.17
sun=bpy.data.objects['Sun'];sun.data.energy=.35;sun.data.color=(1,.61,.37)
sun.rotation_euler=(math.radians(-78),math.radians(-10),math.radians(-30))
for o in bpy.data.objects:
    if o.type=='LIGHT' and o.name.startswith('Lamp_'):o.data.energy=465
for name,power in [('Office_Lit',1.6),('Lamp_Diffuser',4.0)]:
    bpy.data.materials[name].node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=power
render('Era_Facade','05_era_dusk.png')
render('Danling_Street','06_danling_dusk.png')
