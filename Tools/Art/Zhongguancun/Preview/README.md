# Route-aligned street preview

This combines the actual 8.6 km road ribbon, six named original hero studies and context placeholders. The 16 placed collection instances are checked against sampled route centerline clearance using conservative world AABBs; this is neither building-to-building collision nor UE collision validation. The adjacent unverified office outlines are explicitly anonymous/reused context prototypes. Tree and lamp geometry is preview-only.

To reproduce, create a directory with these child outputs using the earlier source scripts:

* `route-candidate/`: Route/build_route.py, Route/build_route_mesh.py
* `asset-pilot/v3/`: build_zhongguancun.py
* `cec-study/v2/`: CEC/build_cec.py
* `route-preview-v2/`: create before running this script.

Then run
```sh
blender -b -t 8 -P Tools/Art/Zhongguancun/Preview/assemble_preview.py -- /path/to/route-preview-v2
blender -b /path/to/route-preview-v2/zhongguancun_route_preview.blend -t 2 -P Tools/Art/Zhongguancun/Preview/check_placements.py -- /path/to/route-preview-v2
```

Validation: 16 lot placements passed the conservative 11.65 m corridor clearance threshold (road is 18 m wide). Actual Danling and Haidian route camera frames inspected. **Visual gate not passed**: horizon/city extent is incomplete, trees and sidewalks repetitive, storefront detail and authentic reflection need more work. No complete environment, player vehicle, gameplay or engine test. This is a staging asset preview.
