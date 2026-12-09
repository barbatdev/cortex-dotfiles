#!/usr/bin/env bash
# Regression tests for the PATH region of zsh/cortex-dotfiles.zsh.
# Sources the profile in a throwaway HOME with a stubbed uname; never reads local/env.zsh.
# Usage: tests/zsh_path_test.sh
set -uo pipefail

PROFILE="$(cd "$(dirname "$0")/.." && pwd)/zsh/cortex-dotfiles.zsh"
fails=0

ok()  { printf 'ok   %s\n' "$1"; }
bad() { printf 'FAIL %s\n' "$1"; fails=$((fails + 1)); }

# run_profile OS: source the profile with ~/.local/bin inherited AFTER the system dirs.
# Sets P (resulting PATH) and GS_OUT (which gs ran).
run_profile() {
  T=$(cd "$(mktemp -d)" && pwd -P)
  H="$T/home"
  mkdir -p "$H/.local/bin" "$H/.gentle-ai/bin" "$H/.cargo/bin" "$T/sys" "$T/stub"
  # Fake Ghostscript in a system dir and the real gs launcher in ~/.local/bin.
  printf '#!/bin/sh\necho ghostscript\n' > "$T/sys/gs"
  printf '#!/bin/sh\necho gentle\n' > "$H/.local/bin/gs"
  # uname with no args reports the simulated OS; anything else goes to the real one.
  printf '#!/bin/sh\n[ $# -eq 0 ] && { echo %s; exit 0; }\nexec /usr/bin/uname "$@"\n' "$1" > "$T/stub/uname"
  chmod +x "$T/sys/gs" "$H/.local/bin/gs" "$T/stub/uname"
  OUT=$(HOME="$H" PATH="$T/stub:$T/sys:/usr/bin:/bin:$H/.local/bin" ZDOTDIR="$T" \
    zsh -f -c "source '$PROFILE' >/dev/null 2>&1; print -r -- \$PATH; gs" 2>/dev/null)
  P=$(printf '%s\n' "$OUT" | head -1)
  GS_OUT=$(printf '%s\n' "$OUT" | tail -1)
}

idx() { printf '%s\n' "$P" | tr ':' '\n' | grep -nxF "$1" | head -1 | cut -d: -f1; }

# Linux: ~/.local/bin must beat system dirs so gs is not Ghostscript.
run_profile Linux
local_i=$(idx "$H/.local/bin"); sys_i=$(idx "$T/sys"); usr_i=$(idx /usr/bin); ga_i=$(idx "$H/.gentle-ai/bin")
[ -n "$local_i" ] && [ "$local_i" -lt "$sys_i" ] && [ "$local_i" -lt "$usr_i" ] \
  && ok "linux: ~/.local/bin moves ahead of system dirs" || bad "linux: ~/.local/bin moves ahead of system dirs ($P)"
[ "$(printf '%s\n' "$P" | tr ':' '\n' | grep -cxF "$H/.local/bin")" = 1 ] \
  && ok "linux: ~/.local/bin appears once" || bad "linux: ~/.local/bin appears once ($P)"
[ "$GS_OUT" = gentle ] && ok "linux: gs resolves to ~/.local/bin" || bad "linux: gs resolves to ~/.local/bin (got $GS_OUT)"
[ "$ga_i" = 1 ] && ok "linux: ~/.gentle-ai/bin stays first" || bad "linux: ~/.gentle-ai/bin stays first ($P)"
rm -rf "$T"

# Darwin: original precedence is preserved; an inherited ~/.local/bin stays behind ~/.cargo/bin.
run_profile Darwin
local_i=$(idx "$H/.local/bin"); cargo_i=$(idx "$H/.cargo/bin"); ga_i=$(idx "$H/.gentle-ai/bin")
[ -n "$cargo_i" ] && [ -n "$local_i" ] && [ "$cargo_i" -lt "$local_i" ] \
  && ok "darwin: ~/.cargo/bin keeps precedence over ~/.local/bin" || bad "darwin: ~/.cargo/bin keeps precedence over ~/.local/bin ($P)"
[ "$ga_i" = 1 ] && ok "darwin: ~/.gentle-ai/bin stays first" || bad "darwin: ~/.gentle-ai/bin stays first ($P)"
rm -rf "$T"

[ "$fails" -eq 0 ] && echo "all passed" || { echo "$fails failed"; exit 1; }
