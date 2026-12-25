"""Read-only headless DCC review, in an isolated bpy 5.3.1 process."""
import json
import hashlib
import runpy
import sys
from pathlib import Path
import bpy

skills=Path(sys.argv[1]).resolve()
dest=Path(sys.argv[2]).resolve()
geo=Path(sys.argv[3]) if len(sys.argv)>3 else Path(__file__).resolve().parents[2]/'Saved/Zhongjie/geometry'
def check(group,script,**params):
    path=skills/('blender-'+group)/'scripts'/(script+'.py')
    result=runpy.run_path(str(path))['run'](**params)
    out=dest/(script+'.json')
    out.write_text(json.dumps(result,indent=2,default=str)+'\n')
    print(script,result.get('ok'),result.get('pass'),str(result.get('errors'))[:250],flush=True)
bpy.ops.wm.open_mainfile(filepath=str(next(dest.glob('*.blend'))),load_ui=False,use_scripts=False)
names=sorted(o.name for o in bpy.context.scene.objects if o.type=='MESH')
print('Blender',bpy.app.version_string,flush=True)
director=skills/'3d-art-director/resources/scene_audit.py'
report=runpy.run_path(str(director))['audit_scene']()
(dest/'director.json').write_text(json.dumps(report,indent=2)+'\n')
check('scene-setup','scene_audit',objects=names)
check('game-optimization','mesh_stats',objects=names)
check('retopology-uv','texel_density',objects=names)
check('asset-qa','qa_check',objects=names)
mesh_info={}
for n in names:
    obj=bpy.data.objects[n]
    data=obj.data
    mesh_info[n]=dict(dimensions=list(obj.dimensions),layers=[c.name for c in data.color_attributes],
                      slots=[m.name for m in data.materials],uv=[a.name for a in data.uv_layers])
    with (geo/(n+'.fbx')).open('rb') as stream:
        mesh_info[n]['fbxSha256']=hashlib.file_digest(stream,'sha256').hexdigest()
    assert data.uv_layers and data.color_attributes,n
assert all(im.packed_file for im in bpy.data.images if im.source=='FILE')
(dest/'handoff.json').write_text(json.dumps(dict(production=bpy.context.scene.get('production_version','unknown'),review=bpy.app.version_string,
    objects=mesh_info,axis='-Z/Y',engine='UE 5.9',renderer='Cycles'),indent=2))
check('export-pipelines','check_export',file=str(geo/(names[0]+'.fbx')),source_objects=names[:1])
