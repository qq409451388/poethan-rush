"""ZGC V7: grade-aware original route landscape and differentiated scenic sectors.
Uses existing exact V6 road and 9 placed hero FBX; never modifies road, vehicle, physics or records.
Entire scene coordinate system is authored game route, not real surveying or geographic replication.
Blender offline art/station validation only. Reproducible from V6 package + locked CC0 source + tree library.
Usage: blender -b V6_Route.blend -P build_route_landscape.py -- out route.csv texture_dir tree_library.blend
"""
import bpy,sys,math,json,csv,hashlib,random
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:];OUT=Path(A[0]);OUT.mkdir(parents=True,exist_ok=True);route_path=Path(A[1]);T=Path(A[2]);tree_lib=A[3]
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'V4'))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mesh_utils import Batch
s=bpy.context.scene;M=bpy.data.materials;R=random.Random(62031)
r=np.array([[float(q[k]) for k in ('x_m','y_m','z_m','heading_rad','curvature_1_per_m')] for q in csv.DictReader(route_path.open())]);assert len(r)==8601
kd=cKDTree(r[:,:2])
def P(st,side=0,z=0):
 x,y,h,a,_=r[int(st)];return Vector((x-math.sin(a)*side,y+math.cos(a)*side,h+z))
def h(st):return float(r[int(st),3])
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def transform(st,side=0,rot=0,z=None):
 q=P(st,side)
 if z is not None:q.z=z
 return Matrix.Translation(q)@Matrix.Rotation(h(st)+rot,4,'Z')
def mk(name,col,rough=.7,metal=0):
 m=M.new(name);m.use_nodes=True;m.diffuse_color=(*col,1);p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*col,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;return m
def derived(name,src,col=None):
 m=M[src].copy();m.name=name
 if col:
  m.diffuse_color=(*col,1);p=m.node_tree.nodes['Principled BSDF']
  if not p.inputs['Base Color'].is_linked:p.inputs['Base Color'].default_value=(*col,1)
 return m
# Verify the previously downloaded, licensed source material maps before use.
lock=json.loads((T/'texture_lock.json').read_text());assert len(lock)==6
def im(asset,slot,non=False):
 e=next(e for e in lock if e['asset']==asset and e['slot']==slot);f=T/e['file'];assert f.stat().st_size==e['bytes'] and hashlib.md5(f.read_bytes()).hexdigest()==e['md5']
 x=bpy.data.images.load(str(f),check_existing=True);x.colorspace_settings.name='Non-Color' if non else 'sRGB';x.use_fake_user=True;return x
# Terrain material has true albedo, roughness and normal mapping plus authored broad-scale mixing.
terrain=mk('V7_Corridor_Terrain',(.18,.25,.12),.88)
n=terrain.node_tree.nodes;l=terrain.node_tree.links;pr=n['Principled BSDF'];uv=n.new('ShaderNodeUVMap');uv.uv_map='UV0';attr=n.new('ShaderNodeVertexColor');attr.layer_name='TerrainMix'
sep=n.new('ShaderNodeSeparateColor');l.new(attr.outputs['Color'],sep.inputs[0])
def image_node(asset,slot,non=False):
 o=n.new('ShaderNodeTexImage');o.image=im(asset,slot,non);l.new(uv.outputs[0],o.inputs['Vector']);return o
g=image_node('leafy_grass','Diffuse');rock=image_node('rocky_terrain','Diffuse')
# Green park turf derived from real grass texture luminance, rather than the dry source color.
bw=n.new('ShaderNodeRGBToBW');l.new(g.outputs['Color'],bw.inputs['Color'])
ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.03;ramp.color_ramp.elements[0].color=(.045,.082,.025,1);ramp.color_ramp.elements[1].position=.74;ramp.color_ramp.elements[1].color=(.27,.38,.12,1);l.new(bw.outputs[0],ramp.inputs[0])
mix=n.new('ShaderNodeMixRGB');l.new(sep.outputs['Red'],mix.inputs[0]);l.new(rock.outputs['Color'],mix.inputs[1]);l.new(ramp.outputs[0],mix.inputs[2])
shade=n.new('ShaderNodeMixRGB');shade.blend_type='MULTIPLY';shade.inputs[0].default_value=.25;l.new(mix.outputs[0],shade.inputs[1]);shade.inputs[2].default_value=(.56,.70,.52,1)
# Urban ground does not turn green between lots: separate muted paving/soil mix.
urb=n.new('ShaderNodeMixRGB');l.new(sep.outputs['Blue'],urb.inputs[0]);l.new(shade.outputs[0],urb.inputs[1]);urb.inputs[2].default_value=(.265,.248,.218,1)
wet=n.new('ShaderNodeValue');wet.name='Wetness';wet.outputs[0].default_value=0
snow=n.new('ShaderNodeValue');snow.name='SnowAmount';snow.outputs[0].default_value=0
damp=n.new('ShaderNodeMixRGB');l.new(wet.outputs[0],damp.inputs[0]);l.new(urb.outputs[0],damp.inputs[1])
dark=n.new('ShaderNodeMixRGB');dark.blend_type='MULTIPLY';dark.inputs[0].default_value=1;l.new(urb.outputs[0],dark.inputs[1]);dark.inputs[2].default_value=(.49,.55,.59,1);l.new(dark.outputs[0],damp.inputs[2])
sn=n.new('ShaderNodeMixRGB');l.new(snow.outputs[0],sn.inputs[0]);l.new(damp.outputs[0],sn.inputs[1]);sn.inputs[2].default_value=(.72,.78,.82,1);l.new(sn.outputs[0],pr.inputs['Base Color'])
norm1=image_node('leafy_grass','nor_gl',True);norm2=image_node('rocky_terrain','nor_gl',True);nm=n.new('ShaderNodeMixRGB');l.new(sep.outputs['Red'],nm.inputs[0]);l.new(norm2.outputs['Color'],nm.inputs[1]);l.new(norm1.outputs['Color'],nm.inputs[2]);normal=n.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=.55;l.new(nm.outputs[0],normal.inputs['Color']);l.new(normal.outputs[0],pr.inputs['Normal'])
arm1=image_node('leafy_grass','arm',True);arm2=image_node('rocky_terrain','arm',True);am=n.new('ShaderNodeMixRGB');l.new(sep.outputs['Red'],am.inputs[0]);l.new(arm2.outputs['Color'],am.inputs[1]);l.new(arm1.outputs['Color'],am.inputs[2]);asep=n.new('ShaderNodeSeparateColor');l.new(am.outputs[0],asep.inputs[0]);rgh=n.new('ShaderNodeMixRGB');l.new(wet.outputs[0],rgh.inputs[0]);l.new(asep.outputs['Green'],rgh.inputs[1]);rgh.inputs[2].default_value=(.53,.53,.53,1);l.new(rgh.outputs[0],pr.inputs['Roughness'])
# Fixed world terrain, sampled at 4 m, true sculpted lake and cut road sections.
# All XY positions are artist-authored route-local metres. Nearest centreline grade is measured from locked CSV.
xmin=int(math.floor((r[:,0].min()-270)/4)*4);xmax=int(math.ceil((r[:,0].max()+270)/4)*4)
ymin=int(math.floor((r[:,1].min()-270)/4)*4);ymax=int(math.ceil((r[:,1].max()+270)/4)*4)
xs=np.arange(xmin,xmax+4,4);ys=np.arange(ymin,ymax+4,4);X,Y=np.meshgrid(xs,ys);xy=np.column_stack([X.ravel(),Y.ravel()]);dist,ix=kd.query(xy,workers=4)
st=ix.astype(float);road_z=r[ix,2]
base=-.26+smooth(38,110,dist)*(.35*np.sin(xy[:,0]*.019)*np.cos(xy[:,1]*.014)+.23*np.sin(xy[:,1]*.028)+.12*np.cos(xy[:,0]*.034))
# Lake outline: joined organic basins inside the western garden area, only on game-local terrain.
def lake_metric(xy0):
 x,y=xy0[:,0],xy0[:,1]
 def ell(cx,cy,rx,ry):
  a=np.arctan2((y-cy)/ry,(x-cx)/rx);rr=np.hypot((x-cx)/rx,(y-cy)/ry)
  return rr/(1+.07*np.sin(3*a+.5)+.035*np.sin(7*a))
 return np.minimum(ell(-390,1434,250,152),ell(-249,1320,163,127))
lake=lake_metric(xy);water_level=-.76
lake_floor=water_level-1.2*(1-smooth(.10,.92,lake))-.18
base=np.minimum(base, np.where(lake<1.08, lake_floor+smooth(.88,1.08,lake)*1.15,base))
# Any depressed road gets actual excavation; near surfaces remain below locked road.
target=np.minimum(base,road_z-.47)
near=1-smooth(13.0,25.0,dist)
Z=base*(1-near)+target*near
# Enforce enough margin across actual mesh interpolation for every 18m carriageway and shoulders.
# Wider safety band prevents triangle interpolation across a rapidly varying trench lip.
Z=np.where(dist<16.0,np.minimum(Z,road_z-.47),Z)
# Ground remains flat in company hero lots. Non-urban parks have visible real grass material.
urban=np.maximum(1-smooth(550,780,st),smooth(7650,7890,st))
# Rocky strip beside retaining walls and near water. Soft grass/ground transitions.
rockmask=np.maximum(1-smooth(0.94,1.14,lake),smooth(12,15,dist)*(1-smooth(17,25,dist))*smooth(.6,3.2,-road_z))
grass=np.clip((1-urban)*(.96-.70*rockmask+.09*np.sin(xy[:,0]*.055)*np.cos(xy[:,1]*.047)),.08,1)
colors=np.column_stack([grass,rockmask,urban,np.ones_like(grass)]).astype(np.float32)
vertices=np.column_stack([xy,Z]).astype(np.float32);nx=len(xs);ny=len(ys)
# Deterministic split of actual grid into upward-oriented triangles, exact collision check below.
iy,ixx=np.meshgrid(np.arange(ny-1),np.arange(nx-1),indexing='ij');j=(iy*nx+ixx).ravel()
faces=np.column_stack([j,j+1,j+nx+1,j+nx])
mesh=bpy.data.meshes.new('V7_GradeAwareTerrain');mesh.from_pydata(vertices.tolist(),[],faces.tolist());mesh.update()
obj=bpy.data.objects.new(mesh.name,mesh);coll=bpy.data.collections.new('V7_GradeAwareTerrain');s.collection.children.link(coll);coll.objects.link(obj);mesh.materials.append(terrain);obj['asset_group']=coll.name
for o in list(bpy.data.objects):
 if o.name.startswith('ZGC_V6_PlaceholderGround'):bpy.data.objects.remove(o,do_unlink=True)
uvl=mesh.uv_layers.new(name='UV0');vi=np.empty(len(mesh.loops),dtype=np.int32);mesh.loops.foreach_get('vertex_index',vi);uvl.data.foreach_set('uv',(xy[vi]/2.0).astype(np.float32).ravel())
ca=mesh.color_attributes.new(name='TerrainMix',type='FLOAT_COLOR',domain='POINT');ca.data.foreach_set('color',colors.ravel())
ex=mesh.color_attributes.new(name='Exposure',type='FLOAT_COLOR',domain='POINT');ex.data.foreach_set('color',np.column_stack([np.ones(len(xy)),np.full(len(xy),.2),np.clip(Z/25,0,1),np.ones(len(xy))]).astype(np.float32).ravel())
mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=np.bool_))
# Validate the actual terrain quad triangles through real ray casts at all 1m route stations,
# road centre and lane boundary, inside the original 18m road. A terrain mesh above road fails hard.
bvh=BVHTree.FromPolygons([Vector(v) for v in vertices],faces.tolist(),all_triangles=False)
minclear=999.;hits=0
for i in range(len(r)):
 for lateral in (-9.,-4.5,0.,4.5,9.):
  q=P(i,lateral);hit,normal,ind,d=bvh.ray_cast(q+Vector((0,0,100)),Vector((0,0,-1)),200)
  assert hit is not None,(i,lateral);gap=q.z-hit.z;minclear=min(minclear,gap);hits+=1
assert minclear>.10,minclear
print('V7 actual ground rays',hits,'min gap',minclear,flush=True)
# Ground sampling for real scene placement (nearest grid interpolation, not geographic survey).
def ground(x,y):
 a=np.clip((x-xmin)/4,0,nx-1.0001);b=np.clip((y-ymin)/4,0,ny-1.0001);i=int(a);j=int(b);u=a-i;v=b-j
 z=Z.reshape(ny,nx);return float((1-u)*(1-v)*z[j,i]+u*(1-v)*z[j,i+1]+(1-u)*v*z[j+1,i]+u*v*z[j+1,i+1])
# Genuine water mesh uses the sculpted shore. Broad irregular outline real geometry, with ripples and reflections.
water=mk('V7_ParkWater',(.038,.105,.088),.19,.06);wp=water.node_tree.nodes['Principled BSDF'];wp.inputs['IOR'].default_value=1.333;wp.inputs['Transmission Weight'].default_value=.13
wn=water.node_tree.nodes;wl=water.node_tree.links;tc=wn.new('ShaderNodeTexCoord');no=wn.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=.31;no.inputs['Detail'].default_value=3;no.inputs['Roughness'].default_value=.60;wl.new(tc.outputs['Object'],no.inputs[0]);bump=wn.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.31;bump.inputs['Distance'].default_value=.065;wl.new(no.outputs['Fac'],bump.inputs['Height']);wl.new(bump.outputs[0],wp.inputs['Normal'])
B=Batch('V7_WesternGarden_Lake')
for cx,cy,rx,ry in [(-390,1434,250,152),(-249,1320,163,127)]:
 # Grid rather than large overlapping disks: include only faces inside unified sculpted lake.
 pass
mask=(lake.reshape(ny,nx)<1.006);lv=[];lf=[];key={}
for j0 in range(ny-1):
 for i0 in range(nx-1):
  if not mask[j0:j0+2,i0:i0+2].all():continue
  ids=[]
  for jj,ii in [(j0,i0),(j0,i0+1),(j0+1,i0+1),(j0+1,i0)]:
   k=(jj,ii)
   if k not in key:key[k]=len(lv);lv.append((xs[ii],ys[jj],water_level))
   ids.append(key[k])
  lf.append(tuple(ids))
B.add('V7_ParkWater',lv,lf,True);B.finish()
# Extend sidewalks into new streets. Use original 1m route tangent; all new strip widths < radius bound.
def ribbon(B,st0,st1,lo,hi,mat,z):
 v=[];f=[]
 for i in range(st0,st1+1):v.extend([tuple(P(i,lo,z)),tuple(P(i,hi,z))])
 for k in range(st1-st0):q=k*2;f.append((q,q+2,q+3,q+1))
 B.add(mat,v,f)
# Bridge zones use hard shoulder; at grade use 2-level curb and walkway.
B=Batch('V7_ExpandedSidewalks')
for a,b in [(682,3480),(4460,5215),(5820,6220),(6670,7790),(8380,8600)]:
 for sign in [-1,1]:
  lo,hi=sorted((sign*11.15,sign*15.65));ribbon(B,a,b,lo,hi,'Paving',.06)
  lo,hi=sorted((sign*15.65,sign*19.0));ribbon(B,a,b,lo,hi,'Planter_Concrete',.03)
  lo,hi=sorted((sign*11.15,sign*11.30));ribbon(B,a,b,lo,hi,'Stone_Gray',.12)
# Width changes deliberately in the park, a more intimate curving path, not broad street everywhere.
for sign in [-1,1]:
 lo,hi=sorted((sign*11.15,sign*13.9));ribbon(B,3480,4460,lo,hi,'Paving',.06)
B.finish()
# Original civil structures following locked elevated grade. True solid deck, beam, supports and parapet.
# Only outside carriageway; collisions/route remain unchanged.
B=Batch('V7_Viaducts')
deck_ranges=[]
for st0,st1 in [(3520,4445),(5240,5805)]:
 # Deck follows full gradual transition: road surface remains exact prior geometry.
 a,b=st0,st1
 deck_ranges.append([a,b])
 for sign in (-1,1):
  # closed fascia beneath road surface, beam-like tapered cross section
  v=[];f=[]
  for st in range(a,b+1,2):
   v.extend([tuple(P(st,sign*9.25,-.10)),tuple(P(st,sign*9.17,-.74)),tuple(P(st,sign*7.6,-1.20))])
  for j in range(len(v)//3-1):
   k=3*j
   for q in (0,1):f.append((k+q,k+q+1,k+q+4,k+q+3) if sign>0 else (k+q+3,k+q+4,k+q+1,k+q))
  B.add('V6_SilverPanel',v,f); 
  lo,hi=sorted((sign*9.20,sign*9.63));ribbon(B,a,b,lo,hi,'V6_Sandstone',.38)
  # Solid barrier sides and upper rails.
  v=[];f=[]
  for st in range(a,b+1):v.extend([tuple(P(st,sign*9.48,.02)),tuple(P(st,sign*9.48,.74))])
  for k in range(len(v)//2-1):j=k*2;f.append((j,j+1,j+3,j+2))
  B.add('V6_Sandstone',v,f)
  for st in range(a,b,3):
   B.rod('V6_CharcoalFin',P(st,sign*9.48,.73),P(min(st+3,b),sign*9.48,.73),.045,8)
  for st in range(a,b,12):B.rod('V6_CharcoalFin',P(st,sign*9.48,.52),P(st,sign*9.48,.96),.035,8)
 # Real underside and central box beam.
 ribbon(B,a,b,-7.6,7.6,'V6_Sandstone',-1.2)
 for st in range(a+12,b-10,29):
  q=P(st);g=ground(q.x,q.y)
  if q.z-g<2.7:continue
  # In lake, foundation extends below water; other piers visibly rooted in terrain.
  for off in (-3.2,3.2):
   pos=P(st,off);g=ground(pos.x,pos.y)
   height=pos.z-1.0-g
   if height<=1.5:continue
   B.box('V6_Sandstone',pos.x,pos.y,g+height*.5,1.18,1.42,height,h(st))
   B.box('V6_BrownBase',pos.x,pos.y,g+.26,2.0,2.25,.55,h(st))
   B.box('V6_Sandstone',pos.x,pos.y,pos.z-1.15,2.0,2.1,.52,h(st))
  q=P(st,0,-1.14);B.box('V6_Sandstone',*q,1.48,14.0,.60,h(st))
B.finish()
# Trench along actual negative-z road, retain cut faces using grade-dependent top.
B=Batch('V7_CutAndRetainingWalls')
for sign in [-1,1]:
 v=[];f=[]
 for st in range(6250,6661):
  low=P(st,sign*11.8,-.25);high=low.copy();high.z=max(low.z+.25,ground(low.x,low.y)+.23,-.05)
  v.extend([tuple(low),tuple(high)])
 for i in range(410):q=2*i;f.append((q,q+1,q+3,q+2) if sign>0 else (q+2,q+3,q+1,q))
 B.add('V6_Sandstone',v,f)
 # Panels, coping and visible drain grates. All actual locations outside shoulder.
 for st in range(6252,6659,6):
  q=P(st,sign*11.76);top=max(q.z+.2,-.05);hh=top-q.z+.2
  if hh>.7:
   B.box('V6_CharcoalFin',q.x,q.y,q.z+hh*.5,.11,.13,hh,h(st))
   q0=P(st,sign*12.1);B.box('V6_Sandstone',q0.x,q0.y,top+.03,6.0,.55,.20,h(st))
 for st in range(6255,6659,18):
  q=P(st,sign*11.36,.015);B.box('V6_CharcoalFin',*q,.46,.24,.04,h(st))
B.finish()
# Terraced cut-wall finish: physical coping, base splash strips and planted rail above the cut.
B=Batch('V7_RetainingDetail')
for sign in (-1,1):
 for st in range(6250,6660,3):
  q=P(st,sign*11.78);q2=P(st+3,sign*11.78)
  z=max(q.z+.24,-.05);z2=max(q2.z+.24,-.05)
  if z-q.z>.8:
   B.add('V6_BrownBase',[tuple(q+Vector((0,0,.04))),tuple(q2+Vector((0,0,.04))),tuple(q2+Vector((0,0,.35))),tuple(q+Vector((0,0,.35)))],[(0,1,2,3)] if sign>0 else [(3,2,1,0)])
   B.rod('V6_SilverPanel',(q.x,q.y,z+.65),(q2.x,q2.y,z2+.65),.045,9)
   B.rod('V6_CharcoalFin',(q.x,q.y,z+.08),(q.x,q.y,z+.65),.04,8)
   for off in (.9,2.1):
    if q.z+off<z-.1 and q2.z+off<z2-.1:
     B.rod('V6_BrownBase',q+Vector((0,0,off)),q2+Vector((0,0,off)),.018,8)
B.finish()
# Original local side road at 5500m, under elevated road, only scenic. Real mesh width and markings.
B=Batch('V7_InterchangeSurfaceStreet')
st=5485;tr=transform(st,0,math.pi/2,z=-.12)
def tb(B,m,x,y,z,w,d,H,rot=0):B.box(m,*(tr@Vector((x,y,z))),w,d,H,h(st)+math.pi/2+rot)
tb(B,'Asphalt',0,0,.0,190,13,.16)
for x in range(-90,91,10):tb(B,'Line_White' if M.get('Line_White') else 'Sign_White',x,0,.10,4,.10,.025)
for sign in [-1,1]:
 tb(B,'Paving',0,sign*8.2,.05,190,3.0,.17)
 for x in range(-72,73,24):
  a=tr@Vector((x,sign*8.3,.15));b=a+Vector((0,0,6.2));B.rod('V6_CharcoalFin',a,b,.09,8)
B.finish()
# Scenic building assets. Distinct original forms. Place only if conservative XY AABB clear
# of ALL 8601 road centreline stations and previously accepted nine hero lots.
hero=json.loads((Path(A[1]).parent.parent/'V6'/'route_placement_receipt.json').read_text()) if (Path(A[1]).parent.parent/'V6'/'route_placement_receipt.json').is_file() else {}
boxes=[tuple(e['world_aabb_m']) for e in hero.get('hero_receipts',[])]
scene_lots=[];groups=[]
def boxclear(box):
 q=np.maximum(np.maximum(np.array(box[:2])-r[:,:2],r[:,:2]-np.array(box[2:])),0);return float(np.linalg.norm(q,axis=1).min())
def overlap(a,b,margin=1.0):return a[0]-margin<b[2] and b[0]-margin<a[2] and a[1]-margin<b[3] and b[1]-margin<a[3]
def new_lot(name,st,side,w,d,height,rot=0):
 q=P(st,side);z=ground(q.x,q.y)+.10;tr=transform(st,side,rot,z)
 points=[tr@Vector((x,y,0)) for x in [-w/2-2,w/2+2] for y in [-d/2-2,d/2+2]]
 box=(min(p.x for p in points),min(p.y for p in points),max(p.x for p in points),max(p.y for p in points))
 cl=boxclear(box)
 if cl<14 or any(overlap(box,x,3) for x in boxes):print('Reject lot',name,cl,flush=True);return None
 boxes.append(box);scene_lots.append(dict(asset=name,station_m=st,side_m=side,world_bounds=box,road_clearance_m=cl,height_m=height,scope='original non-surveyed scenic building'));return tr
def lotbox(B,tr,m,x,y,z,w,d,H,rr=0):B.box(m,*(tr@Vector((x,y,z))),w,d,H,tr.to_euler().z+rr)
def lotrod(B,tr,m,a,b,r0=.06):B.rod(m,tr@Vector(a),tr@Vector(b),r0,10)
def signtext(B,tr,txt,x,y,z,size,material='Sign_White'):
 # Fonts are editable only until mesh conversion; output actual glyph geometry.
 fontp=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
 if not fontp.is_file():return
 name='V7_OriginalSign';t=bpy.data.curves.new(name,'FONT');t.body=txt;t.font=bpy.data.fonts.load(str(fontp),check_existing=True);t.align_x='CENTER';t.align_y='CENTER';t.size=size;t.extrude=.014;t.resolution_u=3
 o=bpy.data.objects.new(name,t);s.collection.objects.link(o);o.location=tr@Vector((x,y,z));o.rotation_euler=(math.pi/2,0,tr.to_euler().z);bpy.context.view_layer.update();ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();B.add(material,[tuple(o.matrix_world@v.co) for v in me.vertices],[tuple(f.vertices) for f in me.polygons if f.area>1e-9]);ev.to_mesh_clear();bpy.data.objects.remove(o,do_unlink=True);bpy.data.curves.remove(t)
for name,src,col in [('V7_CampusBrick','Brick_Russet' if M.get('Brick_Russet') else 'V6_BrownBase',(.39,.20,.135)),('V7_LibraryStone','V6_Sandstone',(.62,.57,.48)),('V7_GreenRoof','V6_CharcoalFin',(.075,.21,.17)),('V7_GrayRoof','V6_CharcoalFin',(.14,.15,.16)),('V7_ResidenceCream','V6_Sandstone',(.68,.60,.47))]:derived(name,src,col)
def acad(name,st,side,w,d,floors,style,rot):
 H=5+3.6*floors;tr=new_lot(name,st,side,w+3,d+5,H+4,rot)
 if tr is None:return
 B=Batch(name);b=lambda m,x,y,z,W,D,H,rr=0:lotbox(B,tr,m,x,y,z,W,D,H,rr)
 # Real horizontal plinth and three independent massing typologies.
 b('Paving',0,0,-.12,w+3,d+5,.24)
 wall='V7_CampusBrick' if style==0 else 'V7_LibraryStone' if style==1 else 'V6_SilverPanel'
 gl='V6_CurtainBlue'
 # Low frontage, clear glazed entrance and stone steps.
 b('V6_BrownBase',0,0,2.4,w,d,4.8);b('V6_GlassShade',0,-d/2-.04,2.2,w*.46,.12,3.1)
 for x in np.linspace(-w*.23,w*.23,8):b('V6_SilverPanel',float(x),-d/2-.20,2.2,.075,.36,3.1)
 for j in range(4):
  b('V7_LibraryStone',0,-d/2-.60-j*.5,.14+j*.13,w*.42,1.2,.26)
 b(wall,0,-d/2-2.3,4.65,w*.47,4.7,.36)
 for xx in (-w*.21,w*.21):lotrod(B,tr,'V7_LibraryStone',(xx,-d/2-4.1,.18),(xx,-d/2-4.1,4.48),.36)
 # Wing variations: science building with terraced glass corners, library solid vertical
 # stone rhythm, academy brick with recesses and independent multi-volume roof.
 for j in range(floors):
  zz=5+(j+.5)*3.6;ww=w-((j//3)*3.0 if style==2 else 0);dd=d-(1.4*(j//4) if style==1 else 0)
  b(wall,0,0,zz,ww,dd,3.6)
  for sign in (-1,1):
   n=max(5,int(ww/3.28));pitch=ww/n
   for i in range(n):
    xx=-ww/2+(i+.5)*pitch
    b(gl,xx,sign*(dd/2+.045),zz,pitch*(.80 if style==2 else .58),.12,2.31)
    b('V6_SilverPanel',xx,sign*(dd/2+.14),zz,.055,.17,2.3)
    b('V7_LibraryStone',xx,sign*(dd/2+.16),zz-1.20,pitch*.75,.28,.13)
    if style==1:b('V7_LibraryStone',xx-pitch*.48,sign*(dd/2+.18),zz,.23,.45,3.60)
   b('V7_LibraryStone' if style!=2 else 'V6_CharcoalFin',0,sign*dd/2,zz-1.77,ww+.15,.32,.16)
   nd=max(5,int(dd/3.3))
   for i in range(nd):
    yy=-dd/2+(i+.5)*dd/nd
    b(gl,sign*(ww/2+.03),yy,zz,.12,dd/nd*.65,2.24)
 if style==0:
  # Sloping roof with real ridge and fascia, non-branded original traditional academic proportions.
  V=[(-ww/2-.70,-dd/2-.5,H),(ww/2+.70,-dd/2-.5,H),(ww/2+.70,0,H+2.5),(-ww/2-.70,0,H+2.5),(-ww/2-.70,dd/2+.5,H),(ww/2+.70,dd/2+.5,H)]
  B.add('V7_GrayRoof',[tuple(tr@Vector(v)) for v in V],[(0,1,2,3),(3,2,5,4),(0,3,4),(1,5,2)])
  lotrod(B,tr,'V6_CharcoalFin',(-ww/2-.6,0,H+2.5),(ww/2+.6,0,H+2.5),.10)
 else:
  b('V7_LibraryStone' if style==1 else 'V6_SilverPanel',0,0,H+.28,ww+.50,dd+.5,.56)
  b('V6_CharcoalFin',0,1,H+1.45,ww*.54,dd*.36,2.2)
 signtext(B,tr,('书院图书馆','研究服务中心','科学交流馆')[style],0,-d/2-.28,3.77,.86)
 coll,obs=B.finish();groups.append(coll.name)
# Deliberately different academic identity, not a real named campus reconstruction.
for a in [
 ('V7_Academy_Library',1050,70,62,27,4,0,.0),
 ('V7_Research_Court',1270,-60,54,30,6,2,math.pi),
 ('V7_Archive_Hall',1540,55,54,27,4,1,0),
 ('V7_Science_Exchange',1820,-50,50,28,5,2,math.pi),
 ('V7_Suburban_Court',7135,60,45,25,7,1,0),
 ('V7_Community_Library',7460,-54,49,25,3,0,math.pi)]:acad(*a)
# Distinct distant office/residential context near elevated segment. No identity or survey claim.
def tower_context(name,st,side,w,d,floors,style):
 H=5+3.15*floors;tr=new_lot(name,st,side,w+2,d+2,H+4,0 if side>0 else math.pi)
 if tr is None:return
 B=Batch(name);b=lambda m,x,y,z,W,D,H:lotbox(B,tr,m,x,y,z,W,D,H)
 b('Paving',0,0,-.1,w+3,d+3,.2)
 b('V6_BrownBase',0,0,2.4,w,d,4.8)
 for j in range(floors):
  z=5+(j+.5)*3.15;k=max(0,j-3) if style==2 else 0;ww=w-min(k//3,2)*2.7
  wall=['V7_LibraryStone','V7_ResidenceCream','V6_SilverPanel'][style]
  b(wall,0,0,z,ww,d,3.15)
  for sign in [-1,1]:
   n=max(4,int(ww/2.9));pitch=ww/n
   for i in range(n):
    x=-ww/2+(i+.5)*pitch
    b('V6_CurtainBlue',x,sign*(d/2+.05),z,pitch*.67,.10,2.12)
    b('V6_SilverPanel',x,sign*(d/2+.16),z,.05,.10,2.05)
    if style==1 and i%2==0:
     b('V7_LibraryStone',x,sign*(d/2+.60),z-1.03,pitch*.93,1.3,.19)
     b('V6_CurtainBlue',x,sign*(d/2+1.22),z-.5,pitch*.88,.07,.76)
   b('V6_CharcoalFin' if style==2 else 'V7_LibraryStone',0,sign*(d/2+.10),z-1.49,ww+.13,.36,.16)
   nd=max(4,int(d/3.2))
   for i in range(nd):
    y=-d/2+(i+.5)*d/nd;b('V6_CurtainBlue',sign*(ww/2+.04),y,z,.09,d/nd*.68,2.12)
 b('V7_LibraryStone',0,0,H+.20,ww+.6,d+.6,.4)
 b('V6_CharcoalFin',0,0,H+1.35,ww*.5,d*.44,2.)
 B.finish()
for args0 in [('V7_Outer_OfficeNorth',5210,68,35,22,11,2),('V7_Outer_ResidenceWest',5430,-70,31,24,14,1),('V7_Outer_ResidenceEast',5580,72,38,27,17,1),('V7_Outer_OfficeSouth',5750,-62,44,26,10,0),('V7_Outer_Midrise',6080,62,39,28,8,2)]:
 tower_context(*args0)
# Campus boundary fencing and entrance portals, clear of actual route shoulder.
B=Batch('V7_CampusBoundary')
for a,b,side in [(850,1035,1),(1090,1190,1),(1245,1370,-1),(1420,1530,1),(1590,1680,1),(1770,1890,-1),(1970,2150,1)]:
 for st in range(a,b,4):
  pa=P(st,side*22.2);pb=P(min(b,st+4),side*22.2);pa.z=ground(pa.x,pa.y);pb.z=ground(pb.x,pb.y)
  if any(x0-1<pa.x<x1+1 and y0-1<pa.y<y1+1 for x0,y0,x1,y1 in boxes):continue
  B.box('V7_LibraryStone',pa.x,pa.y,pa.z+.36,.42,.42,.76,h(st))
  B.rod('V6_CharcoalFin',pa+Vector((0,0,.62)),pb+Vector((0,0,.62)),.045,8)
  B.rod('V6_CharcoalFin',pa+Vector((0,0,1.56)),pb+Vector((0,0,1.56)),.04,8)
  for k in range(1,9):
   q=pa.lerp(pb,k/9);B.rod('V6_CharcoalFin',q+Vector((0,0,.64)),q+Vector((0,0,1.55)),.023,7)
B.finish()
# Original garden pavilion: proper roof profile, two-level sloped sheets, actual timber columns and walking deck.
B=Batch('V7_WestGardenPavilions')
def pavilion(x,y,z,ang,scale=1.0):
 tr=Matrix.Translation(Vector((x,y,z)))@Matrix.Rotation(ang,4,'Z');p=lambda a,b,c:tr@Vector((a*scale,b*scale,c*scale))
 b=lambda m,x,y,z,w,d,H: B.box(m,*p(x,y,z),w*scale,d*scale,H*scale,ang)
 b('V7_LibraryStone',0,0,.17,12.0,8.4,.35)
 for xx in (-4.75,0,4.75):
  for yy in (-3.1,3.1):
   b('V6_BrownBase',xx,yy,.55,.8,.8,.55)
   B.rod('V7_CampusBrick',p(xx,yy,.81),p(xx,yy,3.65),.22*scale,12)
 for y0 in (-3.1,3.1):b('V7_CampusBrick',0,y0,3.58,10.1,.48,.40)
 for x0 in (-4.75,4.75):b('V7_CampusBrick',x0,0,3.58,.48,6.25,.40)
 # Covered roof with actual sagging profiles and raised cornice. Layered curved ridge, not flat cone.
 for sign in [-1,1]:
  V=[];F=[];NX=18;NY=9
  for i in range(NX+1):
   xx=-6.15+12.3*i/NX
   for j in range(NY+1):
    u=j/NY;yy=sign*4.55*u;edge=.45*(abs(xx)/6.15)**5*(u*u);zz=5.40-1.94*(u**.82)+.34*u*u+edge
    V.append(tuple(p(xx,yy,zz)))
  for i in range(NX):
   for j in range(NY):
    k=i*(NY+1)+j;F.append((k,k+NY+1,k+NY+2,k+1) if sign>0 else (k+1,k+NY+2,k+NY+1,k))
  B.add('V7_GreenRoof',V,F,True)
  for i in range(NX):B.rod('V6_CharcoalFin',V[i*(NY+1)+NY],V[(i+1)*(NY+1)+NY],.095*scale,8)
 for xx in (-4.3,4.3):
  b('V6_BrownBase',xx,0,.82,.54,4.15,.14)
  b('V6_BrownBase',xx,0,1.16,.12,4.15,.58)
 B.rod('V6_CharcoalFin',p(-6.18,0,5.40),p(6.18,0,5.40),.16*scale,12)
# Lake waterfront positions chosen from surface itself, away from racing corridor.
pavs=[]
for x,y,ang,sc in [(-190,1490,.25,1.0),(-540,1310,1.20,.88),(-310,1580,.9,.78),(-170,1172,1.7,1.0)]:
 dd=float(kd.query([x,y])[0]);g=ground(x,y)
 if dd<18 or lake_metric(np.array([[x,y]]))[0]<.96:continue
 pavilion(x,y,g+.1,ang,sc);pavs.append([x,y,g,dd])
B.finish()
# Visually clear boardwalk beside western garden, actual route-safe geometry.
B=Batch('V7_GardenPromenade')
# A nonlinear park walkway on the near shore from existing route tangent. Off-road only.
for a,b,sign in [(2700,3420,1),(3700,4180,-1),(4350,4490,-1)]:
 v=[];f=[]
 for st in range(a,b+1,3):
  for lat in [sign*19.4,sign*21.9]:
   pt=P(st,lat);pt.z=ground(pt.x,pt.y)+.11;v.append(tuple(pt))
 for k in range(len(v)//2-1):
  j=k*2;f.append((j,j+2,j+3,j+1) if sign>0 else (j+1,j+3,j+2,j))
 B.add('Paving',v,f)
B.finish()
# True scan-derived tree prototypes retained as instances. Append selected medium/near variants for
# camera proximity, not millions of duplicated polygons. The original V6 hero corridor remains intact.
with bpy.data.libraries.load(tree_lib,link=False) as (src,dst):
 names=[x for x in src.collections if x in ('MF_V5_Broadleaf_A_LOD1','MF_V5_Broadleaf_B_LOD1','MF_V5_Pine_A_LOD2','MF_V5_Pine_B_LOD2','MF_V5_Pine_C_LOD2')]
 dst.collections=names
for c in dst.collections:
 c.hide_render=False;c.hide_viewport=False
 for o in c.objects:o.hide_render=False;o.hide_viewport=False
nearcols=[c for c in dst.collections if 'Broadleaf' in c.name]
farcols=[c for c in bpy.data.collections if c.name in ('MF_V5_Broadleaf_A_LOD2','MF_V5_Broadleaf_B_LOD2')]+[c for c in dst.collections if 'Pine' in c.name]
def clear_point(pt,margin=3):
 if any(x0-margin<pt.x<x1+margin and y0-margin<pt.y<y1+margin for x0,y0,x1,y1 in boxes):return False
 return kd.query([pt.x,pt.y])[0]>13.4
treeplacements=[]
def instance(pt,cc,scale,tag):
 ob=bpy.data.objects.new('V7_'+tag,None);ob.instance_type='COLLECTION';ob.instance_collection=cc;s.collection.objects.link(ob);ob.location=pt;ob.rotation_euler=(0,0,R.uniform(0,math.tau));ob.scale=(scale,scale,scale);treeplacements.append(dict(position=list(pt),prototype=cc.name,scale=scale,role=tag))
# Near street canopy, varying spacing. Avoid bridge and trench walls.
for a,b in [(705,2210),(2240,3490),(4450,5215),(5825,6220),(6680,7780)]:
 st=a
 while st<b:
  for side in [-1,1]:
   pt=P(st,side*R.uniform(17.8,22.3));pt.z=ground(pt.x,pt.y)+.05
   if clear_point(pt,4.2) and lake_metric(np.array([[pt.x,pt.y]]))[0]>1.09:
    if nearcols:instance(pt,R.choice(nearcols),R.uniform(1.55,2.10),'StreetTree')
  st+=R.randint(15,26)
# Park grove bands and distant clusters with proper ground attachment; not uniform wall of trees.
for st in range(2300,4520,27):
 for side in [-1,1]:
  for k in range(3):
   pt=P(st+R.randint(-7,7),side*R.uniform(29,92));pt.z=ground(pt.x,pt.y)+.05
   if clear_point(pt,5) and lake_metric(np.array([[pt.x,pt.y]]))[0]>1.08:
    if farcols:instance(pt,R.choice(farcols),R.uniform(1.3,2.35),'ParkTree')
# Lower garden trees and lawns near lake, preserve water and visibility.
for j in range(120):
 x=-530+R.uniform(-150,440);y=1430+R.uniform(-180,260);pt=Vector((x,y,ground(x,y)+.04))
 if clear_point(pt,4) and 1.04<lake_metric(np.array([[x,y]]))[0]<1.72 and farcols:instance(pt,R.choice(farcols),R.uniform(.9,1.7),'LakeGrove')
# Denser mixed groves on higher ground above road cut and in broad campus gardens;
# instances with shared source geometry and physically grounded placement, not screen cards.
for a,b,side in [(820,2150,1),(820,2150,-1),(2760,3480,1),(2760,3480,-1),(5290,5770,-1),(5290,5770,1),(6280,6640,-1),(6280,6640,1)]:
 for st in range(a,b,17):
  for k in range(2 if 6280<=st<=6640 else 3):
   pt=P(st+R.randint(-5,5),side*(R.uniform(16.0,34.0) if 6280<=st<=6640 else R.uniform(27,77)));pt.z=ground(pt.x,pt.y)+.04
   if clear_point(pt,5) and lake_metric(np.array([[pt.x,pt.y]]))[0]>1.04 and farcols:instance(pt,R.choice(farcols),R.uniform(1.60,2.35),'GroveContext')
# Actual new lamps and human-scale roadside benches. Lamps arranged from geometry, no night bake.
B=Batch('V7_RouteFurniture');lampcount=0
for a,b in [(700,2200),(2260,3490),(4460,5215),(5825,6200),(6680,7770),(3540,4440),(5260,5780)]:
 for st in range(a,b,43):
  for side in [-1,1]:
   bridge=(3540<=st<=4440 or 5260<=st<=5780);pt=P(st,side*(9.82 if bridge else 14.2),.12);top=pt+Vector((0,0,6.7));c=P(st,side*(7.9 if bridge else 10.9),7.0)
   B.rod('V6_CharcoalFin',pt,top,.09,10);B.rod('V6_CharcoalFin',top,c,.045,9);B.box('Lamp_Diffuser',*c,.48,.25,.11,h(st))
   d=bpy.data.lights.new('V7_StreetLamp','SPOT');d.energy=0;d.color=(1,.78,.55);d.spot_size=math.radians(108);d.spot_blend=.55
   o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o);o.location=c-Vector((0,0,.1));o.rotation_euler=Vector((0,0,-1)).to_track_quat('-Z','Y').to_euler();lampcount+=1
  if st%3==0:
   q=P(st,18.8,.43);B.box('V6_BrownBase',*q,2.2,.48,.12,h(st))
   for dx in (-.85,.85):
    pt=P(st,18.8);pt+=Vector((math.cos(h(st))*dx,math.sin(h(st))*dx,.22));B.box('V6_CharcoalFin',*pt,.10,.38,.4,h(st))
B.finish()
# Render actual route-station views, not concept images; preserve V6 original cameras and source files.
def cam(name,st,side,look,lookside=0,z=2.45,lookz=4.1,lens=28):
 o=bpy.data.objects.new(name,bpy.data.cameras.new(name));s.collection.objects.link(o);o.data.lens=lens;o.data.clip_end=4500;o.location=P(st,side,z);o.rotation_euler=(P(look,lookside,lookz)-o.location).to_track_quat('-Z','Y').to_euler();return o
cams=[cam('V7_CampusDrive',1000,-3,1105),cam('V7_CollegeBends',1390,-3,1500),cam('V7_GardenDrive',3260,-3,3400),cam('V7_LakeViaductDrive',3840,-2.8,3980),cam('V7_InterchangeDrive',5390,-2.8,5540),cam('V7_TrenchDrive',6400,-3,6500),cam('V7_CommunityDrive',7330,-3,7470)]
# Orientation view showing actual landscape and bridge relationship.
o=bpy.data.objects.new('V7_LakeAerial',bpy.data.cameras.new('V7_LakeAerial'));s.collection.objects.link(o);o.location=(-875,1810,230);o.rotation_euler=(Vector((-395,1425,0))-o.location).to_track_quat('-Z','Y').to_euler();o.data.lens=37;o.data.clip_end=4800;cams.append(o)
s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=False;s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100;s.render.threads_mode='FIXED';s.render.threads=6;s.view_settings.exposure=.18;s.camera=cams[0]
receipts=dict(scope='original exact route-local artistic landscape; 8.6km terrain support; distinct sample sectors; remaining art not final, UE untested',route_sha256=hashlib.sha256(route_path.read_bytes()).hexdigest(),actual_terrain_vertices=len(vertices),actual_terrain_faces=len(faces),grid_spacing_m=4,terrain_rays=hits,minimum_terrain_road_gap_m=minclear,water_faces=len(lf),viaduct_ranges=deck_ranges,trench_range=[6250,6660],scenic_lots=scene_lots,pavilions=pavs,tree_instances=len(treeplacements),tree_prototypes=sorted(set(x['prototype'] for x in treeplacements)),new_lamps=lampcount,cameras=[c.name for c in cams],groups=[c.name for c in bpy.data.collections if c.name.startswith('V7_')],status='real Blender geometry, no engine/physics changes')
(OUT/'landscape_geometry_receipt.json').write_text(json.dumps(receipts,indent=2)+'\n');(OUT/'tree_placements.json').write_text(json.dumps(treeplacements,indent=2)+'\n')
print(receipts,flush=True)
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'ZGC_V7_GradeAware_Route_Study.blend'),compress=True)
for c in cams:
 s.camera=c;s.render.filepath=str(OUT/(c.name+'.png'));bpy.ops.render.render(write_still=True)
