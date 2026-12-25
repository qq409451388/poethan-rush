"""Summarise staged no-readback runs. Do not mix renders or configurations."""
import json
from pathlib import Path
import re
import sys
from environment import stats

def report(folder,run):
    version=re.search(r'^ProjectVersion=(.+)$',(Path(__file__).resolve().parents[1]/'Config/DefaultGame.ini').read_text(),re.M)[1]
    results={}
    builds=set()
    for hour in (12,0):
        for weather in ('clear','rain','snow'):
            key=f'{run}-{hour:02}-{weather}'
            path=folder/'logs'/key
            raw=path.with_suffix('.log').read_text(errors='replace')
            doc=json.loads(path.with_suffix('.json').read_text())
            if doc['version']!=version or doc['readback'] or 'RUSH_SHOT' in raw or 'RUSH visual ' in raw:
                raise ValueError(key)
            if len(doc['meshes'])!=9 or not doc['containers'] or doc.get('diagnostic'):
                raise ValueError('Incomplete packaged game '+key)
            state=f'RUSH_ENV hour={hour:.4f} rate=0.000 rain={float(weather=="rain"):.3f} snow={float(weather=="snow"):.3f}'
            if state not in raw or ('RUSH ready | '+version+' |') not in raw:
                raise ValueError('Mislabeled run '+key)
            for k,value in stats(raw).items():
                if doc.get(k)!=value:raise ValueError('Mismatched log '+key+' '+k)
            image=folder/'logs'/f'full-{hour:02}-{weather}.json'
            if image.is_file():
                frame=json.loads(image.read_text())
                if any(frame[k]!=doc[k] for k in ('source','configContent','version','resolution','quality','scale')):
                    raise ValueError('Game and render source differ '+key)
            builds.add(json.dumps({k:doc[k] for k in ('version','binary','source','configContent','platform','resolution','scale','quality','containers')},sort_keys=True))
            time=re.search(r'ZJ build ([\d.]+) ms',raw)
            load=re.search(r'ZJ mesh load (\d+) packages ([\d.]+) ms',raw)
            if not time or not load:raise ValueError('Missing startup statistics '+key)
            results[key]={k:doc[k] for k in ('game_ms','render_ms','gpu_ms','wall_ms','peak_rss_mib','fps','streaming_mib','over_16ms')}
            results[key].update(build_ms=float(time[1]),meshes=int(load[1]),meshLoad_ms=float(load[2]))
    if len(builds)!=1:raise ValueError('Mixed builds')
    profile=folder/'logs'/'diagnostics-night.log'
    samples={}
    if profile.exists():
        pattern=r'│\s+([0-9.]+) ms ┃\s+([^┃]*?)\s*┃\s*$'
        for line in profile.read_text(errors='replace').splitlines():
            match=re.search(pattern,line)
            if match and float(match[1])>=.5:
                samples.setdefault(match[2],[]).append(float(match[1]))
    path=folder/(run+'-summary.json')
    with path.open('x') as f:
        json.dump(dict(build=json.loads(builds.pop()),frames=[185,512],median_p95=results,
                       separateEditorDiagnosticGpuMs=samples),f,indent=2)
    print('| 场景 | 游戏线程 ms | 渲染线程 ms | GPU ms | 帧间隔 ms | 离屏 FPS | 峰值 MiB | 超时帧 / 328 |')
    print('|---|---|---|---|---|---|---|---|')
    for key,row in results.items():
        values=[key]+['%.2f / %.2f'%tuple(row[x+'_ms']) for x in ('game','render','gpu','wall')]
        print('| '+' | '.join(values+['%.2f'%row['fps'],str(row['peak_rss_mib']),str(row['over_16ms'])])+' |')

if __name__=='__main__':report(Path(sys.argv[1]),sys.argv[2])
