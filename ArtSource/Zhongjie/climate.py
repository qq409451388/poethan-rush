"""UE editor graph helpers, executed once per import by import_ue.py."""
collection = new('MPC_Environment',u.MaterialParameterCollection,u.MaterialParameterCollectionFactoryNew)
keys = ['Rain','Snow','Lamp','Daylight']
if not collection.get_editor_property('scalar_parameters'):
    params=[]
    for name in keys:
        param=u.CollectionScalarParameter()
        prop(param,'parameter_name',name)
        prop(param,'default_value',float(name=='Lamp'))
        params.append(param)
    prop(collection,'scalar_parameters',params)
    save(collection)
assert [str(p.get_editor_property('parameter_name')) for p in collection.get_editor_property('scalar_parameters')]==keys

def env(key):
    return node('CollectionParameter',collection=collection,parameter_name=key)

def climate():
    # G/B are the material's capacity to retain water and snow respectively.
    # The open sky test is carried by the mesh, not the colour texture.
    return code((here/'climate.ush').read_text(),2,Rain=env('Rain'),Snow=env('Snow'),
                Facing=node('PixelNormalWS'),Mask=node('VertexColor'),Capacity=color('Retention',(.35,.64,.8)))

def channel(data,index):
    mask=node('ComponentMask',r=index==0,g=index==1,b=index==2,a=False)
    link(data,mask)
    return mask

def surface(base,rough,metal=None,coat=None):
    response=climate()
    out(code('return lerp(Dry.rgb*(1.-.32*Film.x),float3(.724,.772,.823),Film.y);',
             Dry=base,Film=response),'BASE_COLOR')
    out(code('return lerp(lerp(Dry,max(.14,Dry*.48),Film.x),.79,Film.y);',1,
             Dry=rough,Film=response),'ROUGHNESS')
    if metal:
        out(code('return Dry*(1.-Film.y);',1,Dry=metal,Film=response),'METALLIC')
    if coat:
        out(code('return Dry*(1.-Film.y);',1,Dry=coat,Film=response),'CUSTOM_DATA0')

retention={}
for items,cap in [
    ('Parchment Print Folio Paper Walnut Shadow Rotor Pendant Office',(0.,0.,0.)),
    ('Bark Trunk Twig Ginkgo Shade Tip Crown',(.25,.52,.51)),
    ('Steel Bronze Jade Wine Iron Patina Cover Alloy Reflector',(.09,.39,.61)),
    ('Carbon Vermilion',(.07,.28,.47)),
    ('Rubber',(.15,.18,.04)),
    ('Paving Walk Stone Cast Limestone',(.43,.78,.81)),
    ('Tile BlueBrick Brick AgedBrick',(.51,.72,.91)),
    ('Glass Display Smoke Cabin',(.03,.3,.12)),
    ('Oak Elm Joinery Canvas',(.4,.62,.44))]:
    for name in items.split():retention[name]=cap

def precipitation():
    start('Precipitation')
    prop(mat,'blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
    prop(mat,'shading_model',u.MaterialShadingModel.MSM_UNLIT)
    prop(mat,'two_sided',True)
    uv=node('TextureCoordinate')
    # UV1 carries an independent phase, identical on all vertices of a flake.
    out(code("""float t=Clock*lerp(.15,1.14,Rain)+Seed.x;
        float f=frac(t);
        return float3(18.*sin(6.283*f+Seed.y),0.,(1.-f)*920.-460.+(UVm.y-.5)*Rain*15.);""",
        Clock=node('Time'),Seed=node('TextureCoordinate',coordinate_index=1),UVm=uv,Rain=env('Rain')),'WORLD_POSITION_OFFSET')
    out(code('return float3(.67,.79,.92)*lerp(1.9,2900.,Light);',Light=env('Daylight')),'EMISSIVE_COLOR')
    out(code('float2 d=UVm-.5;return saturate(1.-4.*dot(d,d))*(.105*Rain+.56*Snow)*smoothstep(115.,320.,Distance);',1,Distance=node('PixelDepth'),
             Rain=env('Rain'),Snow=env('Snow'),UVm=uv),'OPACITY')
    finish()
