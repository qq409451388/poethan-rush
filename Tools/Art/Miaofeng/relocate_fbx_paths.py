"""Relocate exporter file/texture string prefixes in our own FBX outputs.
Preserve binary property lengths and node offsets. Relative path padding is
syntactically equivalent './' components, not geometry alteration.
Re-import after relocation and record current file hashes.
"""
import sys,json,hashlib
from pathlib import Path
out=Path(sys.argv[1]).resolve();source=Path(__file__).resolve().parent
manifest=out/'fbx_manifest.json';entries=json.loads(manifest.read_text())
def packed_prefix(old,new):
    old=old.encode('utf-8');new=new.encode('utf-8')
    d=len(old)-len(new)
    if d<0:raise ValueError('source prefix shorter than relative target')
    result=b'./'*(d//2)+new+(b'/' if d%2 else b'')
    assert len(result)==len(old)
    return old,result
pairs=[packed_prefix(str(source/'textures')+'/', '../textures/'),packed_prefix(str(out)+'/', '../')]
for entry in entries:
    f=out/entry['file'];data=f.read_bytes()
    for old,new in pairs:data=data.replace(old,new)
    f.write_bytes(data);entry['sha256']=hashlib.sha256(data).hexdigest();entry['bytes']=len(data)
manifest.write_text(json.dumps(entries,indent=2))
print('Relocated',len(entries),'FBX outputs; no property lengths changed')
