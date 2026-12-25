"""Review 12 environments in a local file. All tiles link to untouched PNGs."""
from pathlib import Path
from html import escape
import json
import hashlib
import re
import sys
from PIL import Image, ImageStat, ImageChops

def series(folder):
    previous=None
    result=[]
    for i,path in enumerate(sorted(folder.glob('cycle-*.png'))):
        with Image.open(path) as im:
            gray=im.convert('L')
            if previous:
                delta=ImageStat.Stat(ImageChops.difference(previous,gray)).mean[0]
            else:delta=0
            result.append(dict(frame=i,hour=i/10,mean=ImageStat.Stat(gray).mean[0],change=delta))
            previous=gray
    assert len(result)==241
    return result

def gallery(folder,run):
    config=(Path(__file__).resolve().parents[1]/'Config/DefaultGame.ini').read_text()
    version=re.search(r'^ProjectVersion=(.*)$',config,re.M)[1]
    out=['''<!doctype html><html lang=zh><meta charset=utf-8>
<title>中街 · 环境审查</title><style>
body{background:#161b20;color:#f3f3f1;font:16px system-ui;margin:3vw}
a{color:#9bd4d8}small{color:#afbdc2}section{display:grid;gap:1em;grid-template-columns:repeat(3,1fr)}
img,video{display:block;width:100%;margin:.5em 0}h2{margin:2em 0 .4em}
nav{position:sticky;top:0;background:#161b20;padding:.8em 0}nav a{margin-right:2em}
@media(max-width:720px){section{grid-template-columns:1fr}}
</style>''',f'<h1>中街 · {version}</h1><p>UE 5.9 · Metal 静音离屏 · 极致档 · 1600 × 900 · 120% · 候选，未验收</p>']
    def tile(p,label):
        assert (folder/p).is_file(),p
        return f'<div><a href="{p}"><img loading="lazy" src="{p}">{label}</a></div>'
    versions=set()
    assets=json.loads((Path(__file__).resolve().parents[1]/'ArtSource/Zhongjie/leases.json').read_text())
    out.append('<nav>'+''.join(f'<a href="#lot{a["lot"]}">{a["name"]}</a>' for a in assets)+'<a href="#chase">4281 m</a></nav>')
    out.append('<h2>实景参考 · 仅用于美术审查</h2><section>')
    for i in (5,2):
        out.append(tile(f'reference/Zhongjie_{i}.jpg','E2568 · CC0 · Wikimedia Commons'))
    out.append('</section><h2>固定机位 · 全天光照变化</h2>')
    if (folder/'videos/clock.mp4').exists():
        out.append('<video controls muted preload="metadata" src="videos/clock.mp4"></video><p>每帧 6 分钟 · 合成播放速度 15 FPS · 静音</p>')
    out.append('<p><a href="cycle.json">相邻帧亮度变化</a> · <a href="README.md">测量与已知问题</a></p>')
    poses={}
    def verify(p,meta):
        with (folder/p).open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=meta['sha256']:raise ValueError(p)
    def verify_build(meta):
        if (meta['version']!=version or meta.get('diagnostic') or not meta['readback']
                or len(meta['meshes'])!=9 or meta['resolution']!=[1600,900]
                or meta['scale']!=120 or meta['quality']!='Extreme'):
            raise ValueError('Unexpected build or diagnostic frame')
        versions.add((meta['binary'],meta['configContent'],meta['source']))
    def camera(key,name,shot):
        pose=shot['metadata'].split('station=')[1].split(' minEV=')[0]
        if poses.setdefault(name,pose)!=pose:
            raise ValueError((key,name,pose))
        path=f'screenshots/{key}/{name}.png'
        verify(path,shot)
        return path
    chase=[]
    for a in assets:
        slug=a['assetId'].split('.')[-1]
        out.append(f'<h2 id="lot{a["lot"]}">{a["name"]}</h2><p>{a["design"]}</p>')
        out.append('<h3>Blender · 白模和 Cycles 预览</h3><section>')
        out.append(tile('blender/blockout/'+a['assetId']+'.png','体量'))
        for p in sorted((folder/'blender'/slug).glob('*.png')):
            out.append(tile(p.relative_to(folder),p.stem))
        out.append('</section><h3>UE5 · 不同时段和天气</h3>')
        for hour,label in [(6,'日出'),(12,'正午'),(18,'黄昏'),(0,'深夜')]:
            for w,desc in [('clear','晴'),('rain','雨'),('snow','雪')]:
                key=f'{run}-{hour:02}-{w}'
                receipt='logs/'+key+'.json'
                meta=json.loads((folder/receipt).read_text())
                verify_build(meta)
                rain,snow=float(w=='rain'),float(w=='snow')
                state=f'hour={hour:.5f} rain={rain:.3f} snow={snow:.3f}'
                if len(meta['shots'])!=10 or any(state not in v['metadata'] for v in meta['shots'].values()):
                    raise ValueError(key)
                out.append(f'<p>{label} {hour:02} 时 · {desc}　<a href="{receipt}">相机及曝光</a></p><section>')
                for name in (slug+'-close',slug+'-mid','drive-'+str(a['drive'])):
                    path=camera(key,name,meta['shots'][name])
                    out.append(tile(path,escape(name)))
                if a==assets[0]:
                    path=camera(key,'drive-249',meta['shots']['drive-249'])
                    chase.append(tile(path,f'{hour:02} 时 · {desc}'))
                out.append('</section>')
    out.append('<h2 id="chase">4281 m · 行驶中</h2><section>'+''.join(chase)+'</section>')
    if (folder/'videos/night-drive.mp4').exists() and (folder/'night-drive.json').exists():
        rows=json.loads((folder/'night-drive.json').read_text())
        for row in rows:
            verify(row['path'],row)
        out.append('<h2>深夜连续驾驶</h2><video controls muted preload="metadata" src="videos/night-drive.mp4"></video>'
                   f'<p><a href="night-drive.json">{len(rows)} 张原始帧</a> · 每四帧采样 · 15 FPS 无声合成。</p>')
    if (folder/'perf.md').exists():
        out.append('<p><a href="perf.md">独立打包性能</a> · 表中耗时为中位数 / P95</p>')
    if (folder/'shadow_edges.csv').exists():
        out.append('<h2>深夜投影诊断 · 锁定车位</h2><p>两次独立构建，分别使用各自的夜间光照。'
                   '第三列只在候选中关闭轮胎贴片。<a href="shadow_edges.csv">全部分层测量</a></p>')
        for m in (4240,4281,4460):
            out.append(f'<h3>{m} m</h3><section>')
            lit=f'isolation/{m}/lit.png'
            out.append(tile('baseline/a5c5314/0.1.13/'+lit,'0.1.13'))
            out.append(tile(lit,version))
            out.append(tile(f'isolation/{m}/patches.png','诊断 · 关闭贴片'))
            out.append('</section>')
    if (folder/'temporal.json').exists():
        out.append('<h2>黄昏行驶 · Lumen 历史采样</h2><p><a href="temporal.json">车尾灰度剖面</a></p>')
        for name,rows in json.loads((folder/'temporal.json').read_text()).items():
            out.append('<section>')
            for entry,desc in zip(rows,['诊断 · 默认历史策略','候选 · 运动区域限制历史值']):
                out.append(tile(f'screenshots/{entry["run"]}/{name}.png',name+' · '+desc))
            out.append('</section>')
    key=run+'-cycle-00-clear'
    cycle=json.loads((folder/'logs'/(key+'.json')).read_text())
    verify_build(cycle)
    for i in range(241):
        name=f'cycle-{i:03}'
        meta=cycle['shots'][name]
        state=f'hour={(i/10)%24:.5f} rain=0.000 snow=0.000'
        if state not in meta['metadata'] or poses['drive-203']!=meta['metadata'].split('station=')[1].split(' minEV=')[0]:
            raise ValueError(name)
        verify(f'videos/{key}/{name}.png',meta)
    assert len(versions)==1,'mixed builds'
    out.append('</html>')
    (folder/'gallery.html').write_text('\n'.join(out))
    s=series(folder/'videos'/(run+'-cycle-00-clear'))
    (folder/'cycle.json').write_text(json.dumps(s,indent=2))
    print('Top adjacent changes:',sorted(s,key=lambda v:-v['change'])[:5])

if __name__=='__main__':gallery(Path(sys.argv[1]),sys.argv[2])
