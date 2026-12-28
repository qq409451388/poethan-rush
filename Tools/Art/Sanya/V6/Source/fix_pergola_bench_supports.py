"""Close-camera review found seat backrest slats not physically joined. Add actual
angled rear support members on each new pergola bench and check contact points."""
import bpy,sys,json,math,csv
from pathlib import Path
from mathutils import Vector,Matrix
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]);BASE=Path(A[1]);R=Path(A[2]);sys.path.insert(0,str(Path(__file__).resolve().parent));from mesh_utils import Batch
r=[{k:float(v) for k,v in q.items()} for q in csv.DictReader(R.open())];origin=Vector(tuple(r[2500][k] for k in ('x_m','y_m','z_m')));s=bpy.context.scene
data=json.loads((BASE/'coastal_refinement_receipt.json').read_text());B=Batch('SY_V6b_BenchBackSupports');n=0;contacts=[]
for e in data['real_pergolas']:
 st=int(e['station']);q=r[st];h=q['heading_rad'];lat=e['side_m'];pos=Vector((q['x_m']-math.sin(h)*lat,q['y_m']+math.cos(h)*lat,q['z_m']))-origin;tr=Matrix.Translation(pos)@Matrix.Rotation(h,4,'Z');deck=e['deck_z']
 def loc(x,y,z):v=tr@Vector((x,y,0));v.z=z;return v
 for center in (-2.3,2.3):
  for dx in (-.78,.78):
   x=center+dx;a=loc(x,-1.67,deck+.49);b=loc(x,-1.93,deck+1.19);B.rod('SY_DarkMetal',a,b,.047,12)
   B.rod('SY_DarkMetal',loc(x,-1.49,deck+.29),a,.038,10)
   # vertical upper rail touches each of the four back slats; actual fine bolt caps.
   for j in range(4):
    z=deck+.76+j*.13;B.rod('SY_BrushedMetal',loc(x,-1.98,z),loc(x,-1.87,z),.018,8)
   n+=1;contacts.append(dict(station_m=st,bench_center_x=center,post_side_x=dx,lower_seat_contact=list(a),upper_back_contact=list(b),member_span_m=(a-b).length))
B.finish()
receipt=dict(pergolas=len(data['real_pergolas']),backrest_supports=n,new_group='SY_V6b_BenchBackSupports',actual_contact_points=contacts,reason='isolated close image showed unsupported bench slats; actual physical metal supports added',status='real mesh, not UE')
(O/'pergola_bench_repair_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
s.camera=bpy.data.objects['SY_V6_SeasidePergola'];bpy.ops.wm.save_as_mainfile(filepath=str(O/'Sanya_V6b_Coastal_Garden_Final2.blend'),compress=True)
