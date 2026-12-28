"""V4b surface-only revision of scan-assisted cutbank.
Keep exact locked route and placements; alter only material base response, preserving wet/snow graph.
"""
import bpy,sys
from pathlib import Path
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene
def graph(name):
 m=bpy.data.materials[name];n=m.node_tree.nodes;l=m.node_tree.links;wet=n['Wetness']
 # Find the original wet base-color mix, not the wet roughness mix.
 candidates=[]
 for link in wet.outputs[0].links:
  node=link.to_node
  if node.type=='MIX_RGB' and node.inputs[2].is_linked:
   a=node.inputs[2].links[0].from_node
   if a.type=='MIX_RGB' and a.blend_type=='MULTIPLY':candidates.append((node,a))
 assert len(candidates)==1,(name,len(candidates))
 w,wm=candidates[0]
 return m,n,l,w,wm
def mix(n,l,f,a,b,mode='MIX'):
 x=n.new('ShaderNodeMixRGB');x.blend_type=mode
 for i,v in enumerate((f,a,b)):
  if hasattr(v,'node'):l.new(v,x.inputs[i])
  else:x.inputs[i].default_value=v
 return x.outputs[0]
def op(n,l,kind,a,b=None):
 x=n.new('ShaderNodeMath');x.operation=kind
 for i,v in enumerate([a,b]):
  if v is None:continue
  if hasattr(v,'node'):l.new(v,x.inputs[i])
  else:x.inputs[i].default_value=v
 return x.outputs[0]
def ramp(n,l,val,a,b,c=0.,d=1.):
 x=n.new('ShaderNodeMapRange');x.clamp=True;x.inputs['From Min'].default_value=a;x.inputs['From Max'].default_value=b;x.inputs['To Min'].default_value=c;x.inputs['To Max'].default_value=d;l.new(val,x.inputs['Value']);return x.outputs[0]
def tx(n,l,asset,vec,scale):
 im=next(q for q in bpy.data.images if asset in q.name and 'diff' in q.name)
 v=n.new('ShaderNodeVectorMath');v.operation='SCALE';v.inputs['Scale'].default_value=scale;l.new(vec,v.inputs[0])
 t=n.new('ShaderNodeTexImage');t.image=im;t.projection='BOX';t.projection_blend=.18;l.new(v.outputs[0],t.inputs['Vector']);return t.outputs['Color']
def noise(n,l,vec,scale):
 q=n.new('ShaderNodeTexNoise');q.inputs['Scale'].default_value=scale;q.inputs['Detail'].default_value=3;l.new(vec,q.inputs['Vector']);return q.outputs['Fac']
def replace(w,wm,l,new):
 l.new(new,w.inputs[1]);l.new(new,wm.inputs[1])
m,n,l,w,wm=graph('MF_TerrainBlend')
co=n.new('ShaderNodeTexCoord');v=co.outputs['Object'];g=tx(n,l,'leafy_grass',v,.37);rock=tx(n,l,'rock_face',v,.37);soil=tx(n,l,'rocky_terrain',v,.35)
macro=ramp(n,l,noise(n,l,v,.045),.32,.69)
g=mix(n,l,.26,g,(.075,.17,.042,1))
ground=mix(n,l,op(n,l,'MULTIPLY',macro,.37),g,soil)
rock=mix(n,l,.39,rock,(.28,.285,.26,1))
geo=n.new('ShaderNodeNewGeometry');sep=n.new('ShaderNodeSeparateXYZ');l.new(geo.outputs['Normal'],sep.inputs[0]);z=op(n,l,'ABSOLUTE',sep.outputs['Z'])
# Steepest cliff stays exposed; intermediate soil bank gains natural green/turf patches.
steep=op(n,l,'SUBTRACT',1.,ramp(n,l,z,.34,.75))
fac=op(n,l,'MULTIPLY',steep,ramp(n,l,noise(n,l,v,.076),.25,.72,.50,.98))
col=mix(n,l,fac,ground,rock)
# Macro moisture/shade variation, not uniform green paint.
col=mix(n,l,ramp(n,l,noise(n,l,v,.012),.23,.78),col,(.67,.79,.63,1),'MULTIPLY')
replace(w,wm,l,col)
# Tire-polish/dust contrast only via existing meter UV0; no texture decals hovering.
m,n,l,w,wm=graph('MF_Asphalt_CC0');source=w.inputs[1].links[0].from_socket
uv=n.new('ShaderNodeTexCoord');sep=n.new('ShaderNodeSeparateXYZ');l.new(uv.outputs['UV'],sep.inputs[0]);u=op(n,l,'ABSOLUTE',sep.outputs['X'])
a=ramp(n,l,op(n,l,'ABSOLUTE',op(n,l,'SUBTRACT',u,1.05)),.04,.26,1.,0.)
b=ramp(n,l,op(n,l,'ABSOLUTE',op(n,l,'SUBTRACT',u,1.85)),.04,.26,1.,0.)
track=op(n,l,'MAXIMUM',a,b);track=op(n,l,'MULTIPLY',track,ramp(n,l,noise(n,l,uv.outputs['UV'],.19),.20,.78,.32,.96))
col=mix(n,l,op(n,l,'MULTIPLY',track,.22),source,(.55,.57,.59,1),'MULTIPLY')
edge=ramp(n,l,u,2.27,2.88,0.,.23)
col=mix(n,l,edge,col,(.22,.20,.17,1))
replace(w,wm,l,col)
# Save a neutral editable scene; all newly imported CC0 scan materials are packed.
s.camera=bpy.data.objects['MF_Drive_CutBank'];s.cycles.samples=40;s.cycles.use_denoising=False;s.render.threads_mode='FIXED';s.render.threads=4
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'Miaofeng_V4b_Cutbank.blend'),compress=True)
s.render.filepath=str(out/'v4b_cutbank_day.png');bpy.ops.render.render(write_still=True)
