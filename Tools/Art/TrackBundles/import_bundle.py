"""UE editor-only full-route candidate import; publish registry after complete readback."""
import hashlib,json,os,sys
from pathlib import Path
import unreal as u
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from preflight import validate,COURSES
E=u.EditorAssetLibrary;AT=u.AssetToolsHelpers.get_asset_tools();EL=u.MaterialEditingLibrary
def prop(o,k,v):o.set_editor_property(k,v)
def save(o):
    if not E.save_loaded_asset(o,False):raise RuntimeError("asset save failed "+o.get_name())
def ingest(path,name,folder,fbx=False):
    t=u.AssetImportTask();t.filename=str(path);t.destination_path=folder;t.destination_name=name;t.automated=True;t.replace_existing=False;t.save=False
    if fbx:
        t.factory=u.FbxFactory();ui=u.FbxImportUI();ui.import_animations=False;ui.automated_import_should_detect_type=False;ui.import_as_skeletal=False;ui.import_mesh=True;ui.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH;ui.import_materials=False;ui.import_textures=False
        opt=ui.static_mesh_import_data;opt.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS;opt.combine_meshes=True;opt.vertex_color_import_option=u.VertexColorImportOption.REPLACE;opt.convert_scene=True;opt.convert_scene_unit=True;opt.force_front_x_axis=False;opt.auto_generate_collision=False;opt.build_nanite=False;opt.generate_lightmap_u_vs=False;opt.transform_vertex_to_absolute=True;opt.remove_degenerates=True;t.options=ui
    AT.import_asset_tasks([t])
    if len(t.imported_object_paths)!=1:raise RuntimeError("expected exactly one imported asset "+str(path))
    o=E.load_asset(folder+'/'+name)
    if not o:raise RuntimeError("missing imported object "+name)
    return o
def checked_bounds(o,expected,strict=False):
    b=o.get_bounding_box();a=[[float(getattr(v,k)) for k in 'xyz'] for v in (b.min,b.max)]
    for row,exp in zip(a,expected):
        for v,m in zip(row,exp):
            cm=100*m
            if abs(v-cm)>(1. if strict else max(3.,abs(cm)*.003)):raise RuntimeError(f"axis/unit/pivot mismatch {o.get_name()} actual={a}; expected m={expected}")
    return a
def material(key,r,tex,folder):
    m=AT.create_asset('M_'+key,folder,u.Material,u.MaterialFactoryNew())
    if not m:raise RuntimeError("cannot create material "+key)
    def node(kind,**kw):
        x=EL.create_material_expression(m,getattr(u,'MaterialExpression'+kind),0,0)
        if not x:raise RuntimeError("material node failed "+kind)
        for k,v in kw.items():prop(x,k,v)
        return x
    def link(a,b,pin,out=''):
        if not EL.connect_material_expressions(a,out,b,pin):raise RuntimeError("material link failed "+key+'/'+pin)
    def output(a,k,out=''):
        if not EL.connect_material_property(a,out,getattr(u.MaterialProperty,'MP_'+k)):raise RuntimeError("material output failed "+key+'/'+k)
    def scalar(n,v):return node('ScalarParameter',parameter_name=n,default_value=float(v))
    def color(n,v):return node('VectorParameter',parameter_name=n,default_value=u.LinearColor(*map(float,v),1.))
    def code(body,dim=3,**kw):
        ins=[]
        for k in kw:
            i=u.CustomInput();prop(i,'input_name',k);ins.append(i)
        o=node('Custom',inputs=ins,code=body,output_type=getattr(u.CustomMaterialOutputType,'CMOT_FLOAT'+str(dim)))
        for k,v in kw.items():link(v,o,k)
        return o
    uv=code('return UV*Rate;',2,UV=node('TextureCoordinate'),Rate=scalar('TilesPerUV',r.get('uv_scale',1.)))
    def sample(mp):
        sam={}
        for role,f in mp.items():
            typ='COLOR' if role=='Diffuse' else 'NORMAL' if role in ('nor_gl','nor_dx') else 'MASKS'
            x=node('TextureSample',texture=tex[(f,role)],sampler_type=getattr(u.MaterialSamplerType,'SAMPLERTYPE_'+typ));link(uv,x,'UVs');sam[role]=x
        return sam
    base=color('BaseTint',r['base_color_linear']);rough=scalar('Roughness',r['roughness']);metal=scalar('Metallic',r['metallic'])
    sam=sample(r.get('maps',{}));normal=None;ao=None
    if sam:
        base=sam['Diffuse']
        if r.get('texture_tint'):base=code('return C.rgb*Tint.rgb;',C=base,Tint=color('TextureTint',r['texture_tint']))
        if 'arm' in sam:
            rough=code('return clamp(P.g*Scale,.045,1.);',1,P=sam['arm'],Scale=scalar('RoughScale',r['roughness']))
            metal=code('return saturate(P.b);',1,P=sam['arm']);ao=code('return saturate(P.r);',1,P=sam['arm'])
        if 'rough' in sam:rough=code('return saturate(R.r);',1,R=sam['rough'])
        if 'metal' in sam:metal=code('return saturate(M.r);',1,M=sam['metal'])
        if 'ao' in sam:ao=code('return saturate(A.r);',1,A=sam['ao'])
        normal=sam.get('nor_gl',sam.get('nor_dx'))
    layers=r.get('terrain_layers',{})
    if 'rocky' in layers and 'rock_face' in layers:
        rocky=sample(layers['rocky']);rock=sample(layers['rock_face']);vertex=node('VertexColor')
        base=code('float a=smoothstep(.15,.47,V.b);float b=smoothstep(.43,.78,V.b);return lerp(lerp(G.rgb,R.rgb,a),F.rgb,b)*(1.-.28*saturate(V.g));',G=base,R=rocky['Diffuse'],F=rock['Diffuse'],V=vertex)
        rn=rocky.get('nor_gl',rocky.get('nor_dx'));fn=rock.get('nor_gl',rock.get('nor_dx'))
        if normal and rn and fn:normal=code('return normalize(lerp(lerp(G,R,smoothstep(.15,.47,V.b)),F,smoothstep(.43,.78,V.b)));',G=normal,R=rn,F=fn,V=vertex)
    wear=r.get('road_wear',{})
    if wear:
        wear_uv=code('return float2((UV.x+Offset)/UD,UV.y/VD);',2,UV=node('TextureCoordinate'),Offset=scalar('WearUOffset',wear['uv_u_offset']),UD=scalar('WearUDivisor',wear['uv_u_divisor']),VD=scalar('WearVDivisor',wear['uv_v_divisor']))
        mask=node('TextureSample',texture=tex[(wear['mask_RGB'],'wear')],sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS);link(wear_uv,mask,'UVs')
        base=code('return Dry.rgb*(1.-.23*saturate(W.r)-.42*saturate(W.g)-.30*saturate(W.b));',Dry=base,W=mask)
        rough=code('return clamp(Dry-.18*saturate(W.r)-.20*saturate(W.b)+.08*saturate(W.g),.08,1.);',1,Dry=rough,W=mask)
    if normal:output(normal,'NORMAL')
    if ao:output(ao,'AMBIENT_OCCLUSION')
    if r['mode']!='translucent' and r.get('weather_response',True):
        collection=E.load_asset('/Game/Zhongjie/MPC_Environment')
        if not collection:raise RuntimeError("missing runtime weather collection")
        rain=node('CollectionParameter',collection=collection,parameter_name='Rain');snow=node('CollectionParameter',collection=collection,parameter_name='Snow');wn=node('PixelNormalWS')
        base=code('float s=saturate(S)*smoothstep(.35,.8,N.z);return lerp(Dry.rgb*(1.-.36*saturate(W)),float3(.83,.88,.93),s);',Dry=base,W=rain,S=snow,N=wn)
        rough=code('float s=saturate(S)*smoothstep(.35,.8,N.z);return lerp(lerp(Dry,.23,saturate(W)),.8,s);',1,Dry=rough,W=rain,S=snow,N=wn)
    if r['mode']=='masked':
        prop(m,'blend_mode',u.BlendMode.BLEND_MASKED);prop(m,'two_sided',True);output(sam['alpha'],'OPACITY_MASK','R')
    elif r['mode']=='translucent':
        prop(m,'blend_mode',u.BlendMode.BLEND_TRANSLUCENT);prop(m,'two_sided',True);prop(m,'translucency_lighting_mode',u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING);output(scalar('Opacity',r['opacity']),'OPACITY')
    output(base,'BASE_COLOR');output(rough,'ROUGHNESS');output(metal,'METALLIC')
    if r.get('emission_strength',0)>0:output(code('return C.rgb*Power;',C=base,Power=scalar('Emission',r['emission_strength'])),'EMISSIVE_COLOR')
    EL.layout_material_expressions(m);errors=EL.recompile_material(m)
    if errors:raise RuntimeError("material compile failed "+key+str(errors))
    save(m);return m
def run():
    if os.environ.get('RUSH_TRACK_BUNDLE_STAGE')!='1':raise RuntimeError('explicit isolated import required')
    path,m,rows=validate(os.environ['RUSH_TRACK_BUNDLE_MANIFEST']);root=path.parent;name,length,route_hash=COURSES[m['course_id']]
    folder='/Game/TrackBundles/'+name;content=Path(u.Paths.project_content_dir()).resolve();reg=content/'TrackBundleRegistry'/(name+'.json')
    if reg.exists() or (content/'TrackBundles'/name).exists() or E.does_directory_exist(folder):raise RuntimeError('already exists; use fresh checkout without overwrite')
    report=Path(u.Paths.project_saved_dir()).resolve()/'TrackBundleReports'/(name+'.json')
    rec={'status':'failed or incomplete','course_id':m['course_id'],'assets':[],'instance_count':len(rows)}
    try:
        u.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0');E.make_directory(folder)
        c=m['axis_calibration'];o=ingest(root/c['file'],'AxisCalibration',folder,True);rec['axis_calibration_bounds_cm']=checked_bounds(o,c['bounds_m'],True);save(o)
        used=set()
        for r in m['material_recipes'].values():
            used.update((f,k) for k,f in r.get('maps',{}).items())
            if r.get('road_wear'):used.add((r['road_wear']['mask_RGB'],'wear'))
            for n in ('rocky','rock_face'):used.update((f,k) for k,f in r.get('terrain_layers',{}).get(n,{}).items())
        tex={}
        for f,k in sorted(used):
            asset='T_'+hashlib.sha256((f+'|'+k).encode()).hexdigest()[:24];t=ingest(root/f,asset,folder)
            if not isinstance(t,u.Texture2D):raise RuntimeError('not texture '+f)
            typ='TC_DEFAULT' if k=='Diffuse' else 'TC_NORMALMAP' if k in ('nor_gl','nor_dx') else 'TC_MASKS'
            prop(t,'compression_settings',getattr(u.TextureCompressionSettings,typ));prop(t,'srgb',k=='Diffuse');prop(t,'never_stream',False)
            if k=='nor_gl':prop(t,'flip_green_channel',True)
            save(t);tex[(f,k)]=t
        mats={k:material(k,r,tex,folder) for k,r in m['material_recipes'].items()}
        for a in m['assets']:
            aid=a['asset_id'];o=ingest(root/a['file'],aid,folder,True)
            if not isinstance(o,u.StaticMesh):raise RuntimeError('not static mesh '+aid)
            b=checked_bounds(o,a['bounds_m']);tris=o.get_num_triangles(0)
            if abs(tris-a['triangle_count'])>max(1,a['triangle_count']*.005):raise RuntimeError(f'triangle count changed {aid}: {tris}/{a["triangle_count"]}')
            names=[]
            for i,sl in enumerate(o.static_materials):
                k=str(sl.material_slot_name)
                if k not in mats:raise RuntimeError('slot unknown '+aid+'/'+k)
                o.set_material(i,mats[k]);names.append(k)
            if len(names)!=len(set(names)) or set(names)!=set(a['slots']):raise RuntimeError('slot mismatch '+aid)
            save(o);checked=E.load_asset(folder+'/'+aid)
            if not checked or checked.get_num_triangles(0)!=tris:raise RuntimeError('asset readback failed '+aid)
            b=checked_bounds(checked,a['bounds_m'])
            for sl in checked.static_materials:
                n=str(sl.material_slot_name)
                if not sl.material_interface or sl.material_interface.get_path_name()!=folder+'/M_'+n+'.M_'+n:raise RuntimeError('material readback failed '+aid+'/'+n)
            rec['assets'].append(dict(asset_id=aid,kind=a['kind'],pivot_game_m=a['pivot_game_m'],slots=names,bounds_min_cm=b[0],bounds_max_cm=b[1],triangle_count=tris))
        if len(rec['assets'])!=len(m['assets']):raise RuntimeError('partial import')
        rec.update(status='editor_import_verified_candidate',schema_version=1,route_length_m=length,coverage_m=m['coverage_m'],source_route_sha256=route_hash,asset_count=len(rec['assets']),source_manifest_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),runtime_verified=False,art_accepted=False,instances=rows)
        reg.parent.mkdir(parents=True,exist_ok=True);temp=reg.with_suffix('.tmp');temp.write_text(json.dumps(rec,ensure_ascii=False,separators=(',',':')),encoding='utf-8');temp.replace(reg)
    finally:
        report.parent.mkdir(parents=True,exist_ok=True);report.write_text(json.dumps({k:v for k,v in rec.items() if k!='instances'},ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':run()
