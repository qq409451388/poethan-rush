"""Section drawings for the Zhongjie plots. Distances are local metres.
Front is -Y. Each lease has a shop plan and an independent upper structure.
"""
from math import pi, cos, sin, ceil, hypot
from model import Part
from frontage import arcade, gallery, blade, drains, oriel, arch
from shops import stock

# Clear widths vary with tenant, recessed entrances are full-height openings.
LEASES={
    2: ('bindery','Brick','Iron',[-9.5,-5,-1.55,1.55,5,9.5],2),
    3: ('silk','BlueBrick','Elm',[-10.5,-6.3,-2.1,2.1,6.3,10.5],2),
    4: ('studio','Lime','Jade',[-15,-9,-3,2,10.5,15],1),
    9: ('mall','Stone','Bronze',[-17.5,-11,-5.4,2,6.2,12,17.5],3),
    13:('reading','Cast','Iron',[-14.5,-9,-3,1,8,14.5],2),
    14:('time','Stone','Bronze',[-12,-7.8,-4.3,.2,3,7.4,12],3)
}


def pane(g,x,y,z,w,h,mat='Glass'):
    a,c=x-w/2,x+w/2
    g.face(mat,[(a,y,z),(c,y,z),(c,y,z+h),(a,y,z+h)])


def lobby(p,g,num):
    shop,stone,frame,grid,entry=LEASES[num]
    b=p.box
    w=grid[-1]*2
    b('Stone',0,3,.04,w,6,.08)
    b('Lime',0,5.49,1.91,w,.27,3.82)
    b('Lime',0,2.82,3.79,w,5.78,.18)
    b(stone,0,2.79,4.13,w,6.02,.5)
    for d in [-1,1]:
        b(stone,d*(w/2-.116),2.72,1.85,.232,5.44,3.7)
    for i,a in enumerate(grid):
        b(stone,a,.17,1.86,.37,.63,3.72)
        b('Stone',a,.13,.24,.49,.77,.48)
        b(frame,a,.12,3.53,.46,.71,.14)
        if not i:continue
        x=(a+grid[i-1])/2
        span=a-grid[i-1]
        door=i-1==entry
        y=1.024 if door else .052
        if door:
            b('Stone',x,.5,.045,span-.37,1,.09)
            for d in [-1,1]:
                b(frame,x+d*(span/2-.223),.54,1.83,.079,1.07,3.66)
                b(frame,x+d*.946,y,1.22,.065,.13,2.39)
                b(frame,x+d*.04,y,1.22,.04,.088,2.39)
                p.pipe('Bronze',(x+d*.143,y-.126,.76),(x+d*.143,y-.126,1.58),.023)
                for z in [.82,1.52]:p.pipe('Bronze',(x+d*.143,y-.126,z),(x+d*.143,y,z),.017)
            b(frame,x,y,2.43,span-.38,.14,.087)
            pane(g,x,y,.095,span-.39,3.59)
            # Reception desk and doorway to back of house.
            b('Oak',x-.51,3.7,.57,1.74,.82,.99)
            b('Stone',x-.51,3.7,1.086,1.83,.91,.063)
            b(frame,x+.76,5.325,1.21,1.14,.071,2.28)
        else:
            stock(p,g,shop,x,span,i-1)
            b('Stone',x,y,.191,span-.36,.42,.38)
            b(frame,x,y,.395,span-.36,.49,.062)
            pane(g,x,y,.402,span-.36,3.28)
            n=ceil(span/2.24)
            for j in range(1,n):b(frame,x+span*(j/n-.5),y,2,.056,.14,3.26)
            # Safety manifestation in etched strips, inset above the glazing bead.
            for z in [1.07,1.117]:b('Canvas',x,y-.007,z,span-.45,.006,.013)
        b(frame,x,y,2.94,span-.37,.15,.094)
        if num in (2,3,14):
            for j in range(1,int(span/.29)):
                b(frame,a-.187-(span-.374)*j/int(span/.29),y,3.32,.027,.059,.67)
        # Continuous light shelf with concealed strip under reflector.
        b(frame,x,1.8,3.645,span-.64,.266,.098)
        b('Opal',x,1.8,3.588,span-.83,.177,.021)


def rooms(p,g,left,right,y,z,h,openings,wall,metal,sill=.82,head=.56):
    """Bearing piers between punched windows. Sills, reveals and an occupied room."""
    b=p.box
    end=z+h
    w=right-left
    x=(left+right)/2
    depth=7.2-y
    b(wall,x,y+.194,z+sill*.5,w,.388,sill)
    b(wall,x,y+.194,end-head*.5,w,.388,head)
    b('Oak',x,y+depth/2,z+.07,w,depth,.14)
    b('Cast',x,y+depth/2,end-.085,w,depth,.17)
    b('Lime',x,7.07,z+h/2,w,.26,h)
    for a in [left+.101,right-.101]:b(wall,a,3.6+y*.5,z+h*.5,.202,depth,h)
    span=h-sill-head
    bottom=z+sill
    prev=left
    for i,(a,c,n) in enumerate(openings):
        assert prev<a<c<right,(prev,a,c,right)
        mid=(a+c)*.5
        b(wall,(a+prev)/2,y+.194,bottom+span/2,a-prev,.388,span)
        prev=c
        b('Stone',mid,y+.071,bottom-.068,c-a+.28,.564,.136)
        b(metal,mid,y+.106,end-head+.018,c-a+.107,.253,.045)
        for j in range(n+1):b(metal,a+j*(c-a)/n,y+.184,bottom+span*.5,.062,.139,span)
        for v in [.018,span*.723,span-.019]:b(metal,mid,y+.181,bottom+v,c-a,.125,.043)
        pane(g,mid,y+.23,bottom,c-a,span,'Smoke')
        b('Lime',a-.14,y+2.98,z+h*.5,.092,5.7,h)
        # Stacked curtains at the jambs, venetians over office desks.
        state=(int(a*3+z)+i)%5
        if state in (1,4):
            for j in range(int(span*(.41 if state==1 else .84)/.088)):
                u=end-head-.086*(j+1)
                p.face('Canvas',[(a,y+.46,u),(c,y+.46,u),(c,y+.54,u+.051),(a,y+.54,u+.051)])
        elif state==2:
            for j in range(13):
                b('Canvas',a+.036+j*.065,y+.57+.035*sin(j*3.5),bottom+span*.5,.077,.064,span)
        else:
            b('Oak',mid,y+1.17,bottom-.1,c-a,.584,.09)
            b('Elm',mid,y+1.31,bottom+.19,.48,.118,.51)
            if state==0:b('Pendant',mid,y+2.66,end-.22,1.12,.18,.064)
    b(wall,(prev+right)/2,y+.194,bottom+span/2,right-prev,.388,span)
    b('Stone',x,y+.012,end-.085,w+.1,.38,.17)


def shed(p,x0,x1,y,z,rise,wall):
    peak=(x0+x1)/2
    tri=[(x0,y,z),(x1,y,z),(peak,y,z+rise)]
    p.face(wall,tri)
    p.face(wall,[(x,7.2,h) for x,_,h in reversed(tri)])
    for a,b in zip([x0,peak],[peak,x1]):
        za=z+(rise if a==peak else 0)
        zb=z+(rise if b==peak else 0)
        p.face('Tile',[(a,y-.38,za),(b,y-.38,zb),(b,7.38,zb),(a,7.38,za)])
        p.face('Elm',[(a,y,za-.06),(b,y,zb-.06),(b,y-.38,zb-.06),(a,y-.38,za-.06)])
        p.pipe('Steel',(a,y-.38,za),(b,y-.38,zb),.112)
        for j in range(13):
            u=j/13
            p.pipe('Iron',(a+u*(b-a),y-.38,za+u*(zb-za)),(a+u*(b-a),7.38,za+u*(zb-za)),.024)


def services(p,x,y,z,edge,h):
    # Air conditioner supported on triangular brackets. Route insulated pair
    # to a wall penetration. Condensate branches to the outside drain.
    b=p.box
    for d in [-.33,.33]:
        b('Steel',x+d,y-.293,z-.042,.055,.62,.062)
        p.pipe('Steel',(x+d,y,z-.404),(x+d,y-.47,z-.058),.029)
    b('Lime',x,y-.293,z+.31,.95,.413,.62)
    p.pipe('Iron',(x-.128,y-.501,z+.31),(x-.128,y-.519,z+.31),.26,n=32)
    for j in range(-9,10):
        b('Steel',x-.128,y-.526,z+.31+j*.026,2*(.26**2-(j*.026)**2)**.5,.016,.009)
    for k in range(4):b('Steel',x+.301+.03*k,y-.502,z+.31,.011,.012,.52)
    for offset in [0,.051]:
        path=[(x+.46,y-.28,z+.24+offset),(x+.57,y-.26,z+.21+offset),
              (x+.636,y-.123,z+.096+offset),(x+.636,y-.048,z-.23+offset),(x+.636,y+.05,z-.23+offset)]
        for a,c in zip(path,path[1:]):p.pipe('Canvas',a,c,.021)
    p.pipe('Steel',(x-.42,y-.19,z),(edge,y-.153,z-.28),.019)
    p.pipe('Iron',(edge,y-.153,.14),(edge,y-.153,h),.064)
    for k in range(1,int(h),2):b('Steel',edge,y-.098,k,.16,.213,.047)
    b('Iron',edge,y-.14,.013,.36,.31,.026)


def canopy(p,g,x,y,w,depth,material):
    # Bracketed pitched glass with a continuous gutter.
    count=ceil(w/1.52)
    for j in range(count+1):
        a=x+w*(j/count-.5)
        p.pipe(material,(a,y,3.68),(a,y-depth,3.24),.044)
        if j%2==0:p.pipe('Steel',(a,y,4.27),(a,y-depth+.12,3.27),.018)
        if j:
            g.face('Glass',[(a-w/count,y-depth,3.24),(a,y-depth,3.24),(a,y,3.68),(a-w/count,y,3.68)])
    p.box(material,x,y-depth,3.24,w+.13,.132,.137)


def ribbon(p,g,points,base,h,frame,solid):
    """Follow the actual slab outline, including returns and splayed corners."""
    p.profile('Stone',points,base,base+.17)
    p.profile('Cast',points,base+h-.21,base+h)
    for (x,y),(u,v) in zip(points,points[1:]):
        length=hypot(x-u,y-v)
        n=ceil(length/1.95)
        def at(f,z):return (x+f*(u-x),y+f*(v-y),base+z)
        for i in range(n):
            s,t=i/n,(i+1)/n
            p.pipe(frame,at(s,.13),at(s,h-.15),.054,n=8)
            g.face('Smoke',[at(s,.79),at(t,.79),at(t,h-.21),at(s,h-.21)])
        for z in [.22,.72,h-.21]:p.pipe(frame,at(0,z),at(1,z),.066)
        p.face(solid,[at(0,.17),at(1,.17),at(1,.77),at(0,.77)])
    left,back=points[0]
    right,other=points[-1]
    assert back==other and left<right
    p.box('Lime',(left+right)/2,back-.08,base+h/2,right-left,.16,h)
    for a,b in zip(points,points[1:]):
        if a[1]>5 or b[1]>5:continue
        if abs(a[0]-b[0])>2.7:
            p.box('Oak',(a[0]+b[0])/2,2.71,base+h-.35,abs(a[0]-b[0])*.72,.29,.17)
            if (int(base)+int(a[0]))%3:
                p.box('Pendant',(a[0]+b[0])/2,2.71,base+h-.454,abs(a[0]-b[0])*.42,.18,.048)


def printworks(p,g,label,sign):
    arcade(p,19,5,2)
    # Two-storey reading room over the arcade and a narrower attic.
    rooms(p,g,-9.5,9.5,0,4.38,4.74,
          [(-8.4,-6.4,2),(-5.9,-3.8,2),(-2.78,2.78,5),(3.8,5.9,2),(6.4,8.4,2)],'Brick','Iron',.87,1.08)
    for x in (-7.4,-4.85,4.85,7.4):
        arch(p,x,-.16,8.04,1.025,.48,.24,'Stone','Lime')
    oriel(p,g,0,4.81,2.69,3.31,'Jade')
    rooms(p,g,-7.6,7.6,.48,9.12,2.96,[(-6.9,-4.1,3),(-2.68,2.68,4),(4.1,6.9,3)],'Brick','Oak',.61,.47)
    shed(p,-3,3,.12,12.08,1.77,'Brick')
    for x in [-8.66,8.66]:
        p.box('Brick',x,2.83,10.96,.81,.88,4.13)
        p.box('Stone',x,2.83,12.98,1.01,1.08,.22)
    blade(p,sign,label,6.13,7.16,'Jade',.72)
    sign(p,label,0,-1.86,4.13,.63,'Iron')
    drains(p,-9.14,9.12)
    # Service return visible from the crossing. Paired vents under the
    # attic stair and a downpipe terminating at the yard grate.
    for z in [2.65,6.7]:
        for y in [1.27,2.54]:
            p.box('Stone',9.53,y,z,.19,1.02,1.59)
            p.box('Iron',9.64,y,z,.07,.87,1.39)
            for k in range(12):p.box('Steel',9.701,y,z-.61+.109*k,.086,.8,.043)
    p.pipe('Iron',(9.67,3.52,.12),(9.67,3.52,9.21),.077,n=16)
    for z in [1,3,5,7,9]:p.box('Steel',9.61,3.52,z,.23,.17,.036)
    p.box('Iron',9.67,3.52,.016,.31,.38,.032)


def drapery(p,g,label,sign):
    gallery(p,21,5,False)
    rooms(p,g,-10.5,10.5,.32,4.38,4.08,
          [(-9.75,-6.93,6),(-5.7,-2.56,6),(-1.85,1.85,4),(2.56,5.7,6),(6.93,9.75,6)],'BlueBrick','Elm',.44,.57)
    # Upturned ridge and hip ends. The loggia eaves below meet the roof deck.
    ridge=[(-8.1,3.4,10.78),(0,3.4,10.47),(8.1,3.4,10.78)]
    for d in [-1,1]:
        for k in range(2):
            a,b=ridge[k:k+2]
            def verge(i):return (10.67*(i-1),3.4+d*3.88,8.49+.37*abs(i-1))
            face=[verge(k),verge(k+1),b,a]
            p.face('Tile',face if d<0 else face[::-1])
            p.pipe('Tile',verge(k),verge(k+1),.124)
            p.pipe('Tile',a,b,.16)
        x=d*10.67
        a,b=(x,-.48,8.86),(x,7.28,8.86)
        c=ridge[d+1]
        p.face('Tile',[a,b,c] if d>0 else [b,a,c])
        for t in (a,b):p.pipe('Tile',t,c,.147)
    sign(p,label,0,-2.49,4.21,.74,'Elm')
    blade(p,sign,label[-2:],-6.31,6.03,'Wine',.59)
    # Draped sample banner attached to the outer gallery rail.
    for j in range(24):
        def hem(i,z):return (-.84+i*.071,-1.69+.047*cos(i*pi/4),z+.047*sin(i*pi/4))
        p.face('Jade' if 1<j<22 else 'Canvas',[hem(j,2.19),hem(j+1,2.19),hem(j+1,5.54),hem(j,5.54)])


def studio(p,g,label,sign):
    # North-light atelier, deep double-height steel windows, side stair.
    for a,c in [(-15,-6),(-6,2),(2,10.5)]:
        rooms(p,g,a,c,.26,4.38,6.19,[(a+.67,c-.67,6)],'BlueBrick','Jade',.73,.65)
        shed(p,a,c,.26,10.57,2.04,'BlueBrick')
        for dx in [a+.36,c-.36]:p.box('Cast',dx,-.13,7.59,.39,.61,6.66)
    for i in range(3):
        rooms(p,g,10.5,15,0,4.38+i*3.78,3.78,[(11.49,12.69,1)],'Lime','Steel',.34,.34)
    p.box('Steel',12.75,3.5,15.85,4.83,7.68,.28)
    services(p,13.59,0,8.52,14.64,15.84)
    canopy(p,g,-8.88,0,6.21,2.73,'Iron')
    sign(p,label,-1.8,-.36,4.05,.86,'Jade')
    blade(p,sign,label,10.84,8.96,'Iron',.79)


def library(p,g,label,sign):
    # A former depot adapted to a reading hall. Double-height stair at one
    # end, suspended mezzanine with a terrace towards the theatre.
    rooms(p,g,-14.5,-9,0,4.38,10.5,[(-13.9,-10.7,3)],'BlueBrick','Steel',.46,1.3)
    for k in range(40):
        t=k%20
        p.box('Oak',-12.38+(t if k<20 else 19-t)*.147,1.05+1.35*(k//20),4.5+k*.174,.18,1.32,.11)
    for z in (4.38,8.13):
        ribbon(p,g,[(-9,7.2),(-9,0),(-5,-1.17),(3,-1.17),(8,.6),(14.5,.6),(14.5,7.2)],z,3.75,'Iron','Cast')
    for x in [-6.33,1.48,6.31,11.71]:
        p.pipe('Cast',(x,1.34,4.38),(x,1.34,11.88),.199,n=20)
        shelving_width=3.74 if x<0 else 2.81
        for i in range(2):
            z=4.38+i*3.75
            p.box('Elm',x,2.42,z+1.5,shelving_width,.57,2.96)
            for j in range(7):p.box('Oak',x,2.11,z+.36+j*.38,shelving_width,.37,.054)
    rooms(p,g,-9,3,2.04,11.88,3.41,[(-8,-3,4),(-2,2,3)],'Cast','Iron')
    for j in range(22):
        x=3.19+j*.534
        p.pipe('Iron',(x,.84,11.88),(x,.84,12.91),.023)
    p.pipe('Steel',(3,.84,12.91),(14.5,.84,12.91),.045)
    blade(p,sign,label,-10.06,8.33,'Wine',.86)
    canopy(p,g,-1,0,7.14,2.61,'Iron')
    sign(p,label,-1,-.31,4.01,.68,'Iron')
    services(p,13.16,.6,8.97,14.31,11.88)


def horology(p,g,label,sign):
    # Round-ended streamline corner with contrasting, set-back clock turret.
    for k in range(2):
        pts=[(-12,7.2)]+[(-8.1-3.9*cos(j*pi/24),3.11-3.9*sin(j*pi/24)) for j in range(13)]
        pts.extend([(-3,-.79),(-3,7.2)])
        ribbon(p,g,pts,4.38+3.45*k,3.45,'Bronze','Jade')
        rooms(p,g,-3,12,.46,4.38+k*3.45,3.45,[(-2.38,-.7,1),(.13,5.91,4),(8,11,2)],'Lime','Jade')
    rooms(p,g,-8.5,-3,1.18,11.28,3.22,[(-7.68,-4.02,4)],'Lime','Bronze')
    p.box('Jade',-5.75,4.11,14.62,5.98,6.64,.29)
    for a in [-2.66,-2.35,-2.04]:p.box('Stone',a,-.09,8.63,.184,1.17,8.93)
    # Projecting regulator suspended on the corner.
    x=-7.98
    for z in [6.45,7.94]:p.pipe('Iron',(x,-.66,z),(x,-2.01,z),.054)
    p.pipe('Bronze',(x-.16,-1.82,7.19),(x+.16,-1.82,7.19),.883,n=48)
    p.pipe('Clock',(x-.171,-1.82,7.19),(x+.171,-1.82,7.19),.782,n=48)
    for j in range(12):
        def hand(t):return (x-.19,-1.82+t*sin(j*pi/6),7.19+t*cos(j*pi/6))
        p.pipe('Iron',hand(.62),hand(.741),.026)
    for u,v in ((-.34,.27),(.48,.42)):p.pipe('Iron',(x-.201,-1.82,7.19),(x-.201,-1.82+u,7.19+v),.036)
    sign(p,label,1.52,-.29,4.08,.69,'Iron')
    canopy(p,g,1.57,0,5.5,2.14,'Bronze')
    services(p,7.06,.46,5.19,6.53,11.28)


def emporium(p,g,label,sign):
    # Atrium rounds the approach. Two terraces step down towards the alley.
    for j in range(4):
        start=j*1.78
        outline=[(-17.5+start,7.2),(-17.5+start,1.47),(-12+start,.17),(-4,-.41),(6,-.41)]
        outline.extend([(11+6.5*sin(k*pi/36),6.09-6.5*cos(k*pi/36)) for k in range(19)])
        outline.append((17.5,7.2))
        z=4.38+3.87*j
        ribbon(p,g,outline,z,3.87,'Steel','Stone')
        for a in [-11,-4,3,9,14]:
            p.pipe('Stone',(a,3.42,z),(a,3.42,z+3.87),.241,n=20)
        for a in (3.1,8.4,12.3):
            p.box('Elm',a,4.79,z+1.48,2.8,.43,2.79)
            for k in range(4):
                p.box('Oak',a,4.51,z+.56+k*.55,2.83,.42,.054)
                for t in range(5):
                    p.box(('Canvas','Wine','Jade')[(j+t+k)%3],a+t*.475-.96,4.42,z+.78+k*.55,.395,.365,.373)
        for k in range(18):
            p.box('Steel',-6.3+.309*k,2.02,z+.22+k*.204,.323,1.36,.126)
        for y in [1.36,2.68]:
            p.pipe('Iron',(-6.3,y,z+1.05),(-1,y,z+4.56),.048)
    rooms(p,g,-6,9,2.4,19.86,3.72,[(-4.6,3,6),(4,7,2)],'Stone','Iron')
    canopy(p,g,4.11,0,12.4,3.44,'Steel')
    sign(p,label,4.11,-.52,4.08,.86,'Iron')
    blade(p,sign,label,10.94,9.11,'Jade',.98)


def build(num,label,sign):
    p,g=Part(),Part()
    lobby(p,g,num)
    design={2:printworks,3:drapery,4:studio,9:emporium,13:library,14:horology}
    design[num](p,g,label,sign)
    p.tex=[(u+num*.794,v) for u,v in p.tex]
    p.write('SM_Block'+str(num))
    g.write('SM_Pane'+str(num))
