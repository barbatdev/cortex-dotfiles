#!/usr/bin/env bash
# Measures what RefactorIA Live costs in the app: the CPU of a second, isolated
# Gentle Shell (its own temporary HOME, so your settings and sessions are not
# touched) for each theme. A window opens and closes once per run; it takes
# about six minutes. CPU is the process's CPU time over wall time, after a
# 12 s warm-up. It doesn't measure GPU or battery, and a covered window may
# draw less.
set -u
here="$(cd "$(dirname "$0")" && pwd)"
H="$(mktemp -d)/home"
D="$H/Library/Application Support/gentle-shell-gpui"
BIN="${GENTLE_SHELL_BIN:-/Applications/Gentle Shell.app/Contents/MacOS/gentle-shell-gpui}"
[ -x "$BIN" ] || { echo "Gentle Shell not found: $BIN (set GENTLE_SHELL_BIN)" >&2; exit 1; }
mkdir -p "$D/themes"
"$here/install.sh" --demo --dir "$D/themes" >/dev/null
secs() { ps -o cputime= -p "$1" | awk -F: '{ if (NF==3) print $1*3600+$2*60+$3; else print $1*60+$2 }'; }

run() { # theme, motion, seconds
  printf '{"theme":"%s","backdropMotion":"%s","animateWhenUnfocused":true,"remoteHost":{"enabled":false}}\n' "$1" "$2" > "$D/settings.json"
  HOME="$H" "$BIN" >/dev/null 2>&1 &
  local pid=$!
  sleep 12
  if ! kill -0 "$pid" 2>/dev/null; then echo "$1 ($2): the app did not start"; return; fi
  local a b; a=$(secs "$pid"); sleep "$3"; b=$(secs "$pid")
  awk -v n="$1" -v m="$2" -v a="$a" -v b="$b" -v s="$3" 'BEGIN{printf "%-26s %-7s %5.1f%% of a core (%s s)\n", n, m, (b-a)/s*100, s}'
  kill "$pid" 2>/dev/null; sleep 3; kill -9 "$pid" 2>/dev/null || true
}

run "Studio" fluid 30
run "RefactorIA Live" fluid 30
run "RefactorIA Live (demo)" fluid 62
run "Aurora" fluid 30
run "Koi Pond" fluid 30
run "RefactorIA Live (demo)" smooth 62
run "Studio" fluid 30
rm -rf "$(dirname "$H")"
