-- Space picker (port of herdr refactoria-spaces): repos under ~/dev with their worktrees grouped under
-- the main checkout, branch, ahead/behind and an uncommitted marker (from the status cache). A space is a Rex session
-- labeled with the folder name: opening one focuses that session or creates it.
local worktrees = require("worktrees")
local M = {}

local function base(path) return path:match("([^/]+)/*$") or path end

-- `git status --porcelain=v2 --branch` -> { branch (nil when detached), ahead, behind, dirty }; dirty
-- counts tracked, renamed, unmerged and untracked paths, not ignored ones (herdr rows.js parseStatus).
function M.parse_status(stdout)
  local info = { ahead = 0, behind = 0, dirty = 0 }
  for line in (stdout or ""):gmatch("[^\n]+") do
    local head = line:match("^# branch%.head (.+)$")
    local a, b = line:match("^# branch%.ab [+-]?(%d+) [+-]?(%d+)")
    if head then
      if head ~= "(detached)" then info.branch = head end
    elseif a then
      info.ahead, info.behind = tonumber(a), tonumber(b)
    elseif line:match("^[12u?] ") then
      info.dirty = info.dirty + 1
    end
  end
  return info
end

-- The subtitle: branch (or "detached"), ↑ahead ↓behind when non-zero, ● when uncommitted changes.
function M.branch_line(g)
  if not g then return "no git branch" end
  local parts = { g.branch or "detached" }
  if (g.ahead or 0) > 0 then parts[#parts + 1] = "↑" .. g.ahead end
  if (g.behind or 0) > 0 then parts[#parts + 1] = "↓" .. g.behind end
  if (g.dirty or 0) > 0 then parts[#parts + 1] = "●" end
  return table.concat(parts, " ")
end

-- Picker items from { path, main, git } entries: main checkouts (and worktrees whose main is not
-- listed) by path, each main followed by its linked worktrees by path with ├─/└─ (herdr ordered()).
function M.items(entries)
  local mains, kids, top = {}, {}, {}
  for _, e in ipairs(entries) do if e.path == e.main then mains[e.path] = true end end
  for _, e in ipairs(entries) do
    if e.path ~= e.main and mains[e.main] then
      kids[e.main] = kids[e.main] or {}
      table.insert(kids[e.main], e)
    else
      top[#top + 1] = e
    end
  end
  local by_path = function(a, b) return a.path < b.path end
  table.sort(top, by_path)
  local items = {}
  local function add(e, tree)
    items[#items + 1] = {
      id = e.path,
      title = (tree and tree .. " " or "") .. base(e.path),
      subtitle = M.branch_line(e.git),
      icon = e.path == e.main and "folder" or "branch",
    }
  end
  for _, e in ipairs(top) do
    add(e)
    local list = kids[e.path] or {}
    table.sort(list, by_path)
    for i, k in ipairs(list) do add(k, i == #list and "└─" or "├─") end
  end
  return items
end

-- Status cache (T14): { [worktree path] = { branch, ahead, behind, dirty (bool), at (epoch s) } } in
-- $XDG_CACHE_HOME/cortex/rex-spaces.json, written by refresh/refresh_all (rex/events.lua, the
-- spaces_refresh action). cache_path args exist for tests; nil means this default.
function M.cache_path()
  local xdg = os.getenv("XDG_CACHE_HOME")
  if not xdg or xdg == "" then xdg = os.getenv("HOME") .. "/.cache" end
  return xdg .. "/cortex/rex-spaces.json"
end

function M.read_cache(path)
  local f = io.open(path or M.cache_path(), "r")
  if not f then return {} end
  local text = f:read("*a")
  f:close()
  local ok, data = pcall(rex.json.decode, text)
  return ok and type(data) == "table" and data or {}
end

-- Write temp then rename, so a reader never sees a half-written file.
function M.write_cache(data, path)
  path = path or M.cache_path()
  rex.exec({ "mkdir", "-p", (path:match("^(.*)/[^/]*$")) }, { timeout = 2 })
  -- Unique per write: the events script and the palette action write from different processes.
  local tmp = ("%s.%d-%s-%d.tmp"):format(path, os.time(), tostring({}):match("%x+$") or "", math.random(1, 1e9))
  local f, err = io.open(tmp, "w")
  if not f then return nil, err end
  f:write(rex.json.encode(data))
  f:close()
  return os.rename(tmp, path)
end

-- One worktree's cache entry from `git status`, or nil when git cannot answer (folder gone, timeout).
function M.status(path)
  local r = rex.exec({ "git", "-C", path, "-c", "core.fsmonitor=false", "--no-optional-locks", "status", "--porcelain=v2", "--branch" }, { timeout = 3 })
  if not (r and r.ok) then return nil end
  local g = M.parse_status(r.stdout)
  return { branch = g.branch or "detached", ahead = g.ahead, behind = g.behind, dirty = g.dirty > 0, at = os.time() }
end

-- Refresh the entries of paths, keeping the rest of the cache: statuses first, then merged into the
-- cache as it is on disk right before writing (other processes write it too).
function M.refresh(paths, cache_path)
  local fresh = {}
  for _, p in ipairs(paths) do fresh[p] = M.status(p) or false end
  local cache = M.read_cache(cache_path)
  for p, s in pairs(fresh) do cache[p] = s or nil end
  return M.write_cache(cache, cache_path)
end

-- Drop cache entries of worktrees not in list (gone), merged into the latest cache on disk.
local function prune(list, cache_path)
  local keep, cache = {}, M.read_cache(cache_path)
  for _, w in ipairs(list) do keep[w.path] = true end
  for p in pairs(cache) do if not keep[p] then cache[p] = nil end end
  return M.write_cache(cache, cache_path)
end

-- Rebuild the whole cache from every worktree under root (drops worktrees that are gone).
function M.refresh_all(root, cache_path)
  local list, paths = worktrees.scan(root), {}
  for _, w in ipairs(list) do paths[#paths + 1] = w.path end
  M.refresh(paths, cache_path)
  return prune(list, cache_path)
end

-- refresh_all for long-running scripts: 10 worktrees per tick so event handlers (and termination)
-- are not blocked for the ~7 s a full pass takes; one run at a time. Each tick merges its entries
-- into the cache on disk (so entries other writers refreshed meanwhile survive) and a failing tick
-- ends the run instead of leaving it marked as running.
local batching = false
function M.refresh_all_batched(root, cache_path)
  if batching then return end
  batching = true
  local ok, list = pcall(worktrees.scan, root)
  if not ok then batching = false; error(list, 0) end
  local i = 0
  local function step()
    local batch = {}
    for _ = 1, 10 do
      i = i + 1
      if i > #list then break end
      batch[#batch + 1] = list[i].path
    end
    local done = i > #list
    local ok2, err = pcall(function()
      M.refresh(batch, cache_path)
      if done then prune(list, cache_path) end
    end)
    if not ok2 or done then batching = false; return ok2 or error(err, 0) end
    rex.after(0.05, function() pcall(step) end)
  end
  step()
end

-- items() entries from worktrees.scan rows and a cache table: the cached ahead/behind/dirty when the
-- entry's branch still matches, else branch only (missing or stale entry).
function M.entries(scan, cache)
  local entries = {}
  for _, w in ipairs(scan) do
    local c = cache[w.path]
    local branch = w.branch ~= "detached" and w.branch or nil
    local git = { branch = branch }
    if c and c.branch == w.branch then
      git = { branch = branch, ahead = c.ahead, behind = c.behind, dirty = c.dirty and 1 or 0 }
    end
    entries[#entries + 1] = { path = w.path, main = w.main, git = git }
  end
  return entries
end

-- Picker items for every worktree under root: `git worktree list` only, status from the cache.
function M.list(root, cache_path)
  return M.items(M.entries(worktrees.scan(root), M.read_cache(cache_path)))
end

-- Show a session in the app: client_id when it is a connected app (the palette's), else every
-- connected app client (`rex do` runs as a cli client, which cannot show sessions).
function M.select(session_id, client_id)
  local ids = {}
  for _, c in ipairs((rex.call("client.list", {}) or {}).clients or {}) do
    if c.info and c.info.kind == "app" and c.connection_state == "connected" then
      if c.client_id == client_id then ids = { client_id } break end
      ids[#ids + 1] = c.client_id
    end
  end
  local selected = false
  for _, id in ipairs(ids) do
    local ok = rex.call("client.perform", { client_id = id, action = "session.select", args = { session_id = session_id } })
    selected = selected or ok ~= nil
  end
  return selected
end

-- Focus the session labeled with dir's folder name, or create it with a shell in dir.
function M.open(dir, client_id)
  local label = base(dir)
  local session_id
  for _, s in ipairs((rex.call("session.list", {}) or {}).sessions or {}) do
    if s.label == label then session_id = s.session_id break end
  end
  local created = session_id == nil
  if created then
    local res, err = rex.call("session.create", {
      label = label,
      initial_windows = { { layout = rex.layout.block({ flavor = "com.superlogical.terminal.shell", options = { cwd = dir } }) } },
    })
    if not res then return nil, err end
    session_id = res.session_id
  end
  return { session_id = session_id, created = created, path = dir, label = label, selected = M.select(session_id, client_id) }
end

-- Dock (T17b): one row per open Rex session: id, label, current, and the repo/worktree name + branch
-- line of its working dir. The branch comes from the status cache entry of the deepest cached path
-- that contains dir (no git on this path); a dir with no cache entry is "no git branch", no dir is "".
function M.session_row(session, dir, cache, current_id)
  local row = { id = session.session_id, label = session.label or "", current = session.session_id == current_id, name = "", branch = "" }
  if not dir then return row end
  local best
  for p in pairs(cache) do
    if (dir == p or dir:sub(1, #p + 1) == p .. "/") and (not best or #p > #best) then best = p end
  end
  row.name = base(best or dir)
  local c = best and cache[best]
  row.branch = M.branch_line(c and { branch = c.branch ~= "detached" and c.branch or nil, ahead = c.ahead, behind = c.behind, dirty = c.dirty and 1 or 0 } or nil)
  return row
end

-- The working dir of a session: its focused terminal block's pwd (OSC 7) or foreground process cwd,
-- else the first placed terminal block's (dock panes skipped).
local function session_dir(session_id)
  local view = rex.session.view({ session_id = session_id }) or {}
  local focused
  for _, w in ipairs(view.windows or {}) do
    if w.window_id == view.active_window_id then focused = w.focused_block_id end
  end
  local blocks = {}
  for _, b in ipairs((rex.call("session.list_blocks", { session_id = session_id }) or {}).blocks or {}) do
    if b.placement == "placed" and b.creator_name == "com.superlogical.terminal" and b.label ~= "dock" then
      table.insert(blocks, b.block_id == focused and 1 or #blocks + 1, b.block_id)
    end
  end
  local github = require("github")
  for _, id in ipairs(blocks) do
    local dir = github.block_dir(id)
    if dir and dir ~= "" then return (dir:gsub("(.)/+$", "%1")) end
  end
end

-- session_row for every open session, in session.list order; current = the caller's session.
function M.sessions(cache_path)
  local cache, current = M.read_cache(cache_path), (rex.session.view({}) or {}).session_id
  local rows = {}
  for _, s in ipairs((rex.call("session.list", {}) or {}).sessions or {}) do
    rows[#rows + 1] = M.session_row(s, session_dir(s.session_id), cache, current)
  end
  return rows
end

-- Split ratio that gives a side pane ~target columns (default 34, the dock; the GitHub panel uses 44)
-- of a window window_cols wide, within [0.12, 0.4] (rounded to 2 decimals); unknown width (0/nil) gives 0.4.
function M.dock_ratio(window_cols, target)
  if not window_cols or window_cols <= 0 then return 0.4 end
  local r = math.max(0.12, math.min(0.4, (target or 34) / window_cols))
  return math.floor(r * 100 + 0.5) / 100
end

return M
