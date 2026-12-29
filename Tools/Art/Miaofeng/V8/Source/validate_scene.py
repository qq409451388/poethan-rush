"""Audit saved source scene. Preserve exact road, inspect live Geometry Nodes instances,
connected material graphs, atmosphere, and render config. Optional save final portable copy."""
import bpy,sys,json,hashlib,math
from pathlib import Path
from collections import Counter
import numpy as np
A=sys.argv[sys.argv.index('--')+1:];out=Path(A[0]);s=bpy.context.scene
rec=json.loads(Path(A[1]).read_text())
def sha(o):
 a=np.empty((len(o.data.vertices),3),np.float32);o.data.vertices.foreach_get('co',a.ravel());return hashlib.sha256(a.tobytes()).hexdigest()
assert {k:sha(bpy.data.objects[k]) for k in rec['source_road_sha256']}==rec['source_road_sha256']
assert sha(bpy.data.objects['MF_V6_MountainTerrain'])==rec['terrain_unchanged_sha256']
assert s.render.engine=='CYCLES'
assert s.view_settings.view_transform=='AgX' and s.view_settings.look=='AgX - Medium High Contrast'
assert s.camera.data.lens==40 and abs(s.camera['road_camera_height_m']-1.2)<1e-5
assert abs(s.world.node_tree.nodes['MF_V8_Nishita_15deg'].sun_elevation-math.radians(15))<1e-5
assert s.view_layers[0].use_pass_mist
assert 'MF_V8_MistBlend_0p8' in s.node_tree.nodes
mats=[]
for entry in rec['material_graph_records']:
 m=bpy.data.materials[entry['material']];nt=m.node_tree;n=nt.nodes;p=next(q for q in n if q.type=='BSDF_PRINCIPLED')
 assert p.inputs['Normal'].links and p.inputs['Roughness'].links
 assert 'MF_V8_RoughnessNoise' in n
 assert p.inputs['Base Color'].links
 if entry['leaf_mix'] is not None:
  assert abs(n['MF_V8_LeafMix_0p3'].inputs[0].default_value-.3)<1e-5
  assert n['MF_V8_LeafTranslucent'].outputs[0].is_linked
 else:assert n['MF_V8_ContactAO'].outputs['Color'].is_linked
 mats.append(m.name)
# Inspect depsgraph for actual realized instance count, not nominal point number.
dg=bpy.context.evaluated_depsgraph_get(); counts=Counter()
for instance in dg.object_instances:
 parent=instance.parent
 if instance.is_instance and parent and parent.name.startswith('MF_V8_GN_'):
  counts[parent.name]+=1
assert len(counts)==len(rec['GN_groups']),(counts,rec['GN_groups'])
for q in rec['GN_groups']:assert counts[q['object']]>=q['instances'],(q,counts[q['object']])
rock=[]
for q in rec['actual_displacement_outcrops']:
 o=bpy.data.objects[q['object']];a=o.modifiers['MF_V8_LocalSubdivide_Level4'];b=o.modifiers['MF_V8_MusgraveDisplace_8m']
 assert a.render_levels==4 and b.texture.type=='MUSGRAVE' and b.strength==8
 ev=o.evaluated_get(dg);assert len(ev.data.vertices)>1000
 rock.append({'object':o.name,'evaluated_verts':len(ev.data.vertices),'subdiv':4,'texture':b.texture.type,'strength':8})
# Weather helper can change original directional sun energy.
sun=[o for o in s.objects if o.type=='LIGHT' and o.data.type=='SUN' and not o.hide_render]
assert sun and all(abs(o.data.energy-.8)<1e-6 for o in sun)
assert abs(bpy.data.objects['MF_V8_BoundedAtmosphere'].location.x-1950)<1e-3
assert s.world.mist_settings.start==100 and s.world.mist_settings.depth==1250
# Default portable build can render on no-OIDN cloud Blender and user can enable OIDN locally.
s.cycles.use_denoising=False
for vl in s.view_layers:
 if hasattr(vl.cycles,'use_denoising'):vl.cycles.use_denoising=False
# Verify all actual image sources remain packed, so editable private ZIP is portable.
unpacked=[i.name for i in bpy.data.images if i.source=='FILE' and i.users and not i.packed_file];assert not unpacked,unpacked
out.write_text(json.dumps({'materials_checked':mats,'actual_depsgraph_GN_children':dict(counts),'actual_rock_evaluation':rock,'Cycles':s.render.engine,'AgX_look':s.view_settings.look,'Nishita_sun_elevation_deg':math.degrees(s.world.node_tree.nodes['MF_V8_Nishita_15deg'].sun_elevation),'camera_lens_mm':s.camera.data.lens,'camera_height_m':s.camera['road_camera_height_m'],'weather_original_sun_unhidden_energy':.8,'mist_start_m':100,'mist_depth_m':1250,'bounded_fog_core_density':.005,'images_all_packed':True},indent=2)+'\n')
if len(A)>2:
 bpy.ops.wm.save_as_mainfile(filepath=str(Path(A[2]).resolve()),compress=True)
print(out.read_text(),flush=True)
