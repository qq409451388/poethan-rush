# Full-route visual review bundle (not formal delivery)
Miaofeng (course_id=2, 9600 m) and Sanya (course_id=1, 12000 m) only. Zhongguancun is not accepted: real building reference coverage is incomplete. Legacy course identity/geometry/handling remains untouched; candidate mode is always practice-only, no ghost/score writes. Full-route static meshes and prototype instances are distinct from old visual assets. A missing/incomplete import is explicit failure, not legacy fallback. No scene collisions imported; existing RUSH analytic road/vehicle physics remains, road mesh is visual only. No default activation before actual UE drive/weather acceptance.

## Contract v1
Pass full source ZIP directly to stage.py (recommended), or extract into ignored local TrackBundleSources. A ZIP must contain exactly one manifest.json; unsafe paths/symlinks/duplicates/overwrite attempts fail. Manifest:
- schema_version=1, course_id, route_length_m, purpose="full_route_visual_candidate", source_route_sha256 locked to repository CSV, coverage_m=[0,length].
- assets array of unique ASCII asset_id, relative FBX file, sha256, triangle_count, actual FBX-local bounds_m=[[minx,miny,minz],[maxx,maxy,maxz]], pivot_game_m=[x,y,z], kind="static"|"prototype", slots=[names]. Static pivots and instances in original FRushTrack game X/Y/Z metres, not Blender-local offset. One static mesh per FBX, prototypes zero pivot, no car/lights/camera/sky.
- instances_file + instances_sha256 reference JSON array rows {asset_id,position_m:[x,y,z],rotation_xyzw:[x,y,z,w],scale:[x,y,z]}; quaternion unit, game basis, nonzero scales. Per-prototype HISM.
- axis_calibration:{file,sha256,bounds_m} asymmetric independent FBX; actual axis/units checked at UE import. Never placed. If mismatch stop, no automatic guesses/flips.
- verification:{file,sha256} actual authoring mesh/road receipt, no UE claim.
- material_recipes keyed exact FBX slot: {base_color_linear:[r,g,b],roughness,metallic,mode:"opaque"|"masked"|"translucent",maps?:{Diffuse,nor_gl,nor_dx,arm,rough,metal,alpha,ao},opacity?:number,terrain_layers?:{rocky:{Diffuse,...},rock_face:{Diffuse,...}}}. Masked requires alpha, translucent opacity (0,1). texture_sha256 maps all referenced relative textures to SHA256. Blender procedural shaders do not transfer exactly; source report must distinguish truly baked/textured and swatch-only assets.
- Complete road+paint+surrounds; no overlapping legacy road. Actual road/camera evidence necessary before runtime acceptance.

## Entry point
Requires local UE 5.9 install, fresh checkout. Run:
    python Tools/Art/TrackBundles/preflight.py TrackBundleSources/Miaofeng/manifest.json
    python Tools/Art/TrackBundles/stage.py /path/to/Miaofeng_FullTrack.zip --ue-root "/path/to/UE_5.9" --verify-offscreen --hour 12 --weather clear

Use matching Sanya ZIP path. Existing extracted manifest can be passed for repeated verification without re-extracting, and an exact existing registry is checked before any runtime run. Explicit --launch opens a game window; no default game window. --verify-offscreen starts actual Unreal offscreen/no-sound/no-splash, checks exact runtime asset/instance counts and 3 actual chase-camera PNGs at 20m, midcourse, finish-20m. This is stationary visual smoke, not full-drive/performance/quality acceptance. Stage validates source preflight, builds RushEditor, runs isolated editor import, checks axes/units/material slots/triangles, reads complete registry and launches actual candidate only when explicitly requested. Stage second route independently. Editor-only Python and EditorScriptingUtilities are temporarily enabled in the isolated project descriptor for build/import, with original bytes restored in finally. Do not retry incomplete import over existing asset folder; use fresh checkout. Generated bundles, UAssets, registry and outputs ignored. If packaging is requested, stage with --prepare-cook; only after verified import, update local packaging config to include actual generated registry/UAssets. Ordinary checkout packaging config unchanged; actual cook not yet tested. Start already imported route with Rush.cmd -RushTrackBundle -RushBundleCourse=2 -RushHour=6 -RushWeather=rain. Explicit course 1 or 2 mandatory under this flag. Unsupported course and missing registry are unavailable in candidate mode; current loaded course remains. Legacy ordinary game without flag unchanged.

## Gates
Code is source-level candidate. Registry indicates editor import verified only. Cloud has no Unreal, actual compile/import/render/game validation unavailable. UE5.9 machine needs commandlet, actual captures start/middle/end, driving, weather and performance before formal release/default scored mode. No formal version increment.

## Rollback and known visual gaps
Use a separate clean checkout; never run import against active development checkout accidentally. If stage fails, no success registry is published; leave partial folder only for debugging and retry in a fresh checkout. For rollback, return to the untouched checkout without -RushTrackBundle; original content and scoring remain unchanged. --prepare-cook modifies only the isolated checkout's config, after successful editor import. It does not run cook or package. 
Nighttime source fixture data needs a separate verified photometric transfer/calibration: Miaofeng source has only a sun, no local point/spot fixtures; Sanya author's actual fixture metadata is separate. The dynamic weather/solar clock and vehicle headlights are wired, but fixture lights and actual night/rain/snow frames in Unreal are not verified. The shared existing sky HDRIs are not site-specific new scans. No guessed light placement is added by this integration. Cycles offline render is not a game frame.


## Road alignment first actual UE test
Repository CSV vs extracted C++ route was compared at these source anchors (game metres X,Y,Z):
- MF 3200 m: (2361.471681,282.049877,163.377499); end (6550.955316,1464.704533,480).
- Sanya 5000 m: (4667.291813,187.775996,0); end (11173.712784,717.040983,0).
These are source alignment checks only, not evidence UE FBX handedness/placement passed. Verify the imported road left/right edges (MF signed side offsets ±5.8m; Sanya ±9m) match analytic center/heading including asymmetric shoreline/bank and pavement markings. Inspect exact start/mid/end captures, then drive across all route and mesh seams. Keep actual weather clock and rain/snow render states separately; before acceptance validate performance and no collision/visual mismatch.
