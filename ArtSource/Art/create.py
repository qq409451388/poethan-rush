from pathlib import Path
import unreal as u
base=Path(__file__).resolve().parent.parent
folder="/Game/RushArt"
E=u.EditorAssetLibrary
EL=u.MaterialEditingLibrary
AT=u.AssetToolsHelpers.get_asset_tools()
E.make_directory(folder)
def prop(o,k,v):
    o.set_editor_property(k,v)
def grab(filename):
    path=folder+'/'+Path(filename).stem
    if E.does_asset_exist(path):return E.load_asset(path)
    task=u.AssetImportTask()
    for key,value in {"filename":str(base/filename),"destination_path":folder,"automated":True,"replace_existing":True,"save":True}.items():
        prop(task,key,value)
    AT.import_asset_tasks([task])
    names=task.get_editor_property("imported_object_paths")
    if not names: raise RuntimeError(filename)
    return E.load_asset(names[0])
for f in ['engine.wav','air6.wav','skid.wav']:
    snd=grab(f)
    prop(snd,'looping',True)
    E.save_loaded_asset(snd,False)
road=grab('road.png')
sky=grab('sanya.png')
def node(cls,x,y,**kwargs):
    n=EL.create_material_expression(mat,getattr(u,'MaterialExpression'+cls),x,y)
    for k,v in kwargs.items():prop(n,k,v)
    return n
def link(a,b,pin="",out=""):
    assert EL.connect_material_expressions(a,out,b,pin), pin
def output(n,slot,out=""):
    assert EL.connect_material_property(n,out,getattr(u.MaterialProperty,'MP_'+slot)),slot
def start(name,glass=False,unlit=False):
    global mat
    path=folder+'/'+name
    mat=E.load_asset(path) if E.does_asset_exist(path) else AT.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    EL.delete_all_material_expressions(mat)
    prop(mat,'two_sided',True)
    if glass:
        prop(mat,'blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
    if unlit:prop(mat,'shading_model',u.MaterialShadingModel.MSM_UNLIT)
    if name=='Surface':
        prop(mat,'used_with_instanced_static_meshes',True)
def finish():
    EL.layout_material_expressions(mat)
    E.save_loaded_asset(mat,False)
    u.log('SURFACE_SAVED '+mat.get_name())
def scalar(k,v,y):
    return node('ScalarParameter',-560,y,parameter_name=k,default_value=v)
for name in ['Surface','Glass']:
    start(name,name=='Glass')
    color=node('VectorParameter',-600,-200,parameter_name='Paint',default_value=u.LinearColor(.1,.1,.1,1))
    output(color,'BASE_COLOR')
    output(scalar('Rough',.4,50),'ROUGHNESS')
    output(scalar('Metal',.15,170),'METALLIC')
    emit=node('Multiply',-200,440)
    link(color,emit,'A')
    link(scalar('Glow',0,460),emit,'B')
    output(emit,'EMISSIVE_COLOR')
    if name=='Glass':output(scalar('Alpha',.15,580),'OPACITY')
    finish()
start('Tar')
t=node('TextureSample',-900,0,texture=road)
m=node('Multiply',-520,0,const_b=.50)
link(t,m,'A','RGB')
col=node('VertexColor',-520,230)
mix=node('Multiply',-200,0)
link(m,mix,'A')
link(col,mix,'B')
output(mix,'BASE_COLOR')
output(scalar('Rough',.56,310),'ROUGHNESS')
finish()
start('Sky',False,True)
prop(mat,'is_sky',True)
t=node('TextureSample',-900,0,texture=sky)
m=node('Multiply',-440,0,const_b=1.85)
link(t,m,'A','RGB')
output(m,'EMISSIVE_COLOR')
finish()
start('Trail',True,True)
color=node('VectorParameter',-650,0,parameter_name='Paint',default_value=u.LinearColor(.004,.005,.009,1))
output(color,'EMISSIVE_COLOR')
vc=node('VertexColor',-800,200)
op=node('Multiply',-400,250)
link(vc,op,'A','A')
link(scalar('Alpha',.8,440),op,'B')
output(op,'OPACITY')
finish()
u.log("RUSH_ART_OK")
