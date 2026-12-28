"""Export actual ready local-pivot tree LOD prototype FBXs from reviewed Blender libraries.
Source LOD/Billboard contains packed CC0 albedo/normal/roughness textures; FBX uses names only."""
import bpy,sys,json,hashlib
from pathlib import Path
a=sys.argv[sys.argv.index('--')+1:];out=Path(a[0]).resolve();out.mkdir(parents=True,exist_ok=True)
groups=[c for c in bpy.data.collections if c.name.startswith('MF_V5_') and '_LOD' in c.name]
rec=[]
def padded(s):
 old=str(s).encode()+b'/';q=b'./'*(len(old)//2)+(b'/' if len(old)%2 else b'');assert len(q)==len(old);return old,q
paths=[padded(out),padded(Path(bpy.data.filepath).resolve().parent)]
for c in sorted(groups,key=lambda x:x.name):
 bpy.ops.object.select_all(action='DESELECT');obs=[o for o in c.objects if o.type=='MESH']
 assert obs
 for o in obs:
  o.hide_set(False);o.select_set(True)
  assert len(o.data.polygons)>0 and o.data.uv_layers and o.data.color_attributes
  assert all(f.area>=1e-12 for f in o.data.polygons)
 bpy.context.view_layer.objects.active=obs[0]
 f=out/(c.name+'.fbx')
 bpy.ops.export_scene.fbx(filepath=str(f),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP')
 d=f.read_bytes()
 for old,new in paths:d=d.replace(old,new)
 assert b'/workspace/' not in d;f.write_bytes(d)
 rec.append(dict(asset=c.name,file=f.name,sha256=hashlib.sha256(d).hexdigest(),objects=len(obs),triangles=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in obs),bytes=len(d),materials=sorted({m.name for o in obs for m in o.data.materials}),source_license='CC0 Poly Haven; authored game LOD derivative'))
 for o in obs:o.hide_set(True)
(out/'manifest.json').write_text(json.dumps(rec,indent=2));print('Actual exported tree FBX',len(rec),'bytes',sum(q['bytes'] for q in rec),flush=True)
