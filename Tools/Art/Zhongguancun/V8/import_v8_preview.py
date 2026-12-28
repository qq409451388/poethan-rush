"""Optional UE editor-only import into an isolated asset folder. Does not spawn actors,
modify a map, overwrite existing assets, change project version, or imply tested runtime."""
import os,json,sys
from pathlib import Path
import unreal as u
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from preflight_v8 import validate
assert os.environ.get('ZGC_V8_STAGE')=='1','Set ZGC_V8_STAGE=1 only in an isolated authoring checkout'
ASSETS,RECIPES,LOCK=validate(True)
E=u.EditorAssetLibrary;AT=u.AssetToolsHelpers.get_asset_tools();EL=u.MaterialEditingLibrary
FOLDER='/Game/ZhongguancunPreviewV8'
REPORT=Path(os.environ.get('ZGC_V8_REPORT',str(ROOT.parents[3]/'Saved/ZGCPreviewV8.json')))
def prop(o,k,v):o.set_editor_property(k,v)
def save(o):assert E.save_loaded_asset(o,False),o.get_name()
def tex_name(f):return 'T_'+Path(f).stem
def ingest(path,name,fbx=False):
 t=u.AssetImportTask();t.filename=str(path);t.destination_path=FOLDER;t.destination_name=name;t.automated=True;t.replace_existing=False;t.save=False
 if fbx:
  t.factory=u.FbxFactory();ui=u.FbxImportUI();ui.import_animations=False;ui.automated_import_should_detect_type=False;ui.import_as_skeletal=False;ui.import_mesh=True;ui.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH;ui.import_materials=False;ui.import_textures=False
  opt=ui.static_mesh_import_data;opt.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS;opt.combine_meshes=True;opt.vertex_color_import_option=u.VertexColorImportOption.REPLACE;opt.convert_scene=True;opt.convert_scene_unit=True;opt.force_front_x_axis=False;opt.auto_generate_collision=False;opt.build_nanite=False;opt.generate_lightmap_u_vs=False;opt.transform_vertex_to_absolute=True;opt.remove_degenerates=True;t.options=ui
 AT.import_asset_tasks([t]);assert t.imported_object_paths,(path,name)
 o=E.load_asset(FOLDER+'/'+name);assert o,path;return o
def bounds(o,expected):
 b=o.get_bounding_box();actual=[[float(getattr(v,k)) for k in 'xyz'] for v in (b.min,b.max)]
 for row,e in zip(actual,expected):
  for v,m in zip(row,e):
   cm=100*m
   if abs(v-cm)>max(3.,abs(cm)*.003):raise ValueError((actual,expected,'axis/pivot/metre check failed; do not place assets'))
 return actual
def material(key,r,tex):
 m=AT.create_asset('M_'+key,FOLDER,u.Material,u.MaterialFactoryNew());assert m
 def node(kind,**kw):
  n=EL.create_material_expression(m,getattr(u,'MaterialExpression'+kind),0,0);assert n,kind
  for k,v in kw.items():prop(n,k,v)
  return n
 def link(a,b,pin='',out=''):assert EL.connect_material_expressions(a,out,b,pin),(key,pin)
 def output(a,label,out=''):assert EL.connect_material_property(a,out,getattr(u.MaterialProperty,'MP_'+label)),(key,label)
 def scalar(k,v):return node('ScalarParameter',parameter_name=k,default_value=float(v))
 def color(k,c):return node('VectorParameter',parameter_name=k,default_value=u.LinearColor(*map(float,c),1))
 def code(body,dim=3,**kw):
  inputs=[]
  for k in kw:
   i=u.CustomInput();prop(i,'input_name',k);inputs.append(i)
  o=node('Custom',inputs=inputs,code=body,output_type=getattr(u.CustomMaterialOutputType,'CMOT_FLOAT'+str(dim)))
  for k,v in kw.items():link(v,o,k)
  return o
 base=color('BaseTint',r['base_color_linear']);rough=scalar('Roughness',r['roughness']);metal=scalar('Metallic',r['metallic']);maps=r.get('maps',{})
 if maps:
  uv=code('return UV*Rate;',2,UV=node('TextureCoordinate'),Rate=scalar('TilesPerUV',r.get('uv_scale',1.)))
  sam={}
  for role,f in maps.items():
   typ='COLOR' if role=='Diffuse' else 'NORMAL' if role=='nor_gl' else 'MASKS'
   x=node('TextureSample',texture=tex[f],sampler_type=getattr(u.MaterialSamplerType,'SAMPLERTYPE_'+typ));link(uv,x,'UVs');sam[role]=x
  col=sam['Diffuse']
  if r.get('texture_tint'):col=code('return C.rgb*Tint.rgb;',C=col,Tint=color('TextureTint',r['texture_tint']))
  if r.get('tint_range'):col=code('return lerp(Dark.rgb,Light.rgb,dot(C.rgb,float3(.2126,.7152,.0722)));',C=col,Dark=color('TileDark',r['tint_range'][0]),Light=color('TileLight',r['tint_range'][1]))
  base=code('return lerp(Finish.rgb,Src.rgb,saturate(W));',Finish=base,Src=col,W=scalar('TextureMix',r.get('texture_weight',1.)))
  if 'arm' in sam:
   rough=code('return clamp(Pack.g*Scale,0.045,1.0);',1,Pack=sam['arm'],Scale=scalar('RoughScale',r['roughness']));output(sam['arm'],'AMBIENT_OCCLUSION','R')
  elif 'rough' in sam:rough=code('return clamp(T.r,.045,1.0);',1,T=sam['rough'])
  if 'metal' in sam:metal=code('return saturate(T.r);',1,T=sam['metal'])
  output(code('return normalize(float3(N.xy*Weight,N.z));',N=sam['nor_gl'],Weight=scalar('NormalStrength',r.get('normal_strength',1.))),'NORMAL')
  if r['mode']=='masked':
   prop(m,'blend_mode',u.BlendMode.BLEND_MASKED);prop(m,'two_sided',True);output(sam['alpha'],'OPACITY_MASK','R')
 if r.get('wet_snow'):
  wet=scalar('Wetness',0);snow=scalar('SnowAmount',0);vc=node('VertexColor');wn=node('PixelNormalWS')
  base=code('float s=saturate(Snow)*saturate(V.r)*saturate((N.z-.35)/.55);return lerp(Dry.rgb*(1.-.43*saturate(Wet)),float3(.82,.87,.91),s);',Dry=base,Wet=wet,Snow=snow,V=vc,N=wn)
  rough=code('float s=saturate(Snow)*saturate(V.r)*saturate((N.z-.35)/.55);return lerp(lerp(Dry,.24,saturate(Wet)),.78,s);',1,Dry=rough,Wet=wet,Snow=snow,V=vc,N=wn)
 if r['mode']=='translucent':
  prop(m,'blend_mode',u.BlendMode.BLEND_TRANSLUCENT);prop(m,'translucency_lighting_mode',u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING);prop(m,'two_sided',True);output(scalar('Opacity',r['opacity']),'OPACITY')
 elif r['mode']=='coated_opaque':
  prop(m,'shading_model',u.MaterialShadingModel.MSM_CLEAR_COAT);output(scalar('ClearCoat',.32),'CUSTOM_DATA0');output(scalar('CoatRoughness',.075),'CUSTOM_DATA1')
 output(base,'BASE_COLOR');output(rough,'ROUGHNESS');output(metal,'METALLIC')
 if r.get('emission_strength',0)>0:output(code('return C.rgb*Power;',C=base,Power=scalar('EmissionStrength',r['emission_strength'])),'EMISSIVE_COLOR')
 EL.layout_material_expressions(m);errors=EL.recompile_material(m);assert not errors,(key,errors);save(m);return m
def run():
 used={f:role for r in RECIPES.values() for role,f in r.get('maps',{}).items()}
 pathnames=[tex_name(x) for x in used]+['M_'+x for x in RECIPES]+[e['asset_id'] for e in ASSETS]
 assert len(pathnames)==len(set(pathnames))
 for x in pathnames:assert not E.does_asset_exist(FOLDER+'/'+x),'Asset already exists; stop without overwrite: '+x
 u.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0');E.make_directory(FOLDER)
 rec=dict(status='incomplete',meshes=[],textures=0,materials=0,automatic_placement=False,runtime_verified=False)
 try:
  ts={}
  for f,role in sorted(used.items()):
   t=ingest(ROOT/'textures'/f,tex_name(f));assert isinstance(t,u.Texture2D)
   typ='TC_DEFAULT' if role=='Diffuse' else 'TC_NORMALMAP' if role=='nor_gl' else 'TC_MASKS'
   prop(t,'compression_settings',getattr(u.TextureCompressionSettings,typ));prop(t,'srgb',role=='Diffuse');prop(t,'never_stream',False)
   if role=='nor_gl':prop(t,'flip_green_channel',True)
   save(t);ts[f]=t;rec['textures']+=1
  mats={}
  for k,r in RECIPES.items():mats[k]=material(k,r,ts);rec['materials']+=1
  for e in ASSETS:
   o=ingest((ROOT/e['file']).resolve(),e['asset_id'],True);assert isinstance(o,u.StaticMesh)
   b=bounds(o,e['bounds_m']);tris=o.get_num_triangles(0);assert abs(tris-e['triangle_count'])<=max(1,e['triangle_count']*.005),(e['asset_id'],tris)
   slots=[]
   for i,sl in enumerate(o.static_materials):
    k=str(sl.material_slot_name);assert k in mats,(e['asset_id'],k);o.set_material(i,mats[k]);slots.append(k)
   assert set(slots)==set(e['slots']);save(o);rec['meshes'].append(dict(asset=e['asset_id'],bounds_cm=b,triangle_count=tris,slots=slots))
  rec['status']='isolated editor assets imported; visual and runtime review pending; no map was changed'
 finally:
  REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(rec,indent=2))
if __name__=='__main__':run()
