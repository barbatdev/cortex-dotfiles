-- GitHub picker data (port of herdr refactoria-github model.js): gh JSON in, picker items out.
-- Pure functions take decoded `gh ... --json` output; collect() runs gh through rex.exec.
local M = {}

local TIMEOUT = 20
local PR_FIELDS = "number,title,url,isDraft,headRefName,author,mergeable,reviewDecision,statusCheckRollup,reviewRequests,latestReviews"
local ISSUE_FIELDS = "number,title,url,author,labels"
local RUN_FIELDS = "databaseId,displayTitle,workflowName,headBranch,status,conclusion,url"
local SEP = " · "

local function set(list)
  local s = {}
  for _, v in ipairs(list) do s[v] = true end
  return s
end
local FAIL = set({ "FAILURE", "ERROR", "TIMED_OUT", "STARTUP_FAILURE", "ACTION_REQUIRED" })
local SKIP = set({ "SKIPPED", "NEUTRAL", "CANCELLED", "STALE" })

local function list(x) return type(x) == "table" and x or nil end
local function login(a) return type(a) == "table" and a.login or "" end
local function join(parts)
  local out = {}
  for i = 1, table.maxn(parts) do
    local p = parts[i]
    if p and p ~= "" then out[#out + 1] = p end
  end
  return table.concat(out, SEP)
end
-- Sort keeping the original order on ties (table.sort is not stable).
local function stable_sort(items, less)
  for i, v in ipairs(items) do v._i = i end
  table.sort(items, function(a, b)
    if less(a, b) then return true end
    if less(b, a) then return false end
    return a._i < b._i
  end)
  for _, v in ipairs(items) do v._i = nil end
  return items
end

-- owner/name from an origin URL (ssh, https, or an ssh host alias).
function M.slug(url)
  local s = tostring(url or ""):gsub("%s+$", "")
  local m = s:match("[:/]([^/:%s]+/[^/%s]+)/?$")
  if not m then return nil end
  return (m:gsub("%.git$", ""))
end

-- One check (CheckRun or StatusContext) as pass | fail | pending | skip.
function M.check_state(c)
  if c.__typename == "StatusContext" then
    if FAIL[c.state] then return "fail" end
    return c.state == "SUCCESS" and "pass" or "pending"
  end
  if c.status ~= "COMPLETED" then return "pending" end
  if FAIL[c.conclusion] then return "fail" end
  if SKIP[c.conclusion] then return "skip" end
  return "pass"
end

-- A PR's checks: one state (a failure wins, then anything running) and counts.
function M.rollup(checks)
  local r = { state = "none", pass = 0, fail = 0, pending = 0, skip = 0 }
  for _, c in ipairs(list(checks) or {}) do
    local s = M.check_state(c)
    r[s] = r[s] + 1
  end
  if r.fail > 0 then r.state = "fail"
  elseif r.pending > 0 then r.state = "pending"
  elseif r.pass + r.skip > 0 then r.state = "pass" end
  return r
end

local REVIEW = { APPROVED = "approved", CHANGES_REQUESTED = "changes", REVIEW_REQUIRED = "review" }

-- The rollup as herdr's card word: "2 failing", "1 running", "5/5", "No checks yet".
local function check_word(ck)
  if ck.state == "fail" then return ck.fail .. " failing" end
  if ck.state == "pending" then return ck.pending .. " running" end
  if ck.state == "pass" then return ck.pass .. "/" .. ck.pass end
  return "No checks yet"
end

-- One open PR from `gh pr list --json`, with herdr's state word and group.
function M.pr_row(pr, me)
  local author = login(pr.author)
  local checks = M.rollup(pr.statusCheckRollup)
  local review = REVIEW[pr.reviewDecision] or ""
  local state
  if pr.isDraft then state = "Draft"
  elseif pr.mergeable == "CONFLICTING" then state = "Merge conflict"
  elseif review == "changes" then state = "Changes requested"
  elseif review == "approved" then
    state = (pr.mergeable == "MERGEABLE" and (checks.state == "pass" or checks.state == "none"))
      and "Approved · ready to merge" or "Approved"
  else state = "Awaiting review" end
  local group = "others"
  if me and me ~= "" then
    for _, r in ipairs(list(pr.reviewRequests) or {}) do
      if r.login == me then group = "requested" end
    end
    if group == "others" and author == me then group = "yours" end
  end
  return {
    number = pr.number, title = pr.title or "", url = pr.url, author = author, branch = pr.headRefName or "",
    review = review, checks = checks, state = state, group = group,
  }
end

local GROUP_RANK = { requested = 1, yours = 2, others = 3 }
local GROUP_LABEL = { requested = "review requested", yours = "yours" }
local NOTE_REASON = { review_requested = "review", mention = "mention", team_mention = "mention", assign = "assigned",
  author = "author", comment = "comment", ci_activity = "ci", state_change = "state", subscribed = "watching" }
local NOTE_RANK = { review = 0, mention = 1 }

-- The web page of a notification: its API subject url turned into a github.com one.
function M.notification_url(n)
  local repo = type(n.repository) == "table" and n.repository.html_url or nil
  local api = type(n.subject) == "table" and n.subject.url or nil
  local slug, kind, id
  if type(api) == "string" then
    slug, kind, id = api:match("^https://api%.github%.com/repos/([^/]+/[^/]+)/(%a+)/([^/?#]+)")
  end
  if slug then
    local base = "https://github.com/" .. slug
    if kind == "pulls" then return base .. "/pull/" .. id end
    if kind == "issues" then return base .. "/issues/" .. id end
    if kind == "commits" then return base .. "/commit/" .. id end
    if kind == "releases" then return base .. "/releases" end
  end
  return repo or "https://github.com/notifications"
end

local function run_row(r)
  local state, word = "pending", "Running"
  if r.status == "completed" then
    local c = tostring(r.conclusion or ""):upper()
    if FAIL[c] then state, word = "fail", "Failed"
    elseif SKIP[c] then state, word = "skip", c == "CANCELLED" and "Cancelled" or "Skipped"
    else state, word = "pass", "Passed" end
  end
  return { id = r.databaseId, title = r.displayTitle or "", workflow = r.workflowName or "", branch = r.headBranch or "",
    url = r.url, state = state, word = word }
end

-- Rows from raw gh JSON { prs, assigned, recent, runs, inbox }; a nil list (failed call) stays nil.
function M.model(raw, me)
  local m = { me = me }
  if list(raw.prs) then
    m.prs = {}
    for _, p in ipairs(raw.prs) do m.prs[#m.prs + 1] = M.pr_row(p, me) end
    stable_sort(m.prs, function(a, b) return GROUP_RANK[a.group] < GROUP_RANK[b.group] end)
  end
  if list(raw.assigned) or list(raw.recent) then
    -- Issues assigned to me, then recent open ones not already listed.
    m.issues = {}
    local seen = {}
    for _, i in ipairs(list(raw.assigned) or {}) do
      seen[i.number] = true
      m.issues[#m.issues + 1] = { issue = i, assigned = true }
    end
    for _, i in ipairs(list(raw.recent) or {}) do
      if not seen[i.number] then m.issues[#m.issues + 1] = { issue = i } end
    end
  end
  if list(raw.runs) then
    m.runs = {}
    for _, r in ipairs(raw.runs) do m.runs[#m.runs + 1] = run_row(r) end
  end
  if list(raw.inbox) then
    -- Review requests, then mentions, then the rest; newest first within each.
    m.inbox = {}
    for _, n in ipairs(raw.inbox) do
      local reason = NOTE_REASON[n.reason] or n.reason or ""
      m.inbox[#m.inbox + 1] = { reason = reason, title = type(n.subject) == "table" and n.subject.title or "",
        repo = type(n.repository) == "table" and n.repository.full_name or "", unread = n.unread == true,
        at = n.updated_at or "", url = M.notification_url(n) }
    end
    stable_sort(m.inbox, function(a, b)
      local ra, rb = NOTE_RANK[a.reason] or 2, NOTE_RANK[b.reason] or 2
      if ra ~= rb then return ra < rb end
      return a.at > b.at
    end)
  end
  return m
end

-- herdr's attention dot per section: something there needs the user.
function M.attention(m)
  local a = { prs = false, issues = false, ci = false, inbox = false }
  local branches = { main = true, master = true }
  for _, p in ipairs(m.prs or {}) do
    if p.group == "requested" then a.prs = true end
    if m.me and p.author == m.me then
      branches[p.branch] = true
      if p.checks.state == "fail" or p.review == "changes" then a.prs = true end
    end
  end
  -- CI: the latest run per workflow+branch failing, on main or a branch of mine.
  local latest = {}
  for _, r in ipairs(m.runs or {}) do
    local k = r.workflow .. "\0" .. r.branch
    if not latest[k] or (r.id or 0) > (latest[k].id or 0) then latest[k] = r end
  end
  for _, r in pairs(latest) do
    if r.state == "fail" and branches[r.branch] then a.ci = true end
  end
  for _, n in ipairs(m.inbox or {}) do if n.unread then a.inbox = true end end
  return a
end

local SECTIONS = {
  { "prs", "PRs", "Open · needs you first" },
  { "issues", "Issues", "Open · assigned to you first" },
  { "ci", "CI", "Recent workflow runs · failures counted" },
  { "inbox", "Inbox", "Participating · reviews first" },
}

-- The first picker: each section with its count ("?" when its gh call failed) and attention dot.
function M.sections(m)
  local dot = M.attention(m)
  local counts = { prs = m.prs and #m.prs, issues = m.issues and #m.issues, inbox = m.inbox and #m.inbox }
  if m.runs then
    counts.ci = 0
    for _, r in ipairs(m.runs) do if r.state == "fail" then counts.ci = counts.ci + 1 end end
  end
  local out = {}
  for _, s in ipairs(SECTIONS) do
    local id = s[1]
    local title = s[2] .. "  " .. (counts[id] and tostring(counts[id]) or "?")
    if dot[id] then title = title .. "  ●" end
    local item = { id = id, title = title, subtitle = s[3] }
    if m.errors and m.errors[id] then item.subtitle = m.errors[id] end
    out[#out + 1] = item
  end
  return out
end

-- The second picker: a section's rows as { id = url, title, subtitle }.
function M.items(m, section)
  local out = {}
  if section == "prs" then
    for _, p in ipairs(m.prs or {}) do
      out[#out + 1] = { id = p.url, title = "#" .. p.number .. " " .. p.title,
        subtitle = join({ GROUP_LABEL[p.group], p.author, check_word(p.checks), p.state }) }
    end
  elseif section == "issues" then
    for _, row in ipairs(m.issues or {}) do
      local i, labels = row.issue, {}
      for _, l in ipairs(list(i.labels) or {}) do labels[#labels + 1] = l.name end
      out[#out + 1] = { id = i.url, title = "#" .. i.number .. " " .. (i.title or ""),
        subtitle = join({ row.assigned and "assigned" or nil, login(i.author), table.concat(labels, ", ") }) }
    end
  elseif section == "ci" then
    for _, r in ipairs(m.runs or {}) do
      out[#out + 1] = { id = r.url, title = r.title, subtitle = join({ r.word, r.workflow, r.branch }) }
    end
  elseif section == "inbox" then
    for _, n in ipairs(m.inbox or {}) do
      out[#out + 1] = { id = n.url, title = n.title, subtitle = (n.unread and "● " or "") .. join({ n.reason, n.repo }) }
    end
  end
  return out
end

-- Last stderr line of a failed command, e.g. gh's "gh auth login" advice.
local function why(r, err)
  if not r then return err or "command failed" end
  local last = r.timed_out and "timed out" or r.stderr:gsub("%s+$", ""):match("([^\n]*)$")
  return (last ~= "" and last) or "gh failed"
end

local function gh(args)
  local argv = { "gh" }
  for _, a in ipairs(args) do argv[#argv + 1] = a end
  local r, err = rex.exec(argv, { timeout = TIMEOUT })
  if not r or not r.ok then return nil, why(r, err) end
  return rex.json.decode(r.stdout ~= "" and r.stdout or "null")
end

-- The git toplevel of dir and its GitHub owner/name (nil when origin is not on GitHub).
function M.repo_of(dir)
  local top = rex.exec({ "git", "-C", dir, "-c", "core.fsmonitor=false", "rev-parse", "--show-toplevel" }, { timeout = 5 })
  if not top or not top.ok then return nil, nil, "not a git repository: " .. dir end
  local root = top.stdout:gsub("%s+$", "")
  local o = rex.exec({ "git", "-C", root, "-c", "core.fsmonitor=false", "remote", "get-url", "origin" }, { timeout = 5 })
  return root, o and o.ok and M.slug(o.stdout) or nil
end

-- Ask GitHub (gh) about the repo at dir: the model plus repo, root and per-section errors.
function M.collect(dir)
  local root, repo, err = M.repo_of(dir)
  if not root then error(err, 0) end
  if not repo then error("origin is not a GitHub repository: " .. root, 0) end
  local me = rex.exec({ "gh", "api", "user", "--jq", ".login" }, { timeout = TIMEOUT })
  me = me and me.ok and me.stdout:gsub("%s+$", "") or nil
  local raw, errors = {}, {}
  local function load(key, section, args)
    local v, e = gh(args)
    raw[key] = v
    if e then errors[section] = e end
  end
  load("prs", "prs", { "pr", "list", "-R", repo, "--state", "open", "--limit", "20", "--json", PR_FIELDS })
  load("assigned", "issues", { "issue", "list", "-R", repo, "--assignee", "@me", "--state", "open", "--limit", "20", "--json", ISSUE_FIELDS })
  load("recent", "issues", { "issue", "list", "-R", repo, "--state", "open", "--limit", "20", "--json", ISSUE_FIELDS })
  load("runs", "ci", { "run", "list", "-R", repo, "--limit", "15", "--json", RUN_FIELDS })
  load("inbox", "inbox", { "api", "notifications?participating=true&per_page=30" })
  local m = M.model(raw, me ~= "" and me or nil)
  m.repo, m.root, m.errors = repo, root, errors
  return m
end

-- The working directory of a terminal block: what it reported (OSC 7), else its foreground process's.
function M.block_dir(block)
  local t = "com.superlogical.terminal"
  local p = rex.block.call(t, "pwd", { block_id = block })
  local url = type(p) == "table" and (p.pwd or p.url) or nil
  if type(url) == "string" and url ~= "" then
    local path = url:gsub("^file://[^/]*", ""):gsub("%%(%x%x)", function(h) return string.char(tonumber(h, 16)) end)
    return path
  end
  local proc = rex.block.call(t, "process", { block_id = block })
  return type(proc) == "table" and type(proc.foreground) == "table" and proc.foreground.cwd or nil
end

-- Open url with macOS `open` on the machine running the Rex server.
function M.open_url(url)
  local r, err = rex.exec({ "open", url }, { timeout = 10 })
  if not r or not r.ok then return nil, why(r, err) end
  return true
end

-- Check PR number out into a sibling worktree <root>-pr-<n>; returns its path. An existing one is
-- reused but checked out again (it may be on another commit); a new one is removed if gh fails.
function M.checkout_pr(root, number)
  local path = root .. "-pr-" .. number
  local exists = rex.exec({ "test", "-d", path }, { timeout = 5 })
  local created = not (exists and exists.ok)
  if created then
    local add = rex.exec({ "git", "-C", root, "-c", "core.fsmonitor=false", "worktree", "add", "--detach", path }, { timeout = 30 })
    if not add or not add.ok then return nil, why(add) end
  end
  local co = rex.exec({ "gh", "pr", "checkout", tostring(number) }, { cwd = path, timeout = 60 })
  if not co or not co.ok then
    if created then rex.exec({ "git", "-C", root, "-c", "core.fsmonitor=false", "worktree", "remove", "--force", path }, { timeout = 30 }) end
    return nil, why(co)
  end
  return path
end

return M
