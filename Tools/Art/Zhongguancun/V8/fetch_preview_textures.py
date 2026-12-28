"""Download only verified source CC0 maps into ignored textures/ directory."""
import json,hashlib,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parent;D=ROOT/'textures';D.mkdir(exist_ok=True);lock=json.loads((ROOT/'preview_texture_lock.json').read_text())
def fetch(x):
 n=x['file'];assert Path(n).name==n and x['url'].startswith('https://dl.polyhaven.org/file/ph-assets/') and x['license']=='CC0'
 p=D/n
 def good():return p.is_file() and p.stat().st_size==x['bytes'] and hashlib.md5(p.read_bytes()).hexdigest()==x['md5']
 if not good():subprocess.run(['curl','-fsSL','--retry','2',x['url'],'-o',str(p)],check=True)
 assert good(),p
with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(fetch,lock))
print('Fetched and verified',len(lock),'exact source maps.')
