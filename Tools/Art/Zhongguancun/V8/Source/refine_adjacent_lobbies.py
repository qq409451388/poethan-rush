"""V8b adjacent public building studies: physically opened ground-floor podiums, actual
interior geometry, door/window assemblies and weather-aware material slots. Retain V6 silhouette.
New original interior arrangement is an artistic approximation, not surveyed or claimed actual businesses."""
import bpy,sys,math,json,random,bmesh
from pathlib import Path
from mathutils import Vector,Matrix
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]);O.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(Path(__file__).resolve().parent));from mesh_utils import Batch
M=bpy.data.materials;s=bpy.context.scene;R=random.Random(120625)
# Localized building library may omit unused V5 material datablocks. Append the exact
# user-authorized archived scene materials, with their packed PBR maps, when required.
required=['Shop_Glass','Lamp_Diffuser','Wood','Stone_Light','Metal_Charcoal','Ceramic_Shop','Sign_White','Red_Awning','Lobby_Stone','Interior_Dark','Steel_Satin']
with bpy.data.libraries.load(str(Path(A[1]).resolve()),link=False) as (a,b):
 b.materials=[x for x in required if x not in M and x in a.materials]
assert all(M.get(x) for x in required),[x for x in required if not M.get(x)]

for o in list(s.objects):
 if o.type in ('CAMERA','LIGHT') or o.name.startswith('V6_AssetReviewGround'):
  bpy.data.objects.remove(o,do_unlink=True)
specs=[('ZGC_HAIDIAN_HAIXING_STUDY','ZGC_HAIDIAN_HAIXING_V8_STUDY',96.,38.,3.82,14.2,24),('ZGC_SUZHOU_CHANGYUAN_STUDY','ZGC_SUZHOU_CHANGYUAN_V8_STUDY',85.,40.,3.30,10.,20)]
def copy_material(name,base,color=None,rough=None,metal=None,emit=None):
 m=M[base].copy();m.name=name;p=m.node_tree.nodes.get('Principled BSDF')
 for k,v in [('Base Color',color),('Roughness',rough),('Metallic',metal),('Emission Strength',emit)]:
  if v is not None and p and k in p.inputs and not p.inputs[k].is_linked:p.inputs[k].default_value=v
 return m
glass=copy_material('V8_LobbyGlass','Shop_Glass',(.15,.21,.23,1),.12,.02)
for q in glass.node_tree.nodes:
 if q.type=='MIX_SHADER':q.inputs[0].default_value=.72
pr=glass.node_tree.nodes.get('Principled BSDF');pr.inputs['Coat Weight'].default_value=.3;pr.inputs['Coat Roughness'].default_value=.1
copy_material('V8_LobbyLight','Lamp_Diffuser',(.93,.85,.67,1),.32,0,1.1)
copy_material('V8_LobbyWood','Wood',(.22,.095,.035,1),.55)
copy_material('V8_LobbyCream','Stone_Light',(.68,.65,.57,1),.57)
copy_material('V8_LobbyDark','Metal_Charcoal',(.055,.062,.069,1),.44,.45)
copy_material('V8_LobbyMutedGreen','Ceramic_Shop',(.10,.22,.16,1),.68)
copy_material('V8_LobbyTerracotta','Ceramic_Shop',(.31,.095,.055,1),.64)
copy_material('V8_LobbyBookBlue','Ceramic_Shop',(.07,.18,.30,1),.71)
copy_material('V8_LobbyBookTan','Ceramic_Shop',(.38,.29,.16,1),.71)
copy_material('V8_LobbyPaper','Sign_White',(.74,.70,.61,1),.73)
copy_material('V8_LobbySign','Sign_White',(.8,.76,.66,1),.46)
copy_material('V8_LobbyAccent','Red_Awning',(.36,.07,.036,1),.51)
fontp=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc');font=bpy.data.fonts.load(str(fontp)) if fontp.is_file() else None
def text(B,txt,fallback,x,y,z,size,side,mat='V8_LobbySign'):
 t=bpy.data.curves.new('V8LobbyText','FONT');t.body=txt if font else fallback;t.size=size;t.align_x='CENTER';t.align_y='CENTER';t.resolution_u=3;t.extrude=.012
 if font:t.font=font
 o=bpy.data.objects.new(t.name,t);s.collection.objects.link(o);o.location=(x,y,z);o.rotation_euler=(math.pi/2,0,0 if side<0 else math.pi);bpy.context.view_layer.update()
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();B.add(mat,[tuple(o.matrix_world@v.co) for v in me.vertices],[tuple(f.vertices) for f in me.polygons if f.area>1e-10]);ev.to_mesh_clear();bpy.data.objects.remove(o,do_unlink=True);bpy.data.curves.remove(t)
def bounds(obs):
 vs=[o.matrix_world@v.co for o in obs for v in o.data.vertices];return [Vector(tuple(min(x[i] for x in vs) for i in range(3))),Vector(tuple(max(x[i] for x in vs) for i in range(3)))]
def comps(me):
 edges=[[] for _ in me.vertices]
 for e in me.edges: a,b=e.vertices;edges[a].append(b);edges[b].append(a)
 seen=set()
 for i in range(len(edges)):
  if i in seen:continue
  group=[];stack=[i];seen.add(i)
  while stack:
   j=stack.pop();group.append(j)
   for k in edges[j]:
    if k not in seen:seen.add(k);stack.append(k)
  yield group
receipts=[];allcols=[]
for old,name,pw,pd,low,H,nb in specs:
 c=bpy.data.collections[old];c.name=name;c.hide_render=False;c.hide_viewport=False
 obs=[o for o in c.objects if o.type=='MESH'];before=[list(x) for x in bounds(obs)]
 for o in obs:o.hide_render=False;o.hide_viewport=False;o.hide_set(False)
 # Physically open lower storey by moving ONLY vertices of the exact original exterior
 # solid podium core at z=0 to the underside of its second-floor slab.
 shade=next(o for o in obs if 'V6_GlassShade' in o.name);me=shade.data;changed=[]
 for idxs in comps(me):
  v=[me.vertices[i].co for i in idxs];lo=Vector(tuple(min(k[j] for k in v) for j in range(3)));hi=Vector(tuple(max(k[j] for k in v) for j in range(3)))
  if hi.x-lo.x>pw-1.2 and hi.y-lo.y>pd-1.2 and abs(lo.z)<.001 and abs(hi.z-H)<.001:
   assert len(idxs)==8,(old,len(idxs));move=[i for i in idxs if me.vertices[i].co.z<.01];assert len(move)==4
   for i in move:me.vertices[i].co.z=low
   changed.append(dict(component_bounds_before=[list(lo),list(hi)],vertices_moved=move,new_lower_height_m=low))
 assert len(changed)==1,(old,changed)
 me.update()
 # Convert actual lower-level external glazed panes only. Upper facade geometry untouched.
 curtain=next(o for o in obs if 'V6_CurtainBlue' in o.name);me=curtain.data;idx=len(me.materials);me.materials.append(glass);count=0
 for p in me.polygons:
  v=[me.vertices[i].co for i in p.vertices];cx=sum(x.x for x in v)/len(v);cy=sum(x.y for x in v)/len(v);maxz=max(x.z for x in v)
  if maxz<low+.04 and abs(abs(cy)-pd/2)<.33:
   p.material_index=idx;count+=1
 assert count>=nb*2*5,(name,count)
 B=Batch(name+'_GroundInterior')
 # Concealed core, upper slab and actual floor; a 4.5-to-5.1m deep retail/lobby strip on either side.
 depth=4.7 if 'HAIXING' in name else 4.85;front=pd/2;inner=front-depth
 B.box('Interior_Dark',0,0,low/2-.025,pw-.85,pd-2*depth,low-.05)
 pitch=pw/nb
 for side in (-1,1):
  Y=lambda v:side*v
  def bx(m,x,y,z,w,d,h):B.box(m,x,Y(y),z,w,d,h)
  # continuous actual interior floor and suspended ceiling.
  bx('Lobby_Stone',0,front-depth/2,.095,pw-.42,depth+.03,.16)
  bx('V8_LobbyCream',0,front-depth/2,low-.19,pw-.40,depth-.04,.17)
  # rear wall treated as off-white / wood instead of completely dark slab.
  bx('V8_LobbyCream',0,inner+.04,low/2,pw-.50,.12,low-.20)
  # Every storefront actual door frame/pull handles and glass mullions.
  for i in range(nb):
   x=-pw/2+(i+.5)*pitch
   bx('V8_LobbyDark',x,front+.095,1.60,.056,.13,2.85)
   bx('V8_LobbyDark',x,front+.13,.32,pitch*.86,.13,.09)
   bx('V8_LobbyDark',x,front+.13,low-.46,pitch*.86,.13,.10)
   if i%2==0:
    for dx in (-.12,.12):B.rod('Steel_Satin',(x+dx,Y(front+.16),.94),(x+dx,Y(front+.16),1.30),.016,10)
  # asymmetric storefront ranges, each with a separate real partition and shop counters.
  if nb==24:segments=[(-46,-33,0),(-33,-20,1),(-20,-8,2),(-8,8,3),(8,20,4),(20,33,0),(33,46,1)]
  else:segments=[(-41,-28,1),(-28,-15,2),(-15,-9,0),(-9,9,3),(9,20,4),(20,32,0),(32,41,2)]
  for j,(x0,x1,kind) in enumerate(segments):
   w=x1-x0;cx=(x0+x1)/2
   bx('V8_LobbyCream',x0,front-depth/2,low/2,.14,depth-.18,low-.18)
   # fixture rail at the back and real luminous ceiling in each store.
   bx('V8_LobbyLight',cx,front-depth*.55,low-.34,w*.74,.24,.033)
   bx('V8_LobbyLight',cx,front-depth*.25,low-.34,w*.48,.19,.032)
   sign=['咖啡','便利','书房','大堂','生活服务'][kind]
   label=['CAFE','MARKET','BOOKS','LOBBY','SERVICES'][kind]
   panel=['V8_LobbyDark','V8_LobbyMutedGreen','V8_LobbyWood','Lobby_Stone','V8_LobbyAccent'][kind]
   bx(panel,cx,front-.22,low-.56,min(w*.74,5.5),.11,.48)
   text(B,sign,label,cx,Y(front-.29),low-.54,.30,side)
   if kind==3:
    # actual lobby reception island, slatted back wall, sofas and planters.
    bx('V8_LobbyCream',cx,inner+1.12,.57,min(w*.35,5.4),.86,.91);bx('V8_LobbyWood',cx,inner+1.12,1.05,min(w*.35,5.6),.96,.11)
    for i in range(int(w/0.22)):
     xx=x0+.15+i*.22
     if xx>x1-.1:break
     bx('V8_LobbyWood',xx,inner+.15,low*.47,.065,.13,low*.9)
    for sign0 in (-1,1):
     xx=cx+sign0*w*.32
     bx('V8_LobbyDark',xx,inner+2.15,.25,2.20,.84,.44);bx('V8_LobbyCream',xx,inner+2.15,.51,2.16,.80,.15)
     bx('V8_LobbyCream',xx,inner+1.89,.87,2.16,.23,.57)
     bx('V8_LobbyWood',xx,front-.85,.22,1.24,.65,.43)
     bx('V8_LobbyDark',xx,front-.85,.48,1.31,.73,.10)
   elif kind==0:
    # Coffee display counter and separate tables. Use drink containers, front glass case.
    bx('V8_LobbyWood',cx,inner+1.00,.52,w*.64,.90,.95);bx('V8_LobbyCream',cx,inner+1.0,1.03,w*.67,.98,.12)
    bx('V8_LobbyGlass',cx-w*.18,inner+1.02,1.27,w*.22,.60,.38)
    for i in range(9):
     xx=cx-w*.28+i*w*.07
     B.rod('V8_LobbyPaper',(xx,Y(inner+.94),1.10),(xx,Y(inner+.94),1.25),.045,10)
    for xx in (cx-w*.26,cx+w*.18):
     y=front-1.45
     B.rod('Steel_Satin',(xx,Y(y),.20),(xx,Y(y),.72),.035,10)
     B.rod('V8_LobbyWood',(xx,Y(y),.72),(xx,Y(y),.77),.43,32)
     for t0 in (-1,1):
      bx('V8_LobbyWood',xx+t0*.69,y,.45,.38,.37,.07);bx('V8_LobbyDark',xx+t0*.79,y,.72,.08,.38,.48)
      for sx in (-1,1):
       for sy in (-1,1):B.rod('V8_LobbyDark',(xx+t0*.69+sx*.15,Y(y+sy*.15),.16),(xx+t0*.69+sx*.15,Y(y+sy*.15),.41),.016,8)
   elif kind in (1,2):
    # shelves are real geometry; products differ in size and material;
    # no duplicated 2D shopfront texture.
    pal=['V8_LobbyBookBlue','V8_LobbyBookTan','V8_LobbyPaper','V8_LobbyMutedGreen','V8_LobbyTerracotta']
    for xx in (cx-w*.30,cx,cx+w*.30):
     bx('V8_LobbyWood',xx,inner+.32,1.44,w*.23,.18,2.53)
     for z in (.47,.89,1.32,1.78,2.21):
      bx('V8_LobbyWood',xx,inner+.58,z,w*.24,.48,.055)
      width=w*.22
      for k in range(11):
       px=xx-width*.48+(k+.5)*width/11;color=R.choice(pal);h0=R.uniform(.12,.32);wid=width/11*R.uniform(.45,.86)
       bx(color,px,inner+.63,z+.04+h0/2,wid,.16,h0)
    bx('V8_LobbyWood',cx,front-1.35,.53,min(w*.52,4.0),.72,.88);bx('V8_LobbyCream',cx,front-1.35,1.00,min(w*.54,4.1),.78,.09)
   else:
    bx('V8_LobbyWood',cx,inner+1.0,.60,w*.52,.78,1.02);bx('V8_LobbyCream',cx,inner+1.0,1.15,w*.56,.85,.12)
    for k in (-1,0,1):
     xx=cx+k*w*.22
     bx('V8_LobbyCream',xx,front-1.5,.31,1.2,.55,.55)
     bx('V8_LobbyDark',xx,front-1.5,.63,1.24,.60,.095)
   # Interior side panels and individual luminaires are part of actual geometry.
   for i in range(max(1,int(w/3.4))):
    xx=x0+(i+.5)*w/max(1,int(w/3.4));bx('V8_LobbyLight',xx,front-1.3,low-.22,.42,.42,.035)
  # add actual thin weather-compatible light strips and canopy underside ribs to existing canopy
  centers=(-32,0,32) if 'HAIXING' in name else (0,)
  cw=12 if 'HAIXING' in name else 21;cd=4.0;cz=3.23 if 'HAIXING' in name else 3.93
  for center in centers:
   for j in range(int(cw/1.2)):
    x=center-cw/2+.7+j*1.2
    bx('V8_LobbyDark',x,front+1.75,cz,.055,cd-.18,.08)
   bx('V8_LobbyLight',center,front+1.45,cz-.05,cw*.75,.15,.025)
   bx('V8_LobbyLight',center,front+2.65,cz-.05,cw*.55,.15,.025)
 _,newobs=B.finish(coll=c)
 for o in list(c.objects):
  o['asset_group']=name;o['preview_only']=True
  if any(p.area<1e-10 for p in o.data.polygons):
   b=bmesh.new();b.from_mesh(o.data);bmesh.ops.triangulate(b,faces=list(b.faces));bad=[f for f in b.faces if f.calc_area()<1e-9]
   if bad:bmesh.ops.delete(b,geom=bad,context='FACES_ONLY')
   b.to_mesh(o.data);b.free();o.data.update()
 after=[list(x) for x in bounds([o for o in c.objects if o.type=='MESH'])]
 # Physics footprint and outer silhouette do not grow materially (all detail stays under original canopies).
 for i in range(3):
  assert after[0][i]>=before[0][i]-.20 and after[1][i]<=before[1][i]+.20,(name,before,after)
 receipts.append(dict(asset=name,source_asset=old,original_bounds_m=before,refined_bounds_m=after,physically_opened_podium=changed,lower_glass_faces_rebound=count,new_ground_interior_meshes=len(newobs),actual_triangles=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in c.objects if o.type=='MESH'),original_upper_storeys_silhouette_preserved=True,original_scenic_interiors_not_surveyed=True))
 allcols.append(c)
 print('HERO',receipts[-1],flush=True)
# Real independent model review (both towers still share local zero for placement).
B=Batch('V8_HeroReviewGround',preview=True);B.box('Lobby_Stone',0,0,-.155,160,155,.30);B.finish()
sun=bpy.data.lights.new('PreviewSun','SUN');sun.energy=2.5;sun.angle=math.radians(2.5);sun.color=(1,.95,.88);ob=bpy.data.objects.new(sun.name,sun);s.collection.objects.link(ob);ob.rotation_euler=(.60,-.38,-.55)
camd=bpy.data.cameras.new('V8_HeroReview');cam=bpy.data.objects.new(camd.name,camd);s.collection.objects.link(cam);camd.lens=38;s.camera=cam
# Add review lighting only, no material fake. Ground-floor visible warm interior area fixtures.
L=[]
for sign in (-1,1):
 for x in range(-44,45,6):
  d=bpy.data.lights.new('V8_ReviewInterior','AREA');d.energy=55;d.color=(1,.84,.68);d.shape='RECTANGLE';d.size=2.5;d.size_y=.6;o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o);o.location=(x,sign*17.5,3.0);o.rotation_euler=(Vector((0,0,-1))).to_track_quat('-Z','Y').to_euler();L.append(o)
s.render.engine='CYCLES';s.cycles.samples=32;s.cycles.use_denoising=False;s.render.resolution_x=1280;s.render.resolution_y=800;s.render.resolution_percentage=100;s.render.threads_mode='FIXED';s.render.threads=5;s.view_settings.exposure=.20
for e,c in zip(receipts,allcols):
 for other in allcols:other.hide_render=(other!=c);other.hide_viewport=(other!=c)
 H=e['refined_bounds_m'][1][2]
 for n,loc,target,lens in [('whole',(-102,-175,67),(0,0,H*.49),39),('ground',(-29,-41,5.6),(-8,-17.0,2.8),36)]:
  cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();camd.lens=lens;s.render.filepath=str(O/(e['asset']+'_'+n+'.png'));bpy.ops.render.render(write_still=True)
# Leave only actual two hero collections, all texture images packed, visibility toggles explicit.
for c in allcols:c.hide_render=False;c.hide_viewport=False
for i in bpy.data.images:
 if i.source=='FILE' and i.users and not i.packed_file:raise RuntimeError(('unpacked',i.name,i.filepath))
(O/'adjacent_v8_geometry_receipt.json').write_text(json.dumps(receipts,indent=2)+'\n')
bpy.ops.wm.save_as_mainfile(filepath=str(O/'ZGC_V8_Adjacent_Refined_Library.blend'),compress=True)
