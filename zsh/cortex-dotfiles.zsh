#region Header
# Dev Zsh Profile — macOS + Ghostty
# YOUR_NAME - YOUR_ORG
#endregion

#region Performance
zmodload zsh/datetime
_PROFILE_START=$EPOCHREALTIME
#endregion

#region Brew
if command -v brew &>/dev/null; then
    eval "$(brew shellenv)"
fi
#endregion

#region PATH
# Moves $1 to the front of PATH (adds it when missing). An entry inherited at the
# end of PATH (sshd, /etc/profile) must still win: on agent-gentle a late
# ~/.local/bin let /usr/bin/gs (Ghostscript) shadow gs.
_cortex_dotfiles_path_prepend() {
    path=("$1" ${path:#$1})
    export PATH
}

# ~/.local/bin always, even before it exists (installers create it later).
_cortex_dotfiles_path_prepend "$HOME/.local/bin"

# One list per OS; each other dir is added only if it exists. Later entries end up
# first (each one is prepended).
if [[ "$(uname)" == Darwin ]]; then
    _cortex_tool_bins=("$HOME/.pi/agent/bin" /usr/local/bin /nix/var/nix/profiles/default/bin "$HOME/.nix-profile/bin" "$HOME/.bun/bin" "$HOME/.volta/bin" "$HOME/.opencode/bin" "$HOME/.local/bin" /opt/homebrew/sbin /opt/homebrew/bin "$HOME/.cargo/bin")
else
    _cortex_tool_bins=("$HOME/.pi/agent/bin" /usr/local/go/bin $HOME/.local/go-*/bin(N) "$HOME/.bun/bin" "$HOME/.local/share/pnpm/bin" /nix/var/nix/profiles/default/bin "$HOME/.nix-profile/bin" "$HOME/.opencode/bin" "$HOME/.local/bin")
fi
for _cortex_bin in "${_cortex_tool_bins[@]}"; do
    [[ -d "$_cortex_bin" ]] && _cortex_dotfiles_path_prepend "$_cortex_bin"
done
unset _cortex_tool_bins _cortex_bin

# pnpm needs PNPM_HOME (or global-bin-dir) for global installs; without it
# `pnpm add -g` fails with ERR_PNPM_NO_GLOBAL_BIN_DIR.
if [[ -z "$PNPM_HOME" && -d "$HOME/.local/share/pnpm" ]]; then
    export PNPM_HOME="$HOME/.local/share/pnpm"
fi
[[ -n "$PNPM_HOME" && -d "$PNPM_HOME" ]] && _cortex_dotfiles_path_prepend "$PNPM_HOME"

# Linux: an inherited PATH may already hold ~/.local/bin after /usr/bin, where the
# prepend helper leaves it alone; move it ahead so `gs` is not Ghostscript.
if [[ "$(uname)" != Darwin ]]; then
    path=("$HOME/.local/bin" ${path:#$HOME/.local/bin})
fi
#endregion

#region Zsh Options
# Historia
HISTFILE="$HOME/.zsh_history"
HISTSIZE=10000
SAVEHIST=10000
setopt HIST_IGNORE_DUPS       # no guardar duplicados consecutivos
setopt HIST_IGNORE_SPACE      # no guardar comandos que empiezan con espacio
setopt SHARE_HISTORY          # compartir historia entre sesiones

# Navegación
setopt AUTO_CD                # escribir un directorio lo hace cd
setopt AUTO_PUSHD             # cd empuja al stack (podés usar popd)
setopt PUSHD_SILENT           # sin output en pushd/popd

# Completado
autoload -Uz compinit && compinit
zstyle ':completion:*' menu select
zstyle ':completion:*' matcher-list 'm:{a-z}={A-Z}'  # case insensitive

# Sin beep
setopt NO_BEEP
#endregion

#region Editor
if command -v nvim &>/dev/null; then
    export EDITOR="$(command -v nvim)"
elif command -v vim &>/dev/null; then
    export EDITOR="$(command -v vim)"
else
    export EDITOR="nano"
fi
export VISUAL="$EDITOR"
#endregion

#region Git Aliases
alias g="git"
ga()  { git add "$@" }
gc()  { git commit -m "$@" }
gp()  { git push "$@" }
gl()  { git log --oneline --graph --decorate --all }
gd()  { git diff "$@" }
gco() { git checkout "$@" }
gb()  { git branch "$@" }
gpl() { git pull "$@" }
gf()  { git fetch "$@" }
gst() { git stash "$@" }
#endregion

#region Navigation
alias ..="cd .."
alias ...="cd ../.."
alias ....="cd ../../.."

_go_dev_dir() {
    local target="$1"
    if [[ -d "$target" ]]; then
        cd "$target"
    else
        _go_first_existing_dir "$target"
    fi
}

_go_first_existing_dir() {
    local target probe
    for target in "$@"; do
        if [[ -d "$target" ]]; then
            cd "$target"
            return
        fi
    done
    # No candidate exists: walk up to the nearest existing ancestor of the
    # first target so navigation commands degrade gracefully on hosts that
    # do not have this part of the workspace layout.
    probe="$1"
    while [[ -n "$probe" && ! -d "$probe" ]]; do
        probe="${probe:h}"
    done
    if [[ -n "$probe" && -d "$probe" ]]; then
        echo "⚠️  Directorio no encontrado: $1 — usando el ancestro más cercano: $probe"
        cd "$probe"
        return
    fi
    echo "❌ Directorio no encontrado: $1"
    return 1
}

dev()         { _go_dev_dir "$WORKSPACE_DIR"; }
barbat()      { _go_dev_dir "$BARBATDEV_DIR"; }
cowork()      { _go_dev_dir "$WORK_PROJECTS_DIR"; }
personal()    { _go_dev_dir "$PERSONAL_PROJECTS_DIR"; }
tools()       { _go_dev_dir "$TOOLS_DIR"; }
worktrees()   { _go_dev_dir "$WORKTREES_DIR"; }
work()        { _go_dev_dir "$WORK_PROJECTS_DIR"; }
innit()       { _go_dev_dir "$INNIT_DIR"; }
refactoria()  { _go_dev_dir "${REFACTORIA_DIR:-$WORKSPACE_DIR/refactoria}"; }
gentle()      { _go_dev_dir "${GENTLE_DIR:-$WORKSPACE_DIR/gentle}"; }
innit-apis()  { _go_dev_dir "$INNIT_APIS_DIR"; }
innit-mobile(){ _go_dev_dir "$INNIT_MOBILE_DIR"; }
innit-webs()  { _go_dev_dir "$INNIT_WEBS_DIR"; }
innit-pcsoft(){ _go_dev_dir "$INNIT_PCSOFT_DIR"; }
dotfiles()    { _go_first_existing_dir "$CORTEX_DOTFILES_DIR" "$_DOTFILES_DIR"; }
#endregion

#region System Aliases
alias c="clear"
[[ "$(uname)" == Darwin ]] && alias o="open"
alias reload="source ~/.zshrc && echo 'Profile recargado!'"

# ls mejorado (usa eza si está instalado)
if command -v eza &>/dev/null; then
    alias ll="eza -la --icons --git"
    alias la="eza -la --icons --git --all"
    alias lt="eza --tree --icons --level=2"
else
    alias ll="ls -lah"
    alias la="ls -lah -A"
fi
#endregion

#region Clipboard
# Copiar texto al clipboard
ccp() {
    if [[ -p /dev/stdin ]]; then
        pbcopy
    else
        echo -n "$*" | pbcopy
    fi
    echo "✓ Copiado al clipboard"
}

# Copiar path al clipboard
cppath() {
    local path="${1:-.}"
    local resolved
    resolved=$(cd "$path" 2>/dev/null && pwd || realpath "$path" 2>/dev/null || echo "$path")
    echo -n "$resolved" | pbcopy
    echo "✓ Path copiado: $resolved"
}
#endregion

#region Developer Tools
# Buscar archivos por nombre
ff() {
    local pattern="${1:?Uso: ff <pattern>}"
    find . -name "*$pattern*" -not -path "*/\.*" 2>/dev/null
}

# IP pública
myip() {
    curl -s "https://api.ipify.org"
    echo
}

# Mostrar el logo de RefactorIA en Braille Unicode bajo demanda.
refactoria-logo() {
    local logo="${_DOTFILES_DIR:-$HOME/dev/personal/cortex-dotfiles}/assets/refactoria-braille.txt"
    if [[ -f "$logo" ]]; then
        cat "$logo"
    else
        echo "Logo RefactorIA no encontrado: $logo"
        return 1
    fi
}

# Matar proceso por nombre
pkill-name() {
    local name="${1:?Uso: pkill-name <nombre>}"
    pkill -f "$name" && echo "✓ Proceso '$name' terminado" || echo "No se encontró proceso: $name"
}
#endregion

#region Edit
# Editar archivos con el mejor editor disponible
edit() {
    local path="${1:?Uso: edit <archivo>}"

    # Verificar si es archivo PCSoft antes de abrir
    if is-pcsoft-forbidden "$path" 2>/dev/null; then
        echo "⛔ ARCHIVO PCSOFT PROHIBIDO: $path"
        echo "   La modificación externa corrompe el archivo permanentemente."
        echo "   Usá el WinDev/WebDev IDE."
        return 1
    fi

    if is-pcsoft-editable "$path" 2>/dev/null; then
        echo "⚠️  ARCHIVO PCSOFT EDITABLE: $path"
        echo "   Solo modificar bloques 'code : |1+'. El IDE debe estar CERRADO."
        echo -n "   ¿Continuar? [s/N] "
        read -r confirm
        [[ "$confirm" =~ ^[sS]$ ]] || return 0
    fi

    "$EDITOR" "$path"
}

alias e="edit"
function ep { edit "$_DOTFILES_DIR/zsh/cortex-dotfiles.zsh" }
#endregion

#region Source Scripts
_ZSHRC_SOURCE="${(%):-%x}"
if [[ -L "$_ZSHRC_SOURCE" ]]; then
    _ZSHRC_SOURCE="$(readlink "$_ZSHRC_SOURCE")"
fi
_DOTFILES_DIR="$(cd "$(dirname "$_ZSHRC_SOURCE")/.." && pwd)"
_SCRIPTS_DIR="$_DOTFILES_DIR/zsh/scripts"

if [[ -d "$_SCRIPTS_DIR" ]]; then
    [[ -f "$_SCRIPTS_DIR/pcsoft-helpers.zsh" ]] && source "$_SCRIPTS_DIR/pcsoft-helpers.zsh"
    [[ -f "$_SCRIPTS_DIR/screenshots.zsh" ]]    && source "$_SCRIPTS_DIR/screenshots.zsh"
    [[ -f "$_SCRIPTS_DIR/claude-helpers.zsh" ]] && source "$_SCRIPTS_DIR/claude-helpers.zsh"
    [[ -f "$_SCRIPTS_DIR/git-helpers.zsh" ]]    && source "$_SCRIPTS_DIR/git-helpers.zsh"
    [[ -f "$_SCRIPTS_DIR/ssh-helpers.zsh" ]]    && source "$_SCRIPTS_DIR/ssh-helpers.zsh"
    [[ -f "$_SCRIPTS_DIR/herdr-helpers.zsh" ]]  && source "$_SCRIPTS_DIR/herdr-helpers.zsh"
    [[ -f "$_SCRIPTS_DIR/profile-helpers.zsh" ]] && source "$_SCRIPTS_DIR/profile-helpers.zsh"
    [[ -f "$_SCRIPTS_DIR/tmux-helpers.zsh" ]]   && source "$_SCRIPTS_DIR/tmux-helpers.zsh"
    [[ -f "$_SCRIPTS_DIR/worktree-helpers.zsh" ]] && source "$_SCRIPTS_DIR/worktree-helpers.zsh"
    [[ -f "$_SCRIPTS_DIR/agent-state.sh" ]] && source "$_SCRIPTS_DIR/agent-state.sh"
fi

alias cortex.agent_state.v1="cortex_agent_state"
alias agent-state="cortex_agent_state"
#endregion

#region Local Overrides
# Cargar configuración local (gitignored: paths personales, tokens, etc.)
_LOCAL_ENV="$_DOTFILES_DIR/local/env.zsh"
[[ -f "$_LOCAL_ENV" ]] && source "$_LOCAL_ENV"
#endregion

#region Environment Variables
# Los overrides locales se cargan antes de calcular rutas derivadas.
export WORKSPACE_DIR="${WORKSPACE_DIR:-$HOME/dev}"
export BARBATDEV_DIR="${BARBATDEV_DIR:-$WORKSPACE_DIR/barbatdev}"
export WORK_PROJECTS_DIR="${WORK_PROJECTS_DIR:-$WORKSPACE_DIR/innit-sas}"
export PERSONAL_PROJECTS_DIR="${PERSONAL_PROJECTS_DIR:-$BARBATDEV_DIR/products}"
export TOOLS_DIR="${TOOLS_DIR:-$BARBATDEV_DIR/tools}"
export WORKTREES_DIR="${WORKTREES_DIR:-$WORKSPACE_DIR/worktrees}"
export INNIT_DIR="${INNIT_DIR:-$WORK_PROJECTS_DIR}"
export REFACTORIA_DIR="${REFACTORIA_DIR:-$WORKSPACE_DIR/refactoria}"
export GENTLE_DIR="${GENTLE_DIR:-$WORKSPACE_DIR/gentle}"
export INNIT_APIS_DIR="${INNIT_APIS_DIR:-$INNIT_DIR/apis}"
export INNIT_MOBILE_DIR="${INNIT_MOBILE_DIR:-$INNIT_DIR/mobile}"
export INNIT_WEBS_DIR="${INNIT_WEBS_DIR:-$INNIT_DIR/webs}"
export INNIT_PCSOFT_DIR="${INNIT_PCSOFT_DIR:-$INNIT_DIR/pcsoft}"
export CORTEX_DOTFILES_DIR="${CORTEX_DOTFILES_DIR:-$BARBATDEV_DIR/cortex/cortex-dotfiles}"
export SCREENSHOTS_DIR="${SCREENSHOTS_DIR:-$HOME/Screenshots}"
export CLAUDE_CODE_EFFORT_LEVEL="${CLAUDE_CODE_EFFORT_LEVEL:-high}"
export CORTEX_HOME="${CORTEX_HOME:-$HOME/.cortex}"
export CORTEX_ROOT="${CORTEX_ROOT:-$BARBATDEV_DIR/cortex/cortex}"
export CORTEX_MULTIPLEXER="${CORTEX_MULTIPLEXER:-herdr}"
# gs sync installs the Gentle stack from main: every host follows the beta channel.
export GENTLE_AI_CHANNEL="${GENTLE_AI_CHANNEL:-beta}"
# Stop gentle-shell startup auto-setup: it reprovisions companions and its
# bundled gentle-ai replaces Engram with v1. Set to 0 to opt back in.
export GENTLE_SHELL_NO_AUTO_SETUP="${GENTLE_SHELL_NO_AUTO_SETUP:-1}"
# On the beta channel gentle-ai installs Engram with `go install .../engram/cmd/engram@main`,
# the pre-v3 module path, which yields Engram v1. Pointing it at our own binary
# makes gentle-ai use that one instead of installing; gs sync keeps it on v3.
export GENTLE_AI_ENGRAM_BIN="${GENTLE_AI_ENGRAM_BIN:-$HOME/.local/bin/engram}"
#endregion

#region Herdr Clipboard
# Herdr terminals (started by herdr-core, marked by HC_TERMINAL_ID) are watched
# from another machine's Herdr window. herdr-core hands them this host's desktop
# (DISPLAY, WAYLAND_DISPLAY) when it has one, so programs like Pi copy into this
# host's clipboard and never send OSC 52 to the viewing machine. Drop the
# desktop for those shells only; other shells on the host keep it.
if [[ -n "${HC_TERMINAL_ID:-}" && -z "${SSH_CONNECTION:-}" ]]; then
    unset DISPLAY WAYLAND_DISPLAY
fi
#endregion

#region Atuin
# Historial de shell con búsqueda avanzada (reemplaza Ctrl+R)
if command -v atuin &>/dev/null; then
    eval "$(atuin init zsh)"
fi
#endregion

#region Starship
if command -v starship &>/dev/null; then
    eval "$(starship init zsh)"
fi
#endregion

#region Welcome
_welcome() {
    local ms
    ms=$(printf "%.0f" "$(( (EPOCHREALTIME - _PROFILE_START) * 1000 ))")

    echo ""
    echo "  ╔══════════════════════════════════════╗"
    echo "  ║      Dev Environment                 ║"
    echo "  ╠══════════════════════════════════════╣"
    printf "  ║  ⚡ Cargado en \033[1;32m%sms\033[0m\n" "$ms"
    printf "  ║  🕐 \033[1;34m%s\033[0m\n" "$(date '+%H:%M:%S')"
    echo "  ╚══════════════════════════════════════╝"
    echo ""
    echo "  \033[90mescribí\033[0m \033[1;33mhelp-profile\033[0m \033[90mpara ver comandos disponibles\033[0m"
    echo ""
}

help-profile() {
    local T="\033[1;33m"  # título (amarillo)
    local C="\033[1;36m"  # comando (cyan)
    local R="\033[0m"     # reset

    echo ""
    echo "${T}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${R}"
    echo "${T}  Zsh — Referencia rápida                 ${R}"
    echo "${T}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${R}"

    echo "\n${T}Git identidades${R}"
    echo "  ${C}git-workdev       ${R}Setear identidad de trabajo en repo actual"
    echo "  ${C}git-personaldev   ${R}Setear identidad personal en repo actual"
    echo "  ${C}git-whoami        ${R}Ver identidad y remote configurados"
    echo "  ${C}clone-workdev     ${R}Clonar repo de cuenta de trabajo"
    echo "  ${C}clone-personaldev ${R}Clonar repo de cuenta personal"

    echo "\n${T}Navegación${R}"
    echo "  ${C}dev               ${R}cd ~/dev"
    echo "  ${C}barbat            ${R}cd ~/dev/barbatdev"
    echo "  ${C}cowork            ${R}cd ~/dev/innit-sas"
    echo "  ${C}personal          ${R}cd ~/dev/barbatdev/products"
    echo "  ${C}tools             ${R}cd ~/dev/barbatdev/tools"
    echo "  ${C}worktrees         ${R}cd ~/dev/worktrees"
    echo "  ${C}work              ${R}cd ~/dev/innit-sas"
    echo "  ${C}innit            ${R}cd ~/dev/innit-sas"
    echo "  ${C}innit-apis       ${R}cd ~/dev/innit-sas/apis"
    echo "  ${C}innit-mobile     ${R}cd ~/dev/innit-sas/mobile"
    echo "  ${C}innit-webs       ${R}cd ~/dev/innit-sas/webs"
    echo "  ${C}innit-pcsoft     ${R}cd ~/dev/innit-sas/pcsoft"
    echo "  ${C}dotfiles         ${R}cd ~/dev/barbatdev/cortex/cortex-dotfiles"
    echo "  ${C}.., ..., ....     ${R}Subir 1, 2 o 3 niveles"

    echo "\n${T}Claude Code${R}"
    echo "  ${C}cc [path]         ${R}Abrir Claude Code en directorio"
    echo "  ${C}oc [path]         ${R}Abrir OpenCode en directorio"
    echo "  ${C}ccx <ctx> [p]     ${R}Claude Code con contexto inicial"
    echo "  ${C}ccd [sub]         ${R}Navegar al Claude workspace"
    echo "  ${C}ccclip <files>    ${R}Copiar código al clipboard"

    echo "\n${T}OmniWM — ventanas${R}"
    echo "  ${C}⌥ + flechas       ${R}Cambiar foco"
    echo "  ${C}⌥⇧ + flechas      ${R}Reordenar ventanas en el workspace (sin agrupar)"
    echo "  ${C}⌃⌥⌘ + flechas     ${R}Mover ventana a otro monitor"
    echo "  ${C}⌥⌘F              ${R}Expandir / restaurar (sin fullscreen nativo)"

    echo "\n${T}OmniWM — workspaces del monitor activo${R}"
    echo "  ${C}⌥⌘ + 1–7         ${R}Cambiar de workspace"
    echo "  ${C}⌥⌘⇧ + 1–7        ${R}Mandar ventana al workspace"
    echo "  Vertical: 1 Grok · 2 Discord · 3 WhatsApp + Web"
    echo "  4 ChatGPT · 5 Spotify · 6 Herdr · 7 X"
    echo "\n  ⌃ Control (o Caps Lock) · ⌥ Option · ⇧ Shift · ⌘ Command"
    echo "  Caps Lock: toque Escape / mantener Left Control"
    echo ""
}

_welcome
#endregion

# opencode
_cortex_dotfiles_path_prepend "$HOME/.opencode/bin"

# bun
export BUN_INSTALL="$HOME/.bun"
_cortex_dotfiles_path_prepend "$BUN_INSTALL/bin"

# bun completions
[ -s "$BUN_INSTALL/_bun" ] && source "$BUN_INSTALL/_bun"
_cortex_dotfiles_path_prepend "/opt/homebrew/opt/bc/bin"

# gentle-ai's managed launchers (OpenCode background subagents) must win on PATH.
[[ -d "$HOME/.gentle-ai/bin" ]] && _cortex_dotfiles_path_prepend "$HOME/.gentle-ai/bin"
unfunction _cortex_dotfiles_path_prepend

#region Syntax Highlighting
# RefactorIA command-line colors: typed commands, arguments, strings and errors,
# plus inline suggestions from history. Plugins live in
# ~/.local/share/zsh/plugins (install.sh clones them); missing ones are skipped.
_ZSH_PLUGINS_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/zsh/plugins"
if [[ -r "$_ZSH_PLUGINS_DIR/zsh-autosuggestions/zsh-autosuggestions.zsh" ]]; then
    ZSH_AUTOSUGGEST_HIGHLIGHT_STYLE="fg=#B8AEC8"
    source "$_ZSH_PLUGINS_DIR/zsh-autosuggestions/zsh-autosuggestions.zsh"
fi

# Completion menu: the selected entry in brand violet.
zstyle ':completion:*' list-colors 'ma=48;2;113;39;255;38;2;255;255;255'

# Last: it wraps every widget defined before it.
if [[ -r "$_ZSH_PLUGINS_DIR/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh" ]]; then
    source "$_ZSH_PLUGINS_DIR/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh"
    typeset -gA ZSH_HIGHLIGHT_STYLES
    ZSH_HIGHLIGHT_STYLES[default]="fg=#C7A6FF"
    ZSH_HIGHLIGHT_STYLES[unknown-token]="fg=#FF6B8A,bold"
    ZSH_HIGHLIGHT_STYLES[reserved-word]="fg=#C7A6FF,bold"
    for _style in command builtin alias suffix-alias global-alias function precommand hashed-command autodirectory; do
        ZSH_HIGHLIGHT_STYLES[$_style]="fg=#A477FF,bold"
    done
    unset _style
    ZSH_HIGHLIGHT_STYLES[commandseparator]="fg=#FFC857"
    ZSH_HIGHLIGHT_STYLES[redirection]="fg=#8CC8FF"
    ZSH_HIGHLIGHT_STYLES[globbing]="fg=#8CC8FF"
    ZSH_HIGHLIGHT_STYLES[path]="fg=#C7A6FF,underline"
    ZSH_HIGHLIGHT_STYLES[single-hyphen-option]="fg=#C7A6FF"
    ZSH_HIGHLIGHT_STYLES[double-hyphen-option]="fg=#C7A6FF"
    ZSH_HIGHLIGHT_STYLES[single-quoted-argument]="fg=#FFE08A"
    ZSH_HIGHLIGHT_STYLES[double-quoted-argument]="fg=#FFE08A"
    ZSH_HIGHLIGHT_STYLES[dollar-quoted-argument]="fg=#FFE08A"
    ZSH_HIGHLIGHT_STYLES[back-quoted-argument]="fg=#A477FF"
    ZSH_HIGHLIGHT_STYLES[comment]="fg=#A39AB5"
fi
unset _ZSH_PLUGINS_DIR
#endregion
