"""Mingyuan. One surveyed kit, one authored corner plan, metres.
The front faces -Y. +X is the approach end. Never instance the demo facade.
"""
from math import pi, tau, sin, cos, hypot
from functools import lru_cache
import bpy
from model import Part, ROOT, scene
import bmesh


def prepare(bm):
    # Fusion of coplanar trim ends and intersecting joints in a single
    # weld produces edges with 3+ faces. Keep those shells separate.
    bm.normal_update()
    seams=[e for e in bm.edges if len(e.link_faces)>2]
    bmesh.ops.split_edges(bm,edges=seams)
    wrong=[e for e in bm.edges if e.is_manifold and not e.is_contiguous]
    if wrong:
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.normal_update()
    uv=bm.loops.layers.uv.active
    count=0
    for f in bm.faces:
        a,b,c=[loop[uv].uv for loop in f.loops]
        if abs((b-a).cross(c-a))>=1e-11:continue
        # Developed edge strips in metre units, tangent follows longest edge.
        edge=max(f.edges,key=lambda e:e.calc_length())
        origin=edge.verts[0].co
        u=(edge.verts[1].co-origin).normalized()
        v=f.normal.cross(u)
        for loop in f.loops:
            d=(loop.vert.co-origin)*.01
            loop[uv].uv=(d.dot(u),d.dot(v))
        count+=1
    print('Shop UV repairs',count,'complex joints',len(seams),'orientation',len(wrong))

from frontage import blade

KIT='modular_urban_apartments_facade'
VOLUMES='book_encyclopedia_set_01'
SHELF='wooden_bookshelf_worn'
LAMP='industrial_wall_sconce'
POT='planter_pot_clay'
INK={KIT+'_objects':'Joinery',KIT+'_trim_01':'Fascia',KIT+'_trim_02':'Cornice',
     KIT+'_plaster':'Stucco',KIT+'_glass':'Smoke',SHELF:'Walnut',POT:'Earthen',
     LAMP:'Sconce',LAMP+'_bulb':'Letter',VOLUMES+'_cover':'Folio',VOLUMES+'_paper':'Paper'}
# Measured plug positions of the original FBXs. Do not normalise separate
# wall/window meshes to their individual bounds: the origin is their joint.
def load_kit(names):
    scene.unit_settings.scale_length=1
    parts={}
    for name in names:
        src=ROOT/'Saved/Zhongjie'/(name+'_fbx.fbx')
        bpy.ops.import_scene.fbx(filepath=str(src))
        for obj in bpy.context.selected_objects:
            if obj.type=='MESH':parts[obj.name]=obj
    scene.unit_settings.scale_length=.01
    if KIT in names:assert abs(parts['wall_window_centered_large_01'].dimensions.x-3)<.001
    bpy.ops.object.select_all(action='DESELECT')
    return parts


def assembly(p,g,names):
    parts=load_kit(names)
    @lru_cache(None)
    def faces(key):
        o=parts[key]
        # The spine stitching is subpixel through the display panes. Preserve
        # the original high mesh in the source FBX and simplify the copy.
        if key.startswith(VOLUMES) or key in (LAMP,SHELF):
            mod=o.modifiers.new('Street distance','DECIMATE')
            mod.ratio=.26 if key.startswith(VOLUMES) else .51
            o=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh=o.data
        local=[tuple(o.matrix_world@v.co-o.location) for v in mesh.vertices]
        uv=mesh.uv_layers.active.data
        return [(INK[o.material_slots[f.material_index].name],[local[i] for i in f.vertices],
                 [tuple(uv[i].uv) for i in f.loop_indices]) for f in mesh.polygons]
    def fit(key,at,run=(1,0),rise=1,depth=1):
        x,y,z=at
        a,b=run
        k=depth/hypot(a,b)
        for m,xyz,uv in faces(key):
            dest=g if m=='Smoke' else p
            mapped=[(x+a*u-b*v*k,y+b*u+a*v*k,z+w*rise) for u,v,w in xyz]
            # Wall finish is a metre-based scan. Preserve all atlas UVs.
            dest.face(m,mapped,None if m=='Stucco' else uv)
    return parts,fit


def build(label,sign):
    p,g=Part(),Part()
    parts,fit=assembly(p,g,(KIT,VOLUMES,SHELF,LAMP,POT))
    upper(p,g,fit)
    retail(p,g,fit,sign,label,parts)
    # The separate street insert is anchored on the same survey datum.
    p.write('SM_Block2',prepare)
    g.write('SM_Pane2')
    pavement(Part())
    for obj in parts.values():bpy.data.objects.remove(obj,do_unlink=True)


def revolve(p,mat,x,y,profile,n=20,phase=0):
    """Turned stone/pressed metal sections. Radii follow the elevation."""
    for (r,z),(s,h) in zip(profile,profile[1:]):
        def pt(i,r,z):
            t=phase+tau*i/n
            return x+r*cos(t),y+r*sin(t),z
        for i in range(n):
            p.face(mat,[pt(i,r,z),pt(i+1,r,z),pt(i+1,s,h),pt(i,s,h)])


def balcony(p,x,z,width,bow):
    # Projecting reading balconies, splayed stone consoles and turned spindles.
    count=round(width/.195)
    def y(t):return -.24-bow*sin(pi*t)
    edge=[(x+width*(i/count-.5),y(i/count)) for i in range(count+1)]
    outline=edge+[(x+width*.5,.18),(x-width*.5,.18)]
    p.profile('Stucco',outline,z-.24,z)
    # A continuous radiused coping, with a drip groove and one tangent
    # section per baluster. No overlapping cylinder end caps at each joint.
    profile=[(-.073,.807),(.071,.807),(.078,.858),(.092,.887),
             (.092,.95),(.073,.975),(-.071,.975),(-.092,.95),
             (-.092,.89),(-.064,.871),(-.064,.856),(-.073,.85)]
    for section in (profile, [(.072*cos(t*tau/10),.12+.072*sin(t*tau/10)) for t in range(10)],
                    [(.043*cos(t*tau/10),-.18+.043*sin(t*tau/10)) for t in range(10)]):
        previous=None
        for i,(u,v) in enumerate(edge):
            slope=-pi*bow*cos(pi*i/count)/width
            norm=hypot(slope,1.)
            ring=[(u-slope*r/norm,v+r/norm,z+h) for r,h in section]
            if previous:
                for j in range(len(section)):
                    p.face('Limestone',[previous[j-1],previous[j],ring[j],ring[j-1]])
            previous=ring
    for i,(u,v) in enumerate(edge):
        if i in (0,count):
            p.box('Limestone',u,v,z+.47,.22,.24,.94)
            p.box('Stucco',u,v,z+.99,.29,.3,.106)
            p.pipe('Limestone',(u,v,z+.91),(u,.15,z+.91),.085)
        else:
            revolve(p,'Limestone',u,v,[(.07,z+.13),(.07,z+.24),(.044,z+.25),(.08,z+.4),(.078,z+.46),(.04,z+.68),(.071,z+.76),(.07,z+.88)],10)
    for u in (x-width*.32,x+width*.32):
        for i in range(11):
            t=i/10
            p.box('Stucco',u,-.1-.21*t*t,z-.86+.058*i,.22,.32+.43*t*t,.066)


def upper(p,g,fit):
    # Irregular massing. Party wall, three reading bays, a writing gallery
    # and a clipped corner looking back to the crossing. Return faces the lane.
    bays=[(-9.24,.24),(-6.51,.24),(-3.76,.24),(-.36,.24),(3.1,.24),
          (4.48,-.36),(7.14,-.36),(9.19,1.69),(9.19,4.35),(9.19,7.52)]
    for level,(z,h,panels) in enumerate([
        (4.36,3.91,['small_02','large_02','double_01','double_01','small_03','large_01','large_01','large_02','small_02']),
        (8.27,3.51,['small_03','large_03','double_02','large_02','small_03','large_03','double_03','large_03','small_03'])]):
        plan=bays+[(-9.24,7.52)]
        p.profile('Cast',[(x*.996,y+.082) for x,y in plan],z-.138,z+.027)
        for j,((x,y),(u,v),style) in enumerate(zip(bays,bays[1:],panels)):
            denom=3
            run=((u-x)/denom,(v-y)/denom)
            for prefix in ('wall_window_centered_','window_centered_'):
                fit(prefix+style,(u,v,z),run,h/3)
            fit('cornice_standard_standard_01',(u,v,z-.045),((u-x)/3,(v-y)/3))
            if level:fit('crown_standard_standard_01',(u,v,z+h-.38),((u-x)/3,(v-y)/3))
            # Deep party partitions, internal transoms and retractable shades.
            if j<6:
                p.box('Lime',x,3.265+y,z+h/2,.16,5.49,h-.028)
                if j in (0,2,5):
                    # Pleated linen curtains on a rail, drawn to one side.
                    yy=y+.51
                    p.pipe('Iron',(x+.09,yy,z+h-.21),(u-.04,yy,z+h-.21),.028)
                    span=(u-x)*(.36 if j!=5 else .16)
                    for k in range(24):
                        def fold(a,b):
                            return (x+.12+span*a/24,yy+.062*cos(a*pi/2),z+b)
                        p.face('Canvas',[fold(k,.19),fold(k+1,.19),fold(k+1,h-.207),fold(k,h-.207)])
                if (j+level)%3!=1:
                    lower=z+h*(.4 if j in (0,5) else .61)
                    p.box('Canvas' if j!=2 else 'Wine',(x+u)/2,y+.44,(lower+z+h)/2,u-x-.21,.045,z+h-lower)
                p.box('Elm',(x+u)/2,4.5,z+.93,u-x-.3,.52,1.85)
                if j in (1,3,5):
                    p.pipe('Iron',((x+u)/2,1.79,z+h),((x+u)/2,1.79,z+h-.951),.015)
                    revolve(p,'Pendant',(x+u)/2,1.79,[(.32,z+h-1.06),(.28,z+h-.96),(.013,z+h-.92)],18)
        p.box('AgedBrick',-9.27,3.88,z+h/2,.26,7.55,h)
        p.box('AgedBrick',0,7.49,z+h/2,18.47,.23,h)
        p.box('Lime',5.85,5.77,z+h/2,6.48,.26,h)
    p.profile('Tile',[(x*.997,y+.065) for x,y in plan],11.75,11.99)
    for j,(x,y) in enumerate(bays[:-1]):
        if j not in (0,1,2,4,5,6,7,8):continue
        p.box('Stucco',x,y,8.07,.35,.4,7.47)
        fit('crown_pier_pedestal_01',(x,y,11.32))
        for z in [4.52,7.95,8.29,11.124]:
            p.box('Limestone',x,y-.026,z,.476,.452,.133)
    # Segmental cast lintels on the piano nobile, struck from a common
    # springing line. Sloped lead flashing over the stone voussoirs.
    for mid,w,y in [(-7.875,1.84,.24),(-5.135,2.36,.24),(-2.06,2.93,.24),(1.37,2.93,.24),(5.81,2.39,-.36)]:
        def arc(t,r):
            return mid+(w*.5+r*.26)*sin(t),7.53+(.41+r)*cos(t)
        for i in range(13):
            a,b=(i/13-.5)*pi+.005,((i+1)/13-.5)*pi-.005
            pts=[arc(a,0),arc(b,0),arc(b,.18),arc(a,.18)]
            back=[(x,y+.04,z) for x,z in pts]
            front=[(x,y-(.306 if i==6 else .239),z) for x,z in pts]
            p.face('Limestone',front)
            for j in range(4):p.face('Stucco',[front[j-1],back[j-1],back[j],front[j]])
        for d in (-1,1):
            p.box('Limestone',mid+w*.5*d,y-.09,7.53,.29,.384,.114)
    balcony(p,-2.06,4.43,3.23,.69)
    balcony(p,1.37,4.43,3.25,.69)
    balcony(p,-5.11,8.33,2.46,.45)
    # Octagonal belvedere. The reading stair ends here, behind the parapet.
    x,y=6.14,2.59
    phase=pi/8
    revolve(p,'Limestone',x,y,[(2.74,11.86),(2.74,12.24),(2.54,12.36),(2.54,12.68)],8,phase)
    for j in range(8):
        a=phase+pi*j/4
        def at(t,r,h):return (x+r*cos(t),y+r*sin(t),h)
        u,v,_=at(a,2.37,0)
        revolve(p,'Stucco',u,v,[(.26,12.54),(.26,12.92),(.198,13),(.145,14.31),(.29,14.53),(.29,14.6)])
        g.face('Smoke',[at(a,2.24,12.64),at(a+pi/4,2.24,12.64),at(a+pi/4,2.24,14.67),at(a,2.24,14.67)])
        p.pipe('Iron',at(a+pi/8,2.07,12.6),at(a+pi/8,2.07,14.76),.046)
    revolve(p,'Limestone',x,y,[(2.54,14.5),(2.82,14.66),(2.94,14.78),(2.94,14.94)],8,phase)
    revolve(p,'Patina',x,y,[(2.97,14.91),(2.43,15.15),(2.17,15.44),(1.93,15.97),(1.48,16.32),(.68,16.61),(.14,16.7),(.035,17.45)],8,phase)
    p.box('Shadow',x,y,13.58,2.62,2.62,2.66)
    for station in (-8.,-3.1,2.8):
        p.box('Bronze',station,-.44,11.56,1.46,.113,.064)
        p.box('Letter',station,-.437,11.52,1.39,.083,.022)
        for side in (-.55,.55):
            p.box('Iron',station+side,-.153,11.6,.034,.57,.036)
    # The print hall has a lower roof and an exposed flashing away from the tower.
    for a in [-9.13,3.03]:
        p.box('Limestone',a,.42,12.14,.48,.55,.66)
    for z,r in [(12.05,.075),(12.68,.059)]:
        p.pipe('Stucco',(-9,.46,z),(3.22,.46,z),r)
    for i in range(57):
        a=-9+.214*i
        p.pipe('Iron',(a,.46,12.05),(a,.46,12.68),.017)


def sheet(p,i,x,y,z,w,h,mat,depth,border):
    # A flush inlay in a single binding. A parallel decal just 1.5 mm above
    # the mount disappeared in the UE proxy even though Cycles showed it.
    u,v=(i%6+.074)/6,(i%6+.926)/6
    lo,hi=(i//6+.025)*.5,(i//6+.975)*.5
    def quad(t,d):
        return [(x-w/2+t,y+d,z+t),(x+w/2-t,y+d,z+t),
                (x+w/2-t,y+d,z+h-t),(x-w/2+t,y+d,z+h-t)]
    inner=quad(border,0)
    outer=quad(.003,0)
    bevel=quad(0,.003)
    back=quad(0,depth)
    p.face('Print',inner,[(v,lo),(u,lo),(u,hi),(v,hi)])
    for a,b in ((inner,outer),(outer,bevel),(bevel,back)):
        for k in range(4):p.face(mat,[a[k],a[k-1],b[k-1],b[k]])
    p.face(mat,back[::-1])


def retail(p,g,fit,sign,label,parts):
    # The stone lintel turns onto the lane. Splayed returns lead into a
    # deep vestibule. Windows are shop-cut, without apartment frames.
    boundary=[(-9.24,.24),(3.10,.24),(4.48,-.36),(7.14,-.36),(9.19,1.69),(9.19,7.52),(-9.24,7.52)]
    p.profile('Limestone',boundary,0,.11)
    p.profile('Stucco',boundary,3.63,4.32)
    p.box('AgedBrick',-9.22,3.87,1.94,.32,7.4,3.88)
    p.box('AgedBrick',0,7.36,1.976,18.43,.32,3.802)
    p.box('AgedBrick',9.05,6.38,1.94,.27,2.24,3.88)
    # Four stone reveals in the projecting corner, with a swept lower drip.
    for u in (-9.04,-5.87,2.05,7.11):
        for dx in (-.125,0,.125):
            p.pipe('Limestone',(u+dx,-.148,1.12),(u+dx,-.148,3.5),.032)
    # Double doors from the commercial module, set 1.3 m behind the glass.
    for piece in ('wall_door_centered_large_01','door_centered_large_01'):
        fit(piece,(1.5,1.65,.11),rise=1.18)
    for z,y,d in [(.031,.39,.66),(.08,1.03,.72),(.111,1.5,.39)]:
        p.box('Limestone',0,y,z/2,3.02,d,z)
    for a in [-.38,.38]:p.box('Bronze',a,1.35,.12,.706,.24,.018)
    front=[(-9.11,.27),(-5.87,.27),(-2.08,.27),(-1.5,1.65)]
    corner=[(1.5,1.65),(2.08,.27),(3.1,.27),(4.48,-.32),(7.14,-.32),(9.15,1.69),(9.15,5.33)]
    for wing in [front,corner]:
        for (x,y),(u,v) in zip(wing,wing[1:]):
            run=hypot(u-x,v-y)
            dx,dy=(u-x)/run,(v-y)/run
            def at(s,z,q=0):return (x+dx*s+dy*q,y+dy*s-dx*q,z)
            def mould(m,z,h,q,d):
                poly=[at(k,0,a)[:2] for k,a in [(0,q+d),(run,q+d),(run,q),(0,q)]]
                p.profile(m,poly,z,z+h)
            for m,z,h,q,d in [('AgedBrick',.03,.397,-.19,.29),('Patina',.43,.079,-.17,.33),
                               ('WalnutRail',.516,.19,-.09,.15),('Iron',3.47,.19,0,.1),
                               ('Limestone',3.69,.33,-.21,.35),('Limestone',4.13,.17,-.05,.33)]:
                mould(m,z,h,q,d)
            for z in (.74,2.84,3.41):
                p.pipe('Bronze',at(0,z,.039),at(run,z,.039),.034)
            g.face('Display',[at(0,.66),at(run,.66),at(run,3.53),at(0,3.53)])
            # Polished 10 mm glass edges sit inside the channel. Use a single
            # reflection plane to avoid double-blending the window.
            for k in (0,run):
                # Only the outer reveals are exposed. Do not double cap a joint.
                if (k==0 and (x,y)==wing[0]) or (k==run and (u,v)==wing[-1]):
                    edge=[at(k,.66),at(k,.66,-.01),at(k,3.53,-.01),at(k,3.53)]
                    g.face('Display',edge if k else edge[::-1])
            # Back-painted transom, geometric copper fanlight lattice.
            for j in range(round(run/.42)):
                n=round(run/.42)
                a,b=j*run/n,(j+1)*run/n
                p.pipe('Patina',at(a,2.86,.04),at(a,3.44,.04),.025)
                for k in (a,b):
                    p.pipe('Bronze',at(k,3.13,.046),at((a+b)/2,3.38,.046),.014)
                    p.pipe('Bronze',at(k,3.13,.046),at((a+b)/2,2.9,.046),.014)
            if run>2.55:p.pipe('WalnutRail',at(run*.51,.59,.03),at(run*.51,3.55,.03),.041)
        for x,y in wing:
            p.box('WalnutRail',x,y,1.97,.17,.176,3.43)
            p.box('Limestone',x,y,.365,.29,.34,.706)
    for x,y in [(-8.99,.16),(-5.87,.16),(-2.05,.16),(2.05,.16),(7.11,-.36)]:
        p.box('Stucco',x,y-.08,2.03,.44,.42,4.04)
        for k in range(5):p.box('Limestone',x,y-.133,.101+k*.188,.55,.56,.184)
        for z,w,h in [(1.01,.57,.09),(3.53,.49,.09),(3.62,.61,.096),(3.71,.71,.09)]:
            p.box('Limestone',x,y-.12,z,w,w,h-.01)
        fit(LAMP,(x,y-.288,2.59))
    # Display tables and open shelving. A continuous sales floor is visible
    # through both sides of the corner. Volumes retain their original covers.
    for x,y in [(-8.13,2.08),(-6.69,2.08),(1.14,5.82),(5.63,2.76),(7.02,2.76)]:
        fit(SHELF,(x,y,.11))
        for j in (0,1,2,3):
            for i in range(5 if x<-6 or j!=1 else 3):
                a=x-.503+i*.204
                m=['Wine','WalnutRail','Parchment','Jade','Canvas'][(i+j+int(3*x))%5]
                z=.323+j*.453
                # Bound folios stored horizontally by title. Spine bands
                # and inset paper blocks avoid repeating the cover atlas.
                for b in range(3+(i+j)%3):
                    h=z+b*.054
                    p.box('Parchment',a,y-.043,h,.177,.275,.047)
                    p.box(m,a,y-.191,h,.185,.023,.044)
                    p.box(m,a,y-.044,h+.026,.187,.307,.006)
    # The west case displays a selection of regional prints. Silk
    # hangings are suspended from the track and weighted by hardwood rollers.
    for i,(a,height) in enumerate([(-5.19,1.49),(-4.36,1.73),(-3.51,1.26)]):
        for z in (2.57,2.57-height):
            p.pipe('Elm',(a-.39,1.74,z),(a+.39,1.74,z),.033)
        for x in (a-.21,a+.21):p.pipe('Bronze',(x,1.74,2.57),(a,1.74,3.58),.008)
        sheet(p,i,a,1.742,2.57-height,.697,height,'Wine' if i==1 else 'Jade',.016,.063)
    p.box('Elm',-4.31,1.02,.49,2.76,.79,.76)
    for i in range(6):
        x=-5.42+i*.232
        p.pipe('Canvas',(x,.73,.953),(x,1.32,.953),.083,n=18)
        p.pipe('Wine',(x,.98,.953),(x,1.04,.953),.088,n=18)
    for x,y,w in [(-7.44,1.04,2.53),(5.65,.58,2.31)]:
        p.box('WalnutRail',x,y,.463,w,.73,.704)
        p.box('Oak',x,y,.84,w+.13,.826,.08)
        for k in range(3):
            a=x+(k-1)*w*.315
            p.box('Bronze',a,y-.376,.515,w*.27,.012,.357)
            p.box('Elm',a,y-.389,.515,w*.26,.022,.329)
            p.pipe('Bronze',(a,y-.395,.5),(a,y-.445,.5),.034)
        for i in (range(1,21) if x<0 else range(9,21)):
            mesh=f'{VOLUMES}_book{i:02d}'
            dx=parts[mesh].location.x
            fit(mesh,(x-.92+dx,y-.22,.88),rise=1.24)
        for j in range(3):
            a=x+.01+j*.318
            for k in range(1+j):
                p.box('Parchment',a,y,.912+k*.065,.25,.35,.06)
                p.box(['Jade','Wine','Patina'][j],a,y,.945+k*.065,.264,.36,.007)
        fit(POT,(x+w*.411,y+.11,.88))
        plant(p,x+w*.411,y+.11,.993)
    # The local history bay presents three cloth-bound titles face-out,
    # supported by a stepped oak cradle with a brass retaining rail.
    p.box('Oak',4.405,.58,.475,.98,.58,.744)
    for j,(x,height) in enumerate([(4.12,.426),(4.41,.49),(4.70,.456)]):
        sheet(p,j+3,x,.472,.835,.248,height,'Elm',.095,.033)
    p.pipe('Bronze',(3.94,.454,.921),(4.88,.454,.921),.012)
    for x in (3.94,4.88):p.pipe('Bronze',(x,.454,.83),(x,.454,.921),.012)
    p.box('Elm',7.92,3.92,.56,.72,2.22,.91)
    p.box('Oak',7.92,3.92,1.066,.8,2.28,.102)
    for i in range(7):p.box('Parchment',7.88,3.53,1.137+.038*i,.38,.266,.038)
    # Light rail centres coincide with the shop lights in Zhongjie.inl.
    for x,y in [(-7.45,1.06),(-4.15,1.36),(0,2.17),(5.65,.72),(7.88,3.57)]:
        for d in (-.49,.49):p.pipe('Iron',(x+d,y,3.68),(x+d,y,3.14),.012)
        p.box('Bronze',x,y,3.13,1.37,.25,.096)
        p.box('Pendant',x,y,3.066,1.33,.223,.046)
    # A shopkeeper's folding display at the west jamb, in the dry strip
    # between the reading bench and the window. Sloped back and tray lips.
    for x in (-5.71,-4.63):
        for foot in (-1.36,-.69):
            p.pipe('Iron',(x,foot,.041),(x,-.968,1.487),.023)
            revolve(p,'Iron',x,foot,[(.039,.004),(.039,.041),(.023,.052)],12)
    for z in (.18,.765):
        y=-1.36+z*.26
        p.box('Elm',-5.17,y,z,1.17,.192,.061)
        p.box('Bronze',-5.17,y-.101,z+.051,1.17,.017,.084)
        for j in range(4):
            x=-5.57+j*.265
            sheet(p,4+j+(4 if z>.3 else 0),x,y-.054,z+.029,.234,.471,
                  'Wine' if j%2 else 'Jade',.107,.023)
    sign(p,'古书',-5.17,-.97,1.404,.169,'Jade')
    # Bowed copper canopy with soldered vertical seams, glass side panels,
    # a suspended enamel board and actual shop name in cast letters.
    for i in range(24):
        def arch(t,v):return (2.32*sin(t*pi/24),v,3.31+.47*cos(t*pi/24))
        a=i-12
        p.face('Patina',[arch(a,-1.83),arch(a+1,-1.83),arch(a+1,.52),arch(a,.52)])
        p.pipe('Bronze',arch(a,-1.83),arch(a+1,-1.83),.052)
        if i%3==0:p.pipe('Patina',arch(a,-1.83),arch(a,.52),.024)
    for x in (-2.02,2.02):
        p.pipe('Iron',(x,-.06,4.33),(x,-1.77,3.55),.037)
    for anchor in (-.46,.46):
        p.pipe('Bronze',(anchor,-1.34,3.45),(anchor,-1.34,3.77),.012)
    p.box('Pendant',0,-1.34,3.44,1.25,.154,.044)
    sign(p,label,0,-1.92,3.685,.55,'WalnutRail')
    for z in (3.32,4.05):p.box('Bronze',0,-2.012,z,2.83,.055,.032)
    blade(p,sign,label,4.71,7.33,'Wine',.746)
    # Roof drain strapped to the wall and bent into the catch basin.
    route=[(-8.77,-.16,11.62),(-8.77,-.36,11.07),(-8.77,-.36,.43),(-8.77,-.56,.17)]
    for a,b in zip(route,route[1:]):p.pipe('Patina',a,b,.068,n=14)
    for z in (1.32,3.01,5.21,7.47,9.88):p.pipe('Iron',(-8.77,-.36,z),(-8.77,.31,z),.034)
    p.box('Iron',-8.77,-.61,.028,.4,.44,.04)
    for j in range(8):p.box('Steel',-8.93+j*.045,-.61,.056,.019,.37,.017)


def plant(p,x,y,z):
    for i in range(22):
        a=i*2.4
        h=.18+.25*(i/22)
        v=.28-.19*i/22
        def leaf(t,s):
            u=t*v
            w=s*sin(pi*t)*.037
            return x+u*cos(a)-w*sin(a),y+u*sin(a)+w*cos(a),z+h*t-.13*t*t
        for j in range(6):
            p.face('Shade' if i<14 else 'Tip',[leaf(j/6,-1),leaf(j/6,1),leaf((j+1)/6,1),leaf((j+1)/6,-1)])


def pavement(p):
    # 24 metres, tangent to the existing kerb. Carriageway stays untouched.
    # Omit the original six 4 m walk modules on the south side only.
    p.box('Walk',0,9.64,-.139,24,30.72,.278)
    for k in range(24):
        x=k-12
        edge=[(-6,-.206),(-5.72,-.206),(-5.72,.01),(-5.972,.01),(-5.99,.004),(-6,-.014)]
        ends=[[(a,y,z) for y,z in edge] for a in (x+.003,x+.997)]
        a,b=ends
        p.face('Limestone',a[::-1])
        p.face('Limestone',b)
        for j in range(len(a)):
            p.face('Limestone',[a[j-1],a[j],b[j],b[j-1]])
    # Kerb-to-door precast slabs on a sand bed, with a replaced drainage strip.
    for a,b,y,d in [(-12,12,-5.71,.46),(-12,-2.67,-5.246,5.23),(-2.67,2.02,-5.246,5.23),(2.02,12,-5.246,5.23)]:
        # Split the top into physical slabs so the canopy test stops at its dripline.
        if d<1:
            p.box('Limestone',(a+b)/2,y+d*.5,.002,b-a-.005,d-.004,.004)
            continue
        nx=round((b-a)/.78)
        for i in range(nx):
            for j in range(9):
                p.box('Paving',a+(i+.5)*(b-a)/nx,y+(j+.5)*d/9,.0025,(b-a)/nx-.003,d/9-.003,.003)
    for i in range(12):
        p.box('Iron',5.09+i*.042,-5.502,.008,.019,.354,.008)
    # Slightly proud tactile pads only on the crossing approach.
    for row in range(2):
        for j in range(6):
            x,y=10.13+.299*j,-5.512+.3*row
            p.box('Bronze',x,y,.014,.292,.292,.011)
            for i in range(4):
                for k in range(4):
                    revolve(p,'Bronze',x-.102+.068*i,y-.102+.068*k,[(.017,.019),(.013,.025),(0,.025)],8)
    p.write('SM_PrintWalk')
