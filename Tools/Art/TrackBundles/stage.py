"""Source preflight -> UE editor import -> verified registry -> optional runtime smoke/launch."""
import argparse,json,os,platform,re,shutil,stat,struct,subprocess,sys,tempfile,uuid,zipfile
from contextlib import contextmanager
from pathlib import Path
from preflight import validate,COURSES,REPO,sha

def prepare(path):
    path=path.resolve()
    if path.suffix.lower()!='.zip':return validate(path)
    target=REPO/'TrackBundleSources';target.mkdir(exist_ok=True)
    temp=Path(tempfile.mkdtemp(prefix='.extract-',dir=target))
    try:
        with zipfile.ZipFile(path) as z:
            seen=set();files=z.infolist()
            if not files or sum(i.file_size for i in files)>10*1024**3:raise ValueError('empty/oversized archive')
            for i in files:
                # Reject Windows separators/drive syntax, traversal, symlinks,
                # duplicate names and case collisions before creating files.
                n=i.filename;p=Path(n)
                if not n or '\\' in n or ':' in n or p.is_absolute() or '..' in p.parts or stat.S_ISLNK(i.external_attr>>16) or n.casefold() in seen:
                    raise ValueError('unsafe ZIP member: '+n)
                seen.add(n.casefold())
                f=(temp/p).resolve()
                if not f.is_relative_to(temp):raise ValueError('ZIP traversal '+n)
                if i.is_dir():f.mkdir(parents=True,exist_ok=True);continue
                f.parent.mkdir(parents=True,exist_ok=True)
                with z.open(i) as src,f.open('xb') as dst:shutil.copyfileobj(src,dst)
        manifests=list(temp.rglob('manifest.json'))
        if len(manifests)!=1:raise RuntimeError('archive must contain exactly one manifest.json')
        p,m,rows=validate(manifests[0]);name,_,_=COURSES[m['course_id']]
        dest=target/name
        if dest.exists():raise RuntimeError('source destination exists; no overwrite: '+str(dest))
        relative=p.relative_to(temp);temp.rename(dest);return dest/relative,m,rows
    finally:
        if temp.exists():shutil.rmtree(temp)

@contextmanager
def editor_plugins(project):
    """Enable editor-only plugins for commandlet, restore exact bytes."""
    original=project.read_bytes();desc=json.loads(original)
    plugins=desc.setdefault('Plugins',[])
    for name in ('PythonScriptPlugin','EditorScriptingUtilities'):
        current=next((r for r in plugins if r.get('Name')==name),None)
        if current is None:plugins.append({'Name':name,'Enabled':True})
        else:current['Enabled']=True
    temporary=(json.dumps(desc,indent=2)+'\n').encode()
    project.write_bytes(temporary)
    try:yield
    finally:
        if project.read_bytes()!=temporary:raise RuntimeError('project modified concurrently; refusing overwrite; restore from clean checkout')
        project.write_bytes(original)

def png_size(path):
    with path.open('rb') as f:h=f.read(24)
    if len(h)<24 or h[:8]!=b'\x89PNG\r\n\x1a\n' or h[12:16]!=b'IHDR':raise RuntimeError('not a PNG capture: '+str(path))
    w,h=struct.unpack('>II',h[16:24])
    if w<128 or h<128:raise RuntimeError('invalid capture resolution')
    return [w,h]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest',type=Path,help='manifest.json or full source ZIP')
    p.add_argument('--ue-root',type=Path,default=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9' if platform.system()=='Windows' else '/Users/Shared/Epic Games/UE_5.9' if platform.system()=='Darwin' else '/opt/UnrealEngine')),help='UE 5.9 installation; defaults to UE_ROOT or platform usual path')
    group=p.add_mutually_exclusive_group()
    group.add_argument('--launch',action='store_true',help='explicitly open playable game window')
    group.add_argument('--verify-offscreen',action='store_true',help='render three stationary real UE samples; no visible game window')
    p.add_argument('--prepare-cook',action='store_true',help='local packaging config only after verified import')
    p.add_argument('--hour',type=float,default=12.);p.add_argument('--weather',choices=('clear','rain','snow'),default='clear')
    a=p.parse_args();sysname=platform.system();engine=a.ue_root.resolve()/'Engine'
    if sysname=='Windows':
        editor=engine/'Binaries/Win64/UnrealEditor-Cmd.exe';game=engine/'Binaries/Win64/UnrealEditor.exe'
        build=engine/'Build/BatchFiles/Build.bat';plat='Win64';prefix=['cmd.exe','/d','/c',str(build)]
    elif sysname=='Darwin':
        editor=engine/'Binaries/Mac/UnrealEditor-Cmd';game=engine/'Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor'
        build=engine/'Build/BatchFiles/Mac/Build.sh';plat='Mac';prefix=['bash',str(build)]
    else:
        editor=engine/'Binaries/Linux/UnrealEditor-Cmd';game=engine/'Binaries/Linux/UnrealEditor'
        build=engine/'Build/BatchFiles/Linux/Build.sh';plat='Linux';prefix=['bash',str(build)]
    if not editor.is_file() and game.is_file():editor=game
    if not editor.is_file() or not build.is_file() or ((a.launch or a.verify_offscreen) and not game.is_file()):
        raise RuntimeError('UE Editor/build binaries missing; set --ue-root to UE 5.9 (no source ZIP was extracted)')
    path,m,rows=prepare(a.manifest);name,_,_=COURSES[m['course_id']]
    project=REPO/'Rush.uproject';reg=REPO/'Content'/'TrackBundleRegistry'/(name+'.json')
    logs=REPO/'Saved'/'TrackBundleReports';logs.mkdir(parents=True,exist_ok=True)
    # Existing valid registry can be reviewed again without re-import, but
    # cannot authorize an unrelated or partially imported source.
    if not reg.exists():
        if (REPO/'Content'/'TrackBundles'/name).exists():raise RuntimeError('partial/existing import; fresh checkout required')
        env=dict(os.environ,RUSH_TRACK_BUNDLE_STAGE='1',RUSH_TRACK_BUNDLE_MANIFEST=str(path))
        cmd=[str(editor),str(project),'-run=pythonscript',f'-script={Path(__file__).resolve().with_name("import_bundle.py")}','-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities','-DisablePlugins=ModelContextProtocol,AndroidFileServer','-unattended','-NoSound','-NoSplash','-NoP4','-AllowCommandletRendering','-RenderOffscreen','-stdout','-FullStdOutLogOutput']
        if sysname=='Darwin':cmd.append('-MetalOffscreenOnly')
        with editor_plugins(project):
            subprocess.run([*prefix,'RushEditor',plat,'Development',f'-Project={project}','-WaitMutex','-NoHotReload'],cwd=REPO,check=True)
            with (logs/(name+'.log')).open('wb') as log:subprocess.run(cmd,cwd=REPO,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
    else:
        subprocess.run([*prefix,'RushEditor',plat,'Development',f'-Project={project}','-WaitMutex','-NoHotReload'],cwd=REPO,check=True)
    if not reg.exists():raise RuntimeError('editor produced no success registry; inspect Saved/TrackBundleReports')
    r=json.loads(reg.read_text())
    if r.get('status')!='editor_import_verified_candidate' or r.get('source_manifest_sha256')!=sha(path) or r.get('asset_count')!=len(m['assets']) or r.get('instance_count')!=len(rows):raise RuntimeError('editor registry mismatch; refuse launch')
    if a.prepare_cook:
        config=REPO/'Config'/'DefaultGame.ini';text=config.read_text(encoding='utf-8')
        base='+DirectoriesToAlwaysCook=(Path="/Game/M4")'
        if text.count(base)!=1:raise RuntimeError('packaging config anchor changed')
        additions=['+DirectoriesToAlwaysCook=(Path="/Game/TrackBundles")','+DirectoriesToAlwaysStageAsNonUFS=(Path="TrackBundleRegistry")']
        missing=[x for x in additions if x not in text]
        if missing:config.write_text(text.replace(base,base+'\n'+'\n'.join(missing),1),encoding='utf-8')
        print('Local packaging configuration updated, cook not run.')
    print(f'Editor import registry verified: {name}; visual/runtime acceptance pending.')
    common=[str(game),str(project),'-game','-ResX=1600','-ResY=900','-CustomConfig=Extreme','-RushTrackBundle',f'-RushBundleCourse={m["course_id"]}',f'-RushHour={a.hour}',f'-RushWeather={a.weather}']
    if a.launch:subprocess.run([*common,'-windowed'],cwd=REPO,check=True)
    if a.verify_offscreen:
        job=name+'-'+uuid.uuid4().hex;log=logs/(job+'.log')
        cmd=[*common,'-RenderOffscreen','-NoSound','-NoSplash','-unattended','-stdout','-FullStdOutLogOutput','-RushRate=0','-RushVerifyBundle',f'-RushBundleReview={job}']
        if sysname=='Darwin':cmd.append('-MetalOffscreenOnly')
        with log.open('wb') as dst:subprocess.run(cmd,cwd=REPO,stdout=dst,stderr=subprocess.STDOUT,check=True,timeout=600)
        txt=log.read_text(encoding='utf-8',errors='replace')
        marker=f'RUSH bundle candidate | {name} | {len(m["assets"])} assets | {len(rows)} instances'
        if marker not in txt or f'RUSH_BUNDLE_RUNTIME_SMOKE course={m["course_id"]} captures=3' not in txt:raise RuntimeError('actual runtime log/count marker missing: '+str(log))
        captures=[]
        for i in range(3):
            f=logs/job/f'station-{i}.png'
            captures.append({'path':str(f),'resolution':png_size(f),'sha256':sha(f)})
        (logs/(job+'.json')).write_text(json.dumps({'status':'actual UE stationary runtime load/capture smoke, not full drive/art acceptance','map':name,'hour':a.hour,'weather':a.weather,'asset_count':len(m['assets']),'instance_count':len(rows),'captures':captures},indent=2))
        print('Actual UE load and three stationary screenshots passed. Inspect '+str(logs/job)+'; full-route gameplay/performance/visual acceptance still pending.')
if __name__=='__main__':
    try:main()
    except (OSError,RuntimeError,ValueError,zipfile.BadZipFile,subprocess.CalledProcessError,subprocess.TimeoutExpired) as e:
        print('Track bundle stage failed: '+str(e),file=sys.stderr);raise SystemExit(1)
