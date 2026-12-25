"""Offline mesh kit. Metres, +x along the street, +y into the storefront."""
import bpy, math, random, re
from math import sin,cos,pi,tau
from mathutils import Vector
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'Saved/Zhongjie/geometry'
OUT.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=.01

class Part:
    def __init__(self):
        self.v,self.f,self.slots,self.ids,self.tex=[],[],[],[],[]
    def face(self,m,p,uv=None):
        if m not in self.slots:self.slots.append(m)
        self.ids.append(self.slots.index(m))
        if uv is None:
            a,b,c=map(Vector,p[:3])
            normal=(b-a).cross(c-a)
            idx=max(range(3),key=lambda i:abs(normal[i]))
            uv=[((y if idx==0 else x), -y if idx==2 else z) for x,y,z in p]
        i=len(self.v)
        self.f.append(tuple(range(i,i+len(p))))
        self.v.extend((x*100,-y*100,z*100) for x,y,z in reversed(p))
        self.tex.extend(reversed(uv))
    def box(self,m,x,y,z,w,d,h):
        lo,hi=x-w/2,x+w/2
        a,b=y-d/2,y+d/2
        self.profile(m,[(lo,a),(hi,a),(hi,b),(lo,b)],z-h/2,z+h/2)
    def profile(self,m,xy,z0,z1):
        low=[(*p,z0) for p in xy]
        high=[(*p,z1) for p in xy]
        self.face(m,low[::-1])
        self.face(m,high)
        for i in range(len(xy)):
            self.face(m,[low[i-1],low[i],high[i],high[i-1]])
    def pipe(self,m,a,b,r,s=None,n=10):
        a,b=Vector(a),Vector(b)
        axis=(b-a).normalized()
        u=axis.orthogonal().normalized()
        v=axis.cross(u)
        ring=[cos(i*tau/n)*u+sin(i*tau/n)*v for i in range(n)]
        low=[a+t*r for t in ring]
        high=[b+t*(r if s is None else s) for t in ring]
        self.face(m,low[::-1])
        self.face(m,high)
        for i in range(n):
            l,h=i*tau*r/n,(i+1)*tau*r/n
            t=(b-a).length
            self.face(m,[low[i-1],low[i],high[i],high[i-1]],[(l,0),(h,0),(h,t),(l,t)])
    def write(self,name):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.v,[],self.f)
        mesh.update()
        for m in self.slots:
            mesh.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        mesh.polygons.foreach_set('material_index',self.ids)
        layer=mesh.uv_layers.new(name='Surface')
        layer.data.foreach_set('uv',[t for p in self.tex for t in p])
        obj=bpy.data.objects.new(name,mesh)
        scene.collection.objects.link(obj)
        bpy.context.view_layer.objects.active=obj
        obj.select_set(True)
        # Weld shared edges for Nanite clustering. Preserve UVs at hard edges.
        import bmesh
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.002)
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        bpy.context.view_layer.update()
        assert 'FINISHED' in bpy.ops.export_scene.fbx(filepath=str(OUT/(name+'.fbx')),
            use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',
            apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',
            mesh_smooth_type='FACE',bake_anim=False,path_mode='STRIP')
        bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.meshes.remove(mesh)
        print(name,len(self.f),flush=True)

def street():
    road=Part()
    # Continuous road UVs. Integer coordinates at both ends are exact.
    road.box('Road',160,0,-.19,320,18,.38)
    road.write('SM_Road')
    walk=Part()
    walk.box('Walk',2,24.64,.011,4,30.72,.278)
    for k in range(4):
        # Rounded over granite curb with expansion joint.
        pts=[(0,-.06),(.28,-.06),(.28,.16),(.02,.16),(.006,.154),(0,.14)]
        ends=[[(x,9+y,z) for y,z in pts] for x in [k+.003,k+.997]]
        a,b=ends
        walk.face('Stone',a[::-1])
        walk.face('Stone',b)
        for j in range(len(a)):
            walk.face('Stone',[a[j-1],a[j],b[j],b[j-1]])
    walk.write('SM_Walk')
    drain=Part()
    drain.box('Iron',0,0,.002,.81,.32,.01)
    for i in range(16):drain.box('Steel',-.375+.05*i,0,.009,.021,.29,.006)
    for y in (-.15,0,.15):drain.box('Steel',0,y,.009,.79,.016,.007)
    drain.write('SM_Sump')
    light=Part()
    for low,high,r,s in [(0,.16,.225,.21),(.16,.29,.21,.146),(.29,.98,.146,.11),
                         (.98,1.08,.129,.129),(1.08,7.3,.095,.063),(7.3,7.55,.083,.037)]:
        light.pipe('Bronze' if low==.98 else 'Iron',(0,0,low),(0,0,high),r,s,16)
    for j in range(15):
        def curve(i):return (0,-2.12*i/15,6.87+.51*sin(i*pi/24))
        light.pipe('Iron',curve(j),curve(j+1),.052)
    light.pipe('Bronze',(0,0,6.42),(0,-1.36,7.35),.028)
    light.pipe('Iron',(0,-2.12,7.22),(0,-2.12,7.41),.345,.12,32)
    light.pipe('Opal',(0,-2.12,7.155),(0,-2.12,7.22),.253,.286,32)
    light.write('SM_Lamp')
    # Tapered bollards with a reflective collar.
    p=Part()
    for z,h,r,s,m in [(0,.06,.121,.11,'Iron'),(.06,.68,.086,.075,'Iron'),
                       (.68,.72,.077,.077,'Bronze'),(.72,.79,.075,.052,'Iron')]:
        p.pipe(m,(0,0,z),(0,0,h),r,s,16)
    p.write('SM_Post')

def tree(name,seed,height,spread,fan=False):
    rng=random.Random(seed)
    r=rng.uniform
    p=Part()
    trunk=Vector((r(-.17,.17),r(-.12,.12),height*.32))
    p.pipe('Bark',(0,0,0),trunk,height*.024,height*.016,16)
    for j in range(7):
        angle=tau*j/7
        p.pipe('Bark',(.39*cos(angle),.39*sin(angle),.018),(0,0,.64),.047,.129)
    for j in range(17):
        az=j*2.399+r(-.24,.24)
        elev=j/17
        radius=spread*r(.71,1.07)*(1-elev**(1.4 if fan else 3))
        def direction(a):return Vector((cos(a),sin(a),0))
        tip=trunk+direction(az)*radius+Vector((0,0,height*(.16+.45*elev+r(-.04,.04))))
        fork=trunk.lerp(tip,.45)+Vector((0,0,r(.05,.58)))
        p.pipe('Bark',trunk,fork,.083,.049,9)
        p.pipe('Bark',fork,tip,.05,.013,7)
        for branch in range(7):
            node=fork.lerp(tip,r(.18,1))
            edge=node+direction(az+r(-1.4,1.4))*r(.22,.67)+Vector((0,0,r(.18,.76)))
            p.pipe('Bark',node,edge,.023,.005,6)
            for k in range(6):
                start=node.lerp(edge,r(.2,1))
                a=r(0,tau)
                end=start+direction(a)*r(.24,.55)+Vector((0,0,r(-.19,.48)))
                p.pipe('Bark',start,end,.008,.002,4)
                for i in range(12):
                    o=start.lerp(end,(i+1)/12)
                    theta=a+(-1 if i%2 else 1)*r(.47,1.49)
                    l=r(.091,.166)
                    v=l*(direction(theta)+Vector((0,0,r(-.84,.92))))
                    w=direction(theta+pi/2)*l*(.47 if fan else .29)
                    c=o+v*(.79 if fan else .51)
                    mid=c+Vector((0,0,.017))
                    m=('Ginkgo' if fan else 'Tip') if rng.random()<.36+elev*.43 else 'Shade'
                    p.face(m,[o,c-w,o+v,mid])
                    p.face(m,[o,mid,o+v,c+w])
    p.write('SM_'+name)

if __name__=='__main__':
    street()
    for i,(h,w) in enumerate([(7.4,1.87),(5.1,1.21),(8.2,1.69),(6,1.75),(4.6,1.32)]):
        tree('Tree'+str(i),205+i,h,w,i in (1,2))
