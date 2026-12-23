local _, ns = ...
local CreateFrame = ns.CreateFrame
local T = ns.Theme

-- Settings panel: a sidebar of categories on the left, the chosen page on
-- the right. Pages are rounded group cards of rows: label on the left,
-- control on the right (switch, dropdown pill showing the current value, or
-- an action pill). Settings that need a reload say so under their label, and
-- the sidebar's Reload UI pill lights up once one has changed.
-- Open with /men, the minimap addon compartment, or Esc > Options > AddOns.

local MEDIA = "Interface/AddOns/Meniscus/Media/"
local CIRCLE = "Interface/CharacterFrame/TempPortraitAlphaMask"
local roundedRect = ns.RoundedRect

local W, H = 660, 500 -- (470 until 0.1.823: the Guide entry and its hairline took a row and a bit)
local SIDE_W = 176
local PAD = 18
local CONTENT_X = SIDE_W + 20
local CONTENT_W = W - CONTENT_X - PAD
local ROW_H = 36
local CTRL_W = 200

local PILL_OFF = { 0.15, 0.15, 0.17, 1 }
local PILL_HOVER = { 0.21, 0.21, 0.24, 1 }
local PILL_ON = { 0.86, 0.86, 0.89, 1 }
local TEXT_DARK = { 0.08, 0.08, 0.09, 1 }
local CARD = { 0.105, 0.105, 0.12, 1 }

local controls = {}

local function text(parent, size, bold, color)
    local fs = parent:CreateFontString(nil, "OVERLAY")
    ns:SetFont(fs, size, "", bold)
    fs:SetTextColor(unpack(color or T.text))
    return fs
end

local function UF() return ns.modules.UnitFrames end
local function cmd(name, arg) local f = ns.commands[name]; if f then f(arg) end end
local NO_AURA = { { key = "flash", label = "Pulse and flash" }, { key = "pulse", label = "Pulse only" },
                  { key = "off", label = "Nothing" } }
local DEBUFF_PLACES = { { key = "orb", label = "Over the health orb" }, { key = "panel", label = "In the character panel" } }
local TOTEM_PLACES = { { key = "area", label = "In the pet area" }, { key = "panel", label = "On the character panel" } }
local function flagReload() ns.needsReload = true end

-- ── Dropdown menu: the addon's one menu (Theme.lua, ns.OpenMenu) ────────────
local closeMenu = ns.CloseMenu
local function openMenu(owner)
    if not owner.pick then
        owner.pick = function(key)
            local o = owner.opts
            o.set(key)
            if o.reload then flagReload() end
            ns:RefreshPanel()
        end
    end
    local o = owner.opts
    local ok, v = pcall(o.get)
    local cur
    if ok then cur = v end
    ns.OpenMenu(owner, o.options(), cur, owner.pick, math.max(owner:GetWidth(), 200))
end

-- ── Controls ──────────────────────────────────────────────────────────────
-- Pill button (actions, dropdowns, sidebar).
local function pill(parent, w, label)
    local b = CreateFrame("Button", nil, parent)
    b:SetSize(w, 24)
    b.paint = ns.EasePaint(b, roundedRect(b, -6, 0, 12, unpack(PILL_OFF)))
    b.text = text(b, 11, true, T.text)
    b.text:SetPoint("CENTER")
    b.text:SetText(label or "")
    function b:Repaint()
        if self.on then self.paint(unpack(PILL_ON)); self.text:SetTextColor(unpack(TEXT_DARK))
        elseif self.accent then self.paint(unpack(T.accent)); self.text:SetTextColor(unpack(TEXT_DARK))
        elseif self.hover then self.paint(unpack(PILL_HOVER)); self.text:SetTextColor(unpack(T.text))
        else self.paint(unpack(PILL_OFF)); self.text:SetTextColor(unpack(self.dim and T.textDim or T.text)) end
    end
    b:HookScript("OnEnter", function(self) self.hover = true; self:Repaint() end)
    b:HookScript("OnLeave", function(self) self.hover = false; self:Repaint() end)
    b:Repaint()
    return b
end

-- On/off switch: accent track with a dark knob on the right when on.
local function switch(parent)
    local s = CreateFrame("Button", nil, parent)
    s:SetSize(36, 20)
    s.track = roundedRect(s, -6, 0, 10, 0.25, 0.25, 0.28, 1)
    local mask = s:CreateMaskTexture()
    mask:SetTexture(CIRCLE, "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
    mask:SetSize(14, 14)
    s.knob = s:CreateTexture(nil, "ARTWORK")
    s.knob:SetSize(14, 14)
    s.knob:AddMaskTexture(mask)
    mask:SetPoint("CENTER", s.knob, "CENTER")
    function s:SetOn(on)
        self.knob:ClearAllPoints()
        if on then
            self.track(unpack(T.accent))
            self.knob:SetColorTexture(unpack(TEXT_DARK))
            self.knob:SetPoint("RIGHT", self, "RIGHT", -3, 0)
        else
            self.track(0.25, 0.25, 0.28, 1)
            self.knob:SetColorTexture(0.62, 0.62, 0.67, 1)
            self.knob:SetPoint("LEFT", self, "LEFT", 3, 0)
        end
    end
    return s
end

local function chevron(parent, color)
    local c = CreateFrame("Frame", nil, parent)
    c:SetSize(10, 6)
    for _, p in ipairs({ { -4, 2, 0, -2 }, { 0, -2, 4, 2 } }) do
        local l = c:CreateLine(nil, "OVERLAY")
        l:SetThickness(1.4)
        l:SetColorTexture(unpack(color))
        l:SetStartPoint("CENTER", c, p[1], p[2])
        l:SetEndPoint("CENTER", c, p[3], p[4])
    end
    return c
end

-- One settings row inside a group card.
--   (enabled = fn: dimmed and not clickable while it returns false)
--   item = { label, kind = "switch"|"dropdown"|"action", note = "…",
--            get = fn, set = fn (switch: toggles), options = fn,
--            run = fn (action), action = "button text", reload = bool }
local function makeRow(card, item, y, last)
    local row = CreateFrame("Button", nil, card)
    row:SetPoint("TOPLEFT", card, "TOPLEFT", 0, y)
    row:SetPoint("TOPRIGHT", card, "TOPRIGHT", 0, y)
    row:SetHeight(ROW_H)
    row.label = text(row, 12)
    row.label:SetText(item[1])
    if item.note or item.reload then
        row.label:SetPoint("TOPLEFT", row, "TOPLEFT", 14, -6)
        row.note = text(row, 10, false, T.textDim)
        row.note:SetPoint("TOPLEFT", row.label, "BOTTOMLEFT", 0, -2)
        -- One line, ending before the control at the row's right end (a
        -- long note used to run on underneath the switch).
        local ctrl = (item.kind == "dropdown" and CTRL_W + 28) or (item.kind == "action" and 110) or 76
        row.note:SetWidth(CONTENT_W - 14 - ctrl)
        row.note:SetJustifyH("LEFT")
        row.note:SetWordWrap(false)
        row.note:SetText(item.note or "Applies after a reload")
    else
        row.label:SetPoint("LEFT", row, "LEFT", 14, 0)
    end
    if not last then
        local line = row:CreateTexture(nil, "BORDER")
        line:SetColorTexture(1, 1, 1, 0.06)
        line:SetHeight(1)
        line:SetPoint("BOTTOMLEFT", 14, 0)
        line:SetPoint("BOTTOMRIGHT", -14, 0)
    end

    local kind = item.kind
    if kind == "switch" then
        local s = switch(row)
        row.ctrl = s
        s:SetPoint("RIGHT", row, "RIGHT", -14, 0)
        local function toggle()
            item.set()
            if item.reload then flagReload() end
            ns:RefreshPanel()
        end
        s:SetScript("OnClick", toggle)
        row:SetScript("OnClick", toggle)
        function row:Refresh() local ok, on = pcall(item.get); s:SetOn(ok and on) end
    elseif kind == "dropdown" then
        local d = pill(row, CTRL_W)
        row.ctrl = d
        d:SetPoint("RIGHT", row, "RIGHT", -14, 0)
        d.opts = { options = item.options, get = item.get, set = item.set, reload = item.reload }
        d.text:ClearAllPoints()
        d.text:SetPoint("LEFT", 12, 0)
        d.text:SetPoint("RIGHT", -26, 0)
        d.text:SetJustifyH("LEFT")
        d.text:SetWordWrap(false)
        ns:SetFont(d.text, 11, "")
        local chev = chevron(d, T.textDim)
        chev:SetPoint("RIGHT", d, "RIGHT", -12, 0)
        d:SetScript("OnClick", function(self) openMenu(self) end)
        function row:Refresh()
            local ok, cur = pcall(item.get)
            local label = ""
            for _, o in ipairs(item.options()) do if ok and o.key == cur then label = o.label end end
            d.text:SetText(label)
        end
    elseif kind == "action" then
        local a = pill(row, 10, item.action or "Go")
        a:SetWidth(math.max(a.text:GetStringWidth() + 28, 64))
        a:SetPoint("RIGHT", row, "RIGHT", -14, 0)
        a:SetScript("OnClick", function()
            item.run()
            if item.reload then flagReload() end
            ns:RefreshPanel()
        end)
        function row:Refresh()
            if item.actionLabel then
                local ok, l = pcall(item.actionLabel)
                if ok and l then a.text:SetText(l); a:SetWidth(math.max(a.text:GetStringWidth() + 28, 64)) end
            end
        end
    end
    -- item.enabled: a setting that only means something while another is
    -- set a certain way is dimmed, and not clickable, the rest of the time.
    if item.enabled then
        local base = row.Refresh
        function row:Refresh()
            if base then base(self) end
            local ok, on = pcall(item.enabled)
            on = ok and on and true or false
            self:SetAlpha(on and 1 or 0.38)
            self:EnableMouse(on)
            if self.ctrl then self.ctrl:EnableMouse(on) end
        end
    end
    table.insert(controls, row)
    return row
end

-- ── Settings ──────────────────────────────────────────────────────────────
local function moduleSwitch(label, name, note)
    return { label, kind = "switch", reload = true, note = note,
        get = function() return ns.db.modules[name].enabled ~= false end,
        set = function() local m = ns.db.modules[name]; m.enabled = m.enabled == false end }
end

-- A switch for each buff the Quick Buff pill can offer this character:
-- off = never ask for that one (Battle Shout, say).
local function quickBuffSwitches()
    local out = {}
    local QB = ns.modules.QuickBuff
    local ok, names = pcall(function() return QB and QB.Offered and QB.Offered() or {} end)
    if not ok then return out end
    for _, name in ipairs(names) do
        out[#out + 1] = { "Offer " .. name, kind = "switch",
            get = function() local s = QB.db and QB.db.skip; return not (s and s[name]) end,
            set = function()
                if not QB.db then return end
                QB.db.skip = QB.db.skip or {}
                QB.db.skip[name] = (not QB.db.skip[name]) or nil
                pcall(QB.Refresh, QB)
            end }
    end
    return out
end

local PAGES = {
    { key = "general", title = "General", groups = {
        { title = "Text", items = {
            { "Font", kind = "dropdown",
              options = function() return T.fonts or ns:BuildFontList() end,
              get = function() return ns.db.font or "default" end,
              set = function(k) ns:ApplyFont(k) end },
        } },
        { title = "Screen", items = {
            { "UI scale", kind = "action", action = "Set to 0.65",
              note = "The scale the layout is designed for; asks first, then reloads",
              run = function() cmd("scale", "") end },
            { "Health and power orbs", kind = "switch",
              get = function() local O = ns.modules.Orbs; return O.health and O.health:IsShown() end,
              set = function() cmd("orbs") end },
            { "Class colour in the mana orb", kind = "dropdown",
              note = "How strongly the mana takes your class's colour",
              options = function() return { { key = "off", label = "Off" }, { key = "subtle", label = "Subtle" },
                                            { key = "clear", label = "Clear" }, { key = "strong", label = "Strong" } } end,
              get = function() return ns.modules.Orbs.ManaLevelKey() end,
              set = function(k) ns.modules.Orbs.db.classMana = (k ~= "off") and k or false end },
            { "XP bar width", kind = "dropdown",
              options = function() return { { key = "orbs", label = "Between the orbs" },
                                            { key = "bars", label = "Across all bars" } } end,
              get = function() return ns.modules.XP.db.span end,
              set = function(k) ns.modules.XP:SetSpan(k) end },
        } },
        { title = "Mouse", items = {
            { "Raw mouse input at every login", kind = "switch", note = "For a game that forgets it: no macro to click",
              get = function() return ns.RawMouse and ns.RawMouse.On() end,
              set = function() if ns.RawMouse then ns.RawMouse.Set(not ns.RawMouse.On()) end end },
        } },
        { title = "Menu and bag buttons", items = {
            { "Fade menu and bag buttons", kind = "switch", note = "They show again on mouseover. Not used with the console's pills",
              get = function() return ns.modules.Declutter.db.fadeMenus end,
              set = function() local D = ns.modules.Declutter; D.db.fadeMenus = not D.db.fadeMenus; D:Refresh() end },
            { "Keep backpack and menu icon visible", kind = "switch",
              get = function() return ns.modules.Declutter.db.keepIcons end,
              set = function() local D = ns.modules.Declutter; D.db.keepIcons = not D.db.keepIcons; D:Refresh() end },
        } },
        { title = "Profile", items = {
            { "Active profile", kind = "dropdown", note = "Switching reloads the UI",
              options = function()
                  local list = {}
                  for _, n in ipairs(ns:ProfileNames()) do table.insert(list, { key = n, label = n }) end
                  local me = ns:CharKey()
                  if not MinimalUIDB.profiles[me] then
                      table.insert(list, { key = "\001copy", label = "+ Copy for " .. me })
                  end
                  return list
              end,
              get = function() return ns.profile end,
              set = function(k)
                  if k == ns.profile then return end
                  if k == "\001copy" then ns:UseProfile(ns:CharKey(), true) else ns:UseProfile(k) end
              end },
            { "Reset to defaults", kind = "action", action = "Reset",
              note = "Every setting back to a new install's; asks first, then reloads",
              run = function() cmd("defaults", "") end },
        } },
    } },
    { key = "console", title = "Console", groups = {
        { title = "Layout", items = {
            { "Console opacity", kind = "dropdown",
              note = "How dark the tray behind the bottom row is",
              options = function()
                  return { { key = 100, label = "Solid (as designed)" }, { key = 85, label = "85%" }, { key = 70, label = "70%" },
                           { key = 55, label = "55%" }, { key = 40, label = "40%" }, { key = 25, label = "25%" },
                           { key = 10, label = "10%" }, { key = 0, label = "Clear (no backing)" } }
              end,
              get = function()
                  local k = ns.modules.Bars.db.plateAlpha
                  return math.floor(((type(k) == "number" and k or 1) * 100) + 0.5)
              end,
              set = function(v)
                  local B = ns.modules.Bars
                  B.db.plateAlpha = v / 100
                  if B.ApplyPlateAlpha then pcall(B.ApplyPlateAlpha, B) end
              end },
            { "Plate behind the bottom row", kind = "switch",
              get = function() return ns.modules.Bars.db.plate end,
              set = function() cmd("console") end },
            { "Chat and context panel in the plate", kind = "switch", note = "Turning it off needs a reload",
              get = function() return ns.modules.Bars.db.wings end,
              set = function() cmd("console", "wings") end },
            { "Minimap between the action bars", kind = "switch", note = "Splits the main bar. Turning it off needs a reload",
              get = function() return ns.modules.Minimap.db.dome end,
              set = function() cmd("dome") end },
            { "Dock windows above the console", kind = "switch",
              note = "One window per side, the map in the middle. Needs a reload",
              get = function() local m = ns.db.modules.Windows; return not m or m.enabled ~= false end,
              set = function() cmd("windows") end },
            { "Player frame", kind = "dropdown",
              options = function() return { { key = "frame", label = "Normal frame" },
                                            { key = "none", label = "Character panel (no frame)" } } end,
              get = function() return UF().db.playerStyle or "frame" end,
              set = function(k) UF():SetPlayerStyle(k) end },
        } },
        { title = "Right panel", items = {
            { "Shows", kind = "dropdown",
              options = function() return { { key = "auto", label = "Damage in combat, pins or objectives otherwise" },
                                            { key = "damage", label = "Damage meter" },
                                            { key = "quests", label = "Objectives" },
                                            { key = "pins", label = "Pinned recipes" } } end,
              get = function() local TRK = ns.modules.Tracker; return TRK.db and TRK.db.wingTab or "auto" end,
              set = function(k)
                  local TRK = ns.modules.Tracker
                  if TRK.db then TRK.db.wingTab = k end
                  if TRK.ApplyConsole then TRK:ApplyConsole() end
              end },
        } },
        { title = "Pet", items = {
            { "Pet orbs instead of the pet frame", kind = "switch",
              get = function() return ns.modules.Orbs.db.petOrbs ~= false end,
              set = function() cmd("petorbs") end },
            { "Show empty pet action slots", kind = "switch",
              get = function() return ns.modules.Bars.db.petGrid ~= false end,
              set = function() cmd("petgrid") end },
            { "Totems", kind = "dropdown", note = "Shamans: where the totem buttons sit. A pet out takes the pet area",
              options = function() return TOTEM_PLACES end,
              get = function() return ns.modules.Bars.db.totemPlace == "panel" and "panel" or "area" end,
              set = function(k) cmd("totems", k) end },
            { "Totem effects", kind = "switch", note = "A dropped totem pours in; embers, bubbles and wisps move in it",
              get = function() return ns.modules.Bars.db.totemFx ~= false end,
              set = function() cmd("totems", "fx") end },
            { "Pet food button", kind = "switch", reload = true,
              note = "Feedings left, above the pet's pill; click to feed",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.petFood ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.petFood = d.petFood == false end end },
            { "Mend Pet button", kind = "switch", reload = true,
              note = "Beside the food button: heals the pet, or revives it",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.petMend ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.petMend = d.petMend == false end end },
        } },
    } },
    { key = "frames", title = "Frames", groups = {
        { title = "Unit frames", items = {
            { "Hide Blizzard's unit frames", kind = "switch", note = "Turning this off needs a reload",
              get = function() return UF().db.hideBlizzard end,
              set = function() cmd("blizz") end },
            { "Frame positions", kind = "action", action = "Reset", run = function() cmd("reset") end },
            moduleSwitch("Nameplates", "Nameplates"),
        } },
        { title = "Party", items = {
            { "Party frames", kind = "dropdown",
              options = function() return { { key = "attach", label = "Stacked above player" },
                                            { key = "detach", label = "Free (move in move mode)" } } end,
              get = function() return UF().db.party.attach and "attach" or "detach" end,
              set = function(k) cmd("party", k) end },
            { "Tooltip on target and party frames", kind = "switch",
              note = "Their tooltip when you point at the frame",
              get = function() return UF().db.partyTip ~= false end,
              set = function() local d = UF().db; d.partyTip = d.partyTip == false end },
            { "Party members' pets", kind = "switch", reload = true,
              note = "A small bar for each pet, under its owner's",
              get = function() return UF().db.partyPets ~= false end,
              set = function() local d = UF().db; d.partyPets = d.partyPets == false end },
            { "Preview a test party", kind = "switch",
              get = function() return UF().partyTest end,
              set = function() cmd("party", "test") end },
        } },
        { title = "Group and healing", items = {
            { "Role marks on portraits", kind = "switch",
              note = "A tank's shield or a healer's plus, in a group",
              get = function() return ns.modules.UnitFrames.db.whoBadges ~= false end,
              set = function() local d = ns.modules.UnitFrames.db; d.whoBadges = d.whoBadges == false end },
            { "Quick Cure", kind = "switch", reload = true,
              note = "A chip by a party member's bar and a pill for you, shown only when there is something you can cure. Click to cast, in a fight too",
              get = function() return ns.modules.UnitFrames.db.cure ~= false end,
              set = function() local d = ns.modules.UnitFrames.db; d.cure = d.cure == false end },
            { "Healer notes on group frames", kind = "switch", reload = true,
              note = "Time until they can be shielded again; a resurrection on its way",
              get = function() return ns.modules.UnitFrames.db.notes ~= false end,
              set = function() local d = ns.modules.UnitFrames.db; d.notes = d.notes == false end },
        } },
        { title = "Portraits", items = {
            { "Idle fidgets", kind = "switch",
              get = function() return UF().db.portrait.fidget == 1 end,
              set = function() cmd("portrait", "fidget " .. (UF().db.portrait.fidget == 1 and 0 or 1)) end },
            { "3D portraits (target, window headers)", kind = "switch",
              note = "On: a live model for player targets (creatures stay flat). Off: flat",
              get = function() return UF().db.portrait.bust3d == 1 end,
              set = function() cmd("portrait", "bust3d " .. (UF().db.portrait.bust3d == 1 and 0 or 1)) end },
            { "Camera", kind = "action", action = "Reset", run = function() cmd("portrait", "reset") end },
            { "Fit per race and gender", kind = "action", action = "Tune", run = function() cmd("portrait", "tune") end },
        } },
    } },
    { key = "auras", title = "Buffs", groups = {
        { title = "Your buffs", items = {
            { "Recast ring for seals and shouts", kind = "switch",
              note = "A draining ring in the corner by the chat panel; red when nearly out",
              get = function() return ns.modules.QuickBuff.db.recast ~= false end,
              set = function() local d = ns.modules.QuickBuff.db; d.recast = d.recast == false end },
            { "Bring a ring to mid-screen when it is running out", kind = "switch",
              note = "For its last seconds and until you cast the spell again.",
              get = function() return ns.modules.QuickBuff.db.recastCentre ~= false end,
              set = function() local d = ns.modules.QuickBuff.db; d.recastCentre = d.recastCentre == false end },
            { "A ring's flash", kind = "dropdown",
              note = "As it runs low, when it runs out, and every few seconds until you cast again",
              options = function() return { { key = "off", label = "None" },
                                            { key = "soft", label = "Soft" },
                                            { key = "strong", label = "Strong (as the talent mark)" } } end,
              get = function() return ns.modules.QuickBuff.db.recastFlash or "soft" end,
              set = function(k) ns.modules.QuickBuff.db.recastFlash = k end },
            { "With no aura on (paladin)", kind = "dropdown", note = "The aura row warns until you put an aura on",
              options = function() return NO_AURA end,
              get = function() local m = ns.modules.Bars.db.noAura return (m == "off" or m == "pulse") and m or "flash" end,
              set = function(k) cmd("aura", k) end },
            { "Your debuffs", kind = "dropdown", note = "With the character panel: over the orb, larger, or in the panel",
              options = function() return DEBUFF_PLACES end,
              get = function() return ns.modules.Auras.db.debuffPlace == "panel" and "panel" or "orb" end,
              set = function(k) cmd("debuffs", k) end },
            { "Pin the game's buff frames into the layout", kind = "switch", note = "Turning it off needs a reload",
              get = function() return ns.modules.Auras.db.attachBlizz end,
              set = function() cmd("buffs", "attach") end },
            { "Buffs beside the player frame (they freeze during combat)", kind = "switch", reload = true,
              get = function() return ns.modules.Auras.db.playerRows end,
              set = function() local A = ns.modules.Auras; A.db.playerRows = not A.db.playerRows end },
            { "Buff rows", kind = "dropdown",
              options = function() return { { key = "left", label = "Left of the avatar" },
                                            { key = "right", label = "Right of the health bar" } } end,
              get = function() return ns.modules.Auras.db.playerSide end,
              set = function(k) ns.modules.Auras:SetPlayerSide(k) end },
        } },
        { title = "Quick Buff", items = {
            moduleSwitch("Quick Buff reminder", "QuickBuff"),
            { "Rebuff when under", kind = "dropdown",
              options = function() return { { key = 1, label = "1 minute left" }, { key = 2, label = "2 minutes left" },
                                            { key = 3, label = "3 minutes left" }, { key = 5, label = "5 minutes left" } } end,
              get = function() return ns.modules.QuickBuff.db.refresh end,
              set = function(k) ns.modules.QuickBuff.db.refresh = k end },
            { "Prismatic shimmer on the pill", kind = "switch", reload = true,
              note = "A white halo and coloured edges round the pill, so a waiting buff is hard to miss",
              get = function() return ns.modules.QuickBuff.db.prism ~= false end,
              set = function() local d = ns.modules.QuickBuff.db; d.prism = d.prism == false end },
            { "Quick Buff key", kind = "action", action = "Set key", run = function()
                if SettingsPanel and Settings and Settings.OpenToCategory and Settings.KEYBINDINGS_CATEGORY_ID then
                    pcall(Settings.OpenToCategory, Settings.KEYBINDINGS_CATEGORY_ID)
                else
                    ns:Print("Options > Keybindings > AddOns > Meniscus > Quick Buff")
                end
            end },
            unpack(quickBuffSwitches()),
        } },
    } },
    { key = "bars", title = "Bars", groups = {
        { title = "Action bars", items = {
            { "Turn on action bars 2 and 3 for a new character", kind = "switch",
              note = "Once, at its first login; the console has places for both",
              get = function() return ns.modules.Bars.db.autoBars ~= false end,
              set = function() local d = ns.modules.Bars.db; d.autoBars = d.autoBars == false end },
            { "Meniscus action bars", kind = "switch", reload = true,
              get = function() return ns.db.modules.Bars.enabled ~= false end,
              set = function() cmd("actionbars") end },
            { "Reactive spells above the dome", kind = "switch", reload = true,
              note = "Overpower, Execute, Riposte and the like appear only while they can be used",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.reactive ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.reactive = d.reactive == false end end },
            { "Learn which buttons you use", kind = "switch", reload = true,
              note = "Counts your casts; /men tidy lists spells on your bars you no longer press",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.usage ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.usage = d.usage == false end end },
            { "Unused buttons", kind = "action", action = "Show", run = function() cmd("tidy", "") end },
        } },
        { title = "Quickslots on the minimap", items = {
            { "Potions quickslot", kind = "switch", reload = true,
              note = "A flask on the map's rim that opens your potions, bandages, elixirs and healthstones",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.potions ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.potions = d.potions == false end end },
            { "Food and drink quickslot", kind = "switch", reload = true,
              note = "A disc on the map's left that opens your food and drink",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.food ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.food = d.food == false end end },
            { "Professions quickslot", kind = "switch", reload = true,
              note = "A disc on the map's right that opens your professions' spells",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.profFly ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.profFly = d.profFly == false end end },
            { "Hearthstone on the map", kind = "switch", reload = true,
              note = "A disc on the map's right that uses your hearthstone, with the time left while it cools",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.hearth ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.hearth = d.hearth == false end end },
            { "Tracking back on after you die", kind = "switch",
              note = "Find Herbs, Find Minerals and the like, as you had them",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.retrack ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.retrack = d.retrack == false end end },
            { "Fishing pole on and off by itself", kind = "switch",
              note = "Equips it when Fishing asks for one; your weapons go back after",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.autoPole ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.autoPole = d.autoPole == false end end },
            { "Tracking spells in the professions quickslot", kind = "switch", reload = true,
              note = "Find Herbs, Find Minerals and the like, beside the profession buttons",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.profTrack ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.profTrack = d.profTrack == false end end },
        } },
    } },
    { key = "combat", title = "Combat", groups = {
        { title = "Numbers", items = {
            { "Combat numbers", kind = "dropdown", reload = true,
              note = "Meniscus numbers add a filter of their own to the Combat Log",
              options = function() return { { key = "game", label = "The game's, our typeface" },
                                            { key = "ours", label = "Meniscus (damage meter kept)" },
                                            { key = "meter", label = "Meniscus (damage meter blanked)" },
                                            { key = "off", label = "Leave the game's alone" } } end,
              get = function() return ns.modules.Nameplates.db.numbersMode or "game" end,
              set = function(k)
                  local N = ns.modules.Nameplates
                  N.db.numbersMode = k
                  N.db.numbers = k == "ours" or k == "meter"
              end },
            { "Where your hits show", kind = "dropdown",
              enabled = function() local m = ns.modules.Nameplates.db.numbersMode; return m == "ours" or m == "meter" end,
              note = "A killing blow or a far target never uses the nameplate",
              options = function() return { { key = "frame", label = "From the target frame" },
                                            { key = "rail", label = "On the rails, high on screen" },
                                            { key = "plate", label = "Over the enemy" } } end,
              get = function() return ns.modules.Nameplates.db.numbersWhere or "frame" end,
              set = function(k) ns.modules.Nameplates.db.numbersWhere = k end },
            { "Number size", kind = "dropdown",
              enabled = function() local m = ns.modules.Nameplates.db.numbersMode; return m == "ours" or m == "meter" end,
              note = "Criticals are half as large again, whatever this is",
              options = function() return { { key = "normal", label = "Normal" }, { key = "large", label = "Large" },
                                            { key = "huge", label = "Largest" } } end,
              get = function() return ns.modules.Nameplates.db.numbersSize or "large" end,
              set = function(k) ns.modules.Nameplates.db.numbersSize = k end },
            { "Shade behind numbers", kind = "dropdown",
              enabled = function() local m = ns.modules.Nameplates.db.numbersMode; return m == "ours" or m == "meter" end,
              note = "A soft dark patch, so they read over bright ground",
              options = function() return { { key = "soft", label = "Soft" }, { key = "medium", label = "Medium" },
                                            { key = "strong", label = "Strong" } } end,
              get = function() return ns.modules.Nameplates.db.numbersShade or "medium" end,
              set = function(k) ns.modules.Nameplates.db.numbersShade = k end },
            { "Heals on you, with the numbers", kind = "switch",
              enabled = function() local m = ns.modules.Nameplates.db.numbersMode; return m == "ours" or m == "meter" end,
              note = "A shimmering +N where your hits show; off: on the orb",
              get = function() return ns.modules.Nameplates.db.numbersHealsIn ~= false end,
              set = function() local d = ns.modules.Nameplates.db; d.numbersHealsIn = d.numbersHealsIn == false end },
            { "Your heals on others", kind = "switch",
              enabled = function() return ns.modules.Nameplates.db.numbersMode == "ours" end,
              note = "A green number for a heal on someone out of view",
              get = function() return ns.modules.Nameplates.db.numbersHealsOut ~= false end,
              set = function() local d = ns.modules.Nameplates.db; d.numbersHealsOut = d.numbersHealsOut == false end },
            { "A critical heal", kind = "dropdown",
              enabled = function() local m = ns.modules.Nameplates.db.numbersMode; return m == "ours" or m == "meter" end,
              note = "Rings and rising motes of light; far more when the healed one was near death",
              options = function() return { { key = "plain", label = "As any critical" },
                                            { key = "cheer", label = "Celebrated" },
                                            { key = "save", label = "Celebrated, a rescue most of all" } } end,
              get = function() return ns.modules.Nameplates.db.numbersHealCrit or "save" end,
              set = function(k) ns.modules.Nameplates.db.numbersHealCrit = k end },
            { "Sparks on criticals", kind = "switch",
              enabled = function() local m = ns.modules.Nameplates.db.numbersMode; return m == "ours" or m == "meter" end,
              note = "A critical throws a scatter of sparks as it lands",
              get = function() return ns.modules.Nameplates.db.numbersCritSparks ~= false end,
              set = function() local d = ns.modules.Nameplates.db; d.numbersCritSparks = d.numbersCritSparks == false end },
            { "Criticals on a pill", kind = "switch",
              enabled = function() local m = ns.modules.Nameplates.db.numbersMode; return m == "ours" or m == "meter" end,
              note = "A dark pill behind critical hits only",
              get = function() return ns.modules.Nameplates.db.numbersCritPill == true end,
              set = function() local d = ns.modules.Nameplates.db; d.numbersCritPill = d.numbersCritPill ~= true end },
            { "Damage type beside the number", kind = "switch",
              enabled = function() local m = ns.modules.Nameplates.db.numbersMode; return m == "ours" or m == "meter" end,
              note = "A small emblem for fire, frost, shadow and the rest (a blade for physical)",
              get = function() return ns.modules.Nameplates.db.numbersKind ~= false end,
              set = function() local d = ns.modules.Nameplates.db; d.numbersKind = d.numbersKind == false end },
            { "My pet's hits", kind = "switch",
              enabled = function() local m = ns.modules.Nameplates.db.numbersMode; return m == "ours" or m == "meter" end,
              note = "Shown with a paw, smaller and sand-coloured (also a best guess)",
              get = function() return ns.modules.Nameplates.db.numbersPet ~= false end,
              set = function() local d = ns.modules.Nameplates.db; d.numbersPet = d.numbersPet == false end },
            { "Only my own hits and heals", kind = "switch", reload = true,
              enabled = function() local m = ns.modules.Nameplates.db.numbersMode; return m == "ours" or m == "meter" end,
              note = "Proven by the game's own records; off shows everyone's",
              get = function() return ns.modules.Nameplates.db.numbersMine ~= false end,
              set = function() local d = ns.modules.Nameplates.db; d.numbersMine = d.numbersMine == false end },
            { "What you take, on the health orb", kind = "switch", reload = true,
              note = "Hits, dodges, parries and blocks on you",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.orbText ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.orbText = d.orbText == false end end },
        } },
        { title = "Warnings", items = {
            { "In combat: the console's top edge turns red", kind = "switch",
              note = "Fades back when you are out of combat",
              get = function() return ns.modules.Bars.db.combatEdge ~= false end,
              set = function()
                  local B = ns.modules.Bars
                  B.db.combatEdge = B.db.combatEdge == false
                  if B.CombatEdge then B.CombatEdge() end
              end },
            { "Aggro ring on the health orb", kind = "switch", reload = true,
              note = "In a group: amber when close to pulling, red once it is on you",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.aggro ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.aggro = d.aggro == false end end },
            { "Rare alert", kind = "switch", reload = true,
              note = "A banner that flashes and a warning sound when a rare is near; the quest dot points at it when it can",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.rare ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.rare = d.rare == false end end },
        } },
    } },
    { key = "bags", title = "Bags and loot", groups = {
        { title = "Bags", items = {
            { "Sale value on loot pills", kind = "switch",
              note = "For grey and white items: what the stack sells for",
              get = function() return ns.modules.Loot.db.lootWorth ~= false end,
              set = function() local d = ns.modules.Loot.db; d.lootWorth = d.lootWorth == false end },
            moduleSwitch("Meniscus bags", "Bags"),
            moduleSwitch("Meniscus bank", "Bank"),
            { "Layout", kind = "dropdown", reload = true,
              options = function() return { { key = "combined", label = "One combined bag" },
                                            { key = "separate", label = "Separate bags" } } end,
              get = function() return ns.modules.Bags.db and ns.modules.Bags.db.mode or "combined" end,
              set = function(k) ns.modules.Bags:SetMode(k) end },
            { "Cheapest to throw away, when bags are full", kind = "switch",
              note = "Red marks on the three cheapest stacks; a pill to destroy the cheapest",
              get = function() return ns.modules.Bags.db.cheapest ~= false end,
              set = function() local d = ns.modules.Bags.db; d.cheapest = d.cheapest == false; pcall(ns.modules.Bags.Refresh, ns.modules.Bags) end },
            { "Red wash on what you can't use", kind = "switch",
              note = "Wrong armour, level too low, no skill in the weapon",
              get = function() return ns.modules.Bags.db.cantUse ~= false end,
              set = function() local d = ns.modules.Bags.db; d.cantUse = d.cantUse == false; pcall(ns.modules.Bags.Refresh, ns.modules.Bags) end },
            { "Mark upgrades for your other characters", kind = "switch",
              note = "A blue arrow on gear in your bags that one of them could use",
              get = function() return ns.modules.Bags.db.forAlts ~= false end,
              set = function() local d = ns.modules.Bags.db; d.forAlts = d.forAlts == false; pcall(ns.modules.Bags.Refresh, ns.modules.Bags) end },
            { "What you own, on item tooltips", kind = "switch", reload = true,
              note = "Bags, bank and your other characters",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.owned ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.owned = d.owned == false end end },
        } },
        { title = "Floating pills", items = {
            { "Floating text for what you loot", kind = "switch",
              get = function() local d = ns.modules.Loot.db; return d and d.float ~= false end,
              set = function() local d = ns.modules.Loot.db; if d then d.float = d.float == false end end },
            { "Floating pills for experience", kind = "switch",
              get = function() local d = ns.modules.Loot.db; return d and d.xpFloat ~= false end,
              set = function() local d = ns.modules.Loot.db; if d then d.xpFloat = d.xpFloat == false end end },
            { "Floating pills for skill-ups", kind = "switch",
              get = function() local d = ns.modules.Loot.db; return d and d.skillFloat ~= false end,
              set = function() local d = ns.modules.Loot.db; if d then d.skillFloat = d.skillFloat == false end end },
            { "Quest progress as floating pills", kind = "switch", reload = true,
              get = function() local d = ns.modules.Loot.db; return d and d.questFloat ~= false end,
              set = function() local d = ns.modules.Loot.db; if d then d.questFloat = d.questFloat == false end end },
            { "Floating pills rise above your character", kind = "switch",
              note = "Off: from above the minimap",
              get = function() local d = ns.modules.Loot.db; return d and d.floatChar ~= false end,
              set = function() local d = ns.modules.Loot.db; if d then d.floatChar = d.floatChar == false end end },
        } },
    } },
    { key = "quests", title = "Quests and map", groups = {
        { title = "Quests", items = {
            moduleSwitch("Quest tracker", "Tracker"),
            { "Your group's quest progress", kind = "switch", reload = true,
              note = "Others running Meniscus show their counts beside yours in the objectives",
              get = function() return ns.modules.Tracker.db.groupProgress ~= false end,
              set = function() local d = ns.modules.Tracker.db; d.groupProgress = d.groupProgress == false end },
            { "Dot over the quest objective", kind = "switch", reload = true,
              note = "For the quest you focus: right-click it in the objectives, or Focus in the quest log",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.waypoint ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.waypoint = d.waypoint == false end end },
        } },
        { title = "Map and travel", items = {
            moduleSwitch("Minimap", "Minimap"),
            { "Map coordinates", kind = "switch", reload = true,
              get = function() return ns.modules.Skins.db and ns.modules.Skins.db.coords end,
              set = function() local d = ns.modules.Skins.db; if d then d.coords = not d.coords end end },
            { "Flight timer", kind = "switch", reload = true,
              note = "A bar low on the screen; times are learned from your own flights",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.flight ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.flight = d.flight == false end end },
            { "Node memory on the world map", kind = "switch", reload = true,
              note = "Where you picked herbs, mined or opened a chest before",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.nodes ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.nodes = d.nodes == false end end },
            { "Remembered nodes on the minimap too", kind = "switch", reload = true,
              note = "Faint dots; the minimap already shows live nodes while you track them",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.nodesMini == true end,
              set = function() local d = ns.modules.Extras.db; if d then d.nodesMini = not d.nodesMini end end },
        } },
    } },
    { key = "professions", title = "Professions", groups = {
        { title = "Professions", items = {
            { "Nearly capped notice", kind = "switch", reload = true,
              note = "One pill when a profession is within five points of its cap",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.skillNudge ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.skillNudge = d.skillNudge == false end end },
            { "Capped skill warning", kind = "switch", reload = true,
              note = "Each time you use a profession that can't go up until you train it",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.skillCap ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.skillCap = d.skillCap == false end end },
            moduleSwitch("Crafted upgrades between your characters", "Alts",
                "Marks gear a character of yours could craft for another"),
            { "Ask before making what binds to you", kind = "switch",
              note = "Once per recipe each session; the padlock shows either way",
              get = function() local m = ns.modules.Professions; return not (m and m.db and m.db.bindAsk == false) end,
              set = function() local m = ns.modules.Professions; if m and m.db then m.db.bindAsk = m.db.bindAsk == false end end },
            { "What a reagent makes, on its tooltip", kind = "switch", reload = true,
              note = "Who of yours can craft it, and your recipes that use it",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.canMake ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.canMake = d.canMake == false end end },
        } },
    } },
    { key = "chat", title = "Chat and notices", groups = {
        { title = "Chat", items = {
            moduleSwitch("Chat", "Chat"),
            { "Hide other people's crafting in chat", kind = "switch", reload = true,
              note = "\"So-and-so creates X\" from players near you; yours stay",
              get = function() return ns.modules.Chat.db.hideCrafting ~= false end,
              set = function() local d = ns.modules.Chat.db; d.hideCrafting = d.hideCrafting == false end },
            { "Quieter group loot in chat", kind = "switch", reload = true,
              note = "Hides roll choices and others' grey and white loot",
              get = function() return ns.modules.Chat.db.quietLoot ~= false end,
              set = function() local d = ns.modules.Chat.db; d.quietLoot = d.quietLoot == false end },
        } },
        { title = "Marks above the console", items = {
            { "Talent points to spend", kind = "switch", reload = true,
              note = "A quiet mark while you have points waiting; click it for your talents",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.talentMark ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.talentMark = d.talentMark == false end end },
            { "Pet training points to spend", kind = "switch", reload = true,
              note = "Hunters: a mark while your pet can afford a skill; click it",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.petTrainMark ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.petTrainMark = d.petTrainMark == false end end },
            { "Mail waiting", kind = "switch", reload = true,
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.mail ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.mail = d.mail == false end end },
            { "Unanswered whispers", kind = "switch", reload = true,
              note = "Click the mark to reply",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.whisper ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.whisper = d.whisper == false end end },
            { "Durability warning", kind = "switch", reload = true,
              note = "A wrench above the console when gear is at 30% or less",
              get = function() return ns.modules.Extras.db and ns.modules.Extras.db.durability ~= false end,
              set = function() local d = ns.modules.Extras.db; if d then d.durability = d.durability == false end end },
        } },
    } },
    { key = "windows", title = "Windows", groups = {
        { title = "Replacement windows", items = {
            moduleSwitch("Character window", "Character"),
            { "Next upgrade", kind = "switch", note = "An arrow beside the gear slot most worth replacing",
              get = function() local d = ns.modules.Character.db; return not d or d.nextUpgrade ~= false end,
              set = function()
                  local m = ns.modules.Character
                  if m.db then m.db.nextUpgrade = m.db.nextUpgrade == false; pcall(m.Refresh, m) end
              end },
            moduleSwitch("Spellbook", "Spellbook"),
            moduleSwitch("Quest log", "QuestLog"),
            moduleSwitch("NPC dialogs", "Dialogs"),
            moduleSwitch("Loot window and rolls", "Loot"),
            moduleSwitch("Merchant", "Merchant"),
            moduleSwitch("Trainer", "Trainer"),
            moduleSwitch("Mailbox", "Mail"),
            moduleSwitch("Inspect", "Inspect"),
            moduleSwitch("Bestiary", "Bestiary"),
            { "Curios sounds", kind = "switch", feature = "arena",
              note = "Fights, wins, losses and a card found make a sound",
              get = function() local m = ns.modules.Arena; return not (m and m.db and m.db.sounds == false) end,
              set = function()
                  local m = ns.modules.Arena
                  if m and m.db then m.db.sounds = m.db.sounds == false end
              end },
            { "Attributes as bars", kind = "switch",
              note = "The Graph view: stacked bars, not the pentagon",
              get = function() local d = ns.modules.Character.db; return d and d.graphBars == true end,
              set = function()
                  local d = ns.modules.Character.db
                  if d then d.graphBars = not d.graphBars end
                  if ns.modules.Character.ApplyGraphStyle then ns.modules.Character.ApplyGraphStyle() end
              end },
            { "Dialog text types itself out", kind = "switch",
              get = function() return ns.modules.Dialogs.db and ns.modules.Dialogs.db.typewriter end,
              set = function() local d = ns.modules.Dialogs.db; if d then d.typewriter = not d.typewriter end end },
        } },
        { title = "Restyled Blizzard parts", items = {
            moduleSwitch("Tooltips", "Tooltip"),
            { "Stat emblems in item tooltips", kind = "switch",
              note = "Our emblems before Armor, Stamina and the rest",
              get = function() return ns.modules.Tooltip.db.statMarks == true end,
              set = function() local d = ns.modules.Tooltip.db; d.statMarks = d.statMarks ~= true end },
            { "Icons on player tooltips", kind = "dropdown",
              note = "Level, race, class and faction on one line",
              options = function() return { { key = "ours", label = "Meniscus emblems" },
                                            { key = "game", label = "The game's pictures" },
                                            { key = "off", label = "Off (words)" } } end,
              get = function()
                  local d = ns.modules.Tooltip.db
                  return d and (d.tipIcons or (d.icons == false and "off")) or "ours"
              end,
              set = function(k) local d = ns.modules.Tooltip.db; if d then d.tipIcons = k; d.icons = nil end end },
            moduleSwitch("Menus, popups, map and other windows", "Skins"),
            { "Game Options window", kind = "switch", reload = true,
              note = "The frame only; the settings' own controls stay Blizzard's",
              get = function() return ns.modules.Skins.db and ns.modules.Skins.db.options ~= false end,
              set = function()
                  local d = ns.modules.Skins.db
                  if d then d.options = d.options == false end
              end },
            { "Damage meter", kind = "switch", reload = true,
              get = function() return ns.modules.Skins.db and ns.modules.Skins.db.damageMeter ~= false end,
              set = function()
                  local d = ns.modules.Skins.db
                  if d then d.damageMeter = d.damageMeter == false end
              end },
        } },
    } },
    -- Tools for testing and for finding out how the client works. Probes
    -- write into the saved variables, which are only on disk after a reload.
    { key = "debug", title = "Debug", groups = {
        { title = "Version", items = {
            { "Meniscus " .. tostring(ns.version or "?"), kind = "action", action = "Check",
              note = "To update: close the game, double-click Update Meniscus in the addon folder",
              actionLabel = function() return ns.NewerVersion and ns.NewerVersion() and "Update available" or "Check" end,
              run = function() cmd("version", "") end },
        } },
        { title = "Monitor", items = {
            { "Performance monitor", kind = "action", action = "Show / hide", note = "CPU and memory per module",
              run = function() cmd("perf", "") end },
            { "Performance report", kind = "action", action = "Print", note = "The heaviest jobs so far, in chat",
              run = function() cmd("perf", "report") end },
            { "Performance counters", kind = "action", action = "Reset", run = function() cmd("perf", "reset") end },
            { "Time every handler (trace)", kind = "switch", reload = true,
              note = "Finds hidden costs; slows the UI a little. Needs a reload",
              get = function() return MinimalUIDB and MinimalUIDB.perfTrace and true or false end,
              set = function() cmd("perf", "trace") end },
            { "Report a bug", kind = "action", action = "Write",
              note = "Saves your note with where you are and any errors",
              run = function() cmd("bug", "") end },
            { "Saved bug reports", kind = "action", action = "List", run = function() cmd("bug", "list") end },
            { "Lua errors this session", kind = "action", action = "Print", run = function() cmd("errors", "") end },
            { "Reload the UI", kind = "action", action = "Reload", note = "Writes probe results to disk",
              run = function() ReloadUI() end },
        } },
        { title = "Previews", items = {
            { "Level-up banner", kind = "action", action = "Show", run = function() cmd("levelup", "") end },
            { "Loot roll", kind = "action", action = "Show", run = function() cmd("testroll", "") end },
            { "Skill-up pill", kind = "action", action = "Show", run = function() cmd("skillup", "") end },
        } },
        { title = "Probes", items = {
            { "Whatever is under the mouse", kind = "action", action = "In 3 s",
              note = "Click, then hover the thing within 3 seconds",
              run = function()
                  ns:Print("Hover the thing to record; recording in 3 seconds.")
                  C_Timer.After(3, function() cmd("artprobe", "") end)
              end },
            { "Open Blizzard windows", kind = "action", action = "Record", note = "Open the window first",
              run = function() cmd("winprobe", "") end },
            { "Pet mood words", kind = "action", action = "Record", run = function() cmd("moodprobe", "") end },
            { "Target frame", kind = "action", action = "Record", note = "Target something with buffs first",
              run = function() cmd("targetprobe", "") end },
            { "Character window", kind = "action", action = "Record", run = function() cmd("charprobe", "") end },
        } },
    } },
}

-- ── Search ────────────────────────────────────────────────────────────────
-- Type in the box at the top and every setting that fits is listed, under
-- the page and group it lives in, ready to be changed right there.
-- A setting is found by more than its visible words:
--   * its label, its note, and the names of its group and page;
--   * extra words of its own (KEYS): what else people call it, or what they
--     were thinking of when they went looking ("flask", "decurse", "fct");
--   * a small thesaurus (ALSO): a word typed also stands for its near
--     relations, so "hp" finds health and "bag" finds inventory.
-- Every word typed must fit somewhere (in any order); a plural matches its
-- singular.
local KEYS = {
    ["Crafted upgrades between your characters"] = "alts alt twink craft mail gear upgrade tailoring blacksmithing leatherworking",
    ["Font"] = "typeface text letters size",
    ["UI scale"] = "size zoom resolution small big",
    ["Raw mouse input at every login"] = "rawmouse rawMouseEnable console macro sensitivity acceleration camera turning",
    ["Health and power orbs"] = "hp mana rage energy globe ball",
    ["XP bar width"] = "experience level bar",
    ["Fade menu and bag buttons"] = "micro menu hide declutter",
    ["Active profile"] = "character layout copy alt settings",
    ["Reset to defaults"] = "factory wipe start over profile",
    ["Plate behind the bottom row"] = "console panel background dark bar",
    ["Console opacity"] = "transparency transparent alpha see through tray plate background fade dark",
    ["Chat and context panel in the plate"] = "wings chat window damage meter seat",
    ["Minimap between the action bars"] = "dome round map split",
    ["Dock windows above the console"] = "window manager position left right snap",
    ["Player frame"] = "portrait character panel",
    ["Shows"] = "right wing damage meter objectives tracker panel pins pinned recipes materials",
    ["Pet orbs instead of the pet frame"] = "hunter warlock pet health",
    ["With no aura on (paladin)"] = "aura paladin devotion retribution concentration stance row missing forgot reminder warning pulse flash notification",
    ["Your debuffs"] = "debuff curse poison disease magic harmful place where orb health panel visible larger move",
    ["Totems"] = "shaman totem bar timer time left element fire earth water air pet zone area",
    ["Totem effects"] = "shaman totem animation motion pour drain embers bubbles wisps flash still",
    ["Class colour in the mana orb"] = "mana swirl wisp tint color holy shadow gold purple priest paladin warlock subtle clear strong clouds cloudy mist manacolor",
    ["Pet food button"] = "hunter feed happiness",
    ["Mend Pet button"] = "hunter heal pet mend cross revive dead resurrect",
    ["Hide Blizzard's unit frames"] = "default stock player target",
    ["Frame positions"] = "move reset unlock drag",
    ["Nameplates"] = "enemy bars overhead plates",
    ["Party frames"] = "group members stack",
    ["Party members' pets"] = "group pet bar hunter warlock minion health",
    ["Tooltip on target and party frames"] = "unit focus pet hover mouseover group member player info",
    ["Role marks on portraits"] = "tank healer role badge emblem portrait party target",
    ["Quick Cure"] = "dispel decurse decursive cleanse purify poison disease curse magic remove debuff cure chip square pill party",
    ["Healer notes on group frames"] = "weakened soul shield resurrection res rez priest",
    ["3D portraits (target, window headers)"] = "model avatar face",
    ["Quick Buff reminder"] = "rebuff missing buff fortitude pill",
    ["Rebuff when under"] = "expire minutes timer",
    ["Prismatic shimmer on the pill"] = "rainbow chromatic glow halo effect",
    ["Quick Buff key"] = "keybind hotkey bind",
    ["Meniscus action bars"] = "buttons hotbar spells",
    ["Reactive spells above the dome"] = "proc overpower execute riposte revenge counterattack",
    ["Learn which buttons you use"] = "usage tidy unused clutter",
    ["Hearthstone on the map"] = "hearth home inn bind teleport disc rim quickslot",
    ["Potions quickslot"] = "flask elixir bandage healing mana consumable flyout orb disc healthstone warlock create gem",
    ["Food and drink quickslot"] = "eat water bread conjured consumable flyout orb disc mug conjure mage spell",
    ["Professions quickslot"] = "tradeskill craft alchemy cooking first aid enchanting smelting flyout orb disc",
    ["Tracking spells in the professions quickslot"] = "find herbs minerals ore track",
    ["Combat numbers"] = "floating combat text fct sct damage healing scrolling meter",
    ["Only my own hits and heals"] = "mine party others filter damage numbers",
    ["Where your hits show"] = "floating combat text position rail nameplate scrolling fct place character",
    ["My pet's hits"] = "pet minion demon hunter warlock floating combat text damage paw",
    ["Turn on action bars 2 and 3 for a new character"] = "action bar two three extra bars enable show bottom left right multibar",
    ["In combat: the console's top edge turns red"] = "combat indicator in combat fighting status swords out of combat edge line",
    ["Sale value on loot pills"] = "vendor price worth coin gold silver copper loot pill junk grey white sell",
    ["Bring a ring to mid-screen when it is running out"] = "seal shout recast ring centre center middle screen expire running out warning",
    ["A ring's flash"] = "seal shout recast ring flash pulse blink reminder remind notice loud quiet strong soft run out",
    ["A critical heal"] = "heal healing crit critical celebrate celebration rescue save saved low health near death rays rings motes sparkle pizazz cheer",
    ["Recast ring for seals and shouts"] = "seal battle shout timer duration recast reapply refresh buff ring slice dice shield",
    ["Stat emblems in item tooltips"] = "icon stat armor stamina strength agility intellect spirit tooltip compare comparison item",
    ["Fishing pole on and off by itself"] = "fishing rod pole equip auto swap weapon fish",
    ["Tracking back on after you die"] = "find herbs minerals track death resurrect revive minimap tracking restore",
    ["Heals on you, with the numbers"] = "floating combat text fct incoming healing healed heal received iridescent",
    ["Sparks on criticals"] = "floating combat text fct crit critical celebrate particles glitter effect",
    ["Criticals on a pill"] = "floating combat text fct crit critical capsule background visible",
    ["Number size"] = "floating combat text fct bigger larger scale visible damage",
    ["Shade behind numbers"] = "floating combat text fct shadow backdrop contrast visible readable dark",
    ["Damage type beside the number"] = "school fire frost shadow nature arcane holy physical icon floating combat text",
    ["What you take, on the health orb"] = "incoming hits dodge parry block floating text",
    ["Aggro ring on the health orb"] = "threat pull tank warning",
    ["Rare alert"] = "silver dragon elite spawn sound ping",
    ["Meniscus bags"] = "inventory backpack containers",
    ["Meniscus bank"] = "vault storage",
    ["Layout"] = "one bag combined separate cards inventory",
    ["Red wash on what you can't use"] = "unusable cannot equip wrong class plate mail level requirement skill red tint bags",
    ["Cheapest to throw away, when bags are full"] = "destroy delete junk inventory full discard vendor value",
    ["What you own, on item tooltips"] = "count alts bank inventory how many",
    ["Floating text for what you loot"] = "pickup items pills",
    ["Floating pills for experience"] = "xp gain kill",
    ["Floating pills for skill-ups"] = "profession level skill gain",
    ["Quest progress as floating pills"] = "objective count kills collected",
    ["Quest tracker"] = "objectives list corner watch",
    ["Your group's quest progress"] = "party share counts objectives",
    ["Dot over the quest objective"] = "waypoint arrow direction navigation focus gps marker",
    ["Minimap"] = "map round dome",
    ["Map coordinates"] = "location position xy",
    ["Flight timer"] = "taxi flight path gryphon wind rider travel time",
    ["Node memory on the world map"] = "herb ore mining gather spots dots chest treasure deposit vein",
    ["Attributes as bars"] = "graph pentagon radar stats chart character inspect strength",
    ["Remembered nodes on the minimap too"] = "herb ore mining gather",
    ["Nearly capped notice"] = "skill trainer train limit",
    ["Capped skill warning"] = "skill trainer train limit maxed",
    ["What a reagent makes, on its tooltip"] = "recipe used in craft materials crafted by who makes alt",
    ["Ask before making what binds to you"] = "soulbound bind on pickup bop confirm craft create warning padlock question dialog",
    ["Chat"] = "tabs edit box messages",
    ["Hide other people's crafting in chat"] = "spam creates filter tradeskill",
    ["Quieter group loot in chat"] = "spam rolls need greed filter",
    ["Mail waiting"] = "letter mailbox icon notice",
    ["Pet training points to spend"] = "hunter pet beast training tp unspent reminder skills teach",
    ["Talent points to spend"] = "unspent talents reminder level up notice tree",
    ["Unanswered whispers"] = "tell dm message reply notice",
    ["Durability warning"] = "repair broken armor gear wrench",
    ["Character window"] = "paper doll gear equipment stats",
    ["Spellbook"] = "abilities spells book",
    ["Quest log"] = "quests list",
    ["NPC dialogs"] = "gossip quest giver talk conversation",
    ["Loot window and rolls"] = "need greed pass corpse",
    ["Merchant"] = "vendor shop buy sell repair",
    ["Trainer"] = "learn spells class train",
    ["Mailbox"] = "mail letters send",
    ["Inspect"] = "other players gear",
    ["Next upgrade"] = "gear priority weakest slot item level evaluator advice",
    ["Curios sounds"] = "arena audio noise mute quiet silent volume cards deck boss fight battle",
    ["Bestiary"] = "creatures mobs monsters health levels abilities journal npc npcs vendor vendors trainer flight master innkeeper non-hostile",
    ["Dialog text types itself out"] = "typewriter animation quest text",
    ["Tooltips"] = "hover info box",
    ["Icons on player tooltips"] = "class race faction alliance horde compact pictures hover",
    ["Menus, popups, map and other windows"] = "skin restyle dropdown friends guild",
    ["Performance monitor"] = "fps lag cpu memory slow",
    ["Report a bug"] = "problem issue broken feedback",
    ["Lua errors this session"] = "bug crash problem log",
}
local ALSO = {
    hp = "health orb", life = "health", mana = "power orb", rage = "power orb", energy = "power orb",
    dmg = "damage", dps = "damage", fct = "combat numbers", sct = "combat numbers", crit = "combat numbers",
    aura = "buff", auras = "buff", debuff = "cure buff", dispel = "cure", cleanse = "cure", decurse = "cure",
    inventory = "bag", backpack = "bag", container = "bag", vendor = "merchant", shop = "merchant",
    xp = "experience", exp = "experience", level = "experience", map = "minimap dome", minimap = "map dome",
    mini = "minimap", waypoint = "dot", arrow = "dot", gps = "dot", tracker = "objectives quest", objective = "quest",
    herb = "node", ore = "node", mining = "node", herbalism = "node", gather = "node", chest = "node", treasure = "node",
    craft = "profession", tradeskill = "profession", prof = "profession", skill = "profession",
    flask = "potion", elixir = "potion", bandage = "potion", heal = "potion cure", consumable = "potion food",
    eat = "food", drink = "food", water = "food", flyout = "quickslot", orb = "orbs quickslot", slot = "quickslot",
    keybind = "key", hotkey = "key", bind = "key", shortcut = "key", raid = "group party", party = "group",
    whisper = "whispers", tell = "whispers", dm = "whispers", pm = "whispers", message = "chat whispers",
    mail = "mailbox", letter = "mail", pet = "hunter", hunter = "pet", threat = "aggro", tank = "aggro",
    nameplate = "nameplates", plate = "nameplates console", unitframe = "unit frames", portrait = "portraits",
    avatar = "portraits", skin = "restyled styling", theme = "restyled styling font", style = "restyled styling",
    color = "appearance", colour = "appearance", size = "scale font", big = "scale", small = "scale",
    reset = "defaults positions", default = "defaults", wipe = "defaults", alt = "profile", character = "profile",
    fps = "performance", lag = "performance", cpu = "performance", memory = "performance", slow = "performance",
    error = "errors bug", crash = "errors bug", broken = "bug", issue = "bug", update = "version",
    loot = "loot pills", roll = "loot rolls", money = "merchant", gold = "merchant", repair = "durability merchant",
    travel = "flight", taxi = "flight", fly = "flight", rare = "rare alert", spam = "chat",
    hide = "fade restyled", move = "positions unlock", drag = "positions unlock", unlock = "positions",
    notification = "marks notice", alert = "warning notice", warn = "warning", sound = "alert",
}
local index
local function buildIndex()
    index = {}
    for _, pg in ipairs(PAGES) do
        for _, g in ipairs(pg.groups) do
            for _, item in ipairs(g.items) do
                local label = tostring(item[1] or "")
                local hay = (label .. " " .. tostring(item.note or "") .. " " .. g.title .. " " .. pg.title .. " "
                    .. (KEYS[label] or "") .. " " .. tostring(item.keys or "")):lower()
                index[#index + 1] = { item = item, page = pg.title, group = g.title, label = label:lower(), hay = hay }
            end
        end
    end
end
-- Does one typed word fit this setting? Itself, its singular, or any of
-- the words it also stands for.
local function fits(e, word)
    if e.hay:find(word, 1, true) then return true end
    if #word > 3 and word:sub(-1) == "s" and e.hay:find(word:sub(1, -2), 1, true) then return true end
    local also = ALSO[word] or (word:sub(-1) == "s" and ALSO[word:sub(1, -2)])
    if also then
        for alt in also:gmatch("%S+") do
            if e.hay:find(alt, 1, true) then return true end
        end
    end
    return false
end
local found = {}
local function search(query)
    if not index then buildIndex() end
    for i = #found, 1, -1 do found[i] = nil end
    local words = {}
    for w in query:lower():gmatch("[%w']+") do words[#words + 1] = w end
    if #words == 0 then return found end
    -- Those whose own label carries the first word come first; otherwise
    -- the settings keep the order of the pages.
    for pass = 1, 2 do
        for _, e in ipairs(index) do
            local inLabel = e.label:find(words[1], 1, true) ~= nil
            if (pass == 1) == inLabel then
                local ok = true
                for _, w in ipairs(words) do
                    if not fits(e, w) then ok = false break end
                end
                if ok then found[#found + 1] = e end
            end
        end
    end
    return found
end

-- ── Panel ─────────────────────────────────────────────────────────────────
local panel
local pageFrames, navButtons = {}, {}
local searchBox, results, searchBusy

local function showPage(key)
    closeMenu()
    if results then results:Hide() end
    for k, f in pairs(pageFrames) do f:SetShown(k == key) end
    for _, b in ipairs(navButtons) do b.on = (b.key == key); b:Repaint() end
    MinimalUIDB.panelPage = key
    -- Picking a page ends a search.
    if searchBox and (searchBox:GetText() or "") ~= "" then
        searchBusy = true
        searchBox:SetText("")
        searchBusy = false
    end
end

-- The page the panel should be on when nothing else says (the saved one,
-- if it still exists: pages have been renamed).
local function homePage()
    local key = MinimalUIDB.panelPage
    -- (No page ever picked: a new install opens on the guide.)
    if (key == nil or key == "guide") and pageFrames.guide then return "guide" end
    for _, pg in ipairs(PAGES) do if pg.key == key then return key end end
    return PAGES[1].key
end

-- Search results: the settings that fit, each a working row, under a line
-- naming where it lives ("Bars  ·  Quickslots on the minimap"). Rows are
-- made the first time a setting turns up and kept, so typing builds
-- nothing twice.
local RESULT_MAX = 40
local function buildResults(parent)
    local view = CreateFrame("Frame", nil, parent)
    view:SetPoint("TOPLEFT", parent, "TOPLEFT", CONTENT_X, -PAD - 34)
    local viewH = H - PAD * 2 - 34 - 16 -- (stops above the foot line of hints)
    view:SetSize(CONTENT_W + 10, viewH)
    view:SetClipsChildren(true)
    local f = CreateFrame("Frame", nil, view)
    f:SetSize(CONTENT_W, viewH)
    local thumb = view:CreateTexture(nil, "OVERLAY")
    thumb:SetWidth(3)
    thumb:SetColorTexture(T.textDim[1], T.textDim[2], T.textDim[3], 0.55)
    local offset, over, total = 0, 0, 0
    local function place()
        f:ClearAllPoints()
        f:SetPoint("TOPLEFT", view, "TOPLEFT", 0, offset)
        thumb:SetShown(over > 0)
        if over > 0 then
            local th = math.max(24, viewH * viewH / total)
            thumb:SetHeight(th)
            thumb:ClearAllPoints()
            thumb:SetPoint("TOPRIGHT", view, "TOPRIGHT", -1, -(viewH - th) * (offset / over))
        end
    end
    view:EnableMouseWheel(true)
    view:SetScript("OnMouseWheel", function(_, d)
        closeMenu()
        offset = math.max(0, math.min(over, offset - d * 40))
        place()
    end)
    local empty = text(f, 12, false, T.textDim)
    empty:SetPoint("TOPLEFT", f, "TOPLEFT", 4, -4)
    empty:SetWidth(CONTENT_W - 8)
    empty:SetJustifyH("LEFT")
    local heads, cards, shown = {}, {}, {}
    function view:Fill(query)
        for _, r in ipairs(shown) do r:Hide() end
        for i = #shown, 1, -1 do shown[i] = nil end
        for _, h in ipairs(heads) do h:Hide() end
        for _, c in ipairs(cards) do c:Hide() end
        local list = search(query)
        local y, n = 0, 0
        local where, card, ry
        local function closeCard()
            if card then card:SetHeight(-ry); y = y + ry - 16 end
        end
        for i, e in ipairs(list) do
            if i > RESULT_MAX then break end
            local here = e.page .. "  \194\183  " .. e.group
            if here ~= where then
                closeCard()
                where = here
                n = n + 1
                local h = heads[n]
                if not h then h = text(f, 10, true, T.textDim); heads[n] = h end
                h:ClearAllPoints()
                h:SetPoint("TOPLEFT", f, "TOPLEFT", 4, y)
                h:SetText(here)
                h:Show()
                y = y - 16
                card = cards[n]
                if not card then
                    card = CreateFrame("Frame", nil, f)
                    card:SetWidth(CONTENT_W)
                    roundedRect(card, -6, 0, 12, unpack(CARD))
                    cards[n] = card
                end
                card:ClearAllPoints()
                card:SetPoint("TOPLEFT", f, "TOPLEFT", 0, y)
                card:Show()
                ry = 0
            end
            local row = e.row
            if not row then
                row = makeRow(card, e.item, ry, true)
                e.row = row
            end
            row:SetParent(card)
            row:ClearAllPoints()
            row:SetPoint("TOPLEFT", card, "TOPLEFT", 0, ry)
            row:SetPoint("TOPRIGHT", card, "TOPRIGHT", 0, ry)
            row:Show()
            if row.Refresh then pcall(row.Refresh, row) end
            shown[#shown + 1] = row
            ry = ry - row:GetHeight()
        end
        closeCard()
        if #list == 0 then
            empty:SetText("Nothing fits \"" .. query .. "\". Try another word for it: what it does, or where you see it.")
            empty:Show()
        elseif #list > RESULT_MAX then
            empty:ClearAllPoints()
            empty:SetPoint("TOPLEFT", f, "TOPLEFT", 4, y)
            empty:SetText((#list - RESULT_MAX) .. " more: add a word to narrow it down.")
            empty:Show()
            y = y - 20
        else
            empty:Hide()
        end
        if #list == 0 then
            empty:ClearAllPoints()
            empty:SetPoint("TOPLEFT", f, "TOPLEFT", 4, -4)
        end
        total = -y
        f:SetHeight(math.max(total, viewH))
        over = math.max(0, total - viewH)
        offset = 0
        place()
    end
    view:Hide()
    return view
end

-- A page is a clipped viewport with its content inside; when the content is
-- taller than the window it scrolls with the mouse wheel, and a slim thumb
-- on the right shows where you are.
local function buildPage(parent, page)
    local view = CreateFrame("Frame", nil, parent)
    view:SetPoint("TOPLEFT", parent, "TOPLEFT", CONTENT_X, -PAD - 34)
    local viewH = H - PAD * 2 - 34 - 16 -- (stops above the foot line of hints)
    view:SetSize(CONTENT_W + 10, viewH)
    view:SetClipsChildren(true)
    local f = CreateFrame("Frame", nil, view)
    f:SetPoint("TOPLEFT", view, "TOPLEFT", 0, 0)
    f:SetSize(CONTENT_W, viewH)
    local y = 0
    for _, g in ipairs(page.groups) do
        local h = text(f, 10, true, T.textDim)
        h:SetPoint("TOPLEFT", f, "TOPLEFT", 4, y)
        h:SetText(g.title)
        y = y - 16
        local card = CreateFrame("Frame", nil, f)
        card:SetPoint("TOPLEFT", f, "TOPLEFT", 0, y)
        card:SetWidth(CONTENT_W)
        roundedRect(card, -6, 0, 12, unpack(CARD))
        local ry = 0
        for i, item in ipairs(g.items) do
            local row = makeRow(card, item, ry, i == #g.items)
            ry = ry - row:GetHeight()
        end
        card:SetHeight(-ry)
        y = y + ry - 16
    end
    local total = -y
    f:SetHeight(math.max(total, viewH))
    local over = math.max(0, total - viewH)
    if over > 0 then
        local thumb = view:CreateTexture(nil, "OVERLAY")
        thumb:SetWidth(3)
        thumb:SetColorTexture(T.textDim[1], T.textDim[2], T.textDim[3], 0.55)
        local th = math.max(24, viewH * viewH / total)
        thumb:SetHeight(th)
        local offset = 0
        local function place()
            f:ClearAllPoints()
            f:SetPoint("TOPLEFT", view, "TOPLEFT", 0, offset)
            thumb:ClearAllPoints()
            thumb:SetPoint("TOPRIGHT", view, "TOPRIGHT", -1, -(viewH - th) * (offset / over))
        end
        view:EnableMouseWheel(true)
        view:SetScript("OnMouseWheel", function(_, d)
            closeMenu()
            offset = math.max(0, math.min(over, offset - d * 40))
            place()
        end)
        place()
    end
    view:Hide()
    return view
end

-- ── The guide (0.1.823) ───────────────────────────────────────────────────
-- Asked for: "a tutorial page for the addon to explain terms, functionality,
-- features, etc, to be part of /men". What it SAYS is in Guide.lua
-- (`ns.GUIDE`); this is the page: the first entry of the sidebar, set apart
-- from the settings pages. A dropdown picks the topic (the player's rule: a
-- choice among ways is a dropdown), and the topic's cards scroll under it.
-- A card may carry an emblem, a command (a click puts it in the chat box,
-- as far as the first thing left to fill in) and a pill that opens the
-- settings page it speaks of. A topic marked `list` is one card of terms.
-- The cards are a pool, filled again for each topic: their heights come
-- from the wrapped words and are measured at every fill, since the typeface
-- can be changed in the settings.
local GUIDE_BODY = { 0.80, 0.80, 0.84, 1 }
local PAGE_TITLE = {}
for _, pg in ipairs(PAGES) do PAGE_TITLE[pg.key] = pg.title end
-- A setting of a feature that is on the shelf (`feature = "name"` on its
-- row; Core.lua, `ns.FEATURES`) is not on its page, and so not found by
-- the search either.
function ns.ShelveSettings(pages, isOn)
    for _, pg in ipairs(pages) do
        for _, g in ipairs(pg.groups or {}) do
            local items = g.items
            for i = items and #items or 0, 1, -1 do
                if type(items[i]) == "table" and items[i].feature and not isOn(items[i].feature) then table.remove(items, i) end
            end
        end
    end
end
local function featureOn(name) return ns.Feature ~= nil and ns.Feature(name) end
-- (Once the saved file is read, where Core.lua has `ns.Shelve`: this
-- machine may have the feature switched on for itself. No page is built
-- before that.)
if ns.Shelve then ns.Shelve(function() ns.ShelveSettings(PAGES, featureOn) end) else ns.ShelveSettings(PAGES, featureOn) end

-- What of a command goes in the chat box: up to the first thing the player
-- has to fill in or choose ("/men bug <what went wrong>" gives "/men bug ",
-- "/men bags combined | separate" gives "/men bags ").
local function typed(c)
    local cut = c:find("[<%[]")
    if cut then return c:sub(1, cut - 1) end
    local bar = c:find(" | ", 1, true)
    if bar then return (c:sub(1, bar - 1):gsub("%S+$", "")) end
    return c
end
ns.GuideTyped = typed

-- The topic a typed word means: its key, a word of its title, or a word of
-- one of its cards' titles ("/men guide roster").
local function guideTopic(word)
    local g = ns.GUIDE
    word = ((word or ""):gsub("^%s+", ""):gsub("%s+$", "")):lower()
    if type(g) ~= "table" or word == "" then return nil end
    for i, tp in ipairs(g) do if tp.key == word then return i end end
    for i, tp in ipairs(g) do if tp.title:lower():find(word, 1, true) then return i end end
    -- (a topic that explains before a list of terms: "roster" means Your
    -- characters, not its line among the words)
    for pass = 1, 2 do
        for i, tp in ipairs(g) do
            if (tp.list and 2 or 1) == pass then
                for _, cd in ipairs(tp.cards) do
                    if cd[1]:lower():find(word, 1, true) then return i end
                end
            end
        end
    end
    return nil
end
ns.GuideTopic = guideTopic

local function buildGuide(view)
    local viewH = H - PAD * 2 - 34 - 16
    view:SetSize(CONTENT_W + 10, viewH)
    local topics = ns.GUIDE
    local INNER = CONTENT_W - 24

    -- Guide.lua is a new file: after an update taken with /reload alone the
    -- game has not read it yet.
    if type(topics) ~= "table" or #topics == 0 then
        local c = CreateFrame("Frame", nil, view)
        c:SetPoint("TOPLEFT", view, "TOPLEFT", 0, 0)
        c:SetSize(CONTENT_W, 78)
        roundedRect(c, -6, 0, 12, unpack(CARD))
        local t = text(c, 12, true)
        t:SetPoint("TOPLEFT", 12, -11)
        t:SetText("One restart needed")
        local b = text(c, 11, false, GUIDE_BODY)
        b:SetPoint("TOPLEFT", 12, -32)
        b:SetWidth(INNER)
        b:SetJustifyH("LEFT")
        b:SetWordWrap(true)
        b:SetText("The guide came with an update that added a file, and the game reads a new file only when it starts. Quit the game and start it again; reloading the interface is not enough.")
        return
    end

    local BAR = 32
    local clipH = viewH - BAR
    local clip = CreateFrame("Frame", nil, view)
    clip:SetPoint("TOPLEFT", view, "TOPLEFT", 0, -BAR)
    clip:SetSize(CONTENT_W + 10, clipH)
    clip:SetClipsChildren(true)
    local f = CreateFrame("Frame", nil, clip)
    f:SetSize(CONTENT_W, clipH)
    local thumb = clip:CreateTexture(nil, "OVERLAY")
    thumb:SetWidth(3)
    thumb:SetColorTexture(T.textDim[1], T.textDim[2], T.textDim[3], 0.55)
    local offset, over, total = 0, 0, 0
    local function place()
        f:ClearAllPoints()
        f:SetPoint("TOPLEFT", clip, "TOPLEFT", 0, offset)
        thumb:SetShown(over > 0)
        if over > 0 then
            local th = math.max(24, clipH * clipH / total)
            thumb:SetHeight(th)
            thumb:ClearAllPoints()
            thumb:SetPoint("TOPRIGHT", clip, "TOPRIGHT", -1, -(clipH - th) * (offset / over))
        end
    end
    clip:EnableMouseWheel(true)
    clip:SetScript("OnMouseWheel", function(_, d)
        closeMenu()
        offset = math.max(0, math.min(over, offset - d * 40))
        place()
    end)

    local function wrapped(fs, w)
        fs:SetWidth(w)
        fs:SetJustifyH("LEFT")
        fs:SetJustifyV("TOP")
        fs:SetWordWrap(true)
        fs:SetSpacing(2)
    end
    local function tall(fs) return math.max(12, math.ceil(fs:GetStringHeight() or 12)) end

    -- A card: emblem and title, the words, and under them the command (left)
    -- and the way to the settings page (right).
    local cards = {}
    local function card(i)
        local c = cards[i]
        if c then return c end
        c = CreateFrame("Frame", nil, f)
        c:SetWidth(CONTENT_W)
        roundedRect(c, -6, 0, 12, unpack(CARD))
        c.icon = c:CreateTexture(nil, "ARTWORK")
        c.icon:SetSize(16, 16)
        c.icon:SetPoint("TOPLEFT", 12, -10)
        c.icon:SetVertexColor(unpack(T.accent))
        c.title = text(c, 12, true)
        c.body = text(c, 11, false, GUIDE_BODY)
        c.body:SetPoint("TOPLEFT", 12, -32)
        wrapped(c.body, INNER)
        local k = CreateFrame("Button", nil, c)
        k:SetHeight(18)
        roundedRect(k, -5, 0, 9, 0.065, 0.065, 0.075, 1)
        k.fs = text(k, 10, false, T.textDim)
        k.fs:SetPoint("LEFT", 9, 0)
        k:SetScript("OnEnter", function(self) self.fs:SetTextColor(unpack(T.text)) end)
        k:SetScript("OnLeave", function(self) self.fs:SetTextColor(unpack(T.textDim)) end)
        k:SetScript("OnClick", function(self)
            local open = ChatFrameUtil and ChatFrameUtil.OpenChat or ChatFrame_OpenChat
            if open and self.say then pcall(open, self.say) end
        end)
        c.cmd = k
        c.link = ns.Pill(c, "", function(self)
            if self.page then showPage(self.page) end
        end, { h = 18, font = 10, pad = 20 })
        cards[i] = c
        return c
    end

    -- A list topic: one card, a term and what it means on each line.
    local TERM_W = 86
    local listCard
    local rows = {}
    local function row(i)
        local r = rows[i]
        if r then return r end
        if not listCard then
            listCard = CreateFrame("Frame", nil, f)
            listCard:SetWidth(CONTENT_W)
            listCard:SetPoint("TOPLEFT", f, "TOPLEFT", 0, 0)
            roundedRect(listCard, -6, 0, 12, unpack(CARD))
        end
        r = {}
        r.term = text(listCard, 11, true)
        r.def = text(listCard, 11, false, GUIDE_BODY)
        wrapped(r.def, INNER - TERM_W)
        r.line = listCard:CreateTexture(nil, "ARTWORK")
        r.line:SetColorTexture(T.border[1], T.border[2], T.border[3], 0.6)
        r.line:SetHeight(1)
        rows[i] = r
        return r
    end

    local cur = 1
    local dd, count, nextPill
    local function fill()
        local tp = topics[cur]
        for _, c in ipairs(cards) do c:Hide() end
        if listCard then listCard:Hide() end
        local y = 0
        if tp.list then
            local ry = -5
            for i, cd in ipairs(tp.cards) do
                local r = row(i)
                r.term:ClearAllPoints()
                r.term:SetPoint("TOPLEFT", listCard, "TOPLEFT", 12, ry - 7)
                r.term:SetText(cd[1])
                r.def:ClearAllPoints()
                r.def:SetPoint("TOPLEFT", listCard, "TOPLEFT", 12 + TERM_W, ry - 7)
                r.def:SetText(cd[2])
                local h = tall(r.def) + 14
                r.line:ClearAllPoints()
                r.line:SetPoint("TOPLEFT", listCard, "TOPLEFT", 12, ry - h)
                r.line:SetPoint("TOPRIGHT", listCard, "TOPRIGHT", -12, ry - h)
                r.term:Show()
                r.def:Show()
                r.line:SetShown(i < #tp.cards)
                r.y, r.h = ry, h
                ry = ry - h
            end
            for i = #tp.cards + 1, #rows do
                rows[i].term:Hide()
                rows[i].def:Hide()
                rows[i].line:Hide()
            end
            listCard:SetHeight(-ry + 5)
            listCard:Show()
            y = ry - 5 - 8
        else
            for i, cd in ipairs(tp.cards) do
                local c = card(i)
                c:ClearAllPoints()
                c:SetPoint("TOPLEFT", f, "TOPLEFT", 0, y)
                c.icon:SetShown(cd.icon ~= nil)
                if cd.icon then c.icon:SetTexture(MEDIA .. cd.icon .. ".tga") end
                c.title:ClearAllPoints()
                c.title:SetPoint("LEFT", c, "TOPLEFT", cd.icon and 34 or 12, -18)
                c.title:SetText(cd[1])
                c.body:SetText(cd[2])
                local h = 32 + tall(c.body)
                local where = cd.page and PAGE_TITLE[cd.page]
                if cd.cmd then
                    c.cmd.fs:SetText(cd.cmd)
                    c.cmd:SetWidth((c.cmd.fs:GetStringWidth() or 0) + 18)
                    c.cmd.say = typed(cd.cmd)
                    c.cmd:ClearAllPoints()
                    c.cmd:SetPoint("TOPLEFT", c, "TOPLEFT", 12, -(h + 8))
                end
                c.cmd:SetShown(cd.cmd ~= nil)
                if where then
                    c.link.page = cd.page
                    c.link:SetLabel("Settings: " .. where)
                    c.link:ClearAllPoints()
                    c.link:SetPoint("TOPRIGHT", c, "TOPRIGHT", -12, -(h + 8))
                end
                c.link:SetShown(where ~= nil)
                if cd.cmd or where then h = h + 8 + 18 end
                h = h + 11
                c.h = h
                c:SetHeight(h)
                c:Show()
                y = y - h - 8
            end
        end
        local nx = topics[cur + 1]
        if nx then
            nextPill:SetLabel("Next: " .. nx.title)
            nextPill:ClearAllPoints()
            nextPill:SetPoint("TOPRIGHT", f, "TOPRIGHT", 0, y - 2)
            y = y - 2 - 22 - 6
        end
        nextPill:SetShown(nx ~= nil)
        total = -y
        f:SetHeight(math.max(total, clipH))
        over = math.max(0, total - clipH)
        offset = 0
        place()
        count:SetText(cur .. " of " .. #topics)
        dd:Refresh()
    end

    local function show(key)
        closeMenu()
        cur = 1
        for i, tp in ipairs(topics) do if tp.key == key then cur = i end end
        MinimalUIDB.guideTopic = topics[cur].key
        fill()
    end

    local OPTS = {}
    for i, tp in ipairs(topics) do OPTS[i] = { key = tp.key, label = tp.title } end
    dd = ns.Dropdown(view, {
        options = function() return OPTS end,
        get = function() return topics[cur].key end,
        set = show,
        h = 22, font = 11, minW = 190, menuW = 220,
    })
    dd:SetPoint("TOPLEFT", view, "TOPLEFT", 0, -2)
    count = text(view, 10, false, T.textDim)
    count:SetPoint("RIGHT", view, "TOPRIGHT", -12, -13)
    nextPill = ns.Pill(f, "", function() show(topics[cur + 1] and topics[cur + 1].key) end, { h = 22, font = 11, pad = 24 })

    view.Topic = show
    view.guide = { cards = cards, rows = rows, clip = clip, content = f, dropdown = dd, count = count, next = nextPill,
        cur = function() return cur end, extent = function() return total, clipH, over, offset end }
    view:SetScript("OnShow", function() show(MinimalUIDB.guideTopic) end)
end

local function build()
    local p = CreateFrame("Frame", "MinimalUIPanel", UIParent)
    p:SetFrameStrata("FULLSCREEN_DIALOG")
    p:SetSize(W, H)
    p:SetPoint("CENTER")
    p:EnableMouse(true)
    p:SetMovable(true)
    p:SetClampedToScreen(true)
    p:RegisterForDrag("LeftButton")
    p:SetScript("OnDragStart", p.StartMoving)
    p:SetScript("OnDragStop", p.StopMovingOrSizing)
    table.insert(UISpecialFrames, "MinimalUIPanel")

    roundedRect(p, -8, 0, 14, T.border[1], T.border[2], T.border[3], 1)
    roundedRect(p, -7, 1, 13, 0.07, 0.07, 0.08, 0.98)

    -- Sidebar: slightly darker column with its own rounded left edge.
    local side = CreateFrame("Frame", nil, p)
    side:SetPoint("TOPLEFT", 1, -1)
    side:SetPoint("BOTTOMLEFT", 1, 1)
    side:SetWidth(SIDE_W)
    roundedRect(side, -6, 0, 13, 0.05, 0.05, 0.06, 1)
    local sep = p:CreateTexture(nil, "BORDER")
    sep:SetColorTexture(T.border[1], T.border[2], T.border[3], 0.9)
    sep:SetWidth(1)
    sep:SetPoint("TOPLEFT", side, "TOPRIGHT", 0, 0)
    sep:SetPoint("BOTTOMLEFT", side, "BOTTOMRIGHT", 0, 0)

    local title = text(side, 16, true)
    title:SetPoint("TOPLEFT", 18, -PAD)
    title:SetText("Meniscus")
    local dot = side:CreateTexture(nil, "OVERLAY")
    dot:SetSize(6, 6)
    dot:SetPoint("LEFT", title, "RIGHT", 6, 0)
    dot:SetTexture(MEDIA .. "rounded.tga")
    dot:SetVertexColor(unpack(T.accent))

    -- The guide: first, and set apart from the settings pages by a hairline.
    -- Built under pcall into a frame made here: the settings must open
    -- whatever happens in it (`MinimalUIDB.guidefail` says what did).
    local GUIDE_ROOM = 0
    do
        local view = CreateFrame("Frame", nil, p)
        view:SetPoint("TOPLEFT", p, "TOPLEFT", CONTENT_X, -PAD - 34)
        view:Hide()
        local ok, err = pcall(buildGuide, view)
        MinimalUIDB.guidefail = (not ok) and tostring(err) or nil
        if ok then
            local b = pill(side, SIDE_W - 24, "Guide")
            b.key = "guide"
            b.dim = true
            b.text:ClearAllPoints()
            b.text:SetPoint("LEFT", 14, 0)
            b:SetPoint("TOPLEFT", side, "TOPLEFT", 12, -PAD - 34)
            b:SetScript("OnClick", function(self) showPage(self.key) end)
            b:Repaint()
            table.insert(navButtons, b)
            pageFrames.guide = view
            local rule = side:CreateTexture(nil, "ARTWORK")
            rule:SetColorTexture(T.border[1], T.border[2], T.border[3], 0.9)
            rule:SetHeight(1)
            rule:SetPoint("TOPLEFT", side, "TOPLEFT", 16, -PAD - 34 - 24 - 5)
            rule:SetPoint("TOPRIGHT", side, "TOPRIGHT", -16, -PAD - 34 - 24 - 5)
            GUIDE_ROOM = 35
        end
    end

    for i, page in ipairs(PAGES) do
        local b = pill(side, SIDE_W - 24, page.title)
        b.key = page.key
        b.dim = true
        b.text:ClearAllPoints()
        b.text:SetPoint("LEFT", 14, 0)
        b:SetPoint("TOPLEFT", side, "TOPLEFT", 12, -PAD - 34 - GUIDE_ROOM - (i - 1) * 27)
        b:SetScript("OnClick", function(self) showPage(self.key) end)
        b:Repaint()
        table.insert(navButtons, b)
        pageFrames[page.key] = buildPage(p, page)
    end

    -- Sidebar foot: frame unlock + reload (lights up when a change needs it).
    local reload = pill(side, SIDE_W - 24, "Reload UI")
    reload:SetPoint("BOTTOMLEFT", side, "BOTTOMLEFT", 12, PAD)
    reload:SetScript("OnClick", function() ReloadUI() end)
    local unlock = pill(side, SIDE_W - 24, "Unlock frames")
    unlock:SetPoint("BOTTOMLEFT", reload, "TOPLEFT", 0, 8)
    unlock:SetScript("OnClick", function()
        cmd(UF().unlocked and "lock" or "unlock")
        ns:RefreshPanel()
    end)
    p.reload, p.unlock = reload, unlock

    -- Page title + close.
    local pageTitle = text(p, 15, true)
    pageTitle:SetPoint("TOPLEFT", CONTENT_X + 4, -PAD)
    p.pageTitle = pageTitle

    -- Search: a rounded field at the top right, beside the close button.
    results = buildResults(p)
    local box = CreateFrame("EditBox", nil, p)
    box:SetAutoFocus(false)
    box:SetSize(190, 22)
    box:SetPoint("TOPRIGHT", p, "TOPRIGHT", -44, -12)
    box:SetTextInsets(10, 10, 0, 0)
    ns:SetFont(box, 11, "")
    box:SetTextColor(unpack(T.text))
    roundedRect(box, -8, 0, 11, T.border[1], T.border[2], T.border[3], 1)
    roundedRect(box, -7, 1, 10, 0.05, 0.05, 0.06, 1)
    local hint = text(box, 11, false, T.textDim)
    hint:SetPoint("LEFT", 10, 0)
    hint:SetText("Search settings")
    box:SetScript("OnEscapePressed", function(self)
        -- Esc: first clears the search, then (empty) lets go of the box.
        if (self:GetText() or "") ~= "" then self:SetText("") else self:ClearFocus() end
    end)
    box:SetScript("OnEnterPressed", function(self) self:ClearFocus() end)
    box:SetScript("OnEditFocusGained", function() hint:Hide() end)
    box:SetScript("OnEditFocusLost", function(self) hint:SetShown((self:GetText() or "") == "") end)
    box:SetScript("OnTextChanged", function(self)
        local q = (self:GetText() or ""):gsub("^%s+", ""):gsub("%s+$", "")
        hint:SetShown(q == "" and not self:HasFocus())
        if searchBusy then return end
        if q == "" then
            showPage(homePage())
            return
        end
        closeMenu()
        for _, f in pairs(pageFrames) do f:Hide() end
        for _, b in ipairs(navButtons) do b.on = false; b:Repaint() end
        results:Show()
        results:Fill(q)
        p.pageTitle:SetText("Search")
    end)
    if ns.SearchX then ns.SearchX.Add(box) end
    searchBox = box
    local close = CreateFrame("Button", nil, p)
    close:SetSize(22, 22)
    close:SetPoint("TOPRIGHT", -12, -12)
    local cmask = close:CreateMaskTexture()
    cmask:SetTexture(CIRCLE, "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
    cmask:SetSize(20, 20); cmask:SetPoint("CENTER")
    local cbg = close:CreateTexture(nil, "BACKGROUND")
    cbg:SetSize(20, 20); cbg:SetPoint("CENTER")
    cbg:SetColorTexture(0.16, 0.16, 0.18, 1)
    cbg:AddMaskTexture(cmask)
    local xs = {}
    for i, q in ipairs({ { -1, 1, 1, -1 }, { -1, -1, 1, 1 } }) do
        local l = close:CreateLine(nil, "ARTWORK")
        l:SetThickness(1.5)
        l:SetStartPoint("CENTER", close, q[1] * 4, q[2] * 4)
        l:SetEndPoint("CENTER", close, q[3] * 4, q[4] * 4)
        l:SetColorTexture(unpack(T.textDim))
        xs[i] = l
    end
    close:SetScript("OnEnter", function()
        cbg:SetColorTexture(unpack(T.accent))
        for _, l in ipairs(xs) do l:SetColorTexture(unpack(TEXT_DARK)) end
    end)
    close:SetScript("OnLeave", function()
        cbg:SetColorTexture(0.16, 0.16, 0.18, 1)
        for _, l in ipairs(xs) do l:SetColorTexture(unpack(T.textDim)) end
    end)
    close:SetScript("OnClick", function() p:Hide() end)

    local foot = text(p, 10, false, T.textDim)
    foot:SetPoint("BOTTOMLEFT", p, "BOTTOMLEFT", CONTENT_X + 4, 12)
    foot:SetText("Shift while dragging skips snapping   ·   /men help lists commands")

    p:SetScript("OnShow", function()
        showPage(homePage())
        ns:RefreshPanel()
    end)
    p:SetScript("OnHide", closeMenu)
    p:Hide()
    return p
end

function ns:RefreshPanel()
    if not panel then return end
    for _, c in ipairs(controls) do if c.Refresh then pcall(c.Refresh, c) end end
    for _, pg in ipairs(PAGES) do
        if pageFrames[pg.key] and pageFrames[pg.key]:IsShown() then panel.pageTitle:SetText(pg.title) end
    end
    if pageFrames.guide and pageFrames.guide:IsShown() then panel.pageTitle:SetText("Guide") end
    local u = UF()
    panel.unlock.text:SetText(u and u.unlocked and "Lock frames" or "Unlock frames")
    panel.unlock.on = u and u.unlocked or false
    panel.unlock:Repaint()
    panel.reload.accent = ns.needsReload or false
    panel.reload:Repaint()
end

local origShowPage = showPage
showPage = function(key)
    origShowPage(key)
    ns:RefreshPanel()
end

function ns:TogglePanel(show)
    panel = panel or build()
    if show == nil then show = not panel:IsShown() end
    panel:SetShown(show)
end

-- /men guide [topic]: the settings window on its guide page, at the topic a
-- word names (its key, a word of its title or of one of its cards' titles).
ns.commands.guide = function(rest)
    local i = guideTopic(rest)
    if i then MinimalUIDB.guideTopic = ns.GUIDE[i].key end
    MinimalUIDB.panelPage = "guide"
    ns:TogglePanel(true)
    showPage(homePage()) -- (the window was open already: its OnShow did not run)
    local g = pageFrames.guide
    if g and g.Topic then g.Topic(MinimalUIDB.guideTopic) end
    if not g then
        ns:Print("The guide could not be built: " .. tostring(MinimalUIDB.guidefail))
    elseif not i and (rest or ""):find("%S") and ns.GUIDE then
        local keys = {}
        for n, tp in ipairs(ns.GUIDE) do keys[n] = tp.key end
        ns:Print("No guide topic for that word. Topics: " .. table.concat(keys, ", "))
    end
end

-- Minimap addon compartment (see AddonCompartmentFunc in the TOC).
function MinimalUI_OnAddonCompartmentClick()
    ns:TogglePanel()
end

-- Esc > Options > AddOns > Meniscus: a stub page with an "Open panel" pill.
local reg = CreateFrame("Frame")
reg:RegisterEvent("PLAYER_LOGIN")
reg:SetScript("OnEvent", function()
    if not (Settings and Settings.RegisterCanvasLayoutCategory) then return end
    pcall(function()
        local c = CreateFrame("Frame")
        local t = text(c, 16, true)
        t:SetPoint("TOPLEFT", 16, -16)
        t:SetText("Meniscus")
        local open = pill(c, 140, "Open panel")
        open:SetPoint("TOPLEFT", 16, -48)
        open:SetScript("OnClick", function()
            if SettingsPanel and SettingsPanel:IsShown() then HideUIPanel(SettingsPanel) end
            ns:TogglePanel(true)
        end)
        local cat = Settings.RegisterCanvasLayoutCategory(c, "Meniscus")
        Settings.RegisterAddOnCategory(cat)
    end)
end)

-- /men help
ns.commands.help = function()
    local lines = {
        "/men  open the settings panel",
        "/men guide [topic]  the guide: what the words mean and what each part does (a word picks the topic: /men guide roster)",
        "/men unlock | lock | reset  move frames / restore positions",
        "/men party attach | detach | test",
        "/men blizz  toggle Blizzard unit frames",
        "/men petorbs | petgrid  pet orbs instead of the pet frame / show empty pet action slots",
        "/men cheer [save]  show a critical heal as it is drawn; save: on someone near death",
        "/men rawmouse [on | off]  turn raw mouse input on at every login",
        "/men manacolor [percent | reset]  how much colour the class colour in the mana orb has",
        "/men debuffs [orb | panel]  where your debuffs stand: over the health orb, or in the character panel",
        "/men aura [flash | pulse | off | test]  a paladin with no aura on: how the aura row warns; test: see it for a few seconds",
        "/men bandage [forget]  the wait after a bandage as learned from the game; forget: learn it again",
        "/men totems [area | panel | orbs | plain | fx]  shamans: where the totems sit, as orbs or plain, effects on / off",
        "/men winprobe [clear]  record the Blizzard window that is open, for restyling",
        "/men version  your version, and whether a newer one has been seen on another player",
        "/men defaults  put every setting back to a new install's (asks first)",
        "/men scale  set the game's UI scale to 0.65, the one the layout is designed for (asks first)",
        "/men tidy  spells on your bars you haven't cast in your last 4 days of play, with a button to take each off",
        "/men record on | off | clear | mark <words>  development: write down everything that happens, to study later",
        "/men reactive add <spell> | remove <spell>  your own spells for the spot above the dome (shown only while usable)",
        "/men skillup  show a sample skill-up pill",
        "/men combatprobe  record what the client reveals in combat (also recorded on its own)",
        "/men bug <what went wrong>  save a bug report (on its own: a box to type in; list / clear)",
        "/men blizzopts  the game's Options window without our skin (and back); needs a reload",
        "/men windows  window docking on / off (reload)",
        "/men levelup  preview the level-up banner",
        "/men dotpin [force]  a trial: the quest dot on a map pin at the focused quest's spot (again to end it)",
        "/men figure off | on  the figure on another character of yours' sheet, or its class emblem",
        "/men dotshow  the quest dot over the world: hidden for now (broken by a game patch); this shows it again",
        "/men dotforce  the quest dot, when shown: kept visible and placed by Meniscus (the default), or left to the game",
        "/men pins  your pinned recipes and what each still needs (/men pins clear unpins all)",
        "/men alts  your characters on file (/men alts forget <name> takes one off; forget alone clears this realm's)",
        "/men roster old  the Roster tab as the list it was (/men roster new: the reworked view)",
        "/men cmpcols [old | new]  the comparison card's gains and losses: words in one column (new), or where the game put them (old); says what was done",
        "/men spellswin [old | new]  the game's talents and spells window: left to the game (new), or shown and hidden by Meniscus as before 0.1.824; says what happened",
        "/men cure show [disease | poison | curse | magic]  a sample of the cure pill and a chip, for 12 seconds",
        "/men bestiary  what you have learned of the creatures you have met, and of whoever you have talked to",
        "/men bestiary export  set your records down for sharing (then Share Bestiary.bat)",
        { "arena", "/men curios  your deck of cards found in the world: build a party, set its rules, venture into a zone" },
        { "arena", "/men curios sounds  its sounds on or off" },
        "/men bestiary hp <number>  your target's full health, as its frame shows it (replaces the estimate)",
        "/men notes [all]  what changed in the last ten versions (all: every version with notes)",
        "/men taintscan  lists which of the game's bar values carry this addon's mark (for the 'action blocked' reports); /reload after",
        "/men anchorflag old | new  whether the game's Edit Mode flag is taken down after our own moves of its frames (says what happened)",
        "/men lowwarn [share | off]  for a try: in a fight, show a self buff as running low with this share of its time left (0.9: once a tenth has gone); /reload after",
        "/men oneplace [old | new]  in a fight: your weapon enchant in your self buff's place, or on its own pill",
        "/men poll old | new  the game's own signals for menus and group range, beside our looking (says how often each spoke)",
        "/men cast kick old | new  whether a cast can be interrupted: from the game's unseen bar, or asked of the game (says what happened)",
        "/men bestiary meter old | new  after a fight: read as before 0.1.706, or each enemy asked of the game's meter (says what was learned)",
        "/men blizzbank  the game's own bank window beside ours (and away again)",
        "/men perf trace  time every handler, for finding hidden costs (reload; run again to stop)",
        "/men lab  development: small test marks under your combat numbers, and measurements written down (reload)",
        "/men artprobe [clear]  record what the thing under the mouse is drawn with",
        "/men console [wings]  dark plate behind the bottom row; wings = seat chat and damage meter in it",
        "/men dome [move | reset]  round minimap on the action bar; move = drag it",
        "/men dome fix [seconds]  re-align the minimap's tooltips with its dots now",
        "/men noportrait  no player frame: your portrait moves to the console's character panel",
        "/men orbs  toggle orbs      /men actionbars  toggle bar styling (reload)",
        "/men char | bags [combined|separate] | spells | quests  open windows / bag layout",
        "/men portrait [reset | <zoom|dist|x|z|facing|pop|fidget> <n>]",
        "/men portrait tune  window to fit the camera for your target's race and gender",
        "/men portrait fit <x|z|dist> <n>  camera for your target's race and gender (yourself with no player targeted); fit clear",
        "/men profile [use | copy | delete <name>]  layouts per character",
        "/men font | orbcolor | rage | energy [drip] | mana [fsr|burst] | combo | reloadbtn | minimap | keyring | errors | chat",
        "/men probe | charprobe | keyprobe [KEY] | under | deepprobe <Frame>  diagnostics",
        "/men perf [report | reset | gc]  resource monitor",
        "/men prof blizz  switch between Meniscus and Blizzard professions windows",
    }
    -- (a line given as { feature, words } is said only while that feature
    -- is on: Core.lua, `ns.FEATURES`)
    for _, l in ipairs(lines) do
        if type(l) ~= "table" then ns:Print(l)
        elseif featureOn(l[1]) then ns:Print(l[2]) end
    end
end
