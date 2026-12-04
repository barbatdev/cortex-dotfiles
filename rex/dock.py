#!/usr/bin/env python3
"""Rex dock (T17): a herdr-like left sidebar with Espacios (open Rex sessions, T17b) and Agentes.

Runs in a narrow Rex pane (`dock_toggle`, ctrl+a b). Python 3 stdlib only (curses). The data comes
from the existing Lua modules through `rex do -e` (rex/spaces.lua, rex/agents.lua);
nothing is recomputed here. `render` and `reduce` are pure so tests run without a TTY.

Herdr's layout (herdr/desktop/layouts/refactoria.json) puts brand / spaces / agents in the fixed left
sidebar; GitHub lives in the toggleable right panel, so it is not here (ctrl+a g keeps its picker).
Design (design/herdr-spaces/04-split-roles.html, herdr-desktop-ux/04-sessions-v2.html,
docs/refactoria-branding.md) adapted to cells: brand line and Spaces on the surface (#17102A), Agents
as the darker tray (#0B0714); bold sentence-case headers with a
count or a live summary in words; agent state is always glyph + word; worktrees under their checkout
with #4A3D66 connectors; grey meta (#8F839D) only on surfaces; the cursor row is the selection
(white background, #0B0714 text); the focused section is marked with the amber spark (#FFB547).

Keys: j/k or arrows move, tab/shift-tab switch section, enter acts, r refreshes, q quits.
"""
import json
import os
import queue
import subprocess
import threading

REX_DIR = os.path.dirname(os.path.abspath(__file__))
SECTIONS = ("spaces", "agents")
TITLES = {"spaces": "Espacios", "agents": "Agentes"}
INTERVAL = {"spaces": 15, "agents": 2}
TIMEOUT = {"spaces": 10, "agents": 10}

# RefactorIA roles (docs/refactoria-branding.md, herdr/desktop/themes/refactoria.json).
PALETTE = {
    "background": "#0B0714", "surface": "#17102A", "raised": "#2C2144", "text": "#FFFFFF",
    "secondary": "#EBEBEB", "grey": "#8F839D", "accent": "#A477FF", "brand": "#7127FF",
    "spark": "#FFB547", "connector": "#4A3D66", "blocked": "#FFC857", "working": "#8CC8FF",
    "done": "#58E6A8", "error": "#FF6B8A", "sel": "#FFFFFF",
}
# The same roles in the terminal's ANSI palette (Rex's refactoria theme) when colors are fixed.
ANSI = {"background": 0, "text": 15, "secondary": 7, "grey": 8, "accent": 5, "brand": 5, "spark": 11,
        "connector": 8, "blocked": 3, "working": 4, "done": 2, "error": 1, "sel": 15}

# Agent state: glyph + word, never color alone (04-sessions-v2).
STATE = {"blocked": ("▲", "Needs you"), "working": ("◆", "Working"), "done": ("✓", "Done"),
         "idle": ("○", "Idle")}
GROUPS = (("blocked", "Needs you"), ("working", "Running"), ("done", "Recent"))
RECENT = 3

PRELUDE = 'package.path = %s .. "/?.lua;" .. package.path\n'
LUA = {
    "spaces": 'print(rex.json.encode(require("spaces").sessions()))',
    "agents": 'print(rex.json.encode(require("agents").list()))',
}


# ---------------------------------------------------------------- data (pure parsing)

def as_list(value):
    """rex.json encodes an empty Lua table as {}; treat it as an empty list."""
    return value if isinstance(value, list) else []


def parse_spaces(text):
    """spaces.sessions() rows: open Rex sessions with repo/worktree name and branch line (T17b)."""
    return [{"id": i["id"], "label": i.get("label", ""), "current": bool(i.get("current")),
             "name": i.get("name", ""), "branch": i.get("branch", "")} for i in as_list(json.loads(text))]


def parse_agents(text):
    """agents.list() items ("app · state" titles, most urgent first) as {id, app, state, detail}."""
    out = []
    for i in as_list(json.loads(text)):
        app, _, state = i.get("title", "").rpartition(" · ")
        out.append({"id": i["id"], "app": app or "?", "state": state, "detail": i.get("subtitle", "")})
    return out


PARSE = {"spaces": parse_spaces, "agents": parse_agents}


def lua_command(rex, section):
    return [rex, "do", "-e", PRELUDE % json.dumps(REX_DIR) + LUA[section]]


def fetch(rex, section):
    """(data, None) or (None, error) — never raises, bounded by TIMEOUT."""
    try:
        r = subprocess.run(lua_command(rex, section), capture_output=True, text=True,
                           timeout=TIMEOUT[section])
        if r.returncode != 0:
            return None, (r.stderr.strip().splitlines() or ["rex do failed"])[-1]
        return PARSE[section](r.stdout), None
    except subprocess.TimeoutExpired:
        return None, "timed out"
    except Exception as e:  # bad JSON, missing rex
        return None, str(e) or type(e).__name__


# ---------------------------------------------------------------- state and keys (pure)

def new_state():
    return {"focus": 0, "cursor": {s: 0 for s in SECTIONS}, "data": {s: None for s in SECTIONS},
            "error": {s: None for s in SECTIONS}}


def agent_order(agents):
    """Agents as displayed: Needs you, Running, then the most recent done/idle ones."""
    by = {g: [] for g, _ in GROUPS}
    for a in agents or []:
        by["blocked" if a["state"] == "blocked" else "working" if a["state"] == "working" else "done"].append(a)
    by["done"] = by["done"][:RECENT]
    return [(g, label, by[g]) for g, label in GROUPS if by[g]]


def selectable(state, section):
    data = state["data"][section]
    if section == "spaces":
        return data or []
    return [a for _, _, items in agent_order(data) for a in items]


def action(section, item):
    """The argv Enter runs for an item."""
    if section == "spaces":  # spaces.select: show the session in the connected app
        return ["rex", "do", "-e", PRELUDE % json.dumps(REX_DIR) + 'require("spaces").select(%s)' % json.dumps(item["id"])]
    return ["rex", "do", "agent_jump", "block=" + item["id"]]


def reduce(state, key):
    """(new state, effect) for a key name; effect is None, ("run", argv), ("refresh",) or ("quit",)."""
    s = {**state, "cursor": dict(state["cursor"])}
    section = SECTIONS[s["focus"]]
    items = selectable(s, section)
    if key in ("j", "down", "k", "up"):
        if items:
            step = 1 if key in ("j", "down") else -1
            s["cursor"][section] = max(0, min(len(items) - 1, s["cursor"][section] + step))
        return s, None
    if key in ("tab", "btab"):
        s["focus"] = (s["focus"] + (1 if key == "tab" else -1)) % len(SECTIONS)
        return s, None
    if key == "enter":
        if not items:
            return s, None
        return s, ("run", action(section, items[min(s["cursor"][section], len(items) - 1)]))
    if key == "r":
        return s, ("refresh",)
    if key == "q":
        return s, ("quit",)
    return s, None


def clamp(state):
    """Keep cursors inside lists that changed size after a refresh."""
    for section in SECTIONS:
        n = len(selectable(state, section))
        state["cursor"][section] = max(0, min(state["cursor"][section], n - 1))
    return state


# ---------------------------------------------------------------- render (pure)

def fit(text, width):
    return text if len(text) <= width else text[:max(0, width - 1)] + "…"


def row(bg, *segs):
    """One screen line: a background role and (text, fg role, bold) segments."""
    return {"bg": bg, "segs": [(t, fg, b) for t, fg, b in segs]}


def spread(left, right, width):
    """left text, padding and right text in width (left truncated first)."""
    if not right:
        return fit(left, width), ""
    room = width - len(right) - 1
    if room < 4:
        return fit(left, width), ""
    left = fit(left, room)
    return left + " " * (width - len(left) - len(right)), right


def header(state, section, bg, right, right_fg, width):
    focused = SECTIONS[state["focus"]] == section
    left, right = spread(" " + TITLES[section], right, width - 1)
    return row(bg, ("▍" if focused else " ", "spark", False), (left, "text", True), (right, right_fg, False))


def status_word(state, section, count):
    if state["error"][section] and state["data"][section] is None:
        return "?", "error"
    if state["data"][section] is None:
        return "…", "grey"
    return count, "grey"


def body_status(state, section, bg, width):
    """Loading / error line under a header, or [] when data is shown."""
    err = state["error"][section]
    if state["data"][section] is None:
        if err:
            return [row(bg, (fit("  ? " + err, width), "error", False))]
        return [row(bg, ("  …", "grey", False))]
    return []


def space_lines(state, width):
    """[(lines, index)]: one block per open session: label (current one marked "here"), then its
    repo/worktree name when it differs from the label, then its branch ↑↓● line (01-quiet-list)."""
    out, focused = [], SECTIONS[state["focus"]] == "spaces"
    for i, s in enumerate(state["data"]["spaces"] or []):
        sel = focused and i == state["cursor"]["spaces"]
        on = lambda role: "sel" if sel else role
        bar = ("▌" if sel else " ", on("brand"), False)
        left, right = spread(s["label"], "here" if s["current"] else "", width - 2)
        lines = [[bar, (" ", "text", False), (left, on("text"), True), (right, on("accent"), False)]]
        if s["name"] and s["name"] != s["label"]:
            lines.append([(" ", "text", False), (" " + fit(s["name"], width - 2), on("secondary"), False)])
        if s["branch"]:
            lines.append([(" ", "text", False), (" " + fit(s["branch"], width - 2), on("grey"), False)])
        bg = "sel" if sel else "surface"
        out.append(([row(bg, *l) for l in lines], i))
    return out


def agent_lines(state, width):
    """[(lines, index)]: Needs you / Running / Recent groups with their count, then two lines per
    agent: state glyph + program + state word, then its message (04-sessions-v2)."""
    out, focused, index = [], SECTIONS[state["focus"]] == "agents", 0
    for group, label, items in agent_order(state["data"]["agents"]):
        word_fg = group if group in ("blocked", "working") else "grey"
        out.append(([row("tray", (" ", "text", False), (fit("%s  %d" % (label, len(items)), width - 1), word_fg, True))], None))
        for a in items:
            sel = focused and index == state["cursor"]["agents"]
            on = lambda role: "sel" if sel else role
            tone = a["state"] if a["state"] in ("blocked", "working", "done") else "grey"
            glyph, word = STATE.get(a["state"], ("·", a["state"] or "?"))
            left, right = spread(a["app"], word, width - 4)
            line1 = row("sel" if sel else "tray", ("▌" if sel else " ", on("brand"), False),
                        (" " + glyph + " ", on(tone), False), (left, on("text"), True), (right, on(tone), False))
            line2 = row("sel" if sel else "tray", ("    " + fit(a["detail"], width - 4), on("grey"), False))
            out.append(([line1, line2], index))
            index += 1
    return out


def agents_summary(agents):
    if agents is None:
        return None
    n = {k: sum(1 for a in agents if a["state"] == k) for k in ("blocked", "working")}
    words = []
    if n["blocked"]:
        words.append("%d needs you" % n["blocked"])
    if n["working"]:
        words.append("%d running" % n["working"])
    return " · ".join(words) or "All quiet"


def window(blocks, cursor, height):
    """Flatten [(lines, index)] to at most height lines keeping the cursor's block visible."""
    flat, sel_start, sel_end = [], 0, 0
    for lines, index in blocks:
        if index == cursor:
            sel_start, sel_end = len(flat), len(flat) + len(lines)
        flat.extend(lines)
    if len(flat) <= height:
        return flat
    top = sel_start - (height - (sel_end - sel_start)) // 2  # selection centered
    top = max(0, min(top, len(flat) - height))
    return flat[top:top + height]


def render_rows(state, width, height):
    """The whole dock as rows (see row()); exactly height rows of at most width cells."""
    width = max(width, 8)
    spaces = state["data"]["spaces"]
    agents = state["data"]["agents"]

    brand = [row("surface", (" ", "text", False), ("Refactor", "text", True), ("IA", "accent", True))]
    footer = [row("tray", (fit(" ⏎ open · tab · r · q", width), "grey", False))]

    summary, fg = status_word(state, "agents", agents_summary(agents))
    if agents is not None and agents_summary(agents) != "All quiet":
        fg = "blocked" if any(a["state"] == "blocked" for a in agents) else "working"
    ag_head = header(state, "agents", "tray", summary, fg, width)
    ag_body = body_status(state, "agents", "tray", width)
    if not ag_body:
        ag_body = agent_lines(state, width)
        if not ag_body:
            ag_body = [([row("tray", (fit("  Nothing needs you.", width), "grey", False))], None)]
    count, fg = status_word(state, "spaces", str(len(spaces or [])))
    sp_head = header(state, "spaces", "surface", count, fg, width)
    sp_body = body_status(state, "spaces", "surface", width)

    fixed = len(brand) + len(footer) + 2  # + both headers
    rest = max(0, height - fixed)
    if isinstance(ag_body[0], dict):
        ag_rows = ag_body[:rest]
    else:
        natural = sum(len(lines) for lines, _ in ag_body)
        ag_rows = window(ag_body, state["cursor"]["agents"], min(natural, max(rest // 2, rest - 7)))
    sp_room = max(0, rest - len(ag_rows))
    sp_rows = sp_body[:sp_room] if sp_body else window(space_lines(state, width), state["cursor"]["spaces"], sp_room)
    sp_rows += [row("surface", ("", "text", False))] * (sp_room - len(sp_rows))

    rows = brand + [sp_head] + sp_rows + [ag_head] + ag_rows + footer
    return rows[:height]


def render(state, width, height):
    """Plain text of render_rows, one string per line, truncated to width."""
    return ["".join(t for t, _, _ in r["segs"])[:width] for r in render_rows(state, width, height)]


# ---------------------------------------------------------------- curses shell

def hex_rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def nearest256(h):
    """Nearest xterm-256 cube/grey index (16-255) for surfaces the ANSI 16 lack."""
    r, g, b = hex_rgb(h)
    levels = [0, 95, 135, 175, 215, 255]
    best, dist = 16, None
    for i in range(16, 256):
        if i < 232:
            n = i - 16
            c = (levels[n // 36], levels[(n // 6) % 6], levels[n % 6])
        else:
            v = 8 + 10 * (i - 232)
            c = (v, v, v)
        d = (c[0] - r) ** 2 + (c[1] - g) ** 2 + (c[2] - b) ** 2
        if dist is None or d < dist:
            best, dist = i, d
    return best


class Colors:
    def __init__(self, curses):
        self.curses, self.pairs = curses, {}
        curses.start_color()
        self.custom = curses.can_change_color() and curses.COLORS >= 256
        self.index = {}
        for n, (role, h) in enumerate(PALETTE.items()):
            if self.custom:
                idx = 16 + n
                curses.init_color(idx, *(c * 1000 // 255 for c in hex_rgb(h)))
                self.index[role] = idx
            elif role in ANSI:
                self.index[role] = ANSI[role]
            else:
                self.index[role] = nearest256(h) if curses.COLORS >= 256 else 0
        self.bg = {"surface": self.index["surface"], "tray": self.index["background"], "sel": self.index["sel"]}

    def attr(self, fg, bg, bold):
        fg_idx = self.index["background"] if fg == "sel" else self.index[fg]
        key = (fg_idx, self.bg[bg])
        if key not in self.pairs:
            n = len(self.pairs) + 1
            self.curses.init_pair(n, *key)
            self.pairs[key] = n
        style = self.curses.A_BOLD if bold else 0
        if bold == "underline":  # rex/panel.py's active tab
            style |= self.curses.A_UNDERLINE
        return self.curses.color_pair(self.pairs[key]) | style


def draw(scr, curses, colors, rows):
    """Paint rows(width, height) (see row()); also used by rex/panel.py."""
    h, w = scr.getmaxyx()
    for y, r in enumerate(rows(w, h)):
        x = 0
        for text, fg, bold in r["segs"]:
            text = text[:max(0, w - x)]
            if text:
                try:
                    scr.addstr(y, x, text, colors.attr(fg, r["bg"], bold))
                except curses.error:  # writing the last cell
                    pass
                x += len(text)
        if x < w:
            try:
                scr.addstr(y, x, " " * (w - x), colors.attr("text", r["bg"], False))
            except curses.error:
                pass
    scr.refresh()


def worker(rex, section, results, wake, stop):
    while not stop.is_set():
        results.put((section,) + fetch(rex, section))
        wake[section].wait(INTERVAL[section])
        wake[section].clear()


KEYS = {"j": "j", "k": "k", "r": "r", "q": "q", "\t": "tab", "\n": "enter", "\r": "enter"}


def main(scr):
    import curses
    curses.curs_set(0)
    scr.timeout(200)
    scr.keypad(True)
    colors = Colors(curses)
    special = {curses.KEY_DOWN: "down", curses.KEY_UP: "up", curses.KEY_BTAB: "btab", curses.KEY_ENTER: "enter"}
    rex = os.environ.get("REX_BIN") or "rex"
    results, stop = queue.Queue(), threading.Event()
    wake = {s: threading.Event() for s in SECTIONS}
    for s in SECTIONS:
        threading.Thread(target=worker, args=(rex, s, results, wake, stop), daemon=True).start()
    state = new_state()
    while True:
        while not results.empty():
            section, data, err = results.get()
            if data is not None:
                state["data"][section] = data
            state["error"][section] = err
            clamp(state)
        draw(scr, curses, colors, lambda w, h: render_rows(state, w, h))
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
            for e in wake.values():
                e.set()
        elif effect[0] == "run":
            argv = effect[1]
            if argv[0] == "rex":
                argv = [rex] + argv[1:]
            subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)
            for e in wake.values():
                e.set()


if __name__ == "__main__":
    import curses
    import locale
    locale.setlocale(locale.LC_ALL, "")
    os.environ.setdefault("ESCDELAY", "25")
    curses.wrapper(main)
