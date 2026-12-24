# gs sync: each tool through its own main installer (consumer hosts)
Branch: feat/gs-sync-own-installers. Scope: consumer mode of gs sync/doctor (macOS, agent-dev); workshop (agent-gentle) unchanged.
Delivery: feature branch, work-unit commits, no push/PR. Risk: item 5 (host environment / installers).

## Specs
S1. "Si o si tengo que estar en main en todas mis maquinas" — gentle-shell, gentle-ai and engram end on GitHub main on macOS and agent-dev.
S2. "capaz nos estamos complicando la vida" — consumer gs sync is the plain sequence: gentle-shell upgrade --channel main (only when behind), `go install github.com/gentleman-programming/gentle-ai/v4/cmd/gentle-ai@<main sha>`, `go install github.com/Gentleman-Programming/engram/v3/cmd/engram@<main sha>`, gentle-ai sync, engram service restart when engram changed, check against main. No staging build, atomic install or GOBIN quarantine on consumer hosts.
S3. One owner, one place: every child of the consumer sync installs into ~/.local/bin (GOBIN), the path the engram launchd/systemd services and MCP configs already use; copies elsewhere are reported.
S4. "lo de engram lo vemos dentro del repo de engram ... acá no cruzamos trabajo entre repos" — no change or workaround in other repos; gentle-ai upgrade is not used (its beta engram path installs v1, and GENTLE_AI_ENGRAM_BIN does not cover upgrade).
S5. agent-gentle "es la única distinta" — workshop sync/doctor behavior unchanged.
S6. Doctor warns when PATH holds more than one gentle-shell (agent-dev had a stale pnpm v11 copy shadowing the upgraded one).

## Tasks
T1 | S1-S3,S5,S6 | inline | done | consumer sync via own installers, doctor gentle-shell copies, 5 RED→GREEN tests, help + docs/gs.md | this commit
T2 | S1,S3 | inline | done | deploy on macOS and agent-dev: remove ~/go/bin strays, run gs sync end to end | both hosts sync exit 0, doctor exit 0, all at main (L6)

## Log
L1. User request: "yo lo que digo es que capaz nos estamos complicando la vida. Este es la secuencia de comandos para actualizar: brew upgrade gentle-ai / gentle-ai sync / gentle-shell upgrade. Con eso, teniendo todo apuntado a main ya alcanzaría para gentle-ai y gentle-shell"
L2. User: "Si o si tengo que estar en main en todas mis maquinas". Machines: macos (local), agent-dev, agent-gentle (dogfooding, the only different one).
L3. Evidence: gentle-ai beta engram install uses .../engram/cmd/engram@main (no /v3) → reproduced `engram 1.20.1`; upstream gentle-ai #4354. GENTLE_AI_ENGRAM_BIN is honored by install only (docs/usage.md), not upgrade/strategy.go. brew-owned gentle-ai only receives stable.
L4. User: "lo de engram lo vemos dentro del repo de engram ... acá no cruzamos trabajo entre repos así que planteame una solución acorde a como trabajamos nosotros". Approved: "si dale".
L5. Decision: install dir stays ~/.local/bin (not ~/go/bin as first proposed) because the engram LaunchAgent (Mac) and systemd unit (agent-dev) ExecStart use ~/.local/bin/engram; moving would mean rewriting services and MCP configs.
- L6 (T2): Deployed gs from f941cba. Removed ~/go/bin/{engram,gentle-ai} on Mac (kept .bak, gopls, govulncheck) and on agent-dev. Mac `GS_SKIP_DOTFILES=1 gs sync` exit 0; agent-dev `gs sync` exit 0 (dotfiles skipped: local changes). Both: gentle-shell skipped (already at main 652552becbb6), gentle-ai install (6daddcf1733c) ok, engram install (8a4ce2d948ca) ok, gentle-ai sync ok, engram service restart ok, no quarantine. `gs doctor` exit 0 on both; only WARNs: engram processes of live agent sessions on old binary (not killed). Sync also printed `WARN go env GOBIN: ~/.local/bin: any go install replaces gs-managed binaries` — this contradicts S3 (GOBIN=~/.local/bin is the intended owner); follow-up candidate.
