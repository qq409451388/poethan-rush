"""Isolated single-lease FBX export. Never reuse a previous job directory."""
import os
from pathlib import Path
import sys

dest=Path(sys.argv[1]).resolve()
lot=int(sys.argv[2])
assert lot in (2,3,4)
os.environ['ZJ_GEOMETRY']=str(dest/'geometry')
dest.mkdir(parents=True,exist_ok=True)
assert not any((dest/'geometry').glob(f'SM_*{lot}.fbx'))
walk='SM_PrintWalk' if lot==2 else f'SM_Forecourt{lot}'
assert not (dest/'geometry'/(walk+'.fbx')).exists()
import blocks
line,=[row for row in (blocks.SRC/'ZhongjieLots.inl').read_text().splitlines() if row.startswith(f'ZJ_LOT({lot},')]
_,_,_,width,_,floors,bays,kind,shop,label=line[7:-1].split(',')
blocks.block(lot,float(width),int(floors),int(bays),kind,shop,label)
