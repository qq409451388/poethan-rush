"""Measure the local shadow edge at three locked rear-view cameras. Needs Pillow."""
from pathlib import Path
import csv
import re
import statistics
import sys
from PIL import Image

# Vertical strips in original 1600x900 pixels. Avoid paint, tyres and the bumper.
STRIPS={4240:(203,755,721,841,845),4281:(249,510,655,594,749),4460:(437,928,677,1002,753)}
POSE=re.compile(r'ZJ isolate (\w+) at (.+?) contact=')


def measure(path,box):
    with Image.open(path) as im:
        assert im.size==(1600,900)
        region=im.crop(box).convert('L')
    values=[]
    for x in range(0,region.width-7,8):
        cols=region.crop((x,0,x+8,region.height))
        line=[sum(cols.getpixel((k,y)) for k in range(8))/8 for y in range(cols.height)]
        values.append(max(abs(b-a) for a,b in zip(line,line[6:])))
    return round(statistics.median(values),2)


def inspect(old,new):
    rows=[]
    for station,(frame,*box) in STRIPS.items():
        pose=None
        for root in (old,new):
            src=root/'isolation'/str(station)
            snapshots=POSE.findall((root/'logs'/f'isolate-{frame}.log').read_text(errors='replace'))
            if not snapshots or snapshots[-1][0]!='restore':raise ValueError(src)
            pose=pose or snapshots[0][1]
            for label,record in snapshots:
                if record!=pose:raise ValueError(f'Camera mismatch in {src}')
                rows.append((station,root.name,label,*box,measure(src/(label+'.png'),box)))
    with (new/'shadow_edges.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['station','build','layer','left','top','right','bottom','median_peak_6px_luma_step'])
        writer.writerows(rows)


if __name__=='__main__':
    inspect(Path(sys.argv[1]),Path(sys.argv[2]))
