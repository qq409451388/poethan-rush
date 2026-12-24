from pathlib import Path
src=(Path(__file__).parent/'create.py').read_text(encoding='utf-8-sig')
exec(src[:src.index("for f in ['engine.wav")] + src[src.index('def node('):src.index("for name in ['Surface'")])
def tex(name):
    return node('TextureObject',-1110,0,texture=grab(name+'.png'))
def emit(propname,code,**args):
    inputs=[]
    for k in args:
        arg=u.CustomInput()
        prop(arg,'input_name',k)
        inputs.append(arg)
    oned=propname in ('ROUGHNESS','METALLIC','OPACITY_MASK','CUSTOMIZED_UV_0','SPECULAR','CUSTOM_DATA_0','CUSTOM_DATA_1')
    cur=node('Custom',-100,0,code=code,description=propname,inputs=inputs,output_type=getattr(u.CustomMaterialOutputType,'CMOT_FLOAT1' if oned else 'CMOT_FLOAT3'))
    for k,v in args.items():link(v,cur,k)
    output(cur,propname)
def fixed(p,val):
    output(node('Constant',-150,500,r=val),p)
def inst():
    prop(mat,'used_with_instanced_static_meshes',True)
def coord():
    return node('TextureCoordinate',-1100,100)
def vertex():
    return node('VertexColor',-600,100)
def world():
    return node('WorldPosition',-840,300)
def time():
    return node('Time',-650,500)
def tint():
    return node('VectorParameter',-640,-180,parameter_name='Paint',default_value=u.LinearColor(.28,.28,.28,1))
start('Dusk04',False,True)
prop(mat,'is_sky',True)
emit('EMISSIVE_COLOR','float3 c=Texture2DSample(Tex,TexSampler,Co).rgb;return lerp(c,c.ggg,.54)*float3(.23,.40,.47)+float3(.009,.017,.033);',Tex=tex('beijing'),Co=coord())
finish()
start('PeakSky04',False,True)
prop(mat,'is_sky',True)
emit('EMISSIVE_COLOR','float3 c=Texture2DSample(Tex,TexSampler,Co).rgb;return lerp(c,c.ggg,.45)*float3(1.72,1.43,1.21);',Tex=tex('sanya'),Co=coord())
finish()
for typ in ('Frond','Broadleaf','Autumn'):
    start(typ+'04')
    prop(mat,'blend_mode',u.BlendMode.BLEND_MASKED)
    prop(mat,'opacity_mask_clip_value',.37)
    st=tex('Palm04' if typ=='Frond' else 'trees')
    c=coord()
    vc=vertex()
    tone='float3(.88,.92,.80)' if typ=='Frond' else 'float3(.87,.90,.76)'
    swatch='float3 a=Texture2DSample(Leaves,LeavesSampler,Co).rgb;float3 h=lerp(a,a.ggg,.17)*'+tone+';'
    if typ=='Autumn':swatch+='h=float3(a.g*1.78,a.g*.55,a.g*.13);'
    emit('BASE_COLOR',swatch+'return h*Vcol.rgb;',Leaves=st,Co=c,Vcol=vc)
    emit('EMISSIVE_COLOR',swatch+'return h*Vcol.rgb*.20;',Leaves=st,Co=c,Vcol=vc)
    emit('OPACITY_MASK','return Texture2DSample(Leaves,LeavesSampler,Co).a;',Leaves=st,Co=c)
    fixed('ROUGHNESS',.76)
    fixed('SPECULAR',.265)
    finish()
start('Canopy04')
emit('BASE_COLOR','''float2 q=(Wp.xy+Wp.z*float2(.43,.85))*.00019;
float3 a=Texture2DSample(Tex,TexSampler,q).rgb;
float3 b=Texture2DSample(Tex,TexSampler,q.yx*2.17).rgb;
float3 c=lerp(a,b,.29);return lerp(c,c.ggg,.17)*Vcol.rgb*float3(1.19,1.06,.98);''',Tex=tex('Forest04'),Wp=world(),Vcol=vertex())
fixed('ROUGHNESS',.91)
finish()
for kind in ('Stone','Bark','Lawn','Sand','Facade'):
    start(kind+'04')
    inst()
    t=tex('road')
    w=world()
    co=coord()
    prefix='''float2 p=(Wp.xy+Wp.z*float2(.64,.78))*.01;
float grit=Texture2DSample(Tex,TexSampler,p*.34).g;
float n=Texture2DSample(Tex,TexSampler,p*.051).g;
float k=sin(p.x*1.7+sin(p.y*.71))*cos(p.y*.55);'''
    if kind=='Stone':
        emit('BASE_COLOR',prefix+'''float stone=Texture2DSample(Tex,TexSampler,p.yx*.131).g;
float bands=frac(Wp.z*.0041+(Wp.x-Wp.y)*.00069+n*2.7+grit*.76+.15*k);
float w=smoothstep(.0,.29,bands)*(.73+.23*k);
return float3(.315,.253,.172)*(.21+grit*1.72+stone*1.12+n*2.2)*(.52+.61*w)*Vcol.rgb;''',Tex=t,Wp=w,Vcol=vertex())
    if kind=='Bark':
        emit('BASE_COLOR',prefix+'''float band=frac(Wp.z*.078+sin(p.x*8.)*.12+grit);
return float3(.34,.225,.137)*(.46+grit*1.83+n)*(.36+.64*smoothstep(.0,.37,band));''',Tex=t,Wp=w)
    if kind=='Sand':
        emit('BASE_COLOR',prefix+'return float3(.64,.49,.31)*(.63+grit*1.35+n*.73+k*.027);',Tex=t,Wp=w)
    if kind=='Lawn':
        emit('BASE_COLOR',prefix+'''float3 a=Texture2DSample(Veg,VegSampler,p*.094).rgb;
return (a*float3(1.54,1.23,.92)+float3(.069,.072,.019))*(.56+grit*1.32+n*.7+.12*k);''',Tex=t,Wp=w,Veg=tex('Forest04'))
    if kind=='Facade':
        emit('BASE_COLOR',prefix+'''return Base.rgb*(.85+grit*.44+n*.36);''',Tex=t,Wp=w,Base=tint())
    output(scalar('Rough',.79,300),'ROUGHNESS')
    output(scalar('Metal',0,200),'METALLIC')
    finish()
start('Windows04')
inst()
wind='''float2 p=float2((Wp.x+Wp.y*.92)*.0057,Wp.z/345.);
float2 id=floor(p);float2 g=abs(frac(p)-.5);
float a=frac(sin(dot(id,float2(16.49,77.32)))*4341.);
float b=frac(sin(dot(floor(id*float2(.22,1)),float2(23.9,17.62)))*8743.);
float mask=saturate((.45-g.x)*45.)*saturate((.34-g.y)*32.);
float3 warm=lerp(float3(.46,.69,.96),float3(1,.59,.25),smoothstep(.53,.58,b));
float panel=(a*.29+.71)*mask;'''
emit('BASE_COLOR',wind+'return float3(.043,.077,.121)*(.17+.83*panel);',Wp=world())
emit('EMISSIVE_COLOR',wind+'return warm*panel*(.015+step(.672,b*.57+a*.43)*(.16+a*a*.7));',Wp=world())
fixed('ROUGHNESS',.25)
fixed('METALLIC',.36)
finish()
start('Enamel04')
prop(mat,'shading_model',u.MaterialShadingModel.MSM_CLEAR_COAT)
emit('BASE_COLOR','float v=1-saturate(abs(dot(Eye,Pix)));return lerp(Base.rgb,Base.rgb*float3(.50,.60,.76),v*v);',Eye=node('CameraVectorWS',-810,410),Pix=node('PixelNormalWS',-810,630),Base=tint())
fixed('CUSTOM_DATA0',1)
fixed('CUSTOM_DATA1',.086)
fixed('ROUGHNESS',.262)
fixed('METALLIC',.33)
finish()
start('Tar04')
t=tex('road')
uv=coord()
wet=scalar('Wet',.3,170)
lanewidth=scalar('Lane',4.5,340)
roadcode="""
float2 p=Co*4;
float t=Texture2DSample(Tex,TexSampler,Co*.765).g;
float fine=Texture2DSample(Tex,TexSampler,Co.yx*1.732).g;
float macro=Texture2DSample(Tex,TexSampler,Co*float2(.14,.31)).g;
float stripe=Texture2DSample(Tex,TexSampler,Co*float2(.09,.84)).g;
float spatter=saturate((macro-.125)*6.+(stripe-.12)*2.3);
float wear=abs(abs(frac(p.y/La+.018*sin(.27*p.x)+.009*sin(.91*p.x))-.5)*La-.78);
float tires=1.-smoothstep(.08,.31,wear);
float water=Wi*saturate(spatter*1.8+.40);
float dark=1.-tires*(.06+.16*saturate(stripe*4.));
"""
emit('BASE_COLOR',roadcode+'''float lum=.031+.26*t+.112*fine+.06*macro;
return float3(.86,.89,.96)*lum*dark*(1.-.41*water);''',Tex=t,Co=uv,Wi=wet,La=lanewidth)
emit('ROUGHNESS',roadcode+'return clamp(.52+.5*(t-.14)+.36*(fine-.15)+.3*(stripe-.17)-.465*water-.052*tires,.075,.73);',Tex=t,Co=uv,Wi=wet,La=lanewidth)
emit('NORMAL','''float a=Texture2DSample(Tex,TexSampler,Co*.765).g;
float b=Texture2DSample(Tex,TexSampler,Co*.765+float2(.0023,0.)).g;
float c=Texture2DSample(Tex,TexSampler,Co*.765+float2(0.,.0023)).g;
float2 n=float2(a-b,a-c)*.70;return normalize(float3(n,1.));''',Tex=t,Co=uv)
fixed('SPECULAR',.40)
finish()
start('Mark04')
emit('BASE_COLOR','''float b=Texture2DSample(Tex,TexSampler,Wp.xy*.0033).g;
float a=Texture2DSample(Tex,TexSampler,Wp.xy*.00089).g;
return Base.rgb*(.56+.36*saturate(b*4.8))*(.75+.25*smoothstep(.07,.22,a));''',Tex=tex('road'),Wp=world(),Base=tint())
fixed('ROUGHNESS',.43)
output(scalar('Glow',.015,240),'EMISSIVE_COLOR')
finish()
start('Tide04')
wp=world()
ti=time()
ocean="""float2 p=Wp.xy*.01; float s=tm*.83;
float2 cells=p*.031;
float ripple=Texture2DSample(Grain,GrainSampler,cells+float2(s*.01,0)).g;
p+=float2(1.9*ripple,.51*sin(.62*p.x)+1.25*sin(.18*p.y+sin(.37*p.x))+ripple*2.7);
float a=sin(p.x*.81+p.y*1.93+s+sin(p.y*.36));
float b=sin(p.x*2.54-p.y*3.1-s*2.1+.83*a);
float c=sin(p.x*4.7+p.y*8.7+s*3.1+.84*b);
float d=sin(p.x*12.2-p.y*10.1-s*3.3+a);
float fade=1.-smoothstep(4200.,26000.,Dist);
float f=saturate((a*.39+b*.26+c*.22+d*.13)*.5*fade+.5);"""
dist=node('PixelDepth',-1000,610)
grain=tex('road')
emit('BASE_COLOR',ocean+'return Base.rgb*(.41+.41*f+ripple)+.076*smoothstep(.72,.95,f);',Wp=wp,tm=ti,Base=tint(),Grain=grain,Dist=dist)
emit('NORMAL',ocean+'return normalize(float3(float2(.72*b+.65*c+.17*d,a+.47*b+.51*c+.26*d)*.079*fade,1.));',Wp=wp,tm=ti,Grain=grain,Dist=dist)
fixed('ROUGHNESS',.235)
fixed('SPECULAR',.38)
finish()
u.log('RUSH04_MATS_READY')
