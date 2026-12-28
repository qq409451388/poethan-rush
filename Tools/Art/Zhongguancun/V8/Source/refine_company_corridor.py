"""Actual V8 company corridor street-level art refinement on the completed V7c route.
No change to game road, hero FBX transforms, collision, or runtime catalog.
Named buildings remain the original V6 studies; plaza/greenery/furniture are original scenic approximations.
All real prop geometry from verified CC0 source library, placement in metre coordinates checked before use."""
import bpy,sys,csv,math,json,random,hashlib
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]);O.mkdir(parents=True,exist_ok=True);ROUTE=Path(A[1]);REC=Path(A[2]);PROP=Path(A[3]);sys.path.insert(0,str(Path(__file__).resolve().parent));from mesh_utils import Batch
s=bpy.context.scene;M=bpy.data.materials;R=random.Random(231227)
r=np.array([[float(q[k]) for k in ('x_m','y_m','z_m','heading_rad','curvature_1_per_m')] for q in csv.DictReader(ROUTE.open())]);assert len(r)==8601
kd=cKDTree(r[:,:2]);oldrec=json.loads(REC.read_text());hero=[np.array(q['world_aabb_m']) for q in oldrec['hero_receipts']]
def P(st,side=0,z=0):
 i=min(8600,max(0,int(math.floor(st))));f=max(0,min(1,st-i));q=r[i]*(1-f)+r[min(8600,i+1)]*f;a=q[3];return Vector((q[0]-math.sin(a)*side,q[1]+math.cos(a)*side,q[2]+z))
def yaw(st):return float(r[int(round(st)),3])
def near(pt):
 d,k=kd.query((pt.x,pt.y));sign=np.dot(np.array([pt.x,pt.y])-r[k,:2],[-math.sin(r[k,3]),math.cos(r[k,3])]);return int(k),float(sign),float(d)
def clear(b):
 a=np.maximum(np.maximum(b[:2]-r[:,:2],r[:,:2]-b[2:]),0);return float(np.linalg.norm(a,axis=1).min())
def overlap(a,b,p=.0):return a[0]-p<b[2] and b[0]-p<a[2] and a[1]-p<b[3] and b[1]-p<a[3]
def box_at(loc,ang,lo,hi,scale=1):
 cs,ss=math.cos(ang),math.sin(ang);v=np.array([(x,y) for x in (lo.x*scale,hi.x*scale) for y in (lo.y*scale,hi.y*scale)])@np.array([[cs,ss],[-ss,cs]])+np.array([loc.x,loc.y]);return np.r_[v.min(0),v.max(0)]
def bb(o):
 v=[o.matrix_world@Vector(x) for x in o.bound_box];return Vector(tuple(min(x[i] for x in v) for i in range(3))),Vector(tuple(max(x[i] for x in v) for i in range(3)))
def collbb(c):
 v=[o.matrix_world@Vector(x) for o in c.objects if o.type=='MESH' for x in o.bound_box];return Vector(tuple(min(x[i] for x in v) for i in range(3))),Vector(tuple(max(x[i] for x in v) for i in range(3)))
def mat_copy(base,name,**values):
 m=M[base].copy();m.name=name
 p=m.node_tree.nodes.get('Principled BSDF')
 for k,v in values.items():
  if p and k in p.inputs:
   for link in list(p.inputs[k].links):m.node_tree.links.remove(link)
   p.inputs[k].default_value=v
 return m
# Actual existing hero origins and route mesh are never transformed. PBR changes only in derived file.
hero_hash={}
for c in oldrec['hero_receipts']:
 group=bpy.data.collections[c['asset']]
 sig=[]
 for o in sorted(group.objects,key=lambda o:o.name):
  if o.type=='MESH':
   arr=np.empty((len(o.data.vertices),3),np.float32);o.data.vertices.foreach_get('co',arr.ravel());sig.append((o.name,len(o.data.polygons),hashlib.sha256(arr.tobytes()).hexdigest(),list(sum((tuple(v) for v in o.matrix_world),()))))
 hero_hash[c['asset']]=sig
road=bpy.data.objects['ZGC_Road_Surface'];arr=np.empty((len(road.data.vertices),3),np.float32);road.data.vertices.foreach_get('co',arr.ravel());road_hash=hashlib.sha256(arr.tobytes()).hexdigest()
# Weather-aware original Asphalt node tree: color enhancement inserted BEFORE the existing
# rain and snow stage. World-position macro variation plus UV-lane tyre wear across actual route.
m=M['Asphalt'];n=m.node_tree.nodes;l=m.node_tree.links
up=n.get('Mix (Legacy).001');wet=n.get('Mix (Legacy).002');assert up and wet and wet.inputs[1].is_linked
geo=n.new('ShaderNodeNewGeometry');noise=n.new('ShaderNodeTexNoise');noise.name='V8_AsphaltWorldMacro';noise.inputs['Scale'].default_value=.20;noise.inputs['Detail'].default_value=3.5;l.new(geo.outputs['Position'],noise.inputs['Vector'])
mrange=n.new('ShaderNodeMapRange');mrange.clamp=True;mrange.inputs['From Min'].default_value=.21;mrange.inputs['From Max'].default_value=.78;mrange.inputs['To Min'].default_value=.76;mrange.inputs['To Max'].default_value=1.12;l.new(noise.outputs['Fac'],mrange.inputs['Value'])
uv=n.new('ShaderNodeUVMap');uv.uv_map='UV0';s0=n.new('ShaderNodeSeparateXYZ');l.new(uv.outputs[0],s0.inputs[0])
def mathn(op,a,b=None):
 q=n.new('ShaderNodeMath');q.operation=op
 for j,x in enumerate([a,b]):
  if x is None:continue
  if isinstance(x,(int,float)):q.inputs[j].default_value=x
  else:l.new(x,q.inputs[j])
 return q.outputs[0]
u=mathn('MULTIPLY',s0.outputs['X'],2.0);v=mathn('MULTIPLY',s0.outputs['Y'],2.0)
min_dist=None
for x in [a+b for a in (-6.75,-2.25,2.25,6.75) for b in (-.76,.76)]:
 ab=mathn('ABSOLUTE',mathn('SUBTRACT',u,x))
 min_dist=ab if min_dist is None else mathn('MINIMUM',min_dist,ab)
track=n.new('ShaderNodeMapRange');track.clamp=True;track.interpolation_type='SMOOTHERSTEP';track.inputs['From Min'].default_value=.18;track.inputs['From Max'].default_value=.70;track.inputs['To Min'].default_value=.84;track.inputs['To Max'].default_value=1.02;l.new(min_dist,track.inputs['Value'])
def ramp(source,a,b,lo,hi):
 q=n.new('ShaderNodeMapRange');q.clamp=True;q.interpolation_type='SMOOTHERSTEP';q.inputs['From Min'].default_value=a;q.inputs['From Max'].default_value=b;q.inputs['To Min'].default_value=lo;q.inputs['To Max'].default_value=hi;l.new(source,q.inputs['Value']);return q.outputs[0]
zone=mathn('MULTIPLY',ramp(v,7770,7790,0,1),ramp(v,8380,8400,1,0))
amp=mathn('MULTIPLY',mrange.outputs[0],track.outputs[0]);amt=mathn('ADD',mathn('MULTIPLY',mathn('SUBTRACT',amp,1),zone),1)
col=n.new('ShaderNodeMixRGB');col.name='V8_TarmacWearTint';col.blend_type='MULTIPLY';col.inputs[0].default_value=1;l.new(up.outputs[0],col.inputs[1]);l.new(amt,col.inputs[2]);l.new(col.outputs[0],wet.inputs[1])
# Existing V6 facade glass, with physically coherent blue-grey variations in roughness and base tint.
glass_revisions=[]
for name in ('V6_CurtainBlue','V6_GlassShade','Glass_Blue','Glass_Cyan','Glass_Grey','V5_Era_Glass_0','V5_Era_Glass_1','V5_Era_Glass_2','V5_Era_Glass_3'):
 m=M.get(name)
 if not m:continue
 p=m.node_tree.nodes.get('Principled BSDF');n2=m.node_tree.nodes;l2=m.node_tree.links;base=tuple(p.inputs['Base Color'].default_value)
 low=tuple(max(.004,x*.78) for x in base[:3])+(1,);high=tuple(min(.32,x*1.25+.009) for x in base[:3])+(1,)
 geo2=n2.new('ShaderNodeNewGeometry');no=n2.new('ShaderNodeTexNoise');no.name='V8_SubtleGlassPaneTint';no.inputs['Scale'].default_value=.39;no.inputs['Detail'].default_value=1.1;l2.new(geo2.outputs['Position'],no.inputs['Vector'])
 mix=n2.new('ShaderNodeMixRGB');mix.inputs[1].default_value=low;mix.inputs[2].default_value=high;l2.new(no.outputs['Fac'],mix.inputs[0]);l2.new(mix.outputs[0],p.inputs['Base Color']);p.inputs['Coat Weight'].default_value=.32;p.inputs['Coat Roughness'].default_value=.075;p.inputs['IOR'].default_value=1.47
 glass_revisions.append(name)
# Additional real prop library append, select contemporary props only (historic lamp rejected).
names=['RUSH_V8_Bench','RUSH_V8_Bin','RUSH_V8_BinRusted','RUSH_V8_CafeSet','RUSH_V8_CafePlant','RUSH_V8_Manhole']
with bpy.data.libraries.load(str(PROP.resolve()),link=False) as (a,b):b.collections=[x for x in names if x in a.collections]
assert len(b.collections)==len(names)
props={c.name:c for c in b.collections}
for c in props.values():
 c.hide_render=False;c.hide_viewport=False
 for o in c.objects:o.hide_render=False;o.hide_viewport=False
# Asset bounds from actual local mesh vertices. All prop carrier empties retain local asset pivot.
bounds={name:collbb(c) for name,c in props.items()}
instances=[];occupied=[];roots=[];rejected=[]
parking=oldrec['parked_vehicles'];shelters=oldrec['bus_shelters']
# Replace only selected existing V6 street trees in company corridor by real mature broadleaf source.
jac=[bpy.data.collections.get('RUSH_V7_jacaranda_tree_LOD1'),bpy.data.collections.get('RUSH_V7_jacaranda_tree_LOD2')];assert all(jac)
for c in jac:
 for o in c.objects:o.hide_render=False;o.hide_viewport=False
jb=[collbb(c) for c in jac];treer=[]
for o in list(s.objects):
 if o.type!='EMPTY' or o.instance_type!='COLLECTION' or not o.name.startswith('V6_StreetTree'):continue
 st,lat,dd=near(o.location)
 if not 7790<=st<=8380:continue
 old=o.instance_collection.name;root=o.location.copy();roots.append((root,st,lat))
 if len(roots)%5==0:continue
 k=0 if 7960<=st<=8245 else 1;cc=jac[k];lo,hi=jb[k];sc=R.uniform(.46,.58);rot=o.rotation_euler.z
 b0=box_at(root,rot,lo,hi,sc)
 while sc>.38 and (clear(b0)<10.5 or any(overlap(b0,b,.25) for b in hero)):
  sc-=.035;b0=box_at(root,rot,lo,hi,sc)
 if clear(b0)<10.5 or any(overlap(b0,b,.25) for b in hero):continue
 o.instance_collection=cc;o.scale=(sc,)*3;o['v8_tree_replacement']=True;o['source_license']='CC0'
 treer.append(dict(object=o.name,station=st,location=list(root),old_prototype=old,prototype=cc.name,scale=sc,yaw=rot,clearance_m=clear(b0),world_bounds=b0.tolist()))
# Existing roots are used as actual recessed tree grate centres. Small geometry, not a screen effect.
B=Batch('ZGC_V8_TreePits')
for root,st,lat in roots:
 if abs(lat)<13 or not 7790<=st<=8380:continue
 tr=Matrix.Translation(P(st,lat,.07))@Matrix.Rotation(yaw(st),4,'Z')
 def box(mat,x,y,z,w,d,h):B.box(mat,*(tr@Vector((x,y,z))),w,d,h,yaw(st))
 box('Planter_Concrete',0,0,.025,1.85,1.85,.05)
 box('Soil',0,0,.055,1.54,1.54,.018)
 # fine metal grating around an open central trunk aperture
 for j in range(-6,7):
  px=j*.115
  if abs(px)<.34:
   for side in (-1,1):box('Metal_Charcoal',px,side*.57,.09,.018,.39,.025)
  else:box('Metal_Charcoal',px,0,.09,.018,1.56,.025)
 for side in (-1,1):
  box('Stone_Gray',side*.86,0,.075,.12,1.85,.10);box('Stone_Gray',0,side*.86,.075,1.6,.12,.10)
B.finish()
# Add paving to fill original sidewalk-to-lot gaps only. Meter-continuous strips aligned with actual route.
B=Batch('ZGC_V8_ForecourtPaving')
def strip(st0,st1,lo,hi,material,z):
 V=[];F=[]
 for i in range(st0,st1+1):V.extend([tuple(P(i,lo,z)),tuple(P(i,hi,z))])
 for j in range(st1-st0):q=j*2;F.append((q,q+2,q+3,q+1))
 B.add(material,V,F)
# Plazas under entrance, not a duplicate road or existing sidewalk.
for st0,st1,lo,hi in [(8038,8150,23.61,29.25),(8025,8152,-27.8,-23.61),(8215,8320,-29.1,-23.61),(8160,8220,23.61,31.2)]:
 strip(st0,st1,lo,hi,'Paving',.025)
B.finish()
# Real source props placed after verifying entire route clearance, original hero boxes,
# existing seating/shelters, parking and tree pits. Not an actual as-built inventory.
rootsxy=[np.array([a.x,a.y]) for a,st,lat in roots]
def safe_box(b,pt,st,lat,allow_road=False):
 cl=clear(b)
 if not allow_road and cl<11.35:return 'road'
 if any(overlap(b,q,.45) for q in hero):return 'building'
 if any(overlap(b,q,.25) for q in occupied):return 'other_new'
 if not allow_road:
  if any(abs(st-q[0])<4.4 and abs(lat-q[1])<2.35 for q in parking):return 'parking'
  if any(abs(st-q[0])<5.4 and abs(lat-q[1])<2.1 for q in shelters):return 'bus_shelter'
  if any(np.linalg.norm(np.maximum(np.maximum(b[:2]-q,q-b[2:]),0))<1.10 for q in rootsxy):return 'tree_pit'
 return None
def place(name,st,lat,rot=0,scale=1,top=None,allow_road=False):
 cc=props[name];lo,hi=bounds[name];z=.077 if abs(lat)<=20.8 else .045
 if top is not None:z=top
 pt=P(st,lat,z);ang=yaw(st)+math.radians(rot);bb0=box_at(pt,ang,lo,hi,scale);why=safe_box(bb0,pt,st,lat,allow_road)
 if why:
  rejected.append(dict(asset=name,station=st,side_m=lat,reason=why));return False
 o=bpy.data.objects.new('V8_'+name.removeprefix('RUSH_V8_'),None);s.collection.objects.link(o);o.instance_type='COLLECTION';o.instance_collection=cc;o.location=pt;o.rotation_euler=(0,0,ang);o.scale=(scale,)*3;o['preview_only']=True;o['collision_disabled']=True
 occupied.append(bb0);instances.append(dict(object=o.name,asset=name,station_m=st,side_m=lat,location_m=list(pt),yaw_rad=ang,scale=scale,world_bounds=bb0.tolist(),clearance_m=clear(bb0),road_surface_visual_only=allow_road));return True
# Seating, potted foliage and café tables in plausible courtyard locations, not false brand claims.
for j,st in enumerate(range(7936,8358,21)):
 for side in (-1,1):
  if (j+(side>0))%3==0:continue
  place('RUSH_V8_Bench',st,side*19.5,180 if side>0 else 0,R.uniform(.94,1.06))
  if j%2==0:place('RUSH_V8_BinRusted' if j%5==0 else 'RUSH_V8_Bin',st+3,side*19.5,R.uniform(-30,30),.92)
for st in (8051,8063,8081,8088,8119,8138,8145):
 for lat in (25.75,27.45):
  place('RUSH_V8_CafeSet',st,lat,R.uniform(-20,20),R.uniform(.88,1.04));place('RUSH_V8_CafePlant',st-1.8,lat,R.uniform(0,360),R.uniform(.85,1.15))
for st in (8042,8074,8129,8150,8220,8255,8301):
 for side in (-1,1):place('RUSH_V8_CafePlant',st,side*21.3,R.uniform(0,360),1.05)
# Actual cover meshes, correctly sunk: top at road+0.009, no gameplay collision.
for st,lat in ((8024,-5.7),(8052,7.1),(8109,-7.45),(8183,6.7),(8260,-7.1)):
 place('RUSH_V8_Manhole',st,lat,R.uniform(0,180),1.,top=.008,allow_road=True)
# Low planting beds on corridor sidewalk edge, source-real shrub and grass geometry;
# checked AABB of planting footprint stays off-road / out of planned parking.
planted=[];B=Batch('ZGC_V8_PlanterBeds')
sh=[c for c in bpy.data.collections if c.name in ('RUSH_V7_shrub_03_0_LOD0','RUSH_V7_shrub_03_1_LOD0')];assert sh
for c in sh:
 for o in c.objects:o.hide_render=False;o.hide_viewport=False
for st in range(7944,8352,29):
 for si in (-1,1):
  lat=si*21.65;pt=P(st,lat,.045);ang=yaw(st);b0=box_at(pt,ang,Vector((-1.1,-.53,0)),Vector((1.1,.53,.58)),1)
  if safe_box(b0,pt,st,lat):continue
  tr=Matrix.Translation(pt)@Matrix.Rotation(ang,4,'Z')
  def bx(m,x,y,z,w,d,h):B.box(m,*(tr@Vector((x,y,z))),w,d,h,ang)
  bx('Planter_Concrete',0,0,.24,2.2,1.06,.48);bx('Soil',0,0,.49,1.94,.88,.04)
  for sign in (-1,1):bx('Stone_Gray',0,sign*.48,.51,2.2,.11,.12);bx('Stone_Gray',sign*1.04,0,.51,.11,.94,.12)
  occupied.append(b0)
  for x in (-.56,0,.56):
   cc=R.choice(sh);lo,hi=collbb(cc);sc=.41/max(.05,hi.z-lo.z);loc=tr@Vector((x,0,.50));rot=R.uniform(0,math.tau);b2=box_at(loc,rot,lo,hi,sc)
   if clear(b2)<11.4:continue
   ob=bpy.data.objects.new('V8_PlanterShrub',None);s.collection.objects.link(ob);ob.instance_type='COLLECTION';ob.instance_collection=cc;ob.location=loc;ob.rotation_euler=(0,0,rot);ob.scale=(sc,)*3;planted.append(dict(object=ob.name,prototype=cc.name,location_m=list(loc),scale=sc,yaw_rad=rot,clearance_m=clear(b2)))
B.finish()
# Original crosswalk only as visible city detail (not a real marking inventory or game rule).
# Exact route sampled local positions, offset above paint lines, all points within authored road.
B=Batch('ZGC_V8_StreetMarkings')
def patch(st0,st1,lo,hi,m,z=.015):
 V=[tuple(P(st0,lo,z)),tuple(P(st1,lo,z)),tuple(P(st1,hi,z)),tuple(P(st0,hi,z))];B.add(m,V,[(0,1,2,3)])
st=8150;assert abs(r[st,4])<.012
for off in np.arange(-8.55,8.55,.95):
 if abs(off)<.55:continue
 lo=float(off);hi=min(8.65,lo+.49)
 if hi-lo>.1:patch(st-1.8,st+1.8,lo,hi,'LineWhite')
for lo,hi in [(-8.5,-.42),(.42,8.5)]:patch(st-6.5,st-6.15,lo,hi,'LineWhite')
B.finish()
# Ground-level entry lighting in actual spaces; separate from the weather controller lights,
# which can overwrite by names (V8_StreetLamp compatible in updated renderer).
lights=[]
q=r[8095];h=q[3];X=Vector((math.cos(h),math.sin(h),0));Y=Vector((-math.sin(h),math.cos(h),0));pivot=Vector(tuple(q[:3]))+Y*47
for j in range(16):
 pos=pivot+X*(-43+j*5.7)-Y*15.4+Vector((0,0,3.10))
 d=bpy.data.lights.new('V8_EraEntryFill','AREA');d.energy=42;d.shape='RECTANGLE';d.size=2.0;d.size_y=.35;d.color=(1,.83,.65)
 ob=bpy.data.objects.new(d.name,d);s.collection.objects.link(ob);ob.location=pos;ob.rotation_euler=(-Y*.2+Vector((0,0,-1))).to_track_quat('-Z','Y').to_euler();lights.append(ob.name)
# Explicit geometry invariants of original road and all nine hero asset groups.
q0=np.empty((len(road.data.vertices),3),np.float32);road.data.vertices.foreach_get('co',q0.ravel());assert hashlib.sha256(q0.tobytes()).hexdigest()==road_hash
for asset,sigs in hero_hash.items():
 group=bpy.data.collections[asset];q=[]
 for o in sorted(group.objects,key=lambda o:o.name):
  if o.type=='MESH':
   ar=np.empty((len(o.data.vertices),3),np.float32);o.data.vertices.foreach_get('co',ar.ravel());q.append((o.name,len(o.data.polygons),hashlib.sha256(ar.tobytes()).hexdigest(),list(sum((tuple(v) for v in o.matrix_world),()))))
 assert q==sigs,asset
# Validate original road and new visual markings via actual BVH rays; no road geometry mutation.
bv=BVHTree.FromPolygons([road.matrix_world@v.co for v in road.data.vertices],[tuple(p.vertices) for p in road.data.polygons],all_triangles=False)
road_errors=[]
for i in range(7790,8381):
 for off in (-8.85,-4.5,0,4.5,8.85):
  v=P(i,off);hit,*_=bv.ray_cast(v+Vector((0,0,4)),Vector((0,0,-1)),8)
  assert hit is not None,(i,off);road_errors.append(abs(hit.z-v.z))
assert max(road_errors)<.001
marking_check=[]
for o in bpy.data.collections['ZGC_V8_StreetMarkings'].objects:
 for v in o.data.vertices:
  a=o.matrix_world@v.co;hit,*_=bv.ray_cast(a+Vector((0,0,1)),Vector((0,0,-1)),2);assert hit is not None;marking_check.append(a.z-hit.z)
assert .005<min(marking_check)<=max(marking_check)<.025
# Same fixed camera, plus street detail view. Aerial remains geometry study, not gameplay.
def cam(name,st,side,look,lookside=0,z=2.2,lookz=2.9,lens=34):
 d=bpy.data.cameras.new(name);d.lens=lens;d.clip_end=4000;o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=P(st,side,z);o.rotation_euler=(P(look,lookside,lookz)-o.location).to_track_quat('-Z','Y').to_euler();return o
cam('V8_CompanyNearDrive',8050,-3.0,8150,4,2.35,4.0,30)
cam('V8_EraStreetDetail',8060,17.0,8098,30,1.65,2.2,35)
cam('V8_HaixingStreetDetail',8073,-17.5,8101,-37,1.65,3.2,35)
rec=dict(status='real Blender V8 candidate. No UE run, non-surveyed scenic additions, no change to route or nine hero meshes',route_sha256=hashlib.sha256(ROUTE.read_bytes()).hexdigest(),actual_road_mesh_sha256=road_hash,original_nine_hero_meshes_and_transforms_unchanged=True,actual_road_rays=len(road_errors),maximum_road_height_error_m=max(road_errors),marking_height_above_road_m=[min(marking_check),max(marking_check)],glass_revisions=glass_revisions,replaced_actual_tree_instances=treer,prop_instances=instances,new_planter_shrub_instances=planted,rejected_prop_placements=rejected,entry_lighting=lights,selected_cc0_prototypes=names,rejected_source_prop='RUSH_V8_PlazaLamp (historic style incompatible with contemporary office corridor); no placement',static_groups=[c.name for c in bpy.data.collections if c.name.startswith('ZGC_V8_')],material_refinement='original weather controls retained, tarmac macro wear limited to authored company corridor; subtle tinted glass coat and daylight shop fill',art_acceptance='pending actual renders, not AAA acceptance')
(O/'company_refinement_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');print('COMPANY',len(treer),len(instances),len(planted),len(rejected),flush=True)
# Inherited packed material/texture assets remain self-contained.
for i in bpy.data.images:
 if i.source=='FILE' and i.users and not i.packed_file:raise RuntimeError(('unpacked image',i.name,i.filepath))
s.camera=bpy.data.objects['V6_CompanyDrive'];s.render.resolution_x=1280;s.render.resolution_y=720;s.cycles.samples=28;s.cycles.use_denoising=False;s.render.threads_mode='FIXED';s.render.threads=5
bpy.ops.wm.save_as_mainfile(filepath=str(O/'ZGC_V8_Company_Corridor_Refined.blend'),compress=True)
for n0 in ('V6_CompanyDrive','V6_CompanyReverse','V8_CompanyNearDrive','V8_EraStreetDetail','V8_HaixingStreetDetail'):
 s.camera=bpy.data.objects[n0];s.render.filepath=str(O/(n0+'_V8.png'));bpy.ops.render.render(write_still=True)
