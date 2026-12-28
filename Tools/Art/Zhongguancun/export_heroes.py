"""Isolate each registered hero with a meter-space local origin at lot center/ground."""
import bpy, json, sys, hashlib, math
from pathlib import Path
from mathutils import Matrix
root=Path(sys.argv[sys.argv.index('--')+1])
doc=json.loads((root/'manifest.json').read_text())
out=root/'heroes';out.mkdir(exist_ok=True)
results=[]
for plot in doc['plots']:
    if plot['role']!='hero':continue
    coll=bpy.data.collections[plot['asset_id']]
    src=[o for o in coll.objects if o.type=='MESH']
    tmp=bpy.data.collections.new('TEMP_HERO');bpy.context.scene.collection.children.link(tmp)
    copies=[]
    for o in src:
        c=o.copy();c.data=o.data.copy();tmp.objects.link(c)
        c.data.transform(Matrix.Translation((-plot['x'],-plot['y'],0)))
        c.matrix_world=Matrix.Identity(4)
        copies.append(c)
    bpy.ops.object.select_all(action='DESELECT')
    for c in copies:c.select_set(True)
    bpy.context.view_layer.objects.active=copies[0]
    p=out/(plot['asset_id']+'.fbx')
    bpy.ops.export_scene.fbx(filepath=str(p),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,use_mesh_modifiers=True,add_leaf_bones=False,bake_anim=False)
    results.append({'asset_id':plot['asset_id'],'file':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'size_bytes':p.stat().st_size,'preview_placement_m':[plot['x'],plot['y'],0],'objects':len(copies),'triangles':sum(sum(len(f.vertices)-2 for f in c.data.polygons) for c in copies),'material_slot_names':sorted({m.name for c in copies for m in c.data.materials}),'pivot':'lot center ground; metres'})
    for c in copies:
        mesh=c.data;bpy.data.objects.remove(c,do_unlink=True);bpy.data.meshes.remove(mesh)
    bpy.data.collections.remove(tmp)
(out/'manifest.json').write_text(json.dumps(results,indent=2))
print(json.dumps(results,indent=2))
