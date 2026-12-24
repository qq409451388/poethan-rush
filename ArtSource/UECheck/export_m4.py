from pathlib import Path
import bpy
import numpy as np
import sys

here=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(here.parent/'m4-desktop.glb'))
sc=bpy.context.scene
bpy.context.view_layer.update()
parts={}
for ob in sc.objects:
    if ob.type!='MESH': continue
    print('ORIG', ob.name,ob.data.name, ob.data.materials[0].name,len(ob.data.vertices))
    cn=np.empty(3*len(ob.data.loops),dtype='f')
    ob.data.corner_normals.foreach_get('vector',cn)
    cn=cn.reshape(-1,3)@np.array(ob.matrix_world.to_3x3().normalized()).T
    ob.data.transform(ob.matrix_world)
    v=np.empty(len(ob.data.vertices)*3,dtype=np.float32)
    ob.data.vertices.foreach_get('co',v)
    v=v.reshape(-1,3)
    p=v[:,[1,0,2]]*[-1,-1,1]
    parts[int(ob.name.split('_')[-1])] = (ob,p,cn[:,[1,0,2]]*[-1,-1,1])
allp=np.concatenate([a for ob,a,cn in parts.values()])
scale=480./np.ptp(allp[:,0])
def limits(a): return np.stack([a.min(axis=0),a.max(axis=0)])
def mid(a): return limits(a).mean(axis=0)
def corners(a): return (a[:,0]<0).astype(int)*2+(a[:,1]>0).astype(int)
tyre=parts[34][1]
centers=np.stack([mid(tyre[corners(tyre)==j]) for j in range(4)])
origin=centers.mean(axis=0)
origin[2]=tyre[:,2].min()
centers=(centers-origin)*scale
print('OH',scale,origin,centers,limits((allp-origin)*scale))
for i,(ob,p,cn) in parts.items():
    p=(p-origin)*scale
    parts[i]=ob,p,cn
    if i in (32,33,34):
        for j in (0,1,2,3):
            a=p[corners(p)==j]
            print('AREA',i,j,limits(a).round(2).flatten().tolist(),mid(a).round(2).tolist(), np.percentile(np.linalg.norm((a-mid(a))[:,[0,2]],axis=1),[1,50,75,90,99,100]))
    if i in (14,26,13,20,22,24):
        q=p[(p[:,0]<-180)&(np.abs(p[:,1])<33)]
        if len(q): print('TRUNK',i,limits(q).round(2).flatten().tolist())

# Normalize the slight nose-up attitude of the source so four patches meet Z=0.
nom=np.array([[143,-79.06,36.34],[143,79.06,36.34],[-143,-81.84,37.17],[-143,81.84,37.17]])
sc.unit_settings.system='METRIC'
sc.unit_settings.scale_length=.01
def pose(p):
    p=p.copy()
    p[:,2]-=.006283*(p[:,0]+143)
    return p
palette={
    'Paint':(0.84,.035,.012),'Carbon':(.02,.027,.038),'Glass':(.009,.018,.026),
    'Lens':(.06,.08,.09),'Chrome':(.48,.51,.52),'Interior':(.047,.045,.039),
    'TailLight':(1,.004,.01),'Reflector':(.43,.002,.004),'Headlight':(.85,.95,1),
    'Plastic':(.01,.012,.015),'Grille':(.034,.04,.053),'Brake':(.91,.036,.015),
    'Tyre':(.009,.010,.013),'Rim':(.58,.61,.66),'RimInner':(.053,.06,.07),'Disc':(.2,.19,.18),
    'Plate':(.004,.008,.02),'PlateText':(.9,.9,.96)
}
slots={4:'Carbon',5:'Grille',6:'Paint',7:'Paint',8:'Interior',9:'Grille',
    11:'Plastic',12:'Plastic',13:'Lens',14:'Chrome',15:'Interior',16:'Chrome',17:'TailLight',
    20:'Plastic',22:'Grille',23:'Carbon',24:'Grille',25:'Glass',26:'Chrome',27:'Headlight',
    28:'Paint',29:'Reflector',30:'Grille',32:'Brake'}
mats={}
for k,rgb in palette.items():
    m=bpy.data.materials.new(k)
    m.diffuse_color=(*rgb,1.)
    m.use_nodes=True
    bsdf=m.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value=(*rgb,1.)
    if k in ('Paint','Rim','RimInner','Chrome','Disc','Grille','Glass','Carbon'):
        bsdf.inputs['Roughness'].default_value=.21
        bsdf.inputs['Metallic'].default_value=.45
    if k in ('Headlight','TailLight'):
        bsdf.inputs['Emission Color'].default_value=(*rgb,1.)
        bsdf.inputs['Emission Strength'].default_value=2.
    if k=='Lens':bsdf.inputs['Alpha'].default_value=.21
    mats[k]=m

class Asset:
    def __init__(self,name):
        self.name=name
        self.pos=[]
        self.norm=[]
        self.uv=[]
        self.mat=[]
    def tris(self,coords,normals,uv,mat):
        self.pos.append(coords)
        self.norm.append(normals)
        self.uv.append(uv)
        self.mat.extend(([mat]*len(coords)) if isinstance(mat,str) else mat)
    def write(self,repair=None,drop=None):
        p=np.concatenate(self.pos)
        n=np.concatenate(self.norm)
        uv=np.concatenate(self.uv)
        # Blender +Y points toward the object left in the FBX basis.
        p[:,:]*=[1,-1,1]
        n[:,:]*=[1,-1,1]
        flat=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
        mask=np.linalg.norm(flat,axis=1)>0.0002
        if drop is not None:mask[drop]=False
        dots=np.sum(flat*n.mean(axis=1),axis=1)
        print('WINDING',self.name,np.mean(dots[mask]>0),'valid',mask.sum())
        # Preserve topology where adjacent faces share positions, leave per-loop
        # normals and UVs intact across hard edges.
        p,n,uv=p[mask],n[mask],uv[mask]
        mat=np.asarray(self.mat)[mask]
        v,f=np.unique(np.round(p.reshape(-1,3),5),axis=0,return_inverse=True)
        f=f.reshape(-1,3)
        if repair is not None:
            f[repair]=len(v)+np.arange(len(repair)*3).reshape(-1,3)
            v=np.concatenate((v,p[repair].reshape(-1,3)))
            normals=flat[mask][repair]
            normals/=np.linalg.norm(normals,axis=1)[:,None]
            n[repair]=normals[:,None,:]
            uv[repair]=[[0,0],[.5,0],[0,.5]]
        data=bpy.data.meshes.new(self.name)
        data.from_pydata(v.tolist(),[],f.tolist())
        slots=list(dict.fromkeys(mat.tolist()))
        for k in slots:data.materials.append(mats[k])
        data.polygons.foreach_set('material_index',np.array([slots.index(k) for k in mat],dtype=np.int32))
        data.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool))
        data.update()
        layer=data.uv_layers.new(name='UV0')
        layer.data.foreach_set('uv',np.array(uv.reshape(-1),dtype='f'))
        data.normals_split_custom_set(n.reshape(-1,3).tolist())
        data.calc_tangents()
        defects=[]
        for prop in ('normal','tangent','bitangent'):
            val=np.empty(len(data.loops)*3,dtype='f')
            data.loops.foreach_get(prop,val)
            unit=np.linalg.norm(val.reshape(-1,3),axis=1)
            zeros=np.flatnonzero((unit<.01)|(~np.isfinite(unit)))
            if len(zeros):
                print('BAD',self.name,prop,len(zeros),np.unique(mat[zeros//3],return_counts=True),unit.min())
                defects.extend(zeros//3)
        if defects:
            updated=np.unique(defects) if repair is None else np.union1d(repair,defects)
            if repair is None or len(repair)<len(updated)<35:
                bpy.data.meshes.remove(data)
                return self.write(updated,drop)
            remove=np.unique(defects)
            if drop is None and len(remove)<6:
                area=np.linalg.norm(flat[mask][remove],axis=1)*.5
                print('INSPECT',area,p[remove])
                if np.max(area)<.2:
                    bpy.data.meshes.remove(data)
                    return self.write(None,np.flatnonzero(mask)[remove])
        print('FIXED',self.name,'issues left:',len(defects))
        ob=bpy.data.objects.new(self.name,data)
        sc.collection.objects.link(ob)
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active=ob
        bpy.context.view_layer.update()
        result=bpy.ops.export_scene.fbx(filepath=str(here/(self.name+'.fbx')),
                use_selection=True, object_types={'MESH'}, axis_forward='-Z',axis_up='Y',
                apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',use_mesh_modifiers=False,
                mesh_smooth_type='FACE',use_tspace=True,add_leaf_bones=False,bake_anim=False,
                use_custom_props=False, path_mode='STRIP')
        print('ASSET',self.name,result,len(v),len(f),slots)
        return ob

body=Asset('Body')
wh=[Asset(label) for label in ['FL','FR','RL','RR']]
for i,(ob,p,cn) in parts.items():
    mesh=ob.data
    idx=np.empty(len(mesh.loops),dtype=np.int32)
    mesh.loops.foreach_get('vertex_index',idx)
    assert len(mesh.loops)==len(mesh.polygons)*3
    pos=p[idx].reshape(-1,3,3)
    n=cn.reshape(-1,3,3)
    # Triplanar fallback for solid-colour meshes, retaining the original UV
    # sets on badge, grille and other textured parts.
    axis=np.argmax(abs(n.mean(axis=1)),axis=1)
    uv=np.empty((len(pos),3,2),dtype='f')
    for j in range(3):
        keep=axis==j
        if np.any(keep):uv[keep]=pos[keep][:,:,[k for k in range(3) if k!=j]]/512+.5
    if mesh.uv_layers.active:
        olduv=np.empty(len(mesh.loops)*2,dtype='f')
        mesh.uv_layers.active.data.foreach_get('uv',olduv)
        olduv=olduv.reshape(-1,3,2)
        dv=olduv[:,1:]-olduv[:,0,None]
        keep=np.abs(dv[:,0,0]*dv[:,1,1]-dv[:,0,1]*dv[:,1,0])>1e-10
        uv[keep]=olduv[keep]
    if i not in (33,34):
        pos=pose(pos.reshape(-1,3)).reshape(-1,3,3)
        n[:,:,0]+=.006283*n[:,:,2]
        n/=np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1e-8)
        body.tris(pos,n,uv,slots[i])
        continue
    side=corners(pos.mean(axis=1))
    for j,wheel in enumerate(wh):
        keep=side==j
        q=pos[keep]-centers[j]
        layer='Tyre'
        if i==33:
            midpoints=q.mean(axis=1)
            radius=np.linalg.norm(midpoints[:,[0,2]],axis=1)
            outward=midpoints[:,1]*(-1 if j%2==0 else 1)
            layer=np.where(outward>10.3,'Rim',np.where((radius<22)&(outward<6),'Disc','RimInner')).tolist()
        wheel.tris(q,n[keep],uv[keep],layer)

# A shallow registration panel and high-contrast custom vector lettering.
def quad(pts,mat,offset):
    a=np.array([[-238.64+.173*z-offset,y,78.44+z] for y,z in pts])
    tri=pose(a)[[0,1,2,0,2,3]].reshape(2,3,3)
    n=np.tile(np.array([-0.986,0,.171]),(2,3,1))
    body.tris(tri,n,tri[:,:,[1,2]]/64+.5,mat)
def rect(y,z,w,h,mat='PlateText',offset=.12):
    quad([(y,z),(y+w,z),(y+w,z+h),(y,z+h)],mat,offset)
rect(-24,-6,48,12,'Plate',0)
for z in [-5.6,5.4]:rect(-23.6,z,47.2,.2)
for y in [-23.6,23.4]:rect(y,-5.6,.2,11.2)
font=['11110/10001/10001/11110/10100/10010/10001',
      '10001/10001/10001/10001/10001/10001/01110',
      '01111/10000/10000/01110/00001/00001/11110',
      '10001/10001/10001/11111/10001/10001/10001']
for j,letter in enumerate(font):
    for row,line in enumerate(letter.split('/')):
        for col,on in enumerate(line):
            if on=='0':continue
            y=(j*7.5+col-13.75)*1.14+.13*(3-row)
            z=(2.5-row)*1.02
            quad([(y,z),(y+1.14,z),(y+1.27,z+1.02),(y+.13,z+1.02)],'PlateText',.16)
exported=[obj.write() for obj in [body]+wh]
if 'preview' in sys.argv:
    from mathutils import Vector
    for ob in list(sc.objects):
        if ob not in exported:ob.hide_render=True
    for wheel,xyz in zip(exported[1:],nom):wheel.location=xyz*[1,-1,1]
    sc.render.engine='CYCLES'
    sc.cycles.samples=5
    sc.cycles.use_denoising=True
    sc.render.resolution_x=900;sc.render.resolution_y=500;sc.render.resolution_percentage=100
    sc.world=bpy.data.worlds.new('Studio')
    sc.world.color=(.6,.66,.72)
    def aim(ob,target):
        ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=10000)
    floor=bpy.context.active_object
    floor.data.materials.append(mats['Disc'])
    for x,y,z,power,span in [(-310,-100,420,6000000,370),(200,190,460,4000000,270),(-40,-630,170,3300000,390)]:
        bpy.ops.object.light_add(type='AREA',location=(x,y,z))
        l=bpy.context.active_object
        l.data.energy=power;l.data.size=span;aim(l,(0,0,53))
    bpy.ops.object.camera_add(location=(-760,-365,238))
    c=bpy.context.active_object
    c.data.lens=58;c.data.clip_start=1;c.data.clip_end=20000
    aim(c,(-72,0,64))
    sc.camera=c
    sc.render.filepath=str(here/'m4_back.png')
    bpy.ops.render.render(write_still=True)
    c.location=(750,-350,211)
    aim(c,(47,0,70))
    sc.render.filepath=str(here/'m4_front.png')
    bpy.ops.render.render(write_still=True)
