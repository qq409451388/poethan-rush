"""Generate a boost-only peripheral blur. Run as an offscreen UE Python commandlet."""
import unreal as u
e=u.EditorAssetLibrary
m=u.MaterialEditingLibrary
path='/Game/RushArt'
e.make_directory(path)
asset=path+'/SpeedEdges'
mat=e.load_asset(asset) if e.does_asset_exist(asset) else u.AssetToolsHelpers.get_asset_tools().create_asset('SpeedEdges',path,u.Material,u.MaterialFactoryNew())
m.delete_all_material_expressions(mat)
mat.set_editor_property('material_domain',u.MaterialDomain.MD_POST_PROCESS)
def node(kind,**props):
    n=m.create_material_expression(mat,getattr(u,'MaterialExpression'+kind))
    for k,v in props.items():n.set_editor_property(k,v)
    return n
scene=node('SceneTexture',scene_texture_id=u.SceneTextureId.PPI_POST_PROCESS_INPUT0)
amount=node('ScalarParameter',parameter_name='Strength',default_value=0.)
inputs=[]
for name in ['CenterPixel','Amount']:
    i=u.CustomInput()
    i.set_editor_property('input_name',name)
    inputs.append(i)
blur=node('Custom',inputs=inputs,output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,code="""
float2 uv=GetDefaultSceneTextureUV(Parameters,14);
float2 d=GetViewportUV(Parameters)-.5;
float w=smoothstep(.27,.49,abs(d.x))*Amount;
if(w<.001)return CenterPixel.rgb;
float2 stepUV=d*View.ViewSizeAndInvSize.xy*View.BufferSizeAndInvSize.zw*(w*.005);
float3 col=CenterPixel.rgb;
[unroll] for(int j=1;j<=4;++j)col+=SceneTextureLookup(uv-stepUV*j,14,false).rgb;
return col*.2;
""")
assert m.connect_material_expressions(scene,'',blur,'CenterPixel')
assert m.connect_material_expressions(amount,'',blur,'Amount')
assert m.connect_material_property(blur,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
m.layout_material_expressions(mat)
assert not m.recompile_material(mat)
assert e.save_loaded_asset(mat,False)
u.log('SPEED MATERIAL OK')
