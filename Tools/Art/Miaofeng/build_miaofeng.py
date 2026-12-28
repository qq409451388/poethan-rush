"""Original Miaofeng-inspired 800–1900m study on the existing Rush course math.
Blender 4.3 headless. Metres, local pivot at game station 800; not a survey.
CC0 maps fetched by fetch_textures.py. No downloaded proprietary geometry or images.
"""
import bpy,sys,math,random,csv,json,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.kdtree import KDTree
from mathutils import noise
from math import sin,cos,pi
OUT=Path(sys.argv[sys.argv.index('--')+1]).resolve();OUT.mkdir(parents=True,exist_ok=True)
BASE=Path(__file__).resolve().parent
TEXTURES=BASE/'textures'
route=list(csv.DictReader((BASE/'route/miaofeng.csv').open()))
for row in route:
    for k in row:row[k]=float(row[k])
START,END=800,1900
org=Vector((route[START]['x_m'],route[START]['y_m'],route[START]['z_m']))
def frame(s):
    s=max(0,min(len(route)-1,float(s)));i=min(len(route)-2,int(s));t=s-i
    a,b=route[i],route[i+1]
    v=Vector(tuple(a[k]+(b[k]-a[k])*t for k in ('x_m','y_m','z_m')))-org
    h=a['heading_rad']+(b['heading_rad']-a['heading_rad'])*t
    return v,h
def at(s,side=0,z=0):
    p,h=frame(s);p+=Vector((-sin(h)*side,cos(h)*side,z));return p
# Query the actual full section with modest end overlap for terrain continuity.
R0,R1=710,2000
kd=KDTree(R1-R0+1)
for j,s in enumerate(range(R0,R1+1)):
    p,_=frame(s);kd.insert(Vector((p.x,p.y,0)),s)
kd.balance()
def near(x,y):
    _,s,d=kd.find(Vector((x,y,0)));p,h=frame(s)
    side=(x-p.x)*(-sin(h))+(y-p.y)*cos(h)
    return s,d,side,p.z
def smooth(a,b,x):
    t=max(0.,min(1.,(x-a)/(b-a)));return t*t*(3.-2*t)
def noise2(x,y,scale,seed=0):
    return noise.noise_vector(Vector((x/scale,y/scale,seed)))[0]
def broad(x,y):
    # Layered hills. These are art-directed fictional terrain; not elevation data.
    def hill(cx,cy,h,spread):
        return h*math.exp(-((x-cx)**2+(y-cy)**2)/(spread*spread))
    return (-16+hill(-380,310,150,410)+hill(650,430,170,480)+hill(260,-700,185,530)
        +hill(1120,-200,290,650)+hill(-1050,-400,230,630)
        +hill(420,1350,260,560)+hill(-360,-1500,300,780)
        +noise2(x,y,175,3)*32+noise2(x,y,55,5)*12)
lotlist=[]
# terraces near existing "山村市集" game landmark, not an exact real village reconstruction.
for station,side,w,d in [(1369,21,10.5,7.4),(1384,22.5,11.2,8.5),(1401,23.5,10.8,8.0),(1418,22,9.2,8.1)]:
    p,h=frame(station);c=at(station,side)
    lotlist.append((station,side,w,d,c,h,p.z+.22))
def terrain_h(x,y):
    s,d,side,z=near(x,y)
    # Sample the roadway cut, then grow into an exposed cut bank or down to a valley.
    if d<8.9:return z-.22
    q=d-8.9
    if side>=0:
        slope=13.5*(1-math.exp(-q/7.6))+.28*q
    else:
        slope=-20*(1-math.exp(-q/15.))-.27*q
    g=smooth(1,10,q)
    # Bedding and broken strata near the cut. Keep the exact corridor flat.
    ledge=(noise2(x*1.2,y*.38,4.2,13)*2.1+sin(q*1.15+noise2(x,y,14,2)*3.6)*.95)*(1-smooth(22,54,q)) if side>=0 else 0.
    local=z-.22+slope+g*(noise2(x,y,24,7)*6.7+noise2(x,y,6.5,31)*2.7+noise2(x,y,2.2,7)*.75+ledge)
    fac=smooth(60,170,d)
    zz=(1-fac)*local+fac*broad(x,y)
    # Roadside village is visible from the road, not buried behind a cliff:
    # carve a stepped access shoulder into the slope while keeping the
    # known 11.6 m roadway and game chainage untouched.
    if side>8.9 and 1353<s<1438 and side<35:
        pad=smooth(1353,1367,s)*(1-smooth(1422,1438,s))*(1-smooth(27.,35.,side))
        zz=zz*(1-pad)+(z+.11)*pad
    # Level only small individual building terraces, blend into hill beyond.
    for station,lateral,w,dep,c,h,tz in lotlist:
        dx,dy=x-c.x,y-c.y;u=dx*cos(h)+dy*sin(h);v=-dx*sin(h)+dy*cos(h)
        edge=max(abs(u)-w/2-1.4,abs(v)-dep/2-1.35)
        mix=1-smooth(0,5,edge)
        if mix>0:zz=zz*(1-mix)+tz*mix
    return zz
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1.
scene.render.engine='CYCLES';scene.cycles.samples=48;scene.cycles.use_denoising=False
scene.render.threads_mode='FIXED';scene.render.threads=8
scene.render.resolution_x=1280;scene.render.resolution_y=720;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
def coll(name):
    c=bpy.data.collections.new(name);scene.collection.children.link(c);return c
C_TERRAIN=coll('MF_Terrain')
C_ROAD=coll('MF_Road')
C_EDGE=coll('MF_EdgeSafety')
C_VILLAGE=coll('MF_Village')
C_ROCKS=coll('MF_Rocks')
C_FLORA=coll('MF_Flora_Instances')
C_PROTO=coll('MF_Flora_Prototypes')
C_PREVIEW=coll('MF_Preview_Lighting')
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
# Blended, physically sampled, angle-aware rock and vegetated ground base.
terrain,p=make_mat('MF_TerrainBlend',(.32,.36,.21),.9)
nt,lt=terrain.node_tree.nodes,terrain.node_tree.links
co=nt.new('ShaderNodeTexCoord');v=co.outputs['Object']
g1=tex(nt,lt,'leafy_grass','Diffuse',vecscale(nt,lt,v,.36),True)
g2=tex(nt,lt,'rocky_terrain','Diffuse',vecscale(nt,lt,v,.29),True)
rock=tex(nt,lt,'rock_face','Diffuse',vecscale(nt,lt,v,.34),True)
rock=rgbmix(nt,lt,.20,rock,(.35,.36,.33,1))
geo=nt.new('ShaderNodeNewGeometry');sep=nt.new('ShaderNodeSeparateXYZ');lt.new(geo.outputs['Normal'],sep.inputs[0])
absz=mathnode(nt,lt,'ABSOLUTE',sep.outputs['Z'])
rockfac=mathnode(nt,lt,'SUBTRACT',1.,ramp(nt,lt,absz,.42,.89))
patch=ramp(nt,lt,noiseval(nt,lt,v,.042),.27,.70)
ground=rgbmix(nt,lt,mathnode(nt,lt,'MULTIPLY',patch,.43),g1,g2)
ground=rgbmix(nt,lt,.14,ground,(.12,.23,.075,1))
color=rgbmix(nt,lt,rockfac,ground,rock)
macro=ramp(nt,lt,noiseval(nt,lt,v,.016),.23,.74)
color=rgbmix(nt,lt,macro,color,(.69,.76,.60,1),'MULTIPLY')
# True displacement source maps feed a scale-appropriate bump. The mesh
# carries macro erosion; the scan maps carry fissures and small relief.
rockheight=tex(nt,lt,'rock_face','Displacement',vecscale(nt,lt,v,.34),True,True)
soilheight=tex(nt,lt,'leafy_grass','Displacement',vecscale(nt,lt,v,.36),True,True)
height=rgbmix(nt,lt,rockfac,soilheight,rockheight)
bump=nt.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.89;bump.inputs['Distance'].default_value=.29;lt.new(height,bump.inputs['Height']);lt.new(bump.outputs['Normal'],p.inputs['Normal'])
weather(terrain,p,color,.89,v)
road,p=make_mat('MF_Asphalt_CC0',(.085,.09,.09),.87)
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
stone=pbr_mat('MF_Cut_Rock_CC0','rock_face',3.0,True)
gravel=pbr_mat('MF_Gravel_CC0','rocky_terrain',2.5,True)
metal,p=make_mat('MF_Galvanized',(.40,.43,.45),.43,.65);weather(metal,p,(.40,.43,.45,1),.43,metal.node_tree.nodes.new('ShaderNodeTexCoord').outputs['Object'])
red,p=make_mat('MF_RedReflector',(.63,.025,.013),.25,.15)
white,p=make_mat('MF_WhitePaint',(.78,.77,.69),.6)
yellow,p=make_mat('MF_YellowPaint',(.72,.45,.045),.58)
dark,p=make_mat('MF_DarkSeam',(.034,.036,.034),.85)
plaster,p=make_mat('MF_WeatheredPlaster',(.40,.39,.32),.83)
zinc,p=make_mat('MF_RoofTile',(.105,.12,.12),.77)
beam,p=make_mat('MF_AgedWood',(.19,.105,.054),.79)
glass,p=make_mat('MF_Window',(.07,.12,.135),.23,.38)
door,p=make_mat('MF_RedDoor',(.37,.058,.025),.67)
bark,p=make_mat('MF_Bark',(.19,.11,.054),.8);n,l=bark.node_tree.nodes,bark.node_tree.links;co=n.new('ShaderNodeTexCoord');c=tex(n,l,'tree_small_02','branch_diff',co.outputs['UV']);l.new(c,p.inputs['Base Color'])
def leaf_mat(name,asset,diff,alpha,tint):
    m,p=make_mat(name,tint,.76);n,l=m.node_tree.nodes,m.node_tree.links;uv=n.new('ShaderNodeTexCoord')
    c=tex(n,l,asset,diff,uv.outputs['UV']);a=tex(n,l,asset,alpha,uv.outputs['UV'],False,True)
    c=rgbmix(n,l,1.,c,(*tint,1),'MULTIPLY')
    mask=ramp(n,l,a,.37,.77);l.new(mask,p.inputs['Alpha'])
    weather(m,p,c,.76,uv.outputs['Object'])
    return m
leafs=[leaf_mat('MF_Broadleaf_Green','tree_small_02','leaves_diff','leaves_alpha',(1.,1.12,.91)),
       leaf_mat('MF_Broadleaf_Olive','tree_small_02','leaves_diff','leaves_alpha',(1.28,1.12,.58)),
       leaf_mat('MF_Broadleaf_Autumn','tree_small_02','leaves_diff','leaves_alpha',(1.68,.69,.24)),
       leaf_mat('MF_Pine_Needles','pine_sapling_medium','twig_diff','twig_alpha',(.77,1.1,.85))]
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
# Terrain grid. Use nonoverlapping near tiles sharing exactly coincident edges.
# Use a coarser far ring that only provides distant relief, no surveyed terrain.
xs=[at(s).x for s in range(START,END+1,5)];ys=[at(s).y for s in range(START,END+1,5)]
step=1.5;tile=150.
xmin=math.floor((min(xs)-210)/tile)*tile;xmax=math.ceil((max(xs)+210)/tile)*tile
ymin=math.floor((min(ys)-215)/tile)*tile;ymax=math.ceil((max(ys)+215)/tile)*tile
def grid(name,x0,x1,y0,y1,delta,far=False):
    nx=int(round((x1-x0)/delta));ny=int(round((y1-y0)/delta))
    if nx<1 or ny<1:return
    V=[];F=[]
    for j in range(ny+1):
        y=y0+(y1-y0)*j/ny
        for i in range(nx+1):
            x=x0+(x1-x0)*i/nx
            z=terrain_h(x,y)
            V.append((x,y,z))
    for j in range(ny):
        for i in range(nx):
            q=j*(nx+1)+i;F.append((q,q+1,q+nx+2,q+nx+1))
    o=mesh_obj(name,V,F,terrain,C_TERRAIN,smooth_shading=True)
    o['sample_spacing_m']=delta;o['far_visual_only']=far
    return o
for j in range(int((ymax-ymin)/tile)):
    for i in range(int((xmax-xmin)/tile)):
        grid(f'MF_Terrain_{i:02d}_{j:02d}',xmin+i*tile,xmin+(i+1)*tile,ymin+j*tile,ymin+(j+1)*tile,step)
# Outer relief extends all sides. Exact near edge grid coordinates; visual only.
grid('MF_FarWest',xmin-1400,xmin,ymin-1400,ymax+1400,20,True)
grid('MF_FarEast',xmax,xmax+1400,ymin-1400,ymax+1400,20,True)
grid('MF_FarSouth',xmin,xmax,ymin-1400,ymin,20,True)
grid('MF_FarNorth',xmin,xmax,ymax,ymax+1400,20,True)
bpy.context.view_layer.update()
print('Terrain tiles',len(C_TERRAIN.objects),flush=True)

def strip(name,ranges,mat,col,zoff=0.):
    V=[];F=[];UV=[]
    for start,end,a,b in ranges:
        off=len(V)
        for i in range(int(start),int(end)+1):
            V.extend([tuple(at(i,a,zoff)),tuple(at(i,b,zoff))]);UV.extend([(a/2.,i/2.),(b/2.,i/2.)])
        for i in range(int(end)-int(start)):
            k=off+i*2;F.append((k,k+2,k+3,k+1))
    return mesh_obj(name,V,F,mat,col,UV)
strip('MF_Road_11p6m',[(START,END,-5.8,5.8)],road,C_ROAD)
strip('MF_Shoulder',[(START,END,-6.7,-5.8),(START,END,5.8,6.7)],gravel,C_ROAD,-.035)
strip('MF_YellowDouble',[(START,END,-.185,-.045),(START,END,.045,.185)],yellow,C_ROAD,.012)
strip('MF_WhiteEdge',[(START,END,-5.55,-5.42),(START,END,5.42,5.55)],white,C_ROAD,.014)
# A few longitudinal cut repairs as material variation, no driving plane change.
rng=random.Random(20261229)
repairs=[]
for s in range(820,1880,29):
    if rng.random()<.48:
        a=rng.choice([-1,1])*rng.uniform(1.15,4.8);w=rng.uniform(.07,.18)
        repairs.append((s,s+rng.randint(1,4),a-w/2,a+w/2))
strip('MF_RepairSeams',repairs,dark,C_ROAD,.011)
strip('MF_VillagePullout',[(1365,1426,6.7,15.8)],gravel,C_ROAD,.145)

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
# Actual W-section guardrail mesh on both sides, each pair of contour profiles
# follows sampled path. Posts and small retroreflectors share material meshes.
gv=[];gf=[];gu=[]
profile=[(.06,.32),(.19,.36),(.08,.44),(-.035,.49),(.175,.57),(-.032,.665),(.09,.72),(.175,.78),(.04,.81)]
for side in (-1,1):
    segments=[(START,END)] if side==-1 else [(860,982),(1110,1190),(1480,1518),(1690,1890)]
    for a,b in segments:
        o=len(gv)
        for s in range(a,b+1):
            for l,z in profile:
                gv.append(tuple(at(s,side*(6.32+l),z)));gu.append((s/3,z))
        m=len(profile)
        for i in range(b-a):
            for j in range(m-1):
                k=o+i*m+j
                face=(k,k+1,k+1+m,k+m)
                gf.append(face if side>0 else face[::-1])
mesh_obj('MF_Guardrail_WBeam',gv,gf,metal,C_EDGE,gu)
post=Batch('MF_Guardrail_Posts',metal);reflect=Batch('MF_Reflectors',red)
for side in (-1,1):
    segments=[(START,END)] if side==-1 else [(860,982),(1110,1190),(1480,1518),(1690,1890)]
    for a,b in segments:
        for s in range(a,b,3):
            p,h=frame(s);post.cube(at(s,side*6.56,.38),(.16,.15,1.10),h);post.cube(at(s,side*6.56,.91),(.18,.18,.04),h)
            if s%12<3:reflect.cube(at(s,side*6.29,.77),(.15,.10,.075),h)
post.finish(C_EDGE);reflect.finish(C_EDGE)
# Cliff-side retaining wall sections (niche drain, layered exposed stone).
wall=Batch('MF_RetainingWall',stone)
coping=Batch('MF_RetainingCoping',gravel)
drain=Batch('MF_DrainOpenings',dark)
for a,b in [(1006,1058),(1324,1360),(1435,1476)]:
    for s in range(a,b,3):
        _,h=frame(s);hh=1.3+(.5+.5*sin(s*.08))*.7
        wall.cube(at(s,7.75,hh*.5),(3.04,1.1,hh),h)
        coping.cube(at(s,7.70,hh+.09),(3.04,1.26,.18),h)
        if s%6<3:drain.cube(at(s,7.17,.29),(.19,.035,.20),h)
wall.finish(C_EDGE);coping.finish(C_EDGE);drain.finish(C_EDGE)
# Chevron warning boards placed on safe shoulder; geometry original, no
# protected images. Yellow chevron shape sits on dark square panel.
signpole=Batch('MF_ChevronPosts',metal);signface=Batch('MF_ChevronBoards',dark);chev=Batch('MF_ChevronYellow',yellow)
for s in list(range(1060,1350,34))+list(range(1450,1760,38)):
    p,h=frame(s);side=1 if route[s]['curvature_1_per_m']<0 else -1
    q=at(s,side*7.1,0);travel=Vector((cos(h),sin(h),0));lat=Vector((-sin(h),cos(h),0))
    signpole.cube(q+Vector((0,0,.82)),(.095,.095,1.8),h)
    signface.cube(q+Vector((0,0,1.91)),(.09,.97,.78),h)
    # Two thick diagonal chevron segments run on road-facing plane.
    a=q-travel*.053+lat*.30+Vector((0,0,2.19))
    b=q-travel*.053-lat*.13+Vector((0,0,1.91))
    c=q-travel*.053+lat*.30+Vector((0,0,1.63))
    if side<0:
        a=q-travel*.053-lat*.30+Vector((0,0,2.19))
        b=q-travel*.053+lat*.13+Vector((0,0,1.91))
        c=q-travel*.053-lat*.30+Vector((0,0,1.63))
    # broad rectangles made with tubes, slight rounding on edge below visibility.
    chev.tube(a,b,.062,.062,4);chev.tube(b,c,.062,.062,4)
signpole.finish(C_EDGE);signface.finish(C_EDGE);chev.finish(C_EDGE)
# Terrain cut rock clusters with varied, faceted geometry.
rock_batch=Batch('MF_LooseCutRock',stone)
rock_ground=[]
# Fitted angular rocks: align to slope tangent, embed the base deliberately.
# Keep roots above the roadway, avoid hovering on very steep cut slopes.
for j in range(190):
    st=rng.randint(825,1875);side=1 if rng.random()<.90 else -1;lat=rng.uniform(11.6,36)*side
    p=at(st,lat);z=terrain_h(p.x,p.y)
    gx=(terrain_h(p.x+.7,p.y)-terrain_h(p.x-.7,p.y))/1.4
    gy=(terrain_h(p.x,p.y+.7)-terrain_h(p.x,p.y-.7))/1.4
    N=Vector((-gx,-gy,1)).normalized();A=N.cross(Vector((0,1,0)))
    if A.length<.07:A=N.cross(Vector((1,0,0)))
    A.normalize();B=N.cross(A)
    scale=Vector((rng.uniform(.60,2.20),rng.uniform(.45,1.40),rng.uniform(.35,.85)))
    if rng.random()<.18:scale*=1.5
    origin=Vector((p.x,p.y,z))-N*(scale.z*.48+.32)
    ring=12;V=[]
    for k,h in enumerate((-.62,-.1,.34,.63)):
        for i in range(ring):
            angle=2*pi*i/ring;rr=rng.uniform(.78,1.19)*(.78 if k in (0,3) else 1.)
            V.append(origin+A*(cos(angle)*scale.x*rr)+B*(sin(angle)*scale.y*rr)+N*(h*scale.z+rng.uniform(-.14,.14)*scale.z))
    F=[]
    for k in range(3):
        for i in range(ring):
            a=k*ring+i;b=k*ring+(i+1)%ring
            F.extend([(a,b,b+ring),(a,b+ring,a+ring)])
    V.append(origin+N*scale.z*.83);tip=len(V)-1
    for i in range(ring):F.append((3*ring+i,3*ring+(i+1)%ring,tip))
    rock_batch.add(V,F)
    rock_ground.append(min(v.z-terrain_h(v.x,v.y) for v in V))
assert max(rock_ground)<0.12, max(rock_ground)
rock_batch.finish(C_ROCKS)
# Village cluster: stepped individual vernacular dwellings, gabled grey roof,
# stone plinth, shutters, eaves, drainage and small forecourts. Original study.
houses={key:Batch('MF_Village_'+key,m) for key,m in [
    ('Plaster',plaster),('Stone',stone),('Tile',zinc),('Wood',beam),('Glass',glass),('Door',door),('Trim',metal)]}
for idx,(station,side,w,d,c,h,z) in enumerate(lotlist):
    L=Vector((cos(h),sin(h),0));U=Vector((-sin(h),cos(h),0))
    C=Vector((c.x,c.y,z));H=3.0+(idx%2)*.65;rise=1.65
    def pos(x,y,z):return C+L*x+U*y+Vector((0,0,z))
    def box(key,x,y,z,Lx,Ly,Lz):houses[key].cube(pos(x,y,z),(Lx,Ly,Lz),h)
    # Local road-facing facade is y negative. Layered foundation, terrace slab,
    # real eaves, doors and window trims integrated in the facade.
    box('Stone',0,0,-.35,w+1.0,d+1.0,.8)
    box('Plaster',0,0,H/2,w,d,H)
    box('Stone',0,-d/2-.035,.52,w,.18,1.0)
    boxes=[-w*.32,w*.25]
    for wx in boxes:
        box('Wood',wx,-d/2-.075,1.84,1.46,.10,1.15)
        box('Glass',wx,-d/2-.14,1.84,1.28,.075,1.04)
        for dx in (-.48,0,.48):box('Wood',wx+dx,-d/2-.19,1.84,.045,.04,1.04)
        box('Wood',wx,-d/2-.19,1.84,1.28,.04,.052)
        box('Stone',wx,-d/2-.20,1.22,1.58,.36,.15)
    box('Wood',-.32,-d/2-.075,1.16,1.55,.15,2.32)
    box('Door',-.32,-d/2-.16,1.04,1.25,.09,2.06)
    box('Wood',-.32,-d/2-.25,2.22,1.66,.34,.14)
    for y in (-d/2,d/2):
        box('Wood',0,y,H-.11,w+.38,.28,.18)
        for j in range(0,int(w/.73)+1):
            x=-w/2+j*.73
            box('Wood',x,y,H-.21,.12,.73,.19)
    # Gable wall with non-overlapping triangular faces.
    for xx in (-w/2,w/2):
        houses['Plaster'].add([pos(xx,-d/2,H),pos(xx,d/2,H),pos(xx,0,H+rise)],[(0,1,2)] if xx>0 else [(2,1,0)])
    # Roof skins + rounded tile ridges in courses. Ridge along house length.
    for k in (-1,1):
        houses['Tile'].add([pos(-w/2-.38,0,H+rise),pos(w/2+.38,0,H+rise),
            pos(w/2+.38,k*(d/2+.40),H-.08),pos(-w/2-.38,k*(d/2+.40),H-.08)],
            [(0,1,2,3)] if k<0 else [(3,2,1,0)])
        for j in range(int((w+.76)/.25)+1):
            x=-w/2-.32+j*.25
            A=pos(x,0,H+rise+.035);B=pos(x,k*(d/2+.42),H-.005)
            houses['Tile'].tube(A,B,.066,.083,7)
    houses['Tile'].tube(pos(-w/2-.46,0,H+rise+.09),pos(w/2+.46,0,H+rise+.09),.13,.13,9)
    # Chimney and rainwater pipe.
    box('Stone',w*.30,d*.24,H+rise-.16,.62,.54,1.8)
    box('Tile',w*.30,d*.24,H+rise+.77,.81,.68,.13)
    houses['Trim'].tube(pos(w/2-.07,-d/2-.26,H-.1),pos(w/2-.07,-d/2-.26,-.04),.045,.045,7)
    # Roadside front court and retaining step founded on terrace.
    box('Stone',0,-d/2-1.0,-.08,w+1.4,2.1,.34)
    for j in range(2):box('Stone',-.32,-d/2-1.3-j*.36,-.12-j*.14,1.8,.44,.21)
    box('Wood',w*.28,-d/2-1.1,.62,1.46,.55,.12)
    for x in (-.53,.53):box('Wood',w*.28+x,-d/2-1.1,.31,.09,.42,.62)
for b in houses.values():b.finish(C_VILLAGE)
# Original foliage geometry using CC0 atlas samples: no imported tree meshes.
# atlas coordinates are normalized from pixel rectangles, only selected
# opaque leaf/twig regions are used, not the padded outside regions.
LEAF_UV=(25/1024,1-965/1024,419/1024,1-51/1024)
PINE_UV=(30/1024,1-427/1024,207/1024,1-61/1024)
prototypes=[]
def proto(kind,k,far=False):
    rr=random.Random(800+kind*30+k+int(far)*503)
    name=f'MF_Tree_{kind}_{k}'+('_mid' if far else '')
    branches=Batch(name+'_Trunk',bark);cards=Batch(name+'_Leaves',leafs[kind])
    H=rr.uniform(5.8,8.6) if kind!=3 else rr.uniform(7.1,11.3)
    W=rr.uniform(2.6,4.5) if kind!=3 else rr.uniform(2.5,3.9)
    lean=Vector((rr.uniform(-.65,.65),rr.uniform(-.65,.65),0))
    trunk=[Vector((lean.x*t*t,lean.y*t*t,H*t)) for t in (0,.18,.38,.57,.76,1.)]
    for i in range(len(trunk)-1):
        r=.17*(1-i/5)+.025
        branches.tube(trunk[i],trunk[i+1],r,max(.012,r-.041),8 if not far else 5)
    nbranch=15 if far else 19
    phase=rr.random()*2*pi
    for j in range(nbranch):
        t=.36+.56*(j/(nbranch-1));angle=j*2.399963+phase+rr.uniform(-.27,.27)
        a=Vector((lean.x*t*t,lean.y*t*t,H*t))
        if kind==3:
            bwidth=W*(1-t)*1.65
        else:bwidth=W*max(.16,sin((t-.27)*pi/.86))*rr.uniform(.80,1.18)
        radial=Vector((cos(angle),sin(angle),0))
        b=a+radial*bwidth+Vector((0,0,rr.uniform(.0,.75)))
        branches.tube(a,b,.052*(1-t)+.014,.012,6 if not far else 5)
        count=5 if far else 7
        for q in range(count):
            u=(q+1)/(count+1)
            aa=a+(b-a)*u
            az=angle+(-1 if q%2 else 1)*rr.uniform(.48,1.12)
            branchdir=Vector((cos(az),sin(az),rr.uniform(.18,.62))).normalized()
            bb=aa+branchdir*rr.uniform(.50,1.10)*(1 if kind!=3 else .87)
            if not far:branches.tube(aa,bb,.015,.006,5)
            for m in range(6 if far else 8):
                A=aa+(bb-aa)*(m/(6 if far else 8))
                d=branchdir+Vector((rr.uniform(-.5,.5),rr.uniform(-.5,.5),rr.uniform(.06,.55)))
                d.normalize()
                length=rr.uniform(.65,1.12) if far else rr.uniform(.46,.94)
                B=A+d*length
                uv=PINE_UV if kind==3 else LEAF_UV
                width=length*(.46 if kind==3 else .53)
                cards.pane(A,B,width,rr.uniform(-1.25,1.25),uv)
                if not far or m%2==0:cards.pane(A,B,width,rr.uniform(1.05,2.85),uv)
    objs=[branches.finish(C_PROTO,True),cards.finish(C_PROTO)]
    for o in objs:
        if o:
            o.hide_render=True;o.hide_set(True)
    prototypes.append(dict(name=name,kind=kind,far=far,height=H,objects=objs))

for kind in range(4):
    for k in range(2):proto(kind,k,False)
    proto(kind,0,True)
# Sparse shrubs, saplings made with smaller versions of original tree geometry.
proto_rng=random.Random(43107)
placements=[]
gridstep=5.9
def within_lot(x,y,margin=1.0):
    for s,side,w,d,c,h,z in lotlist:
        dx=x-c.x;dy=y-c.y;u=dx*cos(h)+dy*sin(h);v=-dx*sin(h)+dy*cos(h)
        if abs(u)<w/2+margin and abs(v)<d/2+margin:return True
    return False
for iy in range(int((ymax-ymin)/gridstep)):
    for ix in range(int((xmax-xmin)/gridstep)):
        x=xmin+(ix+.5)*gridstep+proto_rng.uniform(-3.1,3.1);y=ymin+(iy+.5)*gridstep+proto_rng.uniform(-3.1,3.1)
        s,d,side,z=near(x,y)
        if d<10.5 or s<START-70 or s>END+70 or d>275 or within_lot(x,y,5):continue
        # Cliff gaps with exposed mineral; clustered copses based on macro noise.
        slope=max(abs(terrain_h(x+1,y)-terrain_h(x-1,y)),abs(terrain_h(x,y+1)-terrain_h(x,y-1)))/2
        if slope>1.85 or (side>0 and d<16 and proto_rng.random()<.79):continue
        cluster=noise2(x,y,43,14)
        probability=(.91 if d<105 else .69)*(.66+.34*smooth(-.3,.45,cluster))
        if proto_rng.random()>probability:continue
        far=d>59
        # Regional mixture: deciduous hillside with scattered conifers and
        # autumn tones, varied size and azimuth. Not a botanical survey.
        kind=proto_rng.choices([0,1,2,3],[.50,.23,.12,.15])[0]
        choices=[p for p in prototypes if p['kind']==kind and p['far']==far]
        q=proto_rng.choice(choices)
        scale=proto_rng.uniform(.78,1.47)*(proto_rng.uniform(.56,.88) if proto_rng.random()<.09 else 1.)
        z=terrain_h(x,y)-.23
        yaw=proto_rng.random()*2*pi
        sy=scale*proto_rng.uniform(.85,1.2)
        for o in q['objects']:
            if not o:continue
            copy=bpy.data.objects.new(o.name+'_Instance',o.data);C_FLORA.objects.link(copy)
            copy.location=(x,y,z);copy.rotation_euler[2]=yaw;copy.scale=(scale,sy,scale)
        placements.append((q['name'],x,y,z,yaw,scale,sy,scale))
# Near-road understory, smaller saplings; keep exact asphalt free.
for s in range(START+5,END-4,4):
    for side in (-1,1):
        if proto_rng.random()<.35:continue
        p=at(s,side*proto_rng.uniform(9.7,15.3))
        if within_lot(p.x,p.y,4):continue
        z=terrain_h(p.x,p.y)-.12
        q=proto_rng.choice([k for k in prototypes if k['kind'] in (0,1,3) and k['far']])
        a=proto_rng.uniform(.18,.42);yaw=proto_rng.random()*2*pi
        for o in q['objects']:
            if o:
                obj=bpy.data.objects.new(o.name+'_Understory',o.data);C_FLORA.objects.link(obj);obj.location=(p.x,p.y,z);obj.rotation_euler[2]=yaw;obj.scale=(a,a,a)
        placements.append((q['name'],p.x,p.y,z,yaw,a,a,a))
# Dense irregular low understory bordering the exposed rock bank.
for st in range(START+6,END-6,3):
    for offset in (12.0,17.1,23.8):
        if proto_rng.random()<.48:continue
        p=at(st,offset+proto_rng.uniform(-1.6,1.6))
        if within_lot(p.x,p.y,4):continue
        _,d,_,_=near(p.x,p.y)
        if d<9.0:continue
        zz=terrain_h(p.x,p.y)-.16
        q=proto_rng.choice([k for k in prototypes if k['kind'] in (0,1,3) and k['far']])
        a=proto_rng.uniform(.22,.57);yaw=proto_rng.random()*2*pi
        for o in q['objects']:
            if o:
                obj=bpy.data.objects.new(o.name+'_CutShrub',o.data);C_FLORA.objects.link(obj);obj.location=(p.x,p.y,zz);obj.rotation_euler[2]=yaw;obj.scale=(a,a,a)
        placements.append((q['name'],p.x,p.y,zz,yaw,a,a,a))
# Foliage placement is separate from prototypes, supports UE instancing later.
with (OUT/'vegetation_placements.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['prototype','x_m','y_m','z_m','yaw_rad','sx','sy','sz'])
    for r in placements:w.writerow([r[0],*[f'{v:.6f}' for v in r[1:]]])
print('Trees/shrubs placements',len(placements),flush=True)
# No intersection between the terrain cut and the known road corridor.
from mathutils.bvhtree import BVHTree
deps=bpy.context.evaluated_depsgraph_get();bv=[]
for o in C_TERRAIN.objects:
    if o.get('far_visual_only'):continue
    bounds=[o.matrix_world@Vector(v) for v in o.bound_box]
    lo=[min(p[i] for p in bounds) for i in range(2)];hi=[max(p[i] for p in bounds) for i in range(2)]
    bv.append((lo,hi,BVHTree.FromObject(o,deps)))
min_clear=1e6;protrude=[];samples=0
for s in range(START,END+1,5):
    for side in (-5.8,-2.9,0,2.9,5.8):
        p=at(s,side);hit_z=[]
        for lo,hi,tree in bv:
            if lo[0]-.01<=p.x<=hi[0]+.01 and lo[1]-.01<=p.y<=hi[1]+.01:
                hit,normal,idx,d=tree.ray_cast(Vector((p.x,p.y,500)),Vector((0,0,-1)))
                if hit is not None:hit_z.append(hit.z)
        if not hit_z:protrude.append([s,side,'no terrain hit']);continue
        clearance=p.z-max(hit_z);min_clear=min(min_clear,clearance);samples+=1
        if clearance<.015:protrude.append([s,side,clearance])
receipt=dict(road_game_stations_m=[START,END],road_width_m=11.6,road_corridor_samples=samples,minimum_road_above_terrain_m=min_clear,protrusions=protrude,asset_roots_min_nearest_center_m=min(near(x,y)[1] for _,x,y,z,a,sx,sy,sz in placements),
             woodland_instances=len(placements),tree_prototypes=len(prototypes),terrain_tiles=len(C_TERRAIN.objects),
             worst_rock_minimum_terrain_penetration_m=max(rock_ground),
             status='geometry check; not Unreal game validation')
(OUT/'terrain_receipt.json').write_text(json.dumps(receipt,indent=2))
print('ROAD CHECK',receipt,flush=True)
if protrude:print('Warning: road cut needs correction before acceptance',protrude[:10],flush=True)
# World and camera: directional sunlight, sky reflection/cloud variance, not
# a painted backdrop. Distant hills are actual meshes.
world=bpy.data.worlds.new('MF_Daylight');scene.world=world;world.use_nodes=True
n=world.node_tree.nodes;n.clear();l=world.node_tree.links
sky=n.new('ShaderNodeTexSky');sky.name='MF_Sky';sky.sky_type='NISHITA';sky.sun_elevation=math.radians(37);sky.sun_rotation=math.radians(210);sky.sun_disc=False
co=n.new('ShaderNodeTexCoord');cloud=noiseval(n,l,co.outputs['Normal'],7.5,4.);mask=ramp(n,l,cloud,.54,.76)
color=rgbmix(n,l,mask,sky.outputs[0],(2.2,2.4,2.6,1))
bg=n.new('ShaderNodeBackground');bg.name='MF_Background';bg.inputs['Strength'].default_value=.36;l.new(color,bg.inputs[0]);wo=n.new('ShaderNodeOutputWorld');l.new(bg.outputs[0],wo.inputs[0])
sd=bpy.data.lights.new('MF_Sun','SUN');sd.energy=2.8;sd.angle=math.radians(1.15);sd.color=(1.,.92,.79)
sun=bpy.data.objects.new('MF_Sun',sd);C_PREVIEW.objects.link(sun)
sun.rotation_euler=(math.radians(29),math.radians(-36),math.radians(48))
def camera(name,s,side,t,lookside,height=2.2,lookz=1.6,lens=27.):
    p=at(s,side,height);q=at(t,lookside,lookz)
    d=bpy.data.cameras.new(name);d.lens=lens;d.clip_end=5500
    o=bpy.data.objects.new(name,d);C_PREVIEW.objects.link(o);o.location=p;o.rotation_euler=(q-p).to_track_quat('-Z','Y').to_euler();return o
cam1=camera('MF_Drive_CutBank',1134,-1.7,1202,.2,2.35,4.1,27)
cam2=camera('MF_Drive_Village',1370,-1.7,1390,15.5,2.4,3.4,28)
cam3=camera('MF_Drive_Valley',1487,-1.7,1580,-.2,2.4,1.9,26)
# Elevated overview reveals the actual hairpins and relief, not a concept image.
cd=bpy.data.cameras.new('MF_Aerial');cd.lens=32;cd.clip_end=8000
aerial=bpy.data.objects.new('MF_Aerial',cd);C_PREVIEW.objects.link(aerial)
aerial.location=(60,-130,265);aerial.rotation_euler=(Vector((275,155,30))-aerial.location).to_track_quat('-Z','Y').to_euler()
scene.camera=cam1
# Save editable packed .blend before independent FBX exports.
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Miaofeng_800_1900_Study.blend'),compress=True)
def do_export(name,objs):
    bpy.ops.object.select_all(action='DESELECT')
    hidden=[]
    for o in objs:
        if o.hide_get():hidden.append(o);o.hide_set(False)
        o.select_set(True)
    if not objs:return None
    bpy.context.view_layer.objects.active=objs[0]
    p=OUT/'fbx'/name;p.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=str(p),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,bake_anim=False,path_mode='AUTO',use_mesh_modifiers=True)
    for o in hidden:o.hide_set(True)
    return dict(file='fbx/'+name,objects=len(objs),triangles=sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in objs),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
exports=[]
near_objs=sorted([o for o in C_TERRAIN.objects if not o.get('far_visual_only')],key=lambda o:o.name)
# Tiles in small batches to keep repository blobs manageable; no forced outputs.
for i in range(0,len(near_objs),2):exports.append(do_export(f'MF_Terrain_Part_{i//2:02d}.fbx',near_objs[i:i+2]))
exports.append(do_export('MF_FarRelief.fbx',[o for o in C_TERRAIN.objects if o.get('far_visual_only')]))
for name,collection in [('MF_Road.fbx',C_ROAD),('MF_SafetyEdge.fbx',C_EDGE),('MF_Village.fbx',C_VILLAGE),('MF_Rocks.fbx',C_ROCKS)]:
    exports.append(do_export(name,list(collection.objects)))
for q in prototypes:
    exports.append(do_export(q['name']+'.fbx',[o for o in q['objects'] if o]))
(OUT/'fbx_manifest.json').write_text(json.dumps(exports,indent=2))
manifest=dict(scope='800-1900m existing Miaofeng fictional game-course visual upgrade pilot',base='0.1.14+D08.P08.G06.A05',origin_world_m=list(org),layout='Original plausible mountain terrain and village, not surveyed',reference=['https://www.visitbeijing.com.cn/article/47QlOAgXRYn','https://www.visitbeijing.com.cn/article/4ACSrKgFWzP','https://www.bjmtg.gov.cn/mtg11J205/bmdt52/202409/8bfb3565e5dd4393af8d5b5b132d7f0d.shtml'],texture_license='CC0 Poly Haven; fetch locked original texture sources via texture_lock.json',weather='Blender material wetness and directional snow response; no physics; UE import not validated',terrain_receipt=receipt,prototype_count=len(prototypes),instance_count=len(placements),export_count=len(exports))
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False))
bpy.ops.object.select_all(action='DESELECT')
# First matched actual driving frame. Further day/dusk/wet/snow via render script.
scene.camera=cam1;scene.render.filepath=str(OUT/'01_cutbank_day.png')
bpy.ops.render.render(write_still=True)
