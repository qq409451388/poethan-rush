"""Sanya V7 Cycles surface graph updates; preserve source PBR, weather inputs, alpha."""
import bpy,math
from pathlib import Path
M=bpy.data.materials

class Graph:
 def __init__(self,m):
  self.m=m;self.t=m.node_tree;self.n=self.t.nodes;self.l=self.t.links;self.p=next((q for q in self.n if q.type=='BSDF_PRINCIPLED'),None);self.i=0
  self.tc=self.node('ShaderNodeTexCoord','Coordinates')
 def node(self,kind,label):
  n=self.n.new(kind);n.name='SY_V7_'+label;n.label=label;n.location=(600+(self.i//12)*220,500-(self.i%12)*140);self.i+=1;return n
 def put(self,s,sink):
  if isinstance(s,bpy.types.NodeSocket):self.l.new(s,sink)
  else:sink.default_value=s
 def old(self,s):
  return s.links[0].from_socket if s.is_linked else (tuple(s.default_value) if hasattr(s.default_value,'__len__') else s.default_value)
 def math(self,op,a,b=0,label=None):
  n=self.node('ShaderNodeMath',label or op);n.operation=op;self.put(a,n.inputs[0]);self.put(b,n.inputs[1]);return n.outputs[0]
 def scale_vec(self,s,scale,label):
  n=self.node('ShaderNodeVectorMath',label);n.operation='MULTIPLY';self.put(s,n.inputs[0]);self.put(scale,n.inputs[1]);return n.outputs[0]
 def noise(self,scale,detail=3,vec=None,label='Noise'):
  n=self.node('ShaderNodeTexNoise',label);n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;n.inputs['Roughness'].default_value=.65;self.put(vec if vec is not None else self.tc.outputs['Object'],n.inputs['Vector']);return n.outputs['Fac']
 def range(self,src,lo,hi,fr=.15,to=.85,label='Range'):
  n=self.node('ShaderNodeMapRange',label);n.clamp=True;n.inputs['From Min'].default_value=fr;n.inputs['From Max'].default_value=to;n.inputs['To Min'].default_value=lo;n.inputs['To Max'].default_value=hi;self.put(src,n.inputs['Value']);return n.outputs['Result']
 def mix(self,fac,a,b,mode='MIX',label='Mix'):
  n=self.node('ShaderNodeMixRGB',label);n.blend_type=mode;self.put(fac,n.inputs[0]);self.put(a,n.inputs[1]);self.put(b,n.inputs[2]);return n.outputs[0]
 def color(self,fac,col,mode='MIX',label='Color'):
  self.put(self.mix(fac,self.old(self.p.inputs['Base Color']),col,mode,label),self.p.inputs['Base Color'])
 def bump(self,height,strength,distance,label,normal=None):
  n=self.node('ShaderNodeBump',label);n.inputs['Strength'].default_value=strength;n.inputs['Distance'].default_value=distance;self.put(height,n.inputs['Height'])
  prev=self.old(self.p.inputs['Normal']) if normal is None else normal
  if isinstance(prev,bpy.types.NodeSocket): self.put(prev,n.inputs['Normal'])
  self.put(n.outputs['Normal'],self.p.inputs['Normal'])
 def rough(self,src,lo,hi,fac=.5):
  rough=self.p.inputs['Roughness'];v=self.range(src,lo,hi,label='Micro roughness variation')
  # mix RGB works for scalar sockets, but use arithmetic to avoid implicit RGB conversions.
  a=self.math('MULTIPLY',self.old(rough),1-fac);b=self.math('MULTIPLY',v,fac)
  self.put(self.math('ADD',a,b,'Weather + micro roughness'),rough)
  rough.default_value=(lo+hi)/2
 def ao(self,dist,weight=.36):
  a=self.node('ShaderNodeAmbientOcclusion','Local contact AO');a.inputs['Distance'].default_value=dist;a.samples=4;a.only_local=False
  self.color(weight,a.outputs['Color'],'MULTIPLY','Contact AO multiply')
 def tex(self,im,vec,label):
  n=self.node('ShaderNodeTexImage',label);n.image=im;n.extension='REPEAT';n.interpolation='Linear';self.put(vec,n.inputs['Vector']);return n.outputs['Color']
 def sep(self,c):
  n=self.node('ShaderNodeSeparateColor','RGB wear channels');self.put(c,n.inputs[0]);return n.outputs
 def add_uv(self,uv,xyz):
  n=self.node('ShaderNodeVectorMath','UV offset');n.operation='ADD';self.put(uv,n.inputs[0]);self.put(xyz,n.inputs[1]);return n.outputs[0]
 def leaf(self):
  # Correct alpha silhouettes even when Translucent is mixed into a cutout atlas.
  p=self.p;out=next(q for q in self.n if q.type=='OUTPUT_MATERIAL')
  alpha=self.old(p.inputs['Alpha']);leaf=self.node('ShaderNodeBsdfTranslucent','Leaf transmission')
  self.put(self.old(p.inputs['Base Color']),leaf.inputs['Color'])
  if p.inputs['Normal'].is_linked:self.put(self.old(p.inputs['Normal']),leaf.inputs['Normal'])
  mix=self.node('ShaderNodeMixShader','Leaf BSDF mix 0.30');mix.inputs[0].default_value=.3
  self.l.new(p.outputs[0],mix.inputs[1]);self.l.new(leaf.outputs[0],mix.inputs[2])
  if isinstance(alpha,bpy.types.NodeSocket):
   for l in list(p.inputs['Alpha'].links):self.l.remove(l)
   p.inputs['Alpha'].default_value=1
   tr=self.node('ShaderNodeBsdfTransparent','Retain alpha card cutout');outer=self.node('ShaderNodeMixShader','Original cutout alpha')
   self.put(alpha,outer.inputs[0]);self.l.new(tr.outputs[0],outer.inputs[1]);self.l.new(mix.outputs[0],outer.inputs[2]);self.l.new(outer.outputs[0],out.inputs['Surface'])
  else:self.l.new(mix.outputs[0],out.inputs['Surface'])

def packed(path):
 im=bpy.data.images.load(str(path),check_existing=True);im.colorspace_settings.name='Non-Color';im.pack();return im

def apply(texdir):
 wear=packed(texdir/'SY_V7_RoadWear_RGB.png');foot=packed(texdir/'SY_V7_SandFootprint_Normal.png');results=[]
 for m in list(M):
  if not m.users:continue
  if not m.use_nodes:m.use_nodes=True
  g=Graph(m)
  if not g.p:raise RuntimeError('non-Principled material '+m.name)
  p=g.p;name=m.name.lower()
  leaf=any(k in name for k in ('_frond_', '_leaves','_whole','bougainvillea','coralflowers'))
  glass=any(k in name for k in ('glass','glaz')) and 'shadow' not in name
  water=m.name=='SY_Sea';foam=m.name=='SY_Foam';wet=m.name=='SY_WetSand_CC0';dry=m.name=='SY_DrySand_CC0'
  metal=any(k in name for k in ('metal','aluminium'));wood='wood' in name
  paint=m.name in ('SY_WhitePaint','SY_YellowPaint');asphalt=m.name=='SY_Asphalt_CC0'
  hotel=any(k in name for k in ('limestone','stucco','cladding','paleconcrete'));bark='palmbark' in name
  vec=g.tc.outputs['Object'];micro=g.noise(18 if wood else 35 if metal else 27,4,vec,'Fine surface noise')
  macro=g.noise(1.2 if hotel else 2.4,3,vec,'Broad surface variation')
  if asphalt:
   uv=g.tc.outputs['UV'];uv=g.add_uv(uv,(4.5,0,0));uv=g.scale_vec(uv,(1/9,1/36,1),'Wear UV 18m x 72m')
   ch=g.sep(g.tex(wear,uv,'Original tire / crack / oil mask'))
   g.color(g.math('MINIMUM',g.math('MULTIPLY',ch['Red'],.53),.45),(.45,.43,.42,1),'MULTIPLY','Longitudinal tire rubber')
   g.color(g.math('MULTIPLY',ch['Green'],.68),(.16,.153,.15,1),'MULTIPLY','Crack darkness')
   g.color(g.math('MULTIPLY',ch['Blue'],.72),(.38,.32,.29,1),'MULTIPLY','Oil spots')
   sep=g.node('ShaderNodeSeparateXYZ','Road lateral metres');g.put(g.tc.outputs['UV'],sep.inputs[0]);edge=g.range(g.math('ABSOLUTE',sep.outputs['X']),0,.34,3.85,4.5,'Blown sand road-edge mask')
   fac=g.math('MULTIPLY',edge,g.range(macro,.12,.85))
   g.color(fac,(.34,.29,.21,1),'MIX','Windblown shoreline sand')
   vor=g.node('ShaderNodeTexVoronoi','Micro aggregate Voronoi');vor.feature='DISTANCE_TO_EDGE';vor.inputs['Scale'].default_value=64;g.put(vec,vor.inputs['Vector'])
   g.bump(vor.outputs['Distance'],.33,.009,'Aggregate Voronoi bump')
   g.bump(g.math('MULTIPLY',ch['Green'],-1),.55,.007,'Crack recession')
   g.rough(micro,.60,.88,.42)
  elif paint:
   wear_mask=g.range(g.noise(51,4,vec,'Paint chip noise'),0,.91,.60,.80,'Chipped paint mask')
   dust=g.range(g.noise(3.8,4,vec,'Paint dust mask'),.02,.30,.32,.77)
   g.color(dust,(.29,.26,.19,1),'MIX','Dust over markings')
   uv=g.scale_vec(g.add_uv(g.tc.outputs['UV'],(4.5,0,0)),(1/9,1/36,1),'Marking wear UV')
   g.color(g.math('MULTIPLY',g.sep(g.tex(wear,uv,'Shared tire / oil wear map'))['Red'],.67),(.24,.24,.22,1),'MIX','Tire transfer onto paint')
   g.put(g.math('SUBTRACT',1,wear_mask),p.inputs['Alpha'])
   g.bump(micro,.34,.008,'Chalk texture');g.rough(micro,.53,.72,.5)
  elif dry or wet:
   # Wind ripples transverse to waterline and an original footprint normal tile.
   stretch=g.scale_vec(g.tc.outputs['UV'],(2.3,.35,1),'Sand ripple stretch')
   sand=g.noise(14,3,stretch,'Sand ripple Noise')
   g.bump(sand,.46,.010,'Micro sand ripples')
   tex=g.tex(foot,g.tc.outputs['UV'],'Original footprint normal map')
   normal=g.node('ShaderNodeNormalMap','Footprint tangent normal');normal.inputs['Strength'].default_value=.30;g.put(tex,normal.inputs['Color'])
   g.put(normal.outputs[0],g.n['SY_V7_Micro sand ripples'].inputs['Normal'])
   g.bump(micro,.27,.003,'Fine sand grains and footprints')
   if wet:
    g.color(1,(.8,.8,.8,1),'MULTIPLY','Wet sand 20% darker')
    r0=g.range(micro,.12,.18,label='Wet sand roughness centered 0.15')
    w=g.n.get('Wetness');wetfac=w.outputs[0] if w else 0
    r=g.math('SUBTRACT',r0,g.math('MULTIPLY',wetfac,.045))
    # Keep snow weather influence if present, 0.68 when fully covered.
    snow=g.n.get('SnowAmount');snowfac=snow.outputs[0] if snow else 0
    g.put(g.math('ADD',g.math('MULTIPLY',r,g.math('SUBTRACT',1,snowfac)),g.math('MULTIPLY',snowfac,.68)),p.inputs['Roughness']);p.inputs['Roughness'].default_value=.15
    geom=g.node('ShaderNodeNewGeometry','Shoreline elevation');sz=g.node('ShaderNodeSeparateXYZ','Shoreline height');g.put(geom.outputs['Position'],sz.inputs[0])
    low=g.range(sz.outputs['Z'],.63,0,-1.60,-1.36,'Low-tide shoreline foam height mask')
    foamf=g.math('MULTIPLY',low,g.range(g.noise(8,3,vec,'Foam shoreline turbulence'),0,.75,.40,.74))
    g.color(foamf,(.82,.87,.81,1),'MIX','Height / noise foam over tidal wet sand')
   else:g.rough(micro,.65,.90,.42)
  elif water:
   p.inputs['IOR'].default_value=1.333;g.rough(micro,.15,.29,.24);g.bump(g.noise(4.8,4,vec,'Wind capillary ripple'),.34,.020,'Sea capillary waves')
  elif foam:
   g.color(.3,(.58,.68,.62,1),'MULTIPLY','Broken aerated foam')
   g.rough(micro,.44,.83,.47);g.bump(micro,.32,.018,'Foam micro relief')
  elif wood:
   grain_vec=g.scale_vec(g.tc.outputs['UV'],(23,.62,1),'Directional timber grain')
   grain=g.noise(9,4,grain_vec,'Directional fine wood grain')
   g.color(g.range(grain,.035,.32),(.43,.31,.22,1),'MULTIPLY','Timber grain stain')
   g.bump(grain,.3,.022,'Timber wood Bump 0.30')
   g.rough(micro,.56,.74,.8);p.inputs['Roughness'].default_value=.65
  elif bark:
   wave=g.node('ShaderNodeTexWave','Palm trunk growth rings');wave.wave_type='BANDS';wave.bands_direction='Z';wave.inputs['Scale'].default_value=1.65;wave.inputs['Distortion'].default_value=2.5;wave.inputs['Detail'].default_value=4;g.put(vec,wave.inputs['Vector'])
   fib=g.noise(15,4,g.scale_vec(vec,(3,3,.25),'Vertical fiber stretch'),'Trunk fiber noise')
   g.bump(wave.outputs['Fac'],.26,.013,'Annular trunk scar rings');g.bump(fib,.24,.009,'Bark fiber bump');g.rough(micro,.61,.91,.48)
  elif glass:
   p.inputs['IOR'].default_value=1.45;p.inputs['Roughness'].default_value=.05
   # The fixed material target is the mean; slight process roughness around it.
   g.put(g.range(micro,.039,.061,label='Glass roughness centered 0.05'),p.inputs['Roughness'])
   g.bump(macro,.065,.0006,'Slight glass micro waviness')
   g.color(.16,g.range(macro,.72,1.0),'MULTIPLY','Reflective glass tonal variation')
  elif metal:
   rust=g.range(g.noise(6.4,4,vec,'Metal corrosion noise'),0,.28,.57,.83)
   g.color(rust,(.22,.085,.022,1),'MIX','Salt corrosion / rust mask')
   g.rough(micro,.21,.63,.75);g.bump(micro,.23,.008,'Small corrosion bump')
  elif hotel:
   streak=g.noise(7,4,g.scale_vec(vec,(2.5,2.5,.12),'Vertical runoff streak stretch'),'Wall runoff staining')
   g.color(g.range(streak,.02,.31,.42,.78),(.44,.37,.27,1),'MULTIPLY','Rain runoff/soil stains')
   g.bump(micro,.23,.009,'Mineral wall microtexture');g.rough(micro,.52,.79,.49)
  else:
   g.color(.20,g.range(macro,.74,1.20),'MULTIPLY','Natural tonal variance')
   g.bump(micro,.18 if leaf else .29,.006 if leaf else .012,'Micro bump')
   g.rough(micro,.31 if leaf else .48,.57 if leaf else .82,.42)
  # Geometric Cycles contact shadows + a subtle short-range shader AO multiplier.
  if not (water or foam or glass): g.ao(.13 if leaf else .3 if paint or asphalt else .50,.23 if leaf else .38)
  if leaf:g.leaf()
  results.append({'material':m.name,'principled':p.name,'noise_roughness':True,'noise_or_voronoi_bump':True,'contact_ao':not (water or foam or glass),'leaf_factor':.3 if leaf else None,'weather_inputs_preserved':[n for n in ('Wetness','SnowAmount') if g.n.get(n)],'classification':'road' if asphalt else 'paint' if paint else 'wet sand' if wet else 'dry sand' if dry else 'sea' if water else 'foam' if foam else 'glass' if glass else 'leaf' if leaf else 'metal' if metal else 'wood' if wood else 'wall' if hotel else 'surface'})
 return results
