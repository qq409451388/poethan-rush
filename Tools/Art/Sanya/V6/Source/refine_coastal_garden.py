"""Sanya V6 localized tropical promenade garden, using actual source plants and authored carpentry.
Full V5b road/coast geometry preserved. Fictional scenic arrangement; not geographic survey or UE."""
import bpy,sys,csv,math,json,random,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
from scipy.spatial import cKDTree
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]);O.mkdir(parents=True,exist_ok=True);ROUTE=Path(A[1]);PROP=Path(A[2]);sys.path.insert(0,str(Path(__file__).resolve().parent));from mesh_utils import Batch
s=bpy.context.scene;M=bpy.data.materials;R=random.Random(27627)
r=np.array([[float(q[k]) for k in ('x_m','y_m','z_m','heading_rad')] for q in csv.DictReader(ROUTE.open())]);assert len(r)==12001;r[:,:3]-=r[2500,:3].copy();kd=cKDTree(r[:,:2])
def P(st,lat=0,z=0):
 i=min(12000,max(0,int(math.floor(st))));f=st-i;q=r[i]*(1-f)+r[min(12000,i+1)]*f;return Vector((q[0]-math.sin(q[3])*lat,q[1]+math.cos(q[3])*lat,q[2]+z))
def h(st):return float(r[int(round(st)),3])
land=[o for o in s.objects if o.type=='MESH' and (o.name.startswith(('SY_DrySand','SY_WetSand','SY_InlandGround','SY_Promenade','SY_LandSidewalk')) or any(o.name.endswith('_'+n) for n in ('DrySand','WetSand','InlandRelief','Promenade','LandSidewalk')))]
vv=[];ff=[]
for o in land:
 i=len(vv);vv.extend([o.matrix_world@v.co for v in o.data.vertices]);ff.extend([tuple(i+j for j in p.vertices) for p in o.data.polygons])
bv=BVHTree.FromPolygons(vv,ff,all_triangles=False)
def ground(pt):
 v,*_=bv.ray_cast(Vector((pt.x,pt.y,100)),Vector((0,0,-1)),200);return v.z if v else None
def coords(o):
 v=np.empty((len(o.data.vertices),3),np.float32);o.data.vertices.foreach_get('co',v.ravel());return v
roads=[o for o in s.objects if o.type=='MESH' and ('Road18m' in o.name or o.name=='SY_Road_18m')];assert len(roads)==3,[o.name for o in roads]
road_hash={o.name:hashlib.sha256(coords(o).tobytes()).hexdigest() for o in roads};coast_hash={o.name:hashlib.sha256(coords(o).tobytes()).hexdigest() for o in land}
# Sea color uses source authored water-depth vertex mask and actual normal/geometry waves.
m=M['SY_Sea'];n=m.node_tree.nodes;p=n.get('Principled BSDF');n['Mix (Legacy)'].inputs[1].default_value=(.024,.34,.26,1);n['Mix (Legacy)'].inputs[2].default_value=(.009,.105,.19,1)
t=n['Mix (Legacy).001'];t.blend_type='MULTIPLY';t.inputs[2].default_value=(.78,.94,.95,1);p.inputs['Metallic'].default_value=0;p.inputs['Roughness'].default_value=.22;p.inputs['IOR'].default_value=1.333;p.inputs['Specular IOR Level'].default_value=.43;p.inputs['Transmission Weight'].default_value=.08
# Fine coastal-sand warmth: preserve original real scan texture, bump and weather nodes.
for name,tcol in [('SY_DrySand_CC0',(1.0,.91,.75,1)),('SY_WetSand_CC0',(.89,.81,.68,1))]:
 m=M[name];n=m.node_tree.nodes;l=m.node_tree.links;tex=n.get('Image Texture');dest=[(lk.to_socket) for lk in tex.outputs['Color'].links if lk.to_node.type=='MIX_RGB'];assert dest
 mix=n.new('ShaderNodeMixRGB');mix.name='SY_V6_CoastalSandTint';mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[2].default_value=tcol;l.new(tex.outputs['Color'],mix.inputs[1])
 for q in dest:l.new(mix.outputs[0],q)
# Slightly varied natural planting beds, actual ground from coast mesh, no planar stickers.
for name in ('RUSH_V7_island_tree_01_LOD1','RUSH_V7_island_tree_02_LOD1','RUSH_V7_island_tree_01_LOD2','RUSH_V7_island_tree_02_LOD2'):
 assert bpy.data.collections.get(name)
trop=[c for c in bpy.data.collections if c.name.startswith(('RUSH_V7_island_tree','RUSH_V7_calathea','RUSH_V7_pachira','RUSH_V7_periwinkle','RUSH_V7_shrub','RUSH_V7_grass_bermuda'))]
with bpy.data.libraries.load(str(PROP.resolve()),link=False) as (a,b):
 b.collections=[n for n in ('RUSH_V8_CafeSet','RUSH_V8_Bench','RUSH_V8_Bin') if n in a.collections]
props=[x for x in b.collections if x];assert len(props)==3
for c in trop+props:
 c.hide_render=False;c.hide_viewport=False
 for o in c.objects:o.hide_render=False;o.hide_viewport=False
 for parent in [s.collection,*list(bpy.data.collections)]:
  if c in parent.children[:]:parent.children.unlink(c)
def cb(c):
 v=[o.matrix_world@Vector(x) for o in c.objects if o.type=='MESH' for x in o.bound_box];return Vector(tuple(min(q[i] for q in v) for i in range(3))),Vector(tuple(max(q[i] for q in v) for i in range(3)))
bb={c.name:cb(c) for c in trop+props}
def bounds_at(p,c,sc,rot):
 lo,hi=bb[c.name];cs,ss=math.cos(rot),math.sin(rot);q=np.array([(x,y) for x in (lo.x,hi.x) for y in (lo.y,hi.y)])*sc;q=q@np.array([[cs,ss],[-ss,cs]])+np.array([p.x,p.y]);return np.r_[q.min(0),q.max(0)]
def clear(b):
 q=np.maximum(np.maximum(b[:2]-r[:,:2],r[:,:2]-b[2:]),0);return float(np.linalg.norm(q,axis=1).min())
trees=[c for c in trop if 'island_tree' in c.name and c.name.endswith('LOD1')]
mid=[c for c in trop if 'island_tree' in c.name and c.name.endswith('LOD2')]
shr=[c for c in trop if 'shrub' in c.name];accent=[c for c in trop if any(k in c.name for k in ('calathea','pachira','periwinkle'))];grass=[c for c in trop if 'grass_bermuda' in c.name]
existing=[]
for o in s.objects:
 if o.type=='EMPTY' and o.instance_type=='COLLECTION' and o.name.startswith(('SY_V5_','SY_Locked')):
  d,k=kd.query((o.location.x,o.location.y))
  if 4700<=k<=5200:existing.append((o.location.x,o.location.y))
ek=cKDTree(np.array(existing)) if existing else None
placed=[];reject=[]
def instance(c,pt,rot,scale,role,groundproof=None):
 b=bounds_at(pt,c,scale,rot);cl=clear(b)
 if cl<10.55:reject.append((role,c.name,'road'));return False
 o=bpy.data.objects.new('SY_V6_'+role,None);s.collection.objects.link(o);o.instance_type='COLLECTION';o.instance_collection=c;o.location=pt;o.scale=(scale,)*3;o.rotation_euler=(0,0,rot);o['preview_only']=True;o['collision_disabled']=True
 placed.append(dict(object=o.name,prototype=c.name,location_m=list(pt),scale=scale,yaw_rad=rot,role=role,clearance_m=cl,world_aabb=b.tolist(),ground_proof=groundproof));return True
# Curved, raised planters: actual stone ring, real soil top and actual source plants.
B=Batch('SY_V6_TropicalGardenBeds');beds=[]
for j,st in enumerate(range(4770,5141,24)):
 for sign in (1,-1):
  if sign<0 and j%3==1:continue
  lat=sign*(20.1 if sign>0 else 16.2);a=R.uniform(4.5,6.5);b=R.uniform(1.55,2.1) if sign>0 else R.uniform(.80,1.05)
  pos=P(st,lat);g=ground(pos)
  if g is None:continue
  # Avoid source palm and source street lamp footprints; beds integrate nearby trees,
  # never encase an existing trunk with a mismatched base.
  if ek is not None and ek.query((pos.x,pos.y))[0]<1.45:reject.append(('Bed',st,'existing trunk'));continue
  ang=h(st);tr=Matrix.Translation(pos)@Matrix.Rotation(ang,4,'Z');N=42;xy=[];roots=[]
  for i in range(N):
   phi=math.tau*i/N;xx=a*math.cos(phi);yy=b*math.sin(phi);pt=tr@Vector((xx,yy,0));gg=ground(pt)
   if gg is None:break
   xy.append((xx,yy,pt,gg))
  if len(xy)!=N:continue
  groundmin=min(z[3] for z in xy);groundmax=max(z[3] for z in xy);top=groundmax+.32
  if groundmax-groundmin>.45:continue
  minlat=min(clear(np.array([q[2].x,q[2].y,q[2].x,q[2].y])) for q in xy)
  if minlat<10.65:continue
  # Rim quads and top; solid ring, not floating strips. Inner border and soil mesh.
  V=[];F=[];soil=[];fs=[]
  for xx,yy,pt,gg in xy:
   inner=tr@Vector((xx*.93,yy*.89,0));V.extend([(pt.x,pt.y,gg-.04),(pt.x,pt.y,top),(inner.x,inner.y,top),(inner.x,inner.y,top-.07)])
   soil.append((inner.x,inner.y,top-.075))
  for i in range(N):
   a0=4*i;b0=4*((i+1)%N);F.extend([(a0,b0,b0+1,a0+1),(a0+1,b0+1,b0+2,a0+2),(a0+2,b0+2,b0+3,a0+3)])
  B.add('SY_V4_StoneEdge',V,F,True);soil.append((pos.x,pos.y,top-.075));fs=[(N,i,(i+1)%N) for i in range(N)];B.add('SY_LushGround_CC0',soil,fs,True)
  bed=dict(station=st,side_m=lat,length_m=a*2,width_m=b*2,ground_z_min=groundmin,ground_z_max=groundmax,top_z=top,minimum_road_distance_m=minlat,actual_plant_count=0)
  # spatial planting clusters: central source pachira and island hardwood, low leaves,
  # contrasting flower edge and grass; all placed on the actual soil mesh top.
  for k in range(22 if sign>0 else 15):
   theta=R.uniform(0,math.tau);rad=R.uniform(.18,.84);xx=a*rad*math.cos(theta);yy=b*.82*rad*math.sin(theta);root=tr@Vector((xx,yy,0));root.z=top-.05
   if any((root-z).length<.33 for z in roots):continue
   if k<3 and sign>0:
    c=R.choice([q for q in accent if 'pachira' in q.name or 'calathea' in q.name]);want=R.uniform(.75,1.10)
   elif k%3==0:
    c=R.choice(shr);want=R.uniform(.42,.75)
   elif k%3==1:
    c=R.choice(accent);want=R.uniform(.28,.61)
   else:c=R.choice(grass);want=R.uniform(.20,.36)
   lo,hi=bb[c.name];scale=want/max(.05,hi.z-lo.z);rot=R.uniform(0,math.tau)
   if instance(c,root,rot,scale,'GardenLayer',dict(type='actual raised bed soil mesh',top_z=top-.075,root_offset=.025)):
    roots.append(root);bed['actual_plant_count']+=1
  beds.append(bed)
B.finish()
# Real tropical hardwood shade groups on land beyond sidewalk, preserve every existing palm.
for st in range(4755,5160,10):
 for lat in (26.5,34.5,44.0):
  p=P(st+R.randint(-4,4),lat+R.uniform(-2.5,2.5))
  if ek is not None and ek.query((p.x,p.y))[0]<3.8:continue
  g=ground(p)
  if g is None:continue
  p.z=g+.03;c=R.choice(trees if lat<31 else mid);lo,hi=bb[c.name];scale=R.uniform(5.5,9.1)/max(.3,hi.z-lo.z);instance(c,p,R.uniform(0,math.tau),scale,'TropicalShade',dict(type='actual coast land mesh',ground_z=g,root_offset=.03))
# Actual seaside pergola decks and access steps, distinct angled wood geometry.
B=Batch('SY_V6_BeachPergolas');deck_receipts=[]
for st in (4846,5015,5112):
 lat=-24.0;pos=P(st,lat);g=ground(pos)
 if g is None:continue
 tr=Matrix.Translation(pos)@Matrix.Rotation(h(st),4,'Z')
 def loc(x,y,z):v=tr@Vector((x,y,0));v.z=z;return v
 cx,cy=3.8,2.35
 gs=[ground(loc(x,y,0)) for x in (-cx,cx) for y in (-cy,cy)]
 if any(v is None for v in gs):continue
 deck=max(gs)+.40;top=deck+3.05;bottom=min(gs)-.10
 def bx(mat,x,y,z,w,d,H):B.box(mat,*loc(x,y,z),w,d,H,h(st))
 # Real individual wood planks, supporting beams, footings and shade rafters.
 for j in range(16):
  y=-2.25+j*.30;bx('SY_WeatheredWood',0,y,deck,7.6,.285,.15)
 for x in (-3.1,0,3.1):
  bx('SY_WeatheredWood',x,0,deck-.21,.21,4.7,.28)
  for y in (-1.75,1.75):
   gg=ground(loc(x,y,0));assert gg is not None;bx('SY_V4_StoneEdge',x,y,(deck+gg-.12)/2,.35,.35,deck-gg+.12)
 for x in (-3.4,3.4):
  for y in (-2.04,2.04):
   bx('SY_WeatheredWood',x,y,(deck+top)/2,.19,.19,top-deck)
   bx('SY_BrushedMetal',x,y,deck+.16,.27,.27,.28)
 for y in (-2.02,2.02):bx('SY_WeatheredWood',0,y,top,7.7,.23,.24)
 for j in range(19):
  x=-3.6+j*.40;bx('SY_WeatheredWood',x,0,top+.17,.115,4.55,.18)
 # Fine shade battens, one solid sail panel on leeward side, wood bench seating.
 for x in (-2.3,2.3):
  for j in range(5):bx('SY_WeatheredWood',x,-1.72+j*.13,deck+.50,2.15,.105,.075)
  for dx in (-.72,.72):bx('SY_DarkMetal',x+dx,-1.48,deck+.29,.08,.45,.42)
  for j in range(4):bx('SY_WeatheredWood',x,-1.93,deck+.76+j*.13,2.14,.08,.09)
 # Actual land-to-deck access walkway, no steps onto racing roadway. Anchor each segment.
 y0=6.35;y1=2.20
 for j in range(15):
  y=y0+(y1-y0)*j/14;pt=loc(0,y,0);gg=ground(pt)
  if gg is None:continue
  f=j/14;z=(1-f)*(gg+.08)+f*deck;bx('SY_WeatheredWood',0,y,z,1.75,.27,.09)
 # Real cafe seating source within shaded deck; root at deck top.
 c=next(c for c in props if c.name=='RUSH_V8_CafeSet');pt=loc(0,.7,deck+.08);instance(c,pt,h(st)+math.pi/2,1.0,'PergolaCafe',dict(type='actual raised pergola deck',deck_z=deck+.075,root_offset=.005))
 deck_receipts.append(dict(station=st,side_m=lat,ground_corner_z=gs,deck_z=deck,minimum_road_distance_m=min(clear(np.array([loc(x,y,0).x,loc(x,y,0).y,loc(x,y,0).x,loc(x,y,0).y])) for x in (-cx,cx) for y in (-cy,cy))))
B.finish()
# Intermittent rope guard to frame beach path without blocking sea. Anchored to source mesh.
B=Batch('SY_V6_PromenadeRopeRail')
for a,b in ((4778,4828),(4868,4975),(5040,5108)):
 prev=None
 for st in range(a,b+1,3):
  pt=P(st,-17.15);g=ground(pt)
  if g is None:continue
  bot=Vector((pt.x,pt.y,g));top=bot+Vector((0,0,1.04));B.rod('SY_WeatheredWood',bot,top,.075,14)
  B.rod('SY_BrushedMetal',top-Vector((0,0,.05)),top+Vector((0,0,.01)),.085,14)
  if prev:
   for ht in (.46,.80):
    q0=prev+Vector((0,0,ht));q2=bot+Vector((0,0,ht));mid=(q0+q2)/2-Vector((0,0,.15));B.rod('SY_WeatheredWood',q0,mid,.023,9);B.rod('SY_WeatheredWood',mid,q2,.023,9)
  prev=bot
B.finish()
# Before/after source positions exactly match: no road, shore or underlying land geometry changes.
for o in roads:assert hashlib.sha256(coords(o).tobytes()).hexdigest()==road_hash[o.name]
for o in land:assert hashlib.sha256(coords(o).tobytes()).hexdigest()==coast_hash[o.name]
assert beds and deck_receipts and placed
rec=dict(scope='actual coastal garden art refinement, 4770–5141m Sanya; 12km original road/coast retained, non-surveyed',road_sha256=road_hash,coast_geometry_hashes=coast_hash,real_raised_garden_beds=beds,real_pergolas=deck_receipts,actual_source_instances=len(placed),minimum_conservative_road_clearance_m=min(e['clearance_m'] for e in placed),placement_prototypes=sorted(set(e['prototype'] for e in placed)),rejected_placements=reject,water_shader='actual source WaterDepth and geometry waves retained, depth-toned water and physical roughness, no photograph background',sand_shader='actual locked coast sand texture warm tint; original wet/snow masks preserved',art_acceptance='pending visual review; no UE')
(O/'coastal_refinement_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');(O/'garden_placements.json').write_text(json.dumps(placed,indent=2)+'\n');print('SANYA_V6',len(beds),len(deck_receipts),len(placed),len(reject),flush=True)
def camera(name,st,lat,look,looklat,z,lens=32):
 d=bpy.data.cameras.new(name);d.lens=lens;d.clip_end=5000;o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=P(st,lat,z);o.rotation_euler=(P(look,looklat,1.7)-o.location).to_track_quat('-Z','Y').to_euler();return o
camera('SY_V6_GardenWalk',4835,13.5,4865,21.,1.8,35);camera('SY_V6_SeasidePergola',4840,-13.2,4846,-23,1.8,34);camera('SY_V6_GardenDrive',4900,-3,5005,0,2.35,30)
s.camera=bpy.data.objects['SY_V5_GardenDrive'];s.render.resolution_x=1280;s.render.resolution_y=720;s.cycles.samples=28;s.cycles.use_denoising=False;s.render.threads_mode='FIXED';s.render.threads=5
for i in bpy.data.images:
 if i.source=='FILE' and i.users and not i.packed_file:raise RuntimeError(('unpacked image',i.name,i.filepath))
bpy.ops.wm.save_as_mainfile(filepath=str(O/'Sanya_V6_Coastal_Garden_Refined.blend'),compress=True)
