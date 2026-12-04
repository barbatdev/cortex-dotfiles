# Rex al límite: personalización y automatización

Explorar hasta dónde llega la personalización de Rex (terminal + multiplexor, Superlogical) y portar lo que hoy hace Herdr. Rama `feat/rex`, worktree `cortex-dotfiles-rex`.

## Specs

- S1 (usuario, verbatim): "vamos a llevar rex al límite. Quiero ver que capacidad tiene en cuanto a personalización. Lo primero es ver si podemos mudar el estilo visual de herdr a rex"
- S2 (usuario, elección): Lua avanzado — acciones propias con `rex.ui.pick` (p. ej. selector de worktrees/proyectos que abre sesiones armadas).
- S3 (usuario, elección): Eventos — `rex.on` reaccionando a cambios de cwd o fin de comandos, al estilo de los mods de agentes de Herdr.
- S4 (usuario, elección): Program status protocol — que los agentes reporten working/blocked/done y se vea en las tabs, como `refactoria-agents`.
- S5 (usuario, verbatim): "en orden del 1 al 3. Igualmente me gustaría armar un roadmap con pruebas, odd y un todo" — cada etapa con pruebas reproducibles.
- S6 (usuario, verbatim): "hace 1 y 2 y después arrancamos con 3" — siendo 3: modo de teclas tipo herdr para navegar agentes (`rex.mode`); layouts de sesión prearmados (worktree + agente + logs); `rex.ui.pick` para saltar al agente bloqueado leyendo `program_status` de todos los panes.
- S7 (usuario, verbatim): "Estaba muy adaptado a herdr yo realmente ... desde hace meses era mi terminal principal. Quiero ver si logramos tener algunas cosas de eso acá" — paridad con herdr según el inventario de `herdr/desktop/keys.json`, `herdr/config-base.toml` y los mods `refactoria-*`.

## Descubrimientos

- Ajustes visuales de Rex for Mac viven en `defaults` (`com.superlogical.rex`, claves `Workspace.*`, nombres extraídos del binario) y se aplican en vivo. No hay acciones ni Lua para Settings.
- Themes custom: blob JSON en `Workspace.customThemes`; el import requiere la GUI (Settings → Themes → Import Theme, formato Ghostty/iTerm).
- `init.lua` es Lua 5.1; `rex config check` valida la carga; `rex do` ejecuta scripts Lua contra el server.

## Tasks

- T1 (S1): look RefactorIA de Herdr en Rex — `rex/init.lua` versionado, `rex/themes/refactoria`, `rex/appearance.sh`. Prueba: `rex config check` + `defaults read` + captura visual. Commit `de4cc8e`. ✅
- T2 (S5): roadmap ODD + pruebas — este documento, entrada en `odd/roadmap.md`, `tests/rex_test.py` (unittest; checks vivos se saltean sin rex). ✅
- T3 (S2): acciones Lua con `rex.ui.pick` — selector de worktrees/proyectos que abre sesión con layout. Prueba: acción listada en `rex actions` e invocable no interactivamente. Commit 3a93a82. ✅
- T4 (S3): handlers `rex.on` — reacción a cwd/fin de programa. Prueba: script `rex do` que dispara el evento y verifica el efecto. Commit ba90e93. ✅
- T5 (S4): program status protocol desde agentes (Pi/Claude) hacia tabs de Rex. Resuelto sin código: gentle-shell y Claude Code ya emiten OSC 7501 nativamente (ver L9). Commit 37f20a4. ✅
- T6 (S6): acción `agent_jump` — `rex.ui.pick` sobre los panes con `program_status` (blocked primero, luego working/done), enfoca el elegido; `block=` para uso no interactivo. Prueba: live con un pane que reporta blocked. Commit 941fc25. ✅
- T7 (S6): modo `agents` tipo herdr (`ctrl+a>a` entra; j/k/h/l foco, `b` salta al bloqueado vía T6, `w` worktree picker, escape sale). Prueba: `rex config check` + `rex keymap`. Commit 941fc25. ✅
- T8 (S6): acción `dev_layout` — abre tab en un worktree con agente (claude o pi) a la izquierda y shell a la derecha; `path=`/`agent=` para uso no interactivo; usa su propio picker de worktrees (no integrada al de T3, ver L11). Prueba: live, abre y verifica 2 bloques con cwd correcto. Commit 941fc25. ✅
- T9 (S7): paridad de keybindings — cada binding `ctrl-a …` y `cmd-…` de `herdr/desktop/keys.json` mapeado a una acción nativa de Rex (o documentado como sin equivalente). Prueba: `rex keymap` contiene cada binding mapeado. Commit b3c400d. ✅
- T10 (S7): navegación de agentes herdr — `ctrl+a>alt+j/k` y `cmd+]`/`cmd+[` siguiente/anterior agente, `ctrl+a>ctrl+1..9` agente N (orden de `agents.items`). Prueba: live con dos panes reportando estado. Commit b3c400d. ✅
- T11 (S7): auto-nombre de tabs "Programa · contexto" (como refactoria-tabs T20) en `rex/events.lua`. Commit 4b2001a. ✅
- T12 (S7): picker de espacios — repos con worktrees debajo, branch y ahead/behind/uncommitted, abre o enfoca sesión. Commit pendiente.
- T13 (S7): picker GitHub del repo activo — PRs/issues/CI vía `gh`, abre en navegador o worktree. Commit pendiente.

## Log

- L1 (usuario): "en un nuevo wortree vamos a trabajar en algo nuevo, es un terminal llamado rex. Ya tienes skills instaladas para poder manejarlo completamente"
- L2 (usuario): "vamos a llevar rex al límite. Quiero ver que capacidad tiene en cuanto a personalización. Lo primero es ver si podemos mudar el estilo visual de herdr a rex"
- L3 (usuario): "si vamos con todo, paso a paso a ver hasta donde llegamos" → T1 hecho; usuario: "quedó divino".
- L4 (usuario): "todo eso estoy seguro que pudiste haberlo hecho vos directamente" → ajustes de UI aplicados vía `defaults` en lugar de pedirlos en la GUI.
- L5 (usuario): "en orden del 1 al 3. Igualmente me gustaría armar un roadmap con pruebas, odd y un todo"
- L6: T3 — `rex config check` falló con `rex.action: field "keywords" must be a string, got table` (un error tumba toda la config); corregido y cubierto por `LiveConfigTest`. 313 worktrees listados en ~1s.
- L7: T4 — `rex/events.lua` + `rex/events_lib.lua`; RED: `module events_lib not found` y label `'shell' != 'events-repo'`. La zsh actual no emite OSC 7 en `cd` (solo llega `process_changed`), así que el test e2e emite OSC 7 explícito. GREEN: `python3 -m unittest tests/rex_test.py` → 9 tests OK.
- L8: zsh no emitía OSC 7 → `terminal.pwd_changed` nunca llegaba en uso diario. Agregado hook `chpwd` en `zsh/zshrc` (solo con `$REX_BLOCK`); verificado en vivo: `cd` → label `cortex-dotfiles-rex`.
- L9: T5 — `program_status` en vivo: gentle-shell reporta `app=gentle-shell state=working`; Claude Code reporta `app=claude-code state=done msg=<resumen>`. Un puente desde `agent-state` no sirve: Rex liga cada registro al proceso que lo escribe y descarta `working`/`blocked` al salir ese proceso o al volver el prompt (probado: Python vivo → registro presente; CLI que termina → vacío). Usuario eligió verificar Claude primero; puente descartado.
- L10: follow-ups de review del PR #141: OSC 7 codifica `%` → `%25` antes de espacios (test RED→GREEN con dir `a%41b c`); `rex config check` respeta `REX_CONFIG` (test ahora asserta `path:`); test de symlink de `worktrees.lua` en `install.sh`.
- L11: T6–T8 — `rex/agents.lua` (orden blocked→working→done→idle, `list()` vía `session.list_blocks` + `program_status`, `dev_layout(dir, agent)` con agentes `claude`/`pi`); acciones `agent_jump` (`block=`) y `dev_layout` (`path=`/`agent=`, `ctrl+a d`), modo `agents` (`ctrl+a a`; en `rex keymap` escape figura como `agents/esc`). Live: pane con Python que reporta `blocked` aparece primero y `rex do agent_jump block=<id>` activa su window. La integración de `dev_layout` como paso del picker de T3 quedó fuera (se usa el picker propio). `python3 -B -m unittest tests/rex_test.py` → 18 tests OK.
- L12: T6–T8 commiteados juntos en 941fc25 (comparten rex/agents.lua); 18 tests OK, `rex config check` 33 bindings/2 modes/3 actions. Sin RED previo (worker escribió el módulo primero).
- L13 (usuario): "ok avisame. Estaba muy adaptado a herdr yo realmente ... desde hace meses era mi terminal principal. Quiero ver si logramos tener algunas cosas de eso acá" → inventario herdr→Rex; T9–T13 planificadas.
- L14: T9–T10 — RED: `LiveHerdrKeysTest` listó todos los bindings herdr faltantes; `LiveAgentNavTest` falló (`attempt to call a non-function object`, `no action named "agent_next"`, bindings ausentes). GREEN: `rex/init.lua` mapea los `ctrl-a …`, `f2`/`shift-f2`, `cmd-b` a acciones nativas (`client.tab.goto index=N`, `session.new/rename/close`, `client.sidebar.toggle`, `client.visibility.toggle`, `client.palette.toggle` para help) y documenta en comentarios los que Rex/macOS ya proveen y los sin equivalente (`ctrl-a g`→T13, `cmd-shift-l`, `ctrl-1..9`: `session.select` exige `session_id`); `rex/agents.lua` `step`/`nth`/`ids` + acciones `agent_next`/`agent_prev`/`agent_focus n=`. `cmd+]`/`cmd+[` reemplazan los defaults de Rex `pane.focus_next/previous`. `rex config check` exit 0 (72 bindings, 6 actions); `python3 -B -m unittest tests/rex_test.py` → 22 tests OK.
- L15: T11 — `rex/tabs_lib.lua` (port puro de `naming.js`: program/context/tab_name/should_rename/plan_renames + duplicados) cableado en `rex/events.lua` (pwd/title/process/program_status_changed, window_created; debounce 0.5s vía `rex.after`; pasada inicial sobre la sesión). Un label propio se detecta como default `Window <8 últimos del id>`, vacío, el título o el último nombre puesto por el script. RED: `module tabs_lib not found`; live `'Sleep · tabs-repo' not found in ['Window 9e5cc409', 'my scratch']`. GREEN: `LiveTabNamesTest` 2 OK; manual zsh→`sleep 20` renombra `zsh · evrepo`→`Sleep · evrepo`. No portado: registro `todo` OSC 7501 de Pi (+decodeTitle base64; Rex no expone `todo`) y `machinesReady` (sin multi-máquina; se olvida en `window_closed`). `rex config check` exit 0; `python3 -B -m unittest tests/rex_test.py` → 24 tests OK.
- L16: T12 — `rex/spaces.lua` (port de refactoria-spaces: `parse_status` de `git status --porcelain=v2 --branch` = rows.js parseStatus; `branch_line` `branch ↑a ↓b ●`/`detached`/`no git branch`; `items` agrupa worktrees bajo su main checkout como `ordered()`, mains por path, worktree huérfano arriba) + `worktrees.scan` (devuelve `main`; `list` lo reutiliza). Acción `space_open` (`path=`, `ctrl+a shift+s`, libre en herdr keys.json; `ctrl+a shift+n/w/d` de T9 se mantienen): sesión = label con el nombre de la carpeta, la reutiliza o `session.create` con shell en ese cwd y la muestra vía `client.perform session.select` en la app (el client de `rex do` es cli y no puede). Match solo por label: `session.list_blocks` no expone cwd. RED: `module spaces not found`, `no action named "space_open"` (5 tests, 6 failures). GREEN: `LiveSpacesTest` 5 OK; primera corrida `selected:false` y 10s por usar el client cli de `rex do` → corregido a clients app. Costo medido: `spaces.list()` ~7s para 313 worktrees (278 con status; los prunable sin carpeta se omiten). No portado: dots de agentes por espacio, máquinas remotas, atajos numéricos, watch de .git, sesiones Gentle Shell por espacio (sidebar, no picker). `rex config check` exit 0 (73 bindings, 7 actions); `python3 -B -m unittest tests/rex_test.py` → 29 tests OK.
