#!/usr/bin/env bash
# The UI colors of RefactorIA Live come from the Pi terminal theme,
# pi/themes/refactoria.json, which is the single source. This copies its
# "vars", "colors" and "export" into refactoria-live.json and leaves the rest
# (name, bg, text, accent, background) alone.
#
#   ./sync-colors.sh           copy them
#   ./sync-colors.sh --check   change nothing; exit 1 if they differ
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
python3 -I - "$here/../../pi/themes/refactoria.json" "$here/refactoria-live.json" "${1:-}" <<'PY'
import json, sys
src_path, dst_path, mode = sys.argv[1:4]
src = json.load(open(src_path, encoding="utf-8"))
dst = json.load(open(dst_path, encoding="utf-8"))
keys = ("vars", "colors", "export")
diff = [k for k in keys if dst.get(k) != src[k]]
# The top-level colors the app reads directly must follow the same source.
top = {"bg": src["vars"]["bg"], "text": src["vars"]["text"], "accent": src["vars"]["textAccent"]}
diff += [k for k, v in top.items() if dst.get(k) != v]
if not diff:
    print("RefactorIA Live colors match pi/themes/refactoria.json")
    sys.exit(0)
if mode == "--check":
    print("Out of sync with pi/themes/refactoria.json: " + ", ".join(diff), file=sys.stderr)
    sys.exit(1)
for k in keys:
    dst[k] = src[k]
dst.update(top)
with open(dst_path, "w", encoding="utf-8") as f:
    json.dump(dst, f, indent=2, ensure_ascii=False)
    f.write("\n")
print("Updated: " + ", ".join(diff))
PY
