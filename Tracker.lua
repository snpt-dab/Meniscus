local _, ns = ...
local CreateFrame = ns.CreateFrame
local T = ns.Theme
local ITEM_SIZE = 18 -- a quest item's button, on its quest's row

-- Quest/objective tracker, light touch: section header art removed, header
-- titles in the theme font and accent color with a thin accent rule under
-- them. Quest lines and the tracker's behavior are untouched (the tracker is
-- taint-sensitive, so only textures/fonts are changed, via hooks).

-- wingTab: what the console's right wing shows (TR:Console below):
-- "auto" (damage meter in combat, objectives otherwise), "damage", "quests",
-- "pins" (0.1.1213: your pinned recipes and their materials, Pins.lua).
-- (0.1.1215) The player: "the "auto" tab needs to switch to Pins if anything
-- is pinned": out of a fight "auto" shows the pins while there is one, the
-- objectives when there is none; in a fight the meter, as ever.
local TR = ns:NewModule("Tracker", { enabled = true, wingTab = "auto" })

-- A "header" is any frame with a .Background texture and a .Text fontstring
-- (true for the tracker's main header and each module header).
local function styleHeader(h)
    if h.__mui then return end
    h.__mui = true
    h.Background:SetAlpha(0)
    hooksecurefunc(h.Background, "SetAlpha", function(self, a) if a ~= 0 then self:SetAlpha(0) end end)
    local _, size = h.Text:GetFont()
    ns:SetFont(h.Text, size or 13, "", true)
    h.Text:SetTextColor(unpack(T.accent))
    h.Text:SetShadowOffset(1, -1)
    h.Text:SetShadowColor(0, 0, 0, 0.9)
    hooksecurefunc(h.Text, "SetTextColor", function(self, r, g, b)
        if r ~= T.accent[1] or g ~= T.accent[2] or b ~= T.accent[3] then
            self:SetTextColor(unpack(T.accent))
        end
    end)
    local rule = h:CreateTexture(nil, "ARTWORK")
    rule:SetColorTexture(T.accent[1], T.accent[2], T.accent[3], 0.35)
    rule:SetHeight(1)
    rule:SetPoint("TOPLEFT", h.Text, "BOTTOMLEFT", 0, -3)
    rule:SetPoint("RIGHT", h, "RIGHT", -8, 0)
end

-- Quest lines: Blizzard pools and re-fonts them, so every scan re-applies
-- the theme font (keeping each line's size and outline). A line is skipped
-- when it still has what we gave it.
local function fontRegions(f, depth)
    local regs, n = ns.Regs(f, depth)
    for i = 1, n do
        local r = regs[i]
        if r:IsObjectType("FontString") and not ns.fontStrings[r] then -- (headers: styled bold above)
            local path, size, flags = r:GetFont()
            if path and size and not (r.__muiFor == T.font and r.__muiGot == path) then
                r:SetFont(T.font, size, flags or "")
                r.__muiFor, r.__muiGot = T.font, (r:GetFont())
            end
        end
    end
end

local HEADER_KEYS = { "Header", "HeaderMenu", "QuestHeader", "AchievementHeader",
                      "ScenarioHeader", "BonusObjectiveHeader", "WorldQuestHeader" }
local function scan(f, depth)
    if f.Background and f.Text and f.Background.SetAlpha and f.Text.SetFont then
        pcall(styleHeader, f)
    end
    pcall(fontRegions, f, depth)
    if depth > 0 then
        -- Buffers are per depth (counting down here, so still unique per level).
        local kids, n = ns.Kids(f, depth)
        for i = 1, n do scan(kids[i], depth - 1) end
        -- Module headers are often stored as keys rather than direct children.
        for _, k in ipairs(HEADER_KEYS) do
            local v = rawget(f, k)
            if type(v) == "table" and v.GetObjectType then scan(v, 0) end
        end
    end
end

function TR:Restyle()
    local root = _G.ObjectiveTrackerFrame
    if root then scan(root, 7) end
    if _G.ObjectiveTrackerBlocksFrame then scan(_G.ObjectiveTrackerBlocksFrame, 2) end
end

function TR:OnInit(db)
    self.db = db
    self:Restyle()
    -- Headers are created lazily as quests/modules appear.
    local pending = false
    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "QUEST_LOG_UPDATE", "QUEST_WATCH_LIST_CHANGED", "PLAYER_ENTERING_WORLD",
                         "TRACKED_ACHIEVEMENT_UPDATE", "ZONE_CHANGED_NEW_AREA" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    local function soon()
        if pending then return end
        pending = true
        C_Timer.After(0.2, function() pending = false; TR:Restyle() end)
    end
    ev:SetScript("OnEvent", soon)
    -- Blizzard's own tracker refreshes (expand/collapse, new lines) re-font lines.
    local root = _G.ObjectiveTrackerFrame
    if root then
        for _, m in ipairs({ "Update", "UpdateLayout", "MarkDirty" }) do
            if type(root[m]) == "function" then hooksecurefunc(root, m, soon) end
        end
    end
    if type(_G.ObjectiveTracker_Update) == "function" then hooksecurefunc("ObjectiveTracker_Update", soon) end
    -- Safety net for refreshes without an event, and for live font changes.
    -- (Events and Blizzard's own update hooks catch nearly everything.)
    C_Timer.NewTicker(5, function() TR:Restyle() end)
end


-- ── Console panel ─────────────────────────────────────────────────────────
-- The console's right wing (Bars.lua) is a context panel with two tabs:
--   Damage      Blizzard's damage meter, seated there by Bars.lua
--   Objectives  a quest list of our own (below)
-- "auto" shows Damage in combat and Objectives out of it; clicking a tab
-- pins it, clicking "auto" hands the choice back.
--
-- The objectives list is ours, not Blizzard's tracker: that one is an Edit
-- Mode frame that lays itself out to its own stored height (it can't be
-- made to fit a 180 px panel without writing its fields, which taints it),
-- so while the console is on it is parked off screen and this list reads
-- the quest log directly. It shows your tracked quests (all of them if none
-- are tracked), this zone's first; the wheel scrolls; clicking a title opens
-- our quest log on that quest. No quest-item buttons (those must be
-- Blizzard's secure ones).
local QL = C_QuestLog or {}
local call = ns.Call
local TAB_H = 22
local GREEN = { 0.45, 0.80, 0.45 }

local function secretv(v) return issecretvalue and issecretvalue(v) end

local function watched(id)
    if QL.GetQuestWatchType then return call(QL.GetQuestWatchType, id) ~= nil end
    return false
end

-- "Working on it right now" floats a quest to the top of the list, under
-- NOW. A quest is hot when:
--   * one of its objective counters just went up (for HOT_SECONDS after the
--     last tick, so it stays up between pulls), or
--   * your target's name appears in one of its objectives ("0/8 Kul Tiras
--     Sailor slain" while you target a Kul Tiras Sailor). Names can be
--     hidden in combat on this client; then only the counters speak.
local HOT_SECONDS = 90
local hotUntil, progress = {}, {}
local targetName

-- Timed quests. The time left is asked of the game each time the log is
-- read (the newer call by quest, else the older list of timers by log
-- line) and counted down from there by the panel's own clock. A timed
-- quest sits under NOW whether or not you are making progress on it.
local soonestEnd -- when the first running timer ends (GetTime), or nil
local function fmtTime(sec)
    if sec < 0 then sec = 0 end
    sec = math.floor(sec)
    if sec >= 3600 then return string.format("%d:%02d:%02d", sec / 3600, (sec % 3600) / 60, sec % 60) end
    return string.format("%d:%02d", sec / 60, sec % 60)
end
local oldTimers = {}
local function readOldTimers(...)
    for i = 1, select("#", ...) do
        local left = select(i, ...)
        local index = call(GetQuestIndexForTimer, i)
        if type(index) == "number" and type(left) == "number" and not secretv(left) then oldTimers[index] = left end
    end
end
local function questTime(id, index)
    if QL.GetTimeAllowed then
        local total, elapsed = call(QL.GetTimeAllowed, id)
        if type(total) == "number" and type(elapsed) == "number" and not secretv(total) and not secretv(elapsed)
            and total > 0 then
            return total - elapsed
        end
    end
    return oldTimers[index]
end
local function refreshOldTimers()
    wipe(oldTimers)
    if GetQuestTimers and GetQuestIndexForTimer then pcall(function() readOldTimers(GetQuestTimers()) end) end
end
-- (For the quest log window: seconds left on a quest, or nil.)
ns.QuestTime = function(id, index) refreshOldTimers(); return questTime(id, index) end
ns.FmtTime = fmtTime
-- What the game said, kept for troubleshooting (MinimalUIDB.questTimerApi).
local function timerDiag(found)
    if not MinimalUIDB then return end
    local n = 0
    for _ in pairs(oldTimers) do n = n + 1 end
    local d = "GetTimeAllowed " .. tostring(QL.GetTimeAllowed ~= nil) .. ", GetQuestTimers " .. tostring(GetQuestTimers ~= nil)
        .. ", GetQuestIndexForTimer " .. tostring(GetQuestIndexForTimer ~= nil) .. ", old timers " .. n
        .. ", timed quests found " .. found
    if MinimalUIDB.questTimerApi ~= d then MinimalUIDB.questTimerApi = d end
end

local function gather()
    local tracked, all = {}, {}
    refreshOldTimers()
    local timed = 0
    soonestEnd = nil
    local n = call(QL.GetNumQuestLogEntries) or 0
    local zone = GetRealZoneText and GetRealZoneText()
    local now = GetTime()
    local header
    for i = 1, (type(n) == "number" and n or 0) do
        local info = call(QL.GetInfo, i)
        if type(info) == "table" and info.title and not info.isHidden then
            if info.isHeader then
                header = info.title
            elseif info.questID then
                local id = info.questID
                local e = { id = id, title = info.title, level = info.level, index = i,
                            here = (header ~= nil and header == zone) or info.isOnMap == true,
                            complete = call(QL.IsComplete, id) == true }
                -- Objectives: for display, for the progress check and for
                -- the target match.
                local objs = QL.GetQuestObjectives and call(QL.GetQuestObjectives, id)
                e.objs = type(objs) == "table" and objs or nil
                local sum, hitTarget = 0, false
                if e.objs then
                    for _, o in ipairs(e.objs) do
                        if type(o) == "table" then
                            local f = o.numFulfilled
                            if type(f) == "number" and not secretv(f) then sum = sum + f end
                            if targetName and not o.finished and type(o.text) == "string"
                                and o.text:lower():find(targetName, 1, true) then
                                hitTarget = true
                            end
                        end
                    end
                end
                -- Done, by the game's word or by every objective being
                -- finished (the game's word alone was not always there).
                if not e.complete and e.objs and #e.objs > 0 then
                    local all = true
                    for _, o in ipairs(e.objs) do
                        if type(o) ~= "table" or not o.finished then all = false break end
                    end
                    if all then e.complete = true end
                end
                local was = progress[id]
                if was ~= nil and sum > was then hotUntil[id] = now + HOT_SECONDS end
                progress[id] = sum
                e.hot = hitTarget or (hotUntil[id] ~= nil and hotUntil[id] > now)
                local left = questTime(id, i)
                -- (Whether or not it counts as complete: a timed delivery
                -- has no objectives, so the game calls it complete from the
                -- start, and those are most of the timed quests there are.)
                if left then
                    timed = timed + 1
                    e.timeEnd = now + left
                    if left > 0 and (not soonestEnd or e.timeEnd < soonestEnd) then soonestEnd = e.timeEnd end
                end
                -- An item the quest wants you to use (Blizzard's tracker shows
                -- these as buttons): link and icon.
                if GetQuestLogSpecialItemInfo then
                    local link, icon = call(GetQuestLogSpecialItemInfo, i)
                    if type(link) == "string" and link ~= "" then e.item = { link = link, icon = icon } end
                end
                all[#all + 1] = e
                if watched(id) then tracked[#tracked + 1] = e end
            end
        end
    end
    local list = #tracked > 0 and tracked or all
    for _, e in ipairs(list) do e.group = (e.hot or e.timeEnd) and 1 or (e.here and 2 or 3) end
    local P = TR.panel
    if P and P.ticker then P.ticker:SetShown(soonestEnd ~= nil) end
    timerDiag(timed)
    table.sort(list, function(a, b)
        if a.group ~= b.group then return a.group < b.group end
        local la, lb = type(a.level) == "number" and a.level or 0, type(b.level) == "number" and b.level or 0
        if la ~= lb then return la < lb end
        return tostring(a.title) < tostring(b.title)
    end)
    return list, all
end

-- ── Your group's progress ─────────────────────────────────────────────────
-- The game doesn't tell an addon how far along the others are, so copies
-- of Meniscus tell each other: in a group, each sends its objective counts
-- ("Q1:<quest>:<n>.<n>;<quest>:<n>" over the addon channel, a few short
-- messages, only when something changed), and the objectives list shows
-- them after your own: "3/8 Boar Tusks   Sam 5". Only people running the
-- addon appear. Nothing is sent outside a group.
local PEER_PREFIX = "Meniscus"
local peers = {}        -- [short name] = { [questID] = { n1, n2, ... } }
local redrawPeers       -- set by the console: redraw the list
local lastSig, sendDue
local function inGroup() return IsInGroup and IsInGroup() and true or false end
local function sendProgress(all)
    if not (inGroup() and C_ChatInfo and C_ChatInfo.SendAddonMessage) then lastSig = nil return end
    local parts = {}
    for _, e in ipairs(all) do
        if e.objs then
            local ns_ = {}
            for _, o in ipairs(e.objs) do
                local f = type(o) == "table" and o.numFulfilled
                ns_[#ns_ + 1] = (type(f) == "number" and not secretv(f)) and tostring(f) or "0"
            end
            if #ns_ > 0 then parts[#parts + 1] = e.id .. ":" .. table.concat(ns_, ".") end
        end
    end
    local sig = table.concat(parts, ";")
    if sig == lastSig then return end
    lastSig = sig
    local channel = (IsInRaid and IsInRaid()) and "RAID" or "PARTY"
    -- In pieces that fit one message; the first says "start over".
    local head, buf = "Q1:", ""
    local function flush()
        pcall(C_ChatInfo.SendAddonMessage, PEER_PREFIX, head .. buf, channel)
        head, buf = "Q+:", ""
    end
    for _, part in ipairs(parts) do
        if #buf + #part + 1 > 230 then flush() end
        buf = buf == "" and part or (buf .. ";" .. part)
    end
    flush()
end
-- At most one send every 3 seconds.
local function shareProgress(all)
    if sendDue then sendDue = all return end
    sendDue = all
    C_Timer.After(3, function()
        local a = sendDue
        sendDue = nil
        if a then pcall(sendProgress, a) end
    end)
end
local function heardProgress(msg, sender)
    if type(msg) ~= "string" or type(sender) ~= "string" or secretv(msg) or secretv(sender) then return end
    local kind, body = msg:match("^(Q[1%+]):(.*)$")
    if not kind then return end
    local who = Ambiguate and Ambiguate(sender, "short") or sender
    if who == UnitName("player") then return end
    if kind == "Q1" or not peers[who] then peers[who] = {} end
    for id, counts in body:gmatch("(%d+):([%d%.]+)") do
        local t = {}
        for n in counts:gmatch("%d+") do t[#t + 1] = tonumber(n) end
        peers[who][tonumber(id)] = t
    end
    if redrawPeers then redrawPeers() end
end
-- What the others have for objective k of a quest: "  Sam 5  Ana 2", or "".
local function peerNote(id, k)
    if not next(peers) then return "" end
    local out = ""
    for who, quests in pairs(peers) do
        local t = quests[id]
        if t and t[k] and (UnitInParty(who) or UnitInRaid(who)) then
            out = out .. "  |cff8fa0b8" .. who .. " " .. t[k] .. "|r"
        end
    end
    return out
end
do
    local pf = CreateFrame("Frame")
    pf:RegisterEvent("CHAT_MSG_ADDON")
    pf:RegisterEvent("GROUP_ROSTER_UPDATE")
    pf:SetScript("OnEvent", function(_, event, prefix, msg, _, sender)
        if event == "CHAT_MSG_ADDON" then
            if prefix == PEER_PREFIX then pcall(heardProgress, msg, sender) end
        else
            -- Someone joined or left: forget who is gone, and send again so
            -- a newcomer hears it.
            for who in pairs(peers) do
                if not (UnitInParty(who) or UnitInRaid(who)) then peers[who] = nil end
            end
            lastSig = nil
            if redrawPeers then redrawPeers() end
        end
    end)
end

local function diffColor(level)
    if type(level) ~= "number" or secretv(level) then return T.text[1], T.text[2], T.text[3] end
    local fn = _G.GetQuestDifficultyColor or _G.GetDifficultyColor
    local c = fn and call(fn, level)
    if type(c) == "table" and c.r then return c.r, c.g, c.b end
    return T.text[1], T.text[2], T.text[3]
end

function TR:Console(x, y, w, h)
    if not self.db then return end
    local P = self.panel
    if not P then
        P = CreateFrame("Frame", "MinimalUI_ConsolePanel", UIParent)
        P:SetFrameStrata("HIGH") -- above the (possibly invisible) damage meter
        P:SetFrameLevel(1)
        self.panel = P

        -- Tabs.
        local function tab(label, key)
            local b = CreateFrame("Button", nil, P)
            b.fs = ns:CreateText(b, 11, T.textDim)
            b.fs:SetPoint("CENTER")
            b.fs:SetText(label)
            b:SetSize(b.fs:GetStringWidth() + 14, TAB_H)
            b.line = b:CreateTexture(nil, "OVERLAY")
            b.line:SetColorTexture(T.accent[1], T.accent[2], T.accent[3], 1)
            b.line:SetHeight(2)
            b.line:SetPoint("BOTTOMLEFT", 6, 2); b.line:SetPoint("BOTTOMRIGHT", -6, 2)
            b:SetScript("OnClick", function() TR.db.wingTab = key; TR:ApplyConsole() end)
            return b
        end
        P.tabDamage = tab("Damage", "damage")
        P.tabQuests = tab("Objectives", "quests")
        P.tabAuto = tab("auto", "auto")
        P.tabAuto.line:Hide()
        P.tabDamage:SetPoint("TOPLEFT", P, "TOPLEFT", 2, 0)
        P.tabQuests:SetPoint("LEFT", P.tabDamage, "RIGHT", 2, 0)
        -- (0.1.1213) Pinned recipes: a tab of its own, its list made by
        -- Pins.lua. A fault there costs that tab and nothing else.
        if ns.Pins and ns.Pins.Build then
            P.tabPins = tab("Pins", "pins")
            P.tabPins:SetPoint("LEFT", P.tabQuests, "RIGHT", 2, 0)
            local okP, errP = pcall(ns.Pins.Build, P, TAB_H)
            -- (the first pin, or the last one gone: "auto" may show another list)
            if ns.Pins.Listen then ns.Pins.Listen(function() pcall(TR.ApplyConsole, TR) end) end
            if not okP then
                P.tabPins:Hide()
                P.tabPins, P.pinHolder = nil, nil
                if MinimalUIDB then MinimalUIDB.pinfail = "the tab: " .. tostring(errP):sub(1, 200) end
            end
        end
        P.tabAuto:SetPoint("TOPRIGHT", P, "TOPRIGHT", -2, 0)

        -- Objectives list: a clipped holder with a taller content frame
        -- that slides under it.
        local holder = CreateFrame("Frame", nil, P)
        holder:SetPoint("TOPLEFT", P, "TOPLEFT", 0, -TAB_H - 2)
        holder:SetPoint("BOTTOMRIGHT", P, "BOTTOMRIGHT", 0, 0)
        holder:SetClipsChildren(true)
        holder:EnableMouse(true)
        holder:EnableMouseWheel(true)
        local content = CreateFrame("Frame", nil, holder)
        content:SetPoint("TOPLEFT")
        content:SetSize(10, 10)
        P.holder, P.content = holder, content
        P.offset, P.total = 0, 0
        local function place()
            local max = math.max(0, P.total - holder:GetHeight())
            if P.offset > max then P.offset = max end
            if P.offset < 0 then P.offset = 0 end
            content:ClearAllPoints()
            content:SetPoint("TOPLEFT", holder, "TOPLEFT", 0, P.offset)
            if P.seatItems then pcall(P.seatItems) end
        end
        P.place = place
        holder:HookScript("OnShow", function() if P.seatItems then pcall(P.seatItems) end end)
        holder:HookScript("OnHide", function() if P.seatItems then pcall(P.seatItems) end end)
        holder:SetScript("OnMouseWheel", function(_, d) P.offset = P.offset - d * 34; place() end)

        P.lines, P.used, P.btns, P.usedBtns = {}, 0, {}, 0
        -- Quest timers: the lines in the list that count down, and one more
        -- on the tab strip for when the list is not the tab showing (the
        -- damage meter in a fight), so a running timer is always in sight.
        P.timers = {}
        P.clock = ns:CreateText(P, 11, T.text)
        P.clock:SetPoint("RIGHT", P.tabAuto, "LEFT", -8, 0)
        P.clock:Hide()
        local function paintTime(fs, left, lead)
            local sec = math.floor(left)
            if fs.shownSec == sec then return end
            fs.shownSec = sec
            if sec <= 0 then
                fs:SetText("Out of time")
                fs:SetTextColor(1, 0.42, 0.38)
            else
                fs:SetText(lead .. fmtTime(sec))
                if sec < 60 then fs:SetTextColor(1, 0.42, 0.38) else fs:SetTextColor(1, 0.78, 0.35) end
            end
        end
        P.paintTime = paintTime
        local ticker = CreateFrame("Frame", nil, P)
        ticker:Hide()
        local acc = 0
        ticker:SetScript("OnUpdate", function(self, dt)
            acc = acc + dt
            if acc < 0.2 then return end
            acc = 0
            local now = GetTime()
            if holder:IsShown() then
                P.clock:Hide()
                for i = 1, #P.timers do
                    local fs = P.timers[i]
                    paintTime(fs, fs.timeEnd - now, "Time left  ")
                end
            elseif soonestEnd then
                P.clock:Show()
                paintTime(P.clock, soonestEnd - now, "")
            end
            -- Run out: read the log again (the quest fails, or goes).
            if not soonestEnd or soonestEnd - now < -1 then
                soonestEnd = nil
                self:Hide()
                if P.again then P.again() end
            end
        end)
        ticker:SetScript("OnHide", function() P.clock:Hide(); P.clock.shownSec = nil end)
        P.ticker = ticker
        function P.take(size, bold)
            P.used = P.used + 1
            local fs = P.lines[P.used]
            if not fs then
                fs = content:CreateFontString(nil, "OVERLAY")
                fs:SetJustifyH("LEFT")
                fs:SetJustifyV("TOP")
                fs:SetWordWrap(true)
                fs:SetShadowOffset(1, -1)
                fs:SetShadowColor(0, 0, 0, 0.8)
                P.lines[P.used] = fs
            end
            ns:SetFont(fs, size, "", bold)
            fs:Show()
            return fs
        end
        function P.takeBtn()
            P.usedBtns = P.usedBtns + 1
            local b = P.btns[P.usedBtns]
            if not b then
                b = CreateFrame("Button", nil, content)
                b:RegisterForClicks("LeftButtonUp", "RightButtonUp")
                -- The mark of the focused quest (the one the dot is for).
                b.dot = b:CreateTexture(nil, "OVERLAY")
                b.dot:SetTexture("Interface/AddOns/Meniscus/Media/circle.tga")
                b.dot:SetSize(6, 6)
                b.dot:SetPoint("TOPLEFT", b, "TOPLEFT", 5, -4)
                b.dot:SetVertexColor(0.86, 0.89, 0.94, 1)
                b.dot:Hide()
                b:SetScript("OnClick", function(self, button)
                    -- Right-click: focus this quest (or let it go).
                    if button == "RightButton" then
                        if ns.QuestFocus then ns.QuestFocus.Toggle(self.questID) end
                        return
                    end
                    local Q = ns.modules.QuestLog
                    if Q and Q.Open and Q.db then
                        Q.selected = self.questID
                        Q:Open()
                        if Q.Refresh then pcall(Q.Refresh, Q) end
                    elseif ToggleQuestLog then
                        ToggleQuestLog()
                    end
                end)
                b:SetScript("OnEnter", function(self)
                    if self.fs then self.fs:SetAlpha(0.75) end
                    if ns.QuestFocus and ns.QuestFocus.Available() then
                        GameTooltip:SetOwner(self, "ANCHOR_LEFT")
                        local on = ns.QuestFocus.Get() == self.questID
                        GameTooltip:SetText(on and "Focused: the dot points here" or "Right-click to focus", 1, 1, 1)
                        GameTooltip:AddLine(on and "Right-click to let it go." or "The dot in the world points at the focused quest.", 0.7, 0.7, 0.75, true)
                        GameTooltip:Show()
                    end
                end)
                b:SetScript("OnLeave", function(self) if self.fs then self.fs:SetAlpha(1) end GameTooltip:Hide() end)
                P.btns[P.usedBtns] = b
            end
            b:Show()
            return b
        end

        -- A quest's item, drawn at the right of its row: this is what you
        -- see (it scrolls and is clipped with the list); the button that
        -- uses the item lies over it, unseen (TR:SetQuestItems, P.seatItems).
        P.rowIcons, P.itemRows = {}, {}
        local function rowIcon(n)
            local f = P.rowIcons[n]
            if not f then
                f = CreateFrame("Frame", nil, content)
                f:SetSize(ITEM_SIZE, ITEM_SIZE)
                f:SetFrameLevel(content:GetFrameLevel() + 4)
                local mask = f:CreateMaskTexture()
                mask:SetTexture("Interface/AddOns/Meniscus/Media/rounded.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
                mask:SetAllPoints()
                f.ring = f:CreateTexture(nil, "BACKGROUND")
                f.ring:SetAllPoints()
                f.ring:SetColorTexture(T.border[1], T.border[2], T.border[3], 1)
                f.ring:AddMaskTexture(mask)
                local imask = f:CreateMaskTexture()
                imask:SetTexture("Interface/AddOns/Meniscus/Media/rounded.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
                imask:SetPoint("TOPLEFT", 1.5, -1.5); imask:SetPoint("BOTTOMRIGHT", -1.5, 1.5)
                f.icon = f:CreateTexture(nil, "ARTWORK")
                f.icon:SetAllPoints(imask)
                f.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
                f.icon:AddMaskTexture(imask)
                P.rowIcons[n] = f
            end
            return f
        end

        function P.fill()
            for i = 1, #P.lines do P.lines[i]:Hide() end
            for i = 1, #P.btns do P.btns[i]:Hide() end
            for i = 1, #P.rowIcons do P.rowIcons[i]:Hide() end
            wipe(P.itemRows)
            local usedIcons = 0
            P.used, P.usedBtns = 0, 0
            wipe(P.timers)
            local width = math.max(60, holder:GetWidth() - 10)
            content:SetWidth(width + 10)
            local yy = 4
            local rm = 0 -- room kept clear at the right of a quest's lines (its item)
            local function put(fs, indent, gap)
                fs:ClearAllPoints()
                fs:SetWidth(width - indent - rm)
                fs:SetPoint("TOPLEFT", content, "TOPLEFT", 5 + indent, -yy)
                yy = yy + (fs:GetStringHeight() or 12) + gap
            end
            local list, all = gather()
            -- What is under NOW changed: back to the top so you see it.
            local sig = ""
            for _, e in ipairs(list) do if e.hot then sig = sig .. e.id .. "," end end
            if sig ~= P.hotSig then P.hotSig = sig; P.offset = 0 end
            -- Come back when the first "hot" quest cools off.
            local soonest
            local nowT = GetTime()
            for _, until_ in pairs(hotUntil) do
                if until_ > nowT and (not soonest or until_ < soonest) then soonest = until_ end
            end
            if soonest and P.again and not P.againPending then
                P.againPending = true
                C_Timer.After(soonest - nowT + 0.5, function() P.againPending = false; P.again() end)
            end
            if TR.db.groupProgress ~= false then pcall(shareProgress, all) end
            local showPeers = TR.db.groupProgress ~= false
            if #list == 0 then
                local fs = P.take(11)
                fs:SetText("No quests.")
                fs:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
                put(fs, 0, 4)
            end
            local section
            for _, e in ipairs(list) do
                rm = 0
                if e.group ~= section then
                    section = e.group
                    if yy > 4 then yy = yy + 4 end
                    local hs = P.take(9, true)
                    hs:SetText(section == 1 and "NOW" or (section == 2 and "THIS ZONE" or "ELSEWHERE"))
                    if section == 1 then hs:SetTextColor(T.accent[1], T.accent[2], T.accent[3])
                    else hs:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3]) end
                    put(hs, 0, 3)
                end
                local fs = P.take(11, true)
                local lvl = (type(e.level) == "number" and not secretv(e.level) and e.level > 0) and ("[" .. e.level .. "] ") or ""
                fs:SetText(lvl .. tostring(e.title))
                -- A finished quest: a green mark before its name and one
                -- line under it in place of the objectives.
                -- The name keeps its difficulty colour whatever the quest's
                -- state: green there means "easy", and a finished quest
                -- turning green as well said two things with one colour.
                -- Finished is the dot before the name and the line under it.
                fs:SetTextColor(diffColor(e.level))
                fs:SetAlpha(1)
                local top = yy
                if e.item then
                    rm = ITEM_SIZE + 6
                    usedIcons = usedIcons + 1
                    local ic = rowIcon(usedIcons)
                    ic.icon:SetTexture(e.item.icon)
                    ic:ClearAllPoints()
                    ic:SetPoint("TOPRIGHT", content, "TOPRIGHT", -4, -top)
                    ic:Show()
                    P.itemRows[e.id] = { top = top, icon = ic }
                end
                local focused = ns.QuestFocus ~= nil and ns.QuestFocus.Get() == e.id
                put(fs, (focused or e.complete) and 11 or 0, 1)
                local b = P.takeBtn()
                b.dot:SetShown(focused or e.complete)
                -- The focus mark (silver) wins over the finished mark
                -- (green): focusing a finished quest, to go and hand it in,
                -- showed no change at all. Its name and the line under it
                -- still say it is complete.
                if focused then b.dot:SetVertexColor(0.86, 0.89, 0.94, 1)
                else b.dot:SetVertexColor(0.42, 0.92, 0.50, 1) end
                b.dot:SetSize(focused and 7 or 6, focused and 7 or 6)
                b.questID, b.fs = e.id, fs
                b:ClearAllPoints()
                b:SetPoint("TOPLEFT", content, "TOPLEFT", 0, -top)
                b:SetSize(width + 10, yy - top)
                if e.timeEnd then
                    local ts = P.take(10, true)
                    ts.timeEnd, ts.shownSec = e.timeEnd, nil
                    P.paintTime(ts, e.timeEnd - GetTime(), "Time left  ")
                    put(ts, 10, 1)
                    P.timers[#P.timers + 1] = ts
                end
                local objs = e.objs
                local any = false
                if e.complete then
                    local os = P.take(10, true)
                    os:SetText("Complete  \194\183  ready to turn in")
                    os:SetTextColor(0.42, 0.92, 0.50)
                    put(os, 10, 1)
                    any = true
                elseif type(objs) == "table" then
                    for k, o in ipairs(objs) do
                        if type(o) == "table" and type(o.text) == "string" and o.text ~= "" then
                            any = true
                            local os = P.take(10)
                            os:SetText(showPeers and (o.text .. peerNote(e.id, k)) or o.text)
                            if o.finished then os:SetTextColor(GREEN[1] * 0.8, GREEN[2] * 0.8, GREEN[3] * 0.8)
                            else os:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3]) end
                            put(os, 10, 1)
                        end
                    end
                end
                if e.complete and not any then
                    local os = P.take(10)
                    os:SetText("Ready to turn in")
                    os:SetTextColor(GREEN[1] * 0.8, GREEN[2] * 0.8, GREEN[3] * 0.8)
                    put(os, 10, 1)
                end
                yy = yy + 5
            end
            P.total = yy + 2
            content:SetHeight(P.total)
            pcall(TR.SetQuestItems, TR, all)
            place()
        end

        local pending = false
        local function soon()
            if pending then return end
            pending = true
            C_Timer.After(0.25, function()
                pending = false
                if P.holder:IsShown() then
                    pcall(P.fill)
                else
                    -- Hidden (the meter is showing): still read the log, so
                    -- progress made meanwhile counts as "hot" when the list
                    -- comes back.
                    P.stale = true
                    local ok, _, all = pcall(gather)
                    if ok then pcall(TR.SetQuestItems, TR, all) end
                end
            end)
        end
        P.again = soon
        redrawPeers = soon
        if ns.QuestFocus then table.insert(ns.QuestFocus.listeners, soon) end
        local ev = CreateFrame("Frame")
        for _, e in ipairs({ "QUEST_LOG_UPDATE", "QUEST_WATCH_LIST_CHANGED", "ZONE_CHANGED_NEW_AREA",
                             "ZONE_CHANGED", "PLAYER_ENTERING_WORLD", "UNIT_QUEST_LOG_CHANGED",
                             "QUEST_WATCH_UPDATE", "PLAYER_TARGET_CHANGED", "PLAYER_REGEN_ENABLED" }) do
            pcall(ev.RegisterEvent, ev, e)
        end
        ev:SetScript("OnEvent", function(_, e)
            if e == "PLAYER_TARGET_CHANGED" then
                -- Only things you could be killing or collecting from, and
                -- only when the name can be read.
                local nm = UnitExists("target") and UnitName("target") or nil
                local dead = nm and UnitIsDead("target")
                if type(nm) == "string" and not secretv(nm) and nm ~= "" and not (secretv(dead) or dead)
                    and not UnitIsPlayer("target") then
                    targetName = nm:lower()
                else
                    targetName = nil
                end
            end
            soon()
        end)
        local cv = CreateFrame("Frame")
        cv:RegisterEvent("PLAYER_REGEN_DISABLED")
        cv:RegisterEvent("PLAYER_REGEN_ENABLED")
        cv:SetScript("OnEvent", function(_, e) TR:ApplyConsole(e == "PLAYER_REGEN_DISABLED") end)

        -- Blizzard's tracker: invisible and parked off screen while ours is up.
        local tr = _G.ObjectiveTrackerFrame
        if tr then
            local parking = false
            local function park()
                if parking then return end
                parking = true
                pcall(function()
                    tr:SetAlpha(0)
                    tr:ClearAllPoints()
                    tr:SetPoint("TOPLEFT", UIParent, "TOPRIGHT", 3000, 0)
                end)
                parking = false
            end
            pcall(tr.SetClampedToScreen, tr, false)
            hooksecurefunc(tr, "SetPoint", function() if not parking then park() end end)
            hooksecurefunc(tr, "SetAlpha", function(_, a) if not parking and a ~= 0 then park() end end)
            park()
        end
    end
    P:ClearAllPoints()
    P:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", x, y)
    P:SetSize(w, h)
    P:Show()
    if ns.Pins then ns.Pins.stale = true end -- (the wing may be another width now)
    self:ApplyConsole()
end

-- Usable quest items: each on its own quest's row, at the right (0.1.558;
-- they were a strip of icons beside the tabs, and ran into "auto").
-- A button that uses an item has to be a secure one, which can't be made,
-- moved, shown or hidden in a fight, while the list scrolls and re-sorts
-- freely. So there are two things: the picture of the item, which belongs
-- to the row and goes where the row goes; and the button, laid over the
-- picture and not itself seen, which is moved to it whenever that is
-- allowed (P.seatItems). In a fight, if a row moves away from its button,
-- the picture dims: the item can't be clicked there until the fight ends
-- (or the row is back in place). While the list is not the tab showing
-- (the damage meter), and for an item whose quest is not in the list, the
-- buttons sit on the tab strip as before, seen.
-- They are (re)assigned out of combat only; a change made mid-fight is
-- applied when it ends.
local MAX_ITEMS = 6
function TR:SetQuestItems(all)
    local P = self.panel
    if not P or type(all) ~= "table" then return end
    if InCombatLockdown() then P.itemsStale = true; if P.seatItems then pcall(P.seatItems) end return end
    P.itemsStale = false
    if not P.seatItems then
        function P.seatItems()
            local btns = P.itemBtns
            if not btns then return end
            local rows = P.itemRows or {}
            local listOn = P.holder:IsShown()
            local locked = InCombatLockdown()
            local hh = P.holder:GetHeight() or 0
            local strip = 0
            for _, row in pairs(rows) do row.live = false end
            for _, b in ipairs(btns) do
                if b.assigned then
                    local row = listOn and rows[b.questID] or nil
                    local want, y
                    if row then
                        y = math.floor(row.top - (P.offset or 0) + 0.5)
                        want = (y >= 0 and y + ITEM_SIZE <= hh) and ("row" .. y) or "off"
                    else
                        strip = strip + 1
                        want = "strip" .. strip
                    end
                    if not locked and b.seat ~= want then
                        b:ClearAllPoints()
                        if want == "off" then
                            b:SetPoint("TOPRIGHT", P.holder, "TOPRIGHT", -4, 0)
                            b:Hide()
                        elseif row then
                            b:SetPoint("TOPRIGHT", P.holder, "TOPRIGHT", -4, -y)
                            b:SetAlpha(0)
                            b:Show()
                        else
                            b:SetPoint("LEFT", P.tabQuests, "RIGHT", 8 + (strip - 1) * (ITEM_SIZE + 3), 0)
                            b:SetAlpha(1)
                            b:Show()
                        end
                        b.seat = want
                    end
                    if row and b.seat == want and want ~= "off" then row.live = true end
                end
            end
            for _, row in pairs(rows) do
                row.icon:SetAlpha(row.live and 1 or 0.35)
                pcall(row.icon.icon.SetDesaturated, row.icon.icon, not row.live)
            end
        end
    end
    P.itemBtns = P.itemBtns or {}
    local n = 0
    for _, e in ipairs(all) do
        if e.item and n < MAX_ITEMS then
            n = n + 1
            local b = P.itemBtns[n]
            if not b then
                b = CreateFrame("Button", "MinimalUI_QuestItem" .. n, P, "SecureActionButtonTemplate")
                b:SetSize(ITEM_SIZE, ITEM_SIZE)
                b:SetFrameLevel(P:GetFrameLevel() + 20) -- (over the list's rows, which take clicks themselves)
                b:RegisterForClicks("AnyDown", "AnyUp")
                local mask = b:CreateMaskTexture()
                mask:SetTexture("Interface/AddOns/Meniscus/Media/rounded.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
                mask:SetAllPoints()
                local ring = b:CreateTexture(nil, "BACKGROUND")
                ring:SetAllPoints()
                ring:SetColorTexture(T.border[1], T.border[2], T.border[3], 1)
                ring:AddMaskTexture(mask)
                b.ring = ring
                local imask = b:CreateMaskTexture()
                imask:SetTexture("Interface/AddOns/Meniscus/Media/rounded.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
                imask:SetPoint("TOPLEFT", 1.5, -1.5); imask:SetPoint("BOTTOMRIGHT", -1.5, 1.5)
                b.icon = b:CreateTexture(nil, "ARTWORK")
                b.icon:SetAllPoints(imask)
                b.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
                b.icon:AddMaskTexture(imask)
                b:SetScript("OnEnter", function(self)
                    self.ring:SetColorTexture(T.accent[1], T.accent[2], T.accent[3], 1)
                    local row = P.itemRows and P.itemRows[self.questID]
                    if row and row.live then row.icon.ring:SetColorTexture(T.accent[1], T.accent[2], T.accent[3], 1) end
                    GameTooltip:SetOwner(self, "ANCHOR_TOP")
                    if self.link and pcall(GameTooltip.SetHyperlink, GameTooltip, self.link) then
                        if self.quest then GameTooltip:AddLine(self.quest, T.textDim[1], T.textDim[2], T.textDim[3]) end
                        GameTooltip:Show()
                    end
                end)
                b:SetScript("OnLeave", function(self)
                    self.ring:SetColorTexture(T.border[1], T.border[2], T.border[3], 1)
                    for _, row in pairs(P.itemRows or {}) do row.icon.ring:SetColorTexture(T.border[1], T.border[2], T.border[3], 1) end
                    GameTooltip:Hide()
                end)
                P.itemBtns[n] = b
            end
            b.link, b.quest = e.item.link, e.title
            if b.questID ~= e.id then b.seat = nil end
            b.questID, b.assigned = e.id, true
            b.icon:SetTexture(e.item.icon)
            b:SetAttribute("type", "item")
            b:SetAttribute("item", e.item.link)
        end
    end
    for i = n + 1, #P.itemBtns do
        local b = P.itemBtns[i]
        b.assigned, b.seat = false, nil
        b:Hide()
    end
    P.seatItems()
end

-- Which tab is showing; combatStarting covers the moment the fight begins
-- (the lockdown flag isn't set yet during that event).
function TR:ApplyConsole(combatStarting)
    local P = self.panel
    if not P then return end
    local mode = self.db.wingTab or "auto"
    local show = mode
    if mode == "auto" then
        local fighting = combatStarting or InCombatLockdown() or UnitAffectingCombat("player")
        if secretv(fighting) then fighting = true end
        show = fighting and "damage" or ((P.pinHolder and ns.Pins.Any()) and "pins" or "quests")
    end
    -- (0.1.1213) "pins" with no such tab (Pins.lua not loaded): the objectives.
    if show == "pins" and not P.pinHolder then show = "quests" end
    local quests, pins = show == "quests", show == "pins"
    P.holder:SetShown(quests)
    if quests and (P.stale or P.total == 0) then P.stale = false; pcall(P.fill) end
    if P.pinHolder then
        P.pinHolder:SetShown(pins)
        if pins and ns.Pins.stale ~= false then pcall(ns.Pins.Fill) end
    end
    local dm = _G.DamageMeter
    if dm then pcall(dm.SetAlpha, dm, (quests or pins) and 0 or 1) end
    local function paint(tab, on)
        tab.line:SetShown(on)
        local c = on and T.text or T.textDim
        tab.fs:SetTextColor(c[1], c[2], c[3])
    end
    paint(P.tabDamage, not quests and not pins)
    paint(P.tabQuests, quests)
    if P.tabPins then paint(P.tabPins, pins) end
    P.tabAuto.line:Hide()
    local c = mode == "auto" and T.accent or T.textDim
    P.tabAuto.fs:SetTextColor(c[1], c[2], c[3])
end

-- ── The game's damage meter has to be switched on ─────────────────────────
-- The right-hand panel shows Blizzard's damage meter, which is a game
-- option (Options > Gameplay Enhancements) that a new character starts
-- with OFF: the panel's Damage tab is then just empty. With the console's
-- panel in use, the option is turned on for you (once per login, out of
-- combat, with a line in chat saying so). What was found is kept in
-- MinimalUIDB.dmstate for troubleshooting.
do
    local CVAR = "damageMeterEnabled"
    local ev = CreateFrame("Frame")
    ev:RegisterEvent("PLAYER_ENTERING_WORLD")
    ev:SetScript("OnEvent", function(self)
        self:UnregisterAllEvents()
        C_Timer.After(4, function()
            local B = ns.modules.Bars
            if not (TR.db and B and B.db and B.db.plate and B.db.wings) then return end
            if (TR.db.wingTab or "auto") == "quests" or TR.db.wingTab == "pins" then return end
            local get = (C_CVar and C_CVar.GetCVar) or _G.GetCVar
            local set = (C_CVar and C_CVar.SetCVar) or _G.SetCVar
            local okv, val = pcall(get, CVAR)
            local dm = _G.DamageMeter
            local state = { "cvar " .. CVAR .. " = " .. tostring(okv and val), "frame " .. tostring(dm and true or false)
                .. " shown " .. tostring(dm and dm:IsShown()) }
            if okv and val == "0" and not InCombatLockdown() then
                local oks = pcall(set, CVAR, "1")
                state[#state + 1] = "set to 1: " .. tostring(oks)
                if oks then
                    ns:Print("Turned on the game's damage meter for this character (it fills the console's right panel).")
                    -- The meter frame appears now: seat and style it.
                    C_Timer.After(0.5, function()
                        local MM = ns.modules.Minimap
                        if not InCombatLockdown() then
                            if MM and MM.ArrangeAround then pcall(MM.ArrangeAround, MM) elseif B.ApplyPlate then pcall(B.ApplyPlate, B) end
                        end
                        pcall(TR.ApplyConsole, TR)
                    end)
                end
            elseif (not okv or val == nil) and not (dm and dm:IsShown()) then
                ns:Print("The damage panel is empty because the game's Damage Meter is off: turn it on in Options > Gameplay Enhancements.")
            end
            if MinimalUIDB then MinimalUIDB.dmstate = state end
        end)
    end)
end
