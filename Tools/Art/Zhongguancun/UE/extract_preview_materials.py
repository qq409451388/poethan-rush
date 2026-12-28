"""Extract simple slot swatches from authored .blend sources (not shader baking)."""
import bpy, json, sys
from pathlib import Path

def collect():
    out={}
    for m in bpy.data.materials:
        rgb=list(m.diffuse_color[:3]);rough=.5;metal=.0;glow=.0
        if m.use_nodes:
            p=next((n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED"),None)
            if p:
                rough=float(p.inputs["Roughness"].default_value)
                metal=float(p.inputs["Metallic"].default_value)
                inp=p.inputs.get("Emission Strength")
                if inp:glow=float(inp.default_value)
        out[m.name]=[round(float(v),6) for v in rgb+[rough,metal,glow]]
    return out

if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    target=Path(args[0])
    out=collect()
    for source in args[1:]:
        bpy.ops.wm.open_mainfile(filepath=source)
        # First scene's swatches are authoritative for shared names.
        for name,v in collect().items():out.setdefault(name,v)
    target.write_text(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True),encoding="utf-8")
