"""Larger art-direction change on exact V3 geometry: actual CC0 tree-derived LODs,
screen-aware near-bank forest coverage + visual village road-shoulder seam repair.
Only sample 1000–1280 m and the existing village shoulder, no driving/collision changes.
"""
import bpy,sys,json,csv,math,random,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
BASE=Path(__file__).resolve().parent;a=sys.argv[sys.argv.index('--')+1:];OUT=Path(a[0]).resolve();OUT.mkdir(parents=True,exist_ok=True);LIB=Path(a[1]).resolve()
s=bpy.context.scene;cam=bpy.data.objects['MF_Drive_CutBank'];s.camera=cam
R=random.Random(65239);route=[{k:float(v) for k,v in r.items()} for r in csv.DictReader((BASE.parent/'route/miaofeng.csv').open())];org=Vector(tuple(route[800][k] for k in ('x_m','y_m','z_m')))
def pt(i,side=0,z=0):
 q=route[i];h=q['heading_rad'];p=Vector(tuple(q[k] for k in ('x_m','y_m','z_m')))-org+Vector((-math.sin(h)*side,math.cos(h)*side,z));return p,h
kd=KDTree(1291)
for i in range(710,2001):
 p,_=pt(i);kd.insert(Vector((p.x,p.y,0)),i)
kd.balance()
def nearest(p):
 q,i,d=kd.find(Vector((p.x,p.y,0)));_,h=pt(i);side=(p.x-q.x)*(-math.sin(h))+(p.y-q.y)*math.cos(h);return i,d,side
def smooth(a,b,x):
 t=max(0.,min(1.,(x-a)/(b-a)));return t*t*(3-2*t)
tiles=[]
for o in bpy.data.collections['MF_LockedStatic'].objects:
 if not o.name.startswith('MF_Terrain_'):continue
 me=o.data;attr=me.color_attributes.get('ForestCover') or me.color_attributes.new(name='ForestCover',type='FLOAT_COLOR',domain='POINT')
 lo=[min(v.co[i] for v in me.vertices) for i in (0,1)];hi=[max(v.co[i] for v in me.vertices) for i in (0,1)];tiles.append([o,*lo,*hi,None])
 for v in me.vertices:
  i,d,side=nearest(v.co);band=smooth(990,1020,i)*(1-smooth(1260,1290,i))
  # Road cut remains exposed, increasingly vegetated bank where ground can sustain it.
  forest=smooth(10.7,21.5,d)*(.62+.38*smooth(.08,.65,max(0,v.normal.z)))*band
  rock=smooth(8.6,13.0,d)*(1-smooth(17.7,25.5,d))*band
  if side<0:forest*=.70;rock*=.20
  attr.data[v.index].color=(forest,rock,band,1.)
def ground(x,y):
 hits=[]
 for t in tiles:
  o,x0,y0,x1,y1,bvh=t
  if not x0-.003<=x<=x1+.003 or not y0-.003<=y<=y1+.003:continue
  if bvh is None:
   bvh=BVHTree.FromPolygons([v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons],all_triangles=False);t[5]=bvh
  c,n,_,_=bvh.ray_cast(Vector((x,y,1200)),Vector((0,0,-1)),2500)
  if c is not None:hits.append((c,n))
 return max(hits,key=lambda z:z[0].z) if hits else None
# Actual textured forest floor from existing locked CC0 maps, forest mask from geometry.
m=bpy.data.materials['MF_TerrainBlend'];n=m.node_tree.nodes;l=m.node_tree.links;wet=n['Wetness'];cand=[]
for link in wet.outputs[0].links:
 w=link.to_node
 if w.type=='MIX_RGB' and w.inputs[2].is_linked:
  wm=w.inputs[2].links[0].from_node
  if wm.type=='MIX_RGB' and wm.blend_type=='MULTIPLY':cand.append((w,wm))
assert len(cand)==1;w,wm=cand[0];before=w.inputs[1].links[0].from_socket
def mix(f,a,b,mode='MIX'):
 q=n.new('ShaderNodeMixRGB');q.blend_type=mode
 for i,x in enumerate((f,a,b)):
  if hasattr(x,'node'):l.new(x,q.inputs[i])
  else:q.inputs[i].default_value=x
 return q.outputs[0]
def op(kind,a,b):
 q=n.new('ShaderNodeMath');q.operation=kind
 for i,x in enumerate((a,b)):
  if hasattr(x,'node'):l.new(x,q.inputs[i])
  else:q.inputs[i].default_value=x
 return q.outputs[0]
co=n.new('ShaderNodeTexCoord');v=co.outputs['Object']
def tex(asset,scale):
 p=n.new('ShaderNodeVectorMath');p.operation='SCALE';p.inputs['Scale'].default_value=scale;l.new(v,p.inputs[0])
 q=n.new('ShaderNodeTexImage');q.image=next(i for i in bpy.data.images if asset in i.name and 'diff' in i.name);q.projection='BOX';q.projection_blend=.20;l.new(p.outputs[0],q.inputs['Vector']);return q.outputs['Color']
grass=tex('leafy_grass',.55);soil=tex('rocky_terrain',.42);rock=tex('rock_face',.42)
g=mix(.32,grass,(.07,.19,.045,1));g=mix(1.,g,(.44,.66,.36,1),'MULTIPLY')
noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=.09;noise.inputs['Detail'].default_value=4;l.new(v,noise.inputs['Vector'])
ground_color=mix(op('MULTIPLY',noise.outputs['Fac'],.30),g,soil)
ground_color=mix(.22,ground_color,(.047,.092,.021,1))
rock=mix(.35,rock,(.24,.265,.23,1));rock=mix(1.,rock,(.67,.70,.64,1),'MULTIPLY')
vc=n.new('ShaderNodeVertexColor');vc.layer_name='ForestCover';sep=n.new('ShaderNodeSeparateColor');l.new(vc.outputs['Color'],sep.inputs[0])
rockbase=mix(op('MULTIPLY',sep.outputs['Green'],.80),before,rock)
base=mix(sep.outputs['Red'],rockbase,ground_color)
l.new(base,w.inputs[1]);l.new(base,wm.inputs[1])
# Import optimized prototype library with real CC0-derived source mesh + atlas textures.
with bpy.data.libraries.load(str(LIB),link=False) as (f,t):
 t.collections=[c for c in f.collections if c.startswith('MF_V5_') and '_LOD' in c]
C=bpy.data.collections.new('MF_V5_PrototypeLibrary');s.collection.children.link(C);protos={}
for c in t.collections:
 if c is None:continue
 C.children.link(c);protos[c.name]=list(c.objects)
 for o in c.objects:o.hide_render=True;o.hide_set(True)
assert len(protos)==15
I=bpy.data.collections.new('MF_V5_NewForest');s.collection.children.link(I)
rows=list(csv.DictReader((BASE.parent/'vegetation_placements.csv').open()))
root_index={}
for o in bpy.data.collections['MF_LockedInstances'].objects:
 k=tuple(round(float(a),3) for a in o.location);root_index.setdefault(k,[]).append(o)
root_kd=KDTree(len(rows))
for j,row in enumerate(rows):root_kd.insert(Vector((float(row['x_m']),float(row['y_m']),0)),j)
root_kd.balance()
placements=[];replaced=[];rejected=0
bounds={k:[Vector(q) for o in obs for q in o.bound_box] for k,obs in protos.items()}
def visible(p):
 c=world_to_camera_view(s,cam,p);return c.z>0 and -.12<=c.x<=1.12 and -.10<=c.y<=1.15
def spawn(species,location,scale,yaw,reason):
 global rejected
 d=(location-cam.location).length;lod=0 if d<42 else 1 if d<85 else 2
 key=f'MF_V5_{species}_LOD{lod}';obs=protos[key];Rmat=Matrix.Rotation(yaw,4,'Z');Smat=Matrix.Diagonal((scale,scale,scale,1.));M=Matrix.Translation(location)@Rmat@Smat
 pts=[M@q for q in bounds[key]];lo=[min(v[i] for v in pts) for i in (0,1)];hi=[max(v[i] for v in pts) for i in (0,1)]
 center=Vector(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,0))
 clear=min([math.hypot(max(lo[0]-q.x,0,q.x-hi[0]),max(lo[1]-q.y,0,q.y-hi[1])) for q,_,_ in kd.find_range(center,50)] or [50])
 if clear<7.8:rejected+=1;return False
 for o in obs:
  x=bpy.data.objects.new(key+'_Placed_'+o.name,o.data);I.objects.link(x);x.matrix_world=M;x.hide_render=False
 placements.append(dict(prototype=key,species=species,lod=lod,reason=reason,location_m=list(location),scale=scale,yaw_rad=yaw,conservative_aabb_road_centerline_clearance_m=clear))
 return True
# Existing near camera trees: use actual textured source shapes in broadleaf groups.
for j,row in enumerate(rows):
 p=Vector(tuple(float(row[k]) for k in ('x_m','y_m','z_m')));st,d,side=nearest(p)
 if not 1000<=st<=1280 or (p-cam.location).length>108 or not visible(p+Vector((0,0,2.7))):continue
 if R.random()>.85:continue
 typ=row['prototype']
 # Small source pine geometry remains a plausible young tree, not blown up to full mature morphology.
 if '_3_' in typ and float(row['sz'])>.72:continue
 species=R.choice(('Pine_A','Pine_B','Pine_C')) if '_3_' in typ else R.choice(('Broadleaf_A','Broadleaf_B'))
 scale=(R.uniform(1.8,3.0)*min(1.15,max(.55,float(row['sz']))) if 'Pine' in species else R.uniform(1.18,1.60)*min(1.30,max(.70,float(row['sz']))))
 hit=ground(p.x,p.y)
 if hit is None:continue
 pp=hit[0];pp.z-=.08
 if spawn(species,pp,scale,float(row['yaw_rad']),'replace near original'):
  key=tuple(round(float(a),3) for a in p)
  old=root_index.get(key,[])
  if old:
   for o in old:o.hide_render=True;o.hide_set(True)
   replaced.append(dict(original_index=j,original_prototype=typ,hidden_mesh_objects=len(old),location_m=list(p)))
# Screen-aware new forest group: replace visible empty cut slope with clumped real trees.
# Use grid jitter, old-root and new-root distances, terrain normal and road clearance.
for st in range(1032,1269,4):
 for offset in (16,21,26,31,36,41,46,52,59,66):
  if R.random()<.22:continue
  d=offset+R.uniform(-1.7,1.7);p,h=pt(st,d);p.x+=R.uniform(-1.6,1.6);p.y+=R.uniform(-1.6,1.6)
  if not visible(p+Vector((0,0,2.5))) or (p-cam.location).length>130:continue
  if root_kd.find(Vector((p.x,p.y,0)))[2]<3.1:continue
  if any(math.hypot(p.x-q['location_m'][0],p.y-q['location_m'][1])<3.0 for q in placements):continue
  hit=ground(p.x,p.y)
  if hit is None or hit[1].z<.19:continue
  p=hit[0];p.z-=.10;species=R.choices(('Broadleaf_A','Broadleaf_B','Pine_A','Pine_B','Pine_C'),[.35,.35,.10,.10,.10])[0]
  scale=R.uniform(.94,1.50) if 'Broadleaf' in species else R.uniform(1.8,3.15)
  spawn(species,p,scale,R.random()*math.tau,'new visible bank cluster')
# Repair the actual black shoulder seam outside the 11.6 m asphalt.
V=[];F=[];UV=[]
for st in range(1365,1427):
 a,_=pt(st,6.7,-.035);b,_=pt(st,6.7,.145)
 V.extend([tuple(a),tuple(b)]);UV.extend([(st*.5,0),(st*.5,.09)])
 for _ in []:pass
for i in range(61):
 k=i*2;F.append((k,k+2,k+3,k+1))
me=bpy.data.meshes.new('MF_V5_VillagePulloutSeam');me.from_pydata(V,[],F);me.update()
o=bpy.data.objects.new(me.name,me);s.collection.objects.link(o);me.materials.append(bpy.data.materials['MF_Gravel_CC0'])
uv=me.uv_layers.new(name='UV0');ex=me.color_attributes.new(name='Exposure',type='FLOAT_COLOR',domain='CORNER')
for p in me.polygons:
 for li in p.loop_indices:uv.data[li].uv=UV[me.loops[li].vertex_index];ex.data[li].color=(0,.55,.10,1)
assert all(p.area>1e-8 for p in me.polygons)
receipt=dict(scope_m=[1000,1280],replacement_count=len(replaced),new_count=sum(q['reason']=='new visible bank cluster' for q in placements),total_actual_placements=len(placements),lod_counts={f'LOD{i}':sum(q['lod']==i for q in placements) for i in range(3)},rejected_clearance=rejected,min_road_centerline_clearance_m=min(q['conservative_aabb_road_centerline_clearance_m'] for q in placements),village_seam_stations=[1365,1426],seam_side_m=6.7,road_half_width_m=5.8,status='real geometry candidate; UE performance/visual acceptance pending')
(OUT/'forest_placement_receipt.json').write_text(json.dumps(receipt,indent=2));(OUT/'forest_placements.json').write_text(json.dumps(dict(placements=placements,replaced=replaced),indent=2))
s.cycles.samples=40;s.cycles.use_denoising=False;s.render.threads_mode='FIXED';s.render.threads=7;s.camera=cam
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Miaofeng_V5_Forest_Study.blend'),compress=True);print(receipt,flush=True)
for name,file in [('MF_Drive_CutBank','v5_cutbank_day.png'),('MF_Drive_Village','v5_village_seam_day.png')]:
 s.camera=bpy.data.objects[name];s.render.filepath=str(OUT/file);bpy.ops.render.render(write_still=True)
