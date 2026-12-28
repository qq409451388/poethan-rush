"""Actual albedo+alpha renders of CC0-derived LOD0 mesh prototypes, then crossed far cards.
No photographic backplate or generated AI image. LOD3 is far only, engine behavior unverified."""
import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Vector
OUT=Path(sys.argv[sys.argv.index('--')+1]).resolve();OUT.mkdir(parents=True,exist_ok=True);s=bpy.context.scene
s.render.engine='CYCLES';s.cycles.samples=12;s.cycles.use_denoising=False;s.render.resolution_x=512;s.render.resolution_y=512;s.render.resolution_percentage=100;s.render.threads_mode='FIXED';s.render.threads=6;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.render.film_transparent=True;s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=0.;s.view_settings.gamma=1.
camdata=bpy.data.cameras.new('AlbedoOrtho');camdata.type='ORTHO';cam=bpy.data.objects.new('AlbedoOrtho',camdata);s.collection.objects.link(cam);s.camera=cam
# Capture unlit albedo with actual alpha; original editable shader library is not overwritten.
for m in list(bpy.data.materials):
 if not m.name.startswith('MF_V5_') or not m.use_nodes:continue
 n=m.node_tree.nodes;l=m.node_tree.links;p=next(q for q in n if q.type=='BSDF_PRINCIPLED');o=next(q for q in n if q.type=='OUTPUT_MATERIAL')
 e=n.new('ShaderNodeEmission');e.inputs['Strength'].default_value=1.
 if p.inputs['Base Color'].is_linked:l.new(p.inputs['Base Color'].links[0].from_socket,e.inputs['Color'])
 else:e.inputs['Color'].default_value=p.inputs['Base Color'].default_value
 if p.inputs['Alpha'].is_linked:
  tr=n.new('ShaderNodeBsdfTransparent');q=n.new('ShaderNodeMixShader');l.new(p.inputs['Alpha'].links[0].from_socket,q.inputs[0]);l.new(tr.outputs[0],q.inputs[1]);l.new(e.outputs[0],q.inputs[2]);l.new(q.outputs[0],o.inputs[0])
 else:l.new(e.outputs[0],o.inputs[0])
rec=[]
for name in ('Broadleaf_A','Broadleaf_B','Pine_A','Pine_B','Pine_C'):
 c=bpy.data.collections['MF_V5_'+name+'_LOD0'];pts=[Vector(v) for ob in c.objects for v in ob.bound_box]
 lo=Vector(tuple(min(v[i] for v in pts) for i in range(3)));hi=Vector(tuple(max(v[i] for v in pts) for i in range(3)));center=(lo+hi)*.5
 scale=max(hi.x-lo.x,hi.y-lo.y,hi.z-lo.z)*1.14;camdata.ortho_scale=scale
 for o in bpy.data.objects:
  if o.type=='MESH':o.hide_render=True;o.hide_set(True)
 for o in c.objects:o.hide_render=False;o.hide_set(False)
 views=[]
 for angle,vec in [(0,Vector((0,-1,0))),(90,Vector((1,0,0)))]:
  cam.location=center+vec*12;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
  f=OUT/f'MF_V5_{name}_view{angle}_albedo.png';s.render.filepath=str(f);bpy.ops.render.render(write_still=True)
  views.append(dict(angle=angle,file=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
 rec.append(dict(species=name,source='actual LOD0 albedo and alpha orthographic render; no baked light',size_m=scale,center_m=list(center),views=views))
# Rebuild clean crossed card scene from actual render files, preserving local tree pivot.
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=1
for e in rec:
 name='MF_V5_'+e['species']+'_LOD3';C=bpy.data.collections.new(name);s.collection.children.link(C);center=Vector(e['center_m']);r=e['size_m']/2
 for v in e['views']:
  if v['angle']==0:U=Vector((1,0,0))
  else:U=Vector((0,1,0))
  V=Vector((0,0,1));verts=[center-U*r-V*r,center+U*r-V*r,center+U*r+V*r,center-U*r+V*r]
  me=bpy.data.meshes.new(name+'_'+str(v['angle']));me.from_pydata([tuple(q) for q in verts],[],[(0,1,2,3)]);me.update()
  o=bpy.data.objects.new(me.name,me);C.objects.link(o)
  uv=me.uv_layers.new(name='UV0');u=[(0,0),(1,0),(1,1),(0,1)]
  for k,x in enumerate(u):uv.data[k].uv=x
  ex=me.color_attributes.new(name='Exposure',type='FLOAT_COLOR',domain='CORNER')
  for q in ex.data:q.color=(.45,.65,.55,1)
  m=bpy.data.materials.new(name+'_View'+str(v['angle']));m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links
  t=n.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(OUT/v['file']),check_existing=True);t.image.pack()
  p=n.new('ShaderNodeBsdfPrincipled');l.new(t.outputs['Color'],p.inputs['Base Color']);l.new(t.outputs['Alpha'],p.inputs['Alpha']);p.inputs['Roughness'].default_value=.76
  # Dynamic wet and snow tint only; cannot reproduce full 3D snow accumulation on far proxy.
  wet=n.new('ShaderNodeValue');wet.name='Wetness';wet.outputs[0].default_value=0
  snow=n.new('ShaderNodeValue');snow.name='SnowAmount';snow.outputs[0].default_value=0
  w=n.new('ShaderNodeMixRGB');w.blend_type='MULTIPLY';l.new(wet.outputs[0],w.inputs[0]);l.new(t.outputs['Color'],w.inputs[1]);w.inputs[2].default_value=(.57,.62,.65,1)
  q=n.new('ShaderNodeMath');q.operation='MULTIPLY';l.new(snow.outputs[0],q.inputs[0]);q.inputs[1].default_value=.38
  a=n.new('ShaderNodeMixRGB');l.new(q.outputs[0],a.inputs[0]);l.new(w.outputs[0],a.inputs[1]);a.inputs[2].default_value=(.80,.87,.92,1);l.new(a.outputs[0],p.inputs['Base Color'])
  outn=n.new('ShaderNodeOutputMaterial');l.new(p.outputs[0],outn.inputs[0]);me.materials.append(m);o['far_only']=True;o.hide_render=True;o.hide_set(True)
 e['mesh_triangles']=4;e['role']='crossed-plane LOD3 far candidate; inspect silhouette; not engine-tested'
(OUT/'impostor_receipt.json').write_text(json.dumps(rec,indent=2))
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Miaofeng_V5_Tree_Impostor_Library.blend'),compress=True)
print('Actual LOD3 cards with 10 albedo/alpha renders',flush=True)
