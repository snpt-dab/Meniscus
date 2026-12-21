local ADDON, ns = ...
local CreateFrame = ns.CreateFrame
local T = ns.Theme

-- Resource monitor: how heavy is Meniscus?
--   /men perf          toggle a small live readout (memory, churn, CPU, FPS)
--   /men perf report   print a summary + the slowest timed jobs
--   /men perf reset    clear the timed-job stats
--   /men perf gc       full garbage collect, then show retained memory
-- A sample is logged every 60s into MinimalUIDB.perf (readable from the
-- SavedVariables file after /reload or logout), with peaks and job timings.
--
-- ns.Timed(label, fn, ...) wraps periodic work (skin passes, menu watchers)
-- so their cost shows up per job. debugprofilestop is cheap; always on.

local now = debugprofilestop
local stats = {}
ns.perfStats = stats

-- Also counts what the job allocated (the Lua heap's growth across the
-- call; a collection running in the middle shows as a drop and is skipped).
local gcCount = collectgarbage
function ns.Timed(label, fn, ...)
    local k0 = gcCount("count")
    local t0 = now()
    local a, b, c = fn(...)
    local dt = now() - t0
    local dk = gcCount("count") - k0
    local s = stats[label]
    if not s then s = { n = 0, ms = 0, max = 0, kb = 0 }; stats[label] = s end
    s.n = s.n + 1
    s.ms = s.ms + dt
    if dt > s.max then s.max = dt end
    if dk > 0 then s.kb = s.kb + dk end
    return a, b, c
end

-- ── Trace mode ────────────────────────────────────────────────────────────
-- /men perf trace (then /reload): every OnUpdate and OnEvent handler the
-- addon sets from then on is wrapped in ns.Timed, labelled with the file
-- and line that set it ("Orbs.lua:1164 OnUpdate"). The job list then shows
-- time and memory for each handler, which is how a cost that isn't in any
-- hand-timed job gets found. It adds a little overhead to everything, so it
-- is off unless asked for; run it again to turn it off.
-- (How: our frames are made through ns.CreateFrame, which hands each one
-- here for a post-hook on its own SetScript. Nothing shared is hooked: an
-- earlier version hooked SetScript for every frame in the game, and with
-- that on the client stopped answering key presses.)
local SCRIPTS = { "OnUpdate", "OnEvent" }
local function installTrace(early, sites)
    local wrapping = false
    local function wrap(self, script, handler, label)
        wrapping = true
        pcall(self.SetScript, self, script, function(...) return ns.Timed(label, handler, ...) end)
        wrapping = false
    end
    local function site(stack)
        if type(stack) ~= "string" then return nil end
        for file, line in stack:gmatch("Meniscus[/\\]([%w_]+%.lua)[^:]*:(%d+)") do
            if file ~= "Perf.lua" and file ~= "Core.lua" then return file .. ":" .. line end
        end
    end
    local function hook(self, script, handler)
        if wrapping or type(handler) ~= "function" or (script ~= "OnUpdate" and script ~= "OnEvent") then return end
        local at = site(debugstack(2, 6, 0))
        if at then wrap(self, script, handler, at .. " " .. script) end
    end
    function ns.traceFrame(f)
        if type(f) ~= "table" or f.__muiTraced or not f.SetScript then return end
        f.__muiTraced = true
        pcall(hooksecurefunc, f, "SetScript", hook)
    end
    -- Frames made while the files were loading: hook them, and wrap the
    -- handlers they already have (labelled by where the frame was made).
    for i, f in ipairs(early or {}) do
        local at = site(sites and sites[i])
        if at then
            ns.traceFrame(f)
            for _, script in ipairs(SCRIPTS) do
                local ok, h = pcall(f.GetScript, f, script)
                if ok and type(h) == "function" then wrap(f, script, h, at .. " " .. script .. " (frame)") end
            end
        end
    end
    ns.perfTracing = true
end
local traceBoot = CreateFrame("Frame")
traceBoot:RegisterEvent("ADDON_LOADED")
traceBoot:SetScript("OnEvent", function(self, _, name)
    if name ~= ADDON then return end
    self:UnregisterAllEvents()
    local early, sites = ns.madeFrames, ns.madeSites
    ns.madeFrames, ns.madeSites = nil, nil
    if MinimalUIDB and MinimalUIDB.perfTrace then
        local ok, err = pcall(installTrace, early, sites)
        if not ok then ns:Print("Perf trace could not start: " .. tostring(err)) end
    end
end)

-- ── Measurements ──────────────────────────────────────────────────────────
local updateMem = _G.UpdateAddOnMemoryUsage or (C_AddOns and C_AddOns.UpdateAddOnMemoryUsage)
local getMem = _G.GetAddOnMemoryUsage or (C_AddOns and C_AddOns.GetAddOnMemoryUsage)

local function memKB()
    if not (updateMem and getMem) then return nil end
    pcall(updateMem)
    local ok, kb = pcall(getMem, ADDON)
    if ok and type(kb) == "number" then return kb end
end

-- CPU, ms per frame. Modern clients have an always-on profiler; older ones
-- need the scriptProfile CVar (which slows everything, so off by default).
local P = _G.C_AddOnProfiler
local M = _G.Enum and _G.Enum.AddOnProfilerMetric
local function cpu()
    if P and M and P.GetAddOnMetric and (not P.IsEnabled or P.IsEnabled()) then
        local ok1, recent = pcall(P.GetAddOnMetric, ADDON, M.RecentAverageTime)
        local ok2, peak = pcall(P.GetAddOnMetric, ADDON, M.PeakTime)
        local ok3, all = pcall(P.GetOverallMetric, M.RecentAverageTime)
        if ok1 and type(recent) == "number" then
            return recent, ok2 and peak or nil, ok3 and all or nil, "profiler"
        end
    end
    if _G.GetCVar and GetCVar("scriptProfile") == "1" and _G.GetAddOnCPUUsage then
        pcall(UpdateAddOnCPUUsage)
        local ok, total = pcall(GetAddOnCPUUsage, ADDON) -- ms since reload
        if ok and type(total) == "number" then return nil, nil, nil, "scriptProfile", total end
    end
    return nil, nil, nil, "none"
end

local function fmtKB(kb)
    if not kb then return "?" end
    if kb >= 1024 then return string.format("%.1f MB", kb / 1024) end
    return string.format("%d KB", kb)
end

-- Colors: fine / worth a look / heavy.
local OK, WARN, BAD = "|cff8fd19e", "|cffe6c26b", "|cffe57373"
local function grade(v, warn, bad) return (v >= bad and BAD) or (v >= warn and WARN) or OK end

-- ── Log ───────────────────────────────────────────────────────────────────
local session = { start = GetTime and GetTime() or 0 }
local lastMem, lastT, churn = nil, nil, 0
-- Per logged minute: memory grown, the highest one-interval rate, seconds
-- in combat, and which of our windows were seen open.
local minute = { grown = 0, peak = 0, t0 = nil, combat = 0, n = 0, wins = {} }
local WATCH = { "MinimalUIBags", "MinimalUICharacter", "MinimalUISpellbook", "MinimalUIQuestLog", "MinimalUIDialog",
                "MinimalUIMerchant", "MinimalUITrainer", "MinimalUIProfessions", "MinimalUIProfessionsBook",
                "MinimalUIBank", "MinimalUIMail", "MinimalUIInspect", "MinimalUILoot", "MinimalUIPanel",
                "WorldMapFrame", "CollectionsJournal", "SocialUIFrame", "CharacterFrame", "CommunitiesFrame" }

local function db()
    if not MinimalUIDB then return end
    local p = MinimalUIDB.perf
    if type(p) ~= "table" or p.session ~= session.id then
        p = { session = session.id, started = date("%Y-%m-%d %H:%M"), samples = {}, peakMem = 0, peakCPU = 0,
              traced = ns.perfTracing or false }
        MinimalUIDB.perf = p
    end
    return p
end

local function sample()
    local kb = memKB()
    local t = GetTime()
    if kb and lastMem and t > lastT then
        local d = (kb - lastMem) / (t - lastT)
        if d >= 0 then
            churn = d -- a drop is the GC; keep the last growth rate
            minute.grown = minute.grown + (kb - lastMem)
            if d > minute.peak then minute.peak = d end
        end
    end
    lastMem, lastT = kb, t
    minute.t0 = minute.t0 or t
    minute.n = minute.n + 1
    if InCombatLockdown() then minute.combat = minute.combat + 1 end
    for i = 1, #WATCH do
        local f = _G[WATCH[i]]
        if f and f.IsShown and f:IsShown() and f:GetAlpha() > 0.05 then minute.wins[WATCH[i]] = true end
    end
    local recent, peak = cpu()
    return kb, recent, peak
end

-- What the recorder ("/men record", Probe.lua) holds. Its lines are kept
-- in memory whole and written out at every reload and logout. Found on
-- 2026-12-02 at 138,000 lines over fifteen characters: 11.4 MB of the
-- addon's 21 MB (82 bytes a line, measured in a Lua heap), and five of the
-- saved file's six megabytes, with nothing on screen saying so. So the
-- readout, the report and the saved record all say it now.
local RECORD_LINE_KB = 82 / 1024
local function recorderLines()
    local j = MinimalUIDB and MinimalUIDB.journal
    if type(j) ~= "table" then return 0 end
    local n = 0
    for _, list in pairs(j) do
        if type(list) == "table" then n = n + #list end
    end
    return n
end

local function snapshotJobs(p)
    p.jobs = {}
    for label, s in pairs(stats) do
        p.jobs[label] = string.format("%d runs, %.2f ms avg, %.2f ms max, %.0f ms total, %.0f KB allocated (%.1f per run)",
            s.n, s.ms / math.max(s.n, 1), s.max, s.ms, s.kb or 0, (s.kb or 0) / math.max(s.n, 1))
    end
end

local function logSample()
    local p = db()
    if not p then return end
    local kb, recent, peak = sample()
    -- Churn: the average over the logged minute and the worst single
    -- interval in it (1 s while the readout is open, else the whole minute).
    local span = math.max(1, GetTime() - (minute.t0 or GetTime()))
    local tags = ""
    if minute.n > 0 and minute.combat > 0 then
        tags = tags .. string.format("  combat %.0f%%", minute.combat / minute.n * 100)
    end
    for name in pairs(minute.wins) do tags = tags .. "  " .. name:gsub("^MinimalUI", "") end
    table.insert(p.samples, string.format("%s  mem %s  churn avg %.1f peak %.1f KB/s  cpu %s ms/frame  fps %.0f%s",
        date("%H:%M"), fmtKB(kb), minute.grown / span, minute.peak,
        recent and string.format("%.3f", recent) or "n/a", GetFramerate(), tags))
    minute.grown, minute.peak, minute.t0, minute.combat, minute.n = 0, 0, GetTime(), 0, 0
    wipe(minute.wins)
    session.logged = GetTime()
    while #p.samples > 120 do table.remove(p.samples, 1) end
    if kb and kb > p.peakMem then p.peakMem = math.floor(kb) end
    if peak and peak > p.peakCPU then p.peakCPU = peak end
    p.recorder = recorderLines()
    snapshotJobs(p)
end

local boot = CreateFrame("Frame")
boot:RegisterEvent("PLAYER_LOGIN")
boot:RegisterEvent("PLAYER_LOGOUT")
boot:SetScript("OnEvent", function(_, event)
    if event == "PLAYER_LOGIN" then
        session.id = tostring(time())
        db()
        C_Timer.After(5, logSample)
        C_Timer.NewTicker(60, logSample)
    else
        local p = db()
        if p then snapshotJobs(p) end
    end
end)

-- ── Readout ───────────────────────────────────────────────────────────────
local box
-- The commands, as the readout's buttons run them too (report is further
-- down, hence the forward name).
local report
local function toggleTrace()
    MinimalUIDB.perfTrace = not MinimalUIDB.perfTrace or nil
    ns:Print("Handler tracing " .. (MinimalUIDB.perfTrace and "ON" or "off") .. ". /reload to apply. (/men perf shows whether it is running.)")
end
local function resetJobs()
    wipe(stats)
    ns:Print("Timed-job stats cleared.")
end
local function collect()
    local before = memKB()
    pcall(collectgarbage, "collect")
    local after = memKB()
    ns:Print(string.format("After a full collect: %s (was %s).", fmtKB(after), fmtKB(before)))
end
local PILL_H, PILL_GAP = 20, 4
local function buildBox()
    box = CreateFrame("Frame", "MinimalUIPerf", UIParent)
    box:Hide() -- new frames start shown; the toggle below would hide it at once
    box:SetSize(210, 92)
    box:SetFrameStrata("HIGH")
    box:SetClampedToScreen(true)
    box:SetMovable(true)
    box:EnableMouse(true)
    box:RegisterForDrag("LeftButton")
    box:SetScript("OnDragStart", box.StartMoving)
    box:SetScript("OnDragStop", function(self)
        self:StopMovingOrSizing()
        local p, _, rp, x, y = self:GetPoint()
        MinimalUIDB.perfPos = { p, rp, x, y }
    end)
    local pos = MinimalUIDB.perfPos
    if pos then box:SetPoint(pos[1], UIParent, pos[2], pos[3], pos[4]) else box:SetPoint("TOPLEFT", 20, -200) end
    ns.RoundedRect(box, -8, 0, 8, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(box, -7, 1, 7, 0.06, 0.06, 0.07, 0.95)
    local title = box:CreateFontString(nil, "OVERLAY")
    ns:SetFont(title, 11, "", true)
    title:SetTextColor(unpack(T.textDim))
    title:SetPoint("TOPLEFT", 10, -8)
    title:SetText("Meniscus resources")
    box.body = box:CreateFontString(nil, "OVERLAY")
    ns:SetFont(box.body, 11)
    box.body:SetTextColor(unpack(T.text))
    box.body:SetPoint("TOPLEFT", 10, -24)
    box.body:SetJustifyH("LEFT")
    box.body:SetSpacing(2)
    -- Buttons for the commands, in two rows along the bottom. The trace
    -- button names what it will do; Reload lights up while a trace change
    -- is waiting for one.
    local acc = 1
    local function soon() acc = 1 end -- redraw at once after a press
    local function pill(label, fn)
        return ns.Pill(box, label, function() fn(); soon() end, { h = PILL_H, font = 10, pad = 16, minW = 36, ring = true, dimIdle = true })
    end
    box.trace = pill("Start trace", toggleTrace)
    box.reload = pill("Reload", function() pcall(_G.ReloadUI or (C_UI and C_UI.Reload)) end)
    box.report = pill("Report", function() report() end)
    box.reset = pill("Reset", resetJobs)
    box.gc = pill("Collect", collect)
    box.reset:SetPoint("BOTTOMLEFT", 10, 10)
    box.gc:SetPoint("LEFT", box.reset, "RIGHT", PILL_GAP, 0)
    box.report:SetPoint("LEFT", box.gc, "RIGHT", PILL_GAP, 0)
    box.trace:SetPoint("BOTTOMLEFT", box.reset, "TOPLEFT", 0, PILL_GAP)
    box.reload:SetPoint("LEFT", box.trace, "RIGHT", PILL_GAP, 0)
    box:SetScript("OnUpdate", function(self, dt)
        acc = acc + dt
        if acc < 1 then return end
        acc = 0
        local kb, recent, peak = sample()
        local _, _, all, src, total = cpu()
        local lines = {}
        lines[1] = "Memory  " .. (kb and grade(kb, 8192, 16384) or "") .. fmtKB(kb) .. "|r"
        lines[2] = "Churn   " .. grade(churn, 50, 200) .. string.format("%.1f KB/s", churn) .. "|r"
        if recent then
            local share = (all and all > 0) and string.format("  (%.0f%% of addons)", recent / all * 100) or ""
            lines[3] = "CPU     " .. grade(recent, 0.5, 2) .. string.format("%.3f ms/frame", recent) .. "|r" .. share
            lines[4] = "Peak    " .. (peak and string.format("%.1f ms", peak) or "?")
        elseif src == "scriptProfile" then
            lines[3] = string.format("CPU     %.0f ms since reload", total or 0)
        else
            lines[3] = "CPU     n/a on this client"
        end
        local fps = GetFramerate()
        table.insert(lines, "FPS     " .. grade(-fps, -50, -25) .. string.format("%.0f", fps) .. "|r")
        -- What is being recorded, so a measuring session can be trusted:
        -- is the trace really on (it only changes at a reload), how long
        -- this record has run (a reload starts it over), how many jobs
        -- have been timed, and when the last minute's sample was saved.
        local want, have = MinimalUIDB and MinimalUIDB.perfTrace and true or false, ns.perfTracing and true or false
        local trace
        if have and want then trace = OK .. "on|r"
        elseif have then trace = WARN .. "on (off after /reload)|r"
        elseif want then trace = WARN .. "off (on after /reload)|r"
        else trace = "|cff8a8a92off|r" end
        table.insert(lines, " ")
        table.insert(lines, "Trace   " .. trace)
        local ran = GetTime() - session.start
        local need = 15 * 60
        table.insert(lines, "Record  " .. (ran >= need and OK or WARN) .. string.format("%d:%02d", math.floor(ran / 60), math.floor(ran % 60))
            .. "|r" .. (ran < need and "  (15 min wanted)" or "  (enough to read)"))
        local jobs = 0
        for _ in pairs(stats) do jobs = jobs + 1 end
        table.insert(lines, "Jobs    " .. jobs .. " timed")
        local p = MinimalUIDB and MinimalUIDB.perf
        local n = p and p.samples and #p.samples or 0
        table.insert(lines, "Samples " .. n .. (session.logged and string.format("  (last %d s ago)", GetTime() - session.logged) or ""))
        local held = recorderLines()
        if held > 20000 then
            table.insert(lines, WARN .. string.format("Recorder %.0f MB|r  (/men record)", held * RECORD_LINE_KB / 1024))
        end
        if InCombatLockdown() then table.insert(lines, WARN .. "In combat|r") end
        self.body:SetText(table.concat(lines, "\n"))
        local label = want and "Stop trace" or "Start trace"
        if self.traceLabel ~= label then self.traceLabel = label; self.trace:SetLabel(label) end
        local waiting = want ~= have
        if self.reload.primary ~= waiting then self.reload.primary = waiting; self.reload:Repaint() end
        -- (the height likewise: it keeps the most lines it has had, so the
        -- "In combat" line coming and going does not move the buttons)
        if #lines > (self.linesSeen or 0) then
            self.linesSeen = #lines
            self:SetHeight(32 + #lines * 13 + 2 * (PILL_H + PILL_GAP) + 10)
        end
        -- Fit the widest line (the CPU line grows with its addon share)
        -- and the wider row of buttons.
        local row1 = self.trace:GetWidth() + PILL_GAP + self.reload:GetWidth()
        local row2 = self.reset:GetWidth() + self.gc:GetWidth() + self.report:GetWidth() + 2 * PILL_GAP
        -- (0.1.617: it only ever grows, and by steps of 24, with room to
        -- spare: it was resized at every reading as the figures changed
        -- width, which kept catching the eye.)
        local want = math.max(210, math.ceil(self.body:GetStringWidth()) + 24 + 16, math.ceil(math.max(row1, row2)) + 20)
        want = math.ceil(want / 24) * 24
        if want > (self.wideSeen or 0) then
            self.wideSeen = want
            self:SetWidth(want)
        end
    end)
end

function report()
    local kb = memKB()
    local recent, peak, all, src = cpu()
    local p = db()
    ns:Print(string.format("Memory %s (peak %s), churn %.1f KB/s", fmtKB(kb), fmtKB(p and p.peakMem), churn))
    local held = recorderLines()
    if held > 0 then
        ns:Print(string.format("  of which the recorder: %d lines, about %s (%s; /men record off, /men record clear)",
            held, fmtKB(held * RECORD_LINE_KB), MinimalUIDB.record and "recording" or "not recording"))
    end
    if recent then
        ns:Print(string.format("CPU %.3f ms/frame recent, %.1f ms peak%s", recent, peak or 0,
            (all and all > 0) and string.format(", %.0f%% of all addons", recent / all * 100) or ""))
    else
        ns:Print("CPU: " .. (src == "scriptProfile" and "scriptProfile on (see readout)" or "no profiler on this client"))
    end
    local list = {}
    for label, s in pairs(stats) do table.insert(list, { label = label, s = s }) end
    table.sort(list, function(a, b) return a.s.ms > b.s.ms end)
    for i = 1, math.min(#list, 8) do
        local e = list[i]
        ns:Print(string.format("  %-22s %5d runs  %.2f ms avg  %.2f max  %.1f KB/run", e.label, e.s.n, e.s.ms / e.s.n, e.s.max,
            (e.s.kb or 0) / math.max(e.s.n, 1)))
    end
    if #list == 0 then ns:Print("  (no timed jobs have run yet)") end
end

ns.commands.perf = function(rest)
    rest = rest or ""
    if rest == "report" then
        report()
    elseif rest == "trace" then
        toggleTrace()
    elseif rest == "reset" then
        resetJobs()
    elseif rest == "gc" then
        collect()
    else
        if not box then buildBox() end
        box:SetShown(not box:IsShown())
        MinimalUIDB.perfShown = box:IsShown()
    end
end

-- Keep the readout open across reloads if it was open.
local restore = CreateFrame("Frame")
restore:RegisterEvent("PLAYER_LOGIN")
restore:SetScript("OnEvent", function()
    if MinimalUIDB and MinimalUIDB.perfShown then buildBox(); box:Show() end
end)

-- ── Dev reload button ─────────────────────────────────────────────────────
-- Always-on Reload button while Meniscus is in development: a round button
-- with our own picture in the bottom left corner of the screen (0.1.1170,
-- asked for: "move the Reload button to the bottom left of the screen, make
-- a round button and an icon for it"; until then a pill reading "Reload" in
-- the top left corner). /men reloadbtn hides or shows it (remembered).
local RELOAD = { D = 26, ICON = 14, X = 10, Y = 10,
                 OFF = { 0.13, 0.13, 0.15, 0.95 }, OVER = { 0.20, 0.20, 0.23, 1 },
                 DISC = "Interface/AddOns/Meniscus/Media/circle.tga",
                 TEX = "Interface/AddOns/Meniscus/Media/micro_reload.tga" }
ns.ReloadButton = RELOAD
local reloadBtn
local function buildReload()
    local b = CreateFrame("Button", "MinimalUIReload", UIParent)
    b:SetSize(RELOAD.D, RELOAD.D)
    b:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", RELOAD.X, RELOAD.Y)
    b:SetFrameStrata("DIALOG")
    b:SetClampedToScreen(true)
    -- A hairline rim, the disc one unit inside it, the picture in the middle.
    local rim = b:CreateTexture(nil, "BACKGROUND", nil, -7)
    rim:SetTexture(RELOAD.DISC)
    rim:SetAllPoints()
    rim:SetVertexColor(T.border[1], T.border[2], T.border[3], 1)
    local disc = b:CreateTexture(nil, "BACKGROUND", nil, -6)
    disc:SetTexture(RELOAD.DISC)
    disc:SetPoint("TOPLEFT", 1, -1)
    disc:SetPoint("BOTTOMRIGHT", -1, 1)
    local icon = b:CreateTexture(nil, "ARTWORK")
    icon:SetTexture(RELOAD.TEX)
    icon:SetSize(RELOAD.ICON, RELOAD.ICON)
    icon:SetPoint("CENTER")
    b.icon = icon
    b.paint = ns.EasePaint(b, function(r, g, bl, a) disc:SetVertexColor(r, g, bl, a) end)
    local function repaint(self)
        local c = self.hover and RELOAD.OVER or RELOAD.OFF
        local t = self.hover and T.text or T.textDim
        self.paint(c[1], c[2], c[3], c[4])
        icon:SetVertexColor(t[1], t[2], t[3], 1)
    end
    b:SetScript("OnEnter", function(self)
        self.hover = true; repaint(self)
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
        GameTooltip:SetText("Reload UI")
        GameTooltip:Show()
    end)
    b:SetScript("OnLeave", function(self)
        self.hover = false; repaint(self)
        GameTooltip:Hide()
    end)
    b:SetScript("OnClick", function() ReloadUI() end)
    repaint(b)
    reloadBtn = b
end

local reloadBoot = CreateFrame("Frame")
reloadBoot:RegisterEvent("PLAYER_LOGIN")
reloadBoot:SetScript("OnEvent", function()
    buildReload()
    reloadBtn:SetShown(not (MinimalUIDB and MinimalUIDB.hideReloadBtn))
end)

ns.commands.reloadbtn = function()
    if not reloadBtn then return end
    local show = not reloadBtn:IsShown()
    reloadBtn:SetShown(show)
    MinimalUIDB.hideReloadBtn = not show
    ns:Print("Reload button " .. (show and "shown." or "hidden."))
end
