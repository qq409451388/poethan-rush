# Executed by import_ue.py. UV0 uses metres for masonry and atlas coordinates for props.
def new(name,cls,factory):
    if E.does_asset_exist(folder+'/'+name):return load(name)
    return AT.create_asset(name,folder,cls,factory())
def start(name):
    global mat
    mat=new('M_'+name,u.Material,u.MaterialFactoryNew)
    EL.delete_all_material_expressions(mat)
    if name not in ('Glazing','Clear','Precipitation'):prop(mat,'used_with_nanite',True)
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
    if name in retention and parent not in ('Emitter','Print','Carriageway'):
        vals['Retention']=retention[name]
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
# Authored UVs for the kit and scanned objects. Only the metric surfaces
# need a world scale and wall-foot weathering.
def shop_materials():
    # Props retain the vendor atlas and have no rising damp. Drop both
    # unused concrete reads and their gradient calculations for these slots.
    start('Print')
    out(sample('Print','Diffuse',True),'BASE_COLOR')
    out(scalar('Rough',.72),'ROUGHNESS')
    finish()
    instance('Print','Print',Diffuse='Print_Diffuse')
    start('Atlas')
    d,n,arm=[sample('brick_wall_04',s,True) for s in types]
    surface(code('return Albedo.rgb*Dye.rgb;',Albedo=d,Dye=color('Tint',(1,1,1))),channel(arm,1),channel(arm,2))
    out(n,'NORMAL')
    out(arm,'AMBIENT_OCCLUSION','R')

    finish()
    for name,maps,tint,rate,dirt in schedule():
        if rate==1 and not dirt:
            instance(name,'Atlas',Tint=tint,**maps)
            continue
        instance(name,'Masonry',Tint=tint,Patina=dirt,TilesPerM=rate,**maps)
    instance('Parchment','Finish',Tint=(.64,.531,.359),Rough=.75,Metal=0.)
    instance('Patina','Finish',Tint=(.047,.121,.114),Rough=.43,Metal=.44)
    instance('Display','Glazing',Density=.127,Tint=(.013,.019,.02),Rough=.068)
    instance('Vermilion','Clear',Tint=(.148,.0069,.0043),Metal=.35,BaseRoughness=.34,TopRoughness=.129)
    instance('Cabin','Glazing',Density=.32,Tint=(.008,.012,.013),Rough=.065)
