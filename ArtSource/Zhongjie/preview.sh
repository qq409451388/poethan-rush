#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
job="$1"
grep -q 'ZJ RELOAD OK' "$job/reload.log"
mkdir "$job/Game"
cp -R Binaries Config Source Rush.uproject "$job/Game/"
mkdir "$job/Game/Content"
cp -R Content/M4 Content/RushArt "$job/Art/Content/Zhongjie" "$job/Game/Content/"
