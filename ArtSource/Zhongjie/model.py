"""Offline mesh kit. Metres, +x along the street, +y into the storefront."""
import bpy, math, random, re
from math import sin,cos,pi,tau
from mathutils import Vector
from pathlib import Path
import os

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(os.getenv('ZJ_GEOMETRY',ROOT/'Saved/Zhongjie/geometry'))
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
    def write(self,name,prepare=None):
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
        hero=name in ('SM_Block2','SM_Block3','SM_Block4')
        if prepare:prepare(bm)
        if hero:
            from exposure import trim
            trim(bm)
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        if hero or name.startswith('SM_Forecourt') or name in ('SM_PrintWalk','SM_Pane2','SM_Pane3','SM_Pane4'):
            from exposure import shelter
            if hero:Part.roof=shelter(mesh)
            else:shelter(mesh,Part.roof)
        bpy.context.view_layer.update()
        assert 'FINISHED' in bpy.ops.export_scene.fbx(filepath=str(OUT/(name+'.fbx')),
            use_selection=True,object_types={'MESH'},axis_forward='-Z',axis_up='Y',
            apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',
            mesh_smooth_type='FACE',colors_type='LINEAR',bake_anim=False,path_mode='STRIP')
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
    # Radial cast-iron tree guard and recessed soil. Designed for the
    # pavement surface, completely outside the existing racing corridor.
    p=Part()
    p.pipe('Shadow',(0,0,.002),(0,0,.019),.692,n=44)
    for i in range(44):
        def loc(k,r):return (r*cos(tau*k/44),r*sin(tau*k/44),.032)
        for r in (.29,.49,.697):p.pipe('Iron',loc(i,r),loc(i+1,r),.022,n=6)
        p.pipe('Iron',loc(i,.29),loc(i,.699),.018,n=6)
    p.write('SM_Grate')
    # Ornamental grasses planted into the cast planter, in small tussocks.
    p=Part()
    rng=random.Random(706)
    r=rng.uniform
    p.box('Shadow',0,0,.378,1.12,.33,.075)
    for j in range(9):
        x=(j-4)*.124
        y=r(-.093,.093)
        for i in range(54):
            a=r(0,tau)
            x0=x+r(-.066,.066)
            y0=y+r(-.062,.062)
            h=r(.19,.57)
            def leaf(t,d):
                return (x0+.42*h*t*t*cos(a)-d*sin(a),y0+.42*h*t*t*sin(a)+d*cos(a),.41+h*(t-.43*t*t))
            m=rng.choice(['Tip','Shade','Shade','Ginkgo'])
            p.face(m,[leaf(0,0),leaf(.52,.019),leaf(1,0),leaf(.52,-.019)])
    p.write('SM_Grass')

def tree(name,seed,height,spread,fan=False):
    rng=random.Random(seed)
    r=rng.uniform
    p=Part()
    def direction(a):return Vector((cos(a),sin(a),0))
    # Tapered leader with staggered, bent scaffolds. Street trees have a
    # clear stem for pedestrians and put on most mass above the awnings.
    stem=Vector((0,0,0))
    for j in range(7):
        angle=tau*j/7
        p.pipe('Bark',(.39*cos(angle),.39*sin(angle),.028),(0,0,.51),.026,.084)
    base=max(2.06,height*.285)
    leader=Vector((r(-.12,.12),r(-.12,.12),base))

    # Tree 4 was crown-lifted along the kerb. Branches divide above
    # the pedestrian clearance and droop over the planting bed.
    weeping=name=='Tree4'
    if weeping:
        leader+=Vector((.39,.06,0))
        p.pipe('Bark',stem,leader,height*.025,height*.013,16)
    else:p.pipe('Bark',stem,leader,height*.023,height*.014,16)
    for j in range(23):
        az=j*2.399+r(-.48,.48)
        elev=j/23
        trunk=leader
        leader=trunk+Vector((r(-.056,.056),r(-.046,.046),(height-base)*.037))
        p.pipe('Bark',trunk,leader,height*.014*(1.-.94*elev),height*.014*(.966-.94*elev),12)
        radius=spread*r(.62,1.06)*(1-elev**(1.7 if fan else 3))
        tip=trunk+direction(az)*radius+Vector((0,0,(height-base)*(.23 if fan else .145)*r(.62,1.28)))
        if weeping:
            # A few ascending leaders with lateral sprays, clear of the walk.
            tip+=Vector((.41*elev,.16*elev,r(.41,1.53)*(1-elev)+.79*elev))
        fork=trunk.lerp(tip,.52)+Vector((0,0,r(.015,.34)))+direction(az+pi/2)*r(-.27,.26)
        rad=.059*(1.-.71*elev)
        p.pipe('Bark',trunk,fork,rad,rad*.59,9)
        p.pipe('Bark',fork,tip,rad*.6,.009,7)
        if weeping:
            for k in range(14):
                o=fork.lerp(tip,r(.16,1))
                a=az+r(-1.57,1.57)
                span=min(r(.18,1.24),o.z-2.09)
                run=r(.22,.8)
                wind=direction(.4)*r(.03,.41)
                last=o
                for t in range(1,19):
                    f=t/18
                    c=o+direction(a)*run*sin(f*1.66)+wind*f*f+Vector((0,0,span*(.48*f-1.44*f*f)))
                    p.pipe('Bark',last,c,.005,.004,4)
                    for side in (-1,1):
                        theta=a+side*r(.44,1.41)
                        mid=c+r(.042,.079)*direction(theta)+Vector((0,0,-r(.032,.084)))
                        w=.021*direction(theta+pi/2)
                        p.face('Tip' if t>15 and k%2 else 'Shade',[c,mid-w,2*mid-c,mid+w])
                    last=c
            continue
        for branch in range(10):
            node=fork.lerp(tip,r(.06,1))
            edge=node+direction(az+r(-2.15,2.15))*r(.27,.78)+Vector((0,0,r(-.162,.71)))
            p.pipe('Bark',node,edge,.014,.004,6)
            for k in range(10):
                start=node.lerp(edge,r(.13,1))
                a=r(0,tau)
                end=start+direction(a)*r(.24,.55)+Vector((0,0,r(-.19,.48)))
                p.pipe('Bark',start,end,.008,.002,4)
                for i in range(16):
                    o=start.lerp(end,(i+1)/16)
                    theta=a+(-1 if i%2 else 1)*r(.47,1.49)
                    l=r(.105,.185)
                    v=l*(direction(theta)+Vector((0,0,r(-.84,.92))))
                    w=direction(theta+pi/2)*l*(.55 if fan else .37)
                    c=o+v*(.79 if fan else .51)
                    mid=c+Vector((0,0,.017))
                    m=('Ginkgo' if fan else 'Tip') if rng.random()<.36+elev*.43 else 'Shade'
                    p.face(m,[o,c-w,o+v,mid])
                    p.face(m,[o,mid,o+v,c+w])
    p.write('SM_'+name)

if __name__=='__main__':
    street()
    for i,(h,w) in enumerate([(7.4,2.11),(5.56,1.51),(8.2,2.26),(6,1.75),(5.1,1.64)]):
        tree('Tree'+str(i),205+i,h,w,i in (1,2))
