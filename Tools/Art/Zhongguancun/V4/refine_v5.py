"""V5 reference-directed street art revision from V4 scene: actual geometry and CC0 texture nodes."""
import bpy,bmesh,math,random,sys,json
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mesh_utils import Batch,mat
M=bpy.data.materials;s=bpy.context.scene
OUT=Path(sys.argv[sys.argv.index('--')+1]);OUT.mkdir(parents=True,exist_ok=True)
R=random.Random(90317)
if not M.get('Aluminum'):mat('Aluminum',(.33,.37,.39),.29,.78)
base=Path(__file__).resolve().parent;T=base/'textures';lock=json.loads((T/'texture_lock.json').read_text())
def image(a,slot,non=False):
 e=next(q for q in lock if q['asset']==a and q['slot']==slot)
 im=bpy.data.images.load(str(T/e['file']),check_existing=True);im.colorspace_settings.name='Non-Color' if non else 'Linear Rec.709' if slot=='hdri' else 'sRGB';im.use_fake_user=True;return im
# Era facade: reference photo shows tiled area between recessed individual ribbon-window groups,
# not a blue curtainwall. Remove only pre-existing upper curtain window meshes, retaining core,
# ground-floor interiors, AC units and rooftop silhouette.
era=bpy.data.collections['ZGC_HAIDIAN_ERA_NETWORK_STUDY']
for o in list(era.objects):
 if o.type!='MESH' or not o.data.materials:continue
 name=o.data.materials[0].name
 if name not in ('Glass_Cyan','Glass_Grey','Glass_Blue','Curtain_Dark','Office_Lit','Pale_Blind'):continue
 bm=bmesh.new();bm.from_mesh(o.data);dead=[v for v in bm.verts if v.co.z>5.55]
 if dead:bmesh.ops.delete(bm,geom=dead,context='VERTS');bm.to_mesh(o.data);o.data.update()
 bm.free()
 if not o.data.polygons:bpy.data.objects.remove(o,do_unlink=True)
for i,(c,rough) in enumerate([((.043,.072,.081),.16),((.055,.077,.077),.18),((.075,.093,.092),.22),((.032,.047,.058),.15)]):
 m=M['Glass_Grey'].copy();m.name=f'V5_Era_Glass_{i}';p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=.16;p.inputs['Coat Weight'].default_value=.45;p.inputs['Coat Roughness'].default_value=.12
 for l in list(p.inputs['Roughness'].links):m.node_tree.links.remove(l)
 p.inputs['Roughness'].default_value=rough
mat('V5_Recess_Frame',(.22,.23,.22),.63,.15)
mat('V5_Era_Sill',(.38,.40,.38),.78)
B=Batch('V5_EraWindows')
for index,(x,y,w,d,z,h,rows) in enumerate(((310,39,52,24,5.6,26,7),(360,37,42,22,5.6,19,5),(304,61,36,18,5.6,34,9))):
 ph=h/rows
 for f in range(4):
  horizontal=f<2;sg=1 if f%2==0 else -1;span=w if horizontal else d
  nb=round(span/(3.2 if horizontal else 2.9));pitch=span/nb
  def strip(mat,u,zz,ww,dep,hh,depth):
   if horizontal:B.box(mat,x+u,y+sg*(d/2+depth),zz,ww,dep,hh)
   else:B.box(mat,x+sg*(w/2+depth),y+u,zz,dep,ww,hh)
  for j in range(rows):
   zz=z+(j+.50)*ph
   for i in range(nb):
    u=-span/2+(i+.5)*pitch
    # Large windows in West wing, compact paired windows in East wing.
    groupwidth=pitch*(.69 if index==0 else .61 if index==1 else .72)
    hh=ph*(.48 if index==1 else .58)
    # Build an actual continuous cladding wall around openings. Glass is behind the tile plane.
    wall_height=(ph-hh)/2
    strip('Tile_Ivory',u,zz+(hh+wall_height)/2,pitch+.008,.24,wall_height+.02,-.012)
    strip('Tile_Ivory',u,zz-(hh+wall_height)/2,pitch+.008,.24,wall_height+.02,-.012)
    gap=(pitch-groupwidth)/2
    strip('Tile_Ivory',u-(groupwidth+gap)/2,zz,gap+.008,.24,hh,-.012)
    strip('Tile_Ivory',u+(groupwidth+gap)/2,zz,gap+.008,.24,hh,-.012)
    strip('V5_Recess_Frame',u,zz,groupwidth,.105,hh,-.067)
    # Two horizontal sections and thinner glass mullions, actual recess depth.
    for k in (-1,1):
     uu=u+k*groupwidth*.247
     mm=f'V5_Era_Glass_{R.choices(range(4),[5,6,2,3])[0]}'
     strip(mm,uu,zz,groupwidth*.46,.045,hh-.13,-.006)
    strip('Aluminum',u,zz,.052,.08,hh,.020)
    strip('Aluminum',u,zz+hh*.17,groupwidth-.10,.08,.052,.023)
    strip('V5_Era_Sill',u,zz-hh*.51,groupwidth+.12,.22,.07,.105)
    if (i*13+j*7+f*3)%17==0:
     strip('Pale_Blind',u+groupwidth*.24,zz+hh*.25,groupwidth*.40,.025,hh*.24,.025)
   # Pale tile piers and distinct floor lines, not a continuous blue ribbon.
   for i in range(1,nb):
    u=-span/2+i*pitch
    if i%3==0:strip('Tile_Ivory',u,zz,.24,.31,ph,.12)
B.finish(era)

# Larger, legible storefront typography on distinct boards, original labels.
# The old tiny labels are deleted only where mounted in the shop sign zone.
for o in list(era.objects):
 if o.type=='MESH' and o.data.materials and o.data.materials[0].name=='Sign_White':
  bm=bmesh.new();bm.from_mesh(o.data);dead=[v for v in bm.verts if 4.06<v.co.z<5.0 and 24.63<v.co.y<25.0]
  if dead:bmesh.ops.delete(bm,geom=dead,context='VERTS');bm.to_mesh(o.data);o.data.update()
  bm.free()
  if not o.data.polygons:bpy.data.objects.remove(o,do_unlink=True)
B=Batch('V5_Era_ShopDetail')
fontpath=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
font=bpy.data.fonts.load(str(fontpath)) if fontpath.is_file() else None
def letters(text,latin,loc,size,material='Sign_White'):
 c=bpy.data.curves.new('V5OriginalShopText','FONT');c.body=text if font else latin
 if font:c.font=font
 c.size=size;c.align_x='CENTER';c.align_y='CENTER';c.extrude=.019;c.resolution_u=4
 o=bpy.data.objects.new(c.name,c);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(pi/2,0,0);bpy.context.view_layer.update()
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
 B.add(material,[tuple(o.matrix_world@v.co) for v in m.vertices],[tuple(p.vertices) for p in m.polygons]);ev.to_mesh_clear();bpy.data.objects.remove(o,do_unlink=True);bpy.data.curves.remove(c)
names=[('家常菜','DINER'),('手擀面','NOODLES'),('咖啡','COFFEE'),('便利超市','MARKET'),('街坊小馆','BISTRO'),('图文快印','PRINT'),('手工面包','BAKERY'),('茶饮','TEA'),('家常菜','KITCHEN'),('鲜花','FLOWERS'),('图书','BOOKS'),('特色小吃','SNACKS'),('便利超市','MARKET'),('早餐','BREAKFAST'),('面包房','BREAD'),('鲜果','FRUIT')]
for i,(name,latin) in enumerate(names):
 x=286+i*5.7
 letters(name,latin,(x,24.67,4.52),.90 if len(name)<=3 else .77)
 # A variety of small door-side accessories and two projecting perpendicular boards.
 if i%3==0:
  B.box('Wood',x+1.75,23.30,.74,.75,.50,.055)
  for d in (-.24,.24):B.rod('Metal_Charcoal',(x+1.75+d,23.30,.11),(x+1.75+d,23.30,.73),.025,8)
  B.box('Sign_White',x+1.75,23.27,.81,.55,.35,.08)
 if i%4==1:
  B.box('Red_Awning',x-2.01,23.72,3.13,.34,.58,1.38)
  B.box('Metal_Charcoal',x-2.01,24.10,3.8,.06,.72,.09)
 if i in (1,5,12,14):
  B.box('Ceramic_Shop',x-1.72,24.04,.62,1.3,.69,.96)
  B.box('Glass_Door',x-1.72,23.67,.67,1.1,.08,.74)
B.finish(era)

# Road wear from real CC0 asphalt, non-uniform blend by low-frequency patch noise.
m=M['Asphalt'];n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
prev=p.inputs['Base Color'].links[0].from_socket
uv=n.new('ShaderNodeTexCoord');mul=n.new('ShaderNodeVectorMath');mul.operation='SCALE';mul.inputs['Scale'].default_value=.95;l.new(uv.outputs['UV'],mul.inputs[0])
t=n.new('ShaderNodeTexImage');t.image=image('asphalt_02','Diffuse');l.new(mul.outputs[0],t.inputs['Vector'])
geo=n.new('ShaderNodeNewGeometry');noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=.075;noise.inputs['Detail'].default_value=2.6;l.new(geo.outputs['Position'],noise.inputs['Vector'])
r=n.new('ShaderNodeMapRange');r.inputs['From Min'].default_value=.44;r.inputs['From Max'].default_value=.71;r.inputs['To Min'].default_value=.0;r.inputs['To Max'].default_value=.72;l.new(noise.outputs['Fac'],r.inputs['Value'])
mix=n.new('ShaderNodeMixRGB');l.new(r.outputs[0],mix.inputs[0]);l.new(prev,mix.inputs[1]);l.new(t.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],p.inputs['Base Color'])
for name in ('Marking_White','Marking_Yellow'):
 m=M[name];n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF');col=p.inputs['Base Color'];prev=col.links[0].from_socket if col.is_linked else tuple(col.default_value)
 g=n.new('ShaderNodeNewGeometry');q=n.new('ShaderNodeTexNoise');q.inputs['Scale'].default_value=45;q.inputs['Detail'].default_value=2;l.new(g.outputs['Position'],q.inputs['Vector'])
 ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.35;ramp.color_ramp.elements[1].position=.57;ramp.color_ramp.elements[0].color=(.40,.40,.40,1);ramp.color_ramp.elements[1].color=(1,1,1,1);l.new(q.outputs['Fac'],ramp.inputs[0])
 mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1.;l.new(ramp.outputs[0],mix.inputs[2])
 if hasattr(prev,'node'):l.new(prev,mix.inputs[1])
 else:mix.inputs[1].default_value=prev
 l.new(mix.outputs[0],col)
# In reflection rays only, use CC0 city HDRI as environment reflection reference.
# Direct camera continues to see genuine sky; urban image must not act as Beijing backplate.
w=s.world;n=w.node_tree.nodes;l=w.node_tree.links;bg=n['V4_Background'];out=next(x for x in n if x.type=='OUTPUT_WORLD')
other=n.new('ShaderNodeTexEnvironment');other.name='V5_ReflectionEnvironment';other.image=image('urban_street_01','hdri')
coord=n.new('ShaderNodeTexCoord');rot=n.new('ShaderNodeMapping');rot.inputs['Rotation'].default_value=(0,0,math.radians(35));l.new(coord.outputs['Normal'],rot.inputs[0]);l.new(rot.outputs[0],other.inputs['Vector'])
obg=n.new('ShaderNodeBackground');obg.name='V5_ReflectionBackground';obg.inputs['Strength'].default_value=.90;l.new(other.outputs[0],obg.inputs[0])
path=n.new('ShaderNodeLightPath');mix=n.new('ShaderNodeMixShader');mix.name='V5_GlossyWorldMix';l.new(path.outputs['Is Glossy Ray'],mix.inputs[0]);l.new(bg.outputs[0],mix.inputs[1]);l.new(obg.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs['Surface'])
# More mature street trees. Leaf atlas is CC0; branches are original geometry.
old=bpy.data.collections.get('ZGC_TREES')
if old:old.hide_render=True
lm=mat('V5_LeafAtlas',(.19,.29,.08),.68)
n=lm.node_tree.nodes;l=lm.node_tree.links;p=n.get('Principled BSDF');o=n.get('Material Output')
uv=n.new('ShaderNodeTexCoord');diff=n.new('ShaderNodeTexImage');diff.image=image('tree_small_02','leaves_diff');l.new(uv.outputs['UV'],diff.inputs['Vector'])
alpha=n.new('ShaderNodeTexImage');alpha.image=image('tree_small_02','leaves_alpha',True);l.new(uv.outputs['UV'],alpha.inputs['Vector']);l.new(diff.outputs['Color'],p.inputs['Base Color'])
tr=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader');l.new(alpha.outputs['Color'],mix.inputs[0]);l.new(tr.outputs[0],mix.inputs[1]);l.new(p.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],o.inputs['Surface']);p.inputs['Subsurface Weight'].default_value=.057
# Triangles/UV are explicit: every branch card maps only the leafy part of the atlas.
B=Batch('V5_MatureStreetTrees',True);V=[];F=[];UV=[]
def card(center,w,h,angle):
 c=Vector(center);u=Vector((cos(angle),sin(angle),R.uniform(-.7,.7))).normalized()*w/2;v=Vector((-sin(angle)*R.uniform(.65,1.0),cos(angle)*R.uniform(.65,1.0),R.uniform(-.70,.85))).normalized()*h/2;i=len(V)
 V.extend([tuple(c-u-v),tuple(c+u-v),tuple(c+u+v),tuple(c-u+v)]);F.append((i,i+1,i+2,i+3));UV.extend([(0,.02),(.80,.02),(.80,.98),(0,.98)])
def tree(x,y,h,r):
 B.rod('Bark',(x,y,.10),(x+.12,y-.07,h*.73),.18,15)
 for i in range(13):
  a=2*pi*i/13+R.uniform(-.24,.24);rad=r*R.uniform(.32,1.0);tip=(x+rad*cos(a),y+rad*sin(a),h*R.uniform(.59,1.05))
  mid=(x+rad*.40*cos(a),y+rad*.40*sin(a),h*.57)
  B.rod('Bark',(x,y,h*R.uniform(.34,.48)),mid,.067,9);B.rod('Bark',mid,tip,.035,8)
  for k in range(3):
   phi=a+(k-1)*.75;tc=(tip[0]+r*.32*cos(phi),tip[1]+r*.32*sin(phi),tip[2]+R.uniform(-.6,.4));B.rod('Bark',mid,tc,.021,7)
  for j in range(165):
   u=R.uniform(-1,1);theta=R.uniform(0,2*pi);rr=r*.57*R.random()**(1/3);rxy=rr*math.sqrt(1-u*u)
   p=(tip[0]+rxy*cos(theta),tip[1]+rxy*sin(theta),tip[2]+rr*u*.70)
   card(p,R.uniform(.24,.49),R.uniform(.25,.52),R.uniform(0,2*pi))
for origin in (0,330):
 for side in (-1,1):
  for i,x in enumerate(range(-112,132,25)):
   tree(origin+x+R.uniform(-1.3,1.3),side*(14.3+R.uniform(-.38,.38)),R.uniform(7.1,10.7),R.uniform(2.0,3.3))
# Continue foliage near the additional backdrop.
for x in range(468,600,26):
 for side in (-1,1):tree(x,side*14.3,R.uniform(7,10),R.uniform(2.1,3.0))
coll,_=B.finish()
me=bpy.data.meshes.new('V5_MatureStreetTreeCards');me.from_pydata(V,[],F);me.update();ob=bpy.data.objects.new(me.name,me);coll.objects.link(ob);me.materials.append(lm);ob['preview_only']=True;ob['asset_group']=coll.name
u=me.uv_layers.new(name='UV0');ex=me.color_attributes.new(name='Exposure',type='FLOAT_COLOR',domain='CORNER')
for p in me.polygons:
 for i,j in enumerate(p.loop_indices):u.data[j].uv=UV[p.index*4+i];ex.data[j].color=(.65,.65,.4,1)
# Generic original parked vehicles, scaled wheels and curved bodies, only visual-context placement.
for name,c in [('V5_CarIvory',(.62,.61,.53)),('V5_CarSilver',(.34,.39,.42)),('V5_CarSlate',(.047,.068,.096)),('V5_CarWine',(.20,.032,.025)),('V5_CarBlue',(.04,.14,.25))]:
 m=mat(name,c,.23,.46);p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Coat Weight'].default_value=.65;p.inputs['Coat Roughness'].default_value=.09
mat('V5_CarGlass',(.028,.055,.067),.12,.27)
mat('V5_CarTire',(.019,.020,.019),.88)
mat('V5_CarLamp',(.58,.62,.68),.20,.18)
mat('V5_CarTail',(.49,.012,.009),.21,.12)
B=Batch('V5_GenericParkedVehicles',True)
def vehicle(x,y,paint,scale=1.0):
 # Radius-varying ring sections create a genuine rounded surface, rather than box car.
 sections=[(-2.28,.60,.33,.72),(-2.05,.78,.26,.84),(-1.70,.89,.26,.87),(-.95,.91,.26,1.00),(.86,.88,.26,.95),(1.62,.86,.26,.82),(2.03,.76,.28,.79),(2.22,.58,.36,.68)]
 vv=[];faces=[];N=12
 for xx,rad,lo,hi in sections:
  for j in range(N):
   a=math.tau*j/N;vv.append((x+xx*scale,y+rad*cos(a)*scale,.09+(lo+(hi-lo)*(.5+.5*sin(a)))*scale))
 for j in range(len(sections)-1):
  for k in range(N):faces.append((j*N+k,j*N+(k+1)%N,(j+1)*N+(k+1)%N,(j+1)*N+k))
 faces.extend([tuple(reversed(range(N))),tuple((len(sections)-1)*N+j for j in range(N))]);B.add(paint,vv,faces,True)
 # Raised curved cabin, separate glazed sides, windscreens and slim roof.
 ring=[(-1.22,.67,.98),(-.76,.70,1.36),(-.29,.66,1.54),(.64,.65,1.53),(1.09,.69,1.14),(1.24,.71,.96)]
 for i in range(len(ring)-1):
  a,b=ring[i],ring[i+1]
  for side in (-1,1):
   B.add('V5_CarGlass',[(x+a[0]*scale,y+side*a[1]*scale,.09+a[2]*scale),(x+b[0]*scale,y+side*b[1]*scale,.09+b[2]*scale),(x+b[0]*scale,y+side*.76*scale,.09+.93*scale),(x+a[0]*scale,y+side*.76*scale,.09+.93*scale)],[(0,1,2,3)])
  # front/rear windscreens and roof as smooth sloped strips.
  aa='V5_CarGlass' if i in (0,1,3,4) else paint
  B.add(aa,[(x+a[0]*scale,y-a[1]*scale,.09+a[2]*scale),(x+b[0]*scale,y-b[1]*scale,.09+b[2]*scale),(x+b[0]*scale,y+b[1]*scale,.09+b[2]*scale),(x+a[0]*scale,y+a[1]*scale,.09+a[2]*scale)],[(0,1,2,3)])
 for dx in (-1.43,1.40):
  for side in (-1,1):
   q=(x+dx*scale,y+side*.84*scale,.36*scale+.09)
   B.rod('V5_CarTire',(q[0],q[1]-side*.13*scale,q[2]),(q[0],q[1]+side*.13*scale,q[2]),.33*scale,24)
   B.rod('Aluminum',(q[0],q[1]+side*.135*scale,q[2]),(q[0],q[1]+side*.142*scale,q[2]),.205*scale,16)
   for a in range(5):
    a*=math.tau/5
    B.rod('Metal_Charcoal',(q[0]+.035*cos(a),q[1]+side*.148*scale,q[2]+.035*sin(a)),(q[0]+.17*cos(a)*scale,q[1]+side*.148*scale,q[2]+.17*sin(a)*scale),.018,7)
 for side in (-1,1):
  B.box('V5_CarLamp',x+2.04*scale,y+side*.55*scale,.76*scale+.09,.21*scale,.38*scale,.13*scale)
  B.box('V5_CarTail',x-2.06*scale,y+side*.55*scale,.71*scale+.09,.18*scale,.44*scale,.14*scale)
  B.box(paint,x+.70*scale,y+side*.91*scale,1.16*scale+.09,.25*scale,.25*scale,.10*scale)
  B.rod('Metal_Charcoal',(x+.10*scale,y+side*.82*scale,1.00*scale+.09),(x+.14*scale,y+side*.82*scale,1.47*scale+.09),.037*scale,8)
  B.box('Aluminum',x-.40*scale,y+side*.91*scale,.92*scale+.09,.22*scale,.05,.045)
 B.box('Metal_Charcoal',x+2.16*scale,y,.55*scale+.09,.09,.75*scale,.16*scale)
 B.box('Sign_White',x-2.21*scale,y,.53*scale+.09,.025,.44*scale,.12*scale)
for i,(x,y) in enumerate([(263,19.4),(269,19.4),(297,19.4),(331,19.4),(344,19.4),(369,19.4),(386,19.7),(415,19.6),(277,-18.9),(289,-18.9),(354,-18.9),(384,-18.9),(426,-19.0)]):
 vehicle(x,y,['V5_CarIvory','V5_CarSlate','V5_CarSilver','V5_CarWine','V5_CarBlue'][i%5],R.uniform(.91,1.07))
B.finish()
# Roadside clutter with individually spaced planters, utility boxes and bicycle silhouettes.
B=Batch('V5_StreetFurniture',True)
for i,x in enumerate((277,321,352,394,445,487,526,565)):
 for side in (-1,1):
  y=side*17.0;B.box('Planter_Concrete',x,y,.34,2.4,1.35,.68)
  B.box('Soil',x,y,.70,2.19,1.14,.04)
  for j in range(44):
   xx=x+R.uniform(-.94,.94);yy=y+R.uniform(-.49,.49);z=R.uniform(.76,1.13);a=R.uniform(0,math.tau);u=.16*Vector((cos(a),sin(a),.4));v=.13*Vector((-sin(a),cos(a),.3));p=Vector((xx,yy,z));B.add('Leaf_'+str(j%5),[tuple(p-u),tuple(p+v),tuple(p+u),tuple(p-v)],[(0,1,2,3)])
for i,(x,y) in enumerate([(307,22),(316,22),(320,22),(346,22),(350,22),(357,22),(437,22),(440,22)]):
 # Bicycle wheels (spokes), simple compact geometric model.
 radius=.32
 for dx in (-.55,.55):
  cx=x+dx;zz=.42
  for j in range(20):
   a=j*math.tau/20;b=(j+1)*math.tau/20
   B.rod('V5_CarTire',(cx+radius*cos(a),y,zz+radius*sin(a)),(cx+radius*cos(b),y,zz+radius*sin(b)),.027,6)
  for j in range(8):
   a=j*math.tau/8;B.rod('Aluminum',(cx,y,zz),(cx+(radius-.03)*cos(a),y,zz+(radius-.03)*sin(a)),.007,5)
 C=(x-.07,y,.51);A=(x-.32,y,1.05);D=(x+.47,y,.92);E=(x-.55,y,.42);F=(x+.55,y,.42)
 paint=('Red_Awning','Green_Awning','Metal_Charcoal')[i%3]
 for a,b in ((A,C),(A,E),(E,C),(C,D),(D,A),(D,F)):B.rod(paint,a,b,.024,7)
 B.rod('Metal_Charcoal',A,(A[0],A[1],1.15),.020,7);B.box('Rubber' if M.get('Rubber') else 'Metal_Charcoal',A[0],y,1.16,.24,.11,.06)
 B.rod('Metal_Charcoal',D,(D[0],D[1],1.23),.023,7);B.rod('Metal_Charcoal',(D[0],y-.19,1.23),(D[0],y+.19,1.23),.021,8)
for i,x in enumerate((256,301,337,400,448,501)):
 B.box('Metal_Charcoal',x,18.2,.74,.49,.46,1.4)
 B.box('Stone_Gray',x,18.2,1.48,.55,.50,.08)
 B.box('Sign_White',x,17.96,.93,.17,.012,.23)
B.finish()
# Distant fictional skyline closes the transparent horizon without making a fake surveyed city.
for i,(x,y,w,d,h) in enumerate([(629,78,42,36,75),(668,-86,56,43,92),(648,145,46,39,106),(708,54,33,34,64),(730,-40,49,38,81),(680,-145,58,41,51),(770,96,61,41,116),(746,153,54,52,78)]):
 B=Batch('V5_DistantUrbanContext_'+str(i),True);B.box('Stone_Gray',x,y,h/2,w,d,h)
 for j in range(int(h/4)):
  z=3.5+j*4
  for side in (-1,1):B.box('Glass_Grey',x,y+side*(d/2+.06),z,w-.7,.11,2.4)
  for side in (-1,1):B.box('Glass_Blue',x+side*(w/2+.06),y,z,.11,d-.7,2.4)
 B.finish()
# Additional close study camera of public neighboring tower (not route alignment).
d=bpy.data.cameras.new('V5_Yuanzhong_Study');d.lens=32;d.clip_end=2000
ob=bpy.data.objects.new(d.name,d);s.collection.objects.link(ob);ob.location=(465,6,3.3);ob.rotation_euler=(Vector((419,84,41))-ob.location).to_track_quat('-Z','Y').to_euler()
d=bpy.data.cameras.new('V5_EraFront');d.lens=30;d.clip_end=1500
ob=bpy.data.objects.new(d.name,d);s.collection.objects.link(ob);ob.location=(351,-7.5,4.0);ob.rotation_euler=(Vector((354,28,19))-ob.location).to_track_quat('-Z','Y').to_euler()
# Tessellated text curves may emit coincident/zero-area triangles. Clean the visible source,
# not just the export; only these newly authored glyph meshes are affected.
for o in era.objects:
 if o.type!='MESH' or not (o.name.startswith('V4_EraName_V4_RoofSign_Red') or o.name.startswith('V5_Era_ShopDetail_Sign_White')):continue
 bm=bmesh.new();bm.from_mesh(o.data)
 bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-6)
 bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=1e-7)
 bmesh.ops.triangulate(bm,faces=list(bm.faces))
 bad=[f for f in bm.faces if f.calc_area()<1e-7]
 if bad:bmesh.ops.delete(bm,geom=bad,context='FACES_ONLY')
 loose=[e for e in bm.edges if not e.link_faces]
 if loose:bmesh.ops.delete(bm,geom=loose,context='EDGES')
 verts=[v for v in bm.verts if not v.link_edges]
 if verts:bmesh.ops.delete(bm,geom=verts,context='VERTS')
 bm.to_mesh(o.data);bm.free();o.data.update()
 # Blender mesh evaluation at world-coordinate magnitude can round tiny glyph slivers to zero.
 bad={f.index for f in o.data.polygons if f.area<1e-10}
 if bad:
  bm=bmesh.new();bm.from_mesh(o.data);bm.faces.ensure_lookup_table();bmesh.ops.delete(bm,geom=[bm.faces[i] for i in bad],context='FACES_ONLY');bm.to_mesh(o.data);bm.free();o.data.update()
 assert all(f.area>=1e-10 for f in o.data.polygons),o.name

# Update manifest and keep original camera comparison.
p=OUT.parent/'v4'/'manifest.json';doc=json.loads(p.read_text());doc['status']='v5_art_candidate_visual_gate_pending';doc['weather']='V4/V5 Blender node controls only, no UE implementation';doc['asset_provenance']+='; urban_street_01 CC0 HDRI for glossy reflection only, not street backplate; original generic parked vehicles and bikes preview only.';doc['materials']=sorted({m.name for o in s.objects if o.type=='MESH' for m in o.data.materials if m})
export=[o for o in s.objects if o.type=='MESH' and not o.get('preview_only') and len(o.data.polygons)]
doc.update(mesh_objects=len(export),vertices=sum(len(o.data.vertices) for o in export),polygons=sum(len(o.data.polygons) for o in export),triangles=sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in export))
(OUT/'manifest.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2))
s.camera=bpy.data.objects['Era_Facade'];bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'zhongguancun_study.blend'),compress=True)
print('V5 saved',len(s.objects),'actual mesh/scene objects',flush=True)
