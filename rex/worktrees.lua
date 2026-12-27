-- Worktree picker: lists git worktrees of the repos under a root and opens a tab in one.
local M = {}

M.root = os.getenv("HOME") .. "/dev"

-- Return every worktree of the git repositories found under root, as picker items.
function M.list(root)
  root = root or M.root
  local found = rex.exec({ "find", root, "-maxdepth", "4", "-name", ".git", "-type", "d", "-prune" }, { timeout = 10 })
  if not found or not found.ok then return {} end
  local items, seen = {}, {}
  for gitdir in found.stdout:gmatch("[^\n]+") do
    local repo = gitdir:gsub("/%.git$", "")
    local r = rex.exec({ "git", "-C", repo, "worktree", "list", "--porcelain" }, { timeout = 5 })
    if r and r.ok then
      local path
      for line in r.stdout:gmatch("[^\n]+") do
        path = line:match("^worktree (.+)$") or path
        local branch = line:match("^branch refs/heads/(.+)$") or (line == "detached" and "detached")
        if path and branch and not seen[path] then
          seen[path] = true
          items[#items + 1] = {
            id = path,
            title = path:match("([^/]+)$") .. "  ·  " .. branch,
            subtitle = path,
            icon = "branch",
          }
        end
      end
    end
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
