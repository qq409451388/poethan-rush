#!/bin/bash
# bash ArtSource/Zhongjie/batch.sh Saved/LeaseJob outputs/0.1.14 2 3 4
set -euo pipefail
cd "$(dirname "$0")/../.."
src=ArtSource/Zhongjie
job=$1
archive=$2
shift 2
[[ $# -gt 0 ]]
mkdir "$job"
mkdir -p "$archive/logs"
for lot in "$@";do
    name=$(python3 - "$lot" <<'PY'
import sys,json
from pathlib import Path
asset,=[s for s in json.loads(Path('ArtSource/Zhongjie/leases.json').read_text()) if s['lot']==int(sys.argv[1])]
print(asset['assetId'].split('.')[-1])
PY
)
    echo "Blender $name"
    Saved/Zhongjie/env/bin/python -u "$src/produce.py" "$job" "$lot" >"$job/export-$lot.log" 2>&1
    bash "$src/review.sh" "$job" "$archive/blender/$name" "$lot" >"$job/review-$lot.log" 2>&1
    grep 'qa_check\|check_export' "$job/review-$lot.log"
done
bash "$src/stage.sh" "$job" "$@"
python3 "$src/preflight.py" "$job" "$archive" '' "$@"
