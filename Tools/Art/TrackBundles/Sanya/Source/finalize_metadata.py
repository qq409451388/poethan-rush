"""Bridge actual existing source data to common importer metadata, after geometry verification.
Neither unit conversion of photometric lights nor UE shader validation is claimed.
"""
from pathlib import Path
import json,hashlib,sys
O=Path(sys.argv[1]);p=O/'manifest.json';m=json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
r=m['material_recipes']['SY_Asphalt_CC0'];f=r['source_maps']['roadwear_rgb'];r['road_wear']={'mask_RGB':f,'uv_u_offset':4.5,'uv_u_divisor':9.0,'uv_v_divisor':36.0}
if f in m['source_texture_sha256']:m['texture_sha256'][f]=m['source_texture_sha256'].pop(f)
g=json.loads((O/'material_source_graphs.json').read_text())
for n,r in m['material_recipes'].items():r['all_source_images']={q['name']:q['image'] for q in g[n]['nodes'] if 'image' in q}
m['counts']['ue_recipe_textures']=len(m['texture_sha256'])
light=O/'light_source.json';actual=json.loads(light.read_text());assert actual['source_scene_sha256']==m['source_scene_sha256'];assert len(actual['lights'])==445
fixtures=[]
for o in actual['lights']:
 if o['type']=='SUN':continue
 assert o['type']=='SPOT' and o['source_id'].startswith('SY_V5_StreetLamp') and o['energy']==0
 q=dict(o);q['preview_night_power_w']=1350.;fixtures.append(q)
assert len(fixtures)==444
f=O/'fixture_lights.json';f.write_text(json.dumps(fixtures,indent=2)+'\n')
m['fixture_lights']=dict(file=f.name,sha256=sha(f),count=len(fixtures),source_recipe='Original V7 Source/render_environment_v7.py exact camera-local 1350 Blender W x nighttime fading; 300m preview radius. Blender spot points local -Z; angle full cone radians. Not a verified UE luminous conversion.')
m['light_source']=dict(file=light.name,sha256=sha(light),count=445)
m['counts']['authored_fixture_spotlights']=444
p.write_text(json.dumps(m,indent=2)+'\n')
