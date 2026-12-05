-- Labels blocks with their git repo/worktree (or directory) name and marks
-- nonzero exits; auto-names windows "Program · context" (T11, rex/tabs_lib.lua).
-- Run: rex do rex/events.lua --all
local dir = debug.getinfo(1, "S").source:match("^@(.*)/[^/]*$") or "."
package.path = dir .. "/?.lua;" .. package.path
local lib = require("events_lib")
local tabs = require("tabs_lib")
local TERMINAL = "com.superlogical.terminal"
local SHELLS = { zsh = true, bash = true, fish = true, sh = true, dash = true, nu = true, pwsh = true }

local names = {} -- block_id -> last label base name

-- repo_name returns the git toplevel's name for path, or path's basename.
local function repo_name(path)
  local r = rex.exec({ "git", "-C", path, "-c", "core.fsmonitor=false", "rev-parse", "--show-toplevel" }, { timeout = 2 })
  if r and r.code == 0 and r.stdout and r.stdout ~= "" then
    return lib.basename((r.stdout:gsub("%s+$", "")))
  end
  return lib.basename(path)
end

local function label(ctx, text)
  rex.session.set_block_label{ session_id = ctx.session_id, block_id = ctx.block_id, label = text }
end

rex.on("terminal.pwd_changed", function(ctx, ev)
  names[ctx.block_id] = repo_name(lib.url_to_path(ev.pwd))
  label(ctx, names[ctx.block_id])
end)

rex.on("terminal.child_exited", function(ctx, ev)
  if ev.exit_code ~= 0 and names[ctx.block_id] then
    label(ctx, lib.format_label(names[ctx.block_id], ev.exit_code))
  end
end)

-- Window auto-naming ---------------------------------------------------------------------

local function save_names(sid, last)
  local ok, err = tabs.write_names(sid, last)
  if not ok then print("rex tab ownership: " .. tostring(err)) end
end

-- pane describes one terminal block for tabs.plan_renames.
local function pane(b, focused)
  local id = { block_id = b.block_id }
  local proc = rex.block.call(TERMINAL, "process", id) or {}
  local fg = proc.foreground or {}
  local key = fg.script and lib.basename(fg.script) or (fg.argv0 or fg.name or ""):gsub("^%-", "")
  local status = rex.block.call(TERMINAL, "program_status", id) or {}
  local rec = (status.records or {})[1] or {}
  local cwd = fg.cwd
  local p = {
    focused = focused, app = rec.effective_app or rec.app, cwd = cwd, name = b.label,
    program = { key = key, name = fg.name or key, shell = SHELLS[fg.name or ""] or false },
    title = (rex.block.call(TERMINAL, "title", id) or {}).title,
  }
  if cwd then
    local r = rex.exec({ "git", "-C", cwd, "-c", "core.fsmonitor=false", "rev-parse", "--show-toplevel", "--abbrev-ref", "HEAD" }, { timeout = 2 })
    local top, branch = (r and r.code == 0 and r.stdout or ""):match("^([^\n]+)\n([^\n]+)")
    p.space, p.branch = lib.basename(top or cwd), branch
  end
  return p
end

local function name_windows(sid)
  local view = rex.call("session.view", { session_id = sid })
  if not view or type(view.windows) ~= "table" then return end
  local last = tabs.read_names(sid)
  local windows, live = {}, {}
  for _, w in ipairs(view and view.windows or {}) do
    live[w.window_id] = true
    local panes = {}
    for _, layer in ipairs(w.layers or {}) do
      for _, b in ipairs(layer.blocks or {}) do
        if b.creator_name == TERMINAL then
          local ok, p = pcall(pane, b, b.block_id == w.focused_block_id)
          if ok then panes[#panes + 1] = p end
        end
      end
    end
    windows[#windows + 1] = { id = w.window_id, label = w.label, panes = panes }
  end
  local proposed = {}
  for id, name in pairs(last) do proposed[id] = name end
  for id in pairs(last) do if not live[id] then last[id] = nil end end
  -- The planner updates its table eagerly; only commit ownership after Rex accepts a label.
  for _, r in ipairs(tabs.plan_renames{ windows = windows, last = proposed }.renames) do
    local ok, result = pcall(rex.call, "session.set_window_label", { session_id = sid, window_id = r.id, label = r.name })
    if ok and result ~= nil and result ~= false then
      last[r.id] = r.name
      save_names(sid, last)
    end
  end
  save_names(sid, last)
end

-- Titles and processes change in bursts (spinners): name once, half a second after the last.
local pending = {}
local function schedule(ctx)
  local sid = ctx.session_id
  if pending[sid] then pending[sid]:cancel() end
  pending[sid] = rex.after(0.5, function() pending[sid] = nil; name_windows(sid) end)
end

for _, ev in ipairs({ "terminal.pwd_changed", "terminal.title_changed", "terminal.process_changed",
                      "terminal.program_status_changed", "window_created" }) do
  rex.on(ev, schedule)
end
rex.on("window_closed", function(ctx, ev)
  if not ctx.session_id then return end
  local last = tabs.read_names(ctx.session_id)
  last[ev.window_id] = nil
  save_names(ctx.session_id, last)
  schedule(ctx)
end)

if rex.session_id then name_windows(rex.session_id) end

-- Space status cache (T14, rex/spaces.lua): full refresh at start and every 120 s; the worktree a
-- shell cds into is refreshed 2 s after its last pwd change.
local spaces = require("spaces")
local wt_pending = {}
rex.on("terminal.pwd_changed", function(_, ev)
  local r = rex.exec({ "git", "-C", lib.url_to_path(ev.pwd), "-c", "core.fsmonitor=false", "rev-parse", "--show-toplevel" }, { timeout = 2 })
  local top = r and r.code == 0 and (r.stdout or ""):gsub("%s+$", "") or ""
  if top == "" then return end
  if wt_pending[top] then wt_pending[top]:cancel() end
  wt_pending[top] = rex.after(2, function() wt_pending[top] = nil; pcall(spaces.refresh, { top }) end)
end)
rex.after(1, function() pcall(spaces.refresh_all_batched) end)
rex.every(120, function() pcall(spaces.refresh_all_batched) end)
