"""Read-only headless DCC review, in an isolated bpy 5.3.1 process."""
import json
import runpy
import sys
from pathlib import Path
import bpy

skills=Path(sys.argv[1]).resolve()
dest=Path(sys.argv[2]).resolve()
geo=Path(__file__).resolve().parents[2]/'Saved/Zhongjie/geometry'
def check(group,script,**params):
    path=skills/('blender-'+group)/'scripts'/(script+'.py')
    result=runpy.run_path(str(path))['run'](**params)
    out=dest/(script+'.json')
    out.write_text(json.dumps(result,indent=2,default=str)+'\n')
    print(script,result.get('ok'),result.get('pass'),str(result.get('errors'))[:250],flush=True)
bpy.ops.wm.open_mainfile(filepath=str(dest/'Mingyuan.blend'),load_ui=False,use_scripts=False)
names=['SM_Block2','SM_Pane2','SM_PrintWalk']
print('Blender',bpy.app.version_string,flush=True)
director=skills/'3d-art-director/resources/scene_audit.py'
report=runpy.run_path(str(director))['audit_scene']()
(dest/'director.json').write_text(json.dumps(report,indent=2)+'\n')
check('scene-setup','scene_audit',objects=names)
check('game-optimization','mesh_stats',objects=names)
check('retopology-uv','texel_density',objects=names)
check('asset-qa','qa_check',objects=names)
check('export-pipelines','check_export',file=str(geo/'SM_Block2.fbx'),source_objects=names[:1])
