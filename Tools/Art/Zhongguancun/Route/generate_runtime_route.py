"""Generate the runtime route header from the committed 1 m candidate chainage.
No geographic survey or UE dependency. Keep this output deterministic.
"""
from pathlib import Path
import csv, math, hashlib, argparse

HERE=Path(__file__).resolve().parent
def generate(source, output):
    rows=list(csv.DictReader(source.open(newline="",encoding="utf-8")))
    assert len(rows)==8601
    entries=[]
    angle=0.; last=0.
    for i,r in enumerate(rows):
        assert int(r["station_m"])==i
        x,y,z,h,k,g=(float(r[key]) for key in ("x_m","y_m","z_m","heading_rad","curvature_1_per_m","grade"))
        assert all(math.isfinite(v) for v in (x,y,z,h,k,g))
        if i==0:angle=h
        else:angle+=math.atan2(math.sin(h-last),math.cos(h-last))
        last=h
        entries.append(f"    {{{x:.6f},{y:.6f},{z:.6f},{angle:.10f},{k:.9f},{g:.8f}}},")
    digest=hashlib.sha256(source.read_bytes()).hexdigest()
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(
        "#pragma once\n\n// Generated; see Tools/Art/Zhongguancun/Route/generate_runtime_route.py.\n"
        "// Source CSV SHA256: "+digest+"\n"
        "// Chainage in metres, unwrapped heading in radians. Original fictional event route.\n"
        "namespace RushZgc {\n"
        "struct FSample { double X,Y,Z,Heading,Curve,Grade; };\n"
        "inline constexpr int Length=8600;\n"
        "inline constexpr FSample Samples[]={\n"+"\n".join(entries)+"\n};\n"
        "static_assert(sizeof(Samples)/sizeof(Samples[0])==Length+1);\n"
        "}\n",encoding="utf-8",newline="\n")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,default=HERE/"route.csv")
    p.add_argument("--output",type=Path,default=HERE.parents[3]/"Source/Rush/RushZgcRouteData.h")
    a=p.parse_args();generate(a.source,a.output)
