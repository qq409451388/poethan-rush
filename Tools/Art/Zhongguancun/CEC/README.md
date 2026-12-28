# China Electronics Plaza silhouette study

The street reference shows a tall rectangular western slab, lower rounded-east glass slab, horizontal silver bands, a glass atrium between them, and planted foreground. Original approximation based on exterior photos linked in manifest, not surveyed. No signage/logo or photographs embedded.

Build and render with Blender CPU:

```sh
blender -b -t 8 -P Tools/Art/Zhongguancun/CEC/build_cec.py -- "$PWD/outputs/cec-study"
blender -b "$PWD/outputs/cec-study/cec_study.blend" -t 8 -P Tools/Art/Zhongguancun/CEC/render_cec.py -- "$PWD/outputs/cec-study"
blender -b -t 2 -P Tools/Art/Zhongguancun/CEC/verify_cec.py -- "$PWD/outputs/cec-study"
```

Verification: 23 mesh objects, 61734 triangles, zero degenerate faces at threshold 1e-8 m² after FBX import. UV and Exposure attributes present. Tests do not establish UE correctness. Day and oblique day/dusk views visually inspected: distinct curved outline and atrium are present. Street-level details, reflection balance, glazing with real interiors, actual placement and weather response still not accepted. No Unreal runtime available; not a game release.
