#!/usr/bin/env python3
"""Rex GitHub panel (T18): herdr's toggleable right panel (refactoria-github) as a curses TUI.

Runs in a Rex pane on the right of the window (`panel_toggle`, ctrl+a g) for one repo, the git toplevel
passed as argv[1]. Python 3 stdlib only. All GitHub logic lives in rex/github.lua: one `rex do -e`
runs github.collect + sections + items, every 60 s in a thread (never blocking keys); Python only
lays the rows out. `render` and `reduce` are pure so tests run without a TTY. Colors and painting
are rex/dock.py's.

Design (design/herdr-github-panel/02-rich-tabs.html, docs/refactoria-branding.md) adapted to cells:
repo header, four count tabs PRs / Issues / CI / Inbox with the amber attention dot, the active tab bold
and underlined; PRs grouped review requested / yours / others and issues assigned / recent with
counts; every state is glyph + word (▲ Changes requested, ✓ Approved, ✗ Failed, ◆ Running); grey
meta on the surface; the cursor row is the selection (white background, #0B0714 text).

Keys: j/k or arrows move, ←/→ or 1-4 switch tab, enter opens in the browser, w checks a PR out into
a worktree tab, r refreshes, q quits.
"""
import json
import os
import queue
import subprocess
import sys
import threading

import dock
from dock import fit, row, spread, window

REX_DIR = os.path.dirname(os.path.abspath(__file__))
TABS = ("prs", "issues", "ci", "inbox")
INTERVAL = 60
TIMEOUT = 120  # collect runs five gh calls of up to 20 s each

PRELUDE = 'package.path = %s .. "/?.lua;" .. package.path\n'
# github.items per section plus the model field each row needs to be grouped or marked.
COLLECT = '''local g = require("github")
local m = g.collect(%s)
local fields = { prs = m.prs, issues = m.issues, ci = m.runs, inbox = m.inbox }
local out = { repo = m.repo, root = m.root, errors = m.errors, sections = g.sections(m), items = {} }
for _, s in ipairs({ "prs", "issues", "ci", "inbox" }) do
  local items = g.items(m, s)
  for i, it in ipairs(items) do
    local f = fields[s][i]
    if s == "prs" then it.number, it.group, it.state = f.number, f.group, f.state
    elseif s == "issues" then it.assigned = f.assigned == true
    elseif s == "ci" then it.state = f.state
    else it.unread = f.unread end
  end
  out.items[s] = items
end
print(rex.json.encode(out))'''

GROUPS = {"prs": (("requested", "Review requested"), ("yours", "Yours"), ("others", "Others")),
          "issues": ((True, "Assigned to you"), (False, "Recent"))}
# State as glyph + tone; the word itself is already in the Lua subtitle.
PR_GLYPH = {"Changes requested": ("▲", "blocked"), "Merge conflict": ("▲", "blocked"),
            "Approved · ready to merge": ("✓", "done"), "Approved": ("✓", "done"),
            "Awaiting review": ("○", "grey"), "Draft": ("◌", "grey")}
RUN_GLYPH = {"pass": ("✓", "done"), "fail": ("✗", "error"), "pending": ("◆", "working"), "skip": ("○", "grey")}
SEP = " · "


def lua_str(text):
    return json.dumps(text, ensure_ascii=False)


# ---------------------------------------------------------------- data (pure parsing)

def lua_command(rex, repo_dir):
    return [rex, "do", "-e", PRELUDE % lua_str(REX_DIR) + COLLECT % lua_str(repo_dir)]


def parse(text):
    """The snippet's JSON as {repo, root, tabs: [{id, label, count, dot}], items: {id: [...]}, errors}."""
    raw = json.loads(text)
    tabs = []
    for s in dock.as_list(raw.get("sections")):
        parts = s["title"].split("  ")  # github.sections: "PRs  3  ●"
        tabs.append({"id": s["id"], "label": parts[0], "count": parts[1] if len(parts) > 1 else "?",
                     "dot": "●" in parts[2:]})
    items = raw.get("items") or {}
    errors = raw.get("errors")
    return {"repo": raw.get("repo", ""), "root": raw.get("root", ""), "tabs": tabs,
            "items": {t: dock.as_list(items.get(t)) for t in TABS},
            "errors": {k: v for k, v in errors.items() if v} if isinstance(errors, dict) else {}}


def fetch(rex, repo_dir):
    """(data, None) or (None, error) — never raises, bounded by TIMEOUT."""
    try:
        r = subprocess.run(lua_command(rex, repo_dir), capture_output=True, text=True, timeout=TIMEOUT)
        if r.returncode != 0:
            return None, (r.stderr.strip().splitlines() or ["rex do failed"])[-1]
        return parse(r.stdout), None
    except subprocess.TimeoutExpired:
        return None, "timed out"
    except Exception as e:  # bad JSON, missing rex
        return None, str(e) or type(e).__name__


# ---------------------------------------------------------------- state and keys (pure)

def new_state(repo_dir):
    return {"dir": repo_dir, "tab": 0, "cursor": {t: 0 for t in TABS}, "data": None, "error": None,
            "loading": True}


def grouped(tab, items):
    """[(group label or None, items)] in display order."""
    if tab not in GROUPS:
        return [(None, items)] if items else []
    of = (lambda i: i.get("group")) if tab == "prs" else (lambda i: bool(i.get("assigned")))
    out = []
    for value, label in GROUPS[tab]:
        members = [i for i in items if of(i) == value]
        if members:
            out.append((label, members))
    return out


def ordered(state, tab):
    items = (state["data"] or {}).get("items", {}).get(tab, [])
    return [i for _, members in grouped(tab, items) for i in members]


def run(code):
    return ["rex", "do", "-e", PRELUDE % lua_str(REX_DIR) + code]


def reduce(state, key):
    """(new state, effect) for a key name; effect is None, ("run", argv), ("refresh",) or ("quit",)."""
    s = {**state, "cursor": dict(state["cursor"])}
    tab = TABS[s["tab"]]
    items = ordered(s, tab)
    if key in ("j", "down", "k", "up"):
        if items:
            step = 1 if key in ("j", "down") else -1
            s["cursor"][tab] = max(0, min(len(items) - 1, s["cursor"][tab] + step))
        return s, None
    if key in ("left", "right"):
        s["tab"] = (s["tab"] + (1 if key == "right" else -1)) % len(TABS)
        return s, None
    if key in ("1", "2", "3", "4"):
        s["tab"] = int(key) - 1
        return s, None
    if key in ("enter", "w") and items:
        item = items[min(s["cursor"][tab], len(items) - 1)]
        if key == "enter":
            return s, ("run", run('assert(require("github").open_url(%s))' % lua_str(item["id"])))
        if tab == "prs":
            return s, ("run", run(
                'local p = assert(require("github").checkout_pr(%s, %d))\n'
                'local _, e = require("worktrees").open(p)\nif e then error(e, 0) end'
                % (lua_str(s["data"]["root"]), item["number"])))
        return s, None
    if key == "r":
        return s, ("refresh",)
    if key == "q":
        return s, ("quit",)
    return s, None


def clamp(state):
    for tab in TABS:
        n = len(ordered(state, tab))
        state["cursor"][tab] = max(0, min(state["cursor"][tab], n - 1))
    return state


# ---------------------------------------------------------------- render (pure)

def tab_bar(state, width):
    data = state["data"]
    segs = [(" ", "text", False)]
    for n, tab in enumerate(TABS):
        if data and n < len(data["tabs"]):
            t = data["tabs"][n]
            label, count, dot = t["label"], t["count"], t["dot"]
        else:
            label = ("PRs", "Issues", "CI", "Inbox")[n]
            count, dot = ("?" if state["error"] else "…"), False
        active = n == state["tab"]
        if n:
            segs.append(("  ", "text", False))
        segs.append((label + " " + count, "text" if active else "grey", "underline" if active else False))
        if dot:
            segs.append((" ●", "spark", False))
    return row("surface", *segs)


def item_lines(tab, item, sel, width):
    on = lambda role: "sel" if sel else role
    bar = ("▌" if sel else " ", on("brand"), False)
    bold = tab != "inbox" or item.get("unread")
    line1 = [bar, (" " + fit(item["title"], width - 2), on("text"), bool(bold))]
    parts = item.get("subtitle", "").split(SEP)
    glyph, tone = None, "grey"
    if tab == "prs":
        if item.get("group") in ("requested", "yours"):
            parts = parts[1:]  # the group header already says it
        glyph, tone = PR_GLYPH.get(item.get("state"), ("·", "grey"))
    elif tab == "issues" and item.get("assigned"):
        parts = parts[1:]
    elif tab == "ci":
        glyph, tone = RUN_GLYPH.get(item.get("state"), ("·", "grey"))
    elif tab == "inbox" and item.get("unread"):
        tone = "spark"
    rest = SEP.join(parts)
    if tab == "inbox" and rest.startswith("● "):
        glyph, rest = "●", rest[2:]
    line2 = [("   ", "text", False)]
    if glyph:
        line2.append((glyph + " ", on(tone), False))
    used = 3 + (2 if glyph else 0)
    line2.append((fit(rest, max(0, width - used)), on("grey"), False))
    bg = "sel" if sel else "surface"
    return [row(bg, *line1), row(bg, *line2)]


def list_blocks(state, width):
    tab = TABS[state["tab"]]
    blocks, index = [], 0
    for label, members in grouped(tab, state["data"]["items"][tab]):
        if label:
            fg = "blocked" if label == "Review requested" else "grey"
            blocks.append(([row("surface", (fit(" %s  %d" % (label, len(members)), width), fg, True))], None))
        for item in members:
            blocks.append((item_lines(tab, item, index == state["cursor"][tab], width), index))
            index += 1
    return blocks


def render_rows(state, width, height):
    """The whole panel as rows (see dock.row()); exactly height rows of at most width cells."""
    width = max(width, 8)
    data, tab = state["data"], TABS[state["tab"]]
    name = data["repo"] if data and data["repo"] else os.path.basename(state["dir"].rstrip("/")) or state["dir"]
    mark, mark_fg = ("?", "error") if state["error"] else ("…", "grey") if state["loading"] else ("", "grey")
    left, right = spread(" " + name, mark, width)
    head = row("surface", (left, "text", True), (right, mark_fg, False))
    keys = " ⏎ open · w worktree · ←→ · r · q" if tab == "prs" else " ⏎ open · ←→ tabs · r · q"
    footer = row("tray", (fit(keys, width), "grey", False))
    room = max(0, height - 3)
    if data is None:
        body = [row("surface", (fit("  ? " + state["error"], width), "error", False))] if state["error"] \
            else [row("surface", ("  …", "grey", False))]
    elif not data["items"][tab]:
        err = data["errors"].get(tab)
        body = [row("surface", (fit("  ? " + err, width), "error", False))] if err \
            else [row("surface", ("  Nothing here.", "grey", False))]
    else:
        body = window(list_blocks(state, width), state["cursor"][tab], room)
    body = body[:room] + [row("surface", ("", "text", False))] * (room - len(body[:room]))
    return ([head, tab_bar(state, width)] + body + [footer])[:height]


def render(state, width, height):
    """Plain text of render_rows, one string per line, truncated to width."""
    return ["".join(t for t, _, _ in r["segs"])[:width] for r in render_rows(state, width, height)]


# ---------------------------------------------------------------- curses shell

def worker(rex, repo_dir, results, wake, stop):
    while not stop.is_set():
        results.put(("loading",))
        results.put(("done",) + fetch(rex, repo_dir))
        wake.wait(INTERVAL)
        wake.clear()


KEYS = {"j": "j", "k": "k", "r": "r", "q": "q", "w": "w", "1": "1", "2": "2", "3": "3", "4": "4",
        "h": "left", "l": "right", "\n": "enter", "\r": "enter"}


def main(scr, repo_dir):
    import curses
    curses.curs_set(0)
    scr.timeout(200)
    scr.keypad(True)
    colors = dock.Colors(curses)
    special = {curses.KEY_DOWN: "down", curses.KEY_UP: "up", curses.KEY_LEFT: "left",
               curses.KEY_RIGHT: "right", curses.KEY_ENTER: "enter"}
    rex = os.environ.get("REX_BIN") or "rex"
    results, stop, wake = queue.Queue(), threading.Event(), threading.Event()
    threading.Thread(target=worker, args=(rex, repo_dir, results, wake, stop), daemon=True).start()
    state = new_state(repo_dir)
    while True:
        while not results.empty():
            msg = results.get()
            if msg[0] == "loading":
                state["loading"] = True
                continue
            _, data, err = msg
            if data is not None:
                state["data"] = data
            state["error"], state["loading"] = err, False
            clamp(state)
        dock.draw(scr, curses, colors, lambda w, h: render_rows(state, w, h))
        ch = scr.getch()
        if ch == -1:
            continue
        key = special.get(ch) or (KEYS.get(chr(ch)) if 0 <= ch < 256 else None)
        if not key:
            continue
        state, effect = reduce(state, key)
        if not effect:
            continue
        if effect[0] == "quit":
            stop.set()
            return
        if effect[0] == "refresh":
            wake.set()
        elif effect[0] == "run":
            subprocess.Popen([rex] + effect[1][1:], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)


if __name__ == "__main__":
    import curses
    import locale
    locale.setlocale(locale.LC_ALL, "")
    os.environ.setdefault("ESCDELAY", "25")
    curses.wrapper(main, sys.argv[1] if len(sys.argv) > 1 else os.getcwd())
