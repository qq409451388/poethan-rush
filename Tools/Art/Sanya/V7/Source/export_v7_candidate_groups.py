"""Deterministic export of authored candidate mesh groups, with local origins and actual geometry.
Large groups are split into origin-aligned whole objects or polygon batches, never binary chunks.
ZGC terrain partitions exact shared-grid vertices and retains UV/exposure/terrain color.
All outputs must be independently reimported by verify_candidate_groups.py.
"""
import bpy,sys,math,json,hashlib,bmesh
from pathlib import Path
from mathutils import Vector,Matrix
import numpy as np
A=sys.argv[sys.argv.index('--')+1:];MODE=A[0];O=Path(A[1]);O.mkdir(parents=True,exist_ok=True)
assert MODE in ('zgc7','sanya5','plants','miaofeng6','zgc8','props8','zgc8hero','sanya6','miaofeng7','miaofeng7b','sanya7')
s=bpy.context.scene;entries=[];groups=[]
def tri(o):return sum(len(p.vertices)-2 for p in o.data.polygons)
def pivot_of(obs):
 pts=[o.matrix_world@Vector(v) for o in obs for v in o.bound_box]
 return Vector(((min(x.x for x in pts)+max(x.x for x in pts))/2,(min(x.y for x in pts)+max(x.y for x in pts))/2,0))
def clean(o):
 if not any(p.area<1e-10 for p in o.data.polygons):return
 bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bad=[f for f in bm.faces if f.calc_area()<1e-9]
 if bad:bmesh.ops.delete(bm,geom=bad,context='FACES_ONLY')
 bm.to_mesh(o.data);bm.free();o.data.update()
def emit(name,obs,pivot,group,part=None):
 tmp=bpy.data.collections.new('TEMP_EXPORT_CANDIDATE');s.collection.children.link(tmp);copies=[]
 for o in obs:
  cp=o.copy();cp.data=o.data.copy();tmp.objects.link(cp);cp.hide_render=False;cp.hide_viewport=False;cp.hide_set(False)
  cp.data.transform(Matrix.Translation(-pivot)@o.matrix_world);cp.matrix_world=Matrix.Identity(4)
  # Polygon batches keep source UVs & attributes and shared pivot.
  if part is not None:
   lo,hi=part;bm=bmesh.new();bm.from_mesh(cp.data);bm.faces.ensure_lookup_table();delete=[f for f in bm.faces if f.index<lo or f.index>=hi];bmesh.ops.delete(bm,geom=delete,context='FACES_ONLY')
   dead=[v for v in bm.verts if not v.link_faces]
   if dead:bmesh.ops.delete(bm,geom=dead,context='VERTS')
   bm.to_mesh(cp.data);bm.free();cp.data.update()
  clean(cp);assert len(cp.data.polygons)>0 and all(f.area>=1e-10 for f in cp.data.polygons),(name,cp.name)
  assert cp.data.uv_layers and cp.data.color_attributes and cp.data.materials,(name,cp.name)
  copies.append(cp)
 st=sum(tri(o) for o in copies)
 # Use actual post-transform mesh coordinates (bound_box can remain stale until depsgraph).
 mins=[];maxs=[]
 for o in copies:
  v=np.empty((len(o.data.vertices),3),np.float32);o.data.vertices.foreach_get('co',v.ravel());mins.append(v.min(0));maxs.append(v.max(0))
 bounds=[np.min(mins,axis=0).astype(float).tolist(),np.max(maxs,axis=0).astype(float).tolist()]
 bpy.ops.object.select_all(action='DESELECT')
 for x in copies:x.select_set(True)
 bpy.context.view_layer.objects.active=copies[0]
 f=O/(name+'.fbx')
 bpy.ops.export_scene.fbx(filepath=str(f),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,bake_anim=False,add_leaf_bones=False,path_mode='STRIP')
 d=f.read_bytes()
 for prefix in (O.resolve(),Path(bpy.data.filepath).resolve().parent):
  old=str(prefix).encode()+b'/';new=b'./'*(len(old)//2)+(b'/' if len(old)%2 else b'');assert len(old)==len(new);d=d.replace(old,new)
 # FBX exporter can retain machine source folder in metadata. It is never necessary in the destination.
 assert b'/workspace/' not in d,f;f.write_bytes(d)
 e=dict(asset=name,group=group,file=f.name,sha256=hashlib.sha256(d).hexdigest(),triangles=st,objects=len(copies),bounds_m=bounds,pivot_game_m=list(pivot),materials=sorted({m.name for x in copies for m in x.data.materials}),bytes=len(d),mode=MODE)
 print('Export',name,st,len(d),flush=True)
 for x in copies:
  me=x.data;bpy.data.objects.remove(x,do_unlink=True);bpy.data.meshes.remove(me)
 bpy.data.collections.remove(tmp)
 return e
LIMIT=5_500_000
def process(group,obs,pivot):
 # Write whole group initially, split by actual objects if connector transfer size is too large.
 first=emit(group,obs,pivot,group)
 if first['bytes']<=LIMIT:entries.append(first);return
 (O/first['file']).unlink()
 total=0
 for i,o in enumerate(obs):
  name=f'{group}_Part{i:02d}'
  v=emit(name,[o],pivot,group)
  if v['bytes']<=LIMIT:entries.append(v);total+=v['triangles'];continue
  (O/v['file']).unlink()
  num=len(o.data.polygons);size=max(1,int(num*LIMIT/v['bytes']*.65))
  for j,k in enumerate(range(0,num,size)):
   name2=f'{name}_Mesh{j:02d}';q=emit(name2,[o],pivot,group,(k,min(num,k+size)));assert q['bytes']<=LIMIT,(q['file'],q['bytes']);entries.append(q);total+=q['triangles']
 assert total==first['triangles'],(group,total,first['triangles'])
if MODE in ('zgc7','miaofeng6','miaofeng7','miaofeng7b'):
 terrain=bpy.data.objects['V7_GradeAwareTerrain' if MODE=='zgc7' else 'MF_V6_MountainTerrain'];me=terrain.data
 v=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get('co',v.ravel())
 xs=np.unique(v[:,0]);ys=np.unique(v[:,1]);nx=len(xs);ny=len(ys);assert nx*ny==len(v)
 attr={}
 for name in (('TerrainMix','Exposure') if MODE=='zgc7' else ('ForestCover','MF_V7_ForestShade','MF_V7b_RidgeRepair') if MODE=='miaofeng7b' else ('ForestCover','MF_V7_ForestShade') if MODE=='miaofeng7' else ('ForestCover',)):
  a=me.color_attributes[name];assert a.domain=='POINT';q=np.empty((len(v),4),np.float32);a.data.foreach_get('color',q.ravel());attr[name]=q
 tilecells=128;tiles=[]
 for y in range(0,ny-1,tilecells):
  for x in range(0,nx-1,tilecells):
   xx=min(nx-1,x+tilecells);yy=min(ny-1,y+tilecells);ii,jj=np.meshgrid(np.arange(x,xx+1),np.arange(y,yy+1));ids=(jj*nx+ii).ravel();vv=v[ids];w=xx-x+1
   iy,ix=np.meshgrid(np.arange(yy-y),np.arange(xx-x),indexing='ij');j=(iy*w+ix).ravel();f=np.column_stack([j,j+1,j+w+1,j+w])
   if MODE in ('miaofeng7','miaofeng7b') and max(float(attr['MF_V7_ForestShade'][ids,0].max()),float(attr['MF_V7b_RidgeRepair'][ids,0].max()) if MODE=='miaofeng7b' else 0.)<.000001:continue
   name=('ZGC_V7_Terrain_' if MODE=='zgc7' else 'MF_V7b_Terrain_' if MODE=='miaofeng7b' else 'MF_V7_Terrain_' if MODE=='miaofeng7' else 'MF_V6_Terrain_')+f'{x//tilecells:02d}_{y//tilecells:02d}'
   mesh=bpy.data.meshes.new(name);mesh.from_pydata(vv.tolist(),[],f.tolist());mesh.update();obj=bpy.data.objects.new(name,mesh);s.collection.objects.link(obj);mesh.materials.append(terrain.data.materials[0])
   uv=mesh.uv_layers.new(name='UV0');vi=np.empty(len(mesh.loops),np.int32);mesh.loops.foreach_get('vertex_index',vi);uv.data.foreach_set('uv',(vv[vi,:2]/2.0).astype(np.float32).ravel())
   for k,a in attr.items():
    q=mesh.color_attributes.new(name=k,type='FLOAT_COLOR',domain='POINT');q.data.foreach_set('color',a[ids].ravel())
   if MODE in ('miaofeng6','miaofeng7','miaofeng7b'):
    norms=np.empty((len(mesh.polygons),3),np.float32);mesh.polygons.foreach_get('normal',norms.ravel());lens=np.empty(len(mesh.polygons),np.int32);mesh.polygons.foreach_get('loop_total',lens);zz=np.repeat(np.clip(norms[:,2],0,1),lens);e=mesh.color_attributes.new(name='Exposure',type='FLOAT_COLOR',domain='CORNER');e.data.foreach_set('color',np.column_stack([zz,np.full(len(zz),.28),np.full(len(zz),.42),np.ones(len(zz))]).astype(np.float32).ravel())
   mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=np.bool_));center=Vector((float(vv[0,0]),float(vv[0,1]),0))
   process(name,[obj],center);tiles.append(dict(name=name,grid_bounds=[x,y,xx,yy],pivot_game_m=list(center),quads=len(f)))
   bpy.data.objects.remove(obj,do_unlink=True);bpy.data.meshes.remove(mesh)
 if MODE not in ('miaofeng7','miaofeng7b'):assert sum(t['quads'] for t in tiles)==(nx-1)*(ny-1)
 else:assert tiles
 (O/'terrain_tile_layout.json').write_text(json.dumps(dict(nx=nx,ny=ny,spacing_m=float(xs[1]-xs[0]),quads=(nx-1)*(ny-1),tiles=tiles,shared_boundary='same exact original float vertex coordinate and UV; TerrainMix for ZGC, ForestCover for Miaofeng; per-face Exposure recalculated'),indent=2)+'\n')
 if MODE in ('miaofeng7','miaofeng7b'):
  groups=[] # only the actual locally affected replacement terrain tiles
 elif MODE=='zgc7':
  groups=[c for c in bpy.data.collections if c.name.startswith('V7_') and c.name!='V7_GradeAwareTerrain' and len([o for o in c.objects if o.type=='MESH'])>0]
 else:
  # Compare actual adjusted original tiles to the user-provided previous V5b scene,
  # export only true geometrically changed peripheral tiles under NEW distinct asset IDs.
  baseline=A[2];old=[o for o in s.objects if o.type=='MESH' and o.name.startswith('MF_Terrain_')]
  with bpy.data.libraries.load(baseline,link=False) as (src,dst):dst.objects=[o.name for o in old if o.name in src.objects]
  by={o.name.rsplit('.',1)[0]:o for o in dst.objects if o}
  changed=[]
  for o in old:
   q=by.get(o.name);assert q and len(q.data.vertices)==len(o.data.vertices)
   v0=np.empty((len(q.data.vertices),3),np.float32);v1=v0.copy();q.data.vertices.foreach_get('co',v0.ravel());o.data.vertices.foreach_get('co',v1.ravel())
   delta=np.abs(v1-v0).max(axis=1);nchange=int(np.sum(delta>.0001))
   if nchange:
    name='MF_V6_Updated_'+o.name;process(name,[o],pivot_of([o]));changed.append(dict(old_asset=o.name,new_asset=name,changed_vertices=nchange,max_delta_m=float(delta.max())))
  for q in dst.objects:
   if q:bpy.data.objects.remove(q,do_unlink=True)
  (O/'updated_peripheral_tiles.json').write_text(json.dumps(changed,indent=2)+'\n')
  groups=[c for c in bpy.data.collections if c.name.startswith('MF_V6_') and c.name!='MF_V6_MountainTerrain' and len([o for o in c.objects if o.type=='MESH'])>0]
elif MODE=='zgc8hero':
 groups=[c for c in bpy.data.collections if c.name in ('ZGC_HAIDIAN_HAIXING_V8_STUDY','ZGC_SUZHOU_CHANGYUAN_V8_STUDY') and any(o.type=='MESH' for o in c.objects)]
elif MODE=='sanya7':
 # Include live evaluated Ocean/GN geometry as an explicitly static render snapshot.
 source=bpy.data.objects['SY_V5_Coast_4280_12000_SurfaceNearSea'];dep=bpy.context.evaluated_depsgraph_get()
 mesh=bpy.data.meshes.new_from_object(source.evaluated_get(dep),preserve_all_data_layers=True,depsgraph=dep)
 coll=bpy.data.collections.new('SY_V7_OceanStaticEvaluatedSnapshot');s.collection.children.link(coll);ob=bpy.data.objects.new('SY_V7_OceanStaticEvaluatedSnapshot',mesh);coll.objects.link(ob)
 groups=[c for c in bpy.data.collections if c.name.startswith('SY_V7_') and any(o.type=='MESH' for o in c.objects)]
elif MODE=='sanya6':
 groups=[c for c in bpy.data.collections if c.name.startswith(('SY_V6_','SY_V6b_')) and any(o.type=='MESH' for o in c.objects)]
elif MODE=='zgc8':
 groups=[c for c in bpy.data.collections if c.name.startswith('ZGC_V8_') and any(o.type=='MESH' for o in c.objects)]
elif MODE=='props8':
 groups=[c for c in bpy.data.collections if c.name in ('RUSH_V8_Bench','RUSH_V8_Bin','RUSH_V8_BinRusted','RUSH_V8_CafeSet','RUSH_V8_CafePlant','RUSH_V8_Manhole') and any(o.type=='MESH' for o in c.objects)]
elif MODE=='sanya5':
 groups=[c for c in bpy.data.collections if c.name.startswith(('SY_V5_','SY_V5b_')) and not c.name.startswith('SY_V5_PalmPrototype') and len([o for o in c.objects if o.type=='MESH'])>0]
else:
 groups=[c for c in bpy.data.collections if c.name.startswith('RUSH_V7_') and len([o for o in c.objects if o.type=='MESH'])>0]
for c in sorted(groups,key=lambda c:c.name):
 obs=[o for o in c.objects if o.type=='MESH']
 pivot=Vector((0,0,0)) if MODE in ('plants','props8','zgc8hero') else pivot_of(obs)
 process(c.name,obs,pivot)
(O/'manifest.json').write_text(json.dumps(entries,indent=2)+'\n')
print('Exported',len(entries),'real FBX parts',sum(e['triangles'] for e in entries),'triangles',flush=True)
