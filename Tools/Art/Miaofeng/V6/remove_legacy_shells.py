import bpy,sys,json
from pathlib import Path
from mathutils import Vector
O=Path(sys.argv[sys.argv.index('--')+1]);s=bpy.context.scene
removed=[o.name for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('MF_Far')]
for name in removed:bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
s.cycles.use_denoising=False
p=O/'mountain_geometry_receipt.json';r=json.loads(p.read_text());r['removed_legacy_background_shells']=removed;p.write_text(json.dumps(r,indent=2)+'\n')
print('REMOVED old distant shell objects',removed,flush=True)
# verify full camera road view (camera up and down).
d=bpy.context.evaluated_depsgraph_get();rr=[]
for name in ('MF_V6_FoothillDrive','MF_Drive_CutBank','MF_V6_UpperForest','MF_V6_VillageApproach','MF_V6_HighRidge','MF_V6_SummitVillage','MF_V6_FinishDrive'):
 c=bpy.data.objects[name];loc=c.location;hi,p0,n,i,o,m=s.ray_cast(d,loc,Vector((0,0,1)),distance=1000);bottom,p1,n,i,o1,m=s.ray_cast(d,loc,Vector((0,0,-1)),distance=1000)
 rr.append(dict(camera=name,upward_hit=o.name if hi else None,downward_hit=o1.name if bottom else None,downward_distance=(p1-loc).length if bottom else None))
print('Cameras',rr,flush=True);(O/'camera_clearance_receipt.json').write_text(json.dumps(rr,indent=2)+'\n')
bpy.ops.wm.save_as_mainfile(filepath=str(O/'Miaofeng_V6_Continuous_Mountain_Study.blend'),compress=True)
s.render.resolution_x=960;s.render.resolution_y=540;s.cycles.samples=20;s.render.threads_mode='FIXED';s.render.threads=6
for name in ('MF_V6_FoothillDrive','MF_V6_UpperForest','MF_Drive_CutBank','MF_V6_VillageApproach','MF_V6_HighRidge','MF_V6_SummitVillage','MF_V6_FinishDrive','MF_V6_Aerial'):
 s.camera=bpy.data.objects[name];s.render.filepath=str(O/(name+'.png'));bpy.ops.render.render(write_still=True)
