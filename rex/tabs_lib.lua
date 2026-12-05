-- Window auto-naming "Program · context" (T11, odd/tasks/rex-limits.md): a pure port of
-- herdr/desktop/mods/refactoria-tabs/naming.js. rex/events.lua gathers the inputs.
local M = {}

local APPS = { ["gentle-shell"] = "Pi", pi = "Pi", ["claude-code"] = "Claude", claude = "Claude", codex = "Codex" }
local MAX = 32
local SEP = " \194\183 " -- " · "
local CHAR = "[%z\1-\127\194-\244][\128-\191]*"

local function chars(s)
  local out = {}
  for c in s:gmatch(CHAR) do out[#out + 1] = c end
  return out
end

-- Control and format characters out, whitespace collapsed.
local function plain(s)
  if s == nil or s == false then return "" end
  s = tostring(s)
  s = s:gsub("[%z\1-\31\127]", " ")
  s = s:gsub("\194[\128-\159]", " ")                   -- C1 controls
  s = s:gsub("\226\128[\139-\143\168-\174]", " ")      -- U+200B-200F, U+2028-202E
  s = s:gsub("\226\129[\160-\164]", " ")               -- U+2060-2064
  s = s:gsub("\239\187\191", " ")                      -- U+FEFF
  return (s:gsub("%s+", " "):gsub("^ ", ""):gsub(" $", ""))
end

local function cap(s) return (s:gsub("^%l", string.upper)) end

-- truncate cuts s to max characters (code points) with "…".
function M.truncate(s, max)
  max = max or MAX
  local cs = chars(plain(s))
  if #cs <= max then return table.concat(cs) end
  return (table.concat(cs, "", 1, max - 1):gsub("%s+$", "")) .. "\226\128\166"
end

-- program_label: the reported app first, then the program table.
-- program = { key, name, shell } describes the foreground process.
function M.program_label(o)
  local app, program = o.app or nil, o.program or {}
  local key = tostring(app or ""):lower()
  if APPS[key] then return APPS[key] end
  local pkey = tostring(program.key or ""):lower()
  if APPS[pkey] then return APPS[pkey] end
  if program.shell then return plain(program.name) ~= "" and plain(program.name) or "shell" end
  local label = cap(plain(app or program.name or ""))
  return label ~= "" and label or "Terminal"
end

local PI_PREFIX = "^\207\128%s*[-\194\183:]+%s*" -- "π - ", "π · ", "π: "
local function strip_pi(s)
  s = s:gsub("^\207\128%s*\226\128\147%s*", "") -- "π – "
  return (s:gsub(PI_PREFIX, ""))
end

-- Leading symbols, punctuation and spinners (no \p{L} in Lua: ASCII non-alphanumerics and
-- U+2000-U+2BFF / U+1F000+ symbol blocks).
local function strip_symbols(s)
  while true do
    local c = s:match("^" .. CHAR)
    if not c then return s end
    local b = c:byte(1)
    local sym = (#c == 1 and not c:match("%w")) or (#c == 3 and b == 226 and c:byte(2) >= 128 and c:byte(2) <= 175) or (#c == 4 and b == 240 and c:byte(2) == 159)
    if not sym then return s end
    s = s:sub(#c + 1)
  end
end

-- A terminal title that says something: not a path, user@host, the program itself or empty.
local function telling(title, program)
  local p = plain(title)
  local raw = plain(strip_symbols(strip_pi(p)))
  if raw == "" or p:match("^[~/]") or p:match("^%a:\\") or raw:find("@", 1, true) then return "" end
  if raw:lower() == program:lower() then return "" end
  return raw
end

local function basename(p)
  p = plain(p)
  local b = p:gsub("[/\\]+$", ""):match("([^/\\]+)$")
  return b or (p ~= "" and "/" or "")
end

-- context_label: shells show their cwd folder; Pi its session title; others a telling title;
-- all fall back to `space` (in Rex: the git repo/worktree name of the cwd).
function M.context_label(o)
  if o.shell then
    local b = basename(o.cwd)
    return b ~= "" and b or plain(o.space)
  end
  if o.program == "Pi" then
    local raw = plain(o.title)
    local session = raw:match(PI_PREFIX) and plain(strip_pi(raw)) or ""
    return session ~= "" and session or plain(o.space)
  end
  local t = telling(o.title, o.program)
  return t ~= "" and t or plain(o.space)
end

-- tab_name: the whole name for a window's lead block, or "".
function M.tab_name(o)
  local prog = M.program_label(o)
  local shell = o.program and o.program.shell and not o.app
  local ctx = M.truncate(M.context_label{ program = prog, title = o.title, cwd = o.cwd, space = o.space, shell = shell })
  return M.truncate(ctx ~= "" and (prog .. SEP .. ctx) or prog, 48)
end

-- A window this script may name: Rex's default label ("Window <id suffix>"), empty, the
-- terminal title, or the name this script set last. A label the person chose stays.
local function auto_named(window, last, title)
  local label = window.label or ""
  if last ~= nil and label == last then return true end
  local default = "Window " .. tostring(window.id or ""):sub(-8)
  return label == "" or label == default or (title ~= nil and (label == title or label == plain(title)))
end

function M.should_rename(o)
  if not o.window or not o.computed or o.computed == "" or o.window.label == o.computed then return false end
  return auto_named(o.window, o.last, o.title)
end

local function is_agent(p)
  local key = tostring((p.program or {}).key or ""):lower()
  return (p.app and true or false) or APPS[key] ~= nil
end

-- Windows of one session that would read the same get the most telling difference: the block
-- labels, else the lead blocks' git branches (when every one is set and all differ), else
-- " · 2", " · 3" in window order. The suffix always stays visible.
local function distinct(named)
  local groups, order = {}, {}
  for _, n in ipairs(named) do
    if not groups[n.computed] then groups[n.computed] = {}; order[#order + 1] = n.computed end
    table.insert(groups[n.computed], n)
  end
  local out = {}
  for _, key in ipairs(order) do
    local group = groups[key]
    if #group == 1 then
      out[#out + 1] = { window = group[1].window, name = key }
    else
      local by
      for _, field in ipairs({ "name", "branch" }) do
        local seen, ok, vals = {}, true, {}
        for i, n in ipairs(group) do
          local v = plain(n.lead[field])
          if v == "" or seen[v] then ok = false; break end
          seen[v] = true; vals[i] = v
        end
        if ok then by = vals; break end
      end
      for i, n in ipairs(group) do
        local extra = by and M.truncate(by[i], 24) or (i > 1 and tostring(i) or "")
        local name = key
        if extra ~= "" then
          local suffix = SEP .. extra
          name = M.truncate(key, 48 - #chars(suffix)) .. suffix
        end
        out[#out + 1] = { window = n.window, name = name }
      end
    end
  end
  return out
end

-- plan_renames: one naming pass over a session's windows.
--   windows = { { id, label, panes = { { focused, app, program, title, cwd, space, name, branch } } } }
--   last    = { [window_id] = name this script set }, updated in place and returned.
--   live    = optional set of window ids still open; other entries of `last` are forgotten.
-- Lead block: the focused agent, else the first agent, else the focused block, else the first.
-- A window whose data throws is skipped so the others still get named.
function M.plan_renames(o)
  local last = type(o.last) == "table" and o.last or {}
  local named, renames = {}, {}
  for _, w in ipairs(o.windows or {}) do
    pcall(function()
      local panes, lead = w.panes or {}, nil
      for _, p in ipairs(panes) do if is_agent(p) and p.focused then lead = p; break end end
      if not lead then for _, p in ipairs(panes) do if is_agent(p) then lead = p; break end end end
      if not lead then for _, p in ipairs(panes) do if p.focused then lead = p; break end end end
      lead = lead or panes[1]
      if not lead then return end
      local computed = M.tab_name{ app = lead.app or nil, program = lead.program, title = lead.title, cwd = lead.cwd, space = lead.space }
      if computed == "" or not auto_named(w, last[w.id], lead.title) then return end
      named[#named + 1] = { window = w, lead = lead, computed = computed }
    end)
  end
  for _, d in ipairs(distinct(named)) do
    if d.window.label ~= d.name then
      last[d.window.id] = d.name
      renames[#renames + 1] = { id = d.window.id, name = d.name }
    end
  end
  if o.live then for id in pairs(last) do if not o.live[id] then last[id] = nil end end end
  return { renames = renames, last = last }
end

-- Persist exact applied names, not inferred patterns: a fresh watcher must distinguish
-- its predecessor's labels from personal labels. Each session has its own file.
function M.state_path(sid)
  local home = os.getenv("XDG_STATE_HOME")
  if not home or home == "" then home = (os.getenv("HOME") or ".") .. "/.local/state" end
  local key = tostring(sid):gsub(".", function(c) return ("%02x"):format(c:byte()) end)
  return home .. "/cortex/rex-tabs/" .. key .. ".json"
end

function M.read_names(sid)
  local f = io.open(M.state_path(sid), "r")
  if not f then return {} end
  local text = f:read("*a")
  f:close()
  local ok, data = pcall(rex.json.decode, text)
  if not ok or type(data) ~= "table" or data.version ~= 1 or type(data.names) ~= "table" then return {} end
  local names = {}
  for id, name in pairs(data.names) do
    if type(id) == "string" and type(name) == "string" then names[id] = name end
  end
  return names
end

function M.write_names(sid, names)
  local path = M.state_path(sid)
  local ok, text = pcall(rex.json.encode, { version = 1, names = names })
  if not ok then return nil, text end
  local r = rex.exec({ "mkdir", "-p", path:match("^(.*)/[^/]*$") }, { timeout = 2 })
  if not r or r.code ~= 0 then return nil, "cannot create tab state directory" end
  local tmp = ("%s.%d-%s-%d.tmp"):format(path, os.time(), tostring({}):match("%x+$") or "", math.random(1, 1e9))
  local f, err = io.open(tmp, "w")
  if not f then return nil, err end
  local wrote, write_err = f:write(text)
  local closed, close_err = f:close()
  if not wrote or not closed then os.remove(tmp); return nil, write_err or close_err end
  local renamed, rename_err = os.rename(tmp, path)
  if not renamed then os.remove(tmp) end
  return renamed, rename_err
end

return M
