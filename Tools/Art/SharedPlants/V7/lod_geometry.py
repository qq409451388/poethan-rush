"""Connected-island and exact-UV tools, reused from Miaofeng V5 producer."""
import bpy, numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
def data(o):
 me=o.data;V=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get('co',V.ravel())
 M=np.array(o.matrix_world,dtype=np.float64);V=(V@M[:3,:3].T+M[:3,3]).astype(np.float32)
 # Source tree origin is stem. Use x/y centroid of the lowest 3% height vertices.
 lo=V.min(axis=0);hi=V.max(axis=0);low=V[V[:,2]<lo[2]+.03*(hi[2]-lo[2])];pivot=np.array([np.median(low[:,0]),np.median(low[:,1]),lo[2]],np.float32);V-=pivot
 edges=np.empty((len(me.edges),2),np.int32);me.edges.foreach_get('vertices',edges.ravel());g=csr_matrix((np.ones(len(edges),np.uint8),(edges[:,0],edges[:,1])),shape=(len(V),len(V)))
 nc,labels=connected_components(g,directed=False);del g,edges
 ls=np.empty(len(me.polygons),np.int32);lt=ls.copy();mi=ls.copy();me.polygons.foreach_get('loop_start',ls);me.polygons.foreach_get('loop_total',lt);me.polygons.foreach_get('material_index',mi)
 vi=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',vi);lc=labels[vi[ls]]
 uv=np.empty((len(me.loops),2),np.float32);assert me.uv_layers;me.uv_layers.active.data.foreach_get('uv',uv.ravel())
 count=np.bincount(labels,minlength=nc).astype(np.float64);centers=np.stack([np.bincount(labels,weights=V[:,i],minlength=nc)/np.maximum(1,count) for i in range(3)],axis=1).astype(np.float32)
 return dict(V=V,ls=ls,lt=lt,mi=mi,vi=vi,uv=uv,labels=labels,lc=lc,nc=nc,centers=centers,parts=[m.name for m in me.materials],height=float(V[:,2].max()))
def select_components(D,mask,budget,seed,grid):
 counts=np.bincount(D['lc'][mask],weights=D['lt'][mask]-2,minlength=D['nc']).astype(np.int64);ids=np.flatnonzero(counts>0)
 rng=np.random.default_rng(seed);score=rng.random(len(ids));cent=D['centers'][ids]
 # Stratified canopy sample: preserve spatial distribution rather than blindly removing faces.
 for attempt in range(30):
  vox=np.floor(cent/grid).astype(np.int64);key=vox[:,0]*73856093 ^ vox[:,1]*19349663 ^ vox[:,2]*83492791
  order=np.lexsort((score,key));ordered=key[order];unique=np.r_[True,ordered[1:]!=ordered[:-1]];chosen=ids[order[unique]]
  if counts[chosen].sum()<=budget:break
  grid*=1.15
 available=ids[~np.isin(ids,chosen)];rng.shuffle(available);current=int(counts[chosen].sum())
 if current>budget:
  rng.shuffle(chosen);j=np.searchsorted(np.cumsum(counts[chosen]),budget,side='right');chosen=chosen[:j];current=int(counts[chosen].sum())
 k=np.searchsorted(np.cumsum(counts[available]),max(0,budget-current),side='right');chosen=np.r_[chosen,available[:k]]
 selected=mask&np.isin(D['lc'],chosen)
 return selected,len(chosen),int((D['lt'][selected]-2).sum())
def extract(D,mask,name,material,collection,scale_leaf=1.,variant=0):
 ids=np.flatnonzero(mask);assert len(ids)
 # Preserve actual polygon winding and UV0 from the locked vendor FBX.
 lens=D['lt'][ids];starts=D['ls'][ids];loops=(np.repeat(starts-np.r_[0,np.cumsum(lens[:-1])],lens)+np.arange(lens.sum())).astype(np.int64)
 flat=D['vi'][loops];iv,inv=np.unique(flat,return_inverse=True);vertices=D['V'][iv].copy()
 if scale_leaf>1:
  c=D['centers'][D['labels'][iv]];d=vertices-c;dist=np.linalg.norm(d,axis=1);max_r=D['height']*.12
  sf=np.minimum(scale_leaf,max_r/np.maximum(dist,1e-6));sf=np.maximum(1.,sf);vertices=c+d*sf[:,None]
 # Broadleaf derivative variant: different coherent branch lean/height, deterministic, not survey.
 if variant:
  z=vertices[:,2]/max(D['height'],.001);vertices[:,0]=vertices[:,0]*.89+.10*D['height']*z*z;vertices[:,1]=vertices[:,1]*1.12-.055*D['height']*z*z;vertices[:,2]*=1.07
 ends=np.cumsum(lens);starts2=np.r_[0,ends[:-1]]
 faces=[tuple(inv[i:j]) for i,j in zip(starts2,ends)]
 me=bpy.data.meshes.new(name);me.from_pydata(vertices.tolist(),[],faces);me.update()
 uv=me.uv_layers.new(name='UV0');uv.data.foreach_set('uv',D['uv'][loops].astype(np.float32).ravel())
 ob=bpy.data.objects.new(name,me);collection.objects.link(ob);me.materials.append(material)
 # Smooth curves for actual scanned geometry; leaf components are small independent patches.
 for f in me.polygons:f.use_smooth=True
 return ob
def decimate(o,target):
 tri=sum(len(f.vertices)-2 for f in o.data.polygons)
 if tri<=target:return
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
 mod=o.modifiers.new('MetricGameLOD','DECIMATE');mod.decimate_type='COLLAPSE';mod.ratio=max(.005,target/tri);mod.use_collapse_triangulate=True
 bpy.ops.object.modifier_apply(modifier=mod.name)
def exposure(o):
 me=o.data;me.update();f=np.empty((len(me.polygons),3),np.float32);me.polygons.foreach_get('normal',f.ravel())
 start=np.empty(len(me.polygons),np.int32);length=start.copy();me.polygons.foreach_get('loop_start',start);me.polygons.foreach_get('loop_total',length)
 c=np.empty((len(me.loops),4),np.float32);c[:,0]=np.repeat(np.maximum(0.,f[:,2]),length);c[:,1]=.70;c[:,2]=.45;c[:,3]=1
 attr=me.color_attributes.new(name='Exposure',type='FLOAT_COLOR',domain='CORNER');attr.data.foreach_set('color',c.ravel())
def stats(o):
 p=o.data.polygons;return sum(len(f.vertices)-2 for f in p),sum(f.area<1e-12 for f in p)
