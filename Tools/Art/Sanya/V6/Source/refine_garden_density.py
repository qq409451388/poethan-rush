"""V6b visually reviewed garden pass: actual dense layered foliage, anchored on raised soil,
mulch rather than grass planters, varied tree group openings. No road/coast geometry edits."""
import bpy,sys,json,csv,math,random
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
from scipy.spatial import cKDTree
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]);RTE=Path(A[1]);BASE=Path(A[2]);s=bpy.context.scene;R=random.Random(4272)
r=np.array([[float(q[k]) for k in ('x_m','y_m','z_m','heading_rad')] for q in csv.DictReader(RTE.open())]);r[:,:3]-=r[2500,:3].copy();kd=cKDTree(r[:,:2])
def P(st,lat=0):
 q=r[int(st)];return Vector((q[0]-math.sin(q[3])*lat,q[1]+math.cos(q[3])*lat,q[2]))
src=json.loads((BASE/'coastal_refinement_receipt.json').read_text());rows=json.loads((BASE/'garden_placements.json').read_text())
soil=bpy.data.objects['SY_V6_TropicalGardenBeds_SY_LushGround_CC0'];v=[soil.matrix_world@a.co for a in soil.data.vertices];F=[tuple(p.vertices) for p in soil.data.polygons];soil_bv=BVHTree.FromPolygons(v,F,all_triangles=False)
def soil_ground(pt):
 h,*_=soil_bv.ray_cast(Vector((pt.x,pt.y,20)),Vector((0,0,-1)),40);return h.z if h else None
m=bpy.data.materials['SY_WetSand_CC0'].copy();m.name='SY_V6_Mulch';n=m.node_tree.nodes;l=m.node_tree.links;orig=n.get('SY_V6_CoastalSandTint');assert orig
m2=n.new('ShaderNodeMixRGB');m2.name='V6_GardenMulchTint';m2.blend_type='MULTIPLY';m2.inputs[0].default_value=1;m2.inputs[2].default_value=(.43,.35,.25,1);targets=[lk.to_socket for lk in orig.outputs[0].links];l.new(orig.outputs[0],m2.inputs[1])
for d in targets:l.new(m2.outputs[0],d)
soil.data.materials[0]=m
def cb(c):
 v=[o.matrix_world@Vector(x) for o in c.objects if o.type=='MESH' for x in o.bound_box];return Vector(tuple(min(q[i] for q in v) for i in range(3))),Vector(tuple(max(q[i] for q in v) for i in range(3)))
candidates=[c for c in bpy.data.collections if c.name.startswith(('RUSH_V7_calathea','RUSH_V7_pachira','RUSH_V7_periwinkle','RUSH_V7_shrub','RUSH_V7_grass_bermuda','RUSH_V7_island_tree'))]
bounds={c.name:cb(c) for c in candidates}
def clearance(loc,c,scale,ang):
 lo,hi=bounds[c.name];cs,ss=math.cos(ang),math.sin(ang);v=np.array([(x,y) for x in (lo.x,hi.x) for y in (lo.y,hi.y)])*scale;v=v@np.array([[cs,ss],[-ss,cs]])+np.array([loc.x,loc.y]);b=np.r_[v.min(0),v.max(0)]
 q=np.maximum(np.maximum(b[:2]-r[:,:2],r[:,:2]-b[2:]),0);return float(np.linalg.norm(q,axis=1).min()),b
roots=[];updates=0;removed=[];kept=[]
for e in rows:
 o=bpy.data.objects.get(e['object']);assert o
 if e['role']=='GardenLayer':
  ground=soil_ground(o.location);assert ground is not None
  o.location.z=ground+.025
  roots.append(np.array(o.location[:2]))
  c=o.instance_collection;sc=e['scale']*(1.62 if any(q in c.name for q in ('calathea','pachira','shrub')) else 1.25);cl,b=clearance(o.location,c,sc,e['yaw_rad'])
  if cl>10.65:
   o.scale=(sc,)*3;e['scale']=sc;e['clearance_m']=cl;e['world_aabb']=b.tolist();updates+=1
  e['location_m']=list(o.location);e['ground_proof']=dict(type='actual soil BVH ray',ground_z_m=ground,root_offset_m=.025)
 if e['role']=='TropicalShade':
  d,k=kd.query(o.location[:2])
  # Selected openings at resort entrance and occasional breaks in dense land-side row.
  if (4903<=k<=4952 and d>28) or (R.random()<.20 and d<38):
   removed.append(o.name);bpy.data.objects.remove(o,do_unlink=True);continue
 kept.append(e)
added=[];near=[c for c in candidates if any(k in c.name for k in ('calathea','pachira','shrub','periwinkle'))]
for bed in src['real_raised_garden_beds']:
 st=bed['station'];lat=bed['side_m'];a=bed['length_m']/2;b=bed['width_m']/2;pt=P(st,lat);tr=Matrix.Translation(pt)@Matrix.Rotation(float(r[st,3]),4,'Z')
 for j in range(24 if lat>0 else 12):
  rad=R.uniform(.20,.83);ang=R.uniform(0,math.tau);root=tr@Vector((a*rad*math.cos(ang),b*.84*rad*math.sin(ang),0));g=soil_ground(root)
  if g is None or any(np.linalg.norm(np.array(root[:2])-z)<.28 for z in roots):continue
  root.z=g+.025;c=R.choice(near);lo,hi=bounds[c.name];want=R.uniform(.54,.90 if lat>0 else .68);sc=want/max(.05,hi.z-lo.z);yaw=R.uniform(0,math.tau);cl,b0=clearance(root,c,sc,yaw)
  if cl<10.65:continue
  ob=bpy.data.objects.new('SY_V6b_GardenDensity',None);s.collection.objects.link(ob);ob.instance_type='COLLECTION';ob.instance_collection=c;ob.location=root;ob.scale=(sc,)*3;ob.rotation_euler=(0,0,yaw);ob['preview_only']=True;ob['collision_disabled']=True
  roots.append(np.array(root[:2]));added.append(dict(object=ob.name,prototype=c.name,location_m=list(root),scale=sc,yaw_rad=yaw,role='GardenLayer',clearance_m=cl,world_aabb=b0.tolist(),ground_proof=dict(type='actual soil BVH ray',ground_z_m=g,root_offset_m=.025)))
allrows=kept+added
# Actual BVH proof for every root on raised soil, no reconstructed height assumption.
errors=[]
for e in allrows:
 if e['role']=='GardenLayer':
  q=Vector(e['location_m']);g=soil_ground(q);assert g is not None;errors.append(abs(q.z-g-.025))
assert max(errors)<.001
rec=dict(scope='real V6b selected garden density and mulch on V6 coastal route',enlarged_source_plant_instances=updates,new_actual_plants=len(added),removed_repetitive_shade_instances=removed,actual_soil_root_rays=len(errors),maximum_raised_bed_root_error_m=max(errors),minimum_road_clearance_m=min(e['clearance_m'] for e in allrows),status='actual Blender candidate; no UE runtime or geography')
(O/'garden_density_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');(O/'garden_placements.json').write_text(json.dumps(allrows,indent=2)+'\n');print(rec,flush=True)
s.camera=bpy.data.objects['SY_V5_GardenDrive'];bpy.ops.wm.save_as_mainfile(filepath=str(O/'Sanya_V6b_Coastal_Garden_Refined.blend'),compress=True)
