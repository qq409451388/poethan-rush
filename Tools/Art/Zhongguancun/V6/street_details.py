"""Original non-brand parked vehicle silhouettes and urban furniture.
All dimensions metres. Batch writes real mesh with UV/exposure. Off-course art only.
"""
from math import pi,sin,cos,tau
from mathutils import Vector
def build_vehicle(B,tr,paint,style=0,scale=1.0):
 # Different saloon/fastback/wagon roof sections, actual body and wheels.
 sections=[(-2.28,.60,.33,.72),(-2.05,.78,.26,.84),(-1.70,.89,.26,.87),(-.95,.91,.26,1.00),(.86,.88,.26,.95),(1.62,.86,.26,.82),(2.03,.76,.28,.79),(2.22,.58,.36,.68)]
 P=lambda x,y,z:tr@Vector((x*scale,y*scale,z*scale))
 V=[];F=[];N=16
 for xx,rad,lo,hi in sections:
  for j in range(N):
   a=tau*j/N;V.append(tuple(P(xx,rad*cos(a),.09+lo+(hi-lo)*(.5+.5*sin(a)))))
 for j in range(len(sections)-1):
  for k in range(N):F.append((j*N+k,j*N+(k+1)%N,(j+1)*N+(k+1)%N,(j+1)*N+k))
 F.extend([tuple(reversed(range(N))),tuple((len(sections)-1)*N+j for j in range(N))]);B.add(paint,V,F,True)
 rings=[(-1.22,.67,.98),(-.76,.70,1.36),(-.29,.66,1.54),(.64,.65,1.53),(1.09,.69,1.14),(1.24,.71,.96)]
 if style==1:rings=[(-1.46,.74,.98),(-1.15,.76,1.32),(-.45,.69,1.44),(.48,.66,1.43),(1.13,.68,1.11),(1.28,.71,.96)]
 if style==2:rings=[(-1.50,.73,.98),(-1.31,.75,1.52),(-.65,.72,1.61),(.55,.69,1.56),(1.08,.71,1.17),(1.25,.74,.96)]
 for i in range(len(rings)-1):
  a,b=rings[i],rings[i+1]
  for side in (-1,1):
   B.add('V5_CarGlass',[tuple(P(a[0],side*a[1],.09+a[2])),tuple(P(b[0],side*b[1],.09+b[2])),tuple(P(b[0],side*.76,1.02)),tuple(P(a[0],side*.76,1.02))],[(0,1,2,3)])
  B.add(paint if i==2 else 'V5_CarGlass',[tuple(P(a[0],-a[1],.09+a[2])),tuple(P(b[0],-b[1],.09+b[2])),tuple(P(b[0],b[1],.09+b[2])),tuple(P(a[0],a[1],.09+a[2]))],[(0,1,2,3)])
 for dx in (-1.43,1.40):
  for side in (-1,1):
   B.rod('V5_CarTire',P(dx,side*.72,.36),P(dx,side*.99,.36),.33*scale,24)
   B.rod('Aluminum',P(dx,side*.996,.36),P(dx,side*1.007,.36),.205*scale,16)
   for j in range(6):
    a=j*tau/6;B.rod('Metal_Charcoal',P(dx+.03*cos(a),side*1.01,.36+.03*sin(a)),P(dx+.17*cos(a),side*1.01,.36+.17*sin(a)),.016*scale,8)
 # Local detailed lamps, mirrors, door seams. World transforms from route.
 heading=tr.to_euler().z
 for side in (-1,1):
  for m,x,y,z,w,d,h in [('V5_CarLamp',2.04,side*.55,.83,.21,.38,.13),('V5_CarTail',-2.06,side*.55,.77,.18,.44,.14),(paint,.70,side*.91,1.23,.25,.25,.09),('Aluminum',-.40,side*.91,1.00,.22,.05,.045)]:
   B.box(m,*P(x,y,z),w*scale,d*scale,h*scale,heading)
  B.rod('Metal_Charcoal',P(.10,side*.82,1.06),P(.14,side*.74,1.51),.035*scale,8)
 B.box('Metal_Charcoal',*P(2.16,0,.62),.09*scale,.75*scale,.16*scale,heading)
 B.box('Sign_White',*P(-2.21,0,.60),.025*scale,.44*scale,.12*scale,heading)
def shelter(B,tr):
 p=lambda x,y,z:tr@Vector((x,y,z))
 a=tr.to_euler().z
 def box(m,x,y,z,w,d,h):B.box(m,*p(x,y,z),w,d,h,a)
 box('Paving',0,0,.075,6.8,2.15,.15)
 for x in (-2.90,0,2.90):
  for y in (-.79,.70):B.rod('Metal_Charcoal',p(x,y,.15),p(x,y,2.87),.055,10)
 box('V6_SilverPanel',0,0,2.94,6.35,1.89,.16)
 box('Shop_Glass',0,.70,1.51,5.65,.07,2.62)
 for x in (-2.9,2.9):box('Shop_Glass',x,0,1.51,.07,1.29,2.62)
 box('V6_SilverPanel',0,.31,.53,4.43,.47,.09)
 for x in (-1.65,1.65):box('Metal_Charcoal',x,.31,.31,.08,.42,.45)
 box('V6_WhiteSign',2.9,-.30,1.65,.08,.70,1.15)
 box('V6_CharcoalFin',2.94,-.30,1.65,.02,.62,.98)
 # Abstract timetable panel, no fake transit branding.
 for j in range(6):box('Sign_White',2.96,-.30,1.28+j*.12,.04,.42,.025)
