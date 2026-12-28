"""No-engine V6 assets, lot table, isolated installer and fallback source assertions."""
import sys,subprocess,tempfile,json
from pathlib import Path
root=Path(__file__).resolve().parent.parent;art=root/'Tools/Art/Zhongguancun/V6'
sys.path.insert(0,str(art));from preflight_v6 import validate
entries,recipes,_=validate(require_textures=False)
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'table.inl';subprocess.run([sys.executable,str(art/'generate_plots.py'),str(p)],check=True);assert p.read_bytes()==(root/'Source/Rush/ZgcV6Plots.inl').read_bytes()
src=(root/'Source/Rush/ZhongguancunPreview.inl').read_text()
for literal in ['RushZgcArtV6','V6Meshes.Reset()','/Game/ZhongguancunPreviewV6/M_','bV6?V6Plots:(bV5?V5Plots:Plots)','Yaw(Plot.Station)+Plot.YawOffset','!bV5&&I<Slots.Num()&&!bV6']:assert literal in src
assert all(e['asset_id'] in (root/'Source/Rush/ZgcV6Plots.inl').read_text() for e in entries)
assert all('V6' in (art/'import_v6.py').read_text() for _ in [0])
print('V6 static validation only: route, material recipes, optional import and fallback; no UE compile or run')
