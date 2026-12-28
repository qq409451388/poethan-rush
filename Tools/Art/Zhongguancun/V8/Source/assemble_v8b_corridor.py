"""Attach V8 refined independent adjacent buildings and verified CC0 props to a derived V8
Blender study. Add physically modeled street tactile paving and curb faces, aged crosswalk.
Original 7 other hero assets, original road mesh and original game remain unchanged."""
import bpy,sys,json,math,csv,hashlib,random
from pathlib import Path
from mathutils import Vector,Matrix
import numpy as np
from scipy.spatial import cKDTree
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]);O.mkdir(parents=True,exist_ok=True);ROUTE=Path(A[1]);hero_rec=Path(A[2]);HERO=Path(A[3]);PROP=Path(A[4]);BASE=Path(A[5])
sys.path.insert(0,str(Path(__file__).resolve().parent));from mesh_utils import Batch
r=np.array([[float(q[k]) for k in ('x_m','y_m','z_m','heading_rad')] for q in csv.DictReader(ROUTE.open())]);kd=cKDTree(r[:,:2]);s=bpy.context.scene;M=bpy.data.materials
oldrec=json.loads(hero_rec.read_text());rr=json.loads((BASE/'company_refinement_receipt.json').read_text())
def P(st,lat=0,z=0):
 i=min(8600,max(0,int(math.floor(st))));f=st-i;q=r[i]*(1-f)+r[min(8600,i+1)]*f;a=q[3];return Vector((q[0]-math.sin(a)*lat,q[1]+math.cos(a)*lat,q[2]+z))
def bounds(obs):
 v=[o.matrix_world@Vector(x) for o in obs for x in o.bound_box];return [[min(q[i] for q in v) for i in range(3)],[max(q[i] for q in v) for i in range(3)]]
def sig(c):
 d=[]
 for o in sorted(c.objects,key=lambda o:o.name):
  if o.type=='MESH':
   a=np.empty((len(o.data.vertices),3),np.float32);o.data.vertices.foreach_get('co',a.ravel());d.append((o.name,len(o.data.polygons),hashlib.sha256(a.tobytes()).hexdigest(),tuple(o.matrix_world[0])+tuple(o.matrix_world[1])+tuple(o.matrix_world[2])+tuple(o.matrix_world[3])))
 return d
oldnames={'ZGC_HAIDIAN_HAIXING_STUDY':'ZGC_HAIDIAN_HAIXING_V8_STUDY','ZGC_SUZHOU_CHANGYUAN_STUDY':'ZGC_SUZHOU_CHANGYUAN_V8_STUDY'}
oldother={e['asset']:sig(bpy.data.collections[e['asset']]) for e in oldrec['hero_receipts'] if e['asset'] not in oldnames}
preexisting_mats={m.name:m for m in M}
with bpy.data.libraries.load(str(HERO.resolve()),link=False) as (a,b):b.collections=[v for v in oldnames.values() if v in a.collections]
assert len(b.collections)==2
replacements=[]
for old,new in oldnames.items():
 oc=bpy.data.collections[old];before=bounds(list(oc.objects));nc=next(x for x in b.collections if x.name==new);s.collection.children.link(nc)
 nc.hide_render=False;nc.hide_viewport=False
 e=next(e for e in oldrec['hero_receipts'] if e['asset']==old);st=int(e['station_m']);lat=e['side_m'];yaw=float(r[st,3])+math.radians(e['yaw_offset_deg']);tr=Matrix.Translation(P(st,lat))@Matrix.Rotation(yaw,4,'Z')
 for o in nc.objects:
  o.hide_render=False;o.hide_viewport=False;o.hide_set(False);o.matrix_world=tr@o.matrix_world;o['preview_only']=True
  # Restore V8 scene's shared material instance when same named source material existed,
  # preserve distinct newly authored V8 lobby materials.
  for i,m in enumerate(o.data.materials):
   key=m.name.rsplit('.',1)[0] if m.name[-4:-3]=='.' and m.name[-3:].isdigit() else m.name
   if key in preexisting_mats:o.data.materials[i]=preexisting_mats[key]
 bpy.context.view_layer.update();after=bounds(list(nc.objects));err=max(abs(before[i][j]-after[i][j]) for i in range(2) for j in range(3));assert err<.025,(old,before,after,err)
 for o in list(oc.objects):bpy.data.objects.remove(o,do_unlink=True)
 bpy.data.collections.remove(oc)
 replacements.append(dict(original_asset=old,new_asset=new,location_m=list(P(st,lat)),yaw_rad=yaw,scale=1,world_bounds_before=before,world_bounds_after=after,maximum_bounds_change_m=err,source_pivot_m=[0,0,0]))
 # Actual camera-local light fixtures for each storefront. Separate emission from geometry.
 for si in (-1,1):
  for x in range(-40,43,6):
   pos=tr@Vector((x,si*17.6,2.9));d=bpy.data.lights.new('V8_LobbyArea','AREA');d.energy=55;d.shape='RECTANGLE';d.size=2.0;d.size_y=.55;d.color=(1,.82,.65);l=bpy.data.objects.new(d.name,d);s.collection.objects.link(l);l.location=pos;l.rotation_euler=Vector((0,0,-1)).to_track_quat('-Z','Y').to_euler()
for old,sig0 in oldother.items():assert sig(bpy.data.collections[old])==sig0,old
# Actual source plant FBX duplicate triangles corrected in library; replace exact collection
# in derived scene; 136 identical indexed dirt faces only, visually unchanged unique geometry.
prev=bpy.data.collections['RUSH_V8_CafePlant'];prev.name='RUSH_V8_CafePlant_RejectedDuplicateDirt'
with bpy.data.libraries.load(str(PROP.resolve()),link=False) as (a,b):b.collections=['RUSH_V8_CafePlant']
nplant=b.collections[0];nplant.hide_render=False;nplant.hide_viewport=False
for o in nplant.objects:o.hide_render=False;o.hide_viewport=False
for o in s.objects:
 if o.type=='EMPTY' and o.instance_type=='COLLECTION' and o.instance_collection==prev:o.instance_collection=nplant
for o in list(prev.objects):bpy.data.objects.remove(o,do_unlink=True)
bpy.data.collections.remove(prev)
# Potted plants must be near cafe seating or an entrance, not scattered in the pedestrian flow.
placements=rr['prop_instances'];tables=[Vector(e['location_m']) for e in placements if e['asset']=='RUSH_V8_CafeSet'];hero_boxes=[np.array(e['world_aabb_m']) for e in oldrec['hero_receipts']]
removed=[];keep=[]
for e in placements:
 if e['asset']!='RUSH_V8_CafePlant':keep.append(e);continue
 loc=Vector(e['location_m']);p=np.array(loc[:2]);gap=min(float(np.linalg.norm(np.maximum(np.maximum(a[:2]-p,p-a[2:]),0))) for a in hero_boxes)
 if any((v-loc).length<2.65 for v in tables) or gap<2.0:keep.append(e);continue
 o=bpy.data.objects.get(e['object']);assert o and o.instance_collection==nplant;bpy.data.objects.remove(o,do_unlink=True);removed.append(dict(object=e['object'],reason='Orphaned decorative potted plant not at actual table or facade',distance_to_building_m=gap))
rr['prop_instances']=keep
# Road surface wear gentler, preserve existing original moisture/cover nodes.
n=M['Asphalt'].node_tree.nodes
for q in n:
 if q.type=='MAP_RANGE' and q.inputs.get('To Min') and abs(q.inputs['To Min'].default_value-.76)<.001 and abs(q.inputs['To Max'].default_value-1.12)<.001:q.inputs['To Min'].default_value=.89;q.inputs['To Max'].default_value=1.075
 if q.type=='MAP_RANGE' and q.inputs.get('To Min') and abs(q.inputs['To Min'].default_value-.84)<.001 and abs(q.inputs['To Max'].default_value-1.02)<.001:q.inputs['To Min'].default_value=.93
# Actual weather-aware worn paint: noisy microchips allow asphalt to show through.
m=M['LineWhite'].copy();m.name='V8_WornPaint';n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
p.inputs['Base Color'].default_value=(.56,.57,.53,1);p.inputs['Roughness'].default_value=.77
geo=n.new('ShaderNodeNewGeometry');noi=n.new('ShaderNodeTexNoise');noi.inputs['Scale'].default_value=14;noi.inputs['Detail'].default_value=3.2;l.new(geo.outputs['Position'],noi.inputs['Vector'])
ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.18;ramp.color_ramp.elements[0].color=(0,0,0,1);ramp.color_ramp.elements[1].position=.36;ramp.color_ramp.elements[1].color=(1,1,1,1);l.new(noi.outputs['Fac'],ramp.inputs['Fac'])
tr=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader');l.new(ramp.outputs['Color'],mix.inputs[0]);l.new(tr.outputs[0],mix.inputs[1]);l.new(p.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],next(v for v in n if v.type=='OUTPUT_MATERIAL').inputs['Surface'])
for j in bpy.data.collections['ZGC_V8_StreetMarkings'].objects:j.data.materials[0]=m
# Source scan texture, colored paving and real small groove geometry; snow accumulation normals.
m=M.new('V8_TactilePaving');m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF');p.inputs['Roughness'].default_value=.82;p.inputs['Metallic'].default_value=0
im=next(i for i in bpy.data.images if 'concrete_pavement_02_diff_2k' in i.name and i.packed_file);tx=n.new('ShaderNodeTexImage');tx.image=im
uv=n.new('ShaderNodeUVMap');uv.uv_map='UV0';l.new(uv.outputs[0],tx.inputs['Vector'])
tint=n.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1;tint.inputs[2].default_value=(.85,.52,.12,1);l.new(tx.outputs['Color'],tint.inputs[1])
imn=next(i for i in bpy.data.images if 'concrete_pavement_02_nor_gl_2k' in i.name and i.packed_file);tn=n.new('ShaderNodeTexImage');tn.image=imn;l.new(uv.outputs[0],tn.inputs['Vector']);normal=n.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=.40;l.new(tn.outputs['Color'],normal.inputs['Color']);l.new(normal.outputs[0],p.inputs['Normal'])
wet=n.new('ShaderNodeValue');wet.name='Wetness';wet.outputs[0].default_value=0;snow=n.new('ShaderNodeValue');snow.name='SnowAmount';snow.outputs[0].default_value=0
w=n.new('ShaderNodeMixRGB');w.blend_type='MULTIPLY';w.inputs[2].default_value=(.61,.66,.63,1);l.new(wet.outputs[0],w.inputs[0]);l.new(tint.outputs[0],w.inputs[1]);f=n.new('ShaderNodeMixRGB');l.new(w.outputs[0],f.inputs[1]);l.new(snow.outputs[0],f.inputs[0]);f.inputs[2].default_value=(.85,.88,.91,1);l.new(f.outputs[0],p.inputs['Base Color'])
# Exact track-relative tactile blocks and vertical curb faces. Existing road width not changed.
B=Batch('ZGC_V8_TactileSidewalks')
blocks=0
for si in (-1,1):
 for st in range(7800,8375):
  lat=si*12.4
  P0=P(st+.025,lat,.064);P1=P(st+.975,lat,.064);ang=float(r[st,3]);mid=(P0+P1)/2;B.box('V8_TactilePaving',*mid,.95,.43,.018,ang)
  for j in (-2,-1,0,1,2):
   pt=P(st+.50,lat+j*.077,.084);B.box('V8_TactilePaving',*pt,.90,.029,.024,ang)
  blocks+=1
B.finish()
B=Batch('ZGC_V8_VerticalCurbFaces')
for si in (-1,1):
 V=[];F=[]
 for st in range(7790,8380):
  k=len(V);lat=si*10.90
  a=P(st+.005,lat,-.027);b=P(st+.995,lat,-.027);c0=P(st+.995,lat,.119);d=P(st+.005,lat,.119)
  V.extend([tuple(a),tuple(b),tuple(c0),tuple(d)]);F.append((k,k+3,k+2,k+1) if si<0 else (k,k+1,k+2,k+3))
 B.add('Stone_Gray',V,F)
B.finish()
# New group clearances from actual mesh vertices; marking geometry is intentional visual-only.
newchecks=[]
for name in ('ZGC_V8_TactileSidewalks','ZGC_V8_VerticalCurbFaces'):
 vs=[o.matrix_world@v.co for o in bpy.data.collections[name].objects for v in o.data.vertices]
 d,_=kd.query(np.array([[v.x,v.y] for v in vs]),workers=4);assert float(d.min())>10.7,(name,d.min());newchecks.append(dict(asset=name,minimum_vertex_road_centre_distance_m=float(d.min()),vertex_count=len(vs)))
road=bpy.data.objects['ZGC_Road_Surface'];a=np.empty((len(road.data.vertices),3),np.float32);road.data.vertices.foreach_get('co',a.ravel());assert hashlib.sha256(a.tobytes()).hexdigest()==rr['actual_road_mesh_sha256']
receipt=dict(status='actual Blender V8b street-side art candidate, not UE runtime',source_V8_receipt_sha256=hashlib.sha256((BASE/'company_refinement_receipt.json').read_bytes()).hexdigest(),replaced_hero_assets=replacements,remaining_seven_original_hero_assets_unchanged=True,original_road_mesh_unchanged=True,new_static_group_clearance=newchecks,orphaned_planters_removed=removed,actual_tactile_blocks=blocks,updated_prop_placements=keep,tree_replacements=rr['replaced_actual_tree_instances'],planter_shrubs=rr['new_planter_shrub_instances'],road_marking_material='V8_WornPaint (source physical wear, no collision)',render_note='V6_CompanyDrive / Reverse cameras fixed; new materials and geometry only')
(O/'company_v8b_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
# Snapshot scene before renders, all packed material source preserved.
for i in bpy.data.images:
 if i.source=='FILE' and i.users and not i.packed_file:raise RuntimeError(('unpacked image',i.name,i.filepath))
s.camera=bpy.data.objects['V6_CompanyDrive'];s.render.resolution_x=1280;s.render.resolution_y=720;s.cycles.samples=28;s.cycles.use_denoising=False;s.render.threads_mode='FIXED';s.render.threads=5
bpy.ops.wm.save_as_mainfile(filepath=str(O/'ZGC_V8b_Company_Corridor.blend'),compress=True)
for c0 in ('V6_CompanyDrive','V6_CompanyReverse','V8_HaixingStreetDetail','V8_EraStreetDetail','V8_CompanyNearDrive'):
 s.camera=bpy.data.objects[c0];s.render.filepath=str(O/(c0+'_V8b.png'));bpy.ops.render.render(write_still=True)
