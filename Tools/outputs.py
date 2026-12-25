"""Rebuild the local, offline index of versioned RUSH outputs."""
import argparse
from html import escape
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'outputs'


def driving_clips(target):
    frames = target / 'videos/frames'
    encoder = shutil.which('ffmpeg')
    for name, start, stop in [('speed', 240, 405), ('bend', 510, 856)]:
        files = [frames / f'{name}-{i:03d}.png' for i in range(start, stop, 3)]
        if not all(p.is_file() and p.stat().st_size for p in files):
            raise SystemExit(f'连续截图缺帧，请检查 {frames}')
        if not encoder:
            print('未安装 ffmpeg，保留连续 PNG 序列。')
            continue
        out = target / 'videos' / (name + '.mp4')
        # The scripted drive steps twice at 120 Hz per rendered frame and
        # captures every third frame. Only encode, never synthesize frames.
        with subprocess.Popen([encoder, '-v', 'error', '-n', '-f', 'image2pipe',
                '-framerate', '20', '-c:v', 'png', '-i', 'pipe:0', '-an', '-c:v', 'libx264',
                '-crf', '14', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(out)],
                stdin=subprocess.PIPE) as process:
            for image in files:
                process.stdin.write(image.read_bytes())
            process.stdin.close()
            if process.wait():
                raise SystemExit(f'编码失败，请检查 {out}')


def capture(period, mode='screenshots', candidate=False, isolate=None):
    # Use an already compiled Development Editor. Never fall back to a visible launch.
    if sys.platform == 'darwin':
        default = '/Users/Shared/Epic Games/UE_5.9'
        binary = 'Mac/UnrealEditor-Cmd'
    elif sys.platform == 'win32':
        default = 'C:/Program Files/Epic Games/UE_5.9'
        binary = 'Win64/UnrealEditor-Cmd.exe'
    else:
        raise SystemExit('截图工具仅配置了 macOS 和 Windows。')
    engine = Path(os.environ.get('UE_ROOT', default)) / 'Engine/Binaries' / binary
    if not engine.is_file():
        raise SystemExit('请先设置 UE_ROOT 并编译 RushEditor。')
    config = (ROOT / 'Config/DefaultGame.ini').read_text(encoding='utf-8-sig')
    version = re.search(r'^ProjectVersion=(\d+\.\d+\.\d+)\+', config, re.M).group(1)
    target = OUTPUT / ('G03-A03' if candidate else version)
    dirs = {'screenshots':'screenshots/extreme', 'sequence':'videos/frames/extreme', 'diagnostics':'diagnostics', 'angles':'angles', 'timing':'timing'}
    driving = mode == 'driving'
    if driving and candidate:
        raise SystemExit('驾驶演示使用当前版本目录，请去掉 --candidate。')
    if driving and period != 'night':
        raise SystemExit('驾驶演示使用默认夜景。')
    screens = target / 'screenshots' if driving else target / dirs[mode] / period
    if isolate:
        if mode!='screenshots' or period!='night' or candidate:
            raise SystemExit('投影排查仅支持当前版本默认夜间模式')
        screens = target / 'isolation' / str({203:4240,249:4281,437:4460}[isolate])
    if driving and any((target / 'videos/frames').glob('*.png')):
        raise SystemExit('请先归档原有驾驶演示。')
    if any(screens.glob('*.png')):
        raise SystemExit(f'已存在截图，请先归档再重拍：{screens}')
    log = target / 'logs' / (('' if mode=='screenshots' else mode+'-') + period + '.log')
    if isolate:
        log = target / 'logs' / f'isolate-{isolate}.log'
    if log.exists():
        raise SystemExit(f'请先归档已有日志 {log}')
    log.parent.mkdir(parents=True, exist_ok=True)
    args = [str(engine), str(ROOT / 'Rush.uproject'), '-game', '-RenderOffScreen',
            '-MetalOffscreenOnly', '-NoSound', '-unattended', '-NoSplash', '-NoLoadingScreen',
            '-NoScreenMessages', '-NoP4', '-NoCrashDialog', '-windowed', '-ResX=1600',
            '-ResY=900', '-ForceRes', '-CustomConfig=Extreme', '-ZJClean', '-RushCheck=5',
            '-DisablePlugins=ModelContextProtocol,AndroidFileServer',
                 '-ini:EditorPerProjectUserSettings:[/Script/ModelContextProtocol.ModelContextProtocolSettings]:bAutoStartServer=False', '-stdout', '-FullStdOutLogOutput']
    if driving:
        args.remove('-ZJClean')
        args[args.index('-RushCheck=5')] = '-RushCheck=6'
    if isolate:
        args.append(f'-ZJShadow={isolate}')
    if candidate:
        args.append('-ZJCandidate')
    if mode in ('angles','timing'):
        args.append('-ZJ'+mode.title())
    if mode=='sequence':
        args.append('-ZJDense')
    if mode=='diagnostics':
        args.append('-ZJDiagnostic')
    if period == 'day':
        args.append('-ZJDay')
    with log.open('wb') as output:
        subprocess.run(args, cwd=ROOT, stdout=output, stderr=subprocess.STDOUT, check=True)
    images = list(screens.glob('*.png'))
    raw = log.read_text(errors='replace')
    expected = re.search(r'^ProjectVersion=(.+)$', config, re.M).group(1)
    if not driving and (f'RUSH ready | {expected} |' not in raw or 'ZJ scene ready=1' not in raw):
        raise SystemExit(f'版本或样板加载状态不符 {log}')
    if isolate:
        valid = len(images)==13 and all(k in raw for k in (
            'ZJ isolate restore','ZJ road control MI_Rubber','ZJ road control MI_Road'))
    elif driving:
        valid = len(images) == 12 and 'Review ghost round trip' in log.read_text(errors='replace')
        if valid:
            driving_clips(target)
    elif mode=='timing':
        valid = 'ZJ_STATS 515 ' in log.read_text(errors='replace')
    elif mode=='angles':
        valid = len(images)==8
    elif mode=='sequence':
        found = {int(i.name.split('-')[0]) for i in images}
        valid = set(range(156,513,4)).issubset(found)
    else:
        valid = len(images)==(12 if mode=='diagnostics' else 9)
    if not valid or any(p.stat().st_size == 0 for p in images):
        raise SystemExit(f'截图不全，请检查 {log}')


def href(path):
    return quote(path.relative_to(OUTPUT).as_posix())


def section(folder):
    readme = folder / 'README.md'
    title = readme.read_text(encoding='utf-8').splitlines()[0].lstrip('# ') if readme.is_file() else folder.name
    result = [f'<section id="v{folder.name}"><h2>{escape(title)}</h2>']
    files = sorted(p for p in folder.rglob('*') if p.is_file() and not p.name.startswith('.'))
    compare=folder/'compare.html'
    gallery=folder/'gallery.html'
    if gallery.is_file():
        result.append(f'<a class="file compare" href="{href(gallery)}">三店昼夜天气审查 ↗</a>')
    if compare.is_file():
        result.append(f'<a class="file compare" href="{href(compare)}">日夜实机对照 ↗</a>')
    for path in files:
        if path in (compare,gallery):
            continue
        if path.suffix.lower() in {'.md', '.json', '.log', '.txt', '.patch', '.html', '.csv'}:
            label = '版本说明 ↗' if path == readme else path.relative_to(folder).as_posix()
            result.append(f'<a class="file" href="{href(path)}">{escape(label)}</a>')
    media = {p.parent for p in files if p.suffix.lower() in {'.jpg','.jpeg','.png','.webp','.mp4','.mov','.webm'}}
    def priority(directory):
        top = directory.relative_to(folder).parts[:1]
        return (top==('iterations',), 'frames' in directory.parts, directory)
    for parent in sorted(media,key=priority):
        relative=parent.relative_to(folder)
        group=escape(relative.as_posix())
        collapsed='frames' in relative.parts or 'iterations' in relative.parts or any('-cycle-' in part for part in relative.parts)
        result.append((f'<details><summary>{group}</summary>' if collapsed else f'<h3>{group}</h3>')+'<div class="grid">')
        for p in files:
            if p.parent != parent:
                continue
            if p.suffix.lower() in {'.jpg','.jpeg','.png','.webp'}:
                result.append(f'<a href="{href(p)}"><img loading="lazy" src="{href(p)}" alt="{escape(p.stem)}">{escape(p.stem)}</a>')
            elif p.suffix.lower() in {'.mp4','.mov','.webm'}:
                result.append(f'<figure><video controls preload="metadata" src="{href(p)}"></video>{escape(p.stem)}</figure>')
        result.append('</div></details>' if collapsed else '</div>')
    result.append('</section>')
    return '\n'.join(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', choices=['day','night'], help='先静音离屏采集中街极致档')
    parser.add_argument('--candidate',action='store_true',help='G03-A03 候选，产出独立于正式版本')
    parser.add_argument('--mode', choices=['screenshots','sequence','diagnostics','angles','timing','driving'],default='screenshots',
                        help='定点、连续采样、渲染分层、侧视、计时或驾驶演示')
    parser.add_argument('--isolate',type=int,choices=[203,249,437],help='配合 --capture night 逐层检查车尾投影')
    args = parser.parse_args()
    if args.isolate and not args.capture:
        parser.error('--isolate 需要 --capture night')
    if args.capture:
        capture(args.capture,args.mode,args.candidate,args.isolate)
    OUTPUT.mkdir(exist_ok=True)
    folders = [p for p in OUTPUT.iterdir() if p.is_dir() and re.fullmatch(r'\d+(?:\.\d+){0,2}',p.name)]
    folders.sort(key=lambda p: (p.name.count('.'), *map(int,p.name.split('.'))), reverse=True)
    if (OUTPUT/'G03-A03').is_dir():
        folders.insert(0,OUTPUT/'G03-A03')
    nav = ' '.join(f'<a href="#v{p.name}">{p.name}</a>' for p in folders)
    html = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>RUSH · 版本产出</title>
<style>
body{margin:0 auto;padding:4vw 5vw;max-width:1440px;background:#09151f;color:#f3f6fa;font:16px/1.55 system-ui}
b{color:#dbff49;font:italic 950 38px system-ui}nav{position:sticky;top:0;background:#09151ff5;padding:14px 0;z-index:1}
a{color:inherit;text-decoration:none}nav a,.file{display:inline-block;padding:5px 12px;background:#192c3d;margin:2px 3px 3px 0}
.compare{background:#dbff49;color:#09131b;font-weight:bold}.compare:hover{background:#334a58}summary{cursor:pointer;padding:.65em 0}a:hover,a:focus{color:#dbff49}h2{font-size:23px;margin:0 0 12px}
h3,.file,.grid{color:#b4c7d7;font:14px/1.65 ui-monospace,monospace}
section{border-top:1px solid #2f4354;padding:26px 0 42px;scroll-margin-top:80px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr));gap:20px}
img,video{display:block;width:100%;height:auto;margin-bottom:4px}figure{margin:0}
</style><body><b>RUSH</b>　版本产出　·　点击画面查看原图<nav>""" + nav + '</nav>'
    index = OUTPUT / 'index.html'
    index.write_text(html+'\n'.join(section(p) for p in folders)+'</body></html>\n',encoding='utf-8')
    print(index)


if __name__ == '__main__':
    main()
