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
