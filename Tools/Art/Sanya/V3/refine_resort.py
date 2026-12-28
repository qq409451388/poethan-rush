"""Two-resort coastal quality pass on exact locked V2 scene.
Original additions, locked CC0 material maps; no survey claims or driving rule changes."""
import bpy,sys,csv,json,math,random,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.kdtree import KDTree
base=Path(__file__).resolve().parent;sys.path.insert(0,str(base.parents[1]/'Zhongguancun/V4'))
from mesh_utils import Batch
OUT=Path(sys.argv[sys.argv.index('--')+1]);OUT.mkdir(parents=True,exist_ok=True)
T=base/'textures';lock=json.loads((T/'texture_lock.json').read_text())
for e in lock:
 f=T/e['file'];assert f.is_file() and f.stat().st_size==e['bytes'] and hashlib.md5(f.read_bytes()).hexdigest()==e['md5']
s=bpy.context.scene;M=bpy.data.materials;R=random.Random(35117)
route=[{k:float(v) for k,v in r.items()} for r in csv.DictReader((base.parent/'route/sanya.csv').open())]
org=Vector(tuple(route[2500][k] for k in ('x_m','y_m','z_m')))
def frame(st,side=0,z=.14):
 q=route[st];h=q['heading_rad'];o=Vector(tuple(q[k] for k in ('x_m','y_m','z_m')))-org+Vector((-math.sin(h)*side,math.cos(h)*side,z))
 X=Vector((math.cos(h),math.sin(h),0));Y=Vector((-math.sin(h),math.cos(h),0))
 def p(x,y,z):return o+X*x+Y*y+Vector((0,0,z))
 return p,h
def image(asset,slot,non=False):
 e=next(x for x in lock if x['asset']==asset and x['slot']==slot);im=bpy.data.images.load(str(T/e['file']),check_existing=True);im.colorspace_settings.name='Non-Color' if non else 'Linear Rec.709' if slot=='hdri' else 'sRGB';im.use_fake_user=True;return im
def texture_material(name,asset,metres,weight,base_color):
 m=M[name];n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF');wet=n.get('Wetness')
 pairs=[]
 for lk in wet.outputs[0].links:
  q=lk.to_node
  if q.type=='MIX_RGB' and q.inputs[2].is_linked:
   z=q.inputs[2].links[0].from_node
   if z.type=='MIX_RGB' and z.blend_type=='MULTIPLY':pairs.append((q,z))
 assert len(pairs)==1,name
 w,wm=pairs[0]
 co=n.new('ShaderNodeTexCoord');v=n.new('ShaderNodeVectorMath');v.operation='SCALE';v.inputs['Scale'].default_value=1/metres;l.new(co.outputs['Object'],v.inputs[0])
 tx=n.new('ShaderNodeTexImage');tx.image=image(asset,'Diffuse');tx.projection='BOX';tx.projection_blend=.20;l.new(v.outputs[0],tx.inputs['Vector'])
 mix=n.new('ShaderNodeMixRGB');mix.inputs[0].default_value=weight;mix.inputs[1].default_value=(*base_color,1);l.new(tx.outputs['Color'],mix.inputs[2]);l.new(mix.outputs[0],w.inputs[1]);l.new(mix.outputs[0],wm.inputs[1])
 bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.24;bump.inputs['Distance'].default_value=.025;l.new(tx.outputs['Color'],bump.inputs['Height']);l.new(bump.outputs[0],p.inputs['Normal'])
texture_material('SY_HotelLimestone','concrete_wall_008',2.71,.65,(.72,.68,.56))
texture_material('SY_PaleConcrete','concrete_wall_008',2.71,.58,(.55,.54,.46))
texture_material('SY_WarmStucco','concrete_wall_008',2.71,.48,(.60,.49,.36))
texture_material('SY_PromenadePavers','concrete_pavement_02',1.8,.77,(.40,.37,.32))
for k in ('SY_ReflectiveGlass','SY_BronzeGlass'):
 p=M[k].node_tree.nodes.get('Principled BSDF');p.inputs['Metallic'].default_value=.20;p.inputs['Coat Weight'].default_value=.55;p.inputs['Coat Roughness'].default_value=.10
# A city HDRI is reflection-only, not a false Sanya sky photograph. Omit on water.
# The actual scene remains tropical clear-sky physical daylight; improve material reflection with actual geometry.
batches=[]
def hotel(st,side,w,d,floors,style):
 p,h=frame(st,side);B=Batch(f'SY_V3_Resort_{st}')
 def box(k,x,y,z,W,D,H):B.box(k,*p(x,y,z),W,D,H,h)
 def rod(k,a,b,r=.04):B.rod(k,p(*a),p(*b),r,10)
 floor=3.15 if style==0 else 3.35
 for f in range(floors):
  z=4.8+(f+.5)*floor;ww=w-4.1*(f//3) if style==0 else w;dd=d-.9*(f//3) if style==0 else d
  nb=max(4,round(dd/3.0));pitch=dd/nb
  for end in (-1,1):
   for j in range(nb):
    y=-dd/2+(j+.5)*pitch;x=end*(ww/2+.05)
    # Side wall was flat in V2: genuine recessed dark panel, independent glass,
    # slender aluminium frame and balcony where appropriate.
    box('SY_WindowVoid',x,y,z,.11,pitch*.76,floor*.69)
    box('SY_ReflectiveGlass',x+end*.11,y,z,.105,pitch*.66,floor*.60)
    box('SY_BrushedMetal',x+end*.16,y,z,.16,.055,floor*.70)
    box('SY_BrushedMetal',x+end*.19,y,z+.15,.16,pitch*.67,.045)
    if (j+f)%3!=1:
     dep=1.20 if style==0 else .88
     box('SY_PaleConcrete',x+end*dep*.55,y,z-floor*.40,dep,pitch*.89,.18)
     box('SY_BlueGreenGlaze',x+end*dep,y,z-floor*.40+.56,.06,pitch*.84,.70)
     for dy in (-pitch*.40,pitch*.40):rod('SY_BrushedMetal',(x+end*dep,y+dy,z-floor*.40+.13),(x+end*dep,y+dy,z-floor*.40+.89),.028)
     if (j*13+f*5)%9==0:box('SY_Bougainvillea',x+end*(dep-.24),y+pitch*.19,z-floor*.39+.29,.36,.56,.40)
   box('SY_PaleConcrete',end*(ww/2+.11),0,z-floor*.46,.30,dd+.10,.13)
 # Ground floor side openings and wooden screen strips.
 for end in (-1,1):
  for j in range(max(4,int(d/4))):
   nb=max(4,int(d/4));y=-d/2+(j+.5)*d/nb
   box('SY_WindowVoid',end*(w/2+.03),y,2.18,.12,d/nb*.74,3.25)
   box('SY_ReflectiveGlass',end*(w/2+.10),y,2.18,.07,d/nb*.63,3.0)
   box('SY_HotelLimestone',end*(w/2+.24),y-d/nb*.45,2.4,.36,.31,4.78)
 # Actual entrance path from the setback to public sidewalk, shape low and unobstructed.
 front=-d/2
 box('SY_PromenadePavers',0,front-7.5,.13,w*.68,11.7,.20)
 box('SY_PaleConcrete',0,front-2.6,.31,w*.40,4.2,.27)
 box('SY_BlueGreenGlaze',0,front-3.3,4.23,w*.38,4.7,.16)
 for j in range(8):
  x=-w*.18+(j+.5)*w*.36/8;rod('SY_BrushedMetal',(x,front-5.4,4.08),(x,front-.6,4.08),.055)
 for x in (-w*.18,w*.18):
  rod('SY_PaleConcrete',(x,front-5.1,.13),(x,front-5.1,4.19),.16)
  box('SY_PaleConcrete',x,front-5.9,.43,2.9,1.1,.64)
  box('SY_Frond_Sunlit',x,front-5.9,.82,2.64,.92,.35)
 # Decorative facade sign with original fictional resort name, no real logos.
 box('SY_DarkMetal',0,front-.20,3.93,w*.29,.16,.48)
 fontp=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
 font=bpy.data.fonts.load(str(fontp)) if fontp.is_file() else None
 t=bpy.data.curves.new('SY_V3_GenericResortName','FONT');t.body=('海岸度假酒店' if style==0 else '海风庭院') if font else ('COAST RESORT' if style==0 else 'SEA BREEZE COURT')
 if font:t.font=font
 t.size=.56;t.extrude=.012;t.align_x='CENTER';t.align_y='CENTER';t.resolution_u=3
 ob=bpy.data.objects.new(t.name,t);s.collection.objects.link(ob);ob.location=p(0,front-.31,3.96);ob.rotation_euler=(math.pi/2,0,h);bpy.context.view_layer.update();ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 B.add('SY_CabinWhite',[tuple(ob.matrix_world@v.co) for v in me.vertices],[tuple(f.vertices) for f in me.polygons if f.area>1e-8]);ev.to_mesh_clear();bpy.data.objects.remove(ob,do_unlink=True);bpy.data.curves.remove(t)
 # Side approach landscaping in front of resorts: not on the 18m road.
 for j in range(6):
  xx=-w*.42+j*w*.84/5;yy=front-9.2
  box('SY_PaleConcrete',xx,yy,.27,2.8,1.1,.42)
  for k in range(25):
   x=xx+R.uniform(-1.2,1.2);y=yy+R.uniform(-.44,.44);z=.52+R.uniform(.02,.29);aa=R.random()*math.tau;u=Vector((math.cos(aa),math.sin(aa),.3))*.16;v=Vector((-math.sin(aa),math.cos(aa),.18))*.13;pos=p(x,y,z)
   B.add('SY_Frond_Green' if k%3 else 'SY_Bougainvillea',[tuple(pos-u),tuple(pos+v),tuple(pos+u),tuple(pos-v)],[(0,1,2,3)])
 for j in range(2):
  xx=(-1 if j==0 else 1)*w*.29;yy=front-7.2
  box('SY_WeatheredWood',xx,yy,.65,2.3,.60,.10)
  for dx in (-.8,.8):box('SY_BrushedMetal',xx+dx,yy,.38,.09,.55,.54)
 coll,obs=B.finish();batches.append((coll,obs))
hotel(2705,48,54,26,7,0)
hotel(2795,41,46,22,4,2)
# Beach leisure: genuinely modeled sunshades, lounge chairs and decks, not a texture.
B=Batch('SY_V3_BeachLeisure')
for i,st in enumerate(range(2695,2816,11)):
 p,h=frame(st,-24.2,-.14)
 def box(k,x,y,z,W,D,H,rot=0):B.box(k,*p(x,y,z),W,D,H,h+rot)
 def rod(k,a,b,r=.04):B.rod(k,p(*a),p(*b),r,10)
 # Distinct shade canopy fabric panels curved by ring cross-section.
 centers=[(-1.0,0.0),(1.9,-2.4)] if i%3==0 else [(0.,0.)]
 for j,(x,y) in enumerate(centers):
  rr=1.22+R.uniform(-.18,.18);rod('SY_WeatheredWood',(x,y,.04),(x,y,2.11),.048)
  for k in range(12):
   a0=k*math.tau/12;a1=(k+1)*math.tau/12
   v=[p(x,y,2.18),p(x+rr*.44*math.cos(a0),y+rr*.44*math.sin(a0),2.11),p(x+rr*math.cos(a0),y+rr*math.sin(a0),1.84),p(x+rr*math.cos(a1),y+rr*math.sin(a1),1.84),p(x+rr*.44*math.cos(a1),y+rr*.44*math.sin(a1),2.11)]
   B.add(('SY_BlueFabric','SY_CabinWhite','SY_RedFabric')[(i+k%2)%3],[tuple(vv) for vv in v],[(0,1,4),(1,2,3,4)])
  for off in (-.69,.69):
   xx=x+off;box('SY_WeatheredWood',xx,y-.70,.36,.58,1.58,.065)
   for dy in (-1.25,-.12):box('SY_WeatheredWood',xx,y+dy,.22,.49,.08,.41)
   box('SY_BlueFabric' if i%2 else 'SY_CabinWhite',xx,y-.65,.41,.48,1.42,.07)
   for zz in (-.17,.17):rod('SY_WeatheredWood',(xx+zz,y-.08,.39),(xx+zz,y+.38,.84),.029)
   B.add('SY_BlueFabric' if i%2 else 'SY_CabinWhite',[tuple(p(xx-.23,y-.08,.42)),tuple(p(xx+.23,y-.08,.42)),tuple(p(xx+.23,y+.38,.82)),tuple(p(xx-.23,y+.38,.82))],[(0,1,2,3)])
coll,obs=B.finish();batches.append((coll,obs))
# Exportable geometry candidate: all additions verified on actual route clearance.
kd=KDTree(len(route[2500:4281]))
for i in range(2500,4281):
 q,h=frame(i,0,0);kd.insert(Vector((q(0,0,0).x,q(0,0,0).y,0)),i)
kd.balance()
allverts=[v.co for _,obs in batches for o in obs for v in o.data.vertices]
clear=min(kd.find(Vector((v.x,v.y,0)))[2] for v in allverts)
assert clear>11.,clear
# Clean zero-face slivers from original tessellated signs before export.
import bmesh
for _,obs in batches:
 for o in obs:
  if any(f.area<1e-10 for f in o.data.polygons):
   bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bad=[f for f in bm.faces if f.calc_area()<1e-7]
   if bad:bmesh.ops.delete(bm,geom=bad,context='FACES_ONLY')
   bm.to_mesh(o.data);bm.free();o.data.update()
receipt=dict(scope='two resorts 2705/2795 m and adjacent coastal leisure; existing 1.78 km sample',added_meshes=sum(len(obs) for _,obs in batches),triangles=sum(sum(len(f.vertices)-2 for f in o.data.polygons) for _,obs in batches for o in obs),min_vertex_road_centerline_clearance_m=clear,status='V3 art sample, not engine-tested')
(OUT/'resort_geometry_receipt.json').write_text(json.dumps(receipt,indent=2))
s.camera=bpy.data.objects['SY_Drive_Beach'];s.render.threads_mode='FIXED';s.render.threads=5;s.cycles.samples=40;s.cycles.use_denoising=False
# Same V2 corrected day preset for actual paired comparisons.
n=s.world.node_tree.nodes;bg=n['SY_Background'];bg.inputs['Strength'].default_value=1.85
sun=bpy.data.objects['SY_Sun'];sun.data.energy=3.25;sun.data.color=(1.,.96,.87);s.view_settings.exposure=.15
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Sanya_V3_Resort.blend'),compress=True);print(receipt,flush=True)
s.render.filepath=str(OUT/'v3_beach_day.png');bpy.ops.render.render(write_still=True)
