-- Labels blocks with their git repo/worktree (or directory) name and marks
-- nonzero exits. Run: rex do rex/events.lua --all
local dir = debug.getinfo(1, "S").source:match("^@(.*)/[^/]*$") or "."
package.path = dir .. "/?.lua;" .. package.path
local lib = require("events_lib")

local names = {} -- block_id -> last label base name

-- repo_name returns the git toplevel's name for path, or path's basename.
local function repo_name(path)
  local r = rex.exec({ "git", "-C", path, "rev-parse", "--show-toplevel" }, { timeout = 2 })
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
