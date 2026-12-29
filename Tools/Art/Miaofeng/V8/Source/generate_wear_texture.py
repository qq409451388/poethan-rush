"""Original procedural texture mask; metre mapping U covers 11.6m and V repeats 120m.
R wheel-track, G cracks, B oil/patch dirt, generated with deterministic seed."""
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
from pathlib import Path
import random, math,sys
p=Path(sys.argv[1]);p.parent.mkdir(parents=True,exist_ok=True)
R=random.Random(826615);W,H=1024,2048
x=np.linspace(-5.8,5.8,W)[None,:];y=np.linspace(0,120,H)[:,None]
r=np.zeros((H,W))
for at in [-4.0,-1.8,1.8,4.0]:
 center=at+.07*np.sin(y*.7+at)+.11*np.sin(y*.12+at*3)
 r+=np.exp(-((x-center)/(.15+.04*np.sin(y*.43+at)))**2)*(.65+.24*np.sin(y*.31+at))
r=np.clip(r,0,1);r=(r*255).astype('uint8')
cr=Image.new('L',(W,H));d=ImageDraw.Draw(cr)
for i in range(125):
 x0=R.randrange(30,W-30);y0=R.randrange(H)
 length=R.randrange(10,140);theta=R.uniform(0,math.tau)
 pts=[(x0,y0)]
 for j in range(1,9):
  theta+=R.uniform(-.7,.7)
  pts.append((pts[-1][0]+math.cos(theta)*length/8,pts[-1][1]+math.sin(theta)*length/8))
 for offset in (-H,0,H): d.line([(a,b+offset) for a,b in pts],fill=R.randrange(60,230),width=R.randrange(1,4))
cr=cr.filter(ImageFilter.GaussianBlur(.45))
oil=Image.new('L',(W,H));d=ImageDraw.Draw(oil)
for i in range(220):
 a=R.randrange(50,W-50);b=R.randrange(H);rx=R.randrange(4,31);ry=R.randrange(7,65);f=R.randrange(18,130)
 for off in(-H,0,H):d.ellipse((a-rx,b-ry+off,a+rx,b+ry+off),fill=f)
oil=oil.filter(ImageFilter.GaussianBlur(5))
Image.merge('RGB',(Image.fromarray(r),cr,oil)).save(p)
