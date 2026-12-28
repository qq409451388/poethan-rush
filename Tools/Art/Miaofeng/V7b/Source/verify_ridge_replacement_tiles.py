"""Actual final terrain grid and independent source/replacement FBX verification.
Shared internal seams and borders adjoining unchanged V6 tile must be identical."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector
import numpy as np
A=sys.argv[sys.argv.index('--')+1:];OLD,NEW=map(Path,A);src=bpy.data.objects['MF_V6_MountainTerrain'];v=np.empty((len(src.data.vertices),3),np.float32);src.data.vertices.foreach_get('co',v.ravel());xs=np.unique(v[:,0]);ys=np.unique(v[:,1]);nx=len(xs);ny=len(ys);grid=v[:,2].reshape(ny,nx);assert nx*ny==len(v)
layout=json.loads((NEW/'terrain_tile_layout.json').read_text());selected={(t['grid_bounds'][0]//128,t['grid_bounds'][1]//128) for t in layout['tiles']}
orig={e['asset']:e for e in json.loads((OLD/'manifest.json').read_text())};man={e['asset']:e for e in json.loads((NEW/'manifest.json').read_text())}
def read(root,e):
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str((root/e['file']).resolve()),use_image_search=False);o=next(o for o in bpy.context.scene.objects if o.type=='MESH');p=Vector(e['pivot_game_m']);points={}
 for w in o.data.vertices:
  q=o.matrix_world@w.co+p;i=round((q.x-xs[0])/6);j=round((q.y-ys[0])/6)
  assert abs(q.x-xs[i])<.001 and abs(q.y-ys[j])<.001
  points[i,j]=float(q.z)
 attrs={}
 for at in o.data.color_attributes:attrs[at.name]=float(max(v.color[0] for v in at.data))
 return points,attrs
allpt={};rows=[];all_outer=[];changed=[]
for t in layout['tiles']:
 name=t['name'];e=man[name];old=name.replace('MF_V7b_Terrain_','MF_V6_Terrain_');p,attrs=read(NEW,e);before,_=read(OLD,orig[old]);assert set(p)==set(before)
 maxerr=max(abs(z-float(grid[j,i])) for (i,j),z in p.items());assert maxerr<.002
 x0,y0,x1,y1=t['grid_bounds'];tile=(x0//128,y0//128);outer=[]
 for (i,j),z in p.items():
  allpt.setdefault((i,j),[]).append(z)
  boundary=(i==x0 and x0>0 and (tile[0]-1,tile[1]) not in selected) or (i==x1 and x1<nx-1 and (tile[0]+1,tile[1]) not in selected) or (j==y0 and y0>0 and (tile[0],tile[1]-1) not in selected) or (j==y1 and y1<ny-1 and (tile[0],tile[1]+1) not in selected)
  if boundary:outer.append(abs(z-before[i,j]))
  if abs(z-before[i,j])>.0001:changed.append((i,j))
 if outer:assert max(outer)<.002,(name,max(outer))
 assert 'MF_V7_ForestShade' in attrs and 'MF_V7b_RidgeRepair' in attrs and max(attrs['MF_V7_ForestShade'],attrs['MF_V7b_RidgeRepair'])>.001
 all_outer+=outer;rows.append(dict(asset=name,replaces=old,actual_source_grid_error_m=maxerr,outer_unmodified_border_points=len(outer),max_outer_border_error_m=max(outer,default=0),source_color_mask_max=attrs))
d=[v for v in allpt.values() if len(v)>1];mx=max(max(a)-min(a) for a in d);assert mx<.002
rec=dict(tiles=rows,replacement_count=len(rows),actual_changed_unique_height_vertices=len(set(changed)),actual_shared_boundary_points=len(d),maximum_internal_seam_m=mx,outer_adjacent_original_boundary_points=len(all_outer),maximum_outer_adjacent_original_seam_m=max(all_outer,default=0),status='actual final source grid, V6 original neighboring seams, and mask reimport proof; no UE')
(NEW/'ridge_replacement_tile_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');print(rec,flush=True)
