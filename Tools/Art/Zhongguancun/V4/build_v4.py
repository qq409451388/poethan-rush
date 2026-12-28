"""V4 distinct street-scale art study; input the reproduced V3 Blender scene.
No survey data, no UE runtime claims, no copied photos/logos. Original new mesh, CC0 PBR.
"""
import bpy,bmesh,math,random,json,sys
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi
OUT=Path(sys.argv[sys.argv.index('--')+1]).resolve();OUT.mkdir(parents=True,exist_ok=True)
BASE=Path(__file__).resolve().parent;T=BASE/'textures'
s=bpy.context.scene
rng=random.Random(40729)
M=bpy.data.materials
# Real-world scale: all V3 UV0 coordinates were world plane metres / 2.
D={'square_tiled_wall':2.0,'concrete_wall_008':2.71,'concrete_pavement_02':1.8,'precast_stone_paving':2.24,'asphalt_02':2.0,'clean_asphalt':2.10,'brick_wall_07':1.7}
lock=json.loads((T/'texture_lock.json').read_text())
def image(asset,slot,noncolor=False):
 e=next(q for q in lock if q['asset']==asset and q['slot']==slot);im=bpy.data.images.load(str(T/e['file']),check_existing=True);im.colorspace_settings.name='Non-Color' if noncolor else 'sRGB' if slot!='hdri' else 'Linear Rec.709';im.use_fake_user=True;return im
def pbr(matname,asset,amount=.7,rough=.8,tint=None):
 m=M[matname];n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
 uv=n.new('ShaderNodeTexCoord');mul=n.new('ShaderNodeVectorMath');mul.operation='SCALE';mul.inputs['Scale'].default_value=2/D[asset];l.new(uv.outputs['UV'],mul.inputs[0])
 nodes={}
 for role in ('Diffuse','nor_gl','arm'):
  node=n.new('ShaderNodeTexImage');node.label=f'CC0 {asset} {role}';node.image=image(asset,role,role!='Diffuse');node.extension='REPEAT';l.new(mul.outputs[0],node.inputs['Vector']);nodes[role]=node
 base=p.inputs['Base Color'];prev=base.links[0].from_socket if base.is_linked else tuple(base.default_value)
 src=nodes['Diffuse'].outputs['Color']
 if tint:
  gray=n.new('ShaderNodeRGBToBW');l.new(src,gray.inputs[0])
  ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(*tint[0],1);ramp.color_ramp.elements[1].color=(*tint[1],1);l.new(gray.outputs[0],ramp.inputs[0]);src=ramp.outputs[0]
 mix=n.new('ShaderNodeMixRGB');mix.blend_type='MIX';mix.inputs[0].default_value=amount
 if hasattr(prev,'node'):l.new(prev,mix.inputs[1])
 else:mix.inputs[1].default_value=prev
 l.new(src,mix.inputs[2]);l.new(mix.outputs[0],base)
 sep=n.new('ShaderNodeSeparateColor');l.new(nodes['arm'].outputs['Color'],sep.inputs[0])
 mixr=n.new('ShaderNodeMapRange');mixr.inputs['To Min'].default_value=rough*.68;mixr.inputs['To Max'].default_value=min(1,rough*1.18);l.new(sep.outputs[1],mixr.inputs['Value']);l.new(mixr.outputs[0],p.inputs['Roughness'])
 nor=n.new('ShaderNodeNormalMap');nor.inputs['Strength'].default_value=.60 if asset=='square_tiled_wall' else .8;l.new(nodes['nor_gl'].outputs['Color'],nor.inputs['Color']);l.new(nor.outputs[0],p.inputs['Normal'])
 m['cc0_asset']=asset;m['weather_ready_control']='Wetness/SnowAmount are added by the renderer; UE rebuild required.'
for mat,asset,amount,rough,tint in [
 ('Tile_Ivory','square_tiled_wall',.55,.74,((.26,.28,.27),(.75,.76,.71))),
 ('Tile_Gray','square_tiled_wall',.58,.72,((.12,.14,.15),(.43,.48,.48))),
 ('Stone_Light','concrete_wall_008',.55,.76,None),
 ('Concrete','concrete_wall_008',.63,.82,None),
 ('Planter_Concrete','concrete_wall_008',.7,.86,None),
 ('Lobby_Stone','concrete_wall_008',.36,.57,((.075,.08,.08),(.28,.30,.31))),
 ('Sandstone','concrete_wall_008',.53,.78,((.23,.18,.14),(.58,.49,.34))),
 ('Stone_Gray','concrete_wall_008',.64,.75,((.10,.12,.13),(.36,.37,.36))),
 ('Paving','concrete_pavement_02',.90,.9,None),
 ('Asphalt','clean_asphalt',.92,.88,None),
 ('Asphalt_Repair','asphalt_02',.82,.9,None),
 ('Brick_Russet','brick_wall_07',.86,.81,None)]:
 if M.get(mat):pbr(mat,asset,amount,rough,tint)
# Solar-control glazing: a restrained reflective dielectric/metal film, no emissive day windows.
for name in [x.name for x in M if x.name.startswith('Glass_') and x.name not in ('Glass_Door','Glass_Spacer')]:
 m=M[name];n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
 c=tuple(p.inputs['Base Color'].default_value)
 p.inputs['Base Color'].default_value=(c[0]*.50,c[1]*.56,c[2]*.66,1)
 p.inputs['Metallic'].default_value=.22;p.inputs['IOR'].default_value=1.50;p.inputs['Specular IOR Level'].default_value=.65
 p.inputs['Coat Weight'].default_value=.65;p.inputs['Coat Roughness'].default_value=.065
 p.inputs['Roughness'].default_value=.11
 # Subtle glass-panel roughness variation, not checkerboard random color.
 geo=n.new('ShaderNodeNewGeometry');noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=.35;noise.inputs['Detail'].default_value=1.5;l.new(geo.outputs['Position'],noise.inputs['Vector'])
 r=n.new('ShaderNodeMapRange');r.inputs['To Min'].default_value=.08;r.inputs['To Max'].default_value=.18;l.new(noise.outputs['Fac'],r.inputs['Value']);l.new(r.outputs[0],p.inputs['Roughness'])
# Shop glazing lets original modeled objects read, with reflection component retained.
m=M['Shop_Glass'];p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Metallic'].default_value=.06;p.inputs['Roughness'].default_value=.11;p.inputs['Coat Weight'].default_value=.5
for n in m.node_tree.nodes:
 if n.type=='MIX_SHADER':n.inputs[0].default_value=.76
for i in range(5):
 p=M['Leaf_'+str(i)].node_tree.nodes.get('Principled BSDF');p.inputs['Roughness'].default_value=.61;p.inputs['Subsurface Weight'].default_value=.045
# Original new local geometry; UV0 and same approximate weather exposure contract.
class Batch:
 def __init__(self,name,preview=False):self.name=name;self.data={};self.preview=preview
 def add(self,mat,v,f,smooth=False):
  a,b,c=self.data.setdefault(mat,([],[],[]));i=len(a);a.extend(v);b.extend(tuple(i+q for q in x) for x in f);c.extend([smooth]*len(f))
 def box(self,mat,x,y,z,w,d,h,rot=0):
  cs,ss=cos(rot),sin(rot);v=[]
  for u,vv,t in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]:
   u*=w/2;vv*=d/2;v.append((x+u*cs-vv*ss,y+u*ss+vv*cs,z+t*h/2))
  self.add(mat,v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
 def rod(self,mat,a,b,r=.025,n=8):
  a,b=Vector(a),Vector(b);axis=(b-a).normalized();u=axis.cross(Vector((0,1,0)))
  if u.length<.01:u=axis.cross(Vector((1,0,0)))
  u.normalize();v=axis.cross(u);vv=[tuple(c+r*(cos(i*2*pi/n)*u+sin(i*2*pi/n)*v)) for c in (a,b) for i in range(n)]
  self.add(mat,vv,[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],True)
 def finish(self,coll=None):
  if coll is None:coll=bpy.data.collections.new(self.name);s.collection.children.link(coll)
  obs=[]
  for mat,(v,f,sm) in self.data.items():
   mesh=bpy.data.meshes.new(self.name+'_'+mat);mesh.from_pydata(v,[],f);mesh.update()
   o=bpy.data.objects.new(mesh.name,mesh);coll.objects.link(o);mesh.materials.append(M[mat]);o['asset_group']=coll.name;o['preview_only']=self.preview
   uv=mesh.uv_layers.new(name='UV0');ex=mesh.color_attributes.new(name='Exposure',type='FLOAT_COLOR',domain='CORNER')
   for p in mesh.polygons:
    p.use_smooth=sm[p.index];axis=max(range(3),key=lambda n:abs(p.normal[n]));a,b=[n for n in range(3) if n!=axis]
    for i in p.loop_indices:
     co=mesh.vertices[mesh.loops[i].vertex_index].co;uv.data[i].uv=(co[a]/2,co[b]/2);ex.data[i].color=(max(0,p.normal.z),.82 if abs(p.normal.z)<.5 else .2,min(1,max(0,co.z/25)),1)
   obs.append(o)
  return coll,obs
def mat(name,color,rough=.60,metal=0,emit=0):
 m=M.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;p.inputs['Emission Color'].default_value=(*color,1);p.inputs['Emission Strength'].default_value=emit;return m
if not M.get('Glass_Door'): mat('Glass_Door',(.10,.16,.19),.13,.15)
if not M.get('Sign_Blue'): mat('Sign_Blue',(.025,.08,.2),.62)
mat('V4_RoofSign_Red',(.42,.018,.012),.47,.26)
mat('V4_Fence_Powdercoat',(.52,.53,.48),.55,.35)
mat('V4_Drain_Iron',(.06,.067,.073),.54,.55)
mat('V4_TrafficGreen',(.022,.27,.077),.22,.12)
mat('V4_TrafficRed',(.53,.026,.012),.25,.06)
mat('V4_TrafficAmber',(.60,.25,.015),.28,.06)
mat('V4_ResidentialStone',(.38,.33,.25),.74)
pbr('V4_ResidentialStone','concrete_wall_008',.60,.78,((.19,.15,.11),(.55,.45,.32)))
# Remove generic roof panel; keep the street-level retail signage intact.
era=bpy.data.collections['ZGC_HAIDIAN_ERA_NETWORK_STUDY']
for o in list(era.objects):
 if o.type=='MESH' and o.data.materials[0].name in ('Metal_Charcoal','Red_Awning','Sign_White'):
  bm=bmesh.new();bm.from_mesh(o.data);dead=[v for v in bm.verts if v.co.z>31.7 and abs(v.co.x-306)<9 and abs(v.co.y-26.8)<.75]
  if dead:bmesh.ops.delete(bm,geom=dead,context='VERTS');bm.to_mesh(o.data);o.data.update()
  bm.free()
# Public building name only, mounted red letters rather than generic large flat board.
B=Batch('V4_EraName')
for x in (340,347,354,361,368):
 B.box('Metal_Charcoal',x,25.72,25.18,.08,.16,1.25)
 B.box('Metal_Charcoal',x,26.12,24.85,.12,1.05,.09)
fontpath=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
font=bpy.data.fonts.load(str(fontpath)) if fontpath.is_file() else None
def label(B,text,latin,loc,size,mat,rot=(pi/2,0,0)):
 c=bpy.data.curves.new('PublicBuildingLabel','FONT');c.body=text if font else latin
 if font:c.font=font
 c.size=size;c.align_x='CENTER';c.align_y='CENTER';c.extrude=.035;c.resolution_u=4
 o=bpy.data.objects.new('PublicBuildingLabel',c);s.collection.objects.link(o);o.location=loc;o.rotation_euler=rot;bpy.context.view_layer.update()
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
 B.add(mat,[tuple(o.matrix_world@v.co) for v in m.vertices],[tuple(f.vertices) for f in m.polygons]);ev.to_mesh_clear();bpy.data.objects.remove(o,do_unlink=True);bpy.data.curves.remove(c)
label(B,'时代网络大厦','ERA NETWORK',(354,25.56,25.66),1.33,'V4_RoofSign_Red')
# Subtle masonry edge strips, floor undercuts and security/entrance details.
for x in (282,314,341,380):
 B.box('Tile_Gray',x,25.16,2.66,.25,.44,5.24)
for i in range(16):
 x=286+i*5.7
 # Recessed threshold slabs and framed door details, distinct shop awnings retained.
 B.box('Stone_Gray',x,24.66,.14,5.05,1.25,.19)
 if i%3!=0:
  B.box('Metal_Charcoal',x+.74,25.00,1.62,.047,.12,2.04)
  B.box('Steel_Satin',x+.68,24.90,1.15,.09,.08,.37)
for i in range(5):
 B.box('Metal_Charcoal',306+i*.30,26.35,32.08,.06,.05,.45)
 B.rod('Metal_Charcoal',(306+i*.3,26.35,31.86),(306+i*.3,27.05,31.88),.024)
B.finish(era)
# Nearby stepped high-rise inspired by the public view of Yuanzhong Yuelai; independent lot,
# no surveyed height or exact address/orientation assumption.
B=Batch('ZGC_HAIDIAN_YUANZHONG_YUELAI_STUDY')
x,y=419,84
B.box('V4_ResidentialStone',x,y,2.7,34,29,5.4)
B.box('V4_ResidentialStone',x,y,39.4,29,23,68)
B.box('V4_ResidentialStone',x-10,y,74.2,10,21,8.5)
B.box('V4_ResidentialStone',x+5,y,77.7,13,20,8)
B.box('V4_ResidentialStone',x+10.5,y,81.5,5.5,18,4.9)
B.box('V4_ResidentialStone',x-2,y,72.9,31,24,.5)
# Four elevations: deep dark vertical recesses and 21 individual stories.
for side in (-1,1):
 for level in range(21):
  z=6.25+level*3.18
  for i in range(8):
   dx=-12.1+i*3.46;xx=x+dx
   B.box('Curtain_Dark',xx,y+side*11.55,z,2.80,.13,2.30)
   B.box('Glass_Grey' if i%3 else 'Glass_Cyan',xx,y+side*11.66,z,2.62,.12,2.05)
   B.box('Tile_Gray',xx,y+side*11.79,z-1.04,2.85,.50,.16)
   B.box('Steel_Satin',xx+.14,y+side*11.77,z,.045,.20,2.21)
   if i in (1,5,7):
    B.box('Stone_Gray',xx,y+side*12.12,z-1.12,2.78,1.04,.16)
    B.box('Glass_Grey',xx,y+side*12.55,z-.66,2.60,.10,.73)
   if (level*13+i*7+side)%11==0:
    B.box('Pale_Blind',xx,y+side*11.74,z+.58,2.07,.05,.38)
  B.box('V4_ResidentialStone',x,y+side*11.70,z+1.50,29.4,.50,.30)
 for i in range(9):
  B.box('V4_ResidentialStone',x-13.87+i*3.46,y+side*11.83,39.6,.42,.65,68.4)
 for i in range(6):
  yy=y-9.4+i*3.75
  for j in range(21):
   z=6.25+j*3.18
   B.box('Glass_Grey',x+side*14.59,yy,z,.11,3.16,2.12)
   B.box('Steel_Satin',x+side*14.67,yy,z,.19,.061,2.2)
   B.box('Stone_Gray',x+side*14.72,yy,z-1.02,.58,3.35,.19)
  B.box('V4_ResidentialStone',x+side*14.65,yy-1.71,39.6,.51,.40,68.2)
# Characteristic projecting pale vertical corner strips, upper roof screens.
for xx in (x-14.6,x+14.6):
 for yy in (y-11.65,y+11.65):
  B.box('V4_ResidentialStone',xx,yy,39.6,1.1,1.1,68.4)
for i in range(7):B.box('Metal_Charcoal',x-9+i*2.9,y+8.65,77.75,.09,.28,1.30)
B.box('Stone_Gray',x-1,y+8.6,78.52,22,.43,.32)
# Layered set-back rooftop/window profile.
for z,xx,w in [(74.2,x-10,10),(77.7,x+5,13),(81.5,x+10.5,5.5)]:
 for k in range(max(2,int(w/2.2))):
  dx=xx-w/2+(k+.5)*w/max(2,int(w/2.2))
  B.box('Glass_Blue',dx,y-10.55,z,w/max(2,int(w/2.2))*.75,.12,2.2)
B.finish()
# Extend the northern and southern office street wall; context assets are explicitly fictional.
from itertools import product
for k,(x,y,w,d,h,matname) in enumerate([
 (474,40,42,27,43,'Stone_Light'),(518,48,39,32,61,'V4_ResidentialStone'),
 (480,-42,45,30,33,'Brick_Russet'),(530,-47,38,31,58,'Stone_Gray'),
 (563,42,36,29,37,'Stone_Light'),(578,-42,34,28,46,'V4_ResidentialStone')]):
 B=Batch('ZGC_V4_CONTEXT_'+str(k),True);B.box(matname,x,y,h/2,w,d,h)
 for side in (-1,1):
  for j in range(max(5,int(h/3.4)-1)):
   z=4+(j+.5)*3.35
   for i in range(int(w/3.2)):
    dx=-w/2+(i+.5)*w/int(w/3.2);B.box('Glass_Blue' if (k+j)%3==0 else 'Glass_Grey',x+dx,y+side*(d/2+.08),z,w/int(w/3.2)*.77,.15,2.25)
   B.box(matname,x,y+side*(d/2+.19),z-1.31,w,.47,.22)
 B.box(matname,x,y,h+.2,w+.29,d+.29,.40);B.finish()
# Road extension and street furniture are only independent fixed-camera comparator, not race collision.
B=Batch('V4_PreviewStreetExtension',True)
B.box('Asphalt',534,0,-.18,148,19,.36);B.box('Paving',534,0,-.19,160,170,.24)
for side in (-1,1):
 B.box('Paving',534,side*20,.02,148,19,.13)
 B.box('Stone_Light',534,side*9.65,.10,148,.32,.20)
 B.box('Marking_White',534,side*9.19,.006,148,.14,.013)
 for x in range(464,604,13):B.box('Marking_White',x,side*4.65,.006,6,.13,.013)
for y in (-.20,.20):B.box('Marking_Yellow',534,y,.006,148,.13,.013)
B.finish()
B=Batch('V4_StreetDetail',True)
# White U-rail median from reference, not included in playable exported geometry.
for x in range(247,451,3):
 if 305<x<326 or 395<x<414:continue
 B.rod('V4_Fence_Powdercoat',(x,0,.07),(x,0,1.08),.049,10)
 B.rod('V4_Fence_Powdercoat',(x,0,.11),(x+2.72,0,.11),.036,8)
 for j in range(8):
  xx=x+.15+j*.32;w=.13;z0=.15;top=.87
  P=[(xx,0,z0),(xx,0,top)]
  for k in range(1,7):
   a=pi-k*pi/6;P.append((xx+w+w*cos(a),0,top+w*sin(a)))
  P.append((xx+2*w,0,z0))
  for a,b in zip(P,P[1:]):B.rod('V4_Fence_Powdercoat',a,b,.021,7)
for side in (-1,1):
 for x in range(248,595,17):
  B.box('V4_Drain_Iron',x,side*9.04,.018,.72,.33,.022)
  for j in range(7):B.box('Stone_Gray',x-.29+j*.095,side*9.04,.030,.018,.29,.013)
 for x in range(256,592,29):
  # Distinct pavement utility lids at curb, not racing obstacles.
  B.rod('V4_Drain_Iron',(x,side*12.75,.085),(x,side*12.75,.104),.34,20)
  for j in range(4):B.box('Stone_Gray',x,side*12.75-.17+j*.11,.108,.48,.025,.009)
# Two traffic-light mastheads at the reference-style street junction.
for x,side in ((312,-1),(408,1)):
 y=side*10.6;B.rod('Metal_Charcoal',(x,y,.12),(x,y,5.7),.105,14);B.rod('Metal_Charcoal',(x,y,5.7),(x,side*3.5,5.7),.065,12)
 for yy in (side*3.9,side*6.3):
  B.box('Metal_Charcoal',x,yy,5.36,.28,.31,.88)
  for j,matname in enumerate(('V4_TrafficRed','V4_TrafficAmber','V4_TrafficGreen')):
   B.rod(matname,(x-.148,yy,5.62-j*.26),(x-.19,yy,5.62-j*.26),.10,16)
   B.box('Metal_Charcoal',x-.23,yy,5.74-j*.26,.21,.27,.045)
# Other real street references: bus stop frame and poster boxes, no copied brands.
for x in (267,434):
 B.box('Steel_Satin',x,16.4,3.02,7.8,2.3,.13)
 for xx in (x-3.55,x+3.55):B.box('Metal_Charcoal',xx,17.1,1.53,.15,.15,2.94)
 B.box('Glass_Door',x,17.24,1.71,6.9,.075,2.38)
 B.box('Sign_Blue',x+2.8,17.06,1.65,1.0,.12,1.8)
 B.box('Wood',x-1.0,16.75,.55,3.2,.52,.10)
 for xx in (x-2.4,x+.4):B.box('Metal_Charcoal',xx,16.75,.31,.10,.48,.48)
B.finish()
# Reflect actual CC0 HDRI sky, not a painted or fabricated city background.
world=s.world;n=world.node_tree.nodes;n.clear();l=world.node_tree.links
tex=n.new('ShaderNodeTexEnvironment');tex.name='V4_Sky';tex.image=image('kloofendal_48d_partly_cloudy_puresky','hdri')
co=n.new('ShaderNodeTexCoord');mapping=n.new('ShaderNodeMapping');mapping.inputs['Rotation'].default_value=(0,0,math.radians(66));l.new(co.outputs['Normal'],mapping.inputs[0]);l.new(mapping.outputs[0],tex.inputs['Vector'])
bg=n.new('ShaderNodeBackground');bg.name='V4_Background';bg.inputs['Strength'].default_value=1.35;l.new(tex.outputs[0],bg.inputs[0]);out=n.new('ShaderNodeOutputWorld');l.new(bg.outputs[0],out.inputs[0])
for a in ('kloofendal_overcast_puresky','hilly_terrain_01_puresky'):image(a,'hdri')
sun=bpy.data.objects['Sun'];sun.data.energy=2.6;sun.data.color=(1,.93,.84);sun.rotation_euler=(math.radians(27),math.radians(-33),math.radians(16))
s.view_settings.exposure=.2;s.view_settings.look='AgX - Medium High Contrast'
# The fixed V3 cameras are kept; one new close view helps inspect entry geometry.
def camera(name,loc,target,lens):
 d=bpy.data.cameras.new(name);d.lens=lens;d.clip_end=2000
 o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
camera('V4_Era_Storefront',(294,12.2,2.05),(318,25.35,4.4),32)
camera('V4_Haidian_Drive',(247,-3.5,2.6),(380,-2.5,5.5),28)
# persist CC0 sources and scene; per-hero export script uses same manifest/pivots as V3.
base=json.loads((OUT.parent/'base'/'manifest.json').read_text())
base['status']='v4_art_candidate_unaccepted'
base['plots'].append(dict(asset_id='ZGC_HAIDIAN_YUANZHONG_YUELAI_STUDY',block='HaidianSouth',role='hero',reference='Public Yuanzhong Yuelai photo inspired, original approximation; not survey',approx_size_m=[34,29,84],x=419,y=84))
base['references']+=['https://www.xzlsd.com/office_detail/471.html','https://www.jinglou8.com/bjxzl/?74.html','https://gaoli.ruc.edu.cn/glxw/index.htm','https://polyhaven.com/en/license']
base['asset_provenance']='Original geometry; original text public building name, no tenant logos; CC0 texture lock; preview context and fence not for course collision.'
(OUT/'manifest.json').write_text(json.dumps(base,ensure_ascii=False,indent=2))
s.camera=bpy.data.objects['Era_Facade']
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'zhongguancun_study.blend'),compress=True)
print('V4 saved',len(s.objects),'objects',flush=True)
