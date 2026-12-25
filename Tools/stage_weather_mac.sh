#!/bin/bash
# Build in a fresh copy so the editor and older cooked games stay intact.
set -euo pipefail
cd "$(dirname "$0")/.."
version=$(sed -nE 's/^ProjectVersion=([0-9]+\.[0-9]+\.[0-9]+)\+D[0-9]+\.P[0-9]+\.G[0-9]+\.A[0-9]+$/\1/p' Config/DefaultGame.ini)
[[ -n "$version" && "$version" != *$'\n'* ]]
job="Saved/${1:?Supply a fresh directory name under Saved}"
[[ "$1" =~ ^[a-zA-Z0-9_-]+$ ]]
out="$PWD/outputs/$version"
mkdir -p "$out/logs"
for file in "$out"/logs/{package.log,cook.json,perf-*.log} "$out"/{perf-summary.json,perf.md}; do
    if [[ -e "$file" ]];then echo "Archive exists: $file" >&2; exit 1;fi
done
ue="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine"
mkdir "$job"
cp -R Source Config Content Tools Rush.uproject "$job/"
(
    cd "$job"
    bash "$ue/Build/BatchFiles/RunUAT.sh" BuildCookRun -project="$PWD/Rush.uproject" \
        -noP4 -platform=Mac -clientconfig=Development -customconfig=Extreme \
        -build -cook -stage -pak -iostore -compressed -unattended -utf8output \
        -NoSplash -NoSound -RenderOffscreen \
        -AdditionalCookerOptions="-NoSplash -NoSound -RenderOffscreen -MetalOffscreenOnly -NoLoadingScreen -DisablePlugins=AndroidFileServer,ModelContextProtocol -ini:Game:[/Script/UnrealEd.ProjectPackagingSettings]:bUseZenStore=False -CustomConfig=Extreme" >"$out/logs/package.log" 2>&1
    python3 Tools/check_cook.py >"$out/logs/cook.json"
)
python3 Tools/environment.py perf --stage "$job/Saved/StagedBuilds"
python3 Tools/weather_report.py "$out" perf >"$out/perf.md"
cat "$out/perf.md"
