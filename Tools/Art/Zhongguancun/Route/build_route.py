"""Arc-length sampled original event route from the approved schematic, NOT navigation or geographic survey."""
from pathlib import Path
import math,json,sys,csv
P=[(650,951),(840,951),(935,921),(1000,868),(1040,809),(1008,747),(1048,675),(1018,590),(1050,490),(1010,405),(950,337),(850,305),(760,320),(670,353),(590,330),(515,302),(432,326),(397,385),(436,450),(406,516),(362,575),(404,642),(445,716),(417,760),(338,752),(254,745),(180,788),(164,842),(209,891),(280,874),(314,828),(360,852),(365,917),(310,953),(259,1000),(290,1067),(421,1069),(542,1051),(665,1070),(748,1069),(785,1036),(804,1003),(785,980)]
out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent;out.mkdir(exist_ok=True,parents=True)
def add(a,b):return (a[0]+b[0],a[1]+b[1])
def sub(a,b):return (a[0]-b[0],a[1]-b[1])
def mul(a,b):return (a[0]*b,a[1]*b)
def unit(a):
    l=math.hypot(*a);return mul(a,1/l)
def ease_line(q,p,d):return add(q,mul(unit(sub(p,q)),d))
# C1 corner rounding. Setback 45 pixels max and 1/3 of adjacent segment. Dense samples followed by exact arc length interpolation.
points=[P[0]]
for i,q in enumerate(P[1:-1],1):
    a,b=P[i-1],P[i+1]
    p0=ease_line(q,a,min(45,math.dist(q,a)/3));p2=ease_line(q,b,min(45,math.dist(q,b)/3));points.append(p0)
    for j in range(1,129):
        t=j/128;points.append(add(add(mul(p0,(1-t)**2),mul(q,2*t*(1-t))),mul(p2,t*t)))
points.append(P[-1])
dist=[0]
for a,b in zip(points,points[1:]):dist.append(dist[-1]+math.dist(a,b))
scale=8600/dist[-1];points=[((p[0]-P[0][0])*scale,(P[0][1]-p[1])*scale) for p in points];dist=[d*scale for d in dist]
rows=[];i=0
for s in range(8601):
    while i<len(dist)-2 and dist[i+1]<s:i+=1
    f=(s-dist[i])/(dist[i+1]-dist[i]);x,y=add(points[i],mul(sub(points[i+1],points[i]),f));rows.append((x,y))
def angle(a,b):return math.atan2(b[1]-a[1],b[0]-a[0])
def delta(a,b):return math.atan2(math.sin(b-a),math.cos(b-a))
head=[angle(rows[max(0,i-1)],rows[min(8600,i+1)]) for i in range(len(rows))]
# Five-metre centered heading derivative reduces discretization noise.
curv=[delta(head[max(0,i-2)],head[min(8600,i+2)])/(min(8600,i+2)-max(0,i-2)) for i in range(len(rows))]
def closest(p):
    target=((p[0]-P[0][0])*scale,(P[0][1]-p[1])*scale)
    i=min(range(len(rows)),key=lambda k:math.dist(rows[k],target));return i
# Segment boundaries nearest schematic corners; station is designed route, not true road mileage.
markers=[('Danling/start',0),('Zhongguancun S', closest(P[4])),('PekingU East',closest(P[8])),('Tsinghua West',closest(P[11])),('Yiheyuan',closest(P[17])),('Wanquanhe interchange',closest(P[25])),('Haidian South / Era',closest(P[38])),('Haidian Middle / finish',8600)]
# Smooth independent elevation humps, not a mapped overpass. Peak 9 m on interchange; underpass -4.5 m.
def bump(s,c,w,h):
    q=(s-c)/w
    return h*.5*(1+math.cos(math.pi*q)) if abs(q)<1 else 0.0
def z(s):
    return bump(s,5500,320,9)+bump(s,6430,240,-4.5)+bump(s,3990,580,7)
elev=[z(s) for s in range(8601)]
grade=[(elev[min(8600,i+1)]-elev[max(0,i-1)])/(min(8600,i+1)-max(0,i-1)) for i in range(8601)]
with (out/'route.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['station_m','x_m','y_m','z_m','heading_rad','curvature_1_per_m','grade'])
    for i,((x,y),a,k) in enumerate(zip(rows,head,curv)):w.writerow([i,round(x,6),round(y,6),round(elev[i],6),round(a,8),round(k,9),round(grade[i],8)])
# Detect nonadjacent near contacts on a spatial hash. Be conservative with separation beyond 70 m traveled.
cell=50;grid={};nearest=(float('inf'),None)
for i,(x,y) in enumerate(rows[::2]):
    station=i*2;cellx,celly=int(x//cell),int(y//cell)
    for gx in range(cellx-2,cellx+3):
        for gy in range(celly-2,celly+3):
            for j,px,py in grid.get((gx,gy),[]):
                if station-j<100:continue
                d=math.hypot(x-px,y-py)
                if d<nearest[0]:nearest=(d,(j,station))
    grid.setdefault((cellx,celly),[]).append((station,x,y))
maxk=max(map(abs,curv));m=min(math.dist(a,b) for a,b in zip(rows,rows[1:]));M=max(math.dist(a,b) for a,b in zip(rows,rows[1:]))
receipt={'length_m':8600,'sample_spacing_m':1,'sample_count':len(rows),'min_chord_m':m,'max_chord_m':M,'minimum_radius_m':1/maxk,'closest_nonlocal_sample_distance_m':nearest[0] if math.isfinite(nearest[0]) else None, 'nearby_stations_m':nearest[1], 'sections':markers,'width_m':18,'maximum_absolute_grade':max(map(abs,grade)), 'nearest_search_cells':5,'nearest_cell_size_m':cell,'max_curvature':maxk,'status':'geometry study; not engine integrated; curvature continuity and roadside offsets need further engineering'}
(out/'route_receipt.json').write_text(json.dumps(receipt,indent=2))
print(receipt)
assert m>.95 and M<1.01
assert nearest[0]>18,nearest
assert maxk*9<.5,maxk
assert max(map(abs,grade))<.055
