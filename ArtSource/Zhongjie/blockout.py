"""Metric massing check before detail work. Deliberately no shaders or stock."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector

dest=Path(sys.argv[1]).resolve()
dest.mkdir(parents=True)
for asset in json.loads(Path(__file__).with_name('leases.json').read_text()):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC'
    scene.render.engine='CYCLES'
    scene.cycles.samples=4
    scene.render.resolution_percentage=100
    scene.render.resolution_x,scene.render.resolution_y=640,420
    scene.world=bpy.data.worlds.new('Neutral')
    scene.world.color=(.45,.45,.45)
    for x,y,z,w,d,h in asset['volumes']:
        bpy.ops.mesh.primitive_cube_add(size=1,location=(-x,y,z+.5*h))
        o=bpy.context.object
        o.dimensions=(w,d,h)
        bpy.context.view_layer.update()
        assert (Vector((w,d,h))-o.dimensions).length<.001
    bpy.ops.object.light_add(type='SUN',rotation=(.54,-.7,-.6))
    bpy.context.object.data.energy=2
    bpy.ops.object.camera_add(location=(-23,-39,20))
    scene.camera=c=bpy.context.object
    c.rotation_euler=(Vector((0,2,7))-c.location).to_track_quat('-Z','Y').to_euler()
    c.data.lens=43
    stem=dest/asset['assetId']
    bpy.ops.wm.save_as_mainfile(filepath=str(stem)+'.blend')
    scene.render.filepath=str(stem)+'.png'
    bpy.ops.render.render(write_still=True)
