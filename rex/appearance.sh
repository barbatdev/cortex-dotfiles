#!/usr/bin/env bash
# Apply the RefactorIA (Herdr-like) look to Rex for Mac.
# Rex stores interface settings in the com.superlogical.rex defaults domain and
# picks up changes live. Key names come from the Rex app binary.
# The palette itself must be imported once: Settings > Themes > Import Theme,
# file rex/themes/refactoria. This script then selects it by name.
set -euo pipefail

DOMAIN=com.superlogical.rex
w() { defaults write "$DOMAIN" "$@"; }

# Vertical sidebar on the left, like Herdr.
w Workspace.tabStyle -string vertical
w Workspace.sidebarPosition -string left
# Opaque surfaces tinted with the theme.
w Workspace.interfaceStyle -string useTheme
w Workspace.usesPaneGlass -bool false
# Active pane outlined in the accent, inactive panes faded.
w Workspace.showsActivePaneBorder -bool true
w Workspace.activePaneBorderColor -string accent
w Workspace.fadesInactivePanes -bool true
w Workspace.shellIconTheme -string accent
w Workspace.terminalFontName -string "FiraCode Nerd Font Mono Beard"

# Select the imported "refactoria" theme as the dark theme (its ID is random per import).
id=$(defaults export "$DOMAIN" - | python3 -c '
import json, plistlib, sys
prefs = plistlib.loads(sys.stdin.buffer.read())
themes = json.loads(prefs.get("Workspace.customThemes", b"[]"))
print(next((t["id"] for t in themes if t.get("name") == "refactoria"), ""))
')
if [[ -n "$id" ]]; then
  w Workspace.darkThemeID -string "$id"
  echo "Rex: refactoria theme selected ($id)"
else
  echo "Rex: import rex/themes/refactoria first (Settings > Themes > Import Theme)" >&2
fi
