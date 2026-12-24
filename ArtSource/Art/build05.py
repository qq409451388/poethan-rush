from pathlib import Path
previous=(Path(__file__).parent/'build04.py').read_text(encoding='utf-8-sig')
exec(previous.split("start('Dusk04'")[0])

start('Bough05')
prop(mat,'blend_mode',u.BlendMode.BLEND_MASKED)
prop(mat,'opacity_mask_clip_value',.38)
b=tex('Branch05')
c=coord()
v=vertex()
leaves='float3 q=Texture2DSample(Tex,TexSampler,Co).rgb;return lerp(q,q.ggg,.11)*Col.rgb*float3(1.,.90,.78)'
emit('BASE_COLOR',leaves+';',Tex=b,Co=c,Col=v)
emit('EMISSIVE_COLOR',leaves+'*.13;',Tex=b,Co=c,Col=v)
emit('OPACITY_MASK','return Texture2DSample(Tex,TexSampler,Co).a;',Tex=b,Co=c)
fixed('ROUGHNESS',.84)
fixed('SPECULAR',.23)
finish()

start('Leaves05')
prop(mat,'blend_mode',u.BlendMode.BLEND_MASKED)
prop(mat,'opacity_mask_clip_value',.42)
st=tex('trees')
c=coord()
vc=vertex()
tone="""float3 a=Texture2DSample(Leaves,LeavesSampler,Co).rgb;
float3 h=lerp(a,a.ggg,.17)*float3(.86,.94,.82);
float3 clipped=min(h,float3(.34,.47,.28))*Vcol.rgb;"""
emit('BASE_COLOR',tone+'return clipped;',Leaves=st,Co=c,Vcol=vc)
emit('EMISSIVE_COLOR',tone+'return clipped*.265;',Leaves=st,Co=c,Vcol=vc)
emit('OPACITY_MASK','return Texture2DSample(Leaves,LeavesSampler,Co).a;',Leaves=st,Co=c)
fixed('ROUGHNESS',1.)
fixed('SPECULAR',0.)
finish()

start('Northern05',False,True)
prop(mat,'is_sky',True)
emit('EMISSIVE_COLOR','''float3 q=Texture2DSample(Tex,TexSampler,Co).rgb;
float3 c=lerp(q,q.ggg,.39);
float edge=smoothstep(.41,.86,Co.y);
return c*lerp(float3(.17,.29,.52),float3(.61,.31,.21),edge)+float3(.024,.024,.054)+edge*edge*float3(.072,.028,.012);''',Tex=tex('beijing'),Co=coord())
finish()

for name,kind in [('Windows05','Office05'),('Store05','Shops05'),('Shopfront05','Arcade05'),('Display05','District05')]:
    start(name)
    inst()
    t=tex(kind)
    wp=world()
    n=node('PixelNormalWS',-910,530)
    eye=node('CameraVectorWS',-920,655)
    ar=dict(Tex=t,Wp=wp,Nm=n,Eye=eye)
    code="""float2 axis=abs(Nm.x)>abs(Nm.y)?float2(0,sign(Nm.x)):float2(-sign(Nm.y),0);
float u=dot(Wp.xy,axis)*.01;
float z=Wp.z*.01;
float3 refl=reflect(-Eye,Nm);
float side=dot(refl.xy,axis);
float face=saturate(1.-abs(Nm.z)*1.8);
float glint=pow(1.-abs(dot(Nm,Eye)),3.);
"""
    if kind=='Office05':
        code+="""
float2 p=float2(u/24.,-z/27.6);
float2 tile=floor(p);
float seed=frac(sin(dot(tile,float2(17.42,5.39)))*2396.);
p+=float2(.25*floor(seed*4.),0);
float3 d=Texture2DSample(Tex,TexSampler,p).rgb;
float floorSeed=frac(sin(floor(z/3.45)*13.1+tile.x)*345.);
float3 ton=lerp(float3(.72,.85,1.),float3(1.,.84,.66),seed);
float3 col=d*ton*(.36+.66*floorSeed)*face;
"""
        emit('BASE_COLOR',code+'return .20*col+float3(.009,.019,.032);',**ar)
        emit('EMISSIVE_COLOR',code+'return col*1.72+float3(.018,.041,.071)*glint*face;',**ar)
    else:
        code+="""
float2 p=float2((u+side*.16)/14.,-z/3.91);
float2 id=floor(p);
float k=frac(sin(dot(id,float2(29.32,47.62)))*3781.);
"""
        if kind=='District05':
            code+="""
float lid=floor(u/3.54);
float a=floor(16.*frac(sin(lid*17.39+Nm.x*21.03)*3584.36));
p=(float2(fmod(a,4.),floor(a*.25))+.016+.968*frac(float2(u/3.54,-z/3.30)))*.25;
"""
        code+="""
float3 d=Texture2DSample(Tex,TexSampler,p).rgb;
float3 col=d*face*lerp(float3(.80,.98,1.),float3(1.,.85,.73),k);
"""
        emit('BASE_COLOR',code+'return col*.47+float3(.021,.018,.017);',**ar)
        emit('EMISSIVE_COLOR',code+'return (1.13+.5*k)*col*(1.-glint*.68)+glint*float3(.024,.047,.084)*face;',**ar)
    fixed('ROUGHNESS',.198)
    fixed('METALLIC',.39)
    finish()
start('Enamel05')
prop(mat,'shading_model',u.MaterialShadingModel.MSM_CLEAR_COAT)
n=node('PixelNormalWS',-825,510)
eye=node('CameraVectorWS',-810,410)
emit('BASE_COLOR','''float f=1.-saturate(abs(dot(Eye,Pix)));
return Base.rgb*lerp(float3(.87,.73,.68),float3(.32,.39,.54),f*f);''',Eye=eye,Pix=n,Base=tint())
emit('EMISSIVE_COLOR','''float3 r=reflect(-Eye,Pix);
float2 uv=float2(atan2(r.y,r.x)*.15915+.5,.815-asin(clamp(r.z,-1.,1.))*.76);
float3 env=Texture2DSample(Sky,SkySampler,uv).rgb;
float w=pow(1.-saturate(abs(dot(Eye,Pix))),3.);
return env*(.009+.11*w)*smoothstep(-.09,.16,r.z);''',Eye=eye,Pix=n,Sky=tex('sanya'))
fixed('CUSTOM_DATA0',1)
fixed('CUSTOM_DATA1',.105)
fixed('ROUGHNESS',.245)
fixed('METALLIC',.49)
finish()

start('Tar05')
t=tex('road')
uv=coord()
wet=scalar('Wet',.3,170)
lanewidth=scalar('Lane',4.5,340)
festival=scalar('Festival',0,430)
args=dict(Tex=t,Co=uv,Wi=wet,La=lanewidth)
roadcode="""
float2 p=Co*4.;
float t=Texture2DSample(Tex,TexSampler,Co*.725).g;
float fine=Texture2DSample(Tex,TexSampler,Co.yx*1.725).g;
float macro=Texture2DSample(Tex,TexSampler,Co*float2(.125,.273)).g;
float stripe=Texture2DSample(Tex,TexSampler,Co*float2(.05,.86)).g;
float pool=Texture2DSample(Tex,TexSampler,Co.yx*float2(.42,.15)+macro*.29).r;
float spatter=smoothstep(.096,.212,macro*.53+pool*.47+.26*(stripe-.13));
float wander=.026*sin(.03926991*p.x)+.012*sin(.19634954*p.x);
float wear=abs(abs(frac(p.y/La+wander)-.5)*La-.78);
float tires=1.-smoothstep(.052,.35,wear);
float water=Wi*saturate(spatter*1.14+.21);
float dark=1.-tires*(.067+.165*saturate(stripe*4.));
"""
emit('BASE_COLOR',roadcode+'''float lum=.018+.24*t+.107*fine+.094*macro;
float band=smoothstep(.005,.042,abs(frac(p.y/La+.5+.004*sin(.1*p.x))-.5));
return float3(.91,.927,.96)*lum*dark*(1.-.54*water)*(.88+.12*band);''',**args)
emit('ROUGHNESS',roadcode+'return clamp(.493+.58*(t-.14)+.33*(fine-.15)+.36*(stripe-.14)-.396*water-.04*tires,.093,.74);',**args)
emit('NORMAL','''float a=Texture2DSample(Tex,TexSampler,Co*.725).g;
float b=Texture2DSample(Tex,TexSampler,Co*.725+float2(.0023,0.)).g;
float c=Texture2DSample(Tex,TexSampler,Co*.725+float2(0.,.0023)).g;
float2 n=float2(a-b,a-c)*.91;return normalize(float3(n,1.));''',Tex=t,Co=uv)
emit('EMISSIVE_COLOR',roadcode+'''float block=floor(p.x/40.);
float x=p.x-block*40.-20.;
float y=abs(p.y-9.);
float s=y-6.37+(.5-t)*.48+(macro-.12)*2.1;
float ribbon=exp2(-s*s*2.2-x*x*.034);
float wash=exp2(-s*s*.32-.009*x*x);
float3 lights=lerp(float3(.29,.54,.97),float3(1.,.48,.17),max(Fest,step(.49,1.-abs(fmod(floor(block/3.),3.)-1.))));
return lights*(ribbon*.071+wash*.022)*water*max(0.,Wi-.54)*2.1*saturate((.23-fine)*9.);''',**args,Fest=festival)
fixed('SPECULAR',.46)
finish()
u.log('RUSH05_MATS_READY')
