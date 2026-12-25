#!/bin/bash
# Use the staged Development game. Capture frame statistics without readbacks.
set -euo pipefail
cd "$(dirname "$0")/.."
game="${1:-Saved/StagedBuilds}/Mac/Rush.app/Contents/MacOS/Rush"
test -x "$game" || { echo "Missing staged game: $game"; exit 1; }
version=$(sed -nE 's/^ProjectVersion=([0-9]+\.[0-9]+\.[0-9]+\+D[0-9]+\.P[0-9]+\.G[0-9]+\.A[0-9]+)$/\1/p' Config/DefaultGame.ini)
[[ -n "$version" && "$version" != *$'\n'* ]] || { echo "Invalid ProjectVersion"; exit 1; }
logs="outputs/${version%%+*}/logs"
mkdir -p Saved
for name in packaged-night.log packaged-day.log packaged-build.txt; do
    test ! -e "$logs/$name" || { echo "Archive $logs/$name first"; exit 1; }
done
pending=$(mktemp -d Saved/measure.XXXXXX)
echo "Pending verification in $pending"
{
    echo "$version | Mac Development | Extreme | 1600x900 | 120% | Metal offscreen"
    echo "Measurement checkout $(git rev-parse HEAD)"
    git status --short -- Config Content Source Rush.uproject
    shasum -a 256 "$game"
} >"$pending/packaged-build.txt"
for period in night day; do
    log="$pending/packaged-$period.log"
    args=(-RenderOffScreen -MetalOffscreenOnly -NoSound -unattended -NoSplash
          -NoLoadingScreen -NoScreenMessages -NoP4 -NoCrashDialog -windowed
          -ResX=1600 -ResY=900 -ForceRes -CustomConfig=Extreme -ZJClean
          -RushCheck=5 -ZJTiming -stdout -FullStdOutLogOutput)
    if [[ $period == day ]]; then args+=(-ZJDay); fi
    "$game" "${args[@]}" >"$log" 2>&1
    if grep -E 'Error:|Failed to compile Material|Missing /Game/Zhongjie|RUSH visual ' "$log"; then exit 1; fi
    for expected in "RUSH ready | $version |" 'systemresolution.resx="1600"' 'systemresolution.resy="900"' \
                    "RUSH Extreme | Zhongjie $period" 'r.Lumen.HardwareRayTracing:1' \
                    'ZJ scene ready=1' 'Ray tracing 1 | RHI Metal' 'ZJ_STATS 515 ' \
                    'r.Shadow.Virtual.Enable:1' 'r.DynamicGlobalIlluminationMethod:1' \
                    'r.ScreenPercentage:120' 'r.ReflectionMethod:1' 'poolMB=6144'; do
        grep -Fq "$expected" "$log" || { echo "Check $expected in $log"; exit 1; }
    done
    grep -E 'ZJ scene ready|ZJ_STATS 515 |RUSH Extreme' "$log"
done
mkdir -p "$logs"
mv "$pending"/packaged-* "$logs/"
rmdir "$pending"
echo "Validated $logs"
