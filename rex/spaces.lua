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
  local tmp = path .. ".tmp"
  local f, err = io.open(tmp, "w")
  if not f then return nil, err end
  f:write(rex.json.encode(data))
  f:close()
  return os.rename(tmp, path)
end

-- One worktree's cache entry from `git status`, or nil when git cannot answer (folder gone, timeout).
function M.status(path)
  local r = rex.exec({ "git", "-C", path, "--no-optional-locks", "status", "--porcelain=v2", "--branch" }, { timeout = 3 })
  if not (r and r.ok) then return nil end
  local g = M.parse_status(r.stdout)
  return { branch = g.branch or "detached", ahead = g.ahead, behind = g.behind, dirty = g.dirty > 0, at = os.time() }
end

-- Refresh the entries of paths, keeping the rest of the cache.
function M.refresh(paths, cache_path)
  local cache = M.read_cache(cache_path)
  for _, p in ipairs(paths) do cache[p] = M.status(p) end
  return M.write_cache(cache, cache_path)
end

-- Rebuild the whole cache from every worktree under root (drops worktrees that are gone).
function M.refresh_all(root, cache_path)
  local cache = {}
  for _, w in ipairs(worktrees.scan(root)) do cache[w.path] = M.status(w.path) end
  return M.write_cache(cache, cache_path)
end

-- refresh_all for long-running scripts: 10 worktrees per tick so event handlers (and termination)
-- are not blocked for the ~7 s a full pass takes; one run at a time.
local batching = false
function M.refresh_all_batched(root, cache_path)
  if batching then return end
  batching = true
  local list, cache, i = worktrees.scan(root), {}, 0
  local function step()
    for _ = 1, 10 do
      i = i + 1
      if i > #list then batching = false; pcall(M.write_cache, cache, cache_path); return end
      cache[list[i].path] = M.status(list[i].path)
    end
    rex.after(0.05, step)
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

return M
