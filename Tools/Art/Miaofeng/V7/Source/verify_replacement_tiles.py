"""Reimport original and replacement tiles. Verify full coordinate equality including shared
boundaries and actual nonzero forest mask preserved by new FBX."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:];OLD,NEW=map(Path,A);prev={e['asset']:e for e in json.loads((OLD/'manifest.json').read_text())};new={e['asset']:e for e in json.loads((NEW/'manifest.json').read_text())};rows=[];allshared={}
def read(root,e):
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str((root/e['file']).resolve()),use_image_search=False);o=next(o for o in bpy.context.scene.objects if o.type=='MESH');p=Vector(e['pivot_game_m']);d={}
 for v in o.data.vertices:
  q=o.matrix_world@v.co+p;k=(round(q.x/6),round(q.y/6));d[k]=float(q.z)
 attrs=[]
 for a in o.data.color_attributes:
  vals=[tuple(v.color) for v in a.data];attrs.append(dict(name=a.name,domain=a.domain,min_red=min(v[0] for v in vals),max_red=max(v[0] for v in vals),nonzero_red=sum(v[0]>.001 for v in vals)))
 return d,attrs
for name,e in new.items():
 orig=name.replace('MF_V7_Terrain_','MF_V6_Terrain_');assert orig in prev
 b,attrs=read(OLD,prev[orig]);a,at=read(NEW,e);assert a.keys()==b.keys();err=max(abs(a[k]-b[k]) for k in a);assert err<.002
 mask=[q for q in at if 'ForestShade' in q['name']];assert mask and max(q['max_red'] for q in mask)>.001,(name,at)
 for k,z in a.items():allshared.setdefault(k,[]).append(z)
 rows.append(dict(new=name,replaces=orig,vertices=len(a),maximum_world_vertex_z_change_m=err,actual_reimport_color_attributes=at,forest_mask=mask))
dup=[x for x in allshared.values() if len(x)>1];assert dup;mx=max(max(x)-min(x) for x in dup);assert mx<.002
rec=dict(tiles=rows,actual_shared_boundary_points=len(dup),maximum_vertical_seam_m=mx,status='actual reimported source/replacement coordinate equality and retained color mask, not UE')
(NEW/'replacement_tile_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');print('VERIFIED REPLACEMENTS',len(rows),'shared',len(dup),'max seam',mx)
