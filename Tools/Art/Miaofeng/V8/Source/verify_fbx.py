import bpy,sys,hashlib,json,math
from pathlib import Path
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:];f=Path(A[0]);out=Path(A[1])
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(f),automatic_bone_orientation=False)
q=[]
for o in bpy.context.scene.objects:
 if o.type!='MESH':continue
 o.data.calc_loop_triangles();v=[o.matrix_world@x.co for x in o.data.vertices]
 assert v and all(math.isfinite(x) for p in v for x in p)
 q.append({'name':o.name,'verts':len(v),'triangles':len(o.data.loop_triangles),'aabb':[min(p.x for p in v),min(p.y for p in v),min(p.z for p in v),max(p.x for p in v),max(p.y for p in v),max(p.z for p in v)]})
assert len(q)==6
out.write_text(json.dumps({'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'objects':q},indent=2)+'\n')
print(q)
