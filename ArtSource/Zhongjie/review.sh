#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
src=ArtSource/Zhongjie
lab=Saved/G05/lab
geo="$1/geometry"
dest="$2"
lot="$3"
Saved/Zhongjie/env/bin/python "$src/lookdev.py" "$dest" "$lot" "$geo"
"$lab/review/bin/python" "$src/audit_bookshop.py" "$lab/studio/.agents/skills" "$dest" "$geo"
"$lab/review/bin/python" "$src/seams.py" "$dest" "$lab/studio/.agents/skills"
"$lab/review/bin/python" "$src/visibility.py" "$dest"
