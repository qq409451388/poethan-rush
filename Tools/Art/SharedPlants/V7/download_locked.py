"""Download exactly the CC0 assets referenced by the source lock and verify bytes."""
import json,hashlib,subprocess,sys,concurrent.futures
from pathlib import Path
base=Path(__file__).resolve().parent;out=Path(sys.argv[1]);entries=json.loads((base/'plant_source_lock.json').read_text())
def fetch(e):
 f=out/e['file'];assert f.is_relative_to(out)
 f.parent.mkdir(parents=True,exist_ok=True)
 if not f.is_file() or f.stat().st_size!=e['bytes'] or hashlib.md5(f.read_bytes()).hexdigest()!=e['md5']:subprocess.run(['curl','-fLsS','--retry','2',e['url'],'-o',str(f)],check=True)
 assert f.stat().st_size==e['bytes'] and hashlib.md5(f.read_bytes()).hexdigest()==e['md5']
 print('Verified',e['file'],flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:list(pool.map(fetch,entries))
