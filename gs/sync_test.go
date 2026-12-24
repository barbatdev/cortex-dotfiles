package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
)

const (
	aiSHA     = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
	engramSHA = "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee"
	shellSHA  = "abcdef1234567890abcdef1234567890abcdef12"
)

// consumerHost is a Mac/agent-dev style host: no clones, gentle-shell on PATH.
// The go stub "builds" stubs into $GOBIN; ENGRAM_BUILD_PRE_V3=1 builds a v1.
func consumerHost(t *testing.T) *sandbox {
	s := newSandbox(t)
	s.healthy()
	t.Setenv("GS_SKIP_DOTFILES", "1")
	s.stub("gh", `case "$*" in
  "auth status") exit 0 ;;
  "auth token") echo tok ;;
  "api repos/Gentleman-Programming/gentle-ai/commits/main --jq .sha") echo `+aiSHA+` ;;
  "api repos/Gentleman-Programming/engram/commits/main --jq .sha") echo `+engramSHA+` ;;
  "api repos/Gentleman-Programming/gentle-pi/commits/main --jq .sha") echo `+shellSHA+` ;;
  "api -H Accept: application/vnd.github.raw repos/Gentleman-Programming/gentle-ai/contents/go.mod?ref=`+aiSHA+`") printf 'module github.com/gentleman-programming/gentle-ai/%s\n\ngo 1.24\n' "${AI_MAJOR:-v5}" ;;
  "api -H Accept: application/vnd.github.raw repos/Gentleman-Programming/engram/contents/go.mod?ref=`+engramSHA+`") printf '// x\nmodule github.com/Gentleman-Programming/engram/v3\n' ;;
  *) echo "gh $*" >> "$CALLS" ;;
esac`)
	s.stub("go", `[ "$1 $2" = "env GOBIN" ] && { echo "${GOBIN:-}"; exit 0; }
echo "go $* GOBIN=$GOBIN" >> "$CALLS"
[ "$1" = install ] || exit 0
mkdir -p "$GOBIN"
case "$2" in
  *engram*) if [ "${ENGRAM_BUILD_PRE_V3:-}" = 1 ]; then id="exit 1"; v=1.20.1; else id="echo abc"; v=3.7.0; fi
    printf '#!/bin/sh\ncase "$1" in version) echo "engram %s";; instance-id) %s;; esac\n' "$v" "$id" > "$GOBIN/engram" ;;
  *gentle-ai*) printf '#!/bin/sh\ncase "$1" in --version|version) echo "gentle-ai 4.4.0";; *) echo "gentle-ai $* engram=$GENTLE_AI_ENGRAM_BIN GOBIN=$GOBIN" >> "$CALLS";; esac\n' > "$GOBIN/gentle-ai" ;;
esac
chmod +x "$GOBIN"/*`)
	// gentle-shell reports the version in $HOME/shellver; upgrade moves it to main.
	ver := filepath.Join(s.home, "shellver")
	os.WriteFile(ver, []byte("4.5.1-main.111111111111\n"), 0o644)
	s.stub("gentle-shell", `case "$1" in
  --version) echo "gentle-shell $(cat "$HOME/shellver")" ;;
  upgrade) echo "upgrade GOBIN=$GOBIN token=${GH_TOKEN:-} cwd=$(pwd -P)" >> "$CALLS"
    [ -n "${UPGRADE_STRAY:-}" ] && { mkdir -p "$GOBIN"; echo v1 > "$GOBIN/engram"; }
    [ "${UPGRADE_RC:-0}" = 0 ] && echo "4.5.1-main.abcdef123456" > "$HOME/shellver"
    exit "${UPGRADE_RC:-0}" ;;
esac`)
	return s
}

func runSync(s *sandbox) error {
	s.out.Reset()
	return cmdSync(s.env)
}

func fileBody(t *testing.T, p string) string {
	t.Helper()
	b, err := os.ReadFile(p)
	if err != nil {
		t.Fatal(err)
	}
	return string(b)
}

func TestSyncBuildsPinnedMainCommitsAsRegularFiles(t *testing.T) {
	s := consumerHost(t)
	if err := runSync(s); err != nil {
		t.Fatalf("sync failed: %v\n%s", err, s.out.String())
	}
	calls := s.readCalls()
	contains(t, calls, "go install github.com/gentleman-programming/gentle-ai/v5/cmd/gentle-ai@"+aiSHA)
	contains(t, calls, "go install github.com/Gentleman-Programming/engram/v3/cmd/engram@"+engramSHA)
	for _, n := range []string{"engram", "gentle-ai"} {
		fi, err := os.Lstat(s.env.Target(n))
		if err != nil || !fi.Mode().IsRegular() {
			t.Fatalf("%s must be a regular file: %v", n, err)
		}
	}
	contains(t, fileBody(t, s.env.Target("engram")), "engram 3.7.0")
	contains(t, s.out.String(), "engram (3.6.2 -> 3.7.0)")
}

func TestSyncReplacesSymlinkedBinaries(t *testing.T) {
	s := consumerHost(t)
	real := filepath.Join(s.home, "elsewhere", "engram")
	s.script(real, engramBody("3.6.2", false))
	os.Remove(s.env.Target("engram"))
	os.Symlink(real, s.env.Target("engram"))
	if err := runSync(s); err != nil {
		t.Fatalf("sync failed: %v\n%s", err, s.out.String())
	}
	fi, _ := os.Lstat(s.env.Target("engram"))
	if fi.Mode()&os.ModeSymlink != 0 {
		t.Fatal("engram must no longer be a symlink")
	}
	contains(t, fileBody(t, real), "engram 3.6.2") // the link target is left alone
}

func TestSyncQuarantinesStrayInstallsFromOtherSteps(t *testing.T) {
	s := consumerHost(t)
	t.Setenv("UPGRADE_STRAY", "1")
	t.Setenv("GOBIN", s.env.BinDir()) // the host's own go env pointing at ~/.local/bin
	err := runSync(s)
	contains(t, s.readCalls(), "upgrade GOBIN="+s.env.Quarantine())
	contains(t, fileBody(t, s.env.Target("engram")), "engram 3.7.0")
	contains(t, s.out.String(), "WARN quarantine")
	if err != nil {
		t.Fatalf("a quarantined stray install is a warning, not a failure: %v\n%s", err, s.out.String())
	}
}

func TestSyncNeverInstallsAPreV3Engram(t *testing.T) {
	s := consumerHost(t)
	t.Setenv("ENGRAM_BUILD_PRE_V3", "1")
	if runSync(s) == nil {
		t.Fatal("a pre-v3 engram build must fail the sync")
	}
	contains(t, s.out.String(), "INCOMPLETE")
	contains(t, s.out.String(), "engram build")
	contains(t, fileBody(t, s.env.Target("engram")), "engram 3.6.2") // old one kept
}

func TestSyncGentleAiUsesOurEngramAndQuarantinedGOBIN(t *testing.T) {
	s := consumerHost(t)
	if err := runSync(s); err != nil {
		t.Fatalf("sync failed: %v\n%s", err, s.out.String())
	}
	contains(t, s.readCalls(), "gentle-ai sync --agents claude-code engram="+s.env.Target("engram")+" GOBIN="+s.env.Quarantine())
}

func TestSyncPassesGhTokenToGentleShell(t *testing.T) {
	s := consumerHost(t)
	runSync(s)
	contains(t, s.readCalls(), "token=tok")
}

// gentle-shell upgrade asks api.github.com without a token (60 requests/hour
// per IP). gs routes those calls through the authenticated gh CLI instead.
func TestSyncRoutesShellUpgradeGitHubAPICallsThroughGh(t *testing.T) {
	node, err := exec.LookPath("node")
	if err != nil {
		t.Skip("node not on PATH")
	}
	s := consumerHost(t)
	os.Symlink(node, filepath.Join(s.stubs, "node"))
	s.stub("gh", `case "$*" in
  "auth status") exit 0 ;;
  "auth token") echo tok ;;
  "api repos/Gentleman-Programming/gentle-pi/commits/main --jq .sha") echo `+shellSHA+` ;;
  "api repos/Gentleman-Programming/gentle-shell/commits/main -H Accept: application/vnd.github.sha") printf `+shellSHA+` ;;
  *commits/main*) echo `+aiSHA+` ;;
  *go.mod*) printf 'module github.com/gentleman-programming/gentle-ai/v5\n' ;;
  *) echo "unexpected gh $*" >&2; exit 1 ;;
esac`)
	s.stub("gentle-shell", `case "$1" in
  --version) echo "gentle-shell 4.5.1-main.111111111111" ;;
  upgrade) node -e '
    fetch("https://api.github.com/repos/Gentleman-Programming/gentle-shell/commits/main",
      { headers: { Accept: "application/vnd.github.sha", "User-Agent": "gentle-shell" } })
      .then(async (r) => console.log("status=" + r.status + " sha=" + (await r.text())))' >> "$CALLS" 2>&1 ;;
esac`)
	runSync(s)
	contains(t, s.readCalls(), "status=200 sha="+shellSHA+"\n")
}

// pnpm reads packageManager and workspace files from its cwd, so the upgrade
// must not inherit the directory gs sync was started from.
func TestSyncRunsShellUpgradeFromHome(t *testing.T) {
	s := consumerHost(t)
	wd, _ := os.Getwd()
	if err := os.Chdir(t.TempDir()); err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { os.Chdir(wd) })
	runSync(s)
	home, _ := filepath.EvalSymlinks(s.home)
	contains(t, s.readCalls(), "cwd="+home+"\n")
}

func TestSyncFailedUpgradeIsIncompleteButBinariesStillUpdate(t *testing.T) {
	s := consumerHost(t)
	t.Setenv("UPGRADE_RC", "1")
	if runSync(s) == nil {
		t.Fatal("failed upgrade must make sync fail")
	}
	contains(t, s.out.String(), "gentle-shell upgrade (main)")
	contains(t, s.out.String(), "INCOMPLETE")
	contains(t, fileBody(t, s.env.Target("engram")), "engram 3.7.0")
}

func TestSyncRefusesBeforeChangingAnythingWithoutGh(t *testing.T) {
	s := consumerHost(t)
	s.stub("gh", `exit 1`)
	err := runSync(s)
	if err == nil {
		t.Fatal("sync without gh auth must fail")
	}
	if strings.Contains(s.readCalls(), "go install") || strings.Contains(s.readCalls(), "upgrade") {
		t.Fatalf("nothing may run before preflight passes:\n%s", s.readCalls())
	}
	contains(t, err.Error(), "gh auth")
}

func TestSyncRestartsEngramServiceWhenEngramChanged(t *testing.T) {
	s := consumerHost(t)
	s.stub("systemctl", `echo "systemctl $*" >> "$CALLS"; exit 0`)
	s.stub("launchctl", `echo "launchctl $*" >> "$CALLS"; [ "$1" = list ] && echo "1 0 com.gentleman-programming.engram"; exit 0`)
	if err := runSync(s); err != nil {
		t.Fatalf("sync failed: %v\n%s", err, s.out.String())
	}
	calls := s.readCalls()
	if !strings.Contains(calls, "systemctl --user restart engram.service") && !strings.Contains(calls, "launchctl kickstart -k") {
		t.Fatalf("engram service must be restarted:\n%s", calls)
	}
}

func TestSyncSecondRunChangesNothing(t *testing.T) {
	s := consumerHost(t)
	runSync(s)
	if err := runSync(s); err != nil {
		t.Fatalf("second sync failed: %v\n%s", err, s.out.String())
	}
	contains(t, s.out.String(), "nothing changed")
}

func TestSyncSkipsShellUpgradeWhenAlreadyOnMain(t *testing.T) {
	s := consumerHost(t)
	os.WriteFile(filepath.Join(s.home, "shellver"), []byte("4.5.1-main.abcdef123456\n"), 0o644)
	if err := runSync(s); err != nil {
		t.Fatalf("sync failed: %v\n%s", err, s.out.String())
	}
	notContains(t, s.readCalls(), "upgrade")
	contains(t, s.out.String(), "skipped (already at main abcdef123456)")
}

// dotfilesClone is a clean dotfiles clone on main with a bare origin.
func dotfilesClone(t *testing.T, s *sandbox) string {
	dir := filepath.Join(s.home, "dotfiles")
	os.MkdirAll(filepath.Join(dir, "gs"), 0o755)
	git(t, dir, "init", "-q", "-b", "main")
	os.WriteFile(filepath.Join(dir, "gs", "main.go"), []byte("package main\n"), 0o644)
	git(t, dir, "add", ".")
	git(t, dir, "commit", "-q", "-m", "init")
	bare := filepath.Join(s.home, "dotfiles.git")
	git(t, dir, "clone", "-q", "--bare", dir, bare)
	git(t, dir, "remote", "add", "origin", bare)
	git(t, dir, "fetch", "-q", "origin")
	t.Setenv("CORTEX_DOTFILES_DIR", dir)
	t.Setenv("GS_SKIP_DOTFILES", "")
	return dir
}

// stubGoBuild makes `go build` install the gs source it was run on.
func stubGoBuild(t *testing.T, s *sandbox) {
	t.Helper()
	prev := strings.TrimPrefix(fileBody(t, filepath.Join(s.stubs, "go")), "#!/bin/sh\n")
	s.stub("go", `if [ "$1" = build ]; then echo "go $*" >> "$CALLS"; cp main.go "$5"; chmod +x "$5"; exit 0; fi
`+prev)
}

// pushMain commits body as file on the main branch of dir and pushes it.
func pushMain(t *testing.T, dir, file, body string) {
	t.Helper()
	if err := os.WriteFile(filepath.Join(dir, file), []byte(body), 0o644); err != nil {
		t.Fatal(err)
	}
	git(t, dir, "add", ".")
	git(t, dir, "commit", "-q", "-m", "update "+file)
	git(t, dir, "push", "-q", "origin", "main")
}

func TestSyncRebuildsItselfFromMainWhenTheDotfilesCloneIsClean(t *testing.T) {
	s := consumerHost(t)
	dotfilesClone(t, s)
	stubGoBuild(t, s)
	if err := runSync(s); err != nil {
		t.Fatalf("sync failed: %v\n%s", err, s.out.String())
	}
	contains(t, s.readCalls(), "go build -trimpath -buildvcs=false -o")
	contains(t, fileBody(t, s.env.Target("gs")), "package main")
}

func TestSyncRebuildsItselfFromMainWhileTheDotfilesCloneHasWork(t *testing.T) {
	s := consumerHost(t)
	dir := dotfilesClone(t, s)
	stubGoBuild(t, s)
	git(t, dir, "branch", "feat/x")
	pushMain(t, dir, "gs/main.go", "package main // new main\n")
	git(t, dir, "checkout", "-q", "feat/x")
	work := filepath.Join(dir, "gs", "main.go")
	os.WriteFile(work, []byte("package main // my work\n"), 0o644)

	if err := runSync(s); err != nil {
		t.Fatalf("sync failed: %v\n%s", err, s.out.String())
	}
	if got := fileBody(t, s.env.Target("gs")); got != "package main // new main\n" {
		t.Fatalf("gs must be built from origin/main, got %q", got)
	}
	if got := fileBody(t, work); got != "package main // my work\n" {
		t.Fatalf("local work was touched: %q", got)
	}
	contains(t, s.out.String(), "skipped ("+dir+" has local changes; 1 commits behind origin/main)")

	git(t, dir, "checkout", "-q", "--", ".")
	runSync(s)
	contains(t, s.out.String(), `skipped (`+dir+` is on "feat/x", not main; 1 commits behind origin/main)`)
}

func TestSyncBuildsFromTheModulePathInThePinnedGoMod(t *testing.T) {
	s := consumerHost(t)
	t.Setenv("AI_MAJOR", "v6")
	if err := runSync(s); err != nil {
		t.Fatalf("sync failed: %v\n%s", err, s.out.String())
	}
	contains(t, s.readCalls(), "go install github.com/gentleman-programming/gentle-ai/v6/cmd/gentle-ai@"+aiSHA)
}

// gpuiClone creates the user's gentle-shell-gpui clone with a bare origin. The
// cargo stub records where it runs and the source it sees.
func gpuiClone(t *testing.T, s *sandbox) string {
	t.Helper()
	dir := filepath.Join(s.home, "dev", "gentle", "gentle-shell-gpui")
	if err := os.MkdirAll(dir, 0o755); err != nil {
		t.Fatal(err)
	}
	git(t, dir, "init", "-q", "-b", "main")
	os.WriteFile(filepath.Join(dir, "app.rs"), []byte("v1\n"), 0o644)
	os.WriteFile(filepath.Join(dir, ".gitignore"), []byte("dist\ntarget\n"), 0o644)
	os.WriteFile(filepath.Join(dir, "Cargo.toml"), []byte("[workspace.package]\nversion = \"0.1.37\"\nrust-version = \"1.100\"\n"), 0o644)
	s.script(filepath.Join(dir, "packaging", "macos", "bundle.sh"), `echo "bundle $*" >> "$CALLS"
c="dist/Gentle Shell.app/Contents"; rm -rf dist; mkdir -p "$c/MacOS"
cp "$GENTLE_BIN" "$c/MacOS/gentle-shell-gpui"; cp "$GENTLE_SERVER_BIN" "$c/MacOS/gentle-shell-server"
echo "$2" > "$c/Info.plist"; cp icon "$c/icon"`)
	os.WriteFile(filepath.Join(dir, "icon"), []byte("icon1\n"), 0o644)
	s.stub("ditto", `cp -R "$1" "$2"`)
	git(t, dir, "add", ".")
	git(t, dir, "commit", "-q", "-m", "init")
	bare := filepath.Join(s.home, "gpui.git")
	git(t, dir, "clone", "-q", "--bare", dir, bare)
	git(t, dir, "remote", "add", "origin", bare)
	s.stub("cargo", `echo "cargo $* src=$(cat app.rs) cwd=$(pwd -P)" >> "$CALLS"
mkdir -p target/release; cp app.rs target/release/gentle-shell-gpui; echo server > target/release/gentle-shell-server`)
	return dir
}

func TestSyncBuildsTheGpuiAppFromMainWhileTheCloneHasWork(t *testing.T) {
	s := consumerHost(t)
	dir := gpuiClone(t, s)
	git(t, dir, "checkout", "-q", "-b", "feat/x")
	os.WriteFile(filepath.Join(dir, "app.rs"), []byte("my work\n"), 0o644)
	if err := runSync(s); err != nil {
		t.Fatalf("sync failed: %v\n%s", err, s.out.String())
	}
	own, err := filepath.EvalSymlinks(filepath.Join(s.env.StateDir(), "src", "gentle-shell-gpui"))
	if err != nil {
		t.Fatal(err)
	}
	contains(t, s.readCalls(), "cargo build --release --target-dir target -p gentle-shell-gpui -p gentle-shell-server src=v1 cwd="+own)
	contains(t, s.out.String(), "gentle-shell-gpui build (release)  ok")
	if got := fileBody(t, filepath.Join(dir, "app.rs")); got != "my work\n" {
		t.Fatalf("local work was touched: %q", got)
	}

	// The next sync follows main, even if a build edited a tracked file.
	os.WriteFile(filepath.Join(own, "app.rs"), []byte("edited by a build\n"), 0o644)
	git(t, dir, "stash", "-q")
	git(t, dir, "checkout", "-q", "main")
	pushMain(t, dir, "app.rs", "v2\n")
	if err := runSync(s); err != nil {
		t.Fatalf("sync failed: %v\n%s", err, s.out.String())
	}
	contains(t, s.readCalls(), "src=v2 cwd="+own)
}

func TestSyncReportsAGpuiFetchFailureWithoutBuilding(t *testing.T) {
	s := consumerHost(t)
	dir := gpuiClone(t, s)
	git(t, dir, "remote", "set-url", "origin", filepath.Join(s.home, "missing.git"))
	if err := runSync(s); err == nil {
		t.Fatal("sync must be incomplete when main cannot be fetched")
	}
	contains(t, s.out.String(), "gentle-shell-gpui build (release)  FAILED")
	notContains(t, s.readCalls(), "cargo")
}

func TestSyncBuildsMainAfterAnUpstreamTagMoves(t *testing.T) {
	s := consumerHost(t)
	dir := gpuiClone(t, s)
	git(t, dir, "tag", "nightly")
	git(t, dir, "push", "-q", "origin", "nightly")
	if err := runSync(s); err != nil {
		t.Fatalf("sync failed: %v\n%s", err, s.out.String())
	}
	pushMain(t, dir, "app.rs", "v2\n")
	git(t, dir, "tag", "-f", "nightly")
	git(t, dir, "push", "-q", "-f", "origin", "nightly")
	if err := runSync(s); err != nil {
		t.Fatalf("sync failed: %v\n%s", err, s.out.String())
	}
	contains(t, s.readCalls(), "src=v2")
}

func TestLsListsGpuiWorktrees(t *testing.T) {
	s := consumerHost(t)
	dir := gpuiClone(t, s)
	git(t, dir, "worktree", "add", "-q", "-b", "x", filepath.Join(s.home, "dev", "worktrees", "gpui-x"))
	if err := cmdLs(s.env); err != nil {
		t.Fatal(err)
	}
	contains(t, s.out.String(), "gpui-x")
}

func TestSyncInstallsTheGpuiAppFromMain(t *testing.T) {
	s := consumerHost(t)
	dir := gpuiClone(t, s)
	apps := os.Getenv("GS_APPLICATIONS_DIR")
	exe := filepath.Join(apps, "Gentle Shell.app", "Contents", "MacOS", "gentle-shell-gpui")
	s.script(exe, "old release")
	stale := filepath.Join(apps, "Gentle Shell.app", "stale")
	os.WriteFile(stale, nil, 0o644)

	if err := runSync(s); err != nil {
		t.Fatalf("sync failed: %v\n%s", err, s.out.String())
	}
	if got := fileBody(t, exe); got != "v1\n" {
		t.Fatalf("installed app is not main: %q", got)
	}
	if _, err := os.Stat(stale); err == nil {
		t.Fatal("the bundle must be replaced whole")
	}
	contains(t, s.readCalls(), "-apple-darwin 0.1.37\n")
	contains(t, s.out.String(), "Gentle Shell.app (main ")

	// Unchanged main leaves the installed app alone.
	before, _ := os.Stat(exe)
	s.out.Reset()
	if err := runSync(s); err != nil {
		t.Fatalf("sync failed: %v\n%s", err, s.out.String())
	}
	if after, _ := os.Stat(exe); !os.SameFile(before, after) {
		t.Fatal("an unchanged app was replaced")
	}
	notContains(t, s.out.String(), "Gentle Shell.app (main ")

	// A change outside the binaries also counts.
	pushMain(t, dir, "icon", "icon2\n")
	if err := runSync(s); err != nil {
		t.Fatalf("sync failed: %v\n%s", err, s.out.String())
	}
	if got := fileBody(t, filepath.Join(apps, "Gentle Shell.app", "Contents", "icon")); got != "icon2\n" {
		t.Fatalf("new icon not installed: %q", got)
	}

	// A failed package step keeps the installed app.
	s.script(filepath.Join(dir, "packaging", "macos", "bundle.sh"), "exit 1")
	pushMain(t, dir, "app.rs", "v2\n")
	if err := runSync(s); err == nil {
		t.Fatal("sync must be incomplete when packaging fails")
	}
	if got := fileBody(t, exe); got != "v1\n" {
		t.Fatalf("a failed package step changed the app: %q", got)
	}
	left, _ := os.ReadDir(apps)
	if len(left) != 1 {
		t.Fatalf("leftovers in %s: %v", apps, left)
	}
}
