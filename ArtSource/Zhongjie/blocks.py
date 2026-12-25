"""Shopfronts, secondary street walls and skyline. See ZhongjieLots.inl for the block plan."""
from frontage import detail, districts
import courts, pavement
from shops import cinema
from model import Part,ROOT,random,re,sin,cos,pi

SRC=ROOT/'Source/Rush'
letters={c:[int(h,16) for h in bits.split(',')] for bits,c in re.findall(
    r'R0\[\]=\{([^}]+)\};return R0;\} // (.)',(SRC/'Shenyang05.inl').read_text())}

def inscription(p,text,x,y,z,size,frame):
    p.box(frame,x,y,z,(len(text)*1.14+.5)*size,.16,size*1.34)
    for i,c in enumerate(text):
        rows=letters[c].copy()
        for k in range(31):
            for j in range(31):
                if not rows[k]>>j&1:continue
                u=j+1
                while rows[k]>>u&1:u+=1
                mask=(1<<u)-(1<<j)
                v=k
                while v<31 and rows[v]&mask==mask:
                    rows[v]^=mask
                    v+=1
                a=x-size*((i-(len(text)-1)/2)*1.14+((u+j)/62-.5))
                p.box('Bronze',a,y-.103,z+size*(.5-(v+k)/62),size*(u-j)/31,.046,size*(v-k)/31)

def display(p,x,w,shop,r):
    b=p.box
    if shop in ('Tea','Bar'):
        for t in (-.25,.25):
            a=x+t*w
            p.pipe('Iron',(a,1.7,0),(a,1.7,.73),.045)
            p.pipe('Oak',(a,1.7,.73),(a,1.7,.798),.365,n=20)
            for dx in (-.48,.48):
                p.pipe('Elm',(a+dx,1.7,.44),(a+dx,1.7,.5),.196)
                p.pipe('Iron',(a+dx,1.7,0),(a+dx,1.7,.44),.041)
            p.pipe('Porcelain',(a,1.7,.8),(a,1.7,.95),.064,.085)
    elif shop in ('Gallery','Silk','Stage'):
        for i in range(3):
            a=x+(i-1)*w*.26
            h=r.uniform(.58,1.27)
            b('Stone',a,1.31,h/2,.47,.52,h)
            if shop=='Silk':
                p.pipe('Wine' if i%2 else 'Jade',(a,1.31,h),(a,1.31,h+.79),.218,.105,18)
                p.pipe('Oak',(a,1.31,h+.79),(a,1.31,h+.91),.086)
            else:
                p.pipe('Bronze',(a,1.31,h),(a,1.31,h+.22),.13,.21,24)
                p.pipe('Porcelain',(a,1.31,h+.22),(a,1.31,h+.47),.21,.082,24)
    else:
        b('Elm',x,1.37,.29,w*.73,.53,.58)
        for j in range(3 if shop=='Bread' else 5):
            z=.61+j*.309
            b('Oak',x,1.37,z,w*.76,.54,.062)
            for i in range(-4,5):
                a=x+i*w*.077
                m=r.choice(('Canvas','Wine','Jade','Elm','Oak'))
                if shop=='Print':
                    h=r.uniform(.148,.26)
                    b(m,a,1.3,z+h/2+.031,w*.068,.23,h)
                else:
                    h=.121 if shop=='Bread' else .214
                    p.pipe('Oak' if shop=='Bread' else m,(a,1.29,z+.031),(a,1.29,z+h),.093,.071)

def block(num,w,floors,count,kind,shop,text):
    if num==2:
        import bookshop
        return bookshop.build(text,inscription)
    if num in courts.LEASES:
        assert courts.LEASES[num][3][-1]*2==w
        return courts.build(num,text,inscription)
    r=random.Random(187+num)
    hero=num==22
    p,g=Part(),Part()
    b=p.box
    old=kind in ('Court','Timber')
    tall=kind in ('Deco','Hall')
    wall,trim={'Court':('BlueBrick','Wine'),'Timber':('Elm','Oak'),'Arch':('Brick','Lime'),
        'Glass':('Cast','Steel'),'Loft':('Brick','Iron'),'Market':('Lime','Jade'),
        'Deco':('Stone','Lime'),'Hall':('Lime','Wine')}[kind]
    bay=w/count
    step={'Hall':4.65,'Glass':4.1,'Timber':3.21,'Deco':3.95}.get(kind,3.47)
    roof=4.66+step*floors
    # Narrow end elevations face approaching drivers. Shuttered service
    # entrances, return glazing and external chases break the blank party walls.
    if num in (1,6,7,10,11,12,15,17,18,19,21,23,24,25,26):
        d=1 if num<=11 or num in (23,25) else -1
        edge=d*w*.5
        chase=7.7 if num%2 else 8.91
        p.pipe('Iron',(edge+d*.104,chase,.23),(edge+d*.104,chase,roof),.072)
        for k in range(1,int(roof),2):b('Steel',edge+d*.087,chase,k,.21,.137,.04)
        for k in range(floors):
            z=5.62+step*k
            for y in (1.23,3.3,5.36,10.35):
                if (num+k)%2 and y==5.36:continue
                b('Iron',edge+d*.04,y,z+.781,.096,1.24,1.56)
                for t in (-1,1):
                    b('Office',edge+d*.093,y+t*.28,z+.782,.033,.508,1.373)
                b('Stone',edge+d*.137,y,z-.052,.3,1.51,.111)
                b('Stone',edge+d*.071,y,z+1.61,.17,1.44,.112)
        b('Iron',edge+d*.066,4.39,1.211,.14,2.43,2.42)
        for k in range(21):b('Steel',edge+d*.15,4.39,.11+k*.107,.059,2.31,.025)
        b('Stone',edge+d*.19,4.39,2.54,.51,2.72,.147)
    # A deep return and real recesses. No opaque surface in front of the shop.
    b(wall,0,8,roof/2,w,8,roof)
    for d in (-1,1):b(wall,d*(w/2-.135),2,roof/2,.27,4,roof)
    b('Stone',0,2,.04,w-.54,4,.08)
    b(wall,0,2,4.10,w-.54,4,1.12)
    door=count//2 if old or tall else num%count
    for i in range(count):
        x=-w/2+bay*(i+.5)
        if i:
            b(wall,x-bay/2,.25,1.77,.39,.72,3.54)
            b('Stone',x-bay/2,.18,.31,.53,.94,.62)
        if num==22:shop=('Tea','Bread','Tea','Herbs','Gallery','Tea','Print','Bar','Bread','Tea','Gallery')[i]
        depth=.86 if i==door else .22
        glasswidth=bay-.55
        # Two-sided architectural glass. One optical sheet, not four
        # overlapping transmissive surfaces at each storefront.
        a,c=x-glasswidth/2,x+glasswidth/2
        g.face('Glass',[(a,depth,.093),(c,depth,.093),(c,depth,3.453),(a,depth,3.453)])
        for dx in (-.5,0,.5):b(trim,x+dx*glasswidth,depth-.048,1.77,.069,.091,3.41)
        b(trim,x,depth-.048,2.67,glasswidth,.09,.074)
        if i==door:
            for s in (-1,1):
                b('Bronze',x+s*.134,depth-.12,1.18,.039,.064,.61)
                b(wall,x+s*(bay/2-.228),.57,1.81,.11,1.14,3.46)
        else:
            if num==20:cinema(p,x,bay,i)
            else:display(p,x,bay,shop,r)
            b('Stone',x,.14,.17,bay-.39,.33,.34)
        if num==22 and shop in ('Tea','Bar','Gallery') and i!=door:
            # Private dining screens alternate with the grocer and bookseller.
            b('Lime',x,3.78,1.72,bay-.42,.19,3.26)
            for k in (-1,0,1):
                a=x+k*.78
                b('Elm',a,3.58,1.91,.685,.14,1.97)
                b('Canvas',a,3.49,1.91,.556,.072,1.81)
                for t in range(6):
                    b('Oak',a,3.448,1.16+t*.3,.59,.038,.028)
                b('Oak',a,3.441,1.91,.024,.04,1.81)
            if i in (0,7):
                for k in (-1,1):
                    b('Wine',x+k*.97,.59,1.77,.78,.074,3.44)
        elif hero and i!=door:
            # Rear wall cabinetry, ceiling joists and adjustable window display.
            b('Elm',x,3.76,1.35,bay-.43,.37,2.54)
            for k in range(4):
                z=.45+k*.54
                b('Oak',x,3.52,z,bay-.48,.45,.058)
                for j in range(9):
                    a=x+(j-4)*(bay-.79)/9
                    m=r.choice(['Wine','Oak','Canvas','Jade','Porcelain'])
                    h=r.uniform(.18,.423)
                    if shop in ('Tea','Herbs','Bar','Bread'):
                        p.pipe(m,(a,3.46,z+.03),(a,3.46,z+h),.091,.073,n=9)
                    else:b(m,a,3.42,z+.03+h*.5,r.uniform(.08,.206),.168,h)
            b('Oak',x,1.92,3.41,.112,3.82,.24)
            if shop=='Silk':
                for a in range(6):
                    u=x+(a-2.5)*.31
                    p.pipe(r.choice(['Canvas','Jade','Wine','Oak']),(u,2.52,.09),(u+.12,2.88,r.uniform(1.67,2.15)),.135,n=14)
        if num!=20 and (i%2==0 or hero):
            p.pipe('Iron',(x,1.38,3.53),(x,1.38,2.98),.017)
            p.pipe('Pendant',(x,1.38,2.84),(x,1.38,2.98),.22,.083,18)
        if num in (7,17,21) and i!=door:
            b('Elm',x,-.5,2.88,bay,1.37,.12)
            for t in (-.31,.31):p.pipe('Steel',(x+t*bay,0,3.39),(x+t*bay,-1.08,2.88),.017)
        if shop in ('Bread','Silk') and i!=door and num not in (3,22):
            for j in range(7):
                a=x+bay*(j/7-.5)
                c=a+bay/7
                m='Canvas' if j%2 else trim
                p.face(m,[(a,-1.3,2.85),(c,-1.3,2.85),(c,0,3.48),(a,0,3.48)])
                b(m,(a+c)/2,-1.3,2.756,c-a,.032,.19)
    if kind in ('Glass','Hall','Deco'):
        span=w*(.48 if tall else .85)
        b(trim,0,-1.06,3.43,span,2.4,.18)
        for i in range(-3,4):
            b('Opal',span*i/8,-1.61,3.32,.55,.11,.04)
        for d in (-1,1):p.pipe('Steel',(span*d*.43,0,4.51),(span*d*.43,-2.13,3.51),.037)
    if num in (5,20):inscription(p,text,0,-2.85,4.21,1.01,'Wine')
    elif num==22:inscription(p,text,0,-2.49,4.21,1.18,'Elm')
    else:inscription(p,text,0,-.25,4.07,.74 if old else .81,trim if old else 'Iron')
    # Vary the structural grid independently from retail bay spacing.
    n=count*(2 if kind in ('Loft','Glass','Timber') else 1)
    pitch=w/n
    opening=pitch*({'Glass':.91,'Hall':.36,'Arch':.55,'Market':.66}.get(kind,.72))
    for j in range(floors):
        z=4.66+j*step
        sill=.32 if kind=='Glass' else .81
        h=step-sill-(.34 if kind=='Glass' else .73)
        b(wall,0,2,z+sill/2,w-.54,4,sill)
        b(wall,0,.32,z+step-(step-sill-h)/2,w,.64,step-sill-h)
        b('Lime' if (num+j)%3 else 'Oak',0,1.74,z+sill+h/2,w-.54,.16,h)
        for i in range(n):
            x=-w/2+pitch*(i+.5)
            if i:b(wall,x-pitch/2,.33,z+sill+h/2,pitch-opening,.66,h)
            for d in (-1,1):
                if (i==0 and d<0) or (i==n-1 and d>0):
                    b(wall,x+d*(pitch+opening)/4,.35,z+sill+h/2,(pitch-opening)/2,.7,h)
                b(trim,x+d*opening/2,.145,z+sill+h/2,.089,.17,h)
            a,c=x-opening/2,x+opening/2
            g.face('Smoke',[(a,.236,z+sill),(c,.236,z+sill),(c,.236,z+sill+h),(a,.236,z+sill+h)])
            # Real blinds inside occupied rooms. Tilt and pull depend on
            # apartment and floor. Preserve the lot layout random stream.
            if kind in ('Loft','Market','Deco','Glass') and (num+3*i+j*7)%9 in (1,2,5,7):
                pull=.32+.14*((i+num*j)%5)
                for k in range(int(h*pull/.094)):
                    u=z+sill+h-.09-k*.094
                    p.face('Canvas',[(a,.437,u),(c,.437,u),(c,.51,u+.067),(a,.51,u+.067)])
                b('Oak',x,.468,u-.009,opening,.096,.031)
            b('Iron',x,.176,z+sill+h*.68,opening,.067,.057)
            if kind!='Glass':b(trim,x,.125,z+sill+h/2,.052,.11,h)
            b('Stone',x,-.071,z+sill-.056,opening+.16,.23,.112)
            if r.random()<.47:b('Canvas',x-opening*.24,.68,z+sill+h/2,.46*opening,.042,h)
            if hero or kind in ('Glass','Hall','Loft','Deco'):
                # Room dividers and deep head reveal; the floor catches interior light.
                b('Oak',x,.85,z+sill-.025,pitch,1.72,.05)
                b('Lime',x-pitch*.5,.97,z+sill+h*.5,.078,1.33,h)
                if num in (3,22):
                    for k in range(1,6):b('Elm',x+opening*(k/6-.5),.14,z+sill+h*.5,.029,.042,h)
                    for k in range(1,5):b('Elm',x,.14,z+sill+h*k/5,opening,.041,.031)
            if kind=='Arch':
                for t in range(16):
                    def pt(k,d):
                        ang=k*pi/16
                        return (x+(.5*opening+d)*cos(ang),-.12,z+sill+h+(.47+d)*sin(ang))
                    p.face('Lime',[pt(t,0),pt(t,.148),pt(t+1,.148),pt(t+1,0)])
            if kind in ('Market','Court') and (i+j)%3!=1:
                b('Cast',x,-.36,z+.14,opening+.34,.83,.19)
                b(trim,x,-.74,z+1.1,opening+.31,.094,.073)
                for t in range(11):b('Iron',x+(opening+.25)*(t/10-.5),-.74,z+.66,.023,.023,.89)
            if kind in ('Loft','Market') and r.random()<.19:
                b('Lime',x,-.207,z+.42,.82,.424,.51)
                for t in range(8):b('Iron',x,-.428,z+.25+.047*t,.7,.024,.018)
        if tall or old:b(trim,0,-.11,z+.048,w,.29,.14)
    if old:
        # Swept tiled eaves, two roof pitches, ridge and exposed rafters.
        for i in range(32):
            def section(k,y):
                t=k/16-1
                return (t*(w/2+.28),y,roof+.31+.54*t**6+1.91*(1-abs(y-5.6)/7))
            for a,c in [(-1.4,5.6),(5.6,12.6)]:
                p.face('Tile',[section(i,a),section(i+1,a),section(i+1,c),section(i,c)])
            p.pipe('Tile',section(i,5.6),section(i+1,5.6),.156)
            p.pipe('Elm',section(i,-1.4),section(i,1),.088)
            p.pipe('Wine',section(i,-1.4),section(i+1,-1.4),.145)
        b('Elm',0,5.9,roof+.18,w,12,.36)
    else:
        b('Stone',0,5.84,roof+.135,w+.25,12.58,.27)
        b(wall,0,.076,roof+.55,w,.29,.56)
        if tall:
            for i in range(3):b(wall,0,.51,roof+.95+i*.5,w*(.55-.14*i),1.23,.53)
            for t in (-.46,-.22,.22,.46):
                b(trim,w*t,-.29,roof/2+1.99,.26,.64,roof-3.2)
        if kind in ('Loft','Glass'):
            b('Cast',w*.18,5,roof+1.51,w*.37,5,2.49)
            for i in range(3):
                b('Steel',-w*.34+i*1.9,4,roof+.89,1.54,2,1.24)
                for k in range(7):b('Iron',-w*.34+i*1.9,2.99,roof+.51+.13*k,1.4,.047,.042)
    detail(p,g,num,w,count,roof,text,inscription)
    districts(p,g,num,w,roof,text,inscription)
    # Offset by integral brick courses so adjacent properties do not inherit
    # the same marks at the same height. All layers share the same UVs.
    p.tex=[(u+(num*1.607)%4,v) for u,v in p.tex]
    p.write('SM_Block'+str(num))
    g.write('SM_Pane'+str(num))

def skyline(i,width,h,floors,step):
    p=Part()
    for k in range(floors):
        z=k*h
        w=width*(.71 if k>=step else 1)
        x=(i%3-1)*.13*width if k>=step else 0
        p.box('BlueBrick' if i%2 else 'Cast',x,0,z+.67,w,17,1.34)
        p.box('Iron',x,0,z+.67+h/2,w-.47,16.5,h-1.34)
        for j in range(1,int(w/3)):
            p.box('Stone',x-w/2+j*3,-8.31,z+.67+h/2,.61,.36,h-1.34)
            if (j*31+k*11+i*47)%19 in (1,7,8):
                p.box('Office',x-w/2+j*3-1.5,-8.259,z+.67+h/2,2.26,.021,h-1.53)
        # Side elevations dominate the disappearing perspective. Tall
        # mullions, AC screens and service cores wrap the old blank end bands.
        for side in (-1,1):
            edge=x+side*w*.5
            n=[6,4,8,5][i]
            for j in range(n):
                y=(j-(n-1)*.5)*(16.25/n)
                m='Stone' if i in (0,3) else 'BlueBrick'
                p.box(m,edge,y,z+.5*h,.47,1.23 if i==1 else .42,h)
                if i==1 and j==1:
                    p.box('Cast',edge,y+1.31,z+.5*h,.66,2.16,h)
                if i==2 or i==0:
                    p.box('Steel',edge+side*.26,y,z+.5*h,.12,.15,h)
            if i==3 and k%2==1:
                p.box('Stone',edge,1.,z+.57,1.51,9.2,.26)
                p.box('Iron',edge+side*.67,1.,z+1.45,.13,9.2,.09)
                for t in range(16):p.box('Steel',edge+side*.67,5.55-.606*t,z+.99,.069,.054,.88)
    if i==2:
        p.pipe('Steel',(x,0,floors*h),(x,0,floors*h+7.8),.28,.051)
    if i==0:
        for t in range(7):p.box('Stone',x-5+t*1.91,-8.64,floors*h*.5,.154,.42,floors*h+.94)
    p.box('Cast',x,0,floors*h+1,w*.48,9,2)
    p.write('SM_Skyline'+str(i))

if __name__=='__main__':
    for row in (SRC/'ZhongjieLots.inl').read_text().splitlines():
        if row.startswith('ZJ_LOT('):
            i,side,x,w,d,h,n,kind,shop,label=row[7:-1].split(',')
            block(int(i),float(w),int(h),int(n),kind,shop,label)
    pavement.street()
    block(22,41.,1,11,'Court','Tea','老北市')
    # Existing shop plots visible down the open sightline past the last
    # sample frontage. Their widths still come from the original lot plan.
    block(23,24.,2,6,'Court','Tea','古城茶社')
    block(24,25.,3,6,'Deco','Silk','东街绸缎庄')
    block(25,28.,4,7,'Market','Bar','盛京酒楼')
    block(26,27.,1,7,'Timber','Herbs','老街药房')
    for i,params in enumerate([(24,3.4,8,6),(38,3.24,12,9),(21,3.82,17,12),(49,3.7,6,4)]):
        skyline(i,*params)
