"""After actual first render showed excessive blue/white homogeneous haze.
Keep user-requested volume density exactly .003; move bounded volume offshore
so road/promenade foreground receives direct sunny illumination, not blanket wash.
"""
import bpy,sys,json
from pathlib import Path
A=sys.argv[sys.argv.index('--')+1:];out=Path(A[0]).resolve();s=bpy.context.scene
fog=bpy.data.objects['SY_V7_Bounded_CoastalAtmosphere'];fog.location=(2250,-120,14);fog.dimensions=(1100,360,36)
bpy.ops.object.select_all(action='DESELECT');fog.select_set(True);bpy.context.view_layer.objects.active=fog;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
pr=next(q for q in fog.data.materials[0].node_tree.nodes if q.type=='PRINCIPLED_VOLUME');assert abs(pr.inputs['Density'].default_value-.003)<1e-6
pr.inputs['Color'].default_value=(.86,.90,.94,1);pr.inputs['Anisotropy'].default_value=.18
bg=next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs['Strength'].default_value=.28
sky=next(n for n in s.world.node_tree.nodes if n.type=='TEX_SKY');sky.dust_density=.35;s.view_settings.exposure=.20
mist=s.node_tree.nodes['SY_V7_MistPass_Horizon'];mist.inputs[2].default_value=(.58,.70,.80,1);factor=mist.inputs[0].links[0].from_node;factor.inputs[1].default_value=.16
rec=json.loads((out/'render_settings_receipt.json').read_text());r=rec['render'];r.update(volume_bounds_m=list(fog.dimensions),volume_center_m=list(fog.location),volume_density=pr.inputs['Density'].default_value,mist_weight=.16,world_fill_strength=.28,visual_correction='initial homogeneous cube covered road and obscured sunny foreground; bounded fog moved offshore, same .003 density, direct sun/sky 1.2 and 45 deg unchanged');(out/'render_settings_receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
# First shore frame also showed overly regular hose-like palm rings; restore finer bark source,
# retain ring and fiber detail without exaggerating their depth.
n=bpy.data.materials['SY_PalmBark_CC0'].node_tree.nodes
n['SY_V7_Palm trunk growth rings'].inputs['Scale'].default_value=1.65
n['SY_V7_Annular trunk scar rings'].inputs['Strength'].default_value=.26
n['SY_V7_Annular trunk scar rings'].inputs['Distance'].default_value=.013
# Wood grain stays physically connected at Bump .30, slightly less dark stain.
n=bpy.data.materials['SY_WeatheredWood'].node_tree.nodes
stain=n['SY_V7_Timber grain stain'].inputs[0].links[0].from_node
stain.inputs['To Min'].default_value=.035;stain.inputs['To Max'].default_value=.32
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Sanya_V7_Cycles_Coastal_Study.blend'),compress=True)
print('Fog relocated offshore, density',pr.inputs['Density'].default_value,'bounds',list(fog.dimensions),'center',list(fog.location),flush=True)
