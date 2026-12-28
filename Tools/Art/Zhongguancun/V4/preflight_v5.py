"""No-engine validation of the actual immutable candidate artifacts and texture lock."""
import json,hashlib,math
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def validate(require_textures=True):
 entries=json.loads((ROOT/'import_manifest.json').read_text())
 recipes=json.loads((ROOT/'material_recipes.json').read_text())
 lock={e['file']:e for e in json.loads((ROOT/'textures/texture_lock.json').read_text())}
 assert len(entries)==7 and len({e['asset_id'] for e in entries})==7
 used=set()
 for e in entries:
  p=(ROOT/e['file']).resolve()
  assert p.is_relative_to(ROOT.parent.resolve()) and p.is_file()
  assert hashlib.sha256(p.read_bytes()).hexdigest()==e['sha256'],p
  assert all(a<b for a,b in zip(*e['bounds_m'])) and e['triangle_count']>0
  assert e['conservative_aabb_road_clearance_m']>11 and e['slots']
  for k in e['slots']:
   r=recipes[k];assert r['mode'] in ('opaque','coated_opaque','translucent')
   assert len(r['base_color_linear'])==3 and all(0<=c<=1 for c in r['base_color_linear'])
   assert 0<=r['roughness']<=1 and 0<=r['metallic']<=1
   if r['mode']=='translucent':assert 0<r['opacity']<1
   if 'maps' in r:
    assert set(r['maps'])=={'Diffuse','nor_gl','arm'} and r['uv_scale']>0
    for slot,name in r['maps'].items():
     info=lock[name];assert info['license']=='CC0' and info['slot']==slot and Path(name).name==name;used.add(name)
     if require_textures:
      f=ROOT/'textures'/name;assert f.is_file() and f.stat().st_size==info['bytes']
      assert hashlib.md5(f.read_bytes()).hexdigest()==info['md5']
 print(f'V5 preflight: {len(entries)} immutable FBX; {len(recipes)} slot recipes; {len(used)} PBR texture maps; no UE execution')
 return entries,recipes,lock
if __name__=='__main__':validate()
