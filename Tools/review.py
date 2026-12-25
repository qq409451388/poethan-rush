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
                fps=round(1000/statistics.mean(row[1] for row in steady),2),
                peakResidentMiB=max(row[5] for row in frames),streamingMiB=max(row[6] for row in frames),
                poolMiB=max(row[7] for row in frames))

def clip_path(folder,period,through_exit):
    # Keep the previous 6 second reference clip intact.
    suffix='-through-exit' if through_exit else ''
    return folder/'videos'/f'{period}{suffix}-15fps.mp4'


def movie(folder,period,through_exit=False):
    # Only evenly spaced frames. The extra station shots would change speed.
    images=folder/'videos/frames/extreme'/period
    frames=[next(images.glob(f'{n:03d}-drive-*.png')) for n in range(156,537 if through_exit else 513,4)]
    movie=clip_path(folder,period,through_exit)
    with subprocess.Popen(['ffmpeg','-v','error','-n','-f','image2pipe','-framerate','15','-c:v','png',
        '-i','pipe:0','-an','-c:v','libx264','-crf','14','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],stdin=subprocess.PIPE) as enc:
        for f in frames:enc.stdin.write(f.read_bytes())
        enc.stdin.close()
        if enc.wait():raise RuntimeError(movie)

def has_exit(folder):
    return all(any((folder/'videos/frames/extreme'/t).glob('536-drive-*.png')) for t in ('day','night'))


def comparison_movie(old,new,period):
    # Keep every original pixel. Side by side is one continuous stream, so
    # seeking and loop playback cannot drift between versions.
    through_exit=has_exit(OUT/new) and has_exit(OUT/old)
    last=536 if through_exit else 512
    runs=[]
    for version in (old,new):
        folder=OUT/version
        log=folder/'logs'/f'sequence-{period}.log'
        marks=SHOTS.findall(log.read_text(errors='replace'))
        runs.append([m for m in marks if 156<=int(m[0][:3])<=last and int(m[0][:3])%4==0])
    expected=list(range(156,last+1,4))
    if runs[0]!=runs[1] or [int(m[0][:3]) for m in runs[0]]!=expected:
        raise ValueError(f'{period}: mismatched replay frames, stations or speeds')
    files=[]
    for version in (old,new):
        folder=OUT/version
        for name,_,_ in runs[0]:
            with Image.open(folder/'videos/frames/extreme'/period/name) as frame:
                if frame.size!=(1600,900):raise ValueError(name)
        target=clip_path(folder,period,through_exit)
        if not target.exists():movie(folder,period,through_exit)
        files.append(str(target))
    destination=OUT/new/'videos'/f'{period}-compare.mp4'
    subprocess.run(['ffmpeg','-v','error','-n','-i',files[0],'-i',files[1],
                    '-filter_complex','hstack=inputs=2','-an','-c:v','libx264',
                    '-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(destination)],check=True)

def review(old,new):
    for version in (old,new):
        assert version=='G03-A03' or re.fullmatch(r'\d+\.\d+\.\d+',version)
    if old==new:raise ValueError('Identical comparison folders')
    root=OUT/new
    through_exit=has_exit(root) and has_exit(OUT/old)
    rows=[]
    stats={}
    frames=[]
    for period in ['night','day']:
        def stations(v):
            # Some merged builds have only a dense log. Match the separately
            # archived station files by name and verify period, version and count.
            log=OUT/v/'logs'/f'{period}.log'
            if not log.exists():log=log.with_name(f'sequence-{period}.log')
            raw=log.read_text(errors='replace')
            if v!='G03-A03' and f'RUSH ready | {v}+' not in raw:
                raise ValueError(f'Wrong build in {log}')
            names={p.name for p in (OUT/v/'screenshots/extreme'/period).glob('*.png')}
            return raw,[m for m in SHOTS.findall(raw) if m[0] in names]
        before,old_marks=stations(old)
        after,marks=stations(new)
        if old_marks!=marks or len(marks)!=9:raise ValueError(f'Unmatched stations for {period}')
        stats[period]=perf(after)
        if new=='G03-A03' or (root/'logs'/f'packaged-{period}.log').exists():
            stats[period]={'editor_stations':stats[period],'baseline_stations':perf(before)}
            baseline=OUT/old/'logs'/f'packaged-{period}.log'
            if baseline.exists():
                raw=baseline.read_text(errors='replace')
                data=perf(raw)
                if f'RUSH ready | {old}+' not in raw or SHOTS.search(raw) or data.get('n')!=328:
                    raise ValueError(baseline)
                stats[period]['baseline_packaged']=data
            for source in ['timing','packaged']:
                timing=root/'logs'/f'{source}-{period}.log'
                if not timing.exists():continue
                raw=timing.read_text(errors='replace')
                data=perf(raw)
                required=['ZJ scene ready=1','r.ScreenPercentage:120',
                          'r.Shadow.Virtual.Enable:1','r.DynamicGlobalIlluminationMethod:1',
                          'r.ReflectionMethod:1','poolMB=6144']
                if source=='packaged' and new!='G03-A03':required.append(f'RUSH ready | {new}+')
                if source=='packaged':required.append('Ray tracing 1 | RHI Metal')
                if not all(item in raw for item in required) or data.get('n')!=328 or SHOTS.search(raw):
                    raise ValueError(f'incomplete or invalid timing run: {timing}')
                stats[period][source]=data
        for file,dist,speed in marks:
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
    if through_exit:
        page=page.replace('每段 6 秒','每段 6.4 秒，含 4544 m 出口')
    clips=[]
    def panel(title,items):
        if not all((root/p).is_file() for p,_ in items):return
        clips.append(f'<h3>{title}</h3><div class="angles">')
        for path,label in items:
            clips.append(f'<div>{label}<a href="{path}"><img style="aspect-ratio:auto" loading="lazy" src="{path}" alt="{label}"></a></div>')
        clips.append('</div>')
    panel('明远书局 · 外形与用材',[
        ('reference/Zhongjie_5.jpg','沈阳中街实景 · E2568 · 仅供参考'),
        ('blender/corner.png','独立模型 · Blender Cycles 预览'),
        ('angles/day/4262m.png','UE 游戏实拍 · 白天')])
    for t,title in [('day','日'),('night','夜')]:
        panel(f'明远书局 · 同机位{title}景',[
            (f'../{old}/angles/{t}/4260m.png',old),(f'angles/{t}/4260m.png',new)])
    panel('4281 m · 夜间冻结诊断 · 只遮掉指定层',[
        (f'isolation/4281/{name}.png',label) for name,label in [
            ('lit','原始着色'),('patches','关闭轮胎接触'),('carShadow','关闭车辆投影'),
            ('streetShadow','关闭路灯投影'),('specular','关闭镜面'),('matteRoad','替换哑光路面')]])
    for period,title in [('night','夜间'),('day','白天')]:
        path=f'videos/{period}-compare.mp4'
        if (root/path).exists():
            name=clip_path(root,period,through_exit).name
            clips.append(f'<h3>{title}　{old} 左 · {new} 右</h3><video controls loop muted preload="metadata" src="{path}"></video>'
                         f'<a href="../{old}/videos/{name}">{old} 单独播放</a> '
                         f'<a href="videos/{name}">{new} 单独播放</a>')
    if (root/'angles').is_dir():
        views={4261:'明远书局近景',4262:'明远书局中景',4260:'明远书局',4274:'奉天书店',4283:'福顺绸缎',4303:'东明表行',4312:'盛京照相馆',4475:'大城百货'}
        for station,shop in views.items():
            paths=[f'angles/{period}/{station}m.png' for period in ('day','night')]
            if all((root/f).exists() for f in paths):
                clips.append(f'<h3>{station} m　{shop} · 白天与夜间</h3><div class="angles">')
                for f in paths:
                    clips.append(f'<a href="{f}"><img loading="lazy" src="{f}" alt="{shop}"></a>')
                clips.append('</div>')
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
    if a.movie:movie(OUT/a.after,a.movie,has_exit(OUT/a.after))
    elif a.pair:comparison_movie(a.before,a.after,a.pair)
    else:review(a.before,a.after)
