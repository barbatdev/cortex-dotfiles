-- Pure helpers for rex/events.lua (T4, odd/tasks/rex-limits.md).
local M = {}

-- url_to_path turns a file:// URL (with optional host) into a decoded path.
function M.url_to_path(url)
  local path = url:gsub("^file://[^/]*", "")
  return (path:gsub("%%(%x%x)", function(hex) return string.char(tonumber(hex, 16)) end))
end

-- basename returns the last path component, ignoring a trailing slash.
function M.basename(path)
  return path:match("([^/]+)/?$") or path
end

-- format_label returns the label, with "✗ code" appended for a nonzero exit.
function M.format_label(name, exit_code)
  if exit_code and exit_code ~= 0 then
    return name .. " \226\156\151 " .. tostring(exit_code)
  end
  return name
end

return M
