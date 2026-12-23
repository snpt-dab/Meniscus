local _, ns = ...
local CreateFrame = ns.CreateFrame
-- ── Window docks ──────────────────────────────────────────────────────────
-- One system for where windows go and how many are open. Two docks sit on
-- the console: a window opens in the left or the right one, its bottom edge
-- just above the wings. Each dock holds one window, so two can be open: a
-- window takes its usual side if free, else the other; a third replaces the
-- one open longest. The world map is too wide for a dock; it opens centered
-- and closes the docked windows (and a docked window closes it).
-- Dragging a window across the middle of the screen changes its side, which
-- is remembered; it then settles into that dock. Esc closes our windows one
-- at a time, newest first.
--
-- Windows are found by their global name, as they come to exist (ours are
-- built on first use, Blizzard's load on demand). Nothing is reparented and
-- no Blizzard function is replaced: we hook show / hide and set points.
-- Protected windows (the bags, Blizzard's panels) are left alone in combat
-- and caught up when it ends.
local W = ns:NewModule("Windows", { enabled = true, sides = {} })

local MANAGED = {
    MinimalUICharacter = "left", MinimalUISpellbook = "left", MinimalUIQuestLog = "left",
    MinimalUIDialog = "left", MinimalUIMerchant = "left", MinimalUITrainer = "left",
    MinimalUIProfessions = "left", MinimalUIProfessionsBook = "left",
    MinimalUIBank = "left", MinimalUIMail = "left", MinimalUIBestiary = "left",
    MinimalUIInspect = "right", MinimalUIBags = "right",
    -- Blizzard windows we restyle in place.
    CollectionsJournal = "left", SocialUIFrame = "left", FriendsFrame = "left", CharacterFrame = "left",
    CommunitiesFrame = "left", LFGParentFrame = "left", PlayerSpellsFrame = "left",
    WorldMapFrame = "center", MeniscusArena = "center",
}
ns.ManagedWindows = MANAGED -- (the recorder reads which frames are windows)
-- Pinned windows have one place and keep it: they are never moved to the
-- other dock, never closed to make room, and nothing else is seated in
-- their dock while they are open. The bags: always on the right, whatever
-- else is up (the map included).
local PINNED = { MinimalUIBags = "right" }
local MARGIN = 18          -- from the screen edge
local LIFT = 12            -- gap between the wings' top and a window's bottom
local MAP_FLOOR = 330      -- the map stays above the dome and the target strip

local hooked = {}          -- frame -> name
local waiting = {}         -- names not yet seen
local open = {}            -- frame -> side, while it is shown and docked
local stack = {}           -- our own open windows, oldest first (for Esc)
local pending = {}         -- frame -> "place" / "hide", owed after combat
local seating = {}         -- frame -> true while we are the one calling SetPoint
local seated = {}          -- frame -> the side it was last put at (0.1.940)
local proxy, proxySelf

local function isOurs(name) return name:sub(1, 9) == "MinimalUI" end
local function locked(f) return InCombatLockdown() and f:IsProtected() end

local function sideOf(name)
    if PINNED[name] then return PINNED[name] end
    local s = W.db and W.db.sides and W.db.sides[name]
    if MANAGED[name] == "center" then return "center" end
    return (s == "left" or s == "right") and s or MANAGED[name]
end

-- A frame that is shown but is really one of our "ghosts" (kept shown at
-- alpha 0 / tiny scale so its interaction stays alive) is not a window.
local function real(f)
    if not f:IsShown() then return false end
    local a, sc = f:GetAlpha(), f:GetScale()
    return a > 0.05 and sc > 0.05
end

local function dockBottom()
    local B = ns.modules.Bars
    if B and B.db and B.db.plate and B.db.wings and B.plate and B.plate:IsShown() then
        return 14 + 210 + LIFT   -- the wings' top (Bars:ApplyPlate: wy + WING_H)
    end
    return 150
end

-- A side's place for a window: the corner (its own and the screen's) and how
-- far from it, in the window's own units.
local function spot(f, side)
    local s = f:GetScale()
    if not s or s <= 0 then s = 1 end
    local sh = UIParent:GetHeight()
    local h = (f:GetHeight() or 0) * s
    if side == "center" then
        local y = MAP_FLOOR + math.max(0, (sh - 10 - MAP_FLOOR - h) / 2)
        if y + h > sh - 10 then y = math.max(10, sh - 10 - h) end
        return "BOTTOM", 0, y / s
    end
    local y = dockBottom()
    if y + h > sh - 10 then y = math.max(10, sh - 10 - h) end
    if side == "right" then return "BOTTOMRIGHT", -MARGIN / s, y / s end
    return "BOTTOMLEFT", MARGIN / s, y / s
end

local function place(f, side)
    if locked(f) then pending[f] = "place" return end
    if side == "pin" then side = PINNED[hooked[f]] or "right" end
    seated[f] = side
    local p, x, y = spot(f, side)
    seating[f] = true
    f:ClearAllPoints()
    f:SetPoint(p, UIParent, p, x, y)
    seating[f] = nil
end

-- (0.1.824) Never closed from here: hidden by addon code, the game's spells
-- window places the action bars as ours on its way out, and they are then
-- refused in a fight (Spellbook.lua, "left to the game"). Whatever opens
-- beside it shares the dock with it.
local KEEP = { PlayerSpellsFrame = true }
local function close(f)
    local name = hooked[f]
    if KEEP[name] and not (MinimalUIDB and MinimalUIDB.spellswinOld == true) then return false end
    if locked(f) then pending[f] = "hide" return false end
    if name == "MinimalUIBags" and ns.modules.Bags and ns.modules.Bags.Close then
        ns.modules.Bags:Close("window")
    elseif not isOurs(name) and HideUIPanel and not InCombatLockdown() then
        HideUIPanel(f)
        if f:IsShown() then f:Hide() end
    else
        f:Hide()
    end
    return true
end

local function syncProxy()
    if not proxy then return end
    local any = false
    for i = 1, #stack do if stack[i]:IsShown() and not locked(stack[i]) then any = true break end end
    proxySelf = true
    proxy:SetShown(any)
    proxySelf = false
end

local function unstack(f)
    for i = #stack, 1, -1 do if stack[i] == f then table.remove(stack, i) end end
end

-- A window came up: settle it in a dock and clear what it replaces.
-- It takes its usual side if that dock is free, otherwise the other dock;
-- with both in use it replaces whichever window has been open longest.
-- "forced" is a side the user chose by dragging: the window there moves
-- across if the other dock is free, and closes otherwise.
local order, seq = {}, 0
local function occupant(side, except)
    for other, oside in pairs(open) do
        if other ~= except and oside == side and other:IsShown() and real(other) then return other end
    end
end
local function flip(side) return side == "left" and "right" or "left" end
-- Is a pinned window holding this dock? (Pinned windows are recorded in
-- "open" as "pin", so occupant() never returns them: they can't be moved
-- or picked for closing.)
local function pinnedOn(side, except)
    for other, oside in pairs(open) do
        if oside == "pin" and other ~= except and PINNED[hooked[other]] == side
            and other:IsShown() and real(other) then return true end
    end
    return false
end
local function free(side, except) return not occupant(side, except) and not pinnedOn(side, except) end

-- ── Put away for a window over the middle (0.1.1240) ────────────────────
-- Asked for: "if i want to craft 80 Bolt of Linen Cloth, that the Curios
-- game is available without interrupting the crafting". READ: a window
-- over the middle (the map, Curios) closes the docked windows, and the
-- professions window's closing closes the profession, which ends a "make
-- all". So a window's module may ask to be PUT AWAY instead of closed:
-- ns.WindowAway(name, away, back). `away(f)` hides the window its own way
-- and answers true if it wants to come back (anything else: closed as
-- before); `back(f)` is called once no window over the middle is up any
-- more, a frame later (a closing is heard in the middle of another
-- window's opening, and the docks' list must not change under it). A
-- window shown again by anything else meanwhile is simply no longer owed.
-- Never in a fight for a guarded window (it can't be hidden there).
local AWAY, parked = {}, {}
function ns.WindowAway(name, away, back) AWAY[name] = { away = away, back = back } end
local function putAway(f)
    local a = AWAY[hooked[f] or ""]
    if not a or locked(f) then return false end
    local ok, did = pcall(a.away, f)
    if not (ok and did == true) or f:IsShown() then return false end
    parked[f] = true
    return true
end
local function middleUp()
    for g, n in pairs(hooked) do
        if MANAGED[n] == "center" and g:IsShown() and real(g) then return true end
    end
    return false
end
local function bringBack()
    if not next(parked) or middleUp() then return end
    local list = {}
    for g in pairs(parked) do list[#list + 1] = g end
    for _, g in ipairs(list) do
        parked[g] = nil
        local a = AWAY[hooked[g] or ""]
        if a and a.back and not g:IsShown() then pcall(a.back, g) end
    end
end
-- ── end of put away

local function opened(f, forced)
    local name = hooked[f]
    if not name or not real(f) then return end
    parked[f] = nil
    local side = sideOf(name)
    if PINNED[name] then
        -- Takes its dock. Whatever sits there moves across if there is
        -- room, and closes otherwise. Nothing else is touched.
        local occ = occupant(side, f)
        if occ then
            -- With the other dock in use too, the older of the two windows
            -- goes, not simply the one in the way: a merchant that had
            -- just opened beside the NPC's dialog was being closed by the
            -- bags it opened itself.
            local across = occupant(flip(side), f)
            if across and (order[across] or 0) <= (order[occ] or 0) then
                close(across)
                across = nil
            end
            if not across and not pinnedOn(flip(side), f) then
                open[occ] = flip(side); place(occ, flip(side))
            else
                close(occ)
            end
        end
        side = "pin"
    elseif side == "center" then
        for other, oside in pairs(open) do
            if other ~= f and oside ~= "pin" and other:IsShown() and real(other) then
                if not putAway(other) then close(other) end
            end
        end
    else
        for other, oside in pairs(open) do
            if other ~= f and oside == "center" and other:IsShown() and real(other) then close(other) end
        end
        -- (0.1.940) A guarded window of ours shown in a fight (the
        -- professions window, by its key) can't be moved until the fight
        -- ends: the dock it stands in is its side, and what is there makes
        -- way, as for a window dragged there.
        if not forced and not open[f] and isOurs(name) and locked(f)
            and (seated[f] == "left" or seated[f] == "right") then
            forced = seated[f]
        end
        if forced then
            side = forced
            if pinnedOn(side, f) then side = flip(side) end
            local occ = occupant(side, f)
            if occ then
                if free(flip(side), f) then open[occ] = flip(side); place(occ, flip(side))
                else close(occ) end
            end
        elseif open[f] and open[f] ~= "center" then
            side = open[f]            -- already docked: stay put
        elseif not free(side, f) then
            if free(flip(side), f) then
                side = flip(side)
            else
                -- Both docks in use: the window open longest makes way
                -- (never a pinned one).
                local a, b2 = occupant(side, f), occupant(flip(side), f)
                local victim = (a and b2) and (((order[a] or 0) <= (order[b2] or 0)) and a or b2) or a or b2
                if victim then
                    side = open[victim]
                    close(victim)
                end
            end
        end
    end
    if not open[f] then seq = seq + 1; order[f] = seq end
    open[f] = side
    place(f, side)
    if isOurs(name) then unstack(f); stack[#stack + 1] = f end
    syncProxy()
end

local function closed(f)
    open[f] = nil
    pending[f] = nil
    unstack(f)
    syncProxy()
    if next(parked) then C_Timer.After(0, bringBack) end
end

-- Where a window would go if it opened now, without closing anything.
local function guessSide(f, name)
    if open[f] then return open[f] end
    local side = sideOf(name)
    if side ~= "center" and not free(side, f) and free(flip(side), f) then side = flip(side) end
    return side
end

-- (0.1.940) A window of ours that is NOT up is put where it would open now.
-- The player, of the professions key: "during combat the panel opens high on
-- the top left of the screen, but out of combat it opens in the standard
-- zone at the bottom left". READ: that window holds guarded buttons, its key
-- shows it in a fight by a guarded snippet, and place() may not move a
-- guarded window in a fight (it only owes the move), so the window came up
-- wherever it last stood: at its first-time place, high on the left, in a
-- session where it had not been opened out of a fight yet. So its module
-- asks for this as a fight begins (before the lock). True when it was put.
function ns.WindowSeat(f)
    local name = f and hooked[f]
    if not name or f:IsShown() or locked(f) then return false end
    place(f, guessSide(f, name))
    return true
end
function ns.WindowSeatedAt(f) return f and seated[f] or nil end
-- (0.1.1052) Where a window of the docks' would be put if it opened now: the
-- corner, how far from it in the window's own units, and the side. Nothing
-- is moved. For the talents window, which guarded code of ours puts there
-- in a fight (Spellbook.lua, "The talents window's place in a fight").
function ns.WindowSpot(f)
    local name = f and hooked[f]
    if not name then return nil end
    local side = guessSide(f, name)
    if side == "pin" then side = PINNED[name] or "right" end
    local p, x, y = spot(f, side)
    return p, x, y, side
end

local function dropSpecial(name)
    for i = #UISpecialFrames, 1, -1 do
        if UISpecialFrames[i] == name then table.remove(UISpecialFrames, i) end
    end
end

local function hook(name, f, building)
    hooked[f] = name
    waiting[name] = nil
    local ours = isOurs(name)
    local shown, hidden
    if ours then
        -- Our windows are hooked while their module is still building them,
        -- and the module then sets its own OnShow / OnHide scripts, which
        -- would replace script hooks made here. So the methods are hooked
        -- (they fire on every call, shown already or not), and the scripts
        -- are hooked once the build is over (below): a window can also be
        -- shown without any Show call (the bags, by their secure toggle).
        shown = function(self)
            if not self:IsShown() then return end
            dropSpecial(name)
            if real(self) then
                opened(self)
            elseif not open[self] then
                -- Shown still invisible, to fade in (the bank): it isn't
                -- taken in until it can be seen, but it is put in its dock
                -- now. It used to fade in wherever it stood, then jump to
                -- the dock half a second later.
                place(self, guessSide(self, name))
            end
        end
        hidden = function(self)
            if not self:IsShown() and (open[self] or pending[self]) then closed(self) end
        end
        hooksecurefunc(f, "Show", shown)
        hooksecurefunc(f, "Hide", hidden)
        hooksecurefunc(f, "SetShown", function(self) if self:IsShown() then shown(self) else hidden(self) end end)
    end
    f:HookScript("OnShow", function(self)
        if ours then
            -- (Covered by the method hooks; kept for a window nobody re-scripts.)
            if not open[self] then dropSpecial(name); opened(self) end
        else
            -- Blizzard's panel code positions the window right after showing
            -- it, and a ghosted window is hidden again at once: decide one
            -- frame later what it replaces. It is put in its dock right
            -- away though, so it is never drawn in the wrong place.
            if real(self) then place(self, guessSide(self, name)) end
            C_Timer.After(0, function() opened(self) end)
        end
    end)
    f:HookScript("OnHide", closed)
    if ours then
        -- Esc goes through our proxy (one window per press) instead.
        dropSpecial(name)
        -- Dropped after a drag: the half of the screen it is in becomes its side.
        hooksecurefunc(f, "StopMovingOrSizing", function(self)
            if not self:IsShown() or sideOf(name) == "center" then return end
            if PINNED[name] then
                -- A pinned window goes back where it lives.
                C_Timer.After(0, function() if self:IsShown() then opened(self) end end)
                return
            end
            local x = self:GetCenter()
            if not x then return end
            local side = (x * self:GetScale() < UIParent:GetWidth() / 2) and "left" or "right"
            W.db.sides[name] = side
            C_Timer.After(0, function() if self:IsShown() then opened(self, side) end end)
        end)
    else
        -- The panel manager re-centers its windows whenever another opens or
        -- closes: put ours back in its dock.
        hooksecurefunc(f, "SetPoint", function(self)
            if seating[self] or not open[self] then return end
            if locked(self) then pending[self] = "place" return end
            place(self, open[self])
        end)
    end
    if building then
        -- Still being put together by its module, which hides it and shows
        -- it when ready: the show hook docks it. (Not positioned here: the
        -- module may still be anchoring it, and two anchors would stretch
        -- it.) If it was simply left shown, settle it once the build is over.
        C_Timer.After(0, function()
            if shown then
                f:HookScript("OnShow", shown)
                f:HookScript("OnHide", hidden)
            end
            if f:IsShown() and not open[f] then dropSpecial(name); opened(f) end
        end)
    elseif f:IsShown() then
        if ours then opened(f) else C_Timer.After(0, function() opened(f) end) end
    end
end

-- Called by the window shell (Shell.lua) the moment one of our windows is
-- built, so it is docked before it is first drawn. (Finding windows by
-- polling left the first open of each one visible at its old position for
-- a moment.)
function ns.WindowBuilt(f)
    local name = f and f.GetName and f:GetName()
    if name and waiting[name] then
        local ok, err = pcall(hook, name, f, true)
        if not ok then waiting[name] = nil; ns:Print("Windows " .. name .. ": " .. tostring(err)) end
    end
end

-- Blizzard windows: hook every one that exists (at login, and again each
-- time a load-on-demand part of the UI arrives, which is before its window
-- is first shown).
local function sweep()
    for name in pairs(waiting) do
        local f = _G[name]
        if type(f) == "table" and f.HookScript and not (f.IsForbidden and f:IsForbidden()) then
            local ok, err = pcall(hook, name, f)
            if not ok then waiting[name] = nil; ns:Print("Windows " .. name .. ": " .. tostring(err)) end
            return sweep() -- the table changed: start over
        end
    end
end

-- The trade window is not docked: while trading you want the character
-- panel or the bags open beside it (to hand over what you are wearing or
-- carrying), and both docks may be taken. It sits in the middle of the
-- screen, between the docks and above our windows, and is put back there
-- when the game's panel manager moves it.
local function seatTrade()
    local f = _G.TradeFrame
    if type(f) ~= "table" or f.__muiSeat or not f.HookScript then return end
    f.__muiSeat = true
    local busy = false
    local function seat()
        if busy then return end
        busy = true
        pcall(function()
            f:ClearAllPoints()
            f:SetPoint("CENTER", UIParent, "CENTER", 0, 70)
            f:SetFrameStrata("HIGH")
        end)
        busy = false
    end
    hooksecurefunc(f, "SetPoint", function() if not busy then seat() end end)
    f:HookScript("OnShow", seat)
    if f:IsShown() then seat() end
end

-- The dressing room (0.1.612) is not docked either: it is asked for from
-- a window that has to stay up (a quest's rewards, a merchant), and the
-- game opened it on top of that window. It stands beside whatever is in
-- the left dock, or, with only the right dock in use, beside that; with
-- neither it is left where the game puts it.
local function seatDress()
    local f = _G.DressUpFrame
    if type(f) ~= "table" or f.__muiSeat or not f.HookScript then return end
    f.__muiSeat = true
    local busy = false
    local function seat()
        if busy or not f:IsShown() then return end
        local l, r = occupant("left", f), occupant("right", f)
        if not (l or r) then return end
        busy = true
        pcall(function()
            f:ClearAllPoints()
            if l then f:SetPoint("BOTTOMLEFT", l, "BOTTOMRIGHT", 14, 0)
            else f:SetPoint("BOTTOMRIGHT", r, "BOTTOMLEFT", -14, 0) end
            -- (too tall for the screen from there: brought down to fit)
            local top, sh = f:GetTop(), UIParent:GetHeight()
            local k = f:GetEffectiveScale() / UIParent:GetEffectiveScale()
            if top and top * k > sh - 10 then
                local at = l or r
                local drop = (top * k - (sh - 10)) / k
                f:ClearAllPoints()
                if l then f:SetPoint("BOTTOMLEFT", at, "BOTTOMRIGHT", 14, -drop)
                else f:SetPoint("BOTTOMRIGHT", at, "BOTTOMLEFT", -14, -drop) end
            end
        end)
        busy = false
    end
    hooksecurefunc(f, "SetPoint", function() if not busy then seat() end end)
    f:HookScript("OnShow", function() seat(); C_Timer.After(0, seat) end)
    if f:IsShown() then seat() end
end

function W:OnInit(db)
    self.db = db
    db.sides = db.sides or {}
    pcall(seatTrade)
    pcall(seatDress)
    for name in pairs(MANAGED) do waiting[name] = true end

    proxy = CreateFrame("Frame", "MeniscusEscProxy", UIParent)
    proxy:Hide()
    table.insert(UISpecialFrames, "MeniscusEscProxy")
    proxy:SetScript("OnHide", function()
        if proxySelf then return end
        -- (When: Bags.lua asks, so that one Esc closes one window.)
        ns.EscClosedAt = GetTime()
        -- Esc: close the newest of our windows that can be closed now.
        for i = #stack, 1, -1 do
            local f = stack[i]
            if f:IsShown() and not locked(f) then close(f) break end
        end
        C_Timer.After(0, syncProxy)
    end)

    local driver = CreateFrame("Frame")
    local acc = 0
    sweep()
    -- A slow safety net for anything the two paths above miss.
    driver:SetScript("OnUpdate", function(self, dt)
        acc = acc + dt
        if acc < 1 then return end
        acc = 0
        if not next(waiting) then self:SetScript("OnUpdate", nil) return end
        sweep()
    end)
    -- One of our windows is up but was never taken in (so Esc would skip
    -- it and open the game menu instead): the bags can be shown by their
    -- secure toggle with no call or script of ours seeing it, or while
    -- still too faint to count as there. Looked for twice a second; what
    -- it catches is noted (MinimalUIDB.escdiag) so the cause can be found.
    C_Timer.NewTicker(0.5, function()
        for f, name in pairs(hooked) do
            if not open[f] and isOurs(name) and f:IsShown() then
                local a, sc = f:GetAlpha(), f:GetScale()
                if real(f) then
                    dropSpecial(name)
                    pcall(opened, f)
                    if MinimalUIDB then
                        MinimalUIDB.escdiag = date("%H:%M:%S") .. " caught " .. name .. " alpha " .. tostring(a) .. " scale " .. tostring(sc)
                    end
                end
            end
        end
    end)
    driver:RegisterEvent("PLAYER_REGEN_ENABLED")
    driver:RegisterEvent("ADDON_LOADED")
    driver:SetScript("OnEvent", function(_, e)
        if e == "ADDON_LOADED" then sweep(); pcall(seatTrade); pcall(seatDress) return end
        for f, what in pairs(pending) do
            pending[f] = nil
            if what == "hide" then close(f)
            elseif f:IsShown() and open[f] then place(f, open[f]) end
        end
        syncProxy()
    end)
end

-- /men windows : turn docking on / off (takes a reload).
ns.commands.windows = function()
    local mdb = W.db or (ns.db and ns.db.modules and ns.db.modules.Windows)
    if not mdb then return end
    mdb.enabled = mdb.enabled == false
    ns:Print("Window docking " .. (mdb.enabled and "on" or "off") .. ". /reload to apply.")
end
