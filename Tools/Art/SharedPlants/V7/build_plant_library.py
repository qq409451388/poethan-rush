"""Shared CC0 actual-mesh vegetation library for RUSH.
Source locks verified; source leaf UV/connected components preserved. No image or model generation.
Original source provenance and metric ground-pivot retained; offline visual review required.
"""
import bpy,sys,math,json,hashlib,random
from pathlib import Path
from mathutils import Vector
import numpy as np
BASE=Path(__file__).resolve().parent;sys.path.insert(0,str(BASE));from lod_geometry import data,select_components,extract,decimate,exposure,stats
A=sys.argv[sys.argv.index('--')+1:];OUT=Path(A[0]);OUT.mkdir(parents=True,exist_ok=True);src=Path(A[1]);lock=json.loads(Path(A[2]).read_text())
for e in lock:
 p=src/e['file'];assert p.is_file() and p.stat().st_size==e['bytes'] and hashlib.md5(p.read_bytes()).hexdigest()==e['md5'],p
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=1
M=bpy.data.materials
def shader(asset,part):
 name='RUSH_V7_'+asset+'_'+part
 if M.get(name):return M[name]
 # Exact source stems: island tree trunk basename, all other parts explicit; plants have one atlas.
 stem=asset+'_'
 if part not in ('whole','trunk') or asset=='jacaranda_tree':
  if part!='whole':stem=asset+'_'+part+'_'
 def tx(kind,non=False):
  matches=[e for e in lock if e['asset']==asset and Path(e['file']).name.startswith(stem+kind+'_')]
  if not matches:return None
  f=src/matches[0]['file'];im=bpy.data.images.load(str(f),check_existing=True);im.colorspace_settings.name='Non-Color' if non else 'sRGB';im.use_fake_user=True
  t=n.new('ShaderNodeTexImage');t.image=im;return t
 m=M.new(name);m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links;p=n.new('ShaderNodeBsdfPrincipled');o=n.new('ShaderNodeOutputMaterial');base=tx('diff');normal=tx('nor_gl',True);rough=tx('rough',True)
 assert base and normal and rough,(asset,part,stem)
 normalm=n.new('ShaderNodeNormalMap');normalm.inputs['Strength'].default_value=.72;l.new(normal.outputs['Color'],normalm.inputs['Color']);l.new(normalm.outputs[0],p.inputs['Normal'])
 leaf=part=='leaves' or part=='whole'
 alpha=tx('alpha',True) or tx('opacity',True)
 if alpha:l.new(alpha.outputs['Color'],p.inputs['Alpha'])
 if leaf:p.inputs['Subsurface Weight'].default_value=.055
 wet=n.new('ShaderNodeValue');wet.name='Wetness';wet.outputs[0].default_value=0
 snow=n.new('ShaderNodeValue');snow.name='SnowAmount';snow.outputs[0].default_value=0
 damp=n.new('ShaderNodeMixRGB');damp.blend_type='MULTIPLY';l.new(wet.outputs[0],damp.inputs[0]);l.new(base.outputs['Color'],damp.inputs[1]);damp.inputs[2].default_value=(.52,.59,.56,1)
 norm=n.new('ShaderNodeNewGeometry');sep=n.new('ShaderNodeSeparateXYZ');l.new(norm.outputs['Normal'],sep.inputs[0]);r=n.new('ShaderNodeMapRange');r.clamp=True;r.inputs['From Min'].default_value=.35;r.inputs['From Max'].default_value=.95;l.new(sep.outputs['Z'],r.inputs[0]);mu=n.new('ShaderNodeMath');mu.operation='MULTIPLY';l.new(snow.outputs[0],mu.inputs[0]);l.new(r.outputs[0],mu.inputs[1])
 fr=n.new('ShaderNodeMixRGB');l.new(mu.outputs[0],fr.inputs[0]);l.new(damp.outputs[0],fr.inputs[1]);fr.inputs[2].default_value=(.86,.89,.91,1);l.new(fr.outputs[0],p.inputs['Base Color'])
 wr=n.new('ShaderNodeMixRGB');l.new(wet.outputs[0],wr.inputs[0]);l.new(rough.outputs['Color'],wr.inputs[1]);wr.inputs[2].default_value=(.40,.40,.40,1);l.new(wr.outputs[0],p.inputs['Roughness'])
 l.new(p.outputs[0],o.inputs['Surface']);m['source']='https://polyhaven.com/a/'+asset;m['license']='CC0';return m
out=[]
big=['jacaranda_tree','island_tree_01','island_tree_02']
small=['grass_bermuda_01','shrub_03','pachira_aquatica_01','calathea_orbifolia_01','periwinkle_plant']
for asset in big+small:
 f=src/asset/(asset+'_1k.fbx');before=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=str(f),use_image_search=False)
 orig=sorted([o for o in bpy.data.objects if o not in before and o.type=='MESH'],key=lambda o:o.name)
 # Representative large and medium plant specimens selected by actual geometry size, not all source variants.
 if asset in small:chosen=sorted(orig,key=lambda o:len(o.data.polygons),reverse=True)[:2]
 else:chosen=orig[:1]
 for idx,o in enumerate(chosen):
  D=data(o);total=int((D['lt']-2).sum());print('source',asset,o.name,D['height'],total,D['parts'],flush=True)
  for lod in (0,1,2) if asset in big else (0,):
   name='RUSH_V7_'+asset+('_'+str(idx) if asset in small else '')+'_LOD'+str(lod)
   c=bpy.data.collections.new(name);s.collection.children.link(c);parts=[]
   for k,matname in enumerate(D['parts']):
    raw=matname.replace(asset,'').strip('_');part=raw if raw in ('trunk','branches','bark','leaves') else ('trunk' if asset in big else 'whole')
    if asset=='pachira_aquatica_01' and raw in ('bark','leaves'):part=raw
    mask=D['mi']==k;source_tri=int((D['lt'][mask]-2).sum());component_count=0
    if asset in big and part=='leaves':
     budget=[135000,62000,24000][lod];grid=max(.035,D['height']*[.009,.02,.035][lod]);sel,component_count,_=select_components(D,mask,budget,509+lod*11+idx*17,grid);ob=extract(D,sel,name+'_'+part,shader(asset,part),c,[2.8,3.6,4.3][lod],0)
    else:
     ob=extract(D,mask,name+'_'+part,shader(asset,part),c,1.,0)
     if asset in big:decimate(ob,([8000,2700,750][lod] if part=='trunk' else [15000,4300,1250][lod]))
     if asset in small and source_tri>14000:decimate(ob,12000)
    exposure(ob);tri,zero=stats(ob);ob['asset_group']=name;ob['source_license']='CC0';parts.append(dict(object=ob.name,material=ob.data.materials[0].name,source_triangles=source_tri,triangles=tri,zero=zero,islands=component_count))
   out.append(dict(asset=name,source=asset,source_object=o.name,height_m=D['height'],source_triangles=total,triangles=sum(e['triangles'] for e in parts),parts=parts))
   print(name,out[-1]['triangles'],flush=True)
 # Remove original source meshes and unused importer materials/texture stubs.
 for o in orig:bpy.data.objects.remove(o,do_unlink=True)
 for o in list(bpy.data.objects):
  if o not in before and o.type!='MESH' and not o.children:bpy.data.objects.remove(o,do_unlink=True)
 for me in list(bpy.data.meshes):
  if not me.users:bpy.data.meshes.remove(me)
 for m in list(M):
  if not m.users:M.remove(m)
 for im in list(bpy.data.images):
  if im.users==0 and not im.use_fake_user:bpy.data.images.remove(im)
# Show isolated LOD prototype review. Each collection holds root-pivot geometry; enable one collection at a time.
for o in list(s.objects):
 if o.type=='MESH':o.hide_render=True;o.hide_set(True)
# Neutral physical preview; reference actual proper scene, not image generation.
world=bpy.data.worlds.new('PlantReviewWorld');s.world=world;world.use_nodes=True;n=world.node_tree.nodes;l=world.node_tree.links;sky=n.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_disc=False;sky.sun_elevation=math.radians(52);sky.sun_rotation=math.radians(135);bg=n.get('Background');l.new(sky.outputs[0],bg.inputs[0]);bg.inputs['Strength'].default_value=.40
sun=bpy.data.lights.new('PlantReviewSun','SUN');sun.energy=2.5;sun.angle=math.radians(4);sun.color=(1,.95,.86);o=bpy.data.objects.new(sun.name,sun);s.collection.objects.link(o);o.rotation_euler=(.57,-.43,.5)
cam=bpy.data.objects.new('PlantReviewCamera',bpy.data.cameras.new('PlantReviewCamera'));s.collection.objects.link(cam);cam.data.type='ORTHO';s.camera=cam
s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=False;s.render.resolution_x=960;s.render.resolution_y=720;s.render.resolution_percentage=100;s.render.threads_mode='FIXED';s.render.threads=5;s.view_settings.exposure=.15
# Save packed actual source-derived asset library before render review.
for im in list(bpy.data.images):
 if im.source=='FILE' and not im.packed_file and im.users==0:bpy.data.images.remove(im)
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'RUSH_V7_CC0_Plant_Library.blend'),compress=True)
(OUT/'plant_geometry_receipt.json').write_text(json.dumps(out,indent=2)+'\n')
reviews=[e for e in out if e['asset'] in ['RUSH_V7_jacaranda_tree_LOD0','RUSH_V7_jacaranda_tree_LOD1','RUSH_V7_island_tree_01_LOD0','RUSH_V7_island_tree_02_LOD0','RUSH_V7_pachira_aquatica_01_0_LOD0','RUSH_V7_grass_bermuda_01_0_LOD0','RUSH_V7_shrub_03_0_LOD0','RUSH_V7_calathea_orbifolia_01_0_LOD0','RUSH_V7_periwinkle_plant_0_LOD0']]
for e in reviews:
 c=bpy.data.collections[e['asset']];obs=list(c.objects)
 for o in obs:o.hide_render=False;o.hide_set(False)
 vs=[o.matrix_world@Vector(v) for o in obs for v in o.bound_box];xs=[v.x for v in vs];ys=[v.y for v in vs];zs=[v.z for v in vs];middle=Vector(((min(xs)+max(xs))/2,(min(ys)+max(ys))/2,(min(zs)+max(zs))/2));extent=max(max(xs)-min(xs),max(ys)-min(ys),max(zs)-min(zs))
 cam.location=middle+Vector((1.0,-2.5,.65))*extent;cam.rotation_euler=(middle-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=extent*1.30;s.render.filepath=str(OUT/(e['asset']+'.png'));bpy.ops.render.render(write_still=True)
 for o in obs:o.hide_render=True;o.hide_set(True)
print('Saved',len(out),'actual plants',flush=True)
