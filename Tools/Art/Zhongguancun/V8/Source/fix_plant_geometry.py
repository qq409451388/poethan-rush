"""FBX reimport rejected decimated dirt triangle count. Triangulate actual plant mesh,
remove only degenerate triangles before rechecking; identical source UVs/bound orientation."""
import bpy,bmesh,sys,json
from pathlib import Path
O=Path(sys.argv[sys.argv.index('--')+1]);s=bpy.context.scene
r=[]
for c in bpy.data.collections:
 if c.name!='RUSH_V8_CafePlant':continue
 for o in c.objects:
  if o.type!='MESH':continue
  me=o.data;orig=sum(len(p.vertices)-2 for p in me.polygons)
  b=bmesh.new();b.from_mesh(me);bmesh.ops.triangulate(b,faces=list(b.faces),quad_method='BEAUTY',ngon_method='BEAUTY')
  bad=[f for f in b.faces if f.calc_area()<1e-9 or len({tuple(round(v.co[i],7) for i in range(3)) for v in f.verts})<3]
  if bad:bmesh.ops.delete(b,geom=bad,context='FACES_ONLY')
  dead=[v for v in b.verts if not v.link_faces]
  if dead:bmesh.ops.delete(b,geom=dead,context='VERTS')
  b.to_mesh(me);b.free();me.update();after=len(me.polygons);assert all(len(p.vertices)==3 and p.area>1e-10 for p in me.polygons) and me.uv_layers and me.color_attributes
  r.append(dict(part=o.name,before_triangles=orig,after_triangles=after,removed_degenerate_triangles=orig-after))
print('CORRECTED',r,flush=True)
(O/'plant_export_repair_receipt.json').write_text(json.dumps(r,indent=2)+'\n')
bpy.ops.wm.save_as_mainfile(filepath=str(O/'RUSH_V8_Real_Urban_Props_ExportFixed.blend'),compress=True)
