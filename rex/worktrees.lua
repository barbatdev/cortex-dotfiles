-- Worktree picker: lists git worktrees of the repos under a root and opens a tab in one.
local M = {}

M.root = os.getenv("HOME") .. "/dev"

-- Every worktree of the git repositories found under root: { path, branch, main } where main is
-- the repo's main checkout (first entry of `git worktree list`); branch is "detached" when detached.
function M.scan(root)
  root = root or M.root
  local found = rex.exec({ "find", root, "-maxdepth", "4", "-name", ".git", "-type", "d", "-prune" }, { timeout = 10 })
  if not found or not found.ok then return {} end
  local list, seen = {}, {}
  for gitdir in found.stdout:gmatch("[^\n]+") do
    local repo = gitdir:gsub("/%.git$", "")
    local r = rex.exec({ "git", "-C", repo, "worktree", "list", "--porcelain" }, { timeout = 5 })
    if r and r.ok then
      local path, main
      for line in r.stdout:gmatch("[^\n]+") do
        local wt = line:match("^worktree (.+)$")
        if wt then path, main = wt, main or wt end
        local branch = line:match("^branch refs/heads/(.+)$") or (line == "detached" and "detached")
        if path and branch and not seen[path] then
          seen[path] = true
          list[#list + 1] = { path = path, branch = branch, main = main }
        end
      end
    end
  end
  return list
end

-- Return every worktree of the git repositories found under root, as picker items.
function M.list(root)
  local items = {}
  for _, w in ipairs(M.scan(root)) do
    items[#items + 1] = {
      id = w.path,
      title = w.path:match("([^/]+)$") .. "  ·  " .. w.branch,
      subtitle = w.path,
      icon = "branch",
    }
  end
  table.sort(items, function(a, b) return a.id < b.id end)
  return items
end

-- Open a new tab (window) in dir.
function M.open(dir)
  return rex.session.new_window({
    layout = rex.layout.block({ flavor = "com.superlogical.terminal.shell", options = { cwd = dir } }),
  })
end

return M
