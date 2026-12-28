"""Portable exact FBX candidate manifest and UE-friendly PBR approximations.
Uses original locked source images, separate channels or packed ARM, not exported Blender shader bytecode."""
import json,hashlib,copy,sys
from pathlib import Path
D=Path(__file__).resolve().parents[1];Z=D.parent;Art=Z.parent
# arguments allow author-side recovered source packages; repository native defaults
SRC=Path(sys.argv[1]) if len(sys.argv)>1 else Z
R6=json.loads((SRC/'V6/material_recipes.json').read_text())
L4=json.loads((SRC/'V4/textures/texture_lock.json').read_text())
F=json.loads((D/'furniture_source_lock.json').read_text())
locks={x['file']:dict(file=x['file'],bytes=x['bytes'],md5=x['md5'],url=x['url'],license='CC0') for x in L4}
for f in F['files']:
 name=Path(f['path']).name
 if '/textures/' in f['path']:locks[name]=dict(file=name,bytes=f['size'],md5=f['md5'],url=f['url'],license='CC0')
assets=[]
for group in ('props','heroes','corridor'):
 p=D/'fbx'/group;manifest=json.loads((p/'manifest.json').read_text());verified={q['asset']:q for q in json.loads((p/'verification.json').read_text())}
 for e in manifest:
  v=verified[e['asset']];assert v['pass_roundtrip'] and v['zero_degenerate_faces']==0 and e['sha256']==v['sha256'] and e['triangles']==v['triangles']
  assets.append(dict(asset_id=e['asset'],file='fbx/'+group+'/'+e['file'],sha256=e['sha256'],triangle_count=e['triangles'],bounds_m=e['bounds_m'],pivot_m=e['pivot_game_m'],slots=e['materials'],group=group))
slots=sorted({x for e in assets for x in e['slots']});recipes={}
for k in slots:
 if k in R6:recipes[k]=copy.deepcopy(R6[k])
# Actual tactile stone and paving maps are inherited from verified packed CC0 concrete_pavement_02.
pav=dict(base_color_linear=[.29,.29,.26],roughness=.84,metallic=0,mode='opaque',wet_snow=True,texture_weight=.88,normal_strength=.7,uv_scale=1.,maps={'Diffuse':'concrete_pavement_02_diff_2k.jpg','nor_gl':'concrete_pavement_02_nor_gl_2k.jpg','arm':'concrete_pavement_02_arm_2k.jpg'})
recipes['Paving']=pav
recipes['V8_TactilePaving']={**copy.deepcopy(pav),'base_color_linear':[.72,.46,.10],'texture_tint':[.85,.52,.12],'texture_weight':1.,'normal_strength':.40}
recipes['V8_WornPaint']=dict(base_color_linear=[.56,.57,.53],roughness=.77,metallic=0,mode='opaque',wet_snow=True,portable_note='Blender wear-mask holes and small paint variation remain in .blend; UE material is a conservative opaque approximation.')
# New original interior material slots use the same packed CC0 maps as their source swatches.
derived={
 'V8_LobbyAccent':('Red_Awning',[.36,.07,.036],.51,0),
 'V8_LobbyBookBlue':('Ceramic_Shop',[.07,.18,.30],.71,0),
 'V8_LobbyBookTan':('Ceramic_Shop',[.38,.29,.16],.71,0),
 'V8_LobbyCream':('Stone_Light',[.68,.65,.57],.57,0),
 'V8_LobbyDark':('Metal_Charcoal',[.055,.062,.069],.44,.45),
 'V8_LobbyGlass':('Shop_Glass',[.15,.21,.23],.12,.02),
 'V8_LobbyLight':('Lamp_Diffuser',[.93,.85,.67],.32,0),
 'V8_LobbyMutedGreen':('Ceramic_Shop',[.10,.22,.16],.68,0),
 'V8_LobbyPaper':('Sign_White',[.74,.70,.61],.73,0),
 'V8_LobbySign':('Sign_White',[.80,.76,.66],.46,0),
 'V8_LobbyTerracotta':('Ceramic_Shop',[.31,.095,.055],.64,0),
 'V8_LobbyWood':('Wood',[.22,.095,.035],.55,0)}
for k,(orig,c,r,m) in derived.items():
 a=copy.deepcopy(R6[orig]);a.update(base_color_linear=c,roughness=r,metallic=m)
 if 'maps' in a:a['texture_weight']=min(.52,a.get('texture_weight',.6));a['wet_snow']=False if k.startswith('V8_Lobby') else a.get('wet_snow',True)
 if k=='V8_LobbyGlass':a.update(mode='translucent',opacity=.28,wet_snow=False)
 if k=='V8_LobbyLight':a.update(emission_strength=1.1,wet_snow=False)
 recipes[k]=a
# Actual source props material slots use UV0 atlases untouched, exact named channels.
for key in slots:
 if key in recipes:continue
 maps={}
 for role,suffix in [('Diffuse','diff'),('nor_gl','nor_gl'),('rough','rough'),('metal','metal'),('alpha','alpha')]:
  cand=[f for f in locks if f.startswith(key+'_'+suffix+'_1k.')]
  if cand:assert len(cand)==1,(key,cand);maps[role]=cand[0]
 assert {'Diffuse','nor_gl','rough'}<=set(maps),(key,maps)
 recipes[key]=dict(base_color_linear=[1,1,1],roughness=.65,metallic=0,mode='masked' if 'alpha' in maps else 'opaque',wet_snow=True,two_sided='alpha' in maps,normal_strength=1.,texture_weight=1.,uv_scale=1.,maps=maps)
assert set(recipes)==set(slots),(set(recipes)-set(slots),set(slots)-set(recipes))
for k,r in recipes.items():
 if k in ('V6_CurtainBlue','V6_GlassShade') or k.startswith('V8_LobbyGlass'):r['coated_note']='Portable shader is approximate; Blender reflection/weather node graph retained in .blend.'
used={f for r in recipes.values() for f in r.get('maps',{}).values()};assert all(f in locks for f in used)
receipt=json.loads((D/'company_v8b_receipt.json').read_text())
placement=dict(scope='isolated editor asset candidate; no automatic actor placement or live track replacement',coordinate_convention='Authored Blender metres. UE candidate imports must verify orientation and 100cm/m actual bounds before any placement. Hero source pivots are zero; static group pivots are recorded individually.',hero_replacements=receipt['replaced_hero_assets'],source_props=receipt['updated_prop_placements'],real_tree_replacements=receipt['tree_replacements'],new_planter_shrubs=receipt['planter_shrubs'],static_groups=[dict(asset=e['asset_id'],pivot_m=e['pivot_m'],yaw_rad=0,scale=1) for e in assets if e['group']=='corridor'])
(D/'preview_manifest.json').write_text(json.dumps(assets,indent=2)+'\n');(D/'preview_material_recipes.json').write_text(json.dumps(recipes,indent=2,sort_keys=True)+'\n');(D/'preview_texture_lock.json').write_text(json.dumps([locks[f] for f in sorted(used)],indent=2)+'\n');(D/'preview_placements.json').write_text(json.dumps(placement,indent=2)+'\n')
print(len(assets),'actual FBX;',len(recipes),'explicit slots;',len(used),'locked source textures')
