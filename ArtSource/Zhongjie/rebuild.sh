#!/bin/bash
# Run from a clean staging folder when changing texture sources.
set -euo pipefail
unset ZJ_GEOMETRY ZJ_REPORT ZJ_CLIMATE ZJ_MESHES ZJ_MATERIAL_ONLY ZJ_BOOKSHOP
cd "$(dirname "$0")/../.."
ue="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Binaries/Mac/UnrealEditor-Cmd"
src="$PWD/ArtSource/Zhongjie"
stage="$PWD/Saved/Zhongjie"
mkdir -p "$stage/Art/Content/RushArt" "$stage/Art/Config"
cp Content/RushArt/road.uasset "$stage/Art/Content/RushArt/"
cp ArtSource/Art/Art.uproject "$stage/Art/"
cp -R Config/Custom "$stage/Art/Config/"
# UE preserves old section indices on FBX reimport even when the material
# schedule changes. Only stage fresh meshes, leaving the project untouched.
if [[ -d "$stage/Art/Content/Zhongjie" ]]; then
    previous="$(mktemp -d "$stage/previous.XXXXXX")"
    mv "$stage/Art/Content/Zhongjie" "$previous/"
fi
python3 "$src/fetch.py"
if [[ ! -x "$stage/env/bin/python" ]]; then
    uv venv --python 3.11 "$stage/env"
fi
uv pip install --python "$stage/env/bin/python" bpy==4.3.0 'numpy<2'
for file in print_bake model blocks props; do "$stage/env/bin/python" "$src/$file.py"; done
cmd=("$ue" "$stage/Art/Art.uproject" -run=pythonscript -unattended -NoSound -NoSplash -NoSlate -NoP4 -AllowCommandletRendering -RenderOffscreen -MetalOffscreenOnly -DisablePlugins=ModelContextProtocol,AndroidFileServer -stdout -FullStdOutLogOutput)
"${cmd[@]}" -script="$src/import_ue.py" > "$stage/import-final.log" 2>&1
grep 'ZJ DONE' "$stage/import-final.log"
"${cmd[@]}" -CustomConfig=Extreme -script="$src/check_ue.py" > "$stage/validate.log" 2>&1
grep 'ZJ RELOAD OK' "$stage/validate.log"
cp "$stage/mesh_report.json" "$src/"
cp -R "$stage/Art/Content/Zhongjie" Content/
python3 "$src/verify.py"
