"""Actual full source geometry export; Blender 4.3.2; no gameplay changes."""
import bpy,sys,csv,json,hashlib,math,collections,re
from pathlib import Path
from mathutils import Vector,Matrix
import numpy as np,bmesh
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]).resolve();RPATH=O/'sanya.csv';O.mkdir(exist_ok=True);(O/'FBX').mkdir(exist_ok=True);(O/'Textures').mkdir(exist_ok=True)
s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
R=np.array([[float(q[k]) for k in ('x_m','y_m','z_m','heading_rad')] for q in csv.DictReader(RPATH.open())]);assert len(R)==12001
offset=Vector(R[2500,:3]);source_sha=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def arr(v):return [float(x) for x in v]
def slug(n):return re.sub(r'[^A-Za-z0-9_]','_',n)
def tri(m):return sum(len(p.vertices)-2 for p in m.polygons)
def coords(m):
 v=np.empty((len(m.vertices),3),np.float32);m.vertices.foreach_get('co',v.ravel());return v
def vol(o):return any(m and m.use_nodes and any(n.type=='OUTPUT_MATERIAL' and n.inputs['Volume'].is_linked for n in m.node_tree.nodes) for m in o.data.materials)
visible=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not vol(o)];excluded=[o.name for o in s.objects if o.type=='MESH' and o not in visible]
empties=[o for o in s.objects if o.type=='EMPTY' and o.instance_type=='COLLECTION' and not o.hide_render]
assert len(visible)==2377 and len(empties)==6045,(len(visible),len(empties))
by_mesh=collections.defaultdict(list)
for o in visible:by_mesh[o.data].append(o)
assets=[];placements=[];sources={};materials=set();deleted=0
roads=sorted([o for o in visible if 'Road18m' in o.name],key=lambda o:min((o.matrix_world@Vector(v)).x for v in o.bound_box));assert len(roads)==3
road=[]
for o,(lo,hi) in zip(roads,[(0,2500),(2500,4280),(4280,12000)]):
 v=coords(o.data);assert len(v)==(hi-lo+1)*2
 vv=np.array([arr(o.matrix_world@Vector(p)+offset) for p in v]).reshape(-1,2,3)
 e=np.linalg.norm(vv.mean(1)-R[lo:hi+1,:3],axis=1);w=np.linalg.norm(vv[:,1]-vv[:,0],axis=1);assert max(e)<.003 and max(abs(w-18))<.003,(o.name,e.max(),max(abs(w-18)))
 road.append(dict(source=o.name,station_m=[lo,hi],samples=hi-lo+1,centerline_max_error_m=float(e.max()),width_max_error_m=float(max(abs(w-18))),source_coords_sha256=hashlib.sha256(v.tobytes()).hexdigest(),quads=len(o.data.polygons)))
dump(O/'road_coverage.json',dict(route_length_m=12000,source_route_sha256=sha(RPATH),span=road,source_origin_game_m=arr(offset),coverage_samples=12001,collision_policy='Visual replacement only; retain exact existing analytic route collision.'))
def emit(asset,parts,pivot,kind,cat):
 global deleted
 cps=[];counts=[];temp=[]
 for o,mat in parts:
  me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg) if o.modifiers else o.data.copy()
  temp.append(me);me.transform(mat);me.update()
  if mat.to_3x3().determinant()<0:me.flip_normals()
  before=tri(me)
  if any(p.area<1e-10 for p in me.polygons):
   bm=bmesh.new();bm.from_mesh(me);bmesh.ops.triangulate(bm,faces=list(bm.faces));bad=[f for f in bm.faces if f.calc_area()<1e-10];bmesh.ops.delete(bm,geom=bad,context='FACES_ONLY');bm.to_mesh(me);bm.free();me.update()
  after=tri(me);deleted+=before-after;assert after>0,(o.name,asset)
  assert me.uv_layers and all(m for m in me.materials),(o.name,asset)
  u=me.uv_layers.active
  if u.name!='UVMap':
   if me.uv_layers.get('UVMap'):me.uv_layers['UVMap'].name='UVMap_secondary'
   u.name='UVMap'
  cp=bpy.data.objects.new(slug(o.name),me);s.collection.objects.link(cp);cps.append(cp);counts.append(dict(source_id=o.name,source_triangles=before,export_triangles=after))
 for o in bpy.context.selected_objects:o.select_set(False)
 for o in cps:o.select_set(True)
 bpy.context.view_layer.objects.active=cps[0]
 if len(cps)>1:bpy.ops.object.join()
 ob=bpy.context.view_layer.objects.active;ob.name=asset;m=ob.data;m.name=asset
 slots=[m.name for m in ob.data.materials];assert len(set(slots))==len(slots),(asset,slots)
 materials.update(slots);v=coords(m);b=[arr(v.min(0)),arr(v.max(0))];n=tri(m);assert n==sum(x['export_triangles'] for x in counts)
 f=O/'FBX'/(asset+'.fbx')
 bpy.ops.export_scene.fbx(filepath=str(f),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,bake_anim=False,add_leaf_bones=False,path_mode='STRIP')
 data=f.read_bytes()
 for prefix in (O,Path(bpy.data.filepath).resolve().parent):
  old=str(prefix).encode()+b'/';new=b'./'*(len(old)//2)+(b'/' if len(old)%2 else b'');data=data.replace(old,new)
 assert b'/workspace/' not in data,f;f.write_bytes(data)
 assets.append(dict(asset_id=asset,kind=kind,category=cat,file=str(f.relative_to(O)),sha256=sha(f),triangle_count=n,bounds_m=b,pivot_game_m=arr(pivot),slots=slots,bytes=f.stat().st_size,source_parts=counts))
 print('EXPORT',asset,n,f.stat().st_size,flush=True)
 bpy.data.objects.remove(ob,do_unlink=True)
 for me in temp:
  try:
   if me.users==0:bpy.data.meshes.remove(me)
  except ReferenceError:pass
 dump(O/'export_progress.json',dict(assets=assets,placements_count=len(placements),source_count=len(sources)))
 return asset
def place(asset,o,M):
 M=Matrix.Translation(offset)@M;loc,q,sc=M.decompose();q.normalize();C=Matrix.LocRotScale(loc,q,sc);err=max(abs(M[i][j]-C[i][j]) for i in range(4) for j in range(4));assert err<.001,(o.name,err)
 placements.append(dict(asset_id=asset,source_id=o.name,position_m=arr(loc),rotation_xyzw=[q.x,q.y,q.z,q.w],scale=arr(sc),matrix_game_m=[arr(row) for row in M],matrix_decomposition_max_error=err))
 for _ in [0]:sources[o.name]=asset
for m,obs in sorted(by_mesh.items(),key=lambda x:x[0].name):
 if len(obs)<2:continue
 o=obs[0];asset='SY_P_'+slug(m.name)
 assert all(not z.modifiers and [q.material.name for q in z.material_slots]==[q.material.name for q in o.material_slots] for z in obs)
 emit(asset,[(o,Matrix.Identity(4))],Vector((0,0,0)),'prototype','plant_shared_mesh')
 for z in obs:place(asset,z,z.matrix_world)
for coll in sorted({o.instance_collection for o in empties},key=lambda c:c.name):
 asset='SY_C_'+slug(coll.name);children=[o for o in coll.all_objects if o.type=='MESH' and not o.hide_render];assert children and all(o.type=='MESH' for o in coll.all_objects)
 emit(asset,[(o,Matrix.Translation(-coll.instance_offset)@o.matrix_world) for o in children],Vector((0,0,0)),'prototype','plant_or_furniture_collection')
 for z in empties:
  if z.instance_collection==coll:place(asset,z,z.matrix_world)
static=collections.defaultdict(list)
for me,ls in by_mesh.items():
 if len(ls)!=1:continue
 o=ls[0];n=o.name;pts=[o.matrix_world@Vector(x)+offset for x in o.bound_box];lo=Vector([min(v[i] for v in pts) for i in range(3)]);hi=Vector([max(v[i] for v in pts) for i in range(3)]);c=(lo+hi)/2
 if 'Road18m' in n:cat='road'
 elif any(x in n for x in ('CenterLines','LaneDashes','EdgeMarkings')):cat='road_marking'
 elif any(x in n for x in ('CurbTop','CurbVertical','Sidewalk')) or n.endswith('Promenade'):cat='roadside_ground'
 elif any(x in n for x in ('DrySand','WetSand','ShallowSeabed','InlandGround','InlandRelief','OffshoreRidge')):cat='terrain_coast'
 elif any(x in n for x in ('SurfaceNearSea','DistantSeaUnderlay','SurfFoam','WhiteSurfCrests')):cat='ocean_surface'
 else:cat='scenery'
 key=(cat,'long_'+slug(n)) if max(hi[i]-lo[i] for i in range(2))>650 or cat=='road' else (cat,f'tile_{math.floor(c.x/500):03d}_{math.floor(c.y/500):03d}'.replace('-','N'))
 static[key].append((o,lo,hi))
for (cat,key),ls in sorted(static.items()):
 batches=[];cur=[];ct=0
 for item in sorted(ls,key=lambda z:z[0].name):
  n=tri(item[0].data)
  if cur and ct+n>200000:batches.append(cur);cur=[];ct=0
  cur.append(item);ct+=n
 if cur:batches.append(cur)
 for i,bat in enumerate(batches):
  lo=Vector([min(z[1][j] for z in bat) for j in range(3)]);hi=Vector([max(z[2][j] for z in bat) for j in range(3)]);p=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,0));asset='SY_S_'+cat+'_'+key+f'_{i:02d}'
  emit(asset,[(o,Matrix.Translation(offset-p)@o.matrix_world) for o,_,_ in bat],p,'static',cat)
  for o,_,_ in bat:sources[o.name]=asset
calm=bpy.data.meshes.new('AxisCalMesh');calm.from_pydata([(.2,.4,.6),(1.1,.4,.6),(.3,2.3,.7),(.4,.6,3.7)],[],[(0,2,1),(0,1,3),(0,3,2),(1,2,3)]);calm.materials.append(bpy.data.materials['SY_Asphalt_CC0']);calm.uv_layers.new(name='UVMap');calm.update();calo=bpy.data.objects.new('AxisCalSource',calm);s.collection.objects.link(calo)
emit('SY_AxisCalibration',[(calo,Matrix.Identity(4))],Vector((0,0,0)),'calibration','non_visible_axis');cal=assets.pop();bpy.data.objects.remove(calo,do_unlink=True);bpy.data.meshes.remove(calm)
def value(v):
 try:return arr(v)
 except (TypeError,ValueError):
  try:return float(v)
  except (TypeError,ValueError):return str(v)
recipes={};alltex={};graphs={}
roles={'Diffuse','nor_gl','arm','rough','metal','alpha','nor_dx','ao'}
for name in sorted(materials):
 m=bpy.data.materials[name];p=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None);assert p,name
 c=arr(p.inputs['Base Color'].default_value)[:3]
 if p.inputs['Base Color'].is_linked and all(abs(z-.8)<.001 for z in c):c=arr(m.diffuse_color)[:3]
 rec=dict(base_color_linear=[min(1.,max(0.,v)) for v in c],roughness=float(p.inputs['Roughness'].default_value),metallic=float(p.inputs['Metallic'].default_value),mode='opaque',maps={})
 if p.inputs['Alpha'].is_linked or p.inputs['Alpha'].default_value<.99:rec.update(mode='masked',opacity=float(p.inputs['Alpha'].default_value))
 if p.inputs['Transmission Weight'].default_value>.1:rec.update(mode='translucent',opacity=.35)
 ims={};nodes=[];links=[]
 for n in m.node_tree.nodes:
  q=dict(name=n.name,type=n.type,inputs={j.name:value(j.default_value) for j in n.inputs if hasattr(j,'default_value')})
  if n.type=='TEX_IMAGE' and n.image:
   im=n.image;f=O/'Textures'/(slug(Path(im.name).stem)+Path(im.name).suffix.lower());assert im.packed_file,(name,im.name)
   if not f.exists():f.write_bytes(im.packed_file.data)
   fp=str(f.relative_to(O));alltex[fp]=sha(f);q.update(image=fp,colorspace=im.colorspace_settings.name);ims[im.name.lower()]=fp
  if n.type=='VALTORGB':q['color_ramp']=[dict(position=e.position,color=arr(e.color)) for e in n.color_ramp.elements]
  nodes.append(q)
 for l in m.node_tree.links:links.append([l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name])
 for k,fp in sorted(ims.items()):
  if 'nor_gl' in k:rec['maps']['nor_gl']=fp
  elif '_arm_' in k:rec['maps']['arm']=fp
  elif '_rough' in k:rec['maps']['rough']=fp
  elif '_metal' in k:rec['maps']['metal']=fp
  elif '_alpha' in k or '_opacity' in k:rec['maps']['alpha']=fp;rec['mode']='masked'
  elif '_diff' in k:rec['maps']['Diffuse']=fp
  elif 'roadwear' in k:rec['maps']['roadwear_rgb']=fp
  elif 'footprint' in k:rec['maps']['footprint_normal']=fp
 rec['source_maps']=rec['maps'].copy();maps={k:v for k,v in rec['maps'].items() if k in roles};rec['maps']=maps if 'Diffuse' in maps else {}
 if rec['mode']=='masked' and 'alpha' not in rec['maps']:
  if 'foam' in name.lower():rec.update(mode='translucent',opacity=.6)
  else:rec.update(mode='opaque');rec.pop('opacity',None)
 rec['mapping_quality']='source_texture_inputs_not_baked' if rec['maps'] else 'source_bsdf_swatch_not_baked';rec['source_graph']='material_source_graphs.json';recipes[name]=rec;graphs[name]=dict(nodes=nodes,links=links)
tex={v:alltex[v] for r in recipes.values() for v in r['maps'].values()}
dump(O/'material_source_graphs.json',graphs);dump(O/'instances.json',placements)
dump(O/'source_coverage.json',dict(source_visible_mesh_count=len(visible),source_collection_instance_count=len(empties),source_to_asset=sources,excluded_hidden_prototypes_and_volumes=excluded,excluded_lights=[o.name for o in s.objects if o.type=='LIGHT'],excluded_cameras=[o.name for o in s.objects if o.type=='CAMERA']))
assert set(sources)=={o.name for o in visible+empties},(len(sources),len(visible+empties))
M=dict(schema_version=1,course_id=1,map='Sanya',purpose='full_route_visual_candidate',route_length_m=12000,coverage_m=[0,12000],source_route_sha256=sha(RPATH),route_file='sanya.csv',source_scene_sha256=source_sha,source_scene='Sanya_V7_Cycles_Coastal_Study.blend',source_origin_game_m=arr(offset),coordinate_system='Original game world meters, offset from route at station 2500 added; FBX local meters with -Y forward Z up; UE bounds parity required',assets=assets,instances_file='instances.json',instances_sha256=sha(O/'instances.json'),axis_calibration={k:cal[k] for k in ('file','sha256','bounds_m')},material_recipes=recipes,texture_sha256=tex,source_texture_sha256={k:v for k,v in alltex.items() if k not in tex},source_coverage_file='source_coverage.json',road_coverage_file='road_coverage.json',replacement_policy='Complete visual replacement; do not overlay old partial assets. Road gameplay collision unchanged; ocean and underlay replacements paired. Exclude lighting, cameras and volume cubes from mesh import.',visual_quality='Existing fictional technical coastal map, not named surveyed Sanya. V7 decorative details improved on local sample, no UE runtime/artist final acceptance. UE recipes are approximation not Cycles bake.',counts=dict(visible_mesh_objects=len(visible),collection_instances=len(empties),static_assets=sum(z['kind']=='static' for z in assets),prototype_assets=sum(z['kind']=='prototype' for z in assets),instances=len(placements),materials=len(recipes),ue_recipe_textures=len(tex),source_graph_textures=len(alltex),asset_triangles=sum(z['triangle_count'] for z in assets),removed_degenerate_triangles=deleted))
dump(O/'manifest.json',M);print('FULL EXPORT FINISHED',M['counts'],flush=True)
