"""Run in the isolated Art project via UnrealEditor-Cmd, never in a game world."""
import unreal as u
import json, os
from pathlib import Path

here=Path(__file__).resolve().parent
cache=here.parents[1]/'Saved/Zhongjie'
folder='/Game/Zhongjie'
E=u.EditorAssetLibrary
AT=u.AssetToolsHelpers.get_asset_tools()
EL=u.MaterialEditingLibrary
E.make_directory(folder)
sources=json.loads((here/'sources.json').read_text())
sources.update(json.loads((here/'bookshop_sources.json').read_text()))
def prop(o,k,v):
    o.set_editor_property(k,v)
def load(n):
    return E.load_asset(folder+'/'+n)
def save(o):
    assert E.save_loaded_asset(o,False),o.get_name()

def ingest(path, nanite=False):
    t=u.AssetImportTask()
    t.filename=str(path)
    t.destination_path=folder
    t.destination_name=path.stem
    t.automated=True
    t.replace_existing=True
    t.replace_existing_settings=True
    t.save=False
    if path.suffix=='.fbx':
        t.factory=u.FbxFactory()
        ui=u.FbxImportUI()
        ui.import_animations=False
        ui.automated_import_should_detect_type=False
        ui.import_as_skeletal=False
        ui.import_mesh=True
        ui.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
        ui.import_materials=False
        ui.import_textures=False
        opt=ui.static_mesh_import_data
        opt.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        opt.combine_meshes=True
        if path.stem in ('SM_PrintWalk','SM_Forecourt3','SM_Forecourt4') or path.stem in {f'SM_{k}{i}' for k in ('Block','Pane') for i in (2,3,4)}:
            opt.vertex_color_import_option=u.VertexColorImportOption.REPLACE
        opt.convert_scene=True
        opt.convert_scene_unit=True
        opt.force_front_x_axis=False
        opt.auto_generate_collision=False
        opt.build_nanite=nanite
        opt.generate_lightmap_u_vs=False
        opt.transform_vertex_to_absolute=True
        opt.remove_degenerates=True
        t.options=ui
    AT.import_asset_tasks([t])
    assert t.imported_object_paths, path
    obj=load(path.stem)
    assert obj,path
    return obj

def textures():
    if not E.does_asset_exist(folder+'/Print_Diffuse'):
        ink=ingest(cache/'Print_Diffuse.png')
        prop(ink,'srgb',True)
        prop(ink,'never_stream',False)
        save(ink)
    for name,src in sources.items():
        for slot,info in src['files'].items():
            if slot=='fbx':continue
            path=cache/(name+'_'+slot+Path(info['url']).suffix)
            if E.does_asset_exist(folder+'/'+path.stem):continue
            tex=ingest(path)
            if slot=='hdri':
                assert isinstance(tex,u.TextureCube),tex
                prop(tex,'max_texture_size',1024)
            else:
                channel='Diffuse' if slot.endswith('_diff') else 'nor_dx' if slot.endswith('_nor_dx') else 'arm' if slot.endswith(('_arm','_alpha')) else slot
                kind={'Diffuse':'TC_DEFAULT','nor_dx':'TC_NORMALMAP','arm':'TC_MASKS'}[channel]
                prop(tex,'compression_settings',getattr(u.TextureCompressionSettings,kind))
                prop(tex,'srgb',channel=='Diffuse')
                prop(tex,'never_stream',False)
                if channel=='nor_dx':prop(tex,'flip_green_channel',False)
            save(tex)
            u.log('ZJ TEX '+path.stem)
if __name__=='__main__':
    u.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
    shop=os.getenv('ZJ_BOOKSHOP')=='1'
    if shop or not (os.getenv("ZJ_MATERIAL_ONLY") or os.getenv("ZJ_MESHES")):textures()
    def run(script):
        exec(compile((here/script).read_text(),script,'exec'),globals())
    run('finishes.py')
    run('material_library.py')
    run('climate.py')
    if shop:shop_materials()
    elif not os.getenv("ZJ_MESHES") or os.getenv('ZJ_CLIMATE'):
        run('materials.py')
        precipitation()
    if not os.getenv("ZJ_MATERIAL_ONLY"):run('import_mesh.py')
    u.log('ZJ DONE')
