"""Local review of matching original UE captures. Requires Pillow for the measurements."""
import argparse
import csv
import json
import re
import statistics
import subprocess
from pathlib import Path

from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs'
STATS=re.compile(r'ZJ_STATS (\d+) wall=([.\d]+) game=([.\d]+) render=([.\d]+) gpu=([.\d]+) rssMB=(\d+) textureMB=(\d+) poolMB=(\d+)')
SHOTS=re.compile(r'RUSH visual (\S+.png) at ([\d.]+)m ([\d.]+)km/h')

def measure(path):
    # Two road rectangles clear of the car, kerbs and sky. Includes any
    # crosswalk paint and repairs inside the fixed region.
    with Image.open(path) as image:
        assert image.size==(1600,900),path
        regions=[image.crop(box).convert('L') for box in [(38,686,414,874),(1276,673,1563,870)]]
        hist=[a+b for a,b in zip(*(region.histogram() for region in regions))]
        return round(sum(i*n for i,n in enumerate(hist))/sum(hist),1),round(100*sum(hist[245:])/sum(hist),2)

def perf(text):
    # Exclude the 3 frames after each readback. GPU, game and render overlap.
    frames=[list(map(float,row)) for row in STATS.findall(text)]
    shots=[int(n.split('-')[0]) for n,_,_ in SHOTS.findall(text)]
    steady=[row for row in frames if 185<=row[0]<=512 and not any(0<=row[0]-k<=3 for k in shots)]
    if not steady:return {}
    def metrics(i):
        v=sorted(row[i] for row in steady)
        return [round(statistics.median(v),2),v[int(.95*len(v))]]
    return dict(n=len(steady),wall=metrics(1),game=metrics(2),render=metrics(3),gpu=metrics(4),
                peakResidentMiB=max(row[5] for row in frames),streamingMiB=max(row[6] for row in frames),
                poolMiB=max(row[7] for row in frames))

def movie(folder,period):
    # Only evenly spaced frames. The extra station shots would change speed.
    images=folder/'videos/frames/extreme'/period
    frames=[next(images.glob(f'{n:03d}-drive-*.png')) for n in range(156,513,4)]
    movie=folder/'videos'/f'{period}-15fps.mp4'
    with subprocess.Popen(['ffmpeg','-v','error','-n','-f','image2pipe','-framerate','15','-c:v','png',
        '-i','pipe:0','-an','-c:v','libx264','-crf','14','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],stdin=subprocess.PIPE) as enc:
        for f in frames:enc.stdin.write(f.read_bytes())
        enc.stdin.close()
        if enc.wait():raise RuntimeError(movie)

def comparison_movie(old,new,period):
    # Keep every original pixel. Side by side is one continuous stream, so
    # seeking and loop playback cannot drift between versions.
    runs=[]
    for version in (old,new):
        folder=OUT/version
        log=folder/'logs'/f'sequence-{period}.log'
        marks=SHOTS.findall(log.read_text(errors='replace'))
        runs.append([m for m in marks if 156<=int(m[0][:3])<=512 and int(m[0][:3])%4==0])
    expected=list(range(156,513,4))
    if runs[0]!=runs[1] or [int(m[0][:3]) for m in runs[0]]!=expected:
        raise ValueError(f'{period}: mismatched replay frames, stations or speeds')
    files=[]
    for version in (old,new):
        folder=OUT/version
        for name,_,_ in runs[0]:
            with Image.open(folder/'videos/frames/extreme'/period/name) as frame:
                if frame.size!=(1600,900):raise ValueError(name)
        target=folder/'videos'/f'{period}-15fps.mp4'
        if not target.exists():movie(folder,period)
        files.append(str(target))
    destination=OUT/new/'videos'/f'{period}-compare.mp4'
    subprocess.run(['ffmpeg','-v','error','-n','-i',files[0],'-i',files[1],
                    '-filter_complex','hstack=inputs=2','-an','-c:v','libx264',
                    '-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(destination)],check=True)

def review(old,new):
    for version in (old,new):
        assert re.fullmatch(r'\d+\.\d+\.\d+',version)
    root=OUT/new
    rows=[]
    stats={}
    frames=[]
    for period in ['night','day']:
        before,after=[(OUT/v/'logs'/f'{period}.log').read_text(errors='replace') for v in (old,new)]
        assert SHOTS.findall(before)==SHOTS.findall(after) and len(SHOTS.findall(after))==9,period
        stats[period]=perf(after)
        for file,dist,speed in SHOTS.findall(after):
            pair=[OUT/v/'screenshots/extreme'/period/file for v in (old,new)]
            for f in pair:
                with Image.open(f) as img:assert img.size==(1600,900)
            if 'drive' in file:
                rows.append([period,file,dist,speed,*measure(pair[0]),*measure(pair[1])])
            frames.append(dict(period=period,name=file,dist=dist,speed=speed))
    with (root/'road.csv').open('w',newline='') as out:
        w=csv.writer(out)
        w.writerow(['period','frame','m','km/h','old_mean','old_pct_ge245','new_mean','new_pct_ge245'])
        w.writerows(rows)
    (root/'performance.json').write_text(json.dumps(stats,indent=2)+'\n')
    page=(Path(__file__).parent/'review.html').read_text()
    passes={'Lit':'正常着色','BaseColor':'底色','WorldNormal':'世界法线','Roughness':'粗糙度',
            'Metallic':'金属度','PreTonemapHDRColor':'色调映射前','Diffuse':'关闭镜面',
            'Indirect':'关闭直接光','NoSky':'关闭天空光','NoGI':'关闭 GI','Direct':'关闭 GI 与天空光'}
    common={k:v for k,v in passes.items() if all((OUT/s/'diagnostics/night'/(k+'.png')).exists() for s in (old,new))}
    page=page.replace('PASS_LIST',json.dumps(common,ensure_ascii=False))
    if not common:page=re.sub('<label>4240 m .*?</label>','<select id="passes" hidden></select>',page)
    if not (root/'diagnostics/night/MaterialAO.png').exists():
        page=re.sub('<a href="diagnostics/night/MaterialAO.png">.*?</a>','',page)
    clips=[]
    for period,title in [('night','夜间'),('day','白天')]:
        path=f'videos/{period}-compare.mp4'
        if (root/path).exists():
            clips.append(f'<h3>{title}　{old} 左 · {new} 右</h3><video controls loop muted preload="metadata" src="{path}"></video>'
                         f'<a href="../{old}/videos/{period}-15fps.mp4">{old} 单独播放</a> '
                         f'<a href="videos/{period}-15fps.mp4">{new} 单独播放</a>')
    page=page.replace('<!--MOVIES-->',''.join(clips))
    (root/'compare.html').write_text(page.replace('OLD_VERSION',old).replace('NEW_VERSION',new).replace('FRAME_LIST',json.dumps(frames,ensure_ascii=False)))
    print(stats)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before')
    parser.add_argument('after')
    parser.add_argument('--movie',choices=['night','day'])
    parser.add_argument('--pair',choices=['night','day'])
    a=parser.parse_args()
    if a.movie:movie(OUT/a.after,a.movie)
    elif a.pair:comparison_movie(a.before,a.after,a.pair)
    else:review(a.before,a.after)
