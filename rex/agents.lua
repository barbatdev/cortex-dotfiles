-- Agent navigation: lists panes whose programs report program_status (OSC 7501)
-- and builds dev layouts (agent + shell) for a worktree.
local M = {}

local TERMINAL = "com.superlogical.terminal"
local RANK = { blocked = 1, working = 2, done = 3, idle = 4 }

M.agents = { claude = { "claude" }, pi = { "pi" } }

local function rank(state) return RANK[state] or 5 end

-- Turn {block_id, label, records} entries into picker items, most urgent first
-- (blocked, working, done, idle, then anything else); ties keep block order.
function M.items(entries)
  local items = {}
  for i, e in ipairs(entries) do
    local best
    for _, r in ipairs(e.records or {}) do
      if not best or rank(r.state) < rank(best.state) then best = r end
    end
    if best then
      local msg = best.msg
      items[#items + 1] = {
        id = e.block_id,
        title = (best.app or "?") .. " · " .. (best.state or "?"),
        subtitle = (msg and msg ~= "") and msg or e.label,
        _rank = rank(best.state),
        _pos = i,
      }
    end
  end
  table.sort(items, function(a, b)
    if a._rank ~= b._rank then return a._rank < b._rank end
    return a._pos < b._pos
  end)
  for _, it in ipairs(items) do it._rank, it._pos = nil, nil end
  return items
end

-- Collect program_status of every placed terminal block in the current session.
function M.list()
  local res = rex.session.list_blocks({})
  local entries = {}
  for _, b in ipairs(res and res.blocks or {}) do
    if b.placement == "placed" and b.creator_name == TERMINAL then
      local st = rex.block.call(TERMINAL, "program_status", { block_id = b.block_id })
      if st and st.records and #st.records > 0 then
        entries[#entries + 1] = { block_id = b.block_id, label = b.label, records = st.records }
      end
    end
  end
  return M.items(entries)
end

-- Next (delta=1) or previous (delta=-1) id after current, wrapping; an unknown
-- current starts at the first (next) or last (previous) id. nil when ids is empty.
function M.step(ids, current, delta)
  local n = #ids
  if n == 0 then return nil end
  for i, id in ipairs(ids) do
    if id == current then return ids[(i - 1 + delta) % n + 1] end
  end
  return delta > 0 and ids[1] or ids[n]
end

-- The n-th id (1-based), or nil.
function M.nth(ids, n) return ids[n] end

-- Block ids of the agents in M.list() order.
function M.ids()
  local ids = {}
  for _, it in ipairs(M.list()) do ids[#ids + 1] = it.id end
  return ids
end

-- Focus a block and make its window active.
function M.focus(block_id)
  return rex.session.focus_block({ block_id = block_id })
end

-- Build the dev layout: agent on the left, shell on the right, both in dir.
function M.dev_layout(dir, agent)
  agent = agent or "claude"
  local command = M.agents[agent]
  if not command then return nil, "unknown agent: " .. tostring(agent) end
  local flavor = TERMINAL .. ".shell"
  return rex.layout.horizontal(0.6,
    rex.layout.block({ flavor = flavor, options = { cwd = dir, command = command } }),
    rex.layout.block({ flavor = flavor, options = { cwd = dir } }))
end

return M
