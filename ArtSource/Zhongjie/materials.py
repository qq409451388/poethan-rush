# Executed by import_ue.py. Mesh UV0 is in metres except the two scanned props.
def new(name,cls,factory):
    if E.does_asset_exist(folder+'/'+name):return load(name)
    return AT.create_asset(name,folder,cls,factory())
def start(name):
    global mat
    mat=new('M_'+name,u.Material,u.MaterialFactoryNew)
    EL.delete_all_material_expressions(mat)
    prop(mat,'used_with_instanced_static_meshes',True)
def finish():
    EL.layout_material_expressions(mat)
    errors=EL.recompile_material(mat)
    assert not errors,(mat.get_name(),errors)
    save(mat)
    u.log('ZJ MAT '+mat.get_name())
def node(kind,**kw):
    n=EL.create_material_expression(mat,getattr(u,'MaterialExpression'+kind),0,0)
    for k,v in kw.items():prop(n,k,v)
    return n
def link(a,b,pin='',out=''):
    assert EL.connect_material_expressions(a,out,b,pin),pin
def out(a,name,pin=''):
    assert EL.connect_material_property(a,pin,getattr(u.MaterialProperty,'MP_'+name)),name
def scalar(k,v):
    return node('ScalarParameter',parameter_name=k,default_value=v)
def color(k,rgb):
    return node('VectorParameter',parameter_name=k,default_value=u.LinearColor(*rgb,1))
def code(body,n=3,**kwargs):
    inputs=[]
    for key in kwargs:
        inp=u.CustomInput()
        prop(inp,'input_name',key)
        inputs.append(inp)
    a=node('Custom',inputs=inputs,code=body,output_type=getattr(u.CustomMaterialOutputType,'CMOT_FLOAT'+str(n)))
    for key,val in kwargs.items():link(val,a,key)
    return a
def instance(name,parent,**vals):
    mi=new('MI_'+name,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew)
    EL.set_material_instance_parent(mi,load('M_'+parent))
    for k,v in vals.items():
        if isinstance(v,tuple): ok=EL.set_material_instance_vector_parameter_value(mi,k,u.LinearColor(*v,1))
        elif isinstance(v,str):ok=EL.set_material_instance_texture_parameter_value(mi,k,load(v))
        else:ok=EL.set_material_instance_scalar_parameter_value(mi,k,v)
        assert ok,(name,k)
    EL.update_material_instance(mi)
    save(mi)
types={'Diffuse':'COLOR','nor_dx':'NORMAL','arm':'MASKS'}
def sample(src,slot,param=False):
    kw=dict(texture=load(src+'_'+slot),sampler_type=getattr(u.MaterialSamplerType,'SAMPLERTYPE_'+types[slot]))
    if param:return node('TextureSampleParameter2D',parameter_name=slot,**kw)
    return node('TextureObject',**kw)
start('Masonry')
uv=node('TextureCoordinate')
scaled=code('return UVm*Rate;',2,UVm=uv,Rate=scalar('TilesPerM',1))
d,n,arm=[sample('brick_wall_04',s,True) for s in types]
for a in (d,n,arm):link(scaled,a,'UVs')
out(code('return Albedo.rgb*Dye.rgb;',Albedo=d,Dye=color('Tint',(1,1,1))),'BASE_COLOR')
out(n,'NORMAL')
out(arm,'AMBIENT_OCCLUSION','R')
out(arm,'ROUGHNESS','G')
out(arm,'METALLIC','B')
finish()
for name,src,tint in [
    ('Brick','brick_wall_04',(1,.88,.78)),('BlueBrick','dark_brick_wall',(.8,.9,1)),
    ('Walk','rectangular_paving',(.78,.77,.74)),('Tile','grey_roof_tiles',(.54,.58,.62)),
    ('Cast','concrete_wall_005',(.75,.73,.68)),('Lime','white_plaster_02',(.67,.61,.52)),
    ('Stone','granite_tile',(.66,.61,.56)),('Bark','chinese_hackberry_bark',(.64,.57,.49)),
    ('Oak','wood_table',(.48,.26,.14)),('Elm','wood_table',(.18,.063,.035)),
    ('Cover','water_manhole_cover',(1,1,1)),('Bench','painted_wooden_bench',(1,1,1))]:
    instance(name,'Masonry',Tint=tint,TilesPerM=1 if name in ('Cover','Bench') else 1000/sources[src]['mm'][0],
             **{s:src+'_'+s for s in types})

start('Finish')
out(color('Tint',(.12,.12,.12)),'BASE_COLOR')
out(scalar('Rough',.45),'ROUGHNESS')
out(scalar('Metal',0),'METALLIC')
finish()
for name,rgb,r,m in [
    ('Bronze',(.39,.215,.079),.32,.93),('Steel',(.19,.204,.217),.38,.91),
    ('Iron',(.026,.033,.036),.43,.38),('Wine',(.175,.026,.014),.45,.07),
    ('Jade',(.018,.103,.093),.36,.13),('Canvas',(.62,.51,.34),.81,0),
    ('Shadow',(.017,.013,.01),.87,0),('Porcelain',(.63,.58,.51),.19,0),
    ('Rubber',(.012,.014,.016),.76,0),('Rotor',(.31,.297,.27),.42,.95),
    ('Alloy',(.43,.444,.457),.23,.98),('Tar',(.018,.016,.014),.64,0)]:
    instance(name,'Finish',Tint=rgb,Rough=r,Metal=m)
start('Clear')
prop(mat,'shading_model',u.MaterialShadingModel.MSM_CLEAR_COAT)
out(color('Tint',(.32,.011,.006)),'BASE_COLOR')
for slot,k,v in [('METALLIC','Metal',.44),('ROUGHNESS','BaseRoughness',.31),
                 ('CUSTOM_DATA0','Coat',1),('CUSTOM_DATA1','TopRoughness',.082)]:
    out(scalar(k,v),slot)
finish()
instance('Vermilion','Clear',Tint=(.307,.009,.005),Metal=.49)
instance('Carbon','Clear',Tint=(.016,.019,.022),Metal=.17,BaseRoughness=.47,TopRoughness=.23)
start('Glazing')
prop(mat,'blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
prop(mat,'translucency_lighting_mode',u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
prop(mat,'two_sided',True)
out(color('Tint',(.045,.075,.084)),'BASE_COLOR')
out(scalar('Rough',.087),'ROUGHNESS')
out(scalar('Density',.24),'OPACITY')
finish()
instance('Glass','Glazing',Density=.185)
instance('Smoke','Glazing',Density=.36,Tint=(.017,.03,.034))
start('Leaf')
prop(mat,'two_sided',True)
prop(mat,'shading_model',u.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
out(color('Leaf',(.064,.131,.025)),'BASE_COLOR')
out(color('Through',(.15,.235,.048)),'SUBSURFACE_COLOR')
out(scalar('Rough',.56),'ROUGHNESS')
finish()
instance('Shade','Leaf',Leaf=(.031,.086,.019))
instance('Tip','Leaf',Leaf=(.095,.168,.029))
instance('Ginkgo','Leaf',Leaf=(.147,.199,.042))
start('Emitter')
out(color('Lens',(.68,.59,.45)),'BASE_COLOR')
out(color('Radiance',(4,2.8,1.6)),'EMISSIVE_COLOR')
finish()
instance('Opal','Emitter',Radiance=(12,8.5,5.3))
instance('Pendant','Emitter',Radiance=(5.6,2.8,1.07))

start('Carriageway')
# Derivatives from continuous road space, never from a cell ID.
for slot,key,tail in [('BASE_COLOR','Diffuse','return base*(1.-.31*wet)*(1.-.19*patch-.36*(1.-smoothstep(.012,.031,abs(cut))))*(1.-.115*rut)+.018*dust;'),
    ('NORMAL','nor_dx','float2 xy=(base.xy*2.-1.)*(1.-.87*wet); return float3(xy,sqrt(saturate(1.-dot(xy,xy))));'),
    ('ROUGHNESS','arm','return lerp(clamp(base.g-.088*rut,.39,.94),.145,wet);'),
    ('AMBIENT_OCCLUSION','arm','return base.r;')]:
    body=(here/'asphalt.ush').read_text()+tail
    out(code(body,1 if key=='arm' else 3,UVm=node('TextureCoordinate'),Atex=sample('asphalt_04',key),
             Btex=sample('asphalt_05',key),Weather=sample('asphalt_05','Diffuse'),Moisture=scalar('ResidualWater',.79)),slot)
finish()
instance('Road','Carriageway',ResidualWater=.79)
