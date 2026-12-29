"""V8b targeted road shader art pass. Actual route UVs in metres/2; original route geometry unchanged.
Build on inspected V8 final .blend. Only the three roadway material graphs are changed."""
import bpy,sys,hashlib,json
from pathlib import Path
import numpy as np
A=sys.argv[sys.argv.index('--')+1:];O=Path(A[0]);O.mkdir(parents=True,exist_ok=True);s=bpy.context.scene
def sha(o):
 a=np.empty((len(o.data.vertices),3),np.float32);o.data.vertices.foreach_get('co',a.ravel());return hashlib.sha256(a.tobytes()).hexdigest()
roads=[o for o in s.objects if o.type=='MESH' and any(q in o.name for q in ('Road_11p6m','_Center','_Edges','MF_YellowDouble','MF_WhiteEdge'))]
road_hash={o.name:sha(o) for o in roads}
source=json.loads(Path(A[1]).read_text())
assert all(road_hash.get(n)==v for n,v in source['source_road_sha256'].items())
def NN(nt,t,name):
 n=nt.nodes.new(t);n.name='MF_V8b_'+name;n.label=name;return n
def L(nt,a,b):nt.links.new(a,b)
def curr(inp):return inp.links[0].from_socket if inp.is_linked else None
def F(nt,a,b):
 if hasattr(a,'bl_idname'):L(nt,a,b)
 else:b.default_value=a
def mathn(nt,op,a,b,name):
 n=NN(nt,'ShaderNodeMath',name);n.operation=op;F(nt,a,n.inputs[0]);F(nt,b,n.inputs[1]);return n.outputs[0]
def rang(nt,a,imin,imax,omin,omax,name,smooth=True):
 n=NN(nt,'ShaderNodeMapRange',name);n.clamp=True;n.interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR';F(nt,a,n.inputs['Value'])
 for q,v in [('From Min',imin),('From Max',imax),('To Min',omin),('To Max',omax)]:n.inputs[q].default_value=v
 return n.outputs[0]
def mix(nt,a,b,fac,name,blend='MIX'):
 n=NN(nt,'ShaderNodeMixRGB',name);n.blend_type=blend
 for i,v in enumerate((fac,a,b)):F(nt,v,n.inputs[i])
 return n.outputs[0]
def noise(nt,vec,scale,detail,name):
 n=NN(nt,'ShaderNodeTexNoise',name);F(nt,vec,n.inputs['Vector']);n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;n.inputs['Roughness'].default_value=.72;return n.outputs['Fac']
def vor(nt,vec,scale,name):
 n=NN(nt,'ShaderNodeTexVoronoi',name);n.feature='DISTANCE_TO_EDGE';F(nt,vec,n.inputs['Vector']);n.inputs['Scale'].default_value=scale;return n.outputs['Distance']
def bump(nt,p,h,strength,distance):
 prev=curr(p.inputs['Normal']);n=NN(nt,'ShaderNodeBump','FineAggregateHeight');n.inputs['Strength'].default_value=strength;n.inputs['Distance'].default_value=distance;L(nt,h,n.inputs['Height'])
 if prev:L(nt,prev,n.inputs['Normal'])
 L(nt,n.outputs[0],p.inputs['Normal'])
def snowmask(nt):
 q=next((n for n in nt.nodes if n.type=='VALUE' and 'snow' in n.name.lower()),None)
 return mathn(nt,'SUBTRACT',1.,q.outputs[0],'AvoidWearOnSnow') if q else 1.0
def weather_factor(nt,mask):
 return mathn(nt,'MULTIPLY',mask,snowmask(nt),'WearDrySnowGate')
records=[]
for mn in ('MF_Asphalt_CC0','MF_YellowPaint','MF_WhitePaint'):
 m=bpy.data.materials[mn];nt=m.node_tree;p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 old=curr(p.inputs['Base Color']);assert old is not None
 # Object coordinate values represent metres on all old road ribbon meshes; actual UVs retain authored lane coordinates.
 tc=NN(nt,'ShaderNodeTexCoord','MetricRoadCoords');xyz=tc.outputs['Object']
 fine=noise(nt,xyz,18,4,'Aggregate_5cm_Color')
 coarse=noise(nt,xyz,3.0,5,'Patch_33cm_Color')
 macro=noise(nt,xyz,.42,3,'MetersPatchVariation')
 if mn=='MF_Asphalt_CC0':
  # Preserve old CC0 and wet/snow chains; correct cold illumination in diffuse substrate through slight warm gray tint.
  hue=NN(nt,'ShaderNodeHueSaturation','NeutralizeColdRoad');hue.inputs['Saturation'].default_value=.6;L(nt,old,hue.inputs['Color'])
  adjusted=mix(nt,hue.outputs[0],(.98,.87,.70,1),.67,'NeutralWarmGrayBalance',blend='MULTIPLY')
  # Chromatic-neutral, visible sub-decimetre aggregate and coarse patched asphalt variation.
  # Use multiplicative rather than fixed grey tint so original actual CC0 texture remains.
  g0=rang(nt,fine,.22,.78,.67,1.25,'FineStoneContrast')
  g1=rang(nt,coarse,.20,.80,.68,1.24,'PatchContrast33cm')
  g2=rang(nt,macro,.25,.75,.81,1.13,'LongPatchContrast')
  factor=mathn(nt,'MULTIPLY',mathn(nt,'MULTIPLY',g0,g1,'AggregateTimesPatch'),g2,'PatchTimesRoadRepair')
  color=mix(nt,adjusted,factor,1.,'ActualGranularLuminance',blend='MULTIPLY')
  # Real original channel mask coordinates: U=(lateral/2+2.9)/5.8; V=station/120.
  rgb=nt.nodes['MF_V8_RoadWearChannels']
  rut=rang(nt,rgb.outputs[0],.05,.80,1.,.56,'FourLaneTrackDarkening')
  cracks=rang(nt,rgb.outputs[1],.08,.65,1.,.21,'RealCrackDarkening')
  oil=rang(nt,rgb.outputs[2],.04,.45,1.,.65,'OilStainDarkening')
  wear=mathn(nt,'MULTIPLY',mathn(nt,'MULTIPLY',rut,cracks,'RutTimesCrack'),oil,'RoadOilMultiplier')
  color=mix(nt,color,wear,1.,'ActualRoadWearDarkening',blend='MULTIPLY')
  # Sparse stress cracks at physically meaningful 1–4 cm width, gated by noisy patch location.
  network=vor(nt,xyz,.29,'StressCrackNetwork_3p4m')
  crack_mask=rang(nt,network,.003,.010,.85,0.,'CrackWidth1to4cm')
  gate=rang(nt,noise(nt,xyz,.55,2,'CrackFragmentGate'),.54,.72,0.,1.,'SparseCrackFragment')
  crack=mathn(nt,'MULTIPLY',crack_mask,gate,'FragmentedCrackMask')
  fn=mathn(nt,'SUBTRACT',1.,crack,'StressCrackLuminance')
  color=mix(nt,color,fn,1.,'SubtleRealCrackModulation',blend='MULTIPLY')
  # Maintain actual roughness chain; tighten camera-visible grains without weird metallic road.
  specular=p.inputs.get('Specular IOR Level')
  if specular and not specular.is_linked:specular.default_value=.32
  agg=vor(nt,xyz,35,'StoneAggregate3cm')
  crack_height=mathn(nt,'MULTIPLY',crack,-.18,'FineCrackHeight')
  hei=mathn(nt,'ADD',mathn(nt,'ADD',fine,agg,'NoiseAndVoronoiHeight'),crack_height,'CombinedAggregateHeight')
  bump(nt,p,hei,.5,.010)
  p.inputs['Metallic'].default_value=0
 else:
  # Metric chipped paint: sparse larger irregular pits visible through low sample denoising.
  small=noise(nt,xyz,12.5,4,'VisiblePaintChip8cm')
  chip=rang(nt,small,.27,.44,.86,0.,'PaintChipMask')
  dirt=rang(nt,macro,.49,.78,0.,.42,'DirtTireRub')
  color=mix(nt,old,(.030,.028,.024,1),chip,'WeatheredPaintChips')
  color=mix(nt,color,(.095,.084,.069,1),dirt,'DustRubOverPaint')
  micro=rang(nt,fine,.25,.75,.76,1.10,'PaintWornTexture');color=mix(nt,color,micro,1.,'PaintMicroVariation',blend='MULTIPLY')
  bump(nt,p,small,.40,.005)
 # On snow, keep source snowy color and previous shader state, not newly darkened dry wear.
 color=mix(nt,old,color,snowmask(nt),'PreserveExistingSnowResponse')
 L(nt,color,p.inputs['Base Color'])
 # Retain snow/wet shader controls, all Principled output and existing AO remain connected.
 assert p.inputs['Base Color'].is_linked and p.inputs['Normal'].is_linked and p.inputs['Roughness'].is_linked
 records.append({'material':mn,'new_nodes':len([n for n in nt.nodes if n.name.startswith('MF_V8b_')]),'new_connected_base':p.inputs['Base Color'].links[0].from_node.name,'bump':p.inputs['Normal'].links[0].from_node.name,'existing_weather_values':[n.name for n in nt.nodes if n.type=='VALUE' and ('wet' in n.name.lower() or 'snow' in n.name.lower())]})
assert road_hash=={o.name:sha(o) for o in roads}
rec={'scope':'Miaofeng V8b bounded road materials only, original V8 final forest/terrain unchanged','road_vertices_sha256_before_after':road_hash,'material_records':records,'rut_positions_m':[-4,-1.8,1.8,4],'crack_width_m_approx':[.01,.04],'patch_texture_m':[.055,.33,2.38],'limitations':'dry fixed camera review only; new material contrast tuned visually; weather controls retained, rain/snow and UE still unverified'}
(O/'MF_V8b_asphalt_receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
bpy.ops.wm.save_as_mainfile(filepath=str((O/'Miaofeng_V8b_Asphalt_Review.blend').resolve()),compress=True)
print('V8b road material receipt',rec,flush=True)
