"""Original curved coastal resort architecture and public landscape, on the locked Sanya scene.
Local sample only; no real surveying and no vehicle physics. All new meshes are real geometry.
"""
import bpy,sys,csv,json,math,random,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.kdtree import KDTree
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parents[1]/'Zhongguancun/V4'))
from mesh_utils import Batch
OUT=Path(sys.argv[sys.argv.index('--')+1]);OUT.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene;M=bpy.data.materials;R=random.Random(66531)
route=[{k:float(v) for k,v in r.items()} for r in csv.DictReader((base.parent/'route/sanya.csv').open())]
org=Vector(tuple(route[2500][k] for k in ('x_m','y_m','z_m')))
def frame(st,side=0,z=.1):
 q=route[st];h=q['heading_rad'];o=Vector(tuple(q[k] for k in ('x_m','y_m','z_m')))-org+Vector((-math.sin(h)*side,math.cos(h)*side,z))
 X=Vector((math.cos(h),math.sin(h),0));Y=Vector((-math.sin(h),math.cos(h),0))
 return lambda x,y,z:o+X*x+Y*y+Vector((0,0,z)),h
def derived(name,src,c,metal=None,rough=None):
 m=M[src].copy();m.name=name;m.diffuse_color=(*c,1);n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
 # Set existing source graph dry color, preserving shared weather masks.
 wet=n.get('Wetness')
 if wet:
  for lk in wet.outputs[0].links:
   q=lk.to_node
   if q.type=='MIX_RGB' and q.inputs[2].is_linked:
    z=q.inputs[2].links[0].from_node
    if z.type=='MIX_RGB' and z.blend_type=='MULTIPLY':
     for node,inp in [(q,q.inputs[1]),(z,z.inputs[1])]:
      for x in list(inp.links):l.remove(x)
      inp.default_value=(*c,1)
 if not p.inputs['Base Color'].is_linked:p.inputs['Base Color'].default_value=(*c,1)
 if metal is not None:p.inputs['Metallic'].default_value=metal
 if rough is not None:p.inputs['Roughness'].default_value=rough
 return m
for name,src,c,met,rough in [
 ('SY_V4_ChampagneAluminium','SY_BrushedMetal',(.48,.39,.27),.73,.29),
 ('SY_V4_PorcelainCladding','SY_PaleConcrete',(.77,.78,.73),.04,.37),
 ('SY_V4_TealGlazing','SY_ReflectiveGlass',(.028,.15,.18),.32,.14),
 ('SY_V4_GlassShadow','SY_ReflectiveGlass',(.012,.035,.045),.20,.20),
 ('SY_V4_LobbyAmber','SY_BronzeGlass',(.30,.17,.061),.08,.23),
 ('SY_V4_TurfDark','SY_Frond_Green',(.055,.13,.035),0,.82),
 ('SY_V4_TurfLight','SY_Frond_Sunlit',(.13,.25,.05),0,.86),
 ('SY_V4_StoneEdge','SY_PaleConcrete',(.43,.40,.34),0,.75),
 ('SY_V4_WalkShade','SY_BlueFabric',(.15,.32,.36),0,.58),
 ('SY_V4_Shell','SY_CabinWhite',(.74,.72,.59),0,.66),
 ('SY_V4_CoralFlowers','SY_Bougainvillea',(.60,.067,.09),0,.75)
]:derived(name,src,c,met,rough)
for name in ['SY_V4_TealGlazing','SY_V4_GlassShadow','SY_V4_LobbyAmber']:
 p=M[name].node_tree.nodes.get('Principled BSDF');p.inputs['Coat Weight'].default_value=.55;p.inputs['Coat Roughness'].default_value=.11
 if name.endswith('LobbyAmber'):
  p.inputs['Emission Color'].default_value=(.8,.32,.07,1);p.inputs['Emission Strength'].default_value=.40
# Curved panel geometry uses a stable global-origin CAD-like sectional loft, not a stack of boxes.
batches=[]
def tower(st,side,rx,ry,floors,style):
 p,h=frame(st,side,.26);B=Batch('SY_V4_SeabreezeTower_'+str(st))
 N=44 if style==0 else 40;floor=3.35;podiumH=6.5
 def ring(z,inset=0):
  t=max(0,min(1,(z-podiumH)/(floors*floor)))
  fac=1-.17*t+.035*math.sin(t*math.pi*2)
  rot=(.26*t if style==0 else -.31*t);cx=(3.1*t*t if style==0 else -2.2*t);cy=1.5*math.sin(t*math.pi)
  pts=[]
  for j in range(N):
   a=math.tau*j/N;sh=1+.07*math.sin(a*3+(0 if style==0 else 1.2))
   x=(rx*fac-inset)*math.cos(a)*sh;y=(ry*fac-inset)*math.sin(a)*sh
   pts.append(p(cx+x*math.cos(rot)-y*math.sin(rot),cy+x*math.sin(rot)+y*math.cos(rot),z))
  return pts
 def band(z0,z1,mat,inset0=0,inset1=None,cap=False):
  a=ring(z0,inset0);b=ring(z1,inset0 if inset1 is None else inset1)
  f=[(j,(j+1)%N,(j+1)%N+N,j+N) for j in range(N)]
  if cap:f.extend([tuple(reversed(range(N))),tuple(range(N,N*2))])
  B.add(mat,[tuple(v) for v in a+b],f,True)
 def panel(z0,z1,j,mat,inset=0,t0=0,t1=1):
  a=ring(z0,inset);b=ring(z1,inset);k=(j+1)%N
  B.add(mat,[tuple(a[j].lerp(a[k],t0)),tuple(a[j].lerp(a[k],t1)),tuple(b[j].lerp(b[k],t1)),tuple(b[j].lerp(b[k],t0))],[(0,1,2,3)])
 # Continuous shaded podium with open, visible recessed glass between stone ribs.
 band(.18,.45,'SY_V4_StoneEdge',-1.4,cap=True)
 band(.45,5.25,'SY_V4_GlassShadow',.72)
 for j in range(N):
  panel(.55,5.2,j,'SY_V4_LobbyAmber' if j%4 in (0,1) else 'SY_V4_TealGlazing',.62,.08,.93)
  a=ring(.48,.08)[j];b=ring(5.45,.08)[j];B.rod('SY_V4_PorcelainCladding',a,b,.23,10)
 band(5.30,5.65,'SY_V4_ChampagneAluminium',-1.35,cap=True)
 band(5.65,6.42,'SY_V4_PorcelainCladding',-1.05)
 # Tapered curving body has independent window panes, mullions, slab bands and guardrails.
 for f in range(floors):
  lo=podiumH+f*floor;hi=lo+floor
  band(lo,lo+.29,'SY_V4_PorcelainCladding',-.56)
  band(lo+.29,hi-.22,'SY_V4_GlassShadow',.43)
  for j in range(N):
   panel(lo+.46,hi-.40,j,'SY_V4_TealGlazing' if (j+f*3)%13>1 else 'SY_V4_GlassShadow',.31,.045,.945)
   # External capsule balconies at every other room, following twisted contour.
   if (j//2+f//3)%4!=3:
    def shell(z,front):
     a=ring(z,-.88 if front else .27);return a[j],a[(j+1)%N]
    a,b=shell(lo+.26,False);c,d=shell(lo+.26,True)
    B.add('SY_V4_PorcelainCladding',[tuple(v) for v in [a,b,d,c]],[(0,1,2,3)])
    panel(lo+.29,lo+.43,j,'SY_V4_PorcelainCladding',-.89)
    panel(lo+.46,lo+1.38,j,'SY_V4_TealGlazing',-.84,.06,.94)
    for pt in [ring(lo+.43,-.89)[j],ring(lo+.43,-.89)[(j+1)%N]]:
     B.rod('SY_V4_ChampagneAluminium',pt,pt+Vector((0,0,.95)),.032,8)
   if j%2==0:
    a=ring(lo+.31,-.04)[j];b=ring(hi-.12,-.04)[j]
    B.rod('SY_V4_ChampagneAluminium',a,b,.052,8)
  if f%4==0:band(hi-.23,hi+.03,'SY_V4_ChampagneAluminium',-.12)
 roof=podiumH+floors*floor
 band(roof,roof+.88,'SY_V4_PorcelainCladding',-.56,cap=True)
 band(roof+.88,roof+2.1,'SY_V4_GlassShadow',1.85,cap=True)
 band(roof+2.1,roof+2.42,'SY_V4_ChampagneAluminium',2.,cap=True)
 # Roof crown: diagonal metal fins and actual helical top ring, not a flat extrusion.
 for j in range(0,N,2):
  a=ring(roof+1.03,.28)[j];b=ring(roof+3.9,2.1)[(j+1)%N]
  B.rod('SY_V4_ChampagneAluminium',a,b,.09,10)
 band(roof+3.9,roof+4.15,'SY_V4_ChampagneAluminium',2.1)
 coll,obs=B.finish();batches.append((coll,obs))
 return dict(station_m=st,side_m=side,radii_m=[rx,ry],floors=floors,height_m=roof+4.15)
# Distinct long-range silhouette placed on inland lots, not actual named landmark replicas.
lots=[tower(2856,47,17,12.5,16,0),tower(2975,48,12.9,15.2,13,1)]
# Visible parks break the unoccupied polygon beside the existing hotel.
B=Batch('SY_V4_CoastalPublicLandscape')
def bed(framefn,h,x,y,rx,ry,style):
 p=framefn
 N=24;V=[]
 for z,dd in [(.09,0),(.31,0),(.31,.14),(.13,.14)]:
  for j in range(N):
   a=j*math.tau/N;V.append(tuple(p(x+(rx-dd)*math.cos(a),y+(ry-dd)*math.sin(a),z)))
 F=[]
 for k in range(3):
  for j in range(N):F.append((k*N+j,k*N+(j+1)%N,(k+1)*N+(j+1)%N,(k+1)*N+j))
 B.add('SY_V4_StoneEdge',V,F,True)
 B.add('SY_V4_TurfDark',[tuple(p(x,y,.12))]+[tuple(p(x+(rx-.16)*math.cos(j*math.tau/N),y+(ry-.16)*math.sin(j*math.tau/N),.13)) for j in range(N)],[(0,j+1,(j+1)%N+1) for j in range(N)])
 # Clumps of substantial individual tropical arching blade meshes. 
 for q in range(max(12,int(rx*ry*4))):
  a=R.random()*math.tau;rad=math.sqrt(R.random())*.83
  xx=x+rx*rad*math.cos(a);yy=y+ry*rad*math.sin(a)
  height=R.uniform(.35,.92) if style==0 else R.uniform(.22,.57)
  for j in range(5 if style==0 else 3):
   ang=R.random()*math.tau;length=height*R.uniform(.64,1.16);wide=R.uniform(.05,.105) if style==0 else .04
   v=[];f=[]
   for k in range(6):
    t=k/5;hh=height*(math.sin(t*math.pi*.82))*0.90;ll=length*t;w=wide*(math.sin(t*math.pi)**.65)+.001
    v.extend([tuple(p(xx+ll*math.cos(ang)-w*math.sin(ang),yy+ll*math.sin(ang)+w*math.cos(ang),.15+hh)),tuple(p(xx+ll*math.cos(ang)+w*math.sin(ang),yy+ll*math.sin(ang)-w*math.cos(ang),.15+hh))])
   for k in range(5):f.append((k*2,k*2+1,k*2+3,k*2+2))
   B.add('SY_V4_TurfDark' if (q+j)%3 else 'SY_V4_TurfLight',v,f,True)
  if style==1 and q%3==0:
   zz=.35+height
   for j in range(5):
    aa=j*math.tau/5;B.rod('SY_V4_CoralFlowers',p(xx,yy,zz),p(xx+.075*math.cos(aa),yy+.075*math.sin(aa),zz+.075),.032,7)
# Keep sidewalks usable; plant behind sidewalk and in seaside planting edge.
for j,st in enumerate(range(2684,2828,19)):
 p,h=frame(st,21.8);bed(p,h,0,0,4.7,2.05,j%2)
 # bookended benches with actual slats, pavement and feet.
 for yy in (-.52,-.38,-.24,-.10,.04):
  B.box('SY_WeatheredWood',*p(0,-3.05+yy,.64),2.35,.092,.075,h)
 for xx in (-.87,.87):
  B.box('SY_BrushedMetal',*p(xx,-3.42,.34),.12,.52,.58,h)
 p2,h2=frame(st,-19.5,-.10);bed(p2,h2,0,0,2.8,.87,1)
# Original coastal shade pavilion, sculpted tensile membrane with real ribs.
for i,st in enumerate((2725,2772,2810)):
 p,h=frame(st,-27.,-.16)
 B.box('SY_WeatheredWood',*p(0,0,.18),8.6,5.3,.20,h)
 for xx in (-3.75,3.75):
  for yy in (-2.05,2.05):B.rod('SY_V4_ChampagneAluminium',p(xx,yy,.25),p(xx,yy,3.18+(xx>0)*.4),.085,10)
 V=[];F=[];nx=18;ny=8
 for k in range(nx+1):
  u=k/nx;x=-4.05+8.1*u
  for j in range(ny+1):
   v=j/ny;y=-2.32+4.64*v
   z=3.25+.48*u+.76*math.sin(math.pi*u)-.58*math.sin(math.pi*v)*math.sin(math.pi*u)
   V.append(tuple(p(x,y,z)))
 for k in range(nx):
  for j in range(ny):
   q=k*(ny+1)+j;F.append((q,q+ny+1,q+ny+2,q+1))
 B.add('SY_V4_Shell',V,F,True)
 for j in (0,ny):
  for k in range(nx):B.rod('SY_V4_ChampagneAluminium',V[k*(ny+1)+j],V[(k+1)*(ny+1)+j],.035,8)
 for x in (-2.55,0,2.55):
  B.box('SY_WeatheredWood',*p(x,.25,.87),1.4,.58,.09,h)
  for dx in (-.51,.51):B.box('SY_BrushedMetal',*p(x+dx,.25,.50),.085,.50,.69,h)
coll,obs=B.finish();batches.append((coll,obs))
# Actual geometry road avoidance test. Original route and all road data unchanged.
kd=KDTree(1781)
for j in range(2500,4281):
 p,h=frame(j,0,0);pt=p(0,0,0);kd.insert(Vector((pt.x,pt.y,0)),j)
kd.balance()
verts=[v for _,obs in batches for o in obs for v in o.data.vertices]
clear=min(kd.find(Vector((v.co.x,v.co.y,0)))[2] for v in verts)
assert clear>14.,clear
bad=sum(f.area<1e-10 for _,obs in batches for o in obs for f in o.data.polygons)
assert bad==0,bad
tri=sum(sum(len(f.vertices)-2 for f in o.data.polygons) for _,obs in batches for o in obs)
receipt=dict(scope='2700–3000m bay skyline and foreground localized art sample',lots=lots,groups=[c.name for c,_ in batches],meshes=sum(len(o) for _,o in batches),triangles=tri,minimum_vertex_centerline_clearance_m=clear,degenerate_faces=bad,status='offline Blender design V4 only; original route and vehicle untouched')
(OUT/'bay_geometry_receipt.json').write_text(json.dumps(receipt,indent=2));print(receipt,flush=True)
# Original coastal viewing camera locked; only second creative inspection camera added.
s.camera=bpy.data.objects['SY_Drive_Beach'];s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100;s.render.threads_mode='FIXED';s.render.threads=5;s.cycles.samples=32;s.cycles.use_denoising=False
p,h=frame(2850,-13,0)
q,h=frame(2856,47,0);d=bpy.data.cameras.new('SY_V4_TowerReview');d.lens=35;d.clip_end=2000
cam=bpy.data.objects.new(d.name,d);s.collection.objects.link(cam);cam.location=p(0,0,2.5);cam.rotation_euler=(q(0,0,34)-cam.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Sanya_V4_Bay_Study.blend'),compress=True)
s.render.filepath=str(OUT/'v4_beach_day.png');bpy.ops.render.render(write_still=True)
s.camera=cam;s.render.filepath=str(OUT/'v4_tower_day.png');bpy.ops.render.render(write_still=True)
