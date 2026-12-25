# Executed by import_ue.py. Mesh UV0 is in metres except the two scanned props.
def new(name,cls,factory):
    if E.does_asset_exist(folder+'/'+name):return load(name)
    return AT.create_asset(name,folder,cls,factory())
def start(name):
    global mat
    mat=new('M_'+name,u.Material,u.MaterialFactoryNew)
    EL.delete_all_material_expressions(mat)
    if name not in ('Glazing','Clear'):prop(mat,'used_with_nanite',True)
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
# Long streaks and mineral deposits on vertical masonry. Keep scanned prop
# UVs intact. Both albedo and roughness follow the same deposit field.
deposits=code("""float2 t=UVm*float2(.193,.069);
float film=Texture2DSampleGrad(Atlas,AtlasSampler,t,ddx(t),ddy(t)).r;
// Imported FBX V points down. Wet plinths fade above the splash zone.
float z=abs(1.-UVm.y);
float splash=1.-smoothstep(.045,.54+film*.47,z);
float2 runoffUV=UVm*float2(.71,.034);
float run=Texture2DSampleGrad(Atlas,AtlasSampler,runoffUV,ddx(runoffUV),ddy(runoffUV)).g;
float porous=saturate(.64-1.64*film);
return Amount*saturate(porous*(.27+1.45*saturate(.51-1.67*run))+
                       splash*(.31+porous));""",1,UVm=uv,Atlas=sample('concrete_wall_005','Diffuse'),Amount=scalar('Patina',0))
out(code('return Albedo.rgb*Dye.rgb*(1.-.48*Dirt);',Albedo=d,Dye=color('Tint',(1,1,1)),Dirt=deposits),'BASE_COLOR')
out(n,'NORMAL')
out(arm,'AMBIENT_OCCLUSION','R')
out(code('return clamp(Pack.g+.093*Dirt,.035,1.);',1,Pack=arm,Dirt=deposits),'ROUGHNESS')
out(arm,'METALLIC','B')
finish()
for name,src,tint in [
    ('Brick','brick_wall_04',(1,.88,.78)),('BlueBrick','dark_brick_wall',(.8,.9,1)),
    ('Walk','rectangular_paving',(.78,.77,.74)),('Tile','grey_roof_tiles',(.54,.58,.62)),
    ('Cast','concrete_wall_005',(.75,.73,.68)),('Lime','white_plaster_02',(.67,.61,.52)),
    ('Stone','granite_tile',(.66,.61,.56)),('Bark','chinese_hackberry_bark',(.64,.57,.49)),
    ('Oak','wood_table',(.48,.26,.14)),('Elm','wood_table',(.18,.063,.035)),
    ('Cover','water_manhole_cover',(1,1,1)),('Bench','painted_wooden_bench',(1,1,1)),
    ('Planter','planter_box_02',(1,1,1)),('Chair','chinese_armchair',(1,1,1)),
    ('Hydrant','fire_hydrant',(1,1,1)),('Trunk','tree_small_02',(1,1,1))]:
    instance(name,'Masonry',Tint=tint,Patina=1 if name in ('Lime','Brick','BlueBrick','Cast','Stone') else 0,TilesPerM=1 if name in ('Cover','Bench','Planter','Chair','Hydrant','Trunk') else 1000/sources[src]['mm'][0],
             **{s:src+'_'+s for s in types})

instance('Twig','Masonry',Diffuse='tree_small_02_branch_diff',nor_dx='tree_small_02_branch_nor_dx',arm='tree_small_02_branch_arm')
start('Crown')
prop(mat,'blend_mode',u.BlendMode.BLEND_MASKED)
prop(mat,'opacity_mask_clip_value',.158)
prop(mat,'two_sided',True)
prop(mat,'shading_model',u.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
def leafmap(key,t):
    return node('TextureSample',texture=load('tree_small_02_leaves_'+key),sampler_type=getattr(u.MaterialSamplerType,'SAMPLERTYPE_'+t))
leaf=leafmap('diff','COLOR')
out(leaf,'BASE_COLOR')
out(code('return Surface.rgb*.74;',Surface=leaf),'SUBSURFACE_COLOR')
out(leafmap('nor_dx','NORMAL'),'NORMAL')
out(leafmap('alpha','MASKS'),'OPACITY_MASK','R')
pack=leafmap('arm','MASKS')
out(pack,'ROUGHNESS','G')
out(pack,'AMBIENT_OCCLUSION','R')
finish()
instance('Crown','Crown')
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
    ('Rubber',(.018,.019,.02),.69,0),('Rotor',(.31,.297,.27),.42,.95),
    ('Office',(.09,.117,.128),.24,.32),('Reflector',(.215,.005,.002),.26,.12),('Alloy',(.43,.444,.457),.23,.98),('Tar',(.018,.016,.014),.64,0)]:
    instance(name,'Finish',Tint=rgb,Rough=r,Metal=m)
start('Clear')
prop(mat,'shading_model',u.MaterialShadingModel.MSM_CLEAR_COAT)
out(color('Tint',(.32,.011,.006)),'BASE_COLOR')
for slot,k,v in [('METALLIC','Metal',.44),('ROUGHNESS','BaseRoughness',.31),
                 ('CUSTOM_DATA0','Coat',1),('CUSTOM_DATA1','TopRoughness',.082)]:
    out(scalar(k,v),slot)
finish()
instance('Vermilion','Clear',Tint=(.154,.008,.005),Metal=.41,BaseRoughness=.39,TopRoughness=.178)
instance('Carbon','Clear',Tint=(.016,.019,.022),Metal=.17,BaseRoughness=.47,TopRoughness=.23)
start('Glazing')
prop(mat,'blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
prop(mat,'translucency_lighting_mode',u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
prop(mat,'two_sided',True)
out(color('Tint',(.045,.075,.084)),'BASE_COLOR')
out(scalar('Rough',.087),'ROUGHNESS')
out(scalar('Density',.24),'OPACITY')
finish()
instance('Glass','Glazing',Density=.164,Tint=(.006,.009,.01),Rough=.082)
instance('Smoke','Glazing',Density=.36,Tint=(.009,.014,.016),Rough=.092)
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
instance('Clock','Emitter',Lens=(.63,.55,.4),Radiance=(.84,.76,.59))
instance('SilkLamp','Emitter',Lens=(.55,.042,.008),Radiance=(1.6,.15,.017))
instance('Letter','Emitter',Lens=(.74,.58,.29),Radiance=(1.92,1.32,.65))
instance('Opal','Emitter',Radiance=(12,8.5,5.3))
instance('Pendant','Emitter',Radiance=(5.6,2.8,1.07))

start('Carriageway')
# Derivatives from continuous road space, never from a cell ID.
for slot,key,tail in [('BASE_COLOR','Diffuse','float3 binder=lerp(a*float3(.184,.203,.223),b*float3(.265,.478,.872),grout); binder=lerp(binder,c*float3(.39,.414,.48),old); return lerp(lerp(edgeTint,binder*(1.-.31*wet)*(1.-.19*patch-.44*joint)*(1.-.115*rut)+.009*dust,fade),enamel,paint*.84);'),
    ('NORMAL','nor_dx','float2 xy=lerp(lerp(a.xy,b.xy,grout)*2.-1.,c.yx*2.-1.,old)*(1.-.87*wet)*(1.-.28*paint); return normalize(lerp(edgeNormal,float3(xy,sqrt(saturate(1.-dot(xy,xy)))),fade));'),
    ('ROUGHNESS','arm','return float2(lerp(lerp(edgeRough,clamp(base.g-.135-.086*rut-.14*joint-.17*paint,.42,.91),fade),.265,wet),lerp(1.,base.r,fade));')]:
    body=(here/'asphalt.ush').read_text()+(here/'transition.ush').read_text()+tail
    surface=code(body,2 if key=='arm' else 3,UVm=node('TextureCoordinate'),Atex=sample('asphalt_04',key),
             OldTex=node('TextureObject',texture=E.load_asset('/Game/RushArt/road')),
             Btex=sample('asphalt_05',key),Ctex=sample('asphalt_02',key),Weather=sample('asphalt_05','Diffuse'),Moisture=scalar('ResidualWater',.79))
    if key=='arm':
        for prop_name,channel in [('ROUGHNESS','r'),('AMBIENT_OCCLUSION','g')]:
            mask=node('ComponentMask',r=channel=='r',g=channel=='g',b=False,a=False)
            link(surface,mask)
            out(mask,prop_name)
    else:out(surface,slot)
finish()
instance('Road','Carriageway',ResidualWater=.79)
