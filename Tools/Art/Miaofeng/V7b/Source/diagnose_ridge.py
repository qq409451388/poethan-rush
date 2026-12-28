import bpy
from mathutils import Vector
s=bpy.context.scene;c=bpy.data.objects['MF_V7_ForestDrive'];f=c.data.view_frame(scene=s);xm=min(v.x for v in f);xx=max(v.x for v in f);ym=min(v.y for v in f);yy=max(v.y for v in f);zz=f[0].z;d=bpy.context.evaluated_depsgraph_get()
for x in (.33,.4,.5,.6,.7,.76):
 for y_top in (.26,.30,.34):
  v=Vector((xm+(xx-xm)*x,yy-(yy-ym)*y_top,zz));v=c.rotation_euler.to_matrix()@v;hit,p,n,i,o,m=s.ray_cast(d,c.location,v.normalized(),distance=3000)
  print(x,y_top,'hit',o.name if o else None,tuple(round(float(a),2) for a in p) if hit else None,'dist',round((p-c.location).length,2) if hit else None)
