-- Space picker (port of herdr refactoria-spaces): repos under ~/dev with their worktrees grouped under
-- the main checkout, branch, ahead/behind and an uncommitted marker. A space is a Rex session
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

-- Every worktree under root with its git status (one `git status` per worktree). Worktrees git
-- cannot answer for (a prunable entry whose folder is gone, a timeout) are left out: not a space.
function M.list(root)
  local entries = {}
  for _, w in ipairs(worktrees.scan(root)) do
    local r = rex.exec({ "git", "-C", w.path, "--no-optional-locks", "status", "--porcelain=v2", "--branch" }, { timeout = 3 })
    if r and r.ok then entries[#entries + 1] = { path = w.path, main = w.main, git = M.parse_status(r.stdout) } end
  end
  return M.items(entries)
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
