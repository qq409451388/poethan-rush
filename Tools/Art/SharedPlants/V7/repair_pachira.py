"""Repair multi-object Pachira source grouping: shared root pivot, stem+leaves paired.
Replaces rejected leaf-only trial prototypes. Source locked Poly Haven CC0.
"""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
BASE=Path(__file__).resolve().parent;sys.path.insert(0,str(BASE));from lod_geometry import exposure,stats
A=sys.argv[sys.argv.index('--')+1:];src=Path(A[0]);lock=json.loads(Path(A[1]).read_text());O=Path(A[2]);O.mkdir(parents=True,exist_ok=True);s=bpy.context.scene
for e in lock:
 if e['asset']=='pachira_aquatica_01':
  p=src/e['file'];assert p.stat().st_size==e['bytes'] and hashlib.md5(p.read_bytes()).hexdigest()==e['md5']
# Keep actual previously constructed leaf material as it contains verified UV/alpha/weather.
leaf=bpy.data.materials['RUSH_V7_pachira_aquatica_01_leaves'];leaf.use_fake_user=True
for c in list(bpy.data.collections):
 if c.name.startswith('RUSH_V7_pachira_aquatica_01_'):
  for o in list(c.objects):bpy.data.objects.remove(o,do_unlink=True)
  bpy.data.collections.remove(c)
# Construct exact corresponding bark PBR and weather graph using the same locked maps.
asset='pachira_aquatica_01';m=bpy.data.materials.new('RUSH_V7_'+asset+'_bark');m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links;p=n.new('ShaderNodeBsdfPrincipled');o0=n.new('ShaderNodeOutputMaterial')
def tex(k,non=False):
 e=next(e for e in lock if e['asset']==asset and Path(e['file']).name.startswith(asset+'_bark_'+k+'_'));im=bpy.data.images.load(str(src/e['file']),check_existing=True);im.colorspace_settings.name='Non-Color' if non else 'sRGB';t=n.new('ShaderNodeTexImage');t.image=im;return t
base=tex('diff');rough=tex('rough',True);normal=tex('nor_gl',True);nm=n.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.72;l.new(normal.outputs['Color'],nm.inputs['Color']);l.new(nm.outputs[0],p.inputs['Normal'])
w=n.new('ShaderNodeValue');w.name='Wetness';sn=n.new('ShaderNodeValue');sn.name='SnowAmount';w.outputs[0].default_value=0;sn.outputs[0].default_value=0
damp=n.new('ShaderNodeMixRGB');damp.blend_type='MULTIPLY';l.new(w.outputs[0],damp.inputs[0]);l.new(base.outputs['Color'],damp.inputs[1]);damp.inputs[2].default_value=(.52,.59,.56,1)
geo=n.new('ShaderNodeNewGeometry');sep=n.new('ShaderNodeSeparateXYZ');l.new(geo.outputs['Normal'],sep.inputs[0]);r=n.new('ShaderNodeMapRange');r.clamp=True;r.inputs['From Min'].default_value=.5;r.inputs['From Max'].default_value=.96;l.new(sep.outputs['Z'],r.inputs[0]);mul=n.new('ShaderNodeMath');mul.operation='MULTIPLY';l.new(sn.outputs[0],mul.inputs[0]);l.new(r.outputs[0],mul.inputs[1]);mix=n.new('ShaderNodeMixRGB');l.new(mul.outputs[0],mix.inputs[0]);l.new(damp.outputs[0],mix.inputs[1]);mix.inputs[2].default_value=(.86,.89,.91,1);l.new(mix.outputs[0],p.inputs['Base Color']);l.new(rough.outputs['Color'],p.inputs['Roughness']);l.new(p.outputs[0],o0.inputs['Surface']);m['source']='https://polyhaven.com/a/'+asset;m['license']='CC0'
old=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=str(src/asset/(asset+'_1k.fbx')),use_image_search=False);orig=[o for o in bpy.data.objects if o not in old and o.type=='MESH'];by={o.name:o for o in orig}
rec=json.loads((O/'plant_geometry_receipt.json').read_text());rec=[e for e in rec if 'pachira' not in e['asset']];new=[]
for idx,suffix in enumerate(('a','d')):
 bark=by[asset+'_bark_'+suffix];leaves=by[asset+'_leaves_'+suffix];verts=[bark.matrix_world@v.co for v in bark.data.vertices];lo=min(v.z for v in verts);hi=max(v.z for v in verts);vv=[v for v in verts if v.z<lo+.03*(hi-lo)]
 pivot=Vector((sum(v.x for v in vv)/len(vv),sum(v.y for v in vv)/len(vv),lo));name='RUSH_V7_'+asset+'_'+str(idx)+'_LOD0';C=bpy.data.collections.new(name);s.collection.children.link(C);parts=[];height=0
 for obj0,mat,part in [(bark,m,'bark'),(leaves,leaf,'leaf')]:
  me=obj0.data.copy();me.transform(Matrix.Translation(-pivot)@obj0.matrix_world);obj=bpy.data.objects.new(name+'_'+part,me);C.objects.link(obj);me.materials.clear();me.materials.append(mat);exposure(obj);tri,zero=stats(obj);assert zero==0;obj['asset_group']=name;obj['source_license']='CC0';obj.hide_render=True;obj.hide_set(True);parts.append(dict(object=obj.name,material=mat.name,source_triangles=tri,triangles=tri,zero=zero));height=max(height,max(v.co.z for v in me.vertices))
 e=dict(asset=name,source=asset,source_object=asset+'_'+suffix+' stem/leaf pair',height_m=height,triangles=sum(x['triangles'] for x in parts),source_triangles=sum(x['triangles'] for x in parts),parts=parts,repair='two source objects, original shared pivot; no leaf-only geometry')
 new.append(e);rec.append(e)
for o in orig:bpy.data.objects.remove(o,do_unlink=True)
for o in list(bpy.data.objects):
 if o.type!='MESH' and o not in old and not o.children:bpy.data.objects.remove(o,do_unlink=True)
for mm in list(bpy.data.materials):
 if not mm.users and not mm.use_fake_user:bpy.data.materials.remove(mm)
for im in list(bpy.data.images):
 if im.users==0 and not im.use_fake_user:bpy.data.images.remove(im)
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(O/'RUSH_V7_CC0_Plant_Library_Fixed.blend'),compress=True)
(O/'plant_geometry_receipt_fixed.json').write_text(json.dumps(rec,indent=2)+'\n')
cam=bpy.data.objects['PlantReviewCamera'];s.camera=cam
for e in new:
 c=bpy.data.collections[e['asset']];obs=list(c.objects)
 for o in obs:o.hide_render=False;o.hide_set(False)
 vs=[o.matrix_world@Vector(v) for o in obs for v in o.bound_box];xs=[v.x for v in vs];ys=[v.y for v in vs];zs=[v.z for v in vs];middle=Vector(((min(xs)+max(xs))/2,(min(ys)+max(ys))/2,(min(zs)+max(zs))/2));extent=max(max(xs)-min(xs),max(ys)-min(ys),max(zs)-min(zs))
 cam.location=middle+Vector((1,-2.5,.65))*extent;cam.rotation_euler=(middle-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=extent*1.30;s.render.filepath=str(O/(e['asset']+'_fixed.png'));bpy.ops.render.render(write_still=True)
 for o in obs:o.hide_render=True;o.hide_set(True)
