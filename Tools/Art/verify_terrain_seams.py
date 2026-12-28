"""Actual FBX imported tile seams, source-grid shared edges, metric world positions."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
root=Path(sys.argv[sys.argv.index('--')+1]);layout=json.load(open(root/'terrain_tile_layout.json'));manifest={e['asset']:e for e in json.load(open(root/'manifest.json'))};grid={};spacing=layout['spacing_m']
for t in layout['tiles']:
 e=manifest[t['name']];bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(root/e['file']),use_image_search=False);o=next(o for o in bpy.context.scene.objects if o.type=='MESH');pivot=Vector(e['pivot_game_m'])
 pts={}
 for v in o.data.vertices:
  p=o.matrix_world@v.co+pivot;key=(round(p.x/spacing),round(p.y/spacing))
  assert abs(p.x-spacing*key[0])<.001 and abs(p.y-spacing*key[1])<.001
  if key in pts:assert abs(pts[key]-p.z)<.0005
  pts[key]=p.z
 x0,y0,x1,y1=t['grid_bounds'];assert len(pts)==(x1-x0+1)*(y1-y0+1),(t['name'],len(pts))
 for key,z in pts.items():grid.setdefault(key,[]).append(z)
assert len(grid)==layout['nx']*layout['ny'],(len(grid),layout)
dup=[v for v in grid.values() if len(v)>1];assert dup
mx=max(max(v)-min(v) for v in dup);assert mx<.002,mx
rec=dict(tiles=len(layout['tiles']),actual_unique_grid_vertices=len(grid),actual_shared_boundary_vertices=len(dup),maximum_reimported_vertical_seam_m=mx,status='actual reimported terrain geometry seam check; not UE runtime')
(root/'terrain_seam_verification.json').write_text(json.dumps(rec,indent=2)+'\n');print(rec)
