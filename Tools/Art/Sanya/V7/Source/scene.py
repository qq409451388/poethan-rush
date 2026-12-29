"""Camera and Cycles configuration with matched review cameras and local bounded haze."""
import bpy,math,csv
from mathutils import Vector
import numpy as np

def review_cameras(route):
 s=bpy.context.scene;r=np.array([[float(q[k]) for k in ('x_m','y_m','z_m','heading_rad')] for q in csv.DictReader(route.open())]);r[:,:3]-=r[2500,:3].copy()
 def P(st,lat,z=0):
  q=r[int(st)];return Vector((q[0]-math.sin(q[3])*lat,q[1]+math.cos(q[3])*lat,q[2]+z))
 def copy(name,old,height,ground):
  src=bpy.data.objects[old];o=bpy.data.objects.get(name)
  if not o:
   d=src.data.copy();d.name=name;o=bpy.data.objects.new(name,d);s.collection.objects.link(o)
  o.location=src.location;o.location.z=ground+height;o.rotation_euler=src.rotation_euler;o.data.lens=35;o.data.clip_end=5000;return o
 drive=copy('SY_V7_DriveReview','SY_V5_GardenDrive',1.2,0.0)
 shore=copy('SY_V7_ShoreReview','SY_V6_SeasidePergola',1.2,.09)
 hotel=copy('SY_V7_ResortReview','SY_V6_GardenWalk',1.2,.10)
 center=Vector((2263.,290.82,9.8));k=int(np.linalg.norm(r[:,:2]-np.array(center[:2]),axis=1).argmin());hotel.location=P(k-18,-8.2,1.2);hotel.rotation_euler=(center-hotel.location).to_track_quat('-Z','Y').to_euler()
 # A second shore view overlooking the new prop/foamy tide (pedestrian at genuine promenade z=.09).
 beach=copy('SY_V7_BeachReview','SY_V6_SeasidePergola',1.2,.09)
 beach.location=P(4843,-13.3,1.29);beach.rotation_euler=(P(4854,-31,1.05)-beach.location).to_track_quat('-Z','Y').to_euler()
 s.camera=drive
 return [dict(name=o.name,lens_mm=o.data.lens,location=list(o.location),rotation_euler=list(o.rotation_euler),height_m=1.2) for o in (drive,shore,hotel,beach)]

def cycles_style():
 s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=.20;s.view_settings.gamma=1;s.render.film_transparent=False
 s.cycles.samples=40;s.cycles.use_denoising=True;s.cycles.adaptive_threshold=.018;s.cycles.max_bounces=8;s.cycles.diffuse_bounces=3;s.cycles.glossy_bounces=4;s.cycles.transmission_bounces=4;s.cycles.transparent_max_bounces=12;s.cycles.volume_bounces=1;s.cycles.volume_step_rate=1.0;s.cycles.volume_max_steps=128
 s.render.threads_mode='FIXED';s.render.threads=3;s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG'
 w=s.world;w.use_nodes=True;n=w.node_tree.nodes;n.clear();l=w.node_tree.links;sky=n.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_elevation=math.radians(45);sky.sun_rotation=math.radians(150);sky.sun_intensity=1.2;sky.sun_disc=False;sky.air_density=1.0;sky.dust_density=.35;sky.ozone_density=1
 bg=n.new('ShaderNodeBackground');bg.inputs['Strength'].default_value=.28;l.new(sky.outputs[0],bg.inputs[0]);out=n.new('ShaderNodeOutputWorld');l.new(bg.outputs[0],out.inputs[0])
 sun=bpy.data.objects['SY_Sun'];sun.data.energy=1.2;sun.data.angle=math.radians(.9);sun.data.color=(1,.96,.89);az=sky.sun_rotation;el=sky.sun_elevation;direction=Vector((math.cos(az)*math.cos(el),math.sin(az)*math.cos(el),math.sin(el)));sun.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler();sun.data.use_shadow=True
 # Bounded atmospheric volume only for the reviewed coastal section, no 12km volume cost.
 bpy.ops.mesh.primitive_cube_add(size=2,location=(2250,-120,14));fog=bpy.context.object;fog.name='SY_V7_Bounded_CoastalAtmosphere';fog.dimensions=(1100,360,36);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 fog.display_type='WIRE';fog['preview_only']=True;m=bpy.data.materials.new('SY_V7_CoastalAtmosphere_Density003');m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links;p=n.new('ShaderNodeVolumePrincipled');p.inputs['Density'].default_value=.003;p.inputs['Color'].default_value=(.86,.90,.94,1);p.inputs['Anisotropy'].default_value=.18;out=n.new('ShaderNodeOutputMaterial');l.new(p.outputs['Volume'],out.inputs['Volume']);fog.data.materials.append(m)
 # Actual Cycles Mist output, not screen-space false composition. Weak blue horizon blending.
 w.mist_settings.start=18;w.mist_settings.depth=430;w.mist_settings.falloff='QUADRATIC'
 s.view_layers[0].use_pass_mist=True;s.use_nodes=True;t=s.node_tree;n=t.nodes;n.clear();l=t.links
 rl=n.new('CompositorNodeRLayers');rl.location=(-500,200)
 scale=n.new('CompositorNodeMath');scale.operation='MULTIPLY';scale.inputs[1].default_value=.16;l.new(rl.outputs['Mist'],scale.inputs[0])
 mist=n.new('CompositorNodeMixRGB');mist.name='SY_V7_MistPass_Horizon';mist.blend_type='MIX';mist.inputs[2].default_value=(.58,.70,.80,1);l.new(scale.outputs[0],mist.inputs[0]);l.new(rl.outputs['Image'],mist.inputs[1])
 gl=n.new('CompositorNodeGlare');gl.name='SY_V7_Subtle_Glare';gl.glare_type='FOG_GLOW';gl.quality='MEDIUM';gl.threshold=1.9;gl.mix=-.88;gl.size=7;l.new(mist.outputs[0],gl.inputs['Image'])
 ellipse=n.new('CompositorNodeEllipseMask');ellipse.width=.94;ellipse.height=.91;ellipse.x=.5;ellipse.y=.5
 blur=n.new('CompositorNodeBlur');blur.filter_type='GAUSS';blur.size_x=230;blur.size_y=170;l.new(ellipse.outputs[0],blur.inputs[0])
 mult=n.new('CompositorNodeMath');mult.operation='MULTIPLY';mult.inputs[1].default_value=.10;l.new(blur.outputs[0],mult.inputs[0]);add=n.new('CompositorNodeMath');add.operation='ADD';add.inputs[1].default_value=.90;l.new(mult.outputs[0],add.inputs[0])
 vi=n.new('CompositorNodeMixRGB');vi.name='SY_V7_Subtle_Vignette';vi.blend_type='MULTIPLY';vi.inputs[0].default_value=1;l.new(gl.outputs['Image'],vi.inputs[1]);l.new(add.outputs[0],vi.inputs[2]);co=n.new('CompositorNodeComposite');l.new(vi.outputs[0],co.inputs['Image'])
 return dict(renderer=s.render.engine,view=s.view_settings.view_transform,look=s.view_settings.look,sky='NISHITA',solar_height_deg=45,sky_sun_intensity=sky.sun_intensity,sun_energy=sun.data.energy,sun_disc=False,volume_density=p.inputs['Density'].default_value,volume_bounds_m=list(fog.dimensions),mist_pass=s.view_layers[0].use_pass_mist,mist_weight=.16,volume_center_m=list(fog.location),world_fill_strength=.28,glare_mix=gl.mix,vignette_darkening_max=.10)
