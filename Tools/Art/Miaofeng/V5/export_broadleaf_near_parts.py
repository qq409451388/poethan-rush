"""Partition the two large near broadleaf FBXs by complete leaf islands.
No geometry deletion or LOD change; exact source triangle count is retained in
multiple small origin-aligned assets for distribution. Original combined FBX may
also be generated via export_tree_library.py."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene
def mesh_part(o,mask,name):
 m=o.data;V=np.empty((len(m.vertices),3),np.float32);m.vertices.foreach_get('co',V.ravel())
 ls=np.empty(len(m.polygons),np.int32);lt=ls.copy();m.polygons.foreach_get('loop_start',ls);m.polygons.foreach_get('loop_total',lt)
 vi=np.empty(len(m.loops),np.int32);m.loops.foreach_get('vertex_index',vi)
 uv=np.empty((len(m.loops),2),np.float32);m.uv_layers.active.data.foreach_get('uv',uv.ravel())
 ex=np.empty((len(m.loops),4),np.float32);m.color_attributes['Exposure'].data.foreach_get('color',ex.ravel())
 ids=np.flatnonzero(mask);lens=lt[ids];starts=ls[ids];loops=(np.repeat(starts-np.r_[0,np.cumsum(lens[:-1])],lens)+np.arange(lens.sum())).astype(np.int64)
 flat=vi[loops];uniq,inv=np.unique(flat,return_inverse=True);end=np.cumsum(lens);start=np.r_[0,end[:-1]]
 me=bpy.data.meshes.new(name);me.from_pydata(V[uniq].tolist(),[],[tuple(inv[i:j]) for i,j in zip(start,end)]);me.update()
 u=me.uv_layers.new(name='UV0');u.data.foreach_set('uv',uv[loops].ravel())
 e=me.color_attributes.new(name='Exposure',type='FLOAT_COLOR',domain='CORNER');e.data.foreach_set('color',ex[loops].ravel())
 for p in me.polygons:p.use_smooth=True
 ob=bpy.data.objects.new(name,me);s.collection.objects.link(ob);ob.data.materials.append(o.data.materials[0]);return ob
rec=[]
def export(name,obs):
 bpy.ops.object.select_all(action='DESELECT')
 for o in obs:o.hide_set(False);o.select_set(True)
 bpy.context.view_layer.objects.active=obs[0]
 p=out/(name+'.fbx');bpy.ops.export_scene.fbx(filepath=str(p),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
 d=p.read_bytes()
 for path in (out.resolve(),Path(bpy.data.filepath).resolve().parent):
  old=str(path).encode()+b'/';new=b'./'*(len(old)//2)+(b'/' if len(old)%2 else b'');d=d.replace(old,new)
 assert b'/workspace/' not in d;p.write_bytes(d)
 return dict(asset=name,file=p.name,sha256=hashlib.sha256(d).hexdigest(),objects=len(obs),triangles=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in obs),materials=sorted({m.name for o in obs for m in o.data.materials}),bytes=len(d))
for variant in ('A','B'):
 key=f'MF_V5_Broadleaf_{variant}_LOD0';C=bpy.data.collections[key];originals=list(C.objects);leaf=next(o for o in originals if o.name.endswith('_leaves'));other=[o for o in originals if o!=leaf]
 m=leaf.data;edges=np.empty((len(m.edges),2),np.int32);m.edges.foreach_get('vertices',edges.ravel());g=csr_matrix((np.ones(len(edges),np.uint8),(edges[:,0],edges[:,1])),shape=(len(m.vertices),len(m.vertices)));n,labels=connected_components(g,directed=False)
 ls=np.empty(len(m.polygons),np.int32);lt=ls.copy();m.polygons.foreach_get('loop_start',ls);m.polygons.foreach_get('loop_total',lt);vi=np.empty(len(m.loops),np.int32);m.loops.foreach_get('vertex_index',vi);lc=labels[vi[ls]]
 counts=np.bincount(lc,weights=lt-2,minlength=n);parts=np.zeros(n,np.int32);used=[0]*4
 for i in np.argsort(-counts):
  k=min(range(4),key=lambda j:used[j]);parts[i]=k;used[k]+=int(counts[i])
 first=len(rec);rec.append(export(key+'_Structure',other))
 for i in range(4):
  o=mesh_part(leaf,parts[lc]==i,key+f'_LeavesPart{i:02d}');rec.append(export(key+f'_LeavesPart{i:02d}',[o]));me=o.data;bpy.data.objects.remove(o,do_unlink=True);bpy.data.meshes.remove(me)
 tri=sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in originals);assert sum(e['triangles'] for e in rec[first:])==tri
 for o in originals:o.hide_set(True)
(out/'manifest.json').write_text(json.dumps(rec,indent=2));print('partitioned 2 near LODs into',len(rec),'actual FBX parts')
