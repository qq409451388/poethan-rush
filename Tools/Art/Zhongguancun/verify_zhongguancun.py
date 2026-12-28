import bpy,json,sys
from pathlib import Path
p=Path(sys.argv[sys.argv.index('--')+1])
manifest=json.loads((p/'manifest.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(p/'zhongguancun_study.fbx'))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
triangles=sum(sum(len(poly.vertices)-2 for poly in o.data.polygons) for o in meshes)
assert len(meshes)==manifest['mesh_objects'],(len(meshes),manifest['mesh_objects'])
assert triangles==manifest['triangles'],(triangles,manifest['triangles'])
assert all(o.data.uv_layers for o in meshes)
assert all(o.data.color_attributes for o in meshes)
assert all(o.data.materials for o in meshes)
assert all(not o.name.startswith('PREVIEW') for o in meshes)
assert all(any(o.name.startswith(x['asset_id']) for o in meshes) for x in manifest['plots'])
result=dict(meshes=len(meshes),triangles=triangles,uv0=True,color_attributes=True,materials=True,preview_excluded=True,all_registered_plots_present=True,unreal_verified=False)
(p/'fbx_verify.json').write_text(json.dumps(result,indent=2))
print(result)
