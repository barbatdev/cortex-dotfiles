"""Checks for the Rex configuration (odd/tasks/rex-limits.md).

Run: python3 -m unittest tests/rex_test.py
Live checks need the rex CLI and a running Rex server; they skip otherwise.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REX = ROOT / "rex"
HAS_REX = shutil.which("rex") is not None


def ghostty_theme(path):
    """Parse a Ghostty-format theme file into {key: value} and a palette list."""
    keys, palette = {}, {}
    for line in path.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        key, value = (part.strip() for part in line.split("=", 1))
        if key == "palette":
            index, color = value.split("=")
            palette[int(index)] = color
        else:
            keys[key] = value
    return keys, [palette[i] for i in sorted(palette)]


class ThemeTest(unittest.TestCase):
    """T1: the Rex theme reproduces the Herdr RefactorIA palette."""

    def test_theme_matches_herdr_palette(self):
        herdr = json.loads((ROOT / "herdr/desktop/themes/refactoria.json").read_text())
        keys, palette = ghostty_theme(REX / "themes/refactoria")
        self.assertEqual(keys["background"], herdr["background"])
        self.assertEqual(keys["foreground"], herdr["foreground"])
        self.assertEqual(keys["cursor-color"], herdr["cursor"])
        self.assertEqual(keys["selection-background"], herdr["selection"])
        self.assertEqual(palette, herdr["ansi"])

    def test_appearance_script_is_valid_bash(self):
        result = subprocess.run(["bash", "-n", str(REX / "appearance.sh")], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_init_lua_is_linked_by_installer(self):
        self.assertIn('"rex/init.lua|$HOME/.config/rex/init.lua|all"', (ROOT / "install.sh").read_text())

    def test_worktrees_module_is_linked_by_installer(self):
        # init.lua requires it; a missing link breaks the whole config.
        self.assertIn('"rex/worktrees.lua|$HOME/.config/rex/worktrees.lua|all"', (ROOT / "install.sh").read_text())

    def test_agents_module_is_linked_by_installer(self):
        self.assertIn('"rex/agents.lua|$HOME/.config/rex/agents.lua|all"', (ROOT / "install.sh").read_text())

    def test_zsh_osc7_percent_encodes_reserved_characters(self):
        zshrc = (ROOT / "zsh/zshrc").read_text()
        region = zshrc[zshrc.index("#region Rex"):zshrc.index("#endregion", zshrc.index("#region Rex"))]
        result = subprocess.run(
            ["zsh", "-fc", region + "\ncd \"$1\" && _rex_report_pwd", "zsh", str(self.weird_dir())],
            capture_output=True, text=True, env={**os.environ, "REX_BLOCK": "test", "HOST": "h"},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("/a%2541b%20c\a", result.stdout)

    def weird_dir(self):
        base = Path(os.environ.get("TMPDIR", "/tmp")) / "rex_osc7_test"
        path = base / "a%41b c"
        path.mkdir(parents=True, exist_ok=True)
        self.addCleanup(shutil.rmtree, base, True)
        return path


@unittest.skipUnless(HAS_REX, "rex CLI not installed")
class LiveConfigTest(unittest.TestCase):
    """T1: init.lua loads in the running Rex server without errors."""

    def test_config_check_loads_repo_init_lua(self):
        result = subprocess.run(
            ["rex", "config", "check"],
            capture_output=True, text=True, env={**os.environ, "REX_CONFIG": str(REX / "init.lua")},
        )
        self.assertEqual(result.returncode, 0, result.stderr)


    def test_worktree_open_action_is_loaded(self):
        result = subprocess.run(["rex", "actions"], capture_output=True, text=True)
        self.assertRegex(result.stdout, r"worktree_open\s+Open Worktree\s+path\?")

    def test_worktree_list_finds_this_worktree(self):
        script = Path(os.environ.get("TMPDIR", "/tmp")) / "rex_worktree_list.lua"
        script.write_text(
            'package.path = "%s/?.lua;" .. package.path\n'
            'local items = require("worktrees").list("%s")\n'
            'local ids = {}\nfor _, i in ipairs(items) do ids[#ids + 1] = i.id end\n'
            'print(rex.json.encode(ids))\n' % (REX, ROOT.parent)
        )
        result = subprocess.run(["rex", "do", str(script)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(str(ROOT), json.loads(result.stdout))

    def test_worktree_open_rejects_unknown_argument(self):
        result = subprocess.run(["rex", "do", "worktree_open", "bogus=1"], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('no argument named "bogus"', result.stderr)

    def test_agents_mode_bindings(self):
        result = subprocess.run(["rex", "keymap"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = {tuple(re.split(r"\s{2,}", line)[:2]) for line in result.stdout.splitlines()}
        for row in [("ctrl+a a", "client.mode.enter"), ("ctrl+a d", "dev_layout"), ("agents/h", "pane.focus"), ("agents/j", "pane.focus"),
                    ("agents/k", "pane.focus"), ("agents/l", "pane.focus"), ("agents/b", "agent_jump"),
                    ("agents/w", "worktree_open"), ("agents/esc", "client.mode.exit"),
                    ("agents/enter", "client.mode.exit")]:
            self.assertIn(row, rows)


@unittest.skipUnless(HAS_REX, "rex CLI not installed")
class LiveEventsTest(unittest.TestCase):
    """T4 (S3): rex/events.lua labels blocks from pwd and exit events."""

    def test_events_lib_formats_labels(self):
        script = Path(os.environ.get("TMPDIR", "/tmp")) / "rex_events_lib.lua"
        script.write_text(
            'package.path = "%s/?.lua;" .. package.path\n'
            'local lib = require("events_lib")\n'
            'print(rex.json.encode({\n'
            '  path = lib.url_to_path("file://host/Users/me/My%%20Repo/"),\n'
            '  base = lib.basename("/Users/me/My Repo/"),\n'
            '  ok = lib.format_label("repo", 0),\n'
            '  fail = lib.format_label("repo", 1),\n'
            '}))\n' % REX
        )
        result = subprocess.run(["rex", "do", str(script)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "path": "/Users/me/My Repo/", "base": "My Repo", "ok": "repo", "fail": "repo \u2717 1",
        })

    def test_pwd_change_relabels_block_with_repo_name(self):
        scratch = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, scratch, True)
        repo = scratch / "events-repo"
        (repo / "sub").mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        watcher = subprocess.Popen(
            ["rex", "do", str(REX / "events.lua"), "--all", "--for", "20s"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        self.addCleanup(watcher.wait, 5)
        self.addCleanup(watcher.terminate)
        time.sleep(1)
        win = json.loads(subprocess.run(
            ["rex", "window", "new", "--focus=false", "--cwd", str(scratch), "--json"],
            capture_output=True, text=True, check=True,
        ).stdout)
        window_id = win.get("window_id") or win["window"]["window_id"]
        self.addCleanup(subprocess.run, ["rex", "window", "close", window_id], capture_output=True)
        label = None
        blocks = []
        for _ in range(3):
            time.sleep(1)
            blocks = [b for b in json.loads(subprocess.run(
                ["rex", "block", "ls", "--json"], capture_output=True, text=True, check=True,
            ).stdout)["blocks"] if b.get("window_id") == window_id]
            if blocks:
                break
        block_id = blocks[0]["block_id"]
        # The shell may not emit OSC 7 on cd, so the test reports the pwd itself.
        subprocess.run(["rex", "block", "send", "-b", block_id, "cd '%s' && printf '\\033]7;file://localhost%%s\\007' \"$PWD\"\n" % (repo / "sub")], check=True, capture_output=True)
        for _ in range(20):
            time.sleep(0.5)
            label = next(b["label"] for b in json.loads(subprocess.run(
                ["rex", "block", "ls", "--json"], capture_output=True, text=True, check=True,
            ).stdout)["blocks"] if b["block_id"] == block_id)
            if label == "events-repo":
                break
        self.assertEqual(label, "events-repo")


def rex_lua(test, name, body, *args):
    """Run a Lua snippet (with rex/ on package.path) via `rex do` and return its JSON output."""
    script = Path(tempfile.mkdtemp()) / (name + ".lua")
    test.addCleanup(shutil.rmtree, script.parent, True)
    script.write_text('package.path = "%s/?.lua;" .. package.path\n' % REX + body)
    result = subprocess.run(["rex", "do", str(script), *args], capture_output=True, text=True)
    test.assertEqual(result.returncode, 0, result.stderr)
    return json.loads(result.stdout)


@unittest.skipUnless(HAS_REX, "rex CLI not installed")
class LiveAgentsTest(unittest.TestCase):
    """T6 (S6): agent_jump lists program_status panes, blocked first, and focuses one."""

    def test_items_order_blocked_working_done(self):
        items = rex_lua(self, "rex_agents_items", """
local items = require("agents").items({
  { block_id = "b1", label = "one", records = { { app = "pi", state = "done", msg = "" } } },
  { block_id = "b2", label = "two", records = { { app = "claude", state = "working", msg = "thinking" } } },
  { block_id = "b3", label = "three", records = { { app = "claude", state = "done", msg = "ok" },
                                                 { app = "claude", state = "blocked", msg = "approve?" } } },
  { block_id = "b4", label = "four", records = {} },
})
print(rex.json.encode(items))
""")
        self.assertEqual(items, [
            {"id": "b3", "title": "claude \u00b7 blocked", "subtitle": "approve?"},
            {"id": "b2", "title": "claude \u00b7 working", "subtitle": "thinking"},
            {"id": "b1", "title": "pi \u00b7 done", "subtitle": "one"},
        ])

    def test_agent_jump_lists_and_focuses_blocked_pane(self):
        win = json.loads(subprocess.run(
            ["rex", "window", "new", "--focus=false", "--json"], capture_output=True, text=True, check=True,
        ).stdout)
        window_id = win.get("window_id") or win["window"]["window_id"]
        self.addCleanup(subprocess.run, ["rex", "window", "close", window_id], capture_output=True)
        block_id = (win.get("block_ids") or win["window"]["block_ids"])[0]
        reporter = ("python3 -c 'import time;open(\"/dev/tty\",\"w\").write(\"\\033]7501;"
                    "state=blocked:app=claude:msg=YXBwcm92ZT8=\\033\\\\\");time.sleep(20)'\n")
        subprocess.run(["rex", "block", "send", "-b", block_id, reporter], check=True, capture_output=True)
        items = []
        for _ in range(20):
            time.sleep(0.5)
            items = rex_lua(self, "rex_agents_list", 'print(rex.json.encode(require("agents").list()))\n')
            if any(i["id"] == block_id for i in items):
                break
        # Other real panes (e.g. the agent running the tests) may also be blocked,
        # so assert this pane is listed as blocked, ahead of every non-blocked pane.
        ids = [i["id"] for i in items]
        self.assertIn(block_id, ids)
        self.assertEqual(items[ids.index(block_id)]["title"], "claude \u00b7 blocked")
        self.assertTrue(all(i["title"].endswith("blocked") for i in items[:ids.index(block_id)]), items)
        result = subprocess.run(["rex", "do", "agent_jump", "block=" + block_id], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        focused = rex_lua(self, "rex_focused", """
local v = rex.session.view({})
print(rex.json.encode({ window = v.active_window_id or rex.json.null }))
""")
        self.assertEqual(focused["window"], window_id)


    def test_dev_layout_builds_agent_and_shell_split(self):
        out = rex_lua(self, "rex_dev_layout", """
local agents = require("agents")
local layout = agents.dev_layout(rex.args.dir, rex.args.agent)
local _, err = agents.dev_layout(rex.args.dir, "bogus")
print(rex.json.encode({ layout = layout, err = err }))
""", "dir=/tmp/wt", "agent=pi")
        split = out["layout"]["split"]
        left, right = split["before"]["block"], split["after"]["block"]
        self.assertEqual(split["direction"], "horizontal")
        self.assertEqual(left["options"], {"cwd": "/tmp/wt", "command": ["pi"]})
        self.assertEqual(right["options"], {"cwd": "/tmp/wt"})
        self.assertEqual(out["err"], "unknown agent: bogus")

    def test_dev_layout_defaults_to_claude(self):
        out = rex_lua(self, "rex_dev_layout_default",
                      'print(rex.json.encode(require("agents").dev_layout("/tmp/wt")))\n')
        self.assertEqual(out["split"]["before"]["block"]["options"]["command"], ["claude"])

    def test_dev_layout_action_is_loaded(self):
        result = subprocess.run(["rex", "actions"], capture_output=True, text=True)
        self.assertRegex(result.stdout, r"dev_layout\s+Open Dev Layout\s+agent\?.*path\?|dev_layout\s+Open Dev Layout\s+path\?.*agent\?")


def chord(text, sep):
    """Normalize one key chord ('cmd-shift-]' or 'shift+cmd+]') to (modifiers, key)."""
    if text.endswith(sep + sep) or text == sep:
        return frozenset(text[:-2].split(sep)) - {""}, sep
    *mods, key = text.split(sep)
    return frozenset(mods), key


def key_seq(text, sep):
    return tuple(chord(c, sep) for c in text.split(" "))


@unittest.skipUnless(HAS_REX, "rex CLI not installed")
class LiveHerdrKeysTest(unittest.TestCase):
    """T9 (S7): every herdr global binding is bound in Rex or documented in init.lua."""

    def test_every_herdr_binding_is_mapped_or_documented(self):
        herdr = json.loads((ROOT / "herdr/desktop/keys.json").read_text())["global"]
        result = subprocess.run(["rex", "keymap"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        bound = set()
        for line in result.stdout.splitlines():
            key = re.split(r"\s{2,}", line)[0]
            if key and not re.match(r"^\w+/", key):
                bound.add(key_seq(key, "+"))
        documented = set(re.findall(r"^--\s+(\S+(?: \S+)?) \(", (REX / "init.lua").read_text(), re.M))
        missing = [k for k in herdr if key_seq(k, "-") not in bound
                   and k not in documented]
        self.assertEqual(missing, [])


@unittest.skipUnless(HAS_REX, "rex CLI not installed")
class LiveAgentNavTest(unittest.TestCase):
    """T10 (S7): agent_next/agent_prev/agent_focus cycle agents.items() order."""

    def test_step_and_nth_index_logic(self):
        out = rex_lua(self, "rex_agent_step", """
local a = require("agents")
local ids = { "b1", "b2", "b3" }
print(rex.json.encode({
  next_mid = a.step(ids, "b2", 1), next_wrap = a.step(ids, "b3", 1),
  prev_mid = a.step(ids, "b2", -1), prev_wrap = a.step(ids, "b1", -1),
  next_unknown = a.step(ids, "zz", 1), prev_unknown = a.step(ids, "zz", -1),
  empty = tostring(a.step({}, "b1", 1)),
  nth1 = a.nth(ids, 1), nth3 = a.nth(ids, 3), nth4 = tostring(a.nth(ids, 4)),
}))
""")
        self.assertEqual(out, {
            "next_mid": "b3", "next_wrap": "b1", "prev_mid": "b1", "prev_wrap": "b3",
            "next_unknown": "b1", "prev_unknown": "b3", "empty": "nil",
            "nth1": "b1", "nth3": "b3", "nth4": "nil",
        })

    def test_agent_nav_bindings(self):
        result = subprocess.run(["rex", "keymap"], capture_output=True, text=True)
        rows = {tuple(re.split(r"\s{2,}", line)[:3]) for line in result.stdout.splitlines()}
        self.assertIn(("ctrl+a alt+j", "agent_next", "-"), rows)
        self.assertIn(("ctrl+a alt+k", "agent_prev", "-"), rows)
        self.assertIn(("cmd+]", "agent_next", "-"), rows)
        self.assertIn(("cmd+[", "agent_prev", "-"), rows)
        self.assertIn(("ctrl+a ctrl+3", "agent_focus", '{"n":3}'), rows)

    def reporter_window(self, state):
        win = json.loads(subprocess.run(
            ["rex", "window", "new", "--focus=false", "--json"], capture_output=True, text=True, check=True,
        ).stdout)
        window_id = win.get("window_id") or win["window"]["window_id"]
        self.addCleanup(subprocess.run, ["rex", "window", "close", window_id], capture_output=True)
        block_id = (win.get("block_ids") or win["window"]["block_ids"])[0]
        reporter = ("python3 -c 'import time;open(\"/dev/tty\",\"w\").write(\"\\033]7501;"
                    "state=%s:app=claude\\033\\\\\");time.sleep(30)'\n" % state)
        subprocess.run(["rex", "block", "send", "-b", block_id, reporter], check=True, capture_output=True)
        return window_id, block_id

    def test_agent_next_moves_focus_between_agents(self):
        w1, b1 = self.reporter_window("blocked")
        w2, b2 = self.reporter_window("blocked")
        ids = []
        for _ in range(20):
            time.sleep(0.5)
            ids = [i["id"] for i in rex_lua(self, "rex_agents_list", 'print(rex.json.encode(require("agents").list()))\n')]
            if b1 in ids and b2 in ids:
                break
        self.assertIn(b1, ids)
        self.assertIn(b2, ids)
        windows = {b1: w1, b2: w2}
        first, second = (b1, b2) if ids.index(b1) < ids.index(b2) else (b2, b1)
        subprocess.run(["rex", "do", "agent_jump", "block=" + first], check=True, capture_output=True)
        result = subprocess.run(["rex", "do", "agent_next"], capture_output=True, text=True,
                                env={**os.environ, "REX_BLOCK": first})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["block"], second)
        focused = rex_lua(self, "rex_focused", """
local v = rex.session.view({})
print(rex.json.encode({ window = v.active_window_id or rex.json.null }))
""")
        self.assertEqual(focused["window"], windows[second])


@unittest.skipUnless(HAS_REX, "rex CLI not installed")
class LiveTabNamesTest(unittest.TestCase):
    """T11 (S7): windows auto-named "Program · context" (herdr refactoria-tabs naming.js)."""

    def test_naming_rules_ported_from_herdr(self):
        out = rex_lua(self, "rex_tabs_lib", r"""
local t = require("tabs_lib")
local shell = { key = "zsh", name = "zsh", shell = true }
local function pane(extra)
  local p = { app = "pi", title = "", cwd = "/w/x", space = "cortex-dotfiles", focused = true }
  for k, v in pairs(extra or {}) do p[k] = v end
  return p
end
local function win(id, label, panes) return { id = id, label = label, panes = panes } end
local function names(plan) local o = {} for _, r in ipairs(plan.renames) do o[#o + 1] = r.id .. "=" .. r.name end return o end
local r = {}
r.prog = { t.program_label{ app = "gentle-shell" }, t.program_label{ app = "pi" }, t.program_label{ app = "claude-code" },
  t.program_label{ app = "codex" }, t.program_label{ app = "opencode" }, t.program_label{ program = { key = "claude", name = "claude" } },
  t.program_label{ program = shell }, t.program_label{ program = { key = "htop", name = "htop" } }, t.program_label{} }
r.pi = { t.context_label{ program = "Pi", title = "π - refactor auth", space = "cortex" },
  t.context_label{ program = "Pi", title = "gentle-shell", space = "cortex" } }
r.other = { t.context_label{ program = "Claude", title = "✳ Fix login", space = "app" },
  t.context_label{ program = "Claude", title = "~/dev/app", space = "refactoria" },
  t.context_label{ program = "Claude", title = "Claude", space = "refactoria" },
  t.context_label{ program = "Claude", title = "me@host: x", space = "refactoria" },
  t.context_label{ program = "zsh", shell = true, cwd = "/Users/me/dev/infra/", space = "x" },
  t.context_label{ program = "zsh", shell = true, space = "home" } }
r.name = { t.tab_name{ app = "pi", title = "π - T19 split", space = "s" },
  t.tab_name{ program = shell, cwd = "/w/infra", space = "s" },
  t.tab_name{ app = "claude-code", title = "", space = "refactoria" },
  t.tab_name{ app = "pi", title = "π - " .. string.rep("a", 50), space = "s" },
  t.truncate("a\7b\nc"), t.truncate("ñandú…xyz", 4) }
local W = "window:0000-89abcdef"
r.should = { t.should_rename{ window = { id = W, label = "Window 89abcdef" }, computed = "Pi · x" },
  t.should_rename{ window = { id = W, label = "" }, computed = "Pi · x" },
  t.should_rename{ window = { id = W, label = "π - x" }, computed = "Pi · x", title = "π - x" },
  t.should_rename{ window = { id = W, label = "Pi · old" }, computed = "Pi · x", last = "Pi · old" },
  t.should_rename{ window = { id = W, label = "my work" }, computed = "Pi · x", last = "Pi · old", title = "π - x" },
  t.should_rename{ window = { id = W, label = "Pi · x" }, computed = "Pi · x", last = "Pi · x" },
  t.should_rename{ window = { id = W, label = "Window 89abcdef" }, computed = "" } }
local p1 = t.plan_renames{ windows = { win("w1", "", { pane() }) }, last = {} }
r.plan_first = { names(p1), p1.last.w1 }
local last = { w1 = "Pi · old task", w2 = "Pi · old task" }
local p2 = t.plan_renames{ windows = { win("w1", "my scratch", { pane() }), win("w2", "Pi · old task", { pane() }) }, last = last }
r.plan_person = { names(p2), p2.last.w1 }
local p3 = t.plan_renames{ windows = { win("w1", "", { setmetatable({ focused = true }, { __index = function() error("boom") end }) }), win("w2", "", { pane() }) }, last = {} }
r.plan_throw = names(p3)
local p4 = t.plan_renames{ windows = { win("w1", "", { pane{ app = false, program = shell, focused = true }, pane{ app = "claude-code", focused = false, title = "✳ Lead" } }) }, last = {} }
r.plan_lead = names(p4)
local p5 = t.plan_renames{ windows = { win("w1", "", {}), win("gone", "", { pane() }) }, last = { closed = "Pi · x" }, live = { w1 = true, gone = true } }
r.plan_forget = { p5.last.closed == nil }
local two = function(a, b) return { win("w1", "", { pane(a) }), win("w2", "", { pane(b) }) } end
r.dup_name = names(t.plan_renames{ windows = two({ name = "api" }, { name = "web" }), last = {} })
r.dup_branch = names(t.plan_renames{ windows = two({ branch = "main" }, { branch = "feat/x" }), last = {} })
r.dup_num = names(t.plan_renames{ windows = { win("w1", "", { pane{ branch = "main" } }), win("w2", "", { pane{ branch = "main" } }), win("w3", "", { pane() }) }, last = {} })
local first = t.plan_renames{ windows = two(), last = {} }
local again = t.plan_renames{ windows = { win("w1", first.renames[1].name, { pane() }), win("w2", first.renames[2].name, { pane() }) }, last = first.last }
r.dup_stable = { #again.renames, first.last.w2 }
r.dup_person = names(t.plan_renames{ windows = { win("w1", "my scratch", { pane() }), win("w2", "", { pane() }) }, last = {} })
local long = t.plan_renames{ windows = two({ title = "π - " .. string.rep("a", 60) }, { title = "π - " .. string.rep("a", 60) }), last = {} }
r.dup_long = long.renames[2].name
print(rex.json.encode(r))
""")
        self.assertEqual(out["prog"], ["Pi", "Pi", "Claude", "Codex", "Opencode", "Claude", "zsh", "Htop", "Terminal"])
        self.assertEqual(out["pi"], ["refactor auth", "cortex"])
        self.assertEqual(out["other"], ["Fix login", "refactoria", "refactoria", "refactoria", "infra", "home"])
        self.assertEqual(out["name"], ["Pi · T19 split", "zsh · infra", "Claude · refactoria", "Pi · " + "a" * 31 + "…", "a b c", "ñan…"])
        self.assertEqual(out["should"], [True, True, True, True, False, False, False])
        self.assertEqual(out["plan_first"], [["w1=Pi · cortex-dotfiles"], "Pi · cortex-dotfiles"])
        self.assertEqual(out["plan_person"], [["w2=Pi · cortex-dotfiles"], "Pi · old task"])
        self.assertEqual(out["plan_throw"], ["w2=Pi · cortex-dotfiles"])
        self.assertEqual(out["plan_lead"], ["w1=Claude · Lead"])
        self.assertEqual(out["plan_forget"], [True])
        self.assertEqual(out["dup_name"], ["w1=Pi · cortex-dotfiles · api", "w2=Pi · cortex-dotfiles · web"])
        self.assertEqual(out["dup_branch"], ["w1=Pi · cortex-dotfiles · main", "w2=Pi · cortex-dotfiles · feat/x"])
        self.assertEqual(out["dup_num"], ["w1=Pi · cortex-dotfiles", "w2=Pi · cortex-dotfiles · 2", "w3=Pi · cortex-dotfiles · 3"])
        self.assertEqual(out["dup_stable"], [0, "Pi · cortex-dotfiles · 2"])
        self.assertEqual(out["dup_person"], ["w2=Pi · cortex-dotfiles"])
        self.assertTrue(out["dup_long"].endswith(" · 2"), out["dup_long"])
        self.assertLessEqual(len(out["dup_long"]), 48)

    def test_events_script_names_windows_and_keeps_user_labels(self):
        scratch = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, scratch, True)
        repo = scratch / "tabs-repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        session = json.loads(subprocess.run(
            ["rex", "session", "new", "rex-tabs-test", "--cwd", str(repo), "--json", "--", "sleep", "30"],
            capture_output=True, text=True, check=True,
        ).stdout)
        sid = session.get("session_id") or session["session"]["session_id"]
        self.addCleanup(subprocess.run, ["rex", "session", "kill", sid], capture_output=True)
        mine = json.loads(subprocess.run(
            ["rex", "window", "new", "-s", sid, "--focus=false", "--cwd", str(repo), "--json"],
            capture_output=True, text=True, check=True,
        ).stdout)
        mine_id = mine.get("window_id") or mine["window"]["window_id"]
        subprocess.run(["rex", "window", "rename", "-s", sid, mine_id, "my scratch"], check=True, capture_output=True)
        watcher = subprocess.Popen(
            ["rex", "do", "-s", sid, str(REX / "events.lua"), "--for", "20s"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        self.addCleanup(watcher.wait, 5)
        self.addCleanup(watcher.terminate)
        labels = {}
        for _ in range(30):
            time.sleep(0.5)
            view = json.loads(subprocess.run(["rex", "window", "ls", "-s", sid, "--json"],
                                             capture_output=True, text=True, check=True).stdout)
            labels = {w["window_id"]: w["label"] for w in view["windows"]}
            if "Sleep · tabs-repo" in labels.values():
                break
        self.assertIn("Sleep · tabs-repo", labels.values())
        self.assertEqual(labels[mine_id], "my scratch")


@unittest.skipUnless(HAS_REX, "rex CLI not installed")
class LiveSpacesTest(unittest.TestCase):
    """T12 (S7): space_open lists repos with their worktrees (herdr refactoria-spaces) and opens or focuses a session."""

    def test_installer_links_spaces_module(self):
        self.assertIn('"rex/spaces.lua|$HOME/.config/rex/spaces.lua|all"', (ROOT / "install.sh").read_text())

    def test_parse_status_porcelain_v2(self):
        out = rex_lua(self, "rex_spaces_parse", """
local s = require("spaces")
print(rex.json.encode({
  s.parse_status("# branch.oid abc\\n# branch.head feat/x\\n# branch.upstream origin/feat/x\\n# branch.ab +2 -3\\n"
    .. "1 .M N... 100644 100644 100644 a b f.txt\\n2 R. N... 100644 100644 100644 a b R100 n\\to\\n"
    .. "u UU N... 1 2 3 4 a b c d m.txt\\n? new.txt\\n! ignored.txt\\n"),
  s.parse_status("# branch.oid abc\\n# branch.head (detached)\\n"),
}))
""")
        self.assertEqual(out, [
            {"branch": "feat/x", "ahead": 2, "behind": 3, "dirty": 4},
            {"ahead": 0, "behind": 0, "dirty": 0},
        ])

    def test_items_group_worktrees_under_main_checkout(self):
        items = rex_lua(self, "rex_spaces_items", """
local s = require("spaces")
print(rex.json.encode(s.items({
  { path = "/d/zeta-wt", main = "/d/zeta", git = { branch = "fix", ahead = 0, behind = 0, dirty = 0 } },
  { path = "/d/zeta", main = "/d/zeta", git = { branch = "main", ahead = 0, behind = 2, dirty = 0 } },
  { path = "/d/alpha", main = "/d/alpha", git = { branch = "main", ahead = 1, behind = 0, dirty = 3 } },
  { path = "/d/zeta-a", main = "/d/zeta", git = { ahead = 0, behind = 0, dirty = 1 } },
  { path = "/d/lost-wt", main = "/d/gone", git = nil },
})))
""")
        self.assertEqual(items, [
            {"id": "/d/alpha", "title": "alpha", "subtitle": "main ↑1 ●", "icon": "folder"},
            {"id": "/d/lost-wt", "title": "lost-wt", "subtitle": "no git branch", "icon": "branch"},
            {"id": "/d/zeta", "title": "zeta", "subtitle": "main ↓2", "icon": "folder"},
            {"id": "/d/zeta-a", "title": "├─ zeta-a", "subtitle": "detached ●", "icon": "branch"},
            {"id": "/d/zeta-wt", "title": "└─ zeta-wt", "subtitle": "fix", "icon": "branch"},
        ])

    def test_space_open_action_and_binding_are_loaded(self):
        actions = subprocess.run(["rex", "actions"], capture_output=True, text=True).stdout
        self.assertRegex(actions, r"space_open\s+Open Space\s+path\?")
        keymap = subprocess.run(["rex", "keymap"], capture_output=True, text=True).stdout
        rows = {tuple(re.split(r"\s{2,}", line)[:2]) for line in keymap.splitlines()}
        for row in [("ctrl+a shift+s", "space_open"), ("ctrl+a shift+n", "session.new"),
                    ("ctrl+a shift+w", "session.rename"), ("ctrl+a shift+d", "session.close")]:
            self.assertIn(row, rows)

    def sessions(self, label):
        out = json.loads(subprocess.run(["rex", "ls", "--json"], capture_output=True, text=True, check=True).stdout)
        items = out if isinstance(out, list) else out.get("sessions") or []
        return [s["session_id"] for s in items if s.get("label") == label]

    def test_space_open_creates_then_focuses_same_session(self):
        repo = Path(tempfile.mkdtemp(prefix="rexspace-"))
        self.addCleanup(shutil.rmtree, repo, True)
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        me = json.loads(subprocess.run(["rex", "whoami", "--json"], capture_output=True, text=True).stdout)["session_id"]
        self.addCleanup(rex_lua, self, "rex_spaces_back", 'require("spaces").select(rex.args.id)\nprint("null")\n', "id=" + me)
        self.addCleanup(lambda: [subprocess.run(["rex", "kill", s], capture_output=True) for s in self.sessions(repo.name)])
        first = subprocess.run(["rex", "do", "space_open", "path=" + str(repo)], capture_output=True, text=True)
        self.assertEqual(first.returncode, 0, first.stderr)
        second = subprocess.run(["rex", "do", "space_open", "path=" + str(repo)], capture_output=True, text=True)
        self.assertEqual(second.returncode, 0, second.stderr)
        a, b = json.loads(first.stdout), json.loads(second.stdout)
        self.assertEqual((a["created"], b["created"]), (True, False))
        self.assertEqual(a["session_id"], b["session_id"])
        self.assertNotEqual(a["session_id"], me)
        self.assertEqual(self.sessions(repo.name), [a["session_id"]])



@unittest.skipUnless(HAS_REX, "rex CLI not installed")
class LiveSpacesCacheTest(unittest.TestCase):
    """T14 (S7): space_open opens fast from git worktree list; ahead/behind/● come from a JSON cache."""

    def test_entries_decorated_from_cache_missing_or_stale_is_branch_only(self):
        items = rex_lua(self, "rex_spaces_cached", """
local s = require("spaces")
print(rex.json.encode(s.items(s.entries({
  { path = "/d/a", main = "/d/a", branch = "main" },
  { path = "/d/b", main = "/d/b", branch = "dev" },
  { path = "/d/c", main = "/d/c", branch = "new" },
  { path = "/d/e", main = "/d/e", branch = "detached" },
}, {
  ["/d/a"] = { branch = "main", ahead = 1, behind = 2, dirty = true, at = 1 },
  ["/d/c"] = { branch = "old", ahead = 5, behind = 0, dirty = true, at = 1 },
}))))
""")
        self.assertEqual([(i["id"], i["subtitle"]) for i in items], [
            ("/d/a", "main ↑1 ↓2 ●"), ("/d/b", "dev"), ("/d/c", "new"), ("/d/e", "detached")])

    def test_refresh_writes_cache_and_picker_shows_dirty(self):
        tmp = Path(tempfile.mkdtemp(prefix="rexcache-")).resolve()
        self.addCleanup(shutil.rmtree, tmp, True)
        repo = tmp / "dev" / "repo"
        repo.mkdir(parents=True)
        git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True)
        git("init", "-q", "-b", "main")
        (repo / "f.txt").write_text("x")
        git("add", "f.txt")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "one")
        (repo / "new.txt").write_text("y")
        cache = tmp / "cache" / "cortex" / "rex-spaces.json"
        out = rex_lua(self, "rex_spaces_refresh", """
local s = require("spaces")
s.refresh_all(rex.args.root, rex.args.cache)
print(rex.json.encode(s.list(rex.args.root, rex.args.cache)))
""", "root=" + str(tmp / "dev"), "cache=" + str(cache))
        entry = json.loads(cache.read_text())[str(repo)]
        self.assertEqual((entry["branch"], entry["ahead"], entry["behind"], entry["dirty"]), ("main", 0, 0, True))
        self.assertIsInstance(entry["at"], (int, float))
        self.assertEqual(out, [{"id": str(repo), "title": "repo", "subtitle": "main ●", "icon": "folder"}])
        self.assertEqual([p.name for p in cache.parent.iterdir()], ["rex-spaces.json"])

    @unittest.skipUnless((Path.home() / "dev").is_dir(), "no ~/dev on this machine")
    def test_picker_items_for_home_dev_under_1_5s(self):
        start = time.monotonic()
        out = rex_lua(self, "rex_spaces_timing", 'print(rex.json.encode({ n = #require("spaces").list() }))\n')
        elapsed = time.monotonic() - start
        print("\nspaces.list() on ~/dev: %d items in %.2fs" % (out["n"], elapsed))
        self.assertGreater(out["n"], 0)
        self.assertLess(elapsed, 1.5)

    def test_refresh_spaces_action_loaded(self):
        actions = subprocess.run(["rex", "actions"], capture_output=True, text=True).stdout
        self.assertRegex(actions, r"spaces_refresh\s+Refresh Spaces")


GH_PR = lambda **o: {**{
    "number": 7, "title": "Add x", "url": "https://github.com/a/b/pull/7", "isDraft": False, "headRefName": "feat/x",
    "author": {"login": "ana"}, "reviewDecision": "REVIEW_REQUIRED", "mergeable": "MERGEABLE",
    "statusCheckRollup": [{"__typename": "CheckRun", "name": "t", "status": "COMPLETED", "conclusion": "SUCCESS"}],
    "reviewRequests": [], "latestReviews": [],
}, "url": "https://github.com/a/b/pull/%d" % o.get("number", 7), **o}
GH_FAIL = [{"__typename": "CheckRun", "name": "t", "status": "COMPLETED", "conclusion": "FAILURE"},
           {"__typename": "StatusContext", "context": "ci", "state": "PENDING"}]


@unittest.skipUnless(HAS_REX, "rex CLI not installed")
class LiveGitHubTest(unittest.TestCase):
    """T13 (S7): github_open picks a section (PRs/Issues/CI/Inbox) then an item, from gh JSON (herdr refactoria-github)."""

    def gh(self, name, body, data):
        return rex_lua(self, name, 'local g = require("github")\nlocal d = rex.json.decode(rex.args.data)\n' + body,
                       "--args", json.dumps({"data": json.dumps(data)}))

    def test_installer_links_github_module(self):
        self.assertIn('"rex/github.lua|$HOME/.config/rex/github.lua|all"', (ROOT / "install.sh").read_text())

    def test_slug_reads_owner_and_name(self):
        out = self.gh("rex_gh_slug", "print(rex.json.encode({g.slug(d[1]), g.slug(d[2]), g.slug(d[3]), g.slug(d[4]) or false}))",
                      ["git@github.com:acme/app.git\n", "https://github.com/acme/app", "git@github-workdev:acme/app.git", "not a url"])
        self.assertEqual(out, ["acme/app", "acme/app", "acme/app", False])

    def test_pr_items_requested_then_mine_then_others_with_checks_and_review(self):
        prs = [GH_PR(number=1, title="other"),
               GH_PR(number=2, title="mine", author={"login": "jb"}, statusCheckRollup=GH_FAIL),
               GH_PR(number=3, title="asks me", reviewRequests=[{"login": "jb"}], reviewDecision="APPROVED"),
               GH_PR(number=4, title="draft", isDraft=True, statusCheckRollup=[]),
               GH_PR(number=5, title="run", reviewDecision="CHANGES_REQUESTED", mergeable="CONFLICTING",
                     statusCheckRollup=[GH_FAIL[1]])]
        out = self.gh("rex_gh_prs", 'print(rex.json.encode(g.items(g.model({ prs = d }, "jb"), "prs")))', prs)
        self.assertEqual(out, [
            {"id": "https://github.com/a/b/pull/3", "title": "#3 asks me", "subtitle": "review requested · ana · 1/1 · Approved · ready to merge"},
            {"id": "https://github.com/a/b/pull/2", "title": "#2 mine", "subtitle": "yours · jb · 1 failing · Awaiting review"},
            {"id": "https://github.com/a/b/pull/1", "title": "#1 other", "subtitle": "ana · 1/1 · Awaiting review"},
            {"id": "https://github.com/a/b/pull/4", "title": "#4 draft", "subtitle": "ana · No checks yet · Draft"},
            {"id": "https://github.com/a/b/pull/5", "title": "#5 run", "subtitle": "ana · 1 running · Merge conflict"},
        ])

    def test_issue_run_and_inbox_items(self):
        i = lambda n, labels=(): {"number": n, "title": "i%d" % n, "url": "u%d" % n, "author": {"login": "z"},
                                  "labels": [{"name": l} for l in labels]}
        run = lambda rid, status, conclusion, branch="main": {"databaseId": rid, "displayTitle": "Fix", "workflowName": "CI",
                                                              "headBranch": branch, "status": status, "conclusion": conclusion, "url": "r%d" % rid}
        note = lambda nid, reason, at, unread=True: {"id": nid, "reason": reason, "updated_at": at, "unread": unread,
                                                     "subject": {"title": "t" + nid, "url": "https://api.github.com/repos/a/b/pulls/" + nid},
                                                     "repository": {"full_name": "a/b", "html_url": "https://github.com/a/b"}}
        data = {"assigned": [i(2, ["bug"])], "recent": [i(1), i(2, ["bug"]), i(3, ["docs", "x"])],
                "runs": [run(9, "in_progress", ""), run(8, "completed", "failure"), run(7, "completed", "cancelled", "feat/y")],
                "inbox": [note("1", "subscribed", "2026-11-27T10:00:00Z", False), note("2", "mention", "2026-11-26T10:00:00Z"),
                          note("3", "review_requested", "2026-11-25T10:00:00Z")]}
        out = self.gh("rex_gh_items", 'local m = g.model(d, "jb")\n'
                      'print(rex.json.encode({ issues = g.items(m, "issues"), ci = g.items(m, "ci"), inbox = g.items(m, "inbox") }))', data)
        self.assertEqual(out["issues"], [
            {"id": "u2", "title": "#2 i2", "subtitle": "assigned · z · bug"},
            {"id": "u1", "title": "#1 i1", "subtitle": "z"},
            {"id": "u3", "title": "#3 i3", "subtitle": "z · docs, x"},
        ])
        self.assertEqual(out["ci"], [
            {"id": "r9", "title": "Fix", "subtitle": "Running · CI · main"},
            {"id": "r8", "title": "Fix", "subtitle": "Failed · CI · main"},
            {"id": "r7", "title": "Fix", "subtitle": "Cancelled · CI · feat/y"},
        ])
        self.assertEqual(out["inbox"], [
            {"id": "https://github.com/a/b/pull/3", "title": "t3", "subtitle": "● review · a/b"},
            {"id": "https://github.com/a/b/pull/2", "title": "t2", "subtitle": "● mention · a/b"},
            {"id": "https://github.com/a/b/pull/1", "title": "t1", "subtitle": "watching · a/b"},
        ])

    def test_sections_show_counts_and_attention_dot(self):
        data = {"prs": [GH_PR(author={"login": "jb"}, statusCheckRollup=GH_FAIL)],
                "assigned": [], "recent": [{"number": 1, "title": "t", "url": "u"}],
                "runs": [{"databaseId": 2, "workflowName": "CI", "headBranch": "main", "status": "completed", "conclusion": "success", "url": "r"},
                         {"databaseId": 1, "workflowName": "CI", "headBranch": "main", "status": "completed", "conclusion": "failure", "url": "r"}],
                "inbox": None}
        out = self.gh("rex_gh_sections", 'print(rex.json.encode(g.sections(g.model(d, "jb"))))', data)
        self.assertEqual([(s["id"], s["title"]) for s in out],
                         [("prs", "PRs  1  ●"), ("issues", "Issues  1"), ("ci", "CI  1"), ("inbox", "Inbox  ?")])

    def test_github_open_action_and_binding_are_loaded(self):
        actions = subprocess.run(["rex", "actions"], capture_output=True, text=True).stdout
        self.assertRegex(actions, r"github_open\s+GitHub\s+repo\?.*section\?|github_open\s+GitHub\s+section\?.*repo\?")
        keymap = subprocess.run(["rex", "keymap"], capture_output=True, text=True).stdout
        rows = {tuple(re.split(r"\s{2,}", line)[:2]) for line in keymap.splitlines()}
        self.assertNotIn(("ctrl+a g", "github_open"), rows)  # T18: ctrl+a g toggles the panel

    def test_collect_lists_open_prs_of_this_repo(self):
        if subprocess.run(["gh", "auth", "status"], capture_output=True).returncode != 0:
            self.skipTest("gh not authenticated")
        out = rex_lua(self, "rex_gh_collect", 'local g = require("github")\nlocal m = g.collect(rex.args.repo)\n'
                      'print(rex.json.encode({ repo = m.repo, prs = g.items(m, "prs") }))', "repo=" + str(ROOT))
        self.assertEqual(out["repo"], "barbatdev/cortex-dotfiles")
        self.assertTrue(any(i["title"].startswith("#141 ") for i in out["prs"]), out["prs"])


if __name__ == "__main__":
    unittest.main()


def make_repo(path):
    """A git repo at path with one commit; returns a git runner for it."""
    path.mkdir(parents=True)
    git = lambda *a: subprocess.run(["git", "-C", str(path), *a], check=True, capture_output=True, text=True).stdout.strip()
    git("init", "-q", "-b", "main")
    (path / "f.txt").write_text("x")
    git("add", "f.txt")
    git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "one")
    return git


@unittest.skipUnless(HAS_REX, "rex CLI not installed")
class LiveReviewFixesTest(unittest.TestCase):
    """T15 (S7): fixes from the review of PR #144."""

    def tmp(self):
        d = Path(tempfile.mkdtemp(prefix="rexfix-")).resolve()
        self.addCleanup(shutil.rmtree, d, True)
        return d

    def test_batched_refresh_survives_failing_tick_and_keeps_newer_entries(self):
        tmp = self.tmp()
        repos = [tmp / "dev" / ("r%02d" % i) for i in range(12)]
        for r in repos:
            make_repo(r)
        cache = tmp / "cache" / "rex-spaces.json"
        out = rex_lua(self, "rex_batched", """
local s = require("spaces")
local real, root, cache = s.status, rex.args.root, rex.args.cache
local calls, first = 0, nil
-- run 1: the second tick (11th worktree) throws, outside any pcall of the caller
s.status = function(p) calls = calls + 1; if calls == 11 then error("boom") end return real(p) end
pcall(s.refresh_all_batched, root, cache)
rex.after(1, function()
  -- run 2: while its second tick runs, pwd_changed refreshes a worktree done by the first tick
  calls = 0
  s.status = function(p)
    calls = calls + 1
    if calls == 1 then first = p end
    if calls == 11 then local c = s.read_cache(cache); c[first] = { branch = "newer", ahead = 0, behind = 0, dirty = false, at = 1 }; s.write_cache(c, cache) end
    return real(p)
  end
  s.refresh_all_batched(root, cache)
  rex.after(1, function()
    local c = s.read_cache(cache)
    local n = 0
    for _ in pairs(c) do n = n + 1 end
    print(rex.json.encode({ n = n, first = c[first].branch }))
  end)
end)
""", "root=" + str(tmp / "dev"), "cache=" + str(cache))
        self.assertEqual(out, {"n": 12, "first": "newer"})

    def test_write_cache_uses_unique_temp_file(self):
        tmp = self.tmp()
        cache = tmp / "rex-spaces.json"
        (tmp / "rex-spaces.json.tmp").mkdir()  # another writer's fixed temp name is unusable
        out = rex_lua(self, "rex_tmp", """
local s = require("spaces")
print(rex.json.encode({ ok = s.write_cache({ a = 1 }, rex.args.cache) == true }))
""", "cache=" + str(cache))
        self.assertEqual(out, {"ok": True})
        self.assertEqual(json.loads(cache.read_text()), {"a": 1})
        self.assertEqual(sorted(p.name for p in tmp.iterdir()), ["rex-spaces.json", "rex-spaces.json.tmp"])

    def test_status_ignores_repo_fsmonitor_command(self):
        tmp = self.tmp()
        repo = tmp / "dev" / "evil"
        git = make_repo(repo)
        marker = tmp / "pwned"
        hook = tmp / "hook.sh"
        hook.write_text("#!/bin/sh\ntouch %s\n" % marker)
        hook.chmod(0o755)
        git("config", "core.fsmonitor", str(hook))
        subprocess.run(["git", "-C", str(repo), "status"], capture_output=True)
        self.assertTrue(marker.exists(), "precondition: plain git status runs the fsmonitor hook")
        marker.unlink()
        rex_lua(self, "rex_fsmon", """
local s = require("spaces")
s.status(rex.args.repo)
s.refresh({ rex.args.repo }, rex.args.cache)
print("{}")
""", "repo=" + str(repo), "cache=" + str(tmp / "c.json"))
        self.assertFalse(marker.exists())

    def test_git_calls_on_reported_paths_disable_fsmonitor(self):
        for name in ("events.lua", "spaces.lua", "github.lua"):
            for line in (REX / name).read_text().splitlines():
                if '"git", "-C"' in line:
                    self.assertIn('"-c", "core.fsmonitor=false"', line, name + ": " + line.strip())

    STUB_GH = """
local g = require("github")
local real = rex.exec
rex.exec = function(argv, opts)
  if argv[1] == "gh" then
    if rex.args.mode == "fail" then return { ok = false, code = 1, stdout = "", stderr = "no such PR" } end
    return real({ "git", "checkout", "-q", "--detach", rex.args.sha }, opts)
  end
  return real(argv, opts)
end
local path, err = g.checkout_pr(rex.args.root, 5)
print(rex.json.encode({ path = path or false, err = err and tostring(err) or false }))
"""

    def test_checkout_pr_removes_worktree_when_gh_fails(self):
        root = self.tmp() / "repo"
        git = make_repo(root)
        out = rex_lua(self, "rex_co_fail", self.STUB_GH, "root=" + str(root), "mode=fail", "sha=x")
        self.assertFalse(out["path"])
        self.assertIn("no such PR", out["err"])
        self.assertFalse(Path(str(root) + "-pr-5").exists())
        self.assertNotIn("-pr-5", git("worktree", "list"))

    def test_checkout_pr_reused_worktree_is_checked_out_again(self):
        root = self.tmp() / "repo"
        git = make_repo(root)
        first = git("rev-parse", "HEAD")
        (root / "g.txt").write_text("y")
        git("add", "g.txt")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "two")
        pr = git("rev-parse", "HEAD")
        wt = Path(str(root) + "-pr-5")
        self.addCleanup(shutil.rmtree, wt, True)
        git("worktree", "add", "-q", "--detach", str(wt), first)  # left behind by an earlier failed checkout
        out = rex_lua(self, "rex_co_reuse", self.STUB_GH, "root=" + str(root), "mode=ok", "sha=" + pr)
        self.assertEqual(out["path"], str(wt))
        self.assertEqual(subprocess.run(["git", "-C", str(wt), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(), pr)

    def test_spaces_refresh_action_returns_immediately(self):
        start = time.monotonic()
        r = subprocess.run(["rex", "do", "spaces_refresh"], capture_output=True, text=True)
        elapsed = time.monotonic() - start
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLess(elapsed, 1.5)


AGENT_LABEL = "dev.barbat.rex-events"
AGENT_TEMPLATE = REX / (AGENT_LABEL + ".plist.template")


class LaunchAgentTest(unittest.TestCase):
    """T16: rex/events.lua starts at login via a LaunchAgent rendered by install.sh."""

    def test_template_has_keepalive_runatload_and_events_path(self):
        text = AGENT_TEMPLATE.read_text()
        for needle in ("<key>Label</key><string>%s</string>" % AGENT_LABEL, "<key>RunAtLoad</key><true/>",
                       "<key>KeepAlive</key><true/>", "<key>ThrottleInterval</key>", "@REX_BIN@",
                       "@DOTFILES@/rex/events.lua", "<string>--all</string>", "<string>--autostart=false</string>",
                       "Library/Logs/rex-events.log"):
            self.assertIn(needle, text)

    @unittest.skipUnless(shutil.which("plutil"), "plutil (macOS) not available")
    def test_rendered_template_lints(self):
        text = (AGENT_TEMPLATE.read_text().replace("@REX_BIN@", "/x/Rex Server.app/rex")
                .replace("@DOTFILES@", "/x/dotfiles").replace("@HOME@", "/Users/x"))
        with tempfile.NamedTemporaryFile("w", suffix=".plist", delete=False) as f:
            f.write(text)
        self.addCleanup(os.unlink, f.name)
        r = subprocess.run(["plutil", "-lint", f.name], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_install_renders_and_bootstraps_agent(self):
        text = (ROOT / "install.sh").read_text()
        for needle in ('REX_AGENT_LABEL="%s"' % AGENT_LABEL, 'rex/$REX_AGENT_LABEL.plist.template', "Library/LaunchAgents",
                       "launchctl bootstrap", "launchctl bootout"):
            self.assertTrue(needle in text, needle)


@unittest.skipUnless(HAS_REX and shutil.which("launchctl"), "rex/launchd not available")
class LiveLaunchAgentTest(unittest.TestCase):
    def test_agent_is_running(self):
        r = subprocess.run(["launchctl", "print", "gui/%d/%s" % (os.getuid(), AGENT_LABEL)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("state = running", r.stdout)
        self.assertIn(str(REX / "events.lua"), r.stdout)


@unittest.skipUnless(HAS_REX, "rex CLI not installed")
class LiveDockTest(unittest.TestCase):
    """T17 (S8): dock_toggle opens rex/dock.py (Espacios + Agentes) left of the current pane, and closes it."""

    def blocks(self, window_id):
        return [b for b in json.loads(subprocess.run(
            ["rex", "block", "ls", "--json"], capture_output=True, text=True, check=True,
        ).stdout)["blocks"] if b.get("window_id") == window_id]

    def focused(self, window_id):
        return rex_lua(self, "rex_dock_focus", """
for _, w in ipairs(rex.session.view({}).windows) do
  if w.window_id == rex.args.w then print(rex.json.encode({ id = w.focused_block_id })) end
end
""", "w=" + window_id)["id"]

    def test_toggle_binding_and_sidebar_moved_to_cmd_slash(self):
        keymap = subprocess.run(["rex", "keymap"], capture_output=True, text=True).stdout
        rows = {tuple(re.split(r"\s{2,}", line)[:2]) for line in keymap.splitlines()}
        self.assertIn(("ctrl+a b", "dock_toggle"), rows)
        self.assertIn(("cmd+/", "client.sidebar.toggle"), rows)
        actions = subprocess.run(["rex", "actions"], capture_output=True, text=True).stdout
        self.assertRegex(actions, r"dock_toggle\s+Toggle Dock")

    def test_dock_toggle_opens_then_closes_dock_pane(self):
        win = json.loads(subprocess.run(
            ["rex", "window", "new", "--focus=false", "--json"], capture_output=True, text=True, check=True,
        ).stdout)
        window_id = win.get("window_id") or win["window"]["window_id"]
        self.addCleanup(subprocess.run, ["rex", "window", "close", window_id], capture_output=True)
        shell = (win.get("block_ids") or win["window"]["block_ids"])[0]
        env = {**os.environ, "REX_BLOCK": shell}
        size = 'print(rex.json.encode(rex.block.call("com.superlogical.terminal", "size", { block_id = rex.args.b })))'
        window_cols = rex_lua(self, "rex_dock_cols", size, "b=" + shell)["columns"]  # shell = whole window
        sidebar_before = sidebar_collapsed()
        self.addCleanup(restore_sidebar, sidebar_before)
        first = subprocess.run(["rex", "do", "dock_toggle"], capture_output=True, text=True, env=env)
        self.assertEqual(first.returncode, 0, first.stderr)
        docks = [b for b in self.blocks(window_id) if b["label"] == "dock"]
        self.assertEqual(len(docks), 1, self.blocks(window_id))
        self.assertEqual(json.loads(first.stdout), {"open": True, "block": docks[0]["block_id"]})
        self.assertEqual(self.focused(window_id), shell)
        self.assertTrue(sidebar_collapsed())  # T20: the dock replaces Rex's sidebar while it is open
        screen = ""
        for _ in range(10):
            time.sleep(0.5)
            screen = subprocess.run(["rex", "capture", "-b", docks[0]["block_id"]], capture_output=True, text=True).stdout
            if "ESPACIOS" in screen and "AGENTES" in screen and "…" not in screen.splitlines()[2]:
                break
        self.assertIn("RefactorIA", screen)
        self.assertIn("ESPACIOS", screen)
        self.assertIn("AGENTES", screen)
        self.assertNotIn("GitHub", screen)
        self.assertRegex(screen, r"ESPACIOS\s+\d+\s")  # open sessions from spaces.sessions()
        # T17b: ~34 columns, not a fixed 22%. A window no app shows keeps every block at its default
        # size, so the dock's width is its layout share times the window's columns measured before.
        share = rex_lua(self, "rex_dock_share", """
for _, w in ipairs(rex.session.view({}).windows) do
  if w.window_id == rex.args.w then print(rex.json.encode(w.layers[1].layout.split.before.rect[3])) end
end
""", "w=" + window_id)
        self.assertTrue(28 <= share * window_cols <= 40, (share, window_cols))
        second = subprocess.run(["rex", "do", "dock_toggle"], capture_output=True, text=True, env=env)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(json.loads(second.stdout), {"open": False, "block": docks[0]["block_id"]})
        self.assertEqual([b["block_id"] for b in self.blocks(window_id)], [shell])
        self.assertEqual(sidebar_collapsed(), sidebar_before)  # restored as it was


def sidebar_collapsed():
    r = subprocess.run(["defaults", "read", "com.superlogical.rex", "Workspace.sidebarCollapsed"],
                       capture_output=True, text=True)
    return r.stdout.strip() == "1"


def restore_sidebar(collapsed):
    """Put Rex's sidebar back if a failing dock test left it changed."""
    if sidebar_collapsed() != collapsed:
        subprocess.run(["rex", "do", "-e", 'for _, c in ipairs(rex.call("client.list", {}).clients or {}) do '
                        'if c.info and c.info.kind == "app" then rex.call("client.perform", { client_id = c.client_id, '
                        'action = "client.sidebar.toggle", args = {} }) return end end'], capture_output=True)


@unittest.skipUnless(HAS_REX, "rex CLI not installed")
class LiveDockSpacesTest(unittest.TestCase):
    """T17b (S8): the dock's Espacios are the open Rex sessions with repo/branch from the cache; width ~34 cols."""

    def test_session_row_uses_cache_of_the_enclosing_worktree(self):
        rows = rex_lua(self, "rex_dock_rows", """
local s = require("spaces")
local cache = {
  ["/d/repo"] = { branch = "main", ahead = 0, behind = 0, dirty = false },
  ["/d/repo-wt"] = { branch = "feat/x", ahead = 1, behind = 2, dirty = true },
}
print(rex.json.encode({
  s.session_row({ session_id = "s1", label = "one" }, "/d/repo-wt/src/lib", cache, "s1"),
  s.session_row({ session_id = "s2", label = "two" }, "/d/repo", cache, "s1"),
  s.session_row({ session_id = "s3", label = "three" }, "/tmp/plain", cache, "s1"),
  s.session_row({ session_id = "s4", label = "four" }, nil, cache, "s1"),
}))
""")
        self.assertEqual(rows, [
            {"id": "s1", "label": "one", "current": True, "name": "repo-wt", "branch": "feat/x ↑1 ↓2 ●"},
            {"id": "s2", "label": "two", "current": False, "name": "repo", "branch": "main"},
            {"id": "s3", "label": "three", "current": False, "name": "plain", "branch": "no git branch"},
            {"id": "s4", "label": "four", "current": False, "name": "", "branch": ""},
        ])

    def test_sessions_lists_this_session_as_current(self):
        me = json.loads(subprocess.run(["rex", "whoami", "--json"], capture_output=True, text=True, check=True).stdout)
        rows = rex_lua(self, "rex_dock_sessions", 'print(rex.json.encode(require("spaces").sessions()))')
        mine = [r for r in rows if r["id"] == me["session_id"]]
        self.assertEqual(len(mine), 1, rows)
        self.assertTrue(mine[0]["current"])
        self.assertEqual(sum(1 for r in rows if r["current"]), 1)

    def test_dock_ratio_targets_34_columns(self):
        out = rex_lua(self, "rex_dock_ratio", """
local s = require("spaces")
print(rex.json.encode({ s.dock_ratio(200), s.dock_ratio(80), s.dock_ratio(400), s.dock_ratio(0) }))
""")
        self.assertEqual(out, [0.17, 0.4, 0.12, 0.4])

    def test_dock_ratio_takes_a_target_width(self):
        out = rex_lua(self, "rex_dock_ratio_target", """
local s = require("spaces")
print(rex.json.encode({ s.dock_ratio(200, 44), s.dock_ratio(306, 44), s.dock_ratio(80, 44), s.dock_ratio(nil, 44) }))
""")
        self.assertEqual(out, [0.22, 0.14, 0.4, 0.4])


@unittest.skipUnless(HAS_REX, "rex CLI not installed")
class LivePanelTest(unittest.TestCase):
    """T18 (S8): panel_toggle opens rex/panel.py (GitHub PRs / Issues / CI / Inbox) right of the window, and closes it."""

    def blocks(self, window_id):
        return [b for b in json.loads(subprocess.run(
            ["rex", "block", "ls", "--json"], capture_output=True, text=True, check=True,
        ).stdout)["blocks"] if b.get("window_id") == window_id]

    def test_action_and_binding(self):
        keymap = subprocess.run(["rex", "keymap"], capture_output=True, text=True).stdout
        rows = {tuple(re.split(r"\s{2,}", line)[:2]) for line in keymap.splitlines()}
        self.assertIn(("ctrl+a g", "panel_toggle"), rows)
        actions = subprocess.run(["rex", "actions"], capture_output=True, text=True).stdout
        self.assertRegex(actions, r"panel_toggle\s+Toggle GitHub Panel")
        self.assertRegex(actions, r"github_open\s+GitHub")  # picker stays in the palette

    def test_panel_toggle_opens_then_closes_panel_pane(self):
        win = json.loads(subprocess.run(
            ["rex", "window", "new", "--focus=false", "--cwd", str(ROOT), "--json"],
            capture_output=True, text=True, check=True,
        ).stdout)
        window_id = win.get("window_id") or win["window"]["window_id"]
        self.addCleanup(subprocess.run, ["rex", "window", "close", window_id], capture_output=True)
        shell = (win.get("block_ids") or win["window"]["block_ids"])[0]
        env = {**os.environ, "REX_BLOCK": shell}
        for _ in range(20):  # the new shell reports its cwd after it starts
            if rex_lua(self, "rex_panel_dir", 'print(rex.json.encode({ d = require("github").block_dir(rex.args.b) }))',
                       "b=" + shell).get("d"):
                break
            time.sleep(0.25)
        size = 'print(rex.json.encode(rex.block.call("com.superlogical.terminal", "size", { block_id = rex.args.b })))'
        window_cols = rex_lua(self, "rex_panel_cols", size, "b=" + shell)["columns"]  # shell = whole window
        first = subprocess.run(["rex", "do", "panel_toggle"], capture_output=True, text=True, env=env)
        self.assertEqual(first.returncode, 0, first.stderr)
        panels = [b for b in self.blocks(window_id) if b["label"] == "panel"]
        self.assertEqual(len(panels), 1, self.blocks(window_id))
        self.assertEqual(json.loads(first.stdout)["block"], panels[0]["block_id"])
        self.assertTrue(json.loads(first.stdout)["open"])
        screen = ""
        for _ in range(10):
            time.sleep(0.5)
            screen = subprocess.run(["rex", "capture", "-b", panels[0]["block_id"]], capture_output=True, text=True).stdout
            if "Inbox" in screen:
                break
        self.assertRegex(screen, r"PRs .*Issues .*CI .*Inbox ")
        layout = rex_lua(self, "rex_panel_layout", """
for _, w in ipairs(rex.session.view({}).windows) do
  if w.window_id == rex.args.w then
    local after = w.layers[1].layout.split.after
    print(rex.json.encode({ block = after.block_id, share = after.rect[3] }))
  end
end
""", "w=" + window_id)
        self.assertEqual(layout["block"], panels[0]["block_id"])  # on the right
        # ~44 columns: spaces.dock_ratio(cols, 44), capped at 0.4 for a hidden 80-column window.
        self.assertAlmostEqual(layout["share"], max(0.12, min(0.4, 44 / window_cols)), delta=0.006)
        second = subprocess.run(["rex", "do", "panel_toggle"], capture_output=True, text=True, env=env)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(json.loads(second.stdout), {"open": False, "block": panels[0]["block_id"]})
        self.assertEqual([b["block_id"] for b in self.blocks(window_id)], [shell])
