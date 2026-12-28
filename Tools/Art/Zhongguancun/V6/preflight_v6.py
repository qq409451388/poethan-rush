"""No-engine exact data preflight including rotation and clearance for all nine FBX."""
import csv,json,hashlib,math
from pathlib import Path
ROOT=Path(__file__).resolve().parent;PARENT=ROOT.parent
def validate(require_textures=True):
 entries=json.loads((ROOT/'import_manifest.json').read_text());recipes=json.loads((ROOT/'material_recipes.json').read_text())
 lock={e['file']:e for e in json.loads((PARENT/'V4/textures/texture_lock.json').read_text())}
 route=[{k:float(v) for k,v in r.items()} for r in csv.DictReader((PARENT/'Route/route.csv').open())]
 assert len(entries)==9 and len({e['asset_id'] for e in entries})==9
 boxes=[];used=set()
 for e in entries:
  assert 0<=e['station_m']<=8600 and e['yaw_offset_deg'] in (0,180)
  p=(PARENT/e['file']).resolve();assert p.is_relative_to(PARENT.resolve()) and p.is_file();assert hashlib.sha256(p.read_bytes()).hexdigest()==e['sha256'],p
  lo,hi=e['bounds_m'];assert all(a<b for a,b in zip(lo,hi)) and e['triangle_count']>0
  q=route[int(e['station_m'])];a=q['heading_rad'];x=q['x_m']-math.sin(a)*e['side_m'];y=q['y_m']+math.cos(a)*e['side_m'];a+=math.radians(e['yaw_offset_deg'])
  pts=[(x+u*math.cos(a)-v*math.sin(a),y+u*math.sin(a)+v*math.cos(a)) for u in (lo[0],hi[0]) for v in (lo[1],hi[1])]
  box=min(x for x,y in pts)-.6,min(y for x,y in pts)-.6,max(x for x,y in pts)+.6,max(y for x,y in pts)+.6
  clearance=min(math.hypot(max(box[0]-q['x_m'],0,q['x_m']-box[2]),max(box[1]-q['y_m'],0,q['y_m']-box[3])) for q in route)
  assert clearance>11 and abs(clearance-e['conservative_aabb_road_clearance_m'])<.002,(e['asset_id'],clearance)
  for b in boxes:assert not (box[0]<b[2] and b[0]<box[2] and box[1]<b[3] and b[1]<box[3])
  boxes.append(box)
  for k in e['slots']:
   r=recipes[k];assert r['mode'] in ('opaque','coated_opaque','translucent') and len(r['base_color_linear'])==3
   assert all(0<=v<=1 for v in r['base_color_linear']) and 0<=r['roughness']<=1 and 0<=r['metallic']<=1,(k,r)
   if r['mode']=='translucent':assert 0<r['opacity']<1
   if 'maps' in r:
    assert set(r['maps'])=={'Diffuse','nor_gl','arm'} and r['uv_scale']>0
    for slot,name in r['maps'].items():
     info=lock[name];assert info['slot']==slot and info['license']=='CC0' and Path(name).name==name;used.add(name)
     if require_textures:
      f=PARENT/'V4/textures'/name;assert f.is_file() and f.stat().st_size==info['bytes'];assert hashlib.md5(f.read_bytes()).hexdigest()==info['md5']
 print(f'V6 preflight: {len(entries)} FBX, {len(recipes)} material recipes, {len(used)} texture maps, exact 8.6km static clearance; NO UE runtime.')
 return entries,recipes,lock
if __name__=='__main__':validate()
