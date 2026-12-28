"""UE5 editor-only candidate; isolated folder and opt-in. Reuse V5 importer implementation.
No engine execution in cloud, visual/performance approval still outstanding.
"""
import os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
assert os.environ.get('ZGC_V6_STAGE')=='1','Must be explicit isolated V6 authoring checkout'
from preflight_v6 import validate
entries,recipes,lock=validate(True)
# V5 module validates the subset first and exposes the existing importer body.
# Its stage gate is internal to this call; no V5 assets are overwritten or created.
os.environ['ZGC_V5_STAGE']='1'
sys.path.insert(0,str(HERE.parent/'V4'))
import import_v5 as shared
shared.FOLDER='/Game/ZhongguancunPreviewV6'
shared.REPORT=Path(os.environ.get('ZGC_V6_REPORT',str(HERE.parents[3]/'Saved/ZGCPreviewV6.json')))
for e in entries:e['file']=str((HERE.parent/e['file']).resolve())
shared.entries,shared.recipes,shared.lock=entries,recipes,lock
shared.used={v for e in entries for k in e['slots'] for v in recipes[k].get('maps',{}).values()}
shared.slots=sorted({k for e in entries for k in e['slots']})
if __name__=='__main__':shared.execute_import()
