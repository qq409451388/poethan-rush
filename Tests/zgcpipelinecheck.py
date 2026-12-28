"""No-engine tests for authored candidate data and generating exact C++ tables."""
from pathlib import Path
import json,hashlib,sys,tempfile,subprocess,importlib.util
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
ART=ROOT/'Tools/Art/Zhongguancun'
SRC=ROOT/'Source/Rush'

def main():
    swatches=json.loads((ART/'UE/material_swatches.json').read_text())
    manifest=json.loads((ART/'UE/preview_import_manifest.json').read_text())
    assert len(manifest)==6 and len({e['asset_id'] for e in manifest})==6
    for x in manifest:
        p=ART/x['file'];assert p.is_file(),p
        assert hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256'],p
        assert len(x['bounds_m'])==2
        assert all(a<b for a,b in zip(*x['bounds_m']))
        assert x['triangle_count']>0
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        for tool,target in [(ART/'Route/generate_runtime_route.py','RushZgcRouteData.h'),
                            (ART/'UE/generate_preview_swatches.py','ZgcPreviewSwatches.inl')]:
            p=d/target
            subprocess.run([sys.executable,str(tool),'--output',str(p)],check=True)
            assert p.read_bytes()==(SRC/target).read_bytes(),target
    # Exercise the actual importer bounds utility without claiming Unreal import.
    # No Unreal API methods are called by this utility.
    import types
    unreal=types.SimpleNamespace(EditorAssetLibrary=object(),
        AssetToolsHelpers=types.SimpleNamespace(get_asset_tools=lambda:object()))
    sys.modules['unreal']=unreal
    spec=importlib.util.spec_from_file_location('zgcp',ART/'UE/import_preview.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    for x in manifest:
        lo,hi=x['bounds_m']
        v=lambda p:types.SimpleNamespace(**{k:a*100 for k,a in zip('xyz',p)})
        b=types.SimpleNamespace(min=v(lo),max=v(hi))
        assert m.verify_bounds(b,x['bounds_m'])
        b.max.z*=.01
        try:m.verify_bounds(b,x['bounds_m'])
        except ValueError:pass
        else:raise AssertionError('failed to reject wrong scale')
    # Verify integration seams use the same catalog.
    drive=(SRC/'RushDrive.cpp').read_text()
    menu=(SRC/'RushMenu.cpp').read_text()
    hud=(SRC/'RushHUD.cpp').read_text()
    trial=(SRC/'RushTrial.cpp').read_text()
    assert 'RushCourses::IdAtRow(Row)' in drive and 'RushCourses::Cycle(Track.Id,1)' in drive
    assert 'RushCourses::IdAtRow(Action)' in menu and 'RushCourses::SelectableCount' in menu
    assert 'RushCourses::IdAtRow(J)' in hud and 'RushCourses::SelectableCount' in hud
    assert trial.count('Track.IsPreview()')>=2
    print('ZGC pipeline: 6 immutable FBX hashes; two deterministic generated tables; bound reject test; catalog/record wiring checks passed (no UE)')
if __name__=='__main__':main()
