"""Fetch only separately licensed Poly Haven CC0 PBR maps. Locks verify source data."""
from pathlib import Path
import urllib.request, hashlib,json,concurrent.futures,sys
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'textures';root.mkdir(parents=True,exist_ok=True)
assets={'square_tiled_wall':'2k','concrete_wall_008':'2k','concrete_pavement_02':'2k','precast_stone_paving':'2k','asphalt_02':'2k','brick_wall_07':'2k','clean_asphalt':'2k'}
def fetch(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'RUSH-ArtStudy/0.1'}),timeout=90) as r:return r.read()
lock=root/'texture_lock.json'
if lock.is_file():entries=json.loads(lock.read_text())
else:
 entries=[]
 for a,res in assets.items():
  data=json.loads(fetch('https://api.polyhaven.com/files/'+a))
  for slot in ('Diffuse','nor_gl','arm'):
   v=data[slot][res]['jpg']
   entries.append(dict(asset=a,slot=slot,resolution=res,url=v['url'],md5=v['md5'],bytes=v['size'],file=v['url'].rsplit('/',1)[-1],license='CC0',source='https://polyhaven.com/a/'+a))
 # From previous Sanya locked skies and vegetation atlas.
 for a in ('kloofendal_48d_partly_cloudy_puresky','kloofendal_overcast_puresky','hilly_terrain_01_puresky','urban_street_01'):
  data=json.loads(fetch('https://api.polyhaven.com/files/'+a));res='2k' if a!='kloofendal_overcast_puresky' else '1k';v=data['hdri'][res]['exr']
  entries.append(dict(asset=a,slot='hdri',resolution=res,url=v['url'],md5=v['md5'],bytes=v['size'],file=v['url'].rsplit('/',1)[-1],license='CC0',source='https://polyhaven.com/a/'+a))
 lock.write_text(json.dumps(entries,indent=2))
def dl(x):
 p=root/x['file']
 if p.is_file() and hashlib.md5(p.read_bytes()).hexdigest()==x['md5']:return
 d=fetch(x['url']);assert len(d)==x['bytes'] and hashlib.md5(d).hexdigest()==x['md5'];p.write_bytes(d)
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:list(ex.map(dl,entries))
print('verified',len(entries),'CC0 files',sum(x['bytes'] for x in entries))
