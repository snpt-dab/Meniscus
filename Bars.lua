local _, ns = ...
local CreateFrame = ns.CreateFrame
local T = ns.Theme

-- Restyles Blizzard's own action buttons (so paging/stances keep working) and
-- lays them out:
--   [bar 2: 3x4] [health orb] [ main bar: 12 in a row ] [power orb] [bar 3: 3x4]
-- With the minimap dome on (Minimap.lua) the main bar splits around it:
--   [health orb] [1 2 3 / 4 5 6] ( dome ) [7 8 9 / 0 - =] [power orb]
-- (two blocks of 3 x 2: a single split row would not fit between the orbs).
-- Bar 2 / bar 3 blocks are anchored to the orbs, so they follow when orbs move.
-- Escape hatch if anything misbehaves: /men actionbars, then /reload.

local DEFAULT_MAIN = { x = 0, y = 30 }

local Bars = ns:NewModule("Bars", {
    enabled = true,
    main  = { size = 44, gap = 4, x = DEFAULT_MAIN.x, y = DEFAULT_MAIN.y },
    small = { size = 26, gap = 3, cols = 4, margin = 14 }, -- ~60% of main
    -- A dark rounded plate behind the whole bottom row (side bars, orbs,
    -- main bar, minimap dome), so it reads as one console. /men console
    plate = true,
    -- The plate runs the full width of the screen and seats the chat window
    -- in its left wing and the damage meter in its right. /men console wings
    wings = true,
    wingFill = 0.5, -- share of each wing's width the chat / meter panel takes (outer side)
    petGrid = true, -- empty pet action slots are drawn too (/men petgrid)
})

local function safe(fn, ...)
    local ok, err = pcall(fn, ...)
    if not ok then Bars.lastError = err end
    return ok
end

local function killRegion(r)
    if not r then return end
    safe(function()
        r:SetAlpha(0)
        if r.Hide then r:Hide() end
        if not r.__muiHooked and r.Show then
            r.__muiHooked = true
            hooksecurefunc(r, "Show", function(self) self:SetAlpha(0) end)
        end
    end)
end

local ROUND = "Interface/AddOns/Meniscus/Media/rounded.tga"

local function newMask(owner)
    local m = owner:CreateMaskTexture()
    m:SetTexture(ROUND, "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
    return m
end

local function fadeGroup(region, from, to)
    local ag = region:CreateAnimationGroup()
    local a = ag:CreateAnimation("Alpha")
    a:SetFromAlpha(from)
    a:SetToAlpha(to)
    a:SetDuration(0.12)
    ag:SetToFinalAlpha(true)
    return ag
end

-- Our proc glow on/off; Blizzard's alert frame stays but is invisible.
local function setProc(b, on)
    local p = b and b.__muiProc
    if not p then return end
    p.glow:SetShown(on)
    p.ring:SetShown(on)
    if on then p.anim:Play() else p.anim:Stop() end
    for _, key in ipairs({ "SpellActivationAlert", "overlay" }) do
        local alert = b[key]
        if alert and alert.SetAlpha then alert:SetAlpha(0) end
    end
end

local procHooked = false
local function hookProcs()
    if procHooked then return end
    procHooked = true
    local M = _G.ActionButtonSpellAlertManager
    if M and M.ShowAlert then
        hooksecurefunc(M, "ShowAlert", function(_, b) setProc(b, true) end)
        hooksecurefunc(M, "HideAlert", function(_, b) setProc(b, false) end)
    end
    if type(_G.ActionButton_ShowOverlayGlow) == "function" then
        hooksecurefunc("ActionButton_ShowOverlayGlow", function(b) setProc(b, true) end)
        hooksecurefunc("ActionButton_HideOverlayGlow", function(b) setProc(b, false) end)
    end
end

local function skin(b, fontSize, thick)
    hookProcs()
    if not b.__muiSkinned then
        b.__muiSkinned = true

        killRegion(b.SlotBackground)
        killRegion(b.SlotArt)
        killRegion(b.Border)
        killRegion(b.FlyoutBorder)
        killRegion(b.FlyoutBorderShadow)
        -- The gold separators between slots: each button's own right / bottom
        -- divider, shown when Edit Mode's bar art is on (fresh layouts).
        killRegion(b.RightDivider)
        killRegion(b.BottomDivider)
        killRegion(b.LeftDivider)
        killRegion(b.TopDivider)
        if b.GetNormalTexture then killRegion(b:GetNormalTexture()) end

        -- Rounded back plate: ring (+ accent hover ring) under a dark fill.
        local back = CreateFrame("Frame", nil, b)
        back:SetAllPoints(b)
        back:SetFrameLevel(math.max(b:GetFrameLevel() - 1, 0))

        local outer = newMask(back)
        outer:SetAllPoints(back)
        local innerBack = newMask(back)
        innerBack:SetPoint("TOPLEFT", back, "TOPLEFT", thick, -thick)
        innerBack:SetPoint("BOTTOMRIGHT", back, "BOTTOMRIGHT", -thick, thick)

        local ring = back:CreateTexture(nil, "BACKGROUND", nil, 0)
        ring:SetAllPoints()
        ring:SetColorTexture(unpack(T.border))
        ring:AddMaskTexture(outer)
        b.__muiRing = ring

        local hover = back:CreateTexture(nil, "BACKGROUND", nil, 1)
        hover:SetAllPoints()
        hover:SetColorTexture(unpack(T.accent))
        hover:AddMaskTexture(outer)
        hover:SetAlpha(0)

        local plate = back:CreateTexture(nil, "BACKGROUND", nil, 2)
        plate:SetPoint("TOPLEFT", thick, -thick)
        plate:SetPoint("BOTTOMRIGHT", -thick, thick)
        plate:SetColorTexture(0.06, 0.06, 0.07, 0.95)
        plate:AddMaskTexture(innerBack)

        local innerB = newMask(b)
        innerB:SetPoint("TOPLEFT", b, "TOPLEFT", thick, -thick)
        innerB:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", -thick, thick)

        -- Proc glow (spell activation): a gold rounded halo just outside the
        -- button plus a gold ring, pulsing. Replaces Blizzard's square flipbook.
        local halo = newMask(back)
        b.__muiMasks = { outer, innerBack, innerB, halo }
        halo:SetPoint("TOPLEFT", back, "TOPLEFT", -4, 4)
        halo:SetPoint("BOTTOMRIGHT", back, "BOTTOMRIGHT", 4, -4)
        local glow = back:CreateTexture(nil, "BACKGROUND", nil, -1)
        glow:SetPoint("TOPLEFT", back, "TOPLEFT", -4, 4)
        glow:SetPoint("BOTTOMRIGHT", back, "BOTTOMRIGHT", 4, -4)
        glow:SetColorTexture(1.0, 0.80, 0.30, 0.55)
        glow:AddMaskTexture(halo)
        local procRing = back:CreateTexture(nil, "BACKGROUND", nil, 1)
        procRing:SetAllPoints()
        procRing:SetColorTexture(1.0, 0.84, 0.38, 1)
        procRing:AddMaskTexture(outer)
        local procAnim = glow:CreateAnimationGroup()
        local pa = procAnim:CreateAnimation("Alpha")
        pa:SetFromAlpha(1)
        pa:SetToAlpha(0.25)
        pa:SetDuration(0.55)
        pa:SetSmoothing("IN_OUT")
        procAnim:SetLooping("BOUNCE")
        glow:Hide()
        procRing:Hide()
        b.__muiProc = { glow = glow, ring = procRing, anim = procAnim }

        local fadeIn, fadeOut = fadeGroup(hover, 0, 1), fadeGroup(hover, 1, 0)
        b:HookScript("OnEnter", function() fadeOut:Stop(); fadeIn:Play() end)
        b:HookScript("OnLeave", function() fadeIn:Stop(); fadeOut:Play() end)

        local icon = b.icon or b.Icon
        if icon then
            safe(function()
                if b.IconMask and icon.RemoveMaskTexture then
                    icon:RemoveMaskTexture(b.IconMask)
                    b.IconMask:Hide()
                end
                icon:ClearAllPoints()
                icon:SetPoint("TOPLEFT", thick, -thick)
                icon:SetPoint("BOTTOMRIGHT", -thick, thick)
                icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
                icon:AddMaskTexture(innerB)
            end)
        end

        safe(function()
            local hl = b.GetHighlightTexture and b:GetHighlightTexture()
            if hl then hl:SetColorTexture(1, 1, 1, 0.10); hl:SetAllPoints(b); hl:AddMaskTexture(innerB) end
            local pu = b.GetPushedTexture and b:GetPushedTexture()
            if pu then pu:SetColorTexture(T.accent[1], T.accent[2], T.accent[3], 0.30); pu:SetAllPoints(b); pu:AddMaskTexture(innerB) end
            local ck = b.GetCheckedTexture and b:GetCheckedTexture()
            if ck then ck:SetColorTexture(T.accent[1], T.accent[2], T.accent[3], 0.22); ck:SetAllPoints(b); ck:AddMaskTexture(innerB) end
            if b.Name then b.Name:SetAlpha(0) end
        end)

        -- Cooldown swipes: inset to the icon and drawn with the rounded
        -- texture, so the dark sweep matches the button shape (not a square).
        for _, cd in ipairs({ b.cooldown, b.chargeCooldown, b.lossOfControlCooldown }) do
            if cd then
                safe(function()
                    cd:ClearAllPoints()
                    cd:SetPoint("TOPLEFT", b, "TOPLEFT", thick, -thick)
                    cd:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", -thick, thick)
                    cd:SetSwipeTexture(ROUND)
                    cd:SetSwipeColor(0, 0, 0, 0.65)
                end)
            end
        end

        -- Blizzard's square cast/interrupt/targeting animations on the button
        -- (the yellow fill while casting). Our cast bars cover this; silence
        -- them with alpha (combat-safe, no Show/Hide on secure children).
        for _, key in ipairs({ "SpellCastAnimFrame", "InterruptDisplay", "TargetReticleAnimFrame" }) do
            local anim = b[key]
            if anim then
                safe(function()
                    anim:SetAlpha(0)
                    hooksecurefunc(anim, "SetAlpha", function(self, a)
                        if a ~= 0 then self:SetAlpha(0) end
                    end)
                end)
            end
        end
    end

    safe(function()
        -- Edit Mode "icon size" can scale the bar (parent) or the button, which shrinks
        -- our sizes and offsets. Make the button's effective scale equal UIParent's.
        local parent = b:GetParent()
        if parent then
            local want = UIParent:GetEffectiveScale() / parent:GetEffectiveScale()
            if math.abs(b:GetScale() - want) > 0.001 then b:SetScale(want) end
        end
        if b.HotKey then
            ns:SetFont(b.HotKey, fontSize, "OUTLINE")
            b.HotKey:ClearAllPoints()
            b.HotKey:SetPoint("TOPRIGHT", -2, -2)
            -- The main bar's keys sit in a bubble on the button's corner
            -- (as the level does on a portrait): a dark disc with the
            -- hairline ring, wider for a longer key ("S1", "M4"), drawn
            -- above the icon and its cooldown sweep so the key can always
            -- be read. The key text itself is the game's (it still turns
            -- red out of range); it is only moved into the bubble.
            local bname = b.GetName and b:GetName()
            if type(bname) == "string" and bname:find("^ActionButton%d+$") then
                local kb = b.__muiKeyBubble
                if not kb then
                    kb = CreateFrame("Frame", nil, b)
                    kb:SetFrameLevel(b:GetFrameLevel() + 6)
                    kb:SetSize(15, 15)
                    kb:SetPoint("CENTER", b, "TOPRIGHT", -5, -5)
                    ns.RoundedRect(kb, -8, 0, 7.5, T.border[1], T.border[2], T.border[3], 1)
                    ns.RoundedRect(kb, -7, 1, 6.5, 0.05, 0.05, 0.06, 0.96)
                    kb:Hide()
                    b.__muiKeyBubble = kb
                    pcall(b.HotKey.SetParent, b.HotKey, kb)
                end
                ns:SetFont(b.HotKey, math.max(9, fontSize), "")
                b.HotKey:SetShadowOffset(0, 0)
                b.HotKey:ClearAllPoints()
                b.HotKey:SetPoint("CENTER", kb, "CENTER", 0, 0)
                pcall(b.HotKey.SetWidth, b.HotKey, 0)
                b.HotKey:SetJustifyH("CENTER")
            end
            -- A button with no key bound shows the game's range mark in
            -- that corner instead: a "●" character, white in range and
            -- red out of it. Our font has no such character, so it came
            -- out as an empty box. The character is hidden and a small
            -- red dot of our own shows while the target is out of range.
            if not b.__muiRangeDot then
                b.__muiRangeDot = true
                local hk = b.HotKey
                local dot = b:CreateTexture(nil, "OVERLAY", nil, 2)
                dot:SetTexture("Interface/AddOns/Meniscus/Media/circle.tga")
                dot:SetSize(7, 7)
                dot:SetPoint("TOPRIGHT", -4, -4)
                dot:SetVertexColor(0.92, 0.30, 0.26, 1)
                dot:Hide()
                local mark = _G.RANGE_INDICATOR
                -- The game turns the key text red while the target is out
                -- of the action's range. That is read here, and the whole
                -- icon is tinted red with it (the key text alone is easy to
                -- miss). Back in range the icon gets the game's own
                -- colours again: plain, blue when you can't afford it, grey
                -- when you can't use it.
                local icon = b.icon or b.Icon
                local function usableTint()
                    if not icon then return end
                    local slot = b.action
                    local okU, usable, noMana = pcall(IsUsableAction, slot)
                    if not okU or issecretvalue(usable) or issecretvalue(noMana) then icon:SetVertexColor(1, 1, 1) return end
                    if usable then icon:SetVertexColor(1, 1, 1)
                    elseif noMana then icon:SetVertexColor(0.5, 0.5, 1.0)
                    else icon:SetVertexColor(0.4, 0.4, 0.4) end
                end
                local wasFar = false
                local function sync()
                    local t = hk:GetText()
                    local isMark = type(t) == "string" and not issecretvalue(t) and mark ~= nil and t == mark
                    hk:SetAlpha(isMark and 0 or 1)
                    local kb = b.__muiKeyBubble
                    if kb then
                        local real = type(t) == "string" and not issecretvalue(t) and t ~= "" and not isMark and hk:IsShown()
                        if real then
                            local w = hk:GetStringWidth()
                            if type(w) ~= "number" or issecretvalue(w) then w = 8 end
                            kb:SetWidth(math.max(15, math.ceil(w) + 8))
                        end
                        kb:SetShown(real and true or false)
                    end
                    local far = false
                    if hk:IsShown() then
                        local r, g = hk:GetTextColor()
                        far = type(r) == "number" and not issecretvalue(r) and r > 0.8 and g < 0.35
                    end
                    dot:SetShown(far and isMark)
                    if far ~= wasFar then
                        wasFar = far
                        b.__muiFar = far
                        if icon then
                            if far then icon:SetVertexColor(0.95, 0.30, 0.28) else pcall(usableTint) end
                        end
                    end
                end
                -- The game re-colours the icon whenever usability changes:
                -- the red goes back on while still out of range.
                if icon and b.UpdateUsable then
                    hooksecurefunc(b, "UpdateUsable", function(self)
                        if self.__muiFar then icon:SetVertexColor(0.95, 0.30, 0.28) end
                    end)
                end
                for _, m in ipairs({ "SetText", "SetVertexColor", "SetTextColor", "Show", "Hide", "SetShown" }) do
                    if hk[m] then hooksecurefunc(hk, m, sync) end
                end
                sync()
            end
        end
        if b.Count then
            ns:SetFont(b.Count, fontSize + 1, "OUTLINE")
            b.Count:ClearAllPoints()
            b.Count:SetPoint("BOTTOMRIGHT", -2, 2)
        end
    end)
end

local function newAnchor(name, w, h)
    local a = CreateFrame("Frame", name, UIParent)
    a:SetSize(w, h)
    return a
end

-- Width of the gap the minimap dome needs in the middle of the main bar,
-- or nil when the dome is off. (Read from the saved settings: this module
-- starts before the minimap's.)
local DOME_MARGIN = 14
function Bars:DomeGap()
    local mm = ns.modules.Minimap and ns.modules.Minimap.db
    if not mm then mm = ns.db and ns.db.modules and ns.db.modules.Minimap end
    if type(mm) ~= "table" or mm.enabled == false or not mm.dome then return nil end
    return (mm.domeD or 130) + 11 + DOME_MARGIN * 2
end

-- The totem bar's seat and look (see Arrange).
-- (0.1.766, reported: in a fight the bar went back to where the game has
-- it, and came back after. Read in the game's source: the bar is one of
-- its "bottom action bars", and EditModeManager's
-- UpdateBottomActionBarPositions sets every one of them in place again
-- whenever any of them changes, in a fight too, where ours can't be put
-- back. So the bar itself is no longer moved. Its buttons are taken out of
-- it, once and out of a fight, onto a frame of our own that the game never
-- places; the game's own code anchors them to "their parent", which is
-- then ours, so its later layout lands here as well.)
local TOTEM_KIDS = { "MultiCastSummonSpellButton", "MultiCastRecallSpellButton",
                     "MultiCastSlotButton1", "MultiCastSlotButton2", "MultiCastSlotButton3", "MultiCastSlotButton4" }
-- THE TOTEM LIST, SIDEWAYS (0.1.791, asked with a screenshot: the game's
-- list of totems for a slot stood as a tall green column over the party
-- frames). Read in the game's code (MultiCastActionBarFrame.lua): the list
-- is one plain frame, MultiCastFlyoutFrame, filled and placed by
-- MultiCastFlyoutFrame_ToggleFlyout each time it opens: its buttons are
-- stacked upwards once, when made, and its height set. After each opening
-- the buttons are laid in a row on a dark plate above the slot, each icon
-- round, the game's green art unseen. The close button stays (the game
-- has no other way to shut the list without choosing): a small cross at
-- the row's right end. Nothing of the game's is written to, only placed.
--
-- ITS LOOK (0.1.905, from the player's picture of the list open on 0.1.904,
-- measured). Three things were off. The plate was a square-cornered box
-- with a square hairline: it is a pill now, like every other plate of ours
-- that holds round things. The list took the SCALE of the totems' seat
-- (about 1.5 with the orbs), so its icons came out nearly as large as the
-- orbs they belong to: it is held to LIST.K of the screen's units whatever
-- the seat's scale. And it stood on the slot button's middle, which is
-- drawn a little left of the orb (the face, TZ.Face): it stands on the
-- face's. The cross is the windows' own: a small disc with two lines.
local LIST = { K = 1.2, X = 3 }
Bars.TotemList = LIST
-- The scale to give the list so one of its units is K of the screen's.
function LIST.Scale(parentEff, uiEff, k)
    if type(parentEff) ~= "number" or type(uiEff) ~= "number" or parentEff <= 0 or uiEff <= 0 then return nil end
    return (k or LIST.K) * uiEff / parentEff
end
-- What the list stands over: the element's face where it has one.
function LIST.Over(slot)
    local Z = Bars.TZ
    if Z and Z.Face and slot then
        local ok, face = pcall(Z.Face, slot)
        if ok and face then return face end
    end
    return slot
end
do
    local SIZE, GAP, PADX, H = 24, 5, 9, 34
    local CIRCLE = "Interface/AddOns/Meniscus/Media/circle.tga"
    local dressed = setmetatable({}, { __mode = "k" })
    local plate
    local function dress(b)
        if dressed[b] then return end
        dressed[b] = true
        local m = b:CreateMaskTexture()
        m:SetTexture(CIRCLE, "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
        m:SetAllPoints(b)
        if b.icon then b.icon:AddMaskTexture(m) end
        local ringMask = b:CreateMaskTexture()
        ringMask:SetTexture(CIRCLE, "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
        ringMask:SetPoint("TOPLEFT", b, "TOPLEFT", -2, 2)
        ringMask:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", 2, -2)
        local ring = b:CreateTexture(nil, "BACKGROUND", nil, -2)
        ring:SetPoint("TOPLEFT", b, "TOPLEFT", -2, 2)
        ring:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", 2, -2)
        ring:SetColorTexture(unpack(T.border))
        ring:AddMaskTexture(ringMask)
        local hl = b.GetHighlightTexture and b:GetHighlightTexture()
        if hl then hl:AddMaskTexture(m) end
    end
    local function lay(fr, _, slot)
        if not fr or not fr.IsShown or not fr:IsShown() then return end
        if Bars.db and Bars.db.totemListRow == false then return end
        if not plate then
            plate = true
            if fr.top then fr.top:SetAlpha(0) end
            if fr.middle then fr.middle:SetAlpha(0) end
            if type(ns.RoundedRect) == "function" then
                -- (a pill: the hairline, and the fill a unit inside it)
                ns.RoundedRect(fr, -8, 0, H / 2, T.border[1], T.border[2], T.border[3], T.border[4] or 1)
                ns.RoundedRect(fr, -7, 1, H / 2 - 1, 0.06, 0.06, 0.07, 0.96)
                LIST.round = true
            else
                local edge = fr:CreateTexture(nil, "BACKGROUND", nil, -8)
                edge:SetAllPoints(fr)
                edge:SetColorTexture(unpack(T.border))
                local fill = fr:CreateTexture(nil, "BACKGROUND", nil, -7)
                fill:SetPoint("TOPLEFT", fr, "TOPLEFT", 1, -1)
                fill:SetPoint("BOTTOMRIGHT", fr, "BOTTOMRIGHT", -1, 1)
                fill:SetColorTexture(0.06, 0.06, 0.07, 0.96)
            end
            local cb = _G.MultiCastFlyoutFrameCloseButton
            if cb then
                local nt = cb.GetNormalTexture and cb:GetNormalTexture()
                if nt then nt:SetAlpha(0) end
                local ht = cb.GetHighlightTexture and cb:GetHighlightTexture()
                if ht then ht:SetAlpha(0) end
                -- (the windows' cross, Shell.lua: a disc and two lines)
                local dim = T.textDim or { 0.6, 0.6, 0.6 }
                local cm = cb:CreateMaskTexture()
                cm:SetTexture(CIRCLE, "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
                cm:SetAllPoints(cb)
                local disc = cb:CreateTexture(nil, "BACKGROUND")
                disc:SetAllPoints(cb)
                disc:SetColorTexture(0.16, 0.16, 0.18, 1)
                disc:AddMaskTexture(cm)
                local xs = {}
                if cb.CreateLine then
                    for i, q in ipairs({ { -1, 1, 1, -1 }, { -1, -1, 1, 1 } }) do
                        local l = cb:CreateLine(nil, "ARTWORK")
                        l:SetThickness(1.5)
                        l:SetStartPoint("CENTER", cb, q[1] * LIST.X, q[2] * LIST.X)
                        l:SetEndPoint("CENTER", cb, q[3] * LIST.X, q[4] * LIST.X)
                        l:SetColorTexture(dim[1], dim[2], dim[3], 1)
                        xs[i] = l
                    end
                end
                LIST.disc, LIST.lines = disc, xs
                cb:HookScript("OnEnter", function()
                    disc:SetColorTexture(T.accent[1], T.accent[2], T.accent[3], 1)
                    for _, l in ipairs(xs) do l:SetColorTexture(0.06, 0.06, 0.07, 1) end
                end)
                cb:HookScript("OnLeave", function()
                    disc:SetColorTexture(0.16, 0.16, 0.18, 1)
                    for _, l in ipairs(xs) do l:SetColorTexture(dim[1], dim[2], dim[3], 1) end
                end)
            end
            pcall(fr.SetClampedToScreen, fr, true)
            -- (0.1.792, seen: the row opened UNDER the Quick Buff pills, which
            -- stand on the same height above the panel. An open list goes
            -- on top of them.)
            pcall(fr.SetFrameStrata, fr, "DIALOG")
        end
        local n = 0
        for _, b in ipairs(fr.buttons or {}) do
            if b:IsShown() then
                n = n + 1
                dress(b)
                b:ClearAllPoints()
                b:SetPoint("LEFT", fr, "LEFT", PADX + (n - 1) * (SIZE + GAP), 0)
            end
        end
        local cb = _G.MultiCastFlyoutFrameCloseButton
        local tail = 0
        if cb then
            cb:ClearAllPoints()
            cb:SetSize(16, 16)
            cb:SetPoint("RIGHT", fr, "RIGHT", -PADX, 0)
            tail = 16 + GAP + 2
        end
        fr:SetSize(PADX * 2 + n * SIZE + math.max(0, n - 1) * GAP + tail, H)
        -- (its size on screen, whatever the seat's scale. The frame is a
        -- plain one; were it ever guarded, a fight leaves it as it is.)
        local guarded = fr.IsProtected and fr:IsProtected() and InCombatLockdown()
        local par = fr.GetParent and fr:GetParent()
        local k = par and par.GetEffectiveScale and LIST.Scale(par:GetEffectiveScale(), UIParent:GetEffectiveScale())
        if k and not guarded and math.abs((fr:GetScale() or 1) - k) > 0.005 then fr:SetScale(k) end
        if slot then
            fr:ClearAllPoints()
            fr:SetPoint("BOTTOM", LIST.Over(slot), "TOP", 0, 6)
        end
    end
    if type(_G.MultiCastFlyoutFrame_ToggleFlyout) == "function" then
        hooksecurefunc("MultiCastFlyoutFrame_ToggleFlyout", function(fr, kind, slot)
            local ok, err = pcall(lay, fr, kind, slot)
            if not ok and MinimalUIDB then MinimalUIDB.totemListErr = tostring(err) end
        end)
    end
    -- THE LIST'S ARROW (0.1.933, from the player's picture: "it looks like a
    -- zoomed-in blizzard version (and probably is), and looks out of place").
    -- It is: ONE button of the game's, MultiCastFlyoutFrameOpenButton, 28 by
    -- 18 with a piece of the totem bar's art, which
    -- MultiCastFlyoutFrameOpenButton_Show makes the child of whatever is
    -- pointed at (a slot button, or call-all) and stands on its top edge. As
    -- that button's child it took the seat's scale, 1.5 or so with the orbs,
    -- and it stood on the slot button's middle, left of the orb. After each
    -- showing it is dressed as the list's cross is: a small dark disc, here
    -- with a chevron of two lines, lit when pointed at; held to the list's
    -- size on screen; on the FACE's middle. Its bottom reaches a little INTO
    -- the face: the game puts it away when the mouse is over neither it nor
    -- its element, so there must be no gap between the two.
    --
    -- ALL OF THEM AT ONCE (0.1.935; the player: "is there a way to make all
    -- chevrons for known totem types show up when the mouse is in the panel?
    -- right now i'm having to mouse over the totem orb, then move up to the
    -- space where the chevron circle is. mousing near the orb or over where
    -- the chevron WILL be doesn't work"). The game has ONE arrow and shows it
    -- only once an element's own button is pointed at; and nothing of ours may
    -- show it or open the list for it (the list's buttons act on what the
    -- game's code wrote: written by ours, the whole totem bar carries our
    -- mark). So three things, each leaving every act the game's:
    --   1. the arrow's FRAME is as wide as its element, the disc drawn at its
    --      middle: anywhere over an orb is "on the arrow" (the game asks the
    --      frame's own box when it decides to put the arrow away);
    --   2. each element's button hears the mouse that far ABOVE itself (its
    --      hit box, TZ.Reach, out of a fight): pointing where the arrow will
    --      be brings it, with no stop on the orb first;
    --   3. while the mouse is in the totems' well, every element without the
    --      real arrow wears a picture of it (TZ.Hints): no mouse, no click,
    --      the same art in the same place.
    local ARROW = { D = 14, IN = 3, X = 3, Y = 1.5, UP = 0.5, LEVEL = 60 }
    LIST.Arrow = ARROW
    -- The disc, its dark rim and the chevron, at the middle of a frame of
    -- any size. Returns the function that lights it, the disc, the lines.
    function ARROW.Art(f)
        local dim = T.textDim or { 0.6, 0.6, 0.6 }
        local function round(size, sub, r, g, b, a)
            local m = f:CreateMaskTexture()
            m:SetTexture(CIRCLE, "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
            m:SetSize(size, size)
            m:SetPoint("CENTER", f, "CENTER", 0, 0)
            local t = f:CreateTexture(nil, "BACKGROUND", nil, sub)
            t:SetSize(size, size)
            t:SetPoint("CENTER", f, "CENTER", 0, 0)
            t:SetColorTexture(r, g, b, a)
            t:AddMaskTexture(m)
            return t
        end
        -- (a rim in the plate's own dark, so the disc is cut clear of the orb's ring)
        round(ARROW.D + 3, -2, 0.06, 0.06, 0.07, 0.96)
        local disc = round(ARROW.D, 0, 0.16, 0.16, 0.18, 1)
        local ls = {}
        if f.CreateLine then
            -- (left foot to the tip, the tip to the right foot)
            for i, q in ipairs({ { -ARROW.X, -ARROW.Y, 0, ARROW.Y }, { 0, ARROW.Y, ARROW.X, -ARROW.Y } }) do
                local l = f:CreateLine(nil, "ARTWORK")
                l:SetThickness(1.5)
                l:SetStartPoint("CENTER", f, q[1], q[2] + ARROW.UP)
                l:SetEndPoint("CENTER", f, q[3], q[4] + ARROW.UP)
                l:SetColorTexture(dim[1], dim[2], dim[3], 1)
                ls[i] = l
            end
        end
        local function lit(on)
            if on then
                disc:SetColorTexture(T.accent[1], T.accent[2], T.accent[3], 1)
                for _, l in ipairs(ls) do l:SetColorTexture(0.06, 0.06, 0.07, 1) end
            else
                disc:SetColorTexture(0.16, 0.16, 0.18, 1)
                for _, l in ipairs(ls) do l:SetColorTexture(dim[1], dim[2], dim[3], 1) end
            end
        end
        return lit, disc, ls
    end
    -- How wide the arrow's frame is, in its own units: its element's width,
    -- never under the disc's.
    function ARROW.Wide(faceW, faceEff, ownEff)
        if type(faceW) ~= "number" or type(faceEff) ~= "number" or type(ownEff) ~= "number" or ownEff <= 0 then return ARROW.D end
        return math.max(ARROW.D, faceW * faceEff / ownEff)
    end
    -- How far the arrow stands over its element's top, in the ELEMENT's units.
    function ARROW.Reach(faceEff, uiEff)
        if type(faceEff) ~= "number" or type(uiEff) ~= "number" or faceEff <= 0 or uiEff <= 0 then return nil end
        return (ARROW.D - ARROW.IN) * LIST.K * uiEff / faceEff
    end
    local function arrow(ob, kind, parent)
        if not ob or not parent or not ob.IsShown or not ob:IsShown() then return end
        if Bars.db and Bars.db.totemListRow == false then return end
        if ob.IsProtected and ob:IsProtected() and InCombatLockdown() then return end
        local nt = ob.GetNormalTexture and ob:GetNormalTexture()
        if nt then nt:SetAlpha(0) end
        local ht = ob.GetHighlightTexture and ob:GetHighlightTexture()
        if ht then ht:SetAlpha(0) end
        if not ARROW.made then
            ARROW.made = true
            local lit, disc, ls = ARROW.Art(ob)
            ARROW.Lit, ARROW.disc, ARROW.lines = lit, disc, ls
            ob:HookScript("OnEnter", function() ARROW.Lit(true) end)
            ob:HookScript("OnLeave", function() ARROW.Lit(false) end)
        end
        -- (shown anew by the game: the mouse is on the element, not on it)
        if ARROW.Lit then ARROW.Lit(ob.IsMouseOver and ob:IsMouseOver() and true or false) end
        local par = ob.GetParent and ob:GetParent()
        local k = par and par.GetEffectiveScale and LIST.Scale(par:GetEffectiveScale(), UIParent:GetEffectiveScale())
        if k and math.abs((ob:GetScale() or 1) - k) > 0.005 then ob:SetScale(k) end
        -- (as wide as its element: all of the strip over the orb is the arrow's)
        local face = LIST.Over(parent)
        local wide = ARROW.D
        if face.GetWidth and face.GetEffectiveScale and ob.GetEffectiveScale then
            wide = ARROW.Wide(face:GetWidth(), face:GetEffectiveScale(), ob:GetEffectiveScale())
        end
        ob:SetSize(wide, ARROW.D)
        ob:ClearAllPoints()
        ob:SetPoint("BOTTOM", face, "TOP", 0, -ARROW.IN)
        -- (over the orb's glass, which lies on the element at level 40 to 50;
        -- the game gave it its new parent's level a moment ago)
        if ob.SetFrameLevel then pcall(ob.SetFrameLevel, ob, ARROW.LEVEL) end
    end
    if type(_G.MultiCastFlyoutFrameOpenButton_Show) == "function" then
        hooksecurefunc("MultiCastFlyoutFrameOpenButton_Show", function(ob, kind, parent)
            local ok, err = pcall(arrow, ob, kind, parent)
            if not ok and MinimalUIDB then MinimalUIDB.totemListErr = "arrow: " .. tostring(err) end
        end)
    end
end

function Bars:SeatTotems()
    local tb = _G.MultiCastActionBarFrame
    if not tb or InCombatLockdown() then return end
    if not tb.__muiTotem then
        tb.__muiTotem = true
        local function again() C_Timer.After(0, function() Bars:Arrange() end) end
        tb:HookScript("OnShow", again)
        tb:HookScript("OnHide", again)
        local ev = CreateFrame("Frame")
        pcall(ev.RegisterEvent, ev, "UPDATE_MULTI_CAST_ACTIONBAR")
        -- (a pet coming or going: the totems make way for it, or come back)
        -- (only where there are totems: a hunter's pet lays nothing out here)
        pcall(ev.RegisterUnitEvent, ev, "UNIT_PET", "player")
        ev:SetScript("OnEvent", function(_, e)
            if e == "UNIT_PET" and not (tb.IsShown and tb:IsShown()) then return end
            again()
        end)
    end
    -- the look: our ring and disc on each button, the game's green frames gone
    local names = { "MultiCastSummonSpellButton", "MultiCastRecallSpellButton" }
    for i = 1, 12 do names[#names + 1] = "MultiCastActionButton" .. i end
    for _, n in ipairs(names) do
        local b = _G[n]
        if b and not b.__muiTotemSkin then
            b.__muiTotemSkin = true
            pcall(skin, b, 8, 1.5)
            pcall(Bars.RoundStance, b, true)
            killRegion(b.overlayTex)
            killRegion(_G[n .. "Highlight"])
        end
    end
    for i = 1, 4 do
        local b = _G["MultiCastSlotButton" .. i]
        if b and not b.__muiTotemSkin then
            b.__muiTotemSkin = true
            killRegion(b.overlayTex)
            -- (the game's tile for an element with no spell chosen is a
            -- SQUARE in the element's colour, and it lies under every
            -- slot, chosen or not: seen in game as a tinted square behind
            -- each orb. Cut round; it stays, so an empty slot is still seen
            -- where there is no glass of ours over it.)
            local bg = b.background
            if bg and bg.AddMaskTexture and b.CreateMaskTexture then
                safe(function()
                    local m = b:CreateMaskTexture()
                    -- (the path in full: the file's name for it is a local made further down)
                    m:SetTexture("Interface/AddOns/Meniscus/Media/circle.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
                    m:SetAllPoints(b)
                    bg:AddMaskTexture(m)
                    b.__muiTileMask = m
                end)
            end
        end
    end
    local shown = tb.IsShown and tb:IsShown() and true or false
    local h = self.totemHolder
    if not h then
        if not shown then return end -- (no totems on this character: nothing to take over)
        h = CreateFrame("Frame", "MeniscusTotemSeat", UIParent, "SecureHandlerStateTemplate")
        h:SetSize(230, 38)
        local function xOf(f, fallback)
            local ok, _, _, _, x = pcall(f.GetPoint, f, 1)
            if ok and type(x) == "number" and not (issecretvalue and issecretvalue(x)) then return x end
            return fallback
        end
        local function move(f, x)
            if not f then return end
            f:SetParent(h)
            if x then
                f:ClearAllPoints()
                f:SetPoint("BOTTOMLEFT", h, "BOTTOMLEFT", x, 3)
            end
        end
        local ok, err = pcall(function()
            -- (the first element's place as the game has it now: 36, or 3
            -- when there is no call-all button yet)
            local first = _G.MultiCastSlotButton1 and xOf(_G.MultiCastSlotButton1, 36) or 36
            move(_G.MultiCastSummonSpellButton, 3)
            move(_G.MultiCastSlotButton1, first)
            for i = 2, 4 do move(_G["MultiCastSlotButton" .. i]) end
            for i = 1, 3 do
                local pg = _G["MultiCastActionPage" .. i]
                move(pg, pg and xOf(pg, first))
            end
            move(_G.MultiCastRecallSpellButton)
            move(_G.MultiCastFlyoutFrame)
            if tb.IsMouseEnabled and tb:IsMouseEnabled() then tb:EnableMouse(false) end
        end)
        if not ok then Bars.lastError = err end
        self.totemHolder = h
    end
    local seat = self.totemSeat
    local ok, err = pcall(function()
        -- (call-all and recall: on the well's edge as orbs, else back in
        -- the row, before anything is measured)
        local Z = Bars.TZ
        if Z and Z.Rim then Z.Rim(seat, h) end
        -- (the game's tile is unseen under an action button, glass or none)
        if Z and Z.Tile then
            for i = 1, 4 do Z.Tile(_G["MultiCastSlotButton" .. i]) end
        end
        local onlySlots = seat and seat.orbs and true or false
        h:ClearAllPoints()
        if not seat then
            -- (no character panel: on the game's bar, wherever that is)
            h:SetScale(1)
            h:SetPoint("BOTTOMLEFT", tb, "BOTTOMLEFT", 0, 0)
        else
            local k = seat.scale
            h:SetScale(k)
            h:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", seat.x / k, seat.y / k)
            -- Where the buttons really are in it (measured, not assumed):
            -- the last one's right edge goes on the seat's right end.
            local hl, lo, hi = h:GetLeft(), nil, nil
            for _, n in ipairs(TOTEM_KIDS) do
                local f = _G[n]
                if f and f.IsShown and f:IsShown() and (not onlySlots or n:find("Slot", 1, true)) then
                    -- (an element is where its FACE is: the action button
                    -- over the slot, which need not lie on it)
                    if Z and Z.Face and n:find("Slot", 1, true) then f = Z.Face(f) end
                    local l, r = f:GetLeft(), f:GetRight()
                    if type(l) == "number" and type(r) == "number" then
                        lo = (not lo or l < lo) and l or lo
                        hi = (not hi or r > hi) and r or hi
                    end
                end
            end
            if type(hl) == "number" and lo and hi then
                local was = self.totemSpan
                local span = { l = lo - hl, r = hi - hl, slots = onlySlots }
                self.totemSpan = span
                h:ClearAllPoints()
                -- (in the pet area: their middle on the well's middle)
                local hx = seat.mid and (seat.mid - (span.l + span.r) / 2 * k) or (seat.right - span.r * k)
                h:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", hx / k, seat.y / k)
                if Z and Z.Geo then
                    pcall(Z.Geo, h)
                    -- (and once more when things have settled: see TZ.Tile)
                    if not Bars.geoLater then
                        Bars.geoLater = true
                        C_Timer.After(2, function()
                            Bars.geoLater = nil
                            if not InCombatLockdown() then pcall(Z.Geo, h, true) end
                        end)
                    end
                end
                if not was or math.abs(was.l - span.l) > 0.5 or math.abs(was.r - span.r) > 0.5
                        or (was.slots or false) ~= span.slots then
                    -- (the stance row beside it is laid out from this width)
                    C_Timer.After(0, function() Bars:Arrange() end)
                end
            end
        end
        -- Shown while there are totems to call; away with the things the
        -- game hides its own bar for. (A rule the game applies, so it
        -- works in a fight.)
        local want = (shown or (type(tb.numActiveSlots) == "number" and tb.numActiveSlots > 0)) and true or false
        if want ~= h.__muiWant then
            h.__muiWant = want
            if want then
                RegisterStateDriver(h, "visibility", "[overridebar][vehicleui][possessbar] hide; show")
            else
                UnregisterStateDriver(h, "visibility")
                h:Hide()
            end
        end
    end)
    if not ok then Bars.lastError = err end
end

-- ── Totems in the pet area ────────────────────────────────────────────────
-- (0.1.840, asked for: "a clever and stylish way to do the shaman totems in
-- the pet zone so we're using that space".) A shaman has no pet, so the
-- console's right slot stood empty, and the totem buttons sat on the
-- character panel's top edge, pushing the Quick Buff pill and the party up.
-- Now, while no pet is out, the game's own totem buttons (the same ones:
-- taken onto our seat by SeatTotems above) sit in a well in the pet's
-- place, larger, and each element's disc is a small glass:
--   * no totem down: the picture under a dark veil;
--   * a totem down: the picture is lit and washed in the element's colour
--     from the bottom UP TO THE SHARE OF ITS TIME THAT IS LEFT, with a
--     bright line at that level (the meniscus), draining as it runs out;
--     above the line the veil stays; the time left is written under it.
-- This game shows a totem's time nowhere itself: its TotemFrame is not
-- loaded on this flavour (Blizzard_UnitFrame.toc: mainline, tbc, wrath,
-- cata, mists; not camelot).
-- How it is drawn: everything of ours is a PLAIN frame laid over the
-- game's slot button (no mouse: clicks and the list of totems go to the
-- game's buttons as before), so it may come and go in a fight. The level
-- is a vertical status bar; the veil is seen through a clipping frame that
-- ends at the bar's fill, so nothing of ours works out where the line is.
-- Whether a totem's times can be READ in a fight is not known here (the
-- game's notes mark GetTotemInfo "SecretWhenTotemSlotSecret"). Read plain,
-- they are drawn by us ten times a second. Hidden, they are handed to the
-- game: the bar by GetTotemDuration + SetTimerDuration (else the hidden
-- numbers straight into the bar), lit or not by SetAlphaFromBoolean, the
-- time as whole seconds by SetFormattedText. MinimalUIDB.totemdiag counts
-- which way each reading went: READ IT FIRST.
-- The elements' numbers are the game's (Constants.lua): 1 fire, 2 earth,
-- 3 water, 4 air; a slot button's GetID() is its element, 0 for none.
local TZ = { MAXK = 1.15, MINK = 0.8, PADX = 12, TEXT_H = 11, TEXT_GAP = 3,
             VEIL = 0.55, TINT = 0.30, LOW = 10, EVERY = 0.1,
             POUR = 0.4, DRAIN = 0.3, STAGGER = 0.07, FLASH = 0.5, FLASH_A = 0.55,
             SLOSH = 1.2, ROCK = 0.10, MOTES = 3,
             CIRCLE = "Interface/AddOns/Meniscus/Media/circle.tga",
             SPOT = "Interface/AddOns/Meniscus/Media/spot.tga",
             -- as orbs (0.1.843)
             ORB_MAXK = 1.6, ORB_VEIL = 0.62, ORB_TINT = 0.36, ORB_DEPTH = 0.40, ORB_GLOW = 9,
             RIM_D = 22, RIM_GAP = 6, CHIP_W = 30, CHIP_H = 12,
             FOCUS_GAP = 8, FOCUS_PET = 60, -- (60: where PlaceFocus stands it over a pet's panel)
             SWIRL = "Interface/AddOns/Meniscus/Media/swirl.tga",
             GLARE = "Interface/AddOns/Meniscus/Media/orb_glare.tga",
             RIMTEX = "Interface/AddOns/Meniscus/Media/orb_rim.tga" }
Bars.TZ = TZ
-- The look: orbs (0.1.843), or the plain discs of 0.1.840 ("/men totems
-- plain"; also where the orbs could not be built).
function TZ.Orbs() return not TZ.orbFail and not (Bars.db and Bars.db.totemLook == "plain") end
TZ.COLOR = {
    [1] = { 1.00, 0.50, 0.22 }, -- fire
    [2] = { 0.55, 0.80, 0.40 }, -- earth
    [3] = { 0.32, 0.68, 1.00 }, -- water
    [4] = { 0.82, 0.80, 1.00 }, -- air
}
-- THE FLOURISHES (0.1.841, asked for: "let's also add some panache to this
-- feature"). All of them live INSIDE the disc (no glow outside it), and all
-- but the first two work without knowing a totem's times:
--   * a totem dropped POURS in: the level rises from nothing in POUR
--     seconds; four dropped at once pour one after another (STAGGER);
--   * a totem taken away or recalled DRAINS in DRAIN seconds, the veil
--     coming back as it goes (plain readings only, like the pour);
--   * the disc flashes its colour once and the line rocks and settles;
--   * each element moves in its own way inside the liquid: embers rise in
--     fire, grains sink in earth, bubbles rise in water, wisps cross air.
--     They are children of a window that ends at the level, so they are
--     only ever seen in the liquid, whatever the level is;
--   * in the last LOW seconds the line and the time pulse.
-- Bars.db.totemFx == false (settings "Totem effects", /men totems fx):
-- none of it, the level alone.
-- A mote's numbers: speeds in disc-heights a second, its size as a share
-- of the disc, life in seconds, a = how bright at its brightest.
TZ.MOTE = {
    [1] = { vy = 0.55, sway = 0.05, life = 1.4, size = 0.14, c = { 1.00, 0.80, 0.40 }, a = 0.85, flicker = true },
    [2] = { vy = -0.16, sway = 0.02, life = 3.2, size = 0.11, c = { 0.82, 0.94, 0.60 }, a = 0.55 },
    [3] = { vy = 0.22, sway = 0.07, life = 2.6, size = 0.13, c = { 0.82, 0.93, 1.00 }, a = 0.60 },
    [4] = { vx = 0.50, sway = 0.04, life = 2.4, size = 0.10, wide = 2.6, c = { 0.95, 0.95, 1.00 }, a = 0.50 },
}
function TZ.FxOn() return not (Bars.db and Bars.db.totemFx == false) end
-- Where a mote is `age` seconds into its life: x, y as shares of the disc
-- (0, 0 its bottom left corner) and how bright (0 to 1; nothing at its
-- first and last moment, so none pops in or out).
function TZ.MoteAt(k, m, age)
    local u = age / m.life
    if u <= 0 or u >= 1 then return 0.5, 0.5, 0 end
    local a = math.sin(u * math.pi)
    local sway = (k.sway or 0) * math.sin(m.ph + age * 3)
    local x, y
    if k.vx then x, y = m.x0 + m.dir * k.vx * age, m.y0 + sway
    else x, y = m.x0 + sway, m.y0 + k.vy * age end
    if k.flicker then a = a * (0.6 + 0.4 * math.sin(m.ph + age * 23)) end
    return x, y, a
end
-- A mote's next life: where it starts and how long it lasts.
function TZ.MoteBorn(k, m, now)
    local r = math.random
    m.t0, m.life, m.ph = now, k.life * (0.7 + 0.6 * r()), r() * 6.28
    if k.vx then
        m.dir = r() < 0.5 and -1 or 1
        m.x0, m.y0 = m.dir > 0 and -0.1 or 1.1, 0.15 + 0.7 * r()
    elseif k.vy > 0 then
        m.x0, m.y0 = 0.2 + 0.6 * r(), -0.05 + 0.25 * r()
    else
        m.x0, m.y0 = 0.2 + 0.6 * r(), 1.05 - 0.3 * r()
    end
end
-- The level to show for a totem whose times are read, and its true time
-- left: while it pours, a growing share of it.
function TZ.Value(o, now)
    local left = o.start + o.dur - now
    if left < 0 then left = 0 end
    if o.pour then
        local u = (now - o.pour) / TZ.POUR
        if u >= 1 then o.pour = nil
        elseif u <= 0 then return 0, left
        else
            local e = 1 - u
            return left * (1 - e * e * e), left
        end
    end
    return left, left
end

local function hid(v) return (issecretvalue and issecretvalue(v)) and true or false end
-- The record: how often each thing happened. `fight`: say so when it
-- happened in a fight (whether a totem's times can be read there is the
-- open question, and the record should answer it without anyone asking).
local function totemDiag()
    if not MinimalUIDB then return nil end
    local d = MinimalUIDB.totemdiag
    if type(d) ~= "table" then d = {} MinimalUIDB.totemdiag = d end
    -- (0.1.764 kept seven lines about the seat under this name; they were
    -- printed with the counts and read as today's)
    if d[1] ~= nil then for i = #d, 1, -1 do d[i] = nil end end
    return d
end
local function totemNote(what, fight)
    local d = totemDiag()
    if not d then return end
    if fight and InCombatLockdown() then what = what .. ", in a fight" end
    d[what] = (d[what] or 0) + 1
end

-- Where the totems sit in the pet area, or nil (then they go on the
-- character panel's top edge, as before 0.1.840). `right` is the console's
-- right slot, y0 / y1 its height; wide / tall the pet well's size; l / r
-- where the buttons start and end in the game's own units (each 30 wide).
-- A pet out keeps its place: the totems make way (out of a fight).
-- `orbs`: l / r are the four elements' alone, which may be larger (up to
-- ORB_MAXK); room is kept at the top for the two rim discs (half in) and
-- at the bottom for the time chips (half out of their orbs).
function TZ.Zone(right, y0, y1, wide, tall, l, r, pet, place, orbs)
    if place == "panel" or pet or not right then return nil end
    local span = r - l
    if span <= 0 then return nil end
    local w = math.min(wide, right.x1 - right.x0)
    local k = math.min(orbs and TZ.ORB_MAXK or TZ.MAXK, (w - 2 * TZ.PADX) / span)
    local roomTop, roomBottom = TZ.RIM_D / 2 + 4, TZ.CHIP_H / 2 + 5
    if orbs then k = math.min(k, (tall - roomTop - roomBottom) / 30) end
    if k < TZ.MINK then return nil end
    -- (the well where the pet's would be: same middle, same size)
    local cx, cy = (right.x0 + right.x1) / 2, (y0 + y1) / 2 + 6
    local wy = cy - tall / 2
    if orbs then
        -- the orbs centred in what the rim discs and the chips leave
        local bottom = wy + roomBottom + (tall - roomTop - roomBottom - 30 * k) / 2
        return { well = { x = cx - w / 2, y = wy, w = w, h = tall }, scale = k, mid = cx,
                 x = cx - (l + r) / 2 * k, y = bottom - 3 * k,
                 orbs = true, rimY = wy + tall, rimD = TZ.RIM_D }
    end
    -- a disc with its time under it, the two centred in the well's height
    local stack = 30 * k + TZ.TEXT_GAP + TZ.TEXT_H
    local discBottom = wy + (tall - stack) / 2 + TZ.TEXT_GAP + TZ.TEXT_H
    return { well = { x = cx - w / 2, y = wy, w = w, h = tall }, scale = k, mid = cx,
             x = cx - (l + r) / 2 * k, y = discBottom - 3 * k }
end

-- THE FOCUS FRAME MAKES WAY (0.1.848). Reported: "our totem zone is already
-- occupied with our focus frame, so we'll need to find another home for
-- focus". A class with no standing pet had its focus frame IN the right
-- slot (UnitFrames.lua, PlaceFocus), the very place the totems took in
-- 0.1.840. With the totems there the focus frame stands just above them,
-- where a hunter's or warlock's stands above the pet's panel.
-- This gives the height its BOTTOM edge goes to, from the screen's bottom,
-- or nil for "the slot is yours":
--   totems set to the character panel, or no console    nil
--   a totem zone                                        above its well and
--                                                       the two rim discs,
--                                                       never lower than
--                                                       over a pet's panel
--   no zone just now (a pet out, a vehicle)             where it was: the
--                                                       frame is a secure
--                                                       one and must not
--                                                       hop about
function TZ.FocusOver(z, was, place, slots)
    if place == "panel" or not slots then return nil end
    if not z then return was end
    local top = z.well.y + z.well.h
    if z.rimY then top = z.rimY + (z.rimD or 0) / 2 end
    return math.max(top + TZ.FOCUS_GAP, (slots.y0 + slots.y1) / 2 + 6 + TZ.FOCUS_PET)
end

-- The time left in words: seconds under a minute, else minutes:seconds.
function TZ.Words(left)
    local s = math.ceil(left)
    if s <= 0 then return "" end
    if s < 60 then return tostring(s) end
    return string.format("%d:%02d", math.floor(s / 60), s % 60)
end

function TZ.TextColour(o, low)
    local c = TZ.COLOR[o.slot]
    if low or not c then o.time:SetTextColor(1.00, 0.42, 0.36)
    else o.time:SetTextColor(0.55 + c[1] * 0.45, 0.55 + c[2] * 0.45, 0.55 + c[3] * 0.45) end
end

function TZ.Colour(o)
    local c = TZ.COLOR[o.slot]
    if not c then return end
    local lr, lg, lb = c[1] + (1 - c[1]) * 0.4, c[2] + (1 - c[2]) * 0.4, c[3] + (1 - c[3]) * 0.4
    o.bar:SetStatusBarColor(c[1], c[2], c[3], o.orb and TZ.ORB_TINT or TZ.TINT)
    o.line:SetVertexColor(lr, lg, lb, 0.95)
    if o.orb then
        -- (the ring says which element, totem or none)
        o.ring:SetVertexColor(c[1] * 0.85, c[2] * 0.85, c[3] * 0.85, 0.95)
        o.ghost:SetVertexColor(c[1], c[2], c[3], 0.12)
        o.streak:SetVertexColor(lr, lg, lb, 0.20)
        if CreateColor and o.glow.SetGradient then
            o.glow:SetVertexColor(1, 1, 1, 1)
            o.shade(o.glow, 0, 0.34, lr, lg, lb)
        end
        o.chipRing(c[1] * 0.7, c[2] * 0.7, c[3] * 0.7, 1)
    end
    local k, D = TZ.MOTE[o.slot], o.D or 30
    if k then
        for j = 1, #o.motes do o.motes[j].tex:SetSize(D * k.size * (k.wide or 1), D * k.size) end
    end
end

-- One element's glass, over the game's slot button i.
function TZ.Fill(w, i)
    local sb = _G["MultiCastSlotButton" .. i]
    local o = CreateFrame("Frame", nil, w)
    o.slotButton, o.slot, o.i = sb, 0, i
    o:SetFrameStrata("MEDIUM")
    o:SetFrameLevel(40) -- over the game's buttons and their cooldowns
    if sb then o:SetAllPoints(sb) else o:SetSize(30, 30) o:SetPoint("CENTER", w, "CENTER", 0, 0) end
    local function round(holder, tex)
        local m = holder:CreateMaskTexture()
        m:SetTexture(TZ.CIRCLE, "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
        m:SetAllPoints(o)
        tex:AddMaskTexture(m)
    end
    -- Not down: the whole picture under the veil.
    local idle = CreateFrame("Frame", nil, o)
    idle:SetAllPoints(o)
    local iv = idle:CreateTexture(nil, "ARTWORK")
    iv:SetAllPoints(o)
    iv:SetTexture(TZ.CIRCLE)
    iv:SetVertexColor(0.02, 0.02, 0.03, TZ.VEIL)
    -- Down: the level (a bar the game can run by itself), the veil over
    -- what is above it, and the line on it.
    local lit = CreateFrame("Frame", nil, o)
    lit:SetAllPoints(o)
    lit:SetAlpha(0)
    local bar = CreateFrame("StatusBar", nil, lit)
    bar:SetAllPoints(o)
    bar:SetOrientation("VERTICAL")
    bar:SetStatusBarTexture("Interface/Buttons/WHITE8x8")
    bar:SetMinMaxValues(0, 1)
    bar:SetValue(0)
    local fill = bar:GetStatusBarTexture()
    fill:SetBlendMode("ADD")
    round(bar, fill)
    -- (the veil's texture on a CHILD of the clipping frame: see Clipping in
    -- the notes; the frame ends where the fill does, whatever that is)
    local dry = CreateFrame("Frame", nil, lit)
    dry:SetPoint("TOPLEFT", o, "TOPLEFT", 0, 0)
    dry:SetPoint("BOTTOMRIGHT", fill, "TOPRIGHT", 0, 0)
    dry:SetClipsChildren(true)
    local inner = CreateFrame("Frame", nil, dry)
    inner:SetAllPoints(o)
    local dv = inner:CreateTexture(nil, "ARTWORK")
    dv:SetAllPoints(o)
    dv:SetTexture(TZ.CIRCLE)
    dv:SetVertexColor(0.02, 0.02, 0.03, TZ.VEIL)
    -- The liquid's own window, from the disc's bottom up to the level: what
    -- moves in the liquid is its child's, so it is seen only in the liquid.
    local wet = CreateFrame("Frame", nil, lit)
    wet:SetPoint("BOTTOMLEFT", o, "BOTTOMLEFT", 0, 0)
    wet:SetPoint("TOPRIGHT", fill, "TOPRIGHT", 0, 0)
    wet:SetClipsChildren(true)
    local win = CreateFrame("Frame", nil, wet)
    win:SetAllPoints(o)
    local wm = win:CreateMaskTexture()
    wm:SetTexture(TZ.CIRCLE, "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
    wm:SetAllPoints(o)
    o.motes = {}
    for j = 1, TZ.MOTES do
        local t = win:CreateTexture(nil, "OVERLAY")
        t:SetTexture(TZ.SPOT)
        t:SetBlendMode("ADD")
        t:SetSize(4, 4)
        t:SetPoint("CENTER", o, "BOTTOMLEFT", 0, 0)
        -- (faded through the colour's alpha: SetAlpha on a texture has not
        -- been reliable here)
        t:SetVertexColor(1, 1, 1, 0)
        t:AddMaskTexture(wm)
        o.motes[j] = { tex = t, t0 = 0, life = 0 }
    end
    local top = CreateFrame("Frame", nil, lit)
    top:SetAllPoints(o)
    top:SetFrameLevel(o:GetFrameLevel() + 6)
    -- the flash at a totem's coming: the disc's own shape, added light
    local flash = top:CreateTexture(nil, "ARTWORK")
    flash:SetAllPoints(o)
    flash:SetTexture(TZ.CIRCLE)
    flash:SetBlendMode("ADD")
    flash:SetVertexColor(1, 1, 1, 0)
    o.wet, o.top, o.flash = wet, top, flash
    local line = top:CreateTexture(nil, "OVERLAY")
    line:SetColorTexture(1, 1, 1, 1)
    line:SetHeight(1.5)
    line:SetPoint("LEFT", fill, "TOPLEFT", 0, 0)
    line:SetPoint("RIGHT", fill, "TOPRIGHT", 0, 0)
    round(top, line)
    -- (the time belongs to the lit side: unseen with it)
    local time = ns:CreateText(top, 10, T.textDim)
    time:SetPoint("TOP", o, "BOTTOM", 0, -TZ.TEXT_GAP)
    time:SetShadowOffset(1, -1)
    time:SetShadowColor(0, 0, 0, 0.8)
    o.idle, o.lit, o.bar, o.fill, o.dry, o.veil, o.line, o.time = idle, lit, bar, fill, dry, dv, line, time
    return o
end

-- THE LAST SECONDS, LOUDER (0.1.852). The player, on the pulse of the line
-- and the time and the ring's red light: "the flash towards the end of
-- countdown will never get my attention though, it's pretty subtle". Two
-- things on top of it, orbs only:
--   * the whole glass washes red in turn with the ring (`o.alarm`, on the
--     glass, so it is seen whatever the lit side does);
--   * a FLASH on the orb, the recast rings' own (`EX.Flash` in Extras.lua,
--     which the player called right for those: one beat, thrown a little
--     way), as the last LOW seconds begin and every PING seconds after:
--     at ten, seven, four and one. Not for a totem that lasts under
--     fifteen seconds: its whole life would be flashes.
-- Like the pulse, only where a totem's times can be read, and only with
-- the effects on. `totemdiag` counts "low: flashed".
TZ.PING, TZ.ALARM = 3, 1.0
TZ.PING_FX = { beats = 1, spread = 6, burst = 96, wave = 56, gain = 0.8 }
function TZ.Ping(o)
    local fx = o.ping
    if fx == nil then
        -- (made at the first flash, not with the orb: Extras.lua is read after this file)
        local EX = ns.modules and ns.modules.Extras
        local ok, made = false, nil
        if EX and EX.Flash then
            local d = o.GetWidth and o:GetWidth()
            if type(d) ~= "number" or d <= 0 then d = 30 end
            local f = TZ.PING_FX
            ok, made = pcall(EX.Flash, o, { size = d, shape = TZ.CIRCLE, level = o:GetFrameLevel() + 9,
                beats = f.beats, spread = f.spread, burst = f.burst, wave = f.wave, gain = f.gain })
        end
        fx = ok and made or false
        o.ping = fx
    end
    if not fx then return end
    fx.Play()
    totemNote("low: flashed")
end

-- THE GAME'S TILE UNDER AN ACTION BUTTON (0.1.852). Measured on the
-- player's screenshot of 0.1.851: left of every orb a dark crescent in the
-- element's colour, a disc of the slot's size 3 units to the LEFT of the
-- ring and the picture; the list's arrow, which the game hangs on the slot
-- button, stood on that same middle. So the slot button IS drawn 3 units
-- left of its action button, as measured once before on 0.1.843, although
-- `totemgeo` of that very session gave both the same place: WHY is still
-- NOT KNOWN (TZ.Geo now also writes where each glass, picture and tile is,
-- and all of it once more two seconds later). Whatever the cause, the tile
-- has nothing to show while an action button is the element's face: it is
-- unseen then, and seen again when the slot button itself is the face (an
-- element with no spell chosen).
function TZ.Tile(sb)
    local bg = sb and sb.background
    if not (bg and bg.SetAlpha) then return end
    local covered = TZ.Face(sb) ~= sb
    if sb.__muiTileOff ~= covered then
        sb.__muiTileOff = covered
        pcall(bg.SetAlpha, bg, covered and 0 or 1)
    end
end

-- THE LAST SECONDS WHERE THE TIME IS HIDDEN (0.1.853; asked for after
-- 0.1.852: "yes, build it"). On record from the player's session on
-- 0.1.851: in a fight a totem's times are hidden on this game, so the pulse,
-- the wash and the flashes above (which count seconds) never run there. The
-- game can still be made to SHOW it, the way the level and the chip already
-- are in a fight:
--   * the time left, hidden, is handed ten times a second (TZ.Tick) to an
--     unseen status bar whose limits are LOW - 1 and LOW: the game holds a
--     value between a bar's limits, so the bar stands full while more than
--     LOW seconds are left and runs empty over the next second;
--   * a clipping frame lies over that bar's EMPTY part (from the fill's top
--     edge to the bar's top), and the warning is its child: it wipes in from
--     the top as the last LOW seconds begin and stays to the end;
--   * the same again with the totem's LENGTH and the limits SHORT and
--     SHORT + 1, the clipping frame over the FILLED part: shut for a totem
--     that lasts under SHORT (its whole life would be a warning), the first
--     gate's frame inside it;
--   * the whole stands in a holder whose strength is the time left (a hidden
--     number may be handed to SetAlpha; the game holds it between none and
--     whole): no totem, nothing left, unseen.
-- What is seen through the gates is played by the game too (animation
-- groups, so nothing of ours counts anything): the red wash breathing, and
-- every PING seconds a pop of light and a ring running out. They play from
-- the first look with hidden times until the times are plain again, seen or
-- not. Both bars reach LATE_R past the orb all round, so a shut gate (one
-- unit high, at the bar's far edge) is out of the ring's reach.
-- NOT KNOWN until seen in a fight: all of it. The parts are each in use
-- already (a hidden value into SetValue and SetAlpha, a clipping frame on a
-- fill's edge: the orb's own level and veil in a fight, which the player
-- called fine). `totemdiag` counts "low, in a fight: made / could not be
-- made / armed / the game would not take the hidden time": READ IT FIRST.
TZ.LATE_R, TZ.SHORT = 14, TZ.LOW * 1.5
function TZ.Late(o)
    local R, lvl = TZ.LATE_R, o:GetFrameLevel() + 9 -- (over the glass, under the chip)
    local L = CreateFrame("Frame", nil, o)
    L:SetAllPoints(o)
    L:SetFrameLevel(lvl)
    L:SetAlpha(0)
    L:Hide()
    local function gate(inside, lo, hi, filled)
        local bar = CreateFrame("StatusBar", nil, L)
        bar:SetPoint("TOPLEFT", o, "TOPLEFT", -R, R)
        bar:SetPoint("BOTTOMRIGHT", o, "BOTTOMRIGHT", R, -R)
        bar:SetOrientation("VERTICAL")
        bar:SetStatusBarTexture("Interface/Buttons/WHITE8x8")
        bar:SetStatusBarColor(1, 1, 1, 0)
        bar:SetMinMaxValues(lo, hi)
        bar:SetValue(filled and lo or hi) -- (shut until the game is told otherwise)
        local fill = bar:GetStatusBarTexture()
        local clip = CreateFrame("Frame", nil, inside)
        if filled then
            clip:SetPoint("BOTTOMLEFT", bar, "BOTTOMLEFT", 0, -1)
            clip:SetPoint("TOPRIGHT", fill, "TOPRIGHT", 0, 0)
        else
            clip:SetPoint("TOPLEFT", bar, "TOPLEFT", 0, 1)
            clip:SetPoint("BOTTOMRIGHT", fill, "TOPRIGHT", 0, 0)
        end
        clip:SetFrameLevel(lvl)
        clip:SetClipsChildren(true)
        return bar, clip
    end
    local long, wide = gate(L, TZ.SHORT, TZ.SHORT + 1, true)
    local gauge, win = gate(wide, TZ.LOW - 1, TZ.LOW, false)
    L.long, L.gauge, L.wide, L.win, L.groups = long, gauge, wide, win, {}
    -- (each moving thing is a FRAME with one animation of its strength that
    -- ends at its strength at rest, so nothing hangs on what a finished or
    -- waiting animation leaves behind)
    local function layer(rest)
        local f = CreateFrame("Frame", nil, win)
        f:SetAllPoints(o)
        f:SetFrameLevel(lvl)
        f:SetAlpha(rest)
        local g = f:CreateAnimationGroup()
        L.groups[#L.groups + 1] = g
        return f, g
    end
    local function disc(f, tex, r, g, b, a, grow)
        local t = f:CreateTexture(nil, "ARTWORK")
        t:SetPoint("TOPLEFT", o, "TOPLEFT", -grow, grow)
        t:SetPoint("BOTTOMRIGHT", o, "BOTTOMRIGHT", grow, -grow)
        t:SetTexture(tex)
        t:SetBlendMode("ADD")
        t:SetVertexColor(r, g, b, a)
        return t
    end
    -- The wash, breathing as the plain one does.
    local pulse, pg = layer(1)
    L.wash = disc(pulse, TZ.CIRCLE, 1.00, 0.22, 0.18, TZ.ALARM, 0)
    L.rim = disc(pulse, TZ.RIMTEX, 1.00, 0.42, 0.36, 0.8, 1)
    pg:SetLooping("BOUNCE")
    local pa = pg:CreateAnimation("Alpha")
    pa:SetFromAlpha(1)
    pa:SetToAlpha(0.25)
    pa:SetDuration(0.52)
    pa:SetSmoothing("IN_OUT")
    -- A pop of light, every PING seconds.
    local pop, og = layer(0)
    L.pop = disc(pop, TZ.CIRCLE, 1.00, 0.80, 0.72, 0.9, 0)
    og:SetLooping("REPEAT")
    local oa = og:CreateAnimation("Alpha")
    oa:SetFromAlpha(1)
    oa:SetToAlpha(0)
    oa:SetDuration(0.5)
    oa:SetSmoothing("OUT")
    oa:SetEndDelay(TZ.PING - 0.5)
    -- ... and a ring running out from the orb with it.
    local halo, hg = layer(0)
    L.halo = disc(halo, TZ.RIMTEX, 1.00, 0.55, 0.45, 1, 1)
    hg:SetLooping("REPEAT")
    local ha = hg:CreateAnimation("Alpha")
    ha:SetFromAlpha(0.9)
    ha:SetToAlpha(0)
    ha:SetDuration(0.6)
    ha:SetSmoothing("OUT")
    ha:SetEndDelay(TZ.PING - 0.6)
    local hs = hg:CreateAnimation("Scale")
    hs:SetScaleFrom(1, 1)
    hs:SetScaleTo(1.45, 1.45)
    hs:SetDuration(0.6)
    hs:SetSmoothing("OUT")
    hs:SetEndDelay(TZ.PING - 0.6)
    return L
end
function TZ.LateOff(o)
    local L = o.late
    if not (L and L.on) then return end
    L.on = nil
    for i = 1, #L.groups do L.groups[i]:Stop() end
    L:SetAlpha(0)
    L:Hide()
end
-- `left`: the time left as the game gave it (hidden or not), nil when it
-- would not say.
function TZ.LateFeed(o, left)
    local L = o.late
    if L == nil then
        local ok, made = pcall(TZ.Late, o)
        L = ok and made or false
        o.late = L
        totemNote(L and "low, in a fight: made" or "low, in a fight: could not be made")
        if not L and type(MinimalUIDB) == "table" then MinimalUIDB.totemfail = "late: " .. tostring(made) end
    end
    if not L then return end
    if left == nil or L.refused then return TZ.LateOff(o) end
    local okI, _, _, _, dur = pcall(GetTotemInfo, o.slot)
    if not (okI and pcall(L.long.SetValue, L.long, dur) and pcall(L.gauge.SetValue, L.gauge, left)
            and pcall(L.SetAlpha, L, left)) then
        L.refused = true
        totemNote("low, in a fight: the game would not take the hidden time")
        return TZ.LateOff(o)
    end
    if not L.on then
        L.on = true
        L:Show()
        for i = 1, #L.groups do L.groups[i]:Play() end
        totemNote("low, in a fight: armed")
    end
end

-- Every flourish at rest (a totem gone, or the effects switched off).
local function totemCalm(o)
    o.pour, o.stir, o.drainT, o.drainFrom, o.topA = nil, nil, nil, nil, nil
    o.top:SetAlpha(1)
    o.flash:SetVertexColor(1, 1, 1, 0)
    if o.rim then o.rim:SetVertexColor(1, 1, 1, 0) end
    if o.alarm then o.alarm:SetVertexColor(1, 1, 1, 0) end
    o.pinged = nil
    if o.ping then o.ping.Stop() end
    if o.line.SetRotation then o.line:SetRotation(0) end
    for j = 1, #o.motes do
        local m = o.motes[j]
        m.life = 0
        m.tex:SetVertexColor(1, 1, 1, 0)
    end
end
-- (the time's own holder: the chip on an orb, the words under a plain disc)
local function totemSeen(o)
    if o.faded then
        o.faded = nil
        local face = o.chip or o.time
        face:SetAlpha(1)
    end
end
local function totemOff(o)
    o.mode, o.runs, o.secs, o.start, o.dur = nil, nil, nil, nil, nil
    totemCalm(o)
    totemSeen(o)
    TZ.LateOff(o)
    o.lit:SetAlpha(0)
    o.idle:SetAlpha(1)
    o.time:SetText("")
end
function TZ.Still(o)
    if o.mode == "drain" then return totemOff(o) end
    totemCalm(o)
end
-- THE ORBS (0.1.843, asked for: "i'd really like to spruce them up ... make
-- it a cool feature like the orbs are also something cool to look at.
-- something with style and function"). The same glass as TZ.Fill, every
-- field of it under the same name (State, Tick and Fx run both), dressed in
-- the big orbs' language (Orbs.lua createOrb):
--   * empty: the picture deep in dark glass, a ghost of the element's
--     streaks over it, the ring in the element's colour (which element a
--     slot is, at a glance, totem or none);
--   * a totem down: the liquid has a body (streaks drifting in it, darker
--     toward the bottom, light hanging from its surface), and the time left
--     stands on a chip on the orb's bottom edge, as the big orbs' numbers do;
--   * always: the glare of glass over all of it;
--   * the last LOW seconds: the ring pulses red in turn with the chip.
-- They are LARGER: as orbs the four elements alone decide the size (TZ.Zone
-- with `orbs`), and call-all and recall are two small discs on the well's
-- top edge (TZ.Rim).
function TZ.Orb(w, i)
    local sb = _G["MultiCastSlotButton" .. i]
    local o = CreateFrame("Frame", nil, w)
    o.slotButton, o.slot, o.i, o.orb = sb, 0, i, true
    o:SetFrameStrata("MEDIUM")
    o:SetFrameLevel(40) -- over the game's buttons and their cooldowns
    if sb then o:SetAllPoints(sb) else o:SetSize(30, 30) o:SetPoint("CENTER", w, "CENTER", 0, 0) end
    local function round(holder, tex)
        local m = holder:CreateMaskTexture()
        m:SetTexture(TZ.CIRCLE, "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
        m:SetAllPoints(o)
        tex:AddMaskTexture(m)
    end
    -- (a colour running from `lo` strong at the bottom to `hi` at the top)
    function o.shade(tex, lo, hi, r, g, b)
        if CreateColor and tex.SetGradient then
            pcall(tex.SetGradient, tex, "VERTICAL", CreateColor(r, g, b, lo), CreateColor(r, g, b, hi))
        end
    end
    -- Empty.
    local idle = CreateFrame("Frame", nil, o)
    idle:SetAllPoints(o)
    local iv = idle:CreateTexture(nil, "ARTWORK")
    iv:SetAllPoints(o)
    iv:SetTexture(TZ.CIRCLE)
    iv:SetVertexColor(0.02, 0.02, 0.03, TZ.ORB_VEIL)
    local ghost = idle:CreateTexture(nil, "OVERLAY")
    ghost:SetAllPoints(o)
    ghost:SetTexture(TZ.SWIRL, "REPEAT", "REPEAT")
    ghost:SetTexCoord(i * 0.23, i * 0.23 + 0.6, i * 0.31, i * 0.31 + 0.6)
    ghost:SetBlendMode("ADD")
    ghost:SetVertexColor(1, 1, 1, 0.10)
    round(idle, ghost)
    -- A totem down: the level, the veil over what is above it.
    local lit = CreateFrame("Frame", nil, o)
    lit:SetAllPoints(o)
    lit:SetAlpha(0)
    local bar = CreateFrame("StatusBar", nil, lit)
    bar:SetAllPoints(o)
    bar:SetOrientation("VERTICAL")
    bar:SetStatusBarTexture("Interface/Buttons/WHITE8x8")
    bar:SetMinMaxValues(0, 1)
    bar:SetValue(0)
    local fill = bar:GetStatusBarTexture()
    fill:SetBlendMode("ADD")
    round(bar, fill)
    local dry = CreateFrame("Frame", nil, lit)
    dry:SetPoint("TOPLEFT", o, "TOPLEFT", 0, 0)
    dry:SetPoint("BOTTOMRIGHT", fill, "TOPRIGHT", 0, 0)
    dry:SetClipsChildren(true)
    local inner = CreateFrame("Frame", nil, dry)
    inner:SetAllPoints(o)
    local dv = inner:CreateTexture(nil, "ARTWORK")
    dv:SetAllPoints(o)
    dv:SetTexture(TZ.CIRCLE)
    dv:SetVertexColor(0.02, 0.02, 0.03, TZ.ORB_VEIL)
    -- The liquid's own window (bottom of the orb to the level): its body
    -- and what moves in it are this window's, so they end at the surface.
    local wet = CreateFrame("Frame", nil, lit)
    wet:SetPoint("BOTTOMLEFT", o, "BOTTOMLEFT", 0, 0)
    wet:SetPoint("TOPRIGHT", fill, "TOPRIGHT", 0, 0)
    wet:SetClipsChildren(true)
    local win = CreateFrame("Frame", nil, wet)
    win:SetAllPoints(o)
    local wm = win:CreateMaskTexture()
    wm:SetTexture(TZ.CIRCLE, "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
    wm:SetAllPoints(o)
    local depth = win:CreateTexture(nil, "BORDER")
    depth:SetAllPoints(o)
    depth:SetColorTexture(0, 0, 0, 1)
    depth:SetVertexColor(1, 1, 1, 0)
    if CreateColor and depth.SetGradient then
        depth:SetVertexColor(1, 1, 1, 1)
        o.shade(depth, TZ.ORB_DEPTH, 0, 0, 0, 0)
    end
    depth:AddMaskTexture(wm)
    local streak = win:CreateTexture(nil, "ARTWORK")
    streak:SetAllPoints(o)
    streak:SetTexture(TZ.SWIRL, "REPEAT", "REPEAT")
    streak:SetTexCoord(0, 0.7, 0, 0.7)
    streak:SetBlendMode("ADD")
    streak:SetVertexColor(1, 1, 1, 0.20)
    streak:AddMaskTexture(wm)
    -- (light hanging from the surface: it goes up and down with the fill)
    local glow = win:CreateTexture(nil, "ARTWORK", nil, 1)
    glow:SetColorTexture(1, 1, 1, 1)
    glow:SetBlendMode("ADD")
    glow:SetHeight(TZ.ORB_GLOW)
    glow:SetPoint("TOPLEFT", fill, "TOPLEFT", 0, 0)
    glow:SetPoint("TOPRIGHT", fill, "TOPRIGHT", 0, 0)
    glow:SetVertexColor(1, 1, 1, 0)
    glow:AddMaskTexture(wm)
    o.motes = {}
    for j = 1, TZ.MOTES do
        local t = win:CreateTexture(nil, "OVERLAY")
        t:SetTexture(TZ.SPOT)
        t:SetBlendMode("ADD")
        t:SetSize(4, 4)
        t:SetPoint("CENTER", o, "BOTTOMLEFT", 0, 0)
        t:SetVertexColor(1, 1, 1, 0)
        t:AddMaskTexture(wm)
        o.motes[j] = { tex = t, t0 = 0, life = 0 }
    end
    local top = CreateFrame("Frame", nil, lit)
    top:SetAllPoints(o)
    top:SetFrameLevel(o:GetFrameLevel() + 6)
    local flash = top:CreateTexture(nil, "ARTWORK")
    flash:SetAllPoints(o)
    flash:SetTexture(TZ.CIRCLE)
    flash:SetBlendMode("ADD")
    flash:SetVertexColor(1, 1, 1, 0)
    local line = top:CreateTexture(nil, "OVERLAY")
    line:SetColorTexture(1, 1, 1, 1)
    line:SetHeight(2)
    line:SetPoint("LEFT", fill, "TOPLEFT", 0, 0)
    line:SetPoint("RIGHT", fill, "TOPRIGHT", 0, 0)
    round(top, line)
    -- The glass, over everything of the orb but its chip, totem or none.
    local glass = CreateFrame("Frame", nil, o)
    glass:SetAllPoints(o)
    glass:SetFrameLevel(o:GetFrameLevel() + 8)
    local gloss = glass:CreateTexture(nil, "ARTWORK")
    gloss:SetAllPoints(o)
    gloss:SetTexture(TZ.GLARE)
    round(glass, gloss)
    local ring = glass:CreateTexture(nil, "OVERLAY")
    ring:SetPoint("TOPLEFT", o, "TOPLEFT", -1, 1)
    ring:SetPoint("BOTTOMRIGHT", o, "BOTTOMRIGHT", 1, -1)
    ring:SetTexture(TZ.RIMTEX)
    local rim = glass:CreateTexture(nil, "OVERLAY", nil, 1)
    rim:SetAllPoints(ring)
    rim:SetTexture(TZ.RIMTEX)
    rim:SetBlendMode("ADD")
    rim:SetVertexColor(1, 1, 1, 0)
    -- (0.1.852) The last seconds: the whole glass washes red, see TZ.Ping.
    local alarm = glass:CreateTexture(nil, "ARTWORK", nil, 1)
    alarm:SetAllPoints(o)
    alarm:SetTexture(TZ.CIRCLE)
    alarm:SetBlendMode("ADD")
    alarm:SetVertexColor(1, 1, 1, 0)
    o.alarm = alarm
    -- The time: a chip on the orb's bottom edge, over the glass. It is the
    -- lit side's (child of `top`), so it is unseen with it and pulses with it.
    local chip = CreateFrame("Frame", nil, top)
    chip:SetSize(TZ.CHIP_W, TZ.CHIP_H)
    chip:SetPoint("CENTER", o, "BOTTOM", 0, 1)
    chip:SetFrameLevel(o:GetFrameLevel() + 10)
    o.chipRing = ns.RoundedRect(chip, -6, 0, TZ.CHIP_H / 2, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(chip, -5, 1, TZ.CHIP_H / 2 - 1, 0.05, 0.05, 0.06, 0.97)
    local time = ns:CreateText(chip, 9, T.textDim)
    time:SetPoint("CENTER", chip, "CENTER", 0, 0)
    time:SetShadowOffset(1, -1)
    time:SetShadowColor(0, 0, 0, 0.8)
    o.idle, o.lit, o.bar, o.fill, o.dry, o.veil, o.line, o.time = idle, lit, bar, fill, dry, dv, line, time
    o.wet, o.top, o.flash = wet, top, flash
    o.ghost, o.streak, o.depth, o.glow, o.glass, o.gloss, o.ring, o.rim, o.chip = ghost, streak, depth, glow, glass, gloss, ring, rim, chip
    return o
end

-- CALL-ALL AND RECALL ON THE RIM (0.1.843). As orbs the four elements take
-- the well's width, so the game's two other buttons become small discs on
-- its top edge, side by side at its middle (the way the pet's pills sit on
-- the pet well's). They stay the game's own buttons: scaled and moved, out
-- of a fight only. READ in MultiCastActionBarFrame.lua: the game never
-- moves call-all itself, but puts RECALL back beside the last element at
-- every update of its bar (SetPoint("LEFT", ...) with no clearing first).
-- So recall is held by its LEFT point too (the game's point then REPLACES
-- ours instead of fighting it), and is put back after each such update; in
-- a fight that waits for the fight's end (it sits small beside the last orb
-- meanwhile). `seat` nil or not orbs: both back in the row as the game has them.
function TZ.Rim(seat, h)
    local sum, rec = _G.MultiCastSummonSpellButton, _G.MultiCastRecallSpellButton
    if InCombatLockdown() then Bars.pending = true return end
    if not TZ.rimHooked and type(_G.MultiCastRecallSpellButton_Update) == "function" then
        TZ.rimHooked = true
        hooksecurefunc("MultiCastRecallSpellButton_Update", function()
            if not TZ.rimSeat then return end
            if InCombatLockdown() then Bars.pending = true return end
            pcall(TZ.Rim, TZ.rimSeat, Bars.totemHolder)
        end)
    end
    if not (seat and seat.orbs) then
        if TZ.rimSeat then
            TZ.rimSeat = nil
            if sum and h then
                sum:SetScale(1)
                sum:ClearAllPoints()
                sum:SetPoint("BOTTOMLEFT", h, "BOTTOMLEFT", 3, 3)
            end
            if rec then
                local tb = _G.MultiCastActionBarFrame
                local n = tb and tb.numActiveSlots
                local last = _G["MultiCastSlotButton" .. ((type(n) == "number" and n >= 1 and n <= 4) and n or 4)]
                rec:SetScale(1)
                rec:ClearAllPoints()
                if last then rec:SetPoint("LEFT", last, "RIGHT", 8, 0) end
            end
            totemNote("rim: call-all and recall back in the row")
        end
        return
    end
    if not TZ.rimSeat then totemNote("rim: call-all and recall on the well's edge") end
    TZ.rimSeat = seat
    local d, gap = seat.rimD, TZ.RIM_GAP
    local eff = d / 30 -- one of a rim button's units, in the screen's
    local s = eff / seat.scale -- its own scale inside the seat
    local function up(b) return b and b.IsShown and b:IsShown() and true or false end
    local both = up(sum) and up(rec)
    local function put(b, left)
        b:SetScale(s)
        b:ClearAllPoints()
        b:SetPoint("LEFT", UIParent, "BOTTOMLEFT", left / eff, seat.rimY / eff)
    end
    if sum then put(sum, both and (seat.mid - gap / 2 - d) or (seat.mid - d / 2)) end
    if rec then put(rec, both and (seat.mid + gap / 2) or (seat.mid - d / 2)) end
end

-- The look asked for: its four glasses in use, the other look's put away.
function TZ.Dress(w)
    local orbs = TZ.Orbs()
    local key = orbs and "orbSet" or "plainSet"
    if not w[key] then
        local set = {}
        for i = 1, 4 do set[i] = (orbs and TZ.Orb or TZ.Fill)(w, i) end
        w[key] = set
    end
    if w.fills ~= w[key] then
        if w.fills then
            for i = 1, 4 do
                totemOff(w.fills[i])
                w.fills[i]:Hide()
            end
        end
        w.fills = w[key]
    end
end

-- A totem has come: the flash and the rocking line, and (times read) the
-- pour. Later discs a moment after earlier ones.
function TZ.Stir(o, now, pour)
    if not TZ.FxOn() then return end
    local at = now + ((o.i or 1) - 1) * TZ.STAGGER
    o.stir = at
    if pour then
        o.pour = at
        o.bar:SetValue(0)
    end
end

-- What the game says of this element's totem, and who draws it.
function TZ.State(o)
    local slot = o.slot
    o.over = nil
    if not slot or slot < 1 or type(GetTotemInfo) ~= "function" then return totemOff(o) end
    local ok, have, _, start, dur = pcall(GetTotemInfo, slot)
    if not ok then totemNote("the game would not say") return totemOff(o) end
    if hid(have) or hid(start) or hid(dur) then
        -- Hidden: nothing here may be compared or counted, so the game
        -- shows it: lit or not, the level, the seconds.
        if o.mode ~= "hidden" then totemNote("hidden: left to the game", true) end
        o.mode, o.secs, o.start, o.dur = "hidden", nil, nil, nil
        o.pour, o.drainT, o.drainFrom = nil, nil, nil
        if o.topA then o.topA = nil o.top:SetAlpha(1) end
        local lit, idle = o.lit, o.idle
        if not (lit.SetAlphaFromBoolean and pcall(lit.SetAlphaFromBoolean, lit, have, 1, 0)
                and pcall(idle.SetAlphaFromBoolean, idle, have, 0, 1)) then
            totemNote("hidden: no lighting by a yes-or-no here")
            lit:SetAlpha(1)
            idle:SetAlpha(0)
        end
        o.runs = false
        if type(GetTotemDuration) == "function" and o.bar.SetTimerDuration then
            local okD, d = pcall(GetTotemDuration, slot)
            if okD and d then
                local interp = Enum and Enum.StatusBarInterpolation and Enum.StatusBarInterpolation.Immediate
                local dirs = Enum and Enum.StatusBarTimerDirection
                o.runs = pcall(o.bar.SetTimerDuration, o.bar, d, interp, dirs and dirs.RemainingTime) and true or false
            end
        end
        totemNote(o.runs and "hidden: the game runs the level" or "hidden: the level fed by us")
        if o.chip then o.chip:Show() end
        TZ.TextColour(o, false)
        return
    end
    -- WHAT THE GAME'S YES MEANS (0.1.844; seen in game on 0.1.843: every
    -- orb lit and full with nothing down). `have` is true for an element
    -- whose SLOT can be used, not for a totem that is down: the game's own
    -- bar asks `GetTotemInfo(slot) and GetMultiCastTotemSpells(slot)` to
    -- decide whether the slot is there at all. A totem is down when the
    -- game gives it a LENGTH. (Until 0.1.844 a yes with no length was drawn
    -- as "down with no end".)
    local down = have and type(dur) == "number" and dur > 0 and type(start) == "number"
    if have and not down then
        -- (on record once a session each: what such a yes came with)
        local what = (type(start) == "number" and start > 0) and "read: a yes with a start and no length (taken as nothing down)"
            or "read: a yes with nothing down (the slot is there, no totem)"
        TZ.sawYes = TZ.sawYes or {}
        if not TZ.sawYes[what] then
            TZ.sawYes[what] = true
            totemNote(what)
        end
    end
    if not down then
        -- (a word about another element while this one runs dry: let it)
        if o.mode == "drain" then return end
        if o.mode == "plain" and o.start and TZ.FxOn() then
            local now = GetTime()
            local from = TZ.Value(o, now)
            if from > o.dur * 0.02 then
                -- taken away or recalled with time left: the glass runs dry
                o.mode, o.drainT, o.drainFrom, o.pour, o.secs = "drain", now, from, nil, nil
                o.time:SetText("")
                if o.chip then o.chip:Hide() end
                if o.topA then o.topA = nil o.top:SetAlpha(1) end
                return
            end
        end
        return totemOff(o)
    end
    -- (the same totem as at the last look is not poured again)
    local fresh = o.mode ~= "plain" or o.start ~= start
    if o.mode ~= "plain" then totemNote("plain: read and drawn by us", true) end
    o.mode, o.runs, o.secs = "plain", nil, nil
    o.drainT, o.drainFrom = nil, nil
    totemSeen(o)
    TZ.LateOff(o) -- (plain times: the last seconds are counted by us again)
    o.lit:SetAlpha(1)
    o.idle:SetAlpha(0)
    o.start, o.dur = start, dur
    o.bar:SetMinMaxValues(0, dur)
    if o.chip then o.chip:Show() end
    if fresh then TZ.Stir(o, GetTime(), true) end
end

-- THE FACE (0.1.844). What the player sees of an element is the game's
-- ACTION button for it on the page in use (the slot button keeps it as
-- `actionButton`), and the slot button itself only where the element has no
-- spell chosen. MEASURED on a screenshot of 0.1.843: the action buttons
-- stood 3 units to the right of the slot buttons our glasses lay on, so
-- picture and glass were two circles. WHY they differ is not known (both
-- are put at the same offset of the same seat by the game's code as read:
-- `MinimalUIDB.totemgeo` holds where each really is). So a glass lies on
-- the face, whichever it is at this look, and follows it.
function TZ.Face(sb)
    local ab = sb and sb.actionButton
    if type(ab) == "table" and ab.IsShown and ab:IsShown() then return ab end
    return sb
end
function TZ.Lay(o)
    -- (asked at every look of TZ.Tick, which follows every TZ.Read)
    local face = TZ.Face(o.slotButton)
    TZ.Tile(o.slotButton)
    if face and face ~= o.face then
        o.face = face
        o:ClearAllPoints()
        o:SetAllPoints(face)
    end
end

-- Where the game's totem buttons really are, in words, at every seating
-- (out of a fight): the seat, each slot button, its action button and that
-- button's page, as left / bottom from the seat's corner in the seat's own
-- units, width, scale, and the first point each hangs by. READ IT before
-- reasoning about where a glass or a button lies.
function TZ.Geo(h, later)
    if not (h and MinimalUIDB and h.GetLeft) then return end
    local out = {}
    local hl, hb, hs = h:GetLeft(), h:GetBottom(), h:GetEffectiveScale()
    if type(hl) ~= "number" or type(hb) ~= "number" or type(hs) ~= "number" or hs <= 0 then return end
    local function line(what, f)
        if not (f and f.GetLeft) then return end
        local l, b, w, s = f:GetLeft(), f:GetBottom(), f:GetWidth(), f:GetEffectiveScale()
        if type(l) ~= "number" or type(b) ~= "number" or type(s) ~= "number" then
            out[#out + 1] = what .. ": no place"
            return
        end
        local ok, p, rel, rp, x, y = pcall(f.GetPoint, f, 1)
        local relName = ok and type(rel) == "table" and rel.GetName and rel:GetName() or "?"
        out[#out + 1] = ("%s: left %.1f bottom %.1f wide %.1f scale %.2f %s, %d point(s), first %s on %s %s %.1f %.1f"):format(
            what, (l * s - hl * hs) / hs, (b * s - hb * hs) / hs, type(w) == "number" and w or 0, s / hs,
            (f.IsShown and f:IsShown()) and "shown" or "hidden", f.GetNumPoints and f:GetNumPoints() or 0,
            ok and tostring(p) or "?", tostring(relName), ok and tostring(rp) or "?",
            ok and type(x) == "number" and x or 0, ok and type(y) == "number" and y or 0)
    end
    out[#out + 1] = ("seat: wide %.1f scale %.2f"):format(h:GetWidth() or 0, hs)
    for i = 1, 4 do
        local sb = _G["MultiCastSlotButton" .. i]
        line("slot " .. i, sb)
        local ab = sb and sb.actionButton
        if type(ab) == "table" then
            line("action of slot " .. i, ab)
            if i == 1 and ab.GetParent then line("its page", ab:GetParent()) end
        end
    end
    line("call-all", _G.MultiCastSummonSpellButton)
    line("recall", _G.MultiCastRecallSpellButton)
    -- (0.1.852: where each glass of ours lies, the action button's picture
    -- and the slot's tile; each on its own, so one that can't be asked
    -- costs only its own line)
    local w = Bars.totemWell
    for i = 1, 4 do
        local sb = _G["MultiCastSlotButton" .. i]
        local ab = sb and sb.actionButton
        pcall(line, "glass " .. i, w and w.fills and w.fills[i])
        pcall(line, "picture of action " .. i, type(ab) == "table" and ab.icon or nil)
        pcall(line, "tile of slot " .. i, sb and sb.background)
    end
    MinimalUIDB[later and "totemgeoLater" or "totemgeo"] = out
end

-- Which element each disc is (the game says: a slot button's number), then
-- its totem.
function TZ.Read(w, about)
    if hid(about) then about = nil end
    for i = 1, 4 do
        local o = w.fills[i]
        local sb = o.slotButton
        local id = sb and sb:IsShown() and sb:GetID() or 0
        if type(id) ~= "number" then id = 0 end
        o.slot = id
        o:SetShown(id > 0)
        TZ.Colour(o)
        TZ.State(o)
        -- (hidden: come or gone can't be told, and the flash is only seen
        -- where the game lights the disc)
        if about and id == about and o.mode == "hidden" then TZ.Stir(o, GetTime(), false) end
    end
    TZ.Drive(w)
end

-- The flourishes, every frame while a totem is down (not otherwise).
function TZ.Fx(w, now)
    for i = 1, 4 do
        local o = w.fills[i]
        local mode = o.mode
        if mode then
            local c = TZ.COLOR[o.slot]
            if o.streak then
                -- (the liquid's body drifts; each orb at its own place in it)
                local u, v = (now * 0.021 + i * 0.37) % 1, (now * 0.034) % 1
                o.streak:SetTexCoord(u, u + 0.7, v, v + 0.7)
            end
            if mode == "plain" and o.start then
                if o.pour then o.bar:SetValue((TZ.Value(o, now))) end
                local left = o.start + o.dur - now
                local low = left > 0 and left <= TZ.LOW
                local a = low and (0.6 + 0.2 * (1 + math.sin(now * 6))) or 1
                if a ~= o.topA then
                    o.topA = a
                    o.top:SetAlpha(a)
                    -- (an orb's ring glows red as its chip dims, and back)
                    if o.rim then o.rim:SetVertexColor(1.00, 0.42, 0.36, (1 - a) * 2) end
                    -- (0.1.852: and the whole glass washes red with it)
                    if o.alarm then o.alarm:SetVertexColor(1.00, 0.22, 0.18, (1 - a) * TZ.ALARM) end
                end
                -- (0.1.852: a flash as the last seconds begin, and every PING after)
                if low and o.dur > TZ.LOW * 1.5 then
                    local n = math.floor((TZ.LOW - left) / TZ.PING)
                    if n ~= o.pinged then
                        o.pinged = n
                        TZ.Ping(o)
                    end
                elseif o.pinged then
                    o.pinged = nil
                end
            elseif mode == "drain" then
                local u = (now - o.drainT) / TZ.DRAIN
                if u >= 1 then
                    totemOff(o)
                else
                    local e = 1 - u
                    o.bar:SetValue(o.drainFrom * e * e)
                    o.idle:SetAlpha(u)
                end
            end
            if o.stir and c then
                local s = now - o.stir
                if s >= TZ.SLOSH then
                    o.stir = nil
                    o.flash:SetVertexColor(c[1], c[2], c[3], 0)
                    if o.line.SetRotation then o.line:SetRotation(0) end
                elseif s >= 0 then
                    local f = 1 - s / TZ.FLASH
                    o.flash:SetVertexColor(c[1], c[2], c[3], f > 0 and TZ.FLASH_A * f * f or 0)
                    if o.line.SetRotation then o.line:SetRotation(TZ.ROCK * math.exp(-3.2 * s) * math.sin(15 * s)) end
                end
            end
            local k = TZ.MOTE[o.slot]
            mode = o.mode
            if k and (mode == "plain" or mode == "hidden") then
                local D = o.D or 30
                for j = 1, #o.motes do
                    local m = o.motes[j]
                    if now - m.t0 >= m.life then
                        -- (the first ones a little apart, not all at once)
                        TZ.MoteBorn(k, m, m.life == 0 and now + (j - 1) * 0.45 or now)
                    end
                    local x, y, a = TZ.MoteAt(k, m, now - m.t0)
                    m.tex:SetPoint("CENTER", o, "BOTTOMLEFT", x * D, y * D)
                    m.tex:SetVertexColor(k.c[1], k.c[2], k.c[3], a * k.a)
                end
            end
        end
    end
end

-- The effects' own frame runs only while something is down and they are on.
function TZ.Drive(w)
    local fx = TZ.FxOn()
    if fx ~= w.fxWas then
        w.fxWas = fx
        if not fx then for i = 1, 4 do TZ.Still(w.fills[i]) end end
    end
    local busy = false
    if fx and w.on and w.up ~= false then
        for i = 1, 4 do if w.fills[i].mode then busy = true end end
    end
    if busy ~= w.fxUp then
        w.fxUp = busy
        w.fx:SetShown(busy)
    end
end

-- ONE TOTEM AWAY BY A RIGHT-CLICK (0.1.841, asked for). The game's call is
-- closed to addons (DestroyTotem; its secure action is "destroytotem" with
-- the attribute "totem-slot", SecureTemplates.lua), so: a secure button of
-- our own over each slot, child of the totems' seat, that hears the RIGHT
-- button only. The LEFT button passes through it to the game's button
-- underneath (SetPassThroughButtons), and so does the mouse merely being
-- there (its tooltip and the arrow for its list). Where a left click can't
-- be passed on there is NO such button: casting comes first. Made and
-- changed out of a fight only. (A right-click used to cast, like a left.)
function TZ.Dismiss()
    if InCombatLockdown() or TZ.noDismiss then return end
    local h = Bars.totemHolder
    if not h then return end
    TZ.away = TZ.away or {}
    for i = 1, 4 do
        local sb = _G["MultiCastSlotButton" .. i]
        local b = TZ.away[i]
        if sb and not b then
            b = CreateFrame("Button", "MeniscusTotemAway" .. i, h, "SecureActionButtonTemplate")
            if not (b.SetPassThroughButtons and pcall(b.SetPassThroughButtons, b, "LeftButton")) then
                TZ.noDismiss = true
                pcall(b.EnableMouse, b, false)
                b:Hide()
                totemNote("right-click: a left click can't be passed on here, so left out")
                return
            end
            if not (b.SetMouseMotionEnabled and pcall(b.SetMouseMotionEnabled, b, false)) then
                if b.SetPropagateMouseMotion then pcall(b.SetPropagateMouseMotion, b, true) end
            end
            -- (a secure button acts on ONE edge: the release, pinned)
            b:RegisterForClicks("RightButtonUp")
            b:SetAttribute("useOnKeyDown", false)
            b:SetAttribute("type2", "destroytotem")
            TZ.away[i] = b
            totemNote("right-click: button made")
        end
        if sb and b then
            b:SetFrameLevel((sb:GetFrameLevel() or 1) + 12)
            local face = TZ.Face(sb)
            if face ~= b.face then
                b.face = face
                b:ClearAllPoints()
                b:SetAllPoints(face)
            end
            local id = sb:IsShown() and sb:GetID() or 0
            if type(id) ~= "number" then id = 0 end
            if id > 0 then b:SetAttribute("totem-slot", id) end
            b:SetShown(id > 0)
        end
    end
end

-- THE REACH OVER AN ELEMENT, AND THE ARROWS' PICTURES (0.1.935; see "ALL OF
-- THEM AT ONCE" at the list's arrow). TZ.Reach: out of a fight, each of the
-- game's element buttons (the four slot buttons and the twelve action
-- buttons over them) is given a hit box that reaches as far over its top as
-- the arrow stands, while the totems are in the well and the list is ours;
-- else its own box again. SetHitRectInsets is a guarded call on a guarded
-- frame, so never in a fight; a box once set holds through one. Only a box
-- that differs from the one last given is set.
function TZ.Reach()
    if InCombatLockdown() then return end
    local A = Bars.TotemList and Bars.TotemList.Arrow
    local w = Bars.totemWell
    local on = A and A.Reach and w and w.on and not w.dead and not (Bars.db and Bars.db.totemListRow == false) and true or false
    TZ.reach = TZ.reach or {}
    local ui = UIParent:GetEffectiveScale()
    local function set(b)
        if not b or not b.SetHitRectInsets then return end
        local top = 0
        if on then
            local eff = b.GetEffectiveScale and b:GetEffectiveScale()
            if hid(eff) or hid(ui) then return end
            top = A.Reach(eff, ui) or 0
            top = math.floor(top * 10 + 0.5) / 10
        end
        if (TZ.reach[b] or 0) == top then return end
        if pcall(b.SetHitRectInsets, b, 0, 0, -top, 0) then
            TZ.reach[b] = top
            totemNote(top > 0 and "reach: an element hears the mouse over its top" or "reach: an element's own box again")
        else
            totemNote("reach: the game would not take a hit box")
        end
    end
    for i = 1, 4 do set(_G["MultiCastSlotButton" .. i]) end
    for i = 1, 12 do set(_G["MultiCastActionButton" .. i]) end
end
-- TZ.Hints, at every look: is the mouse in the well? Then each element that
-- is there, has not the game's own arrow on it and has not its list open,
-- wears the arrow's picture: a frame of ours on its glass, no mouse, the
-- arrow's art (ARROW.Art) at the arrow's size and place. Made at first need.
function TZ.Hint(o)
    local A = Bars.TotemList.Arrow
    local h = CreateFrame("Frame", nil, o)
    h:SetSize(A.D, A.D)
    h:SetFrameLevel((o:GetFrameLevel() or 40) + 14) -- (over the glass and the chip, under the real arrow)
    A.Art(h)
    o.hint = h
end
function TZ.Hints(w)
    local L = Bars.TotemList
    local A = L and L.Arrow
    local over = false
    if A and A.Art and not TZ.noHint and not (Bars.db and Bars.db.totemListRow == false) then
        local ok, v = pcall(w.IsMouseOver, w)
        over = (ok and not hid(v) and v) and true or false
    end
    local ob, fl = _G.MultiCastFlyoutFrameOpenButton, _G.MultiCastFlyoutFrame
    for i = 1, 4 do
        local o = w.fills[i]
        local sb = o.slotButton
        local show = over and (o.slot or 0) > 0
        -- (the real arrow is on this one, or its list is open over the place)
        if show and ob and ob:IsShown() and ob:GetParent() == sb then show = false end
        if show and fl and fl:IsShown() and fl.parent == sb then show = false end
        if show and not o.hint then
            local ok, err = pcall(TZ.Hint, o)
            if not ok then
                TZ.noHint = true
                if MinimalUIDB then MinimalUIDB.totemfail = "hints: " .. tostring(err) end
                show = false
            end
        end
        local h = o.hint
        if h then
            if show and not o.hintUp then
                -- (its size on screen and its place: the arrow's own)
                local k = L.Scale(o:GetEffectiveScale(), UIParent:GetEffectiveScale())
                if k and math.abs((h:GetScale() or 1) - k) > 0.005 then h:SetScale(k) end
                h:ClearAllPoints()
                h:SetPoint("BOTTOM", o, "TOP", 0, -A.IN)
            end
            if show ~= (o.hintUp or false) then
                o.hintUp = show
                h:SetShown(show)
            end
        end
    end
end

-- Ten times a second while the totems are in the pet area.
function TZ.Tick(w)
    -- Away with the game's buttons (a vehicle, a bar that replaces yours),
    -- back with them.
    local h = Bars.totemHolder
    local up = (w.on and h and h:IsVisible()) and true or false
    if up ~= w.up then w.up = up w:SetShown(up) end
    if not up then return TZ.Drive(w) end
    local now = GetTime()
    for i = 1, 4 do
        local o = w.fills[i]
        local sb = o.slotButton
        local id = sb and sb:IsShown() and sb:GetID() or 0
        TZ.Lay(o)
        if id ~= o.slot then
            -- (an element learned, or the game's own update ran after our look)
            o.slot = id
            o:SetShown(id > 0)
            TZ.Colour(o)
            TZ.State(o)
        end
        if o.mode == "plain" and o.start then
            local left = o.start + o.dur - now
            if left < -0.5 and not o.over then
                -- (its time is up and no event has said so: ask once)
                TZ.State(o)
                o.over = true
            end
            if o.mode == "plain" and o.start then
                if left < 0 then left = 0 end
                o.bar:SetValue((TZ.Value(o, now)))
                local s = math.ceil(left)
                if s ~= o.secs then
                    o.secs = s
                    o.time:SetText(TZ.Words(left))
                    TZ.TextColour(o, s <= TZ.LOW)
                end
            end
        elseif o.mode == "hidden" then
            local okL, left = pcall(GetTotemTimeLeft, o.slot)
            if not o.runs then
                local okI, _, _, _, dur = pcall(GetTotemInfo, o.slot)
                if okI then pcall(o.bar.SetMinMaxValues, o.bar, 0, dur) end
                if okL then pcall(o.bar.SetValue, o.bar, left) end
            end
            if not (okL and pcall(o.time.SetFormattedText, o.time, "%d", left)) then o.time:SetText("") end
            -- (0.1.844: the game's yes is the slot's, so with hidden times
            -- the lit side is up with nothing down too. The level is then
            -- nothing, so the veil covers the disc; and the time is given
            -- its own number as its strength: none left, unseen, instead of
            -- a "0". A hidden number may be handed to SetAlpha.)
            local face = o.chip or o.time
            if okL and pcall(face.SetAlpha, face, left) then
                o.faded = true
            elseif not TZ.noFade then
                TZ.noFade = true
                totemNote("hidden: the time can't be hidden by its own number")
            end
            -- (0.1.853: the last seconds, shown by the game from the same number)
            if TZ.FxOn() then TZ.LateFeed(o, okL and left or nil) else TZ.LateOff(o) end
        end
    end
    if not pcall(TZ.Hints, w) then TZ.noHint = true end
    TZ.Drive(w)
end

function TZ.Build()
    local w = CreateFrame("Frame", "MeniscusTotemWell", UIParent)
    w:SetFrameStrata("BACKGROUND")
    w:SetFrameLevel(2)
    ns.RoundedRect(w, -6, 0, 10, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(w, -5, 1, 9, 0.03, 0.03, 0.035, 0.95)
    -- (its glasses: TZ.Dress, at every layout)
    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "PLAYER_TOTEM_UPDATE", "PLAYER_ENTERING_WORLD", "UPDATE_MULTI_CAST_ACTIONBAR" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    ev:SetScript("OnEvent", function(_, e, slot)
        if w.on then
            TZ.Read(w, e == "PLAYER_TOTEM_UPDATE" and slot or nil)
            -- (the level and the time at once, not at the next look)
            TZ.Tick(w)
        end
    end)
    local fx = CreateFrame("Frame")
    fx:SetScript("OnUpdate", function() ns.Timed("totem effects", TZ.Fx, w, GetTime()) end)
    fx:Hide()
    w.fx = fx
    -- (its own frame: the well is hidden with the game's buttons, and has
    -- to be found again)
    local run, acc = CreateFrame("Frame"), 0
    run:SetScript("OnUpdate", function(_, dt)
        acc = acc + dt
        if acc < TZ.EVERY then return end
        acc = 0
        ns.Timed("totem times", TZ.Tick, w)
    end)
    run:Hide()
    w.run = run
    return w
end

function Bars:ApplyTotemWell()
    local z, w = self.totemZone, self.totemWell
    if w and w.dead then return end
    if not z then
        if w then
            w.on, w.up = false, false
            w:Hide()
            w.run:Hide()
            TZ.Drive(w)
        end
        return
    end
    if not w then
        local ok, made = pcall(TZ.Build)
        if not ok then
            -- (the buttons are in the pet area all the same, without well or times)
            Bars.lastError = made
            if MinimalUIDB then MinimalUIDB.totemfail = tostring(made) end
            return
        end
        w = made
        self.totemWell = w
    end
    -- (the look may have changed; orbs that can't be built: the plain discs)
    local okD, errD = pcall(TZ.Dress, w)
    if not okD then
        TZ.orbFail = true
        if MinimalUIDB then MinimalUIDB.totemfail = "orbs: " .. tostring(errD) end
        if not pcall(TZ.Dress, w) then
            -- (no glass of either kind: the buttons alone)
            w.dead = true
            w:Hide()
            return
        end
    end
    w:ClearAllPoints()
    w:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", z.well.x, z.well.y)
    w:SetSize(z.well.w, z.well.h)
    w.on, w.up = true, nil
    w.run:Show()
    -- (a disc's size on screen, for what moves in it)
    for i = 1, 4 do
        local o = w.fills[i]
        local ok, d = pcall(o.GetWidth, o)
        if ok and type(d) == "number" and not hid(d) and d > 4 then o.D = d end
    end
    pcall(TZ.Read, w)
    pcall(TZ.Tick, w)
end

-- /men totems [area | panel | orbs | plain | fx]: where the totem buttons
-- sit, their look, the flourishes on or off, and what was read.
ns.commands.totems = function(rest)
    rest = (rest or ""):match("^%s*(%S*)") or ""
    if rest == "area" or rest == "panel" then
        if InCombatLockdown() then return ns:Print("The totems can't be moved in a fight.") end
        Bars.db.totemPlace = rest
        Bars:Arrange()
        return ns:Print("Totems:", rest == "panel" and "on the character panel" or "in the pet area, while no pet is out")
    end
    if rest == "plain" or rest == "orbs" then
        if InCombatLockdown() then return ns:Print("The totems' look can't be changed in a fight.") end
        Bars.db.totemLook = rest
        TZ.orbFail = nil
        Bars:Arrange()
        return ns:Print("Totems:", rest == "orbs" and "as orbs" or "as plain discs")
    end
    if rest == "fx" then
        Bars.db.totemFx = Bars.db.totemFx == false
        return ns:Print("Totem effects:", Bars.db.totemFx and "on" or "off")
    end
    ns:Print("Totems:", Bars.totemZone and "in the pet area" or (Bars.totemSeat and "on the character panel" or "not shown"),
        Bars.totemZone and (TZ.Orbs() and "as orbs" or "as plain discs") or "",
        "(/men totems area | panel | orbs | plain | fx)")
    local d = totemDiag()
    if d then
        for what, n in pairs(d) do ns:Print("  " .. tostring(what) .. ": " .. tostring(n)) end
    end
end
-- ── end of totems in the pet area ─────────────────────────────────────────

function Bars:Arrange()
    if InCombatLockdown() then self.pending = true return end
    self.pending = false
    local db = self.db
    local O = ns.modules.Orbs
    local m, s = db.main, db.small
    local gap = self:DomeGap()
    self.split = gap

    -- Main bar: 12 buttons in a row, centered at the bottom; or two blocks
    -- of 3 x 2 either side of the minimap dome.
    local step = m.size + m.gap
    local blockW = 3 * m.size + 2 * m.gap
    local mainW = gap and (2 * blockW + gap) or (12 * m.size + 11 * m.gap)
    local mainH = gap and (2 * m.size + m.gap) or m.size
    self.main = self.main or newAnchor("MinimalUI_MainBar", mainW, mainH)
    self.main:SetSize(mainW, mainH)
    self.main:ClearAllPoints()
    self.main:SetPoint("BOTTOM", UIParent, "BOTTOM", m.x, m.y)
    for i = 1, 12 do
        local b = _G["ActionButton" .. i]
        if b then
            skin(b, 10, 2)
            safe(function()
                b:ClearAllPoints()
                if gap then
                    -- Read across the dome, like a line of text:
                    -- 1 2 3 (dome) 4 5 6 on top, 7 8 9 (dome) 0 - = below.
                    local k = (i - 1) % 6
                    local x = (k % 3) * step + (k >= 3 and (blockW + gap) or 0)
                    local y = (i <= 6 and 1 or 0) * step
                    b:SetPoint("BOTTOMLEFT", self.main, "BOTTOMLEFT", x, y)
                else
                    b:SetPoint("BOTTOMLEFT", self.main, "BOTTOMLEFT", (i - 1) * step, 0)
                end
                b:SetSize(m.size, m.size)
            end)
        end
    end

    -- Split layout: the orbs close in beside the main bar's blocks, as far
    -- from them as the blocks are from the minimap dome (the side bars are
    -- anchored to the orbs, so they come along). The orbs' own saved
    -- positions are left alone and used again when the dome is off.
    if O and O.health and O.power and O.db then
        local od = O.db
        if gap then
            local x = mainW / 2 + DOME_MARGIN + (od.size or 120) / 2
            safe(function()
                O.health:ClearAllPoints()
                O.health:SetPoint("BOTTOM", UIParent, "BOTTOM", m.x - x, od.health.y)
                O.power:ClearAllPoints()
                O.power:SetPoint("BOTTOM", UIParent, "BOTTOM", m.x + x, od.power.y)
            end)
            self.orbsMoved = true
        elseif self.orbsMoved then
            self.orbsMoved = false
            safe(function()
                O.health:ClearAllPoints()
                O.health:SetPoint("BOTTOM", UIParent, "BOTTOM", od.health.x, od.health.y)
                O.power:ClearAllPoints()
                O.power:SetPoint("BOTTOM", UIParent, "BOTTOM", od.power.x, od.power.y)
            end)
        end
    end

    -- Bars 2 and 3: blocks of 3 rows x 4 columns outside the orbs.
    local rows = math.ceil(12 / s.cols)
    local blockW = s.cols * s.size + (s.cols - 1) * s.gap
    local blockH = rows * s.size + (rows - 1) * s.gap
    local blocks = {
        { key = "block2", prefix = "MultiBarBottomLeftButton",  side = "left"  },
        { key = "block3", prefix = "MultiBarBottomRightButton", side = "right" },
    }
    for _, blk in ipairs(blocks) do
        local anchor = self[blk.key] or newAnchor("MinimalUI_" .. blk.key, blockW, blockH)
        self[blk.key] = anchor
        anchor:ClearAllPoints()
        if blk.side == "left" then
            if O and O.health then
                anchor:SetPoint("BOTTOMRIGHT", O.health, "BOTTOMLEFT", -s.margin, 0)
            else
                anchor:SetPoint("BOTTOMRIGHT", self.main, "BOTTOMLEFT", -160, 0)
            end
        else
            if O and O.power then
                anchor:SetPoint("BOTTOMLEFT", O.power, "BOTTOMRIGHT", s.margin, 0)
            else
                anchor:SetPoint("BOTTOMLEFT", self.main, "BOTTOMRIGHT", 160, 0)
            end
        end
        for i = 1, 12 do
            local b = _G[blk.prefix .. i]
            if b then
                skin(b, 8, 1.5)
                local col, row = (i - 1) % s.cols, math.floor((i - 1) / s.cols)
                safe(function()
                    b:ClearAllPoints()
                    b:SetPoint("TOPLEFT", anchor, "TOPLEFT",
                        col * (s.size + s.gap), -row * (s.size + s.gap))
                    b:SetSize(s.size, s.size)
                end)
            end
        end
    end

    -- Stance/aura row (left) and pet row (right), small buttons just above the
    -- main bar. Blizzard still shows/hides them (no stances, no pet).
    -- Split around the dome: two rows of five, so neither row reaches over
    -- the dome (first five on the lower row).
    -- With the console's wings on, the pet bar leaves the main bar and sits
    -- in the plate's left slot (between the chat panel and the side bar),
    -- under the pet's own frame: one pet unit, seated in the plate.
    local step = s.size + s.gap
    local slots = self.Slots and self:Slots()
    local petW = 5 * step - s.gap
    local PET_PILL = 22 -- the pet frame's height (UnitFrames.lua, "tiny")
    self.petSlot = nil
    local slotW = slots and (slots.right.x1 - slots.right.x0) or 0
    local od = (O and O.db) or (ns.db and ns.db.modules and ns.db.modules.Orbs) or {}
    local orbD = math.floor((od.size or 120) * 0.6 + 0.5) -- pet health orb (Orbs.lua)
    local gridH = 2 * s.size + s.gap
    local orbUnitW = orbD + 8 + 10 + petW -- orb, its power orb's overhang, a gap, the bar
    if slots and od.petOrbs ~= false and slotW >= orbUnitW + 8 then
        -- Pet orbs on the left, the pet's action bar to their right, both
        -- centered on the slot's middle line.
        -- (A little above the middle: the info pill hangs off the bottom of
        -- the well that frames them.)
        local cx, cy = (slots.right.x0 + slots.right.x1) / 2, (slots.y0 + slots.y1) / 2 + 6
        local x0 = cx - orbUnitW / 2
        self.petSlot = { orbs = true, orbX = x0, orbBottom = cy - orbD / 2,
                         x = x0 + orbD + 18, w = petW, gridTop = cy + gridH / 2, top = cy + gridH / 2,
                         well = { x = x0 - 10, y = cy - orbD / 2 - 8, w = orbUnitW + 20, h = orbD + 16 } }
    elseif slots and slotW >= petW + 8 then
        local unitH = PET_PILL + 6 + gridH
        local top = slots.y1 - math.max(0, ((slots.y1 - slots.y0) - unitH) / 2)
        local px = (slots.right.x0 + slots.right.x1) / 2 - petW / 2
        self.petSlot = { x = px, top = top, w = petW, gridTop = top - PET_PILL - 6,
                         well = { x = px - 16, y = top - unitH - 8, w = petW + 32, h = unitH + 16 } }
    end
    -- Character panel, in the console's left slot: your portrait on the
    -- left, buffs and debuffs to its right, in a well the same size as the
    -- pet's, with a name pill on its bottom edge (Bars:ApplyCharWell).
    self.charSlot = nil
    if slots then
        -- The pet well's width, or the slot's if that is a touch narrower
        -- (on a 2100-wide UI the slot is 251.5 against 252, which is why
        -- nothing showed at first).
        local L = slots.left
        local cw = math.min(orbUnitW + 20, L.x1 - L.x0)
        if cw >= 200 then
            local cx, cy = (L.x0 + L.x1) / 2, (slots.y0 + slots.y1) / 2 + 6
            local wx, wy, wh = cx - cw / 2, cy - orbD / 2 - 8, orbD + 16
            self.charSlot = {
                well = { x = wx, y = wy, w = cw, h = wh },
                avD = 60, avX = wx + 12 + 30, avY = cy + 2,       -- portrait: size, center
                -- Buffs / debuffs: where the icons themselves may start and
                -- end. The left edge is a few pixels off the portrait's rim.
                auraX0 = wx + 78, auraX1 = wx + cw - 6,
                auraTop = wy + wh - 6, auraBottom = wy + 10,
            }
        end
    end
    local petSlot = self.petSlot
    -- Stances / forms / stealth: with the character panel up, a row of
    -- small buttons on the panel's top edge, growing leftwards from its right
    -- end (half in, half out,
    -- the way the name pill sits on its bottom edge). Things that sit above
    -- the panel (Quick Buff pill, party column) move up by stanceLift.
    local STANCE = 24
    local nForms = GetNumShapeshiftForms and GetNumShapeshiftForms() or 0
    if type(nForms) ~= "number" or issecretvalue(nForms) then nForms = 0 end
    local cs = self.charSlot
    local stanceW = nForms * STANCE + math.max(0, nForms - 1) * 4
    -- (They sit wholly above the panel's top edge: straddling it, the lower
    -- half of each disc lay over the top row of buffs inside the panel.)
    self.stanceLift = (cs and nForms > 0) and (STANCE + 8) or 0
    -- The totem bar's buttons, measured first: it takes the stance row's
    -- place at the panel's right end (0.1.763, asked for), and a stance
    -- (Ghost Wolf) then sits to its left. From the game's layout, in the
    -- bar's own units: call-all at 3, the first element at 36, each 30 wide
    -- and 8 apart, recall after the last.
    local totemBar = _G.MultiCastActionBarFrame
    local totemK, totemL, totemR, totemW = STANCE / 30, 0, 0, 0
    local totemZone
    if totemBar and totemBar.IsShown and totemBar:IsShown() then
        local n = totemBar.numActiveSlots
        if type(n) ~= "number" or n < 1 then n = 1 end
        local function up(name) local f = _G[name]; return f and f.IsShown and f:IsShown() end
        totemL = up("MultiCastSummonSpellButton") and 3 or 36
        totemR = 36 + n * 30 + (n - 1) * 8 + (up("MultiCastRecallSpellButton") and 38 or 0)
        -- (measured at the last seating, where there has been one)
        local span = self.totemSpan
        if span and not span.slots then totemL, totemR = span.l, span.r end
        -- (0.1.840) In the pet area while there is one and no pet is out;
        -- then they take no room on the character panel.
        local pet = UnitExists("pet")
        if issecretvalue(pet) then pet = false end
        if TZ.Orbs() then
            -- (0.1.843) As orbs the four elements alone decide the size:
            -- call-all and recall go on the well's top edge (TZ.Rim).
            local sL, sR = 36, 36 + n * 30 + (n - 1) * 8
            if span and span.slots then sL, sR = span.l, span.r end
            totemZone = slots and TZ.Zone(slots.right, slots.y0, slots.y1, orbUnitW + 20, orbD + 16,
                sL, sR, pet and true or false, db.totemPlace, true) or nil
        else
            totemZone = slots and TZ.Zone(slots.right, slots.y0, slots.y1, orbUnitW + 20, orbD + 16,
                totemL, totemR, pet and true or false, db.totemPlace) or nil
        end
        if cs and not totemZone then totemW = (totemR - totemL) * totemK + 6 end
    end
    self.totemZone = totemZone
    -- (0.1.848) The focus frame's home was this slot: it makes way.
    local over = TZ.FocusOver(totemZone, self.focusOver, db.totemPlace, slots)
    if over ~= self.focusOver then
        self.focusOver = over
        local UF = ns.modules.UnitFrames
        if UF and UF.PlaceFocus then pcall(UF.PlaceFocus, UF) end
    end
    for i = 1, 10 do
        local col, up = i - 1, 0
        if gap then col, up = (i - 1) % 5, math.floor((i - 1) / 5) * step end
        local b = _G["StanceButton" .. i]
        if b then
            skin(b, 8, 1.5)
            Bars.RoundStance(b, cs and nForms > 0)
            safe(function()
                b:ClearAllPoints()
                if cs and nForms > 0 then
                    local wl = cs.well
                    -- From the panel's right end leftwards: the first stance
                    -- is the rightmost, each further one to its left.
                    b:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT",
                        wl.x + wl.w - 10 - totemW - STANCE - (i - 1) * (STANCE + 4), wl.y + wl.h + 4)
                    b:SetSize(STANCE, STANCE)
                else
                    b:SetPoint("BOTTOMLEFT", self.main, "TOPLEFT", col * step, 8 + up)
                    b:SetSize(s.size, s.size)
                end
            end)
        end
        local pb = _G["PetActionButton" .. i]
        if pb then
            skin(pb, 8, 1.5)
            Bars:SkinPetButton(pb, i)
            safe(function()
                pb:ClearAllPoints()
                if petSlot then
                    pb:SetPoint("TOPLEFT", UIParent, "BOTTOMLEFT", petSlot.x + ((i - 1) % 5) * step,
                        petSlot.gridTop - math.floor((i - 1) / 5) * step)
                elseif gap then
                    pb:SetPoint("BOTTOMRIGHT", self.main, "TOPRIGHT", -(4 - col) * step, 8 + up)
                else
                    pb:SetPoint("BOTTOMRIGHT", self.main, "TOPRIGHT", -(10 - i) * step, 8)
                end
                pb:SetSize(s.size, s.size)
            end)
        end
    end

    -- The shaman's totem bar (0.1.762, asked for; stage 1: where it sits and
    -- its buttons' look). The game's own bar (MultiCastActionBarFrame, per
    -- its source: 230 x 38, a button per element you can call, each with a
    -- flyout that opens upwards, later a call-all and a recall button). It
    -- floated over the orb in the game's art. With the character panel up
    -- it takes the stance row's place, on the panel's top edge at its
    -- right end (measured above), at the stance buttons' size, and things
    -- above the panel move up as they do for stances. Without the panel it
    -- is left where the game has it.
    local tb = totemBar
    if tb then
        local shown = tb.IsShown and tb:IsShown() and true or false
        local liftWas = self.stanceLift
        self.totemSeat = nil
        if totemZone and shown then
            -- (the buttons' middle on the well's middle)
            self.totemSeat = { mid = totemZone.mid, x = totemZone.x, y = totemZone.y, scale = totemZone.scale,
                               orbs = totemZone.orbs, rimY = totemZone.rimY, rimD = totemZone.rimD }
        elseif cs and shown then
            local k = totemK
            -- (the last button's right edge on the stance row's right end)
            self.totemSeat = { right = cs.well.x + cs.well.w - 10, x = cs.well.x + cs.well.w - 10 - totemR * k,
                               y = cs.well.y + cs.well.h + 4 - 3 * k, scale = k }
            self.stanceLift = math.max(self.stanceLift, STANCE + 8)
        end
        safe(function() Bars:SeatTotems() end)
        safe(TZ.Dismiss)
        if self.stanceLift ~= liftWas or self.totemLiftWas ~= self.stanceLift then
            self.totemLiftWas = self.stanceLift
            local QBm = ns.modules.QuickBuff
            if QBm and QBm.Place then pcall(QBm.Place) end
            -- (0.1.780, seen: with the totem bar on the panel the Quick Buff
            -- pill lay over the lowest party member. The pill was moved up
            -- by the bar's height here and the party, which stands on the
            -- same height, was not. LayoutParty waits for a fight's end by
            -- itself.)
            local UFm = ns.modules.UnitFrames
            if UFm and UFm.partyAnchor and UFm.LayoutParty then pcall(UFm.LayoutParty, UFm) end
        end
        -- (A record of what the game has there was kept in 0.1.762-764 and
        -- read: the bar takes the seat it is sent to, at the scale asked.)
    end

    -- Hide default bar decoration; buttons work without it.
    for _, bar in ipairs({ MainActionBar, MultiBarBottomLeft, MultiBarBottomRight, StanceBar, PetActionBar }) do
        if bar then
            for _, k in ipairs({ "BorderArt", "EndCaps", "Background" }) do killRegion(bar[k]) end
            -- The bar's own frame (not its buttons, which are placed one by
            -- one) still lies where Blizzard put it, invisible, and takes
            -- the mouse: the main bar's lay across the top of the minimap
            -- dome, so dots under it gave no tooltip. Only the buttons need
            -- the mouse. (A protected frame: out of combat only; arranging
            -- runs again after a fight.)
            if bar.EnableMouse and bar.IsMouseEnabled and bar:IsMouseEnabled() and not InCombatLockdown() then
                pcall(bar.EnableMouse, bar, false)
            end
        end
    end
    -- With Edit Mode's "hide bar art" off (any fresh character's default
    -- layout), the main bar also draws gold dividers between its buttons and
    -- the page number with its up / down arrows. Our buttons have their own
    -- plates, so these go too, whatever the layout says.
    local mab = _G.MainActionBar or _G.MainMenuBar
    if mab then
        -- (Forever: the dividers are 12x44 frames from VerticalDividersPool
        -- and HorizontalDividersPool, children of the bar.)
        local function noDividers(bar)
            for _, key in ipairs({ "dividersPool", "VerticalDividersPool", "HorizontalDividersPool" }) do
                local pool = bar[key]
                if pool and pool.EnumerateActive then
                    for d in pool:EnumerateActive() do killRegion(d) end
                end
            end
            for _, k in ipairs({ "ActionBarButtonDividers", "Dividers" }) do killRegion(bar[k]) end
        end
        -- (The other bars have the same pools.)
        for _, bar in ipairs({ mab, _G.MultiBarBottomLeft, _G.MultiBarBottomRight, _G.MultiBarRight, _G.MultiBarLeft }) do
            safe(noDividers, bar)
            if bar.UpdateDividers and not bar.__muiDivHook then
                bar.__muiDivHook = true
                hooksecurefunc(bar, "UpdateDividers", function(b) safe(noDividers, b) end)
            end
            -- New dividers handed out later (a layout change) are caught too.
            for _, key in ipairs({ "VerticalDividersPool", "HorizontalDividersPool" }) do
                local pool = bar[key]
                if pool and pool.Acquire and not pool.__muiHook then
                    pool.__muiHook = true
                    hooksecurefunc(pool, "Acquire", function()
                        C_Timer.After(0, function() safe(noDividers, bar) end)
                    end)
                end
            end
        end
        killRegion(mab.ActionBarPageNumber)
        for _, n in ipairs({ "ActionBarUpButton", "ActionBarDownButton", "MainMenuBarPageNumber" }) do
            killRegion(_G[n])
        end
        if mab.ActionBarPageNumber then
            killRegion(mab.ActionBarPageNumber.UpButton)
            killRegion(mab.ActionBarPageNumber.DownButton)
            killRegion(mab.ActionBarPageNumber.Text)
        end
    end
    self:ApplyPetWell()
    self:ApplyTotemWell()
    -- (the well is on or off now: the elements' hit boxes follow it)
    safe(TZ.Reach)
    self:ApplyCharWell()
    -- Once the anchors above have real positions.
    -- (Inside login, not a frame later: after a reload mid-fight the combat
    -- lock is down by then, and the console waited for the fight's end.)
    ns.AfterInit(function() Bars:ApplyPlate() end)
    -- The console has places for action bars 2 and 3 (the blocks either
    -- side), and on a new character the game has them switched off: they
    -- are switched on, once per character, a moment after its first login.
    -- Once only, so turning them off again yourself sticks. (Through the
    -- game's own settings where it has them, so its options window agrees;
    -- what was done is kept in MinimalUIDB.bars23.)
    if self.db.autoBars ~= false then
        C_Timer.After(2, function()
            if InCombatLockdown() or not MinimalUIDB then return end
            local who = (UnitName("player") or "?") .. "-" .. (GetRealmName and GetRealmName() or "?")
            MinimalUIDB.barsOn = MinimalUIDB.barsOn or {}
            if MinimalUIDB.barsOn[who] then return end
            local note = {}
            local done = false
            if Settings and Settings.GetValue and Settings.SetValue then
                local all = true
                for _, key in ipairs({ "PROXY_SHOW_ACTIONBAR_2", "PROXY_SHOW_ACTIONBAR_3" }) do
                    local okG, on = pcall(Settings.GetValue, key)
                    local okS = true
                    if okG and on == false then okS = pcall(Settings.SetValue, key, true) end
                    note[#note + 1] = key .. " was " .. tostring(okG and on) .. " set " .. tostring(okS)
                    if not (okG and okS) or on == nil then all = false end
                end
                done = all
            end
            if not done and type(GetActionBarToggles) == "function" and type(SetActionBarToggles) == "function" then
                local okT, b2, b3, b4, b5, b6, b7, b8 = pcall(GetActionBarToggles)
                if okT then
                    local okS = pcall(SetActionBarToggles, true, true, b4, b5, b6, b7, b8)
                    if okS and type(MultiActionBar_Update) == "function" then pcall(MultiActionBar_Update) end
                    note[#note + 1] = "toggles were " .. tostring(b2) .. "," .. tostring(b3) .. " set " .. tostring(okS)
                    done = okS
                end
            end
            MinimalUIDB.bars23 = note
            if done then
                MinimalUIDB.barsOn[who] = true
                C_Timer.After(0.5, function() if not InCombatLockdown() then pcall(Bars.Arrange, Bars) end end)
            end
        end)
    end
    -- (And a frame later as before, when everything has a measured place;
    -- in a fight that one waits for the end and the first has to do.)
    C_Timer.After(0, function() Bars:ApplyPlate() end)
end

-- ── Pet area ──────────────────────────────────────────────────────────────
-- While you have a pet, its part of the console (pet orbs or pet frame, and
-- the pet action bar) is framed by an inset well, with:
--   * a plate in every pet action slot, so empty slots show like the other
--     bars' do (db.petGrid; Blizzard hides its own empty pet buttons, and
--     those are secure, so the plates are ours, drawn behind them)
--   * a pill on the well's bottom edge, like the minimap's: level | name |
--     mood (hunter pets: Happy / Content / Unhappy, which also colors the
--     pill's ring)
-- None of it is secure: it is shown and hidden freely, in combat too.
local MOOD = {
    { "Unhappy", 0.85, 0.30, 0.25 },
    { "Content", 0.90, 0.75, 0.30 },
    { "Happy",   0.35, 0.78, 0.40 },
}
-- Pet mood (hunter pets). Forever has no GetPetHappiness: the mood is the
-- pet's "happiness" power (0-1000), a hidden value nothing may compare. So
-- the client evaluates curves on it: one per word (1 inside that word's
-- band, 0 outside: used as the word's alpha) and one per ring colour
-- channel. ns.PetMoodCurves() returns them while you have a pet with a
-- mood, else nil; ns.PetMoodPct(curve) evaluates one.
-- Bands: below LOW unhappy, below HIGH content, else happy. (Thirds, the
-- classic server's split; if the word disagrees with the game's own
-- tooltip, these are the numbers.)
local LOW, HIGH, E = 0.333, 0.666, 0.002
local moodCurves
local function curve(pts)
    local ok, c = pcall(C_CurveUtil.CreateCurve)
    if not ok or not c then return nil end
    if Enum and Enum.LuaCurveType then pcall(c.SetType, c, Enum.LuaCurveType.Linear) end
    for _, pt in ipairs(pts) do c:AddPoint(pt[1], pt[2]) end
    return c
end
local function band(lo, hi)
    local pts = {}
    if lo > 0 then pts[#pts + 1] = { 0, 0 }; pts[#pts + 1] = { lo - E, 0 } end
    pts[#pts + 1] = { math.max(lo, 0), 1 }
    pts[#pts + 1] = { math.min(hi, 1), 1 }
    if hi < 1 then pts[#pts + 1] = { hi + E, 0 }; pts[#pts + 1] = { 1, 0 } end
    return curve(pts)
end
local function channel(k)
    local u, c, h = MOOD[1][k + 1] * 0.8, MOOD[2][k + 1] * 0.8, MOOD[3][k + 1] * 0.8
    return curve({ { 0, u }, { LOW - E, u }, { LOW, c }, { HIGH - E, c }, { HIGH, h }, { 1, h } })
end
local MOOD_OFF = { 0.06, 0.06, 0.07 }
-- Sets a mood word's colour and alpha from the hidden value. (The alpha
-- has to go in the text colour: a hidden value given to SetAlpha, on the
-- font string or on a frame, was stored but not drawn; /men moodprobe.)
function ns.PetMoodWord(fs, c, i)
    local t, p = c.text[i], ns.PetMoodPct
    fs:SetTextColor(p(t[1]), p(t[2]), p(t[3]), p(c[i]))
    -- (0.1.542) The word is set again each time: a pet fed up to happy went
    -- on reading Content until a reload although this runs every two
    -- seconds, so a colour from a hidden value seems to be taken only when
    -- the string is drawn afresh.
    local word = fs.moodWord or fs:GetText()
    if type(word) == "string" and word ~= "" then
        fs.moodWord = word
        fs:SetText("")
        fs:SetText(word)
    end
end
local HAPPY = (Enum and Enum.PowerType and Enum.PowerType.Happiness) or 27
function ns.PetMoodPct(c) return UnitPowerPercent("pet", HAPPY, false, c) end
-- (0.1.703) The mood as the game itself tells it: C_PetInfo.GetPetHappiness
-- gives 1 unhappy, 2 content, 3 happy, then the damage percentage and the
-- loyalty rate; the game's own stable and character windows read it
-- (Blizzard_FrameXML/PetHappiness.lua). Returns nil when there is no such
-- call, no hunter's pet, or the answer is hidden or out of range: then the
-- curves above do the work, as before. What it said is counted in
-- MinimalUIDB.petcheck. "/men petmood old" keeps to the curves (the way
-- back without touching the code); "/men petmood new" changes back.
function ns.PetMoodNow()
    local db = MinimalUIDB
    if db and db.petMoodOld then return nil end
    local secret = issecretvalue or function() return false end
    local f = C_PetInfo and C_PetInfo.GetPetHappiness
    local h, dmg, loy, said
    if type(f) ~= "function" then
        said = "no C_PetInfo.GetPetHappiness on this client"
    else
        local hunters = true
        if type(HasPetUI) == "function" then
            local okU, _, isHunterPet = pcall(HasPetUI)
            if okU and isHunterPet == false then hunters = false end
        end
        local ok, a, b, c = pcall(f)
        if not hunters then said = "not a hunter's pet"
        elseif not ok then said = "the call failed: " .. tostring(a)
        elseif secret(a) then said = "the answer is hidden"
        elseif type(a) ~= "number" or a < 1 or a > 3 or a ~= math.floor(a) then said = "the answer was " .. tostring(a)
        else
            h = a
            if type(b) == "number" and not secret(b) then dmg = b end
            if type(c) == "number" and not secret(c) then loy = c end
            said = "mood " .. a .. " from the game's call"
        end
    end
    if db then
        if InCombatLockdown() then said = said .. " (in a fight)" end
        db.petcheck = type(db.petcheck) == "table" and db.petcheck or {}
        db.petcheck[said] = (db.petcheck[said] or 0) + 1
    end
    return h, dmg, loy
end
ns.commands.petmood = function(rest)
    if not MinimalUIDB then return end
    rest = (rest or ""):lower()
    if rest:find("^old") then
        MinimalUIDB.petMoodOld = true
        ns:Print("Pet mood and food: worked out the old way (curves on the hidden value, diets learned by feeding). /men petmood new changes back.")
    elseif rest:find("^new") then
        MinimalUIDB.petMoodOld = nil
        ns:Print("Pet mood and food: asked of the game.")
    else
        local h, dmg = ns.PetMoodNow()
        ns:Print("Pet mood: " .. (MinimalUIDB.petMoodOld and "the old way is on (/men petmood new)."
            or (h and ("the game says " .. h .. " of 3" .. (dmg and (", damage " .. dmg .. "%") or "") .. ".")
                or "the game gave no answer; the old way is in use.")) .. "  /men petmood old | new")
    end
end
function ns.PetMoodCurves()
    local max = UnitPowerMax("pet", HAPPY)
    local secret = issecretvalue or function() return false end
    if not (type(max) == "number" and not secret(max) and max > 0) then return nil end
    if moodCurves == nil then
        moodCurves = false
        if UnitPowerPercent and C_CurveUtil and C_CurveUtil.CreateCurve then
            local c = { band(0, LOW - E), band(LOW, HIGH - E), band(HIGH, 1),
                        r = channel(1), g = channel(2), b = channel(3) }
            local ok = true
            for _, k in ipairs({ 1, 2, 3, "r", "g", "b" }) do if not c[k] then ok = false end end
            -- Each word's text colour: its own colour inside its band, the
            -- dark of the pill outside it (in case the alpha is ignored too).
            local los, his = { 0, LOW, HIGH }, { LOW - E, HIGH - E, 1 }
            c.text = {}
            for i = 1, 3 do
                local lo, hi = los[i], his[i]
                local t = {}
                for k = 1, 3 do
                    local on, off = MOOD[i][k + 1], MOOD_OFF[k]
                    local pts = {}
                    if lo > 0 then pts[#pts + 1] = { 0, off }; pts[#pts + 1] = { lo - E, off } end
                    pts[#pts + 1] = { lo, on }
                    pts[#pts + 1] = { hi, on }
                    if hi < 1 then pts[#pts + 1] = { hi + E, off }; pts[#pts + 1] = { 1, off } end
                    t[k] = curve(pts)
                    if not t[k] then ok = false end
                end
                c.text[i] = t
            end
            if ok then moodCurves = c end
        end
    end
    return moodCurves or nil
end
ns.PET_MOOD = MOOD

-- The pill's ring color says what the pet is:
--   hunter pets: their mood (green / yellow / red, as the word beside it)
--   demons: each kind its own color (imp ember, voidwalker deep blue,
--           succubus magenta, felhunter fel green, felguard violet, ...)
--   anything else by creature type, then neutral.
-- Family names are the English client's; other languages fall back to the
-- creature-type color.
local PET_FAMILY = {
    imp          = { 0.95, 0.50, 0.18 },
    voidwalker   = { 0.36, 0.40, 0.92 },
    succubus     = { 0.90, 0.36, 0.66 },
    incubus      = { 0.90, 0.36, 0.66 },
    felhunter    = { 0.45, 0.82, 0.25 },
    felguard     = { 0.62, 0.38, 0.88 },
    infernal     = { 0.60, 0.85, 0.20 },
    doomguard    = { 0.82, 0.24, 0.24 },
    ["water elemental"] = { 0.30, 0.68, 0.95 },
    ghoul        = { 0.45, 0.72, 0.62 },
}
local PET_TYPE = {
    demon     = { 0.62, 0.38, 0.88 },
    beast     = { 0.82, 0.62, 0.30 },
    elemental = { 0.30, 0.68, 0.95 },
    undead    = { 0.45, 0.72, 0.62 },
}
local function petColor()
    local secret = issecretvalue or function() return false end
    local fam = UnitCreatureFamily and UnitCreatureFamily("pet")
    if type(fam) == "string" and not secret(fam) then
        local c = PET_FAMILY[fam:lower()]
        if c then return c end
    end
    local kind = UnitCreatureType and UnitCreatureType("pet")
    if type(kind) == "string" and not secret(kind) then
        local c = PET_TYPE[kind:lower()]
        if c then return c end
    end
    return nil
end

function Bars:ApplyPetWell()
    local slot = self.petSlot
    local w = self.petWell
    if not (slot and slot.well) then
        if w then w.on = false; w:Hide() end
        return
    end
    local s = self.db.small
    if not w then
        w = CreateFrame("Frame", "MinimalUI_PetWell", UIParent)
        w:SetFrameStrata("BACKGROUND")
        w:SetFrameLevel(2)
        ns.RoundedRect(w, -6, 0, 10, T.border[1], T.border[2], T.border[3], 1)
        ns.RoundedRect(w, -5, 1, 9, 0.03, 0.03, 0.035, 0.95)
        w.plates = {}
        for i = 1, 10 do
            local pl = CreateFrame("Frame", nil, w)
            pl:SetFrameLevel(w:GetFrameLevel() + 1)
            ns.RoundedRect(pl, -4, 0, 6, T.border[1], T.border[2], T.border[3], 0.7)
            ns.RoundedRect(pl, -3, 1.5, 5, 0.06, 0.06, 0.07, 0.95)
            w.plates[i] = pl
        end

        local pill = CreateFrame("Frame", nil, w)
        pill:SetHeight(14)
        pill:SetFrameLevel(w:GetFrameLevel() + 3)
        pill:EnableMouse(true)
        local paintRing = ns.RoundedRect(pill, -8, 0, 7, T.border[1], T.border[2], T.border[3], 1)
        ns.RoundedRect(pill, -7, 1, 6, 0.06, 0.06, 0.07, 0.97)
        local lvl = ns:CreateText(pill, 10, T.textDim)
        lvl:SetPoint("CENTER", pill, "LEFT", 12, 0)
        local div = pill:CreateTexture(nil, "ARTWORK")
        div:SetSize(1, 8)
        div:SetPoint("LEFT", pill, "LEFT", 22, 0)
        div:SetColorTexture(T.border[1], T.border[2], T.border[3], 1)
        -- The mood: Forever has no GetPetHappiness; the mood is the pet's
        -- "happiness" power (0-1000), and it is a hidden value, so nothing
        -- here can compare it. Instead all three words sit in the same
        -- place and the client sets each one's alpha from a curve on the
        -- hidden percentage (1 inside that word's band, 0 outside), and the
        -- ring's colour the same way. Content and Unhappy sit in a holder
        -- that pulses, so a pet that isn't happy is hard to miss.
        local mood = ns:CreateText(pill, 10, T.textDim) -- keeps the room for the words
        mood:SetPoint("RIGHT", pill, "RIGHT", -9, 0)
        mood:SetText("Unhappy")
        mood:SetAlpha(0)
        local pulse = CreateFrame("Frame", nil, pill)
        pulse:SetAllPoints()
        local pag = pulse:CreateAnimationGroup()
        pag:SetLooping("BOUNCE")
        local pa = pag:CreateAnimation("Alpha")
        pa:SetFromAlpha(1); pa:SetToAlpha(0.25); pa:SetDuration(0.6); pa:SetSmoothing("IN_OUT")
        pag:Play()
        pulse:SetScript("OnShow", function() pag:Play() end)
        -- Each word in its own frame, and the frame's alpha is what the
        -- curve sets: a hidden value given to a font string's SetAlpha was
        -- ignored (all three words showed), while frames take it (the orbs'
        -- flash works that way).
        local words, wordText = {}, {}
        for i, m in ipairs(MOOD) do
            local wf = CreateFrame("Frame", nil, i == 3 and pill or pulse)
            wf:SetAllPoints(pill)
            local fs = ns:CreateText(wf, 10)
            fs:SetPoint("RIGHT", pill, "RIGHT", -9, 0)
            fs:SetText(m[1])
            fs:SetTextColor(0, 0, 0, 0)
            fs:SetShadowOffset(0, 0)
            words[i], wordText[i] = wf, fs
        end
        local name = ns:CreateText(pill, 11)
        -- Centred on the whole pill (not on the room between the level and
        -- the mood word, which sat it left of centre); its width keeps the
        -- same clearance on both sides, the larger of the two ends.
        name:SetPoint("CENTER", pill, "CENTER", 0, 0)
        function pill.fitName()
            local room = math.max(28, 9 + (mood:GetStringWidth() or 40) + 6)
            name:SetWidth(math.max(40, (pill:GetWidth() or 120) - 2 * room))
        end
        name:SetJustifyH("CENTER")
        name:SetWordWrap(false)
        for _, fs in ipairs({ lvl, mood, name }) do
            fs:SetShadowOffset(1, -1)
            fs:SetShadowColor(0, 0, 0, 0.8)
        end
        local secret = issecretvalue or function() return false end
        -- The pet's experience (a hunter's pet levels up as you do): a thin
        -- line along the inside of the pill's bottom edge, in the
        -- experience bar's violet. The amounts may be hidden values: they
        -- go straight to the bar. No such thing for this pet (a warlock's
        -- demon, or one at your level): no line. What the client said is
        -- kept in MinimalUIDB.petxpdiag.
        local xp = CreateFrame("StatusBar", nil, pill)
        -- (Just under the pill, not inside it, and 4 px thick.)
        xp:SetPoint("TOPLEFT", pill, "BOTTOMLEFT", 9, -2)
        xp:SetPoint("TOPRIGHT", pill, "BOTTOMRIGHT", -9, -2)
        xp:SetHeight(4)
        xp:SetStatusBarTexture("Interface/Buttons/WHITE8x8")
        xp:SetStatusBarColor(0.72, 0.62, 1.00, 0.95)
        local xpBack = xp:CreateTexture(nil, "BACKGROUND")
        xpBack:SetAllPoints()
        xpBack:SetColorTexture(0.05, 0.05, 0.06, 0.9) -- (a dark track: it sits over the world now)
        xp:Hide()
        local xpCur, xpMax
        function w.xp()
            xpCur, xpMax = nil, nil
            local f = _G.GetPetExperience
            if type(f) ~= "function" then
                if MinimalUIDB then MinimalUIDB.petxpdiag = "no GetPetExperience on this client" end
                return xp:Hide()
            end
            local ok, cur, max = pcall(f)
            if MinimalUIDB then
                MinimalUIDB.petxpdiag = "GetPetExperience ok=" .. tostring(ok) .. " cur=" .. (secret(cur) and "<hidden>" or tostring(cur))
                    .. " max=" .. (secret(max) and "<hidden>" or tostring(max))
            end
            if not ok or cur == nil or max == nil then return xp:Hide() end
            if not secret(max) and (type(max) ~= "number" or max <= 0) then return xp:Hide() end
            if not (pcall(xp.SetMinMaxValues, xp, 0, max) and pcall(xp.SetValue, xp, cur)) then return xp:Hide() end
            if not secret(cur) and not secret(max) then xpCur, xpMax = cur, max end
            xp:Show()
        end
        pill:SetScript("OnEnter", function(self)
            GameTooltip:SetOwner(self, "ANCHOR_TOP")
            if pcall(GameTooltip.SetUnit, GameTooltip, "pet") then
                if xpCur and xpMax then
                    GameTooltip:AddLine(string.format("Experience %d / %d (%d%%)", xpCur, xpMax, math.floor(xpCur / xpMax * 100 + 0.5)), 0.72, 0.62, 1.00)
                end
                GameTooltip:Show()
            end
        end)
        pill:SetScript("OnLeave", function() GameTooltip:Hide() end)
        w.pill = pill

        function w.refresh()
            local has = UnitExists("pet")
            if secret(has) then has = true end
            -- (0.1.706) The well is a protected frame: in a fight the game
            -- refuses to show or hide it (113 refusals in one session, each
            -- mood event asking). Left as it is then, and put right after.
            local want = w.on and has and true or false
            if InCombatLockdown() and w.IsProtected and w:IsProtected() then
                if w:IsShown() ~= want then w.showLater = true end
            else
                w.showLater = nil
                w:SetShown(want)
            end
            if not (w.on and has) then return end
            local l = UnitLevel("pet")
            if l == nil or secret(l) or (type(l) == "number" and l <= 0) then lvl:SetText("") else lvl:SetText(l) end
            -- The name may be a hidden value in combat: it goes straight to
            -- the font string.
            name:SetText((UnitName("pet")))
            local r, g, bl = T.border[1], T.border[2], T.border[3]
            local okc, pc = pcall(petColor)
            if okc and pc then r, g, bl = pc[1] * 0.85, pc[2] * 0.85, pc[3] * 0.85 end
            w.baseRing = w.baseRing or {}
            w.baseRing[1], w.baseRing[2], w.baseRing[3] = r, g, bl
            w.mood()
            pcall(w.xp)
        end

        local curves
        local pct = ns.PetMoodPct
        local function apply()
            for i = 1, 3 do ns.PetMoodWord(wordText[i], curves, i) end
            paintRing(pct(curves.r), pct(curves.g), pct(curves.b), 1)
        end
        local _, myClass = UnitClass("player")
        function w.mood()
            -- (0.1.728) Only a hunter's pet has a mood. A warlock's demon was
            -- given a word too (the game answers for it all the same): no
            -- word and its own colour for anything that is not a hunter's.
            if myClass ~= "HUNTER" then
                for i = 1, 3 do wordText[i]:SetTextColor(0, 0, 0, 0) end
                local c = w.baseRing
                if c then paintRing(c[1], c[2], c[3], 1) end
                return
            end
            -- The game's own answer first (plain: one word lit, the ring its colour).
            local h = ns.PetMoodNow()
            if h then
                for i = 1, 3 do
                    wordText[i]:SetTextColor(MOOD[i][2], MOOD[i][3], MOOD[i][4], i == h and 1 or 0)
                end
                paintRing(MOOD[h][2] * 0.8, MOOD[h][3] * 0.8, MOOD[h][4] * 0.8, 1)
                pulse:Show()
                return
            end
            curves = ns.PetMoodCurves()
            if curves and pcall(apply) then
                pulse:Show()
                return
            end
            -- Not a hunter pet (or no way to read it): no mood, the pet's own colour.
            for i = 1, 3 do wordText[i]:SetTextColor(0, 0, 0, 0) end
            local c = w.baseRing
            if c then paintRing(c[1], c[2], c[3], 1) end
        end
        -- /men moodfresh: the curves thrown away and made again, for when
        -- the word is still wrong (if this rights it, the client keeps what
        -- a curve gave and the curves are what needs renewing).
        ns.commands.moodfresh = function()
            moodCurves = nil
            w.mood()
            ns:Print("Pet mood: curves rebuilt.")
        end
        -- /men moodprobe: what the curves give and what the words end up at.
        ns.commands.moodprobe = function()
            local out = {}
            local function show(v)
                if issecretvalue and issecretvalue(v) then return "<secret>" end
                return tostring(v)
            end
            local c = ns.PetMoodCurves()
            out[#out + 1] = "curves " .. tostring(c and true or false) .. "  max " .. show(UnitPowerMax("pet", 27))
                .. "  cur " .. show(UnitPower("pet", 27))
            if c then
                for _, k in ipairs({ 1, 2, 3, "r", "g", "b" }) do
                    local ok, v = pcall(ns.PetMoodPct, c[k])
                    out[#out + 1] = "  pct(" .. k .. ") ok=" .. tostring(ok) .. " -> " .. show(v)
                    -- Plain evaluation of the curve itself at a few points.
                    local t = {}
                    for _, x in ipairs({ 0, 0.2, 0.5, 0.9, 1, 50, 100 }) do
                        local ok2, y = pcall(c[k].Evaluate, c[k], x)
                        t[#t + 1] = x .. "=" .. (ok2 and show(y) or "err")
                    end
                    out[#out + 1] = "    curve " .. table.concat(t, " ")
                end
                local okA, errA = pcall(apply)
                out[#out + 1] = "apply ok=" .. tostring(okA) .. " " .. tostring(errA)
            end
            for i = 1, 3 do
                local r, g, b, a = wordText[i]:GetTextColor()
                out[#out + 1] = string.format("word %d text=%s,%s,%s,%s visible=%s", i,
                    show(r), show(g), show(b), show(a), tostring(wordText[i]:IsVisible()))
            end
            out[#out + 1] = "pulse alpha=" .. show(pulse:GetAlpha())
            MinimalUIDB.moodprobe = out
            ns:Print("Pet mood recorded. /reload so it can be read.")
        end
        local ev = CreateFrame("Frame")
        for _, e in ipairs({ "PET_BAR_UPDATE", "PET_UI_UPDATE", "PLAYER_ENTERING_WORLD", "PLAYER_REGEN_ENABLED" }) do pcall(ev.RegisterEvent, ev, e) end
        pcall(ev.RegisterUnitEvent, ev, "UNIT_PET", "player")
        for _, e in ipairs({ "UNIT_LEVEL", "UNIT_NAME_UPDATE", "UNIT_HAPPINESS" }) do pcall(ev.RegisterUnitEvent, ev, e, "pet") end
        pcall(ev.RegisterUnitEvent, ev, "UNIT_POWER_UPDATE", "pet")
        pcall(ev.RegisterUnitEvent, ev, "UNIT_MAXPOWER", "pet")
        pcall(ev.RegisterEvent, ev, "UNIT_PET_EXPERIENCE")
        ev:SetScript("OnEvent", function(_, e, _, token)
            if e == "PLAYER_REGEN_ENABLED" and not w.showLater then return end
            if e == "UNIT_POWER_UPDATE" or e == "UNIT_MAXPOWER" then
                -- Any change of the pet's powers, at most twice a second. (It
                -- used to wait for one named "HAPPINESS", and a pet fed up to
                -- happy went on reading Unhappy until a reload: the name
                -- evidently doesn't arrive that way here.)
                local now = GetTime()
                if w:IsShown() and now - (w.moodAt or 0) > 0.5 then
                    w.moodAt = now
                    w.mood()
                end
                return
            end
            C_Timer.After(0, w.refresh)
        end)
        -- And every two seconds regardless, while the pet is out: the mood
        -- drifts down with no event at all on some clients, and reading it
        -- costs a handful of curve look-ups.
        C_Timer.NewTicker(2, function()
            if w:IsShown() then ns.Timed("pet mood", w.mood) end
        end)
        self.petWell = w
    end
    local wl = slot.well
    w:ClearAllPoints()
    w:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", wl.x, wl.y)
    w:SetSize(wl.w, wl.h)
    w.pill:ClearAllPoints()
    w.pill:SetPoint("CENTER", w, "BOTTOM", 0, 0)
    w.pill:SetWidth(math.max(120, wl.w)) -- as wide as the well, for long names
    w.pill.fitName()
    local step = s.size + s.gap
    for i, pl in ipairs(w.plates) do
        pl:ClearAllPoints()
        pl:SetPoint("TOPLEFT", UIParent, "BOTTOMLEFT", slot.x + ((i - 1) % 5) * step,
            slot.gridTop - math.floor((i - 1) / 5) * step)
        pl:SetSize(s.size, s.size)
        pl:SetShown(self.db.petGrid ~= false)
    end
    w.on = true
    w.refresh()
end

-- ── Character area ────────────────────────────────────────────────────────
-- The pet area's twin on the other side: a well holding your portrait (the
-- player frame's own avatar, placed there by UnitFrames.lua) and your buffs
-- and debuffs (Blizzard's frames, seated by Auras.lua), with a pill on its
-- bottom edge carrying your name, ringed in your class color.
function Bars:ApplyCharWell()
    local slot = self.charSlot
    local w = self.charWell
    if not slot then
        if w then w:Hide() end
        return
    end
    if not w then
        w = CreateFrame("Frame", "MinimalUI_CharWell", UIParent)
        w:SetFrameStrata("BACKGROUND")
        w:SetFrameLevel(2)
        local wring = ns.RoundedRect(w, -6, 0, 10, T.border[1], T.border[2], T.border[3], 1)
        local wfill = ns.RoundedRect(w, -5, 1, 9, 0.03, 0.03, 0.035, 0.95)
        if Bars.PlateBacking then Bars.PlateBacking(w, wring, wfill, 0.03, 0.03, 0.035, 0.95) end
        local pill = CreateFrame("Frame", nil, w)
        pill:SetHeight(14)
        pill:SetFrameLevel(w:GetFrameLevel() + 3)
        pill:EnableMouse(true)
        local paintRing = ns.RoundedRect(pill, -8, 0, 7, T.border[1], T.border[2], T.border[3], 1)
        ns.RoundedRect(pill, -7, 1, 6, 0.06, 0.06, 0.07, 0.97)
        local name = ns:CreateText(pill, 11)
        name:SetPoint("LEFT", 10, 0); name:SetPoint("RIGHT", -10, 0)
        name:SetJustifyH("CENTER")
        name:SetWordWrap(false)
        name:SetShadowOffset(1, -1)
        name:SetShadowColor(0, 0, 0, 0.8)
        pill:SetScript("OnEnter", function(self)
            GameTooltip:SetOwner(self, "ANCHOR_TOP")
            if pcall(GameTooltip.SetUnit, GameTooltip, "player") then GameTooltip:Show() end
        end)
        pill:SetScript("OnLeave", function() GameTooltip:Hide() end)
        w.pill = pill

        -- Level at the pill's left end, behind a divider (as on the pet's
        -- pill); it moved here from the health orb's pill.
        local lvl = ns:CreateText(pill, 10, T.textDim)
        -- (Its section is as wide as XP's at the other end.)
        lvl:SetPoint("CENTER", pill, "LEFT", 17, 0)
        lvl:SetShadowOffset(1, -1)
        lvl:SetShadowColor(0, 0, 0, 0.8)
        local ldiv = pill:CreateTexture(nil, "ARTWORK")
        ldiv:SetSize(1, 8)
        ldiv:SetPoint("LEFT", pill, "LEFT", 33, 0)
        ldiv:SetColorTexture(T.border[1], T.border[2], T.border[3], 1)
        local function refreshLevel(_, _, newLevel)
            local l = type(newLevel) == "number" and newLevel or UnitLevel("player")
            if l == nil or (issecretvalue and issecretvalue(l)) then lvl:SetText("") else lvl:SetText(l) end
        end
        local lev = CreateFrame("Frame")
        lev:RegisterEvent("PLAYER_LEVEL_UP")
        lev:RegisterEvent("PLAYER_ENTERING_WORLD")
        lev:SetScript("OnEvent", refreshLevel)
        refreshLevel()

        -- XP as a percentage at the pill's right end, behind a divider (the
        -- bar itself stays under the action bars). Blue while rested. Gone
        -- at max level, or when the client hides the numbers.
        local xp = ns:CreateText(pill, 10, T.textDim)
        xp:SetPoint("CENTER", pill, "RIGHT", -17, 0)
        xp:SetShadowOffset(1, -1)
        xp:SetShadowColor(0, 0, 0, 0.8)
        local xdiv = pill:CreateTexture(nil, "ARTWORK")
        xdiv:SetSize(1, 8)
        xdiv:SetPoint("RIGHT", pill, "RIGHT", -33, 0)
        xdiv:SetColorTexture(T.border[1], T.border[2], T.border[3], 1)
        local function refreshXP()
            local secret = issecretvalue or function() return false end
            local cur, max = UnitXP("player"), UnitXPMax("player")
            local capped = IsPlayerAtEffectiveMaxLevel and IsPlayerAtEffectiveMaxLevel()
            local show = type(cur) == "number" and type(max) == "number" and not secret(cur) and not secret(max)
                and max > 0 and not capped
            xp:SetShown(show and true or false)
            xdiv:SetShown(show and true or false)
            -- The name stays centered on the pill: the same room is kept
            -- clear on both sides.
            local inset = 36 -- the level's section on the left, XP's (or its mirror) on the right
            name:ClearAllPoints()
            name:SetPoint("LEFT", inset, 0); name:SetPoint("RIGHT", -inset, 0)
            if not show then return end
            xp:SetText(math.floor(cur / max * 100) .. "%")
            local rested = GetXPExhaustion and GetXPExhaustion()
            if type(rested) == "number" and not secret(rested) and rested > 0 then
                xp:SetTextColor(0.45, 0.65, 1.0)
            else
                xp:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
            end
        end
        local xev = CreateFrame("Frame")
        for _, e in ipairs({ "PLAYER_XP_UPDATE", "PLAYER_LEVEL_UP", "UPDATE_EXHAUSTION", "PLAYER_ENTERING_WORLD" }) do
            pcall(xev.RegisterEvent, xev, e)
        end
        xev:SetScript("OnEvent", function() C_Timer.After(0, refreshXP) end)
        w.refreshXP = refreshXP

        function w.refresh()
            -- First and second name (Character.lua knows where this client
            -- keeps the second one).
            local CM = ns.modules.Character
            local ok, full
            if CM and CM.FullName then ok, full = pcall(CM.FullName, "player") end
            if not ok or type(full) ~= "string" then full = (UnitName("player")) end
            name:SetText(full)
            local _, class = UnitClass("player")
            local c = class and (CUSTOM_CLASS_COLORS or RAID_CLASS_COLORS) and (CUSTOM_CLASS_COLORS or RAID_CLASS_COLORS)[class]
            if c then paintRing(c.r * 0.85, c.g * 0.85, c.b * 0.85, 1) end
        end
        local ev = CreateFrame("Frame")
        ev:RegisterEvent("PLAYER_ENTERING_WORLD")
        pcall(ev.RegisterUnitEvent, ev, "UNIT_NAME_UPDATE", "player")
        ev:SetScript("OnEvent", function() w.refresh() end)
        self.charWell = w
    end
    local wl = slot.well
    w:ClearAllPoints()
    w:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", wl.x, wl.y)
    w:SetSize(wl.w, wl.h)
    w.pill:ClearAllPoints()
    w.pill:SetPoint("CENTER", w, "BOTTOM", 0, 0)
    w.pill:SetWidth(math.max(120, wl.w)) -- as wide as the well, for long names
    w:Show()
    w.refresh()
    w.refreshXP()
end

ns.commands.petgrid = function()
    Bars.db.petGrid = Bars.db.petGrid == false
    Bars:ApplyPetWell()
    ns:Print("Empty pet action slots", Bars.db.petGrid and "shown" or "hidden")
end

-- ── Micro menu glyphs ─────────────────────────────────────────────────────
-- Our own icons for the micro menu buttons, in the dim text color,
-- brightening on hover. They are vector drawings rendered to small textures
-- (Media/micro_<name>.tga, made by dist/icons.py: edit the shapes there and
-- re-run it). Drawing them in game from lines and circles was tried first
-- and looked rough at this size: no smoothing, and corners that didn't
-- quite meet.
-- A button is matched by a word in its name or its tooltip title; a button
-- nobody matches keeps Blizzard's (greyed) art. The buttons underneath are
-- untouched: clicks, tooltips and key bindings are theirs.
local MICRO_GLYPHS = {
    { "character", "character" }, { "profession", "profession" },
    { "spell", "spell" }, { "talent", "talent" },
    { "achievement", "achievement" }, { "legacy", "legacy" },
    { "quest", "quest" }, { "guild", "guild" },
    { "lfd", "group" }, { "lfg", "group" }, { "group", "group" },
    { "collection", "collection" },
    { "ej", "journal" }, { "journal", "journal" }, { "adventure", "journal" },
    { "store", "store" }, { "shop", "store" },
    { "mainmenu", "mainmenu" }, { "help", "help" },
}
local MICRO_MEDIA = "Interface/AddOns/Meniscus/Media/micro_"

local function microGlyph(btn)
    if btn.__muiGlyph ~= nil then return btn.__muiGlyph end
    -- Matched on the button's name and, failing that, on its tooltip title
    -- (a button can be named for one thing and labelled another).
    local name = (btn.GetName and btn:GetName() or ""):lower()
    local tip = rawget(btn, "tooltipText")
    if type(tip) == "string" then name = name .. " " .. tip:lower() end
    local file
    for _, g in ipairs(MICRO_GLYPHS) do
        if name:find(g[1], 1, true) then file = g[2] break end
    end
    if not file then btn.__muiGlyph = false return false end
    local w, h = btn:GetWidth(), btn:GetHeight()
    -- Sized from the button's width, which is also how far apart the
    -- buttons sit: the drawings fill the middle two thirds of their texture,
    -- so each icon covers about half its button's width and the gap to the
    -- next one is about as wide as the icon.
    local S = w * 0.82
    local f = CreateFrame("Frame", nil, btn)
    f:SetSize(S, S)
    f:SetPoint("CENTER", btn, "CENTER", 0, 0)
    f:SetFrameLevel(btn:GetFrameLevel() + 2)
    local tex = f:CreateTexture(nil, "ARTWORK")
    tex:SetAllPoints()
    tex:SetTexture(MICRO_MEDIA .. file .. ".tga")
    local function tint(c) tex:SetVertexColor(c[1], c[2], c[3], 1) end
    tint(T.textDim)
    btn:HookScript("OnEnter", function() tint(T.text) end)
    btn:HookScript("OnLeave", function() tint(T.textDim) end)
    -- Blizzard's art on this button goes (and stays gone: it is re-shown
    -- on every state change).
    for _, reg in ipairs({ btn:GetRegions() }) do
        if reg:IsObjectType("Texture") and not reg.__muiGone then
            reg.__muiGone = true
            reg:SetAlpha(0)
            hooksecurefunc(reg, "SetAlpha", function(self, a) if a ~= 0 then self:SetAlpha(0) end end)
        end
    end
    btn.__muiGlyph = f
    return f
end

-- ── Console plate ─────────────────────────────────────────────────────────
-- One card behind the whole bottom row, in the windows' own language (dark
-- fill, hairline rounded border), from the screen's bottom edge to just
-- above the main bar; the orbs and the minimap dome rise out of its top
-- edge. With wings on it runs the full width of the screen, and the chat
-- window (left) and the damage meter (right) are seated in it, each in a
-- slightly darker inset well.
-- It is placed from measured positions (not anchored to the secure bars),
-- so it never runs into combat restrictions; it follows the layout on the
-- next arrange / reload, not while an orb is being dragged.
--
-- Seated frames are Blizzard's (Edit Mode's): they are not reparented, only
-- re-anchored and re-sized, and put back whenever Blizzard's own layout
-- moves them (hooks on SetPoint / SetSize), as with the minimap dome and the
-- buff frames.
local PLATE_PAD, EDGE, WELL_PAD = 14, 8, 10
local seats, hooked, seating = {}, {}, false
local function reseat(f)
    local s = seats[f]
    if not s or seating then return end
    seating = true
    pcall(function()
        f:ClearAllPoints()
        if s.rel then
            if s.scale then f:SetScale(s.scale) end
            -- (ox / oy are in the frame's own units, as SetPoint expects.)
            f:SetPoint("CENTER", s.rel, "CENTER", s.ox or 0, s.oy or 0)
        else
            f:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", s.x, s.y)
            if s.w and s.h then f:SetSize(s.w, s.h) elseif s.w then f:SetWidth(s.w) end
        end
    end)
    seating = false
end
-- Centered on one of our own frames, at a scale of our choosing.
local function seatOn(f, rel, scale)
    if not f then return end
    seats[f] = { rel = rel, scale = scale }
    if not hooked[f] then
        hooked[f] = true
        hooksecurefunc(f, "SetPoint", function(self) if not seating then reseat(self) end end)
    end
    reseat(f)
end
local function seat(f, x, y, w, h)
    if not f then return end
    seats[f] = { x = x, y = y, w = w, h = h }
    if not hooked[f] then
        hooked[f] = true
        hooksecurefunc(f, "SetPoint", function(self) if not seating then reseat(self) end end)
        if w then
            hooksecurefunc(f, "SetSize", function(self) if not seating then reseat(self) end end)
        end
    end
    reseat(f)
end

-- The console's geometry, worked out from the settings (not measured, so it
-- is available before anything has been laid out): the vertical range
-- inside the plate, and the two free slots between the chat / meter panels
-- and the side bars. nil unless the split bar, the plate and its wings are
-- all on.
--   left slot:  buffs over debuffs (Auras.lua)
--   right slot: the pet (its orbs / frame and its action bar)
function Bars:Slots()
    local db, gap = self.db, self.split
    if not (db and gap and db.plate and db.wings) then return nil end
    local O = ns.modules.Orbs
    local od = (O and O.db) or (ns.db and ns.db.modules and ns.db.modules.Orbs) or {}
    local m, s = db.main, db.small
    local sw = UIParent:GetWidth()
    local cx = sw / 2 + m.x
    local blockW = 3 * m.size + 2 * m.gap
    local mainW, mainH = 2 * blockW + gap, 2 * m.size + m.gap
    local sideW = s.cols * s.size + (s.cols - 1) * s.gap
    -- From the center out to a side bar's outer edge.
    local reach = mainW / 2 + 14 + (od.size or 120) + s.margin + sideW
    local pl, pr = EDGE, sw - EDGE
    local bottom, ptop = 2, m.y + mainH + 12
    local fill = math.max(0.25, math.min(1, db.wingFill or 0.5))
    local lx0, lxFull = pl + WELL_PAD, cx - reach - PLATE_PAD - WELL_PAD
    local rxFull, rx1 = cx + reach + PLATE_PAD + WELL_PAD, pr - WELL_PAD
    return {
        y0 = bottom + 8, y1 = ptop - 8,
        left = { x0 = lx0 + (lxFull - lx0) * fill + WELL_PAD, x1 = lxFull },
        right = { x0 = rxFull, x1 = rx1 - (rx1 - rxFull) * fill - WELL_PAD },
    }
end

-- How see-through the console is (db.plateAlpha: 1 = as designed, 0 = no
-- backing at all). The plate, the wells seated in it and the character
-- panel all follow it: each keeps its own darkness, scaled, and their
-- hairline borders thin out with them (gone entirely at 0). Their contents
-- (chat, buttons, the map) are not faded: only the dark backing is.
local backs = {} -- { ring = paint, fill = paint, r, g, b, a }
local function backing(frame, ringPaint, fillPaint, r, g, b, a)
    backs[#backs + 1] = { ring = ringPaint, fill = fillPaint, r = r, g = g, b = b, a = a }
    return frame
end
Bars.PlateBacking = function(...) backing(...); Bars:ApplyPlateAlpha() end
function Bars:ApplyPlateAlpha()
    local k = self.db and self.db.plateAlpha
    if type(k) ~= "number" then k = 1 end
    for _, e in ipairs(backs) do
        e.fill(e.r, e.g, e.b, e.a * k)
        e.ring(T.border[1], T.border[2], T.border[3], k <= 0 and 0 or (0.35 + 0.65 * k))
    end
end

local function well(plate, key)
    local wl = plate[key]
    if not wl then
        wl = CreateFrame("Frame", nil, plate)
        -- (Two above the plate, not one: the in-combat line on the plate's
        -- top edge is at one, and runs behind these panels, not across them.)
        wl:SetFrameLevel(plate:GetFrameLevel() + 2)
        local ring = ns.RoundedRect(wl, -6, 0, 10, T.border[1], T.border[2], T.border[3], 1)
        local fill = ns.RoundedRect(wl, -5, 1, 9, 0.03, 0.03, 0.035, 0.95)
        backing(wl, ring, fill, 0.03, 0.03, 0.035, 0.95)
        plate[key] = wl
        Bars:ApplyPlateAlpha()
    end
    return wl
end

-- What the damage meter is on this client (MinimalUIDB.dmseat), for
-- fitting it to its well properly.
local function probeMeter(root, wantW, wantH)
    if not MinimalUIDB then return end
    local out = {}
    local function line(tag, f, depth)
        local ok, s = pcall(function()
            local p, rel, rp, x, y = f:GetPoint(1)
            return string.rep("  ", depth) .. tag .. " [" .. f:GetObjectType() .. "] " .. tostring(f:GetName() or "?")
                .. (f:IsShown() and "" or " hidden")
                .. string.format(" %.0fx%.0f", f:GetWidth(), f:GetHeight())
                .. " @" .. tostring(p) .. ">" .. tostring(rel and (rel.GetName and rel:GetName() or "?")) .. " " .. tostring(rp)
                .. string.format(" %.0f,%.0f", x or 0, y or 0)
                .. " scale=" .. string.format("%.2f", f:GetScale())
                .. " resizable=" .. tostring(f.IsResizable and f:IsResizable())
        end)
        out[#out + 1] = ok and s or (tag .. " error: " .. tostring(s))
    end
    out[1] = string.format("wanted %.0fx%.0f", wantW, wantH)
    line("DamageMeter", root, 0)
    local names = {}
    for k, v in pairs(root) do if type(k) == "string" and type(v) == "table" then names[v] = k end end
    for _, c in ipairs({ root:GetChildren() }) do
        line(names[c] or "#", c, 1)
        local n = 0
        for _, g in ipairs({ c:GetChildren() }) do
            n = n + 1
            if n <= 6 then line("#", g, 2) end
        end
    end
    MinimalUIDB.dmseat = out
end

function Bars:ApplyPlate()
    -- (The bag pill is a secure button: nothing here runs in combat; the
    -- next arrange after the fight catches up.)
    if InCombatLockdown() then self.pending = true return end
    local p = self.plate
    if not (self.db and self.db.plate) then
        if p then p:Hide() end
        return
    end
    local l, r, m = self.block2, self.block3, self.main
    local left, right, top = l and l:GetLeft(), r and r:GetRight(), m and m:GetTop()
    if not (left and right and top) then
        -- Layout not resolved yet (first frame after login).
        if not self.plateRetry then
            self.plateRetry = true
            C_Timer.After(0.5, function() Bars.plateRetry = false; Bars:ApplyPlate() end)
        end
        return
    end
    if not p then
        p = CreateFrame("Frame", "MinimalUI_Console", UIParent)
        p:SetFrameStrata("BACKGROUND")
        p:SetFrameLevel(0)
        p:EnableMouse(false)
        local pring = ns.RoundedRect(p, -8, 0, 16, T.border[1], T.border[2], T.border[3], 1)
        local pfill = ns.RoundedRect(p, -7, 1, 15, 0.05, 0.05, 0.06, 0.90)
        backing(p, pring, pfill, 0.05, 0.05, 0.06, 0.90)
        Bars:ApplyPlateAlpha()
        -- (The header bands' noise grain was tried on the plate and dropped.)
        self.plate = p
        -- In combat: the plate's top edge warms to a soft red, and goes
        -- back when you are out of it (the moment you can eat, mount or
        -- hide again). A line laid on the edge, fading to nothing toward
        -- both ends; it breathes very slightly so it isn't mistaken for
        -- part of the border. (db.combatEdge.)
        local ce = CreateFrame("Frame", nil, p)
        ce:SetFrameLevel(p:GetFrameLevel() + 1)
        ce:SetPoint("TOPLEFT", p, "TOPLEFT", 22, 0)
        ce:SetPoint("TOPRIGHT", p, "TOPRIGHT", -22, 0)
        ce:SetHeight(3)
        ce:SetAlpha(0)
        -- Three lines: the red one on the edge, and its two coloured ghosts
        -- (a warm one above, a cool one below, as on a critical hit's
        -- number), which part from it and come back on a slow beat. When
        -- combat starts they are thrown wide once and settle.
        local function layer(cr, cg, cb, h, add)
            local f = CreateFrame("Frame", nil, ce)
            -- (At the line's own level: a child would otherwise sit one
            -- higher, level with the wing panels, and draw across them.)
            f:SetFrameLevel(ce:GetFrameLevel())
            f:SetHeight(h)
            f:SetPoint("LEFT", ce, "LEFT", 0, 0)
            f:SetPoint("RIGHT", ce, "RIGHT", 0, 0)
            local function seg(a0, a1)
                local t = f:CreateTexture(nil, "OVERLAY")
                t:SetColorTexture(1, 1, 1, 1)
                if add then t:SetBlendMode("ADD") end
                if not (CreateColor and pcall(t.SetGradient, t, "HORIZONTAL", CreateColor(cr, cg, cb, a0), CreateColor(cr, cg, cb, a1))) then
                    t:SetColorTexture(cr, cg, cb, math.max(a0, a1))
                end
                return t
            end
            local l, m, r = seg(0, 1), seg(1, 1), seg(1, 0)
            l:SetPoint("TOPLEFT"); l:SetPoint("BOTTOMLEFT"); l:SetWidth(160)
            r:SetPoint("TOPRIGHT"); r:SetPoint("BOTTOMRIGHT"); r:SetWidth(160)
            m:SetPoint("TOPLEFT", l, "TOPRIGHT"); m:SetPoint("BOTTOMRIGHT", r, "BOTTOMLEFT")
            return f
        end
        local warm = layer(1.00, 0.28, 0.52, 2, true)
        local cool = layer(0.32, 0.60, 1.00, 2, true)
        local main = layer(0.96, 0.32, 0.26, 3, false)
        local function place(f, y)
            f:ClearAllPoints()
            f:SetPoint("LEFT", ce, "LEFT", 0, y)
            f:SetPoint("RIGHT", ce, "RIGHT", 0, y)
        end
        local want, cur, t0, burst = 0, 0, 0, 0
        ce:SetScript("OnUpdate", function(self, dt)
            t0 = t0 + dt
            -- In over a third of a second, out over a full one.
            local step = dt / (want > cur and 0.35 or 1.0)
            if cur < want then cur = math.min(want, cur + step) elseif cur > want then cur = math.max(want, cur - step) end
            if cur <= 0 and want <= 0 then self:SetAlpha(0); self:Hide(); return end
            if burst > 0 then burst = math.max(0, burst - dt / 0.7) end
            -- After the opening burst it settles: the ghosts rest a pixel or
            -- two off the line, faint, on a slow swell (once in four
            -- seconds). The loud part is the start only.
            local beat = 0.5 + 0.5 * math.sin(t0 * 1.6)
            self:SetAlpha(cur)
            main:SetAlpha(0.86 + 0.08 * beat)
            local apart = 1.0 + 1.0 * beat + 11 * burst * burst
            place(warm, apart)
            place(cool, -apart)
            local ga = 0.16 + 0.12 * beat + 0.75 * burst
            warm:SetAlpha(ga > 1 and 1 or ga)
            cool:SetAlpha(ga > 1 and 1 or ga)
        end)
        ce.Burst = function() burst = 1 end
        p.combatEdge = ce
        ce:Hide()
        local cev = CreateFrame("Frame")
        for _, e in ipairs({ "PLAYER_REGEN_DISABLED", "PLAYER_REGEN_ENABLED", "PLAYER_ENTERING_WORLD" }) do cev:RegisterEvent(e) end
        local function look(event)
            local on = false
            if Bars.db and Bars.db.combatEdge ~= false then
                if event == "PLAYER_REGEN_DISABLED" then on = true
                elseif event == "PLAYER_REGEN_ENABLED" then on = false
                else
                    local okC, c = pcall(UnitAffectingCombat, "player")
                    on = okC and not (issecretvalue and issecretvalue(c)) and c and true or false
                end
            end
            if on and want == 0 and event == "PLAYER_REGEN_DISABLED" then ce.Burst() end
            want = on and 1 or 0
            if on or cur > 0 then ce:Show() end
        end
        cev:SetScript("OnEvent", function(_, e) look(e) end)
        Bars.CombatEdge = look
        look()
    end
    local bottom, ptop = 2, top + 12
    local wings = self.db.wings
    local pl, pr = left - PLATE_PAD, right + PLATE_PAD
    if wings then pl, pr = EDGE, UIParent:GetWidth() - EDGE end
    p:ClearAllPoints()
    p:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", pl, bottom)
    p:SetSize(pr - pl, ptop - bottom)
    p:Show()

    -- Wings: a rounded panel at each end of the plate, taller than the plate
    -- so it rises out of its top edge the way the orbs do. Chat sits in the
    -- left one, the damage meter in the right one, and each has a pill on
    -- its bottom edge: the micro menu (left) and the bags (right).
    local WING_H, PILL_H = 210, 22
    local wy = bottom + 12 -- room for the pill's lower half above the screen edge
    local lx0, lx1 = pl + WELL_PAD, left - PLATE_PAD - WELL_PAD
    local rx0, rx1 = right + PLATE_PAD + WELL_PAD, pr - WELL_PAD
    -- The panels take only part of their wing, hugging the screen edges.
    local fill = math.max(0.25, math.min(1, self.db.wingFill or 0.5))
    lx1 = lx0 + (lx1 - lx0) * fill
    rx0 = rx1 - (rx1 - rx0) * fill
    local chatOK = wings and (lx1 - lx0) >= 140 and _G.ChatFrame1
    local meterOK = wings and (rx1 - rx0) >= 120 and _G.DamageMeter
    ns.consoleMenus = (chatOK or meterOK) and true or false -- Declutter.lua stops fading them
    if p.chatWell then p.chatWell:SetShown(chatOK and true or false) end
    if p.meterWell then p.meterWell:SetShown(meterOK and true or false) end
    -- The in-combat line keeps to the open stretch between the wing panels:
    -- it has faded to nothing a little short of each one.
    if p.combatEdge then
        local from = (chatOK and lx1 or pl) + (chatOK and 10 or 22)
        local to = (meterOK and rx0 or pr) - (meterOK and 10 or 22)
        p.combatEdge:ClearAllPoints()
        p.combatEdge:SetPoint("TOPLEFT", p, "TOPLEFT", from - pl, 0)
        p.combatEdge:SetPoint("TOPRIGHT", p, "TOPRIGHT", -(pr - to), 0)
    end

    local function pillOn(wl, key)
        local pill = wl[key]
        if not pill then
            pill = CreateFrame("Frame", nil, wl)
            pill:SetFrameLevel(wl:GetFrameLevel() + 2)
            pill.paintRing = ns.RoundedRect(pill, -8, 0, PILL_H / 2, T.border[1], T.border[2], T.border[3], 1)
            ns.RoundedRect(pill, -7, 1, PILL_H / 2 - 1, 0.06, 0.06, 0.07, 0.97)
            wl[key] = pill
        end
        pill:ClearAllPoints()
        pill:SetPoint("CENTER", wl, "BOTTOM", 0, 0)
        pill:SetSize(math.max(100, wl:GetWidth() - 28), PILL_H)
        return pill
    end

    if chatOK then
        local wl = well(p, "chatWell")
        wl:ClearAllPoints()
        wl:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", lx0, wy)
        wl:SetSize(lx1 - lx0, WING_H)
        wl:Show()
        -- From the bottom up: the pill's upper half, the edit box strip, the
        -- messages, then the tabs, which Blizzard hangs on top of the
        -- message area (so they end up just inside the wing's top edge).
        local EB, TABS = 28, 24
        local base = wy + PILL_H / 2 + 2
        local cf = _G.ChatFrame1
        pcall(cf.SetClampRectInsets, cf, 0, 0, 0, 0)
        pcall(cf.SetClampedToScreen, cf, false)
        seat(cf, lx0 + 8, base + EB + 2, (lx1 - lx0) - 16, (wy + WING_H - 8 - TABS) - (base + EB + 2))
        for i = 1, (NUM_CHAT_WINDOWS or 10) do
            local eb = _G["ChatFrame" .. i .. "EditBox"]
            if eb then seat(eb, lx0, base - 2, lx1 - lx0) end
        end
        -- (A whisper's own window is made later, with a number above
        -- these: Chat.lua seats its edit box through this as it appears.)
        ns.SeatChatEdit = function(eb) seat(eb, lx0, base - 2, lx1 - lx0) end
        -- The wing is the chat's background now: Blizzard's own (which also
        -- shades a strip beside the window on hover) is switched off.
        local CHm = ns.modules.Chat
        if CHm and CHm.Seated then pcall(CHm.Seated, CHm) end

        -- Micro menu: Blizzard's own buttons, scaled to the pill and held on
        -- it, in grey (their art is recolored, not replaced).
        local pill = pillOn(wl, "menuPill")
        local mm = _G.MicroMenu
        if mm then
            pcall(function()
                -- Measured from the buttons themselves: the menu frame's own
                -- box is larger than what they cover and not centered on
                -- them, which left the row small and low in the pill.
                local l, r2, tp, bt
                local es = mm:GetEffectiveScale()
                for _, btn in ipairs({ mm:GetChildren() }) do
                    if btn:IsShown() and btn:GetLeft() then
                        local k = btn:GetEffectiveScale() / es
                        local bl, br, btp, bb = btn:GetLeft() * k, btn:GetRight() * k, btn:GetTop() * k, btn:GetBottom() * k
                        l = l and math.min(l, bl) or bl
                        r2 = r2 and math.max(r2, br) or br
                        tp = tp and math.max(tp, btp) or btp
                        bt = bt and math.min(bt, bb) or bb
                    end
                    local okg, glyph = pcall(microGlyph, btn)
                    if MinimalUIDB then
                        MinimalUIDB.microprobe = MinimalUIDB.microprobe or {}
                        MinimalUIDB.microprobe[tostring(btn.GetName and btn:GetName() or "?")] =
                            (okg and glyph) and "drawn" or ("stock (" .. tostring(not okg and glyph or "no match") .. ")")
                    end
                    if not (okg and glyph) then
                        -- No glyph of ours for this one: Blizzard's art, greyed.
                        for _, reg in ipairs({ btn:GetRegions() }) do
                            if reg:IsObjectType("Texture") then
                                pcall(reg.SetDesaturated, reg, true)
                                pcall(reg.SetVertexColor, reg, 1, 1, 1, 1)
                            end
                        end
                    end
                    -- The dark tile behind each icon: the pill is the tile.
                    for _, key in ipairs({ "Background", "PushedBackground" }) do
                        local tile = btn[key]
                        if tile and tile.SetAlpha and not tile.__muiGone then
                            tile.__muiGone = true
                            tile:SetAlpha(0)
                            hooksecurefunc(tile, "SetAlpha", function(self, a) if a ~= 0 then self:SetAlpha(0) end end)
                        end
                    end
                end
                for _, holder in ipairs({ mm, _G.MicroMenuContainer }) do
                    if holder then
                        for _, reg in ipairs({ holder:GetRegions() }) do pcall(reg.SetAlpha, reg, 0) end
                    end
                end
                if l and (r2 - l) > 0 and (tp - bt) > 0 then
                    local cur = mm:GetScale()
                    local parentScale = es / cur
                    -- Sized to sit inside the pill's height (their art fills
                    -- its box), and never wider than the pill.
                    -- (With their tiles hidden the glyphs are smaller than the
                    -- buttons, so the buttons may stand a little past the pill.)
                    local k = math.min((pill:GetWidth() - 14) / (r2 - l), (PILL_H + 5) / (tp - bt))
                    -- Where the buttons' center is relative to the menu's.
                    local mcx, mcy = (mm:GetLeft() + mm:GetRight()) / 2, (mm:GetTop() + mm:GetBottom()) / 2
                    local ox, oy = (l + r2) / 2 - mcx, (tp + bt) / 2 - mcy
                    local _ = parentScale
                    seats[mm] = { rel = pill, scale = k, ox = -ox, oy = -oy }
                    if not hooked[mm] then
                        hooked[mm] = true
                        hooksecurefunc(mm, "SetPoint", function(self) if not seating then reseat(self) end end)
                    end
                    reseat(mm)
                end
            end)
        end
    end

    if meterOK then
        local wl = well(p, "meterWell")
        wl:ClearAllPoints()
        wl:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", rx0, wy)
        wl:SetSize(rx1 - rx0, WING_H)
        wl:Show()
        -- The meter fills the wing above the pill. Its own card is switched
        -- off while it is seated (ns.dmNoCard, Skins.lua): the wing is its
        -- frame.
        local dm = _G.DamageMeter
        local base = wy + PILL_H / 2 + 4
        local w, h = (rx1 - rx0) - 12, (wy + WING_H - 6) - base
        -- The wing is a context panel (Tracker.lua): a tab strip on top, and
        -- under it either the meter or our objectives list.
        local TRK = ns.modules.Tracker
        local tabs = (TRK and TRK.Console and TRK.db) and 24 or 0
        seat(dm, rx0 + 6, base, w, h - tabs)
        if tabs > 0 then pcall(TRK.Console, TRK, rx0 + 6, base, w, h) end

        -- Bags: free / total slots; a click opens our bags (through the
        -- secure toggle, so it works in combat). Blizzard's bag bar is moved
        -- off screen while this is on.
        local pill = pillOn(wl, "bagPill")
        local btn = pill.btn
        if not btn then
            btn = CreateFrame("Button", "MinimalUI_BagPill", pill, "SecureActionButtonTemplate")
            btn:SetAllPoints(pill)
            btn:SetAttribute("type", "click")
            btn:SetAttribute("clickbutton", _G.MinimalUIBagsToggle)
            btn:RegisterForClicks("AnyDown", "AnyUp")
            local label = ns:CreateText(btn, 10, T.textDim)
            label:SetPoint("LEFT", 12, 0)
            label:SetText("Bags")
            local count = ns:CreateText(btn, 11)
            count:SetPoint("LEFT", label, "RIGHT", 8, 0)
            -- Your money on the right: gold / silver / copper, zero parts
            -- left out, the letters in their coin colors.
            local coins = ns:CreateText(btn, 11)
            coins:SetPoint("RIGHT", -12, 0)
            for _, fs in ipairs({ label, count, coins }) do
                fs:SetShadowOffset(1, -1); fs:SetShadowColor(0, 0, 0, 0.8)
            end
            local function refreshMoney()
                local m = GetMoney and GetMoney() or 0
                if type(m) ~= "number" or (issecretvalue and issecretvalue(m)) then coins:SetText("") return end
                coins:SetText(ns.Money(m) or "") -- (the coin discs, as everywhere: Theme.lua)
            end
            local mev = CreateFrame("Frame")
            mev:RegisterEvent("PLAYER_MONEY")
            mev:RegisterEvent("PLAYER_ENTERING_WORLD")
            mev:SetScript("OnEvent", refreshMoney)
            refreshMoney()
            local function refresh()
                local free, total = 0, 0
                local CC = C_Container
                if CC and CC.GetContainerNumSlots then
                    for bag = 0, (NUM_BAG_SLOTS or 4) do
                        local n = CC.GetContainerNumSlots(bag) or 0
                        total = total + n
                        if n > 0 then free = free + (CC.GetContainerNumFreeSlots(bag) or 0) end
                    end
                end
                count:SetText(free .. " / " .. total)
                if total > 0 and free == 0 then count:SetTextColor(0.90, 0.35, 0.30)
                elseif total > 0 and free <= 3 then count:SetTextColor(0.92, 0.76, 0.32)
                else count:SetTextColor(T.text[1], T.text[2], T.text[3]) end
            end
            local ev = CreateFrame("Frame")
            ev:RegisterEvent("BAG_UPDATE_DELAYED")
            ev:RegisterEvent("PLAYER_ENTERING_WORLD")
            ev:SetScript("OnEvent", refresh)
            refresh()
            btn:SetScript("OnEnter", function() pill.paintRing(0.42, 0.42, 0.47, 1) end)
            btn:SetScript("OnLeave", function() pill.paintRing(T.border[1], T.border[2], T.border[3], 1) end)
            pill.btn = btn
        end
        if _G.BagsBar then
            pcall(_G.BagsBar.SetClampedToScreen, _G.BagsBar, false)
            seat(_G.BagsBar, -3000, -3000)
        end
    end

    if not self.trackerProbed then
        self.trackerProbed = true
        C_Timer.After(4, function() pcall(Bars.ProbeTracker, Bars) end)
    end
end

-- What the quest tracker is on this client (MinimalUIDB.trackerprobe), for
-- seating it in the right wing as an "Objectives" tab.
function Bars:ProbeTracker()
    if not MinimalUIDB then return end
    local out = {}
    local tr = _G.ObjectiveTrackerFrame
    if not tr then MinimalUIDB.trackerprobe = { "ObjectiveTrackerFrame missing" } return end
    local function line(tag, f, depth)
        local ok, s = pcall(function()
            local p, rel, rp, x, y = f:GetPoint(1)
            local prot = f.IsProtected and select(1, f:IsProtected())
            return string.rep("  ", depth) .. tag .. " [" .. f:GetObjectType() .. "] " .. tostring(f:GetName() or "?")
                .. (f:IsShown() and "" or " hidden")
                .. string.format(" %.0fx%.0f", f:GetWidth(), f:GetHeight())
                .. " @" .. tostring(p) .. ">" .. tostring(rel and (rel.GetName and rel:GetName() or "?")) .. " " .. tostring(rp)
                .. string.format(" %.0f,%.0f", x or 0, y or 0)
                .. " scale=" .. string.format("%.2f", f:GetScale())
                .. " strata=" .. tostring(f:GetFrameStrata())
                .. " protected=" .. tostring(prot) .. " points=" .. tostring(f:GetNumPoints())
        end)
        out[#out + 1] = ok and s or (tag .. " error: " .. tostring(s))
    end
    line("ObjectiveTrackerFrame", tr, 0)
    local keys = {}
    for k, v in pairs(tr) do
        local t = type(v)
        if type(k) == "string" and (t == "number" or t == "boolean" or t == "string") then
            keys[#keys + 1] = k .. "=" .. tostring(v)
        end
    end
    table.sort(keys)
    out[#out + 1] = "fields: " .. table.concat(keys, ", ")
    local names = {}
    for k, v in pairs(tr) do if type(k) == "string" and type(v) == "table" then names[v] = k end end
    for _, c in ipairs({ tr:GetChildren() }) do
        line(names[c] or "#", c, 1)
        local n = 0
        for _, g in ipairs({ c:GetChildren() }) do
            n = n + 1
            if n <= 5 then line("#", g, 2) end
        end
    end
    local methods = {}
    for _, mname in ipairs({ "SetHeight", "UpdateHeight", "Update", "SetCollapsed", "GetAvailableHeight", "UpdateSystem" }) do
        methods[#methods + 1] = mname .. "=" .. tostring(type(tr[mname]) == "function")
    end
    out[#out + 1] = "methods: " .. table.concat(methods, ", ")
    out[#out + 1] = string.format("screen %.0fx%.0f", UIParent:GetWidth(), UIParent:GetHeight())
    MinimalUIDB.trackerprobe = out
end

ns.commands.console = function(rest)
    if rest and rest:find("wings") then
        Bars.db.wings = not Bars.db.wings
        Bars:ApplyPlate()
        if Bars.db.wings then
            ns:Print("Console wings on: chat and damage meter seated in the plate.")
        else
            ns.needsReload = true
            ns:Print("Console wings off: /reload to hand chat and the damage meter back to Edit Mode.")
        end
        return
    end
    Bars.db.plate = not Bars.db.plate
    Bars:ApplyPlate()
    ns:Print("Bottom console plate", Bars.db.plate and "on" or "off")
end

-- Pet buttons: no keybind text (ctrl-1… cluttered the small tiles) and
-- Blizzard's autocast corner brackets/shine replaced by the button's own ring
-- turning accent blue while autocast is on. Alpha only (secure buttons).
local function fadeKeep(obj)
    if not obj or not obj.SetAlpha or obj.__muiFaded then return end
    obj.__muiFaded = true
    obj:SetAlpha(0)
    hooksecurefunc(obj, "SetAlpha", function(self, a) if a ~= 0 then self:SetAlpha(0) end end)
end

function Bars:SkinPetButton(pb, i)
    if not pb.__muiPet then
        pb.__muiPet = true
        local name = pb:GetName()
        fadeKeep(pb.HotKey)
        for _, k in ipairs({ "AutoCastable", "AutoCastShine", "AutoCastOverlay", "SpellHighlightTexture" }) do
            fadeKeep(pb[k])
        end
        fadeKeep(_G[name .. "AutoCastable"])
        fadeKeep(_G[name .. "Shine"])
        fadeKeep(_G[name .. "AutoCast"])
    end
    pb.__muiPetIndex = i
end

function Bars:UpdatePetAutocast()
    if not GetPetActionInfo then return end
    for i = 1, (NUM_PET_ACTION_SLOTS or 10) do
        local pb = _G["PetActionButton" .. i]
        if pb and pb.__muiRing then
            local ok, _, _, _, _, allowed, enabled = pcall(GetPetActionInfo, i)
            if ok and enabled and not (issecretvalue and issecretvalue(enabled)) then
                pb.__muiRing:SetColorTexture(unpack(T.accent))
            else
                pb.__muiRing:SetColorTexture(unpack(T.border))
            end
        end
    end
end

function Bars:OnInit(db)
    self.db = db
    -- Seated in a wing, the damage meter doesn't draw its own card. Decided
    -- before its first styling pass (Skins.lua).
    ns.dmNoCard = (db.plate and db.wings) and true or false
    self:Arrange()
    local pev = CreateFrame("Frame")
    for _, e in ipairs({ "PET_BAR_UPDATE", "UNIT_PET", "PET_UI_UPDATE", "PLAYER_ENTERING_WORLD",
                         "PET_BAR_UPDATE_USABLE", "PLAYER_CONTROL_GAINED" }) do
        pcall(pev.RegisterEvent, pev, e)
    end
    pev:SetScript("OnEvent", function()
        C_Timer.After(0, function() Bars:UpdatePetAutocast() end)
    end)

    for _, bar in ipairs({ MainActionBar, MultiBarBottomLeft, MultiBarBottomRight, StanceBar, PetActionBar }) do
        if bar and bar.UpdateGridLayout then
            hooksecurefunc(bar, "UpdateGridLayout", function() Bars:Arrange() end)
        end
    end

    local ev = CreateFrame("Frame")
    ev:RegisterEvent("PLAYER_REGEN_ENABLED")
    ev:RegisterEvent("PLAYER_ENTERING_WORLD")
    -- (After a fight, only if a layout was put off by it: it ran every
    -- time, 3.3 ms and 119 KB of garbage per fight.)
    ev:SetScript("OnEvent", function(_, e)
        if e == "PLAYER_REGEN_ENABLED" and not Bars.pending then return end
        Bars:Arrange()
    end)
end

-- ── Move the main bar with /men unlock | lock | reset ─────────────────────
local overlay
local function mainOverlay()
    if overlay then return overlay end
    local o = ns:CreatePanel(UIParent)
    o:SetAllPoints(Bars.main)
    o:SetFrameStrata("DIALOG")
    o.bg:SetColorTexture(T.accent[1], T.accent[2], T.accent[3], 0.7)
    o:SetBorderColor(unpack(T.accent))
    o:EnableMouse(true)
    o:RegisterForDrag("LeftButton")
    local label = ns:CreateText(o, 11)
    label:SetTextColor(0.07, 0.07, 0.08, 1)
    label:SetShadowColor(1, 1, 1, 0.25)
    label:SetPoint("CENTER")
    label:SetText("main bar (drag)")
    Bars.main:SetMovable(true)
    Bars.main:SetClampedToScreen(true)
    ns:RegisterSnapTarget(Bars.main)
    o:SetScript("OnDragStart", function()
        ns:SnapDragStart(Bars.main)
    end)
    o:SetScript("OnDragStop", function()
        ns:SnapDragStop()
        if InCombatLockdown() then return end
        local cx = Bars.main:GetCenter()
        local ux = UIParent:GetCenter()
        local m = Bars.db.main
        m.x = math.floor(cx - ux + 0.5)
        m.y = math.floor(Bars.main:GetBottom() + 0.5)
        Bars:Arrange()
    end)
    overlay = o
    return o
end

local baseUnlock, baseLock, baseReset = ns.commands.unlock, ns.commands.lock, ns.commands.reset
ns.commands.unlock = function(...)
    if baseUnlock then baseUnlock(...) end
    if not InCombatLockdown() and Bars.main then mainOverlay():Show() end
end
ns.commands.lock = function(...)
    if baseLock then baseLock(...) end
    if overlay then overlay:Hide() end
end
ns.commands.reset = function(...)
    if baseReset then baseReset(...) end
    if InCombatLockdown() or not Bars.db then return end
    Bars.db.main.x, Bars.db.main.y = DEFAULT_MAIN.x, DEFAULT_MAIN.y
    Bars:Arrange()
end

ns.commands.actionbars = function()
    local mdb = ns.db.modules.Bars
    mdb.enabled = not (mdb.enabled ~= false)
    ns:Print("Action bar styling", mdb.enabled and "enabled" or "disabled", "- /reload to apply")
end

ns.commands.barerr = function()
    ns:Print("last Bars error:", tostring(Bars.lastError))
end

-- Stances as discs. On the character panel's top edge they are drawn round,
-- like the quickslots on the map's rim (the same shape for every small
-- round thing on the console): a dark disc in a hairline ring, the stance
-- you are in ringed in the accent colour, one you can't use right now
-- greyed and faint. (Off the panel, on the classic bar, they stay the
-- rounded squares the other buttons are.)
local CIRCLE_TEX = "Interface/AddOns/Meniscus/Media/circle.tga"
function Bars.RoundStance(b, round)
    local masks = b.__muiMasks
    if not masks or b.__muiRound == round then return end
    b.__muiRound = round
    for _, m in ipairs(masks) do
        pcall(m.SetTexture, m, round and CIRCLE_TEX or ROUND, "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
    end
    for _, cd in ipairs({ b.cooldown, b.chargeCooldown }) do
        if cd then pcall(cd.SetSwipeTexture, cd, round and CIRCLE_TEX or ROUND) end
    end
    -- The game marks the stance you are in with a wash over the picture;
    -- on a disc the ring says it instead.
    local ck = b.GetCheckedTexture and b:GetCheckedTexture()
    if ck then pcall(ck.SetAlpha, ck, round and 0 or 1) end
end
function Bars.StanceRings()
    if not GetShapeshiftFormInfo then return end
    for i = 1, 10 do
        local b = _G["StanceButton" .. i]
        local ring = b and b.__muiRing
        if ring and b.__muiRound then
            local ok, _, active, castable = pcall(GetShapeshiftFormInfo, i)
            if ok and not issecretvalue(active) and not issecretvalue(castable) then
                if active then ring:SetColorTexture(T.accent[1], T.accent[2], T.accent[3], 1)
                else ring:SetColorTexture(T.border[1], T.border[2], T.border[3], 1) end
                local icon = b.icon or b.Icon
                if icon then
                    pcall(icon.SetDesaturated, icon, not castable)
                    pcall(icon.SetAlpha, icon, castable and 1 or 0.45)
                end
            end
        end
    end
end
do
    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "UPDATE_SHAPESHIFT_FORM", "UPDATE_SHAPESHIFT_FORMS", "UPDATE_SHAPESHIFT_USABLE",
                         "UPDATE_SHAPESHIFT_COOLDOWN", "PLAYER_ENTERING_WORLD", "ACTIONBAR_UPDATE_USABLE" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    local due = false
    local function run() due = false; pcall(Bars.StanceRings) end
    ev:SetScript("OnEvent", function()
        if due then return end
        due = true
        -- (After the game's own update of the buttons, which re-colours them.)
        C_Timer.After(0.05, run)
    end)
end

-- ── No aura on (0.1.864) ──────────────────────────────────────────────────
-- Asked for: "i need a notification on paladin, if i'm not running an aura
-- at all. maybe the aura bar pulses or something?"
-- READ in the game's source (Blizzard_ActionBar/Shared/StanceBar.lua, headed
-- "Shapsfit,Auras,Aspects"): a paladin's auras are places on the stance
-- bar, and `GetShapeshiftFormInfo(i)` hands back picture, active, castable
-- and spell number for each. So "no aura at all" is: the row has places and
-- none of them is active. Which places are AURAS goes by the spell's name
-- (it has "Aura"); where no name reads so, every place counts. No list of
-- auras is taken from another game.
-- While none is on (for SETTLE seconds: one aura swapped for another, or a
-- row still filling at login, is not "none") each aura's disc breathes in a
-- warm red, a wash inside the disc and its rim and nothing past its edge;
-- and, unless the player chose the pulse alone, the row flashes: as the
-- warning begins, as a fight begins, every PING_FIGHT seconds in a fight
-- and every PING_REST out of one. Not while dead or on a flight.
-- Everything drawn is a plain frame of OURS on the game's button (as the
-- button's back plate is): nothing of the game's bar is shown, hidden,
-- moved or sized, and those frames are made out of a fight only.
-- In a fight the game may hide what the row says (not seen either way):
-- then nothing is begun, and a warning already up is taken down only by a
-- button's own check mark. `MinimalUIDB.auradiag` counts all of it.
local NA = { SETTLE = 1.5, BREATH = 1.6, LOOK = 0.5, PING_FIGHT = 3, PING_REST = 10, TEST = 8,
             COLOR = { 1.00, 0.38, 0.28 }, WASH = { 0.10, 0.42 }, RIM = { 0.45, 1.00 },
             RIMTEX = "Interface/AddOns/Meniscus/Media/orb_rim.tga",
             FX = { beats = 1, spread = 9, burst = 110, wave = 64, gain = 0.8 },
             places = {}, act = {}, names = {}, frames = {}, said = {}, n = 0, count = 0 }
Bars.NoAura = NA
local function auraNote(what)
    if not MinimalUIDB then return end
    local t = type(MinimalUIDB.auradiag) == "table" and MinimalUIDB.auradiag or {}
    MinimalUIDB.auradiag = t
    t[what] = (t[what] or 0) + 1
end
local function auraOnce(what)
    if NA.said[what] then return end
    NA.said[what] = true
    auraNote(what)
end
function NA.Mode()
    local m = Bars.db and Bars.db.noAura
    if m == "off" or m == "pulse" then return m end
    return "flash"
end
-- Is this spell an aura? By its name; nothing where the name can't be read.
function NA.IsAura(id)
    if type(id) ~= "number" or issecretvalue(id) then return nil end
    local known = NA.names[id]
    if known ~= nil then return known end
    if not (C_Spell and C_Spell.GetSpellName) then return nil end
    local ok, nm = pcall(C_Spell.GetSpellName, id)
    if not ok or type(nm) ~= "string" or issecretvalue(nm) then return nil end
    known = nm:find("Aura", 1, true) ~= nil
    NA.names[id] = known
    return known
end
-- What the row says: "on" (an aura is active), "none" (there are auras and
-- none is), nothing and `true` where the game hides a place it would take
-- to know, nothing alone where there is no row to speak of. `NA.places[i]`
-- is true for each place that counts.
function NA.Read()
    local places, act = NA.places, NA.act
    for i = 1, 10 do places[i], act[i] = nil, nil end
    NA.n, NA.count = 0, 0
    if type(GetNumShapeshiftForms) ~= "function" or type(GetShapeshiftFormInfo) ~= "function" then return nil end
    local ok, n = pcall(GetNumShapeshiftForms)
    if not ok or type(n) ~= "number" or issecretvalue(n) or n < 1 then return nil end
    if n > 10 then n = 10 end
    local named = false
    for i = 1, n do
        local ok2, _, active, _, id = pcall(GetShapeshiftFormInfo, i)
        if ok2 then
            -- (left nil: hidden)
            if not issecretvalue(active) then act[i] = active and true or false end
            local isAura = NA.IsAura(id)
            places[i] = isAura
            if isAura then named = true end
        end
    end
    local on, hidden, count = false, false, 0
    for i = 1, n do
        local counts = (not named) or places[i] == true
        places[i] = counts or nil
        if counts then
            count = count + 1
            if act[i] == true then on = true elseif act[i] == nil then hidden = true end
        end
    end
    NA.n, NA.count = n, count
    if on then return "on" end
    if hidden then return nil, true end
    return "none"
end
-- The game's own check mark on one of the row's buttons (asked only where
-- the game hides what the row says).
function NA.Checked()
    for i = 1, 10 do
        local b = NA.places[i] and _G["StanceButton" .. i]
        if b and b.GetChecked then
            local ok, c = pcall(b.GetChecked, b)
            if ok and not issecretvalue(c) and c then return true end
        end
    end
    return false
end
-- Is the warning asked for at all right now?
function NA.Applies()
    if NA.Mode() == "off" then return false end
    if not NA.class then
        local ok, _, token = pcall(UnitClass, "player")
        if ok and type(token) == "string" then NA.class = token end
    end
    if NA.class ~= "PALADIN" then return false end
    local ok, dead = pcall(UnitIsDeadOrGhost, "player")
    if ok and not issecretvalue(dead) and dead then return false end
    if UnitOnTaxi then
        local ok2, taxi = pcall(UnitOnTaxi, "player")
        if ok2 and not issecretvalue(taxi) and taxi then return false end
    end
    return true
end
-- The warning's two parts on a disc: made once, out of a fight.
function NA.Dress(i)
    local w = NA.frames[i]
    if w ~= nil then return w or nil end
    if InCombatLockdown() then return nil end
    local b = _G["StanceButton" .. i]
    if not b then return nil end
    local ok, made = pcall(function()
        local f = CreateFrame("Frame", nil, b)
        f:SetAllPoints(b)
        f:SetFrameLevel(b:GetFrameLevel() + 4)
        f.button = b
        local c = NA.COLOR
        f.wash = f:CreateTexture(nil, "ARTWORK")
        f.wash:SetAllPoints()
        f.wash:SetBlendMode("ADD")
        f.wash:SetVertexColor(c[1], c[2], c[3], 0)
        f.rim = f:CreateTexture(nil, "OVERLAY")
        f.rim:SetAllPoints()
        f.rim:SetTexture(NA.RIMTEX)
        f.rim:SetVertexColor(c[1], c[2], c[3], 0)
        f:Hide()
        return f
    end)
    NA.frames[i] = ok and made or false
    if not ok then auraOnce("could not be drawn: " .. tostring(made)) end
    return ok and made or nil
end
-- Every disc as it should be at this moment: breathing while warned on, away otherwise.
function NA.Paint(now)
    local c, on = NA.COLOR, NA.warn
    local k = 0.5 - 0.5 * math.cos((now - (NA.warnAt or now)) * 2 * math.pi / NA.BREATH)
    for i = 1, 10 do
        local w = NA.frames[i]
        if w then
            local show = (on and NA.places[i]) and true or false
            if show then
                -- (round on the character panel's edge, a rounded square on the classic bar)
                local round = w.button.__muiRound and true or false
                if w.round ~= round then
                    w.round = round
                    w.wash:SetTexture(round and CIRCLE_TEX or ROUND)
                end
                w.wash:SetVertexColor(c[1], c[2], c[3], NA.WASH[1] + (NA.WASH[2] - NA.WASH[1]) * k)
                w.rim:SetVertexColor(c[1], c[2], c[3], round and (NA.RIM[1] + (NA.RIM[2] - NA.RIM[1]) * k) or 0)
            end
            if w.on ~= show then
                w.on = show
                w:SetShown(show)
            end
        end
    end
end
-- One flash for the row, on the middle one of the discs warned on.
function NA.Flash(why)
    if NA.Mode() ~= "flash" or not NA.warn then return end
    local want, host = math.ceil(NA.count / 2), nil
    for i = 1, 10 do
        if NA.places[i] then
            want = want - 1
            if NA.frames[i] then host = NA.frames[i] end
            if want <= 0 and host then break end
        end
    end
    if not host then return end
    local fx = host.fx
    if fx == nil then
        -- (made at the first flash: Extras.lua is read after this file)
        local EX = ns.modules and ns.modules.Extras
        local ok, made = false, nil
        if EX and EX.Flash then
            local d = host.GetWidth and host:GetWidth()
            if type(d) ~= "number" or issecretvalue(d) or d <= 0 then d = 24 end
            local o = NA.FX
            ok, made = pcall(EX.Flash, host, { size = d, shape = CIRCLE_TEX, level = host:GetFrameLevel() + 2,
                beats = o.beats, spread = o.spread, burst = o.burst, wave = o.wave, gain = o.gain })
        end
        fx = ok and made or false
        host.fx = fx
    end
    if not fx then return end
    fx.Play()
    auraNote("flash: " .. why)
end
function NA.Stop(why)
    if not NA.since and not NA.warn then return end
    if NA.warn then auraNote("cleared: " .. why) end
    NA.since, NA.warn, NA.warnAt, NA.pingAt = nil, false, nil, nil
    NA.Paint(GetTime())
    for i = 1, 10 do
        local w = NA.frames[i]
        if w and w.fx then w.fx.Stop() end
    end
    NA.tick:Hide()
end
-- One look at the row: begin the count toward a warning, warn, or stand down.
function NA.Look(now)
    now = now or GetTime()
    local testing = NA.testUntil and now < NA.testUntil or false
    if not testing then NA.testUntil = nil end
    if not testing and not NA.Applies() then return NA.Stop("not asked for now") end
    local fighting = InCombatLockdown() and true or false
    local state, hidden = NA.Read()
    if testing then state, hidden = NA.count > 0 and "none" or nil, false end
    if not fighting then
        for i = 1, 10 do
            if NA.places[i] and NA.frames[i] == nil then NA.Dress(i) end
        end
    end
    if state == nil and not hidden then
        if not testing then auraNote("read: no places on the stance bar") end
        return NA.Stop("no aura row")
    end
    auraOnce("read: " .. NA.n .. " places on the stance bar, " .. NA.count .. " counted as auras")
    if hidden then
        auraOnce(fighting and "read: hidden, in a fight" or "read: hidden")
        if NA.since and NA.Checked() then return NA.Stop("a button's check mark") end
        return
    end
    auraOnce(fighting and "read: plain, in a fight" or "read: plain")
    if state == "on" then return NA.Stop("an aura came on") end
    if not NA.since then
        NA.since = testing and (now - NA.SETTLE) or now
        NA.tick:Show()
    end
    if not NA.warn and now - NA.since >= NA.SETTLE then
        NA.warn, NA.warnAt = true, now
        local drawn = false
        for i = 1, 10 do
            if NA.places[i] and NA.frames[i] then drawn = true end
        end
        if not drawn then auraOnce("warned with no disc dressed: nothing drawn") end
        auraNote(testing and "shown as a try" or fighting and "warned: no aura on, in a fight" or "warned: no aura on")
        NA.Flash("as the warning began")
        NA.pingAt = now + (fighting and NA.PING_FIGHT or NA.PING_REST)
        NA.Paint(now)
        -- (the row put away in Edit Mode, or a vehicle: said, since nothing is seen then)
        local seen = not drawn
        for i = 1, 10 do
            local w = NA.frames[i]
            if w and w.on and w:IsVisible() then seen = true end
        end
        if not seen then auraOnce("warned while the row is not on screen") end
        return
    end
    NA.Paint(now)
end
do
    local function look(now)
        local ok, err = pcall(NA.Look, now)
        if not ok then auraOnce("error: " .. tostring(err)) end
    end
    NA.tick = CreateFrame("Frame")
    NA.tick:Hide()
    local acc = 0
    local function beat(dt)
        local now = GetTime()
        acc = acc + dt
        if acc >= NA.LOOK then
            acc = 0
            look(now)
        end
        if not NA.warn then return end
        NA.Paint(now)
        if NA.pingAt and now >= NA.pingAt then
            local fighting = InCombatLockdown()
            NA.pingAt = now + (fighting and NA.PING_FIGHT or NA.PING_REST)
            NA.Flash(fighting and "still none, in a fight" or "still none")
        end
    end
    NA.tick:SetScript("OnUpdate", function(_, dt) ns.Timed("no aura", beat, dt) end)
    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "UPDATE_SHAPESHIFT_FORM", "UPDATE_SHAPESHIFT_FORMS", "PLAYER_ENTERING_WORLD",
                         "PLAYER_DEAD", "PLAYER_ALIVE", "PLAYER_UNGHOST", "PLAYER_CONTROL_GAINED",
                         "PLAYER_CONTROL_LOST", "PLAYER_REGEN_DISABLED", "PLAYER_REGEN_ENABLED" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    ev:SetScript("OnEvent", function(_, e)
        local was, now = NA.warn, GetTime()
        look(now)
        -- (the fight's lock comes after this event: the flash lands as the fight begins)
        if e == "PLAYER_REGEN_DISABLED" and was and NA.warn then
            NA.Flash("as a fight began")
            NA.pingAt = now + NA.PING_FIGHT
        end
    end)
    ns.commands.aura = function(rest)
        rest = (rest or ""):match("^%s*(.-)%s*$")
        if rest == "flash" or rest == "pulse" or rest == "off" then
            if Bars.db then Bars.db.noAura = rest ~= "flash" and rest or nil end
            look(GetTime())
            ns:Print(rest == "off" and "No warning when no aura is on."
                or rest == "pulse" and "With no aura on, the aura row pulses."
                or "With no aura on, the aura row pulses and flashes.")
        elseif rest == "test" then
            NA.testUntil = GetTime() + NA.TEST
            look(GetTime())
            if NA.warn then
                ns:Print("The no-aura warning, for " .. NA.TEST .. " seconds.")
            else
                NA.testUntil = nil
                ns:Print("Nothing to show it on: no stance or aura row here"
                    .. (InCombatLockdown() and ", or not yet dressed (try out of a fight)." or "."))
            end
        else
            local state, hidden = NA.Read()
            ns:Print("No-aura warning: " .. NA.Mode() .. ". The row has " .. NA.n .. " places, " .. NA.count
                .. " counted as auras; it says: " .. (state == "on" and "an aura is on" or state == "none" and "none is on"
                or hidden and "hidden for now" or "nothing") .. ". /men aura flash | pulse | off | test")
        end
    end
end
-- ── end of no aura on ────────────────────────────────────────────────────

-- Stances learned or lost (a new form, a respec): the stance row's width and
-- the things stacked above it change. Re-arranged out of combat only.
do
    local ev = CreateFrame("Frame")
    ev:RegisterEvent("UPDATE_SHAPESHIFT_FORMS")
    ev:RegisterEvent("PLAYER_REGEN_ENABLED")
    local owed, last = false, -1
    ev:SetScript("OnEvent", function(_, e)
        if e == "UPDATE_SHAPESHIFT_FORMS" then
            local n = GetNumShapeshiftForms and GetNumShapeshiftForms() or 0
            if n == last then return end
            last, owed = n, true
        end
        if not owed or InCombatLockdown() or not Bars.main then return end
        owed = false
        local MM = ns.modules.Minimap
        if MM and MM.ArrangeAround then pcall(MM.ArrangeAround, MM) else pcall(Bars.Arrange, Bars) end
    end)
end
