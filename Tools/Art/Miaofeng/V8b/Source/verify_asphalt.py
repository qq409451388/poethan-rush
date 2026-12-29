"""Independent scene reopen validation, exact unchanged route+terrain and connected V8b shader network."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
A=sys.argv[sys.argv.index('--')+1:];rec=json.loads(Path(A[0]).read_text());old=json.loads(Path(A[1]).read_text())
def sha(o):
 a=np.empty((len(o.data.vertices),3),np.float32);o.data.vertices.foreach_get('co',a.ravel());return hashlib.sha256(a.tobytes()).hexdigest()
actual={k:sha(bpy.data.objects[k]) for k in rec['road_vertices_sha256_before_after']};assert actual==rec['road_vertices_sha256_before_after']
assert sha(bpy.data.objects['MF_V6_MountainTerrain'])==old['terrain_unchanged_sha256']
for q in rec['material_records']:
 m=bpy.data.materials[q['material']];nt=m.node_tree;p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 assert p.inputs['Base Color'].links[0].from_node.name==q['new_connected_base']
 assert p.inputs['Normal'].links[0].from_node.name==q['bump']
 assert q['new_nodes']==len([n for n in nt.nodes if n.name.startswith('MF_V8b_')])
 assert p.inputs['Roughness'].is_linked
 assert 'Wetness' in nt.nodes and 'SnowAmount' in nt.nodes
 # Determine graph dependency by walking actual linked sockets back to output.
 names=set()
 def visit(n):
  if n.name in names:return
  names.add(n.name)
  for sock in n.inputs:
   for lk in sock.links:visit(lk.from_node)
 visit(p)
 assert 'MF_V8b_PreserveExistingSnowResponse' in names and 'SnowAmount' in names and 'Wetness' in names
 if 'Asphalt' in q['material']:
  for k in ('MF_V8b_FineStoneContrast','MF_V8b_PatchContrast33cm','MF_V8b_FourLaneTrackDarkening','MF_V8b_RealCrackDarkening','MF_V8b_OilStainDarkening','MF_V8b_StressCrackNetwork_3p4m','MF_V8b_StoneAggregate3cm'):
   assert k in names,k
 else:
  assert 'MF_V8b_WeatheredPaintChips' in names and 'MF_V8b_DustRubOverPaint' in names
 q['reachable_from_principled']=len(names)
assert not [im.name for im in bpy.data.images if im.source=='FILE' and im.users and not im.packed_file]
out=Path(A[2]);out.write_text(json.dumps({'source_road_terrain_hashes_unchanged':True,'actual_road_and_marks_sha256':actual,'material_dependencies_checked':rec['material_records'],'all_images_packed':True,'camera_lens_mm':bpy.context.scene.camera.data.lens,'camera_height_m':bpy.context.scene.camera['road_camera_height_m']},indent=2)+'\n')
print(out.read_text())
