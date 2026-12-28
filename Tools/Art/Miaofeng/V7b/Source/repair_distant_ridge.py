"""V7b: actual ray-diagnosed far ridge faceting. Local far-terrain smoothing
without moving route or near terrain; reanchor original/new source instances."""
import bpy,sys,math,json,csv,hashlib
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]);RTE=Path(A[1]);BASE=Path(A[2]);s=bpy.context.scene
r=np.array([[float(q[k]) for k in ('x_m','y_m','z_m','heading_rad')] for q in csv.DictReader(RTE.open())]);r[:,:3]-=r[800,:3].copy();kd=cKDTree(r[:,:2]);terr=bpy.data.objects['MF_V6_MountainTerrain'];m=terr.data
def arr(o):
 q=np.empty((len(o.data.vertices),3),np.float32);o.data.vertices.foreach_get('co',q.ravel());return q
v=arr(terr);orig=v.copy();xs=np.unique(v[:,0]);ys=np.unique(v[:,1]);nx=len(xs);ny=len(ys);assert nx*ny==len(v)
d,k=kd.query(v[:,:2],workers=4)
def smooth(a,b,x):
 q=np.clip((x-a)/(b-a),0,1);return q*q*(3-2*q)
# Actual ray diagnosis in MF_V7_ForestDrive located jagged distant ridge at
# x 1948–1977 m, y 409–534 m, >130m from any road.
x=v[:,0];y=v[:,1];oval=np.sqrt(((x-1950)/245)**2+((y-475)/255)**2)
mask=(1-smooth(.55,1,oval))*smooth(75,135,d)
z=v[:,2].reshape(ny,nx);filtered=gaussian_filter(z,sigma=2.65,mode='nearest').ravel()
delta=(filtered-v[:,2])*mask;sel=abs(delta)>0.0001;v[sel,2]+=delta[sel].astype(np.float32);m.vertices.foreach_set('co',v.ravel());m.update()
assert np.max(abs(v[d<70,2]-orig[d<70,2]))==0
attr=m.color_attributes.new(name='MF_V7b_RidgeRepair',type='FLOAT_COLOR',domain='POINT');q=np.clip(abs(delta)/12,0,1);q=np.where(sel,np.maximum(q,.002),0);attr.data.foreach_set('color',np.column_stack([q,q,q,np.ones(len(q))]).astype(np.float32).ravel())
# Preserve actual route and verify all 48,005 ground rays against complete terrain.
def make_bv(o):
 vs=[o.matrix_world@v.co for v in o.data.vertices];f=[tuple(p.vertices) for p in o.data.polygons];return [min(v.x for v in vs),min(v.y for v in vs),max(v.x for v in vs),max(v.y for v in vs)],BVHTree.FromPolygons(vs,f,all_triangles=False)
trees=[make_bv(terr)]+[make_bv(o) for o in bpy.data.collections['MF_LockedStatic'].objects if o.name.startswith('MF_Terrain_')]
def ground(x,y):
 hits=[]
 for b,t in trees:
  if b[0]-.01<=x<=b[2]+.01 and b[1]-.01<=y<=b[3]+.01:
   q,*_=t.ray_cast(Vector((x,y,1600)),Vector((0,0,-1)),3200)
   if q is not None:hits.append(q.z)
 return max(hits) if hits else None
minimum=999.
for x,y,z,h in r:
 for off in (-5.79,-2.9,0,2.9,5.79):
  g=ground(x-math.sin(h)*off,y+math.cos(h)*off);assert g is not None;minimum=min(minimum,z-g)
assert minimum>.08
# New and V6 root instances with x/y in actual modified zone are reanchored to actual highest terrain.
placements=json.loads((BASE/'forest_placements.json').read_text());newby={e['object']:e for e in placements}
legacy=[];moved=[];err=[]
for o in s.objects:
 if o.type!='EMPTY' or o.instance_type!='COLLECTION' or not o.name.startswith(('MF_V7_','MF_V6_')):continue
 x,y,z=map(float,o.location)
 if ((x-1950)/250)**2+((y-475)/260)**2>1.03:continue
 gd=ground(x,y)
 if gd is None:continue
 offset=.035 if o.name.startswith('MF_V7_') else .04
 if abs(gd+offset-z)>.065:
  o.location.z=gd+offset
  if o.name in newby:
   e=newby[o.name];e['location_m'][2]=float(o.location.z);e['ground_z_m']=gd;moved.append(dict(object=o.name,before=z,after=float(o.location.z)))
  else:legacy.append(dict(object=o.name,before=z,after=float(o.location.z)))
  err.append(abs(o.location.z-gd-offset))
road=[o for o in s.objects if o.type=='MESH' and 'Road_11p6m' in o.name];actual={o.name:hashlib.sha256(arr(o).tobytes()).hexdigest() for o in road};source=json.loads((BASE/'forest_refinement_receipt.json').read_text());assert actual==source['road_mesh_hashes']
rec=dict(scope='actual ray-diagnosed distant ridge near scene xy(1950,475)m; 6m grid limited far smoothing only',affected_vertices=int(sel.sum()),max_height_change_m=float(np.max(abs(delta))),vertices_within_70m_unchanged=True,actual_route_ground_rays=len(r)*5,minimum_ground_gap_m=minimum,original_road_hashes_unchanged=True,new_forest_instances_reanchored=moved,earlier_V6_instances_reanchored=legacy,maximum_root_error_m=max(err,default=0),status='actual candidate; not UE')
(O/'ridge_repair_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');(O/'forest_placements.json').write_text(json.dumps(placements,indent=2)+'\n');print('RIDGE',rec['affected_vertices'],rec['max_height_change_m'],minimum,len(moved),len(legacy),flush=True)
s.camera=bpy.data.objects['MF_V7_ForestDrive'];bpy.ops.wm.save_as_mainfile(filepath=str(O/'Miaofeng_V7b_UpperForest_Refined.blend'),compress=True)
