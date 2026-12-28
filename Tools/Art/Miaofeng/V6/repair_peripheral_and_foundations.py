"""Repair V6b old sample's peripheral slopes, floating vegetation, and rural building footings.
Keep original 800–1900m road and its near foreground. Re-run real ground checks."""
import bpy,sys,csv,json,math
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]);O.mkdir(parents=True,exist_ok=True);R=Path(A[1]);src=Path(A[2]);sys.path.insert(0,str(Path(__file__).resolve().parent));from mesh_utils import Batch
rec=json.loads((src/'mountain_geometry_receipt.json').read_text());placements=json.loads((src/'mountain_plant_placements.json').read_text())
r=np.array([[float(q[k]) for k in ('x_m','y_m','z_m','heading_rad')] for q in csv.DictReader(R.open())]);r[:,:3]-=r[800,:3].copy();kd=cKDTree(r[:,:2]);s=bpy.context.scene
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def tree(o):
 v=[o.matrix_world@q.co for q in o.data.vertices];f=[tuple(p.vertices) for p in o.data.polygons];return BVHTree.FromPolygons(v,f,all_triangles=False),[min(x[0] for x in v),min(x[1] for x in v),max(x[0] for x in v),max(x[1] for x in v)]
new=bpy.data.objects['MF_V6_MountainTerrain'];v=np.empty((len(new.data.vertices),3),np.float32);new.data.vertices.foreach_get('co',v.ravel());xs=np.unique(v[:,0]);ys=np.unique(v[:,1]);nx=len(xs);ny=len(ys);Z=v[:,2].reshape(ny,nx);dx=float(xs[1]-xs[0]);old=[o for o in bpy.data.collections['MF_LockedStatic'].objects if o.name.startswith('MF_Terrain_')]
cnt=0;maximum=0
for o in old:
 m=o.data;v0=np.empty((len(m.vertices),3),np.float32);m.vertices.foreach_get('co',v0.ravel());dist,idx=kd.query(v0[:,:2]);ax=np.clip((v0[:,0]-xs[0])/dx,0,nx-1.001);ay=np.clip((v0[:,1]-ys[0])/dx,0,ny-1.001);i=ax.astype(int);j=ay.astype(int);u=ax-i;w=ay-j;zz=(1-u)*(1-w)*Z[j,i]+u*(1-w)*Z[j,i+1]+(1-u)*w*Z[j+1,i]+u*w*Z[j+1,i+1]
 # Fade old sample terrain beyond protected 65m foreground or into whole-route ground.
 # Also fade out at the rectangular old sample edge, not a cliff at old tile border.
 away=np.maximum(np.maximum(800-idx,idx-1900),0);mix=np.maximum(smooth(65,155,dist),smooth(0,70,away));lower=np.maximum(0,v0[:,2]-(zz-.25))*mix;sel=lower>1e-4
 if sel.any():v0[sel,2]-=lower[sel];cnt+=int(sel.sum());maximum=max(maximum,float(lower[sel].max()));m.vertices.foreach_set('co',v0.ravel());m.update()
print('slope correction',cnt,maximum,flush=True)
trees=[tree(new)]+[tree(o) for o in old]
def ground(x,y):
 g=[]
 for b,bb in trees:
  if not(bb[0]-.001<=x<=bb[2]+.001 and bb[1]-.001<=y<=bb[3]+.001):continue
  p,*_=b.ray_cast(Vector((x,y,1600)),Vector((0,0,-1)),3200)
  if p is not None:g.append(p.z)
 return max(g) if g else None
# Actual all route samples, 5 transverse stations. Keep road-grade clearance proof after lowering.
mins=1e9
for x,y,z,h in r:
 for off in (-5.79,-2.9,0,2.9,5.79):
  g=ground(x-math.sin(h)*off,y+math.cos(h)*off);assert g is not None;mins=min(mins,z-g)
assert mins>.08,mins
# Re-anchor grouped multipart previous tree instances by their identical root transform.
oldgroups={}
for c in ('MF_LockedInstances','MF_V5_NewForest'):
 for o in list(bpy.data.collections[c].objects):
  if o.type!='MESH':continue
  key=tuple(round(float(x),4) for x in o.location);oldgroups.setdefault(key,[]).append(o)
moved=removed=0;maxdelta=0.
for (x,y,z),obs in oldgroups.items():
 d,k=kd.query((x,y));g=ground(x,y)
 if g is None or (d<7.3 and not 800<=k<=1900):
  for o in obs:bpy.data.objects.remove(o,do_unlink=True)
  removed+=1;continue
 if 800<=k<=1900 and d<65:continue
 if abs(g-z)>.6:
  for o in obs:o.location.z=g+.025
  moved+=1;maxdelta=max(maxdelta,abs(g-z))
# Retain real new collection instances and update their manifest coordinates.
index={tuple(round(float(v),4) for v in p['location']):p for p in placements};newmoved=0
for o in s.objects:
 if o.type!='EMPTY' or not o.name.startswith('MF_V6_') or o.instance_type!='COLLECTION':continue
 key=tuple(round(float(v),4) for v in o.location);p=index.get(key);g=ground(o.location.x,o.location.y)
 if g is not None and abs(g+.04-o.location.z)>.1:
  o.location.z=g+.04;newmoved+=1
  if p:p['location'][2]=float(o.location.z)
# Actual foundations based on terrain at each building's conservative bounding footprint.
B=Batch('MF_V6_VillageFoundations');foundation=[]
for p in rec['scenic_village_lots']:
 x0,y0,x1,y1=p['world_bounds'];x=(x0+x1)/2;y=(y0+y1)/2;top=p['base_height_m']-.25
 # conservative support under building base; inset the AABB to keep below existing foundation
 w=(x1-x0)*.62;d=(y1-y0)*.62;g=[ground(x+dx*w/2,y+dy*d/2) for dx in (-1,0,1) for dy in (-1,0,1)];g=[q for q in g if q is not None]
 if not g:continue
 bottom=min(min(g)-.4,top-.2);height=top-bottom
 if height<.65:continue
 B.box('MF_Cut_Rock_CC0',x,y,(top+bottom)/2,w,d,height)
 foundation.append(dict(asset=p['asset'],station=p['station_m'],base_ground_min=min(g),bottom=bottom,top=top,real_geometry=True))
if foundation:B.finish()
receipt=dict(peripheral_vertices_lowered=cnt,maximum_additional_cut_m=maximum,actual_route_ground_rays=len(r)*5,minimum_ground_gap_m=mins,previous_vegetation_root_groups_reanchored=moved,previous_vegetation_root_groups_removed=removed,maximum_root_height_change_m=maxdelta,new_plant_instances_reanchored=newmoved,added_foundations=foundation,status='real derived Blender candidate; old local 800–1900m near road protected; no UE')
(O/'peripheral_repair_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');(O/'mountain_geometry_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');(O/'mountain_plant_placements.json').write_text(json.dumps(placements,indent=2)+'\n');print(receipt,flush=True)
s.cycles.use_denoising=False;s.render.resolution_x=960;s.render.resolution_y=540;s.cycles.samples=20;s.render.threads_mode='FIXED';s.render.threads=5
bpy.ops.wm.save_as_mainfile(filepath=str(O/'Miaofeng_V6c_Continuous_Mountain_Study.blend'),compress=True)
for n in ('MF_V6_FoothillDrive','MF_V6_UpperForest','MF_V6_VillageApproach'):
 s.camera=bpy.data.objects[n];s.render.filepath=str(O/(n+'.png'));bpy.ops.render.render(write_still=True)
