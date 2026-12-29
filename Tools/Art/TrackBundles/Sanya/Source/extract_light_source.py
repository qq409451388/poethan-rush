"""Actual original authored light transform/data, not guessed fixture locations."""
import bpy,sys,csv,json,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
O=Path(sys.argv[sys.argv.index('--')+1]);r=list(csv.DictReader((O/'sanya.csv').open()))
offset=Vector([float(r[2500][k]) for k in ('x_m','y_m','z_m')]);s=bpy.context.scene
def vec(x):return [float(v) for v in x]
out=[]
for o in s.objects:
 if o.type!='LIGHT':continue
 d=o.data;M=Matrix.Translation(offset)@o.matrix_world;loc,q,sc=M.decompose();q.normalize()
 row=dict(source_id=o.name,type=d.type,position_m=vec(loc),rotation_xyzw=[q.x,q.y,q.z,q.w],scale=vec(sc),color_linear=vec(d.color),energy=float(d.energy),hide_render=bool(o.hide_render),hide_viewport=bool(o.hide_viewport),source_data_id=d.name,local_source_custom_properties={k:str(d[k]) for k in d.keys()},object_source_custom_properties={k:str(o[k]) for k in o.keys()})
 for k in ('shadow_soft_size','spot_size','spot_blend','size','size_y','angle','spread','use_shadow'):
  if hasattr(d,k):
   val=getattr(d,k)
   if type(val) in (int,float,bool):row[k]=val
 row['is_global_directional']=d.type=='SUN'
 out.append(row)
out.sort(key=lambda a:a['source_id'])
p=O/'light_source.json';p.write_text(json.dumps(dict(source='original Sanya V7 Blender light data, no inferred lamp placements',source_scene_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),units='Blender source watts/angle radians; UE lighting units require separate physical conversion and actual nighttime review; not imported automatically',lights=out,light_count=len(out)),indent=2)+'\n')
print('LIGHTSOURCE',len(out),{k:sum(z['type']==k for z in out) for k in set(z['type'] for z in out)},flush=True)
