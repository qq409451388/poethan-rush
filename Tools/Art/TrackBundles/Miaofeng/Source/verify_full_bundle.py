"""Independent FBX reimport + full manifest file/instance audit. No UE engine execution."""
import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]).resolve();manifest_path=O/'manifest.json';m=json.loads(manifest_path.read_text())
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(2**20),b''):h.update(b)
 return h.hexdigest()
assert m['course_id']==2 and m['route_length_m']==9600 and m['coverage_m']==[0,9600]
assert m['source_route_sha256']==sha(Path(A[1]))
assets=m['assets'];probe=m['axis_calibration'];entries=[];errors=[]
def clear():
 for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
 for q in list(bpy.data.meshes):
  if q.users==0:bpy.data.meshes.remove(q)
 for q in list(bpy.data.materials):
  if q.users==0:bpy.data.materials.remove(q)
 for q in list(bpy.data.images):
  if q.users==0 and q.name not in ('Render Result','Viewer Node'):bpy.data.images.remove(q)
bpy.ops.wm.read_factory_settings(use_empty=True)
def verify_one(a):
 f=O/a['file'];assert f.is_file() and sha(f)==a['sha256']
 clear();bpy.ops.import_scene.fbx(filepath=str(f),use_image_search=False,automatic_bone_orientation=False)
 obs=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(obs)==1,(a.get('asset_id'),len(obs))
 o=obs[0];me=o.data;me.calc_loop_triangles();pts=[o.matrix_world@v.co for v in me.vertices];assert pts
 bounds=[[min(p[i] for p in pts) for i in range(3)],[max(p[i] for p in pts) for i in range(3)]]
 err=max(abs(x-y) for rr,ss in zip(bounds,a['bounds_m']) for x,y in zip(rr,ss))
 assert err<.003,(a.get('asset_id'),bounds,a['bounds_m'],err)
 assert all(math.isfinite(float(v)) for row in bounds for v in row)
 actual_slots=[x.name for x in me.materials if x]
 if 'triangle_count' in a:
  assert len(me.loop_triangles)==a['triangle_count'],(a['asset_id'],len(me.loop_triangles),a['triangle_count'])
  assert set(actual_slots)==set(a['slots']),(a['asset_id'],actual_slots,a['slots'])
  assert len(me.uv_layers)>0,(a['asset_id'],'missing UV')
 if a.get('role')=='terrain':assert me.color_attributes,(a['asset_id'],'terrain mask missing')
 q={'asset_id':a.get('asset_id','axis_calibration'),'actual_triangle_count':len(me.loop_triangles),'actual_bounds_m':bounds,'max_bound_error_m':err,'actual_slots':actual_slots,'uv_layers':[v.name for v in me.uv_layers],'color_attributes':[v.name for v in me.color_attributes]}
 clear();return q
probeq=verify_one(probe);print('axis calibration reimport',probeq,flush=True)
for i,a in enumerate(assets):
 try:entries.append(verify_one(a))
 except Exception as e:errors.append({'asset_id':a['asset_id'],'error':str(e)});print('FAIL',a['asset_id'],str(e),flush=True);clear()
 if (i+1)%10==0:print('reimport',i+1,'/',len(assets),'errors',len(errors),flush=True)
originfo=m.get('source_export_receipt',m['verification']);orig=O/originfo['file'];assert sha(orig)==originfo['sha256'];export=json.loads(orig.read_text());assert export['full_road_rays']==9601*3
assert export['minimum_road_to_terrain_gap_m']>.05
aids={a['asset_id']:a for a in assets};assert len(aids)==len(assets)
instpath=O/m['instances_file'];assert sha(instpath)==m['instances_sha256'];inst=json.loads(instpath.read_text())
assert len(inst)==export['actual_instance_rows']
for q in inst:
 assert q['asset_id'] in aids and aids[q['asset_id']]['kind']=='prototype'
 pos=q['position_m'];r=q['rotation_xyzw'];sc=q['scale'];assert len(pos)==3 and len(r)==4 and len(sc)==3
 assert all(math.isfinite(v) for v in [*pos,*r,*sc]) and abs(sum(v*v for v in r)-1)<.001 and min(abs(v) for v in sc)>1e-6
for f,v in {**m['texture_sha256'],**m.get('source_texture_sha256',{})}.items():assert sha(O/f)==v
used={s for a in assets for s in a['slots']};assert used==set(m['material_recipes'])
rec={'source_route_sha256':m['source_route_sha256'],'coverage_m':m['coverage_m'],'full_road_rays':export['full_road_rays'],'minimum_road_to_terrain_gap_m':export['minimum_road_to_terrain_gap_m'],'export_receipt_sha256':sha(orig),'axis_calibration_actual_blender_reimport':probeq,'actual_reimported_assets':len(entries),'expected_assets':len(assets),'actual_total_triangles':sum(q['actual_triangle_count'] for q in entries),'verified_instance_rows':len(inst),'verified_texture_files':len(m['texture_sha256']),'errors':errors,'assets':entries,'status':'Blender independent FBX reimport; Unreal Engine import/runtime/gameplay not executed'}
if 'material_compatibility' in m:
 info=m['material_compatibility'];assert sha(O/info['file'])==info['sha256'];rec['material_compatibility']=info
p=O/'bundle_verification.json';p.write_text(json.dumps(rec,indent=2)+'\n')
print('DONE reimport',len(entries),'of',len(assets),'errors',len(errors),flush=True)
assert not errors,errors[:10]
m['verification']={'file':p.name,'sha256':sha(p)};m['source_export_receipt']={'file':orig.name,'sha256':sha(orig)};manifest_path.write_text(json.dumps(m,indent=2)+'\n')
