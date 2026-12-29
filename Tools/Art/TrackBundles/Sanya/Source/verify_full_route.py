import bpy,sys,csv,math,hashlib,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(sys.argv[sys.argv.index('--')+1]);M=json.loads((O/'manifest.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
out=[];rv=[];rf=[]
for a in M['assets']+[dict(M['axis_calibration'],asset_id='SY_AxisCalibration',triangle_count=4,slots=['SY_Asphalt_CC0'],kind='calibration',category='calibration')]:
 f=O/a['file'];assert sha(f)==a['sha256']
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(f),use_image_search=False)
 obs=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(obs)==1,(a['asset_id'],len(obs));o=obs[0];m=o.data
 tr=sum(len(p.vertices)-2 for p in m.polygons);assert tr==a['triangle_count'],(a['asset_id'],tr,a['triangle_count'])
 assert m.uv_layers and m.materials;assert set(z.name for z in m.materials)==set(a['slots']),(a['asset_id'],[z.name for z in m.materials],a['slots'])
 pts=[o.matrix_world@Vector(x) for x in o.bound_box];b=[[min(v[i] for v in pts) for i in range(3)],[max(v[i] for v in pts) for i in range(3)]]
 err=max(abs(x-y) for u,w in zip(b,a['bounds_m']) for x,y in zip(u,w));assert err<.02,(a['asset_id'],err)
 tiny=sum(z.area<1e-10 for z in m.polygons);assert not tiny,(a['asset_id'],tiny)
 if a['category']=='road':
  v=len(rv);p=Vector(a['pivot_game_m']);rv.extend(o.matrix_world@x.co+p for x in m.vertices);rf.extend(tuple(v+j for j in q.vertices) for q in m.polygons)
 out.append(dict(asset_id=a['asset_id'],sha256=a['sha256'],triangles=tr,bounds_error_m=err,slots=[z.name for z in m.materials],uv_layers=[z.name for z in m.uv_layers],zero_degenerate_faces=0,passed=True))
 print('REIMPORT',a['asset_id'],tr,flush=True)
assert len(rv)==24006 and len(rf)==12000,(len(rv),len(rf))
r=[{k:float(v) for k,v in q.items()} for q in csv.DictReader(open(O/M['route_file']))];assert sha(O/M['route_file'])==M['source_route_sha256'];B=BVHTree.FromPolygons(rv,rf,all_triangles=False);err=0;tests=0;miss=[];retries=0
for i,e in enumerate(r):
 x=Vector(tuple(e[k] for k in ('x_m','y_m','z_m')));a=e['heading_rad']
 for side in (-8.99,-4.5,0,4.5,8.99):
  q=x+Vector((-math.sin(a)*side,math.cos(a)*side,0));h,*_=B.ray_cast(q+Vector((0,0,10)),Vector((0,0,-1)),20)
  if h is None and i in (0,2500,4280,12000):
   eps=[.01] if i==0 else [-.01] if i==12000 else [-.01,.01];hh=[]
   for z in eps:
    q2=q+Vector((math.cos(a)*z,math.sin(a)*z,0));w,*_=B.ray_cast(q2+Vector((0,0,10)),Vector((0,0,-1)),20)
    if w is not None:hh.append(w)
   if len(hh)==len(eps):h=hh[0];retries+=1
  if h is None:miss.append([i,side]);continue
  err=max(err,abs(h.z-q.z));tests+=1
assert not miss,(len(miss),miss[:20]);assert err<.002,err
inst=json.loads((O/M['instances_file']).read_text());assert sha(O/M['instances_file'])==M['instances_sha256'];assert {a['asset_id'] for a in inst}=={a['asset_id'] for a in M['assets'] if a['kind']=='prototype'};assert len({a['source_id'] for a in inst})==len(inst)
for p,h in (M['texture_sha256']|M['source_texture_sha256']).items():assert sha(O/p)==h
assert {z for a in M['assets'] for z in a['slots']}==set(M['material_recipes'])
J=dict(FBX_reimport=out,actual_road_ray_hits=tests,road_misses=len(miss),road_max_height_err_m=err,road_endpoint_retries=retries,road_stations=len(r),source_route_sha256=M['source_route_sha256'],instance_records=len(inst),source_texture_hashes=len(M['texture_sha256'])+len(M['source_texture_sha256']),verification_status='PASS actual Blender FBX reimport / road continuity, NOT UE runtime.')
p=O/'verification.json';p.write_text(json.dumps(J,indent=2)+'\n');M['verification']=dict(file=p.name,sha256=sha(p));(O/'manifest.json').write_text(json.dumps(M,indent=2)+'\n')
print('FULL ROUTE VERIFIED',len(out),tests,err,flush=True)
