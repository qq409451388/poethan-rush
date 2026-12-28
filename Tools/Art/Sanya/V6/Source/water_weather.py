"""Actual sea visual material responds to rain; ocean never accumulates land snow."""
import bpy,sys,json
from pathlib import Path
O=Path(sys.argv[sys.argv.index('--')+1]);m=bpy.data.materials['SY_Sea'];n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
w=n.new('ShaderNodeValue');w.name='Wetness';w.outputs[0].default_value=0
r=n.new('ShaderNodeMapRange');r.clamp=True;r.inputs['From Min'].default_value=0;r.inputs['From Max'].default_value=1;r.inputs['To Min'].default_value=.22;r.inputs['To Max'].default_value=.39;l.new(w.outputs[0],r.inputs[0]);l.new(r.outputs[0],p.inputs['Roughness'])
a=n.new('ShaderNodeMapRange');a.clamp=True;a.inputs['From Min'].default_value=0;a.inputs['From Max'].default_value=1;a.inputs['To Min'].default_value=.32;a.inputs['To Max'].default_value=.63;l.new(w.outputs[0],a.inputs[0]);l.new(a.outputs[0],n['Bump.001'].inputs['Strength'])
(O/'sea_weather_receipt.json').write_text(json.dumps(dict(material='SY_Sea',wetness_range=[0,1],roughness_range=[.22,.39],fine_ripple_strength_range=[.32,.63],snow_semantics='no snow accumulation on sea; snowfall particles and land accumulation use existing controller',scope='visual only'),indent=2)+'\n')
bpy.ops.wm.save_as_mainfile(filepath=str(O/'Sanya_V6b_Coastal_Garden_Final.blend'),compress=True)
