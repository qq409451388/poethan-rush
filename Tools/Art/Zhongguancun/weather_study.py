"""Blender visual material test, NOT a UE weather shader or driving physics implementation."""
import bpy, sys, math
from pathlib import Path
out=Path(sys.argv[sys.argv.index('--')+1])
s=bpy.context.scene
s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100
s.render.threads_mode='FIXED';s.render.threads=8;s.cycles.samples=64;s.cycles.use_denoising=False
s.camera=bpy.data.objects['Era_Facade']
def bake_preview(mode):
    for m in bpy.data.materials:
        n=m.node_tree.nodes if m.use_nodes else None
        if not n:continue
        p=n.get('Principled BSDF')
        if not p:continue
        l=m.node_tree.links
        if any(k in m.name for k in ('Glass','Sign_','Office_Lit','Lamp','Marking','Interior')):continue
        col=p.inputs['Base Color'];rough=p.inputs['Roughness']
        source=col.links[0].from_socket if col.is_linked else None
        if mode=='wet':
            rgb=n.new('ShaderNodeMixRGB');rgb.blend_type='MULTIPLY';rgb.inputs[0].default_value=1
            if source:l.new(source,rgb.inputs[1])
            else:rgb.inputs[1].default_value=col.default_value
            rgb.inputs[2].default_value=(.57,.62,.66,1)
            l.new(rgb.outputs[0],col)
            if not any(k in m.name for k in ('Leaf','Bark','Soil')):rough.default_value=max(.19,min(.34,rough.default_value*.46))
        elif mode=='snow':
            # Use geometry normal & AO as preliminary shelter approximation.
            geo=n.new('ShaderNodeNewGeometry');sep=n.new('ShaderNodeSeparateXYZ');l.new(geo.outputs['Normal'],sep.inputs[0])
            mask=n.new('ShaderNodeMapRange');mask.inputs[1].default_value=.38;mask.inputs[2].default_value=.87
            l.new(sep.outputs['Z'],mask.inputs[0])
            ao=n.new('ShaderNodeAmbientOcclusion');ao.inputs['Distance'].default_value=2.5
            comp=n.new('ShaderNodeMath');comp.operation='MULTIPLY';l.new(mask.outputs[0],comp.inputs[0]);l.new(ao.outputs['AO'],comp.inputs[1])
            mix=n.new('ShaderNodeMixRGB');l.new(comp.outputs[0],mix.inputs[0])
            if source:l.new(source,mix.inputs[1])
            else:mix.inputs[1].default_value=col.default_value
            mix.inputs[2].default_value=(.83,.89,.94,1);l.new(mix.outputs[0],col)
            rough.default_value=.79
    s.render.filepath=str(out/f'07_era_{mode}.png');bpy.ops.render.render(write_still=True)
bake_preview('wet')
bpy.ops.wm.open_mainfile(filepath=str(out/'zhongguancun_study.blend'))
s=bpy.context.scene;s.camera=bpy.data.objects['Era_Facade'];s.cycles.samples=64;s.cycles.use_denoising=False
bake_preview('snow')
