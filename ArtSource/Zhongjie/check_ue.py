"""Reload delivered packages in a fresh commandlet and compile using Extreme."""
import unreal as u
from pathlib import Path
import json, os

cache=Path(__file__).resolve().parents[2]/'Saved/Zhongjie'
report=json.loads((Path(os.getenv('ZJ_REPORT',cache/'mesh_report.json'))).read_text())
E=u.EditorAssetLibrary
folder='/Game/Zhongjie/'
assets=E.list_assets(folder,True,False)
assert 'SM_Hydrant' in report and 'tree_small_02_fbx' in report
for path in assets:
    obj=E.load_asset(path)
    assert obj,path
    if isinstance(obj,u.Material):
        errors=u.MaterialEditingLibrary.recompile_material(obj)
        assert not errors,(path,errors)
    if isinstance(obj,u.Texture2D):
        n=obj.get_name()
        assert obj.get_editor_property('srgb')==n.endswith(('_Diffuse','_diff')),path
        assert not obj.get_editor_property('never_stream'),path
        if n.endswith(('_arm','_alpha')):
            assert obj.get_editor_property('compression_settings')==u.TextureCompressionSettings.TC_MASKS,path
        if n.endswith('_nor_dx'):
            assert obj.get_editor_property('compression_settings')==u.TextureCompressionSettings.TC_NORMALMAP,path
    if isinstance(obj,u.StaticMesh):
        data=report[obj.get_name()]
        for index,m in enumerate(data['slots']):
            assert obj.get_material(index).get_name()=='MI_'+m,path
            if data['nanite_requested']:
                assert obj.get_material(index).get_editor_property('parent').get_editor_property('used_with_nanite'),(path,m)
        if data['nanite_requested']:
            assert obj.get_editor_property('nanite_settings').get_editor_property('enabled'),path
for n in report:
    assert E.does_asset_exist(folder+n),n
for k in ['r.GenerateMeshDistanceFields','r.Lumen.HardwareRayTracing','r.Nanite','r.Shadow.Virtual.Enable','r.DynamicGlobalIlluminationMethod','r.ReflectionMethod','r.RayTracing']:
    u.log('ZJ CVar '+k+' '+str(u.SystemLibrary.get_console_variable_int_value(k)))
if os.getenv('ZJ_CLIMATE'):
    collection=E.load_asset(folder+'MPC_Environment')
    assert [str(p.get_editor_property('parameter_name')) for p in collection.get_editor_property('scalar_parameters')]==['Rain','Snow','Lamp','Daylight']
    # UV and collision data are checked on the actual runtime LOD in Zhongjie.inl.
u.log('ZJ RELOAD OK '+str(len(assets)))
