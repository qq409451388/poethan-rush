# V3 offline visual review

**Not approved for production.** Blender 4.3.2, CPU Cycles, 1280×720, 64 samples, no denoiser on this cloud computer. No UE runtime or gameplay footage.

- Era facade day: identifiable massing, white tile, recessed ground floor, shallow canopy, alternate shop sign and AC geometries. The repetitive glazing, unreadable shop details, lack of surrounding blocks and flat horizon are still visibly artificial.
- Microsoft facade and Danling road: darker continuous bands and twin upright forms, but regular pane rhythm, lighting and street furniture dominate. Actual facade proportions and other named office buildings need more evidence.
- Dusk: dark amber sky and selective lit windows; light pool and glass reflection noise, missing luminous storefront interior, excess uniformity. Lighting pass fails.
- Wet: matched Era camera; road/surfaces darker with higher specular reflection; no actual precipitation and current uniform wetness is too broad. Wet material mechanism only.
- Snow: same camera with world-normal/AO mask; upward surfaces and some foliage whiten. Snow coverage too uniform, markings not sufficiently covered and occlusion is approximate. Snow response mechanism only.
- Asset import integrity passed, all 5 localized hero exports and one combined street mesh set. No weather/lighting acceptance in UE.

Next: build up the street reference inventory, use existing project ArtSource pipeline conventions (meter-space lot pivots, true exposed/occluded mask, separate glazing and structure, PBR maps and UE material instances), then verify actual running game. Do not blindly generate more blocks to hide quality problems.
