"""Second-floor Haixing podium wall punching. Replace flat panels with true recessed window apertures.
Only exact existing source wall components are removed; no silhouette or local pivot change."""
import bpy,sys,bmesh,json
from pathlib import Path
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]);sys.path.insert(0,str(Path(__file__).resolve().parent));from mesh_utils import Batch
s=bpy.context.scene;c=bpy.data.collections['ZGC_HAIDIAN_HAIXING_V8_STUDY'];M=bpy.data.materials
wall=next(o for o in c.objects if o.name=='ZGC_HAIDIAN_HAIXING_STUDY_V6_Sandstone')
glass=next(o for o in c.objects if o.name=='ZGC_HAIDIAN_HAIXING_STUDY_V6_CurtainBlue')
fin=next(o for o in c.objects if o.name=='ZGC_HAIDIAN_HAIXING_STUDY_V6_SilverPanel')
def groups(me):
 edges=[[] for v in me.vertices]
 for e in me.edges:a,b=e.vertices;edges[a].append(b);edges[b].append(a)
 seen=set()
 for i in range(len(edges)):
  if i in seen:continue
  st=[i];seen.add(i);g=[]
  while st:
   j=st.pop();g.append(j)
   for k in edges[j]:
    if k not in seen:seen.add(k);st.append(k)
  yield g
def bb(me,g):return Vector(tuple(min(me.vertices[i].co[j] for i in g) for j in range(3))),Vector(tuple(max(me.vertices[i].co[j] for i in g) for j in range(3)))
panel=[];delete=set();B=Batch('ZGC_HAIDIAN_HAIXING_V8_RecessedPodium')
for g in groups(wall.data):
 lo,hi=bb(wall.data,g);d=hi-lo;center=(lo+hi)/2
 if abs(d.x-3.98)<.005 and abs(d.y-.40)<.005 and abs(d.z-3.45)<.005 and abs(abs(center.y)-19)<.005 and 3.8<center.z<14.2:
  delete.update(g);panel.append(list(center));x,y,z=center;sg=1 if y>0 else -1;wh=3.98;ww=3.23;hh=1.75;H=3.45;h0=(H-hh)/2;w0=(wh-ww)/2
  # genuine separate aperture jambs, lintels/sill, source texture UV retained through Batch.
  for ss in (-1,1):
   B.box('V6_Sandstone',x,y,z+ss*(hh+h0)/2,wh,.40,h0)
   B.box('V6_Sandstone',x+ss*(ww+w0)/2,y,z,w0,.40,hh)
   B.box('V6_SilverPanel',x+ss*(ww/2-.04),y-sg*.07,z,.08,.16,hh)
   B.box('V6_SilverPanel',x,y-sg*.07,z+ss*(hh/2-.04),ww,.16,.08)
  B.box('V6_Sandstone',x,y+sg*.12,z-hh/2-.035,ww+.17,.50,.095)
assert len(panel)==144,(len(panel),len(delete));b=bmesh.new();b.from_mesh(wall.data);b.verts.ensure_lookup_table();b.verts.index_update();bmesh.ops.delete(b,geom=[v for v in b.verts if v.index in delete],context='VERTS');b.to_mesh(wall.data);b.free();wall.data.update()
movedglass=0
for g in groups(glass.data):
 lo,hi=bb(glass.data,g);d=hi-lo;center=(lo+hi)/2
 if abs(d.x-3.23)<.01 and abs(d.y-.12)<.01 and abs(d.z-1.75)<.01 and abs(abs(center.y)-19.24)<.01 and 3.8<center.z<14.2:
  delta=(-.46 if center.y>0 else .46)
  for i in g:glass.data.vertices[i].co.y+=delta
  movedglass+=1
assert movedglass==144,movedglass;glass.data.update()
movedfin=0
for g in groups(fin.data):
 lo,hi=bb(fin.data,g);d=hi-lo;center=(lo+hi)/2
 if abs(d.x-.063)<.01 and abs(d.y-.12)<.01 and abs(d.z-1.74)<.02 and abs(abs(center.y)-19.35)<.01 and 3.8<center.z<14.2:
  for i in g:fin.data.vertices[i].co.y+=(-.43 if center.y>0 else .43)
  movedfin+=1
fin.data.update();assert movedfin==144,movedfin
B.finish(coll=c)
for o in c.objects:o['asset_group']=c.name
rec=json.loads((O/'adjacent_v8_geometry_receipt.json').read_text());e=next(x for x in rec if x['asset']==c.name)
e['recessed_upper_podium_panels']=len(panel);e['recessed_glass_units']=movedglass;e['moved_center_mullions']=movedfin;e['recess_depth_m']=.36
e['actual_triangles']=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in c.objects if o.type=='MESH')
vs=[o.matrix_world@v.co for o in c.objects if o.type=='MESH' for v in o.data.vertices];after=[[min(v[i] for v in vs) for i in range(3)],[max(v[i] for v in vs) for i in range(3)]]
assert after==e['refined_bounds_m'],(after,e['refined_bounds_m'])
(O/'adjacent_v8_geometry_receipt.json').write_text(json.dumps(rec,indent=2)+'\n');print('RECESSED',len(panel),movedglass,movedfin,e['actual_triangles'],flush=True)
cam=bpy.data.objects['V8_HeroReview'];s.camera=cam
for a in ('ZGC_HAIDIAN_HAIXING_V8_STUDY','ZGC_SUZHOU_CHANGYUAN_V8_STUDY'):bpy.data.collections[a].hide_render=(a!=c.name);bpy.data.collections[a].hide_viewport=(a!=c.name)
for n,loc,target,lens in [('whole',(-102,-175,67),(0,0,float(after[1][2])*.49),39),('ground',(-29,-41,5.6),(-8,-17.0,2.8),36)]:
 cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens;s.render.filepath=str(O/(c.name+'_'+n+'_recessed.png'));bpy.ops.render.render(write_still=True)
for a in ('ZGC_HAIDIAN_HAIXING_V8_STUDY','ZGC_SUZHOU_CHANGYUAN_V8_STUDY'):bpy.data.collections[a].hide_render=False;bpy.data.collections[a].hide_viewport=False
bpy.ops.wm.save_as_mainfile(filepath=str(O/'ZGC_V8_Adjacent_Refined_Library_Final.blend'),compress=True)
