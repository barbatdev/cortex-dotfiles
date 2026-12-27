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
