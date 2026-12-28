"""Export only named standalone hero candidates, original geometry with meter-space pivot.
V4/V5 shader graph is NOT a portable real-time material. FBX texture names stripped;
the lock and packed Blender are source of truth. No preview road, props, cars or skyline.
"""
import bpy,json,sys,hashlib,math
from pathlib import Path
from mathutils import Matrix
root=Path(sys.argv[sys.argv.index('--')+1]);doc=json.loads((root/'manifest.json').read_text());out=root/'heroes';out.mkdir(exist_ok=True)
results=[]
for plot in doc['plots']:
 if plot['role']!='hero':continue
 coll=bpy.data.collections[plot['asset_id']];src=[o for o in coll.objects if o.type=='MESH' and len(o.data.polygons)]
 tmp=bpy.data.collections.new('TEMP_V5_HERO');bpy.context.scene.collection.children.link(tmp);copies=[]
 for o in src:
  c=o.copy();c.data=o.data.copy();tmp.objects.link(c)
  c.data.transform(Matrix.Translation((-plot['x'],-plot['y'],0))@o.matrix_world)
  c.matrix_world=Matrix.Identity(4);copies.append(c)
 bpy.ops.object.select_all(action='DESELECT')
 for c in copies:c.select_set(True)
 bpy.context.view_layer.objects.active=copies[0]
 p=out/(plot['asset_id']+'.fbx')
 bpy.ops.export_scene.fbx(filepath=str(p),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,use_mesh_modifiers=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
 # Remove absolute original output path, as FBX includes its source filepath string.
 d=p.read_bytes();old=str(out.resolve()).encode()+b'/';new=b'./'*(len(old)//2)+(b'/' if len(old)%2 else b'')
 assert len(old)==len(new);d=d.replace(old,new)
 old2=str(root.resolve()).encode()+b'/';new2=b'./'*(len(old2)//2)+(b'/' if len(old2)%2 else b'');d=d.replace(old2,new2);p.write_bytes(d)
 assert b'/workspace/' not in d, (p,'absolute workspace path remains')
 zero=sum(f.area<1e-10 for c in copies for f in c.data.polygons)
 assert zero==0,(plot['asset_id'],zero)
 results.append(dict(asset_id=plot['asset_id'],file=p.name,sha256=hashlib.sha256(d).hexdigest(),size_bytes=len(d),preview_placement_m=[plot['x'],plot['y'],0],objects=len(copies),triangles=sum(len(f.vertices)-2 for c in copies for f in c.data.polygons),material_slot_names=sorted({m.name for c in copies for m in c.data.materials}),pivot='lot center ground; metres',zero_degenerate_faces=zero))
 for c in copies:
  mesh=c.data;bpy.data.objects.remove(c,do_unlink=True);bpy.data.meshes.remove(mesh)
 bpy.data.collections.remove(tmp)
(out/'manifest.json').write_text(json.dumps(results,indent=2));print('exported',len(results),'V5 hero candidates')
