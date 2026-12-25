#!/bin/bash
# Import only the selected leases in a new disposable project. Never write Content here.
set -euo pipefail
cd "$(dirname "$0")/../.."
unset ZJ_BOOKSHOP ZJ_MATERIAL_ONLY
src="$PWD/ArtSource/Zhongjie"
job="$(cd "$1" && pwd)"
work="$job/Art"
mkdir "$work"
mkdir -p "$work"/{Content/RushArt,Config}
cp Content/RushArt/road.uasset "$work/Content/RushArt/"
cp ArtSource/Art/Art.uproject "$work/"
cp -R Config/Custom "$work/Config/"
export ZJ_GEOMETRY="$job/geometry" ZJ_REPORT="$job/mesh_report.json" ZJ_CLIMATE=1
cp "$src/mesh_report.json" "$ZJ_REPORT"
shift
export ZJ_MESHES=""
for lot in "$@";do
    [[ "$lot" =~ ^[234]$ ]]
    walk=SM_Forecourt$lot
    if [[ $lot == 2 ]];then walk=SM_PrintWalk;fi
    test -s "$ZJ_GEOMETRY/$walk.fbx"
    ZJ_MESHES="$ZJ_MESHES $walk"
    for stem in SM_Block SM_Pane;do
        test -s "$ZJ_GEOMETRY/$stem$lot.fbx"
        ZJ_MESHES="$ZJ_MESHES $stem$lot"
    done
done
mkdir "$work/Content/Zhongjie"
for path in Content/Zhongjie/*.uasset;do
    base=${path##*/}
    [[ "$ZJ_MESHES " == *" ${base%.uasset} "* ]] || cp "$path" "$work/Content/Zhongjie/"
done
cmd=("${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Binaries/Mac/UnrealEditor-Cmd" "$work/Art.uproject" -run=pythonscript -unattended -NoSound -NoSplash -NoSlate -NoP4 -AllowCommandletRendering -RenderOffscreen -MetalOffscreenOnly -DisablePlugins=ModelContextProtocol,AndroidFileServer -stdout -FullStdOutLogOutput)
"${cmd[@]}" -script="$src/import_ue.py" >"$job/import.log" 2>&1
grep 'ZJ DONE' "$job/import.log"
"${cmd[@]}" -CustomConfig=Extreme -script="$src/check_ue.py" >"$job/reload.log" 2>&1
grep 'ZJ RELOAD OK' "$job/reload.log"
if grep -E 'Error:|Failed to compile Material|Missing /Game/Zhongjie' "$job"/{import,reload}.log;then exit 1;fi
