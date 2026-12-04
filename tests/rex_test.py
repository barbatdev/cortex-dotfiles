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
            if items and items[0]["id"] == block_id:
                break
        self.assertEqual(items[0]["id"], block_id)
        self.assertEqual(items[0]["title"], "claude \u00b7 blocked")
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


if __name__ == "__main__":
    unittest.main()
