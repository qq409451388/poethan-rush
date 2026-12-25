"""Copy the validated three-lot candidate to a clean checkout. No git writes."""
import filecmp
import json
from pathlib import Path
import shutil
import subprocess
import sys
from preflight import HERE,check

def install(job,archive):
    root=HERE.parents[1]
    src=job/'Art/Content/Zhongjie'
    dst=root/'Content/Zhongjie'
    report=HERE/'mesh_report.json'
    check(job,archive,{2,3,4},'')
    if subprocess.check_output(['git','status','--porcelain','--',str(dst),str(report)],cwd=root):
        raise RuntimeError('Local packages or mesh report already modified')
    meshes={'SM_PrintWalk','SM_Forecourt3','SM_Forecourt4'}
    meshes.update('SM_'+prefix+str(i) for prefix in ('Block','Pane') for i in (2,3,4))
    for name in meshes:
        assert (src/(name+'.uasset')).stat().st_size
    old=json.loads(report.read_text())
    new=json.loads((job/report.name).read_text())
    assert not (old.keys()-new.keys())
    assert all(old.get(k)==v for k,v in new.items() if k not in meshes)
    changes=[]
    for p in src.glob('*.uasset'):
        other=dst/p.name
        if other.exists() and filecmp.cmp(p,other,shallow=False):continue
        if p.stem not in meshes and not p.stem.startswith(('M_','MI_','MPC_')):
            raise ValueError(p)
        changes.append((p,other))
    for source,target in changes+[(job/report.name,report)]:
        shutil.copyfile(source,target)
    subprocess.run([sys.executable,str(HERE/'verify.py')],cwd=root,check=True)
    print(len(changes),'candidate packages. Visual acceptance remains separate.')

if __name__=='__main__':install(Path(sys.argv[1]),Path(sys.argv[2]))
