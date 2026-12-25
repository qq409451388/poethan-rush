#!/bin/bash
# Use the staged Development game. Capture frame statistics without readbacks.
set -eu
cd "$(dirname "$0")/.."
game="${1:-Saved/StagedBuilds}/Mac/Rush.app/Contents/MacOS/Rush"
test -x "$game" || { echo "Missing staged game: $game"; exit 1; }
logs=outputs/G03-A03/logs
mkdir -p "$logs"
for period in night day; do
    log="$logs/packaged-$period.log"
    test ! -e "$log" || { echo "Archive $log first"; exit 1; }
    args=(-RenderOffScreen -MetalOffscreenOnly -NoSound -unattended -NoSplash
          -NoLoadingScreen -NoScreenMessages -NoP4 -NoCrashDialog -windowed
          -ResX=1600 -ResY=900 -ForceRes -CustomConfig=Extreme -ZJClean
          -RushCheck=5 -ZJCandidate -ZJTiming -stdout -FullStdOutLogOutput)
    if [[ $period == day ]]; then args+=(-ZJDay); fi
    "$game" "${args[@]}" >"$log" 2>&1
    if grep -E 'Error:|Failed to compile Material|Missing /Game/Zhongjie|RUSH visual ' "$log"; then exit 1; fi
    for expected in 'systemresolution.resx="1600"' 'systemresolution.resy="900"' \
                    "RUSH Extreme | Zhongjie $period" 'r.Lumen.HardwareRayTracing:1' \
                    'ZJ scene ready=1' 'Ray tracing 1 | RHI Metal' 'ZJ_STATS 515 ' \
                    'r.Shadow.Virtual.Enable:1' 'r.DynamicGlobalIlluminationMethod:1' \
                    'r.ScreenPercentage:120' 'r.ReflectionMethod:1' 'poolMB=6144'; do
        grep -Fq "$expected" "$log" || { echo "Check $expected in $log"; exit 1; }
    done
    grep -E 'ZJ scene ready|ZJ_STATS 515 |RUSH Extreme' "$log"
done
