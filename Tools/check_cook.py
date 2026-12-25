"""Compare loose Mac cook and the original package set before IoStore staging."""
import argparse
from pathlib import Path
import json

root=Path(__file__).resolve().parents[1]


def check(cooked):
    expected={p.stem for p in (root/'Content/Zhongjie').glob('*.uasset')}
    if not expected:raise ValueError('No source packages')
    folder=cooked/'Rush/Content/Zhongjie'
    missing=[]
    for name in sorted(expected):
        for ext in ['uasset','uexp']:
            path=folder/f'{name}.{ext}'
            if not path.is_file() or not path.stat().st_size:missing.append(path.name)
    print(json.dumps(dict(source=len(expected),files=len(expected)*2,missing=missing),indent=2))
    if missing:raise SystemExit(1)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path,nargs='?',default=root/'Saved/Cooked/Mac')
    check(parser.parse_args().folder)
