"""MF V6: real 9.6km route extension and grade-aware mountain terrain.
Original locked 800–1900m and V5b close asset sample retained; other road sections are exact authored track CSV.
Not surveyed terrain; original mesh, real CC0 plant assets and authored village structures, no UE gameplay changes.
"""
import bpy,sys,json,csv,math,random,hashlib
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]);O.mkdir(parents=True,exist_ok=True);route=Path(A[1]);plant=A[2];impostors=A[3]
sys.path.insert(0,str(Path(__file__).resolve().parent));from mesh_utils import Batch
s=bpy.context.scene;M=bpy.data.materials;R=random.Random(513779)
r=np.array([[float(q[k]) for k in ('x_m','y_m','z_m','heading_rad','curvature_1_per_m')] for q in csv.DictReader(route.open())]);assert len(r)==9601
org=r[800,:3].copy();r[:,:3]-=org;kd=cKDTree(r[:,:2])
def P(st,side=0,z=0):
 x,y,zz,a,_=r[int(st)];return Vector((x-math.sin(a)*side,y+math.cos(a)*side,zz+z))
def h(st):return float(r[int(st),3])
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def coll(name):
 c=bpy.data.collections.new(name);s.collection.children.link(c);return c
def meshob(name,V,F,mat,c,uv=None,attrs=None,smooth_shading=False):
 me=bpy.data.meshes.new(name);me.from_pydata(V,[],F);me.update();o=bpy.data.objects.new(name,me);c.objects.link(o);me.materials.append(M[mat]);o['asset_group']=c.name
 if uv is not None:
  u=me.uv_layers.new(name='UV0');ids=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',ids);u.data.foreach_set('uv',np.array(uv,np.float32)[ids].ravel())
 if attrs:
  for k,x in attrs.items():
   q=me.color_attributes.new(name=k,type='FLOAT_COLOR',domain='POINT');q.data.foreach_set('color',np.array(x,np.float32).ravel())
 normals=np.empty((len(me.polygons),3),np.float32);me.polygons.foreach_get('normal',normals.ravel());ln=np.empty(len(me.polygons),np.int32);me.polygons.foreach_get('loop_total',ln)
 z=np.repeat(np.clip(normals[:,2],0,1),ln);a=me.color_attributes.new(name='Exposure',type='FLOAT_COLOR',domain='CORNER');a.data.foreach_set('color',np.column_stack([z,np.full(len(z),.28),np.full(len(z),.42),np.ones(len(z))]).astype(np.float32).ravel())
 if smooth_shading:me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),dtype=np.bool_))
 return o
# Old sample's distant mountain shells were meant for an isolated 1.1km stage.
# Full-route extension occupies their original coordinates. Remove only these old
# background shells from this derived candidate, never the original V5b source.
legacy_shells=[o.name for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('MF_Far')]
for name in legacy_shells:bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
# Whole road extension at original 11.6m width. Actual locked sample stays unchanged.
ranges=[(0,800),(1900,9600)];roads=[]
for a,b in ranges:
 c=coll(f'MF_V6_Road_{a}_{b}')
 def strips(n,rr,mat,z=0):
  V=[];F=[];UV=[]
  for st0,st1,lo,hi in rr:
   ix=len(V)
   for i in range(st0,st1+1):V.extend([tuple(P(i,lo,z)),tuple(P(i,hi,z))]);UV.extend([(lo/2,i/2),(hi/2,i/2)])
   for j in range(st1-st0):q=ix+j*2;F.append((q,q+2,q+3,q+1))
  return meshob(c.name+'_'+n,V,F,mat,c,UV)
 o=strips('Road_11p6m',[(a,b,-5.8,5.8)],'MF_Asphalt_CC0')
 strips('Center',[(a,b,-.18,-.065),(a,b,.065,.18)],'MF_YellowPaint',.014)
 strips('Edges',[(a,b,-5.62,-5.50),(a,b,5.50,5.62)],'MF_WhitePaint',.015)
 strips('Shoulder',[(a,b,-6.55,-5.8),(a,b,5.8,6.55)],'MF_Gravel_CC0',-.035)
 assert all(q.area>1e-10 and q.normal.z>0 for q in o.data.polygons)
 roads.append(dict(group=c.name,start=a,end=b,rows=b-a+1,road_faces=len(o.data.polygons),maximum_width_error_m=max(abs((P(i,-5.8)-P(i,5.8)).length-11.6) for i in range(a,b+1))))
print('Road additions',roads,flush=True)
# Full mountain terrain with contour-aware ridges and valleys: smooth nearest-track grade,
# asymmetrical rock cut on one side, lower valley on the other; real geometry not pasted texture.
spacing=6.;xmin=int(math.floor((r[:,0].min()-340)/spacing)*spacing);xmax=int(math.ceil((r[:,0].max()+340)/spacing)*spacing);ymin=int(math.floor((r[:,1].min()-340)/spacing)*spacing);ymax=int(math.ceil((r[:,1].max()+340)/spacing)*spacing)
xs=np.arange(xmin,xmax+spacing,spacing);ys=np.arange(ymin,ymax+spacing,spacing);X,Y=np.meshgrid(xs,ys);xy=np.column_stack([X.ravel(),Y.ravel()]);dist,ix=kd.query(xy,workers=4);st=ix.astype(float);rz=r[ix,2];tang=r[ix,3];vrel=xy-r[ix,:2];side=-np.sin(tang)*vrel[:,0]+np.cos(tang)*vrel[:,1]
# Ascending slope direction differs by planned sections; not true land survey.
up=(.66+.24*np.sin(st*.0042)+.10*np.sin(st*.013))*np.tanh(side/16.)*(.70+.30*np.cos(st*.0023))
up*=np.where(np.sin(st*.0019+.42)>.0,1.,-1.)
edge=np.maximum(dist-11.,0);near_rise=up*edge*(.78/(1+edge/60));macro=(18*np.sin(xy[:,0]*.014)*np.cos(xy[:,1]*.012)+11*np.sin(xy[:,1]*.023+xy[:,0]*.009)+8*np.cos(xy[:,0]*.035+xy[:,1]*.016))
ridge=(45+24*np.sin(xy[:,0]*.0065+.7)+15*np.cos(xy[:,1]*.0088))*smooth(55,210,dist)
Z=rz-.97+near_rise+smooth(22,100,dist)*macro+ridge
# Keep terrain well below the existing carriageway independent of side-slope or grade.
Z=np.where(dist<14.0,np.minimum(Z,rz-.90),Z)
# Original sample terrain tiles remain visually dominant. Lower only NEW coarse terrain near those sample coordinates.
natural_z=Z.copy();samplemask=smooth(630,800,st)*(1-smooth(1900,2070,st));Z-=samplemask*(15+28*smooth(12,100,dist))
vertices=np.column_stack([xy,Z]).astype(np.float32);nx=len(xs);ny=len(ys);iy,ix0=np.meshgrid(np.arange(ny-1),np.arange(nx-1),indexing='ij');j=(iy*nx+ix0).ravel();faces=np.column_stack([j,j+1,j+nx+1,j+nx])
# Physically exposed cut-bank mask, actual grass/rock PBR inherited from verified V5b material.
rock=smooth(11,13,dist)*(1-smooth(19,30,dist))*smooth(.1,.45,up);green=np.clip(smooth(13,28,dist)*(.82+.14*np.sin(xy[:,0]*.04)*np.cos(xy[:,1]*.037))*(1-.55*rock),.06,1)
cover=np.column_stack([green,rock,np.ones_like(green),np.ones_like(green)])
terrain=meshob('MF_V6_MountainTerrain',vertices.tolist(),faces.tolist(),'MF_TerrainBlend',coll('MF_V6_MountainTerrain'),(xy/2.0).tolist(),{'ForestCover':cover},True)
# Old locked sample terrain remains exactly unchanged over the original road interval.
# Peripheral vertices only, where the extension passes behind former sample scene, are locally excavated
# if above the new carriageway. Never modify original sample interval 800–1900m itself.
oldterrain=[o for o in bpy.data.collections['MF_LockedStatic'].objects if o.name.startswith('MF_Terrain_')]
changes=0;maxlower=0
for o in oldterrain:
 m=o.data;data=np.empty((len(m.vertices),3),np.float32);m.vertices.foreach_get('co',data.ravel());d,k=kd.query(data[:,:2]);outside=(k<800)|(k>1900)
 # Peripheral terrain feathered into broad new mountain slope. Strong cut near actual road,
 # gradual blend beyond 18m; original sample interval remains unchanged.
 ax=np.clip((data[:,0]-xmin)/spacing,0,nx-1.001);ay=np.clip((data[:,1]-ymin)/spacing,0,ny-1.001);ii=ax.astype(int);jj=ay.astype(int);u=ax-ii;v=ay-jj;g0=natural_z.reshape(ny,nx);base0=(1-u)*(1-v)*g0[jj,ii]+u*(1-v)*g0[jj,ii+1]+(1-u)*v*g0[jj+1,ii]+u*v*g0[jj+1,ii+1]
 away=np.where(k<800,800-k,k-1900);blend=np.maximum(smooth(0,35,away),1-smooth(8,14,d))
 feather=np.maximum(0,data[:,2]-(base0-0.35))*blend
 hard=np.maximum(0,data[:,2]-(r[k,2]-.55))*(1-smooth(8,13,d))
 lower=np.where(outside,np.maximum(feather,hard),0);sel=lower>1e-5
 if sel.any():data[sel,2]-=lower[sel];changes+=int(sel.sum());maxlower=max(maxlower,float(lower[sel].max()));m.vertices.foreach_set('co',data.ravel());m.update()
# Real BVH checks against actual new mesh AND original adjusted terrain; highest hit wins.
bvh=BVHTree.FromPolygons([Vector(v) for v in vertices],faces.tolist(),all_triangles=False)
old_tiles=[]
for o in oldterrain:
 vv=[v.co.copy() for v in o.data.vertices];bb=[min(v[i] for v in vv) for i in (0,1)]+[max(v[i] for v in vv) for i in (0,1)]
 old_tiles.append((bb,BVHTree.FromPolygons(vv,[tuple(p.vertices) for p in o.data.polygons],all_triangles=False)))
def ground(pt):
 origin=Vector((pt.x,pt.y,1800));hits=[];hit,*_=bvh.ray_cast(origin,Vector((0,0,-1)),3600)
 if hit is not None:hits.append(hit.z)
 for bb,b0 in old_tiles:
  if bb[0]-.01<=pt.x<=bb[2]+.01 and bb[1]-.01<=pt.y<=bb[3]+.01:
   h0,*_=b0.ray_cast(origin,Vector((0,0,-1)),3600)
   if h0 is not None:hits.append(h0.z)
 return max(hits) if hits else None
rawmin=999.;miss=[];fails=[]
for i in range(len(r)):
 for dd in (-5.79,-2.9,0,2.9,5.79):
  q=P(i,dd);z=ground(q)
  if z is None:miss.append((i,dd));continue
  gap=q.z-z;rawmin=min(rawmin,gap)
  if gap<.08:fails.append((i,dd,gap))
assert not miss,(len(miss),miss[:10])
assert not fails,(len(fails),fails[:30],rawmin)
print('actual terrain rays',len(r)*5,'gap',rawmin,'old peripheral lowered',changes,maxlower,flush=True)
# Real edge closure joins newly cut slope and shoulder, no floating rock patches.
B=Batch('MF_V6_RoadsideCutAndSupports')
for a,b in ranges:
 for sign in [-1,1]:
  v=[];f=[]
  for st0 in range(a,b+1):
   q=P(st0,sign*6.50,-.06);g=ground(q);z=min(q.z-.035,g if g is not None else q.z-.60);v.extend([tuple(q),tuple(Vector((q.x,q.y,z)))])
  for j in range(b-a):k=j*2;f.append((k,k+1,k+3,k+2) if sign>0 else (k+2,k+3,k+1,k))
  B.add('MF_Cut_Rock_CC0',v,f)
B.finish()
# Authentic guardrail W-section geometry, steel posts, reflective chevrons. Lane remains unchanged.
B=Batch('MF_V6_Guardrail')
for a,b in ranges:
 for sign in [-1,1]:
  v=[];f=[];stations=list(range(a,b+1,2))
  if stations[-1]!=b:stations.append(b)
  for st0 in stations:
   for offset,z in [(0,.42),(.09,.48),(.09,.57),(-.035,.65),(.09,.73),(.09,.81),(0,.87)]:
    v.append(tuple(P(st0,sign*(6.69+offset),z)))
  n=7
  for j in range(len(stations)-1):
   for k in range(n-1):
    q=j*n+k;f.append((q,q+1,q+n+1,q+n) if sign>0 else (q+n,q+n+1,q+1,q))
  B.add('MF_Galvanized',v,f)
  for st0 in range(a+2,b,4):
   q=P(st0,sign*6.80);B.box('MF_Galvanized',q.x,q.y,q.z+.31,.15,.21,.75,h(st0))
   if st0%20<5:
    q2=P(st0,sign*6.64,.72);B.box('MF_RedReflector',*q2,.16,.10,.12,h(st0))
B.finish()
# Original rural village/viewpoint structures: small courtyard lots with traceable road clearance.
boxes=[];lots=[]
def boxclear(b):
 q=np.maximum(np.maximum(b[:2]-r[:,:2],r[:,:2]-b[2:]),0);return float(np.linalg.norm(q,axis=1).min())
def lot(st,side,w,d,name):
 q=P(st,side);g=ground(q);a=h(st)+(math.pi if side<0 else 0);cs,ss=math.cos(a),math.sin(a)
 pts=np.array([(x,y) for x in (-w/2-1,w/2+1) for y in (-d/2-1,d/2+1)])@np.array([[cs,ss],[-ss,cs]])+np.array([q.x,q.y]);box=np.r_[pts.min(0),pts.max(0)];cl=boxclear(box)
 if cl<8.4 or any(box[0]<a[2]+1 and a[0]-1<box[2] and box[1]<a[3]+1 and a[1]-1<box[3] for a in boxes):return None
 boxes.append(box);q.z=g+.35;lots.append(dict(asset=name,station_m=st,side_m=side,road_clearance_m=cl,world_bounds=box.tolist(),base_height_m=q.z,non_surveyed=True));return Matrix.Translation(q)@Matrix.Rotation(a,4,'Z')
for base,side,name in [(300,18,'MF_V6_FoothillVillage'),(4720,-21,'MF_V6_MidMountainVillage'),(8290,21,'MF_V6_RidgeVillage')]:
 B=Batch(name)
 for j in range(5):
  st=base+j*25;w=R.uniform(8.5,12.8);d=R.uniform(6.5,9.5);tr=lot(st,side+R.uniform(0,5)*np.sign(side),w,d,name)
  if tr is None:continue
  def b(m,x,y,z,W,D,H):B.box(m,*(tr@Vector((x,y,z))),W,D,H,tr.to_euler().z)
  floor=3.0 if j%3 else 5.6
  # Real foundation extends beneath local steep-ground sides.
  b('MF_Cut_Rock_CC0',0,0,-.45,w+.6,d+.6,1.20);b('MF_WeatheredPlaster',0,0,floor/2,w,d,floor)
  b('MF_RedDoor',0,-d/2-.03,1.08,1.20,.12,2.14)
  for z in ([1.48,4.3] if floor>4 else [1.48]):
   for xx in [-w*.30,w*.30]:
    b('MF_Window',xx,-d/2-.04,z,1.4,.10,1.13);b('MF_AgedWood',xx,-d/2-.12,z,.08,.13,1.14)
    b('MF_AgedWood',xx,-d/2-.12,z,1.4,.13,.08)
  for xx in [-w*.40,w*.40]:
   b('MF_Cut_Rock_CC0',xx,-d/2-.1,.35,.8,.31,.7)
  # Genuine pitched tiled roof with independent ridge, eave, and chimney.
  r0=1.65 if j%2 else 2.1
  vv=[(-w/2-.35,-d/2-.46,floor),(w/2+.35,-d/2-.46,floor),(w/2+.35,0,floor+r0),(-w/2-.35,0,floor+r0),(-w/2-.35,d/2+.46,floor),(w/2+.35,d/2+.46,floor)]
  B.add('MF_RoofTile',[tuple(tr@Vector(v)) for v in vv],[(0,1,2,3),(3,2,5,4),(0,3,4),(1,5,2)])
  B.rod('MF_AgedWood',tr@Vector((-w/2-.3,0,floor+r0)),tr@Vector((w/2+.3,0,floor+r0)),.13,10)
  b('MF_Cut_Rock_CC0',w*.28,d*.15,floor+r0+.26,.54,.55,1.15)
  b('MF_Gravel_CC0',0,-d/2-1.7,.05,w+.1,3.2,.12)
  for xx in [-w*.39,w*.39]:
   b('MF_Cut_Rock_CC0',xx,-d/2-2.85,.40,.28,.28,.80)
  b('MF_AgedWood',0,-d/2-2.95,.50,w*.65,.22,.90)
 B.finish()
# Existing V5 trees exact + true far impostor asset, only far >60m. Actual shared geometry.
near=[c for c in bpy.data.collections if c.name.startswith('MF_V5_') and c.name.endswith('LOD1')]
mid=[c for c in bpy.data.collections if c.name.startswith('MF_V5_') and c.name.endswith('LOD2')]
for c in near+mid:
 c.hide_render=False;c.hide_viewport=False
 for o in c.objects:o.hide_render=False;o.hide_viewport=False
 # These original source prototype collections were used by copied meshes; unlink direct scene
 # membership so source models do not appear stacked at global origin.
 for parent in [s.collection,*list(bpy.data.collections)]:
  if c in parent.children[:]:parent.children.unlink(c)
with bpy.data.libraries.load(impostors,link=False) as (ss,dd):
 names=[a for a in ss.collections if 'LOD3' in a];dd.collections=names
far=dd.collections
for c in far:
 c.hide_render=False;c.hide_viewport=False
 for o in c.objects:o.hide_render=False;o.hide_viewport=False
with bpy.data.libraries.load(plant,link=False) as (ss,dd):
 dd.collections=[a for a in ss.collections if a in ('RUSH_V7_shrub_03_0_LOD0','RUSH_V7_shrub_03_1_LOD0','RUSH_V7_grass_bermuda_01_0_LOD0','RUSH_V7_grass_bermuda_01_1_LOD0','RUSH_V7_periwinkle_plant_0_LOD0')]
lower=dd.collections
for c in lower:
 c.hide_render=False;c.hide_viewport=False
 for o in c.objects:o.hide_render=False;o.hide_viewport=False
assert near and mid and lower
proto={}
for c in near+mid+far+lower:
 vs=[o.matrix_world@Vector(q) for o in c.objects for q in o.bound_box]
 if vs:proto[c.name]=[Vector(tuple(min(p[i] for p in vs) for i in range(3))),Vector(tuple(max(p[i] for p in vs) for i in range(3)))]
placements=[];reject=0
def place(st,lat,c,scale,role):
 global reject
 pt=P(st,lat);g=ground(pt)
 if g is None:reject+=1;return
 # Vegetation only on actual surfaces. Conservative XY canopy road clearance.
 lo,hi=proto[c.name];ang=R.uniform(0,math.tau);cs,ss=math.cos(ang),math.sin(ang);a=np.array([(x,y) for x in (lo.x,hi.x) for y in (lo.y,hi.y)])*scale;a=a@np.array([[cs,ss],[-ss,cs]])+np.array([pt.x,pt.y]);box=np.r_[a.min(0),a.max(0)]
 cl=boxclear(box)
 if cl<7.1 or any(box[0]<q[2]+.6 and q[0]-.6<box[2] and box[1]<q[3]+.6 and q[1]-.6<box[3] for q in boxes):reject+=1;return
 pt.z=g+.04;o=bpy.data.objects.new('MF_V6_'+role,None);o.instance_type='COLLECTION';o.instance_collection=c;s.collection.objects.link(o);o.location=pt;o.rotation_euler=(0,0,ang);o.scale=(scale,scale,scale)
 placements.append(dict(station=st,side_m=lat,location=list(pt),prototype=c.name,scale=scale,yaw=ang,role=role,clearance_m=cl))
# Layered near and mid forest, variable side slope/scale. True near trees not billboard.
for a,b in ranges:
 for st in range(a+12,b-12,16):
  for side in (-1,1):
   if R.random()<.13:continue
   for j in range(3):
    lat=side*R.uniform(11.3,29) if j==0 else side*R.uniform(30,57)
    c=R.choice(near if j==0 else mid);scale=R.uniform(1.35,2.75)
    place(min(b-1,st+R.randint(-5,5)),lat,c,scale,'NearForest' if j==0 else 'SlopeForest')
 for st in range(a+20,b-20,28):
  for side in (-1,1):
   for j in range(4):
    c=R.choice(far if far else mid);place(min(b-1,st+R.randint(-8,8)),side*R.uniform(63,118),c,R.uniform(1.15,2.7),'FarForest')
 # Real ground cover near edges alternating between rock cut and shade.
 for st in range(a+10,b-10,11):
  for side in (-1,1):
   if R.random()<.48:continue
   for j in range(2):place(st+R.randint(-2,2),side*R.uniform(8.6,13.6),R.choice(lower),R.uniform(1.1,2.25),'Understory')
# No tree or roadside placement modifies road surfaces. Verify actual full road mesh via BVH.
roadobjs=[o for o in s.objects if o.type=='MESH' and 'Road_11p6m' in o.name];assert len(roadobjs)==3,[o.name for o in roadobjs]
rv=[];rf=[]
for o in roadobjs:
 off=len(rv);rv.extend([o.matrix_world@v.co for v in o.data.vertices]);rf.extend(tuple(off+i for i in p.vertices) for p in o.data.polygons)
rb=BVHTree.FromPolygons(rv,rf,all_triangles=False);roaderr=0.;roadretry=0;roadmiss=[]
for i in range(len(r)):
 for off in (-5.79,-2.9,0,2.9,5.79):
  q=P(i,off);hit,*_=rb.ray_cast(q+Vector((0,0,15)),Vector((0,0,-1)),30)
  if hit is None and i in (0,800,1900,9600):
   es=[.01] if i==0 else [-.01] if i==9600 else [-.01,.01];hits0=[]
   for e in es:
    pt=q+Vector((math.cos(h(i))*e,math.sin(h(i))*e,0));h0,*_=rb.ray_cast(pt+Vector((0,0,15)),Vector((0,0,-1)),30)
    if h0 is not None:hits0.append(h0)
   if len(hits0)==len(es):hit=hits0[0];roadretry+=1
  if hit is None:roadmiss.append((i,off));continue
  roaderr=max(roaderr,abs(hit.z-q.z))
assert not roadmiss,(len(roadmiss),roadmiss[:10]);assert roaderr<.01,roaderr
# Real source route-relative review shots, including original sample and new full course sectors.
def camera(name,st,side,look,lookside=0,z=2.35,lookz=3.1,lens=28):
 o=bpy.data.objects.new(name,bpy.data.cameras.new(name));s.collection.objects.link(o);o.data.lens=lens;o.data.clip_end=8500;o.location=P(st,side,z);o.rotation_euler=(P(look,lookside,lookz)-o.location).to_track_quat('-Z','Y').to_euler();return o
cams=[camera('MF_V6_FoothillDrive',220,-1.2,345),bpy.data.objects['MF_Drive_CutBank'],camera('MF_V6_UpperForest',2920,-1.1,3030),camera('MF_V6_VillageApproach',4640,-1.2,4790),camera('MF_V6_HighRidge',6350,-1.1,6460),camera('MF_V6_SummitVillage',8240,-1.1,8320),camera('MF_V6_FinishDrive',9380,-1.1,9500)]
o=bpy.data.objects.new('MF_V6_Aerial',bpy.data.cameras.new('MF_V6_Aerial'));s.collection.objects.link(o);o.location=P(4780,-210,250);o.rotation_euler=(P(4860,30,15)-o.location).to_track_quat('-Z','Y').to_euler();o.data.lens=33;o.data.clip_end=9000;cams.append(o)
rec=dict(scope='full 9.6km original route support plus modeled mountain landscape; non-surveyed; local original V5b sample remains',route_sha256=hashlib.sha256(route.read_bytes()).hexdigest(),original_range=[800,1900],removed_legacy_background_shells=legacy_shells,extensions=roads,actual_grid_spacing_m=spacing,terrain_vertices=len(vertices),terrain_quads=len(faces),actual_ground_rays=len(r)*5,min_terrain_road_gap_m=rawmin,original_peripheral_vertices_lowered=changes,maximum_original_peripheral_cut_m=maxlower,actual_road_rays=len(r)*5,maximum_road_height_error_m=roaderr,road_boundary_numeric_retries=roadretry,scenic_village_lots=lots,source_plant_placements=len(placements),plant_prototypes=sorted(set(x['prototype'] for x in placements)),minimum_plant_aabb_road_clearance_m=min(x['clearance_m'] for x in placements),rejected_placements=reject,status='real Blender candidate; no Unreal runtime or final art acceptance')
(O/'mountain_geometry_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');(O/'mountain_plant_placements.json').write_text(json.dumps(placements,indent=2)+'\n')
s.camera=cams[0];s.cycles.samples=24;s.cycles.use_denoising=False;s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100;s.render.threads_mode='FIXED';s.render.threads=6
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(O/'Miaofeng_V6_Continuous_Mountain_Study.blend'),compress=True)
for c in cams[:3]+cams[3:]:
 s.camera=c;s.render.filepath=str(O/(c.name+'.png'));bpy.ops.render.render(write_still=True)
print(rec,flush=True)
