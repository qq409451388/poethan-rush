"""V7c landscaped route quality pass on exactly built V7b scene.
Real source-derived mature tree and shrub meshes, planted clusters, gentle topography.
All positions game-local; no geography survey or UE runtime claim.
"""
import bpy,sys,json,csv,math,random
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]);O.mkdir(parents=True,exist_ok=True);route=Path(A[1]);plant=A[2];baseline=Path(A[3])
r=np.array([[float(q[k]) for k in ('x_m','y_m','z_m','heading_rad')] for q in csv.DictReader(route.open())]);kd=cKDTree(r[:,:2]);s=bpy.context.scene;R=random.Random(240511)
rec=json.load(open(baseline/'landscape_geometry_receipt.json'))
boxes=[tuple(e['world_bounds']) for e in rec['scenic_lots']]
hero=route.parent.parent/'V6/route_placement_receipt.json'
if hero.is_file():boxes += [tuple(e['world_aabb_m']) for e in json.load(open(hero))['hero_receipts']]
# Optional material file uses actual original source; no new textures generated.
with bpy.data.libraries.load(plant,link=False) as (src,dst):
 names=[a for a in src.collections if a in ('RUSH_V7_jacaranda_tree_LOD1','RUSH_V7_jacaranda_tree_LOD2','RUSH_V7_island_tree_01_LOD1','RUSH_V7_island_tree_02_LOD1','RUSH_V7_island_tree_01_LOD2','RUSH_V7_island_tree_02_LOD2','RUSH_V7_shrub_03_0_LOD0','RUSH_V7_shrub_03_1_LOD0','RUSH_V7_grass_bermuda_01_0_LOD0','RUSH_V7_grass_bermuda_01_1_LOD0','RUSH_V7_periwinkle_plant_0_LOD0','RUSH_V7_periwinkle_plant_1_LOD0')]
 dst.collections=names
cols={c.name:c for c in dst.collections}
for c in cols.values():
 c.hide_render=False;c.hide_viewport=False
 for o in c.objects:o.hide_render=False;o.hide_viewport=False
def select(prefix):return [c for k,c in cols.items() if prefix in k]
jac=select('jacaranda');islandnear=[c for c in select('island_tree') if c.name.endswith('LOD1')];islandfar=[c for c in select('island_tree') if c.name.endswith('LOD2')]
shr=select('shrub_03');grass=select('grass_bermuda');flowers=select('periwinkle')
assert jac and islandnear and shr and grass
# Actual ground mesh and ray tests. Add subtle 1–7m relief only far from road and outside all developed lots/lake.
terr=bpy.data.objects['V7_GradeAwareTerrain'];me=terr.data;v=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get('co',v.ravel());xy=v[:,:2];dist,ix=kd.query(xy,workers=4)
def sm(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def lake_metric(x):
 xx=x[:,0];yy=x[:,1]
 def el(cx,cy,rx,ry):
  a=np.arctan2((yy-cy)/ry,(xx-cx)/rx);rr=np.hypot((xx-cx)/rx,(yy-cy)/ry)
  return rr/(1+.07*np.sin(3*a+.5)+.035*np.sin(7*a))
 return np.minimum(el(-390,1434,250,152),el(-249,1320,163,127))
lake=lake_metric(xy);st=ix.astype(float)
mask=sm(80,165,dist)*sm(1.08,1.28,lake)*sm(590,950,st)*(1-sm(7390,7790,st))
for box in boxes:
 lo=np.array(box[:2]);hi=np.array(box[2:]);delta=np.maximum(np.maximum(lo-xy,xy-hi),0);d=np.linalg.norm(delta,axis=1);mask*=sm(4,26,d)
# Wide relief away from route, avoids flat desert horizon without claiming actual Beijing landforms.
relief=(2.2+1.7*np.sin(xy[:,0]*.014)*np.cos(xy[:,1]*.018)+.9*np.cos(xy[:,1]*.007)+.7*np.sin((xy[:,0]+xy[:,1])*.009))
v[:,2]+=mask*np.maximum(0,relief);me.vertices.foreach_set('co',v.ravel());me.update()
faces=[tuple(p.vertices) for p in me.polygons];bvh=BVHTree.FromPolygons([Vector(x) for x in v],faces,all_triangles=False)
def ground(x,y):
 hit,*_=bvh.ray_cast(Vector((x,y,100)),Vector((0,0,-1)),300)
 return hit.z if hit else -.26
def Rpos(i,side=0):
 x,y,z,h=r[int(i)];return Vector((x-math.sin(h)*side,y+math.cos(h)*side,z))
min_gap=999.;hits=0
for i in range(len(r)):
 for dd in (-9,-4.5,0,4.5,9):
  q=Rpos(i,dd);g=ground(q.x,q.y);min_gap=min(min_gap,q.z-g);hits+=1
assert min_gap>.10,min_gap
# Ensure tree bounds conservatively clear road and actual building plots (no canopy drive-in).
bounds={}
for c in cols.values():
 points=[o.matrix_world@Vector(x) for o in c.objects for x in o.bound_box];bounds[c.name]=[Vector(tuple(min(p[i] for p in points) for i in range(3))),Vector(tuple(max(p[i] for p in points) for i in range(3)))]
def bbox(pt,c,scale,ang):
 lo,hi=bounds[c.name];V=np.array([(x,y) for x in (lo.x,hi.x) for y in (lo.y,hi.y)])*scale;co,si=math.cos(ang),math.sin(ang);V=V@np.array([[co,si],[-si,co]])+np.array([pt.x,pt.y])
 return np.r_[V.min(axis=0),V.max(axis=0)]
def clear(b):
 q=np.maximum(np.maximum(b[:2]-r[:,:2],r[:,:2]-b[2:]),0);delta=np.linalg.norm(q,axis=1).min()
 if delta<10.8:return None
 if any(b[0]<x1+.6 and x0-.6<b[2] and b[1]<y1+.6 and y0-.6<b[3] for x0,y0,x1,y1 in boxes):return None
 return float(delta)
placements=[];mature=[];rep=0;reject=0
def place(pt,c,sc,ang,role,replace=None,min_distance=0):
 global reject,rep
 b=bbox(pt,c,sc,ang);cl=clear(b)
 if cl is None or (min_distance and any((pt-q).length<min_distance for q in mature)):reject+=1;return False
 # source tree root attaches to actual terrain; never place in lake.
 if lake_metric(np.array([[pt.x,pt.y]]))[0]<1.02:reject+=1;return False
 pt.z=ground(pt.x,pt.y)+.05
 if replace:o=replace;rep+=1
 else:o=bpy.data.objects.new('V7c_'+role,None);s.collection.objects.link(o)
 o.instance_type='COLLECTION';o.instance_collection=c;o.location=pt;o.rotation_euler=(0,0,ang);o.scale=(sc,sc,sc);o['V7c_real_plant']=True
 placements.append(dict(prototype=c.name,location=list(pt),scale=sc,rotation_rad=ang,role=role,conservative_xy_road_clearance_m=cl))
 if role in ('mature','lake_grove','canopy'):mature.append(pt.copy())
 return True
old=[o for o in s.objects if o.type=='EMPTY' and o.name.startswith('V7_') and o.instance_collection]
# Mature broad canopies selected along the actual route and park groves, not a generic repetition grid.
for o in old:
 pt=o.location.copy();dist0,station=kd.query([pt.x,pt.y]);o.location.z=ground(pt.x,pt.y)+.045
 if (700<=station<=2200 or 2260<=station<=4550 or 6680<=station<=7780) and R.random()<(.68 if o.name.startswith('V7_StreetTree') else .42):
  c=R.choice(jac if R.random()<.60 else islandnear);sc=R.uniform(.36,.55) if 'jacaranda' in c.name else (R.uniform(1.1,1.6) if '01' in c.name else R.uniform(1.45,2.10))
  # Dense crown width scaled down near race road, with true AABB check before swap.
  if dist0<22 and 'jacaranda' in c.name:sc=min(sc,.42)
  place(pt,c,sc,R.uniform(0,math.tau),'mature',o,3.4)
# Additional planted canopies around curving college avenue and western park, visually fill midground.
for a,b,side in [(850,2150,-1),(850,2150,1),(2450,3490,-1),(2450,3490,1),(3700,4470,1),(5200,5790,1),(5200,5790,-1),(6800,7770,-1),(6800,7770,1)]:
 for st in range(a,b,14):
  for k in range(2):
   pt=Rpos(st+R.randint(-5,5),side*R.uniform(30,76));c=R.choice(jac+islandfar)
   sc=R.uniform(.42,.58) if 'jacaranda' in c.name else R.uniform(1.35,2.1)
   place(pt,c,sc,R.uniform(0,math.tau),'canopy',min_distance=5.9)
# Lake-edge irregular groves, keep shoreline and pavilions visually open, no trees in water.
for j in range(650):
 x=-725+R.uniform(0,650);y=1100+R.uniform(0,610);pt=Vector((x,y,0));lm=lake_metric(np.array([[x,y]]))[0]
 if not 1.06<lm<1.60:continue
 c=R.choice(jac+islandfar);sc=R.uniform(.42,.68) if 'jacaranda' in c.name else R.uniform(1.15,1.80)
 place(pt,c,sc,R.uniform(0,math.tau),'lake_grove',min_distance=6.6)
# Source shrub/grass flowers at human-height roadside and courtyard. Cluster geometry with varied scale.
# Keep the roadway and original sidewalk visible.
for a,b,side in [(800,2200,-1),(800,2200,1),(2250,3480,-1),(2250,3480,1),(4450,5200,-1),(4450,5200,1),(5830,6210,-1),(5830,6210,1),(6690,7780,-1),(6690,7780,1)]:
 for st in range(a,b,10):
  if R.random()<.30:continue
  for j in range(3):
   pt=Rpos(st+R.randint(-3,3),side*R.uniform(19.8,26.6));c=R.choice(shr if j==0 else grass if j==1 else flowers)
   sc=R.uniform(1.6,2.7) if c in shr else R.uniform(1.2,2.4)
   place(pt,c,sc,R.uniform(0,math.tau),'understory')
# Keep existing V6 hero corridor and exact roads intact. Real road rays and all new plant AABB checks saved.
rec.update(status='V7c source-model landscaped route study; no engine/visual release acceptance',terrain_rays=hits,minimum_terrain_road_gap_m=min_gap,mature_replacements=rep,new_or_replaced_real_plants=len(placements),rejected_placements=reject,minimum_new_plant_aabb_clearance_m=min(x['conservative_xy_road_clearance_m'] for x in placements),real_plant_prototypes=sorted(set(x['prototype'] for x in placements)))
(O/'landscape_geometry_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');(O/'plant_placements.json').write_text(json.dumps(placements,indent=2)+'\n')
s.render.resolution_x=1280;s.render.resolution_y=720;s.cycles.samples=28;s.cycles.use_denoising=False;s.render.threads_mode='FIXED';s.render.threads=6
s.camera=bpy.data.objects['V7_CampusDrive'];bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(O/'ZGC_V7c_Landscaped_Route_Study.blend'),compress=True)
for n in ['V7_CampusDrive','V7_CollegeBends','V7_GardenDrive','V7_LakeViaductDrive','V7_InterchangeDrive','V7_TrenchDrive','V7_CommunityDrive','V7_LakeAerial']:
 s.camera=bpy.data.objects[n];s.render.filepath=str(O/(n+'.png'));bpy.ops.render.render(write_still=True)
print('V7c completed',rec,flush=True)
