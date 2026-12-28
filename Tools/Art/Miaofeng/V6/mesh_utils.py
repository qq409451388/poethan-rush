import bpy
from math import sin,cos,pi
from mathutils import Vector
M=bpy.data.materials
s=bpy.context.scene
class Batch:
 def __init__(self,name,preview=False):self.name=name;self.data={};self.preview=preview
 def add(self,mat,v,f,smooth=False):
  a,b,c=self.data.setdefault(mat,([],[],[]));i=len(a);a.extend(v);b.extend(tuple(i+q for q in x) for x in f);c.extend([smooth]*len(f))
 def box(self,mat,x,y,z,w,d,h,rot=0):
  cs,ss=cos(rot),sin(rot);v=[]
  for u,vv,t in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]:
   u*=w/2;vv*=d/2;v.append((x+u*cs-vv*ss,y+u*ss+vv*cs,z+t*h/2))
  self.add(mat,v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
 def rod(self,mat,a,b,r=.025,n=8):
  a,b=Vector(a),Vector(b);axis=(b-a).normalized();u=axis.cross(Vector((0,1,0)))
  if u.length<.01:u=axis.cross(Vector((1,0,0)))
  u.normalize();v=axis.cross(u);vv=[tuple(c+r*(cos(i*2*pi/n)*u+sin(i*2*pi/n)*v)) for c in (a,b) for i in range(n)]
  self.add(mat,vv,[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],True)
 def finish(self,coll=None):
  if coll is None:coll=bpy.data.collections.new(self.name);s.collection.children.link(coll)
  obs=[]
  for mat,(v,f,sm) in self.data.items():
   mesh=bpy.data.meshes.new(self.name+'_'+mat);mesh.from_pydata(v,[],f);mesh.update()
   o=bpy.data.objects.new(mesh.name,mesh);coll.objects.link(o);mesh.materials.append(M[mat]);o['asset_group']=coll.name;o['preview_only']=self.preview
   uv=mesh.uv_layers.new(name='UV0');ex=mesh.color_attributes.new(name='Exposure',type='FLOAT_COLOR',domain='CORNER')
   for p in mesh.polygons:
    p.use_smooth=sm[p.index];axis=max(range(3),key=lambda n:abs(p.normal[n]));a,b=[n for n in range(3) if n!=axis]
    for i in p.loop_indices:
     co=mesh.vertices[mesh.loops[i].vertex_index].co;uv.data[i].uv=(co[a]/2,co[b]/2);ex.data[i].color=(max(0,p.normal.z),.82 if abs(p.normal.z)<.5 else .2,min(1,max(0,co.z/25)),1)
   obs.append(o)
  return coll,obs
def mat(name,color,rough=.60,metal=0,emit=0):
 m=M.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;p.inputs['Emission Color'].default_value=(*color,1);p.inputs['Emission Strength'].default_value=emit;return m
