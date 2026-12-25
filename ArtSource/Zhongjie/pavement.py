"""The crosswalk, lending library and tailor's spill-out. No gameplay actors."""
from model import Part, sin, cos, pi, tau


def cycle(p,x,y):
    def pt(a,z,d=0):return (x+a,y+d,z)
    for a in [-.54,.54]:
        def rim(j,r):return pt(a+r*cos(j*pi/24),.341+r*sin(j*pi/24))
        for j in range(48):
            p.pipe('Rubber',rim(j,.318),rim(j+1,.318),.024,n=7)
            p.pipe('Steel',rim(j,.29),rim(j+1,.29),.011,n=6)
            if j%2==0:p.pipe('Steel',pt(a,.341),rim(j,.293),.002,n=4)
        p.pipe('Iron',pt(a,.341,-.067),pt(a,.341,.067),.025)
    hub=pt(-.094,.301)
    top=pt(-.225,.818)
    head=pt(.36,.819)
    for a,c in [(pt(-.54,.341),top),(pt(-.54,.341),hub),(hub,top),(hub,pt(.39,.68)),
                (top,head),(pt(.54,.341),head),(head,pt(.32,.995))]:
        p.pipe('Jade',a,c,.022,n=9)
    p.pipe('Steel',top,pt(-.248,.935),.016)
    p.box('Iron',x-.232,y,.937,.237,.149,.052)
    p.pipe('Steel',pt(.32,.995,-.289),pt(.32,.995,.289),.016)
    for d in [-1,1]:
        p.pipe('Rubber',pt(.32,.995,d*.174),pt(.32,.995,d*.289),.021)
        p.pipe('Steel',hub,pt(-.094+d*.153,.301,d*.103),.016)
        p.box('Iron',x-.094+d*.153,y+d*.14,.301,.084,.107,.034)
    p.pipe('Steel',pt(-.094,.301,-.04),pt(-.094,.301,.04),.083,n=24)


def crossing(p):
    # Pedestrian pictogram facing the approaching lane. The posts run along
    # the pavement outside the dropped crossing, never inside a driving lane.
    b=p.box
    x,y=22.6,9.83
    p.pipe('Steel',(x,y,0),(x,y,3.6),.043,n=16)
    p.pipe('Iron',(x,y,0),(x,y,.2),.115,.095,16)
    b('Steel',x-.07,y,3.13,.066,.95,.95)
    b('Jade',x-.108,y,3.13,.015,.906,.906)
    p.face('Porcelain',[(x-.12,y-.402,2.816),(x-.12,y,3.526),(x-.12,y+.402,2.816)])
    def uv(a,z):return (x-.134,y+a,3.11+z)
    p.pipe('Iron',uv(0,.19),(x-.152,y,3.3),.051,n=16)
    for a,c in [((0,.12),(-.043,-.046)),((-.043,-.046),(.097,-.222)),
                ((-.043,-.046),(-.164,-.222)),((0,.09),(.128,-.008)),((0,.09),(-.154,.046))]:
        p.pipe('Iron',uv(*a),uv(*c),.027)
    for a in [20.9,22.6,28.41,30.14,31.87]:
        p.pipe('Iron',(a,9.54,0),(a,9.54,.923),.052)
        p.pipe('Steel',(a,9.54,.84),(a,9.54,.91),.056)
    for a,c in [(20.9,22.6),(28.41,31.87)]:
        for z in [.22,.78]:p.pipe('Iron',(a,9.54,z),(c,9.54,z),.032)
        for j in range(1,round((c-a)/.14)):
            t=a+.14*j
            p.pipe('Iron',(t,9.54,.22),(t,9.54,.78),.012,n=6)
    for j in range(9):
        a=23.92+.391*j
        b('Canvas',a,9.58,.006,.379,.49,.012)
        for k in range(5):
            for l in range(6):p.pipe('Bronze',(a-.14+k*.07,9.39+l*.074,.011),(a-.14+k*.07,9.39+l*.074,.018),.021,n=6)


def street():
    p=Part()
    crossing(p)
    # U racks perpendicular to pavement. Two free slots nearest the gate.
    for x in [45.6,46.44,47.28,48.12]:
        for y in [10.27,11.21]:p.pipe('Steel',(x,y,0),(x,y,.741),.031)
        p.pipe('Steel',(x,10.27,.741),(x,11.21,.741),.031)
    # Transform each bicycle onto its parking axis.
    for x,side in [(45.69,1),(47.19,-1)]:
        q=Part()
        cycle(q,0,0)
        for f,m in zip(q.f,q.ids):
            p.face(q.slots[m],[(x+side*q.v[i][1]/100,10.74+side*q.v[i][0]/100,q.v[i][2]/100) for i in reversed(f)])
    # Returns cabinet at the public library. Slot, hinged face and rain cap.
    p.box('Jade',52.91,15.46,.68,.94,.61,1.36)
    p.box('Steel',52.91,15.46,1.39,1.05,.78,.059)
    p.box('Iron',52.91,15.149,1.14,.734,.042,.13)
    p.box('Steel',52.91,15.103,1.24,.815,.143,.032)
    p.box('Iron',52.91,15.141,.519,.824,.042,.833)
    p.box('Jade',52.91,15.116,.519,.803,.025,.807)
    p.pipe('Bronze',(53.2,15.08,.67),(53.2,15.11,.67),.028)
    p.write('SM_ReadingWalk')
    p=Part()
    # The rest area belongs to the two scanned armchairs.
    p.pipe('Elm',(54.51,-14.62,0),(54.51,-14.62,.61),.123,.081,16)
    p.pipe('Oak',(54.51,-14.62,.61),(54.51,-14.62,.66),.36,n=32)
    for a in [54.35,54.62]:
        p.pipe('Porcelain',(a,-14.62,.66),(a,-14.62,.762),.043,.061,18)
    # Tailor's canvas cart. Bolts, spindles and a low work surface.
    for a in [61.24,62.56]:
        for y in [-14.19,-13.59]:
            p.pipe('Iron',(a,y-.03,.111),(a,y+.03,.111),.111,n=18)
            p.pipe('Oak',(a,y,.15),(a,y,1.01),.038)
    for z in [.26,.93]:p.box('Oak',61.9,-13.89,z,1.52,.71,.074)
    for j,m in enumerate(['Jade','Canvas','Wine']):
        y=-14.11+j*.218
        p.pipe(m,(61.28,y,1.074),(62.5,y,1.074),.106,n=20)
        p.pipe('Oak',(61.19,y,1.074),(62.58,y,1.074),.043)
    p.write('SM_TailorWalk')
