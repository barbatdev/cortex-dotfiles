#!/usr/bin/env bash
# Installs the RefactorIA Live theme into Gentle Shell. The app notices new
# theme files within a couple of seconds; pick it in Configuration > Theme.
#
#   ./install.sh                 install the theme
#   ./install.sh --demo          also install "RefactorIA Live (demo)", which plays
#                                every conversation state (calm, filling, limit,
#                                compacting, refactored) in 60 s
#   ./install.sh --uninstall     remove both
#   ./install.sh --dir <path>    use another themes folder (or GENTLE_SHELL_THEMES)
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
dest="${GENTLE_SHELL_THEMES:-$HOME/Library/Application Support/gentle-shell-gpui/themes}"
demo=0 uninstall=0
while [ $# -gt 0 ]; do
  case "$1" in
    --demo) demo=1 ;;
    --uninstall) uninstall=1 ;;
    --dir) [ $# -ge 2 ] || { echo "--dir needs a path" >&2; exit 2; }; dest="$2"; shift ;;
    -h|--help) sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown option: $1 (see --help)" >&2; exit 2 ;;
  esac
  shift
done

if [ ! -d "$dest" ]; then
  echo "Themes folder not found: $dest" >&2
  echo "Open Gentle Shell once so it creates it, or pass --dir <path>." >&2
  exit 1
fi

if [ "$uninstall" = 1 ]; then
  for stem in refactoria-live refactoria-live-demo; do
    rm -f "$dest/$stem.js" "$dest/$stem.json" "$dest/previews/$stem.png" "$dest/previews/$stem.txt"
  done
  echo "Removed RefactorIA Live from $dest"
  exit 0
fi

cp "$here/refactoria-live.js" "$here/refactoria-live.json" "$dest/"
echo "Installed RefactorIA Live in $dest"

if [ "$demo" = 1 ]; then
  sed -e 's/^const DEMO = false;/const DEMO = true; /' \
      -e "s/SCENES\['refactoria-live'\]/SCENES['refactoria-live-demo']/" \
      "$here/refactoria-live.js" > "$dest/refactoria-live-demo.js"
  sed -e 's/"RefactorIA Live"/"RefactorIA Live (demo)"/' \
      -e 's/refactoria-live\.js/refactoria-live-demo.js/' \
      "$here/refactoria-live.json" > "$dest/refactoria-live-demo.json"
  grep -q '^const DEMO = true;' "$dest/refactoria-live-demo.js" || { echo "Could not build the demo scene" >&2; exit 1; }
  echo "Installed RefactorIA Live (demo)"
fi
echo "Pick it in Configuration > Theme > Animated backgrounds."
