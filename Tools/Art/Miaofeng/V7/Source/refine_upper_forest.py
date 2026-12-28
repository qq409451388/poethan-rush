"""Miaofeng upper-forest art pass, V7. Real source trees with near/mid geometry and
far impostors, height/road checks, selected 0.7km art sector. No terrain vertices,
road mesh, historical sample or gameplay changed. Non-surveyed forest design."""
import bpy,sys,csv,math,json,random,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
from scipy.spatial import cKDTree
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]);O.mkdir(parents=True,exist_ok=True);RTE=Path(A[1]);LIB=Path(A[2]);s=bpy.context.scene;R=random.Random(762961)
r=np.array([[float(q[k]) for k in ('x_m','y_m','z_m','heading_rad')] for q in csv.DictReader(RTE.open())]);assert len(r)==9601;r[:,:3]-=r[800,:3].copy();kd=cKDTree(r[:,:2]);terr=bpy.data.objects['MF_V6_MountainTerrain']
def arr(me):
 a=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get('co',a.ravel());return a
terrain_v=arr(terr.data);terrain_sha=hashlib.sha256(terrain_v.tobytes()).hexdigest()
def bbox(o):
 v=[o.matrix_world@Vector(x) for x in o.bound_box];return [min(q.x for q in v),min(q.y for q in v),max(q.x for q in v),max(q.y for q in v)]
def make_bvh(o):
 vs=[o.matrix_world@v.co for v in o.data.vertices];f=[tuple(p.vertices) for p in o.data.polygons];return bbox(o),BVHTree.FromPolygons(vs,f,all_triangles=False)
terr_objs=[terr]+[o for o in bpy.data.collections['MF_LockedStatic'].objects if o.name.startswith('MF_Terrain_')];bvhs=[make_bvh(o) for o in terr_objs]
def ground(x,y):
 hit=[]
 for b,bv in bvhs:
  if b[0]-.02<=x<=b[2]+.02 and b[1]-.02<=y<=b[3]+.02:
   p,n,*_=bv.ray_cast(Vector((x,y,1500)),Vector((0,0,-1)),3000)
   if p is not None:hit.append((p.z,n.z))
 return max(hit,key=lambda q:q[0]) if hit else None
def P(st,lat=0,z=0):
 x,y,zz,a=r[st];return Vector((x-math.sin(a)*lat,y+math.cos(a)*lat,zz+z))
# Existing real-source foliage + actual independent mature broadleaf proxy.
with bpy.data.libraries.load(str(LIB.resolve()),link=False) as (a,b):
 b.collections=[k for k in a.collections if k in ('RUSH_V7_jacaranda_tree_LOD1','RUSH_V7_jacaranda_tree_LOD2')]
assert len(b.collections)==2
jac=list(b.collections);near=[c for c in bpy.data.collections if c.name.startswith(('MF_V5_Broadleaf','MF_V5_Pine')) and c.name.endswith('LOD1')];mid=[c for c in bpy.data.collections if c.name.startswith(('MF_V5_Broadleaf','MF_V5_Pine')) and c.name.endswith('LOD2')];far=[c for c in bpy.data.collections if c.name.startswith(('MF_V5_Broadleaf','MF_V5_Pine')) and c.name.endswith('LOD3')]
lower=[c for c in bpy.data.collections if c.name.startswith(('RUSH_V7_grass_bermuda','RUSH_V7_shrub','RUSH_V7_periwinkle'))]
for c in jac+near+mid+far+lower:
 c.hide_render=False;c.hide_viewport=False
 for o in c.objects:o.hide_render=False;o.hide_viewport=False
 # prototype collections belong only to library instances, not direct scene.
 for parent in [s.collection,*list(bpy.data.collections)]:
  if c in parent.children[:]:parent.children.unlink(c)
def cb(c):
 vs=[o.matrix_world@Vector(x) for o in c.objects if o.type=='MESH' for x in o.bound_box];return Vector(tuple(min(v[i] for v in vs) for i in range(3))),Vector(tuple(max(v[i] for v in vs) for i in range(3)))
bounds={c.name:cb(c) for c in jac+near+mid+far+lower}
existing=[]
for o in s.objects:
 if o.type=='EMPTY' and o.instance_type=='COLLECTION' and o.name.startswith('MF_V6_'):
  d,k=kd.query((o.location.x,o.location.y))
  if 2550<=k<=3460:existing.append((o.location.x,o.location.y))
ek=cKDTree(np.array(existing)) if existing else None
def boxclear(b):
 q=np.maximum(np.maximum(b[:2]-r[:,:2],r[:,:2]-b[2:]),0);return float(np.linalg.norm(q,axis=1).min())
def box(loc,lo,hi,rot,sc):
 cs,ss=math.cos(rot),math.sin(rot);v=np.array([(x,y) for x in (lo.x,hi.x) for y in (lo.y,hi.y)])*sc;v=v@np.array([[cs,ss],[-ss,cs]])+np.array([loc.x,loc.y]);return np.r_[v.min(0),v.max(0)]
PLOTS=[];roots=[];rej={}
def reject(q):rej[q]=rej.get(q,0)+1
def place(x,y,c,sc,role,minsep=3.2):
 d,k=kd.query((x,y));g=ground(x,y)
 if g is None or not 2600<=k<=3370:reject('outside_ground');return
 if g[1]<.60 and role!='FarCanopy':reject('steep_cut');return
 loc=Vector((x,y,g[0]+.035))
 if ek is not None and ek.query((x,y))[0]<minsep:reject('existing_root');return
 if roots and min((x-a)**2+(y-b)**2 for a,b in roots)<minsep**2:reject('new_root');return
 lo,hi=bounds[c.name];rot=R.uniform(0,math.tau);b0=box(loc,lo,hi,rot,sc);cl=boxclear(b0)
 if cl<7.18:reject('road_clearance');return
 o=bpy.data.objects.new('MF_V7_'+role,None);s.collection.objects.link(o);o.instance_type='COLLECTION';o.instance_collection=c;o.location=loc;o.rotation_euler=(0,0,rot);o.scale=(sc,)*3;o['preview_only']=True;o['source_license']='CC0'
 roots.append((x,y));PLOTS.append(dict(object=o.name,prototype=c.name,station=int(k),location_m=list(loc),yaw_rad=rot,scale=sc,role=role,world_aabb=b0.tolist(),road_clearance_m=cl,ground_z_m=g[0],ground_normal_z=g[1]))
# Variable-height stands from actual local section, not a uniform grid: clear rock exposures,
# darker forest patches and layered canopy with real geometry near the road.
xy=r[2600:3371,:2];xmin,ymin=xy.min(0)-255;xmax,ymax=xy.max(0)+255
for cx in np.arange(xmin,xmax,7.4):
 for cy in np.arange(ymin,ymax,7.4):
  x=cx+R.uniform(-2.7,2.7);y=cy+R.uniform(-2.7,2.7);d,k=kd.query((x,y))
  if not 2600<=k<=3370 or d<12 or d>245:continue
  clump=.73+.19*math.sin(x*.035+y*.018)+.11*math.cos(y*.047-x*.022)
  # narrower stands on one side to leave glimpses of actual slope.
  sign=np.dot(np.array([x,y])-r[k,:2],[-math.sin(r[k,3]),math.cos(r[k,3])])
  if sign<0:clump-=.11
  chance=min(.98,max(.32,clump+(0.11 if d>52 else 0)))
  if R.random()>chance:continue
  if d<45:
   c=R.choice(jac if R.random()<.40 else near);role='NearCanopy'
  elif d<85:
   c=R.choice(jac if R.random()<.23 else mid);role='MidCanopy'
  elif d<145:
   c=R.choice(mid if R.random()<.50 else far);role='FarCanopy'
  else:
   c=R.choice(far);role='FarCanopy'
  height=bounds[c.name][1].z-bounds[c.name][0].z
  want=R.uniform(7.5,13.) if 'jacaranda' in c.name.lower() else R.uniform(5.5,11.5)
  sc=want/max(.5,height);place(x,y,c,sc,role,3.6 if d<55 else 4.0)
# Actual undergrowth along the road, concentrated in natural clearings, not on asphalt.
tree_roots=np.array(roots)
for st in range(2670,3320,4):
 for si in (-1,1):
  if R.random()<.26:continue
  for j in range(2):
   p=P(st+R.randint(-1,1),si*R.uniform(8.7,14.8));c=R.choice(lower);height=bounds[c.name][1].z-bounds[c.name][0].z
   place(p.x,p.y,c,R.uniform(.32,.72)/max(.07,height),'Understory',.58)
assert PLOTS and len(tree_roots)>100
# Forest floor actual vertex color attribute: local sources define canopy masks, not a baked picture.
# Geometry positions unchanged; color blend before source wet/snow nodes.
trees=cKDTree(tree_roots);d,_=trees.query(terrain_v[:,:2],workers=4);shade=np.clip((10.0-d)/7.5,0,1);shade=shade*shade*(3-2*shade)
kdist,stidx=kd.query(terrain_v[:,:2],workers=4);shade*=((stidx>=2550)&(stidx<=3440))
attr=terr.data.color_attributes.new(name='MF_V7_ForestShade',type='FLOAT_COLOR',domain='POINT');col=np.column_stack([shade,shade,shade,np.ones(len(shade))]).astype(np.float32);attr.data.foreach_set('color',col.ravel())
m=bpy.data.materials['MF_TerrainBlend'];n=m.node_tree.nodes;l=m.node_tree.links;a=n.new('ShaderNodeVertexColor');a.layer_name='MF_V7_ForestShade';a.name='MF_V7_ForestShade'
t=n.new('ShaderNodeMixRGB');t.name='MF_V7_ForestFloorTint';t.blend_type='MULTIPLY';t.inputs[2].default_value=(.61,.74,.60,1);l.new(a.outputs['Color'],t.inputs[0]);l.new(n['Mix (Legacy).018'].outputs[0],t.inputs[1]);l.new(t.outputs[0],n['Mix (Legacy).007'].inputs[1]);l.new(t.outputs[0],n['Mix (Legacy).006'].inputs[1])
# Same real road and terrain vertices unchanged; all new objects actual root ray proof.
assert hashlib.sha256(arr(terr.data).tobytes()).hexdigest()==terrain_sha
roads=[o for o in s.objects if o.type=='MESH' and 'Road_11p6m' in o.name];road_hash={o.name:hashlib.sha256(arr(o.data).tobytes()).hexdigest() for o in roads}
# Actual new ground ray recheck for every placed source-model root.
root_errors=[]
for e in PLOTS:
 g=ground(*e['location_m'][:2]);root_errors.append(abs(e['location_m'][2]-g[0]-.035))
assert max(root_errors)<.001
rec=dict(scope='real upper-forest localized V7 art candidate, route 2600–3370m; unchanged 9.6km road and terrain positions; non-surveyed',terrain_vertex_sha256=terrain_sha,road_mesh_hashes=road_hash,forest_canopy_tree_count=len(tree_roots),new_instances=len(PLOTS),source_models=sorted(set(e['prototype'] for e in PLOTS)),actual_root_ground_rays=len(root_errors),maximum_root_error_m=max(root_errors),minimum_conservative_road_clearance_m=min(e['road_clearance_m'] for e in PLOTS),forest_mask_vertices=int(np.sum(shade>0)),rejected=rej,art_acceptance='pending visual review, not UE')
(O/'forest_refinement_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');(O/'forest_placements.json').write_text(json.dumps(PLOTS,indent=2)+'\n');print(rec,flush=True)
def camera(name,st,lat,look,looklat=0,z=2.3,lens=32):
 d=bpy.data.cameras.new(name);d.lens=lens;d.clip_end=8500;o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=P(st,lat,z);o.rotation_euler=(P(look,looklat,2.6)-o.location).to_track_quat('-Z','Y').to_euler();return o
camera('MF_V7_ForestDrive',2995,-1.1,3060,0,2.3,30);camera('MF_V7_ForestShoulder',2918,-4.5,2950,-23,1.9,35)
s.camera=bpy.data.objects['MF_V6_UpperForest'];s.cycles.use_denoising=False;s.cycles.samples=28;s.render.resolution_x=1280;s.render.resolution_y=720;s.render.threads_mode='FIXED';s.render.threads=5
for i in bpy.data.images:
 if i.source=='FILE' and i.users and not i.packed_file:raise RuntimeError(('unpacked',i.name,i.filepath))
bpy.ops.wm.save_as_mainfile(filepath=str(O/'Miaofeng_V7_UpperForest_Refined.blend'),compress=True)
for name in ('MF_V6_UpperForest','MF_V7_ForestDrive','MF_V7_ForestShoulder'):
 s.camera=bpy.data.objects[name];s.render.filepath=str(O/(name+'.png'));bpy.ops.render.render(write_still=True)
