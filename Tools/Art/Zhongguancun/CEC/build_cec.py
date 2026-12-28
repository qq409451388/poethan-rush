"""Rush Zhongguancun CEC building silhouette study, visual reference only."""
import bpy, math, random, json, sys, os
from pathlib import Path
from mathutils import Vector
from math import sin, cos, pi
OUT=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else Path.cwd()
OUT.mkdir(parents=True,exist_ok=True)
rng=random.Random(13280)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
for m in list(bpy.data.materials): bpy.data.materials.remove(m)
print('STAGE scene=bpy.context.scene',flush=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'; scene.unit_settings.scale_length=1.0
scene.render.engine='CYCLES'; scene.cycles.samples=24; scene.cycles.use_denoising=False
scene.render.resolution_x=1280;scene.render.resolution_y=720;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.threads_mode='FIXED';scene.render.threads=8
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
print('STAGE M={}',flush=True)
M={}
def material(name,c,rough=.65,metal=0,noise=0,scale=4,emit=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True
    n=m.node_tree.nodes;p=n.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1)
    p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=emit
    if noise:
        tex=n.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=scale;tex.inputs['Detail'].default_value=3.
        coord=n.new('ShaderNodeTexCoord');m.node_tree.links.new(coord.outputs['Object'],tex.inputs['Vector'])
        ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.18;ramp.color_ramp.elements[1].position=.82
        ramp.color_ramp.elements[0].color=(*(max(0,v*(1-noise)) for v in c),1)
        ramp.color_ramp.elements[1].color=(*(min(1,v*(1+noise)) for v in c),1)
        m.node_tree.links.new(tex.outputs['Fac'],ramp.inputs[0]);m.node_tree.links.new(ramp.outputs[0],p.inputs['Base Color'])
        bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.17;bump.inputs['Distance'].default_value=.035
        m.node_tree.links.new(tex.outputs['Fac'],bump.inputs['Height']);m.node_tree.links.new(bump.outputs['Normal'],p.inputs['Normal'])
    M[name]=m;return m
material('Granite_Warm',(.36,.32,.27),.74,noise=.18,scale=6)
material('Stone_Gray',(.27,.28,.27),.76,noise=.22,scale=7)
material('Concrete',(.40,.40,.37),.8,noise=.16,scale=5)
material('Sandstone',(.43,.34,.22),.76,noise=.22,scale=3)
material('Brick_Russet',(.22,.105,.07),.78,noise=.25,scale=5)
material('Metal_Charcoal',(.045,.052,.06),.39,.7)
material('Aluminum',(.33,.37,.39),.29,.78)
material('Bronze',(.22,.15,.085),.42,.59)
material('Glass_Spacer',(.045,.065,.075),.31,.5)
for i,c in enumerate([(.045,.083,.107),(.064,.108,.135),(.088,.128,.145),(.05,.07,.08),(.107,.139,.148),(.10,.125,.13)]):
    material('Glass_Tint_'+str(i),c,.16+.025*i,.57)
for i,c in enumerate([(.30,.23,.14),(.43,.38,.26),(.17,.22,.26)]):
    material('Window_Interior_'+str(i),c,.30,.08,emit=.035)
material('Asphalt',(.046,.048,.049),.9,noise=.34,scale=25)
material('Asphalt_Repair',(.035,.037,.038),.88,noise=.24,scale=17)
material('Paving',(.29,.29,.26),.86,noise=.2,scale=12)
material('Marking_White',(.65,.64,.58),.78,noise=.18,scale=19)
material('Marking_Yellow',(.68,.43,.06),.76,noise=.10,scale=20)
material('Soil',(.115,.082,.052),.95,noise=.38,scale=4)
material('Bark',(.095,.062,.035),.94,noise=.48,scale=8)
for i,c in enumerate([(.068,.105,.035),(.093,.151,.046),(.125,.17,.047),(.042,.077,.025),(.166,.192,.059)]):
    material('Leaf_'+str(i),c,.85,noise=.17,scale=8)
material('Lamp_Diffuser',(.9,.70,.39),.33,emit=.2)
material('Sign_Blue',(.025,.080,.20),.62)
material('Sign_White',(.85,.85,.79),.58)
material('Rubber',(.027,.027,.024),.9)
material('Wood',(.25,.13,.057),.78,noise=.22,scale=9)
material('Bus_Glass',(.055,.094,.11),.23,.35)
material('Fabric',(.21,.05,.027),.8)
print('STAGE # Batched editable',flush=True)
# Batched editable objects per asset / material; UV projection in metres.
class Batch:
    def __init__(self,name,preview=False):
        self.name=name;self.preview=preview;self.data={};self.count=0
    def add(self,mat,verts,faces,smooth=False):
        v,f,s=self.data.setdefault(mat,([],[],[]));i=len(v)
        v.extend(verts); f.extend(tuple(k+i for k in face) for face in faces);s.extend([smooth]*len(faces));self.count+=1
    def box(self,mat,x,y,z,a,b,c,rot=0):
        co,si=cos(rot),sin(rot)
        vv=[]
        for u,v,w in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]:
            u*=a/2;v*=b/2;vv.append((x+u*co-v*si,y+u*si+v*co,z+w*c/2))
        self.add(mat,vv,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    def rod(self,mat,a,b,r0,r1=None,n=10):
        if r1 is None:r1=r0
        av,bv=Vector(a),Vector(b); axis=(bv-av).normalized();basis=axis.cross(Vector((0,1,0)))
        if basis.length<.01:basis=axis.cross(Vector((1,0,0)))
        u=basis.normalized();v=axis.cross(u)
        vv=[tuple(c+r*(cos(2*pi*j/n)*u+sin(2*pi*j/n)*v)) for c,r in ((av,r0),(bv,r1)) for j in range(n)]
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
        self.add(mat,vv,faces,True)
    def pane(self,mat,center,u,v,w,h):
        c=Vector(center);u=Vector(u)*w/2;v=Vector(v)*h/2
        self.add(mat,[tuple(c-u-v),tuple(c+u-v),tuple(c+u+v),tuple(c-u+v)],[(0,1,2,3)])
    def finish(self):
        coll=bpy.data.collections.new(self.name);scene.collection.children.link(coll)
        for mat,(verts,faces,smooth) in self.data.items():
            mesh=bpy.data.meshes.new(self.name+'_'+mat);mesh.from_pydata(verts,[],faces);mesh.update()
            obj=bpy.data.objects.new(mesh.name,mesh);coll.objects.link(obj);obj.data.materials.append(M[mat])
            obj['asset_group']=self.name;obj['preview_only']=self.preview
            obj['weather_mask_note']='R approximate sky-facing, G oblique, B height; needs shelter BVH before production'
            mesh.uv_layers.new(name='UV0'); mesh.color_attributes.new(name='Exposure',type='FLOAT_COLOR',domain='CORNER')
            uv=mesh.uv_layers['UV0']; exposure=mesh.color_attributes['Exposure']
            for p in mesh.polygons:
                p.use_smooth=smooth[p.index]
                normal=p.normal;dom=max(range(3),key=lambda k:abs(normal[k]))
                axes=[k for k in range(3) if k!=dom]
                for li in p.loop_indices:
                    val=mesh.vertices[mesh.loops[li].vertex_index].co
                    uv.data[li].uv=(val[axes[0]]/2,val[axes[1]]/2)
                    exposure.data[li].color=(max(0,normal.z),.82 if abs(normal.z)<.5 else .2,min(1,max(0,val.z/25)),1)
        return coll
# All distances in metres. Two independent study blocks in one Blender scene.
# Positions, heights and massing are artistic approximations, NOT survey coordinates.
material('Tile_Ivory',(.57,.58,.53),.71,noise=.13,scale=12)
material('Tile_Gray',(.33,.37,.37),.69,noise=.10,scale=16)
material('Stone_Light',(.43,.46,.46),.70,noise=.13,scale=8)
material('Steel_Satin',(.39,.43,.45),.30,.58)
material('Glass_Blue',(.13,.22,.29),.17,.56)
material('Glass_Cyan',(.12,.22,.25),.19,.50)
material('Glass_Grey',(.12,.19,.23),.23,.48)
material('Curtain_Dark',(.038,.047,.052),.43,.3)
material('Interior_Dark',(.13,.115,.095),.75)
material('Office_Lit',(.15,.17,.16),.30,emit=0)
material('Red_Awning',(.39,.047,.027),.64,noise=.10,scale=8)
material('Green_Awning',(.036,.18,.135),.74,noise=.10,scale=8)
material('Ochre_Awning',(.45,.25,.046),.74,noise=.10,scale=8)
material('Porcelain_Joint',(.23,.25,.24),.83)
material('Lobby_Stone',(.18,.20,.205),.49,noise=.1,scale=6)
material('Planter_Concrete',(.35,.37,.35),.87,noise=.2,scale=9)
material('Warm_Interior',(.33,.25,.16),.69)
material('Pale_Blind',(.42,.43,.40),.8)
# Use physically scaled porcelain joints and mineral variation, not a flat color.
def porcelain(mat):
    m=M[mat];n=m.node_tree.nodes;l=m.node_tree.links
    p=n.get('Principled BSDF');tex=n.new('ShaderNodeTexBrick')
    tex.inputs['Color1'].default_value=(.48,.50,.47,1)
    tex.inputs['Color2'].default_value=(.65,.66,.62,1)
    tex.inputs['Mortar'].default_value=(.23,.25,.24,1)
    tex.inputs['Scale'].default_value=1
    tex.inputs['Mortar Size'].default_value=.0015
    tex.inputs['Mortar Smooth'].default_value=.0006
    tex.inputs['Brick Width'].default_value=.075
    tex.inputs['Row Height'].default_value=.075
    tex.offset=0;tex.squash=1
    uv=n.new('ShaderNodeTexCoord');l.new(uv.outputs['UV'],tex.inputs['Vector'])
    l.new(tex.outputs['Color'],p.inputs['Base Color'])
    bump=n.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.008
    bump.inputs['Strength'].default_value=.28
    bump.invert=True;l.new(tex.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs['Normal'],p.inputs['Normal'])
porcelain('Tile_Ivory')
material('Shop_Glass',(.14,.21,.20),.12,.15)
m=M['Shop_Glass'];n=m.node_tree.nodes;l=m.node_tree.links
p=n.get('Principled BSDF');out=n.get('Material Output')
transparent=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader');mix.inputs[0].default_value=.68
l.new(p.outputs[0],mix.inputs[1]);l.new(transparent.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs['Surface'])
material('Glass_Door',(.18,.22,.21),.18,.23)
material('Dark_Wood',(.12,.069,.038),.69,noise=.25,scale=10)
material('Ceramic_Shop',(.50,.45,.36),.32)
material('Sign_Gold',(.78,.57,.23),.5,.3)
material('White_Plastic',(.65,.66,.62),.48)
material('AC_Fin',(.16,.18,.18),.5,.5)
font_path=os.environ.get('RUSH_CJK_FONT','/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
font=bpy.data.fonts.load(font_path) if os.path.isfile(font_path) else None
def label(B,txt,latin,x,y,z,size,mat='Sign_White'):
    c=bpy.data.curves.new('SignText','FONT');c.body=txt if font else latin
    if font:c.font=font
    c.size=size;c.align_x='CENTER';c.align_y='CENTER';c.extrude=.009;c.resolution_u=3
    o=bpy.data.objects.new('SignText',c);scene.collection.objects.link(o);o.location=(x,y,z);o.rotation_euler=(pi/2,0,0)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(dg);mesh=ev.to_mesh()
    B.add(mat,[tuple(o.matrix_world@v.co) for v in mesh.vertices],[tuple(f.vertices) for f in mesh.polygons])
    ev.to_mesh_clear();bpy.data.objects.remove(o,do_unlink=True);bpy.data.curves.remove(c)
# Three connected massings: tall rectangular west slab, curved east slab, glazed atrium.
# Design dimensions approximate, not measured.
material('CEC_Glass_A',(.09,.17,.24),.125,.64)
material('CEC_Glass_B',(.105,.185,.245),.155,.65)
material('CEC_Glass_C',(.12,.19,.23),.17,.61)
material('CEC_Spandrel',(.12,.14,.15),.34,.55)
material('CEC_Limestone',(.46,.46,.41),.75,noise=.17,scale=6)
material('CEC_Satin',(.32,.36,.38),.28,.72)
material('CEC_Blinds',(.29,.30,.28),.7)
material('CEC_Office_Lit',(.22,.22,.18),.4)
B=Batch('ZGC_DANLING_CEC_HERO')
def stadium(cx,cy,w,d,r,n=14):
    # Rounded corner on east of slab; west is square. CCW outline.
    out=[(cx-w/2,cy-d/2),(cx+w/2-r,cy-d/2)]
    for i in range(1,n+1):
        a=-pi/2+i*(pi/2)/n;out.append((cx+w/2-r+r*cos(a),cy-d/2+r+r*sin(a)))
    out.append((cx+w/2,cy+d/2-r))
    for i in range(1,n+1):
        a=i*(pi/2)/n;out.append((cx+w/2-r+r*cos(a),cy+d/2-r+r*sin(a)))
    out.append((cx-w/2,cy+d/2))
    return out
def ring(mat,poly,z0,z1,cap=False):
    n=len(poly);v=[(x,y,z) for z in (z0,z1) for x,y in poly]
    faces=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    if cap:faces+=[tuple(reversed(range(n))),tuple(range(n,n*2))]
    B.add(mat,v,faces)
def expand(poly,cx,cy,delta):
    # Offset towards centroid-normal; exact on main planar edges to avoid variable band depth.
    out=[]
    for i,(x,y) in enumerate(poly):
        a=Vector((x-poly[i-1][0],y-poly[i-1][1]));b=Vector((poly[(i+1)%len(poly)][0]-x,poly[(i+1)%len(poly)][1]-y))
        a.normalize();b.normalize();n=Vector((a.y,-a.x))+Vector((b.y,-b.x))
        n.normalize();fac=max(.6,n.dot(Vector((a.y,-a.x))))
        out.append((x+n.x*delta/fac,y+n.y*delta/fac))
    return out
def glass_panel(mat,p,q,z0,z1):
    x,y=p;u,v=q
    B.add(mat,[(x,y,z0),(u,v,z0),(u,v,z1),(x,y,z1)],[(0,1,2,3)])
def tower(poly,cx,cy,h,floors,base):
    ring('CEC_Spandrel',expand(poly,cx,cy,-.12),0,h,True)
    floor=(h-base-1.6)/floors;outer=expand(poly,cx,cy,.05);frames=expand(poly,cx,cy,.28)
    for j in range(floors):
        z=base+j*floor
        # Continuous horizontal silver fins accent the curved facade.
        ring('CEC_Satin',expand(poly,cx,cy,.43),z+.10,z+.23)
        ring('CEC_Spandrel',expand(poly,cx,cy,.18),z+.24,z+.59)
        ring('CEC_Satin',expand(poly,cx,cy,.31),z+floor-.23,z+floor-.10)
        for i,p in enumerate(outer):
            q=outer[(i+1)%len(outer)]
            a=Vector(p);b=Vector(q);d=b-a;L=d.length;N=max(1,math.ceil(L/1.75));direction=d.normalized();normal=Vector((direction.y,-direction.x))
            for k in range(N):
                u=a+d*(k/N);v=a+d*((k+1)/N);start=u+direction*.028;end=v-direction*.028
                mat=['CEC_Glass_A','CEC_Glass_A','CEC_Glass_B','CEC_Glass_C'][(j*3+i+k)%4]
                if (j*17+i*13+k)%91==0:mat='CEC_Office_Lit'
                glass_panel(mat,start,end,z+.6,z+floor-.28)
                wp=u+normal*.15
                # Narrow metal mullions oriented by the actual curtainwall edge.
                B.box('CEC_Satin',wp.x,wp.y,z+floor*.56,.065,.145,floor*.85,math.atan2(direction.y,direction.x))
                if (j*19+i*3+k)%43==0:
                    p1=start+normal*.012;p2=end+normal*.012;glass_panel('CEC_Blinds',p1,p2,z+floor-.91,z+floor-.29)
    ring('CEC_Limestone',expand(poly,cx,cy,.32),h-1.5,h+.28)
    ring('CEC_Satin',expand(poly,cx,cy,.48),h+.28,h+.45)
    # base glass with repeating vertical stone piers and tall double height lobby
    for i,p in enumerate(outer):
        q=outer[(i+1)%len(outer)];a=Vector(p);b=Vector(q);d=b-a;length=d.length;N=max(1,math.ceil(length/3.1));t=d.normalized();normal=Vector((t.y,-t.x))
        for k in range(N):
            u=a+d*k/N;v=a+d*(k+1)/N
            glass_panel('CEC_Glass_B',u+t*.11,v-t*.11,.35,base-.45)
            pos=u+normal*.18;B.box('CEC_Limestone',pos.x,pos.y,base/2,.22,.37,base,math.atan2(t.y,t.x))
    B.box('CEC_Limestone',cx,cy,h+1.35,10,9,2.1)
east=stadium(19,9,58,29,13.5)
tower(east,19,9,72,18,6.8)
# Twin taller straight slab slightly offset, slender vertical stone core.
west=[(-65,-7),(-22,-7),(-22,22),(-65,22)]
tower(west,-43.5,7.5,95,24,7.5)
for x in [-63.6,-23.4]:
    B.box('CEC_Limestone',x,7.5,48,2.35,30,96)
    for y in (-7.65,22.65):B.box('CEC_Satin',x,y,48,.16,.22,96)
B.box('CEC_Limestone',44,11,36.8,2.0,29.0,74)
# Transparent atrium: five beams and glazing, exposed slim trusses and independent canopies 
B.box('CEC_Limestone',-16.2,9,0.27,20,29,.54)
for i in range(7):
    X=-25+i*3.3
    B.rod('CEC_Satin',(X,-6.55,.35),(X,-6.55,11.9),.125,n=16)
    B.rod('CEC_Satin',(X,23,.35),(X,23,11.9),.125,n=16)
    B.rod('CEC_Satin',(X,-6.55,11.9),(X,23,11.9),.10,n=12)
    B.rod('CEC_Satin',(X,-6.55,11.95),(X+1.4,-3.65,12.12),.055,n=10)
for f in range(6):
    X=-25+f*3.3
    B.pane('Shop_Glass',(X+1.65,-6.6,3.25),(1,0,0),(0,0,1),3.18,5.8)
    B.pane('Shop_Glass',(X+1.65,-6.6,8.8),(1,0,0),(0,0,1),3.18,5.2)
    B.pane('Shop_Glass',(X+1.65,8.2,12.04),(1,0,0),(0,1,0),3.18,28.2)
B.box('CEC_Satin',-15.1,-6.65,6.0,20,.16,.20)
B.box('CEC_Satin',-15.1,-6.65,11.98,20,.24,.23)
# Recessed lobby interior furniture and structure visible behind atrium.
for i in range(4):
    X=-23+i*5.0
    B.box('Lobby_Stone',X,3,1.1,2.65,.66,1.65)
    B.box('Warm_Interior',X,3,1.98,2.8,.72,.13)
    B.box('Lamp_Diffuser',X,4.4,5.8,3.50,.13,.08)
    B.box('Wood',X,-2,.58,2.25,.75,.14)
    B.rod('CEC_Satin',(X,-2,.10),(X,-2,.58),.10,n=12)
# Main pedestrian forecourt steps, planting, curb, reflecting basin.
B.box('Paving',-11,-13,.08,106,12,.16)
for i in range(3):B.box('CEC_Limestone',-14,-9.7-i*.65,.25-i*.07,21,1.2,.14)
B.box('Stone_Gray',18,-13,.32,20,5.0,.64)
B.box('Glass_Cyan',18,-13,.65,19.45,4.45,.06)
for i in range(5):
    B.box('Planter_Concrete',-47+i*5.8,-16.8,.25,4.55,1.65,.5)
    B.box('Soil',-47+i*5.8,-16.8,.51,4.32,1.42,.045)
    for k in range(5):B.box('Leaf_'+str(k),-48.7+i*5.8+k*.8,-16.8,.83,.74,1.14,.62)
B.finish()
def texture_tiles(name,c1,c2,joint,scale):
    m=M[name];n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
    t=n.new('ShaderNodeTexBrick');t.offset=.5;t.inputs['Color1'].default_value=(*c1,1);t.inputs['Color2'].default_value=(*c2,1);t.inputs['Mortar'].default_value=(*joint,1);t.inputs['Scale'].default_value=scale;t.inputs['Mortar Size'].default_value=.006;t.inputs['Brick Width'].default_value=.45;t.inputs['Row Height'].default_value=.30
    co=n.new('ShaderNodeTexCoord');l.new(co.outputs['UV'],t.inputs['Vector']);l.new(t.outputs['Color'],p.inputs['Base Color']);b=n.new('ShaderNodeBump');b.invert=True;b.inputs['Distance'].default_value=.015;b.inputs['Strength'].default_value=.4;l.new(t.outputs['Fac'],b.inputs['Height']);l.new(b.outputs['Normal'],p.inputs['Normal'])
texture_tiles('Paving',(.22,.235,.23),(.33,.35,.34),(.11,.13,.13),1)
# Preview base excluded from export.
ground=Batch('PREVIEW_ground',True);ground.box('Paving',-8,-5,-.12,400,280,.18);ground.box('Asphalt',-8,-30,.00,400,16,.08)
for j in range(-180,181,15):ground.box('Marking_White',j,-30,.047,6.2,.15,.012)
ground.finish()
# Roadside trees with actual tapered branches and convex six-vertex leaves (preview only).
trees=Batch('PREVIEW_trees',True)
for x,y,h,sp in [(-55,-20,10,3.3),(-32,-20,8,2.7),(2,-20,9,3),(38,-20,10,3.1),(57,-17,9,2.9)]:
    trees.rod('Bark',(x,y,0),(x,y,h*.78),.21,.04,16)
    for i in range(16):
        a=2*pi*i/16+rng.uniform(-.22,.22);r=sp*rng.uniform(.3,.9);cx=x+r*cos(a);cy=y+r*sin(a);cz=h*rng.uniform(.57,.94);rad=sp*rng.uniform(.32,.62)
        trees.rod('Bark',(x,y,h*rng.uniform(.40,.68)),(cx,cy,cz),.04,.012,10)
        for j in range(165):
            u=rng.uniform(-1,1);a2=rng.uniform(0,2*pi);rr=rad*rng.random()**(1/3);rxy=rr*math.sqrt(max(0,1-u*u));p=Vector((cx+rxy*cos(a2),cy+rxy*sin(a2),cz+rr*u*.75))
            ang=rng.random()*2*pi;v=Vector((cos(ang),sin(ang),rng.uniform(-.65,.65))).normalized();w=Vector((-sin(ang),cos(ang),rng.uniform(-.65,.65))).normalized()
            L=rng.uniform(.08,.18);verts=[p-v*L,p-v*L*.38+w*L*.43,p+v*L*.45+w*L*.4,p+v*L,p+v*L*.45-w*L*.4,p-v*L*.38-w*L*.43,p+Vector((0,0,L*.11))]
            trees.add('Leaf_'+str(rng.randrange(5)),[tuple(k) for k in verts],[(i,(i+1)%6,6) for i in range(6)],True)
trees.finish()
# Sky includes cloud variation for curtainwall reflection.
w=bpy.data.worlds.new('CEC atmosphere');scene.world=w;w.use_nodes=True;n=w.node_tree.nodes;n.clear();l=w.node_tree.links
sky=n.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_elevation=math.radians(40);sky.sun_rotation=math.radians(225);sky.sun_disc=False
coord=n.new('ShaderNodeTexCoord');noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=8;noise.inputs['Detail'].default_value=4
l.new(coord.outputs['Normal'],noise.inputs['Vector'])
ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.53;ramp.color_ramp.elements[1].position=.72;l.new(noise.outputs['Fac'],ramp.inputs[0])
mix=n.new('ShaderNodeMixRGB');l.new(ramp.outputs[0],mix.inputs[0]);l.new(sky.outputs[0],mix.inputs[1]);mix.inputs[2].default_value=(2.9,3.0,3.2,1)
back=n.new('ShaderNodeBackground');back.inputs['Strength'].default_value=.38;l.new(mix.outputs[0],back.inputs[0]);out=n.new('ShaderNodeOutputWorld');l.new(back.outputs[0],out.inputs[0])
sun=bpy.data.lights.new('Sun','SUN');sun.energy=2.5;sun.angle=math.radians(1.1);sun.color=(1,.95,.84);so=bpy.data.objects.new('Sun',sun);scene.collection.objects.link(so);so.rotation_euler=(math.radians(28),math.radians(-32),math.radians(12))
cd=bpy.data.cameras.new('CEC_View');cam=bpy.data.objects.new('CEC_View',cd);scene.collection.objects.link(cam);cam.location=(15,-130,8);cam.rotation_euler=(Vector((-8,7,46))-cam.location).to_track_quat('-Z','Y').to_euler();cd.lens=27;scene.camera=cam
scene.cycles.samples=64;scene.cycles.use_denoising=False
bpy.ops.object.select_all(action='DESELECT');hero=[o for o in bpy.data.collections['ZGC_DANLING_CEC_HERO'].objects if o.type=='MESH']
for o in hero:o.select_set(True)
bpy.context.view_layer.objects.active=hero[0]
bpy.ops.export_scene.fbx(filepath=str(OUT/'ZGC_DANLING_CEC_HERO.fbx'),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,use_mesh_modifiers=True,add_leaf_bones=False,bake_anim=False)
bpy.ops.object.select_all(action='DESELECT');bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'cec_study.blend'),compress=True)
meta=dict(asset_id='ZGC_DANLING_CEC_HERO',reference=['https://www.dianzidasha.cn/','https://www.jinglou8.com/bjxzl/?610.html','https://m.caixin.com/m/2025-07-11/102340041.html'],status='non-surveyed Blender study; not UE',objects=len(hero),triangles=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in hero),units='metres',notes='Original independent hero including curved east, tall west and transparent atrium, approximate geometry; no reference photos/actual logos embedded.')
(OUT/'manifest.json').write_text(json.dumps(meta,indent=2))
scene.render.filepath=str(OUT/'cec_day.png');bpy.ops.render.render(write_still=True)
