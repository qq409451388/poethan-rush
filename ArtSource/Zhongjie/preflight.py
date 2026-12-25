"""Reject stale or misbound imports before the game reads a candidate."""
import json
import hashlib
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent

def check(job, archive, lots, version):
    log=(job/'import.log').read_text(errors='replace')
    verify=(job/'reload.log').read_text(errors='replace')
    if 'ZJ DONE' not in log or 'ZJ RELOAD OK' not in verify:
        raise ValueError('Both isolated import and fresh reload are required')
    if re.search(r'Error:|Failed to compile Material|Missing /Game/Zhongjie',log+verify):
        raise ValueError('Import error or missing shader')
    for n in ['MPC_Environment','M_Precipitation','M_Carriageway','MI_Road']:
        assert (job/'Art/Content/Zhongjie'/(n+'.uasset')).stat().st_size
    models=json.loads((job/'mesh_report.json').read_text())
    data=json.loads((HERE/'leases.json').read_text())
    assert {i['lot'] for i in data}.issuperset(lots)
    for a in data:
        if a['lot'] not in lots:continue
        lot=a['lot']
        folder=archive/'blender'/(a['assetId'].split('.')[-1]+version)
        stats=json.loads((folder/'handoff.json').read_text())
        assert stats['production'].startswith('4.3.') and stats['review'].startswith('5.')
        assert (folder/a['blend']).stat().st_size
        assert json.loads((folder/'check_export.json').read_text())['pass']
        assert set(stats['objects'])=={f'SM_Block{lot}',f'SM_Pane{lot}',
                                       'SM_PrintWalk' if lot==2 else f'SM_Forecourt{lot}'}
        issues=json.loads((folder/'qa_check.json').read_text())['errors']
        fatal=[msg for msg in issues if not msg.startswith('z-fighting:')]
        if fatal:raise ValueError(fatal)
        exposure=json.loads((folder/'visibility.json').read_text())['counts']
        if exposure.get('visible coplanar',0):
            raise ValueError((a['assetId'],'unresolved coplanar hits',exposure))
        print(a['assetId'],'review required',issues,exposure)
        for name,obj in stats['objects'].items():
            assert 'ZJ MESH '+name+' ' in log,name
            with (job/'geometry'/(name+'.fbx')).open('rb') as stream:
                assert hashlib.file_digest(stream,'sha256').hexdigest()==obj['fbxSha256'],name
            model=models[name]
            assert set(model['slots'])=={s.split('.')[0] for s in obj['slots']},name
            assert model['nanite_requested']==name.startswith('SM_Block')
            lo,hi=model['bounds_cm']
            for i,v in enumerate(obj['dimensions']):
                assert abs(hi[i]-lo[i]-v*100)<.2,(name,v,i,lo,hi)
            assert obj['layers'] and obj['uv']
        print(a['name'],'FBX / UE scale, materials and packages OK')
    print('Remaining FBX diagnostics:')
    print('\n'.join(s for s in log.splitlines() if ']FBXImport: Warning:' in s))

if __name__=='__main__':
    check(Path(sys.argv[1]),Path(sys.argv[2]),set(map(int,sys.argv[4:])),sys.argv[3])
