"""Rebuild an editable scene from the immutable, verified FBX groups and placement CSV.
Input: a fresh locally generated Blender .blend providing original packed shader graphs,
camera and lights. Replace mesh geometry only; exact FBX + CSV is authoritative.
Reproducible across generator rebuilds whose random/float placement can vary.
Works for the Miaofeng and Sanya candidate folders; no Unreal runtime claims.
"""
import bpy,csv,hashlib,json,re,sys
from pathlib import Path
from mathutils import Matrix
a=sys.argv[sys.argv.index('--')+1:]
source=Path(a[0]).resolve();out=Path(a[1]).resolve();out.mkdir(parents=True,exist_ok=True)
is_mf=source.name=='Miaofeng'
prefix='MF_' if is_mf else 'SY_'
assert is_mf or source.name=='Sanya',source
entries=json.loads((source/'fbx_manifest.json').read_text())
placement=source/('vegetation_placements.csv' if is_mf else 'palm_placements.csv')
rows=list(csv.DictReader(placement.open()))
proto_prefix='MF_Tree_' if is_mf else 'SY_Palm_'
scene=bpy.context.scene
# Hold original shader graph IDs before removing all generated meshes; imported material
# suffixes are explicitly rebound to the graph associated with the exact slot name.
mats={m.name:m for m in bpy.data.materials}
for m in mats.values():m.use_fake_user=True
for o in list(scene.objects):
 if o.type=='MESH':bpy.data.objects.remove(o,do_unlink=True)
coll_static=bpy.data.collections.new(prefix+'LockedStatic');scene.collection.children.link(coll_static)
coll_proto=bpy.data.collections.new(prefix+'LockedPrototypes');scene.collection.children.link(coll_proto)
coll_instances=bpy.data.collections.new(prefix+'LockedInstances');scene.collection.children.link(coll_instances)
def bind(o,coll):
 for i,m in enumerate(o.data.materials):
  name=m.name;candidate=name if name in mats else re.sub(r'\.\d{3}$','',name)
  assert candidate in mats,(o.name,name)
  o.data.materials[i]=mats[candidate]
 # World transform from FBX axis/scale conversion becomes local metre coordinates.
 o.data.transform(o.matrix_world);o.matrix_world=Matrix.Identity(4)
 for c in list(o.users_collection):c.objects.unlink(o)
 coll.objects.link(o)
 assert o.data.uv_layers and o.data.color_attributes and o.data.materials,o.name
 o.data.update()
protos={};verified=[]
for e in entries:
 p=source/e['file'];assert hashlib.sha256(p.read_bytes()).hexdigest()==e['sha256'],p
 before=set(bpy.data.objects)
 bpy.ops.import_scene.fbx(filepath=str(p),use_image_search=False)
 obs=[o for o in bpy.data.objects if o not in before and o.type=='MESH']
 assert len(obs)==e['objects'],(p,len(obs),e['objects'])
 assert sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in obs)==e['triangles'],p
 proto=p.stem.startswith(proto_prefix);coll=coll_proto if proto else coll_static
 for o in obs:bind(o,coll)
 assert not any(f.area<1e-10 for o in obs for f in o.data.polygons),p
 if proto:
  protos[p.stem]=obs
  for o in obs:o.hide_render=True;o.hide_set(True)
 verified.append(dict(file=e['file'],sha256=e['sha256'],objects=len(obs),triangles=e['triangles']))
assert set(r['prototype'] for r in rows)<=set(protos)
instance_count=0
for r in rows:
 for o in protos[r['prototype']]:
  inst=bpy.data.objects.new(o.name+'_LockedPlacement',o.data);coll_instances.objects.link(inst)
  inst.location=tuple(float(r[k]) for k in ('x_m','y_m','z_m'));inst.rotation_euler[2]=float(r['yaw_rad']);inst.scale=tuple(float(r[k]) for k in ('sx','sy','sz'));instance_count+=1
# Original texture graphs retain packed images. FBX importer duplicates are unused;
# do not let them supersede graph materials or leak temp source locations into filenames.
for m in list(bpy.data.materials):
 if m.name not in mats and not m.users:bpy.data.materials.remove(m)
bpy.ops.file.pack_all()
scene.camera=bpy.data.objects['MF_Drive_CutBank' if is_mf else 'SY_Drive_Beach']
dst=out/('Miaofeng_800_1900_Study.blend' if is_mf else 'Sanya_2500_4280_Study.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
receipt=dict(source=source.name,fbx_groups=len(verified),fbx=verified,placement_csv=placement.name,placement_sha256=hashlib.sha256(placement.read_bytes()).hexdigest(),placement_count=len(rows),prototype_count=len(protos),instanced_mesh_objects=instance_count,geometry_source='exact committed FBX + placement CSV; shader graphs from regenerated source',status='editor reconstruction; actual UE validation not performed')
(out/'locked_reassembly_receipt.json').write_text(json.dumps(receipt,indent=2));print('Locked scene rebuilt',receipt['fbx_groups'],receipt['placement_count'],receipt['prototype_count'],flush=True)
