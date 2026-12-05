"""Pure checks for the Rex GitHub panel (rex/panel.py, T18 in odd/tasks/rex-limits.md): parse, render, keys.

Run: python3 -B -m unittest tests/rex_panel_test.py
No TTY, rex server or gh needed; the live toggle check is LivePanelTest in tests/rex_test.py.
"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "rex"))
import panel  # noqa: E402

# What panel's `rex do -e` snippet prints: github.collect + github.sections + github.items per section,
# each item decorated with the model field it needs (group, assigned, state, unread) (rex/github.lua).
PAYLOAD = {
    "repo": "barbatdev/cortex", "root": "/d/cortex", "errors": {"inbox": None},
    "sections": [
        {"id": "prs", "title": "PRs  3  ●", "subtitle": "Open · needs you first"},
        {"id": "issues", "title": "Issues  3", "subtitle": "Open · assigned to you first"},
        {"id": "ci", "title": "CI  1  ●", "subtitle": "Recent workflow runs · failures counted"},
        {"id": "inbox", "title": "Inbox  2  ●", "subtitle": "Participating · reviews first"},
    ],
    "items": {
        "prs": [
            {"id": "https://github.com/barbatdev/cortex/pull/7", "title": "#7 Review me", "number": 7,
             "group": "requested", "state": "Changes requested",
             "subtitle": "review requested · ana · 2 failing · Changes requested"},
            {"id": "https://github.com/barbatdev/cortex/pull/9", "title": "#9 Mine", "number": 9,
             "group": "yours", "state": "Approved · ready to merge",
             "subtitle": "yours · me · 5/5 · Approved · ready to merge"},
            {"id": "https://github.com/barbatdev/cortex/pull/3", "title": "#3 Someone else", "number": 3,
             "group": "others", "state": "Awaiting review",
             "subtitle": "bob · 1 running · Awaiting review"},
        ],
        "issues": [
            {"id": "https://github.com/barbatdev/cortex/issues/1", "title": "#1 Assigned bug", "assigned": True,
             "subtitle": "assigned · ana · bug, docs"},
            {"id": "https://github.com/barbatdev/cortex/issues/4", "title": "#4 Recent one", "assigned": False,
             "subtitle": "bob"},
            {"id": "https://github.com/barbatdev/cortex/issues/5", "title": "#5 Another", "assigned": False,
             "subtitle": "carl · enhancement"},
        ],
        "ci": [
            {"id": "https://github.com/barbatdev/cortex/actions/runs/2", "title": "Fix build", "state": "fail",
             "subtitle": "Failed · CI · main"},
            {"id": "https://github.com/barbatdev/cortex/actions/runs/1", "title": "Docs", "state": "pending",
             "subtitle": "Running · Pages · docs"},
            {"id": "https://github.com/barbatdev/cortex/actions/runs/0", "title": "Old", "state": "pass",
             "subtitle": "Passed · CI · main"},
        ],
        "inbox": [
            {"id": "https://github.com/barbatdev/cortex/pull/7", "title": "Review me", "unread": True,
             "subtitle": "● review · barbatdev/cortex"},
            {"id": "https://github.com/barbatdev/cortex/issues/5", "title": "Another", "unread": False,
             "subtitle": "comment · barbatdev/cortex"},
        ],
    },
}


def loaded(tab=0, payload=PAYLOAD):
    state = panel.new_state("/d/cortex")
    state["data"] = panel.parse(json.dumps(payload))
    state["tab"], state["loading"] = tab, False
    return state


class ParseTest(unittest.TestCase):
    def test_tabs_take_count_and_attention_dot_from_github_sections(self):
        tabs = loaded()["data"]["tabs"]
        self.assertEqual([(t["id"], t["label"], t["count"], t["dot"]) for t in tabs], [
            ("prs", "PRs", "3", True), ("issues", "Issues", "3", False),
            ("ci", "CI", "1", True), ("inbox", "Inbox", "2", True)])

    def test_empty_lua_tables_are_empty_lists(self):
        payload = {**PAYLOAD, "errors": {}, "items": {"prs": {}, "issues": {}, "ci": {}, "inbox": {}}}
        data = panel.parse(json.dumps(payload))
        self.assertEqual(data["items"]["prs"], [])
        self.assertEqual(data["errors"], {})


class RenderTest(unittest.TestCase):
    def test_header_and_tab_bar(self):
        lines = panel.render(loaded(), 44, 20)
        self.assertEqual(lines[0].rstrip(), " barbatdev/cortex")
        self.assertEqual(lines[1].rstrip(), " PRs 3 ●  Issues 3  CI 1 ●  Inbox 2 ●")

    def test_prs_grouped_requested_yours_others_with_glyph_and_word(self):
        text = "\n".join(l.rstrip() for l in panel.render(loaded(0), 44, 20))
        self.assertIn(" Review requested  1\n▌ #7 Review me\n   ▲ ana · 2 failing · Changes requested\n", text)
        self.assertIn(" Yours  1\n  #9 Mine\n   ✓ me · 5/5 · Approved · ready to merge\n", text)
        self.assertIn(" Others  1\n  #3 Someone else\n   ○ bob · 1 running · Awaiting review\n", text)
        self.assertLess(text.index("Review requested"), text.index("Yours"))
        self.assertLess(text.index("Yours"), text.index("Others"))

    def test_issues_assigned_first_then_recent(self):
        text = "\n".join(l.rstrip() for l in panel.render(loaded(1), 44, 20))
        self.assertIn(" Assigned to you  1\n▌ #1 Assigned bug\n   ana · bug, docs\n", text)
        self.assertIn(" Recent  2\n  #4 Recent one\n   bob\n  #5 Another\n   carl · enhancement\n", text)

    def test_ci_runs_have_glyph_and_status_word(self):
        text = "\n".join(l.rstrip() for l in panel.render(loaded(2), 44, 20))
        self.assertIn("▌ Fix build\n   ✗ Failed · CI · main\n  Docs\n   ◆ Running · Pages · docs\n"
                      "  Old\n   ✓ Passed · CI · main\n", text)

    def test_inbox_keeps_lua_order_and_marks_unread(self):
        text = "\n".join(l.rstrip() for l in panel.render(loaded(3), 44, 20))
        self.assertIn("▌ Review me\n   ● review · barbatdev/cortex\n  Another\n   comment · barbatdev/cortex\n", text)

    def test_attention_dot_only_on_tabs_that_need_you(self):
        payload = json.loads(json.dumps(PAYLOAD))
        payload["sections"][0]["title"] = "PRs  3"
        tabs = panel.render(loaded(0, payload), 44, 10)[1]
        self.assertTrue(tabs.startswith(" PRs 3  Issues 3  CI 1 ●"), tabs)

    def test_loading_shows_ellipsis_and_failure_shows_question_mark_with_error(self):
        state = panel.new_state("/d/cortex")
        lines = panel.render(state, 44, 10)
        self.assertEqual(lines[1].rstrip(), " PRs …  Issues …  CI …  Inbox …")
        self.assertIn("  …", lines)
        state["error"] = "not a git repository: /tmp"
        lines = panel.render(state, 44, 10)
        self.assertEqual(lines[0].rstrip()[-1], "?")
        self.assertEqual(lines[1].rstrip(), " PRs ?  Issues ?  CI ?  Inbox ?")
        self.assertIn("  ? not a git repository: /tmp", [l.rstrip() for l in lines])

    def test_section_error_shows_question_count_and_reason(self):
        payload = json.loads(json.dumps(PAYLOAD))
        payload["sections"][3]["title"] = "Inbox  ?"
        payload["errors"] = {"inbox": "HTTP 401"}
        payload["items"]["inbox"] = {}
        state = loaded(3, payload)
        lines = [l.rstrip() for l in panel.render(state, 44, 10)]
        self.assertTrue(lines[1].endswith("Inbox ?"), lines[1])
        self.assertIn("  ? HTTP 401", lines)

    def test_exact_height_and_width_at_narrow_sizes(self):
        for w, h in ((44, 30), (30, 8), (12, 4)):
            for tab in range(4):
                lines = panel.render(loaded(tab), w, h)
                self.assertEqual(len(lines), h)
                self.assertTrue(all(len(l) <= w for l in lines), (w, lines))

    def test_footer_offers_checkout_only_on_prs(self):
        self.assertIn("w worktree", panel.render(loaded(0), 44, 20)[-1])
        self.assertNotIn("w worktree", panel.render(loaded(1), 44, 20)[-1])


class ReduceTest(unittest.TestCase):
    def test_tabs_switch_with_arrows_and_numbers(self):
        s = loaded()
        s, _ = panel.reduce(s, "right")
        self.assertEqual(s["tab"], 1)
        s, _ = panel.reduce(s, "left")
        s, _ = panel.reduce(s, "left")
        self.assertEqual(s["tab"], 3)
        for key, tab in (("1", 0), ("2", 1), ("3", 2), ("4", 3)):
            s, eff = panel.reduce(s, key)
            self.assertEqual((s["tab"], eff), (tab, None))

    def test_jk_move_within_the_active_tab_and_clamp(self):
        s = loaded()
        for _ in range(5):
            s, _ = panel.reduce(s, "j")
        self.assertEqual(s["cursor"]["prs"], 2)
        s, _ = panel.reduce(s, "k")
        self.assertEqual(s["cursor"], {"prs": 1, "issues": 0, "ci": 0, "inbox": 0})
        s, _ = panel.reduce(s, "up")
        s, _ = panel.reduce(s, "up")
        self.assertEqual(s["cursor"]["prs"], 0)

    def test_enter_opens_the_url_through_github_open_url(self):
        s, _ = panel.reduce(loaded(2), "j")
        _, eff = panel.reduce(s, "enter")
        self.assertEqual(eff[0], "run")
        self.assertEqual(eff[1][:3], ["rex", "do", "-e"])
        self.assertIn('require("github").open_url("https://github.com/barbatdev/cortex/actions/runs/1")', eff[1][3])

    def test_w_checks_out_a_pr_into_a_worktree_only_on_prs(self):
        s, _ = panel.reduce(loaded(0), "j")
        _, eff = panel.reduce(s, "w")
        self.assertIn('require("github").checkout_pr("/d/cortex", 9)', eff[1][3])
        self.assertIn('require("worktrees").open(', eff[1][3])
        self.assertEqual(panel.reduce(loaded(1), "w")[1], None)

    def test_refresh_quit_and_no_data(self):
        self.assertEqual(panel.reduce(loaded(), "r")[1], ("refresh",))
        self.assertEqual(panel.reduce(loaded(), "q")[1], ("quit",))
        empty = panel.new_state("/d/cortex")
        self.assertEqual(panel.reduce(empty, "enter")[1], None)
        self.assertEqual(panel.reduce(empty, "j")[0]["cursor"]["prs"], 0)

    def test_fetch_command_requires_github_with_the_repo_dir(self):
        argv = panel.lua_command("rex", "/d/cortex")
        self.assertEqual(argv[:3], ["rex", "do", "-e"])
        self.assertIn('require("github")', argv[3])
        self.assertIn('.collect("/d/cortex")', argv[3])


if __name__ == "__main__":
    unittest.main()
