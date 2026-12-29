"""Portable alpha extraction from original packed RGBA source atlases (no regenerated pixels);
split optional source channels from exact UE texture locks and finalize source-only verification."""
import json,sys,hashlib
from pathlib import Path
from PIL import Image
O=Path(sys.argv[1]);p=O/'manifest.json';m=json.loads(p.read_text())
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
tex=m['texture_sha256'];supp=m.get('source_texture_sha256',{});derived=[]
for name,r in m['material_recipes'].items():
 maps=r.get('maps',{})
 if r.get('mode')=='masked' and 'alpha' not in maps:
  src=maps['Diffuse'];im=Image.open(O/src);assert im.mode=='RGBA', (name,src,im.mode)
  alpha=im.getchannel('A');assert alpha.getextrema()==(0,255),(name,alpha.getextrema())
  # Grayscale RGB output equals source alpha channel exactly; no RGB content is altered.
  stem=Path(src).stem+'_alpha';tmp=O/'Textures'/(stem+'.tmp.png');alpha.convert('RGB').save(tmp)
  digest=H(tmp);rel='Textures/'+stem+'_'+digest[:10]+'.png';dest=O/rel;tmp.replace(dest)
  q=Image.open(dest).convert('RGB');assert q.getchannel('R').tobytes()==alpha.tobytes() and q.getchannel('G').tobytes()==alpha.tobytes() and q.getchannel('B').tobytes()==alpha.tobytes()
  tex[rel]=digest;maps['alpha']=rel;r['alpha_channel']='RGB'
  derived.append({'slot':name,'source_diffuse':src,'source_sha256':H(O/src),'output_alpha':rel,'output_sha256':digest,'size_px':list(alpha.size),'exact_source_alpha_preserved':True})
used=set()
for r in m['material_recipes'].values():
 used.update(r.get('maps',{}).values())
 for n in ('rocky','rock_face'):
  layer=r.get('terrain_layers',{}).get(n)
  if layer:used.update(layer.values())
 wear=r.get('road_wear',{}).get('mask_RGB')
 if wear:used.add(wear)
for f in list(tex):
 if f not in used:supp[f]=tex.pop(f)
assert used==set(tex)
for f,v in {**tex,**supp}.items():assert H(O/f)==v,(f,'texture lock mismatch')
m['source_texture_sha256']=supp
q={'derived_exact_alpha_maps':derived,'runtime_locked_textures':len(tex),'supplemental_source_locked_textures':len(supp),'supplemental_files':supp,'road_wear_lock':m['material_recipes']['MF_Asphalt_CC0']['road_wear']['mask_RGB'],'status':'actual exact source alpha extraction and file hash verification; no UE execution'}
receipt=O/'material_compatibility_receipt.json';receipt.write_text(json.dumps(q,indent=2)+'\n')
# Actual FBX verification remains true; add material compatibility evidence to the existing receipt.
v=O/m['verification']['file'];assert H(v)==m['verification']['sha256'];vv=json.loads(v.read_text())
vv['material_compatibility']={'file':receipt.name,'sha256':H(receipt),'verified_runtime_texture_files':len(tex),'verified_supplemental_source_texture_files':len(supp),'derived_exact_alpha_maps':len(derived)}
v.write_text(json.dumps(vv,indent=2)+'\n')
m['verification']['sha256']=H(v);m['material_compatibility']={'file':receipt.name,'sha256':H(receipt)};p.write_text(json.dumps(m,indent=2)+'\n')
print('MATERIAL FINALIZER',len(derived),'derived alpha,',len(tex),'runtime texture locks,',len(supp),'supplemental actual source files')
