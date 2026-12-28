"""No-engine hard data gate for V8 point-in-time localized art asset import.
This verifies files and exact prior Blender receipts, not Unreal runtime."""
import csv,hashlib,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def validate(require_textures=True,route_root=None):
 assets=json.loads((ROOT/'preview_manifest.json').read_text());recipes=json.loads((ROOT/'preview_material_recipes.json').read_text());lock={e['file']:e for e in json.loads((ROOT/'preview_texture_lock.json').read_text())}
 assert len(assets)==14 and len({e['asset_id'] for e in assets})==14
 assert {s for e in assets for s in e['slots']}==set(recipes)
 checked={}
 for group in ('props','heroes','corridor'):
  for v in json.loads((ROOT/'fbx'/group/'verification.json').read_text()):
   assert v['pass_roundtrip'] and v['zero_degenerate_faces']==0;checked[v['asset']]=v
 for e in assets:
  p=(ROOT/e['file']).resolve();assert p.is_relative_to(ROOT.resolve()) and p.suffix=='.fbx'
  assert hashlib.sha256(p.read_bytes()).hexdigest()==e['sha256']
  assert checked[e['asset_id']]['sha256']==e['sha256'] and checked[e['asset_id']]['triangles']==e['triangle_count']
  assert all(a<=b for a,b in zip(*e['bounds_m'])) and e['triangle_count']>0
  assert len(e['pivot_m'])==3
 used=set()
 for k,r in recipes.items():
  assert r['mode'] in {'opaque','translucent','masked','coated_opaque'} and all(0<=v<=1 for v in r['base_color_linear'])
  assert 0<=r['roughness']<=1 and 0<=r['metallic']<=1
  if r['mode']=='translucent':assert 0<r['opacity']<1
  if r['mode']=='masked':assert 'alpha' in r['maps']
  if 'maps' in r:
   assert 'Diffuse' in r['maps'] and 'nor_gl' in r['maps'] and ('arm' in r['maps'] or 'rough' in r['maps'])
   assert set(r['maps'])<={'Diffuse','nor_gl','arm','rough','metal','alpha'}
   for f in r['maps'].values():
    assert f in lock and Path(f).name==f and lock[f]['license']=='CC0';used.add(f)
    if require_textures:
     p=ROOT/'textures'/f;assert p.is_file() and p.stat().st_size==lock[f]['bytes'] and hashlib.md5(p.read_bytes()).hexdigest()==lock[f]['md5']
 assert used==set(lock)
 place=json.loads((ROOT/'preview_placements.json').read_text());route_file=(Path(route_root) if route_root else ROOT.parent/'Route')/'route.csv'
 route=[(float(q['x_m']),float(q['y_m'])) for q in csv.DictReader(route_file.open())];assert len(route)==8601
 orig=json.loads((ROOT/'company_refinement_receipt.json').read_text());assert hashlib.sha256(route_file.read_bytes()).hexdigest()==orig['route_sha256']
 known={e['asset_id'] for e in assets}
 for q in place['hero_replacements']:assert q['new_asset'] in known and q['maximum_bounds_change_m']<.025
 for p in place['source_props']:
  assert p['asset'] in known
  if p['road_surface_visual_only']:assert 'Manhole' in p['asset'];continue
  x0,y0,x1,y1=p['world_bounds'];d=min(math.hypot(max(x0-x,x-x1,0),max(y0-y,y-y1,0)) for x,y in route);assert d>=11.35 and abs(d-p['clearance_m'])<.002
 print(f'V8 preflight: {len(assets)} verified FBX, {len(recipes)} exact material slots, {len(used)} locked source maps; isolated editor candidate only.')
 return assets,recipes,lock
if __name__=='__main__':validate()
