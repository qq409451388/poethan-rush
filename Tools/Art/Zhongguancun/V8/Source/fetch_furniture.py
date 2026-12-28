"""Fetch only source-listed CC0 assets from Poly Haven and lock exact bytes."""
import sys,json,hashlib,subprocess,pathlib,concurrent.futures
O=pathlib.Path(sys.argv[1]);O.mkdir(parents=True,exist_ok=True)
names=['modular_street_seating','metal_trash_can','outdoor_table_chair_set_01','water_manhole_cover','street_lamp_01','potted_plant_02']
files=[]
for n in names:
 d=json.loads(subprocess.check_output(['curl','-fsSL','https://api.polyhaven.com/files/'+n]))
 b=d['blend']['1k']['blend'];f={n+'_1k.blend':{k:b[k] for k in ('url','md5','size')},**b.get('include',{})}
 for k,v in f.items():files.append(dict(asset=n,path=n+'/'+k,url=v['url'],md5=v['md5'],size=v['size']))
def get(x):
 p=O/x['path'];p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists() or p.stat().st_size!=x['size'] or hashlib.md5(p.read_bytes()).hexdigest()!=x['md5']:
  subprocess.run(['curl','-fsSL','--retry','2',x['url'],'-o',str(p)],check=True)
 assert p.stat().st_size==x['size'] and hashlib.md5(p.read_bytes()).hexdigest()==x['md5'],p
 return x
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:list(ex.map(get,files))
(O/'furniture_source_lock.json').write_text(json.dumps(dict(source='https://polyhaven.com/',license='CC0 1.0',files=files,verified_bytes=sum(x['size'] for x in files)),indent=2)+'\n')
print(len(files),sum(x['size'] for x in files))
