"""Normalize selected, actually assembled Poly Haven CC0 urban props, not copied scene screenshots.
Asset-local pivots; retained original UV/material maps; explicit source selection and weather layer."""
import bpy,sys,json,hashlib,math,bmesh
from pathlib import Path
from mathutils import Vector,Matrix
A=sys.argv[sys.argv.index('--')+1:];RAW=Path(A[0]);O=Path(A[1]);O.mkdir(parents=True,exist_ok=True);LOCK=json.loads((RAW/'furniture_source_lock.json').read_text())
for f in LOCK['files']:
 p=RAW/f['path'];assert p.stat().st_size==f['size'] and hashlib.md5(p.read_bytes()).hexdigest()==f['md5'],p
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.unit_settings.system='METRIC'
specs=[
 ('modular_street_seating','Bench',('crossbar','legs_double','legs_single','suspended_support_01','back_support_r','back_support_l','arm_rest_01','arm_rest_02','seat','seat_back')),
 ('metal_trash_can','Bin',('metal_trash_can','metal_trash_can_handle_left','metal_trash_can_handle_right')),
 ('metal_trash_can','BinRusted',('metal_trash_can_rust','metal_trash_can_rust_handle_left','metal_trash_can_rust_handle_right')),
 ('outdoor_table_chair_set_01','CafeSet',('outdoor_table_chair_set_01_chair_01','outdoor_table_chair_set_01_chair_02','outdoor_table_chair_set_01_table')),
 ('potted_plant_02','CafePlant',('potted_plant_02_pot','potted_plant_02_leaves','potted_plant_02_dirt')),
 ('street_lamp_01','PlazaLamp',('street_lamp_01',)),
 ('water_manhole_cover','Manhole',('water_manhole_cover_frame','water_manhole_cover'))]
def exposure(me):
 if 'Exposure' in me.color_attributes:return
 q=me.color_attributes.new(name='Exposure',type='FLOAT_COLOR',domain='CORNER')
 for p in me.polygons:
  for i in p.loop_indices:q.data[i].color=(max(0,p.normal.z),.35,.5,1)
def fix_degenerate(me):
 if not any(p.area<1e-10 for p in me.polygons):return 0
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.triangulate(bm,faces=list(bm.faces));bad=[f for f in bm.faces if f.calc_area()<1e-10]
 if bad:bmesh.ops.delete(bm,geom=bad,context='FACES_ONLY')
 bm.to_mesh(me);bm.free();me.update();return len(bad)
def material_weather(m,asset):
 if not m or not m.use_nodes:return
 if m.get('rush_source_asset'):return
 m['rush_source_asset']=asset;m['license']='CC0';m['source_url']='https://polyhaven.com/a/'+asset
 n=m.node_tree.nodes;l=m.node_tree.links
 p=next((i for i in n if i.type=='BSDF_PRINCIPLED'),None)
 if not p:return
 def orig(inp,other):
  if inp.is_linked:l.new(inp.links[0].from_socket,other)
  else:other.default_value=inp.default_value
 # Original diffuse UV, original roughness/normal/metal/alpha remain connected.
 w=n.new('ShaderNodeValue');w.name='Wetness';w.outputs[0].default_value=0
 sn=n.new('ShaderNodeValue');sn.name='SnowAmount';sn.outputs[0].default_value=0
 wet=n.new('ShaderNodeMixRGB');wet.name='RUSH_WetColor';wet.blend_type='MULTIPLY';l.new(w.outputs[0],wet.inputs[0]);orig(p.inputs['Base Color'],wet.inputs[1]);wet.inputs[2].default_value=(.65,.71,.70,1)
 geo=n.new('ShaderNodeNewGeometry');sep=n.new('ShaderNodeSeparateXYZ');l.new(geo.outputs['Normal'],sep.inputs[0]);r=n.new('ShaderNodeMapRange');r.clamp=True;r.interpolation_type='SMOOTHERSTEP';r.inputs['From Min'].default_value=.38;r.inputs['From Max'].default_value=.93;l.new(sep.outputs['Z'],r.inputs[0]);mul=n.new('ShaderNodeMath');mul.operation='MULTIPLY';l.new(sn.outputs[0],mul.inputs[0]);l.new(r.outputs[0],mul.inputs[1])
 snow=n.new('ShaderNodeMixRGB');snow.name='RUSH_SnowColor';l.new(mul.outputs[0],snow.inputs[0]);l.new(wet.outputs[0],snow.inputs[1]);snow.inputs[2].default_value=(.82,.86,.9,1);l.new(snow.outputs[0],p.inputs['Base Color'])
 rr=n.new('ShaderNodeMixRGB');rr.name='RUSH_WetRoughness';l.new(w.outputs[0],rr.inputs[0])
 old=p.inputs['Roughness']
 if old.is_linked:l.new(old.links[0].from_socket,rr.inputs[1])
 else:rr.inputs[1].default_value=(old.default_value,)*3+(1,)
 rr.inputs[2].default_value=(.28,.28,.28,1);l.new(rr.outputs[0],old)
receipts=[];allcols=[]
for asset,label,names in specs:
 src=RAW/asset/(asset+'_1k.blend')
 oldimg=set(bpy.data.images)
 with bpy.data.libraries.load(str(src.resolve()),link=False) as (a,b):
  assert set(names)<=set(a.objects),(asset,set(names)-set(a.objects));b.objects=list(names)
 tmp=bpy.data.collections.new('TMP_SOURCE');s.collection.children.link(tmp)
 obs=[o for o in b.objects if o and o.type=='MESH']
 for o in obs:
  tmp.objects.link(o);o.hide_render=False;o.hide_viewport=False;o.hide_set(False)
 bpy.context.view_layer.update()
 for im in set(bpy.data.images)-oldimg:
  if im.source!='FILE':continue
  file=RAW/asset/'textures'/Path(im.filepath).name;assert file.is_file(),(asset,im.name,file)
  im.filepath=str(file.resolve());im.reload();im.pack()
 allv=[o.matrix_world@v.co for o in obs for v in o.data.vertices];lo=Vector(tuple(min(v[k] for v in allv) for k in range(3)));hi=Vector(tuple(max(v[k] for v in allv) for k in range(3)))
 pivot=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,hi.z if label=='Manhole' else lo.z))
 col=bpy.data.collections.new('RUSH_V8_'+label);s.collection.children.link(col);parts=[]
 for o in obs:
  me=o.data.copy();me.transform(Matrix.Translation(-pivot)@o.matrix_world);me.update();ob=bpy.data.objects.new('RUSH_V8_'+label+'_'+o.name,me);col.objects.link(ob)
  # Dirt disk is original 53,894 faces; it does not need that density in a racing preview.
  orig=sum(len(p.vertices)-2 for p in me.polygons)
  if label=='CafePlant' and 'dirt' in o.name.lower():
   bpy.context.view_layer.objects.active=ob;mod=ob.modifiers.new('NearDirt_LOD','DECIMATE');mod.ratio=.04;bpy.ops.object.modifier_apply(modifier=mod.name);me=ob.data
  bad=fix_degenerate(me);exposure(me);assert me.uv_layers and me.materials and all(p.area>=1e-10 for p in me.polygons),(label,ob.name)
  for m in me.materials:
   material_weather(m,asset)
  ob['asset_group']=col.name;ob['source_license']='CC0'
  parts.append(dict(part=ob.name,source_triangles=orig,triangles=sum(len(p.vertices)-2 for p in me.polygons),degenerate_removed=bad,materials=[m.name for m in me.materials]))
 for o in obs:bpy.data.objects.remove(o,do_unlink=True)
 bpy.data.collections.remove(tmp);receipts.append(dict(asset=col.name,source=asset,metres_bounds=[list(lo-pivot),list(hi-pivot)],pivot_original=list(pivot),source_components=list(names),parts=parts))
 allcols.append(col)
 # Keep geometry accessible for export, but not rendered in other isolated model photos.
 for o in col.objects:o.hide_render=True;o.hide_set(True)
print('LIBRARY',[(x['asset'],sum(a['triangles'] for a in x['parts'])) for x in receipts],flush=True)
# Real turntable images consistent neutral lighting.
world=bpy.data.worlds.new('PropReviewWorld');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.38,.42,.47,1);world.node_tree.nodes['Background'].inputs[1].default_value=.6;s.world=world
camdata=bpy.data.cameras.new('PropReviewCamera');cam=bpy.data.objects.new('PropReviewCamera',camdata);s.collection.objects.link(cam);camdata.type='ORTHO';s.camera=cam
for name,col,power,pt in [('Key',(1,.88,.74),950,(3,-4,6)),('Fill',(.72,.82,1),450,(-4,-2,3)),('Rim',(1,.96,.89),700,(2,4,6))]:
 d=bpy.data.lights.new(name,'AREA');d.energy=power;d.color=col;d.shape='DISK';d.size=4;o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pt;o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
s.render.engine='CYCLES';s.cycles.samples=32;s.cycles.use_denoising=False;s.render.resolution_x=720;s.render.resolution_y=720;s.render.resolution_percentage=100;s.render.threads_mode='FIXED';s.render.threads=5
# Render backdrop plane only, not part of candidate geometry.
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.035));ground=bpy.context.object;ground.name='ReviewOnlyGround';mat=bpy.data.materials.new('ReviewOnlyGround');mat.use_nodes=True;mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.18,.20,.22,1);ground.data.materials.append(mat)
for c in allcols:
 for o in c.objects:o.hide_render=False;o.hide_set(False)
 # Actual camera ensures the shallow cover visible from above.
 e=next(e for e in receipts if e['asset']==c.name);lo,hi=map(Vector,e['metres_bounds']);mid=(lo+hi)/2;dim=max(hi-lo);view=Vector((1.6,-2.8,1.3 if 'Manhole' not in c.name else 4.5));cam.location=mid+view*max(dim,1);cam.rotation_euler=(mid-cam.location).to_track_quat('-Z','Y').to_euler();camdata.ortho_scale=dim*1.45;s.render.filepath=str(O/(c.name+'.png'));bpy.ops.render.render(write_still=True)
 for o in c.objects:o.hide_render=True;o.hide_set(True)
for i in bpy.data.images:
 if i.source=='FILE' and i.users and not i.packed_file:raise RuntimeError(('missing packed source',i.name,i.filepath))
bpy.ops.wm.save_as_mainfile(filepath=str(O/'RUSH_V8_Real_Urban_Props.blend'),compress=True)
(O/'furniture_geometry_receipt.json').write_text(json.dumps(receipts,indent=2)+'\n')
