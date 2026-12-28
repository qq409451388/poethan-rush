"""Derive game-candidate tree LODs from byte-locked Poly Haven CC0 source geometry.
Keep connected leaf/twig components and exact atlas UVs; split/deform only for game LOD.
No claim of measured Beijing botany, Nanite, engine performance, or visual acceptance.
"""
import bpy,sys,math,json,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
OUT=Path(sys.argv[sys.argv.index('--')+1]).resolve();OUT.mkdir(parents=True,exist_ok=True)
BASE=Path(__file__).resolve().parent;src=BASE/'trees';lock=json.loads((src/'model_lock.json').read_text())
for e in lock:
 p=src/e['file'];assert p.is_file() and p.stat().st_size==e['bytes'] and hashlib.md5(p.read_bytes()).hexdigest()==e['md5'],p
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=1;s.render.engine='CYCLES';s.cycles.samples=40;s.cycles.use_denoising=False;s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100;s.render.threads_mode='FIXED';s.render.threads=7;s.view_settings.view_transform='AgX'
def coll(name):
 c=bpy.data.collections.new(name);s.collection.children.link(c);return c
def image(asset,suffix,non=False):
 e=next(q for q in lock if q['asset']==asset and Path(q['file']).name.startswith(asset+suffix));p=src/e['file']
 im=bpy.data.images.load(str(p),check_existing=True);im.colorspace_settings.name='Non-Color' if non else 'sRGB';im.use_fake_user=True;return im
def shader(asset,part,leaf=False):
 # Prefix/suffix in locked vendor file names; all material data comes from actual CC0 texture channels.
 if asset=='tree_small_02':stem={'trunk':'_','branches':'_branch_','leaves':'_leaves_'}[part]
 else:stem='_'+part+'_'
 m=bpy.data.materials.new('MF_V5_'+asset+'_'+part);m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links
 p=n.new('ShaderNodeBsdfPrincipled');o=n.new('ShaderNodeOutputMaterial')
 def tex(k,non=False):
  t=n.new('ShaderNodeTexImage');t.image=image(asset,stem+k+'_',non);return t
 c=tex('diff');normal=tex('nor_gl',True);rough=tex('rough',True)
 nm=n.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.65;l.new(normal.outputs['Color'],nm.inputs['Color']);l.new(nm.outputs[0],p.inputs['Normal'])
 w=n.new('ShaderNodeValue');w.name='Wetness';w.outputs[0].default_value=0
 sn=n.new('ShaderNodeValue');sn.name='SnowAmount';sn.outputs[0].default_value=0
 base=c.outputs['Color']
 if leaf:
  rnd=n.new('ShaderNodeObjectInfo');r=n.new('ShaderNodeMapRange');r.inputs['To Min'].default_value=.72;r.inputs['To Max'].default_value=1.0;l.new(rnd.outputs['Random'],r.inputs['Value'])
  tint=n.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';l.new(r.outputs[0],tint.inputs[0]);l.new(base,tint.inputs[1]);tint.inputs[2].default_value=(.82,1.00,.83,1);base=tint.outputs[0]
  a=tex('alpha',True);l.new(a.outputs['Color'],p.inputs['Alpha']);p.inputs['Subsurface Weight'].default_value=.05
 wet=n.new('ShaderNodeMixRGB');wet.blend_type='MULTIPLY';l.new(w.outputs[0],wet.inputs[0]);l.new(base,wet.inputs[1]);wet.inputs[2].default_value=(.58,.61,.62,1)
 geo=n.new('ShaderNodeNewGeometry');sep=n.new('ShaderNodeSeparateXYZ');l.new(geo.outputs['Normal'],sep.inputs[0]);r=n.new('ShaderNodeMapRange');r.clamp=True;r.inputs['From Min'].default_value=.35;r.inputs['From Max'].default_value=.95;l.new(sep.outputs['Z'],r.inputs[0])
 m0=n.new('ShaderNodeMath');m0.operation='MULTIPLY';l.new(sn.outputs[0],m0.inputs[0]);l.new(r.outputs[0],m0.inputs[1])
 snow=n.new('ShaderNodeMixRGB');l.new(m0.outputs[0],snow.inputs[0]);l.new(wet.outputs[0],snow.inputs[1]);snow.inputs[2].default_value=(.86,.9,.92,1);l.new(snow.outputs[0],p.inputs['Base Color'])
 wr=n.new('ShaderNodeMixRGB');l.new(w.outputs[0],wr.inputs[0]);l.new(rough.outputs['Color'],wr.inputs[1]);wr.inputs[2].default_value=(.38,.38,.38,1);l.new(wr.outputs[0],p.inputs['Roughness']);l.new(p.outputs[0],o.inputs['Surface'])
 m['license']='CC0 '+asset;m['source']='https://polyhaven.com/a/'+asset
 return m
materials={};summary=[]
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
# Create real PBR materials without vendor-specific autogenerated node groups.
for a,parts in [('tree_small_02',('trunk','branches','leaves')),('pine_sapling_small',('bark','twig'))]:
 for p in parts:materials[(a,p)]=shader(a,p,p in ('leaves','twig'))
for asset in ('pine_sapling_small','tree_small_02'):
 f=next(src.glob(asset+'/*.fbx'));before=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=str(f),use_image_search=False)
 originals=sorted([o for o in bpy.data.objects if o not in before and o.type=='MESH'],key=lambda o:o.name)
 for index,original in enumerate(originals):
  D=data(original);print('Source',original.name,D['height'],len(D['V']),flush=True)
  variants=[0,1] if asset=='tree_small_02' else [0]
  for variant in variants:
   code=('Broadleaf_'+('A' if variant==0 else 'B')) if asset=='tree_small_02' else 'Pine_'+original.name.rsplit('_',1)[-1].upper()
   for lod in range(3):
    name=f'MF_V5_{code}_LOD{lod}';C=coll(name);parts=[];tot=0;comp_count=0
    for k,sourcepart in enumerate(D['parts']):
     part=sourcepart.rsplit('_',1)[-1];mask=D['mi']==k
     if part in ('leaves','twig'):
      budget=[400000,145000,52000][lod] if part=='leaves' else [80000,32000,11000][lod]
      grid=([.075,.14,.23][lod] if part=='leaves' else [.019,.038,.065][lod])
      selected,c,t=select_components(D,mask,budget,501+index*33+variant*77+lod,grid)
      ob=extract(D,selected,name+'_'+part,materials[(asset,part)],C,([2.65,3.2,4.0][lod] if part=='leaves' else [1.35,1.90,2.55][lod]),variant)
      comp_count+=c
     else:
      ob=extract(D,mask,name+'_'+part,materials[(asset,part)],C,1,variant)
      target={'trunk':[8500,3200,900],'branches':[18000,5500,1600],'bark':[2500,1100,450]}[part][lod]
      decimate(ob,target)
     # Preserve UV and approximate exposure after topology simplification.
     exposure(ob);tri,bad=stats(ob);assert ob.data.uv_layers and ob.data.color_attributes
     if bad:print('Warning degenerate source-derived polygons',name,part,bad,flush=True)
     tot+=tri;parts.append(dict(name=ob.name,triangles=tri,small_or_zero_area=bad))
     ob['source_license']='CC0';ob['asset_name']=name
    print(name,tot,comp_count,flush=True)
    summary.append(dict(asset=name,source=asset,source_object=original.name,lod=lod,variant=variant,target_geometry='preserved atlas/connected source leaf islands; decimated branch/trunk',parts=parts,triangle_count=tot,leaf_components=comp_count))
  me=original.data;bpy.data.objects.remove(original,do_unlink=True)
  if not me.users:bpy.data.meshes.remove(me)
 # Remove any empty imported group roots; do not touch generated prototypes.
 for o in list(bpy.data.objects):
  if o not in before and o.type!='MESH' and not o.children:bpy.data.objects.remove(o,do_unlink=True)
# Restore only generated art assets. Materials and textures remain packed, original high poly source excluded.
for m in list(bpy.data.meshes):
 if not m.users:bpy.data.meshes.remove(m)
for m in list(bpy.data.materials):
 if not m.users:bpy.data.materials.remove(m)
# Keep all prototype objects centered at their source-ground local pivot for append/import.
for o in list(bpy.data.objects):
 if o.type=='MESH':o.hide_render=True;o.hide_set(True)
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Miaofeng_V5_Tree_LOD_Library.blend'),compress=True)
(OUT/'tree_lod_receipt.json').write_text(json.dumps(summary,indent=2))
print('Saved',len(summary),'prototype/LOD groups; no UE validation',flush=True)
