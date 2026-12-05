"""Restart regression tests: pip install lupa; python -m unittest tests/rex_events_test.py."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

try:
    from lupa.lua51 import LuaRuntime
except ImportError:
    LuaRuntime = None

ROOT = Path(__file__).resolve().parent.parent


@unittest.skipUnless(LuaRuntime, "lupa (Lua 5.1) not installed")
class EventsRestartTest(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.labels = {"w1": "", "w2": "", "manual": "Sleep · custom"}
        self.cwd = "/work/tabs-repo"
        self.program = "sleep"
        self.failed = set()

    def watcher(self, sid="s1", windows=None):
        assert LuaRuntime is not None
        lua = LuaRuntime(unpack_returned_tuples=True)

        def encode(table):
            def native(value):
                return {k: native(v) for k, v in value.items()} if hasattr(value, "items") else value
            return json.dumps(native(table))

        def execute(args, _opts):
            argv = [args[i] for i in range(1, len(args) + 1)]
            if argv[0] == "mkdir":
                subprocess.run(argv, check=True, capture_output=True)
                return lua.table_from({"code": 0})
            return lua.table_from({"code": 0, "stdout": self.cwd + "\nmain\n"})

        def call(method, args):
            if method == "session.view":
                return lua.table_from({"windows": [
                    {"window_id": wid, "label": self.labels[wid], "focused_block_id": wid,
                     "layers": [{"blocks": [{"block_id": wid, "creator_name": "com.superlogical.terminal"}]}]}
                    for wid in (windows if windows is not None else self.labels)
                ]}, recursive=True)
            if method == "session.set_window_label":
                wid = args["window_id"]
                if wid in self.failed:
                    return None, "rename failed"
                self.labels[wid] = args["label"]
                return lua.table()
            raise AssertionError(method)

        lua.globals()["py_encode"] = encode
        lua.globals()["py_decode"] = lambda text: lua.table_from(json.loads(text), recursive=True)
        lua.globals()["py_exec"] = execute
        lua.globals()["py_call"] = call
        lua.globals()["state_home"] = self.scratch.name
        lua.globals()["sid"] = sid
        lua.globals()["root"] = str(ROOT)
        lua.globals()["get_cwd"] = lambda: self.cwd
        lua.globals()["get_program"] = lambda: self.program
        lua.execute('''
package.path = root .. "/rex/?.lua;" .. package.path
local getenv = os.getenv
os.getenv = function(k) if k == "XDG_STATE_HOME" then return state_home end return getenv(k) end
handlers = {}
timers = {}
package.preload.spaces = function() return { refresh = function() end, refresh_all_batched = function() end } end
rex = {
  session_id = sid,
  json = { encode = function(v) return py_encode(v) end, decode = function(v) return py_decode(v) end },
  exec = function(a, o) return py_exec(a, o) end,
  call = function(m, a) return py_call(m, a) end,
  session = { set_block_label = function() end },
  block = { call = function(_, method)
    if method == "process" then return { foreground = { name = get_program(), cwd = get_cwd() } } end
    return {}
  end },
  on = function(ev, f) handlers[ev] = handlers[ev] or {}; table.insert(handlers[ev], f) end,
  after = function(_, f) table.insert(timers, f); return { cancel = function() end } end,
  every = function() end,
}
dofile(root .. "/rex/events.lua")
''')
        return lua

    def test_restart_updates_context_and_duplicate_suffixes_but_keeps_manual_label(self):
        self.watcher()
        self.assertEqual(self.labels, {"w1": "Sleep · tabs-repo", "w2": "Sleep · tabs-repo · 2", "manual": "Sleep · custom"})
        self.cwd = "/work/other-repo"
        self.watcher()
        self.assertEqual(self.labels, {"w1": "Sleep · other-repo", "w2": "Sleep · other-repo · 2", "manual": "Sleep · custom"})
        self.watcher(windows=["w2", "manual"])
        self.assertEqual(self.labels["w2"], "Sleep · other-repo")
        self.labels["w2"] = "my scratch"
        self.cwd = "/work/third-repo"
        self.watcher(windows=["w2", "manual"])
        self.assertEqual(self.labels["w2"], "my scratch")
        self.assertEqual(self.labels["manual"], "Sleep · custom")

    def test_restarted_watcher_handles_program_change_event(self):
        self.watcher()
        lua = self.watcher()
        self.program = "htop"
        lua.execute('for _, f in ipairs(handlers["terminal.process_changed"]) do f({ session_id = "s1" }, {}) end; timers[#timers]()')
        self.assertEqual(self.labels["w1"], "Htop · tabs-repo")
        self.assertEqual(self.labels["w2"], "Htop · tabs-repo · 2")
        self.assertEqual(self.labels["manual"], "Sleep · custom")

    def test_failed_rename_is_not_recorded_as_success(self):
        self.watcher()
        self.failed = {"w1"}
        self.cwd = "/work/other-repo"
        self.watcher()
        self.assertEqual(self.labels["w1"], "Sleep · tabs-repo")
        self.failed.clear()
        self.watcher()
        self.assertEqual(self.labels["w1"], "Sleep · other-repo")

    def test_sessions_keep_independent_ownership_and_closed_windows_are_forgotten(self):
        self.watcher()
        original = dict(self.labels)
        self.cwd = "/work/other-repo"
        self.watcher(sid="s2")
        self.assertEqual(self.labels, original)
        lua = self.watcher()
        lua.execute('for _, f in ipairs(handlers.window_closed) do f({ session_id = "s1" }, { window_id = "w1" }) end')
        self.cwd = "/work/third-repo"
        self.watcher()
        self.assertEqual(self.labels["w1"], "Sleep · other-repo")
        self.assertEqual(self.labels["w2"], "Sleep · third-repo")

    def test_close_event_updates_remaining_duplicate_without_restart(self):
        lua = self.watcher()
        del self.labels["w1"]
        lua.execute('for _, f in ipairs(handlers.window_closed) do f({ session_id = "s1" }, { window_id = "w1" }) end; timers[#timers]()')
        self.assertEqual(self.labels["w2"], "Sleep · tabs-repo")
        record = json.loads(next(Path(self.scratch.name).rglob("*.json")).read_text())
        self.assertNotIn("w1", record["names"])

    def test_thrown_rename_error_retains_record_for_restart_retry(self):
        lua = self.watcher()
        original = lua.globals()["py_call"]

        def fail(method, args):
            if method == "session.set_window_label":
                raise RuntimeError("transport failure")
            return original(method, args)

        lua.globals()["py_call"] = fail
        self.cwd = "/work/other-repo"
        lua.execute('for _, f in ipairs(handlers["terminal.process_changed"]) do f({ session_id = "s1" }, {}) end; timers[#timers]()')
        record = json.loads(next(Path(self.scratch.name).rglob("*.json")).read_text())
        self.assertEqual(record["names"]["w1"], "Sleep · tabs-repo")
        self.assertEqual(record["names"]["w2"], "Sleep · tabs-repo · 2")
        self.watcher()
        self.assertEqual(self.labels["w1"], "Sleep · other-repo")
        self.assertEqual(self.labels["w2"], "Sleep · other-repo · 2")

    def test_corrupt_state_does_not_take_over_custom_labels(self):
        self.watcher()
        files = list(Path(self.scratch.name).rglob("*.json"))
        self.assertTrue(files, "ownership must be persisted")
        for path in files:
            path.write_text("{broken")
        before = dict(self.labels)
        self.cwd = "/work/other-repo"
        self.watcher()
        self.assertEqual(self.labels, before)
