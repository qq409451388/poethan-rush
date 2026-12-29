"""Cycles V8 art review envelope; dry daylight only. Geometry is not changed by this script."""
import bpy, math
from mathutils import Vector
def setup(scene, camera, route, station=2925, lateral=-1.1, h=1.2, lens=40):
    scene.render.engine='CYCLES'
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=-.25
    scene.view_settings.gamma=1
    scene.cycles.samples=32
    scene.cycles.use_denoising=False # distro Cycles build lacks OpenImageDenoise
    scene.cycles.max_bounces=8
    scene.cycles.transparent_max_bounces=12
    scene.cycles.volume_bounces=1
    scene.render.threads_mode='FIXED'; scene.render.threads=3
    scene.render.resolution_x=1280;scene.render.resolution_y=720;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    world=scene.world
    world.use_nodes=True; n=world.node_tree.nodes;l=world.node_tree.links;n.clear()
    sky=n.new('ShaderNodeTexSky');sky.name='MF_V8_Nishita_15deg';sky.sky_type='NISHITA';sky.sun_elevation=math.radians(15);sky.sun_rotation=math.radians(255);sky.sun_intensity=.8;sky.sun_disc=False
    sky.air_density=1.0;sky.dust_density=.8;sky.ozone_density=1
    bg=n.new('ShaderNodeBackground');bg.name='MF_V8_SkyStrength';bg.inputs['Strength'].default_value=.8
    out=n.new('ShaderNodeOutputWorld');l.new(sky.outputs[0],bg.inputs['Color']);l.new(bg.outputs[0],out.inputs['Surface'])
    # Actual directional sunlight at the requested .8; sky disc disabled to avoid double illumination.
    sunvec=Vector((math.cos(sky.sun_elevation)*math.cos(sky.sun_rotation),math.cos(sky.sun_elevation)*math.sin(sky.sun_rotation),math.sin(sky.sun_elevation)))
    for o in scene.objects:
        if o.type=='LIGHT' and o.data.type=='SUN':
            o.hide_render=False;o.data.energy=.8;o.data.angle=math.radians(.8);o.rotation_euler=(-sunvec).to_track_quat('-Z','Y').to_euler()
    # Local fog box; density .005 in interior, fades smoothly to avoid visible hard sides.
    name='MF_V8_BoundedAtmosphere'
    vol=bpy.data.objects.get(name)
    if not vol:
        bpy.ops.mesh.primitive_cube_add(size=2,location=(float(route[station,0]+75),float(route[station,1]+30),float(route[station,2]+75)))
        vol=bpy.context.object;vol.name=name;vol.scale=(210,155,100)
        vol.display_type='WIRE'
        mat=bpy.data.materials.new('MF_V8_PrincipledVolume_0p005');mat.use_nodes=True;mn=mat.node_tree.nodes;ml=mat.node_tree.links;mn.clear()
        p=mn.new('ShaderNodeVolumePrincipled');p.inputs['Color'].default_value=(.78,.86,.94,1);p.inputs['Density'].default_value=.005;p.inputs['Anisotropy'].default_value=.18
        tc=mn.new('ShaderNodeTexCoord');sep=mn.new('ShaderNodeSeparateXYZ');ml.new(tc.outputs['Generated'],sep.inputs[0])
        mins=[]
        for axis in ['X','Y','Z']:
            m=mn.new('ShaderNodeMath');m.operation='SUBTRACT';m.inputs[0].default_value=1;ml.new(sep.outputs[axis],m.inputs[1])
            a=mn.new('ShaderNodeMath');a.operation='MINIMUM';ml.new(m.outputs[0],a.inputs[0]);ml.new(sep.outputs[axis],a.inputs[1]);mins.append(a.outputs[0])
        m=mn.new('ShaderNodeMath');m.operation='MINIMUM';ml.new(mins[0],m.inputs[0]);ml.new(mins[1],m.inputs[1])
        m2=mn.new('ShaderNodeMath');m2.operation='MINIMUM';ml.new(m.outputs[0],m2.inputs[0]);ml.new(mins[2],m2.inputs[1])
        fade=mn.new('ShaderNodeMapRange');fade.interpolation_type='SMOOTHSTEP';fade.clamp=True;fade.inputs['From Min'].default_value=0;fade.inputs['From Max'].default_value=.20;ml.new(m2.outputs[0],fade.inputs['Value'])
        den=mn.new('ShaderNodeMath');den.operation='MULTIPLY';den.inputs[1].default_value=.005;ml.new(fade.outputs[0],den.inputs[0]);ml.new(den.outputs[0],p.inputs['Density'])
        mo=mn.new('ShaderNodeOutputMaterial');ml.new(p.outputs['Volume'],mo.inputs['Volume']);vol.data.materials.append(mat)
        vol['nominal_core_density']=.005;vol['offline_only']=True
    # Revised after real preview showed nearby thick fog was too white: only distant ridge has fog.
    # Camera is outside volume; near road remains visible. Same .005 density in the core.
    vol.location=(1950,475,210);vol.scale=(130,100,75)
    # Camera exact relative to drive deck elevation at route control point.
    def P(st,lat=0,z=0):
        x,y,zz,a=route[st];return Vector((x-math.sin(a)*lat,y+math.cos(a)*lat,zz+z))
    camera.location=P(station,lateral,h)
    camera.rotation_euler=(P(station+72,0,1.55)-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.type='PERSP';camera.data.lens=lens;camera.data.clip_end=8000;camera.data.clip_start=.05
    camera['road_station_m']=station;camera['road_camera_height_m']=h
    scene.camera=camera
    # Mist is actual view layer depth pass; 0.8 is the compositing blend strength, not density.
    ms=scene.world.mist_settings;ms.start=100;ms.depth=1250;ms.falloff='QUADRATIC'
    for vl in scene.view_layers: vl.use_pass_mist=True
    scene.use_nodes=True;n=scene.node_tree.nodes;l=scene.node_tree.links;n.clear()
    rl=n.new('CompositorNodeRLayers');rl.name='MF_V8_Cycles_with_Mist'
    mult=n.new('CompositorNodeMath');mult.operation='MULTIPLY';mult.inputs[1].default_value=.8;l.new(rl.outputs['Mist'],mult.inputs[0])
    mix=n.new('CompositorNodeMixRGB');mix.name='MF_V8_MistBlend_0p8';mix.blend_type='MIX';l.new(mult.outputs[0],mix.inputs[0]);l.new(rl.outputs['Image'],mix.inputs[1]);mix.inputs[2].default_value=(.55,.66,.77,1)
    glare=n.new('CompositorNodeGlare');glare.name='MF_V8_SubtleGlare';glare.glare_type='FOG_GLOW';glare.quality='HIGH';glare.threshold=2.0;glare.mix=-.95;l.new(mix.outputs[0],glare.inputs[0])
    ellipse=n.new('CompositorNodeEllipseMask');ellipse.width=.93;ellipse.height=.88
    blur=n.new('CompositorNodeBlur');blur.filter_type='GAUSS';blur.size_x=200;blur.size_y=150;l.new(ellipse.outputs[0],blur.inputs[0])
    dark=n.new('CompositorNodeMixRGB');dark.blend_type='MULTIPLY';dark.inputs[0].default_value=1;l.new(glare.outputs[0],dark.inputs[1]);dark.inputs[2].default_value=(.88,.88,.88,1)
    vig=n.new('CompositorNodeMixRGB');vig.name='MF_V8_SubtleVignette';l.new(blur.outputs[0],vig.inputs[0]);l.new(dark.outputs[0],vig.inputs[1]);l.new(glare.outputs[0],vig.inputs[2])
    out=n.new('CompositorNodeComposite');l.new(vig.outputs[0],out.inputs[0])
