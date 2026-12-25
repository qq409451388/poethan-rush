"""Triage the raw overlap report from street and upper oblique directions.

Run with the same Blender that made seams.json. Never reclassify the source
tool's pass flag. A blocked sample is not a proof for an entire triangle.
"""
import bpy
import json
import sys
from collections import Counter
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path

folder=Path(sys.argv[1])
bpy.ops.wm.open_mainfile(filepath=str(next(folder.glob('*.blend')).resolve()),load_ui=False,use_scripts=False)
points=[]
faces=[]
for obj in bpy.context.scene.objects:
    if obj.type!='MESH':continue
    base=len(points)
    points.extend(obj.matrix_world@v.co for v in obj.data.vertices)
    # Keep triangle ids but exclude glazing as a blocker in the second tree.
    for tri in obj.data.loop_triangles:
        faces.append(([base+i for i in tri.vertices],obj.name.startswith('SM_Pane')))
tree=BVHTree.FromPolygons(points,[f for f,pane in faces if not pane],all_triangles=True)
data=json.loads((folder/'seams.json').read_text())
counts=Counter()
def area(subject,cutter,normal):
    # Same winding; clip the subject to three half-planes in the tangent plane.
    for a,b in zip(cutter[-1:]+cutter[:-1],cutter):
        axis=normal.cross(b-a).normalized()
        out=[]
        for start,end in zip(subject[-1:]+subject[:-1],subject):
            u,v=((p-a).dot(axis) for p in (start,end))
            if (u<0)!=(v<0):out.append(start.lerp(end,u/(u-v)))
            if v>=0:out.append(end)
        subject=out
    return .5e6*sum(abs(normal.dot((a-subject[0]).cross(b-subject[0])))
                    for a,b in zip(subject[1:],subject[2:]))

for hit in data['hits']:
    q=Vector(hit['at'])
    a,b,c=[points[v] for v in faces[hit['tri'][0]][0]]
    normal=(b-a).cross(c-a).normalized()
    other=[points[v] for v in faces[hit['tri'][1]][0]]
    hit['projectedAreaMM2']=round(area([a,b,c],other,normal),4)
    eyes=[Vector((x,-y,z)) for x in (-23,-8,0,8,23) for y,z in ((7,1.8),(20,2.25),(31,5.4))]
    facing=[eye for eye in eyes if normal.dot(eye-q)>0]
    # Stop just before the two skins. Do not occlude a sample with itself.
    clear=sum(tree.ray_cast(eye,(q-eye).normalized(),(q-eye).length-.0011)[0] is None for eye in facing)
    category='visible' if clear else 'occluded' if facing else 'backface'
    hit.update(visibleFrom=clear,classification=category)
    counts[category+' '+hit['kind']]+=1
report=dict(counts=counts,samples=data['hits'])
with (folder/'visibility.json').open('x') as f:json.dump(report,f,indent=2)
print(folder,counts)
