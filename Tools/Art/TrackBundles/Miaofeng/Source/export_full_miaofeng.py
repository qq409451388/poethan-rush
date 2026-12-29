"""Actual full-route export from approved V8b editable scene, no UE runtime assertion.
Usage: blender -b V8b.blend -t 2 -P export_full_miaofeng.py -- OUT route.csv
Original authored road visual coverage, collision remains the existing analytic engine.
FBX per local asset origin, compact prototypes + actual instance transforms; no sky/camera/car/collision.
"""
import bpy,sys,math,hashlib,json,csv,re,bmesh
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
from scipy.spatial import cKDTree
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]).resolve();O.mkdir(parents=True,exist_ok=True)
(O/'Meshes').mkdir(exist_ok=True);(O/'Textures').mkdir(exist_ok=True)
RTE=Path(A[1]);s=bpy.context.scene;sourceblend=Path(bpy.data.filepath)
route=np.array([[float(q[k]) for k in ('x_m','y_m','z_m','heading_rad')] for q in csv.DictReader(RTE.open())]);assert len(route)==9601
origin=Vector(route[800,:3]);r=route.copy();r[:,:3]-=route[800,:3]
kd=cKDTree(r[:,:2])
def sha_bytes(d):return hashlib.sha256(d).hexdigest()
def sha_file(f):
 h=hashlib.sha256()
 with open(f,'rb') as z:
  for q in iter(lambda:z.read(2**20),b''):h.update(q)
 return h.hexdigest()
def arr(me):
 q=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get('co',q.ravel());return q
def sanitize(n):return re.sub('[^A-Za-z0-9_]+','_',n)
def asset_id(pre,n):
 a=sanitize(pre+n)
 return a[:58]+'_'+hashlib.sha1(n.encode()).hexdigest()[:7] if len(a)>66 else a
# Visible direct mesh inventory without expensive per-object collection traversal.
visible_col=set()
def walk(c,hidden=False):
 hidden=hidden or c.hide_render
 if not hidden:visible_col.add(c.name)
 for sub in c.children:walk(sub,hidden)
walk(s.collection)
visible_names={o.name for c in [s.collection,*bpy.data.collections] if c.name in visible_col for o in c.objects}
vis=[o for o in s.objects if not o.hide_render and o.name in visible_names]
byname={o.name:o for o in vis}
direct=[o for o in vis if o.type=='MESH' and not o.name.startswith('MF_V8_GN_') and 'BoundedAtmosphere' not in o.name]
empties=[o for o in vis if o.type=='EMPTY' and o.instance_type=='COLLECTION' and o.instance_collection]
gn=[o for o in vis if o.name.startswith('MF_V8_GN_') and o.type=='MESH']
bydata=defaultdict(list)
def key(o):return (o.data.name,tuple(m.name if m else 'None' for m in o.data.materials))
for o in direct:bydata[key(o)].append(o)
repeated={k:v for k,v in bydata.items() if len(v)>1};static=[v[0] for k,v in bydata.items() if len(v)==1]
print('inventory',len(direct),len(repeated),len(static),len(empties),len(gn),flush=True)
dg=bpy.context.evaluated_depsgraph_get()
# All instances derive from actual source matrices, not procedural guesses.
instances=[];max_matrix_error=0.
def row(aid,m):
 global max_matrix_error
 t,q,sc=m.decompose();rebuild=Matrix.Translation(t)@q.to_matrix().to_4x4()@Matrix.Diagonal(Vector((*sc,1.0)))
 err=max(abs(float(a-b)) for rr,ss in zip(m,rebuild) for a,b in zip(rr,ss));max_matrix_error=max(max_matrix_error,err)
 assert err<.001,(aid,err,'nonportable shear')
 assert all(math.isfinite(float(x)) for x in (*t,*q,*sc))
 return {'asset_id':aid,'position_m':list(t+origin),'rotation_xyzw':[q.x,q.y,q.z,q.w],'scale':list(sc)}
direct_protos={}
for k,objs in sorted(repeated.items(),key=lambda e:e[0]):
 aid=asset_id('MF_Proto_',k[0]);assert aid not in direct_protos;direct_protos[aid]=objs[0]
 for o in objs:instances.append(row(aid,o.matrix_world))
# Combined collection prototype geometry is in a single local metric root; actual dg child
# transforms permit reconstruction and verification of one root matrix per original tree.
collection_specs={}
for o in empties:collection_specs[o.instance_collection.name]=o.instance_collection
for o in gn:
 cn=o.get('source_collection');assert cn in bpy.data.collections;collection_specs[cn]=bpy.data.collections[cn]
collection_aid={cn:asset_id('MF_Collection_',cn) for cn in collection_specs}
child_setup={}
for cn,c in collection_specs.items():
 obs=[o for o in c.objects if o.type=='MESH' and not o.hide_render]
 assert obs,cn
 child_setup[cn]={o.name:Matrix.Translation(-c.instance_offset)@o.matrix_world.copy() for o in obs}
roots={};counts=Counter();actual_children=0;unknown=[]
for inst in dg.object_instances:
 if not inst.is_instance or inst.parent is None:continue
 parent=inst.parent.original;obj=inst.object.original
 if parent.name not in byname:continue
 if parent.type=='EMPTY' and parent.instance_type=='COLLECTION' and parent.instance_collection:
  cn=parent.instance_collection.name;root_key=(parent.name,)
 elif parent.name.startswith('MF_V8_GN_'):
  cn=parent.get('source_collection');root_key=None
 else:continue
 if obj.type!='MESH' or cn not in child_setup or obj.name not in child_setup[cn]:
  unknown.append((parent.name,obj.name,cn));continue
 m=inst.matrix_world.copy()@child_setup[cn][obj.name].inverted()
 # GN parent can generate many roots; matrix quantization groups actual child parts.
 if root_key is None:
  t,q,sc=m.decompose();root_key=(parent.name,*[round(float(x),3) for x in t],*[round(float(x),5) for x in q],*[round(float(x),5) for x in sc])
 if root_key in roots:
  a,old=roots[root_key];assert a==cn
  e=max(abs(float(x-y)) for rr,ss in zip(m,old) for x,y in zip(rr,ss));assert e<.002,(root_key,e)
 else:roots[root_key]=(cn,m)
 counts[root_key]+=1;actual_children+=1
assert not unknown,unknown[:8]
for k,(cn,m) in roots.items():
 assert counts[k]==len(child_setup[cn]),(k,cn,counts[k],len(child_setup[cn]))
 instances.append(row(collection_aid[cn],m))
expected_root=len(empties)+sum(len(o.data.vertices) for o in gn)
assert len(roots)==expected_root,(len(roots),expected_root)
print('actual root transforms',len(instances),len(roots),actual_children,max_matrix_error,flush=True)
# Road ray coverage and terrain clearance, entire 9.6 km including seam at 800/1900m.
road=[o for o in static if 'Road_11p6m' in o.name]
terrain=[o for o in static if o.name=='MF_V6_MountainTerrain' or o.name.startswith('MF_Terrain_')]
assert len(road)==3 and len(terrain)==49
def bv(o):
 vs=[o.matrix_world@v.co for v in o.data.vertices];fo=[tuple(p.vertices) for p in o.data.polygons]
 return (o.name,[min(v.x for v in vs),min(v.y for v in vs),max(v.x for v in vs),max(v.y for v in vs)],BVHTree.FromPolygons(vs,fo,all_triangles=False))
rb=[bv(o) for o in road];tb=[bv(o) for o in terrain]
def hit(bvs,x,y):
 h=[]
 for n,b,bvh in bvs:
  if b[0]-.02<=x<=b[2]+.02 and b[1]-.02<=y<=b[3]+.02:
   p,*_=bvh.ray_cast(Vector((x,y,1600)),Vector((0,0,-1)),3200)
   if p is not None:h.append((n,p.z))
 return h
road_count=0;overlaps=[];min_gap=999;max_grade_error=0;missing=[]
for st,(x,y,z,theta) in enumerate(r):
 for off in (-5.65,0,5.65):
  xx=x-math.sin(theta)*off;yy=y+math.cos(theta)*off
  hr=hit(rb,xx,yy);ht=hit(tb,xx,yy)
  if not hr or not ht:missing.append((st,off,len(hr),len(ht)));continue
  road_count+=1;zz=max(q[1] for q in hr);tg=max(q[1] for q in ht);min_gap=min(min_gap,zz-tg);max_grade_error=max(max_grade_error,abs(zz-z))
  if len(hr)>1:overlaps.append((st,off,[n for n,p in hr],max(p for n,p in hr)-min(p for n,p in hr)))
# End stations or exact seam lateral rays can lie infinitesimally outside quads.
# Recheck with actual centerline points 1cm inward along station, preserving same station coverage.
if missing:
 remain=[]
 for st,off,n1,n2 in missing:
  if st not in (0,800,1900,9600):remain.append((st,off,n1,n2));continue
  other=st+1 if st<9600 else st-1
  a=r[st]+.015*(r[other]-r[st]);x,y,z,theta=a
  xx=x-math.sin(theta)*off;yy=y+math.cos(theta)*off;hr=hit(rb,xx,yy);ht=hit(tb,xx,yy)
  if not hr or not ht:remain.append((st,off,n1,n2));continue
  road_count+=1;zz=max(q[1] for q in hr);min_gap=min(min_gap,zz-max(q[1] for q in ht));max_grade_error=max(max_grade_error,abs(zz-z))
 assert not remain,remain[:30]
assert road_count==len(r)*3
assert all(st in (800,1900) or (abs(st-800)<=1 or abs(st-1900)<=1) for st,*_ in overlaps),overlaps[:20]
assert max((q[-1] for q in overlaps),default=0)<.08
assert min_gap>.05,(min_gap,max_grade_error)
road_hashes={o.name:sha_bytes(arr(o.data).tobytes()) for o in road}
print('road coverage',road_count,'min terrain gap',min_gap,'max z error',max_grade_error,'shared seams',len(overlaps),flush=True)
del rb,tb
# Source materials referenced by all actual visible static and prototypes.
materials={}
for o in direct:
 for m in o.data.materials:
  if m:materials[m.name]=m
for cn,c in collection_specs.items():
 for o in c.objects:
  if o.type=='MESH':
   for m in o.data.materials:
    if m:materials[m.name]=m
textures={};texpaths={}
def packed(im):
 if im.name in texpaths:return texpaths[im.name]
 assert im.packed_file is not None,('unpacked image',im.name,im.filepath)
 data=im.packed_file.data;digest=sha_bytes(data)
 ext='.png' if data[:8]==b'\x89PNG\r\n\x1a\n' else '.jpg' if data[:2]==b'\xff\xd8' else '.exr' if data[:4]==b'v/1\x01' else Path(im.name).suffix or '.bin'
 # Collision-safe asset name: actual identical bytes share the same output.
 stem=sanitize(Path(im.name.split('.png')[0].split('.jpg')[0]).stem)
 rel='Textures/'+stem[:65]+'_'+digest[:10]+ext
 p=O/rel
 if not p.exists():p.write_bytes(data)
 else:assert sha_file(p)==digest
 textures[rel]=digest;texpaths[im.name]=rel
 return rel
def texrole(name):
 n=name.lower()
 if 'nor_gl' in n or 'normal' in n:return 'nor_gl'
 if 'arm' in n or 'orm' in n:return 'arm'
 if 'rough' in n:return 'rough'
 if 'alpha' in n or 'opacity' in n:return 'alpha'
 if 'metal' in n:return 'metal'
 if 'diff' in n or 'albedo' in n or 'basecolor' in n:return 'Diffuse'
 return None
def select_imgs(imags,prefix=None):
 out={}
 for im in imags:
  if prefix and prefix not in im.name.lower():continue
  role=texrole(im.name)
  if role and role not in out:out[role]=packed(im)
 return out
def find_first_color(nt,p):
 # Real original constant shader swatch; for textured materials the diffuse map is authoritative.
 col=list(p.inputs['Base Color'].default_value)[:3]
 if max(col)-min(col)<.0001 and min(col)>.65:
  for n in nt.nodes:
   if n.type=='MIX_RGB':
    for i in (1,2):
     ss=n.inputs[i]
     if not ss.is_linked:
      q=list(ss.default_value)[:3]
      if .03<max(q)<.85 and max(q)-min(q)>.035:return q
 return col
recipes={}
for mn,m in sorted(materials.items()):
 if not m.use_nodes:continue
 nt=m.node_tree;p=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
 if p is None:continue
 ims=[n.image for n in nt.nodes if n.type=='TEX_IMAGE' and n.image is not None]
 # Preserve every actual packed image used by the shader, even if generic UE recipe cannot reproduce nodes.
 allmaps={im.name:packed(im) for im in ims}
 maps=select_imgs(ims)
 low=mn.lower()
 if mn=='MF_Asphalt_CC0':maps=select_imgs(ims,'clean_asphalt') or maps
 if mn=='MF_TerrainBlend':maps=select_imgs(ims,'leafy_grass') or maps
 masked=('lod3_view' in low or 'leaves' in low or 'needle' in low or 'broadleaf_' in low or '_twig' in low or 'bermuda' in low or 'periwinkle' in low or 'shrub' in low)
 # True source alpha is present for atlas/card foliage if Alpha socket originally linked or
 # V8 leaf transparent outer mix; opaque modeled tree leaves may use alpha only if source map exists.
 alpha_source=maps.get('alpha')
 mode='masked' if masked and (alpha_source or 'lod3_view' in low or any(n.type=='BSDF_TRANSPARENT' for n in nt.nodes)) else 'opaque'
 if 'window' in low:mode='opaque' # dark non-transparent source window swatch; UE approximation stated
 rec={'base_color_linear':find_first_color(nt,p),'roughness':float(p.inputs['Roughness'].default_value),'metallic':float(p.inputs['Metallic'].default_value),'mode':mode,'maps':maps,'all_source_images':allmaps,'approximation':'source-image PBR approximation; procedural Cycles nodes not transplanted'}
 if maps.get('Diffuse'):rec['base_color_linear']=[1,1,1] # source diffuse should not be accidentally doubly tinted
 if mode=='masked':rec['opacity']=1.0;rec['alpha_channel']='RGB' if alpha_source else 'A';rec['two_sided']=True
 if mn=='MF_Galvanized':rec['metallic']=1.;rec['roughness']=.35
 if mn=='MF_Asphalt_CC0':
  rec['roughness']=.77;rec['road_wear']={'mask_RGB':allmaps.get('MF_V8_RoadWear_RGB.png'),'uv_u_offset':2.9,'uv_u_divisor':5.8,'uv_v_divisor':60,'channels':'R=wheel ruts; G=crack; B=oil, source-generated wear, optional UE graph'}
 if mn=='MF_TerrainBlend':
  rec['roughness']=.85;rec['terrain_layers']={'tile_scale':1.0,'rocky':select_imgs(ims,'rocky_terrain'),'rock_face':select_imgs(ims,'rock_face'),'vertex_color':'R ForestCover / G ForestShade / B slope / A1'}
 if not maps:rec['approximation']='swatch-only UE fallback from actual Principled source; Cycles procedural color and bump not baked'
 recipes[mn]=rec
print('material recipes',len(recipes),'packed source images',len(textures),flush=True)
# Export isolated scene, avoiding select_all over 33k actual objects for every FBX.
export_scene=bpy.data.scenes.new('MF_TEMP_METRIC_EXPORT');export_scene.unit_settings.system='METRIC';export_scene.unit_settings.scale_length=1.0
source_scene=s
assets=[];used_slots=set()
def switch_export():bpy.context.window.scene=export_scene
def cleanup_temp(o,me):
 bpy.data.objects.remove(o,do_unlink=True)
 if me.users==0:bpy.data.meshes.remove(me)
def fallback_uv(me,offset=Vector((0,0,0))):
 if me.uv_layers:return
 uv=me.uv_layers.new(name='UV0')
 for p in me.polygons:
  z=abs(p.normal.z);x=abs(p.normal.x);y=abs(p.normal.y)
  ax=(0,1) if z>=max(x,y) else (1,2) if x>=y else (0,2)
  for i in p.loop_indices:
   v=me.vertices[me.loops[i].vertex_index].co+offset;uv.data[i].uv=(v[ax[0]]/2.,v[ax[1]]/2.)
def clean(me):
 me.update()
 bad=any(p.area<1e-10 for p in me.polygons)
 if bad:
  bm=bmesh.new();bm.from_mesh(me);bmesh.ops.triangulate(bm,faces=list(bm.faces));kill=[p for p in bm.faces if p.calc_area()<1e-9]
  if kill:bmesh.ops.delete(bm,geom=kill,context='FACES_ONLY')
  dead=[v for v in bm.verts if not v.link_faces]
  if dead:bmesh.ops.delete(bm,geom=dead,context='VERTS')
  bm.to_mesh(me);bm.free();me.update()
 assert len(me.polygons)>0
def color_pack(me,terrainflag=False):
 if not terrainflag:return
 vals={}
 for k in ('ForestCover','MF_V7_ForestShade'):
  a=me.color_attributes.get(k)
  if a and a.domain=='POINT':
   q=np.empty((len(me.vertices),4),np.float32);a.data.foreach_get('color',q.ravel());vals[k]=q[:,0]
 inds=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',inds)
 norms=np.empty((len(me.polygons),3),np.float32);me.polygons.foreach_get('normal',norms.ravel());lens=np.empty(len(me.polygons),np.int32);me.polygons.foreach_get('loop_total',lens)
 b=np.repeat(np.clip(1-norms[:,2],0,1),lens)
 R=vals.get('ForestCover',np.zeros(len(me.vertices),np.float32))[inds];G=vals.get('MF_V7_ForestShade',np.zeros(len(me.vertices),np.float32))[inds]
 color=np.column_stack([np.clip(R,0,1),np.clip(G,0,1),b,np.ones(len(b))]).astype(np.float32);q=me.color_attributes.get('Color') or me.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='CORNER');q.data.foreach_set('color',color.ravel());me.color_attributes.active_color=q
 # UE imports one color stream. Retain only the packed semantic attribute on export copy.
 me.color_attributes.active_color_index=list(me.color_attributes.keys()).index('Color')
 me.color_attributes.render_color_index=me.color_attributes.active_color_index
 # Required source color attributes cannot be deleted in Blender 4.3; prioritize active Color on FBX export.
def part_mesh(o,faces=None):
 # evaluated source rock modifier; all other geometry exact source authored mesh
 if o.modifiers:
  eo=o.evaluated_get(dg);me=bpy.data.meshes.new_from_object(eo,preserve_all_data_layers=True,depsgraph=dg)
 else:me=o.data.copy()
 if faces is not None:
  mask=np.zeros(len(me.polygons),np.bool_);mask[faces]=True
  if not mask.all():
   bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table();bm.faces.index_update()
   kill=[p for p in bm.faces if not mask[p.index]]
   if kill:bmesh.ops.delete(bm,geom=kill,context='FACES_ONLY')
   dead=[v for v in bm.verts if not v.link_faces]
   if dead:bmesh.ops.delete(bm,geom=dead,context='VERTS')
   bm.to_mesh(me);bm.free();me.update()
 return me
def add_mesh(me,name,transform,pivot,terrainflag=False):
 # UV coordinates for new detail lacking authored UV use world-local coordinates before pivot shift.
 me.transform(transform);me.update();fallback_uv(me);color_pack(me,terrainflag)
 me.transform(Matrix.Translation(-pivot));clean(me)
 p=bpy.data.objects.new(name,me);export_scene.collection.objects.link(p);p.select_set(True);return p
def emit(aid,parts,pivot,kind='static',role='scenery',source_names=None):
 # parts tuples (mesh data copy, transform, terrain flag), single combined mesh per FBX.
 switch_export();objs=[]; temporary_names=[me.name for me,_,_ in parts]
 for me,transform,te in parts:objs.append(add_mesh(me,aid,transform,pivot,te))
 assert objs
 bpy.context.view_layer.objects.active=objs[0]
 if len(objs)>1:
  bpy.ops.object.join()
 o=bpy.context.view_layer.objects.active;me=o.data;o.name=aid;me.name=aid
 me.calc_loop_triangles();verts=arr(me);bounds=[verts.min(0).astype(float).tolist(),verts.max(0).astype(float).tolist()]
 slots=[m.name for m in me.materials if m];assert slots
 used_slots.update(slots)
 path=O/'Meshes'/(aid+'.fbx');bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,bake_anim=False,add_leaf_bones=False,path_mode='STRIP',prioritize_active_color=True,colors_type='LINEAR')
 data=path.read_bytes()
 # Remove machine-local asset path strings from binary without changing FBX string lengths.
 for pre in (O,sourceblend.parent):
  old=str(pre).encode()+b'/';rep=b'./'*(len(old)//2)+(b'/' if len(old)%2 else b'');data=data.replace(old,rep)
 if b'/workspace/' in data:
  # The exporter can retain source image filepath in relative metadata despite STRIP.
  # Scrub actual known source prefix through the original filename boundary.
  for im in bpy.data.images:
   raw=im.filepath.encode()
   if b'/workspace/' in raw and raw in data:
    n=len(raw);data=data.replace(raw,b'./'*(n//2)+(b'/' if n%2 else b''))
 assert b'/workspace/' not in data,(aid,'absolute path')
 path.write_bytes(data)
 e={'asset_id':aid,'kind':kind,'role':role,'file':'Meshes/'+path.name,'sha256':sha_bytes(data),'triangle_count':len(me.loop_triangles),'bounds_m':bounds,'pivot_game_m':list(pivot+origin) if kind=='static' else [0,0,0],'slots':slots,'source_objects':source_names or [],'bytes':len(data)}
 assets.append(e);print('FBX',aid,e['triangle_count'],len(data),flush=True)
 cleanup_temp(o,me)
 # Join can leave orphan source mesh copies; remove only temporary names with no users.
 for nm in temporary_names:
  q=bpy.data.meshes.get(nm)
  if q and q.users==0:bpy.data.meshes.remove(q)
 # Recoverable per-asset manifest in case an FBX import fails later.
 if len(assets)%10==0:(O/'export_checkpoint.json').write_text(json.dumps(assets,indent=2)+'\n')
 return e
# Need all source evaluated mesh copies before context switches only when requested; direct mesh copy safe.
# Source depsgraph stays accessible; evaluated rock is extracted now rather than after switching.
evmeshes={o.name:part_mesh(o) for o in static if o.modifiers}
# Terrain broad 6m source grid in 128-cell exact tiles. Shared grid vertices and UV0.
mt=bpy.data.objects['MF_V6_MountainTerrain'];v=arr(mt.data);xs=np.unique(v[:,0]);ys=np.unique(v[:,1]);nx=len(xs);ny=len(ys);assert nx*ny==len(v)
source_attrs={}
for k in ('ForestCover','MF_V7_ForestShade'):
 a=mt.data.color_attributes[k];q=np.empty((len(v),4),np.float32);a.data.foreach_get('color',q.ravel());source_attrs[k]=q
tiles=[];totalquads=0
for y in range(0,ny-1,128):
 for x in range(0,nx-1,128):
  xx=min(nx-1,x+128);yy=min(ny-1,y+128);ii,jj=np.meshgrid(np.arange(x,xx+1),np.arange(y,yy+1));ids=(jj*nx+ii).ravel();vv=v[ids];w=xx-x+1
  iy,ix=np.meshgrid(np.arange(yy-y),np.arange(xx-x),indexing='ij');j=(iy*w+ix).ravel();f=np.column_stack([j,j+1,j+w+1,j+w])
  name=f'MF_Track_Terrain_{x//128:02d}_{y//128:02d}';me=bpy.data.meshes.new(name);me.from_pydata(vv.tolist(),[],f.tolist());me.update();me.materials.append(mt.data.materials[0])
  uv=me.uv_layers.new(name='UV0');vi=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',vi);uv.data.foreach_set('uv',(vv[vi,:2]/2).astype(np.float32).ravel())
  for k,a in source_attrs.items():
   q=me.color_attributes.new(name=k,type='FLOAT_COLOR',domain='POINT');q.data.foreach_set('color',a[ids].ravel())
  me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),dtype=np.bool_))
  center=Vector((float(vv[0,0]),float(vv[0,1]),0))
  emit(name,[(me,Matrix.Identity(4),True)],center,'static','terrain',[mt.name]);tiles.append({'asset_id':name,'grid_bounds':[x,y,xx,yy],'quads':len(f)});totalquads+=len(f)
assert totalquads==(nx-1)*(ny-1)
# Original local 1.5m terrain tiles grouped 2x2, no source height edits.
local_groups=defaultdict(list)
for o in terrain:
 if o.name==mt.name:continue
 a,b=map(int,o.name.split('_')[-2:]);local_groups[(a//2,b//2)].append(o)
for (a,b),obs in sorted(local_groups.items()):
 pts=[o.matrix_world@Vector(v) for o in obs for v in o.bound_box];pivot=Vector((min(p.x for p in pts),min(p.y for p in pts),0))
 emit(f'MF_Track_DetailTerrain_{a:02d}_{b:02d}',[(o.data.copy(),o.matrix_world.copy(),True) for o in obs],pivot,'static','terrain',[o.name for o in obs])
# Full road / paint / shoulder / roadside scene spatial partition by nearest route station of actual face center.
# Original face topology and UVs kept; all faces assigned exactly one bucket.
static_groups=defaultdict(list);static_coverage={}
terrain_names={o.name for o in terrain}
for o in static:
 if o.name in terrain_names:continue
 src=evmeshes.get(o.name,o.data);n=len(src.polygons)
 if not n:continue
 pol=np.empty((n,3),np.float32);src.polygons.foreach_get('center',pol.ravel())
 mm=np.array(o.matrix_world,dtype=np.float64);pos=pol@mm[:3,:3].T+mm[:3,3];_,st=kd.query(pos[:,:2]);buckets=np.minimum(st//800,11)
 role='road_visual' if any(q in o.name for q in ('Road_11p6m','_Center','_Edges','Shoulder','WhiteEdge','YellowDouble','RepairSeams')) else 'roadside_visual'
 static_coverage[o.name]={'faces_source':n,'faces_assigned':0,'role':role}
 for b in np.unique(buckets):
  ids=np.flatnonzero(buckets==b);static_groups[(int(b),role)].append((o,ids,src));static_coverage[o.name]['faces_assigned']+=len(ids)
 assert static_coverage[o.name]['faces_assigned']==n
for (bucket,role),entries in sorted(static_groups.items()):
 pivot=Vector(r[min(bucket*800+400,9600),:3]);parts=[];names=[]
 for o,ids,src in entries:
  me=src.copy()
  if len(ids)!=len(me.polygons):
   mask=np.zeros(len(me.polygons),np.bool_);mask[ids]=True;bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table();bm.faces.index_update()
   kill=[p for p in bm.faces if not mask[p.index]]
   if kill:bmesh.ops.delete(bm,geom=kill,context='FACES_ONLY')
   dead=[v for v in bm.verts if not v.link_faces]
   if dead:bmesh.ops.delete(bm,geom=dead,context='VERTS')
   bm.to_mesh(me);bm.free();me.update()
  parts.append((me,o.matrix_world.copy(),False));names.append(o.name)
 emit(f'MF_Track_{role}_{bucket:02d}',parts,pivot,'static',role,names)
# Direct mesh prototypes and whole collection source prototypes; no per-tree merged scenery.
for aid,o in sorted(direct_protos.items()):emit(aid,[(o.data.copy(),Matrix.Identity(4),False)],Vector((0,0,0)),'prototype','instanced_foliage',[o.name])
for cn,c in sorted(collection_specs.items()):
 parts=[(o.data.copy(),(Matrix.Translation(-c.instance_offset)@o.matrix_world).copy(),False) for o in c.objects if o.type=='MESH' and not o.hide_render]
 emit(collection_aid[cn],parts,Vector((0,0,0)),'prototype','instanced_foliage',[o.name for o in c.objects if o.type=='MESH'])
# Asymmetric one-metre-style axis proof isolated, not spawned. AABB in source-local meters.
me=bpy.data.meshes.new('MF_AxisProbe');me.from_pydata([(.2,.4,.6),(1.1,.4,.6),(1.1,2.3,.6),(.2,2.3,.6),(.2,.4,3.7),(1.1,.4,3.7),(1.1,2.3,3.7),(.2,2.3,3.7)],[],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]);me.update();me.materials.append(materials['MF_Asphalt_CC0'])
probe=emit('MF_Track_AxisCalibration',[(me,Matrix.Identity(4),False)],Vector((0,0,0)),'prototype','axis_calibration',['axis calibration mesh, not scene']);assets.pop()
assert used_slots<=recipes.keys(),used_slots-recipes.keys()
# All manifests use original game route meters and local FBX pivots; instance asset ids exact.
aids={a['asset_id'] for a in assets};assert all(q['asset_id'] in aids for q in instances)
instfile=O/'instances.json';instfile.write_text(json.dumps(instances,separators=(',',':'))+'\n')
rec={'source_blend_sha256':sha_file(sourceblend),'source_route_sha256':sha_file(RTE),'authored_scene_origin_game_m':list(origin),'route_length_m':9600,'full_road_rays':road_count,'road_visual_coverage_m':[0,9600],'minimum_road_to_terrain_gap_m':min_gap,'maximum_road_grade_error_m':max_grade_error,'road_seam_overlap_rays':overlaps,'road_source_mesh_sha256':road_hashes,'grid_nx':nx,'grid_ny':ny,'grid_quads_exact':totalquads,'terrain_tiles':tiles,'original_local_terrain_tiles':48,'static_face_partition':static_coverage,'source_direct_mesh_objects':len(direct),'source_repeated_mesh_groups':len(direct_protos),'collection_instance_roots_actual':len(roots),'collection_child_mesh_count_actual':actual_children,'collection_root_expected':expected_root,'actual_instance_rows':len(instances),'maximum_source_transform_decompose_error':max_matrix_error,'source_static_objects':len(static),'source_empty_instances':len(empties),'source_gn_point_instances':sum(len(o.data.vertices) for o in gn),'excluded':'source lights, cameras, volume box; no collision mesh or gameplay changes','status':'actual geometry/transform export; independent FBX reimport pending; UE not tested'}
ver=O/'export_receipt.json';ver.write_text(json.dumps(rec,indent=2)+'\n')
manifest={'schema_version':1,'course_id':2,'route_length_m':9600,'purpose':'full_route_visual_candidate','source_route_sha256':sha_file(RTE),'coverage_m':[0,9600],'source_blend_sha256':rec['source_blend_sha256'],'coordinate_system':{'positions':'original game world metres, Z up; local Blender scene translated by original route station800 point','source_scene_origin_game_m':list(origin),'fbx_axes':'-Y forward, Z up, metric unit scale 1m; Unreal importer must pass asymmetric calibration and mesh bounds conversion','quaternion':'rotation_xyzw in source game basis; same transform coordinates as static pivots'},'replace_policy':'full bundle visual terrain/road/paint/roadside only after accepted import, retain analytic collision and gameplay; no duplicate old visuals','assets':assets,'instances_file':instfile.name,'instances_sha256':sha_file(instfile),'material_recipes':{k:recipes[k] for k in sorted(used_slots)},'texture_sha256':textures,'axis_calibration':{'file':probe['file'],'sha256':probe['sha256'],'bounds_m':probe['bounds_m']},'verification':{'file':ver.name,'sha256':sha_file(ver)},'limitations':'Full-length technical visual candidate over fictional authored route; not survey/photo-recreation. Source CC0 textures preserved and UE material recipes approximate Cycles node graphs, no UE runtime/build/performance tested.'}
(O/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('FINAL',len(assets),'assets',len(instances),'instances',len(textures),'textures',sum(a['bytes'] for a in assets),flush=True)
