"""Localise QA hits in metres and separate actual intersections from near neighbours."""
import bpy, json, sys, runpy
from pathlib import Path
from mathutils.bvhtree import BVHTree
from collections import Counter

dest=Path(sys.argv[1])
qa=Path(sys.argv[2])/'blender-asset-qa/scripts/qa_check.py'
inside=runpy.run_path(str(qa))['_point_in_tri']
bpy.ops.wm.open_mainfile(filepath=str(next(dest.glob('*.blend')).resolve()),load_ui=False,use_scripts=False)
points,faces,names=[],[],[]
for obj in bpy.context.scene.objects:
    if obj.type!='MESH':continue
    base=len(points)
    points.extend(obj.matrix_world@v.co for v in obj.data.vertices)
    for tri in obj.data.loop_triangles:
        faces.append([base+i for i in tri.vertices])
        names.append(obj.name+'/'+obj.material_slots[tri.material_index].name)
tree=BVHTree.FromPolygons(points,faces,all_triangles=True)
normals=[]
for f in faces:
    a,b,c=[points[v] for v in f]
    normals.append((b-a).cross(c-a).normalized())
hits={}
for i,f in enumerate(faces):
    a,b,c=[points[v] for v in f]
    n=normals[i]
    center=(a+b+c)/3
    for p in (center,center.lerp(a,.6),center.lerp(b,.6),center.lerp(c,.6)):
        for _,_,j,_ in tree.find_nearest_range(p,.001):
            if j==i or n.dot(normals[j])<.999 or set(f).intersection(faces[j]):continue
            key=tuple(sorted((i,j)))
            if key in hits:continue
            u,v,w=[points[k] for k in faces[j]]
            delta=normals[j].dot(p-u)
            if not inside(p-normals[j]*delta,u,v,w,normals[j]):continue
            pair=':'.join(sorted([names[i],names[j]]))
            kind='coplanar' if abs(delta)<.00001 else 'near'
            hits[key]=dict(pair=pair,kind=kind,mm=round(abs(delta)*1000,5),at=list(p),tri=key)
hist=Counter(h['kind']+' '+h['pair'] for h in hits.values())
print(hist.most_common(20))
(dest/'seams.json').write_text(json.dumps(dict(counts=hist,hits=list(hits.values())),indent=2))
