"""V4c: visual-gate repair for a visibly bare hillside, using actual locked terrain.
Cover only the 1000–1280 m art sample. Road and collision corridor are untouched.
"""
import bpy,sys,json,csv,math,random
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True);base=Path(__file__).resolve().parent.parent;s=bpy.context.scene
route=[{k:float(v) for k,v in r.items()} for r in csv.DictReader((base/'route/miaofeng.csv').open())];org=Vector(tuple(route[800][k] for k in ('x_m','y_m','z_m')))
def frame(i):
 q=route[i];return Vector(tuple(q[k] for k in ('x_m','y_m','z_m')))-org,q['heading_rad']
def smooth(a,b,x):
 t=max(0.,min(1.,(x-a)/(b-a)));return t*t*(3-2*t)
kd=KDTree(1291)
for i in range(710,2001):
 p,h=frame(i);kd.insert(Vector((p.x,p.y,0)),i)
kd.balance();tiles=[]
# World-position color mask derived from exact committed route and terrain vertex slope.
for o in bpy.data.collections['MF_LockedStatic'].objects:
 if not o.name.startswith('MF_Terrain_'):continue
 me=o.data;col=me.color_attributes.get('BankCover') or me.color_attributes.new(name='BankCover',type='FLOAT_COLOR',domain='POINT')
 mins=[min(v.co[i] for v in me.vertices) for i in (0,1)];maxs=[max(v.co[i] for v in me.vertices) for i in (0,1)]
 tiles.append([o,*mins,*maxs,None])
 for v in me.vertices:
  p=v.co;_,i,d=kd.find(Vector((p.x,p.y,0)));q,h=frame(i);side=(p.x-q.x)*(-math.sin(h))+(p.y-q.y)*math.cos(h)
  band=smooth(990,1020,i)*(1-smooth(1260,1290,i));lat=smooth(12.5,27.,d);slope=smooth(.10,.58,max(0,v.normal.z))
  f=band*lat*(.50+.50*slope) if side>0 else 0.
  col.data[v.index].color=(f,f,f,1.)
# Real foliage ground layer; retain existing shading weather chain, not a uniform tint overlay.
m=bpy.data.materials['MF_TerrainBlend'];n=m.node_tree.nodes;l=m.node_tree.links;wet=n['Wetness'];candidates=[]
for lk in wet.outputs[0].links:
 q=lk.to_node
 if q.type=='MIX_RGB' and q.inputs[2].is_linked:
  r=q.inputs[2].links[0].from_node
  if r.type=='MIX_RGB' and r.blend_type=='MULTIPLY':candidates.append((q,r))
assert len(candidates)==1;w,wm=candidates[0];prev=w.inputs[1].links[0].from_socket
co=n.new('ShaderNodeTexCoord');vec=n.new('ShaderNodeVectorMath');vec.operation='SCALE';vec.inputs['Scale'].default_value=.48;l.new(co.outputs['Object'],vec.inputs[0])
leaf=n.new('ShaderNodeTexImage');leaf.image=next(i for i in bpy.data.images if 'leafy_grass' in i.name and 'diff' in i.name);leaf.projection='BOX';leaf.projection_blend=.25;l.new(vec.outputs[0],leaf.inputs['Vector'])
green=n.new('ShaderNodeMixRGB');green.blend_type='MULTIPLY';green.inputs[0].default_value=1;green.inputs[2].default_value=(.45,.74,.36,1);l.new(leaf.outputs[0],green.inputs[1])
vc=n.new('ShaderNodeVertexColor');vc.layer_name='BankCover'
noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=.115;noise.inputs['Detail'].default_value=3;l.new(co.outputs['Object'],noise.inputs['Vector'])
patch=n.new('ShaderNodeMapRange');patch.inputs['From Min'].default_value=.15;patch.inputs['From Max'].default_value=.72;patch.inputs['To Min'].default_value=.43;patch.inputs['To Max'].default_value=.99;l.new(noise.outputs['Fac'],patch.inputs[0])
mul=n.new('ShaderNodeMath');mul.operation='MULTIPLY';l.new(vc.outputs['Color'],mul.inputs[0]);l.new(patch.outputs[0],mul.inputs[1])
mx=n.new('ShaderNodeMixRGB');l.new(mul.outputs[0],mx.inputs[0]);l.new(prev,mx.inputs[1]);l.new(green.outputs[0],mx.inputs[2]);l.new(mx.outputs[0],w.inputs[1]);l.new(mx.outputs[0],wm.inputs[1])
# Actual terrain ray hits for low shrubs; do not overlap existing committed trunks.
rows=list(csv.DictReader((base/'vegetation_placements.csv').open()));roots=KDTree(len(rows))
for j,r in enumerate(rows):roots.insert(Vector((float(r['x_m']),float(r['y_m']),0)),j)
roots.balance()
def ground(x,y):
 hits=[]
 for t in tiles:
  o,x0,y0,x1,y1,bvh=t
  if not x0-.003<=x<=x1+.003 or not y0-.003<=y<=y1+.003:continue
  if bvh is None:
   bvh=BVHTree.FromPolygons([v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons],all_triangles=False);t[5]=bvh
  c,nn,_,dist=bvh.ray_cast(Vector((x,y,1200)),Vector((0,0,-1)),2500)
  if c is not None:hits.append((c,nn))
 return max(hits,key=lambda q:q[0].z) if hits else None
proto={}
for o in bpy.data.collections['MF_LockedPrototypes'].objects:
 for name in ('MF_Tree_0_0_mid','MF_Tree_1_0_mid','MF_Tree_2_0_mid','MF_Tree_3_0_mid'):
  if o.name.startswith(name):proto.setdefault(name,[]).append(o)
# Imported names may use trunk before mid; inspect and recover through exact mesh name if needed.
assert all(proto.get(k) for k in ('MF_Tree_0_0_mid','MF_Tree_1_0_mid','MF_Tree_3_0_mid')),list(proto)
c=bpy.data.collections.new('MF_V4c_BankUnderstory');s.collection.children.link(c);R=random.Random(44411);placements=[]
def spawn(key,p,a,yaw):
 for o in proto[key]:
  ob=bpy.data.objects.new(o.name+'_V4cUnderstory',o.data);c.objects.link(ob);ob.location=p;ob.rotation_euler[2]=yaw;ob.scale=(a,a,a)
 placements.append(dict(prototype=key,location_m=list(p),scale=a,yaw_rad=yaw))
for st in range(1002,1281,3):
 for d0 in (15.,20.,25.,30.,35.,40.,45.,50.):
  if R.random()<.23:continue
  d=d0+R.uniform(-1.2,1.2);p,h=frame(st);p+=Vector((-math.sin(h)*d,math.cos(h)*d,0));p.x+=R.uniform(-1,1);p.y+=R.uniform(-1,1)
  if roots.find(Vector((p.x,p.y,0)))[2]<2.2:continue
  q=ground(p.x,p.y)
  if q is None or q[1].z<.22:continue
  p=q[0];p.z-=.13
  key=R.choices(['MF_Tree_0_0_mid','MF_Tree_1_0_mid','MF_Tree_3_0_mid'],[.57,.30,.13])[0];a=R.uniform(.17,.43)
  spawn(key,p,a,R.random()*math.tau)
# Closer exposed cliff surfaces, physically embedded beside the otherwise lush slope.
cliff=next(o for o in bpy.data.collections['MF_V4_CC0_ScanPrototypes'].objects if o.name.startswith('rock_face_01'))
rock_rows=[]
for i,d,a0 in [(1146,11.7,.66),(1167,12.3,.78),(1188,13.8,.89),(1211,12.1,.61)]:
 p,h=frame(i);p+=Vector((-math.sin(h)*d,math.cos(h)*d,0));q=ground(p.x,p.y)
 if q is None:continue
 p=q[0];p.z-=.40;rot=Quaternion(Vector((0,0,1)),h+R.uniform(-.13,.13));M=Matrix.Translation(p)@rot.to_matrix().to_4x4()@Matrix.Diagonal((a0,a0*.72,a0*1.08,1.))
 pts=[M@Vector(k) for k in cliff.bound_box];lo=[min(v[j] for v in pts) for j in (0,1)];hi=[max(v[j] for v in pts) for j in (0,1)]
 center=Vector(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,0))
 clear=min([math.hypot(max(lo[0]-r.x,0,r.x-hi[0]),max(lo[1]-r.y,0,r.y-hi[1])) for r,_,_ in kd.find_range(center,50)] or [50.])
 if clear<9.1:continue
 ob=bpy.data.objects.new('MF_V4c_ExposedRockFace',cliff.data);c.objects.link(ob);ob.matrix_world=M;rock_rows.append(dict(location_m=list(p),rotation_quat_wxyz=list(rot),scale=[a0,a0*.72,a0*1.08],road_clearance_m=clear))
receipt=dict(scope_m=[1000,1280],new_understory=len(placements),new_exposed_cliff=len(rock_rows),min_new_understory_root_road_clearance_m=min(kd.find(Vector((p['location_m'][0],p['location_m'][1],0)))[2] for p in placements),cliff_clearance_m=min([r['road_clearance_m'] for r in rock_rows] or [50.]),status='new art candidate; actual visual review pending')
(out/'bank_coverage_receipt.json').write_text(json.dumps(receipt,indent=2));(out/'bank_placements.json').write_text(json.dumps(dict(understory=placements,rockfaces=rock_rows),indent=2))
s.camera=bpy.data.objects['MF_Drive_CutBank'];s.cycles.samples=40;s.cycles.use_denoising=False;s.render.threads_mode='FIXED';s.render.threads=5
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'Miaofeng_V4c_Cutbank.blend'),compress=True);print(receipt,flush=True)
s.render.filepath=str(out/'v4c_cutbank_day.png');bpy.ops.render.render(write_still=True)
