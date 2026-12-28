"""Source-only V5 candidate gate; no Unreal compiler or runtime claimed."""
from pathlib import Path
import sys,tempfile,json,subprocess
root=Path(__file__).resolve().parent.parent
art=root/'Tools/Art/Zhongguancun/V4'
sys.path.insert(0,str(art))
from preflight_v5 import validate
entries,recipes,_=validate(require_textures=False)
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'table.inl';subprocess.run([sys.executable,str(art/'generate_plots.py'),str(p)],check=True)
 assert p.read_bytes()==(root/'Source/Rush/ZgcV5Plots.inl').read_bytes()
src=(root/'Source/Rush/ZhongguancunPreview.inl').read_text()
assert 'RushZgcArtV5' in src and 'V5Meshes.Reset()' in src and '!bV5&&I<Slots.Num()' in src
assert all(e['asset_id'] in (root/'Source/Rush/ZgcV5Plots.inl').read_text() for e in entries)
print('V5 static data, slot recipe, optional fallback and deterministic lot table checks passed; UE untested')
