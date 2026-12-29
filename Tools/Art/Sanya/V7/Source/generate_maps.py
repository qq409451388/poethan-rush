"""Original authored deterministic wear & footprint textures; no third party image."""
from PIL import Image, ImageDraw, ImageFilter
from pathlib import Path
import numpy as np, random, math, sys
from scipy.ndimage import gaussian_filter
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
R=np.random.default_rng(7047); rnd=random.Random(7047)
w,h=768,1536
Y,X=np.mgrid[0:h,0:w]
x=X/(w-1)*18-9;y=(h-1-Y)/(h-1)*72
def normalized(a): return (a-a.min())/max(1e-8,a.max()-a.min())
broad=normalized(gaussian_filter(R.random((h,w)),(20,6),mode='wrap'))
fine=normalized(gaussian_filter(R.random((h,w)),(1,1),mode='wrap'))
tyre=np.zeros((h,w),np.float32)
for i,center in enumerate((-7.55,-5.95,-3.05,-1.45,1.45,3.05,5.95,7.55)):
 shift=.075*np.sin(y*.25+i*1.8)+.05*np.sin(y*.81+i)
 tyre+=np.exp(-((x-center-shift)/(.27+.04*np.cos(y*.2-i)))**2)*(.28+.22*broad+.2*fine)
tyre*=.65+.35*np.sin(y*.14 + broad*2.0)**2
cr=Image.new('L',(w,h));d=ImageDraw.Draw(cr)
for k in range(43):
 # Haarline cracks from shoulders and sparse repaired transverse fissures.
 cx=rnd.randrange(w);cy=rnd.randrange(h)
 length=rnd.uniform(12,80) if k%6 else rnd.uniform(85,220)
 angle=rnd.uniform(-math.pi,math.pi)
 points=[(cx,cy)]
 for j in range(7):
  angle+=rnd.uniform(-.65,.65);cx+=math.cos(angle)*length/7;cy+=math.sin(angle)*length/7;points.append((cx,cy))
 d.line(points,fill=rnd.randint(100,220),width=rnd.choice((1,1,2,2,3)))
 if k%4==0:
  a=points[3];ang=angle+1.2;d.line((a,(a[0]+math.cos(ang)*length*.38,a[1]+math.sin(ang)*length*.38)),fill=120,width=1)
cr=np.asarray(cr.filter(ImageFilter.GaussianBlur(.45)),dtype=np.float32)/255
oil=np.zeros((h,w),np.float32)
for i in range(46):
 cx=rnd.choice((-6.75,-2.25,2.25,6.75))+rnd.uniform(-.9,.9);cy=rnd.uniform(0,72);sx=rnd.uniform(.08,.27);sy=rnd.uniform(.16,.9);val=rnd.uniform(.14,.40)
 oil+=val*np.exp(-(((x-cx)/sx)**2+((y-cy)/sy)**2))*(.55+.45*fine)
# Avoid an obvious repeating tile; feather the authored wear pattern at seam.
f=np.minimum(y,72-y);seam=np.clip(f/1.1,0,1)
arr=np.clip(np.stack([tyre,cr,oil],2)*seam[...,None],0,1)*255
Image.fromarray(arr.astype(np.uint8)).save(out/'SY_V7_RoadWear_RGB.png')
# Original etched footprint normal map, tile 4m. subtle heel-toe and faded tread.
n=512;Y,X=np.mgrid[0:n,0:n];xx=X/n*4;yy=(n-1-Y)/n*4
height=np.zeros((n,n),np.float32)
for i in range(13):
 cx=rnd.uniform(.35,3.65);cy=rnd.uniform(.35,3.65);a=rnd.uniform(0,math.pi*2);c,s=math.cos(a),math.sin(a)
 u=(xx-cx)*c+(yy-cy)*s;v=-(xx-cx)*s+(yy-cy)*c
 im=.7*np.exp(-((u+.08)/.085)**4-((v+.01)/.044)**4)+.85*np.exp(-((u-.058)/.09)**4-((v-.005)/.055)**4)
 tread=.88+.12*np.cos(u*210)
 height-=rnd.uniform(.002,.007)*im*tread
height=gaussian_filter(height,.7,mode='wrap')
dy,dx=np.gradient(height,4/n,4/n);nx=-dx;ny=dy;nz=np.ones_like(dx);den=np.sqrt(nx*nx+ny*ny+nz*nz)
norm=np.stack((nx/den,ny/den,nz/den),2)
Image.fromarray(np.clip((norm*.5+.5)*255,0,255).astype(np.uint8)).save(out/'SY_V7_SandFootprint_Normal.png')
