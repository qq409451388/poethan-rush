"""Neighbouring tenant studies. Metres in Part coordinates, -Y to street."""
from math import pi, tau, sin, cos
from bookshop import plant,revolve


def form(p,x,y,z,mat,long):
    # Dressmaker's block. Oval sections at neck, shoulder, bust, waist,
    # hip, kick pleat and hem. Rolled binding follows the fabric fold.
    levels=[(.09 if long else .46,.34,.26,.048),(.63,.246,.17,.017),
            (.77,.215,.15,.008),(.94,.155,.121,0),(1.11,.19,.15,0),
            (1.22,.21,.16,0),(1.32,.234,.095,0),(1.37,.192,.08,0),
            (1.405,.072,.066,0),(1.47,.068,.064,0)]
    def ring(k,i,offset=0):
        h,a,b,f=levels[k]
        t=tau*i/48
        r=f*sin(t*8+.32*k)+offset
        return (x+(a+r)*sin(t),y-(b+r)*cos(t),z+h+f*.37*cos(t*8))
    for k in range(len(levels)-1):
        for i in range(48):
            p.face(mat if k!=8 else 'Bronze',[ring(k,i),ring(k,i+1),ring(k+1,i+1),ring(k+1,i)])
    for k in (0,8):
        for i in range(48):p.pipe('Canvas',ring(k,i),ring(k,i+1),.005,n=6)
    for k in range(7,3,-1):
        p.pipe('Bronze',ring(k,8-k,.008),ring(k-1,9-k,.008),.006,n=6)
        revolve(p,'Jade',*ring(k,8-k,.012)[:2],[(.012,z+levels[k][0]),(.008,z+levels[k][0]+.016)],8)
    revolve(p,'WalnutRail',x,y,[(.22,z-.005),(.21,z+.028),(.075,z+.046),(.032,z+.12),(.027,z+.58)])
    revolve(p,'Oak',x,y,[(.069,z+1.47),(.062,z+1.49),(.027,z+1.51),(.032,z+1.54),(0,z+1.56)])


def fitting(p,x):
    # Rail, back-to-back angled mirrors and two fabric studies on a kidney plinth.
    outline=[(x+.1+1.39*cos(tau*i/48),1.41+.55*sin(tau*i/48)+.12*cos(tau*i/24)) for i in range(48)]
    p.profile('WalnutRail',outline,.086,.31)
    p.profile('Canvas',outline,.311,.352)
    form(p,x-.37,1.17,.356,'Wine',True)
    form(p,x+.59,1.54,.356,'Jade',False)
    for i in range(2):
        def point(t,h):return (x-1.16+.89*(i+t),2.26+.24*abs(i+t-1),h)
        for h in (.35,2.62):p.pipe('Bronze',point(0,h),point(1,h),.022)
        for j in (0,1):p.pipe('Bronze',point(j,.35),point(j,2.62),.023)
        p.face('Alloy',[point(0,.35),point(1,.35),point(1,2.62),point(0,2.62)])


def drapery(p,fit,pot,shelf):
    # Overhanging door head and pierced fretwork along the open balcony.
    for x in (-8.4,-4.2,0,4.2,8.4):
        for side in (-1,1):
            for k in range(4):
                a=x+side*(1.94-.094*k)
                b=x+side*(.78+.072*k)
                t=7.48-.085*k
                p.pipe('WalnutRail',(a,-1.66,t-.92+.08*k),(a,-1.66,t),.027,n=6)
                p.pipe('WalnutRail',(a,-1.66,t),(b,-1.66,t),.027,n=6)
                p.pipe('Bronze',(a,-1.66,t-.79+.09*k),(b,-1.66,t),.014,n=6)
        p.box('WalnutRail',x,-1.51,7.64,4.17,.23,.18)
    # Cap-tiles at flipped eave ends; lighting is inside the lantern, not the wall.
    for i in range(109):
        t=i/54-1
        at=(10.58*t,-.44,8.49+.37*abs(t))
        to=(8.1*t,3.4,10.47+.31*abs(t))
        p.pipe('Tile',at,to,.056,n=8)
        p.pipe('Limestone',(at[0],-.481,at[2]),at,.062,n=12)
    for x in (-.96,.96):
        fit(pot,(x,-.39,.003))
        plant(p,x,-.39,.143)
    for x in (-9.24,-7.8):
        fit(shelf,(x,3.93,.09))
        for j in range(4):
            p.box('Walnut',x,3.91,.255+.452*j,1.22,.369,.037)
            for k in range(4):
                p.box(('Jade','Canvas','Wine','Oak')[k],x-.45+k*.3,3.86,.33+.452*j,.28,.28,.119)


def cyclorama(p,x):
    # Curved seamless backdrop returns onto the studio floor with a 60 cm sweep.
    curve=[(1.92,.095)]+[(3.78+.6*sin(t*pi/32),.695-.6*cos(t*pi/32)) for t in range(17)]+[(4.38,3.43)]
    for (a,b),(c,d) in zip(curve,curve[1:]):
        p.face('Canvas',[(x-3.5,a,b),(x+3.5,a,b),(x+3.5,c,d),(x-3.5,c,d)])
    for t in range(38):
        def fold(i,z):return (x-3.36+i*.047,3.61+.105*sin(i*pi*.5),z)
        p.face('Wine',[fold(t,.14),fold(t+1,.14),fold(t+1,3.46),fold(t,3.46)])
    for k in range(3):
        y=1.08-.021*k
        p.pipe('Bronze' if k==2 else 'Iron',(x,y,1.47),(x,y+.021,1.47),.13-.014*k,n=32)
    p.pipe('Office',(x,1.035,1.47),(x,1.044,1.47),.079,n=32)


def studio(p,g,fit,lamp):
    # Reuse one professional kit window on the stair landing only.
    for i in range(3):
        z=4.38+3.78*i
        for prefix in ('wall_window_centered_','window_centered_'):
            fit(prefix+'small_01',(14.25,-.12,z),rise=1.26)
        fit('cornice_standard_standard_01',(14.25,-.12,z))
        p.box('Oak',12.75,3.48,z+.075,4.46,6.9,.15)
        p.box('Lime',12.75,7.04,z+1.89,4.5,.26,3.78)
        for side in (-1,1):
            p.box('Lime',12.75+side*2.15,3.54,z+1.89,.2,7.08,3.78)
            p.box('Stucco',12.75+side*1.872,.08,z+1.89,.744,.42,3.78)
        for x in (11.46,14.04):
            p.pipe('Iron',(x,1.04,z+.09),(x,3.8,z+1.99),.095,n=6)
            p.pipe('Iron',(x,3.8,z+1.99),(x,3.8,z+.09),.074)
        for k in range(10):
            p.box('Cast',12.75,1.11+.27*k,z+.2+.186*k,2.84,.289,.138)
    # Glazed north-light in the central roof. Ribbed lead flashing and rainwater heads.
    for j in range(3):
        x=-5.24+j*2.156
        g.face('Smoke',[(x,1.44,11.47),(x+2.11,1.44,11.47),(x+2.11,4.78,12.86),(x,4.78,12.86)])
        for u in (x,x+2.11):p.pipe('Patina',(u,1.44,11.47),(u,4.78,12.86),.046)
    for x in (-14.54,-6.01,1.98,10.31):
        p.pipe('Patina',(x,-.56,.21),(x,-.56,10.51),.064,n=14)
        revolve(p,'Patina',x,-.56,[(.064,10.32),(.166,10.46),(.166,10.65)],12)
        for z in (1.16,3.6,6.21,9.58):p.pipe('Steel',(x,-.56,z),(x,-.06,z),.025)
    for x in (-8.99,-3.01):
        fit(lamp,(x,-.12,2.57))
    # Steel-framed projecting bay on the left, with arched head and fluted apron.
    from frontage import arch
    arch(p,-10.5,-.67,9.16,3.62,1.4,.87,'Limestone','Stone')
    # Recessed curved steel support spanning the open bay. The joints in
    # the stone facing remain clear, the rear anchors carry each voussoir.
    def anchor(i):
        return (-10.5+3.72*cos(i*pi/21),.231,9.16+1.50*sin(i*pi/21))
    for i in range(21):
        p.pipe('Patina',anchor(i),anchor(i+1),.073,n=8)
    for side in (-1,1):
        p.pipe('Steel',anchor(0 if side>0 else 21),(-10.5+side*3.58,.21,9.06),.056)
    for k in range(25):
        x=-14.08+k*.298
        p.pipe('Jade',(x,-.53,4.49),(x,-.53,5.09),.026,n=8)
    for z in (4.48,5.11,9.14):
        p.box('Patina',-10.5,-.18,z,7.32,.91,.094)
    for side in (-1,1):
        x=-10.5+side*3.58
        p.box('Limestone',x,-.165,7.15,.183,.86,4.03)


def northlight(p,g):
    # Clerestory with a glazed uphill pitch and an opaque rear slope.
    profile=[(.26,10.57),(1.44,11.47),(4.78,12.86),(7.2,10.57)]
    for x in (-6.,2.):
        cheek=[(x,y,z) for y,z in profile]
        p.face('BlueBrick',cheek if x<0 else cheek[::-1])
    for k,((y,z),(v,h)) in enumerate(zip(profile,profile[1:])):
        runs=[(-6.,-5.24),(1.18,2.)] if k==1 else [(-6.,2.)]
        for a,b in runs:
            p.face('Tile',[(a,y,z),(b,y,z),(b,v,h),(a,v,h)])
        p.pipe('Patina',(-6.,y,z),(2.,y,z),.053)
    for k in range(5):
        x=-6.+k*2
        for (y,z),(v,h) in zip(profile,profile[1:]):
            p.pipe('Iron',(x,y,z-.09),(x,v,h-.09),.055,n=8)
        p.pipe('Iron',(x,.26,10.5),(x,7.2,10.5),.058,n=8)


def scrim(p,left,right,y,bottom,top,folds,dye,draw):
    """Pleated fabric suspended from a track. Gather towards a cord at waist level."""
    p.pipe('Bronze',(left-.08,y,top),(right+.08,y,top),.032)
    for x in (left,right):
        p.pipe('Iron',(x,y,top),(x,.61,top),.021)
    def at(i,t):
        phase=i*pi/4
        u=i/(8*folds)
        pull=draw*sin(pi*t)**2
        return (left+(right-left)*(u-pull*(u-.16)),
                y+(.08+.055*t)*cos(phase)+.174*t*t,
                top-(top-bottom)*t+.026*t*cos(phase))
    for i in range(8*folds):
        if i%8==0:p.pipe('Bronze',at(i,0),(at(i,0)[0],y,top),.016)
        for j in range(12):
            a,b=j/12,(j+1)/12
            p.face(dye,[at(i,b),at(i+1,b),at(i+1,a),at(i,a)])


def workrooms(p,lot):
    if lot==3:
        # Cutting room with short lengths of silk hung from the sample rack.
        for i,(l,r) in enumerate([(-9.6,-7.2),(-5.6,-4.2),(-1.79,1.66),(4.55,5.67),(7.,9.42)]):
            scrim(p,l,r,1.18,4.93 if i!=2 else 6.23,7.94,9 if i==2 else 6,
                  ('Canvas','Wine','Canvas','Jade','Canvas')[i],.68 if i in (1,3) else .12)
        for x in (-4.1,4.1):
            p.box('Oak',x,1.89,5.46,3.1,1.18,.094)
            for a in (-1.31,1.31):
                for b in (-.45,.45):p.box('Elm',x+a,1.89+b,4.965,.097,.097,.93)
            for i in range(3):
                p.pipe(('Canvas','Wine','Jade')[i],(x-.83+i*.32,1.52,5.65),(x-.83+i*.32,2.2,5.65),.146,n=16)
        return
    # West studio, suspended muslin; east studio, seamless paper drop
    # behind a pair of folding bounce boards. Leave the clerestory open.
    scrim(p,3.27,7.12,1.51,4.78,9.97,12,'Canvas',.53)
    scrim(p,8.41,9.75,1.45,4.78,9.97,6,'Wine',.33)
    scrim(p,-5.28,-2.76,1.42,5.02,9.95,11,'Canvas',.15)
    p.pipe('Steel',(-14.8,3.44,9.62),(-6.16,3.44,9.62),.058)
    p.pipe('Canvas',(-13.56,3.44,9.62),(-8.67,3.44,9.62),.147,n=20)
    p.face('Canvas',[(-13.5,3.31,4.53),(-8.72,3.31,4.53),(-8.72,3.31,9.62),(-13.5,3.31,9.62)])
    for x,side in [(-13.35,1),(-8.19,-1)]:
        a=(x,1.75,5.3)
        b=(x+side*.92,2.38,5.3)
        c=(b[0],b[1],7.99)
        d=(x,1.75,7.99)
        for start,end in [(a,b),(b,c),(c,d),(d,a),(a,(x,1.75,4.5))]:p.pipe('Iron',start,end,.032)
        p.face('Alloy',[a,b,c,d] if side>0 else [b,a,d,c])
    for x,z in [(-10.8,9.43),(6.4,9.65)]:
        p.pipe('Steel',(x,1.91,z),(x,1.91,10.42),.019)
        p.pipe('Jade',(x,1.91,z-.12),(x,1.91,z),.383,.114,24)
        p.pipe('Opal',(x,1.91,z-.14),(x,1.91,z-.12),.346,n=24)


def forecourt(lot):
    from model import Part
    p=Part()
    length,depth,drain=(24,7,3.54) if lot==3 else (32,9,-8.87)
    half=length/2
    p.box('Walk',0,(31-depth*2+.28)/2,-.139,length,30.72,.278)
    for i in range(length):
        x=i-half
        profile=[(0,-.206),(.28,-.206),(.28,.01),(.028,.01),(.01,.004),(0,-.014)]
        a,b=[[(u,v-depth,z) for v,z in profile] for u in (x+.003,x+.997)]
        p.face('Limestone',a[::-1])
        p.face('Limestone',b)
        for k in range(len(a)):p.face('Limestone',[a[k-1],a[k],b[k],b[k-1]])
    # Stagger the joints at the entrance and run the drain to the kerb.
    rows=round((depth-.72)/.59)
    for i in range(length):
        p.box('Limestone',i-half+.5,.5-depth,.002,.995,.428,.004)
    for j in range(rows):
        d=(depth-.74)/rows
        joints=[-half]+[-half+.8*i+.4*(j%2) for i in range(length*5//4) if i or j%2]+[half]
        for a,b in zip(joints,joints[1:]):
            p.box('Paving',(a+b)*.5,.72-depth+(j+.5)*d,.0025,b-a-.004,d-.004,.003)
    for i in range(13):
        p.box('Iron',drain+.04*i,.5-depth,.009,.019,.344,.011)
    p.write('SM_Forecourt'+str(lot))
