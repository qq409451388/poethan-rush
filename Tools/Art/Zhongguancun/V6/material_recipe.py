"""Generate portable subset of new hero material recipes from actual material source."""
import bpy,json,sys
from pathlib import Path
base=Path(__file__).resolve().parent
out=Path(sys.argv[sys.argv.index('--')+1]);r=json.loads((base.parent/'V4/material_recipes.json').read_text())
source={'V6_Sandstone':'Stone_Light','V6_BrownBase':'Lobby_Stone','V6_CurtainBlue':'Glass_Blue','V6_GlassShade':'Glass_Grey','V6_SilverPanel':'Steel_Satin','V6_CharcoalFin':'Metal_Charcoal','V6_WarmOffice':'Office_Lit','V6_RedSign':'Sign_White','V6_WhiteSign':'Sign_White'}
entries=json.loads((base/'fbx/manifest.json').read_text());slots={k for e in entries for k in e['materials']}
for k in slots:
 m=bpy.data.materials[k];p=m.node_tree.nodes.get('Principled BSDF')
 a=dict(r[source[k]])
 a.update(base_color_linear=list(p.inputs['Base Color'].default_value[:3]),roughness=max(.05,min(1,float(p.inputs['Roughness'].default_value))),metallic=float(p.inputs['Metallic'].default_value))
 if 'maps' in a:
  a['base_color_linear']=list(m.diffuse_color[:3]);a['roughness']=r[source[k]]['roughness']
 if k=='V6_WarmOffice':a['emission_strength']=float(p.inputs['Emission Strength'].default_value)
 if k in ['V6_CurtainBlue','V6_GlassShade']:a.update(mode='coated_opaque',wet_snow=False,roughness=max(.065,min(.25,a['roughness'])))
 r[k]=a
(out/'material_recipes.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
