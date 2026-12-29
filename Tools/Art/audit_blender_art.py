"""Read-only inspection of a saved Blender candidate. Run: blender -b FILE --python audit_blender_art.py -- REPORT.json
Counts graph evidence, not final visual approval. Material name heuristics are explicitly reported.
"""
import bpy,json,sys,re
from pathlib import Path
from collections import Counter
from mathutils import Vector
def input_socket(node,name):
    return node.inputs.get(name)
def upstream(sock, seen=None):
    if not sock: return set()
    seen = seen or set()
    found=set()
    for link in sock.links:
        n=link.from_node
        if n.as_pointer() in seen: continue
        seen.add(n.as_pointer()); found.add(n.bl_idname)
        for i in n.inputs: found.update(upstream(i,seen))
    return found
def graph_types(tree):
    return sorted({n.bl_idname for n in tree.nodes}) if tree else []
def node_details(m):
    nt=m.node_tree if m.use_nodes else None
    ns=list(nt.nodes) if nt else []
    pr=[n for n in ns if n.bl_idname=='ShaderNodeBsdfPrincipled']
    rough=set();normal=set()
    for n in pr:
        rough.update(upstream(input_socket(n,'Roughness')))
        normal.update(upstream(input_socket(n,'Normal')))
    # Check any actual mix node whose connected branches include both shaders.
    leafmix=[]
    for n in ns:
        if n.bl_idname=='ShaderNodeMixShader' and len(n.inputs)>=3:
            a,b=upstream(n.inputs[1]),upstream(n.inputs[2])
            if ('ShaderNodeBsdfPrincipled'in a and 'ShaderNodeBsdfTranslucent'in b) or ('ShaderNodeBsdfPrincipled'in b and 'ShaderNodeBsdfTranslucent'in a):
                leafmix.append({'factor':float(n.inputs[0].default_value), 'linked':n.inputs[0].is_linked})
    outs=[n for n in ns if n.bl_idname=='ShaderNodeOutputMaterial']
    surface=set()
    for n in outs: surface.update(upstream(n.inputs.get('Surface')))
    return dict(name=m.name,users=m.users,node_types=graph_types(nt),
                connected_surface=sorted(surface),principled_connected='ShaderNodeBsdfPrincipled' in surface,
                roughness_upstream=sorted(rough),normal_upstream=sorted(normal),
                noise_roughness='ShaderNodeTexNoise' in rough,
                noise_bump='ShaderNodeTexNoise' in normal and 'ShaderNodeBump' in normal,
                voronoi_bump='ShaderNodeTexVoronoi' in normal and 'ShaderNodeBump' in normal,
                ambient_occlusion_connected='ShaderNodeAmbientOcclusion' in surface,
                leaf_mix=leafmix)
sc=bpy.context.scene
used={}
geo_nodes=[]
displace=[]
ocean=[]
for o in sc.objects:
    if o.hide_render: continue
    for s in o.material_slots:
        if s.material: used[s.material.name]=s.material
    for mod in o.modifiers:
        if mod.type=='NODES':
            geo_nodes.append({'object':o.name,'modifier':mod.name,'tree':mod.node_group.name if mod.node_group else None,'node_types':graph_types(mod.node_group)})
        elif mod.type=='DISPLACE':
            displace.append({'object':o.name,'name':mod.name,'strength':mod.strength,'texture_type':mod.texture.type if mod.texture else None,'vertex_group':mod.vertex_group})
        elif mod.type=='OCEAN':
            ocean.append({'object':o.name,'resolution':mod.resolution,'render_resolution':getattr(mod,'render_resolution',None),'wave_scale':mod.wave_scale})
details=[node_details(m) for m in used.values()]
leaf=[m for m in details if re.search(r'leaf|leav|foliage|palm.*(?:blade|frond)|frond|叶',m['name'],re.I)]
road=[m for m in details if re.search(r'asphalt|road|tarmac|沥青|路面',m['name'],re.I)]
metal=[m for m in details if re.search(r'rail|lamp|steel|metal|alumin|guard',m['name'],re.I)]
world=sc.world
skies=[];vols=[]
if world and world.node_tree:
    for n in world.node_tree.nodes:
        if n.bl_idname=='ShaderNodeTexSky':
            skies.append({'name':n.name,'type':n.sky_type,'elevation_rad':getattr(n,'sun_elevation',None),'intensity':getattr(n,'sun_intensity',None)})
for m in used.values():
    if m.node_tree:
        for n in m.node_tree.nodes:
            if n.bl_idname=='ShaderNodeVolumePrincipled':
                vols.append({'name':m.name,'density':float(n.inputs['Density'].default_value)})
cam=sc.camera
height=None;hit_name=None
if cam:
    try:
        hit,p,n,i,o,mat=sc.ray_cast(bpy.context.evaluated_depsgraph_get(),cam.matrix_world.translation,Vector((0,0,-1)),distance=100)
        if hit:
            height=cam.matrix_world.translation.z-p.z;hit_name=o.name
    except Exception as e: hit_name=str(e)
compositor=graph_types(sc.node_tree if sc.use_nodes else None)
data={'blender_version':bpy.app.version_string,'scene':sc.name,'engine':sc.render.engine,'view_transform':sc.view_settings.view_transform,'look':sc.view_settings.look,'resolution':[sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage],'samples':getattr(sc.cycles,'samples',None),'camera':{'name':cam.name if cam else None,'lens_mm':cam.data.lens if cam else None,'ray_hit_height_m':height,'ray_hit_object':hit_name},'mist_pass':{v.name:v.use_pass_mist for v in sc.view_layers},'compositor_types':compositor,'sky':skies,'volume_materials':vols,'material_counts':{'used_visible':len(details),'principled_connected':sum(m['principled_connected'] for m in details),'noise_roughness':sum(m['noise_roughness'] for m in details),'noise_bump':sum(m['noise_bump'] for m in details),'ao_connected':sum(m['ambient_occlusion_connected'] for m in details)},'leaf_candidates_by_name':leaf,'road_candidates_by_name':road,'metal_candidates_by_name':metal,'geometry_nodes':geo_nodes,'displace':displace,'ocean':ocean,'material_graphs':details}
p=Path(sys.argv[sys.argv.index('--')+1]);p.write_text(json.dumps(data,indent=2,ensure_ascii=False))
print('AUDIT:',p,data['material_counts'],data['engine'],data['view_transform'],data['look'],data['camera'])
