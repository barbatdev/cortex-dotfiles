"""Pure checks for the Rex dock (rex/dock.py, T17/T20 in odd/tasks/rex-limits.md): parsing, render, keys.

Run: python3 -B -m unittest tests/rex_dock_test.py
No TTY or rex server needed; live checks are LiveDockTest in tests/rex_test.py.
"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "rex"))
import dock  # noqa: E402

# What `rex do -e` prints for spaces.sessions() and agents.list() (rex/spaces.lua, rex/agents.lua).
SPACES_JSON = json.dumps([
    {"id": "session:1", "label": "rex-dotfiles", "current": True, "name": "cortex-dotfiles-rex",
     "branch": "feat/rex-dock ↑1 ●"},
    {"id": "session:2", "label": "infra", "current": False, "name": "infra", "branch": "no git branch"},
    {"id": "session:3", "label": "scratch", "current": False, "name": "", "branch": ""},
])
AGENTS_JSON = json.dumps([
    {"id": "b1", "title": "claude · blocked", "subtitle": "approve?"},
    {"id": "b2", "title": "pi · working", "subtitle": "thinking"},
    {"id": "b3", "title": "gentle-shell · done", "subtitle": "shell"},
    {"id": "b4", "title": "claude · done", "subtitle": "ok"},
    {"id": "b5", "title": "pi · done", "subtitle": "x"},
    {"id": "b6", "title": "pi · idle", "subtitle": "old"},
])


def loaded():
    state = dock.new_state()
    state["data"]["spaces"] = dock.parse_spaces(SPACES_JSON)
    state["data"]["agents"] = dock.parse_agents(AGENTS_JSON)
    return state


class ParseTest(unittest.TestCase):
    def test_spaces_are_open_sessions_in_lua_order(self):
        spaces = dock.parse_spaces(SPACES_JSON)
        self.assertEqual([s["id"] for s in spaces], ["session:1", "session:2", "session:3"])
        self.assertEqual(spaces[0], {"id": "session:1", "label": "rex-dotfiles", "current": True,
                                     "name": "cortex-dotfiles-rex", "branch": "feat/rex-dock ↑1 ●"})
        self.assertFalse(spaces[1]["current"])

    def test_agents_split_app_and_state(self):
        agents = dock.parse_agents(AGENTS_JSON)
        self.assertEqual(agents[0], {"id": "b1", "app": "claude", "state": "blocked", "detail": "approve?"})
        self.assertEqual(agents[2]["app"], "gentle-shell")

    def test_empty_lua_table_is_an_empty_list(self):
        # rex.json.encode({}) prints {} (no agents).
        self.assertEqual(dock.parse_agents("{}"), [])
        self.assertEqual(dock.parse_spaces("{}"), [])

    def test_lua_command_requires_existing_modules_from_rex_dir(self):
        argv = dock.lua_command("rex", "agents")
        self.assertEqual(argv[:3], ["rex", "do", "-e"])
        self.assertIn(json.dumps(dock.REX_DIR), argv[3])
        self.assertIn('require("agents").list()', argv[3])
        self.assertIn('require("spaces").sessions()', dock.lua_command("rex", "spaces")[3])

    def test_fetch_reports_errors_instead_of_raising(self):
        data, err = dock.fetch("/nonexistent/rex", "agents")
        self.assertIsNone(data)
        self.assertTrue(err)


class RenderTest(unittest.TestCase):
    """T20: design/rex-dock/01-split-roles.html (34x60 cells), Espacios 55% / Agents tray 45%."""

    def test_rows_match_the_artboard(self):
        lines = dock.render(loaded(), 34, 60)
        self.assertEqual(len(lines), 60)
        expected = {
            0: " ◆ RefactorIA dock           ⌃a b ",
            1: "",
            2: "▍ ESPACIOS  3              ⌃a⇧s + ",
            3: "",
            4: "▍ rex-dotfiles             ▲ here ",
            5: "▍   feat/rex-dock ↑1 ●",
            6: "▍   ⎇ cortex-dotfiles-rex",
            7: "",
            8: "  infra",
            9: "    no git branch",
            10: "",
            11: "  scratch",
            12: "",
            32: "",
            33: "─" * 34,
            34: "  AGENTES  5                ▲1 ◆1 ",
            35: "",
            36: "   NEEDS YOU",
            37: "  ▲ claude · rex-dotfiles",
            38: "    approve?",
            39: "",
            40: "   RUNNING",
            41: "  ◆ pi · rex-dotfiles",
            42: "    thinking",
            43: "",
            44: "   RECENT",
            45: "  ✓ gentle-shell · rex-dotfiles",
            46: "    shell",
            47: "  ✓ claude · rex-dotfiles",
            48: "    ok",
            49: "  ✓ pi · rex-dotfiles",
            50: "    x",
            51: "",
            58: "",
            59: " ⏎ open  tab section  j/k move  q ",
        }
        self.assertEqual({i: lines[i].rstrip() for i in expected}, {i: t.rstrip() for i, t in expected.items()})

    def test_split_is_55_45_with_the_tray_on_dark_900(self):
        for height in (30, 45, 60):
            rows = dock.render_rows(loaded(), 34, height)
            sep = int(height * 0.55 + 0.5)
            self.assertEqual("".join(t for t, _, _ in rows[sep]["segs"]), "─" * 34)
            self.assertEqual({r["bg"] for r in rows[:sep + 1]} - {"surface", "raised"}, set(), height)
            self.assertEqual({r["bg"] for r in rows[sep + 1:-1]}, {"tray"}, height)
            self.assertEqual(rows[-1]["bg"], "raised")
            self.assertIn("AGENTES", dock.render(loaded(), 34, height)[sep + 1])

    def test_spare_rows_stay_inside_each_section(self):
        # Few sessions: the tray does not move up (fixed 55/45), Espacios pads with surface rows.
        state = loaded()
        state["data"]["spaces"] = state["data"]["spaces"][:1]
        lines = dock.render(state, 34, 60)
        self.assertEqual(lines[34].split()[0], "AGENTES")
        self.assertEqual(lines[8:33], [""] * 25)

    def test_selection_is_violet_bar_on_dark_700_not_a_white_block(self):
        rows = dock.render_rows(loaded(), 34, 60)
        for r in rows[4:7]:
            self.assertEqual(r["bg"], "raised")
            self.assertEqual(r["segs"][0][:2], ("▍", "accent"))
        self.assertEqual(rows[8]["bg"], "surface")
        self.assertFalse(any(r["bg"] == "sel" or any(fg == "sel" for _, fg, _ in r["segs"]) for r in rows))
        self.assertFalse(any("▌" in l for l in dock.render(loaded(), 34, 60)))

    def test_focused_section_has_amber_marker_and_bold_white_title(self):
        rows = dock.render_rows(loaded(), 34, 60)
        self.assertEqual(rows[2]["segs"][0][:2], ("▍", "spark"))
        self.assertIn((" ESPACIOS", "text", True), rows[2]["segs"])
        self.assertIn((" AGENTES", "text2", False), rows[34]["segs"])
        state, _ = dock.reduce(loaded(), "tab")
        lines, rows = dock.render(state, 34, 60), dock.render_rows(state, 34, 60)
        self.assertEqual(lines[2][0], " ")
        self.assertEqual(rows[34]["segs"][0][:2], ("▍", "spark"))
        self.assertEqual(lines[4].rstrip(), "  rex-dotfiles" + " " * 13 + "▲ here")
        self.assertEqual(lines[6], "")  # the worktree line only shows on the selected space
        self.assertEqual(lines[37].rstrip(), "▍ ▲ claude · rex-dotfiles")
        self.assertEqual(rows[37]["bg"], "raised")
        self.assertEqual(rows[38]["bg"], "raised")

    def test_no_agents_is_all_quiet(self):
        state = loaded()
        state["data"]["agents"] = []
        lines = dock.render(state, 34, 60)
        self.assertEqual(lines[4].rstrip(), "▍ rex-dotfiles" + " " * 15 + "here")
        self.assertEqual([l.rstrip() for l in lines[34:42]], [
            "  AGENTES  0            All quiet", "", "   ✓ All quiet", "   Nadie te necesita ni corre.", "",
            "   ⌃a d abrir un agente acá", "", ""])

    def test_every_line_fits_the_width(self):
        state = loaded()
        state["data"]["spaces"][0]["label"] = "a-very-long-repository-name-that-overflows"
        for width in (20, 34):
            lines = dock.render(state, width, 30)
            self.assertTrue(all(len(l) <= width for l in lines), lines)
        self.assertIn("…", dock.render(state, 20, 30)[4])

    def test_loading_and_error(self):
        state = dock.new_state()
        lines = dock.render(state, 34, 20)
        self.assertTrue(lines[2].startswith("▍ ESPACIOS  …"))
        self.assertEqual(lines[4], "  …")
        state["error"]["agents"] = "no server"
        lines = dock.render(state, 34, 20)
        self.assertTrue(lines[12].startswith("  AGENTES  ?"))
        self.assertEqual(lines[14], "  ? no server")

    def test_many_spaces_scroll_to_keep_cursor_and_tray_fixed(self):
        state = loaded()
        state["data"]["spaces"] = [{"id": "s%d" % i, "label": "space-%03d" % i, "current": False,
                                    "name": "r", "branch": "main"} for i in range(300)]
        state["cursor"]["spaces"] = 250
        lines = dock.render(state, 34, 30)
        self.assertEqual(len(lines), 30)
        self.assertIn("▍ space-250", [l.rstrip() for l in lines])
        self.assertTrue(lines[18].startswith("  AGENTES"))
        self.assertIn("   NEEDS YOU", lines)


class KeysTest(unittest.TestCase):
    def test_move_clamps_and_switches_section(self):
        state = loaded()
        state, eff = dock.reduce(state, "k")
        self.assertEqual((state["cursor"]["spaces"], eff), (0, None))
        for _ in range(9):
            state, _ = dock.reduce(state, "j")
        self.assertEqual(state["cursor"]["spaces"], 2)
        state, _ = dock.reduce(state, "up")
        self.assertEqual(state["cursor"]["spaces"], 1)
        state, _ = dock.reduce(state, "tab")
        self.assertEqual(state["focus"], 1)
        state, _ = dock.reduce(state, "down")
        self.assertEqual(state["cursor"]["agents"], 1)
        state, _ = dock.reduce(state, "btab")
        self.assertEqual(state["focus"], 0)
        state, _ = dock.reduce(state, "btab")
        self.assertEqual(state["focus"], 1)

    def test_reduce_does_not_mutate_input(self):
        state = loaded()
        dock.reduce(state, "j")
        self.assertEqual(state["cursor"]["spaces"], 0)

    def test_enter_opens_space_or_jumps_to_agent(self):
        state = loaded()
        state, _ = dock.reduce(state, "j")
        _, eff = dock.reduce(state, "enter")
        self.assertEqual(eff[0], "run")
        self.assertEqual(eff[1][:3], ["rex", "do", "-e"])
        self.assertIn('require("spaces").select("session:2")', eff[1][3])
        state, _ = dock.reduce(state, "tab")
        _, eff = dock.reduce(state, "enter")
        self.assertEqual(eff, ("run", ["rex", "do", "agent_jump", "block=b1"]))

    def test_enter_without_data_refresh_quit(self):
        self.assertEqual(dock.reduce(dock.new_state(), "enter")[1], None)
        self.assertEqual(dock.reduce(dock.new_state(), "r")[1], ("refresh",))
        self.assertEqual(dock.reduce(dock.new_state(), "q")[1], ("quit",))

    def test_clamp_after_list_shrinks(self):
        state = loaded()
        state["cursor"]["spaces"] = 2
        state["data"]["spaces"] = state["data"]["spaces"][:1]
        self.assertEqual(dock.clamp(state)["cursor"]["spaces"], 0)


class ColorTest(unittest.TestCase):
    def test_palette_follows_branding_roles(self):
        self.assertEqual(dock.PALETTE["background"], "#0B0714")
        self.assertEqual(dock.PALETTE["surface"], "#17102A")
        self.assertEqual(dock.PALETTE["brand"], "#7127FF")
        self.assertEqual((dock.PALETTE["blocked"], dock.PALETTE["working"], dock.PALETTE["done"]),
                         ("#FFC857", "#8CC8FF", "#58E6A8"))

    def test_fixed_palette_maps_theme_colors_to_ansi_and_the_rest_to_xterm_256(self):
        # Rex: can_change_color() is false; ANSI 0-15 are rex/themes/refactoria.
        class Fake:
            COLORS = 256
            def start_color(self): pass
            def can_change_color(self): return False
        idx = dock.Colors(Fake()).index
        self.assertEqual({r: idx[r] for r in ("background", "text", "grey", "blocked", "working", "done", "error")},
                         {"background": 0, "text": 15, "grey": 8, "blocked": 3, "working": 4, "done": 2, "error": 1})
        self.assertEqual({r: idx[r] for r in ("surface", "raised", "secondary", "text2", "border", "accent", "spark")},
                         {"surface": 234, "raised": 236, "secondary": 255, "text2": 248, "border": 238,
                          "accent": 141, "spark": 215})

    def test_nearest256_for_surfaces(self):
        self.assertEqual(dock.nearest256("#000000"), 16)
        self.assertEqual(dock.nearest256("#FFFFFF"), 231)
        self.assertIn(dock.nearest256("#17102A"), range(16, 256))


if __name__ == "__main__":
    unittest.main()
