"""Export actual authored additive assets only, normalize source paths.
Miaofeng scan prototypes retain their per-prototype local pivots; Sanya additions use
the original 2500 m local scene frame. No geometry is silently flattened to gameplay.
"""
import bpy,bmesh,sys,json,hashlib
from pathlib import Path
a=sys.argv[sys.argv.index('--')+1:];mode=a[0];out=Path(a[1]);out.mkdir(parents=True,exist_ok=True)
assert mode in ('miaofeng','sanya')
if mode=='miaofeng':
 c=bpy.data.collections['MF_V4_CC0_ScanPrototypes']
 # Only actual placed variants. Scene still holds otherwise unused scan variants.
 placed=json.loads(Path(a[2]).read_text())
 use={p['prototype'] for p in placed};groups=[(o.name,[o]) for o in c.objects if o.name in use]
 assert set(name for name,_ in groups)==use
else:
 groups=[(c.name,[o for o in c.objects if o.type=='MESH']) for c in bpy.data.collections if c.name.startswith('SY_V3_Resort_') or c.name=='SY_V3_BeachLeisure']
assert groups
def pad(prefix):
 old=str(prefix).encode()+b'/';new=b'./'*(len(old)//2)+(b'/' if len(old)%2 else b'');assert len(old)==len(new);return old,new
prefixes=[pad(out.resolve()),pad(Path(bpy.data.filepath).resolve().parent)]
result=[]
for name,src in sorted(groups):
 bpy.ops.object.select_all(action='DESELECT');tmp=bpy.data.collections.new('TEMP_RUSH_ADDITIVE');bpy.context.scene.collection.children.link(tmp);copies=[]
 for o in src:
  x=o.copy();x.data=o.data.copy();tmp.objects.link(x);x.hide_render=False;x.hide_set(False)
  if any(f.area<1e-10 for f in x.data.polygons):
   bm=bmesh.new();bm.from_mesh(x.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bad=[f for f in bm.faces if f.calc_area()<1e-6]
   if bad:bmesh.ops.delete(bm,geom=bad,context='FACES_ONLY')
   bm.to_mesh(x.data);bm.free();x.data.update()
  assert len(x.data.polygons)>0 and all(f.area>=1e-10 for f in x.data.polygons),(name,x.name)
  copies.append(x);x.select_set(True)
 bpy.context.view_layer.objects.active=copies[0]
 f=out/(name+'.fbx')
 bpy.ops.export_scene.fbx(filepath=str(f),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
 data=f.read_bytes()
 for old,new in prefixes:data=data.replace(old,new)
 assert b'/workspace/' not in data,f;f.write_bytes(data)
 result.append(dict(asset=name,file=f.name,sha256=hashlib.sha256(data).hexdigest(),objects=len(copies),triangles=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in copies),materials=sorted({m.name for o in copies for m in o.data.materials}),source_mode=mode))
 for o in copies:
  me=o.data;bpy.data.objects.remove(o,do_unlink=True);bpy.data.meshes.remove(me)
 bpy.data.collections.remove(tmp)
(out/'manifest.json').write_text(json.dumps(result,indent=2));print('Exported',len(result),'actual FBX groups')
