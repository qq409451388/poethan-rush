"""Joinery and stock for the six authored plots. Metres from the lease line."""
from model import sin, cos, pi, tau, random


def shelving(p,x,y,width,rows,seed):
    rng=random.Random(seed)
    b=p.box
    b('Elm',x,y+.16,.1+.19*rows,width,.035,.38*rows)
    for d in [-1,1]:
        b('Oak',x+d*width*.5,y,.1+.19*rows,.046,.37,.38*rows)
    for j in range(rows+1):
        z=.11+.38*j
        b('Oak',x,y,z,width,.37,.035)
        if j==rows:break
        a=x-.5*width+.04
        while a<x+.5*width-.28:
            h=rng.uniform(.20,.33)
            color=rng.choice(('Jade','Wine','Canvas','Oak','Iron','Porcelain'))
            for k in range(rng.randint(1,4)):
                w=rng.uniform(.032,.085)
                if a+w>x+.5*width-.04:break
                b(color,a+w*.5,y-.034,z+.018+h*.5,w-.003,.244,h)
                a+=w
            a+=rng.choice((.004,.009,.129))


def regulator(p,x,y,z,r,case):
    # Raised minute track, winding pin and two hands on an enamel dial.
    p.pipe(case,(x,y,z),(x,y+.15,z),r,n=36)
    p.pipe('Porcelain',(x,y-.012,z),(x,y,z),r*.89,n=36)
    for j in range(12):
        def mark(f):return (x+f*r*sin(j*pi/6),y-.019,z+f*r*cos(j*pi/6))
        p.pipe('Iron',mark(.68),mark(.82),.009)
    for u,v in [(-.45,.29),(.21,.67)]:
        p.pipe('Iron',(x,y-.035,z),(x+u*r,y-.035,z+v*r),.013)


def studio_prints(p,x,y,z,n):
    # A contact sheet of framed city silhouettes with individual passe-partouts.
    for j in range(n):
        a=x+(j-(n-1)/2)*.93
        p.box('Elm',a,y,z,.814,.065,1.09)
        p.box('Porcelain',a,y-.041,z,.763,.024,1.034)
        p.box('Canvas',a,y-.061,z,.634,.025,.883)
        p.pipe('Wine',(a-.11,y-.085,z+.13),(a-.11,y-.073,z+.13),.149,n=24)
        for i in range(8):
            h=.15+.26*cos(i*.82+j)**2
            p.box('Iron',a+.074*(i-3.5),y-.104,z-.412+h*.5,.072,.031,h)


def stock(p,g,kind,x,span,idx):
    b=p.box
    # Shop fitting locations follow the window schedule. Leave a 1.2 m aisle.
    width=span-.64
    if kind=='bindery':
        shelving(p,x,4.86,width,6,idx)
        if idx==3:
            # Maps in flat storage drawers, two large format prints on easels.
            b('Oak',x,1.74,.519,width,.93,.866)
            for j in range(6):
                b('Elm',x,1.264,.186+.133*j,width-.076,.046,.115)
                for d in [-.41,.41]:b('Bronze',x+d,1.216,.186+.133*j,.137,.053,.029)
            for d in [-.52,.52]:
                p.pipe('Oak',(x+d,1.63,.942),(x+d,1.63,2.07),.03)
            studio_prints(p,x,1.556,1.64,2)
            return
        if idx==0:
            # Printing press with platen, handwheel, screw and bed.
            b('Jade',x,1.23,.55,1.12,.78,.98)
            for d in [-1,1]:p.pipe('Iron',(x+d*.43,1.23,1),(x+d*.43,1.23,1.92),.052)
            for z,m in [(1.04,'Iron'),(1.15,'Canvas'),(1.26,'Iron'),(1.9,'Jade')]:
                b(m,x,1.23,z,.77 if z==1.15 else 1.03,.68,.11)
            p.pipe('Steel',(x,1.23,1.3),(x,1.23,2.21),.049)
            for k in range(24):
                def rim(t):return (x+.41*cos(t*pi/12),1.23+.41*sin(t*pi/12),2.21)
                p.pipe('Wine',rim(k),rim(k+1),.025)
                if k%6==0:p.pipe('Iron',(x,1.23,2.21),rim(k),.022)
        else:
            b('Oak',x,1.1,.452,width*.83,.89,.75)
            for a in range(-3,4):
                for j in range((a*7)%5+2):
                    b(('Canvas','Jade','Wine')[j%3],x+a*.32,1.03,.85+j*.051,.268,.384,.049)
    elif kind=='silk':
        b('Elm',x,4.8,1.31,width,.58,2.49)
        for k in range(5):
            z=.36+.47*k
            b('Oak',x,4.56,z,width,.62,.05)
            for j in range(int(width/.31)):
                a=x-width/2+.17+j*.31
                p.pipe(('Jade','Canvas','Wine','Porcelain')[(j//2+k)%4],(a,4.12,z+.171),(a,4.81,z+.171),.143,n=16)
                p.pipe('Oak',(a,4.096,z+.171),(a,4.12,z+.171),.04)
        if idx in (1,4):
            b('Oak',x,1.37,.48,width*.82,.91,.802)
            for k in range(5):
                if idx==4:
                    a=x+(k-2)*.438
                    p.pipe(('Wine','Canvas','Jade')[k%3],(a,1.02,.88),(a+.16,1.52,1.89+.33*sin(k)),.142,n=20)
                else:
                    for j in range(4-k%3):
                        b(('Canvas','Wine','Jade')[(j+k)%3],x+(k-2)*.491,1.31,.94+j*.112,.473,.587,.11)
            return
        # Folded cloth on a rail, with a lifted hem and a woven double border.
        for a in [-.4,.4]:p.pipe('Bronze',(x+a*width,1.43,.08),(x+a*width,1.43,2.65),.031)
        p.pipe('Bronze',(x-width*.41,1.43,2.59),(x+width*.41,1.43,2.59),.032)
        for panel in range(3):
            def pleat(i,j):
                u=(panel-1+(i/32-.5)*.96)*width*.25
                return (x+u,1.396+.081*sin(i*pi/4)-j*j*.19,2.58-j*(1.55+.23*panel+.042*cos(i*pi/4)))
            for j,k in [(0,.91),(.91,.93),(.93,.97),(.97,1)]:
                m='Canvas' if j in (.91,.97) else ('Jade','Wine','Porcelain')[panel]
                for i in range(32):p.face(m,[pleat(i,k),pleat(i+1,k),pleat(i+1,j),pleat(i,j)])
    elif kind=='reading':
        for i in [-1,1]:shelving(p,x+i*width*.235,4.8,width*.46,7,idx+i)
        if idx==0:
            shelving(p,x,1.04,width*.8,3,42)
            return
        if idx==3:
            # Long periodicals table and sprung magazine rack.
            for k in [-1,1]:
                b('Elm',x+k*1.52,1.43,.49,.132,.91,.82)
            b('Oak',x,1.43,.93,4.41,1.03,.09)
            for k in range(-5,6):
                a=x+.36*k
                b('Canvas',a,1.36,1.026,.309,.44,.1)
                b(('Jade','Wine','Elm')[k%3],a,1.36,1.083,.299,.43,.014)
            for k in range(4):
                b('Oak',x,1.83,1.17+k*.34,4.1,.124,.088)
                for j in range(-5,6):
                    b(('Wine','Canvas','Jade','Iron')[(j+3*k)%4],x+.34*j,1.83,1.34+k*.34,.307,.079,.284)
            return
        for a in ([x-.62] if idx==4 else [x-1.15,x+1.15]):
            p.pipe('Iron',(a,1.57,.09),(a,1.57,.81),.064)
            p.pipe('Oak',(a,1.57,.81),(a,1.57,.887),.59,n=32)
            b('Canvas',a,1.57,.928,.3,.384,.08)
            for d in [-1,1]:
                b('Jade',a+.79*d,1.57,.54,.48,.5,.125)
                b('Jade',a+d*1.004,1.57,.834,.079,.5,.64)
                for u in [-.16,.16]:
                    for v in [-.18,.18]:
                        p.pipe('Oak',(a+d*.79+u,1.57+v,.09),(a+d*.79+u,1.57+v,.49),.029)
            p.pipe('Iron',(a,1.57,2.4),(a,1.57,3.71),.011)
            p.pipe('Jade',(a,1.57,2.24),(a,1.57,2.44),.262,.073,24)
            p.pipe('Pendant',(a,1.57,2.21),(a,1.57,2.24),.236,n=24)
    elif kind=='studio':
        if idx!=3:
            studio_prints(p,x,2.17,1.98,3 if idx==4 else 4)
            b('Oak',x,2.32,1.55,width,.19,2.94)
            b('Elm',x,1.61,.51,width*.89,.94,.86)
            for k in [-1,0,1]:
                a=x+.87*k
                b('Iron',a,1.41,1.113,.44,.29,.29)
                p.pipe('Steel',(a,1.06,1.119),(a,1.32,1.119),.111,n=24)
                p.pipe('Office',(a,1.04,1.119),(a,1.06,1.119),.093,n=24)
            if idx==0:
                b('Jade',x,1.81,1.43,width*.85,.06,.957)
                studio_prints(p,x,1.71,1.531,4)
            return
        b('Wine',x+1.72,2.8,.44,1.31,.72,.72)
        b('Wine',x+1.72,3.11,1.14,1.31,.126,.77)
        b('Oak',x-1.82,2.41,.54,1.4,1.12,.95)
        studio_prints(p,x-1.82,2.35,1.58,1)
        # Bellows camera on tripod, aimed across the portrait set.
        for k in range(3):
            a=k*tau/3
            p.pipe('Oak',(x+.52*cos(a),1.58+.52*sin(a),.09),(x,1.58,1.23),.034)
        b('Elm',x,1.58,1.24,.57,.48,.068)
        for j in range(12):
            r=.39-.009*j+.031*(j%2)
            b('Iron',x,1.76-.037*j,1.47,r,.039,r)
        p.pipe('Bronze',(x,1.16,1.47),(x,1.36,1.47),.119,n=24)
        p.pipe('Office',(x,1.15,1.47),(x,1.16,1.47),.095,n=24)
        b('Canvas',x,4.88,1.65,width,.035,3.16)
        for d in [-1,1]:
            a=x+d*width*.35
            p.pipe('Iron',(a,2.82,.08),(a,2.82,2.3),.027)
            p.pipe('Canvas',(a,2.82,2.3),(a-d*.44,2.82,2.17),.07,.54,8)
    elif kind=='time':
        if idx in (0,2,5):
            b('Oak',x,2.13,1.55,width*.86,.16,2.99)
            if idx==0:
                for j in [-1,1]:
                    a=x+j*.734
                    b('Elm',a,1.57,1.22,.91,.62,2.3)
                    regulator(p,a,1.13,1.86,.327,'Bronze')
                    p.pipe('Bronze',(a,1.22,.48),(a,1.22,1.48),.019)
                    p.pipe('Bronze',(a,1.16,.49),(a,1.22,.49),.139,n=20)
            elif idx==2:
                for j in [-1,0,1]:
                    regulator(p,x+.914*j,1.89,1.91+.38*cos(j*pi/2),.384,'Iron')
                b('Jade',x,1.7,.462,2.97,.75,.764)
            else:
                regulator(p,x,1.89,1.78,.916,'Bronze')
                for j in [-1,1]:b('Bronze',x+j*1.22,2.018,1.58,.042,.064,2.74)
            return
        # Shallow illuminated vitrine with watch pillows and brass bezels.
        b('Elm',x,1.04,.52,width,.82,.88)
        b('Canvas',x,1.04,.989,width,.78,.057)
        g.box('Glass',x,1.04,1.24,width,.78,.442)
        for j in range(-2,3):
            a=x+j*.389
            b('Iron',a,1.02,1.12,.154,.18,.202)
            p.pipe('Bronze',(a,.904,1.152),(a,.944,1.152),.065,n=18)
            p.pipe('Porcelain',(a,.898,1.152),(a,.904,1.152),.054,n=18)
        b('Jade',x,2.76,1.52,width,.162,2.88)
        regulator(p,x,2.53,2.15,.45,'Bronze')
    else:
        # Retail islands. Bags on stepped plinths and a hanging collection.
        if idx in (1,4):
            for k in [-1,1]:
                p.pipe('Steel',(x+k*1.83,1.31,.085),(x+k*1.83,1.31,2.31),.032)
            p.pipe('Bronze',(x-1.83,1.31,2.31),(x+1.83,1.31,2.31),.027)
            for k in range(-2,3):
                a=x+k*.689
                p.pipe('Steel',(a,1.31,2.17),(a,1.31,2.31),.014)
                m=['Canvas','Wine','Jade','Elm','Porcelain'][k+2]
                p.pipe(m,(a,1.31,.63+.18*sin(k)),(a,1.31,1.91),.261,.139,16)
                for side in [-1,1]:
                    p.pipe(m,(a,1.31,2.13),(a+side*.26,1.31,1.68),.144,.065,14)
            return
        for j in range(-1,2):
            a=x+j*.94
            h=.72+.21*((idx+j)%3)
            p.pipe('Stone',(a,1.38,.08),(a,1.38,h),.401,n=24)
            m=('Jade','Wine','Elm')[(idx+j)%3]
            p.profile(m,[(a+u,1.38+v) for u,v in [(-.234,-.085),(.234,-.085),(.25,.06),(-.25,.06)]],h,h+.34)
            for k in range(12):
                def handle(t):return (a+.133*cos(t*pi/12),1.38,h+.34+.174*sin(t*pi/12))
                p.pipe(m,handle(k),handle(k+1),.013)
            b('Bronze',a,1.283,h+.256,.074,.015,.029)
        b('Oak',x,4.89,1.32,width,.46,2.46)
        for j in range(4):b('Canvas',x,4.58,.54+j*.57,width,.58,.045)


def cinema(p,x,w,i):
    """Two ticket counters, concessions, framed programme and queue rails."""
    b=p.box
    if i in (2,3,5):
        b('Wine',x,1.7,.57,w-.76,.86,1.02)
        b('Stone',x,1.68,1.12,w-.65,.97,.081)
        b('Iron',x-.69,1.52,1.428,.61,.162,.49)
        b('Oak',x,3.52,1.34,w-.62,.64,2.54)
        for j in range(3):
            b('Bronze',x,3.19,1.2+.4*j,w-.64,.39,.055)
            for k in range(-6,7):
                a=x+k*.263
                p.pipe('Wine' if k%2 else 'Canvas',(a,3.15,1.23+.4*j),(a,3.15,1.48+.4*j),.068,.09)
    else:
        for d in [-1,1]:
            a=x+d*.81
            b('Iron',a,2.43,1.79,1.44,.22,2.29)
            b('Canvas',a,2.31,1.79,1.33,.038,2.18)
            p.pipe('Wine' if i%2 else 'Jade',(a,2.26,2.113),(a,2.31,2.113),.486,n=40)
            for k in range(11):
                h=.44+.47*cos(k*.5+i)**2
                b('Iron',a+(k-5)*.103,2.213,1.01+h*.5,.1,.04,h)
            for j in range(3):b('Elm',a,2.27,.83+.062*j,1.02-.13*j,.051,.032)
    b('Opal',x,1.86,3.44,w*.67,.164,.058)
