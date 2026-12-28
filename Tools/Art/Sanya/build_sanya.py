"""Original tropical coastal art study, existing Sanya game chainage 2500–4280m.
Sanya Bay inspired, not surveyed; no changes to driving physics. Blender headless.
CC0 material textures are locked and fetched separately; all models authored here.
"""
import bpy,sys,math,random,csv,json,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.kdtree import KDTree
from mathutils import noise
from math import sin,cos,pi
OUT=Path(sys.argv[sys.argv.index('--')+1]).resolve();OUT.mkdir(parents=True,exist_ok=True)
BASE=Path(__file__).resolve().parent;TEXTURES=BASE/'textures'
route=list(csv.DictReader((BASE/'route/sanya.csv').open()))
for row in route:
    for k in row:row[k]=float(row[k])
START,END=2500,4280
org=Vector((route[START]['x_m'],route[START]['y_m'],route[START]['z_m']))
def frame(s):
    s=max(0,min(len(route)-1,float(s)));i=min(len(route)-2,int(s));t=s-i
    a,b=route[i],route[i+1]
    v=Vector(tuple(a[k]+(b[k]-a[k])*t for k in ('x_m','y_m','z_m')))-org
    h=a['heading_rad']+(b['heading_rad']-a['heading_rad'])*t
    return v,h
def at(s,side=0,z=0):
    p,h=frame(s);p+=Vector((-sin(h)*side,cos(h)*side,z));return p
def shore(s):
    # Broad, naturally varying dry beach, original design (not a real shoreline).
    return -41.+5.0*sin(s*.0081)+3.2*sin(s*.025+.8)
WATER=-1.52
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1.
scene.render.engine='CYCLES';scene.cycles.samples=48;scene.cycles.use_denoising=False
scene.render.threads_mode='FIXED';scene.render.threads=8
scene.render.resolution_x=1280;scene.render.resolution_y=720;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
def coll(name):
    c=bpy.data.collections.new(name);scene.collection.children.link(c);return c
C_ROAD=coll('SY_Road')
C_LAND=coll('SY_LandBeach')
C_WATER=coll('SY_OceanSurf')
C_TROPICAL=coll('SY_PalmInstances')
C_PROTO=coll('SY_PalmPrototypes')
C_PROPS=coll('SY_Promenade')
C_HEROS=coll('SY_HeroBuildings')
C_LANDMARK=coll('SY_Landmarks')
C_FAR=coll('SY_FarEnvironment')
C_PREVIEW=coll('SY_Preview_Lighting')
lock=json.loads((TEXTURES/'texture_lock.json').read_text())
files={(x['asset'],x['slot']):TEXTURES/x['file'] for x in lock}
imgs={}
def image(asset,slot,noncolor=False):
    k=(asset,slot,noncolor)
    if k not in imgs:
        p=files[(asset,slot)]
        im=bpy.data.images.load(str(p),check_existing=True)
        if noncolor:im.colorspace_settings.name='Non-Color'
        im.pack();imgs[k]=im
    return imgs[k]
def make_mat(name,base,rough=.65,metal=0.):
    m=bpy.data.materials.new(name);m.diffuse_color=(*base,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*base,1)
    p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    return m,p
def mathnode(n,l,op,a,b=None):
    x=n.new('ShaderNodeMath');x.operation=op
    if hasattr(a,'node'):l.new(a,x.inputs[0])
    else:x.inputs[0].default_value=a
    if b is not None:
        if hasattr(b,'node'):l.new(b,x.inputs[1])
        else:x.inputs[1].default_value=b
    return x.outputs[0]
def vecscale(n,l,vec,scale):
    x=n.new('ShaderNodeVectorMath');x.operation='SCALE';x.inputs['Scale'].default_value=scale;l.new(vec,x.inputs[0]);return x.outputs[0]
def tex(n,l,asset,slot,vector,box=False,noncolor=False):
    x=n.new('ShaderNodeTexImage');x.image=image(asset,slot,noncolor)
    if box:x.projection='BOX';x.projection_blend=.22
    l.new(vector,x.inputs['Vector']);return x.outputs['Color']
def rgbmix(n,l,f,a,b,mode='MIX'):
    x=n.new('ShaderNodeMixRGB');x.blend_type=mode
    for socket,val in zip(x.inputs,(f,a,b)):
        if hasattr(val,'node'):l.new(val,socket)
        else:socket.default_value=val
    return x.outputs[0]
def noiseval(n,l,vec,scale,detail=3.):
    x=n.new('ShaderNodeTexNoise');x.inputs['Scale'].default_value=scale;x.inputs['Detail'].default_value=detail;l.new(vec,x.inputs['Vector']);return x.outputs['Fac']
def ramp(n,l,source,lo,hi):
    x=n.new('ShaderNodeMapRange');x.clamp=True;x.inputs['From Min'].default_value=lo;x.inputs['From Max'].default_value=hi;l.new(source,x.inputs['Value']);return x.outputs[0]
def weather(m,p,color,rough,coord,road=False,can_snow=True):
    n,l=m.node_tree.nodes,m.node_tree.links
    wet=n.new('ShaderNodeValue');wet.name='Wetness';wet.outputs[0].default_value=0.
    snow=n.new('ShaderNodeValue');snow.name='SnowAmount';snow.outputs[0].default_value=0.
    wetcol=rgbmix(n,l,1.,color,(.54,.58,.61,1),'MULTIPLY')
    col=rgbmix(n,l,wet.outputs[0],color,wetcol)
    wetrough=mathnode(n,l,'ADD',mathnode(n,l,'MULTIPLY',rough,.55),.06)
    # Wet roughness retains detail, with only some puddled regions on road.
    if road:
        patch=ramp(n,l,noiseval(n,l,coord,.17),.42,.68)
        wetrough=mathnode(n,l,'ADD',mathnode(n,l,'MULTIPLY',patch,-.16),.28)
    mixr=n.new('ShaderNodeMixRGB');l.new(wet.outputs[0],mixr.inputs[0])
    if hasattr(rough,'node'):l.new(rough,mixr.inputs[1])
    else:mixr.inputs[1].default_value=(rough,rough,rough,1)
    l.new(wetrough,mixr.inputs[2])
    if can_snow:
        geo=n.new('ShaderNodeNewGeometry');sep=n.new('ShaderNodeSeparateXYZ');l.new(geo.outputs['Normal'],sep.inputs[0])
        upward=ramp(n,l,sep.outputs['Z'],.34,.89)
        patch=ramp(n,l,noiseval(n,l,coord,.16),.29,.70)
        sf=mathnode(n,l,'MULTIPLY',mathnode(n,l,'MULTIPLY',upward,patch),snow.outputs[0])
        if road:
            uv=n.new('ShaderNodeTexCoord');s=n.new('ShaderNodeSeparateXYZ');l.new(uv.outputs['UV'],s.inputs[0])
            edge=ramp(n,l,mathnode(n,l,'ABSOLUTE',s.outputs['X']),1.65,3.0)
            sf=mathnode(n,l,'MULTIPLY',sf,mathnode(n,l,'ADD',.23,mathnode(n,l,'MULTIPLY',edge,.77)))
        col=rgbmix(n,l,sf,col,(.84,.88,.91,1))
        roughout=rgbmix(n,l,sf,mixr.outputs[0],(.79,.79,.79,1))
    else:roughout=mixr.outputs[0]
    l.new(col,p.inputs['Base Color']);l.new(roughout,p.inputs['Roughness'])
def pbr_mat(name,asset,tile,box=True,road=False):
    m,p=make_mat(name,(.35,.35,.31),.8);n,l=m.node_tree.nodes,m.node_tree.links
    uv=n.new('ShaderNodeTexCoord');coord=uv.outputs['Object'];v=vecscale(n,l,coord,1./tile) if box else uv.outputs['UV']
    c=tex(n,l,asset,'Diffuse',v,box);arm=tex(n,l,asset,'arm',v,box,True)
    sep=n.new('ShaderNodeSeparateColor');sep.mode='RGB';l.new(arm,sep.inputs[0])
    if not box:
        norm=tex(n,l,asset,'nor_gl',v,False,True);nm=n.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.45;l.new(norm,nm.inputs['Color']);l.new(nm.outputs[0],p.inputs['Normal'])
    else:
        bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.35;bump.inputs['Distance'].default_value=.085
        l.new(c,bump.inputs['Height']);l.new(bump.outputs['Normal'],p.inputs['Normal'])
    weather(m,p,c,sep.outputs['Green'],coord,road=road)
    return m
road,p=make_mat('SY_Asphalt_CC0',(.085,.09,.09),.87)
rn,rl=road.node_tree.nodes,road.node_tree.links
co=rn.new('ShaderNodeTexCoord');uv=co.outputs['UV'];obj=co.outputs['Object']
clean=tex(rn,rl,'clean_asphalt','Diffuse',uv)
worn=tex(rn,rl,'asphalt_02','Diffuse',vecscale(rn,rl,uv,.67))
patch=ramp(rn,rl,noiseval(rn,rl,obj,.057),.60,.86)
patch=mathnode(rn,rl,'MULTIPLY',patch,.36)
color=rgbmix(rn,rl,patch,clean,worn)
color=rgbmix(rn,rl,ramp(rn,rl,noiseval(rn,rl,obj,.09),.19,.77),color,(.53,.55,.57,1),'MULTIPLY')
arm=tex(rn,rl,'clean_asphalt','arm',uv,False,True)
sep=rn.new('ShaderNodeSeparateColor');sep.mode='RGB';rl.new(arm,sep.inputs[0])
nm=rn.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.62;rl.new(tex(rn,rl,'clean_asphalt','nor_gl',uv,False,True),nm.inputs['Color']);rl.new(nm.outputs[0],p.inputs['Normal'])
weather(road,p,color,sep.outputs['Green'],obj,road=True)
def mesh_obj(name,V,F,mat,collection,UV=None,indices=None,smooth_shading=False):
    me=bpy.data.meshes.new(name);me.from_pydata(V,[],F);me.update()
    o=bpy.data.objects.new(name,me);collection.objects.link(o)
    mats=mat if isinstance(mat,list) else [mat]
    for m in mats:me.materials.append(m)
    for p in me.polygons:
        p.use_smooth=smooth_shading
        if indices is not None:p.material_index=indices[p.index]
    uv=me.uv_layers.new(name='UV0');me.color_attributes.new(name='Exposure',type='FLOAT_COLOR',domain='CORNER')
    uv=me.uv_layers['UV0'];ex=me.color_attributes['Exposure']
    for p in me.polygons:
        normal=p.normal;up=max(0.,normal.z)
        for li in p.loop_indices:
            vi=me.loops[li].vertex_index
            point=me.vertices[vi].co
            uv.data[li].uv=UV[vi] if UV else (point.x*.25,point.y*.25)
            ex.data[li].color=(up,max(0.,.35+up*.65),max(0.,min(1.,point.z/150.)),1.)
    return o
class Batch:
    def __init__(self,name,mat):
        self.name=name;self.mat=mat;self.v=[];self.f=[];self.uv=[]
    def add(self,v,f,uv=None):
        j=len(self.v);self.v.extend([tuple(x) for x in v]);self.f.extend([tuple(j+k for k in x) for x in f])
        self.uv.extend(uv if uv is not None else [(float(x[0])*.25,float(x[1])*.25) for x in v])
    def cube(self,center,size,yaw=0.):
        c=Vector(center);x=Vector((cos(yaw)*size[0]/2,sin(yaw)*size[0]/2,0));y=Vector((-sin(yaw)*size[1]/2,cos(yaw)*size[1]/2,0));z=Vector((0,0,size[2]/2))
        self.add([c-x-y-z,c+x-y-z,c+x+y-z,c-x+y-z,c-x-y+z,c+x-y+z,c+x+y+z,c-x+y+z],
            [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    def tube(self,A,B,ra,rb,nside=8):
        A,B=Vector(A),Vector(B);D=B-A
        if D.length<1e-4:return
        w=D.normalized();v=w.cross(Vector((0,1,0)))
        if v.length<.05:v=w.cross(Vector((1,0,0)))
        v.normalize();u=w.cross(v)
        verts=[];uv=[]
        for p,r,h in ((A,ra,0),(B,rb,D.length)):
            for j in range(nside+1):
                k=j%nside;ang=k*2*pi/nside;verts.append(p+r*(cos(ang)*v+sin(ang)*u));uv.append((j/nside,h*.45))
        N=nside+1
        self.add(verts,[(j,j+1,j+1+N,j+N) for j in range(nside)],uv)
    def pane(self,A,B,width,angle,uvbox):
        A,B=Vector(A),Vector(B);axis=B-A
        if axis.length<1e-5:return
        w=axis.normalized();u=w.cross(Vector((0,0,1)))
        if u.length<.05:u=w.cross(Vector((0,1,0)))
        u.normalize();v=w.cross(u);u=(u*cos(angle)+v*sin(angle))*width/2
        x0,y0,x1,y1=uvbox
        self.add([A-u,A+u,B+u,B-u],[(0,1,2,3)],[(x0,y0),(x1,y0),(x1,y1),(x0,y1)])
    def finish(self,col,smooth=False):
        if not self.f:return None
        return mesh_obj(self.name,self.v,self.f,self.mat,col,self.uv,smooth_shading=smooth)
sand=pbr_mat('SY_DrySand_CC0','coast_sand_02',2.8,True)
dampsand=pbr_mat('SY_WetSand_CC0','damp_sand',2.4,True)
land,p=make_mat('SY_LushGround_CC0',(.10,.24,.07),.9)
n,l=land.node_tree.nodes,land.node_tree.links;co=n.new('ShaderNodeTexCoord')
c=tex(n,l,'leafy_grass','Diffuse',vecscale(n,l,co.outputs['Object'],.42),True)
c=rgbmix(n,l,1.,c,(.58,.86,.44,1),'MULTIPLY');c=rgbmix(n,l,.22,c,(.10,.24,.07,1))
weather(land,p,c,.84,co.outputs['Object'])
rocks=pbr_mat('SY_CoastRock_CC0','rock_face',3.5,True)
palmbark,p=make_mat('SY_PalmBark_CC0',(.34,.24,.16),.81);n,l=palmbark.node_tree.nodes,palmbark.node_tree.links;co=n.new('ShaderNodeTexCoord')
c=tex(n,l,'palm_tree_bark','Diffuse',co.outputs['UV']);c=rgbmix(n,l,1.,c,(.61,.56,.45,1),'MULTIPLY');nm=n.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.58;l.new(tex(n,l,'palm_tree_bark','nor_gl',co.outputs['UV'],False,True),nm.inputs['Color']);l.new(nm.outputs[0],p.inputs['Normal'])
weather(palmbark,p,c,.81,co.outputs['Object'])
def simple(name,color,rough=.64,metal=0.,snow=True):
    m,p=make_mat(name,color,rough,metal)
    weather(m,p,(*color,1),rough,m.node_tree.nodes.new('ShaderNodeTexCoord').outputs['Object'],can_snow=snow)
    return m
palm_mats=[simple('SY_Frond_Green',(.046,.225,.025),.54),simple('SY_Frond_Sunlit',(.095,.28,.032),.62),
           simple('SY_Frond_Olive',(.13,.25,.044),.66),simple('SY_Frond_Dry',(.21,.14,.045),.75)]
crown=simple('SY_CrownStem',(.25,.23,.09),.76)
coco=simple('SY_Coconut',(.24,.32,.065),.65)
white=simple('SY_WhitePaint',(.78,.78,.70),.57)
yellow=simple('SY_YellowPaint',(.77,.48,.045),.58)
concrete=simple('SY_PaleConcrete',(.55,.54,.46),.73)
curb=simple('SY_GraniteCurb',(.35,.36,.34),.82)
walk,p=make_mat('SY_PromenadePavers',(.40,.37,.32),.83)
wood=simple('SY_WeatheredWood',(.30,.19,.10),.69)
metal=simple('SY_BrushedMetal',(.37,.40,.41),.4,.66)
darkmetal=simple('SY_DarkMetal',(.05,.08,.10),.44,.55)
cream=simple('SY_HotelLimestone',(.72,.68,.56),.72)
stuc=simple('SY_WarmStucco',(.60,.49,.36),.78)
tile=simple('SY_BlueGreenGlaze',(.039,.24,.29),.28,.35)
glass=simple('SY_ReflectiveGlass',(.095,.19,.25),.135,.57)
glass2=simple('SY_BronzeGlass',(.20,.15,.09),.2,.49)
dark=simple('SY_WindowVoid',(.026,.036,.04),.83)
red=simple('SY_RedFabric',(.63,.08,.045),.75)
blue=simple('SY_BlueFabric',(.028,.26,.46),.68)
sailwhite=simple('SY_CabinWhite',(.74,.76,.72),.56)
flower=simple('SY_Bougainvillea',(.62,.038,.21),.6)
# Pavement pavers and hotel walls get true micro variation in source scene.
n,l=walk.node_tree.nodes,walk.node_tree.links;p=n.get('Principled BSDF')
co=n.new('ShaderNodeTexCoord');x=n.new('ShaderNodeTexBrick');x.offset=.5;x.inputs['Scale'].default_value=1
x.inputs['Brick Width'].default_value=.44;x.inputs['Row Height'].default_value=.28;x.inputs['Mortar Size'].default_value=.008
x.inputs['Color1'].default_value=(.32,.34,.31,1);x.inputs['Color2'].default_value=(.46,.44,.39,1);x.inputs['Mortar'].default_value=(.17,.18,.17,1)
l.new(co.outputs['Object'],x.inputs['Vector']);b=n.new('ShaderNodeBump');b.invert=True;b.inputs['Strength'].default_value=.58;b.inputs['Distance'].default_value=.025;l.new(x.outputs['Fac'],b.inputs['Height']);l.new(b.outputs['Normal'],p.inputs['Normal'])
weather(walk,p,x.outputs['Color'],.83,co.outputs['Object'])
# Ribbon helper with full 1m track sampling and genuine world coordinates.
def strips(name,ranges,material,collection,zoff=0):
    V=[];F=[];UV=[]
    for a,b,lo,hi in ranges:
        start=len(V)
        for i in range(int(a),int(b)+1):
            V.extend([tuple(at(i,lo,zoff)),tuple(at(i,hi,zoff))]);UV.extend([(lo/2,i/2),(hi/2,i/2)])
        for i in range(int(b-a)):
            k=start+i*2;F.append((k,k+2,k+3,k+1))
    return mesh_obj(name,V,F,material,collection,UV)
strips('SY_Road18m',[(START,END,-9,9)],road,C_ROAD)
strips('SY_CenterLines',[(START,END,-.23,-.095),(START,END,.095,.23)],yellow,C_ROAD,.014)
strips('SY_LaneDashes',[(s,min(s+5,END),x-.075,x+.075) for s in range(START+8,END,14) for x in [-4.5,4.5]],white,C_ROAD,.015)
strips('SY_EdgeMarkings',[(START,END,-8.77,-8.64),(START,END,8.64,8.77)],white,C_ROAD,.015)
strips('SY_CurbTop',[(START,END,-9.58,-9.12),(START,END,9.12,9.58)],curb,C_ROAD,.12)
strips('SY_Promenade',[(START,END,-17.5,-9.58)],walk,C_LAND,.095)
strips('SY_LandSidewalk',[(START,END,9.58,15.7)],walk,C_LAND,.10)
# Solid curb faces close the visible black gap between raised pavers and asphalt.
V=[];F=[]
for side in (-1,1):
    off=len(V)
    for sta in range(START,END+1):
        V.extend([tuple(at(sta,side*9.12,-.035)),tuple(at(sta,side*9.12,.12))])
    for i in range(END-START):
        j=off+2*i;face=(j,j+1,j+3,j+2)
        F.append(face if side>0 else face[::-1])
mesh_obj('SY_CurbVertical',V,F,curb,C_LAND)
# The actual beach mesh slopes from dry to surf. Irregular waterline,
# separate wet/dry sand and colored shallow seabed under water.
def coast_mesh(name,offsets,mat):
    V=[];F=[];UV=[]
    for s in range(START,END+1,2):
        for latfunc,zfunc in offsets:
            side=latfunc(s);z=zfunc(s,side)
            V.append(tuple(at(s,side,z)));UV.append((side*.25,s*.25))
    width=len(offsets)
    for i in range((END-START)//2):
        for j in range(width-1):
            k=i*width+j;F.append((k,k+width,k+width+1,k+1))
    # offset functions listed from ocean side to land side.
    return mesh_obj(name,V,F,mat,C_LAND,UV,smooth_shading=True)
coast_mesh('SY_DrySand',[(lambda s:shore(s)+5,lambda s,y:-1.12),
                        (lambda s:shore(s)+11,lambda s,y:-.63+.11*sin(s*.051)),
                        (lambda s:-20.,lambda s,y:-.08+.065*sin(s*.07)),
                        (lambda s:-17.5,lambda s,y:.045)],sand)
coast_mesh('SY_WetSand',[(lambda s:shore(s)-1.5,lambda s,y:-1.65),
                        (lambda s:shore(s)+2.6,lambda s,y:-1.41),
                        (lambda s:shore(s)+5,lambda s,y:-1.12)],dampsand)
coast_mesh('SY_ShallowSeabed',[(lambda s:shore(s)-64,lambda s,y:-7.8),
                             (lambda s:shore(s)-28,lambda s,y:-3.9),
                             (lambda s:shore(s)-9,lambda s,y:-2.2),
                             (lambda s:shore(s)-1.5,lambda s,y:-1.65)],sand)
# Land extends up to 220 m, below local curvature radius. Non-surveyed low
# relief keeps resort lots level, with low distant tropical ridge.
coast_mesh('SY_InlandGround',[(lambda s:15.7,lambda s,y:.04),
                             (lambda s:21,lambda s,y:.05),
                             (lambda s:45,lambda s,y:.12),
                             (lambda s:85,lambda s,y:.18),
                             (lambda s:145,lambda s,y:1.1+.5*sin(s*.007)),
                             (lambda s:215,lambda s,y:12.+6*sin(s*.0078)+3*sin(s*.021))],land)
# Ocean material: shallow turquoise through deeper blue, actual water-surface
# geometry and procedural waves. No prerecorded water image.
water,p=make_mat('SY_Sea',(.052,.32,.43),.18,.04)
n,l=water.node_tree.nodes,water.node_tree.links
co=n.new('ShaderNodeTexCoord');pos=co.outputs['Object']
# Separate shallow/deep via Exposure alpha? use dedicated point vertex color.
attr=n.new('ShaderNodeVertexColor');attr.layer_name='WaterDepth'
depth=attr.outputs['Color']
col=rgbmix(n,l,depth,(.022,.27,.24,1),(.006,.063,.17,1))
macro=noiseval(n,l,pos,.105,3.);micro=noiseval(n,l,pos,2.4,3.)
col=rgbmix(n,l,ramp(n,l,macro,.25,.75),col,(.64,.87,.91,1),'MULTIPLY')
l.new(col,p.inputs['Base Color'])
p.inputs['IOR'].default_value=1.333;p.inputs['Transmission Weight'].default_value=.12;p.inputs['Roughness'].default_value=.19
a=n.new('ShaderNodeBump');a.inputs['Strength'].default_value=.48;a.inputs['Distance'].default_value=.052;l.new(macro,a.inputs['Height'])
b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=.32;b.inputs['Distance'].default_value=.018;l.new(micro,b.inputs['Height']);l.new(a.outputs['Normal'],b.inputs['Normal']);l.new(b.outputs['Normal'],p.inputs['Normal'])
def wave(s,u):
    return .035*sin(s*.23+u*.41)+.045*sin(s*.114+u*.67)+.022*sin(u*1.30-s*.31)
V=[];UV=[];dep=[];F=[]
offsets=[0,1,2.5,4.5,7.5,12,19,28,40,55,75,100,135,175,220]
for s in range(START,END+1,2):
    for d in offsets:
        v=shore(s)+1-d
        V.append(tuple(at(s,v,WATER+wave(s,d))));UV.append((v*.25,s*.25));dep.append(min(1.,d/70.))
N=len(offsets)
for i in range((END-START)//2):
    for j in range(N-1):
        k=i*N+j;F.append((k,k+1,k+1+N,k+N))
sea=mesh_obj('SY_SurfaceNearSea',V,F,water,C_WATER,UV,smooth_shading=True)
def depth_color(o,values):
    me=o.data;me.color_attributes.new(name='WaterDepth',type='FLOAT_COLOR',domain='POINT')
    col=me.color_attributes['WaterDepth']
    for i,d in enumerate(values):col.data[i].color=(d,d,d,1.)
depth_color(sea,dep)
# Ocean extends to distant horizon; below near shoreline geometry so
# no second coplanar surface in front of camera.
x=[at(s).x for s in range(START,END+1,10)];y=[at(s).y for s in range(START,END+1,10)]
cx=(min(x)+max(x))/2;cy=(min(y)+max(y))/2
far=mesh_obj('SY_OceanHorizon',[(cx-6000,cy-6000,WATER-.14),(cx+6000,cy-6000,WATER-.14),(cx+6000,cy+6000,WATER-.14),(cx-6000,cy+6000,WATER-.14)],[(0,1,2,3)],water,C_WATER)
depth_color(far,[1.,1.,1.,1.])
foam,p=make_mat('SY_Foam',(.80,.91,.91),.42,0.)
n,l=foam.node_tree.nodes,foam.node_tree.links;co=n.new('ShaderNodeTexCoord');noise1=noiseval(n,l,co.outputs['Object'],2.1,3.)
mask=ramp(n,l,noise1,.30,.68);l.new(mask,p.inputs['Alpha'])
# World-space crests made from irregular bands interrupted at many stations.
FV=[];FF=[];FUV=[]
for j,dist in enumerate((.8,3.8,8.3,15.2)):
    for s in range(START,END,2):
        if sin(s*.029+j*1.9)+.41*sin(s*.18+j*4.0)<(-.67 if j==0 else .19):continue
        d=dist+.65*sin(s*.11+j*.91)+.20*sin(s*.44)
        a=shore(s)+1-d;w=.13+.25*(.5+.5*sin(s*.22+j))
        b=shore(s+2)+1-d;off=len(FV)
        FV.extend([tuple(at(s,a+w,WATER+wave(s,d)+.015)),tuple(at(s,a-w,WATER+wave(s,d)+.016)),
                   tuple(at(s+2,b-w,WATER+wave(s+2,d)+.017)),tuple(at(s+2,b+w,WATER+wave(s+2,d)+.016))])
        FF.append((off,off+1,off+2,off+3));FUV.extend([(0,0),(0,1),(1,1),(1,0)])
mesh_obj('SY_WhiteSurfCrests',FV,FF,foam,C_WATER,FUV)
# Road-side promenade details: curbside benches, bollards, shade shelters.
rng=random.Random(1229)
lamp=Batch('SY_PromenadeLamps',metal);lamphead=Batch('SY_LampHeads',darkmetal);bench=Batch('SY_Benches',wood)
planters=Batch('SY_Planters',concrete);flowerbed=Batch('SY_FlowerBeds',flower);hedge=Batch('SY_HedgeLeaves',palm_mats[0])
rail=Batch('SY_PromenadeRail',metal);posts=Batch('SY_PromenadePosts',darkmetal)
for s in range(START+15,END-12,46):
    for side in (-1,1):
        p,h=frame(s);q=at(s,side*12.2,0)
        lamp.tube(q,q+Vector((0,0,6.5)),.12,.07,12)
        lamp.tube(q+Vector((0,0,6.45)),at(s,side*9.72,6.9),.065,.045,9)
        lamphead.cube(at(s,side*9.48,6.88),(.58,1.18,.16),h)
    if s%3==0:
        p,h=frame(s)
        bench.cube(at(s,-14.5,.64),(2.1,.62,.11),h)
        for dx in (-.72,.72):bench.cube(at(s+dx,-14.5,.34),(.14,.60,.55),h)
        bench.cube(at(s,-14.8,1.0),(2.1,.11,.65),h)
        planters.cube(at(s+7,12.7,.44),(2.3,1.45,.74),h)
        for j in range(85):
            q=at(s+7+rng.uniform(-.95,.95),12.7+rng.uniform(-.53,.53),rng.uniform(.78,1.23))
            a=rng.random()*2*pi;u=Vector((cos(a),sin(a),.35))*.14;v=Vector((-sin(a),cos(a),.15))*.055
            hedge.add([q-u,q+v,q+u,q-v],[(0,1,2,3)])
            if j%3==0:
                R=rng.uniform(.065,.10)
                for k in range(5):
                    a=k*math.tau/5
                    flowerbed.add([q,q+Vector((R*cos(a),R*sin(a),.035)),q+Vector((R*cos(a+.86),R*sin(a+.86),.035))],[(0,1,2)])
for a,b in ((2510,2715),(2854,2998),(3120,3372),(3470,3638),(3720,3980),(4100,4265)):
    for s in range(a,b,3):
        p,h=frame(s);posts.cube(at(s,-17.25,.67),(.10,.10,1.16),h)
        for z in (.55,1.08):
            rail.tube(at(s,-17.25,z),at(min(s+3,b),-17.25,z),.045,.045,8)
# Scattered beach-greenway shrubs; varied massing and clear ocean views.
for st in range(START+20,END-15,7):
    if 2816<st<2885 or 3035<st<3109 or 3635<st<3684 or 4020<st<4093 or rng.random()<.48:continue
    side=rng.choice((-18.3,16.9));c=at(st,side,.12)
    radius=rng.uniform(.55,1.25);height=rng.uniform(.4,.85)
    for j in range(66):
        a=rng.random()*2*pi;r=radius*math.sqrt(rng.random());q=c+Vector((r*cos(a),r*sin(a),height*(.18+.82*rng.random())))
        u=Vector((cos(a),sin(a),rng.uniform(-.25,.4)))*rng.uniform(.13,.21);v=Vector((-sin(a),cos(a),.16))*.065
        hedge.add([q-u,q+v,q+u,q-v],[(0,1,2,3)])
for b in (lamp,lamphead,bench,planters,flowerbed,hedge,rail,posts):b.finish(C_PROPS)
# Six distinct original coconut-palm prototypes. Curved segmented trunk,
# separate crownshaft and 13–18 arching pinnate fronds with geometric leaflets.
prototypes=[]
for idx in range(6):
    rr=random.Random(9701+idx)
    name=f'SY_Palm_{idx:02d}'
    trunk=Batch(name+'_Bark',palmbark);cshaft=Batch(name+'_Crown',crown);nuts=Batch(name+'_Fruit',coco)
    leaves=[Batch(name+f'_Frond_{i}',m) for i,m in enumerate(palm_mats)]
    H=rr.uniform(7.1,13.8);lean=Vector((rr.uniform(-1.35,1.35),rr.uniform(-1.25,1.25),0));phase=rr.random()*2*pi
    stem=[Vector((lean.x*(j/26)**1.68,lean.y*(j/26)**1.68,H*j/26)) for j in range(27)]
    # Build continuous trunk with cylindrical UV and growth rings by radius modulation,
    # segments have slight lean variation; not repeating straight cylinders.
    V=[];F=[];UV=[]
    rings=64
    for j in range(rings+1):
        t=j/rings;p=Vector((lean.x*t**1.68,lean.y*t**1.68,H*t))
        rad=(.25*(1-t)+.145*t)*(1.+.045*sin(t*H*math.tau*1.9))
        for k in range(17):
            a=k%16*2*pi/16
            V.append(tuple(p+Vector((rad*cos(a),rad*sin(a),0))))
            UV.append((k/16,t*H/2.0))
    for j in range(rings):
        for k in range(16):
            a=j*17+k;F.append((a,a+1,a+18,a+17))
    trunk.add(V,F,UV)
    top=stem[-1]
    cshaft.tube(top-Vector((0,0,.25)),top+Vector((0,0,.52)),.23,.17,12)
    for i in range(rr.randint(3,7)):
        a=rr.random()*2*pi;q=top+Vector((.23*cos(a),.23*sin(a),rr.uniform(-.36,.08)))
        nuts.tube(q-Vector((0,0,.11)),q+Vector((0,0,.13)),.088,.095,9)
    frond_count=rr.randint(19,25)
    for j in range(frond_count):
        a=phase+j*2.399963+rr.uniform(-.28,.28);direction=Vector((cos(a),sin(a),0));lat=Vector((-sin(a),cos(a),0))
        height_t=(j%4)*.26;length=rr.uniform(3.65,5.65)*(1.-height_t*.25)
        rise=rr.uniform(.72,1.9)+height_t;drop=rr.uniform(.35,1.40)*(1.-height_t*.4)
        def rachis(t):
            return top+direction*(length*t)+Vector((0,0,rise*sin(pi*t*.96)-drop*t*t+height_t*.22))
        for k in range(17):
            A=rachis(k/17);B=rachis((k+1)/17)
            cshaft.tube(A,B,.044*(1-k/17)+.006,.044*(1-(k+1)/17)+.004,6)
        for k in range(3,46):
            t=k/46;p=rachis(t)
            tangent=(rachis(min(1,t+.015))-rachis(t-.015)).normalized()
            normal=tangent.cross(lat).normalized()
            L=(.33+.72*sin(pi*t)**.65)*(length/4.5)*rr.uniform(.83,1.13)
            for side in (-1,1):
                # Leaflets arch downward, tapered silhouette and real midrib.
                end=p+lat*side*L+direction*(.38*L*(.4+t))+Vector((0,0,-.32*L))
                middle=(p+end)*.5+normal*(.09*L)
                width=.057+.069*sin(pi*t)
                axis=(end-p).normalized();wing=axis.cross(Vector((0,0,1))).normalized()*width
                verts=[p,middle-wing,middle+normal*.045,end,middle+wing]
                key=(0 if j%4 else 1) if t<.85 else (2 if rr.random()<.45 else 0)
                if j in (frond_count-2,frond_count-1) and t>.55:key=3
                leaves[key].add(verts,[(0,1,2),(1,3,2),(2,3,4),(0,2,4)])
    objs=[trunk.finish(C_PROTO,True),cshaft.finish(C_PROTO,True),nuts.finish(C_PROTO,True)]+[q.finish(C_PROTO,True) for q in leaves]
    for o in objs:
        if o:o.hide_render=True;o.hide_set(True)
    prototypes.append(dict(name=name,objects=objs,height=H))
placements=[]
def palm(s,side,scale=1.):
    p,h=frame(s);o=at(s,side,.02);kind=rng.randrange(len(prototypes));yaw=rng.uniform(0,2*pi);sy=scale*rng.uniform(.85,1.14)
    for proto in prototypes[kind]['objects']:
        if not proto:continue
        copy=bpy.data.objects.new(proto.name+'_Instance',proto.data);C_TROPICAL.objects.link(copy)
        copy.location=o;copy.rotation_euler[2]=yaw;copy.scale=(scale,sy,scale)
    placements.append([prototypes[kind]['name'],o.x,o.y,o.z,yaw,scale,sy,scale])
# Irregular beach grove and street shade, with open views around piers/shops.
for s in range(START+12,END-8,12):
    if 2820<s<2876 or 3038<s<3108 or 3640<s<3680 or 4030<s<4082:continue
    palm(s+rng.uniform(-2.8,2.8),rng.uniform(-20.5,-18.5),rng.uniform(.74,1.26))
    if rng.random()<.61:palm(s+rng.uniform(-4.0,4.0),rng.uniform(17.6,21.4),rng.uniform(.68,1.1))
    if rng.random()<.57:palm(s+rng.uniform(-4,4),rng.uniform(-24.5,-22.2),rng.uniform(.68,1.1))
with (OUT/'palm_placements.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['prototype','x_m','y_m','z_m','yaw_rad','sx','sy','sz']);w.writerows(placements)
print('SY Palms',len(placements),flush=True)
# Multi-part original resort architecture. Each hero has a distinct façade
# rhythm and silhouette rather than identical tower modules. Authentic
# regional cues only; not a reproduction of a named private hotel.
def building_frame(station,side,z=.14):
    c,h=frame(station);c=at(station,side,z)
    X=Vector((cos(h),sin(h),0));Y=Vector((-sin(h),cos(h),0))
    def p(x,y,z):return c+X*x+Y*y+Vector((0,0,z))
    return p,h
def build_hotel(name,station,side,w,d,floors,style):
    p,h=building_frame(station,side)
    mats=dict(wall=cream,trim=concrete,window=glass if style!=1 else glass2,void=dark,
              metal=metal,blue=tile,wood=wood,stucco=stuc)
    batch={k:Batch(name+'_'+k,mat) for k,mat in mats.items()}
    def box(k,x,y,z,a,b,c):batch[k].cube(p(x,y,z),(a,b,c),h)
    floor=3.15 if style==0 else 3.35
    h0=4.8;H=h0+floors*floor
    box('trim',0,0,.26,w+1.8,d+2.4,.46)
    box('wall',0,0,h0/2,w,d,h0)
    # Ground floor lobby and commercial arches: real glazed bays, inset dark panels.
    bays=max(4,int(w/5))
    for j in range(bays):
        x=-w/2+(j+.5)*w/bays
        box('void',x,-d/2-.04,2.45,w/bays-.42,.065,3.60)
        box('window',x,-d/2-.085,2.45,w/bays-.62,.08,3.32)
        box('trim',x-w/bays*.46,-d/2-.23,2.48,.23,.70,4.85)
        box('trim',x,-d/2-.22,4.16,w/bays-.5,.60,.19)
        if j%3==0:box('wood',x,-d/2-1.14,4.11,w/bays-.18,2.15,.20)
    # Different forms per hotel, not a shared box repeated.
    if style==0:
        # Stepped white terraces with shaded wraparound balconies.
        for f in range(floors):
            z=h0+(f+.5)*floor;ww=w-4.1*(f//3);dd=d-.9*(f//3)
            box('wall',0,0,z,ww,dd,floor)
            for face in (-1,1):
                for j in range(max(3,int(ww/3.8))):
                    nb=max(3,int(ww/3.8));x=-ww/2+(j+.5)*ww/nb
                    box('void',x,face*(dd/2+.03),z,.77*ww/nb,.08,floor*.67)
                    box('window',x,face*(dd/2+.09),z,.69*ww/nb,.08,floor*.60)
                    box('trim',x,face*(dd/2+1.03),z-floor/2+.13,.92*ww/nb,2.05,.26)
                    box('metal',x,face*(dd/2+1.99),z-floor/2+.77,.92*ww/nb,.055,.08)
                    for a in (-.44,.44):box('metal',x+a*ww/nb,face*(dd/2+1.93),z-floor/2+.48,.05,.05,.65)
            box('trim',0,0,z+floor/2,ww+.58,dd+.58,.20)
    elif style==1:
        # Taller curved-corner façade: articulated shallow bow glazing/metal fins.
        ww=w;dd=d
        box('wall',0,0,h0+floors*floor/2,ww-1.8,dd,floors*floor)
        for f in range(floors):
            z=h0+(f+.5)*floor
            for sign in (-1,1):
                for j in range(14):
                    xx=-ww/2+(j+.5)*ww/14;depth=dd/2+1.9*(1-(2*xx/ww)**2)
                    box('window',xx,sign*depth,z,ww/14-.16,.14,floor*.66)
                    box('metal',xx-ww/28+.06,sign*depth,z,.11,.19,floor*.81)
                    box('trim',xx,sign*(depth+.26),z-floor*.41,ww/14+.05,.75,.22)
                for side2 in (-1,1):
                    box('trim',side2*(ww/2-.6),0,z,1.26,dd+.4,floor)
            box('trim',0,0,z+floor*.5,ww+.42,dd+.35,.24)
    else:
        # Low terracotta / cream resort court with blue balcony guards.
        box('stucco',0,0,h0+floors*floor/2,w,d,floors*floor)
        for f in range(floors):
            z=h0+(f+.5)*floor
            for j in range(int(w/4)):
                nb=int(w/4);x=-w/2+(j+.5)*w/nb
                for sign in (-1,1):
                    box('void',x,sign*(d/2+.04),z,3.16,.09,2.24)
                    box('window',x,sign*(d/2+.10),z,2.84,.10,2.02)
                    box('trim',x,sign*(d/2+.94),z-floor*.40,3.55,1.9,.27)
                    box('blue',x,sign*(d/2+1.83),z-floor*.19,3.51,.085,.67)
                    box('wall',x-1.88,sign*(d/2+.10),z,.35,.37,floor*.86)
            box('trim',0,0,z+floor/2,w+.55,d+.55,.20)
    # Roof plant rooms, visible hardscape, entrance canopy.
    box('trim',0,0,H+.14,w*.82,d*.78,.32)
    box('wall',0,0,H+1.38,w*.36,d*.33,2.78)
    box('metal',-w*.2,0,H+.52,w*.16,3.1,.88)
    box('wood',0,-d/2-2.1,4.12,w*.36,4.3,.24)
    for x in (-w*.17,w*.17):batch['metal'].tube(p(x,-d/2-3.9,.16),p(x,-d/2-3.9,4.0),.135,.12,12)
    for b in batch.values():b.finish(C_HEROS)
    return dict(name=name,station_m=station,side_m=side,width_m=w,depth_m=d,height_m=H)
hotel_lots=[
    build_hotel('SY_WestCoastalTerrace',2705,48,54,26,7,0),
    build_hotel('SY_CoastalGardenCourt',2795,41,46,22,4,2),
    build_hotel('SY_BayTowerWest',2920,56,40,27,10,1),
    build_hotel('SY_TerracedBayHotel',3235,44,58,27,8,0),
    build_hotel('SY_CurvedResortTower',3485,54,43,31,13,1),
    build_hotel('SY_LowResortCourt',3748,41,56,25,5,2),
    build_hotel('SY_InlandHotelEast',4180,60,40,29,10,0)]
# Low original pavilion market along beach. Several distinctly sized pavilions,
# shaded tables and slatted roofs. No real logos or copied storefronts.
for i,(sta,side,w,d) in enumerate([(3047,-21.1,12.,5.2),(3064,-21.0,13.8,5.9),(3083,-21.6,15.5,6.1),(3100,-20.8,11.,5.0)]):
    p,h=building_frame(sta,side,.02)
    floor=Batch(f'SY_Market_{i}_Plinth',concrete);frm=Batch(f'SY_Market_{i}_Wood',wood);roof=Batch(f'SY_Market_{i}_Canopy',red if i%2 else blue);tables=Batch(f'SY_Market_{i}_Tables',wood)
    floor.cube(p(0,0,.15),(w+.8,d+.8,.31),h)
    # Flat trapezoidal tiled or fabric canopy and real supports.
    V=[p(-w/2-.55,-d/2-.45,3.33),p(w/2+.55,-d/2-.45,3.33),
       p(w/2+.55,0,4.19),p(-w/2-.55,0,4.19),p(-w/2-.55,d/2+.45,3.25),p(w/2+.55,d/2+.45,3.25)]
    roof.add(V,[(0,1,2,3),(3,2,5,4)])
    for x in (-w/2+.45,0,w/2-.45):
        for y in (-d/2+.4,d/2-.4):frm.tube(p(x,y,.32),p(x,y,3.27),.10,.085,10)
    for j in range(int(w/2.2)):
        x=-w/2+1.1+j*2.2
        tables.cube(p(x,.35,.98),(1.85,.85,.12),h)
        for dx in (-.67,.67):tables.cube(p(x+dx,.35,.57),(.09,.7,.75),h)
    for b in (floor,frm,roof,tables):b.finish(C_HEROS)
# Observation boardwalk/pier from the actual 2850m game marker, no historic
# structure claims. Timber deck, piles, handrails and open shaded pavilion.
p,h=building_frame(2850,0)
deck=Batch('SY_PierDeck',wood);pile=Batch('SY_PierPiles',concrete);pr=Batch('SY_PierRailing',metal);shade=Batch('SY_PierPavilion',blue)
for y in range(-17,-81,-1):
    deck.cube(p(0,y,.27),(5.5,.96,.25),h)
    if abs(y)%4==0:
        for sign in (-1,1):
            pile.tube(p(sign*2.06,y,-6.0),p(sign*2.06,y,.1),.37,.31,10)
            pr.tube(p(sign*2.63,y,.39),p(sign*2.63,y,1.55),.064,.052,8)
    for sign in (-1,1):pr.tube(p(sign*2.63,y,1.55),p(sign*2.63,y-1,1.55),.045,.045,8)
deck.cube(p(0,-79,.28),(12.0,9.5,.30),h)
for x in (-4.4,4.4):
    for y in (-83,-75):
        pile.tube(p(x,y,-6),p(x,y,.15),.43,.38,10)
        pr.tube(p(x,y,.46),p(x,y,4.0),.13,.11,10)
shade.add([p(-5.5,-84,4),p(5.5,-84,4),p(0,-79,5.7),p(-5.5,-74,4),p(5.5,-74,4)],
          [(0,1,2),(1,4,2),(4,3,2),(3,0,2)])
for b in (deck,pile,pr,shade):b.finish(C_LANDMARK)
# At the existing 3660m feature: a visual pedestrian bridge above the driving
# corridor, not a road grade change. clear under-deck height >6.1m.
p,h=building_frame(3660,0)
span=Batch('SY_FootbridgeDeck',concrete);sp=Batch('SY_FootbridgeSteel',metal);pane=Batch('SY_FootbridgeCanopy',blue)
span.cube(p(0,0,6.75),(3.4,26,1.02),h)
for y in (-11.7,11.7):
    span.cube(p(0,y,3.10),(1.2,1.3,6.20),h)
    sign=-1 if y<0 else 1
    for i in range(24):
        z=.2+(i+1)*6.02/24;x=-15.5+i*.59
        span.cube(p(x,y,z-.11),(.62,2.40,.23),h)
        for yy in (-1.12,1.12):
            sp.tube(p(x,y+yy,z+.11),p(x,y+yy,z+1.03),.05,.05,7)
            if i<23:sp.tube(p(x,y+yy,z+1.03),p(x+.59,y+yy,z+1.03+6.02/24),.04,.04,7)
for side in (-1,1):
    for i in range(-13,14):
        y=i*1.0
        sp.tube(p(side*1.62,y,7.25),p(side*1.62,y,8.38),.06,.06,7)
        if i<13:sp.tube(p(side*1.62,y,8.38),p(side*1.62,y+1,8.38),.046,.046,7)
# airy curved canopy with thin transverse ribs and segmented blue glass
for i in range(20):
    ya=-13+i*1.3;yb=ya+1.3
    pane.add([p(-1.8,ya,9.2),p(0,ya,9.75),p(0,yb,9.75),p(-1.8,yb,9.2),p(1.8,ya,9.2),p(1.8,yb,9.2)],
             [(0,1,2,3),(1,4,5,2)])
    sp.tube(p(-1.8,ya,9.2),p(0,ya,9.75),.038,.038,7);sp.tube(p(0,ya,9.75),p(1.8,ya,9.2),.038,.038,7)
for b in (span,sp,pane):b.finish(C_LANDMARK)
# Original bay observation wheel (existing game marker 4045m). Real radial
# beams, double ring, 20 separate square gondolas and A-frame supports.
p,h=building_frame(4045,-56,.5)
wheel=Batch('SY_Wheel_Steel',sailwhite);wheeltrim=Batch('SY_Wheel_Blue',blue);wheelglass=Batch('SY_Wheel_GondolaGlass',glass);platform=Batch('SY_Wheel_Plaza',concrete)
R=21.5;hub=24.8
platform.cube(p(0,0,.18),(57,29,.82),h)
for x in (-25,0,25):
    for y in (-12,0,12):platform.tube(p(x,y,-7),p(x,y,.1),.65,.52,12)
for y in (-1.4,1.4):
    for i in range(80):
        a=i*2*pi/80;b=(i+1)*2*pi/80
        wheel.tube(p(R*cos(a),y,hub+R*sin(a)),p(R*cos(b),y,hub+R*sin(b)),.22,.22,8)
        if i%4==0:
            wheel.tube(p(0,y,hub),p(R*cos(a),y,hub+R*sin(a)),.085,.085,7)
            wheel.tube(p(R*cos(a),-1.4,hub+R*sin(a)),p(R*cos(a),1.4,hub+R*sin(a)),.11,.11,7)
for x in (-6.8,6.8):
    for y in (-5,5):
        wheel.tube(p(x,y,.52),p(0,y*.32,hub),.52,.37,12)
wheel.tube(p(0,-2.5,hub),p(0,2.5,hub),.74,.74,14)
for j in range(20):
    a=j*2*pi/20;x=R*cos(a);z=hub+R*sin(a)-1.42
    wheeltrim.cube(p(x,0,z-.65),(2.15,2.48,.52),h)
    wheelglass.cube(p(x,0,z+.26),(1.88,2.23,1.31),h)
    wheeltrim.cube(p(x,0,z+1.0),(2.15,2.42,.25),h)
for b in (wheel,wheeltrim,wheelglass,platform):b.finish(C_LANDMARK)
# Connect wheel plaza to promenade with a raised walkway, not a floating island.
p,h=building_frame(4045,0)
connector=Batch('SY_WheelAccess',wood);supports=Batch('SY_WheelAccessSupport',concrete);guard=Batch('SY_WheelAccessRail',metal)
for y in range(-17,-43,-1):
    connector.cube(p(0,y,.55),(5.5,.99,.27),h)
    if abs(y)%4==0:
        for d in (-1,1):supports.tube(p(d*2.05,y,-5.),p(d*2.05,y,.45),.30,.27,10)
    for d in (-1,1):guard.tube(p(d*2.62,y,1.58),p(d*2.62,y-1,1.58),.045,.045,8)
for b in (connector,supports,guard):b.finish(C_LANDMARK)
# Beach details, shaded seating and original small umbrellas.
Umb=Batch('SY_BeachUmbrellas',red);Ub=Batch('SY_BeachUmbrellasAlt',blue);Ustem=Batch('SY_UmbrellaPoles',metal);Lounger=Batch('SY_Loungers',wood)
for sta in range(2580,3960,85):
    if 2800<sta<2890 or 3030<sta<3130 or 3630<sta<3700:continue
    for j in range(2):
        p,h=building_frame(sta+j*5.5,shore(sta)+9.0,-.78)
        um=Umb if j%2==0 else Ub
        Ustem.tube(p(0,0,0),p(0,0,2.45),.045,.041,10)
        V=[p(0,0,2.57)]
        for i in range(12):
            a=i*2*pi/12;V.append(p(1.48*cos(a),1.48*sin(a),2.08+.035*sin(i*1.7)))
        um.add(V,[(0,1+i,1+(i+1)%12) for i in range(12)])
        for side in (-1,1):
            Lounger.cube(p(side*1.01,-.35,.27),(.58,1.9,.12),h)
            for z in (-.73,.73):Lounger.cube(p(side*1.01,z-.35,.13),(.43,.12,.23),h)
for b in (Umb,Ub,Ustem,Lounger):b.finish(C_PROPS)
# Distant offshore relief and varied coastal land silhouette, original not
# a copy of Phoenix Island geometry. Renderable background rather than a plane.
def island(name,center,rx,ry,H):
    V=[];F=[];nx=56;ny=44
    for j in range(ny+1):
        y=-1+2*j/ny
        for i in range(nx+1):
            x=-1+2*i/nx;r=(x*x+y*y)
            z=H*max(0.,1-r)**1.40*(.77+.19*sin(x*7+y*5)+.13*sin(y*9-x*3)+.07*sin(x*19+y*13))
            V.append((center.x+x*rx,center.y+y*ry,WATER-.32+z))
    for j in range(ny):
        for i in range(nx):
            q=j*(nx+1)+i;F.append((q,q+1,q+nx+2,q+nx+1))
    mesh_obj(name,V,F,land,C_FAR,smooth_shading=True)
island('SY_OffshoreRidge_A',at(2980,-840),250,125,67)
island('SY_OffshoreRidge_B',at(3720,-1300),300,150,98)
# Distinct backdrop blocks with real balconies/ribbon bands. Background only,
# no claim that these are identified real-world buildings.
for j,(sta,side,w,d,hgt) in enumerate([(2660,111,33,24,22),(2830,127,40,31,42),(3035,117,32,24,32),(3315,127,34,30,48),(3580,126,46,30,37),(3905,119,36,26,43),(4205,138,40,33,50)]):
    pp,angle=building_frame(sta,side,.15)
    wa=Batch(f'SY_Background_{j}_Wall',cream if j%3 else stuc);gl=Batch(f'SY_Background_{j}_Glass',glass)
    wa.cube(pp(0,0,hgt/2),(w,d,hgt),angle)
    for z in range(4,int(hgt)-1,3):
        for sy in (-1,1):
            gl.cube(pp(0,sy*(d/2+.075),z),(w*.86,.12,1.65),angle)
            wa.cube(pp(0,sy*(d/2+.17),z-1.0),(w+.35,.55,.18),angle)
    wa.finish(C_FAR);gl.finish(C_FAR)
# Actual scene verification. Width and finite/rational geometry derived from
# the existing runtime route; sampled object roots keep the corridor clear.
width_err=max(abs((at(s,-9)-at(s,9)).length-18.) for s in range(START,END+1))
assert width_err<1e-3,width_err
assert all(f.area>1e-10 and f.normal.z>0 for o in C_ROAD.objects for f in o.data.polygons)
kd=KDTree(END-START+1)
for j,st in enumerate(range(START,END+1)):
    p,_=frame(st);kd.insert(Vector((p.x,p.y,0)),j)
kd.balance()
clear=min(kd.find(Vector((a[1],a[2],0)))[2] for a in placements)
assert clear>11.,clear
receipt=dict(game_stations_m=[START,END],road_width_m=18.,width_error_m=width_err,palm_prototypes=len(prototypes),palm_placements=len(placements),minimum_palm_root_centerline_distance_m=clear,hotel_lots=hotel_lots,
             status='road and placement geometry check only; UE and visual acceptance pending')
(OUT/'geometry_receipt.json').write_text(json.dumps(receipt,indent=2))
print('SY geometry',receipt,flush=True)
# Tropical lighting and sky with varying cloud shapes.
world=bpy.data.worlds.new('SY_Daylight');scene.world=world;world.use_nodes=True
n=world.node_tree.nodes;n.clear();l=world.node_tree.links
sky=n.new('ShaderNodeTexEnvironment');sky.name='SY_Sky'
sky.image=image('kloofendal_48d_partly_cloudy_puresky','hdri')
# Pack additional sky states for weather and dusk preview.
image('kloofendal_overcast_puresky','hdri');image('hilly_terrain_01_puresky','hdri')
co=n.new('ShaderNodeTexCoord');mapping=n.new('ShaderNodeMapping');mapping.inputs['Rotation'].default_value=(0,0,math.radians(42.))
l.new(co.outputs['Normal'],mapping.inputs[0]);l.new(mapping.outputs[0],sky.inputs['Vector'])
bg=n.new('ShaderNodeBackground');bg.name='SY_Background';bg.inputs['Strength'].default_value=.53;l.new(sky.outputs[0],bg.inputs[0]);wo=n.new('ShaderNodeOutputWorld');l.new(bg.outputs[0],wo.inputs[0])
sd=bpy.data.lights.new('SY_Sun','SUN');sd.energy=.95;sd.angle=math.radians(1.05);sd.color=(1.,.94,.82)
sun=bpy.data.objects.new('SY_Sun',sd);C_PREVIEW.objects.link(sun);sun.rotation_euler=(math.radians(28),math.radians(-35),math.radians(18))
scene.view_settings.exposure=-.35
def camera(name,s,side,t,lookside,height=2.35,lookz=2.3,lens=27.):
    p=at(s,side,height);q=at(t,lookside,lookz)
    d=bpy.data.cameras.new(name);d.lens=lens;d.clip_end=12000
    o=bpy.data.objects.new(name,d);C_PREVIEW.objects.link(o);o.location=p;o.rotation_euler=(q-p).to_track_quat('-Z','Y').to_euler();return o
cam1=camera('SY_Drive_Beach',2700,-3,2805,-2.,2.35,4.5,27)
cam2=camera('SY_Drive_Market',3005,-3,3090,-1,2.35,4.0,27)
cam3=camera('SY_Drive_Wheel',3975,-3,4070,-10,2.35,7.0,25)
cam4=camera('SY_PierView',2832,-12,2850,-59,2.5,1.9,30)
cam5=camera('SY_Aerial',2950,35,3130,-110,135.,6.,32)
scene.camera=cam1
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Sanya_2500_4280_Study.blend'),compress=True)
def export(name,objs):
    bpy.ops.object.select_all(action='DESELECT');hidden=[]
    for o in objs:
        if o.hide_get():hidden.append(o);o.hide_set(False)
        o.select_set(True)
    if not objs:return
    bpy.context.view_layer.objects.active=objs[0]
    path=OUT/'fbx'/name;path.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,bake_anim=False,path_mode='AUTO',use_mesh_modifiers=True)
    for o in hidden:o.hide_set(True)
    return dict(file='fbx/'+name,objects=len(objs),triangles=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in objs),bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
exports=[]
for name,collection in [('SY_Road.fbx',C_ROAD),('SY_LandBeach.fbx',C_LAND),('SY_WaterSurf.fbx',C_WATER),('SY_Promenade.fbx',C_PROPS),('SY_ResortHero.fbx',C_HEROS),('SY_Landmarks.fbx',C_LANDMARK),('SY_FarEnvironment.fbx',C_FAR)]:
    # split high-complexity buildings and landmarks in groups, preserve local placements.
    if collection in (C_HEROS,C_LANDMARK):
        objs=sorted(list(collection.objects),key=lambda o:o.name)
        for i in range(0,len(objs),8):exports.append(export(name[:-4]+f'_{i//8:02d}.fbx',objs[i:i+8]))
    else:exports.append(export(name,list(collection.objects)))
for q in prototypes:exports.append(export(q['name']+'.fbx',[o for o in q['objects'] if o]))
(OUT/'fbx_manifest.json').write_text(json.dumps(exports,indent=2))
manifest=dict(scope='Sanya existing game chainage 2500–4280m, original Sanya Bay inspired visual study (not surveyed)',base='0.1.14+D08.P08.G06.A05',origin_world_m=list(org),reference=['https://www.visitsanya.com/zh/destination/%E4%B8%89%E4%BA%9A%E6%B9%BE','https://www.visitsanya.com/zh/19676.html','https://polyhaven.com/en/license'],texture_license='CC0 Poly Haven; texture_lock.json records sources',models='Original geometry, no third-party model assets used',weather='wet/snow preview material controls; fictional snow in tropical Sanya; no weather handling changes; UE untested',geometry=receipt,export_count=len(exports))
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
scene.camera=cam1;scene.render.filepath=str(OUT/'01_beach_day.png')
# Use six threads while the Miaofeng weather renders are running.
scene.render.threads=6
bpy.ops.render.render(write_still=True)
