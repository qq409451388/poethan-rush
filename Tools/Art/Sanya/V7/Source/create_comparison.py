"""Assemble real matched camera captures only, never generate scenery."""
from PIL import Image,ImageFont,ImageDraw
from pathlib import Path
import sys,json,hashlib
root=Path(sys.argv[1]);cameras=sys.argv[2].split(',');p=root/'ActualBlenderCaptures'
before={x['camera']:x for x in json.loads((p/'render_before_receipt.json').read_text())};after={x['camera']:x for x in json.loads((p/'render_after_receipt.json').read_text())}
w,h=960,540;pad=20;g=18
cw=w*2+g+pad*2;ch=100+len(cameras)*(h+48)+pad
im=Image.new('RGB',(cw,ch),(16,22,30));d=ImageDraw.Draw(im)
font_path='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';ft=lambda sz:ImageFont.truetype(font_path,sz)
d.text((pad,14),'RUSH 三亚 V7｜真实 Cycles 离屏固定机位对照',font=ft(38),fill=(242,248,255))
d.text((pad,64),'35mm / 1.2m / 960×540 / OIDN；V6b原光照材质 → V7综合光照材质及几何，非UE',font=ft(23),fill=(180,205,218))
for i,cam in enumerate(cameras):
 b=before[cam];a=after[cam]
 assert all(b[k]==a[k] for k in ('location','rotation_euler','lens_mm','camera_height_m','pixels','samples'))
 for j,item in enumerate((b,a)):
  path=p/item['image'];assert hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256']
  y=100+i*(h+48);x=pad+j*(w+g)
  im.paste(Image.open(path).convert('RGB').resize((w,h)),(x,y));d.text((x,y+h+5),f"{'V6b 原场景与光照' if j==0 else 'V7 新场景与光照'}｜{cam.replace('SY_V7_','')}｜{item['samples']} samples",font=ft(22),fill=(200,220,235))
out=root/'RUSH_Sanya_V7_Cycles_实际前后对比.jpg';im.save(out,quality=92,subsampling=0)
print(out,out.stat().st_size)
