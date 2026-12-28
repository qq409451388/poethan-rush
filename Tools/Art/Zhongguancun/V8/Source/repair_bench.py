"""Assemble modular bench source pieces with corrected joins; original unassembled trial is rejected."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]);c=bpy.data.collections['RUSH_V8_Bench'];changes=[]
for o in c.objects:
 name=o.name[len('RUSH_V8_Bench_'):];delta=Vector((0,0,0))
 if name=='legs_single':delta.x=.19
 elif name=='legs_double':delta.x=-.19
 elif name=='arm_rest_01':delta.x=.25;delta.z=-.11
 elif name=='arm_rest_02':delta.x=-.23;delta.z=-.11
 elif name=='back_support_r':delta.x=.075
 elif name=='back_support_l':delta.x=-.075
 elif name=='suspended_support_01':
  z0=min(v.co.z for v in o.data.vertices);zmax=max(v.co.z for v in o.data.vertices)
  for v in o.data.vertices:v.co.z=z0+(v.co.z-z0)*((.425-z0)/(zmax-z0))
  changes.append(dict(part=name,vertical_extension_to_m=.425))
 if delta.length>0:
  for v in o.data.vertices:v.co+=delta
  changes.append(dict(part=name,translation_m=list(delta)))
 o.data.update();o.hide_render=False;o.hide_set(False)
# retain original local pivot; derive actual new bounds and report component contacts
def aabb(o):return [[min(v.co[i] for v in o.data.vertices) for i in range(3)],[max(v.co[i] for v in o.data.vertices) for i in range(3)]]
by={o.name[len('RUSH_V8_Bench_'):]:o for o in c.objects};pairs=[]
for a,b in [('legs_single','seat'),('legs_double','seat'),('arm_rest_01','legs_single'),('arm_rest_02','legs_double'),('back_support_r','seat_back'),('back_support_l','seat_back'),('suspended_support_01','seat')]:
 q,r=aabb(by[a]),aabb(by[b]);gap=(sum(max(q[0][j]-r[1][j],r[0][j]-q[1][j],0)**2 for j in range(3)))**.5;pairs.append(dict(a=a,b=b,conservative_aabb_gap_m=gap))
print(changes,pairs,flush=True)
rec=json.loads((O/'furniture_geometry_receipt.json').read_text());e=next(x for x in rec if x['asset']==c.name)
vs=[v.co for o in c.objects for v in o.data.vertices];e['metres_bounds']=[[min(v[i] for v in vs) for i in range(3)],[max(v[i] for v in vs) for i in range(3)]];e['assembly_repair']=changes;e['contact_receipt']=pairs
(O/'furniture_geometry_receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
s=bpy.context.scene;cam=bpy.data.objects['PropReviewCamera'];lo,hi=map(Vector,e['metres_bounds']);mid=(lo+hi)/2;dim=max(hi-lo);cam.location=mid+Vector((1.6,-2.8,1.3))*dim;cam.rotation_euler=(mid-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=dim*1.45;s.camera=cam
s.render.filepath=str(O/'RUSH_V8_Bench_repaired.png');bpy.ops.render.render(write_still=True)
for o in c.objects:o.hide_render=True;o.hide_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(O/'RUSH_V8_Real_Urban_Props_Fixed.blend'),compress=True)
