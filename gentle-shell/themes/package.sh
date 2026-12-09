#!/usr/bin/env bash
# Builds refactoria-live.gentletheme, the one file to share: the theme with its
# scene inside, in the same shape the app's share button writes. Anyone imports
# it in Configuration > Theme (Import…, a link, or dropping the file).
#
#   ./package.sh [output folder]     default: ./dist (not committed)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
out="${1:-$here/dist}"
mkdir -p "$out"
python3 -I - "$here/refactoria-live.json" "$here/refactoria-live.js" "$out/refactoria-live.gentletheme" <<'PY'
import json, sys
theme = json.load(open(sys.argv[1], encoding="utf-8"))
code = open(sys.argv[2], encoding="utf-8").read()
background = theme["background"]
assert background.pop("scene") == "refactoria-live.js"
background["sceneCode"] = code
with open(sys.argv[3], "w", encoding="utf-8") as f:
    json.dump(theme, f, indent=2, ensure_ascii=False)
    f.write("\n")
PY
echo "Built $out/refactoria-live.gentletheme"
