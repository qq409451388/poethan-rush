"""Unreal Editor Python, isolated authoring project only.

Staging is deliberate: no runtime asset is published before every FBX,
unit/axis bound and material slot is audited. Not used at game runtime.
Based on the project's existing ArtSource/Zhongjie/import_ue.py FBX importer.
This candidate was not run in Unreal in the cloud.
"""
import hashlib, json, os
from pathlib import Path
import unreal as u

HERE=Path(__file__).resolve().parent
STAGING='/Game/ZhongguancunPreview_Staging'
DEST='/Game/ZhongguancunPreview'
E=u.EditorAssetLibrary
AT=u.AssetToolsHelpers.get_asset_tools()
manifest=json.loads((HERE/'preview_import_manifest.json').read_text(encoding='utf-8'))
swatches=json.loads((HERE/'material_swatches.json').read_text(encoding='utf-8'))
report=Path(os.getenv('ZGC_IMPORT_REPORT',str(HERE.parent.parent.parent.parent/'Saved/ZGCPreviewImport.json')))
install=os.getenv('ZGC_INSTALL_PREVIEW')=='1'

def verify_bounds(bounds,expected):
    lo,hi=([float(getattr(v,k)) for k in 'xyz'] for v in (bounds.min,bounds.max))
    actual=[lo,hi]
    # Exact local-axis and pivot check, not just bounding-box size. FBX axis
    # conversion must be inspected, never silently compensated by rotation.
    for side in range(2):
        for axis in range(3):
            exp=100.*expected[side][axis]
            if abs(actual[side][axis]-exp)>max(3.,abs(exp)*.003):
                raise ValueError(f'UE local bounds {actual} != Blender cm {[[100*x for x in r] for r in expected]}; check axes and units')
    return actual

def ingest(entry):
    name=entry['asset_id']
    file=HERE.parent/entry['file']
    assert file.is_file(),file
    assert hashlib.sha256(file.read_bytes()).hexdigest()==entry['sha256'],file
    assert not E.does_asset_exist(STAGING+'/'+name),f'Staging already exists: {name}; inspect/delete in isolated project before retry'
    assert not E.does_asset_exist(DEST+'/'+name),f'Runtime asset already exists: {name}; refusing overwrite'
    task=u.AssetImportTask()
    task.filename=str(file);task.destination_path=STAGING;task.destination_name=name
    task.automated=True;task.replace_existing=False;task.save=False
    task.factory=u.FbxFactory()
    ui=u.FbxImportUI()
    ui.import_animations=False;ui.automated_import_should_detect_type=False
    ui.import_as_skeletal=False;ui.import_mesh=True
    ui.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
    ui.import_materials=False;ui.import_textures=False
    opt=ui.static_mesh_import_data
    opt.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    opt.combine_meshes=True
    opt.vertex_color_import_option=u.VertexColorImportOption.REPLACE
    opt.convert_scene=True;opt.convert_scene_unit=True;opt.force_front_x_axis=False
    opt.auto_generate_collision=False;opt.build_nanite=False
    opt.generate_lightmap_u_vs=False;opt.transform_vertex_to_absolute=True;opt.remove_degenerates=True
    task.options=ui
    AT.import_asset_tasks([task])
    assert task.imported_object_paths, name
    mesh=E.load_asset(STAGING+'/'+name)
    assert isinstance(mesh,u.StaticMesh),name
    bounds=verify_bounds(mesh.get_bounding_box(),entry['bounds_m'])
    slots=[str(slot.material_slot_name) for slot in mesh.static_materials]
    unknown=sorted(set(slots)-set(swatches))
    assert slots and not unknown,(name,unknown)
    tri=mesh.get_num_triangles(0)
    assert tri>0 and abs(tri-entry['triangle_count'])<=max(10,entry['triangle_count']*.01),(name,tri,entry['triangle_count'])
    assert E.save_loaded_asset(mesh,False),name
    return dict(asset=name,triangles=tri,bounds_cm=bounds,slots=slots,installed=False)

if __name__=='__main__':
    u.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
    E.make_directory(STAGING)
    result=[]
    try:
        # Preflight the full batch before import. No overwrites allowed.
        for entry in manifest:
            for folder in (STAGING,DEST):
                assert not E.does_asset_exist(folder+'/'+entry['asset_id']),f'{folder}/{entry["asset_id"]} already exists'
            file=HERE.parent/entry['file']
            assert file.is_file() and hashlib.sha256(file.read_bytes()).hexdigest()==entry['sha256'],file
        for entry in manifest:result.append(ingest(entry))
        if install:
            E.make_directory(DEST)
            for item in result:
                assert E.rename_asset(STAGING+'/'+item['asset'],DEST+'/'+item['asset']),item
                item['installed']=True
        u.log('ZGC PREVIEW imported '+str(len(result))+' candidates; installed='+str(install))
    finally:
        report.parent.mkdir(parents=True,exist_ok=True)
        report.write_text(json.dumps(result,indent=2),encoding='utf-8')
