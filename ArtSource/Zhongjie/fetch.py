"""Fetch only the CC0 files in sources.json. Run --catalog to refresh the lock."""
import concurrent.futures, hashlib, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE = HERE.parents[1]/'Saved/Zhongjie'
CACHE.mkdir(parents=True, exist_ok=True)
LOCK = HERE/'sources.json'
GROUPS = {
    'textures': {'asphalt_02':4, 'asphalt_04':4, 'asphalt_05':4, 'brick_wall_04':2,
                 'dark_brick_wall':2, 'rectangular_paving':2, 'grey_roof_tiles':2,
                 'concrete_wall_005':2, 'white_plaster_02':2, 'wood_table':2,
                 'chinese_hackberry_bark':2, 'granite_tile':2},
    'models': {'water_manhole_cover':2, 'painted_wooden_bench':2,
               'fire_hydrant':2, 'chinese_armchair':2, 'planter_box_02':2, 'tree_small_02':2},
    'hdris': {'rogland_moonlit_night':2, 'urban_street_04':2},
}

def fetch(name, url, md5=None):
    p = CACHE/name
    if not p.exists() or md5 and hashlib.md5(p.read_bytes()).hexdigest()!=md5:
        tmp = p.with_suffix('.part'+p.suffix)
        subprocess.run(['curl','-fsSL','--max-time','180','--retry','2','-A','PoethanRush/1.0',url,'-o',str(tmp)],check=True)
        if md5 and hashlib.md5(tmp.read_bytes()).hexdigest()!=md5:
            raise ValueError(name)
        tmp.replace(p)
    return p

def catalog():
    assets = {}
    for group, ids in GROUPS.items():
        meta=json.loads(fetch(group+'.json','https://api.polyhaven.com/assets?t='+group).read_text())
        for name,res in ids.items():
            data=json.loads(fetch(name+'.json','https://api.polyhaven.com/files/'+name).read_text())
            files={}
            slots=([('hdri','hdr')] if group=='hdris' else
                    [('Diffuse','jpg'),('nor_dx','jpg'),('arm','jpg')] + ([('fbx','fbx')] if group=='models' else []))
            if name=='tree_small_02':
                slots += [(a+'_'+k,'jpg') for a in ['branch','leaves'] for k in ['diff','nor_dx','arm']]
                slots += [('leaves_alpha','png')]
            for slot,ext in slots:
                info=data[slot][str(res)+'k'][ext]
                files[slot]={k:info[k] for k in ['url','md5','size']}
            assets[name]=dict(page='https://polyhaven.com/a/'+name,license='CC0-1.0',
                              authors=meta[name]['authors'],mm=[round(v) for v in meta[name].get('dimensions',[])],
                              files=files)
    LOCK.write_text(json.dumps(assets,indent=2,ensure_ascii=False)+'\n')

def download(arg):
    name,slot,info=arg
    fetch(name+'_'+slot+Path(info['url']).suffix,info['url'],info['md5'])
    print(name,slot,flush=True)

if __name__=='__main__':
    if '--catalog' in sys.argv: catalog()
    jobs=[(k,s,v) for k,a in json.loads(LOCK.read_text()).items() for s,v in a['files'].items()]
    bookshop=json.loads((HERE/'bookshop_sources.json').read_text())
    jobs.extend((n,k,v) for n,a in bookshop.items() for k,v in a['files'].items())
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        list(pool.map(download,jobs))
