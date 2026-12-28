"""Reference-directed original Haixing and Changyuan Tiandi building studies.
Not survey, no copied photo imagery/logos. Metro-scale visual study only.
Run from V5b weather-ready .blend to retain its authored CC0 PBR/weather materials.
"""
import bpy,sys,math,random,json,csv
from pathlib import Path
from mathutils import Vector,Matrix
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent/'V4'))
from mesh_utils import Batch
s=bpy.context.scene;M=bpy.data.materials;R=random.Random(37911)
OUT=Path(sys.argv[sys.argv.index('--')+1]);OUT.mkdir(parents=True,exist_ok=True)
# Archive prior block geometry in this candidate only; do not alter source file.
for o in list(s.objects):
 if o.type in ('MESH','CURVE','CAMERA','LIGHT'):bpy.data.objects.remove(o,do_unlink=True)
def copy_mat(name,src,c,metal=None,rough=None):
 m=M[src].copy();m.name=name;m.diffuse_color=(*c,1);n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
 for key,val in [('Base Color',(*c,1)),('Metallic',metal),('Roughness',rough)]:
  if val is None:continue
  if not p.inputs[key].is_linked:p.inputs[key].default_value=val
  elif key=='Base Color':
   # Preserve base PBR UV and weather. Tint at source node rather than severing moisture graph.
   for node in n:
    if node.type=='MIX_RGB' and node.blend_type=='MIX' and not node.inputs[1].is_linked:
     node.inputs[1].default_value=(*c,1)
 return m
for name,src,c,met,rough in [
 ('V6_Sandstone','Stone_Light',(.58,.51,.40),0,.69),('V6_BrownBase','Lobby_Stone',(.30,.25,.18),0,.69),
 ('V6_CurtainBlue','Glass_Blue',(.048,.13,.19),.26,.18),('V6_GlassShade','Glass_Grey',(.024,.040,.052),.13,.22),
 ('V6_SilverPanel','Steel_Satin',(.52,.56,.59),.65,.34),('V6_CharcoalFin','Metal_Charcoal',(.07,.085,.094),.44,.47),
 ('V6_WarmOffice','Office_Lit',(.40,.29,.14),.04,.41),('V6_RedSign','Sign_White',(.58,.026,.018),.10,.42),
 ('V6_WhiteSign','Sign_White',(.75,.76,.72),.06,.42)
]:copy_mat(name,src,c,met,rough)
fontp=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc');font=bpy.data.fonts.load(str(fontp)) if fontp.is_file() else None
def letters(B,txt,other,loc,size,mat,rot=(math.pi/2,0,0),vertical=False):
 t=bpy.data.curves.new('V6NameText','FONT');t.body=('\n'.join(txt) if vertical else txt) if font else other
 if font:t.font=font
 t.size=size;t.space_line=.85;t.extrude=.06;t.align_x='CENTER';t.align_y='CENTER';t.resolution_u=3
 o=bpy.data.objects.new(t.name,t);s.collection.objects.link(o);o.location=loc;o.rotation_euler=rot;bpy.context.view_layer.update()
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 B.add(mat,[tuple(o.matrix_world@v.co) for v in me.vertices],[tuple(f.vertices) for f in me.polygons if f.area>1e-9])
 ev.to_mesh_clear();bpy.data.objects.remove(o,do_unlink=True);bpy.data.curves.remove(t)
def facebox(B,m,cx,cy,wd,dp,sg,horiz,u,z,w,d,h,depth=0):
 if horiz:B.box(m,cx+u,cy+sg*(dp/2+depth),z,w,d,h)
 else:B.box(m,cx+sg*(wd/2+depth),cy+u,z,d,w,h)
# HAIXING: two fifteen-storey cream masonry towers and wide four-storey podium.
# Public reference exterior: narrow vertically glazed corners with punched windows,
# roof cornice/raised corner ornament, warm stone podium continuous across twin buildings.
B=Batch('ZGC_HAIDIAN_HAIXING_STUDY')
for cx,wd,dp,H in [(-28,34,30,56),(28,33,29,54)]:
 cy=1.8;floor=(H-15.0)/11
 B.box('V6_GlassShade',cx,cy,(15+H)/2,wd-.54,dp-.54,H-15)
 for k in range(4):
  horiz=k<2;sg=1 if k%2==0 else -1;span=wd if horiz else dp;nb=round(span/2.65);pitch=span/nb
  fb=lambda m,u,z,w,d,h,off=0:facebox(B,m,cx,cy,wd,dp,sg,horiz,u,z,w,d,h,off)
  for j in range(11):
   z=15+(j+.5)*floor
   for i in range(nb):
    u=-span/2+(i+.5)*pitch
    if i in (0,nb-1) or (i in (2,nb-3) and horiz):
     fb('V6_CurtainBlue',u,z,pitch*.90,.15,floor*.93,.03)
     fb('V6_SilverPanel',u,z,pitch*.93,.17,.075,.13)
     fb('V6_CharcoalFin',u-pitch*.45,z,.075,.17,floor,.13)
     if j%3==0:fb('V6_WarmOffice',u,z-floor*.13,pitch*.40,.05,.32,.145)
    else:
     ww=pitch*.56;hh=floor*.57;wall=(floor-hh)/2;gap=(pitch-ww)/2
     fb('V6_Sandstone',u,z+(hh+wall)/2,pitch+.008,.38,wall+.012)
     fb('V6_Sandstone',u,z-(hh+wall)/2,pitch+.008,.38,wall+.012)
     fb('V6_Sandstone',u-(ww+gap)/2,z,gap+.008,.38,hh)
     fb('V6_Sandstone',u+(ww+gap)/2,z,gap+.008,.38,hh)
     fb('V6_GlassShade' if (j+i*3)%9 else 'V6_WarmOffice',u,z,ww,.07,hh,-.10)
     fb('V6_SilverPanel',u,z,.045,.12,hh,.04)
     fb('V6_SilverPanel',u,z+hh*.19,ww,.12,.045,.04)
     fb('V6_Sandstone',u,z-hh*.50,ww+.15,.55,.10,.16)
   if j in (0,7,10):fb('V6_Sandstone',0,z+floor*.46,span+.15,.52,.18,.12)
 # layered cornices and rooftop stub pillars, distinct actual silhouette.
 for z,ex,th in [(H-.18,.35,.45),(H+.16,.60,.29),(H+.53,.40,.42),(H+.90,.15,.20)]:
  B.box('V6_Sandstone',cx,cy,z,wd+ex*2,dp+ex*2,th)
 for x in (-wd/2+.40,wd/2-.40):
  for y in (-dp/2+.40,dp/2-.40):
   B.box('V6_Sandstone',cx+x,cy+y,H+1.10,.43,.43,1.32)
 B.box('V6_BrownBase',cx,cy,H+1.30,wd*.48,dp*.48,1.90)
 letters(B,'海兴大厦','HAIXING',(cx,cy-dp/2+.15,H+2.0),1.78,'V6_RedSign')
# Broad four-floor connected but not empty slab podium.
pw=96;pd=38;B.box('V6_GlassShade',0,0,7.1,pw-.65,pd-.65,14.2)
for side in [-1,1]:
 for j in range(4):
  z=1.95+j*3.53
  for i in range(24):
   xx=-pw/2+(i+.5)*pw/24
   if j==0:
    B.box('V6_BrownBase',xx-pw/48,side*pd/2,z,.48,.72,3.8)
    B.box('V6_CurtainBlue',xx,side*(pd/2+.03),z,3.46,.10,3.22)
    # Visible retail separations, front opening sill and canopy.
    B.box('V6_SilverPanel',xx,side*(pd/2+.18),z,.064,.20,3.24)
    B.box('V6_BrownBase',xx,side*(pd/2+.20),.28,3.6,.55,.38)
   else:
    B.box('V6_Sandstone',xx,side*pd/2,z,3.98,.40,3.45)
    B.box('V6_CurtainBlue',xx,side*(pd/2+.24),z,3.23,.12,1.75)
    B.box('V6_SilverPanel',xx,side*(pd/2+.35),z,.063,.12,1.74)
  B.box('V6_BrownBase',0,side*(pd/2+.11),z+1.71,pw+.3,.70,.27)
 for dx in (-32,0,32):
  B.box('V6_CharcoalFin',dx,side*(pd/2+2.25),3.4,12.,4.4,.24)
  for x in (-5.4,5.4):
   B.rod('V6_SilverPanel',(dx+x,side*(pd/2+3.9),.13),(dx+x,side*(pd/2+3.9),3.31),.115,12)
  B.box('V6_Sandstone',dx,side*(pd/2+3.2),.15,13.,6.6,.24)
for side in (-1,1):
 for j in range(4):
  for i in range(9):
   yy=-pd/2+(i+.5)*pd/9;z=(j+.5)*3.55
   B.box('V6_Sandstone',side*pw/2,yy,z,.45,pd/9+.01,3.53)
   B.box('V6_CurtainBlue',side*(pw/2+.24),yy,z,.09,pd/9*.71,2.13)
B.box('V6_Sandstone',0,0,14.45,pw+.75,pd+.75,.58)
haix,ho=B.finish()
# CHANGYUAN TIANDI: 21-storey two interconnected wings, central convex band of glazing,
# narrow pronounced regular vertical fins and side roof sails. Distinct curve and silhouette;
# approximate public photo shape only.
B=Batch('ZGC_SUZHOU_CHANGYUAN_STUDY')
H=72.;basez=10.3;floors=18;fh=(H-basez)/floors
# Two tall flanking towers with vertical rhythm, slightly offset and shaped independent end walls.
for cx,wd,dep,sgn in [(-28,26,35,-1),(28,26,35,1)]:
 cy=0.;B.box('V6_GlassShade',cx,cy,(basez+H)/2,wd-.30,dep-.30,H-basez)
 for side in (-1,1):
  for j in range(floors):
   z=basez+(j+.5)*fh
   for i in range(8):
    xx=cx-wd/2+(i+.5)*wd/8
    B.box('V6_CurtainBlue',xx,side*(dep/2+.02),z,wd/8*.80,.12,fh*.87)
    B.box('V6_SilverPanel',xx,side*(dep/2+.14),z+.98,wd/8*.80,.22,.12)
   B.box('V6_CharcoalFin',cx,side*(dep/2+.05),z-fh*.48,wd,.27,.12)
  for i in range(9):
   xx=cx-wd/2+i*wd/8
   B.box('V6_SilverPanel',xx,side*(dep/2+.30),(basez+H)/2,.31,.67,H-basez)
   # Real vertical rectangular roof projections forming alternating rooftop rhythm.
   if i%2==0:B.box('V6_CharcoalFin',xx,side*(dep/2+.25),H+.9,.92,1.66,2.70)
 for side in (-1,1):
  for j in range(floors):
   z=basez+(j+.5)*fh
   for i in range(9):
    y=-dep/2+(i+.5)*dep/9
    B.box('V6_CurtainBlue',cx+side*(wd/2+.04),y,z,.12,dep/9*.70,fh*.82)
    B.box('V6_SilverPanel',cx+side*(wd/2+.18),y,z,.45,.13,fh)
 # White silver plate attached to outer forward corner, tall subtle slant crown.
 x=cx+sgn*(wd/2-2.8)
 B.box('V6_SilverPanel',x,-dep/2-.35,(basez+H)/2,5.4,.83,H-basez)
 B.add('V6_SilverPanel',[(x-2.7,-dep/2-.75,H),(x+2.7,-dep/2-.75,H),(x+2.7,-dep/2-.75,H+4.1),(x-2.7,-dep/2-.75,H+1.1)],[(0,1,2,3)])
 letters(B,'长远天地','CHANGYUAN',(x,-dep/2-.85,H-9.1),2.35,'V6_CharcoalFin',vertical=True)
 B.box('V6_CharcoalFin',cx,cy,H+.15,wd+.25,dep+.25,.46)
 B.box('V6_SilverPanel',cx,cy+2,H+1.35,wd*.55,dep*.38,2.20)
# Center convex glass ring. Genuine curved vertical panels and continuous aluminum ribbons.
N=20
def ring(z,offset=0):
 pts=[]
 for i in range(N+1):
  u=-1+2*i/N;x=14.2*u;y=-15.3-8.6*math.sqrt(max(0,1-u*u))-offset
  pts.append((x,y,z))
 return pts
def strip(z0,z1,mat,offset=0):
 a=ring(z0,offset);b=ring(z1,offset)
 B.add(mat,a+b,[(i,i+1,i+N+2,i+N+1) for i in range(N)],True)
# Solid rear, no open floating facade.
B.box('V6_CharcoalFin',0,2,(basez+H)/2,29,34,H-basez)
for j in range(floors):
 lo=basez+j*fh;hi=lo+fh
 strip(lo,hi,'V6_CurtainBlue',.13)
 strip(lo,lo+.25,'V6_SilverPanel',.38)
 strip(hi-.22,hi,'V6_CharcoalFin',.25)
 for i in range(0,N+1,2):
  a=ring(lo+.25,.26)[i];b=ring(hi-.24,.26)[i];B.rod('V6_SilverPanel',a,b,.051,8)
strip(H,H+1.32,'V6_CharcoalFin',.25)
# Three-floor retail podium and sheltered office entry with actual canopy/corner bays.
pw=85;pd=40
B.box('V6_GlassShade',0,0,5.0,pw-.4,pd-.4,10.0)
for side in (-1,1):
 for j in range(3):
  z=(j+.5)*3.33
  for i in range(20):
   x=-pw/2+(i+.5)*pw/20
   B.box('V6_CurtainBlue',x,side*(pd/2+.06),z,pw/20*.90,.13,2.77)
   B.box('V6_SilverPanel',x-pw/40,side*(pd/2+.17),z,.22,.34,3.33)
  B.box('V6_SilverPanel',0,side*(pd/2+.1),z+1.52,pw+.15,.42,.25)
 for x in (-37,-28,28,37):
  B.box('V6_SilverPanel',x,side*(pd/2+.12),5.0,.72,.62,10.1)
 B.box('V6_SilverPanel',0,side*(pd/2+1.9),4.1,21,4.2,.30)
 for x in (-9.8,9.8):B.rod('V6_SilverPanel',(x,side*(pd/2+3.7),.12),(x,side*(pd/2+3.7),4.02),.14,12)
 letters(B,'长远天地','CHANGYUAN',(0,side*(pd/2+.35),4.62),1.06,'V6_WhiteSign',rot=(math.pi/2,0,0 if side<0 else math.pi))
for side in (-1,1):
 B.box('V6_SilverPanel',side*pw/2,0,4.9,.40,pd,9.80)
 for j in range(3):
  for i in range(10):B.box('V6_CurtainBlue',side*(pw/2+.24),-pd/2+(i+.5)*pd/10,(j+.5)*3.33,.10,pd/10*.70,2.25)
B.box('V6_SilverPanel',0,0,10.0,pw+.5,pd+.5,.56)
ch,co=B.finish()
# Remove vanishingly small glyph triangles. Exporter also verifies roundtrip.
import bmesh
for coll,obs in [(haix,ho),(ch,co)]:
 for o in obs:
  if any(f.area<1e-10 for f in o.data.polygons):
   bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bad=[f for f in bm.faces if f.calc_area()<1e-7];bmesh.ops.delete(bm,geom=bad,context='FACES_ONLY');bm.to_mesh(o.data);bm.free();o.data.update()
def bounds(obs):
 pts=[o.matrix_world@v.co for o in obs for v in o.data.vertices];return [[min(p[i] for p in pts) for i in range(3)],[max(p[i] for p in pts) for i in range(3)]]
# Separate authored models at zero local pivot. Inspect one asset at a time.
for coll,obs in [(haix,ho),(ch,co)]:
 for o in obs:o.hide_render=False
receipt=[dict(asset=c.name,objects=len(obs),bounds_m=bounds(obs),triangles=sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in obs),zero_degenerate_faces=sum(f.area<1e-10 for o in obs for f in o.data.polygons)) for c,obs in [(haix,ho),(ch,co)]]
assert all(e['zero_degenerate_faces']==0 for e in receipt)
(OUT/'adjacent_geometry_receipt.json').write_text(json.dumps(receipt,indent=2))
# Neutral actual asset preview ground and physically lit sky. Existing packed materials reused.
ground=B=Batch('V6_AssetReviewGround',preview=True);B.box('Lobby_Stone',0,0,-.17,155,145,.30);B.finish()
d=bpy.data.lights.new('V6_ReviewSun','SUN');d.energy=3.;d.angle=math.radians(3);d.color=(1,.96,.90)
o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o);o.rotation_euler=(.54,-.43,-.52)
s.render.engine='CYCLES';s.cycles.samples=32;s.cycles.use_denoising=False;s.render.resolution_x=1280;s.render.resolution_y=850;s.render.resolution_percentage=100;s.render.threads_mode='FIXED';s.render.threads=5
camd=bpy.data.cameras.new('V6_AssetReview');cam=bpy.data.objects.new(camd.name,camd);s.collection.objects.link(cam);cam.data.lens=39;s.camera=cam;s.view_settings.exposure=.2
# Default inspection shows Haixing alone, alternate model collection remains editable.
haix.hide_render=False;haix.hide_viewport=False;ch.hide_render=True;ch.hide_viewport=True
cam.location=(-102,-175,70);cam.rotation_euler=(Vector((0,0,29))-cam.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'ZGC_V6_AdjacentBuildingLibrary.blend'),compress=True)
for coll,obs in [(haix,ho),(ch,co)]:
 for c in (haix,ch):c.hide_render=(c!=coll);c.hide_viewport=(c!=coll)
 H=next(e['bounds_m'][1][2] for e in receipt if e['asset']==coll.name)
 for view,loc in [('front',(-102,-175,70)),('rear',(110,178,82))]:
  cam.location=loc;cam.rotation_euler=(Vector((0,0,H*.49))-cam.location).to_track_quat('-Z','Y').to_euler();s.render.filepath=str(OUT/f'{coll.name}_{view}.png');bpy.ops.render.render(write_still=True)
print(receipt)
