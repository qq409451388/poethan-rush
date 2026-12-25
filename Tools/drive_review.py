"""Inspect original dense Zhongjie frames and optionally encode a silent 15 Hz review."""
import argparse
import json
from pathlib import Path
import re
import subprocess
from PIL import Image, ImageStat, ImageChops

from environment import digest


def analyse(archive,period):
    source=archive/'videos/frames/extreme'/period
    log=(archive/'logs'/('sequence-'+period+'.log')).read_text(errors='replace')
    if 'ZJ scene ready=1' not in log or 'RUSH ready | '+archive.name+'+' not in log:
        raise ValueError('Missing ready state or version mismatch')
    # Regular audit shots and menu frames coexist with the every-fourth-frame run.
    files={}
    for name in re.findall(r'RUSH visual (\d+-drive-\d+m\.png) at ',log):
        frame=int(name.split('-')[0])
        if frame<156 or frame%4:continue
        if frame in files:raise ValueError('Duplicate frame '+name)
        files[frame]=source/name
    if not files or max(files)<512 or sorted(files)!=list(range(156,max(files)+1,4)):
        raise ValueError('Incomplete drive')
    previous=None
    report=[]
    for i,p in sorted(files.items()):
        with Image.open(p) as im:
            if im.size!=(1600,900):raise ValueError(p)
            gray=im.convert('L')
        roi=gray.crop((450,600,1150,850))
        delta=0 if previous is None else ImageStat.Stat(ImageChops.difference(roi,previous)).mean[0]
        previous=roi
        report.append(dict(frame=i,path=str(p.relative_to(archive)),mean=ImageStat.Stat(gray).mean[0],
                           deltaRear=delta,sha256=digest(p)))
    return report


def encode(archive,report,target):
    cmd=['ffmpeg','-v','error','-n','-framerate','15','-f','image2pipe','-c:v','png','-i','-',
         '-an','-c:v','libx264','-pix_fmt','yuv420p','-crf','17','-movflags','+faststart',str(target)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for row in report:
            proc.stdin.write((archive/row['path']).read_bytes())
        proc.stdin.close()
        if proc.wait():raise RuntimeError(target)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    parser.add_argument('--period',choices=('day','night'),default='night')
    parser.add_argument('--video',action='store_true')
    args=parser.parse_args()
    rows=analyse(args.archive,args.period)
    key=args.period+'-drive'
    with (args.archive/(key+'.json')).open('x') as stream:
        json.dump(rows,stream,indent=2)
    print(len(rows),'frames. Inspect:',[r['frame'] for r in sorted(rows,key=lambda r:-r['deltaRear'])[:8]])
    if args.video:
        encode(args.archive,rows,args.archive/'videos'/(key+'.mp4'))
