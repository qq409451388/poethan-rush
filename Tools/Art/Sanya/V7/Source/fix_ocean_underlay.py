"""Prevent the old flat distant-water plane clipping actual Ocean troughs.
Uses real evaluated near-water face extrema, not an invented water-hole.
Only the source far water mesh changes; no roads, sand, vegetation or collision.
"""
import bpy,sys,math,csv,json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from mathutils import Vector

def coords(o):
 a=np.empty((len(o.data.vertices),3),np.float32);o.data.vertices.foreach_get('co',a.ravel());return a

def repair(route,out):
 s=bpy.context.scene;r=np.array([[float(q[k]) for k in ('x_m','y_m','z_m','heading_rad')] for q in csv.DictReader(route.open())]);r[:,:3]-=r[2500,:3].copy();kd=cKDTree(r[:,:2])
 near=bpy.data.objects['SY_V5_Coast_4280_12000_SurfaceNearSea'];old=coords(near);idx=kd.query(old[:,:2])[1];dist=np.linalg.norm(old[:,:2]-r[idx,:2],axis=1)
 # Restore flat connection across outermost near-water edge as well as shore and strip joins.
 factor=np.clip((190-dist)/24,0,1)
 blend=np.clip((dist-42)/20,0,1)*np.clip((idx-4280)/50,0,1)*np.clip((12000-idx)/50,0,1)*factor
 blend=blend*blend*(3-2*blend)
 near.data.attributes['SY_V7_OceanFade'].data.foreach_set('value',np.asarray(blend,np.float32))
 near.data.update();near.update_tag();bpy.context.view_layer.update()
 dep=bpy.context.evaluated_depsgraph_get();ev=near.evaluated_get(dep);new=coords(ev)
 assert len(new)==len(old) and np.max(np.abs(new[:,2]-old[:,2]))>.01
 # The previous single world-spanning flat plane at -1.66 sat under all coastal strips.
 far=bpy.data.objects.get('SY_V5_DistantSea') or bpy.data.objects['SY_V7_DistantSeaUnderlay'];orig=coords(far);fmin=orig.min(0);fmax=orig.max(0);z0=-1.66
 step=8
 x0=max(float(fmin[0])+step,math.floor((float(new[:,0].min())-20)/step)*step);x1=min(float(fmax[0])-step,math.ceil((float(new[:,0].max())+20)/step)*step)
 y0=max(float(fmin[1])+step,math.floor((float(new[:,1].min())-20)/step)*step);y1=min(float(fmax[1])-step,math.ceil((float(new[:,1].max())+20)/step)*step)
 xs=np.arange(x0,x1+step*.1,step,dtype=np.float64);ys=np.arange(y0,y1+step*.1,step,dtype=np.float64);nx=len(xs);ny=len(ys)
 assert nx>10 and ny>10
 z=np.full((ny,nx),z0,np.float32);troughs=[]
 def block(a):
  lx,ly=int(np.floor((a[:,0].min()-x0)/step)),int(np.floor((a[:,1].min()-y0)/step))
  hx,hy=int(np.ceil((a[:,0].max()-x0)/step))+1,int(np.ceil((a[:,1].max()-y0)/step))+1
  return z[max(0,ly):min(ny,hy),max(0,lx):min(nx,hx)]
 for p in ev.data.polygons:
  a=new[np.asarray(p.vertices)];minz=float(a[:,2].min())
  if minz<=z0+.015:
   zz=block(a);assert zz.size>0;np.minimum(zz,minz-.030,out=zz);troughs.append((p.index,minz))
 assert troughs
 maxpenetration=-100.
 for p in ev.data.polygons:
  a=new[np.asarray(p.vertices)];minz=float(a[:,2].min())
  zz=block(a);assert zz.size>0
  # Grid z is bilinear or triangle interpolated between these nodes; max of all nodes
  # beneath the near face AABB is a conservative upper bound.
  maxpenetration=max(maxpenetration,float(zz.max())-minz)
 assert maxpenetration<-.0009,maxpenetration
 assert np.allclose(z[0],z0) and np.allclose(z[-1],z0) and np.allclose(z[:,0],z0) and np.allclose(z[:,-1],z0),'underlay perimeter should remain flat'
 yy,xx=np.meshgrid(ys,xs,indexing='ij');v=np.column_stack((xx.ravel(),yy.ravel(),z.ravel())).tolist()
 f=[];iy,ix=np.meshgrid(np.arange(ny-1),np.arange(nx-1),indexing='ij');i=(iy*nx+ix).ravel()
 f=np.column_stack((i,i+1,i+nx+1,i+nx)).tolist()
 # Four outer macro strips at exact original world bounds. Shared edge z is unchanged.
 for xa,xb,ya,yb in ((fmin[0],xs[0],fmin[1],fmax[1]),(xs[-1],fmax[0],fmin[1],fmax[1]),(xs[0],xs[-1],fmin[1],ys[0]),(xs[0],xs[-1],ys[-1],fmax[1])):
  q=len(v);v.extend([[float(xa),float(ya),z0],[float(xb),float(ya),z0],[float(xb),float(yb),z0],[float(xa),float(yb),z0]]);f.append([q,q+1,q+2,q+3])
 orig_mesh=far.data;oldw=orig_mesh.color_attributes.get('WaterDepth');val=np.array([tuple(a.color) for a in oldw.data]).mean(0) if oldw else np.ones(4)
 me=bpy.data.meshes.new('SY_V7_DistantSeaUnderlay');me.from_pydata(v,[],f);me.update();far.data=me;far.name='SY_V7_DistantSeaUnderlay';me.materials.append(bpy.data.materials['SY_Sea'])
 uv=me.uv_layers.new(name='UV0');vi=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',vi);va=np.asarray(v,np.float32);uv.data.foreach_set('uv',(va[vi,:2]/4).ravel())
 a=me.color_attributes.new(name='WaterDepth',type='FLOAT_COLOR',domain='POINT');a.data.foreach_set('color',np.tile(val,(len(va),1)).astype(np.float32).ravel())
 ex=me.color_attributes.new(name='Exposure',type='FLOAT_COLOR',domain='CORNER');ex.data.foreach_set('color',np.tile(np.array((1,.38,.0,1),np.float32),(len(me.loops),1)).ravel());me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),np.bool_))
 # Separate new asset collection; existing old far mesh was replaced, not stacked.
 coll=bpy.data.collections.get('SY_V7_DistantSeaUnderlay')
 if not coll:coll=bpy.data.collections.new('SY_V7_DistantSeaUnderlay');s.collection.children.link(coll)
 for q in list(far.users_collection):q.objects.unlink(far)
 coll.objects.link(far)
 far['replacement_of']='SY_V5_DistantSea';far['preview_only']=True
 if orig_mesh.users==0:bpy.data.meshes.remove(orig_mesh)
 proof=dict(actual_ocean_source=near.name,actual_ocean_points=len(new),old_flat_underlay_z=z0,actual_near_faces_requiring_underlay_lowering=len(troughs),underlay_grid_spacing_m=step,underlay_verts=len(me.vertices),underlay_faces=len(me.polygons),lowered_grid_nodes=int(np.sum(z<z0-.001)),min_underlay_z_m=float(z.min()),conservative_max_underlay_height_minus_near_face_min_z_m=maxpenetration,unchanged_grid_outer_border=True,original_world_bounds=[[float(x) for x in fmin[:2]],[float(x) for x in fmax[:2]]],shore_and_outer_edge_points=int(sum(blend<1e-6)),shore_and_outer_edge_max_offset_m=float(np.max(np.abs(new[blend<1e-6]-old[blend<1e-6]))),max_wave_offset_m=float(np.max(np.abs(new[:,2]-old[:,2]))),new_z_range=[float(new[:,2].min()),float(new[:,2].max())],scope='actual original distant sea replaced by bounded trough-clearance underlay; not additive')
 assert proof['shore_and_outer_edge_max_offset_m']<.00001
 (out/'sea_underlay_receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
 return proof
if __name__=='__main__':
 a=sys.argv[sys.argv.index('--')+1:];out=Path(a[0]).resolve();proof=repair(Path(a[1]).resolve(),out)
 geom=json.loads((out/'geometry_receipt.json').read_text());geom['ocean']['shore_and_border_points']=proof['shore_and_outer_edge_points'];geom['ocean']['shore_border_max_offset_m']=proof['shore_and_outer_edge_max_offset_m'];geom['ocean']['max_wave_offset_m']=proof['max_wave_offset_m'];geom['ocean']['new_z_range']=proof['new_z_range'];geom['ocean']['underlay_clearance']=proof;(out/'geometry_receipt.json').write_text(json.dumps(geom,indent=2)+'\n')
 bpy.ops.wm.save_as_mainfile(filepath=str(out/'Sanya_V7_Cycles_Coastal_Study.blend'),compress=True)
 print('Sea underlay verified:',proof,flush=True)
