"""Exercise the real missing-mesh fallback in an isolated game copy on Mac."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from environment import digest, identity, root


def check():
    config=(root/'Config/DefaultGame.ini').read_text()
    version=re.search('^ProjectVersion=(.*)$',config,re.M)[1]
    archive=root/'outputs'/version.split('+')[0]/'diagnostics'/'missing-bookshop'
    archive.mkdir(parents=True,exist_ok=False)
    project=Path(tempfile.mkdtemp(dir=root/'Saved',prefix='missing-bookshop-'))
    for name in ('Config','Binaries'):
        shutil.copytree(root/name,project/name)
    shutil.copytree(root/'Content',project/'Content',ignore=shutil.ignore_patterns('SM_Block2.uasset'))
    shutil.copyfile(root/'Rush.uproject',project/'Rush.uproject')
    engine=Path(os.getenv('UE_ROOT','/Users/Shared/Epic Games/UE_5.9'))
    command=[str(engine/'Engine/Binaries/Mac/UnrealEditor-Cmd'),str(project/'Rush.uproject'),
             '-game','-DisablePlugins=ModelContextProtocol,AndroidFileServer',
             '-ini:EditorPerProjectUserSettings:[/Script/ModelContextProtocol.ModelContextProtocolSettings]:bAutoStartServer=False',
             '-RenderOffScreen','-MetalOffscreenOnly','-NoSound','-unattended','-NoSplash','-NoLoadingScreen',
             '-NoScreenMessages','-NoP4','-NoCrashDialog','-windowed','-ResX=1600','-ResY=900','-ForceRes',
             '-CustomConfig=Extreme','-ZJClean','-RushCheck=5','-stdout','-FullStdOutLogOutput']
    log=archive/'fallback.log'
    with log.open('x') as stream:
        subprocess.run(command,cwd=project,stdout=stream,stderr=subprocess.STDOUT,check=True,timeout=600)
    raw=log.read_text(errors='replace')
    expected='Missing /Game/Zhongjie/SM_Block2.SM_Block2, using original street'
    for marker in ('RUSH ready | '+version+' |',expected,'ZJ scene ready=0 legacy lamps=1','active=16 total=16'):
        if marker not in raw:raise ValueError(marker)
    if any(expected not in line for line in raw.splitlines() if 'Error:' in line) or 'ZJ scene ready=1' in raw:
        raise ValueError(log)
    shots=project/'outputs'/version.split('+')[0]/'screenshots/original/night'
    if len(list(shots.glob('*.png')))!=9:raise ValueError(shots)
    for p in shots.glob('*.png'):
        shutil.copyfile(p,archive/p.name)
    doc=dict(version=version,binary=digest(project/'Binaries/Mac/libUnrealEditor-Rush.dylib'),
             source=identity(root,('Source',)),configContent=identity(project),command=command,
             omitted='SM_Block2',shots={p.name:digest(p) for p in archive.glob('*.png')})
    (archive/'fallback.json').write_text(json.dumps(doc,indent=2))
    print(archive,'Fallback at night OK')


if __name__=='__main__':
    check()
