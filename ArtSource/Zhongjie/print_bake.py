"""Bake original shop prints on a unique UV sheet. No photographic artwork."""
import bpy
from blocks import letters
from model import ROOT,scene

# Twelve separate, padded print areas. Cycles projects only the ink/paper
# colour, so illumination and AO stay fully dynamic in the engine.
scene.unit_settings.scale_length=1
scene.render.engine='CYCLES'
scene.cycles.samples=1
scene.render.bake.use_selected_to_active=True
scene.render.bake.max_ray_distance=.12
scene.render.bake.cage_extrusion=.08
scene.render.bake.margin=6
scene.render.bake.margin_type='EXTEND'
verts,faces,indices=[],[],[]
def rect(x,y,z,w,h,ink):
    i=len(verts)
    verts.extend([(x,y,z),(x+w,y,z),(x+w,y+h,z),(x,y+h,z)])
    faces.append((i,i+1,i+2,i+3))
    indices.append(ink)

def mesh(name):
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.select_set(True)
    return obj

uv=[]
for i in range(12):
    x=(i%6)*.32
    rect(x,(i//6)*1.1,0,.3,1,0)
    u,v=(i%6+.074)/6,(i%6+.926)/6
    lo,hi=(i//6+.025)*.5,(i//6+.975)*.5
    uv.extend([(u,lo),(v,lo),(v,hi),(u,hi)])
low=mesh('Paper')
layer=low.data.uv_layers.new(name='Print sheet')
layer.data.foreach_set('uv',[c for pair in uv for c in pair])
target=bpy.data.materials.new('Bake only')
target.use_nodes=True
low.data.materials.append(target)
img=bpy.data.images.new('Print_Diffuse',width=1024,height=1024,alpha=False)
n=target.node_tree.nodes.new('ShaderNodeTexImage')
n.image=img
target.node_tree.nodes.active=n
verts,faces,indices=[],[],[]
for i,title in enumerate(('盛京','中街','书局','沈阳故宫','奉天','老北市','东关','钟楼','春夜','古城','花市','戏院')):
    x=(i%6)*.32
    start=len(verts)
    rect(x,0,.006,.3,1,0 if i<3 else 2+i%3)
    rect(x+.024,.038,.01,.252,.924,1)
    rect(x+.027,.04,.011,.246,.92,0 if i<3 else 5)
    # Hand-cut rooflines of the bell tower and a double-eaved gate.
    h=.077
    rect(x+.103,h,.019,.094,.05,2)
    rect(x+.136,h,.022,.028,.039,1)
    for k in range(1+i%3):
        h+=.047
        for j in range(12):
            w=.212-.027*k-.009*j
            rect(x+.15-w/2,h+.002*j,.02,w,.0021,1)
        rect(x+.106,h+.024,.021,.088,.023,2)
    rect(x+.064,.246,.021,.032,.032,3)
    rect(x+.07,.251,.023,.021,.021,0)
    rect(x+.075,.249,.024,.009,.024,3)
    size=min(.197,.54/len(title))
    for j,c in enumerate(title):
        for row,mask in enumerate(letters[c]):
            for col in range(31):
                if (mask>>col)&1:
                    rect(x+.15+size*(col/31-.5),.887-size*(j*1.145+(row+1)/31),.04,size/31,size/31,1)
    for k in range(start,len(verts)):
        u,v,w=verts[k]
        verts[k]=(u,v+(i//6)*1.1,w)
high=mesh('Ink and mount')
for i,rgb in enumerate([(.62,.5,.3),(.014,.013,.008),(.072,.135,.123),(.32,.026,.012),
                        (.22,.13,.071),(.77,.647,.447)]):
    m=bpy.data.materials.new('Ink %d'%i)
    m.use_nodes=True
    graph=m.node_tree
    em=graph.nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value=(*rgb,1)
    graph.links.new(em.outputs[0],graph.nodes.get('Material Output').inputs['Surface'])
    high.data.materials.append(m)
high.data.polygons.foreach_set('material_index',indices)
bpy.context.view_layer.objects.active=low
assert bpy.ops.object.bake(type='EMIT')=={'FINISHED'}
img.filepath_raw=str(ROOT/'Saved/Zhongjie/Print_Diffuse.png')
img.file_format='PNG'
img.save()
assert all(img.pixels[4*(row*1024+col)]>.025 for row in [45,557] for col in (84,255,426,596,766,938))
