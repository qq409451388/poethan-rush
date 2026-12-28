"""Fetch locked CC0 Poly Haven models and all included texture files."""
from pathlib import Path
import json,hashlib,urllib.request,concurrent.futures,sys
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent/'scans'
ROOT.mkdir(parents=True,exist_ok=True)
entries=json.loads((ROOT/'model_lock.json').read_text())
def get(e):
 p=ROOT/e['file'];p.parent.mkdir(parents=True,exist_ok=True)
 if p.is_file() and p.stat().st_size==e['bytes'] and hashlib.md5(p.read_bytes()).hexdigest()==e['md5']:return
 with urllib.request.urlopen(urllib.request.Request(e['url'],headers={'User-Agent':'RUSH-ArtStudy/0.1'}),timeout=90) as f:b=f.read()
 assert len(b)==e['bytes'] and hashlib.md5(b).hexdigest()==e['md5'],e
 p.write_bytes(b)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:list(ex.map(get,entries))
print('Verified CC0 scanned source files:',len(entries),sum(e['bytes'] for e in entries))
