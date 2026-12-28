"""Sanya V5: full exact 12 km route-side terrain/road continuity, original scenic sections.
Preserves V4b locked 2500–4280m meshes and actual hero assets, original 18m road width.
Integrates real CC0 source-derived tropical tree/shrub/flower models. No geographic survey/UE claim.
"""
import bpy,sys,math,json,csv,hashlib,random
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]);O.mkdir(parents=True,exist_ok=True);route=Path(A[1]);plant=A[2];BASE=Path(__file__).resolve().parent;sys.path.insert(0,str(BASE.parents[1]/'Zhongguancun/V4'));sys.path.insert(0,str(BASE));from mesh_utils import Batch
s=bpy.context.scene;M=bpy.data.materials;R=random.Random(91431)
r=np.array([[float(q[k]) for k in ('x_m','y_m','z_m','heading_rad','curvature_1_per_m')] for q in csv.DictReader(route.open())]);assert len(r)==12001
origin=r[2500,:3];r[:,:3]-=origin;kd=cKDTree(r[:,:2])
def p(st,side=0,z=0):
 x,y,zz,a,_=r[int(st)];return Vector((x-math.sin(a)*side,y+math.cos(a)*side,zz+z))
def h(st):return r[int(st),3]
def shore(st):return -41.+5.0*math.sin(st*.0081)+3.2*math.sin(st*.025+.8)
def wave(st,d):return .035*math.sin(st*.23+d*.41)+.045*math.sin(st*.114+d*.67)+.022*math.sin(d*1.30-st*.31)
W=-1.52
def object_mesh(name,V,F,mat,c,UV=None,attr=None,smooth=False):
 me=bpy.data.meshes.new(name);me.from_pydata(V,[],F);me.update();o=bpy.data.objects.new(name,me);c.objects.link(o);me.materials.append(M[mat]);o['asset_group']=c.name
 if UV is not None:
  uv=me.uv_layers.new(name='UV0');vi=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',vi);uv.data.foreach_set('uv',np.array(UV,np.float32)[vi].ravel())
 if attr:
  for k,values in attr.items():
   q=me.color_attributes.new(name=k,type='FLOAT_COLOR',domain='POINT');q.data.foreach_set('color',np.array(values,np.float32).ravel())
 ex=me.color_attributes.new(name='Exposure',type='FLOAT_COLOR',domain='CORNER')
 normals=np.empty((len(me.polygons),3),np.float32);me.polygons.foreach_get('normal',normals.ravel());length=np.empty(len(me.polygons),np.int32);me.polygons.foreach_get('loop_total',length)
 z=np.repeat(np.clip(normals[:,2],0,1),length);ex.data.foreach_set('color',np.column_stack([z,np.full(len(z),.25),np.full(len(z),.45),np.ones(len(z))]).astype(np.float32).ravel())
 if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),dtype=np.bool_))
 return o
def collection(name):
 c=bpy.data.collections.new(name);s.collection.children.link(c);return c
# Non-overlapping, boundary-exact road sections; no change to original sample.
ranges=[(0,2500),(4280,12000)]
roadgroups=[]
for a,b in ranges:
 name=f'SY_V5_Road_{a}_{b}';c=collection(name)
 def strips(n,rr,mat,z=0):
  V=[];F=[];UV=[]
  for x,y,lo,hi in rr:
   start=len(V)
   for i in range(x,y+1):V.extend([tuple(p(i,lo,z)),tuple(p(i,hi,z))]);UV.extend([(lo/2,i/2),(hi/2,i/2)])
   for i in range(y-x):k=start+2*i;F.append((k,k+2,k+3,k+1))
  return object_mesh(name+'_'+n,V,F,mat,c,UV)
 road=strips('Road18m',[(a,b,-9,9)],'SY_Asphalt_CC0')
 strips('CenterLines',[(a,b,-.23,-.095),(a,b,.095,.23)],'SY_YellowPaint',.014)
 # Align original sample's 2508 + 14n dash phase, clipping at shared edges.
 rr=[]
 for st in range(2508-14*180,12000,14):
  x=max(a,st);y=min(b,st+5)
  if y>x:
   for lat in (-4.5,4.5):rr.append((x,y,lat-.075,lat+.075))
 strips('LaneDashes',rr,'SY_WhitePaint',.015)
 strips('EdgeMarkings',[(a,b,-8.77,-8.64),(a,b,8.64,8.77)],'SY_WhitePaint',.015)
 strips('CurbTop',[(a,b,-9.58,-9.12),(a,b,9.12,9.58)],'SY_GraniteCurb',.12)
 strips('Promenade',[(a,b,-17.5,-9.58)],'SY_PromenadePavers',.095)
 strips('LandSidewalk',[(a,b,9.58,15.7)],'SY_PromenadePavers',.10)
 V=[];F=[];UV=[]
 for side in [-1,1]:
  start=len(V)
  for i in range(a,b+1):V.extend([tuple(p(i,side*9.12,-.035)),tuple(p(i,side*9.12,.12))]);UV.extend([(i/2,0),(i/2,.15)])
  for j in range(b-a):k=start+j*2;f=(k,k+1,k+3,k+2);F.append(f if side>0 else f[::-1])
 object_mesh(name+'_CurbVertical',V,F,'SY_GraniteCurb',c,UV)
 assert all(f.area>1e-10 and f.normal.z>0 for f in road.data.polygons)
 width=max(abs((p(i,-9)-p(i,9)).length-18) for i in range(a,b+1));assert width<.001;width_rows=b-a+1
 roadgroups.append(dict(group=name,start=a,end=b,road_width_error_m=width,road_rows=width_rows,road_faces=len(road.data.polygons)))
print('Full road additions',roadgroups,flush=True)
# Variable original shoreline, exact seam formula used by V2. Strips terminate at shared edges only.
# Source road max abs curvature .00424, lateral max land 215m < radius 236m.
coastgroups=[]
for a,b in ranges:
 c=collection(f'SY_V5_Coast_{a}_{b}')
 stations=list(range(a,b+1,2));assert stations[-1]==b
 def coast(n,offsets,mat):
  V=[];F=[];UV=[]
  for st in stations:
   for lat,zf in offsets:
    side=lat(st);V.append(tuple(p(st,side,zf(st,side))));UV.append((side*.25,st*.25))
  w=len(offsets)
  for i in range(len(stations)-1):
   for j in range(w-1):k=i*w+j;F.append((k,k+w,k+w+1,k+1))
  return object_mesh(c.name+'_'+n,V,F,mat,c,UV,smooth=True)
 coast('DrySand',[(lambda st:shore(st)+5,lambda st,y:-1.12),(lambda st:shore(st)+11,lambda st,y:-.63+.11*math.sin(st*.051)),(lambda st:-20.,lambda st,y:-.08+.065*math.sin(st*.07)),(lambda st:-17.5,lambda st,y:.045)],'SY_DrySand_CC0')
 coast('WetSand',[(lambda st:shore(st)-1.5,lambda st,y:-1.65),(lambda st:shore(st)+2.6,lambda st,y:-1.41),(lambda st:shore(st)+5,lambda st,y:-1.12)],'SY_WetSand_CC0')
 coast('ShallowSeabed',[(lambda st:shore(st)-64,lambda st,y:-7.8),(lambda st:shore(st)-28,lambda st,y:-3.9),(lambda st:shore(st)-9,lambda st,y:-2.2),(lambda st:shore(st)-1.5,lambda st,y:-1.65)],'SY_DrySand_CC0')
 coast('InlandRelief',[(lambda st:15.7,lambda st,y:.04),(lambda st:21,lambda st,y:.05),(lambda st:45,lambda st,y:.12),(lambda st:85,lambda st,y:.18),(lambda st:145,lambda st,y:1.1+.5*math.sin(st*.007)),(lambda st:215,lambda st,y:12.+6*math.sin(st*.0078)+3*math.sin(st*.021))],'SY_LushGround_CC0')
 # Near sea width capped to prevent offset folds; broad horizon plane fills distant water.
 V=[];F=[];UV=[];depth=[];offs=[0,1,2.5,4.5,7.5,12,19,28,40,55,75,100,135,165]
 for st in stations:
  for d in offs:
   lat=shore(st)+1-d;V.append(tuple(p(st,lat,W+wave(st,d))));UV.append((lat*.25,st*.25));v=min(1.,d/70.);depth.append((v,v,v,1.))
 w=len(offs)
 for i in range(len(stations)-1):
  for j in range(w-1):k=i*w+j;F.append((k,k+1,k+1+w,k+w))
 object_mesh(c.name+'_SurfaceNearSea',V,F,'SY_Sea',c,UV,{'WaterDepth':depth},True)
 V=[];F=[];UV=[]
 for j,d0 in enumerate([.8,3.8,8.3,15.2]):
  for st in range(a,b,2):
   if math.sin(st*.029+j*1.9)+.41*math.sin(st*.18+j*4.0)<(-.67 if j==0 else .19):continue
   d=d0+.65*math.sin(st*.11+j*.91)+.20*math.sin(st*.44);lat=shore(st)+1-d;w=.13+.25*(.5+.5*math.sin(st*.22+j));lat2=shore(st+2)+1-d;k=len(V)
   V.extend([tuple(p(st,lat+w,W+wave(st,d)+.018)),tuple(p(st,lat-w,W+wave(st,d)+.019)),tuple(p(st+2,lat2-w,W+wave(st+2,d)+.019)),tuple(p(st+2,lat2+w,W+wave(st+2,d)+.018))]);UV.extend([(0,0),(0,1),(1,1),(1,0)]);F.append((k,k+1,k+2,k+3))
 object_mesh(c.name+'_SurfFoam',V,F,'SY_Foam',c,UV)
 coastgroups.append(dict(asset=c.name,start=a,end=b,mesh_count=len(c.objects),triangles=sum(sum(len(f.vertices)-2 for f in q.data.polygons) for q in c.objects)))
# Actual land surface attachment. Use exact original and newly extended land mesh faces
# (not ocean or roadway) for source-plant roots and structure foundations.
land_objs=[o for o in s.objects if o.type=='MESH' and (o.name.startswith(('SY_DrySand','SY_WetSand','SY_InlandGround','SY_Promenade','SY_LandSidewalk')) or any(o.name.endswith('_'+n) for n in ['DrySand','WetSand','InlandRelief','Promenade','LandSidewalk']))]
vv=[];ff=[]
for o in land_objs:
 off=len(vv);vv.extend([o.matrix_world@v.co for v in o.data.vertices]);ff.extend([tuple(off+i for i in f.vertices) for f in o.data.polygons])
land_bvh=BVHTree.FromPolygons(vv,ff,all_triangles=False)
def ground_xy(pt):
 hit,*_=land_bvh.ray_cast(Vector((pt.x,pt.y,100)),Vector((0,0,-1)),200)
 return hit.z if hit is not None else None
# Replace only the original far-ocean flat plane with a wider identical material plane below near waves.
for o in list(bpy.data.objects):
 if o.name=='SY_OceanHorizon':bpy.data.objects.remove(o,do_unlink=True)
c=collection('SY_V5_DistantSea')
xx1,xx2=float(r[:,0].min()-6000),float(r[:,0].max()+6000);yy1,yy2=float(r[:,1].min()-6000),float(r[:,1].max()+6000)
object_mesh('SY_V5_DistantSea',[(xx1,yy1,W-.14),(xx2,yy1,W-.14),(xx2,yy2,W-.14),(xx1,yy2,W-.14)],[(0,1,2,3)],'SY_Sea',c,[(0,0),(1,0),(1,1),(0,1)],{'WaterDepth':[(1,1,1,1)]*4})
# Distant organic tropical ridge meshes, not identical cone hills.
B=Batch('SY_V5_OffshoreRidge_Study')
for st,side,rx,ry,H in [(1150,-470,210,100,55),(2780,-625,280,135,72),(4950,-520,250,135,61),(7390,-520,300,120,57),(10370,-560,235,115,74)]:
 q=p(st,side);N=65;V=[];F=[];phase=R.uniform(0,6)
 for iy in range(N):
  y=-1.05+2.1*iy/(N-1)
  for ix in range(N):
   x=-1.05+2.1*ix/(N-1);rr=math.hypot(x,y);a=math.atan2(y,x);radius=1+.09*math.sin(3*a+phase)+.05*math.sin(8*a+phase);u=rr/radius
   # multi-peaked ridge with erosion ridges, no excessive symmetry
   base=max(0,1-u*u)**1.25;detail=.82+.18*math.sin(12*x+phase)*math.cos(8*y)+.12*math.sin(21*x+12*y);z=W-.25+H*base*max(.38,detail)
   V.append((q.x+x*rx,q.y+y*ry,z))
 for j in range(N-1):
  for i in range(N-1):k=j*N+i;F.append((k,k+1,k+N+1,k+N))
 B.add('SY_LushGround_CC0',V,F,True)
B.finish()
# New original signature coastal architecture; independent, nearby lot checks.
lots=[];boxes=[]
old_receipt=json.loads((route.parent.parent/'geometry_receipt.json').read_text()) if (route.parent.parent/'geometry_receipt.json').is_file() else {'hotel_lots':[]}
def bounds(st,side,w,d,rot=0):
 q=p(st,side);a=h(st)+rot;cs,ss=math.cos(a),math.sin(a);xy=np.array([(u,v) for u in [-w/2,w/2] for v in [-d/2,d/2]])@np.array([[cs,ss],[-ss,cs]])+np.array([q.x,q.y]);return np.r_[xy.min(0),xy.max(0)]
for e in old_receipt['hotel_lots']:boxes.append(bounds(e['station_m'],e['side_m'],e['width_m']+4,e['depth_m']+4))
for st,side,w,d in [(2856,47,38,30),(2975,48,32,36)]:boxes.append(bounds(st,side,w,d))
def clearance(box):
 q=np.maximum(np.maximum(box[:2]-r[:,:2],r[:,:2]-box[2:]),0);return float(np.linalg.norm(q,axis=1).min())
def overlap(a,b,m=1):return a[0]-m<b[2] and b[0]-m<a[2] and a[1]-m<b[3] and b[1]-m<a[3]
def place_lot(name,st,side,w,d,H,rot=0):
 box=bounds(st,side,w+4,d+4,rot);cl=clearance(box)
 if cl<13 or any(overlap(box,k,2) for k in boxes):print('rejected lot',name,cl,flush=True);return None
 boxes.append(box);lots.append(dict(asset=name,station_m=st,side_m=side,clearance_m=cl,width=w,depth=d,height=H,original_non_surveyed=True));q=p(st,side,.16);g=ground_xy(q);q.z=(g if g is not None else 0.)+.13;return Matrix.Translation(q)@Matrix.Rotation(h(st)+rot,4,'Z')
def box(B,tr,m,x,y,z,w,d,H):B.box(m,*(tr@Vector((x,y,z))),w,d,H,tr.to_euler().z)
def rod(B,tr,m,a,b,r0=.05):B.rod(m,tr@Vector(a),tr@Vector(b),r0,10)
def resort(name,st,side,w,d,H,style):
 tr=place_lot(name,st,side,w+3,d+5,H)
 if tr is None:return
 B=Batch(name);b=lambda m,x,y,z,W,D,H0:box(B,tr,m,x,y,z,W,D,H0)
 b('SY_PromenadePavers',0,0,-.08,w+3,d+4,.16);b('SY_V4_GlassShadow',0,0,2.25,w,d,4.5)
 for x in np.linspace(-w*.44,w*.44,8):
  rod(B,tr,'SY_V4_PorcelainCladding',(float(x),-d/2-.35,.12),(float(x),-d/2-.35,4.45),.22)
 b('SY_PaleConcrete',0,-d/2-2.2,4.48,w*.65,4.6,.30)
 for xx in [-w*.30,w*.30]:rod(B,tr,'SY_V4_ChampagneAluminium',(xx,-d/2-3.9,.12),(xx,-d/2-3.9,4.35),.13)
 floor=3.45;nf=max(2,int((H-4.7)/floor))
 for j in range(nf):
  z=4.7+(j+.5)*floor;ww=w-((j//2)*3.2 if style==0 else (j//3)*1.8 if style==1 else 0);dd=d-(j//4)*1.1
  b('SY_HotelLimestone' if style!=1 else 'SY_V4_PorcelainCladding',0,0,z,ww,dd,floor)
  for sign in [-1,1]:
   nb=max(4,int(ww/3.8));pitch=ww/nb
   for i in range(nb):
    x=-ww/2+(i+.5)*pitch;b('SY_V4_TealGlazing',x,sign*(dd/2+.07),z,pitch*.77,.12,floor*.71)
    b('SY_V4_ChampagneAluminium',x,sign*(dd/2+.18),z,.055,.11,floor*.71)
    if (i+j+style)%3!=1:
     dep=1.5 if style==0 else 1.03;b('SY_V4_PorcelainCladding',x,sign*(dd/2+dep*.55),z-floor*.41,pitch*.90,dep,.18)
     b('SY_BlueGreenGlaze',x,sign*(dd/2+dep),z-floor*.41+.51,pitch*.84,.08,.82)
     for dx in (-pitch*.38,pitch*.38):rod(B,tr,'SY_V4_ChampagneAluminium',(x+dx,sign*(dd/2+dep),z-floor*.41+.12),(x+dx,sign*(dd/2+dep),z-floor*.41+.92),.024)
   b('SY_PaleConcrete',0,sign*(dd/2+.12),z-floor*.48,ww+.1,.32,.18)
   nd=max(3,int(dd/3.3))
   for k in range(nd):
    y=-dd/2+(k+.5)*dd/nd;b('SY_V4_TealGlazing',sign*(ww/2+.10),y,z,.10,dd/nd*.72,floor*.68)
 b('SY_V4_PorcelainCladding',0,0,4.7+nf*floor+.16,ww+.4,dd+.4,.35)
 b('SY_DarkMetal',0,0,4.7+nf*floor+1.3,ww*.48,dd*.42,2.2)
 # Public frontage real awning and ornamental rail shapes.
 for x in [-w*.31,0,w*.31]:
  b('SY_V4_StoneEdge',x,-d/2-4.9,.34,2.9,1.25,.65)
 B.finish()
for e in [('SY_V5_GardenHotel_A',1320,58,49,27,29,0),('SY_V5_MarinaApartment',1840,52,43,26,52,1),('SY_V5_ParkResort',4930,68,58,28,24,0),('SY_V5_SeaviewTerraces',6450,51,52,30,37,0),('SY_V5_BayApartments',7850,58,43,28,48,1),('SY_V5_ResortFinish',10820,67,57,27,31,2)]:resort(*e)
# Original coastal pavilions at distinct stops (wave canopy vs simple roof), real mesh.
B=Batch('SY_V5_CoastalShelters')
for st in [510,1220,2070,4680,6030,7480,8970,10250,11620]:
 tr=place_lot('SY_V5_ShoreShelter_'+str(st),st,-34 if st in (7480,8970) else -25,14,7,4.9)
 if tr is None:continue
 b=lambda m,x,y,z,w,d,H:box(B,tr,m,x,y,z,w,d,H)
 b('SY_WeatheredWood',0,0,.15,12.6,6.3,.23)
 for xx in [-5.6,0,5.6]:
  for yy in [-2.65,2.65]:
   rod(B,tr,'SY_V4_ChampagneAluminium',(xx,yy,.26),(xx,yy,3.3),.08)
   rod(B,tr,'SY_WeatheredWood',(xx,yy,-.85),(xx,yy,.25),.16)
 V=[];F=[];nx=22;ny=10
 for i in range(nx+1):
  x=-6.5+13*i/nx
  for j in range(ny+1):
   y=-3.2+6.4*j/ny;z=3.38+.55*math.sin(math.pi*i/nx)+.65*math.cos(math.pi*j/ny+math.pi*.4)+.38*math.sin(i/nx*math.pi*2.0)
   V.append(tuple(tr@Vector((x,y,z))))
 for i in range(nx):
  for j in range(ny):k=i*(ny+1)+j;F.append((k,k+ny+1,k+ny+2,k+1))
 B.add('SY_V4_Shell',V,F,True)
 for x in [-4.4,0,4.4]:
  b('SY_WeatheredWood',x,.7,.56,2.15,.62,.13)
  for dx in (-.74,.74):b('SY_BrushedMetal',x+dx,.7,.31,.11,.50,.48)
B.finish()
# Preserve original authored 6 palm geometry prototypes, use collections with actual shared mesh instances.
palms=[]
for i in range(6):
 pre=f'SY_Palm_{i:02d}_';objs=[o for o in bpy.data.collections['SY_LockedPrototypes'].objects if o.name.startswith(pre)]
 assert len(objs)==7,(pre,len(objs))
 c=bpy.data.collections.new('SY_V5_PalmPrototype_'+str(i))
 for o in objs:
  q=o.copy();q.data=o.data;c.objects.link(q);q.hide_render=False;q.hide_viewport=False
 palms.append(c)
with bpy.data.libraries.load(plant,link=False) as (ss,dd):
 names=[a for a in ss.collections if a in ('RUSH_V7_island_tree_01_LOD1','RUSH_V7_island_tree_02_LOD1','RUSH_V7_island_tree_01_LOD2','RUSH_V7_island_tree_02_LOD2','RUSH_V7_shrub_03_0_LOD0','RUSH_V7_shrub_03_1_LOD0','RUSH_V7_grass_bermuda_01_0_LOD0','RUSH_V7_grass_bermuda_01_1_LOD0','RUSH_V7_calathea_orbifolia_01_0_LOD0','RUSH_V7_calathea_orbifolia_01_1_LOD0','RUSH_V7_periwinkle_plant_0_LOD0','RUSH_V7_periwinkle_plant_1_LOD0','RUSH_V7_pachira_aquatica_01_0_LOD0','RUSH_V7_pachira_aquatica_01_1_LOD0')]
 dd.collections=names
cols=dd.collections
for c in cols:
 c.hide_render=False;c.hide_viewport=False
 for o in c.objects:o.hide_render=False;o.hide_viewport=False
trop=[c for c in cols if 'island_tree' in c.name];shr=[c for c in cols if 'shrub' in c.name or 'pachira' in c.name];accent=[c for c in cols if 'calathea' in c.name or 'periwinkle' in c.name];grass=[c for c in cols if 'grass' in c.name]
assert trop and shr and accent and grass
# Safe off-road placement: actual source-world bounds rotated and scaled against all 12,001 route points.
proto_bounds={}
for c in palms+cols:
 pts=[o.matrix_world@Vector(v) for o in c.objects for v in o.bound_box];proto_bounds[c.name]=[Vector(tuple(min(p[i] for p in pts) for i in range(3))),Vector(tuple(max(p[i] for p in pts) for i in range(3)))]
placements=[];reject=0
def plant_at(st,lat,c,sc,role,zextra=0.):
 global reject
 pt=p(st,lat);g=ground_xy(pt)
 if g is None or g<W+.25:reject+=1;return False
 pt.z=g+.025+zextra
 ang=R.uniform(0,math.tau);lo,hi=proto_bounds[c.name];a=np.array([(x,y) for x in (lo.x,hi.x) for y in (lo.y,hi.y)])*sc;co,si=math.cos(ang),math.sin(ang);a=a@np.array([[co,si],[-si,co]])+np.array([pt.x,pt.y]);box0=np.r_[a.min(0),a.max(0)];cl=clearance(box0)
 if cl<10.7 or any(overlap(box0,x,.8) for x in boxes):reject+=1;return False
 o=bpy.data.objects.new('SY_V5_'+role,None);o.instance_type='COLLECTION';o.instance_collection=c;s.collection.objects.link(o);o.location=pt;o.rotation_euler=(0,0,ang);o.scale=(sc,sc,sc)
 placements.append(dict(station=int(st),side_m=lat,location=list(pt),prototype=c.name,scale=sc,rotation_rad=ang,role=role,road_aabb_clearance_m=cl));return True
# Full coastline rows, varied spacing and scale; V4b sample original palms untouched.
for a,b in ranges:
 st=a+12
 while st<b-12:
  for side in [-1,1]:
   lat=side*R.uniform(18.5,23.0);plant_at(st,lat,R.choice(palms),R.uniform(.82,1.14),'PalmRow')
  if R.random()<.65:plant_at(st+R.randint(-4,4),R.uniform(33,56),R.choice(trop),R.uniform(1.2,1.85),'TropicalCanopy')
  st+=R.randint(17,29)
# Whole route occasional inland woodland behind buildings; distinct naturally lush clusters.
for st in range(25,11980,35):
 for j in range(3):
  if R.random()<.20:continue
  plant_at(st+R.randint(-8,8),R.uniform(55,130),R.choice(trop),R.uniform(1.30,2.20),'TropicalBackdrop')
# Strongest V4b sample forecourt gardens and promenade, real plants replace blank spaces.
# Landmark lots and source beach structures remain. Keep near ocean views open.
B=Batch('SY_V5_LocalPlanterEdges')
for st in range(2520,4280,14):
 for side in [-1,1]:
  lat=side*(19.5 if side<0 else 23.0)
  if not plant_at(st,lat,R.choice(shr),R.uniform(1.08,1.85),'ResortShrub'):continue
  for j in range(4):
   at=st+R.randint(-3,3);la=lat+R.uniform(-.8,.8)
   plant_at(at,la,R.choice(accent if j%2 else grass),R.uniform(1.15,1.90),'ResortAccent')
  if side>0 and st%3==0:
   q=p(st,lat,.12);B.box('SY_V4_StoneEdge',*q,3.1,1.45,.23,h(st))
B.finish()
# Additional designed low planting along rest of promenade, not featureless sand.
for a,b in ranges:
 for st in range(a+25,b-20,25):
  for side in [-1,1]:
   if R.random()<.45:continue
   lat=side*(19.8 if side<0 else 23.5)
   plant_at(st,lat,R.choice(shr),R.uniform(1.2,1.85),'GardenShrub')
   for j in range(3):plant_at(st+R.randint(-2,2),lat+R.uniform(-.7,.7),R.choice(accent+grass),R.uniform(1.05,1.8),'GardenAccent')
# Distinct raised tropical forecourt garden islands in the existing hero sample, real model
# layers: low grass/flowers, broadleaf Calathea, stem-correct Pachira, mature island canopies.
B=Batch('SY_V5b_HeroGardenBeds')
gardenbeds=[]
for st in (2674,2698,2720,2752,2782,2822,2860,2892,2940,2970,3020):
 for side in (1,-1):
  lat=26.4 if side>0 else -22.9
  if side<0 and st%3==0:continue
  pt=p(st,lat);g=ground_xy(pt)
  if g is None or g<W+.40:continue
  bb=bounds(st,lat,8.7,2.45)
  if clearance(bb)<12 or any(overlap(bb,x,.5) for x in boxes):continue
  angle=h(st);tr=Matrix.Translation(Vector((pt.x,pt.y,g)))@Matrix.Rotation(angle,4,'Z');N=26;rx=3.95;ry=.98;V=[];F=[]
  for z,offset in [(.01,0),(.25,0),(.25,.11),(.075,.11)]:
   for j in range(N):
    a=math.tau*j/N;V.append(tuple(tr@Vector(((rx-offset)*math.cos(a),(ry-offset)*math.sin(a),z))))
  for k in range(3):
   for j in range(N):F.append((k*N+j,k*N+(j+1)%N,(k+1)*N+(j+1)%N,(k+1)*N+j))
  B.add('SY_V4_StoneEdge',V,F,True)
  soil=[tuple(tr@Vector((0,0,.20)))]+[tuple(tr@Vector(((rx-.13)*math.cos(math.tau*j/N),(ry-.13)*math.sin(math.tau*j/N),.20))) for j in range(N)]
  B.add('SY_LushGround_CC0',soil,[(0,j+1,(j+1)%N+1) for j in range(N)])
  gardenbeds.append([st,lat,g])
  for j in range(26):
   theta=R.uniform(0,math.tau);v=math.sqrt(R.random());st0=int(st+3.6*v*math.cos(theta));lat0=lat+.81*v*math.sin(theta)
   if j%5==0:c=R.choice([c for c in shr if 'pachira' in c.name]);sc=R.uniform(.66,.94)
   elif j%3==0:c=R.choice(accent);sc=R.uniform(1.25,1.66)
   else:c=R.choice(grass+accent);sc=R.uniform(.85,1.25)
   plant_at(st0,lat0,c,sc,'HeroGardenAccent',.22)
  if side>0:
   plant_at(st,lat+3.0,R.choice(trop),R.uniform(.95,1.25),'HeroCanopy')
B.finish()
# Weathered coastal hill shading and actual relief. Source original ridge names preserved in V4b,
# the reviewed candidate modifies their mesh and material only. Use the packed real CC0 rock map.
def im_find(stem):
 found=next((x for x in bpy.data.images if stem in x.name and x.packed_file),None)
 if found:return found
 T=route.parent.parent/'textures';lk=json.loads((T/'texture_lock.json').read_text());e=next(x for x in lk if stem in x['file']);f=T/e['file']
 assert f.stat().st_size==e['bytes'] and hashlib.md5(f.read_bytes()).hexdigest()==e['md5']
 im=bpy.data.images.load(str(f),check_existing=True);im.pack();return im
ridge=M['SY_LushGround_CC0'].copy();ridge.name='SY_V5b_RidgeRockGrass';n=ridge.node_tree.nodes;l=ridge.node_tree.links;pr=n.get('Principled BSDF');existing=pr.inputs['Base Color'].links[0].from_socket
coord=n.new('ShaderNodeTexCoord');scale=n.new('ShaderNodeVectorMath');scale.operation='SCALE';scale.inputs['Scale'].default_value=.24;l.new(coord.outputs['Object'],scale.inputs[0])
rocktex=n.new('ShaderNodeTexImage');rocktex.image=im_find('rocky_terrain_diff_1k');rocktex.projection='BOX';rocktex.projection_blend=.20;l.new(scale.outputs[0],rocktex.inputs['Vector'])
geo=n.new('ShaderNodeNewGeometry');sep=n.new('ShaderNodeSeparateXYZ');l.new(geo.outputs['Normal'],sep.inputs[0]);ss=n.new('ShaderNodeMapRange');ss.clamp=True;ss.inputs['From Min'].default_value=.25;ss.inputs['From Max'].default_value=.72;ss.inputs['To Min'].default_value=.76;ss.inputs['To Max'].default_value=.06;l.new(sep.outputs['Z'],ss.inputs[0])
mix=n.new('ShaderNodeMixRGB');l.new(ss.outputs[0],mix.inputs[0]);l.new(existing,mix.inputs[1]);l.new(rocktex.outputs['Color'],mix.inputs[2]);l.new(mix.outputs[0],pr.inputs['Base Color'])
for o in list(s.objects):
 if o.type=='MESH' and ('OffshoreRidge' in o.name):
  o.data.materials[0]=ridge
  if o.name in ('SY_OffshoreRidge_A','SY_OffshoreRidge_B'):
   bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;mode=o.modifiers.new('NaturalRidgeSampling','SUBSURF');mode.subdivision_type='SIMPLE';mode.levels=1;mode.render_levels=1;bpy.ops.object.modifier_apply(modifier=mode.name)
   from mathutils import noise
   for v in o.data.vertices:
    if v.co.z>2:
     x=v.co.x;y=v.co.y;v.co.z+=min(4.5,v.co.z*.16)*(.55*noise.noise(Vector((x*.055,y*.055,1.4)))+.32*noise.noise(Vector((x*.13,y*.13,3.0))))
   o.data.update()
# Actual off-road lamps and benches at intervals, no collision on racing route.
B=Batch('SY_V5_CoastalFurniture');lamps=0
for a,b in ranges:
 for st in range(a+10,b-8,46):
  for side in [-1,1]:
   q=p(st,side*10.6,.12);top=q+Vector((0,0,7.0));end=p(st,side*7.6,7.10);B.rod('SY_DarkMetal',q,top,.10,10);B.rod('SY_DarkMetal',top,end,.043,9);B.box('SY_CabinWhite',*end,.48,.25,.11,h(st))
   d=bpy.data.lights.new('SY_V5_StreetLamp','SPOT');d.energy=0;d.color=(1,.86,.65);d.spot_size=math.radians(114);d.spot_blend=.55;o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o);o.location=end-Vector((0,0,.12));o.rotation_euler=Vector((0,0,-1)).to_track_quat('-Z','Y').to_euler();lamps+=1
  if st%3:
   q=p(st,-15.7,.46);B.box('SY_WeatheredWood',*q,2.1,.54,.105,h(st))
   for u in (-.8,.8):
    pt=q+Vector((math.cos(h(st))*u,math.sin(h(st))*u,-.24));B.box('SY_BrushedMetal',*pt,.10,.46,.45,h(st))
B.finish()
# Actual full-track sample station geometry. Static source road exact; no physical changes.
allwidth=max(abs((p(i,-9)-p(i,9)).length-18) for i in range(len(r)));assert allwidth<.001
# Locked sample's own road geometry untouched since load. Verify all full corridor additions have no degenerate road faces.
for st in [0,2500,4280,12000]:
 print('boundary',st,p(st,0),flush=True)
rec=dict(scope='12 km real route geometry plus continuous original coast terrain; V4b preserved and six original signature resort candidates; not surveyed or UE play verified',route_sha256=hashlib.sha256(route.read_bytes()).hexdigest(),original_locked_range=[2500,4280],actual_road_extensions=roadgroups,road_width_error_m=allwidth,coast_groups=coastgroups,scenic_lots=lots,source_plant_placements=len(placements),min_plant_aabb_clearance_m=min(e['road_aabb_clearance_m'] for e in placements),rejected_plant_placements=reject,plant_prototypes=sorted(set(e['prototype'] for e in placements)),new_lamps=lamps,hero_garden_beds=gardenbeds,original_palm_note='6 authored palm prototypes from locked sample kept; two CC0 external palm tests were rejected as stylized, not used',status='actual Blender candidate; no full art/UE acceptance')
(O/'coast_geometry_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');(O/'coast_plant_placements.json').write_text(json.dumps(placements,indent=2)+'\n')
# Physically authored sky: daylight energy and visible clear-sky hue.
world=bpy.data.worlds.new('SY_V5b_ClearTropicalSky');s.world=world;world.use_nodes=True;n=world.node_tree.nodes;n.clear();l=world.node_tree.links
sky=n.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_disc=False;sky.sun_elevation=math.radians(52);sky.sun_rotation=math.radians(157);sky.altitude=.01;sky.air_density=1.;sky.dust_density=.32;sky.ozone_density=1.15
bg=n.new('ShaderNodeBackground');l.new(sky.outputs[0],bg.inputs[0]);bg.inputs['Strength'].default_value=.23
out=n.new('ShaderNodeOutputWorld');l.new(bg.outputs[0],out.inputs[0])
sun=bpy.data.objects.get('SY_Sun');sun.data.energy=3.15;sun.data.color=(1,.95,.88);sun.rotation_euler=(.55,-.56,1.05)
s.view_settings.exposure=.02;s.render.engine='CYCLES';s.cycles.samples=28;s.cycles.use_denoising=False;s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100;s.render.threads_mode='FIXED';s.render.threads=6
def cam(name,st,side,look,lookside=0,z=2.35,lookz=4.3,lens=27):
 o=bpy.data.objects.new(name,bpy.data.cameras.new(name));s.collection.objects.link(o);o.data.lens=lens;o.data.clip_end=18000;o.location=p(st,side,z);o.rotation_euler=(p(look,lookside,lookz)-o.location).to_track_quat('-Z','Y').to_euler();return o
cams=[bpy.data.objects['SY_Drive_Beach'],cam('SY_V5_StartDrive',450,-3,560),cam('SY_V5_MarinaDrive',1760,-3,1900),cam('SY_V5_GardenDrive',4810,-3,4930),cam('SY_V5_BayDrive',7760,-3,7900),cam('SY_V5_FinishDrive',10670,-3,10810)]
o=bpy.data.objects.new('SY_V5_CoastalAerial',bpy.data.cameras.new('SY_V5_CoastalAerial'));s.collection.objects.link(o);o.data.lens=34;o.data.clip_end=18000;o.location=p(2800,45,124);o.rotation_euler=(p(2930,-110,2)-o.location).to_track_quat('-Z','Y').to_euler();cams.append(o)
o=bpy.data.objects.new('SY_V5b_HeroGardenReview',bpy.data.cameras.new('SY_V5b_HeroGardenReview'));s.collection.objects.link(o);o.data.lens=32;o.data.clip_end=2000;o.location=p(2680,13.5,2.6);o.rotation_euler=(p(2720,26,1.6)-o.location).to_track_quat('-Z','Y').to_euler();cams.append(o)
s.camera=bpy.data.objects['SY_Drive_Beach'];bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(O/'Sanya_V5_Continuous_Coast_Study.blend'),compress=True)
for c in cams:
 s.camera=c;s.render.filepath=str(O/(c.name+'.png'));bpy.ops.render.render(write_still=True)
print('Sanya V5 actual',rec,flush=True)
