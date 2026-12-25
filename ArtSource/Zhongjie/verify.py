"""Verify the delivered geometry and licensing, without starting the editor."""
import json, hashlib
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
        package('SM_Hydrant' if (name,slot)==('fire_hydrant','fbx') else name+'_'+slot)
        raw=root/'Saved/Zhongjie'/(name+'_'+slot+Path(info['url']).suffix)
        if raw.exists():assert hashlib.md5(raw.read_bytes()).hexdigest()==info['md5'],raw

for name,item in json.loads((here/'bookshop_sources.json').read_text()).items():
    assert item['license']=='CC0-1.0' and item['authors']
    for slot,info in item['files'].items():
        raw=root/'Saved/Zhongjie'/(name+'_'+slot+Path(info['url']).suffix)
        if raw.exists():assert hashlib.md5(raw.read_bytes()).hexdigest()==info['md5'],raw
        if slot!='fbx':package(name+'_'+slot)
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
    ga,gb=report['SM_Pane'+i]['bounds_cm']
    assert float(d)+ga[1]/100>12 and float(d)+gb[1]/100<=40 and ga[2]>=0,row
    assert report['SM_Block'+i]['nanite_requested'] and not report['SM_Pane'+i]['nanite_requested'],row
assert len(lots[1])+len(lots[-1])==21
for name in ('SM_Block22','SM_Pane22'):
    a,b=report[name]['bounds_cm']
    assert 19.4+a[1]/100>12 and 19.4+b[1]/100<40 and a[2]>=0,name
# Entrance court and the existing plots in view just past the exit.
for i in range(23,27):
    for prefix in ('SM_Block','SM_Pane'):
        m=report[prefix+str(i)]
        a,b=m['bounds_cm']
        assert a[2]>=0 and 16.6+a[1]/100>12 and 22.96+b[1]/100<40
        assert m['nanite_requested']==(prefix=='SM_Block')
for name in ('SM_Hydrant','SM_Grate','SM_Grass','tree_small_02_fbx','planter_box_02_fbx','chinese_armchair_fbx'):
    assert name in report,name
assert set(report['tree_small_02_fbx']['slots'])=={'Trunk','Twig','Crown'}
assert report['SM_Road']['slots']==['Road']
print('CC0 sources, package references, road, pavement and building extents OK')

# UE can retain obsolete slots on a reimport, silently mapping new faces to
# unrelated emitters. These slots are structural, not optional accent colours.
for i,required in {
    2: {'Joinery','Folio','Walnut','Earthen','Cornice','Sconce','AgedBrick','Stucco','Patina'},3: {'BlueBrick','Tile','SilkLamp'},
    4: {'Cast','BlueBrick','Jade','Office'},9: {'Bronze','Steel','Jade'},
    13:{'Cast','BlueBrick','Jade'},14:{'Bronze','Clock','Jade'}
}.items():
    assert required<=set(report[f'SM_Block{i}']['slots']),i
for name,side in [('SM_ReadingWalk',1),('SM_TailorWalk',-1)]:
    low,high=report[name]['bounds_cm']
    assert min(low[1]*side,high[1]*side)>900 and low[2]>=-.2,name
    assert report[name]['nanite_requested']
packaging=(root/'Config/DefaultGame.ini').read_text()
assert '+DirectoriesToAlwaysCook=(Path="/Game/Zhongjie")' in packaging
assert '+AllowedConfigFiles=Rush/Config/Custom/Extreme/DefaultEngine.ini' in packaging

a,b=report['SM_PrintWalk']['bounds_cm']
assert a[0]==-1200 and b[0]==1200 and a[1]>=-600 and b[1]<=2500
assert not report['SM_PrintWalk']['nanite_requested']  # narrow granite bevels, original triangles
assert {'Smoke','Display'}<=set(report['SM_Pane2']['slots'])

assert {'Folio','Cornice','Print','AgedBrick','Walnut','Sconce'}<=set(report['SM_Block2']['slots'])
for name in ('MI_Cabin','MI_Vermilion','Print_Diffuse','M_Print','M_Atlas'):package(name)
print('Lease material slots, pedestrian clearances and cook configuration OK')

leases=json.loads((here/'leases.json').read_text())
assert len({a['assetId'] for a in leases})==len(leases)==3
assert {a['lot'] for a in leases}=={2,3,4}
for a in leases:
    i=a['lot']
    slots=set(report[f'SM_Block{i}']['slots'])
    assert set(a['exterior']+a['emissive']+a['interior'])<=slots,a['name']
    assert a['glass'] in report[f'SM_Pane{i}']['slots']
    for path in a['inputs']:assert (here/path).is_file()
for name in ('MPC_Environment','M_Precipitation','M_Carriageway','M_Glazing','M_Masonry','M_Clear'):
    package(name)
for lot,width,setback in [(3,2400,1600),(4,3200,1800)]:
    walk=report[f'SM_Forecourt{lot}']
    low,high=walk['bounds_cm']
    assert low[0]==-width/2 and high[0]==width/2 and low[1]+setback==900
    assert high[1]+setback<=4000 and not walk['nanite_requested']
    assert {'Paving','Iron','Walk','Limestone'}==set(walk['slots'])
print('Three lease manifests, climate dependencies and curb endpoints OK')
