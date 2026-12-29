"""Second deterministic V8 visual revision: ray-select the actual exposed hillside in matched road camera,
fill real CC0 3D LOD2 groups; base terrain/road and existing placements remain unchanged."""
import bpy,sys,math,json,csv,random,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).parent))
from render_settings import setup
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]);RTE=Path(A[1]);s=bpy.context.scene;R=random.Random(84625)
r=np.array([[float(q[k]) for k in ('x_m','y_m','z_m','heading_rad')] for q in csv.DictReader(RTE.open())]);r[:,:3]-=r[800,:3].copy();kd=cKDTree(r[:,:2])
cam=bpy.data.objects['MF_V8_UpperForest_40mm'];setup(s,cam,r,2921,-1.1,1.2,40)
terr=bpy.data.objects['MF_V6_MountainTerrain']
v=[terr.matrix_world@v.co for v in terr.data.vertices];f=[tuple(p.vertices) for p in terr.data.polygons];bv=BVHTree.FromPolygons(v,f,all_triangles=False)
def ground(x,y):
 p,n,*_=bv.ray_cast(Vector((x,y,1600)),Vector((0,0,-1)),3200)
 if p is not None:return p.z,n.z
frame=cam.data.view_frame(scene=s);xmin=min(v.x for v in frame);xmax=max(v.x for v in frame);ymin=min(v.y for v in frame);ymax=max(v.y for v in frame);z=frame[0].z
hits=[]
for xx in np.linspace(.08,.98,35):
 for yy in np.linspace(.13,.57,25):
  vec=Vector((xmin+(xmax-xmin)*xx,ymax-(ymax-ymin)*yy,z))
  v=cam.rotation_euler.to_matrix()@vec
  p,n,*_=bv.ray_cast(cam.location,v.normalized(),500)
  if p is None:continue
  d,k=kd.query((p.x,p.y));dist=(p-cam.location).length
  if 20<d<440 and 40<dist<420 and n.z>.33:
   hits.append((p.x,p.y,p.z,float(xx),float(yy),float(dist)))
assert hits,'No terrain in matched shot'
print('ray-selected',len(hits),np.min(np.array(hits)[:,:3],0),np.max(np.array(hits)[:,:3],0),flush=True)
hkd=cKDTree(np.array([p[:2] for p in hits]))
oldroots=[]
for o in s.objects:
 if o.type=='EMPTY' and o.instance_type=='COLLECTION' and o.instance_collection:
  d,k=kd.query(o.location[:2])
  if 2550<=k<=3500:oldroots.append(tuple(o.location[:2]))
 if o.name.startswith('MF_V8_GN_') and o.type=='MESH':
  oldroots.extend([(v.co.x,v.co.y) for v in o.data.vertices])
old=cKDTree(np.array(oldroots));new=[]
colls=[bpy.data.collections[x] for x in ('MF_V5_Broadleaf_A_LOD2','MF_V5_Broadleaf_B_LOD2','MF_V5_Pine_A_LOD2','MF_V5_Pine_B_LOD2','MF_V5_Pine_C_LOD2')]
def height(c):return max((o.matrix_world@Vector(v)).z for o in c.objects if o.type=='MESH' for v in o.bound_box)-min((o.matrix_world@Vector(v)).z for o in c.objects if o.type=='MESH' for v in o.bound_box)
H={c.name:height(c) for c in colls};groups={c.name:[] for c in colls}
lo=np.min(np.array(hits)[:,:2],axis=0);hi=np.max(np.array(hits)[:,:2],axis=0)
candidates=[]
for x0 in np.arange(lo[0]-9,hi[0]+9,4.2):
 for y0 in np.arange(lo[1]-9,hi[1]+9,4.2):
  x=x0+R.uniform(-1.15,1.15);y=y0+R.uniform(-1.15,1.15)
  d,k=kd.query((x,y));dd,ii=hkd.query((x,y))
  if not 22<d<440 or dd>10:continue
  if old.query((x,y))[0]<3.7:continue
  g=ground(x,y)
  if g is None or g[1]<.36:continue
  dist=(Vector((x,y,g[0]))-cam.location).length
  if not 38<dist<440:continue
  # prefer uncovered crest/intermediate hillside, with organic spacing and varied forms
  score=(.62-hits[ii][4])*2+R.uniform(0,.8)-dd*.025
  candidates.append((score,x,y,g[0],dist))
for score,x,y,z,dist in sorted(candidates,reverse=True):
 if len(new)>=420:break
 if new and min((x-a[0])**2+(y-a[1])**2 for a in new)<3.6**2:continue
 c=R.choices(colls,weights=[.31,.28,.16,.14,.11])[0];sc=9.2*R.uniform(.7,1.3)/max(.1,H[c.name])
 data=((x,y,z+.035),(0,0,R.uniform(0,math.tau)),(sc,)*3);groups[c.name].append(data);new.append((x,y,z+.035))
C=bpy.data.collections['MF_V8_ArtDetails'];receipts=[]
for cn,data in groups.items():
 if not data:continue
 c=bpy.data.collections[cn];name='MF_V8_GN_RidgeFill_'+cn
 m=bpy.data.meshes.new(name);m.from_pydata([p[0] for p in data],[],[]);m.update();o=bpy.data.objects.new(name,m);C.objects.link(o)
 for idx,attrname in [(1,'MF_V8_Rotation'),(2,'MF_V8_Scale')]:
  attr=m.attributes.new(attrname,'FLOAT_VECTOR','POINT');attr.data.foreach_set('vector',np.array([p[idx] for p in data],np.float32).ravel())
 ng=bpy.data.node_groups.new(name,'GeometryNodeTree');ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
 n=ng.nodes;l=ng.links;gi=n.new('NodeGroupInput');go=n.new('NodeGroupOutput')
 col=n.new('GeometryNodeCollectionInfo');col.inputs['Collection'].default_value=c
 inst=n.new('GeometryNodeInstanceOnPoints');l.new(gi.outputs['Geometry'],inst.inputs['Points']);l.new(col.outputs['Instances'],inst.inputs['Instance'])
 for attrname,target in [('MF_V8_Rotation','Rotation'),('MF_V8_Scale','Scale')]:
  a=n.new('GeometryNodeInputNamedAttribute');a.data_type='FLOAT_VECTOR';a.inputs['Name'].default_value=attrname;l.new(a.outputs['Attribute'],inst.inputs[target])
 l.new(inst.outputs['Instances'],go.inputs['Geometry'])
 mod=o.modifiers.new('MF_V8_RidgeFillGeometryNodes','NODES');mod.node_group=ng;o['source_collection']=cn;o['height_range_relative']=[.7,1.3];receipts.append({'object':o.name,'source':cn,'instances':len(data)})
err=max((abs(z-ground(x,y)[0]-.035) for x,y,z in new),default=0)
assert err<.001
rec={'scope':'actual camera-ray visible bare ridge only','terrain_ray_hits':len(hits),'num_new_3d_tree_points':len(new),'groups':receipts,'min_route_centerline_root_m':min((float(kd.query((x,y))[0]) for x,y,z in new),default=None),'max_root_ground_error_m':err}
print('ridge fill',rec,flush=True)
(O/'MF_V8_visible_ridge_receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
(O/'MF_V8_visible_ridge_points.json').write_text(json.dumps(groups,indent=1)+'\n')
rfile=O/'MF_V8_art_receipt.json';orig=json.loads(rfile.read_text());orig['GN_forest_instances']+=len(new);orig['GN_groups']+=receipts;orig['visible_ridge_fill']=rec;rfile.write_text(json.dumps(orig,indent=2)+'\n')
bpy.ops.wm.save_as_mainfile(filepath=str((O/'Miaofeng_V8_Cycles_Art_Review_Final.blend').resolve()),compress=True)
