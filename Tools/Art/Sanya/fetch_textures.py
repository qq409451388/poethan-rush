"""Fetch only CC0 Poly Haven source maps, verify API-provided size and md5."""
import json, hashlib, urllib.request, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'textures'
out.mkdir(parents=True,exist_ok=True)
assets={'rocky_terrain':'1k','rocky_terrain_02':'1k','rock_face':'2k','asphalt_02':'2k'}
def read_url(url):
    req=urllib.request.Request(url,headers={'User-Agent':'PoethanRushArtStudy/0.1'})
    with urllib.request.urlopen(req,timeout=90) as r:return r.read()
def download(entry):
    path=out/entry['file']
    if path.is_file() and hashlib.md5(path.read_bytes()).hexdigest()==entry['md5']:return
    data=read_url(entry['url'])
    assert len(data)==entry['bytes'] and hashlib.md5(data).hexdigest()==entry['md5'],entry
    path.write_bytes(data)
entries=[]
lock=out/'texture_lock.json'
if lock.is_file():
    entries=json.loads(lock.read_text())
else:
    for a,res in assets.items():
        api=json.loads(read_url('https://api.polyhaven.com/files/'+a))
        for slot in ('Diffuse','nor_gl','arm'):
            x=api[slot][res]['jpg']
            entries.append(dict(asset=a,slot=slot,resolution=res,url=x['url'],md5=x['md5'],bytes=x['size'],file=x['url'].rsplit('/',1)[-1],license='CC0',source='https://polyhaven.com/a/'+a))
    lock.write_text(json.dumps(entries,indent=2))
with ThreadPoolExecutor(max_workers=4) as ex:list(ex.map(download,entries))
print('Verified',len(entries),'CC0 texture maps; total',sum(e['bytes'] for e in entries))
