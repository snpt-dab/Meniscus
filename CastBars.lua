local _, ns = ...
local CreateFrame = ns.CreateFrame
local T = ns.Theme

local CB = ns:NewModule("CastBars", { enabled = true })

local EVENTS = {
    "UNIT_SPELLCAST_START", "UNIT_SPELLCAST_STOP", "UNIT_SPELLCAST_FAILED",
    "UNIT_SPELLCAST_INTERRUPTED", "UNIT_SPELLCAST_DELAYED",
    "UNIT_SPELLCAST_CHANNEL_START", "UNIT_SPELLCAST_CHANNEL_STOP",
    "UNIT_SPELLCAST_CHANNEL_UPDATE",
}
local CHANNEL = {
    UNIT_SPELLCAST_CHANNEL_START = true, UNIT_SPELLCAST_CHANNEL_UPDATE = true,
}
local STOP = {
    UNIT_SPELLCAST_STOP = true, UNIT_SPELLCAST_FAILED = true,
    UNIT_SPELLCAST_INTERRUPTED = true, UNIT_SPELLCAST_CHANNEL_STOP = true,
}

-- Some of the game's own spells carry an internal note in their name
-- ("Opening - No Text" for opening a basket or chest): shown without it.
-- (A name the client hides from addons is passed through untouched.)
local function clean(name)
    if type(name) ~= "string" or issecretvalue(name) then return name end
    return (name:gsub("%s*%-%s*No Text$", ""))
end

-- A bar that ends fades out, quickly, and is then put away (0.1.821, asked
-- for: "have the cast bar very quickly fade when it's finished, rather
-- than just blinking out"). While it fades `h.fading` is set: to anything
-- asking whether a cast shows it is gone already (`ends`), a second end
-- heard meanwhile does not start the fade over, and a cast beginning takes
-- the bar back at full strength (`start`). `now`: put away at once (the
-- unit behind the bar changed; nothing to show). A bar nobody can see (its
-- unit frame is hidden) is put away at once too: its OnUpdate would not
-- run, and it would stand half faded when the frame came back.
local FADE = 0.15
local function away(h)
    h.fading = nil
    h:SetScript("OnUpdate", nil)
    h:Hide()
    h:SetAlpha(1)
end
local function fadeStep(self, dt)
    local left = (self.fadeLeft or 0) - (dt or 0)
    if left <= 0 then return away(self) end
    self.fadeLeft = left
    self:SetAlpha(left / FADE)
end
local function stop(h, now)
    if now or not h:IsVisible() then return away(h) end
    if h.fading then return end
    h.fading, h.fadeLeft = true, FADE
    h:SetScript("OnUpdate", fadeStep)
end

-- ── Whose end is it (0.1.808) ─────────────────────────────────────────────
-- Reported: "i have a macro set up on my Wrath spell, and it sometimes
-- fires without triggering the cast bar". The bar was put away on ANY
-- stop, failure or interruption heard for its unit. A key pressed again
-- while the cast is running is an attempt of its own, and the game answers
-- it with UNIT_SPELLCAST_FAILED ("another action is in progress"): the bar
-- of the cast still running went with it, and nothing brought it back.
-- The game's own bar (CastingBarFrame.lua, HandleCastStop and
-- HandleInterruptOrSpellFailed) puts itself away only for the cast it is
-- showing: "self.casting and castID == self.castID", and for a channel
-- only on the channel's own stop. The same here, by what can be compared:
--   1. the cast id (seventh of UnitCastingInfo, second of the event), where
--      both are readable: the game's own rule;
--   2. else the bar number (castBarID: tenth of UnitCastingInfo, eleventh
--      of UnitChannelInfo, last of the event; never hidden, but whether
--      this client fills it is not known);
--   3. else a failure heard while the unit is still casting is kept (the
--      twice-a-second look in start() puts a bar away that nobody ended),
--      and anything else ends the bar as before.
-- What was decided is counted in MinimalUIDB.caststop ("/men cast" lists it).
local function plain(v) return v ~= nil and not issecretvalue(v) end

local function noteCast(h, channel)
    h.channel = channel and true or false
    h.castID, h.barID = nil, nil
    if channel then
        local _, _, _, _, _, _, _, _, _, _, barID = UnitChannelInfo(h.unit)
        if plain(barID) then h.barID = barID end
    else
        local _, _, _, _, _, _, castID, _, _, barID = UnitCastingInfo(h.unit)
        if plain(castID) then h.castID = castID end
        if plain(barID) then h.barID = barID end
    end
end

-- true: the event ends what the bar shows. The second value says why, for
-- the count (nil: nothing was showing).
local function ends(h, event, guid, barID)
    if not h:IsShown() or h.fading then return true end
    if event == "UNIT_SPELLCAST_CHANNEL_STOP" then
        if h.channel then return true, "a channel's own end" end
        return false, "a channel's end while a cast shows: kept"
    end
    if h.channel then return false, "a cast's end or failure while a channel shows: kept" end
    if h.castID ~= nil and plain(guid) then
        if guid == h.castID then return true, "its own, by cast id" end
        return false, "another attempt's, by cast id: kept"
    end
    if h.barID ~= nil and plain(barID) and type(barID) == type(h.barID) then
        if barID == h.barID then return true, "its own, by bar number" end
        return false, "another attempt's, by bar number: kept"
    end
    if event == "UNIT_SPELLCAST_FAILED" then
        local c = UnitCastingInfo(h.unit)
        if issecretvalue(c) or c ~= nil then return false, "a failure while still casting, nothing to compare: kept" end
    end
    return true, "nothing to compare: taken as its own"
end

local function stopNote(unit, why)
    if not (why and MinimalUIDB) then return end
    local t = type(MinimalUIDB.caststop) == "table" and MinimalUIDB.caststop or {}
    MinimalUIDB.caststop = t
    local k = (unit == "player" and "you: " or "others: ") .. why
    t[k] = (t[k] or 0) + 1
end

-- Preferred path: duration objects work with secret values via SetTimerDuration.
-- Fallback: raw start/end times, only usable when not secret.
local function start(h, channel)
    local unit = h.unit
    -- (a bar on its way out is taken back whole)
    if h.fading then h.fading = nil; h:SetAlpha(1) end
    noteCast(h, channel)
    local getDur = channel and UnitChannelDuration or UnitCastingDuration
    local dur = getDur and getDur(unit)
    local info = channel and UnitChannelInfo or UnitCastingInfo

    if dur and h.bar.SetTimerDuration then
        local interp = Enum and Enum.StatusBarInterpolation and Enum.StatusBarInterpolation.Immediate
        local dirs = Enum and Enum.StatusBarTimerDirection
        local dir = dirs and (channel and dirs.RemainingTime or dirs.ElapsedTime)
        h.bar:SetTimerDuration(dur, interp, dir)
        h.name:SetText(clean((info(unit))))
        h.path = "duration"
        -- The end of a cast is normally announced. It isn't when the caster
        -- goes out of sight mid-cast or as it lands (a mage teleporting
        -- away): the bar stayed up for good. So, twice a second: still
        -- casting? (A hidden answer counts as yes.)
        local acc = 0
        h:SetScript("OnUpdate", function(self, dt)
            acc = acc + dt
            if acc < 0.5 then return end
            acc = 0
            local gone = not UnitExists(unit)
            if not gone then
                local c, ch = UnitCastingInfo(unit), UnitChannelInfo(unit)
                gone = not issecretvalue(c) and c == nil and not issecretvalue(ch) and ch == nil
            end
            if gone then stop(self) end
        end)
        h:Show()
        return
    end

    local name, _, _, st, et = info(unit)
    if name == nil or issecretvalue(st) or issecretvalue(et) then
        h.path = "unavailable"
        return stop(h, true)
    end
    h.bar:SetMinMaxValues(st, et)
    h.name:SetText(clean(name))
    h:SetScript("OnUpdate", function(self)
        local now = GetTime() * 1000
        self.bar:SetValue(channel and (st + et - now) or now)
        -- (Past its end with no word that it ended: done.)
        if now > et + 300 then stop(self) end
    end)
    h.path = "times"
    h:Show()
end

-- slot = true (party): the bar sits tight under the health pill, in the
-- space the power pill would take (party members have a power orb instead).
local function create(parent, unit, below, slot)
    -- 16:1 pill to match the generated mask: parent width (224) x 14.
    local w = parent:GetWidth()
    local h = ns:CreatePillBar(parent, w, w / 16)
    h.unit = unit
    -- The small frame (pet / target-of-target) sits tight under the big
    -- one; while it's shown the cast bar drops below it instead.
    local function place()
        if slot then
            h:ClearAllPoints()
            h:SetPoint("TOP", parent.healthPill or parent, "BOTTOM", 0, -3)
            return
        end
        -- Player portrait on the health orb: there is no frame to hang
        -- under, so the bar sits above the orb.
        local UF = ns.modules.UnitFrames
        local O = ns.modules.Orbs
        if unit == "player" and UF and UF.orbStyleOn and O and O.health then
            h:ClearAllPoints()
            local dome, qb = _G.MinimalUI_MinimapDome, _G.MinimalUIQuickBuff
            local B = ns.modules.Bars
            if dome and B and B.charSlot then
                -- Quick Buff lives on the character panel and the target's
                -- portrait stands above the map: the cast bar sits just
                -- clear of the dome's top edge, between the two.
                h:SetPoint("BOTTOM", dome, "TOP", 0, 4)
            elseif dome and qb then
                -- Minimap dome layout: above the Quick Buff pill (which
                -- sits on the dome), whether or not the pill is showing.
                h:SetPoint("BOTTOM", qb, "TOP", 0, 8)
            elseif dome then
                h:SetPoint("BOTTOM", dome, "TOP", 0, 40)
            else
                h:SetPoint("BOTTOM", O.health, "TOP", 0, 14)
            end
            return
        end
        local y = -6
        -- (In the target strip its target sits beside it, not under it.)
        local beside = unit == "target" and UF and UF.targetStrip
        if below and below:IsShown() and not beside then y = y - (ns.SMALL_FRAME_GAP or 8) - below:GetHeight() end
        h:ClearAllPoints()
        if beside then
            -- Target strip: the portrait hangs under the frame, so the cast
            -- bar goes on top of it.
            -- (On the health pill itself: the strip shows no power pill
            -- above it.)
            h:SetPoint("BOTTOM", parent.healthPill or parent, "TOP", 0, 3)
        else
            h:SetPoint("TOP", parent, "BOTTOM", 0, y)
        end
    end
    place()
    h.place = place
    if below then
        below:HookScript("OnShow", place)
        below:HookScript("OnHide", place)
    end
    h:Hide()
    h.bar:SetStatusBarColor(T.accent[1], T.accent[2], T.accent[3], 0.95)
    -- Target and focus: an enemy's cast you can interrupt is amber, one you
    -- can't is grey; anything else keeps the accent colour. Whether a cast
    -- can be interrupted is hidden from addons on this client, but the
    -- game's own cast bar for the unit raises a shield on casts that can't
    -- be, and that can be seen; a change mid-cast comes as an event.
    if unit == "target" or unit == "focus" then
        local function blizzBar()
            if unit == "target" then return _G.TargetFrameSpellBar or (_G.TargetFrame and _G.TargetFrame.spellbar) end
            return _G.FocusFrameSpellBar or (_G.FocusFrame and _G.FocusFrame.spellbar)
        end
        -- 0.1.709. The game's own code shows the straight way: whether a
        -- cast can be interrupted is the eighth thing UnitCastingInfo
        -- returns (the seventh of UnitChannelInfo), and though it may come
        -- hidden, a texture can be coloured by a hidden yes-or-no
        -- (SetVertexColorFromBoolean). So the fill is coloured from that,
        -- with no look at the game's unseen bar and no waiting for it.
        -- Beside the old way: used where the game gives an answer and takes
        -- the colouring; "/men cast kick old" puts it aside. What happened
        -- is counted in MinimalUIDB.castkick.
        local GREY = CreateColor(0.46, 0.46, 0.52, 0.95)
        local AMBER = CreateColor(1.0, 0.76, 0.28, 0.95)
        local PLAIN = CreateColor(T.accent[1], T.accent[2], T.accent[3], 0.95)
        local function kickNote(what)
            if not MinimalUIDB then return end
            local t = type(MinimalUIDB.castkick) == "table" and MinimalUIDB.castkick or {}
            MinimalUIDB.castkick = t
            t[what] = (t[what] or 0) + 1
        end
        local function byTheGame(shielded, enemy)
            if MinimalUIDB and MinimalUIDB.castKickOld then return false end
            local locked = shielded
            if locked == nil then
                local name, _, _, _, _, _, _, ni = UnitCastingInfo(unit)
                if issecretvalue(name) or name ~= nil then
                    locked = ni
                else
                    local cname, _, _, _, _, _, ci = UnitChannelInfo(unit)
                    if issecretvalue(cname) or cname ~= nil then locked = ci end
                end
            end
            if locked == nil then kickNote("the game gave no answer: the old way") return false end
            local tex = h.bar:GetStatusBarTexture()
            if not (tex and tex.SetVertexColorFromBoolean) then kickNote("no colouring by a yes-or-no here: the old way") return false end
            local ok = pcall(tex.SetVertexColorFromBoolean, tex, locked, GREY, enemy and AMBER or PLAIN)
            if not ok then kickNote("the colouring was refused: the old way") return false end
            kickNote(shielded ~= nil and "told by an event" or (issecretvalue(locked) and "asked: a hidden answer, coloured by it"
                or (locked and "asked: can't be interrupted" or "asked: can be interrupted")))
            return true
        end
        function h.paintKick(shielded)
            local foe = UnitCanAttack("player", unit)
            if issecretvalue(foe) then foe = false end
            local okG, done = pcall(byTheGame, shielded, foe)
            if okG and done then return end
            if not okG then kickNote("error: " .. tostring(done):sub(1, 120)) end
            if shielded == nil then
                local sb = blizzBar()
                local sh = sb and sb.BorderShield
                shielded = (sh and sh.IsShown and sh:IsShown()) and true or false
            end
            local enemy = UnitCanAttack("player", unit)
            if issecretvalue(enemy) then enemy = false end
            if shielded then h.bar:SetStatusBarColor(0.46, 0.46, 0.52, 0.95)
            elseif enemy then h.bar:SetStatusBarColor(1.0, 0.76, 0.28, 0.95)
            else h.bar:SetStatusBarColor(T.accent[1], T.accent[2], T.accent[3], 0.95) end
        end
    end

    -- Spell name in two layers, split at the fill's moving edge: light text
    -- where the dark track shows, dark text (like the unit frame names)
    -- where the fill has reached. Each copy is clipped to its own side.
    local fill = h.bar:GetStatusBarTexture()
    local clipFill = CreateFrame("Frame", nil, h.bar)
    clipFill:SetClipsChildren(true)
    clipFill:SetPoint("TOPLEFT", h.bar, "TOPLEFT")
    clipFill:SetPoint("BOTTOMRIGHT", fill, "BOTTOMRIGHT")
    local clipTrack = CreateFrame("Frame", nil, h.bar)
    clipTrack:SetClipsChildren(true)
    clipTrack:SetPoint("TOPLEFT", fill, "TOPRIGHT")
    clipTrack:SetPoint("BOTTOMRIGHT", h.bar, "BOTTOMRIGHT")
    local x = (w / 16) / 2 + 2

    h.name = clipTrack:CreateFontString(nil, "OVERLAY")
    local fsz = slot and 9 or 10
    ns:SetFont(h.name, fsz, "", true)
    h.name:SetTextColor(unpack(T.text))
    h.name:SetShadowOffset(1, -1)
    h.name:SetShadowColor(0, 0, 0, 0.8)
    h.name:SetPoint("LEFT", h, "LEFT", x, 0)

    local dark = clipFill:CreateFontString(nil, "OVERLAY")
    ns:SetFont(dark, fsz, "", true)
    dark:SetTextColor(0.07, 0.07, 0.08, 1)
    dark:SetShadowOffset(1, -1)
    dark:SetShadowColor(1, 1, 1, 0.25)
    dark:SetPoint("LEFT", h, "LEFT", x, 0)
    hooksecurefunc(h.name, "SetText", function(_, t) dark:SetText(t) end)
    h.nameDark = dark

    local ev = CreateFrame("Frame")
    for _, e in ipairs(EVENTS) do ev:RegisterUnitEvent(e, unit) end
    if h.paintKick then
        pcall(ev.RegisterUnitEvent, ev, "UNIT_SPELLCAST_INTERRUPTIBLE", unit)
        pcall(ev.RegisterUnitEvent, ev, "UNIT_SPELLCAST_NOT_INTERRUPTIBLE", unit)
    end
    -- (The game's bar decides about its shield in its own handler for the
    -- same event: looked at a moment later.)
    local function kickSoon()
        if not h.paintKick then return end
        pcall(h.paintKick)
        C_Timer.After(0.05, function() if h:IsShown() then pcall(h.paintKick) end end)
        C_Timer.After(0.25, function() if h:IsShown() then pcall(h.paintKick) end end)
    end
    h.kickSoon = kickSoon
    ev:SetScript("OnEvent", function(_, event, _, guid, _, a4, a5)
        local ok, err = pcall(function()
            if event == "UNIT_SPELLCAST_INTERRUPTIBLE" then return h.paintKick(false) end
            if event == "UNIT_SPELLCAST_NOT_INTERRUPTIBLE" then return h.paintKick(true) end
            if STOP[event] then
                -- (see "Whose end is it": an interruption and a channel's
                -- stop carry who interrupted before the bar number)
                local barID = a4
                if event == "UNIT_SPELLCAST_INTERRUPTED" or event == "UNIT_SPELLCAST_CHANNEL_STOP" then barID = a5 end
                local mine, why = ends(h, event, guid, barID)
                stopNote(unit, why)
                if mine then stop(h) end
                return
            end
            start(h, CHANNEL[event] or false)
            kickSoon()
        end)
        if not ok then h.path = "error: " .. tostring(err) end
    end)
    local change = ({ target = "PLAYER_TARGET_CHANGED", focus = "PLAYER_FOCUS_CHANGED" })[unit]
    if change then
        ev:RegisterEvent(change)
        local base = ev:GetScript("OnEvent")
        ev:SetScript("OnEvent", function(self, event, ...)
            if event == change then
                stop(h, true) -- (another unit now: nothing to fade)
                pcall(function()
                    if UnitCastingInfo(unit) then start(h, false); kickSoon()
                    elseif UnitChannelInfo(unit) then start(h, true); kickSoon() end
                end)
                return
            end
            base(self, event, ...)
        end)
    end
    return h
end

function CB:OnInit()
    local UF = ns.modules.UnitFrames
    if not (UF and UF.player and UF.target) then return end
    self.player = create(UF.player, "player", UF.pet)
    self.target = create(UF.target, "target", UF.tot)
    if UF.focus then self.focus = create(UF.focus, "focus") end
    -- Party members: a slim bar under each one's health pill.
    self.party = {}
    for i, pf in ipairs(UF.party or {}) do
        local ok, h = pcall(create, pf, "party" .. i, nil, true)
        if ok then
            h:SetFrameLevel(pf:GetFrameLevel() + 2)
            self.party[i] = h
        end
    end
end

ns.commands.cast = function(rest)
    -- "/men cast kick old | new": how "can't be interrupted" is found out
    local how = type(rest) == "string" and rest:match("^%s*kick%s*(%a*)")
    if how and MinimalUIDB then
        if how == "old" then MinimalUIDB.castKickOld = true elseif how == "new" then MinimalUIDB.castKickOld = nil end
        ns:Print("Cast bars, whether a cast can be interrupted: " .. (MinimalUIDB.castKickOld and "as before 0.1.709, from the game's unseen bar (/men cast kick new changes back)."
            or "asked of the game (/men cast kick old puts that aside)."))
        for what, n in pairs(type(MinimalUIDB.castkick) == "table" and MinimalUIDB.castkick or {}) do ns:Print("  " .. what .. ": " .. n) end
        return
    end
    for _, k in ipairs({ "player", "target", "focus" }) do
        local h = CB[k]
        ns:Print(k, "cast bar path:", tostring(h and h.path))
    end
    for what, n in pairs(MinimalUIDB and type(MinimalUIDB.caststop) == "table" and MinimalUIDB.caststop or {}) do
        ns:Print("  " .. what .. ": " .. n)
    end
end
