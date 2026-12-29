"""Localized real geometry detail and live offshore Ocean modifier. Original route intact."""
import bpy,math,csv,random,hashlib,json
import numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from mesh_utils import Batch,mat

def coords(o):
 a=np.empty((len(o.data.vertices),3),np.float32);o.data.vertices.foreach_get('co',a.ravel());return a
def sha(o):return hashlib.sha256(coords(o).tobytes()).hexdigest()
def components(o):
 n=len(o.data.vertices);p=list(range(n))
 def find(i):
  while p[i]!=i:p[i]=p[p[i]];i=p[i]
  return i
 def union(i,j):
  a,b=find(i),find(j)
  if a!=b:p[b]=a
 for f in o.data.polygons:
  v=f.vertices
  for j in v[1:]:union(v[0],j)
 groups={}
 for i in range(n):groups.setdefault(find(i),[]).append(i)
 return [np.asarray([tuple(o.matrix_world@o.data.vertices[i].co) for i in part]) for part in groups.values()]

def refine(route_path):
 s=bpy.context.scene;R=random.Random(7142);M=bpy.data.materials
 r=np.array([[float(q[k]) for k in ('x_m','y_m','z_m','heading_rad')] for q in csv.DictReader(route_path.open())]);assert len(r)==12001;r[:,:3]-=r[2500,:3].copy();kd=cKDTree(r[:,:2])
 def P(st,lat=0,dz=0):
  i=min(12000,max(0,int(math.floor(st))));f=st-i;q=r[i]*(1-f)+r[min(i+1,12000)]*f;return Vector((q[0]-math.sin(q[3])*lat,q[1]+math.cos(q[3])*lat,q[2]+dz))
 def h(st):return float(r[int(round(st)),3])
 land=[o for o in s.objects if o.type=='MESH' and (o.name.startswith(('SY_DrySand','SY_WetSand','SY_InlandGround','SY_Promenade','SY_LandSidewalk')) or any(o.name.endswith('_'+n) for n in ('DrySand','WetSand','InlandRelief','Promenade','LandSidewalk')))]
 vv=[];ff=[]
 for o in land:
  i=len(vv);vv.extend([o.matrix_world@v.co for v in o.data.vertices]);ff.extend([tuple(i+j for j in p.vertices) for p in o.data.polygons])
 bv=BVHTree.FromPolygons(vv,ff,all_triangles=False);del vv,ff
 def ground(pt):
  v,*_=bv.ray_cast(Vector((pt.x,pt.y,100)),Vector((0,0,-1)),200);return v.z if v else None
 def loc(tr,x,y,z):
  p=tr@Vector((x,y,0));p.z=z;return p
 roads=[o for o in s.objects if o.type=='MESH' and ('Road18m' in o.name or o.name=='SY_Road_18m')];assert len(roads)==3
 road_hash={o.name:sha(o) for o in roads};land_hash={o.name:sha(o) for o in land}
 # Concrete foundation/baseload on actual tall lamp components, not on guessed lamps.
 B=Batch('SY_V7_LampAndRailFootings');base_ct=0;footing_clear=[]
 for nm in ('SY_V5_CoastalFurniture_SY_DarkMetal','SY_PromenadeLamps'):
  for a in components(bpy.data.objects[nm]):
   lo=a.min(0);hi=a.max(0)
   if hi[2]-lo[2]<4.5 or lo[2]>.4:continue
   low=a[a[:,2]<lo[2]+.07];p=Vector(tuple(np.mean(low if len(low) else a,axis=0)));g=ground(p);cl,i=kd.query((p.x,p.y))
   if g is None or cl<9.52:continue
   rad=.25
   B.rod('SY_PaleConcrete',(p.x,p.y,g-.018),(p.x,p.y,g+.17),rad,12)
   B.rod('SY_BrushedMetal',(p.x,p.y,g+.15),(p.x,p.y,g+.20),.20,12)
   for a0 in range(4):
    phi=a0*math.pi/2+.35;xx=p.x+.15*math.cos(phi);yy=p.y+.15*math.sin(phi)
    B.rod('SY_DarkMetal',(xx,yy,g+.195),(xx,yy,g+.228),.023,6)
   base_ct+=1;footing_clear.append(float(cl-rad))
 # Every new rope-post group gets pad only for real long vertical cylinders.
 rail_ct=0
 for a in components(bpy.data.objects['SY_V6_PromenadeRopeRail_SY_WeatheredWood']):
  lo=a.min(0);hi=a.max(0)
  if hi[2]-lo[2]<.80 or max(hi[0]-lo[0],hi[1]-lo[1])>.20:continue
  p=Vector(tuple(((lo+hi)/2)[:3]));g=ground(p);cl,_=kd.query((p.x,p.y))
  if g is None or abs(lo[2]-g)>.18 or cl<9.55:continue
  B.rod('SY_V4_StoneEdge',(p.x,p.y,g-.018),(p.x,p.y,g+.075),.135,12);rail_ct+=1
 B.finish()
 # Real road curb seams / drainage grates, all out of actual 18m racing surface.
 B=Batch('SY_V7_CurbAndDrainage');drains=[];seams=0
 for st in range(4768,5142,12):
  for lat in (-9.72,9.72):
   p=P(st,lat);g=ground(p);cl,i=kd.query((p.x,p.y))
   if g is None or cl<9.50:continue
   tr=Matrix.Translation(p)@Matrix.Rotation(h(st),4,'Z');zz=g+.025
   for y in (-.19,.19):
    q=loc(tr,0,y,zz);B.box('SY_DarkMetal',*q,.78,.045,.035,h(st))
   for x in (-.39,.39):
    q=loc(tr,x,0,zz);B.box('SY_DarkMetal',*q,.04,.38,.035,h(st))
   for j in range(12):
    q=loc(tr,-.335+j*.061,0,zz+.005);B.box('SY_BrushedMetal',*q,.032,.37,.025,h(st))
   drains.append([st,lat,float(g),float(cl)])
 for st in range(4768,5142,2):
  for lat in (-9.27,9.27):
   p=P(st,lat);zz=.121;B.box('SY_DarkMetal',p.x,p.y,zz,.018,.30,.006,h(st));seams+=1
 B.finish()
 # Genuine detailed ParkResort frontage from existing window geometry, no replacement of walls.
 B=Batch('SY_V7_ResortFacadeDetail');hotel=bpy.data.objects['SY_V5_ParkResort_SY_HotelLimestone'];wall=np.asarray([tuple(hotel.matrix_world@v.co) for v in hotel.data.vertices]);cent=wall[:,:2].mean(0);_,st=kd.query(cent);hotel_station=int(st)
 # Match the actual source frame orientation using its longest 2D mesh edges.
 ww=[]
 for e in hotel.data.edges:
  a,b=(wall[j] for j in e.vertices);d=b-a
  if abs(d[2])<.02 and np.linalg.norm(d[:2])>1:ww.append(d[:2])
 road_parallel=np.array((math.cos(h(st)),math.sin(h(st))))
 ux=max(ww,key=lambda d:abs(np.dot(d/np.linalg.norm(d),road_parallel)))*1.;ux/=np.linalg.norm(ux)
 if np.dot(ux,road_parallel)<0:ux=-ux
 uy=np.array((-ux[1],ux[0]))
 if np.dot(uy,cent-r[st,:2])<0:ux=-ux;uy=-uy
 ang=math.atan2(ux[1],ux[0])
 def local(a):return np.stack(((a[:,:2]-cent)@ux,(a[:,:2]-cent)@uy,a[:,2]),1)
 def world(x,y,z):x2=cent+x*ux+y*uy;return Vector((x2[0],x2[1],z))
 def hb(m,x,y,z,w,d,t):B.box(m,*world(x,y,z),w,d,t,ang)
 wloc=local(wall);lo=wloc.min(0);hi=wloc.max(0);wins=[]
 for mn in ('SY_V4_TealGlazing','SY_BlueGreenGlaze'):
  for a in components(bpy.data.objects['SY_V5_ParkResort_'+mn]):
   a=local(a);a0=a.min(0);a1=a.max(0);wh=a1-a0
   if wh[1]>.40 or wh[0]<.55 or wh[2]<.5 or a0[1]>lo[1]+3.5:continue
   wins.append((a0,a1))
 frames=0;acs=0;balconies=0
 for i,(a0,a1) in enumerate(wins):
  x,y,z=(a0+a1)/2;w,d,H=a1-a0;y=a0[1]-.08
  # reveal frame is 0.15m thick and slightly overlaps the old window/wall boundary
  for z1 in (a0[2]-.023,a1[2]+.023):hb('SY_V4_ChampagneAluminium',x,y,z1,w+.10,.15,.066)
  for x1 in (a0[0]-.024,a1[0]+.024):hb('SY_V4_ChampagneAluminium',x1,y,z,.066,.15,H+.11)
  frames+=1
  if i%7==2 and z>6:
   az=a0[2]-.36;ay=y-.25;ax=x+w*.22
   hb('SY_CabinWhite',ax,ay,az,.76,.35,.46)
   hb('SY_DarkMetal',ax,ay-.18,az,.62,.03,.34)
   for j in range(8):hb('SY_BrushedMetal',ax,ay-.2,az-.13+j*.038,.57,.038,.015)
   for dx in (-.27,.27):hb('SY_DarkMetal',ax+dx,y-.19,az-.30,.055,.37,.12)
   acs+=1
  if i%11==5 and 7<z<21 and w>1.3:
   # projecting Juliet rail, not a duplicate of underlying balcony slab
   ay=y-.35;hh=a0[2]+.65
   hb('SY_V4_ChampagneAluminium',x,ay,hh+.26,w+.15,.075,.077)
   hb('SY_V4_ChampagneAluminium',x,ay,hh-.38,w+.15,.075,.06)
   for j in range(7):hb('SY_BrushedMetal',x-w*.48+j*w*.16,ay,hh-.06,.041,.045,.63)
   for dx in (-w*.48,w*.48):hb('SY_V4_ChampagneAluminium',x+dx,y-.18,hh+.26,.075,.36,.065)
   balconies+=1
 # Rooftop equipment: parapet/setback HVAC enclosure anchors within actual rooftop footprint.
 z=hi[2]+.36
 for i in range(5):
  xx=lo[0]+(i+1)*(hi[0]-lo[0])/6;yy=(lo[1]+hi[1])/2+.45
  hb('SY_PaleConcrete',xx,yy,hi[2]+.10,1.55,1.36,.2)
  hb('SY_CabinWhite',xx,yy,z+.2,1.25,1.10,.88)
  hb('SY_DarkMetal',xx,yy-.565,z+.2,1.09,.025,.64)
  for j in range(8):hb('SY_BrushedMetal',xx,yy-.585,z-.08+j*.075,1.01,.025,.027)
 # Hotel ground-floor sun shade anchored to actual road frontage.
 for x in np.linspace(lo[0]+4,hi[0]-4,5):
  y=lo[1]-.72;z=4.44
  hn=world(x,y,z);hb('SY_V4_ChampagneAluminium',x,y,z,3.18,1.52,.09)
  hb('SY_BlueFabric',x,y-.15,z+.07,3.05,1.22,.05)
  for dx in (-1.35,1.35):B.rod('SY_BrushedMetal',world(x+dx,lo[1]+.05,z+.68),world(x+dx,y-.55,z),.035,10)
 B.finish()
 # Original mesh shells, sparse seaweed and actual leisure furniture near promenade.
 B=Batch('SY_V7_BeachAndLeisureDetail');shells=0;grass=0;chairs=0;umb=0;rescue=0;bins=0;placed=[]
 def ok(p,cl_min=12):
  g=ground(p);d,_=kd.query((p.x,p.y));return g is not None and d>cl_min,g,float(d)
 for st in range(4784,5139,13):
  p=P(st+R.uniform(-4,4),-R.uniform(31.2,35.5));valid,g,d=ok(p)
  if not valid:continue
  rot=R.uniform(0,math.tau);q=Vector((p.x,p.y,g+.019));tr=Matrix.Translation(q)@Matrix.Rotation(rot,4,'Z')
  for j in range(3):
   a=R.uniform(.035,.090);base=tr@Vector((R.uniform(-.35,.35),R.uniform(-.28,.28),0));N=16;v=[base+Vector((0,0,.028))];f=[]
   for k in range(N+1):
    phi=-1.2+2.4*k/N
    v.append(base+Vector((math.sin(phi)*a,math.cos(phi)*a,.012+.010*(1 if k%2 else 0))))
   f=[(0,k+1,k+2) for k in range(N)];B.add('SY_V4_Shell',v,f,True);shells+=1
  if st%3:
   root=Vector((p.x,p.y,g+.005));grass+=1
   for k in range(8):
    phi=R.uniform(0,math.tau);dx,dy=math.cos(phi),math.sin(phi);L=R.uniform(.12,.30);W=R.uniform(.008,.017)
    vs=[]
    for seg in range(4):
     t=seg/3;pt=root+Vector((dx*L*.60*t*t,dy*L*.6*t*t,L*t-.2*L*t*t));w=W*(1-.91*t);vs.extend([pt+Vector((-dy*w,dx*w,0)),pt-Vector((-dy*w,dx*w,0))])
    B.add('SY_Frond_Dry',vs,[(2*j,2*j+1,2*j+3,2*j+2) for j in range(3)],True)
 for st in (4839,4857,5006,5027,5105,5123):
  # A bed pair in dry sand beyond the existing deck, clear from raised planters.
  lat=-29.5;p=P(st,lat);valid,g,cl=ok(p)
  if not valid:continue
  ang=h(st)+math.pi/2;tr=Matrix.Translation(p)@Matrix.Rotation(ang,4,'Z')
  def bx(m,x,y,z,w,d,H):B.box(m,*loc(tr,x,y,z),w,d,H,ang)
  for off in (-.63,.63):
   z0=g+.30
   for x in (-.75,.62):
    for y in (off-.23,off+.23):
     foot=loc(tr,x,y,0);gz=ground(foot)
     if gz is not None:bx('SY_BrushedMetal',x,y,(gz+z0)/2,.05,.05,z0-gz)
   for y in (off-.27,off+.27):
    B.rod('SY_WeatheredWood',loc(tr,-1.03,y,z0),loc(tr,.98,y,z0),.038,10)
   # Seat, hinged backrest, genuinely wrinkled cloth strap surface.
   v=[];f=[];ny=10;nx=29
   for i in range(nx):
    x=-.97+1.94*i/(nx-1);rise=max(0,-x-.29)*.66
    for j in range(ny):
     y=off-.25+.5*j/(ny-1);u=(j/(ny-1));z=z0+.05+rise+.014*math.sin(i*.9+j*.84)-.035*math.sin(math.pi*u)
     v.append(loc(tr,x,y,z))
   for i in range(nx-1):
    for j in range(ny-1):a=i*ny+j;f.append((a,a+ny,a+ny+1,a+1))
   B.add('SY_WhitePaint' if False else ('SY_BlueFabric' if st%2 else 'SY_RedFabric'),v,f,True)
   for yy in (off-.27,off+.27):B.rod('SY_WeatheredWood',loc(tr,-.98,yy,z0+.51),loc(tr,-.28,yy,z0+.05),.038,10)
   chairs+=1
  # Umbrella core, ribs, actual fabric separated into subtly scalloped panels.
  pp=loc(tr,0,1.48,0);gz=ground(pp)
  if gz is not None:
   B.rod('SY_PaleConcrete',(pp.x,pp.y,gz-.025),(pp.x,pp.y,gz+.09),.22,12)
   B.rod('SY_BrushedMetal',(pp.x,pp.y,gz+.07),(pp.x,pp.y,gz+2.52),.042,12);N=12
   for k in range(N):
    a=2*math.pi*k/N;b=a+2*math.pi/N
    v=[Vector((pp.x,pp.y,gz+2.52)),Vector((pp.x+.68*math.cos(a),pp.y+.68*math.sin(a),gz+2.35)),Vector((pp.x+1.24*math.cos(a),pp.y+1.24*math.sin(a),gz+2.05)),Vector((pp.x+1.24*math.cos(b),pp.y+1.24*math.sin(b),gz+2.05)),Vector((pp.x+.68*math.cos(b),pp.y+.68*math.sin(b),gz+2.35))]
    B.add('SY_RedFabric' if k%2 else 'SY_BlueFabric',v,[(0,1,4),(1,2,3,4)],True);B.rod('SY_BrushedMetal',v[0],v[2],.011,6)
   umb+=1
  placed.append([st,lat,float(g),cl])
 for st in (4829,4997,5094):
  p=P(st,-20.8);valid,g,cl=ok(p)
  if not valid:continue
  t=h(st);tr=Matrix.Translation(p)@Matrix.Rotation(t,4,'Z')
  # Lifebuoy sign, actual round rescue ring with contrasting bands on a stand.
  B.rod('SY_PaleConcrete',(p.x,p.y,g-.01),(p.x,p.y,g+.10),.21,10)
  B.rod('SY_BrushedMetal',(p.x,p.y,g+.08),(p.x,p.y,g+1.80),.046,10)
  center=loc(tr,0,0,g+1.24);N=40;C=10
  for k in range(N):
   a=2*math.pi*k/N;b=2*math.pi*(k+1)/N;vs=[]
   for ph in (a,b):
    for j in range(C):
     th=j*math.tau/C;rr=.29+.058*math.cos(th);vs.append(loc(tr,rr*math.cos(ph),.058*math.sin(th),g+1.24+rr*math.sin(ph)))
   B.add('SY_CabinWhite' if (k//4)%3==0 else 'SY_RedFabric',vs,[(i,(i+1)%C,(i+1)%C+C,i+C) for i in range(C)],True)
  bx=lambda m,x,y,z,w,d,H:B.box(m,*loc(tr,x,y,z),w,d,H,t)
  bx('SY_BlueFabric',0,0,g+1.84,.57,.11,.25);bx('SY_CabinWhite',0,-.07,g+1.84,.36,.03,.11)
  binp=P(st+2.5,-19.8);okb,bg,_=ok(binp)
  if okb:
   B.rod('SY_DarkMetal',(binp.x,binp.y,bg),(binp.x,binp.y,bg+.76),.23,12);B.rod('SY_BrushedMetal',(binp.x,binp.y,bg+.73),(binp.x,binp.y,bg+.82),.26,12);bins+=1
  rescue+=1
 B.finish()
 # Live ocean modifier on actual existing coastal water strip, tapered to the unchanged
 # shore/segment borders using a GN position blend from the per-vertex base geometry.
 o=bpy.data.objects['SY_V5_Coast_4280_12000_SurfaceNearSea'];old=coords(o);idx=kd.query(old[:,:2])[1];delta=old[:,:2]-r[idx,:2];dist=np.linalg.norm(delta,axis=1)
 blend=np.clip((dist-42)/20,0,1)*np.clip((idx-4280)/50,0,1)*np.clip((12000-idx)/50,0,1);blend=blend*blend*(3-2*blend)
 for name,val in [('SY_V7_OriginalSeaZ',old[:,2]),('SY_V7_OceanFade',blend)]:
  a=o.data.attributes.new(name,'FLOAT','POINT');a.data.foreach_set('value',np.asarray(val,np.float32))
 ocean=o.modifiers.new('SY_V7_Offshore_Cycles_Ocean','OCEAN');ocean.geometry_mode='DISPLACE';ocean.resolution=16;ocean.viewport_resolution=16;ocean.wave_scale=.5;ocean.choppiness=0;ocean.spatial_size=64;ocean.wave_scale_min=.035;ocean.wind_velocity=9;ocean.time=4.25;ocean.wave_alignment=.7;ocean.wave_direction=.35
 ng=bpy.data.node_groups.new('SY_V7_OceanBlend_Shoreline','GeometryNodeTree');ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
 n=ng.nodes;l=ng.links;i=n.new('NodeGroupInput');out=n.new('NodeGroupOutput');ps=n.new('GeometryNodeInputPosition');sp=n.new('ShaderNodeSeparateXYZ');l.new(ps.outputs[0],sp.inputs[0])
 def named(name):
  a=n.new('GeometryNodeInputNamedAttribute');a.data_type='FLOAT';a.inputs['Name'].default_value=name;return a.outputs['Attribute']
 z0=named('SY_V7_OriginalSeaZ');f=named('SY_V7_OceanFade')
 def op(kind,a,b):
  q=n.new('ShaderNodeMath');q.operation=kind
  for j,x in enumerate((a,b)):
   if isinstance(x,bpy.types.NodeSocket):l.new(x,q.inputs[j])
   else:q.inputs[j].default_value=x
  return q.outputs[0]
 zz=op('ADD',z0,op('MULTIPLY',op('SUBTRACT',sp.outputs['Z'],z0),f))
 c=n.new('ShaderNodeCombineXYZ');l.new(sp.outputs['X'],c.inputs[0]);l.new(sp.outputs['Y'],c.inputs[1]);l.new(zz,c.inputs[2]);setp=n.new('GeometryNodeSetPosition');l.new(i.outputs[0],setp.inputs['Geometry']);l.new(c.outputs[0],setp.inputs['Position']);l.new(setp.outputs[0],out.inputs[0]);m=o.modifiers.new('SY_V7_Shore_Taper','NODES');m.node_group=ng
 bpy.context.view_layer.update();dep=bpy.context.evaluated_depsgraph_get();eo=o.evaluated_get(dep);new=coords(eo)
 assert len(new)==len(old),(len(new),len(old))
 shore=blend<1e-6
 assert np.max(np.abs(new[shore]-old[shore]))<.001,'shore changed'
 wave=(new[:,2]-old[:,2])
 assert np.max(np.abs(wave))>.001,'no evaluated waves'
 oceanproof=dict(object=o.name,resolution=ocean.resolution,viewport_resolution=ocean.viewport_resolution,wave_scale=ocean.wave_scale,modifier_geometry=ocean.geometry_mode,base_vertices=len(old),actual_evaluated_vertices=len(new),max_wave_offset_m=float(np.max(np.abs(wave))),shore_and_border_points=int(sum(shore)),shore_border_max_offset_m=float(np.max(np.abs(new[shore]-old[shore]))),max_world_xy_offset_m=float(np.max(np.abs(new[:,:2]-old[:,:2]))),new_z_range=[float(new[:,2].min()),float(new[:,2].max())],scope='actual 4280–12000 sea mesh; existing undisturbed coast')
 assert {o.name:sha(o) for o in roads}==road_hash;assert {o.name:sha(o) for o in land}==land_hash
 return dict(road_sha256_before_after=road_hash,coast_land_sha256_before_after=land_hash,actual_lamp_footings=base_ct,minimum_lamp_footing_road_clearance_m=min(footing_clear) if footing_clear else None,rope_post_footings=rail_ct,curb_seams=seams,drainage_grates=drains,hotel='SY_V5_ParkResort',hotel_station=hotel_station,new_frames_depth_m=.15,new_window_frames=frames,actual_balcony_rails=balconies,actual_AC=acs,roof_equipment=5,actual_sunshades=5,beach_shells=shells,seaweed_clusters=grass,new_wrinkled_loungers=chairs,new_umbrellas=umb,new_lifebuoy_stands=rescue,new_bins=bins,leisure_placements=placed,ocean=oceanproof)
