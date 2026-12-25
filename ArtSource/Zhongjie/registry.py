"""Build a per-lease production receipt. Missing evidence blocks promotion."""
from pathlib import Path
from hashlib import file_digest
import json, sys
from PIL import Image
from finishes import schedule

here=Path(__file__).resolve().parent
root=here.parents[1]
cache=root/'Saved/Zhongjie'

def read(p):
    return json.loads(p.read_text())

def sha(p):
    with p.open('rb') as f:
        return file_digest(f,'sha256').hexdigest()

def verify_candidate(job,archive,run):
    # Register only installed candidates. A successful preview in another
    # project must never certify the current working tree or a stale FBX.
    sys.path.insert(0,str(root/'Tools'))
    from environment import identity
    from preflight import check
    check(job,archive,{2,3,4},'')
    if sha(job/'mesh_report.json')!=sha(here/'mesh_report.json'):
        raise ValueError('Mesh report differs from the isolated import')
    def packages(folder):
        return {p.name:sha(p) for p in (folder/'Content/Zhongjie').glob('*.uasset')}
    if packages(job/'Art')!=packages(root):
        raise ValueError('Installed packages differ from the isolated import')
    cycle=read(archive/'logs'/(run+'-cycle-00-clear.json'))
    if (cycle['configContent']!=identity(root) or cycle['source']!=identity(root,('Source',))
            or cycle.get('diagnostic') or len(cycle['shots'])!=241):
        raise ValueError('Missing cycle or stale project')
    return (cycle['version'],cycle['binary'],cycle['configContent'],cycle['source'])

def record(asset,job,archive,run):
    lot=asset['lot']
    slug=asset['assetId'].split('.')[-1]
    folder=archive/'blender'/slug
    source=read(here/'sources.json')|read(here/'bookshop_sources.json')
    check=read(folder/'qa_check.json')
    objects=read(folder/'mesh_stats.json')['objects']
    report=read(job/'mesh_report.json')
    assert read(folder/'check_export.json')['pass']
    slots=set()
    models={}
    for name,stats in objects.items():
        meta=report[name]
        assert stats['uv_maps']>=1 and stats['tris']>0 and stats['materials']==len(meta['slots'])
        bounds=meta['bounds_cm']
        size=[round((b-a)/100,4) for a,b in zip(*bounds)]
        slots.update(meta['slots'])
        models[name]=dict(meta,source=stats,fbx=sha(job/'geometry'/(name+'.fbx')),fbxFile='geometry/'+name+'.fbx',dimensionsM=size,
                          package='/Game/Zhongjie/'+name,collision='none',lod='Nanite + fallback' if meta['nanite_requested'] else 'LOD0')
        models[name]['packageSha256']=sha(job/'Art/Content/Zhongjie'/(name+'.uasset'))
        models[name]['originXMetresFromShop']={'SM_Forecourt3':-1,'SM_PrintWalk':1}.get(name,0)
    assert {asset['glass'],*asset['interior'],*asset['exterior'],*asset['emissive']}<=slots
    required={name for name,_,_,_,_ in schedule() if name in slots}
    deps={value for name,maps,*_ in schedule() if name in required for value in maps.values()}
    for k,v in {'Stone':'granite_tile','Walk':'rectangular_paving','Oak':'wood_table','Elm':'wood_table',
                'BlueBrick':'dark_brick_wall','Tile':'grey_roof_tiles','Cast':'concrete_wall_005','Lime':'white_plaster_02'}.items():
        if k in slots:deps.update(v+'_'+ch for ch in ('Diffuse','nor_dx','arm'))
    inputs={}
    textures={}
    for key,meta in source.items():
        files={}
        for channel,data in meta['files'].items():
            stem=key+'_'+channel
            if stem not in deps and not (channel=='fbx' and key in asset['models']):continue
            src=cache/(stem+Path(data['url']).suffix)
            assert meta['license']=='CC0-1.0' and meta['authors'] and src.stat().st_size==data['size']
            with src.open('rb') as f:
                assert file_digest(f,'md5').hexdigest()==data['md5']
            files[channel]=dict(data,sha256=sha(src))
            if channel!='fbx':
                with Image.open(src) as im:
                    textures[stem]=dict(size=im.size,sRGB=channel.endswith(('diff','Diffuse')))
                deps.remove(stem)
        if files:inputs[key]=dict(meta,files=files)
    assert not deps,deps
    assert all('fbx' in inputs[key]['files'] for key in asset['models'])
    if 'Print' in slots:
        with Image.open(cache/'Print_Diffuse.png') as im:
            textures['Print_Diffuse']=dict(size=im.size,sRGB=True,sha256=sha(cache/'Print_Diffuse.png'))
    for name,item in textures.items():
        item['package']='/Game/Zhongjie/'+name
        item['compressedPackageBytes']=(job/'Art/Content/Zhongjie'/(name+'.uasset')).stat().st_size
    # Conservative RGBA8 full mip estimate. GPU residency is dynamic and measured separately.
    budget=sum(t['size'][0]*t['size'][1]*4*4//3 for t in textures.values())
    evidence={}
    missing=[]
    builds=set()
    for h in (6,12,18,0):
        for weather in ('clear','rain','snow'):
            key=f'{run}-{h:02d}-{weather}'
            path=archive/'logs'/(key+'.json')
            if not path.exists():
                missing.append(key)
                continue
            result=read(path)
            assert result['readback'] and not result.get('diagnostic')
            builds.add((result['version'],result['binary'],result['configContent'],result['source']))
            for name in models:
                models[name]['runtime']=result['meshes'][name]
            views={}
            for view in (slug+'-close',slug+'-mid','drive-'+str(asset['drive'])):
                img=archive/'screenshots'/key/(view+'.png')
                assert sha(img)==result['shots'][view]['sha256']
                views[view]=str(img.relative_to(archive))
            evidence[key]=dict(log=str(path.relative_to(archive)),views=views,binary=result['binary'])
    if missing or len(builds)!=1:
        raise ValueError(('Missing environment shots or mixed builds',missing))
    names=asset['inputs']+['leases.json','model.py','exposure.py','blocks.py','bookshop.py','frontage.py','finishes.py','materials.py',
                            'asphalt.ush','transition.ush','bookshop_sources.json','produce.py','lookdev.py','audit_bookshop.py',
                            'seams.py','visibility.py','blockout.py',
                            'climate.py','climate.ush','material_library.py','import_mesh.py','import_ue.py','sources.json']
    paths=[here/n for n in names]+[root/'Source/Rush'/n for n in ('ZhongjieLots.inl','Shenyang05.inl')]
    receipts={p.name:sha(p) for p in folder.glob('*.json')}
    receipt=dict(asset,tools=read(folder/'handoff.json'),models=models,dependencies=inputs,
                 build=list(builds),reviewReports=receipts,visibility=read(folder/'visibility.json')['counts'],
                 blendSource=str((folder/asset['blend']).relative_to(archive)),
                 whiteModel=sha(archive/'blender/blockout'/(asset['assetId']+'.blend')),
                 materials={m:'/Game/Zhongjie/MI_'+m for m in sorted(slots)},
                 code={str(p.relative_to(root)):sha(p) for p in paths},textures=textures,rgba8FullMipBytes=budget,
                 origin='front lot centre, pavement datum',axes='X west, Y into shop, Z up; FBX -Z/Y cm',
                 environment=dict(mask='vertex R vertical sky G oblique exposure B height',shelter='BVH roof',ponding='road only',
                                  collection='/Game/Zhongjie/MPC_Environment',interiorSnow=False),
                 preview={p.name:sha(p) for p in folder.glob('*.png')},blendSha256=sha(folder/asset['blend']),
                 qa=check,environmentShots=evidence,missing=missing,approval='candidate')
    assert len(receipt['preview'])>=4
    return receipt

if __name__=='__main__':
    job,archive=map(Path,sys.argv[1:3])
    leases=read(here/'leases.json')
    assert len(set(x['assetId'] for x in leases))==len(leases)
    build=verify_candidate(job,archive,sys.argv[3])
    receipts=[record(asset,job,archive,sys.argv[3]) for asset in leases]
    out=archive/'registry'
    if any(r['build']!=[build] or (out/(r['assetId']+'.json')).exists() for r in receipts):
        raise ValueError('Mismatched cycle or existing receipt')
    out.mkdir(exist_ok=True)
    for receipt in receipts:
        name=out/(receipt['assetId']+'.json')
        with name.open('x') as f:json.dump(receipt,f,ensure_ascii=False,indent=2)
        print(name,receipt['qa']['pass'],len(receipt['environmentShots']))
