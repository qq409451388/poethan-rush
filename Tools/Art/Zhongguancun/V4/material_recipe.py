"""Extract slot-complete preview PBR recipes from the actual packed Blender hero scene.
The UE graph is an approximate portable material, not a bake of all Blender nodes.
"""
import json,sys
from pathlib import Path
import bpy
out=Path(sys.argv[sys.argv.index('--')+1]);parent=Path(__file__).resolve().parent
hero=json.loads((out/'heroes/manifest.json').read_text())
slots={k for a in hero for k in a['material_slot_names']}
recipes={}
maps={
 'Tile_Ivory':('square_tiled_wall',2.,.55,.74,[[.26,.28,.27],[.75,.76,.71]]),
 'Tile_Gray':('square_tiled_wall',2.,.58,.72,[[.12,.14,.15],[.43,.48,.48]]),
 'Stone_Light':('concrete_wall_008',2.71,.55,.76,None),
 'Planter_Concrete':('concrete_wall_008',2.71,.70,.86,None),
 'Lobby_Stone':('concrete_wall_008',2.71,.36,.57,[[.075,.08,.08],[.28,.30,.31]]),
 'Sandstone':('concrete_wall_008',2.71,.53,.78,[[.23,.18,.14],[.58,.49,.34]]),
 'Stone_Gray':('concrete_wall_008',2.71,.64,.75,[[.10,.12,.13],[.36,.37,.36]]),
 'Brick_Russet':('brick_wall_07',1.7,.86,.81,None),
 'V4_ResidentialStone':('concrete_wall_008',2.71,.60,.78,[[.19,.15,.11],[.55,.45,.32]])}
lock=json.loads((parent/'textures/texture_lock.json').read_text())
for k in sorted(slots):
 m=bpy.data.materials[k];p=m.node_tree.nodes.get('Principled BSDF')
 c=list(p.inputs['Base Color'].default_value[:3]);rough=float(p.inputs['Roughness'].default_value);metal=float(p.inputs['Metallic'].default_value)
 r=dict(base_color_linear=c,roughness=rough,metallic=metal,mode='opaque',wet_snow=not any(q in k for q in ('Glass','Office_Lit','Lamp','Sign','Blind','Interior')))
 if k in maps:
  asset,metres,weight,rough,tint=maps[k]
  r.update(source=asset,uv_scale=2/metres,texture_weight=weight,roughness=rough,tint_range=tint,normal_strength=.60 if asset=='square_tiled_wall' else .80)
  r['maps']={slot:next(x['file'] for x in lock if x['asset']==asset and x['slot']==slot) for slot in ('Diffuse','nor_gl','arm')}
 if k=='Shop_Glass':r.update(mode='translucent',opacity=.24,wet_snow=False)
 elif 'Glass' in k:r.update(mode='coated_opaque',roughness=max(.065,min(.25,rough)),wet_snow=False)
 if 'Office_Lit' in k or k=='Lamp_Diffuser':r['emission_strength']=float(p.inputs['Emission Strength'].default_value)
 recipes[k]=r
# Existing CEC geometry is retained; original preview swatches give fallback material color.
# CEC has not been remade by V5 and no scanned PBR maps are silently assigned.
swatches=json.loads((parent.parent/'UE/material_swatches.json').read_text())
old=json.loads((parent.parent/'UE/preview_import_manifest.json').read_text())
cec=next(x for x in old if x['asset_id']=='ZGC_DANLING_CEC_HERO')
# Load actual CEC once in fresh Blender process for exact slots rather than guessing;
# this stage manifest is built by assemble_import_manifest.py.
(out/'material_recipes.json').write_text(json.dumps(recipes,indent=2))
print('Extracted',len(recipes),'hero material recipes; CEC slot fallback assembled separately')
