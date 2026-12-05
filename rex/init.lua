-- Rex configuration migrated from tmux, Herdr and Ghostty.

-- tmux prefix passthrough
rex.bind("ctrl+a>ctrl+a", "pane.send_key", { key = "ctrl+a" })

-- Repeat mode (stands in for tmux's `bind -r` repeat timer)
rex.mode("repeat", { exclusive = true })
rex.bind("ctrl+a>ctrl+r", "client.mode.enter", { name = "repeat" })
rex.bind("repeat/enter", "client.mode.exit")
rex.bind("repeat/escape", "client.mode.exit")

-- Splits and tabs
rex.bind("ctrl+a>shift+\\", "pane.split", { direction = "right" })
rex.bind("ctrl+a>-", "pane.split", { direction = "down" })
rex.bind("ctrl+a>c", "client.tab.new")

-- Herdr parity (herdr/desktop/keys.json "global")
rex.bind("ctrl+a>v", "pane.split", { direction = "right" })
rex.bind("ctrl+a>x", "pane.close")
rex.bind("ctrl+a>z", "pane.zoom")
rex.bind("ctrl+a>n", "client.tab.next")
rex.bind("ctrl+a>p", "client.tab.previous")
rex.bind("ctrl+a>shift+x", "client.tab.close")
rex.bind("ctrl+a>shift+t", "client.tab.rename")
rex.bind("f2", "client.tab.rename")
rex.bind("ctrl+a>shift+n", "session.new")
rex.bind("ctrl+a>shift+w", "session.rename")
rex.bind("shift+f2", "session.rename")
rex.bind("ctrl+a>shift+d", "session.close")
rex.bind("cmd+b", "client.sidebar.toggle")
rex.bind("cmd+/", "client.sidebar.toggle")
rex.bind("ctrl+a>s", "client.settings")
rex.bind("ctrl+a>q", "client.visibility.toggle")
rex.bind("ctrl+a>shift+/", "client.palette.toggle")
for i = 1, 9 do
  rex.bind("ctrl+a>" .. i, "client.tab.goto", { index = i })
end

-- Herdr bindings provided by Rex/macOS defaults (not rebound; Rex meaning noted when it differs):
--   cmd-q (app.quit): macOS Quit
--   cmd-h (app.hide): macOS Hide
--   cmd-alt-h (app.hide_others): macOS Hide Others
--   cmd-t (tab.new): client.tab.new
--   cmd-w (tab.close): Rex closes the pane; alt+cmd+w closes the tab
--   ctrl-tab (tab.next): client.tab.next
--   ctrl-shift-tab (tab.prev): client.tab.previous
--   cmd-shift-] (tab.next): client.tab.next
--   cmd-shift-[ (tab.prev): client.tab.previous
--   cmd-alt-] (space.next): Rex navigate forward; ctrl+a shift+n etc. cover sessions
--   cmd-alt-[ (space.prev): Rex navigate back
--   cmd-n (space.new): session.new
--   cmd-p (mod.open:picker): Rex Go to Anything; worktree picker is ctrl+a w
--   cmd-shift-p (app.palette): client.palette.toggle
--   cmd-, (app.settings): client.settings
--   cmd-d (pane.split:right): pane.split.right
--   cmd-shift-d (pane.split:down): pane.split.down
--   cmd-shift-w (pane.close): Rex closes the window; pane close is cmd+w
--   cmd-shift-enter (pane.zoom): pane.zoom
--   cmd-alt-left (pane.go:left): pane.focus.left
--   cmd-alt-right (pane.go:right): pane.focus.right
--   cmd-alt-up (pane.go:up): pane.focus.up
--   cmd-alt-down (pane.go:down): pane.focus.down
--   cmd-alt-shift-left (pane.swap:left): pane.move.left
--   cmd-alt-shift-right (pane.swap:right): pane.move.right
--   cmd-alt-shift-up (pane.swap:up): pane.move.up
--   cmd-alt-shift-down (pane.swap:down): pane.move.down
--   cmd-/ (app.help): Rex toggles the sidebar (bound explicitly above)
--   ctrl-a b (layout.toggle:sidebar): dock_toggle, herdr's spaces/agents sidebar as a pane (rex/dock.py, T17);
--     Rex's own sidebar stays on cmd+b and cmd+/
--   ctrl-a g (refactoria-tabs.github): panel_toggle, herdr's right GitHub panel as a pane (rex/panel.py, T18);
--     the github_open picker stays in the palette
--   cmd-shift-/ (app.help): macOS Help menu
--   cmd-= (app.zoom_in): client.font.increase
--   cmd-+ (app.zoom_in): client.font.increase
--   cmd-- (app.zoom_out): client.font.decrease
--   cmd-0 (app.zoom_reset): client.font.reset
--   cmd-1 (tab.select:1): client.tab.goto (cmd-1..9)
--   cmd-2 (tab.select:2): client.tab.goto
--   cmd-3 (tab.select:3): client.tab.goto
--   cmd-4 (tab.select:4): client.tab.goto
--   cmd-5 (tab.select:5): client.tab.goto
--   cmd-6 (tab.select:6): client.tab.goto
--   cmd-7 (tab.select:7): client.tab.goto
--   cmd-8 (tab.select:8): client.tab.goto
--   cmd-9 (tab.select:9): client.tab.goto
--
-- Herdr bindings without a Rex equivalent:
--   cmd-shift-l (layout.switch): no layout presets action
--   ctrl-1 (space.select:1): session.select needs a session_id (ctrl-1..9)
--   ctrl-2 (space.select:2): idem
--   ctrl-3 (space.select:3): idem
--   ctrl-4 (space.select:4): idem
--   ctrl-5 (space.select:5): idem
--   ctrl-6 (space.select:6): idem
--   ctrl-7 (space.select:7): idem
--   ctrl-8 (space.select:8): idem
--   ctrl-9 (space.select:9): idem

-- Pane focus
rex.bind("ctrl+a>h", "pane.focus", { direction = "left" })
rex.bind("ctrl+a>j", "pane.focus", { direction = "down" })
rex.bind("ctrl+a>k", "pane.focus", { direction = "up" })
rex.bind("ctrl+a>l", "pane.focus", { direction = "right" })

-- Pane resize
rex.bind("ctrl+a>shift+h", "pane.resize", { amount = 5, direction = "left" })
rex.bind("repeat/shift+h", "pane.resize", { amount = 5, direction = "left" })
rex.bind("ctrl+a>shift+j", "pane.resize", { amount = 5, direction = "down" })
rex.bind("repeat/shift+j", "pane.resize", { amount = 5, direction = "down" })
rex.bind("ctrl+a>shift+k", "pane.resize", { amount = 5, direction = "up" })
rex.bind("repeat/shift+k", "pane.resize", { amount = 5, direction = "up" })
rex.bind("ctrl+a>shift+l", "pane.resize", { amount = 5, direction = "right" })
rex.bind("repeat/shift+l", "pane.resize", { amount = 5, direction = "right" })

-- Config reload
rex.bind("ctrl+a>r", "client.config.reload")

-- Ghostty bindings
rex.bind("shift+cmd+z", "pane.zoom")
rex.bind("ctrl+alt+=", "pane.balance")

-- Worktree picker (rex/worktrees.lua). Pass path= to open without the picker.
local worktrees = require("worktrees")
rex.action({
  name = "worktree_open",
  title = "Open Worktree",
  description = "Pick a git worktree under ~/dev and open a tab in it",
  category = "Worktrees",
  keywords = "git branch project",
  args = { path = "string?" },
  run = function(ctx, args)
    local path = args.path
    if not path then
      local why
      path, why = rex.ui.pick({ title = "Open worktree", items = worktrees.list() })
      if not path then return { opened = false, reason = why } end
    end
    local _, err = worktrees.open(path)
    if err then error(err, 0) end
    return { opened = true, path = path }
  end,
})
rex.bind("ctrl+a>w", "worktree_open")

-- Space picker (rex/spaces.lua, herdr refactoria-spaces): repos with their worktrees under the main
-- checkout, branch ↑ahead ↓behind ● uncommitted (read from spaces' status cache, T14). Focuses the session labeled with the folder name
-- or creates it there. Pass path= to skip the picker.
local spaces = require("spaces")
rex.action({
  name = "space_open",
  title = "Open Space",
  description = "Pick a repo or worktree under ~/dev and focus or create its session",
  category = "Worktrees",
  keywords = "space session git branch project worktree",
  args = { path = "string?" },
  run = function(ctx, args)
    local path = args.path
    if not path then
      local why
      path, why = rex.ui.pick({ title = "Open space", items = spaces.list() })
      if not path then return { opened = false, reason = why } end
    end
    local res, err = spaces.open(path, ctx and ctx.client_id)
    if not res then error(err, 0) end
    return res
  end,
})
rex.bind("ctrl+a>shift+s", "space_open")

-- Rebuild the space picker's status cache in the background (batched, ~7 s; rex/events.lua also
-- refreshes it every 120 s). Returns at once.
rex.action({
  name = "spaces_refresh",
  title = "Refresh Spaces",
  description = "Refresh branch, ahead/behind and uncommitted status of every space under ~/dev",
  category = "Worktrees",
  keywords = "space refresh git status cache",
  run = function()
    -- Actions have no timers (rex.after) and children of rex.exec.start die with the caller, so the
    -- refresh runs in a detached `rex do` with this config's module path. `rex` is not on the
    -- server's PATH, but it is the parent ($PPID) of the sh it runs.
    local code = ("package.path = %q; require('spaces').refresh_all_batched()"):format(package.path)
    local r, err = rex.exec({ "sh", "-c", 'nohup "$(ps -o comm= -p $PPID)" "$@" >/dev/null 2>&1 &', "sh", "do", "-e", code }, { timeout = 5 })
    if not r then error(err, 0) end
    return { started = true, cache = spaces.cache_path() }
  end,
})

-- GitHub picker (rex/github.lua, herdr refactoria-github, herdr's ctrl-a g): pick PRs / Issues / CI /
-- Inbox (count + ● when something needs you), then an item to open in the browser; a PR can also be
-- checked out into a sibling worktree opened in a new tab. Repo = git toplevel of the focused pane's
-- cwd unless repo= is given; section= skips the first picker.
local github = require("github")
rex.action({
  name = "github_open",
  title = "GitHub",
  description = "Pick a pull request, issue, CI run or notification of the active repo and open it",
  category = "GitHub",
  keywords = "github gh pull request pr issue ci actions inbox notifications",
  args = { repo = "string?", section = "string?" },
  run = function(ctx, args)
    local dir = args.repo or (ctx and ctx.block_id and github.block_dir(ctx.block_id))
    if not dir then error("no repo: pass repo= or focus a terminal in a git repository", 0) end
    local m = github.collect(dir)
    local section, why = args.section, nil
    if not section then
      section, why = rex.ui.pick({ title = "GitHub · " .. m.repo, items = github.sections(m) })
      if not section then return { opened = false, reason = why } end
    end
    local items = github.items(m, section)
    if #items == 0 then return { opened = false, reason = m.errors[section] or ("nothing in " .. section) } end
    local url
    url, why = rex.ui.pick({ title = "GitHub · " .. section, items = items })
    if not url then return { opened = false, reason = why } end
    local number = section == "prs" and url:match("/pull/(%d+)$")
    if number then
      local how
      how, why = rex.ui.pick({ title = "PR #" .. number, items = {
        { id = "browser", title = "Open in browser" },
        { id = "worktree", title = "Check out into a worktree", subtitle = m.root .. "-pr-" .. number },
      } })
      if not how then return { opened = false, reason = why } end
      if how == "worktree" then
        local path, err = github.checkout_pr(m.root, number)
        if not path then error(err, 0) end
        local _, oerr = worktrees.open(path)
        if oerr then error(oerr, 0) end
        return { opened = true, path = path }
      end
    end
    local ok, err = github.open_url(url)
    if not ok then error(err, 0) end
    return { opened = true, url = url }
  end,
})
-- ctrl+a g toggles the GitHub panel (panel_toggle, below); this picker stays in the palette.

-- Dock (rex/dock.py, T17/T20): herdr's left sidebar (brand / Espacios / Agentes) as a curses TUI in a
-- pane on the left of the window (~34 columns, spaces.dock_ratio), opened without taking focus; toggling again closes it. The
-- dock is the block labeled "dock"; dock.py is found next to the real path of this config file.
local CONFIG_FILE = debug.getinfo(1, "S").source:gsub("^@", "")
local function window_of(view, block_id)
  for _, w in ipairs(view.windows or {}) do
    for _, l in ipairs(w.layers or {}) do
      for _, b in ipairs(l.blocks or {}) do
        if b.block_id == block_id then return w end
      end
    end
  end
  for _, w in ipairs(view.windows or {}) do
    if w.window_id == view.active_window_id then return w end
  end
end
local function script_path(name)
  local real = rex.exec({ "realpath", CONFIG_FILE }, { timeout = 5 })
  if not (real and real.ok) then error("cannot resolve " .. CONFIG_FILE, 0) end
  return real.stdout:gsub("%s+$", ""):gsub("[^/]*$", "") .. name
end
-- The block labeled label in win, if any.
local function labeled(win, label)
  for _, l in ipairs(win.layers or {}) do
    for _, b in ipairs(l.blocks or {}) do
      if b.label == label then return b end
    end
  end
end
-- Side panes and their target widths in columns.
local SIDE_WIDTH = { dock = 34, panel = 44 }
-- Move the border of every side pane (dock, panel) in window_id back to its target width.
-- resize_pane's ratio is relative to the split that holds the pane, so it is scaled by that split's
-- share of the window width (rect[3]).
local function pin_sides(session_id, window_id, cols)
  if not cols then return end
  local view = rex.session.view({})
  local win
  for _, w in ipairs(view.windows or {}) do if w.window_id == window_id then win = w end end
  if not win then return end
  local labels = {}
  for _, l in ipairs(win.layers or {}) do
    for _, b in ipairs(l.blocks or {}) do labels[b.block_id] = b.label end
  end
  local function edge(node, first)
    while node.split do node = first and node.split.before or node.split.after end
    return node
  end
  local function walk(node)
    local s = node.split
    if not s then return end
    for _, side in ipairs({ "before", "after" }) do
      local child = s[side]
      local target = SIDE_WIDTH[labels[child.block_id or ""] or ""]
      if s.direction == "horizontal" and child.block_id and target and node.rect then
        local share = math.min(0.95, spaces.dock_ratio(cols, target) / node.rect[3])
        local other = side == "before" and edge(s.after, true) or edge(s.before, false)
        rex.call("session.resize_pane", {
          session_id = session_id, direction = "horizontal",
          ratio = side == "before" and share or 1 - share,
          before_block_id = side == "before" and child.block_id or other.block_id,
          after_block_id = side == "before" and other.block_id or child.block_id,
        })
      end
      walk(s[side])
    end
  end
  walk(win.layers[1].layout)
end
-- Window width in cells: a leaf block's columns over its share of the window width (rect[3]).
local function window_cols(win)
  local leaf = win.layers[1].layout
  while leaf.split do leaf = leaf.split.before end
  local size = rex.block.call("com.superlogical.terminal", "size", { block_id = leaf.block_id })
  return type(size) == "table" and size.columns and leaf.rect and leaf.rect[3] > 0 and size.columns / leaf.rect[3] or nil
end
-- Split a pane labeled label running command on side ("before" = left, "after" = right) of the whole
-- window, ~target columns wide (spaces.dock_ratio), without taking focus.
local function open_side(view, win, label, side, target, command)
  local root = win.layers[1].layout
  local cols = window_cols(win)
  local ratio = spaces.dock_ratio(cols, target)
  local res, err = rex.session.new_split({
    anchor_id = root.split and root.split.split_id or root.block_id,
    -- ratio is the share of the split's first ("before") child.
    direction = "horizontal", side = side, ratio = side == "after" and 1 - ratio or ratio, focus = false,
    layout = rex.layout.block({ flavor = "com.superlogical.terminal.shell", label = label,
      options = { command = command } }),
  })
  if not res then error(err, 0) end
  -- With "Autobalance splits" on, the app evens out every pane right after a split opens, so this
  -- ratio and the other side pane's width are lost. Pin both side panes once the app has settled.
  rex.exec({ "sleep", "0.4" }, { timeout = 2 })
  -- Twice: moving an outer border changes the width of the split that holds an inner side pane.
  pin_sides(view.session_id, win.window_id, cols)
  pin_sides(view.session_id, win.window_id, cols)
  return { open = true, block = res.block_ids[1] }
end
local function close_block(view, win, b)
  local cols = window_cols(win)
  local _, err = rex.call("block.close", { session_id = view.session_id, block_id = b.block_id })
  if err then error(err, 0) end
  -- Closing a pane rebalances the rest too ("Autobalance splits"); pin the other side pane.
  rex.exec({ "sleep", "0.4" }, { timeout = 2 })
  pin_sides(view.session_id, win.window_id, cols)
  return { open = false, block = b.block_id }
end
-- The dock replaces Rex's own sidebar (T20, L32): opening it hides the sidebar, closing it shows it
-- again only if the dock was the one that hid it. Clients only offer client.sidebar.toggle (no set),
-- so the current state is read first from the app's defaults (Workspace.sidebarCollapsed, updated
-- live by the toggle) and the toggle is sent only when the state differs.
local SIDEBAR_DEFAULTS = { "defaults", "read", "com.superlogical.rex", "Workspace.sidebarCollapsed" }
local dock_hid_sidebar = false
local function sidebar_collapsed()
  local r = rex.exec(SIDEBAR_DEFAULTS, { timeout = 5 })
  return r and r.ok and r.stdout:match("^%s*1") ~= nil
end
local function set_sidebar_collapsed(collapsed)
  if sidebar_collapsed() == collapsed then return false end
  for _, c in ipairs((rex.call("client.list", {}) or {}).clients or {}) do
    if c.info and c.info.kind == "app" and c.connection_state == "connected" then
      -- The setting is app-wide: one toggle from one app client flips it.
      return rex.call("client.perform", { client_id = c.client_id, action = "client.sidebar.toggle", args = {} }) ~= nil
    end
  end
  return false
end
rex.action({
  name = "dock_toggle",
  title = "Toggle Dock",
  description = "Open or close the Espacios / Agentes dock on the left of the current window",
  category = "Agents",
  keywords = "dock sidebar spaces agents herdr panel",
  run = function(ctx)
    local view = rex.session.view({})
    local win = window_of(view, ctx and ctx.block_id)
    if not win then error("no window", 0) end
    local dock = labeled(win, "dock")
    if dock then
      local res = close_block(view, win, dock)
      if dock_hid_sidebar then set_sidebar_collapsed(false) end
      dock_hid_sidebar = false
      return res
    end
    local res = open_side(view, win, "dock", "before", 34, { "python3", script_path("dock.py") })
    dock_hid_sidebar = set_sidebar_collapsed(true) or dock_hid_sidebar
    return res
  end,
})
rex.bind("ctrl+a>b", "dock_toggle")

-- GitHub panel (rex/panel.py, T18): herdr's toggleable right panel (layouts/refactoria.json `panel`,
-- refactoria-github) as a curses TUI with PRs / Issues / CI / Inbox tabs, ~44 columns on the right of the
-- window, opened without taking focus; toggling again closes it. Repo = git toplevel of the focused
-- pane's cwd, passed to panel.py; data comes from rex/github.lua.
rex.action({
  name = "panel_toggle",
  title = "Toggle GitHub Panel",
  description = "Open or close the GitHub panel (PRs / Issues / CI / Inbox) on the right of the current window",
  category = "GitHub",
  keywords = "github panel gh pull request pr issue ci inbox herdr",
  run = function(ctx)
    local view = rex.session.view({})
    local win = window_of(view, ctx and ctx.block_id)
    if not win then error("no window", 0) end
    local panel = labeled(win, "panel")
    if panel then return close_block(view, win, panel) end
    local dir = ctx and ctx.block_id and github.block_dir(ctx.block_id)
    if not dir then error("no repo: focus a terminal in a git repository", 0) end
    local root = github.repo_of(dir)
    return open_side(view, win, "panel", "after", 44, { "python3", script_path("panel.py"), root or dir })
  end,
})
rex.bind("ctrl+a>g", "panel_toggle")

-- Agent jump (rex/agents.lua): pick a pane reporting program_status, blocked first.
-- Pass block= to focus without the picker.
local agents = require("agents")
rex.action({
  name = "agent_jump",
  title = "Jump to Agent",
  description = "Pick a pane whose agent reports status (blocked first) and focus it",
  category = "Agents",
  keywords = "blocked working program status claude pi",
  args = { block = "string?" },
  run = function(ctx, args)
    local block = args.block
    if not block then
      local items = agents.list()
      if #items == 0 then return { focused = false, reason = "no agents" } end
      local why
      block, why = rex.ui.pick({ title = "Jump to agent", items = items })
      if not block then return { focused = false, reason = why } end
    end
    local _, err = agents.focus(block)
    if err then error(err, 0) end
    return { focused = true, block = block }
  end,
})

-- Agents mode (herdr-like): ctrl+a a enters; h/j/k/l focus panes, b jumps to an
-- agent, w opens a worktree; escape/enter leave.
rex.mode("agents", { exclusive = true })
rex.bind("ctrl+a>a", "client.mode.enter", { name = "agents" })
rex.bind("agents/h", "pane.focus", { direction = "left" })
rex.bind("agents/j", "pane.focus", { direction = "down" })
rex.bind("agents/k", "pane.focus", { direction = "up" })
rex.bind("agents/l", "pane.focus", { direction = "right" })
rex.bind("agents/b", "agent_jump")
rex.bind("agents/w", "worktree_open")
rex.bind("agents/escape", "client.mode.exit")
rex.bind("agents/enter", "client.mode.exit")

-- Dev layout (rex/agents.lua): new tab in a worktree with the agent (claude or pi)
-- on the left and a shell on the right. Pass path= to skip the worktree picker.
rex.action({
  name = "dev_layout",
  title = "Open Dev Layout",
  description = "Open a worktree tab with an agent on the left and a shell on the right",
  category = "Agents",
  keywords = "worktree agent claude pi split",
  args = { path = "string?", agent = "string?" },
  run = function(ctx, args)
    local path = args.path
    if not path then
      local why
      path, why = rex.ui.pick({ title = "Dev layout in worktree", items = worktrees.list() })
      if not path then return { opened = false, reason = why } end
    end
    local layout, lerr = agents.dev_layout(path, args.agent)
    if not layout then error(lerr, 0) end
    local _, err = rex.session.new_window({ layout = layout })
    if err then error(err, 0) end
    return { opened = true, path = path, agent = args.agent or "claude" }
  end,
})
rex.bind("ctrl+a>d", "dev_layout")

-- Agent navigation (herdr agent.next/prev, refactoria-spaces.agent-N) in agents.list()
-- order, relative to the focused block. cmd+]/cmd+[ replace Rex's pane.focus_next/previous.
local function focus_agent(block)
  if not block then return { focused = false, reason = "no agents" } end
  local _, err = agents.focus(block)
  if err then error(err, 0) end
  return { focused = true, block = block }
end
for name, delta in pairs({ agent_next = 1, agent_prev = -1 }) do
  rex.action({
    name = name,
    title = delta > 0 and "Next Agent" or "Previous Agent",
    description = "Focus the " .. (delta > 0 and "next" or "previous") .. " pane whose agent reports status",
    category = "Agents",
    keywords = "agent cycle program status claude pi",
    run = function(ctx) return focus_agent(agents.step(agents.ids(), ctx.block_id, delta)) end,
  })
end
rex.action({
  name = "agent_focus",
  title = "Focus Agent N",
  description = "Focus the n-th pane whose agent reports status (blocked first)",
  category = "Agents",
  keywords = "agent number program status claude pi",
  args = { n = "integer" },
  run = function(ctx, args) return focus_agent(agents.nth(agents.ids(), args.n)) end,
})
rex.bind("ctrl+a>alt+j", "agent_next")
rex.bind("ctrl+a>alt+k", "agent_prev")
rex.bind("cmd+]", "agent_next")
rex.bind("cmd+[", "agent_prev")
for i = 1, 9 do
  rex.bind("ctrl+a>ctrl+" .. i, "agent_focus", { n = i })
end
