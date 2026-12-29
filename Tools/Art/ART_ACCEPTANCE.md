# RUSH: Blender art acceptance contract (2026-12-29)

Scope: offline Blender asset production and review; not UE runtime performance settings or driving/weather physics. Based on the owner's explicit art specification. Do not increase the formal game version merely for authoring and review. Keep previous candidates and route geometry intact; no release/merge without the subsequent engine and art acceptance.

## Mandatory reference gate for real-world assets (owner clarification 08:33)
Before modeling a named real-world place, collect existing reasonably complete material: verified location and footprint/scale, dated street-view evidence of each player-visible elevation and entry, roof/height/outline evidence, neighboring building/driveway layout, plus current photos where street-view is out of date. Inspect multiple views, not just one rental photograph. Record source URLs, capture date vs upload date, coverage and measurements with units/provenance. Confirm the block/massing with a silhouette review before details or batch production. If a view/size/current condition cannot be confirmed, mark the missing evidence and leave the unobserved part unmodeled or provisional, not guessed; do not call the result an accurate real-world reconstruction. An approximate placeholder is not accepted as a real landmark. Existing fictional road layouts and generic environments must be clearly identified as such, not renamed into verified real buildings. Use public imagery for observation only, not published texture pixels or unlicensed map assets; check permissions before distributing copies.

## Common requirements
- Blender Cycles offscreen, AgX View Transform, AgX - Medium High Contrast Look. Record Blender version, actual settings, camera focal length, height measured from road, exposure, resolution, samples, seed, and weather/time. Road perspective default 40 mm and 1.2–1.5 m above the road; Sanya has an explicit 35 mm exception.
- Surface shaders should be based on Principled BSDF with scale-appropriate procedural noise roughness and bump (no large flat color fields). Existing scan-derived PBR maps should remain connected; procedural detail supplements rather than discards them. For every ground-contact surface/material, add AO and physically rendered Cycles contact shadows. AO is not a substitute for shadowing.
- Plant leaves: Principled + Translucent combined with Mix Shader at 0.3, respecting alpha and existing textures. Use genuine distinct plant forms rather than blindly scaling identical geometry.
- Metal railings, lamp posts and fixtures: noise-controlled roughness, actual footings and contact shadows.
- Asphalt: Noise controls roughness, Voronoi controls bump; layer wheel ruts, cracks and oil stains. Road paint: masking for wear, tire rub and dust.
- Compositor: enabled Mist Pass connected to subtle aerial perspective, slight glare and small vignette. Mist mix and volumetric density are independent. Render matched baseline and candidate camera parameters; if lighting/exposure differs, label distinct lighting experiments. Different camera/sky/exposure is not a geometry comparison.
- Test actual node connections and values by re-opening the saved Blender scene. Re-import exports, record units/origin/geometry, verify ground placement/road clearance, and inspect actual image pixels. Existing source texture licenses must be preserved and no unlicensed photographs used as texture assets.

## Zhongguancun (city)
- Nishita, elevation 35 degrees, strength 1.0; bounded scene volume density 0.004. Review driving camera 40 mm, 1.5 m above pavement.
- In geometry, real frame thickness, divided curtain wall, balconies where applicable, AC outdoor units, awnings, roofs and signage. Glass roughness 0.05; actual dark interiors, reflections, façade weathering/streaks. Separate the building shape from adjacent structures.
- Pavement/manholes/drains, sidewalk tile joints/tactile blocks/tree pit grates/curb joints, restrained litter and leaves, uneven shrub/grass geometry nodes and translucent leaves, streetlights/guardrails/bus shelter/signs/bins/bollards/bikes with material variation.
- Distant skyline with distinct heights, glass/concrete contrast, atmospheric separation and continuous vegetation.
- Era Network Tower failed owner recognition on the previous model. Reject the repetitive flat silhouette: observed low white street-facing wing, taller recessed white volume, blue-grey bands and punched windows; separate tall tan/green neighboring building. Real entry has a two-story glazed corner, square columns, wide projecting round-edged canopy, steps. Verify the silhouette against the public external photographs, not just the sign. [Address](https://www.amap.com/place/B000A62B16); [oblique view](https://www.shidaiwangluo.cn/images/1.jpg), [entry](https://www.shidaiwangluo.cn/images/2.jpg). These are visual reference URLs only (no image pixels distributed). Photos do not establish exact dimensions or current shop/tenant names. V9 has subsequently been rejected by the owner. Baidu actual east/north 2019 views and public north-gate 2022-09-19 panorama show that the block is compact and the facade has changed; the east-gate modern appearance has beige square panels and large blue reflective windows, behind a gated parking driveway. Site footprint source (approximate, not survey): https://www.openstreetmap.org/way/1303030971. The next version must use complete multi-view reference and mark unresolved elevations, not reuse the rejected V9 as an approved shape.

## Miaofeng (upper forest)
- Nishita elevation 15 degrees, strength 0.8, bounded volume density 0.005. Camera 40 mm, 1.2 m above road. Mist compositor mix 0.8.
- Mountain visual surface: Subdivision level 4 and legacy Musgrave texture Displace strength 8 m, limited by mask and topology/LOD; sculpt-like rock outcrops/terraces and Pointiness blends grass/soil/rock. Preserve all road, seam and clearance safety constraints. Legacy modifier texture and shader noise are separate APIs; document actual compatibility.
- Geometry Nodes tree scatter clusters along ridges and road, ±30% height variation, 3+ distinct forms, connected distant canopy. Translucent leaf shader with darker inner crown. Guardrail metallic 1, noise roughness 0.2–0.6, bolts, posts on concrete foundations and AO. Gravel/verge weeds/drainage/leaf litter. Apply common asphalt, road paint and contact shadow recipe.

## Sanya (coast)
- Nishita elevation 45 degrees, strength 1.2; bounded volume 0.003. Camera 35 mm, 1.2 m above road; Mist blends sea horizon.
- Ocean modifier resolution 16, wave scale 0.5; ripple normal, height-based foam/wet sand. Wet sand roughness 0.15 and darkened 20%; beach sand noise/bump, scattered seaweed/shells and footprint normals.
- Three or more distinct palm forms/heights/curvatures; trunk ring/ fiber bump; leaf translucency.
- Hotel modeled 0.15 m recess/frame depth, balcony rails, AC units, awnings and rooftop equipment; glass roughness 0.05, IOR 1.45, dark interiors, weathered façade.
- Pergola/lounger wood bump 0.3, roughness 0.65, rust mask on metal, fabric folds; lifesaving rings/signs/bins/beach umbrellas. Sand blown onto verge, curb joints, drainage grates; common asphalt/marking/streetlight/guardrail rules.

## Evidence gates
1. Source and independent exports are actual editable geometry, not concept pictures.
2. Root road and original placement remain unchanged except explicitly scoped replacement of art; geometry validation and documented deviations.
3. Re-open scene and independently read actual Cycles/material/camera/compositor state; render actual matched views. User recognition of the company tower is a separate gate from shader compliance.
4. Record each item as implemented+verified, approximated, pending or failed; do not use screenshots from a different scene/version as proof. A single refined corridor does not imply the entire route meets the standard.
5. UE5.9 import/asset placement, real gameplay, Cook, Windows and frame rate still require an engine environment; no claim of game-level delivery without those tests.
