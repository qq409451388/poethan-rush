"""Conservative sampled centerline vs hero AABBs; not UE collision verification."""
import bpy,sys,json,csv,math
from pathlib import Path
from mathutils import Vector
p=Path(sys.argv[sys.argv.index('--')+1]);plots=json.loads((p/'placements.json').read_text());r=list(csv.DictReader((p.parent/'route-candidate/route.csv').open()));pts=[(float(x['x_m']),float(x['y_m'])) for x in r]
out=[]
for plot in plots:
    col=bpy.data.collections[plot['asset']]
    corners=[o.matrix_world@Vector(v) for o in col.objects if o.type=='MESH' for v in o.bound_box]
    lo=[min(c[i] for c in corners) for i in range(3)];hi=[max(c[i] for c in corners) for i in range(3)]
    d=min(math.hypot(max(lo[0]-x,0,x-hi[0]),max(lo[1]-y,0,y-hi[1])) for x,y in pts)
    out.append(dict(asset=plot['asset'],aabb_m=[lo,hi],min_sampled_centerline_to_aabb_m=d,road_half_width_m=9,shoulder_outer_m=11.15,conservative_clearance_pass=d>11.65))
(p/'placement_check.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2));assert all(x['conservative_clearance_pass'] for x in out)
