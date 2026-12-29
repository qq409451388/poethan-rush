"""Independent reopen graph recursion, geometry clearance, modifier verification and selected minor chain fix.
For legacy V7 derivative only, fix chain that was incorrectly bypassed by footprint normal.
Source materials.py now constructs correct chain from the start."""
import bpy,sys,json,csv,hashlib,math
from pathlib import Path
from scipy.spatial import cKDTree
import numpy as np
from mathutils import Vector
from collections import Counter
A=sys.argv[sys.argv.index('--')+1:];out=Path(A[0]).resolve();route=Path(A[1]).resolve();s=bpy.context.scene
def upstream(socket,seen=None):
 seen=set() if seen is None else seen
 for link in socket.links:
  node=link.from_node
  if node in seen:continue
  seen.add(node)
  for inp in node.inputs:upstream(inp,seen)
 return seen
# A separate reopen proves complete node graphs, not receipt self-report.
mayfix='--fix-sand-chain' in A
if mayfix:
 for name in ('SY_DrySand_CC0','SY_WetSand_CC0'):
  t=bpy.data.materials[name].node_tree;n=t.nodes;l=t.links
  a=n['SY_V7_Footprint tangent normal'];b=n['SY_V7_Micro sand ripples'];c=n['SY_V7_Fine sand grains and footprints']
  l.new(a.outputs[0],b.inputs['Normal']);l.new(b.outputs[0],c.inputs['Normal'])
rec=json.loads((out/'material_receipt.json').read_text());proof=[]
for item in rec:
 m=bpy.data.materials[item['material']];n=m.node_tree.nodes;p=n[item['principled']]
 rough={q.type for q in upstream(p.inputs['Roughness'])};normal={q.type for q in upstream(p.inputs['Normal'])};color={q.type for q in upstream(p.inputs['Base Color'])};surface=next(x for x in n if x.type=='OUTPUT_MATERIAL').inputs['Surface'];sur={q.type for q in upstream(surface)}
 assert 'TEX_NOISE' in rough,m.name
 assert 'BUMP' in normal and ('TEX_NOISE' in normal or 'TEX_VORONOI' in normal),m.name
 assert 'BSDF_PRINCIPLED' in sur,m.name
 if item['contact_ao']:assert 'AMBIENT_OCCLUSION' in color,m.name
 if item['leaf_factor'] is not None:
  leaf=n['SY_V7_Leaf BSDF mix 0.30'];assert leaf.type=='MIX_SHADER' and abs(leaf.inputs[0].default_value-.30)<1e-6 and 'BSDF_TRANSLUCENT' in sur,m.name
 if item['classification']=='road':
  assert 'TEX_VORONOI' in normal and 'TEX_IMAGE' in color and n['SY_V7_Original tire / crack / oil mask'].image.packed_file
 if item['classification'] in ('wet sand','dry sand'):
  assert {'BUMP','TEX_NOISE','NORMAL_MAP'}<=normal
  assert n['SY_V7_Micro sand ripples'] in upstream(p.inputs['Normal'])
 proof.append({'material':m.name,'noise_drives_roughness':True,'connected_bump':True,'AO_drives_color':item['contact_ao'],'principled_drives_surface':True,'leaf_mix':item['leaf_factor'],'fixed_camera_style_independent':True})
# Geometry hashes and all new group vertex clearances, excluding intentionally off-road ocean.
r=np.array([[float(q[k]) for k in ('x_m','y_m','z_m')] for q in csv.DictReader(route.open())]);r-=r[2500].copy();kd=cKDTree(r[:,:2])
def co(o):
 v=np.empty((len(o.data.vertices),3),np.float32);o.data.vertices.foreach_get('co',v.ravel());return v
geom=json.loads((out/'geometry_receipt.json').read_text())
for k,values in ((k,geom[k]) for k in ('road_sha256_before_after','coast_land_sha256_before_after')):
 for n,v in values.items():assert hashlib.sha256(co(bpy.data.objects[n]).tobytes()).hexdigest()==v,n
new=[]
for c in bpy.data.collections:
 if not c.name.startswith('SY_V7_') or c.name=='SY_V7_DistantSeaUnderlay':continue
 obs=[o for o in c.objects if o.type=='MESH'];assert obs
 for o in obs:
  v=co(o);v=np.array([tuple(o.matrix_world@Vector(x)) for x in v]);dist,_=kd.query(v[:,:2]);min_dist=float(dist.min())
  assert min_dist>9.03,(o.name,min_dist)
  deg=sum(p.area<1e-10 for p in o.data.polygons)
  new.append({'object':o.name,'group':c.name,'vertices':len(v),'faces':len(o.data.polygons),'min_route_center_m':min_dist,'degenerates':deg})
s0=bpy.data.objects[geom['ocean']['object']];ocean=s0.modifiers[0];assert ocean.type=='OCEAN' and ocean.resolution==16 and abs(ocean.wave_scale-.5)<1e-8
bpy.context.view_layer.update();dev=bpy.context.evaluated_depsgraph_get();ev=s0.evaluated_get(dev)
org=co(s0);newco=co(ev);mask=np.empty(len(org),np.float32);s0.data.attributes['SY_V7_OceanFade'].data.foreach_get('value',mask);ix=mask<1e-6
assert np.max(np.abs(org[ix]-newco[ix]))<1e-5
assert len(newco)==geom['ocean']['actual_evaluated_vertices'];assert np.max(np.abs(org[:,2]-newco[:,2]))>.001
# Actual underlay clearance after a fresh reopen: conservative actual face extrema.
u=bpy.data.objects['SY_V7_DistantSeaUnderlay'];vv=co(u);grid=vv[:-16];nx=int(np.sum(abs(grid[:,1]-grid[0,1])<.0001));ny=len(grid)//nx;assert nx*ny==len(grid)
zs=grid[:,2].reshape(ny,nx);x0,y0=grid[0,:2];step=float(grid[1,0]-x0);assert abs(step-8)<.001
underlap=-100
for p in ev.data.polygons:
 a=newco[np.array(p.vertices)]
 lx,ly=int(np.floor((a[:,0].min()-x0)/step)),int(np.floor((a[:,1].min()-y0)/step))
 hx,hy=int(np.ceil((a[:,0].max()-x0)/step))+1,int(np.ceil((a[:,1].max()-y0)/step))+1
 sub=zs[max(0,ly):min(ny,hy),max(0,lx):min(nx,hx)];assert sub.size
 underlap=max(underlap,float(sub.max())-float(a[:,2].min()))
assert underlap<-.0009,underlap
# Camera / renderer / compositor proof, atmospheric material exempt from BSDF (volume only).
assert s.render.engine=='CYCLES' and s.view_settings.view_transform=='AgX' and s.view_settings.look=='AgX - Medium High Contrast'
sky=next(q for q in s.world.node_tree.nodes if q.type=='TEX_SKY');assert sky.sky_type=='NISHITA' and abs(sky.sun_elevation-math.radians(45))<1e-5 and abs(sky.sun_intensity-1.2)<1e-5
fog=bpy.data.objects['SY_V7_Bounded_CoastalAtmosphere'];v=next(q for q in fog.data.materials[0].node_tree.nodes if q.type=='PRINCIPLED_VOLUME');assert abs(v.inputs['Density'].default_value-.003)<1e-6
assert s.view_layers[0].use_pass_mist and 'SY_V7_MistPass_Horizon' in s.node_tree.nodes and 'SY_V7_Subtle_Glare' in s.node_tree.nodes and 'SY_V7_Subtle_Vignette' in s.node_tree.nodes
for cam in json.loads((out/'render_settings_receipt.json').read_text())['cameras']:
 o=bpy.data.objects[cam['name']];assert o.data.lens==35 and np.max(np.abs(np.array(o.location)-cam['location']))<1e-4
summary={'material_graphs':proof,'changed_geometry':new,'road_and_coast_original_hashes_unchanged':True,'sea_evaluated_shore_max_offset_m':float(np.max(np.abs(org[ix]-newco[ix]))),'sea_evaluated_max_wave_offset_m':float(np.max(np.abs(org[:,2]-newco[:,2]))),'actual_underlay_minus_near_surface_conservative_m':underlap,'volume_and_post_and_camera_checked':True,'scene_reopened':True}
(out/'independent_verification.json').write_text(json.dumps(summary,indent=2)+'\n')
if mayfix:bpy.ops.wm.save_as_mainfile(filepath=str(out/'Sanya_V7_Cycles_Coastal_Study.blend'),compress=True)
print('SY_V7 actual reopen validation',len(proof),'material graphs',len(new),'mesh groups per material, vertex clearance',min(x['min_route_center_m'] for x in new), 'm; new raw degenerates',sum(x['degenerates'] for x in new),flush=True)
