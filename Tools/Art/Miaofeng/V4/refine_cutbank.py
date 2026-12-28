"""A bounded 280 m scan-assisted Miaofeng cutbank study, on exact locked geometry.
All third-party scans CC0 Poly Haven, hash-locked. Original authored route/tree layout retained.
No route changes, no collision or Unreal runtime claims.
"""
import bpy,sys,math,random,json,csv,hashlib
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
a=sys.argv[sys.argv.index('--')+1:];OUT=Path(a[0]).resolve();OUT.mkdir(parents=True,exist_ok=True)
BASE=Path(__file__).resolve().parent;SCANS=BASE/'scans';LOCK=json.loads((SCANS/'model_lock.json').read_text())
for e in LOCK:
 p=SCANS/e['file'];assert p.is_file() and p.stat().st_size==e['bytes'] and hashlib.md5(p.read_bytes()).hexdigest()==e['md5'],p
s=bpy.context.scene
R=random.Random(81229)
route=[{k:float(v) for k,v in r.items()} for r in csv.DictReader((BASE.parent/'route/miaofeng.csv').open())]
origin=Vector(tuple(route[800][k] for k in ('x_m','y_m','z_m')))
def station(i,side):
 q=route[i];h=q['heading_rad'];p=Vector(tuple(q[k] for k in ('x_m','y_m','z_m')))-origin;p+=Vector((-math.sin(h)*side,math.cos(h)*side,0));return p,h
kd=KDTree(1101)
for i in range(800,1901):
 q,_=station(i,0);kd.insert(Vector((q.x,q.y,0)),i)
kd.balance()
# Use the actual imported terrain mesh, not a separately regenerated height formula.
tiles=[]
for o in bpy.data.collections['MF_LockedStatic'].objects:
 if not o.name.startswith('MF_Terrain_'):continue
 xx=[v.co.x for v in o.data.vertices];yy=[v.co.y for v in o.data.vertices]
 tiles.append([o,min(xx),max(xx),min(yy),max(yy),None])
assert tiles
def hit(x,y):
 hits=[]
 for t in tiles:
  o,x0,x1,y0,y1,bvh=t
  if not x0-.002<=x<=x1+.002 or not y0-.002<=y<=y1+.002:continue
  if bvh is None:
   bvh=BVHTree.FromPolygons([v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons],all_triangles=False);t[5]=bvh
  c,n,_,dist=bvh.ray_cast(Vector((x,y,1200)),Vector((0,0,-1)),3000)
  if c is not None:hits.append((c,n))
 return max(hits,key=lambda z:z[0].z) if hits else None
def collection(name):
 c=bpy.data.collections.new(name);s.collection.children.link(c);return c
CP=collection('MF_V4_CC0_ScanPrototypes');CI=collection('MF_V4_CC0_ScanInstances')
def map_image(asset,substring):
 e=next(q for q in LOCK if q['asset']==asset and substring in Path(q['file']).name)
 im=bpy.data.images.load(str(SCANS/e['file']),check_existing=True);im.colorspace_settings.name='sRGB' if '_diff_' in substring else 'Non-Color';im.use_fake_user=True;return im
def material(asset):
 m=bpy.data.materials.new('MF_V4_'+asset);m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;n.clear()
 p=n.new('ShaderNodeBsdfPrincipled');o=n.new('ShaderNodeOutputMaterial')
 for tag in ['_diff_','_nor_gl_','_rough_']:
  t=n.new('ShaderNodeTexImage');t.image=map_image(asset,tag)
  if tag=='_diff_':l.new(t.outputs['Color'],p.inputs['Base Color'])
  elif tag=='_rough_':l.new(t.outputs['Color'],p.inputs['Roughness'])
  else:
   m0=n.new('ShaderNodeNormalMap');m0.inputs['Strength'].default_value=.8;l.new(t.outputs['Color'],m0.inputs['Color']);l.new(m0.outputs[0],p.inputs['Normal'])
 if asset in ('fern_02','grass_medium_01'):
  p.inputs['Subsurface Weight'].default_value=.04
  t=n.new('ShaderNodeTexImage');t.image=map_image(asset,'_alpha_');tr=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader');l.new(t.outputs['Color'],mix.inputs[0]);l.new(tr.outputs[0],mix.inputs[1]);l.new(p.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],o.inputs[0])
 else:l.new(p.outputs[0],o.inputs[0])
 m['license']='CC0 Poly Haven '+asset;return m
protos={};types={}
for asset in ('rock_face_01','rock_moss_set_01','fern_02','grass_medium_01'):
 f=next(SCANS.glob(asset+'/*.fbx'));before=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=str(f),use_image_search=False)
 obs=sorted([o for o in bpy.data.objects if o not in before and o.type=='MESH'],key=lambda o:o.name);mat=material(asset)
 types[asset]=[]
 for o in obs:
  # Individual scan set variations have offsets in the source sheet.
  o.data.transform(o.matrix_world);o.matrix_world=Matrix.Identity(4)
  # Cliff mesh keeps its original front/ground pivot. Everything else is centered and seated.
  lo=Vector(tuple(min(v.co[i] for v in o.data.vertices) for i in range(3)));hi=Vector(tuple(max(v.co[i] for v in o.data.vertices) for i in range(3)))
  if asset!='rock_face_01':
   o.data.transform(Matrix.Translation((-0.5*(lo.x+hi.x),-0.5*(lo.y+hi.y),-lo.z)))
  for c in list(o.users_collection):c.objects.unlink(o)
  CP.objects.link(o)
  o.data.materials.clear();o.data.materials.append(mat)
  ex=o.data.color_attributes.get('Exposure') or o.data.color_attributes.new('Exposure',type='FLOAT_COLOR',domain='CORNER')
  o.data.update()
  for p in o.data.polygons:
   for j in p.loop_indices:ex.data[j].color=(max(0,p.normal.z),.65,.45,1)
  # Scan geometry has actual atlas UVs; preserve rather than projecting.
  assert o.data.uv_layers and all(p.area>1e-12 for p in o.data.polygons),(o.name,'bad scan geometry')
  o.hide_render=True;o.hide_set(True);types[asset].append(o.name);protos[o.name]=o
print('CC0 prototypes', {k:len(v) for k,v in types.items()},flush=True)
placements=[];rejects=0
def place(prototype,st,side,scale,yaw,tilt=False,sink=.08):
 global rejects
 p,h=station(st,side);ground=hit(p.x,p.y)
 if ground is None:return False
 c,n=ground
 if tilt and n.z<.55:return False
 proto=protos[prototype]
 rot=Quaternion(Vector((0,0,1)),yaw)
 if tilt:rot=n.normalized().rotation_difference(Vector((0,0,1))).inverted()@rot
 # conservative horizontal AABB to exact course points. Use asset bounds, not only root distance.
 p=Vector((c.x,c.y,c.z-sink))
 matrix=Matrix.Translation(p)@rot.to_matrix().to_4x4()@Matrix.Diagonal((*scale,1.))
 corners=[matrix@Vector(k) for k in proto.bound_box]
 x0=min(q.x for q in corners);x1=max(q.x for q in corners);y0=min(q.y for q in corners);y1=max(q.y for q in corners)
 ctr=(Vector(((x0+x1)/2,(y0+y1)/2,0)));close=kd.find_range(ctr,50.)
 # At least 9.1 m from centerline; an 11.6 m road and its safety edge remain clear.
 clear=min([math.hypot(max(x0-route[i]['x_m']+origin.x,0,route[i]['x_m']-origin.x-x1),max(y0-route[i]['y_m']+origin.y,0,route[i]['y_m']-origin.y-y1)) for _,i,_ in close] or [50.])
 if clear<9.1:rejects+=1;return False
 # Ground contact: does not sit arbitrarily above the actual terrain; bottom
 # is fitted to its center BVH hit and slightly embedded. Rock faces use front-ground pivot.
 ob=bpy.data.objects.new(prototype+'_V4Placed',proto.data);CI.objects.link(ob);ob.matrix_world=matrix
 placements.append(dict(prototype=prototype,station_m=st,side_m=side,location_m=list(p),rotation_quat_wxyz=list(rot),scale=list(scale),road_clearance_m=clear,source_ground_z_m=c.z,sink_m=sink))
 return True
# Scan cliff sections near the actual cutbank. Irregular spacing and scale, keep village untouched.
for st,side,length in [(1038,18.5,1.14),(1062,21.0,1.22),(1087,16.7,.87),(1115,17.3,1.20),(1132,20.8,1.34),(1151,16.0,1.08),(1173,20.5,1.15),(1198,18.8,1.25),(1222,21.0,.96),(1250,18.0,.80)]:
 _,h=station(st,side)
 place(types['rock_face_01'][0],st,side,(length,length*.78,length*1.10),h+R.uniform(-.27,.27),False,.43)
# Moss rocks in the near shoulder and forest floor. Smaller clusters vary across camera view.
for st in range(1000,1281,8):
 for sign in (-1,1):
  if R.random()<.18:continue
  d=R.uniform(11.4,19.5)*sign;scl=R.uniform(.21,.63);place(R.choice(types['rock_moss_set_01']),st,d,(scl,scl*R.uniform(.80,1.12),scl),R.random()*math.tau,False,.09)
# Ground foliage: mix tall grasses, fern and smaller bunches; grass on viable soil slopes only.
for st in range(1000,1281,2):
 for sign in (-1,1):
  for j in range(3):
   if R.random()<.37:continue
   d=sign*R.uniform(10.2,23.0);which='fern_02' if R.random()<.27 else 'grass_medium_01'
   subset=types[which]
   if which=='grass_medium_01':subset=[q for q in subset if 'tiny_' not in q]
   proto=R.choice(subset);scl=R.uniform(.75,1.45) if which=='fern_02' else R.uniform(.85,2.1)
   place(proto,st,d,(scl,scl*R.uniform(.8,1.2),scl),R.random()*math.tau,True,.035)
assert placements
receipt=dict(scope_m=[1000,1280],source='exact committed 41 FBX/10450 locked original scene',new_cc0_assets={k:len(v) for k,v in types.items()},placements=len(placements),reject_road_clearance=rejects,
             min_conservative_road_center_clearance_m=min(p['road_clearance_m'] for p in placements),prototype_triangles={k:sum(len(f.vertices)-2 for f in o.data.polygons) for k,o in protos.items()},status='scan-assisted art candidate; UE and visual quality pending')
(OUT/'scan_placements.json').write_text(json.dumps(placements,indent=2));(OUT/'scan_geometry_receipt.json').write_text(json.dumps(receipt,indent=2))
s.camera=bpy.data.objects['MF_Drive_CutBank'];s.render.threads_mode='FIXED';s.render.threads=4;s.cycles.samples=40;s.cycles.use_denoising=False;bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Miaofeng_V4_Cutbank.blend'),compress=True)
print('V4 scan-pass geometry',receipt,flush=True)
s.render.filepath=str(OUT/'v4_cutbank_day.png');bpy.ops.render.render(write_still=True)
