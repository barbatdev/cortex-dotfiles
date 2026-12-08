#!/usr/bin/env bash
# Installs RefactorIA Live into Gentle Shell's themes folder, plus a demo copy
# that plays every conversation state (calm, filling, limit, compacting,
# refactored) in 60 s, since the app's previews never have a conversation.
# The demo's preview shows them at t = 2, 8, 20 and 45 s.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
dest="${1:-$HOME/Library/Application Support/gentle-shell-gpui/themes}"
cp "$here/refactoria-live.js" "$here/refactoria-live.json" "$dest/"
sed -e 's/^const DEMO = false;/const DEMO = true; /' -e "s/SCENES\['refactoria-live'\]/SCENES['refactoria-live-demo']/" \
  "$here/refactoria-live.js" > "$dest/refactoria-live-demo.js"
sed -e 's/"RefactorIA Live"/"RefactorIA Live (demo)"/' -e 's/refactoria-live\.js/refactoria-live-demo.js/' \
  "$here/refactoria-live.json" > "$dest/refactoria-live-demo.json"
echo "Installed in $dest; previews appear in $dest/previews within a few seconds."
