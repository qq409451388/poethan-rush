"""Extract a single intact hydrant, preserving author UVs and all five parts."""
import bpy
from model import OUT
bpy.ops.import_scene.fbx(filepath=str(OUT.parent/'fire_hydrant_fbx.fbx'))
for obj in bpy.context.scene.objects:
    obj.select_set(not obj.name.endswith('_aged'))
    if obj.select_get():obj.location.x+=.30
bpy.ops.export_scene.fbx(filepath=str(OUT/'SM_Hydrant.fbx'),use_selection=True,
    object_types={'MESH'},axis_forward='-Z',axis_up='Y',mesh_smooth_type='FACE',bake_anim=False,path_mode='STRIP')
