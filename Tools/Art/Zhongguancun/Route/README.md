# Zhongguancun 8.6 km route geometry candidate

Original, open-ended point-to-point event route shaped from the approved schematic; not geographic survey or navigation instructions. Arc-length sampled every metre in horizontal plane; elevation is artificial and independent. 8.6 km is horizontal chainage (actual 3D length marginally longer). Final route shape preserves both office-anchor sectors, northern S bends and western technical loop. Minimum sampled bend radius 32.15 m, nearest non-local road center contacts 74.74 m (stations 348 and 8600), maximum grade 4.42%, roadway width 18 m. Tests verify sampling, ribbon areas/up orientation, offset width and FBX round-trip. This is a route ribbon and markings only, not landscape, interchange structure, gameplay or map integration.

```sh
python3 Tools/Art/Zhongguancun/Route/build_route.py "$PWD/outputs/zhongguancun-route"
blender -b -t 8 -P Tools/Art/Zhongguancun/Route/build_route_mesh.py -- "$PWD/outputs/zhongguancun-route"
blender -b -t 2 -P Tools/Art/Zhongguancun/Route/verify_route_mesh.py -- "$PWD/outputs/zhongguancun-route"
```

Road mesh not intended to stretch the existing full-width procedural pavement around tight bends (old large offsets fold at this radius). Use route chainage and actual tangent at each plot for local lot placement; make sidewalks and verge sectional, bridge supports/underpass separate, landscape grade-aware. Danling start around station 0 and Haidian South/Era around station 8095 are schematic anchors. Hero FBXs not placed in the route yet.

Integration requires stable selectable course IDs, new route identity isolated from old Chang'an best/ghost records, no Zhongjie or Chang'an selection in future lineup, keyboard/UI/menu and trial regression, input/collision/timing validation, actual UE scene and performance. Current main deliberately unchanged.
