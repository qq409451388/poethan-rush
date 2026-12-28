"""Generate immutable runtime V5 lot table from verified manifest."""
import json,sys,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
def generate(manifest,target):
 raw=manifest.read_bytes();d=json.loads(raw);lines=['// Optional V5 staged art. Source manifest SHA256 '+hashlib.sha256(raw).hexdigest(),'        static constexpr FPlot V5Plots[]={']
 for e in d:
  assert e['conservative_aabb_road_clearance_m']>11 and all(c.isalnum() or c=='_' for c in e['asset_id'])
  lines.append('            {TEXT("'+e['asset_id']+'"),'+f'{e["station_m"]:.1f},{e["side_m"]:.1f}'+'},')
 lines.append('        };')
 target.write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':generate(root/'import_manifest.json',Path(sys.argv[1]) if len(sys.argv)>1 else root.parents[3]/'Source/Rush/ZgcV5Plots.inl')
