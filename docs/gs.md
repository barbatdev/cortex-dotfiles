# gs

`gs` is one Go binary (source: [`gs/`](../gs)) that behaves the same on every host. It replaces the former `bin/gs` and `bin/gs-official` scripts.

## Install

`./install.sh` builds it into `~/.local/bin/gs`. After that, `gs sync` rebuilds it from dotfiles `main`, whatever branch or local changes the dotfiles clone has. A feature branch is never installed as `gs`.

```bash
cd gs && go build -trimpath -buildvcs=false -o ~/.local/bin/gs .   # manual build
```

## Hosts

| Host | Mode | Detected by |
|------|------|-------------|
| Mac, agent-dev | consumer | no clone at `~/dev/gentle/gentle-shell` |
| agent-gentle | workshop | `~/dev/gentle/gentle-shell` has origin `Gentleman-Programming/gentle-shell` |

Plain `gs [args]` runs the official `gentle-shell` with the arguments unchanged in consumer mode. In workshop mode it opens the clone with `--isolated`, or with `--package-root <root>` when run from inside a gentle-shell checkout (same as `gs run`).

## gs sync

1. Preflight: `gh auth status`, `gh auth token`, `go`, and in consumer mode `gentle-shell`. If any of these fails, nothing is changed.
2. In both modes, later steps run with `GH_TOKEN`/`GITHUB_TOKEN` from `gh`, `GENTLE_AI_ENGRAM_BIN=~/.local/bin/engram`, `GENTLE_SHELL_NO_AUTO_SETUP=1` and `GOBIN=~/.local/share/gs/quarantine`. Unmanaged `go install` calls by those steps land in quarantine, not in `~/.local/bin`. Only gs's own pinned Go installs temporarily override `GOBIN` with a staging directory (see below).
3. Sources:
   - Consumer: the main commit of `gentle-ai` and `engram`, resolved through `gh api`.
   - Workshop: clean clones in `~/dev/gentle`, fast-forwarded to `origin/main`.
4. Consumer: upgrade the shell, then stage the managed Go binaries:
   - `gentle-shell upgrade --channel main`, only when the shell build is behind `gentle-pi` main. gentle-shell calls `api.github.com` with a plain, tokenless fetch, so gs preloads `gs/gh-fetch.mjs` (`NODE_OPTIONS=--import`) to send those calls through the authenticated `gh` CLI; no unauthenticated rate limit.
   - `go install <module>/cmd/gentle-ai@<sha>` and `go install <module>/cmd/engram@<sha>` each run with `GOBIN` set to a temporary staging directory, then restore quarantine for subsequent steps. `<module>` is read from `go.mod` at that commit (a major bump such as gentle-ai v4 → v5 needs no change in gs).
   - `gentle-ai upgrade` is not used: on the beta channel it installs Engram from the pre-v3 module path (Engram v1), and `GENTLE_AI_ENGRAM_BIN` does not cover upgrade.
5. Workshop: `gentle-ai` and `engram` are built from the clones into a staging dir. In both modes, each staged binary follows the same verification and installation path:
   - Before installing, the build must pass a check: `engram instance-id` for engram, and `version` for both.
   - Then the binary is installed in `~/.local/bin` as a regular file through an atomic rename. A symlink at that path is replaced, never followed.
6. Workshop only: `pnpm install` in gentle-shell, `npm install` in the engram Pi plugin, and registration of `~/.pi/gentle-ai/dev-binary.json` (mode 0600).
7. `gentle-ai sync --agents claude-code`. `GS_SYNC_AGENTS=a,b` changes the agents and `GS_SKIP_AI_SYNC=1` skips this step. Workshop then runs `gentle-shell --isolated setup`.
8. Restarts the Engram service (LaunchAgent `com.gentleman-programming.engram` or the systemd user unit `engram.service`) when Engram changed or a running engram uses an old binary. Agent MCP clients still need `/mcp` → reconnect.
9. Dotfiles (`GS_SKIP_DOTFILES=1` skips both):
   - Pulls the dotfiles clone when it is clean and on `main`. The live configs are symlinks into that clone, so otherwise it is left alone and the step says how many commits it is behind.
   - Rebuilds `gs` from dotfiles `main`, always.

   Consumer hosts then pull the clean `gentle-dot` and `gentle-shell-desktop` clones and, when a `gentle-shell-gpui` clone exists, build that app and its server from `main`.

   On macOS the build is packaged with the repo's `packaging/macos/bundle.sh` and replaces `/Applications/Gentle Shell.app` when it differs (`GS_APPLICATIONS_DIR` changes the folder). An open app keeps running the old version until you reopen it. The app still offers new releases: accepting one installs that release until the next `gs sync`.

   `gs` and `gentle-shell-gpui` are built in gs's own checkouts under `~/.local/share/gs/src`, fetched from the `origin` of your clones. Do not work there: every sync resets tracked files to `main`. Deleting them only costs a new download and a full build.
10. Runs the `gs doctor` checks. Any failure prints `INCOMPLETE — failed: …` and exits 1.

## gs doctor

`gs doctor` changes nothing. It fails when:

- `gentle-ai` or `engram` is missing in `~/.local/bin`, is a symlink, or is not the copy `PATH` resolves.
- `engram instance-id` fails (Engram older than v2.0.0-rc.11).
- `gh` is not authenticated.
- `gentle-shell` is not on `PATH`.

It warns about:

- `go env GOBIN` set to `~/.local/bin` on either mode: a `go install` outside sync can replace gs-managed binaries without verification. Run `go env -u GOBIN` to remove the persistent setting; unset any shell-level `GOBIN` override too.
- Stray copies (`~/go/bin/<name>`, `~/.local/bin/<name>.pre-gw`).
- More than one `gentle-shell` on `PATH` (for example a stale pnpm global copy): `gentle-shell upgrade` updates one and `PATH` may run another.
- Anything left in the quarantine dir (both modes).
- engram processes that still run an old binary.

## Worktree commands

These work the same as the former script: `gs pr`, `gs issue`, `gs new`, `gs review`, `gs base`, `gs run`, `gs ls`, `gs done`. Run `gs help` for the details. `gs done` now also drops untracked `odd/tasks/` records when the whole `odd/` directory is untracked.

## Tests

```bash
cd gs && go test ./...
```

The tests use a temporary `HOME` and shell stubs on `PATH` (`gh`, `go`, `gentle-shell`, `launchctl`, `systemctl`). They make no network calls and never touch real binaries or services.
