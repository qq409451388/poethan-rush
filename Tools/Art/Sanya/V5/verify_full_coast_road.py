"""Actual scene ray check across both new road sections and locked V2/V4b road."""
import bpy,sys,json,csv,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:];r=[{k:float(v) for k,v in q.items()} for q in csv.DictReader(open(A[0]))];org=Vector(tuple(r[2500][k] for k in ('x_m','y_m','z_m')))
road=[o for o in bpy.context.scene.objects if o.type=='MESH' and 'Road18m' in o.name];assert len(road)==3,[o.name for o in road]
v=[];f=[]
for o in road:
 off=len(v);v.extend(o.matrix_world@w.co for w in o.data.vertices);f.extend(tuple(off+i for i in p.vertices) for p in o.data.polygons)
 assert all(p.normal.z>0 and p.area>1e-10 for p in o.data.polygons)
bvh=BVHTree.FromPolygons(v,f,all_triangles=False);err=0;tests=0;miss=[];boundary_numeric_retries=0
# Exact shared boundary endpoints in the actual loaded meshes. Float import differences
# below 1 mm are reported instead of mistaking a BVH half-open edge for a hole.
verts=[(o.name,[o.matrix_world@w.co for w in o.data.vertices]) for o in road]
seams=[]
for st in [2500,4280]:
 e=r[st];q0=Vector(tuple(e[k] for k in ('x_m','y_m','z_m')))-org;a=e['heading_rad'];se=[]
 for side in (-9.,9.):
  q=q0+Vector((-math.sin(a)*side,math.cos(a)*side,0));ds=sorted((min((v-q).length for v in pts),name) for name,pts in verts)
  assert ds[1][0]<.001,(st,side,ds)
  se.append({'side_m':side,'two_nearest_mesh_endpoint_distances_m':ds[:2]})
 seams.append({'station_m':st,'endpoints':se})
for i,e in enumerate(r):
 x=Vector(tuple(e[k] for k in ('x_m','y_m','z_m')))-org;a=e['heading_rad']
 for side in (-8.99,-4.5,0,4.5,8.99):
  q=x+Vector((-math.sin(a)*side,math.cos(a)*side,0));h,*_=bvh.ray_cast(q+Vector((0,0,10)),Vector((0,0,-1)),20)
  if h is None and i in (0,2500,4280,12000):
   # BVH is numerically half-open at exact outer mesh edges. Check inside
   # the road from both sides at seams and inward at terminal endpoints.
   epsilons=[.01] if i==0 else [-.01] if i==12000 else [-.01,.01]
   hh=[]
   for eps in epsilons:
    q2=q+Vector((math.cos(a)*eps,math.sin(a)*eps,0));w,*_=bvh.ray_cast(q2+Vector((0,0,10)),Vector((0,0,-1)),20)
    if w is not None:hh.append(w)
   if len(hh)==len(epsilons):h=hh[0];boundary_numeric_retries+=1
  if h is None:miss.append([i,side]);continue
  err=max(err,abs(h.z-q.z));tests+=1
assert not miss,(len(miss),miss[:20]);assert err<.002,err
rec=dict(actual_road_meshes=[o.name for o in road],route_stations=len(r),actual_BVH_hits=tests,maximum_height_error_m=err,misses=0,boundary_numeric_retries=boundary_numeric_retries,shared_endpoint_checks=seams,status='actual Blender static road continuity; no Unreal gameplay/collision')
Path(A[1]).write_text(json.dumps(rec,indent=2)+'\n');print(rec)
