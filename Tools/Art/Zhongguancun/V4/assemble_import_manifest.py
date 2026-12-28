"""Pure-Python assembly of the actual verified FBX + material + lot candidate.
No Unreal APIs, no survey claim. All distances in metres.
"""
import json,sys,math
from pathlib import Path
import csv
out=Path(sys.argv[1]);here=Path(__file__).resolve().parent
hero=json.loads((out/'heroes/manifest.json').read_text());verified={q['asset_id']:q for q in json.loads((out/'heroes/verification.json').read_text())}
r=json.loads((out/'material_recipes.json').read_text());cek=json.loads((out/'cec_import_receipt.json').read_text())
swatches=json.loads((here.parent/'UE/material_swatches.json').read_text())
for k in cek['slots']:
 if k in r:continue
 v=swatches[k]
 r[k]=dict(base_color_linear=v[:3],roughness=v[3],metallic=v[4],mode='coated_opaque' if 'Glass' in k else 'opaque',wet_snow=False,emission_strength=v[5],source_note='unchanged CEC swatch; no scanned PBR.')
plots={'ZGC_DANLING_MS_WEST':(75.,43.),'ZGC_DANLING_MS_EAST':(134.,45.),'ZGC_DANLING_FINANCE_STUDY':(95.,-46.),'ZGC_DANLING_SOHO_STUDY':(172.,-46.),'ZGC_DANLING_CEC_HERO':(260.,54.),'ZGC_HAIDIAN_ERA_NETWORK_STUDY':(8095.,47.),'ZGC_HAIDIAN_YUANZHONG_YUELAI_STUDY':(8180.,73.)}
entries=[]
for a in hero:
 k=a['asset_id'];v=verified[k];assert v['pass_roundtrip'] and v['triangle_count']==a['triangles']
 entries.append(dict(asset_id=k,file='heroes/'+a['file'],sha256=a['sha256'],bounds_m=v['bounds_m'],triangle_count=v['triangle_count'],slots=a['material_slot_names']))
entries.append(cek)
route=[{k:float(v) for k,v in q.items()} for q in csv.DictReader((here.parent/'Route/route.csv').open())]
def polygon(e,station,side):
 q=route[round(station)];a=q['heading_rad'];cs,ss=math.cos(a),math.sin(a);x=q['x_m']-ss*side;y=q['y_m']+cs*side
 lo,hi=e['bounds_m'];return [(x+u*cs-v*ss,y+u*ss+v*cs) for u,v in [(lo[0],lo[1]),(hi[0],lo[1]),(hi[0],hi[1]),(lo[0],hi[1])]]
def aabb(poly):
 return (min(x for x,y in poly),min(y for x,y in poly),max(x for x,y in poly),max(y for x,y in poly))
def overlap(a,b):
 return a[0]<b[2] and a[2]>b[0] and a[1]<b[3] and a[3]>b[1]
aabbs=[]
for e in entries:
 k=e['asset_id'];st,side=plots[k];e.update(station_m=st,side_m=side)
 # Conservative world AABB clearance, including the individual ground pad.
 box=aabb(polygon(e,st,side));pad=(box[0]-.6,box[1]-.6,box[2]+.6,box[3]+.6)
 def ds(q):
  x,y=q['x_m'],q['y_m'];return math.hypot(max(pad[0]-x,0,x-pad[2]),max(pad[1]-y,0,y-pad[3]))
 d=min(ds(q) for q in route)
 assert d>11.0,(k,d);e['conservative_aabb_road_clearance_m']=d
 aabbs.append((k,pad))
 assert set(e['slots'])<=set(r),(k,set(e['slots'])-set(r))
for i,(name,a) in enumerate(aabbs):
 for name2,b in aabbs[i+1:]:
  assert not overlap(a,b),(name,name2,a,b)
(out/'import_manifest.json').write_text(json.dumps(entries,indent=2));(out/'material_recipes.json').write_text(json.dumps(r,indent=2,sort_keys=True))
print('Validated independent lot placement',[(p['asset_id'],round(p['conservative_aabb_road_clearance_m'],2)) for p in entries])
