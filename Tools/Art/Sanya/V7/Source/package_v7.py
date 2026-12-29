"""Create persistent handoff and Git-compatible source staging; only actual screenshots."""
from pathlib import Path
import sys,zipfile,shutil,hashlib,json
r=Path(sys.argv[1]).resolve();dest=Path(sys.argv[2]).resolve();stage=Path(sys.argv[3]).resolve();stage.mkdir(parents=True,exist_ok=True)
# Strictly exclude backup and build caches.
def valid(p):return p.is_file() and '__pycache__' not in str(p) and p.suffix!='.blend1' and not p.name.endswith('.tmp')
scene=r/'Sanya_V7_Cycles_Coastal_Study.blend';doc={'scene_file':scene.name,'scene_size':scene.stat().st_size,'scene_sha256':hashlib.sha256(scene.read_bytes()).hexdigest(),'scene_kind':'actual editable local-art candidate, 12km route, no UE'}
(r/'scene_file_receipt.json').write_text(json.dumps(doc,indent=2)+'\n')
for p in r.rglob('*'):
 if not valid(p):continue
 rel=p.relative_to(r)
 if rel.parts[0] in ('Source','FBX','Textures') or (len(rel.parts)==1 and p.suffix in ('.json','.md')):
  # Git assets have conventional fbx/ and textures/ names.
  rel=Path({'FBX':'fbx','Textures':'textures'}.get(rel.parts[0],rel.parts[0]),*rel.parts[1:])
  dst=stage/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
 for p in sorted(r.rglob('*')):
  if valid(p):z.write(p,str(p.relative_to(r)))
with zipfile.ZipFile(dest) as z:
 bad=z.testzip();assert bad is None,bad
 count=len(z.infolist())
paths=[{'path':str(p.relative_to(stage.parent.parent.parent.parent)),'size':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in stage.rglob('*') if p.is_file()]
print(json.dumps({'zip_name':dest.name,'zip_bytes':dest.stat().st_size,'entries':count,'git_candidates':len(paths),'git_total_bytes':sum(q['size'] for q in paths)},indent=2))
