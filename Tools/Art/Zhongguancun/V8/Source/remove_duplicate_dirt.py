"""FBX reimport showed 136 identical-index dirt triangles. Remove duplicate faces only,
preserving unique vertices, UVs and visible source geometry."""
import bpy,bmesh,sys,json
from pathlib import Path
O=Path(sys.argv[sys.argv.index('--')+1]);o=next(o for o in bpy.data.collections['RUSH_V8_CafePlant'].objects if 'dirt' in o.name);me=o.data
before=len(me.polygons);b=bmesh.new();b.from_mesh(me);b.verts.ensure_lookup_table();b.verts.index_update();seen=set();dups=[]
for f in b.faces:
 k=tuple(sorted(v.index for v in f.verts))
 if k in seen:dups.append(f)
 else:seen.add(k)
assert len(dups)==136,(len(dups),before)
bmesh.ops.delete(b,geom=dups,context='FACES_ONLY');b.to_mesh(me);b.free();me.update()
assert len(me.polygons)==2020 and me.uv_layers and me.color_attributes and all(p.area>1e-10 for p in me.polygons)
(O/'duplicate_dirt_repair_receipt.json').write_text(json.dumps(dict(before_triangles=before,after_triangles=2020,identical_index_faces_removed=136,visible_geometry='unchanged unique triangles'),indent=2)+'\n')
bpy.ops.wm.save_as_mainfile(filepath=str(O/'RUSH_V8_Real_Urban_Props_Final.blend'),compress=True)
