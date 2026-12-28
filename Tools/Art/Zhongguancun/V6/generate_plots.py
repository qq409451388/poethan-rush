"""One deterministic runtime lot table from exact route proof."""
import hashlib,json,sys
from pathlib import Path
root=Path(__file__).resolve().parent
src=root/'import_manifest.json';data=src.read_bytes();rows=json.loads(data)
assert len(rows)==9
lines=['// Optional V6 staged art; exact source manifest SHA256 '+hashlib.sha256(data).hexdigest(),'        static constexpr FPlot V6Plots[]={']
for e in rows:
 assert e['conservative_aabb_road_clearance_m']>11 and e['yaw_offset_deg'] in (0,180)
 assert all(c.isalnum() or c=='_' for c in e['asset_id'])
 lines.append('            {TEXT("'+e['asset_id']+'"),'+f'{e["station_m"]:.1f},{e["side_m"]:.1f},{e["yaw_offset_deg"]:.1f}'+'},')
lines.append('        };')
dest=Path(sys.argv[1]) if len(sys.argv)>1 else root.parents[3]/'Source/Rush/ZgcV6Plots.inl'
dest.write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='\n')
