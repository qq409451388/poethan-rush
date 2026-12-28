"""Place actual nine hero FBXs on authored 8.6 km route, with two urban corridors.
Offline Blender geometric placement proof; not UE runtime or surveying. Existing road geometry unchanged.
Requires V6 .blend (weather material source) and optional prior tree library (same CC0 source).
"""
import bpy,sys,json,math,csv,hashlib,re
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.kdtree import KDTree
base=Path(__file__).resolve().parent;root=base.parent
sys.path.insert(0,str(root/'V4'));sys.path.insert(0,str(base))
from mesh_utils import Batch
from street_details import build_vehicle,shelter
args=sys.argv[sys.argv.index('--')+1:];OUT=Path(args[0]);OUT.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene;M=bpy.data.materials
for o in list(s.objects):bpy.data.objects.remove(o,do_unlink=True)
for c in list(bpy.data.collections):
 if c.name.startswith('ZGC_') or c.name.startswith('V6_'):bpy.data.collections.remove(c)
route=[{k:float(v) for k,v in r.items()} for r in csv.DictReader((root/'Route/route.csv').open())]
def p(st,side=0,z=0):
 q=route[st];a=q['heading_rad'];return Vector((q['x_m']-math.sin(a)*side,q['y_m']+math.cos(a)*side,q['z_m']+z))
def yaw(st):return route[st]['heading_rad']
def transform(st,side,deg=0):
 return Matrix.Translation(p(st,side))@Matrix.Rotation(yaw(st)+math.radians(deg),4,'Z')
def mat(name,fallback=(.4,.4,.4)):
 if M.get(name):return M[name]
 m=M.new(name);m.use_nodes=True;m.diffuse_color=(*fallback,1);m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*fallback,1);return m
orig_mats={m.name:m for m in M}
sw=json.loads((root/'V4/material_recipes.json').read_text())
def get_material(name):
 k=re.sub(r'\.\d{3}$','',name)
 if k in orig_mats:return orig_mats[k]
 if k in sw:
  e=sw[k];m=mat(k+'_V6_Approx',e['base_color_linear']);pr=m.node_tree.nodes.get('Principled BSDF');pr.inputs['Roughness'].default_value=e['roughness'];pr.inputs['Metallic'].default_value=e['metallic'];orig_mats[k]=m;return m
 return None
def import_raw(path,collname):
 old=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=str(path),use_image_search=False)
 new=[o for o in bpy.data.objects if o not in old and o.type=='MESH']
 coll=bpy.data.collections.new(collname);s.collection.children.link(coll)
 for o in new:
  for c in list(o.users_collection):c.objects.unlink(o)
  coll.objects.link(o)
 return coll,new
entries=json.loads((root/'V4/import_manifest.json').read_text())
for e in entries:e['file']=str((root/'V4'/e['file']).resolve());e['yaw_offset_deg']=0.
A=json.loads((base/'fbx/manifest.json').read_text());V={e['asset']:e for e in json.loads((base/'fbx/verification.json').read_text())}
for a in A:
 k=a['asset'];v=V[k];st,side,rot=(8100,-50,180) if 'HAIXING' in k else (8270,-56,180)
 entries.append(dict(asset_id=k,file=str((base/'fbx'/a['file']).resolve()),sha256=a['sha256'],bounds_m=v['bounds_m'],triangle_count=v['triangle_count'],slots=a['materials'],station_m=st,side_m=side,yaw_offset_deg=rot))
# Conservative polygon clearance across all route stations, including other nearby branches.
def footprint(e,pad=.6):
 m=transform(int(e['station_m']),e['side_m'],e['yaw_offset_deg']);lo,hi=e['bounds_m'];pts=[m@Vector((x,y,0)) for x in (lo[0],hi[0]) for y in (lo[1],hi[1])]
 return (min(q.x for q in pts)-pad,min(q.y for q in pts)-pad,max(q.x for q in pts)+pad,max(q.y for q in pts)+pad)
def clear(box):
 x0,y0,x1,y1=box
 return min(math.hypot(max(x0-q['x_m'],0,q['x_m']-x1),max(y0-q['y_m'],0,q['y_m']-y1)) for q in route)
def overlap(a,b):return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
boxes=[footprint(e) for e in entries]
for i,e in enumerate(entries):
 c=clear(boxes[i]);assert c>11.0,(e['asset_id'],c);e['conservative_aabb_road_clearance_m']=c
 for j in range(i):assert not overlap(boxes[i],boxes[j]),(e['asset_id'],entries[j]['asset_id'])
# Road itself is the exact committed FBX. Rebind visual materials only.
roadfile=root/'Route/zhongguancun_route.fbx';rc,ro=import_raw(roadfile,'ZGC_V6_Route_Exact')
roadmap={'Asphalt':'Asphalt','Shoulder':'Paving','Curb':'Stone_Gray','LineWhite':'Line_White','LineYellow':'Line_Yellow'}
for o in ro:
 for i,m in enumerate(o.data.materials):
  k=re.sub(r'\.\d{3}$','',m.name);q=roadmap.get(k,k)
  rp=get_material(q)
  if rp:o.data.materials[i]=rp
# Ground pads match checked hero bounds, external source FBX hashes checked per import.
B=Batch('ZGC_V6_IndependentLotPads');receipts=[];missing={}
for e in entries:
 st=int(e['station_m']);side=e['side_m'];path=Path(e['file']);assert hashlib.sha256(path.read_bytes()).hexdigest()==e['sha256']
 c,obs=import_raw(path,e['asset_id']);tr=transform(st,side,e['yaw_offset_deg'])
 missing[e['asset_id']]=[]
 for o in obs:
  o.matrix_world=tr@o.matrix_world
  for i,m in enumerate(o.data.materials):
   bound=get_material(m.name)
   if bound:o.data.materials[i]=bound
   else:missing[e['asset_id']].append(m.name)
 assert all(len(o.data.polygons)>0 for o in obs)
 tri=sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in obs)
 assert tri==e['triangle_count'],(e['asset_id'],tri,e['triangle_count'])
 lo,hi=e['bounds_m'];center=tr@Vector(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]-.12))
 B.box('Paving',*center,hi[0]-lo[0]+1.2,hi[1]-lo[1]+1.2,.24,yaw(st)+math.radians(e['yaw_offset_deg']))
 receipts.append(dict(asset=e['asset_id'],station_m=st,side_m=side,yaw_offset_deg=e['yaw_offset_deg'],sha256=e['sha256'],meshes=len(obs),triangles=tri,world_aabb_m=boxes[len(receipts)],clearance_m=e['conservative_aabb_road_clearance_m'],unbound_slots=sorted(set(missing[e['asset_id']]))))
B.finish()
assert not any(missing.values()),missing
# Local anonymous contextual buildings. Not identified real-world structures, and not
# the complete city. Distinct original massings close sightline gaps beyond hero lots.
context=[];C=Batch('ZGC_V6_AnonymousContext',preview=True)
for st,side,w,d,h,style in [(355,-52,46,28,32,0),(430,42,51,24,52,1),(480,-52,38,28,40,2),(565,48,52,29,46,3),(625,-57,43,31,33,0),(7860,47,43,26,43,2),(7910,-55,40,26,35,3),(8340,62,38,21,35,1),(8390,-62,42,26,51,0)]:
 tr=transform(st,side)
 pts=[tr@Vector((x,y,0)) for x in (-w/2-1,w/2+1) for y in (-d/2-1,d/2+1)]
 box=min(v.x for v in pts),min(v.y for v in pts),max(v.x for v in pts),max(v.y for v in pts)
 if clear(box)<13 or any(overlap(box,k) for k in boxes):continue
 boxes.append(box);context.append(dict(station_m=st,side_m=side,height_m=h,style=style,clearance_m=clear(box),label='anonymous original context, not surveyed'))
 def block(m,x,y,z,W,D,H):
  C.box(m,*(tr@Vector((x,y,z))),W,D,H,yaw(st))
 wall=['V6_Sandstone','V6_SilverPanel','Lobby_Stone','V6_BrownBase'][style]
 gl=['V6_CurtainBlue','V6_GlassShade','V6_CurtainBlue','V6_GlassShade'][style]
 block('Paving',0,0,-.11,w+1.3,d+1.3,.22)
 baseh=5.2 if style!=3 else 7.1
 block('V6_GlassShade',0,0,baseh/2,w,d,baseh)
 for sign in (-1,1):
  for j in range(max(4,round(w/4))):
   n=max(4,round(w/4));x=-w/2+(j+.5)*w/n
   block(gl,x,sign*(d/2+.02),baseh*.53,w/n*.82,.13,baseh*.78)
   block(wall,x-w/n*.49,sign*d/2,baseh*.5,.26,.53,baseh)
  block('V6_SilverPanel',0,sign*(d/2+.1),baseh,w+.1,.52,.25)
 floors=max(4,int((h-baseh)/3.35));floor=(h-baseh)/floors
 for j in range(floors):
  z=baseh+(j+.5)*floor
  setback=(j//4)*2.1 if style==1 else (2.5 if style==3 and j>floors*.6 else 0)
  W=w-2*setback;D=d-setback
  block(wall,0,0,z,W,D,floor)
  for sign in (-1,1):
   n=max(4,round(W/3.2));pitch=W/n
   for i in range(n):
    x=-W/2+(i+.5)*pitch
    block(gl,x,sign*(D/2+.03),z,pitch*(.78 if style in (1,2) else .55),.10,floor*(.72 if style==2 else .56))
    if style==2:block('V6_CharcoalFin',x-pitch*.45,sign*(D/2+.22),z,.11,.45,floor)
    if style==3 and i%3==0:block('V6_SilverPanel',x,sign*(D/2+.22),z-floor*.38,pitch*.94,.68,.16)
   if style in (1,2):block('V6_SilverPanel',0,sign*(D/2+.02),z-floor*.46,W+.2,.45,.18)
   nd=max(3,round(D/3.2))
   for i in range(nd):
    yy=-D/2+(i+.5)*D/nd
    block(gl,sign*(W/2+.06),yy,z,.12,D/nd*.66,floor*.59)
 block(wall,0,0,h+.28,W+.35,D+.35,.50)
 block('V6_CharcoalFin',0,0,h+1.1,W*.55,D*.40,1.5)
C.finish()
# Flat land sheet is a clearly labelled placeholder, not the final entire course landscape.
B=Batch('ZGC_V6_PlaceholderGround',preview=True)
B.box('Soil',-100,0,-.83,3600,4100,.2);B.finish()
# Sidewalks built as route-aligned narrow ribbons; only where both hero corridor samples occur.
def strips(B,st0,st1,lo,hi,mat,z=.055):
 v=[];f=[]
 for i in range(st0,st1+1):
  v.extend([tuple(p(i,lo,z)),tuple(p(i,hi,z))])
 for j in range(st1-st0):k=2*j;f.append((k,k+2,k+3,k+1))
 B.add(mat,v,f)
B=Batch('ZGC_V6_CorridorPaving')
for lo,hi in [(0,682),(7790,8380)]:
 for d in [-1,1]:
  a,b=sorted((d*11.15,d*20.8));strips(B,lo,hi,a,b,'Paving')
  a,b=sorted((d*20.8,d*23.6));strips(B,lo,hi,a,b,'Planter_Concrete',.035)
  a,b=sorted((d*11.15,d*11.30));strips(B,lo,hi,a,b,'Stone_Gray',.12)
B.finish()
# Original street furniture, clustered only in location-checked two sections.
B=Batch('ZGC_V6_StreetFurniture');lights=[]
def safe(pt,r=1.0):
 return not any(a[0]-r<pt.x<a[2]+r and a[1]-r<pt.y<a[3]+r for a in boxes)
for start,end in [(15,660),(7810,8360)]:
 for st in range(start,end,34):
  for side in [-1,1]:
   a=p(st,side*13.8,.12)
   if not safe(a,1):continue
   b=a+Vector((0,0,7.2));c=p(st,side*10.7,7.58)
   B.rod('Metal_Charcoal',a,b,.105,10);B.rod('Metal_Charcoal',b,c,.052,10)
   B.box('Lamp_Diffuser',*c,.52,.28,.12,yaw(st))
   d=bpy.data.lights.new('V6_StreetLamp','SPOT');d.energy=0;d.color=(1,.78,.55);d.spot_size=math.radians(115);d.spot_blend=.55
   l=bpy.data.objects.new(d.name,d);s.collection.objects.link(l);l.location=c-Vector((0,0,.14));l.rotation_euler=(Vector((0,0,-1))).to_track_quat('-Z','Y').to_euler();lights.append(l)
B.finish()
# Real off-course parking bays and bus shelters give useful scale to hero towers.
B=Batch('ZGC_V6_StreetLife',preview=True);vehicles=[];shelters=[]
palette=['V5_CarIvory','V5_CarSlate','V5_CarSilver','V5_CarWine','V5_CarBlue']
for st0,st1 in [(40,325),(7978,8290)]:
 for j,st in enumerate(range(st0,st1,13)):
  for side in (-1,1):
   lat=side*23.1
   if (j+(side>0)*2)%5==0 or not safe(p(st,lat),2.8):continue
   # No painted bay or car intersects 18 m racing roadway.
   assert abs(lat)-1.5>11.30
   tr=transform(st,lat,180 if side>0 else 0)
   B.box('V6_BrownBase',*p(st,lat,.04),5.95,2.48,.08,yaw(st))
   B.box('V6_WhiteSign',*p(st-3,lat,.09),.10,2.41,.024,yaw(st))
   B.box('V6_WhiteSign',*p(st+3,lat,.09),.10,2.41,.024,yaw(st))
   build_vehicle(B,tr@Matrix.Translation((0,0,.085)),palette[(j+int(side>0))%5],(j+(side>0))%3,.94+(j%4)*.035);vehicles.append((st,lat))
for st,side in [(78,-1),(225,1),(8058,1),(8168,-1)]:
 lat=15.6*side
 if not safe(p(st,lat),3.5):continue
 shelter(B,transform(st,lat,180 if side<0 else 0));shelters.append((st,lat))
B.finish()
# Exact CC0 scan-derived source trees, optional from Miaofeng tree source package.
# Instance actual LOD2 data, not duplicate mesh buffers. No trees on original roadway.
tree_count=0
if len(args)>1:
 with bpy.data.libraries.load(args[1],link=False) as (src,dst):
  names=[x for x in src.collections if x in ('MF_V5_Broadleaf_A_LOD2','MF_V5_Broadleaf_B_LOD2')]
  dst.collections=names
 for c in dst.collections:
  c.hide_render=False;c.hide_viewport=False
  for o in c.objects:o.hide_render=False;o.hide_viewport=False
 for st0,st1 in [(15,665),(7818,8360)]:
  for st in range(st0,st1,22):
   for si in (-1,1):
    pt=p(st,si*17.1,.04)
    if not safe(pt,4.6) or not dst.collections or any(si*sl>0 and abs(st-ss)<7 for ss,sl in shelters):continue
    cc=dst.collections[(st//22+(si>0))%len(dst.collections)];ob=bpy.data.objects.new('V6_StreetTree',None);ob.instance_type='COLLECTION';ob.instance_collection=cc;s.collection.objects.link(ob);ob.location=pt;ob.rotation_euler=(0,0,((st*19)%360)*math.pi/180);ob.scale=(1.7,1.7,1.7);tree_count+=1
# Stable game-route-relative review cameras: approach to user's company and opposite landmark.
def cam(name,st,side,look,lookside=0,z=2.4,lookz=4.4,lens=28):
 d=bpy.data.cameras.new(name);d.lens=lens;d.clip_end=4500;o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=p(st,side,z);o.rotation_euler=(p(look,lookside,lookz)-o.location).to_track_quat('-Z','Y').to_euler();return o
cams=[cam('V6_DanlingDrive',35,-3.0,150),cam('V6_CompanyDrive',8021,-3.0,8150),cam('V6_CompanyReverse',8160,3.0,8080),cam('V6_SuzhouDrive',8185,-3.0,8290),cam('V6_CompanyAerial',8100,-105,8100,0,135,20,37)]
sun=bpy.data.lights.new('V6_Sun','SUN');sun.energy=2.9;sun.angle=math.radians(2);sun.color=(1,.95,.86)
o=bpy.data.objects.new(sun.name,sun);s.collection.objects.link(o);o.rotation_euler=(.54,-.48,-.52)
s.render.engine='CYCLES';s.cycles.samples=28;s.cycles.use_denoising=False;s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100;s.render.threads_mode='FIXED';s.render.threads=5;s.view_settings.exposure=.23;s.camera=cams[1]
# Reserve a stable source for later import/engine work. Paths are repo-relative in manifest.
for e in entries:e['file']=str(Path(e['file']).relative_to(root)) 
(OUT/'route_placement_receipt.json').write_text(json.dumps(dict(status='exact authored route + nine actual hero FBX placement; two localized corridor studies, non-surveyed and UE untested',road_sha256=hashlib.sha256(roadfile.read_bytes()).hexdigest(),hero_receipts=receipts,anonymous_context=context,tree_instances=tree_count,street_lights=len(lights),parked_vehicles=vehicles,bus_shelters=shelters,remaining_route='placeholder ground, not complete scenery'),indent=2))
(OUT/'import_manifest.json').write_text(json.dumps(entries,indent=2))
# FBX importer creates unused image stubs for stripped technical texture paths.
# Restore exact V4 texture from lock if actually retained; drop unused imported stubs.
for m in list(M):
 if m.users==0 and m not in orig_mats.values():M.remove(m)
for im in list(bpy.data.images):
 if im.packed_file or im.source!='FILE' or not im.filepath:continue
 q=Path(bpy.path.abspath(im.filepath))
 if q.is_file():continue
 candidate=root/'V4/textures'/q.name
 if candidate.is_file():im.filepath=str(candidate);im.reload()
 elif im.users==0:bpy.data.images.remove(im)
 else:raise ValueError(('missing used image',im.name,im.users))
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'ZGC_V6_Route_Company_Corridor.blend'),compress=True)
for c in cams:
 s.camera=c;s.render.filepath=str(OUT/(c.name+'.png'));bpy.ops.render.render(write_still=True)
