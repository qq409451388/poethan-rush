"""Authoring-time operations on centimetre meshes. No lighting in albedo."""
from collections import defaultdict
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bmesh


def subtract(poly, cutter, normal):
    """Convex difference, carrying source UVs across new edge intersections."""
    outside = []
    for a, b in zip(cutter[-1:] + cutter[:-1], cutter):
        axis = normal.cross(b-a).normalized()
        left, right = [], []
        for prev, cur in zip(poly[-1:] + poly[:-1], poly):
            u, v = ((point[0]-a).dot(axis) for point in (prev, cur))
            if (u < 0) != (v < 0):
                edge = tuple(p.lerp(q, u/(u-v)) for p,q in zip(prev,cur))
                left.append(edge)
                right.append(edge)
            (left if v >= 0 else right).append(cur)
        if len(right) >= 3:
            outside.append(right)
        poly = left
        if len(poly) < 3:
            return None
    area = sum((b[0]-poly[0][0]).cross(c[0]-poly[0][0]).length
               for b,c in zip(poly[1:],poly[2:]))
    return outside if area > .002 else None


def trim(bm):
    """Keep first skin. Ignore butt joints, nonparallel faces and back faces."""
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    bm.faces.index_update()
    # BVH overlap can miss zero-thickness coplanar contacts. Also query
    # triangle interiors, including small trims contained by long walls.
    tree = BVHTree.FromBMesh(bm,epsilon=.002)
    cuts = defaultdict(set)
    def consider(i,j):
        if i==j:return
        if i>j:i,j=j,i
        if i in cuts.get(j,()):return
        a,b = bm.faces[i],bm.faces[j]
        if a.normal.dot(b.normal) < .999999:
            return
        if all(abs((v.co-a.verts[0].co).dot(a.normal)) < .002 for v in b.verts):
            cuts[j].add(i)
    for i,j in tree.overlap(tree):
        if i<j:consider(i,j)
    # With flush facades, projected edges can cross without a single
    # sampled vertex/centroid inside the other triangle. Sweep each planar
    # group in its two tangent axes, then clip the candidate pairs exactly.
    planes=defaultdict(list)
    for face in bm.faces:
        axis=max(range(3),key=lambda k:abs(face.normal[k]))
        if abs(face.normal[axis])>.999999:
            xyz=[v.co for v in face.verts]
            i,j=(axis+1)%3,(axis+2)%3
            key=(axis,face.normal[axis]>0,round(xyz[0][axis],2))
            planes[key].append((min(v[i] for v in xyz),max(v[i] for v in xyz),
                                min(v[j] for v in xyz),max(v[j] for v in xyz),face.index))
        center=face.calc_center_median()
        for at in [center]+[center.lerp(v.co,.6) for v in face.verts]:
            for _,_,j,_ in tree.find_nearest_range(at,.004):
                consider(face.index,j)
    for group in planes.values():
        active=[]
        for x0,x1,y0,y1,index in sorted(group):
            active=[item for item in active if item[0]>x0+.0001]
            for _,lo,hi,other in active:
                if lo<y1-.0001 and hi>y0+.0001:consider(index,other)
            active.append((x1,y0,y1,index))
    uv = bm.loops.layers.uv.active
    original = list(bm.faces)
    remove = []
    for j,indices in sorted(cuts.items()):
        f = original[j]
        pieces = [[(l.vert.co.copy(),l[uv].uv.copy()) for l in f.loops]]
        changed = False
        for i in sorted(indices):
            cutter = [v.co for v in original[i].verts]
            result = []
            for poly in pieces:
                remainder = subtract(poly,cutter,f.normal)
                changed |= remainder is not None
                result.extend([poly] if remainder is None else remainder)
            pieces = result
        if changed:
            remove.append(f)
            for poly in pieces:
                for b,c in zip(poly[1:],poly[2:]):
                    tri = (poly[0],b,c)
                    if (b[0]-tri[0][0]).cross(c[0]-tri[0][0]).length < .0002:
                        continue
                    face = bm.faces.new([bm.verts.new(v) for v,_ in tri])
                    face.material_index = f.material_index
                    for loop,(_,coords) in zip(face.loops,tri):
                        loop[uv].uv = coords
    bmesh.ops.delete(bm,geom=remove,context='FACES')
    bm.normal_update()
    # Clip slivers smaller than 0.01 mm altitude cannot carry a reliable tangent.
    bad=[f for f in bm.faces if 2*f.calc_area()<.001*max(e.calc_length() for e in f.edges)]
    bmesh.ops.delete(bm,geom=bad,context='FACES')
    print('Slivers',len(bad))
    print('Planar intersections clipped',len(remove),flush=True)


def shelter(mesh, roof=None):
    """Vertex red = vertical sky access, green = driving rain, blue = height."""
    points = [v.co.copy() for v in mesh.vertices]
    if roof is None:
        roof = BVHTree.FromPolygons(points,[p.vertices[:] for p in mesh.polygons],all_triangles=True)
    attr = mesh.color_attributes.new(name='Exposure',type='BYTE_COLOR',domain='CORNER')
    up = Vector((0,0,1))
    wind = Vector((0,.42,1))
    values = []
    clear = 0
    access = {}
    shift={'SM_PrintWalk':100,'SM_Forecourt3':-100,'SM_Forecourt4':0}.get(mesh.name)
    def paving(index):
        if index not in access:
            # Local offsets between a pavement module and its own facade.
            pos = points[index]+Vector((shift,0,1))
            hits=0
            for dx,dy in ((0,0),(-.09,0),(.09,0),(0,-.09),(0,.09)):
                hits += roof.ray_cast(pos,Vector((dx,dy,1)),4000)[0] is None
            access[index]=hits/5
        return access[index]
    for f in mesh.polygons:
        start = f.center + f.normal*.32 + up*.12
        if shift is not None:
            for index in f.vertices:
                v=paving(index)
                values.extend((v,v,0.,1.))
            clear+=paving(f.vertices[0])>.5
            continue
        sky = roof.ray_cast(start,up,4000)[0] is None
        open_front = start.y > -30 and roof.ray_cast(start,wind,4000)[0] is None
        clear += sky
        # Binary values survive the FBX colour transfer. Keep a constant
        # face response at sharp eave edges and a separate height channel.
        values.extend([float(sky),float(open_front),min(1,max(0,start.z/600)),1]*len(f.vertices))
    attr.data.foreach_set('color',values)
    print('Sky access',mesh.name,clear,len(mesh.polygons),flush=True)
    return roof
