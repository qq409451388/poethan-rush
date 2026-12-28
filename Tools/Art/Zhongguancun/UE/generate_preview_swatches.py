"""Deterministically convert material_swatches.json to the C++ preview table."""
from pathlib import Path
import argparse,json,hashlib,math

HERE=Path(__file__).resolve().parent
def generate(source, target):
    raw=source.read_bytes()
    values=json.loads(raw)
    out=['// Generated from Blender diffuse-color / Principled inputs. NOT baked PBR.',
         '// Source swatches SHA256: '+hashlib.sha256(raw).hexdigest(),
         '        static constexpr FSwatch Swatches[]={']
    for name, v in sorted(values.items()):
        assert name and all(c.isalnum() or c in '_ .' for c in name)
        assert len(v)==6 and all(math.isfinite(x) for x in v)
        out.append('            {TEXT("'+name+'"),'+','.join(f'{x:.6f}f' for x in v)+'},')
    out.append('        };')
    target.write_text('\n'.join(out)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,default=HERE/'material_swatches.json')
    p.add_argument('--output',type=Path,default=HERE.parents[3]/'Source/Rush/ZgcPreviewSwatches.inl')
    a=p.parse_args();generate(a.source,a.output)
