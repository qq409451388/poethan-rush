"""Rush Zhongguancun art study: original game-relative geometry, visual reference only."""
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
plots=[]

def add(B,x,y,z,w,d,h):
    B.box('Stone_Light',x,y,z+h/2,w,d,h)
def strip(B,mat,x,y,z,span,thick,height,face,offset=0):
    if face in (0,1):B.box(mat,x+offset,y,z,span,thick,height)
    else:B.box(mat,x,y+offset,z,thick,span,height)
def facades(B,x,y,w,d,z,h,rows,bay,style):
    # Built as individual recessed spandrels and mullions. Front and back are not identical.
    ph=h/rows
    for f in range(4):
        horizontal=f in (0,1)
        sign=1 if f%2==0 else -1
        span=w if horizontal else d; dep=d if horizontal else w
        xx=x if horizontal else x+sign*(dep/2+.03)
        yy=y+sign*(dep/2+.03) if horizontal else y
        n=max(2,round(span/bay));pitch=span/n
        for j in range(rows):
            zz=z+(j+.5)*ph
            strip(B,style['ledge'],xx,yy,zz-ph/2+.13,span+.13,.34,.26,f)
            strip(B,style['sill'],xx,yy,zz+ph*.36,span+.03,.13,ph*.24,f)
            for i in range(n):
                offset=-span/2+(i+.5)*pitch
                glass=style['glass'][(i+j*3+f)%len(style['glass'])]
                if (i*13+j*7+f)%29==0:glass='Office_Lit'
                strip(B,'Curtain_Dark',xx,yy,zz-.13,pitch*.98,.075,ph*.69,f,offset)
                strip(B,glass,xx,yy,zz-.13,pitch*.92,.108,ph*.64,f,offset)
                strip(B,style['mullion'],xx,yy,zz-.11,.08,.24,ph*.79,f,offset-pitch*.48)
                if style.get('split',False):
                    strip(B,style['mullion'],xx,yy,zz-.13,.05,.21,ph*.66,f,offset+.05)
                    strip(B,style['mullion'],xx,yy,zz+.14,pitch*.92,.20,.07,f,offset)
                if style.get('blinds') and rng.random()<.10:
                    strip(B,'Pale_Blind',xx,yy,zz+.37,pitch*.8,.115,.29,f,offset)
    B.box(style['ledge'],x,y,z+h+.19,w+.45,d+.45,.38)
def rooftop(B,x,y,w,d,h):
    B.box('Stone_Light',x+w*.11,y,h+1.35,w*.35,d*.32,2.45)
    for i in range(5):
        B.box('Metal_Charcoal',x-w*.26+i*w*.09,y+d*.18,h+.46,1.4,1.3,.80)
        for j in range(5):B.box('Steel_Satin',x-w*.26+i*w*.09-.56+j*.27,y+d*.18,h+.88,.04,1.10,.055)
    for side in (-1,1):
        B.box('Steel_Satin',x,y+side*(d*.5-.25),h+.83,w-.4,.08,.13)
        for i in range(max(4,int(w/2.8))):
            B.box('Steel_Satin',x-w*.46+i*w*.92/(max(4,int(w/2.8))-1),y+side*(d*.5-.25),h+.55,.055,.055,.67)
def register(B,block,role,info):
    col=B.finish()
    col['block']=block;col['asset_role']=role
    plots.append(dict(asset_id=B.name,block=block,role=role,**info))
    return col
# Microsoft-inspired office twin: continuous glass bands with stone uprights at each end.
msstyle=dict(ledge='Steel_Satin',sill='Glass_Grey',mullion='Steel_Satin',glass=['Glass_Blue','Glass_Blue','Glass_Grey','Glass_Blue'],split=True,blinds=True)
def microsoft(x,y,w,d,h,code):
    B=Batch(code);floors=round((h-7)/3.55);front=y-d/2
    B.box('Lobby_Stone',x,y,3.45,w,d,6.9)
    B.box('Glass_Blue',x,y,7+(h-7)/2,w-.5,d-.35,h-7)
    facades(B,x,y,w-.5,d-.35,7,h-7,floors,2.04,msstyle)
    for t in (-1,1):
        X=x+t*(w/2-2.15)
        B.box('Stone_Light',X,y,h/2+1.35,3.9,d+.45,h+2.7)
        for k in range(4):
            B.box('Steel_Satin',X-1.5+k,front-.35,h/2+1.4,.12,.22,h+2.8)
            B.box('Steel_Satin',X-1.5+k,y+d/2+.35,h/2+1.4,.12,.22,h+2.8)
        B.box('Stone_Light',X,y,h+2.9,4.2,d+.75,.45)
    # Recessed entrance, stone piers, canopy with steel struts and broad glazing.
    B.box('Curtain_Dark',x,front-.10,3.4,w-9,.16,5.7)
    for i in range(round((w-9)/2.2)):
        X=x-(w-9)/2+(i+.5)*(w-9)/round((w-9)/2.2)
        B.box('Glass_Grey',X,front-.24,3.45,1.95,.12,5.4)
        B.box('Steel_Satin',X-.99,front-.38,3.45,.075,.27,5.6)
    B.box('Steel_Satin',x,front-2.0,5.98,w*.54,4.0,.24)
    for t in (-1,1):B.rod('Steel_Satin',(x+t*w*.23,front-3.8,5.8),(x+t*w*.17,front-.1,8.2),.075)
    for i in range(3): B.box('Stone_Light',x,front-.48-i*.38,.23-i*.065,w*.56,1.06,.14)
    B.box('Lobby_Stone',x,front+3.3,1.2,5.2,.5,1.9)
    rooftop(B,x,y,w,d,h)
    register(B,'Danling','hero',dict(reference='Microsoft twin architecture study',approx_size_m=[w,d,h],x=x,y=y))
microsoft(-27,37,49,25,66,'ZGC_DANLING_MS_WEST')
microsoft(33,40,43,28,72,'ZGC_DANLING_MS_EAST')
# Terraced office tower across the street, with alternating glazed bands and deep garden cutbacks.
B=Batch('ZGC_DANLING_SOHO_STUDY')
x,y=71,-39
st=dict(ledge='Steel_Satin',sill='Glass_Grey',mullion='Steel_Satin',glass=['Glass_Cyan','Glass_Blue','Glass_Grey'],split=True)
for dx,w,z,h in [(-9,40,0,13),(0,33,13,21),(6,25,34,17)]:
    B.box('Curtain_Dark',x+dx,y,z+h/2,w,25,h)
    facades(B,x+dx,y,w,25,z,h,round(h/3.5),2.25,st)
    for i in range(8):
        X=x+dx-w/2+1.5+i*(w-3)/7
        B.box('Planter_Concrete',X,y+11.5,z+h+.35,2.4,1.65,.65)
        B.box('Leaf_'+str(i%5),X,y+11.5,z+h+.82,2.1,1.42,.4)
rooftop(B,x+6,y,25,25,51)
register(B,'Danling','hero',dict(reference='Danling SOHO inspired terraced massing',approx_size_m=[40,25,51],x=x,y=y))
# Finance centre: bronze/grey vertical fins on a broader slab and retaining a low commercial base.
B=Batch('ZGC_DANLING_FINANCE_STUDY');x,y=-24,-43;w,d,h=64,29,55
B.box('Lobby_Stone',x,y,3.5,w,d,7)
B.box('Curtain_Dark',x,y,31,w-7,d-3,48)
st=dict(ledge='Steel_Satin',sill='Glass_Grey',mullion='Bronze',glass=['Glass_Grey','Glass_Blue','Glass_Cyan'],split=False)
facades(B,x,y,w-7,d-3,7,48,13,2.9,st)
for i in range(20):
    X=x-(w-7)*.465+i*(w-7)*.93/19
    B.box('Bronze',X,y+(d-3)/2+.36,31,.20,.63,48)
for i in range(12):
    X=x-w/2+2.6+i*(w-5.2)/11
    B.box('Glass_Grey',X,y+d/2+.10,3.1,4.45,.18,5.2)
    B.box('Stone_Light',X-2.33,y+d/2+.22,3.1,.36,.69,6.2)
B.box('Steel_Satin',x,y+d/2+1.0,6.4,w,2,.22)
rooftop(B,x,y,w-7,d-3,h)
register(B,'Danling','hero',dict(reference='Local finance office massing study, facade not surveyed',approx_size_m=[w,d,h],x=x,y=y))
# Era network building: old pale tiled slab, horizontal ribbon windows, lower wing and stepped rear mass.
B=Batch('ZGC_HAIDIAN_ERA_NETWORK_STUDY');origin=330
def era_slab(x,y,w,d,z,h,rows):
    B.box('Tile_Ivory',x,y,z+h/2,w-.60,d-.60,h)
    # Physically separate, thin horizontal sill, tile joints and broad recessed panes.
    st=dict(ledge='Tile_Ivory',sill='Tile_Ivory',mullion='Tile_Gray',glass=['Glass_Cyan','Glass_Grey','Glass_Cyan','Glass_Blue'],split=True,blinds=True)
    facades(B,x,y,w,d,z,h,rows,3.35,st)
    for face in (-1,1):
        for zz in [z+i*.6 for i in range(1,int(h/.6))]:
            # tile joints limited to actual sill zone, not laid over the glass
            p=(zz-z)%(h/rows)
            if p < .26 or p > h/rows*.86:
                B.box('Porcelain_Joint',x,y+face*(d/2+.06),zz,w,.035,.014)
        for i in range(3):
            X=x-w*.35+i*w*.25
            B.box('Tile_Ivory',X,y+face*(d/2+.21),z+h/2,.70,.47,h)
    B.box('Tile_Gray',x,y,z+h+.22,w+.28,d+.28,.44)
era_slab(origin-20,39,52,24,5.6,26,7)
era_slab(origin+30,37,42,22,5.6,19,5)
era_slab(origin-26,61,36,18,5.6,34,9)
# Recess the shop floor from the public facade; deep internal walls and individual bays.
B.box('Tile_Ivory',origin+1,42.5,2.8,96,16,5.6)
B.box('Tile_Ivory',origin+1,27.6,5.30,96,5.6,.56)
B.box('Stone_Gray',origin+1,27.8,.13,96,5.5,.26)
names=[('小馆','BISTRO'),('面食','NOODLES'),('咖啡','COFFEE'),('便利店','MARKET'),('社区餐厅','DINER'),('打印复印','PRINT'),('烧饼','BAKERY'),('茶饮','TEA'),('家常菜','KITCHEN'),('鲜花','FLOWERS'),('书屋','BOOKS'),('小吃','SNACKS'),('便利店','MARKET'),('早餐','BREAKFAST'),('面包房','BREAD'),('水果','FRUIT')]
# A variety of independently constructed ground-floor restaurant/shop bays.
for i in range(16):
    X=origin-44+i*5.7;front=25.35
    B.box('Interior_Dark',X,front+3.4,2.2,5.15,.18,4.25)
    B.box('Warm_Interior',X-2.65,front+1.8,2.4,.17,3.8,4.6)
    B.box('Warm_Interior',X,front+1.7,3.62,5.2,3.7,.11)
    B.pane('Shop_Glass',(X,front-.02,1.80),(1,0,0),(0,0,1),4.9,3.15)
    for j in range(3):
        Z=.70+j*.55
        B.box('Dark_Wood',X,front+2.9,Z,4.6,.61,.11)
        for k in range(8):
            if rng.random()<.82:B.box('Ceramic_Shop' if (i+j+k)%3 else 'Sign_White',X-1.9+k*.53,front+2.7,Z+.18,rng.uniform(.20,.42),.29,rng.uniform(.22,.36))
    if i%3==0:
        B.box('Dark_Wood',X+1.2,front+1.35,.49,1.8,.76,.08)
        for dx in (-.75,.75):B.box('Metal_Charcoal',X+1.2+dx,front+1.35,.28,.075,.72,.45)
    elif i%3==1:
        B.box('Ceramic_Shop',X-1.2,front+1.4,.77,1.8,.74,1.2)
    else:
        for k in range(4):
            B.box('Wood',X-1.5+k*.86,front+1.45,.66,.65,.70,.08)
            B.rod('Metal_Charcoal',(X-1.5+k*.86,front+1.45,.15),(X-1.5+k*.86,front+1.45,.65),.055,n=10)
    B.box('Lamp_Diffuser',X,front+.9,3.50,3.8,.11,.035)
    for j in range(3):
        B.box('Metal_Charcoal',X-1.55+j*1.55,front-.28,1.78,.09,.22,3.25)
    B.box('Stone_Light',X-2.69,front-.25,2.45,.29,.50,4.6)
    color=['Red_Awning','Green_Awning','Ochre_Awning','Lobby_Stone','Red_Awning'][i%5]
    B.box(color,X,front-.36,4.52,5.18,.38,.8)
    # distinct sign shapes without replicating actual tenants or their logos
    label(B,names[i][0],names[i][1],X,front-.57,4.52,.40,'Sign_White')
    if i%3!=1:
        B.box(color,X,front-1.0,3.75,5.16,1.7,.12)
        B.box('Metal_Charcoal',X,front-1.82,3.65,5.16,.10,.20)
    if i%5==0:
        B.box('Red_Awning',X+2.0,front-.80,2.6,.39,.34,1.60)
    if i%3==2:
        B.box('Metal_Charcoal',X+1.14,front-.34,1.3,.045,.22,.78)
    if i%4==0:
        B.box('Wood',X+1.58,front-1.15,.54,.92,.53,.06)
        for dx in (-.38,.38):B.box('Metal_Charcoal',X+1.58+dx,front-1.15,.30,.06,.46,.50)
# AC condenser assemblies, vents, cable run and projected drainage pipes, staggered.
for x,y,w,d,z,h,n in [(origin-20,39,52,24,5.6,26,7),(origin+30,37,42,22,5.6,19,5)]:
    front=y-d/2
    for row in range(n):
        zz=z+row*h/n+.43
        for k in range(2,round(w/4),3):
            if (row+k)%3==2:continue
            X=x-w/2+k*4
            B.box('White_Plastic',X,front-.39,zz,.86,.52,.58)
            B.box('AC_Fin',X,front-.68,zz,.62,.04,.39)
            for f in range(7):B.box('White_Plastic',X,front-.71,zz-.17+f*.054,.66,.027,.012)
            B.rod('Metal_Charcoal',(X+.37,front-.34,zz-.24),(X+.61,front-.12,zz-.40),.032,n=8)
    for k in (-1,1):
        X=x+k*(w/2-1.05)
        B.rod('Tile_Gray',(X,front-.3,.28),(X,front-.3,z+h),.05,n=12)
rooftop(B,origin-20,39,52,24,31.6)
rooftop(B,origin+30,37,42,22,24.6)
# Generic roof sign frame; no actual company name copied into public asset.
B.box('Metal_Charcoal',origin-24,26.8,32.3,16,.4,1.0)
B.box('Red_Awning',origin-24,26.55,32.3,15.5,.12,.8)
label(B,'科技商务中心','TECH OFFICES',origin-24,26.46,32.3,.52,'Sign_White')
register(B,'HaidianSouth','hero',dict(reference='Era Network Building white-tile office study',approx_size_m=[96,42,40],x=origin,y=38))
# Contextual buildings are individually shaped but unnamed until field reference survey.
def context(code,x,y,w,d,h,style):
    B=Batch(code)
    B.box(style['sill'],x,y,h/2,w,d,h)
    facades(B,x,y,w,d,3,h-3,round((h-3)/3.5),3.4,style)
    rooftop(B,x,y,w,d,h)
    register(B,'Danling' if x<170 else 'HaidianSouth','context',dict(reference='Original neighborhood filler; not identified building',approx_size_m=[w,d,h],x=x,y=y))
for v in [('ZGC_DANLING_CONTEXT_W',-92,40,38,25,28,dict(ledge='Stone_Gray',sill='Stone_Light',mullion='Metal_Charcoal',glass=['Glass_Grey','Glass_Grey','Glass_Cyan'],split=False)),('ZGC_DANLING_CONTEXT_E',97,43,44,32,42,msstyle),('ZGC_HAIDIAN_CONTEXT_OPP_W',280,-40,43,28,34,st),('ZGC_HAIDIAN_CONTEXT_OPP_E',344,-39,48,28,28,dict(ledge='Stone_Gray',sill='Brick_Russet',mullion='Metal_Charcoal',glass=['Glass_Grey','Glass_Grey','Glass_Blue'],split=True)),('ZGC_HAIDIAN_CONTEXT_E',405,37,39,25,38,dict(ledge='Stone_Gray',sill='Sandstone',mullion='Bronze',glass=['Glass_Grey','Glass_Grey','Glass_Cyan'],split=False)),('ZGC_HAIDIAN_CONTEXT_OPP_FAR',405,-46,43,29,48,st),('ZGC_HAIDIAN_CONTEXT_REAR',365,79,34,24,57,msstyle)]:context(*v)
# Road and pavements are visual comparators only. No collision or playable course is provided here.
street=Batch('PREVIEW_road_and_layout',True)
for o in (0,330):
    street.box('Asphalt',o,0,-.18,260,19,.36)
    street.box('Paving',o,0,-.19,275,200,.24)
    for side in (-1,1):
        street.box('Paving',o,side*19,.02,260,19,.13)
        street.box('Stone_Light',o,side*9.65,.10,260,.32,.20)
        street.box('Marking_White',o,side*9.19,.006,260,.14,.013)
        for i in range(-120,125,13):
            street.box('Marking_White',o+i,side*4.65,.006,6.0,.13,.013)
        for i in range(-100,102,4):
            street.box('Porcelain_Joint',o+i,side*20,.088,.018,18,.009)
        for i in range(-110,112,27):
            street.box('Asphalt_Repair',o+i,side*rng.uniform(1,7),.007,rng.uniform(1,3),rng.uniform(.8,2),.015)
    for yy in [-.20,.20]:street.box('Marking_Yellow',o,yy,.007,260,.13,.015)
    for i in range(12):street.box('Marking_White',o-94,-8.4+i*1.5,.008,4.5,.63,.015)
street.finish()
props=Batch('ZGC_STREET_FURNITURE');lamp_positions=[]
for o in (0,330):
    for side in (-1,1):
        for x0 in range(-111,112,32):
            X=o+x0;y=side*11.35
            props.rod('Metal_Charcoal',(X,y,.1),(X,y,8),.125,.055,18)
            props.rod('Metal_Charcoal',(X,y,7.9),(X+.8,y-side*1.7,8.36),.055,.035,16)
            props.box('Metal_Charcoal',X+.8,y-side*1.8,8.36,.7,.35,.15)
            props.box('Lamp_Diffuser',X+.8,y-side*1.8,8.27,.5,.24,.035)
            lamp_positions.append((X+.8,y-side*1.8,8.18))
        for x0 in (-76,-13,63,106):
            X=o+x0;y=side*13.6
            props.box('Planter_Concrete',X,y,.30,5,1.55,.60)
            props.box('Soil',X,y,.62,4.75,1.30,.052)
            for j in range(7):props.box('Leaf_'+str(j%5),X-1.9+j*.63,y,.78,.58,.9,.33)
        for x0 in (-68,27,93):
            X=o+x0;y=side*17.6
            props.box('Wood',X,y,.57,2.2,.55,.10)
            for k in (-1,1):props.box('Metal_Charcoal',X+k*.82,y,.32,.075,.48,.53)
            props.box('Metal_Charcoal',X+1.7,y,.55,.45,.43,1.02)
props.finish()
# Lightweight branch/leaf asset, not a block or opaque sphere foliage.
trees=Batch('ZGC_TREES')
def tree(x,y,h,spread):
    trees.rod('Bark',(x,y,.09),(x,y,h*.71),.19*h/8,.065,14)
    for i in range(12):
        a=2*pi*i/12+rng.uniform(-.2,.2);r=spread*rng.uniform(.30,.75)
        cx=x+r*cos(a);cy=y+r*sin(a);cz=h*rng.uniform(.53,.96);rad=spread*rng.uniform(.4,.65)
        trees.rod('Bark',(x,y,h*.32+rng.random()*h*.18),(cx,cy,cz),.048,.015,8)
        for j in range(145):
            u=rng.uniform(-1,1);a2=rng.uniform(0,2*pi);rr=rad*rng.random()**(1/3);rxy=rr*math.sqrt(max(0,1-u*u))
            p=Vector((cx+rxy*cos(a2),cy+rxy*sin(a2),cz+rr*u*.76));size=rng.uniform(.09,.20);ang=rng.random()*2*pi
            uu=Vector((cos(ang),sin(ang),rng.uniform(-.6,.6))).normalized();vv=Vector((-sin(ang),cos(ang),rng.uniform(-.6,.6))).normalized()
            trees.pane('Leaf_'+str(rng.randrange(5)),p,uu,vv,size*2.2,size*1.2)
for o in (0,330):
    for side in (-1,1):
        for x in range(-118,120,22):
            tree(o+x+rng.uniform(-1.6,1.6),side*(14.3+rng.uniform(-.4,.4)),rng.uniform(6.1,9.5),rng.uniform(1.7,2.8))
trees.finish()
# Camera and lighting; only lighting/day state changes between renders.
preview_coll=bpy.data.collections.new('PREVIEW_lighting_camera');scene.collection.children.link(preview_coll)
def light(name,kind,loc,energy,color,size=1,rot=None):
    d=bpy.data.lights.new(name,kind);d.energy=energy;d.color=color
    if kind=='SUN':d.angle=size
    elif kind=='AREA':d.size=size
    else:d.shadow_soft_size=size
    o=bpy.data.objects.new(name,d);preview_coll.objects.link(o);o.location=loc
    if rot:o.rotation_euler=rot
    return o
sun=light('Sun','SUN',(0,0,80),2.3,(1,.91,.79),math.radians(1.0),(math.radians(35),math.radians(-34),math.radians(10)))
lamps=[light(f'Lamp_{i:02}','POINT',p,0,(1,.77,.50),.24) for i,p in enumerate(lamp_positions)]
world=bpy.data.worlds.new('Daylight atmosphere');scene.world=world;world.use_nodes=True
wn=world.node_tree.nodes;wn.clear();sky=wn.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_elevation=math.radians(36);sky.sun_rotation=math.radians(238)
sky.sun_disc=False;sky.air_density=1.0;sky.dust_density=.85;sky.ozone_density=1
back=wn.new('ShaderNodeBackground');back.inputs['Strength'].default_value=.31;world.node_tree.links.new(sky.outputs[0],back.inputs[0]);out=wn.new('ShaderNodeOutputWorld');world.node_tree.links.new(back.outputs[0],out.inputs[0])
def camera(name,loc,target,lens):
    d=bpy.data.cameras.new(name);d.lens=lens;d.clip_end=900
    o=bpy.data.objects.new(name,d);preview_coll.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o
camera('Danling_Street',(-102,-2.6,2.7),(22,20,25),25)
camera('Microsoft_Facade',(-50,-12,6),(9,39,32),22)
camera('Era_Facade',(255,-6.5,4.5),(331,35,17),25)
camera('Haidian_Street',(240,-4,2.6),(380,12,12),28)
camera('Danling_Overview',(-112,-100,105),(0,3,28),35)
scene.camera=bpy.data.objects['Danling_Street']
scene.cycles.samples=64
scene.cycles.use_denoising=False
bpy.ops.object.select_all(action='DESELECT')
export=[o for o in scene.objects if o.type=='MESH' and not o.get('preview_only')]
for o in export:o.select_set(True)
bpy.context.view_layer.objects.active=export[0]
bpy.ops.export_scene.fbx(filepath=str(OUT/'zhongguancun_study.fbx'),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,use_mesh_modifiers=True,add_leaf_bones=False,bake_anim=False)
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'zhongguancun_study.blend'),compress=True)
manifest=dict(status='art_study_not_release',base='0.1.14+D08.P08.G06.A05',units='metres',layout='two separate non-surveyed visual study blocks; game route alignment not established',plots=plots,materials=list(M),mesh_objects=len(export),vertices=sum(len(o.data.vertices) for o in export),polygons=sum(len(o.data.polygons) for o in export),triangles=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in export),preview_road_excluded=True,weather='Exposure corner RGB preliminary; Blender procedural material nodes require baking or UE recreation; UE weather adaptation unverified',references=['https://news.microsoft.com/zh-cn/home/%E5%BE%AE%E8%BD%AF%E4%B8%AD%E5%9B%BD%E4%BB%8B%E7%BB%8D/','https://www.jinglou8.com/bjxzl/?74.html','https://www.bjdlsoho.cn/','https://news.ifeng.com/c/7zvPf8pHO9k'],asset_provenance='Original geometry and procedural colors; visual references only, no downloaded photos, brands, map or meshes embedded.')
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
print('ZGC_DONE',json.dumps(manifest),flush=True)
