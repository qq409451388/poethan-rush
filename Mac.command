#!/bin/bash
# Run from a Git clone or with "bash Mac.command" from an extracted archive.
set -euo pipefail
cd "$(dirname "$0")"
ROOT="$(pwd -P)"
UE="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}"
PROJECT="$ROOT/Rush.uproject"
BUILDER="$UE/Engine/Build/BatchFiles/Mac/Build.sh"
EDITOR="$UE/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
if [[ ! -f "$BUILDER" || ! -x "$EDITOR" ]]; then
    echo "未找到 UE 5.9。请先安装引擎，或将 UE_ROOT 指向包含 Engine 的安装目录。"
    echo '示例  UE_ROOT="/Volumes/Games/UE_5.9" bash Mac.command'
    exit 1
fi
if ! xcodebuild -version || ! xcrun --find clang++ >/dev/null; then
    echo "请先打开一次 Xcode，完成组件安装并选择相应的命令行工具。"
    exit 1
fi
if [[ ! -f "$PROJECT" || ! -s "$ROOT/Content/M4/Body.uasset" ]]; then
    echo "工程文件不完整，请确认已解压整个仓库。"
    exit 1
fi
bash "$BUILDER" RushEditor Mac Development "-Project=$PROJECT" -WaitMutex -NoHotReload
case "${1:-editor}" in
    editor) exec "$EDITOR" "$PROJECT" ;;
    play)
        shift
        profile=()
        if [[ -f Saved/RushQuality.txt && "$(cat Saved/RushQuality.txt)" == 3 ]]; then
            profile=(-CustomConfig=Extreme)
        fi
        exec "$EDITOR" "$PROJECT" -game -windowed -ResX=1600 -ResY=900 ${profile[@]+"${profile[@]}"} "$@" ;;
    build) echo "RushEditor 编译完成。" ;;
    *) echo "bash Mac.command [editor|play|build]"; exit 2 ;;
esac
