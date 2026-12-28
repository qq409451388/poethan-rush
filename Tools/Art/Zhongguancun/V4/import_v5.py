"""Unreal editor only: separate optional Zhongguancun V5 candidate, not a released map.
Run in an isolated authoring checkout with ZGC_V5_STAGE=1. No overwritten assets.
Existing project ArtSource/Zhongjie graph patterns, exact FBX validation, portable
PBR approximation. No actual UE validation has been performed in the cloud.
"""
import json,os,sys
from pathlib import Path
import unreal as u
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from preflight_v5 import validate
E=u.EditorAssetLibrary;AT=u.AssetToolsHelpers.get_asset_tools();EL=u.MaterialEditingLibrary
FOLDER='/Game/ZhongguancunPreviewV5'
REPORT=Path(os.environ.get('ZGC_V5_REPORT',str(HERE.parents[3]/'Saved/ZGCPreviewV5.json')))
assert os.environ.get('ZGC_V5_STAGE')=='1','Explicit isolated preview import required'
entries,recipes,lock=validate(True)
used={v for e in entries for k in e['slots'] for v in recipes[k].get('maps',{}).values()}
slots=sorted({k for e in entries for k in e['slots']})
def prop(o,k,v):o.set_editor_property(k,v)
def save(o):assert E.save_loaded_asset(o,False),o.get_name()
def name_tex(file):return 'T_'+Path(file).stem
def ingest(path,name,fbx=False):
 t=u.AssetImportTask();t.filename=str(path);t.destination_path=FOLDER;t.destination_name=name;t.automated=True;t.replace_existing=False;t.save=False
 if fbx:
  t.factory=u.FbxFactory();ui=u.FbxImportUI();ui.import_animations=False;ui.automated_import_should_detect_type=False;ui.import_as_skeletal=False;ui.import_mesh=True;ui.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH;ui.import_materials=False;ui.import_textures=False
  opt=ui.static_mesh_import_data;opt.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS;opt.combine_meshes=True;opt.vertex_color_import_option=u.VertexColorImportOption.REPLACE;opt.convert_scene=True;opt.convert_scene_unit=True;opt.force_front_x_axis=False;opt.auto_generate_collision=False;opt.build_nanite=False;opt.generate_lightmap_u_vs=False;opt.transform_vertex_to_absolute=True;opt.remove_degenerates=True;t.options=ui
 AT.import_asset_tasks([t]);assert t.imported_object_paths,(path,name)
 obj=E.load_asset(FOLDER+'/'+name);assert obj,path;return obj
def exact_bounds(sm,expected):
 b=sm.get_bounding_box();actual=[[float(getattr(p,k)) for k in 'xyz'] for p in (b.min,b.max)]
 for row,exp in zip(actual,expected):
  for value,m in zip(row,exp):
   cm=100*m
   if abs(value-cm)>max(3.,abs(cm)*.003):raise ValueError((actual,expected,'check axis/pivot and units'))
 return actual
def material(k,r,textures):
 mat=AT.create_asset('M_'+k,FOLDER,u.Material,u.MaterialFactoryNew());assert mat,k
 def node(kind,**kw):
  n=EL.create_material_expression(mat,getattr(u,'MaterialExpression'+kind),0,0);assert n,kind
  for key,v in kw.items():prop(n,key,v)
  return n
 def link(a,b,pin='',out=''):
  assert EL.connect_material_expressions(a,out,b,pin),(k,pin)
 def out(a,name,pin=''):
  assert EL.connect_material_property(a,pin,getattr(u.MaterialProperty,'MP_'+name)),(k,name)
 def scalar(key,v):return node('ScalarParameter',parameter_name=key,default_value=float(v))
 def color(key,c):return node('VectorParameter',parameter_name=key,default_value=u.LinearColor(*map(float,c),1))
 def code(body,n=3,**kwargs):
  inputs=[]
  for key in kwargs:
   inp=u.CustomInput();prop(inp,'input_name',key);inputs.append(inp)
  expr=node('Custom',inputs=inputs,code=body,output_type=getattr(u.CustomMaterialOutputType,'CMOT_FLOAT'+str(n)))
  for key,v in kwargs.items():link(v,expr,key)
  return expr
 base=color('BaseTint',r['base_color_linear']);rough=scalar('Roughness',r['roughness']);metal=scalar('Metallic',r['metallic'])
 if 'maps' in r:
  uv=code('return UV*Rate;',2,UV=node('TextureCoordinate'),Rate=scalar('TilesPerUV',r['uv_scale']))
  smp={}
  for slot,typ in [('Diffuse','COLOR'),('nor_gl','NORMAL'),('arm','MASKS')]:
   t=node('TextureSample',texture=textures[r['maps'][slot]],sampler_type=getattr(u.MaterialSamplerType,'SAMPLERTYPE_'+typ));link(uv,t,'UVs');smp[slot]=t
  tex=smp['Diffuse']
  if r.get('tint_range'):
   v=r['tint_range'];tex=code('return lerp(Dark.rgb,Light.rgb,dot(C.rgb,float3(.2126,.7152,.0722)));',C=tex,Dark=color('TileDark',v[0]),Light=color('TileLight',v[1]))
  base=code('return lerp(Finish.rgb,Scan.rgb,saturate(Weight));',Finish=base,Scan=tex,Weight=scalar('TextureMix',r['texture_weight']))
  rough=code('return clamp(Pack.g*Scale,0.045,1.0);',1,Pack=smp['arm'],Scale=scalar('RoughnessScale',r['roughness']))
  # GL source normal converted by UE Texture2D.flip_green_channel=True.
  normal=code('return normalize(float3(N.xy*Weight,N.z));',N=smp['nor_gl'],Weight=scalar('NormalStrength',r['normal_strength']))
  out(normal,'NORMAL');out(smp['arm'],'AMBIENT_OCCLUSION','R')
 if r.get('wet_snow'):
  wet=scalar('Wetness',0);snow=scalar('SnowAmount',0);vc=node('VertexColor');wn=node('PixelNormalWS')
  base=code('float s=saturate(Snow)*saturate(Vertex.r)*saturate((Normal.z-.35)/.55);return lerp(Dry.rgb*(1.-.43*saturate(Wet)),float3(.82,.87,.91),s);',Dry=base,Wet=wet,Snow=snow,Vertex=vc,Normal=wn)
  rough=code('float s=saturate(Snow)*saturate(Vertex.r)*saturate((Normal.z-.35)/.55);return lerp(lerp(Dry,.24,saturate(Wet)),.78,s);',1,Dry=rough,Wet=wet,Snow=snow,Vertex=vc,Normal=wn)
 if r['mode']=='translucent':
  prop(mat,'blend_mode',u.BlendMode.BLEND_TRANSLUCENT);prop(mat,'translucency_lighting_mode',u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING);prop(mat,'two_sided',True);out(scalar('Opacity',r['opacity']),'OPACITY')
 elif r['mode']=='coated_opaque':
  prop(mat,'shading_model',u.MaterialShadingModel.MSM_CLEAR_COAT)
  out(scalar('ClearCoat',.55),'CUSTOM_DATA0');out(scalar('CoatRoughness',.10),'CUSTOM_DATA1')
 out(base,'BASE_COLOR');out(rough,'ROUGHNESS');out(metal,'METALLIC')
 if r.get('emission_strength',0)>0:out(code('return C.rgb*Power;',C=base,Power=scalar('EmissionStrength',r['emission_strength'])),'EMISSIVE_COLOR')
 EL.layout_material_expressions(mat);errors=EL.recompile_material(mat);assert not errors,(k,errors);save(mat);return mat
def execute_import():
 # No overwrites of any candidate path; partial failed runs require manual inspection.
 paths=[name_tex(f) for f in sorted(used)]+['M_'+k for k in slots]+[e['asset_id'] for e in entries]
 assert len(set(paths))==len(paths)
 for p in paths:assert not E.does_asset_exist(FOLDER+'/'+p),f'{FOLDER}/{p} already exists'
 u.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0');E.make_directory(FOLDER)
 result=dict(status='incomplete',meshes=[],texture_count=0,material_count=0,night_weather_runtime_verified=False)
 try:
  textures={}
  for file in sorted(used):
   info=lock[file];t=ingest(HERE/'textures'/file,name_tex(file))
   assert isinstance(t,u.Texture2D),file
   slot=info['slot'];typ={'Diffuse':'TC_DEFAULT','nor_gl':'TC_NORMALMAP','arm':'TC_MASKS'}[slot]
   prop(t,'compression_settings',getattr(u.TextureCompressionSettings,typ));prop(t,'srgb',slot=='Diffuse');prop(t,'never_stream',False)
   if slot=='nor_gl':prop(t,'flip_green_channel',True)
   save(t);textures[file]=t;result['texture_count']+=1
  mats={}
  for k in slots:mats[k]=material(k,recipes[k],textures);result['material_count']+=1
  for e in entries:
   sm=ingest((HERE/e['file']).resolve(),e['asset_id'],True);assert isinstance(sm,u.StaticMesh)
   ext=exact_bounds(sm,e['bounds_m']);count=sm.get_num_triangles(0);assert abs(count-e['triangle_count'])<=max(10,e['triangle_count']*.01),(e['asset_id'],count)
   actual=[]
   for i,sl in enumerate(sm.static_materials):
    k=str(sl.material_slot_name);assert k in mats,(e['asset_id'],k);sm.set_material(i,mats[k]);actual.append(k)
   assert set(actual)==set(e['slots']),(e['asset_id'],actual,e['slots'])
   save(sm);result['meshes'].append(dict(asset=e['asset_id'],bounds_cm=ext,triangles=count,slots=actual))
  result['status']='editor_candidate_imported; actual visual/performance review pending'
 finally:
  REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2))

if __name__=='__main__':execute_import()
