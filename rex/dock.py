#!/usr/bin/env python3
"""Rex dock (T17): a herdr-like left sidebar with Espacios (open Rex sessions, T17b) and Agentes.

Runs in a narrow Rex pane (`dock_toggle`, ctrl+a b). Python 3 stdlib only (curses). The data comes
from the existing Lua modules through `rex do -e` (rex/spaces.lua, rex/agents.lua);
nothing is recomputed here. `render` and `reduce` are pure so tests run without a TTY.

Herdr's layout (herdr/desktop/layouts/refactoria.json) puts brand / spaces / agents in the fixed left
sidebar; GitHub lives in the toggleable right panel, so it is not here (ctrl+a g keeps its picker).
Design (T20): design/rex-dock/01-split-roles.html, cell by cell. Brand line + Espacios on dark-800
take the top 55% of the rows, a ─ separator, then the Agents tray on dark-900 takes the rest down to
the key-hint footer (dark-700); the split is fixed, spare rows stay blank inside each section.
Section headers are uppercase with a count; the focused one carries the amber spark ▍ (#FFB547) and a
bold white title, the other is text-2. The selected item is a violet ▍ (#A477FF) on dark-700 (#2C2144).
The tray header summarises ▲N ◆N (or "All quiet"); groups NEEDS YOU / RUNNING / RECENT carry the word,
each agent its glyph. Rex hides its own sidebar while the dock is open (dock_toggle in rex/init.lua).

Keys: j/k or arrows move, tab/shift-tab switch section, enter acts, r refreshes, q quits.
"""
import json
import os
import queue
import subprocess
import threading

REX_DIR = os.path.dirname(os.path.abspath(__file__))
SECTIONS = ("spaces", "agents")
TITLES = {"spaces": "ESPACIOS", "agents": "AGENTES"}
SPLIT = 0.55  # share of the rows above the separator (01-split-roles: 33 of 60)
INTERVAL = {"spaces": 15, "agents": 2}
TIMEOUT = {"spaces": 10, "agents": 10}

# RefactorIA roles (docs/refactoria-branding.md, design/refactoria-design-system/project/tokens.css).
# text2 / border are white at 60% / 20% over dark-800, flattened (cells have no alpha).
PALETTE = {
    "background": "#0B0714", "surface": "#17102A", "raised": "#2C2144", "text": "#FFFFFF",
    "secondary": "#EBEBEB", "grey": "#8F839D", "text2": "#A2A0AA", "border": "#45404F",
    "accent": "#A477FF", "brand": "#7127FF", "spark": "#FFB547", "connector": "#4A3D66",
    "blocked": "#FFC857", "working": "#8CC8FF", "done": "#58E6A8", "error": "#FF6B8A", "sel": "#FFFFFF",
}
# Python's curses has no init_extended_color, so there is no truecolor. When the terminal can redefine
# colors (can_change_color(); Rex with TERM=xterm-256color answers OSC 4 with the new value, checked
# for T20) every role gets its exact hex via init_color on indices 16+. When it cannot (L25), each role
# is a fixed index: ANSI 0-15 ARE rex/themes/refactoria, so a role whose hex is in the theme uses that
# index (exact); every other role uses the nearest xterm-256 color (nearest256):
#   role        token           hex      index  rendered
#   background  --dark-900      #0B0714    0    #0B0714 exact (theme palette 0)
#   text        --light-100     #FFFFFF   15    #FFFFFF exact
#   grey        grey            #8F839D    8    #8F839D exact
#   blocked     warning         #FFC857    3    #FFC857 exact
#   working     info            #8CC8FF    4    #8CC8FF exact
#   done        success         #58E6A8    2    #58E6A8 exact
#   error       error           #FF6B8A    1    #FF6B8A exact
#   sel         (panel.py)      #FFFFFF   15    #FFFFFF exact
#   surface     --dark-800      #17102A  234    #1C1C1C (no purple tint in the 256 cube)
#   raised      --dark-700      #2C2144  236    #303030
#   secondary   --light-200     #EBEBEB  255    #EEEEEE
#   text2       --text-2        #A2A0AA  248    #A8A8A8
#   border      --border        #45404F  238    #444444
#   connector   (panel.py)      #4A3D66  239    #4E4E4E
#   accent      violet text     #A477FF  141    #AF87FF
#   brand       --brand         #7127FF   57    #5F00FF
#   spark       --accent-spark  #FFB547  215    #FFAF5F
ANSI = {"background": 0, "text": 15, "grey": 8, "blocked": 3, "working": 4, "done": 2, "error": 1, "sel": 15}

# Agent state: glyph + word, never color alone (04-sessions-v2).
STATE = {"blocked": ("▲", "Needs you"), "working": ("◆", "Working"), "done": ("✓", "Done"),
         "idle": ("○", "Idle")}
GROUPS = (("blocked", "NEEDS YOU"), ("working", "RUNNING"), ("done", "RECENT"))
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


def clip(segs, width):
    """Segments cut to width cells in total (the last one that overflows ends in …)."""
    out, used = [], 0
    for text, fg, bold in segs:
        room = width - used
        if room <= 0:
            break
        if len(text) > room:
            text = fit(text, room)
        out.append((text, fg, bold))
        used += len(text)
    return out


def line(bg, segs, width):
    return row(bg, *clip(segs, width))


def blank(bg):
    return row(bg, ("", "text", False))


def header(state, section, bg, count, count_fg, right, width):
    """▍ TITLE  N ............ right : spark marker and bold white title when focused, else text-2."""
    focused = SECTIONS[state["focus"]] == section
    left = [("▍" if focused else " ", "spark", False),
            (" " + TITLES[section], "text" if focused else "text2", focused), ("  " + count, count_fg, False)]
    used = sum(len(t) for t, _, _ in left)
    room = width - used - sum(len(t) for t, _, _ in right)
    if room < 1:
        return line(bg, left, width)
    return line(bg, left + [(" " * room, "text", False)] + right, width)


def status_word(state, section, count):
    if state["error"][section] and state["data"][section] is None:
        return "?", "error"
    if state["data"][section] is None:
        return "…", "text2"
    return count, "text2"


def body_status(state, section, bg, width):
    """Loading / error line under a header, or [] when data is shown."""
    err = state["error"][section]
    if state["data"][section] is None:
        if err:
            return [row(bg, (fit("  ? " + err, width), "error", False))]
        return [row(bg, ("  …", "text2", False))]
    return []


def most_urgent(agents):
    """The state of the most urgent agent (agents.list is sorted blocked → working → done → idle)."""
    return agents[0]["state"] if agents else None


def branch_segs(branch):
    """feat/x ↑1 ↓2 ●: branch name text-2, ahead/behind light-200, the dirty dot warning."""
    segs = []
    for i, word in enumerate(branch.split(" ")):
        fg = "blocked" if word.startswith("●") else "secondary" if word[:1] in ("↑", "↓") else "text2"
        segs.append(((" " if i else "") + word, fg, False))
    return segs


def space_lines(state, width):
    """[(lines, index)]: per open session its label (the current one marked with its most urgent agent's
    glyph + "here"), its branch ↑↓● line and, when selected, its worktree ⎇; a blank row after each."""
    out, focused = [], SECTIONS[state["focus"]] == "spaces"
    here = most_urgent(state["data"]["agents"])
    for i, s in enumerate(state["data"]["spaces"] or []):
        sel = focused and i == state["cursor"]["spaces"]
        bg = "raised" if sel else "surface"
        bar = ("▍", "accent", False) if sel else (" ", "text", False)
        right = []
        if s["current"]:
            if here in ("blocked", "working", "done"):
                right.append((STATE[here][0] + " ", here, False))
            right.append(("here ", "spark", False))
        rlen = sum(len(t) for t, _, _ in right)
        label = fit(s["label"], max(1, width - 2 - rlen - 1)) if right else s["label"]
        pad = width - 2 - len(label) - rlen
        lines = [line(bg, [bar, (" " + label, "text", sel), (" " * max(0, pad), "text", False)] + right, width)]
        if s["branch"]:
            lines.append(line(bg, [bar, ("  ", "text", False), (" ", "text", False)] + branch_segs(s["branch"]), width))
        if sel and s["name"] and s["name"] != s["label"]:
            lines.append(line(bg, [bar, ("   ⎇ " + s["name"], "text2", False)], width))
        out.append((lines + [blank("surface")], i))
    return out


def agent_lines(state, width):
    """[(lines, index)]: NEEDS YOU / RUNNING / RECENT groups, then two lines per agent: glyph + program
    · current space, then its message; a blank row after each group."""
    out, focused, index = [], SECTIONS[state["focus"]] == "agents", 0
    where = next((s["label"] for s in state["data"]["spaces"] or [] if s["current"]), "")
    for group, label, items in agent_order(state["data"]["agents"]):
        out.append(([row("tray", ("   " + label, group if group != "done" else "text2", False))], None))
        for a in items:
            sel = focused and index == state["cursor"]["agents"]
            bg = "raised" if sel else "tray"
            bar = ("▍", "accent", False) if sel else (" ", "text", False)
            tone = a["state"] if a["state"] in ("blocked", "working", "done") else "text2"
            glyph = STATE.get(a["state"], ("·", ""))[0]
            line1 = line(bg, [bar, (" " + glyph + " ", tone, False), (a["app"], "text", True)]
                         + ([(" · " + where, "text2", False)] if where else []), width)
            line2 = line(bg, [bar, ("   " + a["detail"], "secondary", False)], width)
            out.append(([line1, line2], index))
            index += 1
        out.append(([blank("tray")], None))
    return out


def agents_summary(agents):
    """Header right side: ▲N ◆N (blocked, working) or All quiet."""
    n = {k: sum(1 for a in agents if a["state"] == k) for k in ("blocked", "working")}
    segs = [(STATE[k][0] + str(n[k]) + " ", k, False) for k in ("blocked", "working") if n[k]]
    return segs or [("All quiet ", "text2", False)]


ALL_QUIET = [[("   ✓ ", "done", False), ("All quiet", "text", True)],
             [("   Nadie te necesita ni corre.", "text2", False)], [],
             [("   ", "text2", False), ("⌃a d", "text", True), (" abrir un agente acá", "text2", False)]]
FOOTER = [(" ", "text", False), ("⏎", "text", True), (" open  ", "text2", False), ("tab", "text", True),
          (" section  ", "text2", False), ("j/k", "text", True), (" move  ", "text2", False),
          ("q", "text", True), (" ", "text2", False)]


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
    spaces, agents = state["data"]["spaces"], state["data"]["agents"]
    sep = int(height * SPLIT + 0.5)  # separator row; Espacios above, the tray below

    brand = line("surface", [(" ◆ ", "spark", False), ("RefactorIA", "text", True), (" dock", "text2", False),
                             (" " * max(0, width - 23), "text", False), ("⌃a b ", "text2", False)], width)
    count, fg = status_word(state, "spaces", str(len(spaces or [])))
    top = [brand, blank("surface"),
           header(state, "spaces", "surface", count, fg, [("⌃a⇧s + ", "text2", False)], width), blank("surface")]
    room = max(0, sep - len(top))
    body = body_status(state, "spaces", "surface", width) or \
        window(space_lines(state, width), state["cursor"]["spaces"], room)
    top += body[:room] + [blank("surface")] * (room - len(body[:room]))

    count, fg = status_word(state, "agents", str(len(selectable(state, "agents"))))
    tray = [header(state, "agents", "tray", count, fg, agents_summary(agents) if agents is not None else [], width),
            blank("tray")]
    room = max(0, height - 1 - (sep + 1) - len(tray))
    body = body_status(state, "agents", "tray", width)
    if not body and not agents:
        body = [line("tray", segs, width) for segs in ALL_QUIET]
    elif not body:
        body = window(agent_lines(state, width), state["cursor"]["agents"], room)
    tray += body[:room] + [blank("tray")] * (room - len(body[:room]))

    rows = top[:sep] + [row("surface", ("─" * width, "border", False))] + tray + [line("raised", FOOTER, width)]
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

    def attr(self, fg, bg, bold):
        fg_idx = self.index["background"] if fg == "sel" else self.index[fg]
        key = (fg_idx, self.index["background" if bg == "tray" else bg])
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
