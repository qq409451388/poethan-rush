"""Miaofeng V8 local Cycles art candidate. Preserve road, terrain and legacy placements.
Run blender -b <V7b.blend> -t 3 -P prepare_mf_v8.py -- <out> <route.csv> <wear.png>
Optional --baseline just writes review-lighting scene; no art changes."""
import bpy,sys,math,json,csv,hashlib,random
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from render_settings import setup
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]);O.mkdir(parents=True,exist_ok=True)
RTE=Path(A[1]);WEAR=Path(A[2]);s=bpy.context.scene;R=random.Random(87517)
r=np.array([[float(q[k]) for k in ('x_m','y_m','z_m','heading_rad')] for q in csv.DictReader(RTE.open())]);r[:,:3]-=r[800,:3].copy();kd=cKDTree(r[:,:2])
def P(st,lat=0,z=0):
 x,y,zz,a=r[st];return Vector((x-math.sin(a)*lat,y+math.cos(a)*lat,zz+z))
def cam(name,station):
 o=bpy.data.objects.get(name)
 if not o:o=bpy.data.objects.new(name,bpy.data.cameras.new(name));s.collection.objects.link(o)
 return o
setup(s,cam('MF_V8_UpperForest_40mm',2921),r,2921,-1.1,1.2,40)
if '--baseline' in A:
 bpy.ops.wm.save_as_mainfile(filepath=str(O/'MF_V8_Baseline_Matched.blend'),compress=True)
 raise SystemExit
def arr(o):
 a=np.empty((len(o.data.vertices),3),np.float32);o.data.vertices.foreach_get('co',a.ravel());return a
roads=[o for o in s.objects if o.type=='MESH' and 'Road_11p6m' in o.name];oldroad={o.name:hashlib.sha256(arr(o).tobytes()).hexdigest() for o in roads}
terr=bpy.data.objects['MF_V6_MountainTerrain'];oldterrain=hashlib.sha256(arr(terr).tobytes()).hexdigest()
# Original materials preserved, weather-controlled links remain upstream of connected microstructure.
def node(nt,typ,name):
 n=nt.nodes.new(typ);n.name='MF_V8_'+name;n.label=name;return n
def link(nt,out,inp):nt.links.new(out,inp)
def current(inp):return inp.links[0].from_socket if inp.is_linked else None
def feed(nt,old,inp,default):
 if old is not None:link(nt,old,inp)
 else:inp.default_value=default
def calc(nt,op,a,b,name):
 n=node(nt,'ShaderNodeMath',name);n.operation=op
 for i,x in enumerate((a,b)):
  if isinstance(x,(int,float)):n.inputs[i].default_value=x
  else:link(nt,x,n.inputs[i])
 return n.outputs[0]
def mapr(nt,sock,lo,hi,o1,o2,name,typ='LINEAR'):
 n=node(nt,'ShaderNodeMapRange',name);n.clamp=True;n.interpolation_type=typ
 for k,v in [('From Min',lo),('From Max',hi),('To Min',o1),('To Max',o2)]:n.inputs[k].default_value=v
 link(nt,sock,n.inputs['Value']);return n.outputs[0]
def mix(nt,a,b,fac,name,kind='MIX',defaulta=(.2,.2,.2,1),defaultb=(.2,.2,.2,1)):
 n=node(nt,'ShaderNodeMixRGB',name);n.blend_type=kind
 if isinstance(fac,(int,float)):n.inputs[0].default_value=fac
 else:link(nt,fac,n.inputs[0])
 feed(nt,a,n.inputs[1],defaulta);feed(nt,b,n.inputs[2],defaultb);return n.outputs[0]
def noise(nt,coord,scale,detail,name):
 n=node(nt,'ShaderNodeTexNoise',name);n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;link(nt,coord,n.inputs['Vector']);return n.outputs['Fac']
def bump(nt,p,height,strength,dist):
 n=node(nt,'ShaderNodeBump','MicroRelief');n.inputs['Strength'].default_value=strength;n.inputs['Distance'].default_value=dist;link(nt,height,n.inputs['Height']);old=current(p.inputs['Normal'])
 if old is not None:link(nt,old,n.inputs['Normal'])
 link(nt,n.outputs['Normal'],p.inputs['Normal'])
wear=bpy.data.images.load(str(WEAR.resolve()),check_existing=True);wear.colorspace_settings.name='Non-Color';wear.pack()
material_records=[]
for m in list(bpy.data.materials):
 if not m.use_nodes or not m.users: continue
 nt=m.node_tree;p=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
 if p is None:continue # actual volume is intentionally not a surface
 name=m.name.lower()
 leaf=any(q in name for q in ('leaves','needle','broadleaf_green','broadleaf_olive','broadleaf_autumn','_twig','lod3_view','bermuda','periwinkle','shrub'))
 isroad='asphalt' in name
 ispaint='paint' in name
 ismetal='galvanized' in name
 terrain='terrainblend' in name
 tc=node(nt,'ShaderNodeTexCoord','WorldMicroCoords')
 coord=tc.outputs['Object'] if not leaf else tc.outputs['Generated']
 n=noise(nt,coord,22 if not leaf else 15,3,'RoughnessNoise')
 macro=noise(nt,coord,.45 if not leaf else 3.2,3,'ColorVariationNoise')
 rough=current(p.inputs['Roughness']);rd=float(p.inputs['Roughness'].default_value)
 if ismetal:
  p.inputs['Metallic'].default_value=1.0
  rou=mapr(nt,n,0,1,.2,.6,'GalvanizedRange0p2_0p6')
  # Preserve the weather roughness chain by blending procedural dry value with existing new wet/snow values.
  wet=nt.nodes.get('Wetness');snow=nt.nodes.get('Snow')
  if wet and rough is not None:
   combined=node(nt,'ShaderNodeMixRGB','WeatherMetalRoughness');link(nt,wet.outputs[0],combined.inputs[0]);link(nt,rou,combined.inputs[1]);link(nt,rough,combined.inputs[2]);rou=combined.outputs[0]
 else:
  # Multiply weather-controlled original roughness by bounded noise; wet surfaces remain reflective.
  if rough is None:
   rou=mapr(nt,n,0,1,max(.06,rd*.73),min(.98,rd*1.12+.05),'RoughnessRange')
  else:
   fac=mapr(nt,n,0,1,.82,1.16,'NoiseRoughnessModulator');rou=calc(nt,'MULTIPLY',rough,fac,'NoiseTimesWeatherRoughness')
 link(nt,rou,p.inputs['Roughness'])
 color=current(p.inputs['Base Color']);coldefault=tuple(p.inputs['Base Color'].default_value)
 tint=mapr(nt,macro,0,1,.74,1.12,'NonSolidColorTint')
 gain=node(nt,'ShaderNodeMixRGB','NoiseColorVariation');gain.blend_type='MULTIPLY';gain.inputs[0].default_value=1;feed(nt,color,gain.inputs[1],coldefault);link(nt,tint,gain.inputs[2]);color=gain.outputs[0]
 if terrain:
  geom=node(nt,'ShaderNodeNewGeometry','TerrainPointiness')
  point=mapr(nt,geom.outputs['Pointiness'],.5,.53,0,.32,'ConvexRockExposure')
  dirt=nt.nodes.get('Image Texture.001');grass=nt.nodes.get('Image Texture');rock=nt.nodes.get('Image Texture.002')
  if dirt and grass and rock:
   oldmix=mix(nt,grass.outputs['Color'],dirt.outputs['Color'],macro,'GrassBareSoilBlend')
   pointmix=mix(nt,oldmix,rock.outputs['Color'],point,'PointinessGrassEarthRock')
   color=mix(nt,color,pointmix,point,'PointinessPressureBlend')
 if isroad:
  uv=node(nt,'ShaderNodeSeparateXYZ','RoadUVSeparate');link(nt,tc.outputs['UV'],uv.inputs[0])
  u=calc(nt,'DIVIDE',calc(nt,'ADD',uv.outputs['X'],2.9,'RoadUShift'),5.8,'RoadUWidth')
  v=calc(nt,'DIVIDE',uv.outputs['Y'],60,'RoadV120mRepeat')
  uv2=node(nt,'ShaderNodeCombineXYZ','RoadWearUV');link(nt,u,uv2.inputs['X']);link(nt,v,uv2.inputs['Y'])
  tex=node(nt,'ShaderNodeTexImage','RoadWear_RutsCracksOil');tex.image=wear;tex.extension='REPEAT';link(nt,uv2.outputs[0],tex.inputs['Vector'])
  rgb=node(nt,'ShaderNodeSeparateColor','RoadWearChannels');link(nt,tex.outputs['Color'],rgb.inputs[0])
  color=mix(nt,color,None,calc(nt,'MULTIPLY',rgb.outputs[0],.29,'RutMask'),'TireRutDarker',defaultb=(.032,.029,.024,1))
  color=mix(nt,color,None,calc(nt,'MULTIPLY',rgb.outputs[1],.7,'CrackMask'),'CrackDarker',defaultb=(.008,.007,.007,1))
  color=mix(nt,color,None,calc(nt,'MULTIPLY',rgb.outputs[2],.35,'OilMask'),'OilStainDarker',defaultb=(.025,.021,.014,1))
  vor=node(nt,'ShaderNodeTexVoronoi','AsphaltVoronoiMicro');vor.feature='DISTANCE_TO_EDGE';vor.inputs['Scale'].default_value=85;link(nt,coord,vor.inputs['Vector'])
  h=calc(nt,'ADD',vor.outputs['Distance'],calc(nt,'MULTIPLY',rgb.outputs[1],-.32,'CrackRelief'),'AggregatePlusCrackRelief')
  bump(nt,p,h,.34,.022)
 elif ispaint:
  detail=noise(nt,coord,95,2,'PaintChipNoise')
  chip=mapr(nt,detail,.38,.51,1,0,'ChippedPaintMask')
  dustmask=mapr(nt,macro,.48,.7,0,.38,'DustAndTireRubMask')
  color=mix(nt,color,None,calc(nt,'MULTIPLY',chip,.69,'PaintLoss'),'UnderlyingAsphalt',defaultb=(.038,.036,.032,1))
  color=mix(nt,color,None,dustmask,'DustRub',defaultb=(.12,.108,.086,1))
  bump(nt,p,detail,.23,.007)
 else:bump(nt,p,n,.22 if leaf else .35,.004 if leaf else (.085 if terrain else .012))
 # A real shader-connected AO node gives contact on grounded materials, tree trunks and accessories.
 # Leaf cards receive only physical path-traced contact shadows, to avoid card alpha AO artifacts.
 ao_added=not leaf
 if ao_added:
  ao=node(nt,'ShaderNodeAmbientOcclusion','ContactAO')
  ao.inputs['Distance'].default_value=.45 if not terrain else .7;ao.samples=2;ao.only_local=False
  color=mix(nt,color,ao.outputs['Color'],.55,'AmbientContactMultiply',kind='MULTIPLY')
 link(nt,color,p.inputs['Base Color'])
 if leaf:
  out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
  tr=node(nt,'ShaderNodeBsdfTranslucent','LeafTranslucent')
  link(nt,color,tr.inputs['Color']);leafnormal=current(p.inputs['Normal'])
  if leafnormal:link(nt,leafnormal,tr.inputs['Normal'])
  mixn=node(nt,'ShaderNodeMixShader','LeafMix_0p3');mixn.inputs[0].default_value=.3;link(nt,p.outputs[0],mixn.inputs[1]);link(nt,tr.outputs[0],mixn.inputs[2]);surface=mixn.outputs[0]
  alpha=current(p.inputs['Alpha'])
  if alpha is not None:
   nt.links.remove(p.inputs['Alpha'].links[0]);p.inputs['Alpha'].default_value=1
   transparent=node(nt,'ShaderNodeBsdfTransparent','LeafAlphaTransparent')
   mask=node(nt,'ShaderNodeMixShader','PreserveAlphaMask')
   link(nt,alpha,mask.inputs[0]);link(nt,transparent.outputs[0],mask.inputs[1]);link(nt,surface,mask.inputs[2]);surface=mask.outputs[0]
  link(nt,surface,out.inputs['Surface'])
 material_records.append({'material':m.name,'noise_roughness':p.inputs['Roughness'].is_linked,'bump':p.inputs['Normal'].is_linked,'leaf_mix':.3 if leaf else None,'ao':ao_added,'weather_preserved':'Wetness' in nt.nodes})
print('Material graph pass',len(material_records),flush=True)
# BVH actual terrain, road immutable. Use highest real terrain to place all new ground details.
def make_bv(o):
 vs=[o.matrix_world@v.co for v in o.data.vertices];f=[tuple(p.vertices) for p in o.data.polygons]
 return [min(v.x for v in vs),min(v.y for v in vs),max(v.x for v in vs),max(v.y for v in vs)],BVHTree.FromPolygons(vs,f,all_triangles=False)
bvhs=[make_bv(terr)]+[make_bv(o) for o in bpy.data.collections['MF_LockedStatic'].objects if o.name.startswith('MF_Terrain_')]
def ground(x,y):
 hit=[]
 for b,bv in bvhs:
  if b[0]-.02<=x<=b[2]+.02 and b[1]-.02<=y<=b[3]+.02:
   p,n,*_=bv.ray_cast(Vector((x,y,1600)),Vector((0,0,-1)),3200)
   if p is not None:hit.append((p.z,n.z))
 return max(hit,key=lambda q:q[0]) if hit else None
C=bpy.data.collections.new('MF_V8_ArtDetails');s.collection.children.link(C)
def make_mesh(name,verts,faces,mat):
 m=bpy.data.meshes.new(name);m.from_pydata(verts,[],faces);m.update()
 o=bpy.data.objects.new(name,m);C.objects.link(o);o.data.materials.append(mat);o['candidate_only']=True;return o
# Build concrete foundations directly beneath the true V6 post components, bolt heads on road side.
def simplemat(name,color,roughness,metal=0):
 m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;p=nt.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=color;p.inputs['Metallic'].default_value=metal
 tc=node(nt,'ShaderNodeTexCoord','Coords');no=noise(nt,tc.outputs['Object'],18,3,'RoughnessNoise');ro=mapr(nt,no,0,1,max(.05,roughness-.16),min(.99,roughness+.16),'RoughnessRange');link(nt,ro,p.inputs['Roughness'])
 bump(nt,p,no,.37,.035);ao=node(nt,'ShaderNodeAmbientOcclusion','ContactAO');ao.inputs['Distance'].default_value=.35;ao.samples=2
 base=mix(nt,None,ao.outputs['Color'],.5,'AOColor',kind='MULTIPLY',defaulta=color);link(nt,base,p.inputs['Base Color']);return m
concrete=simplemat('MF_V8_WeatheredConcrete',(0.20,.19,.16,1),.78)
bolts=simplemat('MF_V8_GalvanizedBolts',(.20,.23,.25,1),.4,1)
leafdry=simplemat('MF_V8_DryLeafLitter',(.13,.068,.024,1),.83)
gravel=bpy.data.materials['MF_Gravel_CC0'];rock=bpy.data.materials['MF_Cut_Rock_CC0']
gv=bpy.data.objects['MF_V6_Guardrail_MF_Galvanized'];gvs=arr(gv);ge=np.empty((len(gv.data.edges),2),np.int32);gv.data.edges.foreach_get('vertices',ge.ravel())
nc,ids=connected_components(coo_matrix((np.ones(len(ge)),(ge[:,0],ge[:,1])),shape=(len(gvs),len(gvs))),directed=False)
# Sort + split once to avoid O(components*vertices).
order=np.argsort(ids);groups=np.split(order,np.flatnonzero(np.diff(ids[order]))+1)
fv=[];ff=[];bv=[];bf=[]
def cube(vs,fs,center,dx,dy,dz,theta):
 j=len(vs);x,y,z=center
 for iz in [-.5,.5]:
  for ax,ay in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]:
   vs.append((x+ax*dx*math.cos(theta)-ay*dy*math.sin(theta),y+ax*dx*math.sin(theta)+ay*dy*math.cos(theta),z+iz*dz))
 fs.extend([tuple(j+t for t in f) for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]])
def bolt(center,rad,depth,heading):
 j=len(bv);c=np.array(center);long=np.array([math.cos(heading),math.sin(heading),0]);ax=np.array([-math.sin(heading),math.cos(heading),0]);up=np.array([0,0,1])
 for aa in (0.,depth):
  for i in range(6):
   q=2*math.pi*i/6;v=c+long*rad*math.cos(q)+up*rad*math.sin(q)+ax*aa;bv.append(tuple(v))
 bf.extend([tuple(j+i for i in reversed(range(6))),tuple(j+6+i for i in range(6))])
 for i in range(6):bf.append((j+i,j+(i+1)%6,j+(i+1)%6+6,j+i+6))
postcount=0
for gp in groups:
 if len(gp)!=8:continue
 a=gvs[gp];mid=a.mean(0);d,k=kd.query(mid[:2]);dims=a.max(0)-a.min(0)
 if not 2700<=k<=3290 or not 6.65<d<6.95 or not .70<dims[2]<.80:continue
 gx=ground(*mid[:2])
 if gx is None or abs(gx[0]-a[:,2].min())>1.4:continue
 top=a[:,2].min()+.10;bottom=min(gx[0]-.05,a[:,2].min()-.20)
 if top<=bottom:continue
 cube(fv,ff,(mid[0],mid[1],(top+bottom)/2),.36,.36,top-bottom,r[k,3]);postcount+=1
 sign=np.sign(np.dot(mid[:2]-r[k,:2],[-math.sin(r[k,3]),math.cos(r[k,3])]))
 inward=-sign*np.array([-math.sin(r[k,3]),math.cos(r[k,3])])
 center=(mid[0]+.081*inward[0],mid[1]+.081*inward[1],float(mid[2]+.17))
 for tilt in (-.048,.048):
  q=list(center);q[2]+=tilt;heading=r[k,3] if sign<0 else r[k,3]+math.pi;bolt(q,.022,.025,heading)
foundation=make_mesh('MF_V8_ActualPostConcreteBases',fv,ff,concrete);boltobj=make_mesh('MF_V8_HexBoltHeads',bv,bf,bolts)
# Gravel bank and leaf litter following actual road shoulder; keep beyond asphalt (5.8m).
sv=[];sf=[];lv=[];lf=[];weed_count=0;pebble_count=0
for st in range(2710,3291,2):
 for side in (-1,1):
  for zzz in range(5):
   st1=min(3291,st+R.randint(0,1));lat=side*R.uniform(6.01,6.52);p=P(st1,lat);d,k=kd.query((p.x,p.y))
   if d<6.00:continue
   g=ground(p.x,p.y)
   if g is None:continue
   # Shoulder surface lies at route elevation; stones on top of actual shoulder, not below terrain.
   zz=max(g[0]+.012,r[st1,2]+.018);rad=R.uniform(.025,.078);j=len(sv)
   for i in range(5):
    a=math.tau*i/5+.14*R.random();sv.append((p.x+rad*math.cos(a),p.y+rad*math.sin(a),zz-.012))
   sv.append((p.x+.013,p.y-.009,zz+rad*R.uniform(.22,.58)))
   sf.extend([(j+i,j+(i+1)%5,j+5) for i in range(5)]);pebble_count+=1
   if zzz%2==0:
    rad=R.uniform(.025,.08);a=R.uniform(0,math.tau);u=np.array([math.cos(a),math.sin(a)]);v=np.array([-u[1],u[0]]);xy=np.array([p.x,p.y])+.10*v;j=len(lv)
    for offset in [(-1,0),(-.3,.48),(1,0),(.2,-.38)]:q=xy+rad*(offset[0]*u+offset[1]*v);lv.append((q[0],q[1],zz+.009))
    lv.append((xy[0],xy[1],zz+.025));lf.extend([(j+i,j+(i+1)%4,j+4) for i in range(4)])
gr=make_mesh('MF_V8_RoadShoulderPebbles',sv,sf,gravel);leaves=make_mesh('MF_V8_RoadShoulderDryLeaves',lv,lf,leafdry)
# Short stone-lined open drainage channel (surface channel, no underlying gameplay terrain cuts).
dv=[];df=[]
for side in (-1,1):
 for start,end in ((2870,2953),(3008,3078)):
  j0=len(dv)
  for st in range(start,end+1):
   for lat,raisez in [(7.32,.22),(7.51,.055),(7.79,.055),(8.03,.2)]:
    p=P(st,side*lat);g=ground(p.x,p.y)
    if g is None:g=(r[st,2],1)
    dv.append((p.x,p.y,g[0]+raisez))
  for st in range(end-start):
   for a in range(3):j=j0+4*st+a;df.append((j,j+1,j+5,j+4))
drain=make_mesh('MF_V8_StoneDrainageChannel',dv,df,rock)
print('Shoulder and rail actual detail',postcount,pebble_count,len(lv)//5,flush=True)
# Geometry nodes point-group instances: real existing locked source collection prototypes,
# clustered close to the originally sparse ridge, no duplicate full mesh data.
oldroots=[]
for o in s.objects:
 if o.type=='EMPTY' and o.instance_type=='COLLECTION' and o.instance_collection:
  d,k=kd.query(o.location[:2])
  if 2470<=k<=3500:oldroots.append(tuple(o.location[:2]))
oldkd=cKDTree(np.array(oldroots))
protos=[bpy.data.collections[n] for n in ['MF_V5_Broadleaf_A_LOD3','MF_V5_Broadleaf_B_LOD3','MF_V5_Pine_A_LOD3','MF_V5_Pine_B_LOD3','MF_V5_Pine_C_LOD3']]
# Three actual mid/near source species, with low memory addition.
mids=[bpy.data.collections[n] for n in ['MF_V5_Broadleaf_A_LOD2','MF_V5_Pine_A_LOD2','MF_V5_Pine_B_LOD2']]
def height(c):return max((o.matrix_world@Vector(v)).z for o in c.objects if o.type=='MESH' for v in o.bound_box)-min((o.matrix_world@Vector(v)).z for o in c.objects if o.type=='MESH' for v in o.bound_box)
h={c.name:height(c) for c in protos+mids}
pts={c.name:[] for c in protos+mids};rooterr=[];allpoints=[];base_h=9.2
for x0 in np.arange(1670,2240,6.0):
 for y0 in np.arange(250,660,6.0):
  x=x0+R.uniform(-1.7,1.7); y=y0+R.uniform(-1.7,1.7)
  d,k=kd.query((x,y))
  if not 2650<=k<=3440 or not 80<d<440:continue
  if oldkd.query((x,y))[0]<4.7:continue
  mask=.73+.22*math.sin(x*.041+y*.027)+.18*math.cos(y*.058-x*.016)
  if R.random()>max(.19,min(.97,mask)):continue
  g=ground(x,y)
  if g is None or g[1]<.42:continue
  c=R.choice(protos);sc=base_h*R.uniform(.7,1.3)/max(.1,h[c.name])
  pts[c.name].append(((x,y,g[0]+.035),(0,0,R.uniform(0,math.tau)),(sc,sc,sc)));allpoints.append((x,y,g[0]+.035))
# Near-mid extra vegetation clustered on safe sparse side slopes, using 3 shape varieties.
for st in range(2730,3290,7):
 for side in (-1,1):
  lat=side*R.uniform(18,52);p=P(st,lat);d,k=kd.query((p.x,p.y))
  if d<16 or oldkd.query((p.x,p.y))[0]<5.1 or R.random()<.33:continue
  g=ground(p.x,p.y)
  if g is None or g[1]<.5:continue
  c=R.choice(mids);sc=base_h*R.uniform(.7,1.3)/max(.1,h[c.name]);pts[c.name].append(((p.x,p.y,g[0]+.035),(0,0,R.uniform(0,math.tau)),(sc,sc,sc)));allpoints.append((p.x,p.y,g[0]+.035))
gn_receipts=[]
for cn,data in pts.items():
 if not data:continue
 c=bpy.data.collections[cn];name='MF_V8_GN_'+cn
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
 mod=o.modifiers.new('MF_V8_ClusteredForestGeometryNodes','NODES');mod.node_group=ng
 o['source_collection']=cn;o['height_range_relative']=[.7,1.3];o['candidate_only']=True;gn_receipts.append({'object':o.name,'source':cn,'instances':len(data)})
for x,y,z in allpoints:
 g=ground(x,y);rooterr.append(abs(z-g[0]-.035))
print('GN canopy',len(allpoints),'types',len(gn_receipts),flush=True)
# Local sculpted rock outcrops with live legacy Musgrave displacement. Underlying V7b terrain
# never changes; these relief patches are small visual meshes on unoccupied steep slopes, edges buried.
outcrop_objs=[];outcrop_specs=[]
texture=bpy.data.textures.new('MF_V8_ActualMusgraveRelief','MUSGRAVE');texture.musgrave_type='RIDGED_MULTIFRACTAL';texture.noise_scale=3.4;texture.octaves=3.0
newkd=cKDTree(np.array([(p[0],p[1]) for p in allpoints])) if allpoints else oldkd
for st in range(2780,3271,15):
 if len(outcrop_objs)>=12:break
 side=1 if R.random()<.65 else -1;lat=side*R.uniform(26,75);p=P(st,lat)
 g=ground(p.x,p.y)
 if g is None or g[1]>.92 or g[1]<.30 or oldkd.query((p.x,p.y))[0]<8 or newkd.query((p.x,p.y))[0]<8:continue
 # 5x5 coarse, 4 subdivisions produce 4096 quads; modifier mask tapers before edge.
 vs=[];fs=[];weights=[];a=R.uniform(9,13);b=R.uniform(6,10);theta=R.uniform(0,math.tau)
 for j in range(5):
  for i in range(5):
   u=(i/4-.5);v=(j/4-.5);x=p.x+(u*a*math.cos(theta)-v*b*math.sin(theta));y=p.y+(u*a*math.sin(theta)+v*b*math.cos(theta));gd=ground(x,y)
   if gd is None:break
   edge=max(abs(u),abs(v));w=max(0,1-2*edge)**1.25
   # Sculpted stepped strata; edges intentionally penetrate base to avoid z-fighting.
   layer=(.38*math.cos(u*math.pi*5)+.23*math.sin(v*math.pi*4))*w
   vs.append((x,y,gd[0]-.22+2.0*w+layer));weights.append(w*.45)
 if len(vs)!=25:continue
 for j in range(4):
  for i in range(4):k=j*5+i;fs.append((k,k+1,k+6,k+5))
 o=make_mesh('MF_V8_RockOutcrop_%02d'%len(outcrop_objs),vs,fs,rock);grp=o.vertex_groups.new(name='MF_V8_ReliefMask')
 for j,w in enumerate(weights):grp.add([j],w,'REPLACE')
 sub=o.modifiers.new('MF_V8_LocalSubdivide_Level4','SUBSURF');sub.subdivision_type='SIMPLE';sub.levels=4;sub.render_levels=4
 disp=o.modifiers.new('MF_V8_MusgraveDisplace_8m','DISPLACE');disp.texture=texture;disp.strength=8;disp.mid_level=.5;disp.direction='Z';disp.texture_coords='GLOBAL';disp.vertex_group=grp.name
 outcrop_objs.append(o);outcrop_specs.append({'object':o.name,'center':[p.x,p.y],'distance_from_track':abs(lat),'subdivision_level':4,'musgrave_strength_m':8})
print('outcrops',len(outcrop_objs),flush=True)
# Verify unchanged source geometry and guard against new road encroachment.
assert oldroad=={o.name:hashlib.sha256(arr(o).tobytes()).hexdigest() for o in roads}
assert oldterrain==hashlib.sha256(arr(terr).tobytes()).hexdigest()
dmin=999
for ob in [foundation,boltobj,gr,leaves,drain,*outcrop_objs]:
 if len(ob.data.vertices):
  v=arr(ob);dmin=min(dmin,float(kd.query(v[:,:2])[0].min()))
assert dmin>5.81,(dmin,'new visual detail encroachment')
assert max(rooterr,default=0)<.001
# Export geometry-only for independent review; procedural Blender mats require equivalent UE graphs/bakes.
dg=bpy.context.evaluated_depsgraph_get()
exports=[]
for ob in [foundation,boltobj,gr,leaves,drain,*outcrop_objs]:
 eo=ob.evaluated_get(dg);mesh=bpy.data.meshes.new_from_object(eo,preserve_all_data_layers=True,depsgraph=dg)
 neo=bpy.data.objects.new(ob.name+'_FBX',mesh);s.collection.objects.link(neo);exports.append(neo)
# FBX selected group includes world coordinates and evaluated rock displacement. Geometry Nodes excluded
# from FBX to keep instances procedural; root positions recorded via point objects in editable blend.
bpy.ops.object.select_all(action='DESELECT')
for ob in exports:ob.select_set(True)
bpy.context.view_layer.objects.active=exports[0]
bpy.ops.export_scene.fbx(filepath=str(O/'MF_V8_RoadsideAndRockRelief.fbx'),use_selection=True,object_types={'MESH'},use_mesh_modifiers=True,add_leaf_bones=False,axis_forward='-Y',axis_up='Z')
for ob in exports:bpy.data.objects.remove(ob,do_unlink=True)
receipts={'scope':'localized 2.7–3.29km roadway details and ridge clusters. Actual Cycles offline candidate only; not UE.', 'source_road_sha256':oldroad,'terrain_unchanged_sha256':oldterrain,'new_mesh_minimum_centerline_distance_m':dmin,'guardrail_concrete_bases':postcount,'bolt_heads':len(bv)//12,'gravel_pebbles':pebble_count,'leaf_litter_count':len(lv)//5,'GN_forest_instances':len(allpoints),'GN_groups':gn_receipts,'maximum_new_tree_ground_error_m':max(rooterr,default=0),'actual_displacement_outcrops':outcrop_specs,'material_graph_records':material_records,'weather_legacy_nodes_preserved':'dry review setup; no new physics, old material wetness/snow links remain upstream','FBX_note':'actual roadside and evaluated rock geometry only; GN and Cycles nodes stay editable in .blend, UE shading/import not tested', 'FBX_sha256':hashlib.sha256((O/'MF_V8_RoadsideAndRockRelief.fbx').read_bytes()).hexdigest()}
(O/'MF_V8_art_receipt.json').write_text(json.dumps(receipts,indent=2)+'\n')
(O/'MF_V8_gn_points.json').write_text(json.dumps(pts,indent=1)+'\n')
s.camera=bpy.data.objects['MF_V8_UpperForest_40mm'];bpy.ops.wm.save_as_mainfile(filepath=str(O/'Miaofeng_V8_Cycles_Art_Review.blend'),compress=True)
print('DONE',json.dumps({k:v for k,v in receipts.items() if k not in ('material_graph_records','source_road_sha256')}),flush=True)
