"""Metal offscreen environment review or independent staged game timings."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import statistics
import subprocess
import struct

root=Path(__file__).resolve().parents[1]
DIAGNOSTICS={
    'probe':'r.Lumen.ScreenProbeGather.Temporal 0',
    'ao':'r.Lumen.ScreenProbeGather.ShortRangeAO.Temporal 0',
    'specular':'ShowFlag.Specular 0',
    'tsr':'r.AntiAliasingMethod 0',
    'unclamped':'r.Lumen.ScreenProbeGather.Temporal.FastUpdateModeUseNeighborhoodClamp 0,r.Lumen.ScreenProbeGather.Temporal.FractionOfLightingMovingForFastUpdateMode 0.1',
}
def digest(file):
    with file.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def identity(project,folders=('Config','Content')):
    h=hashlib.sha256()
    for folder in folders:
        for file in sorted((project/folder).rglob('*')):
            if file.suffix not in ('.ini','.uasset','.cpp','.h','.inl','.cs'):continue
            h.update(str(file.relative_to(project)).encode())
            h.update(digest(file).encode())
    return h.hexdigest()

def stats(log):
    records={}
    for line in re.finditer(r'ZJ_STATS (\d+) (.*)',log):
        frame=int(line[1])
        if 185<=frame<=512:
            assert frame not in records
            records[frame]={k:float(v) for k,v in re.findall(r'(\w+)=([.\d]+)',line[2])}
    assert len(records)==328
    records=list(records.values())
    summary={}
    for key in ('game','render','gpu','wall'):
        data=sorted(r[key] for r in records)
        assert data[0]>0
        summary[key+'_ms']=[statistics.median(data),data[311]]
    summary['fps']=1000/statistics.mean(r['wall'] for r in records)
    summary['peak_rss_mib']=max(map(int,re.findall(r'rssMB=(\d+)',log)))
    summary['streaming_mib']=max(r['textureMB'] for r in records)
    summary['over_16ms']=sum(r['wall']>1000/60 for r in records)
    return summary

def run(args,hour,weather):
    version=re.search('^ProjectVersion=(.*)$',(root/'Config/DefaultGame.ini').read_text(),re.M)[1]
    short=version.split('+')[0]
    project=args.project.resolve()
    timing=bool(args.stage)
    job=f'{args.run}-{hour:02d}-{weather}'
    if args.diagnose:job='diagnostic-'+args.diagnose+'-'+job
    target=project/'outputs'/short
    frames=target/('videos' if args.cycle else 'screenshots')/job
    logdir=target/'logs'
    logdir.mkdir(parents=True,exist_ok=True)
    path=logdir/(job+'.log')
    if frames.exists() or path.exists():raise FileExistsError(job)
    if timing:
        game=args.stage.resolve()/'Mac/Rush.app/Contents/MacOS/Rush'
        command=[str(game),'-ZJTiming']
    else:
        engine=Path(os.getenv('UE_ROOT','/Users/Shared/Epic Games/UE_5.9'))
        game=project/'Binaries/Mac/libUnrealEditor-Rush.dylib'
        command=[str(engine/'Engine/Binaries/Mac/UnrealEditor-Cmd'),str(project/'Rush.uproject'),
                 '-game','-DisablePlugins=ModelContextProtocol,AndroidFileServer',
                 '-ini:EditorPerProjectUserSettings:[/Script/ModelContextProtocol.ModelContextProtocolSettings]:bAutoStartServer=False','-RushReview='+job]
        if args.cycle:command.append('-RushCycle')
        if args.diagnose:command.append('-ExecCmds='+DIAGNOSTICS[args.diagnose])
    command+=['-RenderOffScreen','-MetalOffscreenOnly','-NoSound','-unattended','-NoSplash','-NoLoadingScreen',
              '-NoScreenMessages','-NoP4','-NoCrashDialog','-windowed','-ResX=1600','-ResY=900','-ForceRes',
              '-CustomConfig=Extreme','-ZJClean','-RushCheck=5','-RushAssetCheck','-stdout','-FullStdOutLogOutput',
              f'-RushHour={hour}','-RushWeather='+weather,'-RushRate=0',f'-RushIntensity={args.intensity}']
    if args.look:command.append('-RushLook='+args.look)
    report=dict(look=args.look or 'baseline',configContent=identity(project),version=version,baseline='a5c53144a4c7277cbd5b31ce672693ed3cb30d1d',
                checkout=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),
                source=identity(project,('Source',)) if (project/'Source').is_dir() else None,
                binary=digest(game),command=command,platform='Metal offscreen',resolution=[1600,900],
                scale=120,quality='Extreme',diagnostic=args.diagnose,readback=not timing)
    if timing:
        stage=args.stage.resolve()
        build=stage.parent.parent
        if not (build/'Source').is_dir() or identity(build)!=report['configContent'] or identity(build,('Source',))!=report['source']:
            raise ValueError('Use the matching project and original Saved/StagedBuilds')
        report['containers']={str(p.relative_to(stage)):digest(p) for p in stage.rglob('*.utoc')}
        if not report['containers']:raise ValueError('Missing IoStore staging')
    print(job,flush=True)
    with path.open('x') as f:
        subprocess.run(command,cwd=project,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=900)
    log=path.read_text(errors='replace')
    for expected in ['RUSH ready | '+version+' |','ZJ scene ready=1','Ray tracing 1 | RHI Metal',
                     'r.ScreenPercentage:120','r.DynamicGlobalIlluminationMethod:1','r.ReflectionMethod:1','r.Shadow.Virtual.Enable:1','r.Lumen.HardwareRayTracing:1',
                     f'RUSH_ENV hour={hour:.4f} rate=0.000 rain={args.intensity if weather=="rain" else 0:.3f} snow={args.intensity if weather=="snow" else 0:.3f}']:
        if expected not in log:raise ValueError((job,expected))
    if args.look and ('RUSH_LOOK profile='+args.look) not in log:
        raise ValueError((job,'missing matching RUSH_LOOK'))
    bad=re.findall(r'.*(?:Error:|Failed to compile Material|Missing /Game/Zhongjie).*',log)
    if bad:raise ValueError(bad[:5])
    meshes=re.findall(r'RUSH_ASSET (\w+) uv=(\d+) exposure=(\d+) collision=(\d+)',log)
    expected={'SM_PrintWalk',*(f'SM_{kind}{lot}' for kind in ('Block','Pane') for lot in (2,3,4))}
    expected.update(p.stem for p in (project/'Content/Zhongjie').glob('SM_Forecourt*.uasset'))
    assert {m[0] for m in meshes}==expected,meshes
    report['meshes']={}
    for name,uv,mask,shapes in meshes:
        assert int(uv)>0 and int(mask)>0 and int(shapes)==0,(name,uv,mask,shapes)
        report['meshes'][name]=dict(uv=int(uv),exposureVertices=int(mask),simpleCollision=int(shapes))
    if timing:
        assert 'ZJ_STATS 515 ' in log and 'RUSH_SHOT' not in log and 'RUSH visual ' not in log
        for marker in ['systemresolution.resx="1600"','systemresolution.resy="900"','poolMB=6144']:
            if marker not in log:raise ValueError(marker)
        report.update(stats(log))
    else:
        shots=re.findall(r'RUSH_SHOT (\S+) (.+)',log)
        assert len(shots)==(241 if args.cycle else 10),len(shots)
        report['shots']={}
        if args.look and any(f' look={args.look} ' not in info for _,info in shots):
            raise ValueError((job,'shot look mismatch'))
        for name,info in shots:
            png=frames/(name+'.png')
            with png.open('rb') as f:
                assert struct.unpack('>II',f.read(24)[16:])==(1600,900)
            report['shots'][name]=dict(metadata=info,sha256=digest(png))
        assert len(report['shots'])==len(shots)
        if args.cycle:
            for i,(name,info) in enumerate(shots):
                assert name==f'cycle-{i:03}' and f'hour={(i/10)%24:.5f}' in info
        else:
            assert all(f'hour={hour:.5f}' in info for name,info in shots)
    path.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',type=str)
    parser.add_argument('--project',type=Path,default=root)
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--stage',type=Path)
    group.add_argument('--cycle',action='store_true')
    group.add_argument('--diagnose',choices=DIAGNOSTICS,help='Separate moving-layer diagnostics only')
    parser.add_argument('--hours',type=int,nargs='+',choices=range(24))
    parser.add_argument('--weather',nargs='+',choices=['clear','rain','snow'])
    parser.add_argument('--intensity',type=float,default=1.)
    parser.add_argument('--look',choices=['baseline','enhanced'],help='Explicit look for matched candidate comparisons')
    args=parser.parse_args()
    if args.cycle and args.hours:parser.error('Cycle starts at midnight')
    assert re.fullmatch('[a-zA-Z0-9_-]+',args.run) and 0<=args.intensity<=1
    for h in ([0] if args.cycle else args.hours or ([12,0] if args.stage else [6,12,18,0])):
        for w in args.weather or (['clear'] if args.cycle else ['clear','rain','snow']):
            run(args,h,w)
