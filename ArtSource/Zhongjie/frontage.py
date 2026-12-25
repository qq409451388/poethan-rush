"""Street elevations in local metres. Shop glass is a separate translucent mesh.
The street is at negative Y. Water tables, balcony returns and metal flashings
are modelled in section, so they cast shadows even at the chase camera angle.
"""
from model import Part, pi, sin, cos, tau

def arch(p,x,y,z,r,rise,depth,stone,key):
    # True extrados and soffit, individually jointed voussoirs.
    for j in range(21):
        def pt(k,out):
            a=k*pi/21
            return (x+(r+out)*cos(a),z+(rise+out)*sin(a))
        t=.31 if j==10 else .218
        poly=[pt(j+.013,0),pt(j+.013,t),pt(j+.987,t),pt(j+.987,0)]
        a=[(u,y-(.052 if j==10 else 0),v) for u,v in poly]
        b=[(u,y+depth,v) for u,v in poly]
        m=key if j==10 else stone
        p.face(m,a)
        p.face(m,b[::-1])
        for k in range(4):p.face(m,[a[k-1],b[k-1],b[k],a[k]])

def arcade(p,w,n,entry):
    bay=w/n
    for i in range(n+1):
        x=(i-n*.5)*bay
        for z,h,s,mat in [(0,.22,.66,'Stone'),(.22,.51,.53,'Cast'),(.73,1.64,.414,'Brick'),
                           (2.37,.135,.49,'Stone'),(2.505,.11,.6,'Lime')]:
            c=s*.5
            p.profile(mat,[(x+a*c,-1.32+b*c) for a,b in
                [(-1,-.72),(-.72,-1),(.72,-1),(1,-.72),(1,.72),(.72,1),(-.72,1),(-1,.72)]],z,z+h)
        if i==n:continue
        x+=bay*.5
        arch(p,x,-1.57,2.615,bay*.5-.212,1.16,.51,'Stone','Lime')
        for k in range(-4,5):
            t=k*pi/13
            a=(x,-1.173,2.617)
            p.pipe('Bronze',a,(x+sin(t)*(bay*.5-.212),-1.173,2.615+1.16*cos(t)),.018)
        p.box('Bronze',x,-1.16,2.614,bay,.062,.047)
    for z,depth,h,m in [(4,1.57,.205,'Lime'),(4.15,1.7,.095,'Stone'),(4.26,1.79,.138,'Lime')]:
        p.box(m,0,-depth*.5,z,w+.49,depth,h)
    for side in (-1,1):
        x=side*(w/2-.34)
        for j in range(21):p.box('Stone',x,-.13,4.57+j*.335,.61 if j%2 else .86,.31,.322)
    # Masonry pediment and raised central parapet.
    for k in range(3):
        arch(p,0,-.31+k*.024,12.08,2.8-.23*k,1.79-.21*k,.66,'Lime','Stone')
    for d in (-1,1):
        p.box('Brick',d*3.06,.03,11.85,.61,.66,1.18)
        p.pipe('Stone',(d*3.06,.03,12.44),(d*3.06,.03,12.86),.34,.087,16)

def oriel(p,g,x,z,r,h,metal):
    # Polygonal reading bays. Clear panels between posts with a real floor
    # and ceiling, open back to the interior window recess.
    xy=[(x-r*cos(i*pi/10),-.09-.94*sin(i*pi/10)) for i in range(11)]
    for dz,d,m in [(-.22,.22,'Stone'),(.04,.35,metal),(h-.07,.16,metal),(h+.09,.08,'Stone')]:
        p.profile(m,xy,z+dz,z+dz+d)
    for i,(a,b) in enumerate(xy):
        p.pipe(metal,(a,b,z),(a,b,z+h),.034,n=8)
        if not i:continue
        c,d=xy[i-1]
        for k in (.41,h*.72,h-.09):p.pipe(metal,(c,d,z+k),(a,b,z+k),.03)
        g.face('Glass',[(c,d,z+.4),(a,b,z+.4),(a,b,z+h),(c,d,z+h)])
        if i%2:p.pipe('Oak',(a,b+.05,z+.39),(a,b+.05,z+.73),.12,.18)
    for dx in (-.63,.63):
        p.pipe('Iron',(x+dx,0,z-.88),(x+dx,-.78,z-.2),.057)
        p.pipe('Iron',(x+dx,0,z-.24),(x+dx,-.78,z-.24),.056)

def gallery(p,w,count,market):
    # Deep timber colonnade, carved balustrade, cantilevered tiled canopy.
    length=w+.18
    p.box('Elm',0,-.86,4.61,length,1.86,.23)
    for j in range(count+1):
        x=w*(j/count-.5)
        for a,b,r,s,m in [(0,.21,.292,.26,'Stone'),(.21,.48,.222,.196,'Stone'),
                (.48,4.49,.156,.13,'Wine'),(4.68,7.98,.122,.106,'Elm')]:
            p.pipe(m,(x,-1.44,a),(x,-1.44,b),r,s,20)
        for z in (3.62,7.03):
            for i in range(4):
                p.box('Oak' if i%2 else 'Elm',x,-1.44,z+i*.142,.51+.28*i,.52+.23*i,.14)
            for d in (-1,1):
                p.pipe('Wine',(x,-1.44,z-.24),(x+d*.78,-1.44,z+.4),.07)
        if not j:continue
        x-=w/count*.5
        for a in range(7):
            u=x+(a-3)*(w/count-.26)/7
            p.box('Elm',u,-1.51,5.12,.046,.057,.83)
            if a%2:
                for k in range(4):
                    def pt(i):return u+.184*cos(pi*i/2),-1.52,5.13+.265*sin(pi*i/2)
                    p.pipe('Oak',pt(k),pt(k+1),.024,n=6)
        if j%3==1 or market and j%3==2:
            # Ribbed silk lantern, small internal diffuser and brass caps.
            for k in range(10):
                def rr(i):return .102+.185*sin(pi*i/10)**.72
                p.pipe('SilkLamp',(x,-1.82,2.76+k*.072),(x,-1.82,2.832+k*.072),rr(k),rr(k+1),24)
            for z in (2.72,3.48):p.pipe('Bronze',(x,-1.82,z),(x,-1.82,z+.057),.106,n=18)
            p.pipe('Elm',(x,-1.82,3.53),(x,-1.82,4.1),.014)
            p.pipe('Wine',(x,-1.82,2.49),(x,-1.82,2.74),.018,.034)
    for z in (4.78,5.52,5.62,7.61):p.box('Elm',0,-1.5,z,length,.12,.087)
    # Tiled roofs over balcony and over shop, swept up at gable ends.
    for base in (4.07,7.87):
        n=round(length/.178)
        def pt(i,j):
            t=2*i/n-1
            return (length*t*.5,-2.42+j*.586,base+.48*t**8+.052*j+.026*j*j)
        for i in range(n):
            for j in range(4):
                p.face('Tile',[pt(i,j),pt(i+1,j),pt(i+1,j+1),pt(i,j+1)])
                p.pipe('Tile',pt(i,j),pt(i,j+1),.046,n=7)
            p.pipe('Elm',pt(i,0),pt(i+1,0),.087)

def blade(p,letters,text,x,z,m,scale=.74):
    # Projecting enamel blade, with relief type on both faces, legible on approach.
    h=scale*(len(text)*1.14+.47)
    y=-1.61
    for dz in (-.36*h,.36*h):
        p.pipe('Iron',(x,0,z+dz),(x,y,z+dz),.049)
        p.pipe('Iron',(x,0,z+dz+.29),(x,-.88,z+dz),.028)
    p.box(m,x,y,z,.192,scale*1.38,h)
    for d in (-1,1):
        p.box('Bronze',x,y+d*scale*.67,z,.222,.037,h)
        p.box('Bronze',x,y,z+d*h*.495,.222,scale*1.38,.029)
    for j,c in enumerate(text):
        q=Part()
        letters(q,c,0,0,z+((len(text)-1)*.5-j)*1.14*scale,scale,m)
        for f,slot in zip(q.f,q.ids):
            if q.slots[slot]!='Bronze':continue
            for d in (-1,1):
                p.face('Letter',[(x+d*q.v[k][1]/100,y+d*q.v[k][0]/100,q.v[k][2]/100) for k in reversed(f)])

def drains(p,x,h):
    path=[(x,-.37,.16),(x,-.153,.38),(x,-.153,h-.36),(x,-.37,h-.15),(x,-.37,h+.12)]
    for a,b in zip(path,path[1:]):p.pipe('Iron',a,b,.067,n=12)
    for k in range(1,int(h),2):
        p.pipe('Steel',(x,-.153,k),(x,-.153,k+.059),.076,n=12)
        p.box('Steel',x,-.087,k,.036,.174,.041)

def detail(p,g,num,w,n,roof,text,letters):
    if num==2:
        arcade(p,w,n,2)
        blade(p,letters,text,6.36,7.3,'Jade',.93)
    if num in (3,22):
        gallery(p,w,n,num==22)
        if num==3:blade(p,letters,text[-2:],-6,6.1,'Wine',.76)
    if num==13:
        for x in (-9.67,0.,9.67):
            for j in range(3):oriel(p,g,x,4.79+3.47*j,1.92,2.985,'Iron')
        for x in (-12.08,-7.25,-2.415,2.415,7.25,12.08):
            p.box('Stone',x,-.204,9.9,.41,.53,12.02)
            p.box('Lime',x,-.31,16.07,.58,.69,.41)
        blade(p,letters,text,-12.78,7.57,'Wine',.98)
        for j in range(18):
            x=(j-8.5)*.56
            p.pipe('Iron',(x,0,3.88),(x,-2.14,3.36),.033)
            if j<17:g.face('Glass',[(x,-2.14,3.36),(x+.56,-2.14,3.36),(x+.56,0,3.88),(x,0,3.88)])
        p.box('Bronze',0,-2.14,3.352,9.62,.13,.153)
    for d in (-1,1):drains(p,d*(w/2-.188),roof)

def districts(p,g,num,w,roof,text,letters):
    if num in (5,20):
        # Marquee folds back at both ends of the entrance, no poster atlas.
        x=w*.237
        for j in range(4):
            s=.06*j
            p.profile(('Wine','Bronze','Elm','Stone')[j],
                [(-x-s,-1.37),(-x+1.23,-2.54-s),(x-1.23,-2.54-s),(x+s,-1.37),(x+s,0),(-x-s,0)],
                3.51+j*.13,3.64+j*.13)
        for i in range(-10,11):
            a=i*(x-1.37)*.1
            p.pipe('Opal',(a,-2.38,3.42),(a,-2.38,3.51),.055,n=10)
        for sign in (-1,1):
            a=(x+1.3)*sign
            for j in range(5):
                z=roof+2.37-abs(j-2)*.71
                p.box('Stone',a+(j-2)*.423,-.5,(z+3.49)*.5,.4,1.04,z-3.49)
                p.box('Bronze',a+(j-2)*.423,-1.08,(z+4.71)*.5,.101,.135,z-4.71)
        if num==5:blade(p,letters,text,-w*.38,8.32,'Wine',1.21)
    if num==9:
        # Folded department store facade, bronze fins shading the glass.
        for i in range(23):
            x=(i-11)*1.5
            y=-.52-.73*(1+sin(i*.52))
            p.profile('Bronze',[(x-.054,0),(x-.042,y),(x+.075,y),(x+.054,0)],4.89,roof+.83)
            if i:
                prev=-.52-.73*(1+sin((i-1)*.52))
                for j in range(5):
                    z=4.9+j*4.1
                    g.face('Glass',[(x-1.5,prev,z),(x,y,z),(x,y,z+3.9),(x-1.5,prev,z+3.9)])
                    p.pipe('Steel',(x-1.5,prev,z),(x,y,z),.085)
    if num in (4,14):
        # Recessed crown, fluted masonry at the corner and angled glazed bays.
        side=1 if num==4 else -1
        a=side*(w/2-2.36)
        oriel(p,g,a,4.88,1.65,3.39,'Bronze')
        for j in range(9):
            x=a+(j-4)*.39
            h=roof+.53+cos((j-4)*.32)*2.38
            p.box('Stone',x,-.28,(h+8.5)*.5,.345,.7,h-8.5)
            p.pipe('Bronze',(x,-.63,8.53),(x,-.63,h),.039)
        if num==14:
            p.pipe('Iron',(a,0,6.48),(a,-1.94,6.48),.08)
            p.pipe('Bronze',(a-.16,-1.94,6.48),(a+.16,-1.94,6.48),.94,n=48)
            p.pipe('Clock',(a-.171,-1.94,6.48),(a+.171,-1.94,6.48),.84,n=48)
            for j in range(12):
                def pt(t):return (a-.19,-1.94+t*sin(j*pi/6),6.48+t*cos(j*pi/6))
                p.pipe('Iron',pt(.65),pt(.78),.032)
            for h,v in ((-.34,.27),(.48,.42)):p.pipe('Iron',(a-.201,-1.94,6.48),(a-.201,-1.94+h,6.48+v),.043)
    if num in (1,8,15,19,23,26):
        for i in (-1,1):
            x=i*(w*.5-.51)
            p.pipe('Wine',(x,-.84,.12),(x,-.84,4.13),.13,n=18)
            p.pipe('Stone',(x,-.84,0),(x,-.84,.39),.23,.18,n=18)
        for i in range(3):
            p.box('Tile' if i==2 else 'Elm',0,-.56,3.46+.118*i,w-.27,1.17+.241*i,.128)
    if num in (7,8,16,21):
        blade(p,letters,text[-2:] if num!=21 else text,(-1 if num in (7,16) else 1)*w*.31,
            6.59 if num!=21 else 8.49,'Iron' if num!=8 else 'Jade',.76 if num!=21 else 1.12)

    if num==23:
        # Tea room with recessed court and low carved street screen.
        for i in (-1,1):
            a=i*6.01
            p.box('Stone',a,-1.34,.21,7.51,.41,.42)
            p.box('Elm',a,-1.34,1.12,7.51,.17,.143)
            for j in range(-8,9):
                x=a+j*.44
                p.pipe('Wine',(x,-1.34,.41),(x,-1.34,1.13),.036,.051)
                if j%4==0:p.pipe('Bronze',(x,-1.34,1.18),(x,-1.34,1.29),.093,.027)
    if num==24:
        for i in (-1,1):
            oriel(p,g,i*8.31,4.84,1.87,7.42,'Bronze')
    if num==25:
        blade(p,letters,text,8.,6.85,'Jade',.79)
    if num==26:
        gallery(p,w,7,False)
