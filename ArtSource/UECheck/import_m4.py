from pathlib import Path
import unreal as u
here=Path(__file__).resolve().parent
EAL=u.EditorAssetLibrary
ats=u.AssetToolsHelpers.get_asset_tools()
dest='/Game/M4'
names=['Body','FL','FR','RL','RR']
u.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
for name in names:
    f=here/(name+'.fbx')
    t=u.AssetImportTask()
    t.filename=str(f)
    t.destination_path=dest
    t.destination_name=name
    t.automated=True
    t.replace_existing=True
    t.replace_existing_settings=True
    t.save=False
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
    opt.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS
    opt.combine_meshes=True
    opt.convert_scene=True
    opt.convert_scene_unit=True
    opt.force_front_x_axis=False
    opt.auto_generate_collision=False
    opt.build_nanite=False
    opt.generate_lightmap_u_vs=False
    opt.transform_vertex_to_absolute=True
    opt.remove_degenerates=True
    t.options=ui
    ats.import_asset_tasks([t])
    u.log('M4 PATHS '+str(t.imported_object_paths))
    sm=EAL.load_asset(dest+'/'+name)
    assert sm is not None
    bounds=sm.get_bounding_box()
    slots=[str(s.material_slot_name) for s in sm.static_materials]
    u.log('M4 BOX '+name+' '+str(bounds.min)+' '+str(bounds.max))
    u.log('M4 MATS '+name+' '+str(slots))
    u.log('M4 STAT '+name+' '+str(sm.get_num_triangles(0))+' '+str(sm.get_num_vertices(0))+' '+str(sm.has_valid_nanite_data()))
    assert EAL.save_loaded_asset(sm,False)
u.log('M4 SUCCESS')
