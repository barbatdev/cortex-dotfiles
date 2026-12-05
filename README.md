# dotfiles

Configuración local extraida de `cortex`: terminal, shell, prompt, helpers de AI CLI y herramientas de desarrollo para macOS.

## CI

GitHub Actions ejecuta un smoke check mínimo en pull requests y pushes a `main`: sintaxis Zsh/Bash, JSON con `jq`, TOML con `python3`/`tomllib`, y `./install.sh --check` cuando el instalador lo soporte.

## Stack

- **Terminal**: [Ghostty](https://ghostty.org/) y Alacritty
- **Shell**: Zsh en macOS y Linux, con syntax highlighting y sugerencias en colores RefactorIA
- **Prompt**: [Starship](https://starship.rs/) — prompt local RefactorIA aprobado
- **Multiplexor**: tmux + helpers de sesión
- **Barra macOS**: [SketchyBar](https://github.com/FelixKratz/SketchyBar) con base oscura RefactorIA y acentos semánticos adaptados
- **Keyboard remaps macOS**: [Karabiner-Elements](https://karabiner-elements.pqrs.org/) con profile `cortex`
- **Editor terminal**: Neovim basado en LazyVim/Gentleman.Dots; la config host selecciona `gentleman-kanagawa-blur` y no se encontró un overlay RefactorIA en la auditoría
- **Ls**: [eza](https://github.com/eza-community/eza)
- **AI CLI UX**: Claude Code statusline, OpenCode helpers y herdr local/remoto
- **Workflow docs**: [Herdr workflow](docs/herdr-workflow.md) y [keymaps prácticos](docs/keymaps.md)
- **Supply-chain guardrails**: defaults globales para `uv`, `npm`, `pnpm` y `bun`
- **Fuente**: FiraCode Nerd Font + variante custom RefactorIA

## Instalación

### macOS

```bash
mkdir -p ~/.cortex
git clone <repo-url> ~/.cortex/cortex-dotfiles
cd ~/.cortex/cortex-dotfiles
bash install.sh
```

Para auditar el entorno sin instalar paquetes ni modificar archivos:

```bash
bash install.sh --check
```

Para previsualizar lo que haría la instalación sin mutar archivos, instalar paquetes, arrancar servicios ni crear `local/env.zsh`:

```bash
bash install.sh --dry-run
```

El instalador macOS:

1. Instala dependencias via Homebrew (starship, tmux, lazygit, neovim, eza, sketchybar, Karabiner-Elements, FiraCode Nerd Font)
2. Hace backup de configs existentes con timestamp
3. Crea symlinks de los dotfiles y guardrails globales (`.npmrc`, `pnpm/rc`, `.bunfig.toml`, `uv.toml`)
4. Instala los themes y launchers Barbatdev/RefactorIA sin activarlos
5. Intenta seleccionar el profile `cortex` de Karabiner si `karabiner_cli` está disponible
6. Intenta arrancar/recargar `sketchybar` sin cortar la instalación si macOS requiere permisos
7. Crea `local/env.zsh` desde el template

### Backups y restore

Cada destino de symlink existente que no apunte ya al repo se respalda antes de
reescribirlo como `<destino>.bak_<YYYYMMDD_HHMMSS>`:

- Un symlink existente se respalda con `cp -P` (el link, sin seguir su destino).
- Un archivo o directorio real se respalda con `cp -R`.

Restore manual:

```bash
# 1. Quitá el symlink administrado
rm ~/.zshrc
# 2. Restaurá el backup más reciente (lista con ls -la ~/.zshrc.bak_*)
cp -R ~/.zshrc.bak_20260213_101500 ~/.zshrc
```

Para directorios completos (por ejemplo `~/.config/opencode/themes`), borrá el
symlink y usá `cp -R backup directorio`. Los backups no se limpian
automáticamente; revisalos periódicamente con:

```bash
find ~ -maxdepth 4 -name '*.bak_[0-9]*' -print
```

Si un destino es un directorio real (no symlink), el instalador aborta antes de
tocar nada: movelo o borralo y volvé a correr `install.sh`.

## Routing de modelos de Pi (gentle-pi profiles)

`pi/gentle-ai/profiles.json` versiona los profiles de modelos de gentle-pi (`/gentle:profiles`): qué modelo usa el orquestador y cada subagente. `./install.sh` corre `scripts/sync-pi-model-profiles.py`, que:

- mezcla esos profiles en `~/.pi/gentle-ai/profiles.json` y `~/.gentle-shell/gentle-ai/profiles.json`. Los profiles del repo reemplazan a los locales con el mismo nombre; los profiles que sólo existen en local se conservan, igual que `current`;
- materializa el profile activo en `agent/settings.json` (orquestador), `agent/subagents.json` y el frontmatter de `agent/agents/*.md`.

Cada archivo que cambia queda con backup `*.bak-profiles-<fecha>`. Correrlo dos veces no cambia nada. Para editar el routing, modificá el JSON del repo y corré `python3 scripts/sync-pi-model-profiles.py` (`--dry-run` muestra qué cambiaría).

## Perfiles visuales opt-in

`./install.sh` instala estos assets mediante symlinks individuales. No cambia el theme activo de Pi, Herdr o Ghostty; tampoco modifica Starship.

| Comando | Resultado |
| --- | --- |
| `hbarbatdev` | Abre un Herdr Barbatdev con config y sockets privados |
| `hrefactoria` | Abre un Herdr RefactorIA con config y sockets privados |
| `gbarbatdev` | Abre una instancia local y aislada de Ghostty con Barbatdev |
| `grefactoria` | Abre una instancia local y aislada de Ghostty con RefactorIA |

### Rex

`rex/init.lua` se linkea a `~/.config/rex/init.lua` (keybindings migrados de tmux, Herdr y Ghostty). El look RefactorIA de Herdr se aplica en dos pasos:

1. Importar `rex/themes/refactoria` (generado desde `herdr/desktop/themes/refactoria.json`) en Rex: Settings → Themes → Import Theme.
2. Correr `rex/appearance.sh`: selecciona ese theme y configura sidebar vertical, superficies teñidas, borde del pane activo en accent y panes inactivos atenuados. Rex aplica los cambios en vivo.

Acción **Open Worktree** (`worktree_open`, `ctrl+a w` o paleta): lista los worktrees git bajo `~/dev` (`rex/worktrees.lua`) y abre una tab en el elegido. Sin interacción: `rex do worktree_open path=<dir>`.

Acción **Open Space** (`space_open`, `ctrl+a shift+s` o paleta; port de herdr `refactoria-spaces`): lista repos bajo `~/dev` con sus worktrees agrupados bajo el checkout principal (`├─`/`└─`), branch `↑ahead ↓behind` y `●` si hay cambios sin commitear (`rex/spaces.lua`); enfoca la sesión con el nombre de la carpeta o la crea ahí. Sin interacción: `rex do space_open path=<dir>`. Abre al instante (~0,3 s con ~310 worktrees: solo `git worktree list`); ahead/behind/`●` salen de la caché `$XDG_CACHE_HOME/cortex/rex-spaces.json` (default `~/.cache/cortex/rex-spaces.json`) que `rex/events.lua` refresca al arrancar, cada 120 s y al hacer `cd` dentro de un worktree; sin entrada (o con branch distinta) se muestra solo la branch. Acción **Refresh Spaces** (`spaces_refresh`, paleta) la reconstruye a demanda.

Acción **GitHub** (`github_open`, en la paleta; port de herdr `refactoria-github`, `rex/github.lua`): del repo del pane enfocado elige sección PRs / Issues / CI / Inbox (cantidad y `●` si algo te necesita) y luego el ítem, que se abre en el navegador; un PR también puede hacer checkout en un worktree hermano `<repo>-pr-N` abierto en tab nueva. Datos vía `gh --json`; sin interacción de sección: `rex do github_open repo=<dir> section=prs`.

Acción **Toggle Dock** (`dock_toggle`, `ctrl+a b`; el sidebar propio de Rex queda en `cmd+b`/`cmd+/`): abre o cierra a la izquierda de la window un pane con `rex/dock.py` (curses, paleta RefactorIA, diseño `design/rex-dock/01-split-roles.html`), el sidebar fijo de herdr con Espacios arriba (55%, `space_open`) y la bandeja de Agentes abajo (45%, NEEDS YOU / RUNNING / RECENT con resumen ▲N ◆N, `agent_jump`). Mientras el dock está abierto oculta el sidebar nativo de Rex y al cerrarlo lo restaura (solo si lo ocultó el dock); j/k mueven, tab cambia de sección, enter abre/salta, r refresca, q sale. GitHub no va en el dock (en herdr es el panel derecho; `ctrl+a g`).

Acción **Toggle GitHub Panel** (`panel_toggle`, `ctrl+a g`): abre o cierra a la derecha (~44 columnas) un pane con `rex/panel.py` para el repo del pane enfocado: pestañas PRs / Issues / CI / Inbox con cantidad y `●`, datos de `rex/github.lua` cada 60 s; j/k mueven, ←/→ o 1-4 cambian de pestaña, enter abre en el navegador, `w` hace checkout del PR en un worktree, r refresca, q sale.

Acción **Jump to Agent** (`agent_jump`, `b` en el modo `agents` o paleta): lista los panes de la sesión que reportan `program_status` (blocked primero, luego working y done; `rex/agents.lua`) y enfoca el elegido. Sin interacción: `rex do agent_jump block=<id>`.

Modo **agents** (`ctrl+a a`, estilo Herdr): `h`/`j`/`k`/`l` mueven el foco entre panes, `b` corre `agent_jump`, `w` corre `worktree_open`; `escape`/`enter` salen.

Acción **Open Dev Layout** (`dev_layout`, `ctrl+a d` o paleta): abre una tab en un worktree con el agente a la izquierda (`agent=claude` por defecto, o `pi`) y una shell a la derecha, ambos en ese cwd. Sin interacción: `rex do dev_layout path=<dir> agent=pi`.

Navegación de agentes (estilo Herdr, orden de `agent_jump`): `ctrl+a alt+j`/`cmd+]` siguiente (`agent_next`), `ctrl+a alt+k`/`cmd+[` anterior (`agent_prev`), `ctrl+a ctrl+1..9` agente N (`agent_focus n=N`); el resto de `herdr/desktop/keys.json` está mapeado o documentado en `rex/init.lua`.

Eventos: en macOS `install.sh` instala el LaunchAgent `dev.barbat.rex-events` (renderizado desde `rex/dev.barbat.rex-events.plist.template` con la ruta real de `rex` y del repo en `~/Library/LaunchAgents/`), que al iniciar sesión corre `rex --autostart=false do rex/events.lua --all` y lo mantiene vivo (KeepAlive; si Rex.app no está corriendo reintenta cada 30 s sin levantar un server propio). Log: `~/Library/Logs/rex-events.log`. Para detenerlo: `launchctl bootout gui/$(id -u)/dev.barbat.rex-events` (vuelve con `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/dev.barbat.rex-events.plist` o el próximo `./install.sh`). El script queda escuchando y renombra cada pane con el nombre del repo/worktree git de su cwd (o el directorio) al recibir `terminal.pwd_changed` (OSC 7), y le agrega `✗ <código>` cuando el programa termina con error.
El mismo script auto-nombra cada tab (window) "Programa · contexto" con las reglas de herdr `refactoria-tabs` (`rex/tabs_lib.lua`): conserva los nombres manuales y desambigua duplicados con label de pane, branch o ` · 2`. Guarda por sesión el último nombre aplicado en `$XDG_STATE_HOME/cortex/rex-tabs/` (por defecto `~/.local/state/cortex/rex-tabs/`), para seguir actualizándolo tras reinicios del script, recargas o vencimientos de `--for`. Solo registra renombres aceptados por Rex; si no puede guardar, informa `rex tab ownership:` en el log. Un estado ausente o corrupto no autoriza sobrescribir labels personalizados. Para recuperar tabs nombradas por una versión anterior sin ese registro, restablecer su label a vacío una vez; no se adivina la autoría por el formato del nombre.

Regresión de reinicios sin servidor Rex: instalar `lupa` en un entorno virtual y ejecutar `python3 -B -m unittest tests/rex_events_test.py` (Lua 5.1 con API Rex simulada y archivos de estado reales). Los tests live siguen en `python3 -B -m unittest tests/rex_test.py` y requieren Rex.

Los launchers `g*` usan una instancia nueva de Ghostty, heredan la config base explícitamente antes del overlay visual y esperan hasta que esa instancia se cierre para poder limpiar su config temporal. Los launchers `h*` requieren ejecutarse desde una shell externa a Herdr; una invocación realmente anidada se rechaza para proteger el workspace activo.

## Pilotos visuales locales aprobados

Los launchers y themes Barbatdev/RefactorIA de esta sección son pilotos locales aprobados y opt-in. No deben confundirse con los pilotos visuales aprobados para Starship (prompt RefactorIA) y SketchyBar (barra RefactorIA con acentos semánticos adaptados).

- **agent-dev**: no tiene SketchyBar; la apariencia local de SketchyBar permanece sin cambios.

Este work unit sólo corrige documentación; no cambia visualmente el host.

## Límite Nix + Home Manager (W1)

W1 agrega solamente una base de Flake y Home Manager al repositorio. No instala Nix, no genera `flake.lock`, no activa Home Manager y no cambia ningún archivo del host.

### Verificación segura ahora

```bash
bash scripts/nix-preflight.sh
bash scripts/test-nix-preflight.sh
bash -n scripts/nix-preflight.sh scripts/test-nix-preflight.sh
```

El preflight es de solo lectura y sin red: usa `--offline` y `--no-write-lock-file`. En una máquina sin Nix termina con estado no cero de forma esperada, pero no cambia el host. Su contrato de readiness exige macOS `arm64` o `x86_64`, un usuario y `HOME` válidos, Nix disponible y los inputs bloqueados ya disponibles localmente.

### Ownership y próximo bootstrap

| Área | Owner en W1 |
| --- | --- |
| Symlinks, servicios y fuentes actuales | `install.sh` |
| Zsh y Ghostty | Configuración actual, sin cambios |
| `flake.nix` y `nix/home.nix` | Base inactiva de Home Manager |
| Linux | La configuración pura para Linux es `homeConfigurations.jbarbat-linux`: usa `x86_64-linux`, `/home/jbarbat` y declara solo `starship` como runtime mínimo. |

El bootstrap queda explícitamente diferido a un work unit revisado. Después de instalar Nix por fuera de este repositorio, ese trabajo podrá generar el lock con:

```bash
nix --extra-experimental-features 'nix-command flakes' flake lock
```

Ese comando resuelve inputs y modifica `flake.lock`; por eso no es parte de W1. También quedan diferidos cualquier `home-manager switch`, `nix run ... switch`, instalación de paquetes, cambio de shell, `chsh` o servicios.

La configuración pura de W1 es `homeConfigurations.jbarbat`: declara `username = "jbarbat"`, `homeDirectory = "/Users/jbarbat"` y `system = "aarch64-darwin"` de forma explícita y revisable. Una futura activación debe seleccionar ese target sin derivar valores de la máquina en tiempo de evaluación.

Para volver atrás de W1 basta quitar `flake.nix`, `nix/`, `scripts/nix-preflight.sh`, `scripts/test-nix-preflight.sh` y esta sección. No hay estado de host que revertir porque W1 no activó nada.

## Estructura

```
dotfiles/
├── claude/                   # Claude Code statusline y themes
├── docs/                     # Referencias operativas y keymaps
├── ghostty/                  # Config, perfiles visuales, muxy legado y shaders
├── gs/                       # gs: binario Go (sync, doctor, worktrees) → ~/.local/bin/gs
├── herdr/                    # Config base y perfiles visuales
├── pi/                       # Themes de Pi
├── fonts/                    # Fuente RefactorIA y script de regeneración
├── npm/                      # Global npm defaults (~/.npmrc)
├── pnpm/                     # Global pnpm defaults (~/Library/Preferences/pnpm/rc)
├── bun/                      # Global bun defaults (~/.bunfig.toml)
├── uv/                       # Global uv defaults (~/.config/uv/uv.toml)
├── zsh/
│   ├── zshrc                 # Profile principal (~/.zshrc)
│   └── scripts/
│       ├── claude-helpers.zsh   # Integración Claude Code
│       ├── ssh-helpers.zsh      # SSH con contexto de host
│       ├── git-helpers.zsh      # Identidades Git y clone helpers
│       ├── tmux-helpers.zsh     # Helpers tmux
│       ├── worktree-helpers.zsh # Helpers git worktree
│       ├── screenshots.zsh      # Manejo de screenshots macOS
│       └── pcsoft-helpers.zsh   # Protección archivos PCSoft
├── tmux/                     # Config tmux
├── lazygit/                  # Config lazygit
├── karabiner/                # Config Karabiner-Elements (~/.config/karabiner/karabiner.json)
├── nvim/                     # Notas de configuración Neovim del host (Kanagawa Blur, sin overlay)
├── sketchybar/               # Barra macOS y plugins
├── starship/
│   └── starship.toml         # Prompt (~/.config/starship.toml)
├── local/
│   └── env.zsh.example       # Template de config local (gitignored)
└── install.sh
```

## Boundary con Cortex

Este repo sigue siendo standalone: `install.sh` no requiere tener el repo `cortex` disponible y estos dotfiles deben poder instalarse por sí solos.

Algunos artefactos viven acá temporalmente porque nacieron junto al setup personal, pero conceptualmente son propios del producto Cortex y no deberían tener a `cortex-dotfiles` como source of truth permanente:

- `opencode/themes/` — themes Cortex para OpenCode.
- `claude/themes/` — themes Cortex para Claude Code.
- `claude/statusline.sh` — statusline orientada a superficies Cortex.
- `docs/agent-state-v1.md` — contrato `cortex.agent_state.v1`.
- `scripts/check-agent-state.sh` — smoke check del contrato agent-state.
- `zsh/scripts/agent-state.sh` — bridge local para reportar estado de agentes.
- `zsh/scripts/postcompact-hook.sh` y `zsh/scripts/memsave-nudge.sh` — hooks ligados al workflow Cortex.

La migración se coordina en tres repos independientes: `cortex` define ownership de los artefactos product-owned, `cortex-dotfiles` conserva instalación/adaptación local, y `cortex-dots` sigue siendo un snapshot OSS-safe de dotfiles sin depender de `cortex`.

No borrar ni cambiar estos artefactos acá hasta que `cortex` tenga reemplazos validados y se decida qué queda como adaptación local.

Seguimiento: [cortex-dotfiles #31](https://github.com/barbatdev/cortex-dotfiles/issues/31), [cortex #1038](https://github.com/barbatdev/cortex/issues/1038), [cortex-dots #14](https://github.com/barbatdev/cortex-dots/issues/14).

## Especificaciones

- [Workspaces de OmniWM en SketchyBar](sketchybar/README.md): activación, dependencias y recuperación del listener local.
- [Cortex Agent State v1](docs/agent-state-v1.md): contrato `cortex.agent_state.v1` para normalizar estados de agentes hacia Herdr, statuslines, SketchyBar y notificaciones.

## Comandos principales

| Comando | Descripción |
| --------- | ------------- |
| `ga`, `gc`, `gp`, `gl` | Git shortcuts |
| `dev`, `barbat`, `cowork`, `personal`, `tools`, `worktrees` | Navegación rápida en `~/dev` |
| `work`, `work-apis`, `work-mobile`, `work-webs`, `work-pcsoft` | Navegación rápida de trabajo |
| `dotfiles` | Navegación rápida al repo de dotfiles |
| `cc [path]` | Abrir Claude Code |
| `oc [path]` | Abrir OpenCode |
| `ccclip <files>` | Copiar código al clipboard |
| `tcc`, `tdev`, `ta`, `tn`, `tl`, `tk` | Helpers tmux (`tcc` abre Claude Code en tmux) |
| `wtadd`, `wtlist`, `wtremove` | Helpers de git worktrees |
| `sshc` | SSH con contexto de host en el prompt |
| `cortex.agent_state.v1`, `agent-state` | Reportar/listar estado local de agentes Cortex y, dentro de Herdr, actualizar el pane actual |
| `ss [n]` | Listar últimos screenshots |
| `last [-c\|-o]` | Último screenshot |
| `ll`, `la`, `lt` | Listar archivos (eza) |
| `ep` | Editar este profile |
| `reload` | Recargar zsh |
| `refactoria` | Mostrar el logo RefactorIA en Braille Unicode |
| `help-profile` | Ver todos los comandos |

## Personalización

Editá `local/env.zsh` (gitignored) para configurar:

- `SCREENSHOTS_DIR` — directorio de screenshots
- `WORKSPACE_DIR` — directorio raíz de tus proyectos
- `CORTEX_HOME` — raíz canónica de cortex, por defecto `~/.cortex`
- `CORTEX_ROOT` — repo principal cortex, por defecto `~/.cortex/cortex`
- `CORTEX_DOTFILES_DIR` — repo dotfiles, por defecto `~/.cortex/cortex-dotfiles`
- `CORTEX_SHELL_INTEGRATION` — fragmento zsh opcional administrado por Cortex, por defecto `$CORTEX_HOME/shell/cortex.zsh`
- `OPENCODE_DEFAULT_FLAGS` — flags por defecto para `oc`
- `INNIT_DIR` y overrides `INNIT_*_DIR` — navegación rápida de subdirectorios
- Aliases y paths personales

## Herdr remoto

Referencia completa: [Herdr workflow](docs/herdr-workflow.md). Atajos prácticos: [keymaps](docs/keymaps.md).

El profile zsh también expone `h`, `hs`, `hl`, `hhere`, `hmain`, `hrole`, `hnew`, `hfocus`, `hside`, `hscratch`, `hname` y `whereami`.

Usá `hremote` desde tu terminal local en macOS. No hagas `ssh` primero y después intentes levantar `herdr` dentro de esa sesión remota.

- Para pegar una imagen del clipboard local en la terminal remota, usá `Ctrl+V` por defecto (no `Cmd+V`).
- `herdr --remote` puentea ese pegado copiando la imagen a un archivo temporal remoto y pegando el path resultante en la shell remota.
- Una sesión SSH normal no puede leer el clipboard del escritorio local de macOS, así que ese flujo depende de Herdr corriendo del lado local.
- Para archivos que no sean imágenes del clipboard, puede seguir haciendo falta un fallback separado de transferencia.

## SketchyBar

La config macOS enlaza `sketchybar/` en `~/.config/sketchybar`. El diseño local es sobrio, notch-safe y usa la base oscura RefactorIA con acentos semánticos adaptados.

Layout activo:

| Pantalla | Uso | Layout |
| ------ | ----- | -------- |
| Mac Retina (`display=1`) | apps generales: Discord, WhatsApp, Mail, Postman, Zen Browser | app activa + network, volumen, calendario, hora, batería |
| ViewSonic vertical (`display=2`) | auxiliar/random, Ghostty/Herdr y Claude de formato vertical | brand + panel/spaces + app activa; derecha: RAM + CPU + hora |
| LG Ultrawide (`display=3`) | mixto: Ghostty/Herdr, Claude, ChatGPT, Obsidian | brand + panel/spaces + app activa; derecha: RAM + CPU + hora |
| 4K derecho (`display=4`) | Ghostty/Herdr exclusivo | brand + panel/spaces + app activa; derecha: RAM + CPU + hora |

El centro queda libre para evitar el notch y reducir ruido visual.

Interacciones:

| Item | Acción |
| ------ | -------- |
| Glyph RefactorIA | abre `~/dev` |
| Spaces | muestran los espacios del display activo |
| Volumen | mute/unmute |
| Batería | abre Battery Settings |
| Fecha/hora | abre Calendar |

La barra asume Mac con notch y varios monitores: el centro queda libre y evita widgets de contexto remoto (`git`, issue/PR, SDD, brains, timer), porque el trabajo operativo corre en Herdr remoto.

El layout cambia automáticamente al recargar SketchyBar: con un solo display, el Retina mantiene los indicadores de estado útiles; con varios displays, el Retina queda liviano y el layout completo se mueve al externo disponible.

Si macOS deja monitores externos como `Online` aunque estén desconectados, se puede forzar perfil con:

```bash
~/.config/sketchybar/sketchybar-profile.sh portable
~/.config/sketchybar/sketchybar-profile.sh office
~/.config/sketchybar/sketchybar-profile.sh auto
```

El instalador intenta activarla automáticamente. Si macOS bloquea el servicio o querés hacerlo manualmente:

```bash
brew services start sketchybar
```

Para recargar cambios manualmente:

```bash
sketchybar --reload
```

## Karabiner-Elements

La config enlaza `karabiner/karabiner.json` en `~/.config/karabiner/karabiner.json` y define un profile default llamado `cortex`.

Remap incluido:

| Tecla | Acción |
| ------- | -------- |
| `Caps Lock` tap | `Escape` |
| `Caps Lock` hold | `Left Control` |
| `Right Command` | `Delete backward` |

El instalador instala `karabiner-elements` via Homebrew cask si no encuentra `karabiner_cli` ni la app, hace backup del JSON existente y crea el symlink. Si `karabiner_cli` está disponible, intenta seleccionar el profile `cortex` como best-effort.

macOS puede requerir permisos en:

```text
System Settings → Privacy & Security → Input Monitoring
System Settings → Privacy & Security → Accessibility
```

Después de instalar o cambiar permisos, puede hacer falta abrir o reiniciar Karabiner-Elements para que cargue la config versionada.

## Fuente RefactorIA

El prompt usa una variante local de FiraCode Nerd Font Mono con el glyph de la barba de RefactorIA en el Private Use Area.

| Dato | Valor |
| ------ | ------- |
| Family | `FiraCode Nerd Font Mono Beard` |
| Archivo instalado | `~/Library/Fonts/FiraCodeNerdFontMonoBeard-Reg.ttf` |
| Codepoint | `U+F0F00` |
| Glyph test | `python3 -c 'print("\U000F0F00")'` |

La config de Starship usa este glyph PUA directamente. Si la terminal no tiene seleccionada `FiraCode Nerd Font Mono Beard`, el prompt puede mostrar un cuadrado/tofu en lugar de la barba. En macOS, `install.sh` instala la fuente y deja configurado Ghostty con esa family.

Para regenerar el artefacto del repositorio, seguí la [fuente Braille canónica y el procedimiento verificado](docs/refactoria-branding.md#isotipo-and-font). No uses un PNG externo como fuente del isotipo ni instales la fuente generada en el host durante este trabajo documental.

One-liner para renderizar el glyph con Pillow:

```bash
python3 - <<'PY'
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
font = ImageFont.truetype(str(Path.home() / 'Library/Fonts/FiraCodeNerdFontMonoBeard-Reg.ttf'), 64)
img = Image.new('RGB', (128, 128), 'black')
draw = ImageDraw.Draw(img)
draw.text((32, 24), '\U000F0F00', font=font, fill='white')
img.save('/tmp/refactoria-glyph.png')
PY
```

## Marca RefactorIA en terminal

El comando `refactoria` imprime una versión Braille Unicode del logo. Es intencionalmente bajo demanda para no meter ruido visual en cada shell nueva.

```bash
refactoria
```

Uso recomendado:

- screenshots o demos donde conviene una marca visual sin depender de imágenes
- intros manuales antes de grabar o compartir una terminal
- banners puntuales en scripts propios, siempre que no tapen output útil

No usarlo como banner automático del shell por defecto. En sesiones de trabajo largas, el prompt con el glyph `󰼀` ya cumple la función de marca permanente con menos ruido.

## Guardrails globales

El setup instala estas protecciones globales para reducir riesgo de supply-chain:

- `~/.npmrc`
  - `ignore-scripts=true`
- `~/Library/Preferences/pnpm/rc`
  - `minimum-release-age=10080` (7 días en minutos)
  - `strict-dep-builds=true`
  - `block-exotic-subdeps=true`
  - `trust-policy=no-downgrade`
- `~/.bunfig.toml`
  - `minimumReleaseAge = 604800`
- `~/.config/uv/uv.toml`
  - `exclude-newer = "7 days"`

Además, la política operativa recomendada es:

- evitar upgrades accidentales o implícitos de dependencias
- preferir versiones pinneadas y lockfiles cuando el proyecto lo justifique
- evitar `latest` y ejecuciones runtime no revisadas salvo necesidad explícita
- hacer upgrades de dependencias en cambios/PRs dedicados, no mezclados con features
