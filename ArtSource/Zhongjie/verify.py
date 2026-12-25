"""Verify the delivered geometry and licensing, without starting the editor."""
import json, hashlib, re
from pathlib import Path

here=Path(__file__).resolve().parent
root=here.parents[1]
assets=root/'Content/Zhongjie'
def package(n):
    f=assets/(n+'.uasset')
    assert f.exists() and 0<f.stat().st_size<100*1024*1024,f
    return f

for name,item in json.loads((here/'sources.json').read_text()).items():
    assert item['authors'] and item['license']=='CC0-1.0'
    for slot,info in item['files'].items():
        package(name+'_'+slot)
        raw=root/'Saved/Zhongjie'/(name+'_'+slot+Path(info['url']).suffix)
        if raw.exists():assert hashlib.md5(raw.read_bytes()).hexdigest()==info['md5'],raw

report=json.loads((here/'mesh_report.json').read_text())
for name,meta in report.items():
    package(name)
    assert meta['triangles']>0
    for slot in meta['slots']:package('MI_'+slot)
assert report['SM_Road']['bounds_cm']==[[0,-900,-38],[32000,900,0]]
assert report['SM_Walk']['bounds_cm']==[[0,900,-12.8],[400,4000,16]]
lots={-1:[],1:[]}
for row in (root/'Source/Rush/ZhongjieLots.inl').read_text().splitlines():
    if not row.startswith('ZJ_LOT('):continue
    i,side,x,w,d,*_=row[7:-1].split(',')
    a,b=report['SM_Block'+i]['bounds_cm']
    assert float(d)+a[1]/100>12 and float(d)+b[1]/100<=40 and a[2]==0,row
    left,right=sorted(float(x)+int(side)*v/100 for v in (a[0],b[0]))
    assert 0<=left<right<=320,row
    old=lots[int(side)]
    if old:assert old[-1][1]<left,(old[-1],row)
    old.append((left,right))
    package('SM_Pane'+i)
assert len(lots[1])+len(lots[-1])==21
print('CC0 sources, package references, road, pavement and building extents OK')
