# Zhongguancun office district — Blender study (not an in-game release)

Base project: `0.1.14+D08.P08.G06.A05`. This is a source asset study for two independent streets, not a surveyed replica or replacement game map.

## Run

With Blender 4.3.2 or compatible (Linux headless tested), choose an output directory outside versioned assets:

```sh
blender -b -t 8 -P Tools/Art/Zhongguancun/build_zhongguancun.py -- "$PWD/outputs/zhongguancun-study"
blender -b "$PWD/outputs/zhongguancun-study/zhongguancun_study.blend" -t 8 -P Tools/Art/Zhongguancun/render_zhongguancun.py -- "$PWD/outputs/zhongguancun-study"
blender -b -t 2 -P Tools/Art/Zhongguancun/verify_zhongguancun.py -- "$PWD/outputs/zhongguancun-study"
blender -b "$PWD/outputs/zhongguancun-study/zhongguancun_study.blend" -t 8 -P Tools/Art/Zhongguancun/weather_study.py -- "$PWD/outputs/zhongguancun-study"
```

Set `RUSH_CJK_FONT` to an installed Noto Sans CJK font for Chinese original generic shop signs; otherwise signs use Latin fallback. Sign geometry is baked as meshes, not dependent on loading a font in the game. No downloaded reference imagery or brand assets are embedded.

The 5 hero assets are independently named, 7 contextual buildings currently unnamed; reference list and approximate dimensions in manifest. The roads, cameras and lighting are preview-only, not exported into FBX. Blender procedural materials and the real-time UE materials are not equivalent: the FBX preserves geometry, UVs, material slots and preliminary vertex orientation masks but **does not bake procedural shaders**. No UE package, playable geometry, actual field survey or FPS benchmark is claimed. Clear/dusk and wet/snow previews are separate offline studies. Snow shader uses normal/AO approximation, not a production accumulation simulation.

## Quality gates remaining
- Survey and verify visible building identity, geometry outlines, road tie-ins; the quick block offsets are not a real map.
- Reduce repetitive facade rhythm; improve glass and interiors, organic vegetation, road surfaces, distinct nearby building details.
- Establish per-plot pivots, collision, LOD/Nanite budgets and baked PBR maps; import actual UAssets; verify weather/material response and performance in UE.
- Remove Chang'an Street and Shenyang Zhongjie from the future playable selection while retaining asset history; create unique track IDs and invalidate old trials/ghosts appropriately. This asset branch does not implement that gameplay change.
- No update to the current version or main branch until engine integration and real-game validation.

This is an intermediate reproducible candidate. The visual bar for final map acceptance remains high; do not treat re-import tests as art acceptance.

### 2026-12-29 V3 checkpoint
Blender CPU preview at 1280×720, 64 samples: first revised Era-side view was visually inspected. Re-import passed for 146 mesh objects, 638996 triangles, UVs, color attributes, material slots and registration/furniture exclusion of preview road. Actual visual review **not passed**: flat sky, empty street termination, visible pane rhythm, limited shop interior readability, simplistic foliage and incomplete skyline. This is an explicit staging checkpoint, not final map delivery. Further photos/field references are required to verify the visible building inventory. Other time/weather previews are in progress at this checkpoint.
