local _, ns = ...
local CreateFrame = ns.CreateFrame
local T = ns.Theme

-- Character window: Meniscus's own replacement for Blizzard's character
-- screen (Character, Reputation and Skills tabs). Opening the character
-- screen any normal way (C / U / K keys, micro menu) opens this instead.
-- Other Blizzard tabs (honor, pet, currency) still open Blizzard's window, and
-- `/men blizzchar` opens Blizzard's character screen on demand.
--
--   header   name (class color), "Level 60 Race Class · Guild", item level pill
--   gear     rounded tiles (quality ring, item level, durability bar,
--            cooldowns) around a drag-to-rotate model on a soft spotlight
--   stats    attribute tiles + resistance chips + collapsible stat sections (buffed values
--            green, debuffed red)
--   rep      pill bars colored by standing, collapsible headers, click to watch
--   skills   pill bars with rank / max

local C = ns:NewModule("Character", { enabled = true, collapsed = {} })

local MEDIA = "Interface/AddOns/Meniscus/Media/"
local CIRCLE = "Interface/CharacterFrame/TempPortraitAlphaMask"
-- Header band (ns.SHELL_H), then tabs, a hairline, and the pages.
local TABS_Y = (ns.SHELL_H or 92) + 12
local PAGE_TOP = TABS_Y + 38
local W, H = 720, 480 - 96 + PAGE_TOP
local TILE, GAP = 38, 6
local FILL = { 0.06, 0.06, 0.07, 0.97 }
local CARD = { 0.10, 0.10, 0.115, 0.9 }
local PILL_ON = { 0.86, 0.86, 0.89, 1 }
local PILL_OFF = { 0.13, 0.13, 0.15, 0.95 }
local PILL_HOVER = { 0.20, 0.20, 0.23, 1 }
local TEXT_DARK = { 0.08, 0.08, 0.09, 1 }
local GREEN, RED = { 0.40, 0.85, 0.45, 1 }, { 0.95, 0.40, 0.40, 1 }

local LEFT_SLOTS = { "Head", "Neck", "Shoulder", "Back", "Chest", "Shirt", "Tabard", "Wrist" }
local RIGHT_SLOTS = { "Hands", "Waist", "Legs", "Feet", "Finger0", "Finger1", "Trinket0", "Trinket1" }
local WEAPON_SLOTS = { "MainHand", "SecondaryHand", "Ranged", "Ammo" }
local NO_ILVL = { Shirt = true, Tabard = true, Ammo = true }

local REACTION = {
    { 0.80, 0.25, 0.25 }, { 0.85, 0.35, 0.25 }, { 0.90, 0.50, 0.25 }, { 0.90, 0.80, 0.30 },
    { 0.40, 0.80, 0.40 }, { 0.30, 0.75, 0.60 }, { 0.30, 0.60, 0.95 }, { 0.70, 0.50, 1.00 },
}
local REACTION_NAME = { "Hated", "Hostile", "Unfriendly", "Neutral", "Friendly", "Honored", "Revered", "Exalted" }

-- ── Small helpers ─────────────────────────────────────────────────────────
local function secret(v) return issecretvalue and issecretvalue(v) end

local call = ns.Call

-- Format a number for display; secret values pass straight through (SetText
-- accepts them), nil means "don't show this row".
local function fmt(v, pattern)
    if v == nil then return nil end
    if secret(v) then return v end
    if type(v) ~= "number" then return tostring(v) end
    return pattern and string.format(pattern, v) or tostring(v)
end

local function plain(...)
    for i = 1, select("#", ...) do
        local v = select(i, ...)
        if v == nil or secret(v) or type(v) ~= "number" then return false end
    end
    return true
end

-- A stat row's value into its text. (0.1.802, reported with a screenshot:
-- in a fight the sheet read "Speed 1.9130001068115", and the long figure
-- pushed its label down to three dots. The player's own figures are hidden
-- values in a fight; a hidden number given to SetText is written out in
-- full. The game's own formatted write takes hidden numbers and rounds
-- them: SetFormattedText is "AllowedWhenTainted" in the game's notes.) A
-- row whose value is hidden carries its pattern, and a second value where
-- the pattern takes two.
local function setValue(fs, d)
    if d.pattern and pcall(fs.SetFormattedText, fs, d.pattern, d.value, d.value2) then return end
    fs:SetText(d.value)
end
-- What a figure was when it could last be worked out (out of a fight), by
-- unit and row: for rows that need sums or comparisons, which hidden
-- numbers do not allow.
local HELD = {}

local function buffColor(pos, neg)
    if plain(neg) and neg < 0 then return RED end
    if plain(pos) and pos > 0 then return GREEN end
end

local function text(parent, size, bold, color)
    local fs = parent:CreateFontString(nil, "OVERLAY")
    ns:SetFont(fs, size, "", bold)
    fs:SetTextColor(unpack(color or T.text))
    return fs
end

local function circle(parent, size, layer, sub)
    local mask = parent:CreateMaskTexture()
    mask:SetTexture(CIRCLE, "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
    mask:SetSize(size, size)
    local t = parent:CreateTexture(nil, layer or "ARTWORK", nil, sub)
    t:SetSize(size, size)
    t:AddMaskTexture(mask)
    mask:SetPoint("CENTER", t, "CENTER")
    return t
end

local function itemLevel(link)
    if not link then return end
    local f = (C_Item and C_Item.GetDetailedItemLevelInfo) or _G.GetDetailedItemLevelInfo
    local lvl = call(f, link)
    if plain(lvl) and lvl > 0 then return lvl end
    if C_Item and C_Item.GetItemInfo then
        local l = select(4, call(C_Item.GetItemInfo, link))
        if plain(l) and l > 0 then return l end
    end
end

-- ── Window ────────────────────────────────────────────────────────────────
local win, pages, tabButtons = nil, {}, {}

local function savePos()
    local p, _, rp, x, y = win:GetPoint(1)
    C.db.pos = { p, rp, x, y }
end

local PILL_OPTS = { h = 22, pad = 28, minW = 60, dimIdle = true }
local function pillButton(parent, label, onClick)
    return ns.Pill(parent, label, onClick, PILL_OPTS)
end

local function closeButton(parent)
    local b = CreateFrame("Button", nil, parent)
    b:SetSize(22, 22)
    local bg = circle(b, 20, "BACKGROUND")
    bg:SetPoint("CENTER")
    bg:SetColorTexture(0.16, 0.16, 0.18, 1)
    local lines = {}
    for i, pts in ipairs({ { -1, 1, 1, -1 }, { -1, -1, 1, 1 } }) do
        local l = b:CreateLine(nil, "ARTWORK")
        l:SetThickness(1.5)
        l:SetStartPoint("CENTER", b, pts[1] * 4, pts[2] * 4)
        l:SetEndPoint("CENTER", b, pts[3] * 4, pts[4] * 4)
        l:SetColorTexture(unpack(T.textDim))
        lines[i] = l
    end
    b:SetScript("OnEnter", function()
        bg:SetColorTexture(unpack(T.accent))
        for _, l in ipairs(lines) do l:SetColorTexture(unpack(TEXT_DARK)) end
    end)
    b:SetScript("OnLeave", function()
        bg:SetColorTexture(0.16, 0.16, 0.18, 1)
        for _, l in ipairs(lines) do l:SetColorTexture(unpack(T.textDim)) end
    end)
    b:SetScript("OnClick", function() win:Hide() end)
    return b
end

-- ── Scrolling list (stats, reputation, skills) ───────────────────────────
-- Fixed pool of rows; data is a flat array of
--   { kind = "header", text, collapsed, onClick, indent }
--   { kind = "stat",   label, value, color, tooltip }
--   { kind = "pair",   a, b }   two stats side by side (each as a "stat")
-- A header may carry glyph = a Media icon: it is then drawn with that icon
-- and a hairline running out to the right, instead of the chevron.
--   { kind = "bar",    label, min, max, value, text, color, onClick, tooltip, indent, active }
local function chevron(row, collapsed, x)
    local a, b = row.chev[1], row.chev[2]
    x = x or 10
    if collapsed then
        a:SetStartPoint("LEFT", row, x - 2, 4); a:SetEndPoint("LEFT", row, x + 2, 0)
        b:SetStartPoint("LEFT", row, x + 2, 0); b:SetEndPoint("LEFT", row, x - 2, -4)
    else
        a:SetStartPoint("LEFT", row, x - 4, 2); a:SetEndPoint("LEFT", row, x, -2)
        b:SetStartPoint("LEFT", row, x, -2); b:SetEndPoint("LEFT", row, x + 4, 2)
    end
end

local function makeRow(list, i)
    local row = CreateFrame("Button", nil, list)
    row:SetHeight(list.rowH)
    row:SetPoint("TOPLEFT", list, "TOPLEFT", 0, -(i - 1) * list.rowH)
    row:SetPoint("TOPRIGHT", list, "TOPRIGHT", -8, -(i - 1) * list.rowH)
    row:RegisterForClicks("LeftButtonUp")
    row.hl = ns.RoundedRect(row, -8, 0, 6, 1, 1, 1, 0)
    row.chev = {}
    for k = 1, 2 do
        local l = row:CreateLine(nil, "ARTWORK")
        l:SetThickness(1.5)
        l:SetColorTexture(unpack(T.textDim))
        row.chev[k] = l
    end
    row.label = text(row, 11)
    row.label:SetJustifyH("LEFT")
    row.label:SetWordWrap(false)
    row.value = text(row, 11)
    row.value:SetPoint("RIGHT", row, "RIGHT", -8, 0)
    row.value:SetJustifyH("RIGHT")
    row.value:SetWordWrap(false) -- (held at both ends when it is too long for its row: cut, not folded)
    if list.barW then
        row.bar = ns:CreatePillBar(row, list.barW, 12)
        row.bar:SetPoint("RIGHT", row, "RIGHT", -8, 0)
        row.bar.text = row.bar:CreateText(9, nil, true)
        row.bar.text:SetPoint("CENTER", row.bar, "CENTER", 0, 0)
    end
    row.icon = row:CreateTexture(nil, "ARTWORK")
    row.icon:SetSize(16, 16)
    row.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    local iconMask = row:CreateMaskTexture()
    iconMask:SetTexture(MEDIA .. "rounded.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
    iconMask:SetAllPoints(row.icon)
    row.icon:AddMaskTexture(iconMask)
    row:SetScript("OnEnter", function(self)
        local d = self.data
        if not d then return end
        if d.onClick or d.tooltip then self.hl(1, 1, 1, 0.05) end
        if d.tooltip then
            ns.TipAnchor(self)
            d.tooltip(GameTooltip)
            GameTooltip:Show()
        end
    end)
    row:SetScript("OnLeave", function(self) self.hl(1, 1, 1, 0); GameTooltip:Hide() end)
    row:SetScript("OnClick", function(self) if self.data and self.data.onClick then self.data.onClick() end end)
    row.glyph = row:CreateTexture(nil, "ARTWORK")
    row.glyph:SetSize(14, 14)
    row.glyph:SetPoint("LEFT", row, "LEFT", 2, 0)
    row.glyph:Hide()
    row.rule = row:CreateTexture(nil, "ARTWORK")
    row.rule:SetHeight(1)
    row.rule:SetColorTexture(T.border[1], T.border[2], T.border[3], 1)
    row.rule:Hide()
    return row
end

-- The two halves of a "pair" row: each its own hover and tooltip.
local function pairCells(row)
    if row.cells then return row.cells end
    row.cells = {}
    for i = 1, 2 do
        local c = CreateFrame("Button", nil, row)
        c.hl = ns.RoundedRect(c, -8, 0, 6, 1, 1, 1, 0)
        c.label = text(c, 11, false, T.textDim)
        c.label:SetPoint("LEFT", c, "LEFT", 3, 0)
        c.label:SetJustifyH("LEFT")
        c.label:SetWordWrap(false)
        c.value = text(c, 11, true)
        c.value:SetPoint("RIGHT", c, "RIGHT", -3, 0)
        c.value:SetJustifyH("RIGHT")
        c.label:SetPoint("RIGHT", c.value, "LEFT", -4, 0)
        -- A faint line under each, as a ledger has.
        local under = c:CreateTexture(nil, "BACKGROUND")
        under:SetHeight(1)
        under:SetPoint("BOTTOMLEFT", 2, 0); under:SetPoint("BOTTOMRIGHT", -2, 0)
        under:SetColorTexture(1, 1, 1, 0.045)
        c:SetScript("OnEnter", function(self)
            local d = self.data
            if not (d and d.tooltip) then return end
            self.hl(1, 1, 1, 0.05)
            ns.TipAnchor(self)
            d.tooltip(GameTooltip)
            GameTooltip:Show()
        end)
        c:SetScript("OnLeave", function(self) self.hl(1, 1, 1, 0); GameTooltip:Hide() end)
        row.cells[i] = c
    end
    return row.cells
end

-- Which of a row's two texts gives way when both do not fit: true (and the
-- label's width) when the label is a short one, under half the row's room,
-- and the value is what runs over. Anything not a plain number: no.
function C.RowCut(lw, vw, rw, indent)
    if not (plain(lw, vw, rw)) or rw < 60 or lw <= 0 then return false end
    local room = rw - 36 - (indent or 0)
    if lw + vw > room and lw <= room * 0.5 then return true, lw end
    return false
end

local function fillRow(row, d)
    row.data = d
    row.hl(1, 1, 1, 0)
    if not d then row:Hide(); return end
    row:Show()
    local indent = d.indent or 0
    row.label:ClearAllPoints()
    if row.bar then row.bar:Hide() end
    row.value:Hide()
    row.chev[1]:Hide(); row.chev[2]:Hide()
    row.icon:Hide()
    row.glyph:Hide(); row.rule:Hide()
    if row.cells then row.cells[1]:Hide(); row.cells[2]:Hide() end
    if d.kind == "pair" then
        row.label:SetText("")
        local cells = pairCells(row)
        local rw = row:GetWidth()
        if not rw or rw < 20 then rw = (row:GetParent():GetWidth() or 240) - 8 end
        local w = (rw - 8) / 2 -- two cells and an 8 gap between them
        for i = 1, 2 do
            local c, s = cells[i], (i == 1) and d.a or d.b
            c.data = s
            c.hl(1, 1, 1, 0)
            if s then
                c:ClearAllPoints()
                c:SetPoint("LEFT", row, "LEFT", (i - 1) * (w + 8), 0)
                c:SetSize(w, row:GetHeight())
                c.label:SetText(s.label)
                setValue(c.value, s)
                c.value:SetTextColor(unpack(s.color or T.text))
                c:Show()
            end
        end
        return
    end
    if d.kind == "header" and d.glyph then
        local dim = d.collapsed and 0.55 or 1
        row.glyph:SetTexture(MEDIA .. d.glyph)
        row.glyph:SetVertexColor(0.72 * dim, 0.72 * dim, 0.76 * dim, 1)
        row.glyph:Show()
        ns:SetFont(row.label, 10, "", true)
        row.label:SetTextColor(T.textDim[1] * dim, T.textDim[2] * dim, T.textDim[3] * dim)
        row.label:SetPoint("LEFT", row, "LEFT", 22, 0)
        row.label:SetText(d.text)
        row.rule:ClearAllPoints()
        row.rule:SetPoint("LEFT", row, "LEFT", 22 + row.label:GetStringWidth() + 8, 0)
        row.rule:SetPoint("RIGHT", row, "RIGHT", -2, 0)
        row.rule:Show()
        return
    end
    if d.icon and d.kind ~= "header" then
        row.icon:SetTexture(d.icon)
        row.icon:ClearAllPoints()
        row.icon:SetPoint("LEFT", row, "LEFT", 20 + indent, 0)
        row.icon:Show()
        indent = indent + 22
    end
    if d.kind == "header" then
        ns:SetFont(row.label, 11, "", true)
        row.label:SetTextColor(unpack(T.text))
        row.label:SetPoint("LEFT", row, "LEFT", 20 + indent, 0)
        row.label:SetPoint("RIGHT", row, "RIGHT", -8, 0)
        row.label:SetText(d.text)
        if d.onClick then
            chevron(row, d.collapsed)
            row.chev[1]:Show(); row.chev[2]:Show()
        end
    elseif d.kind == "stat" then
        ns:SetFont(row.label, 11, "")
        row.label:SetTextColor(unpack(d.labelColor or T.textDim))
        row.label:SetPoint("LEFT", row, "LEFT", 20 + indent, 0)
        if d.wide then row.label:SetPoint("RIGHT", row, "RIGHT", -8, 0) end -- (a sentence: cut at the row's end)
        if d.folded ~= nil then -- (a row that opens: the bestiary's creatures of one name)
            chevron(row, d.folded, 12 + indent)
            row.chev[1]:Show(); row.chev[2]:Show()
        end
        row.label:SetText(d.label)
        row.value:Show()
        setValue(row.value, d)
        -- (a long label is cut short of the value: it ran over it, 0.1.582;
        -- a short label beside a value too long for the row keeps its
        -- place and the VALUE is cut: "Eats" was squeezed out, 0.1.882)
        row.value:ClearAllPoints()
        row.value:SetPoint("RIGHT", row, "RIGHT", -8, 0)
        if not d.wide then
            -- (the game's width of the words as they would be with nothing cut, where it has the call)
            local full = row.value.GetUnboundedStringWidth or row.value.GetStringWidth
            local cutValue, lw = C.RowCut(call(full, row.label), call(full, row.value), call(row.GetWidth, row), indent)
            if cutValue then
                row.label:SetPoint("RIGHT", row, "LEFT", 20 + indent + lw + 2, 0)
                row.value:SetPoint("LEFT", row.label, "RIGHT", 8, 0)
            else
                row.label:SetPoint("RIGHT", row.value, "LEFT", -8, 0)
            end
        end
        row.value:SetTextColor(unpack(d.color or T.text))
    else -- bar
        ns:SetFont(row.label, 11, "", d.active)
        row.label:SetTextColor(unpack(d.active and T.accent or T.text))
        row.label:SetPoint("LEFT", row, "LEFT", 20 + indent, 0)
        row.label:SetPoint("RIGHT", row.bar, "LEFT", -10, 0)
        row.label:SetText(d.label)
        row.bar:Show()
        row.bar.bar:SetMinMaxValues(d.min or 0, d.max or 1)
        row.bar.bar:SetValue(d.value or 0)
        local c = d.color or T.accent
        row.bar.bar:SetStatusBarColor(c[1], c[2], c[3], 1)
        row.bar:SetRingColor(c[1] * 0.6, c[2] * 0.6, c[3] * 0.6, 1)
        row.bar.text:SetText(d.text or "")
    end
end

local function makeList(parent, w, h, rowH, barW)
    local L = CreateFrame("Frame", nil, parent)
    L:SetSize(w, h)
    L.h = h
    L.rowH, L.barW, L.rows, L.data, L.offset = rowH, barW, {}, {}, 0
    L.visible = math.floor(h / rowH)
    for i = 1, L.visible do L.rows[i] = makeRow(L, i) end
    L.thumb = L:CreateTexture(nil, "OVERLAY")
    L.thumb:SetWidth(3)
    L.thumb:SetColorTexture(T.border[1] + 0.1, T.border[2] + 0.1, T.border[3] + 0.1, 1)
    L.empty = text(L, 11, false, T.textDim)
    L.empty:SetPoint("TOP", L, "TOP", 0, -40)
    L.empty:SetText("Nothing to show yet.")
    L:EnableMouseWheel(true)
    L:SetScript("OnMouseWheel", function(self, delta) self:SetOffset(self.offset - delta * 3) end)
    function L:SetOffset(o)
        self.empty:SetShown(#self.data == 0)
        local maxO = math.max(0, #self.data - self.visible)
        self.offset = math.max(0, math.min(o, maxO))
        for i, row in ipairs(self.rows) do
            if i > self.visible then break end
            fillRow(row, self.data[i + self.offset])
        end
        if #self.data > self.visible then
            local th = self.h * self.visible / #self.data
            self.thumb:SetHeight(th)
            self.thumb:ClearAllPoints()
            self.thumb:SetPoint("TOPRIGHT", self, "TOPRIGHT", 0, -(self.h - th) * self.offset / maxO)
            self.thumb:Show()
        else
            self.thumb:Hide()
        end
    end
    function L:SetData(data) self.data = data; self:SetOffset(self.offset) end
    -- Another height (0.1.874, the pet's card): rows are made as they are
    -- first needed and the ones past the new height emptied.
    function L:SetHigh(nh)
        if not (type(nh) == "number" and nh > 0) or nh == self.h then return end
        self.h = nh
        self:SetHeight(nh)
        self.visible = math.floor(nh / self.rowH)
        for i = #self.rows + 1, self.visible do self.rows[i] = makeRow(self, i) end
        for i, row in ipairs(self.rows) do row:SetShown(i <= self.visible) end
        self:SetOffset(self.offset)
    end
    return L
end
C.MakeList = makeList -- (the bestiary's two lists)

-- ── Gear tiles ────────────────────────────────────────────────────────────
local tiles = {}

local function updateTile(b)
    local id = b.slot
    local tex = GetInventoryItemTexture("player", id)
    if tex then
        b.icon:SetTexture(tex)
        b.icon:SetDesaturated(IsInventoryItemLocked and IsInventoryItemLocked(id) or false)
        b.icon:SetAlpha(1)
    else
        b.icon:SetTexture(b.empty)
        b.icon:SetDesaturated(true)
        b.icon:SetAlpha(0.3)
    end
    local q = tex and GetInventoryItemQuality("player", id)
    local c = plain(q) and q >= 2 and ITEM_QUALITY_COLORS and ITEM_QUALITY_COLORS[q]
    if c then b.ring(c.r, c.g, c.b, 1) else b.ring(T.border[1], T.border[2], T.border[3], 1) end

    b.lvl = tex and not NO_ILVL[b.slotName] and itemLevel(GetInventoryItemLink("player", id)) or nil
    b.ilvl:SetText(b.lvl and string.format("%d", b.lvl) or "")

    local cur, max = call(GetInventoryItemDurability, id)
    local pct = tex and plain(cur, max) and max > 0 and cur / max
    if pct and pct < 0.5 then
        b.duraBg:Show(); b.dura:Show()
        b.dura:SetWidth(math.max(1, (TILE - 8) * pct))
        if pct < 0.2 then b.dura:SetColorTexture(unpack(RED)) else b.dura:SetColorTexture(0.95, 0.80, 0.30, 1) end
    else
        b.duraBg:Hide(); b.dura:Hide()
    end

    if b.slotName == "Ammo" then
        -- Only real ammunition has a count: an empty slot, or one holding
        -- something that isn't a projectile, still reports 1.
        local item = tex and call(GetInventoryItemID, "player", id)
        local class = plain(item) and item > 0 and C_Item and C_Item.GetItemInfoInstant
            and select(6, call(C_Item.GetItemInfoInstant, item))
        local n = class == ((Enum and Enum.ItemClass and Enum.ItemClass.Projectile) or 6)
            and call(GetInventoryItemCount, "player", id)
        b.count:SetText(plain(n) and n > 0 and n or "")
    end

    local start, dur, enable = call(GetInventoryItemCooldown, "player", id)
    if tex and plain(start, dur) and dur > 0 and enable ~= 0 and enable ~= false then
        b.cd:SetCooldown(start, dur)
    else
        b.cd:Clear()
    end
end

local function makeTile(parent, slotName)
    local id, empty = call(GetInventorySlotInfo, slotName .. "Slot")
    if not id then return end
    local b = CreateFrame("Button", nil, parent)
    b:SetSize(TILE, TILE)
    b.slot, b.empty, b.slotName = id, empty, slotName
    b.ring = ns.RoundedRect(b, -8, 0, 7, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(b, -7, 1, 6, unpack(FILL))
    local mask = b:CreateMaskTexture()
    mask:SetTexture(MEDIA .. "rounded.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
    mask:SetPoint("TOPLEFT", 2, -2)
    mask:SetPoint("BOTTOMRIGHT", -2, 2)
    b.icon = b:CreateTexture(nil, "ARTWORK")
    b.icon:SetAllPoints(mask)
    b.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    b.icon:AddMaskTexture(mask)
    local hl = b:CreateTexture(nil, "HIGHLIGHT")
    hl:SetAllPoints(mask)
    hl:SetColorTexture(1, 1, 1, 0.12)
    hl:AddMaskTexture(mask)

    b.cd = CreateFrame("Cooldown", nil, b, "CooldownFrameTemplate")
    b.cd:SetAllPoints(mask)
    pcall(b.cd.SetDrawEdge, b.cd, false)

    local over = CreateFrame("Frame", nil, b)
    over:SetAllPoints()
    over:SetFrameLevel(b.cd:GetFrameLevel() + 1)
    b.ilvl = over:CreateFontString(nil, "OVERLAY")
    ns:SetFont(b.ilvl, 9, "OUTLINE", true)
    b.ilvl:SetPoint("TOPRIGHT", b, "TOPRIGHT", -3, -3)
    b.count = over:CreateFontString(nil, "OVERLAY")
    ns:SetFont(b.count, 9, "OUTLINE", true)
    b.count:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", -3, 3)
    b.duraBg = over:CreateTexture(nil, "OVERLAY", nil, 1)
    b.duraBg:SetPoint("BOTTOMLEFT", b, "BOTTOMLEFT", 4, 4)
    b.duraBg:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", -4, 4)
    b.duraBg:SetHeight(3)
    b.duraBg:SetColorTexture(0, 0, 0, 0.8)
    b.dura = over:CreateTexture(nil, "OVERLAY", nil, 2)
    b.dura:SetPoint("BOTTOMLEFT", b.duraBg, "BOTTOMLEFT")
    b.dura:SetHeight(3)
    -- One of your characters can craft something better for this slot
    -- (Alts.lua): a small disc on the tile's top left corner.
    b.craftRim = over:CreateTexture(nil, "OVERLAY", nil, 3)
    b.craftRim:SetTexture(MEDIA .. "circle.tga")
    b.craftRim:SetVertexColor(0.04, 0.04, 0.05, 1)
    b.craftRim:SetSize(15, 15)
    b.craftRim:SetPoint("TOPLEFT", b, "TOPLEFT", -3, 3)
    b.craftMark = over:CreateTexture(nil, "OVERLAY", nil, 4)
    b.craftMark:SetTexture(MEDIA .. "micro_profession.tga")
    b.craftMark:SetPoint("TOPLEFT", b.craftRim, "TOPLEFT", 2, -2)
    b.craftMark:SetPoint("BOTTOMRIGHT", b.craftRim, "BOTTOMRIGHT", -2, 2)
    b.craftRim:Hide(); b.craftMark:Hide()

    b:RegisterForClicks("LeftButtonUp")
    b:RegisterForDrag("LeftButton")
    b:SetScript("OnClick", function(self)
        if IsShiftKeyDown() or IsControlKeyDown() then
            local link = GetInventoryItemLink("player", self.slot)
            if link and HandleModifiedItemClick then HandleModifiedItemClick(link) end
        elseif SpellIsTargeting and SpellIsTargeting() then
            -- The cursor is waiting for a gear target and this slot isn't a
            -- valid one (valid slots are covered by a secure button, see
            -- OnInit). Picking the item up here would be the blocked action.
            return
        else
            PickupInventoryItem(self.slot)
        end
    end)
    b:SetScript("OnDragStart", function(self) PickupInventoryItem(self.slot) end)
    b:SetScript("OnReceiveDrag", function(self) PickupInventoryItem(self.slot) end)
    -- This IS the equipped item, so there is nothing to compare it with: the
    -- game's comparison tooltips (which it adds beside any item tooltip
    -- when "always compare" is on, showing the same item twice here) are
    -- put away for as long as the mouse is on the tile.
    local function noCompare()
        for _, name in ipairs({ "ShoppingTooltip1", "ShoppingTooltip2", "ShoppingTooltip3" }) do
            local st = _G[name]
            if st and st:IsShown() then st:Hide() end
        end
    end
    b:SetScript("OnEnter", function(self)
        ns.TipAnchor(self)
        -- (0.1.743: an empty slot showed no tooltip at all, seen in game.
        -- Asking the tooltip for a slot with nothing in it puts the tooltip
        -- away and drops its owner, so the slot's name and everything added
        -- after it went nowhere. An empty slot is no longer asked for, and
        -- the tooltip is stood up again should the game say "nothing".)
        local has = GetInventoryItemTexture("player", self.slot) and GameTooltip:SetInventoryItem("player", self.slot) or false
        if not has then
            ns.TipAnchor(self)
            GameTooltip:SetText(_G[self.slotName:upper() .. "SLOT"] or self.slotName, 1, 1, 1)
        end
        local a = self.advice
        if a then
            GameTooltip:AddLine(" ")
            if a.empty then
                GameTooltip:AddLine("Nothing worn here", 0.95, 0.62, 0.45)
            else
                local d = math.floor(math.abs(a.gap) + 0.5)
                local how = d == 0 and "level with" or (d .. (a.gap < 0 and " above" or " below"))
                local c = a.behind and { 0.95, 0.62, 0.45 } or { 0.6, 0.6, 0.65 }
                GameTooltip:AddLine(string.format("Item level %d: %s %s (%d)", a.lvl, how, a.against, math.floor(a.par + 0.5)), c[1], c[2], c[3])
            end
            if a.ratio and a.ratio < 0.7 and self.advFavour then
                GameTooltip:AddLine("Little of what you gear for (" .. self.advFavour .. ")", 0.95, 0.62, 0.45)
            end
            if a.top then GameTooltip:AddLine("Next upgrade: the slot most worth replacing", T.accent[1], T.accent[2], T.accent[3]) end
        end
        local crafts = self.crafts
        if crafts then
            GameTooltip:AddLine(" ")
            GameTooltip:AddLine("Can be crafted for this slot:", 0.6, 0.6, 0.65)
            for i = 1, math.min(#crafts, 3) do
                local v = crafts[i]
                local m = v.from[1]
                local qc = ITEM_QUALITY_COLORS and ITEM_QUALITY_COLORS[v.q or 1]
                GameTooltip:AddDoubleLine(v.name .. (v.soon and ("  (level " .. v.soon .. ")") or ""),
                    (m.me and "you" or m.who) .. ", " .. tostring(m.prof),
                    qc and qc.r or 1, qc and qc.g or 1, qc and qc.b or 1, 0.6, 0.6, 0.65)
            end
            if #crafts > 3 then GameTooltip:AddLine("and " .. (#crafts - 3) .. " more, on the Crafts tab", 0.6, 0.6, 0.65) end
        end
        -- (0.1.742) Nothing you could wear yet, but something is coming:
        -- the nearest few, with the level each needs. No mark on the slot.
        local later = not crafts and self.craftsLater
        if later then
            GameTooltip:AddLine(" ")
            GameTooltip:AddLine("Can be crafted for this slot later:", 0.6, 0.6, 0.65)
            for i = 1, math.min(#later, 3) do
                local v = later[i]
                local m = v.from[1]
                local qc = ITEM_QUALITY_COLORS and ITEM_QUALITY_COLORS[v.q or 1]
                GameTooltip:AddDoubleLine(v.name .. "  (level " .. v.later .. ")",
                    (m.me and "you" or m.who) .. ", " .. tostring(m.prof),
                    qc and qc.r or 1, qc and qc.g or 1, qc and qc.b or 1, 0.6, 0.6, 0.65)
            end
        end
        GameTooltip:Show()
        noCompare()
        self:SetScript("OnUpdate", noCompare)
    end)
    b:SetScript("OnLeave", function(self)
        self:SetScript("OnUpdate", nil)
        GameTooltip:Hide()
    end)
    table.insert(tiles, b)
    return b
end

-- ── Header ────────────────────────────────────────────────────────────────
-- Full character name. Forever characters can carry a second name; it may
-- come back as UnitName's second value or in "Name-Second" form, the same
-- slots realm names use, so a part that matches the realm is dropped.
function C.FullName(unit)
    local name, extra = UnitName(unit)
    if secret(name) or not name then return name end
    if not extra or secret(extra) or extra == "" then
        local full = call(GetUnitName, unit, true)
        if full and not secret(full) then
            local a, b = full:match("^([^%-]+)%-(.+)$")
            if a then name, extra = a, b end
        end
    end
    local realms = { (call(GetRealmName)), (call(GetNormalizedRealmName)) }
    if extra and not secret(extra) and extra ~= "" then
        for _, r in ipairs(realms) do
            if r and not secret(r) and (extra == r or extra == r:gsub("%s", "")) then extra = nil; break end
        end
    end
    if extra and not secret(extra) and extra ~= "" then return name .. " " .. extra end
    return name
end

-- The header's 3D head is only re-set when its unit changes or the window
-- reopens (re-setting on every refresh would restart the model).
local function headFor(unit)
    if C.headUnit ~= unit or C.headStale then
        C.headUnit, C.headStale = unit, false
        win.shell:SetUnit(unit)
    end
end

local function updateHeader()
    local sh = win.shell
    -- Pet tab: the header describes the pet instead.
    if C.tab == "pet" and UnitExists("pet") then
        sh:SetTitle(UnitName("pet"))
        local lvl, fam = UnitLevel("pet"), call(UnitCreatureFamily, "pet")
        if lvl and not secret(lvl) then
            sh:SetSubtitle(string.format("Level %d %s", lvl, (fam and not secret(fam)) and fam or ""))
        else
            sh:SetSubtitle("")
        end
        sh:SetChip(nil)
        sh:SetRing({ 0.55, 0.75, 0.45 })
        headFor("pet")
        return
    end
    local _, token = UnitClass("player")
    local cc = token and not secret(token) and RAID_CLASS_COLORS and RAID_CLASS_COLORS[token]
    if cc then sh:SetTitle(C.FullName("player"), cc.r, cc.g, cc.b) else sh:SetTitle(C.FullName("player")) end
    sh:SetRing(cc and { cc.r, cc.g, cc.b } or nil)
    headFor("player")

    local parts = {}
    local lvl = UnitLevel("player")
    local race = UnitRace("player")
    local class = UnitClass("player")
    if lvl and not secret(lvl) then
        table.insert(parts, string.format("Level %d %s %s", lvl, race or "", class or ""))
    end
    local guild = call(GetGuildInfo, "player")
    if guild and not secret(guild) then table.insert(parts, guild) end
    sh:SetSubtitle(table.concat(parts, "  ·  "))

    local sum, n = 0, 0
    for _, b in ipairs(tiles) do
        if b.lvl then sum, n = sum + b.lvl, n + 1 end
    end
    if n > 0 then
        sh:SetChip(string.format("Item level %d", math.floor(sum / n + 0.5)), T.accent)
    else
        sh:SetChip(nil)
    end
end

-- ── What to upgrade next ──────────────────────────────────────────────────
-- (0.1.559) Which slot is holding your gear back. Each piece's item level
-- is set against a mark: the average of what you wear, or your own level
-- when the average is under it (so a character whose gear is all old still
-- gets an answer). How far a slot is under the mark is weighed by how much
-- the slot carries: a chest or legs piece holds about twice the stats of a
-- belt or a ring, and your weapon (the bow, for a hunter) counts for more
-- than any armour. A slot with nothing in it counts as far behind, once
-- you are of a level where pieces for it are to be had (no helmets at 8),
-- and only where your class uses it. The slot that comes out worst gets
-- the marker; a slot well under the mark has its level in orange.
-- Item level only: it says where to look, not which piece to take (the
-- upgrade marks in the bags and on loot weigh the stats).
local SLOT_WEIGHT = { Head = 1, Chest = 1, Legs = 1, Shoulder = 0.75, Hands = 0.75, Feet = 0.75,
                      Waist = 0.55, Wrist = 0.55, Back = 0.55, Neck = 0.55, Finger0 = 0.55, Finger1 = 0.55,
                      Trinket0 = 0.3, Trinket1 = 0.3 }
-- the level from which an empty slot is worth a word
-- (Shoulders from 17, helmets from 25, rings from about 15: the user's
-- figures for this game, 0.1.565. Before that an empty one is not a gap.)
local FROM_LEVEL = { Back = 6, Waist = 5, Wrist = 5, Shoulder = 17, Head = 25, Finger0 = 15, Finger1 = 15,
                     Neck = 25, Trinket0 = false, Trinket1 = false } -- (false: an empty one is never a gap)
--                    main  off  ranged   empty off hand from, empty ranged from (nil: never)
local WEAPON_WEIGHT = {
    WARRIOR = { 1.8, 0.7, 0.3, 1, 10 },
    PALADIN = { 1.8, 0.7, 0, 1, nil },
    ROGUE   = { 1.8, 0.9, 0.3, 10, 10 },
    HUNTER  = { 0.7, 0.5, 1.8, 20, 1 },
    SHAMAN  = { 1.4, 0.7, 0, 1, nil },
    DRUID   = { 0.9, 0.5, 0, 15, nil },
    PRIEST  = { 0.9, 0.5, 0.6, 15, 8 },
    MAGE    = { 0.9, 0.5, 0.6, 15, 8 },
    WARLOCK = { 0.9, 0.5, 0.6, 15, 8 },
}
local SLOT_LABEL = { Shoulder = "Shoulders", Back = "Cloak", Wrist = "Bracers", Hands = "Gloves", Waist = "Belt",
                     Feet = "Boots", Finger0 = "Ring", Finger1 = "Ring", Trinket0 = "Trinket", Trinket1 = "Trinket",
                     MainHand = "Main hand", SecondaryHand = "Off hand", Ranged = "Ranged" }
local TOOL_SUB = { [14] = true, [20] = true } -- (a pick or a fishing pole in hand is not your weapon)
local BEHIND = { 0.95, 0.62, 0.45 }
-- What you are gearing for (0.1.563), read off what you wear: the totals
-- of the five attributes on your gear, which is the graph's gear shape.
-- Mostly Stamina, then Strength, then Agility, say. Each attribute gets a
-- weight from its share (the largest is 1), steadied with a third of the
-- class's usual weights so a few odd pieces at a low level don't decide
-- it. A piece of armour is then judged by how much of THOSE it carries for
-- its slot's size, against what your pieces usually carry: one with
-- little of them counts as lower than its item level (down to 0.6 of it),
-- one with plenty as a little higher (up to 1.2). Weapons and trinkets are
-- left at their item level: they are worth what they do, not their stats.
local ADV_KEY = { "ITEM_MOD_STRENGTH_SHORT", "ITEM_MOD_AGILITY_SHORT", "ITEM_MOD_STAMINA_SHORT",
                  "ITEM_MOD_INTELLECT_SHORT", "ITEM_MOD_SPIRIT_SHORT" }
local ADV_NAME = { "Strength", "Agility", "Stamina", "Intellect", "Spirit" }
local function statJudged(name) return SLOT_WEIGHT[name] ~= nil and name ~= "Trinket0" and name ~= "Trinket1" end

local function gearAdvice()
    local out = { list = {} }
    local level = UnitLevel("player")
    local _, cls = UnitClass("player")
    local sum, n = 0, 0
    for _, b in ipairs(tiles) do
        b.advice = nil
        if b.lvl then sum, n = sum + b.lvl, n + 1 end
    end
    if n == 0 or not plain(level) then return out end
    local avg = sum / n
    local par = (level > avg and level < avg * 2 + 10) and level or avg
    out.avg, out.par, out.level = avg, par, level
    -- what you favour, and what your pieces usually carry of it
    local lean, usual
    do
        local tot, sumAll = { 0, 0, 0, 0, 0 }, 0
        for _, b in ipairs(tiles) do
            b.attrs = nil
            local link = b.lvl and GetInventoryItemLink("player", b.slot)
            local st = link and not secret(link) and ns.ItemStats and ns.ItemStats(link)
            if st then
                local a = {}
                for i = 1, 5 do
                    local v = st[ADV_KEY[i]]
                    a[i] = plain(v) and v or 0
                    tot[i] = tot[i] + a[i]
                    sumAll = sumAll + a[i]
                end
                b.attrs = a
            end
        end
        local mx = math.max(tot[1], tot[2], tot[3], tot[4], tot[5])
        if sumAll >= 10 and mx > 0 then
            local cw = ns.StatWeights and ns.StatWeights[cls or ""]
            lean = {}
            for i = 1, 5 do lean[i] = 0.65 * tot[i] / mx + 0.35 * (cw and cw[i] or 0.5) end
            local order = { 1, 2, 3, 4, 5 }
            -- (0.1.613: named in the order of the weights the pieces are
            -- judged by, gear and class together, not of the gear's bare
            -- totals: a warrior with a point more Spirit than Agility on
            -- their gear was told "Stamina, Strength, Spirit", while the
            -- judging itself already put Agility ahead.)
            table.sort(order, function(x, y) return lean[x] > lean[y] end)
            local names = {}
            for _, i in ipairs(order) do
                if #names < 3 and tot[i] > 0 and lean[i] >= lean[order[1]] * 0.25 then names[#names + 1] = ADV_NAME[i] end
            end
            out.favour = table.concat(names, ", ")
            local rs, rn = 0, 0
            for _, b in ipairs(tiles) do
                if b.attrs and statJudged(b.slotName) then
                    local v = 0
                    for i = 1, 5 do v = v + lean[i] * b.attrs[i] end
                    b.rate = v / SLOT_WEIGHT[b.slotName]
                    rs, rn = rs + b.rate, rn + 1
                else
                    b.rate = nil
                end
            end
            if rn >= 4 and rs > 0 then usual = rs / rn else lean = nil end
        end
    end
    local ww = WEAPON_WEIGHT[cls or ""] or WEAPON_WEIGHT.WARRIOR
    local info = C_Item and C_Item.GetItemInfoInstant
    local function kind(slot)
        local link = info and GetInventoryItemLink("player", slot)
        if not link or secret(link) then return end
        local _, _, _, loc, _, classID, subID = call(info, link)
        return loc, classID, subID
    end
    local twoHand = kind(16) == "INVTYPE_2HWEAPON"
    for _, b in ipairs(tiles) do
        local name = b.slotName
        local w, from
        if name == "MainHand" then w, from = ww[1], 1
        elseif name == "SecondaryHand" then w, from = ww[2], false -- (an empty off hand is a choice, not a gap: 0.1.567)
        elseif name == "Ranged" then w, from = ww[3], ww[5]
        else
            w, from = SLOT_WEIGHT[name], FROM_LEVEL[name]
            if from == nil then from = 1 end
        end
        if w and w > 0 then
            local e
            if b.lvl then
                local _, classID, subID = kind(b.slot)
                if not (classID == 2 and TOOL_SUB[subID]) then
                    e = { lvl = b.lvl, gap = par - b.lvl }
                    if lean and usual and b.rate then
                        e.ratio = b.rate / usual
                        e.egap = par - b.lvl * (0.6 + 0.4 * math.min(e.ratio, 1.5))
                    end
                end
            elseif not GetInventoryItemTexture("player", b.slot) and from and level >= from
                and not (name == "SecondaryHand" and twoHand) then
                e = { empty = true, gap = math.min(15, math.max(5, par)) }
            end
            if e then
                e.tile, e.label, e.avg, e.par = b, SLOT_LABEL[name] or name, avg, par
                e.against = par == avg and "your gear's average" or "your level"
                e.score = (e.egap or e.gap) * w
                e.behind = e.empty or (e.egap or e.gap) >= math.max(4, par * 0.15)
                b.advice = e
                table.insert(out.list, e)
            end
        end
    end
    table.sort(out.list, function(x, y) return x.score > y.score end)
    local first = out.list[1]
    if first and first.score >= 2 then first.top = true; out.top = first end
    return out
end

-- "Next upgrade" (0.1.561; it was a chip over the model and a badge on the
-- tile's corner): one round icon beside the slot that came out worst, on
-- the tile's inner side, level with its middle (above it, for the weapons
-- along the bottom). The ranking and what the numbers mean are in its
-- tooltip. Off with the "Next upgrade" switch (Windows page).
-- Crafted upgrades (Alts.lua): the mark on each slot one of your
-- characters could make something better for, and the Crafts tab's list.
local function applyCrafts()
    local A = ns.Alts
    local cm = A and A.on and C.db.craftMarks ~= false and A.ForMe() or nil
    for _, b in ipairs(tiles) do
        local t = cm and cm.bySlot[b.slot] or nil
        b.crafts = t
        b.craftsLater = cm and cm.later and cm.later[b.slot] or nil
        if b.craftMark then
            -- (0.1.744: back on the tile's top left corner. It stood beside
            -- the tile for three versions; the player liked the corner better.)
            b.craftRim:SetShown(t ~= nil)
            b.craftMark:SetShown(t ~= nil)
            if t then
                -- (dimmer when the best of them is not wearable yet)
                local soon = t[1].soon
                b.craftMark:SetVertexColor(T.accent[1], T.accent[2], T.accent[3], soon and 0.55 or 1)
            end
        end
    end
end
local function craftsData()
    local d = {}
    local A = ns.Alts
    local cm = A.ForMe()
    local last
    for _, v in ipairs(cm.list) do
        local label = A.SlotName(v.slot)
        if label ~= last then
            d[#d + 1] = { kind = "header", text = label }
            last = label
        end
        local m = v.from[1]
        local qc = ITEM_QUALITY_COLORS and ITEM_QUALITY_COLORS[v.q or 1]
        local by = (m.me and "You" or (A.ClassHex(m.c) .. m.who .. "|r")) .. (#v.from > 1 and (" +" .. (#v.from - 1)) or "")
        d[#d + 1] = { kind = "stat", icon = v.icon,
            label = v.name .. (v.soon and ("   |cff9a9aa5from level " .. v.soon .. "|r") or ""),
            labelColor = qc and { qc.r, qc.g, qc.b } or T.text,
            value = by .. "   |cff9a9aa5" .. tostring(m.prof) .. "|r",
            onClick = function()
                if IsModifiedClick and (IsModifiedClick("CHATLINK") or IsModifiedClick("DRESSUP")) and HandleModifiedItemClick then
                    HandleModifiedItemClick(v.link)
                end
            end,
            tooltip = function(tip)
                if not pcall(tip.SetHyperlink, tip, v.link) then tip:SetText(v.name) end
                tip:AddLine(" ")
                for _, mk in ipairs(v.from) do
                    tip:AddLine("Crafted by " .. (mk.me and "you" or (A.ClassHex(mk.c) .. mk.who .. "|r")) .. " (" .. tostring(mk.prof) .. ")", 1, 1, 1)
                end
                local parts = {}
                for i = 1, #(m.m or {}), 2 do
                    local id, need = m.m[i], m.m[i + 1]
                    local name = C_Item and C_Item.GetItemNameByID and call(C_Item.GetItemNameByID, id)
                    if not (type(name) == "string" and not secret(name) and name ~= "") then
                        name = "item " .. tostring(id)
                        if C_Item and C_Item.RequestLoadItemDataByID then pcall(C_Item.RequestLoadItemDataByID, id) end
                    end
                    parts[#parts + 1] = tostring(need) .. " " .. name
                end
                if #parts > 0 then tip:AddLine("Needs " .. table.concat(parts, ", "), 0.6, 0.6, 0.65, true) end
                if v.soon then tip:AddLine("You can wear it from level " .. v.soon .. ".", 0.88, 0.69, 0.38) end
                if ns.AddCompare then pcall(ns.AddCompare, tip, v.link) end
            end }
    end
    if cm.pending then
        d[#d + 1] = { kind = "stat", wide = true, label = "Still reading some of the items from the game\226\128\166", value = "" }
    end
    return d
end

local function applyAdvice()
    local ok, adv = pcall(gearAdvice)
    if not ok then adv = { list = {} } end
    for _, b in ipairs(tiles) do
        local a = b.advice
        b.advFavour = adv.favour
        if a and a.behind then b.ilvl:SetTextColor(BEHIND[1], BEHIND[2], BEHIND[3]) else b.ilvl:SetTextColor(1, 1, 1) end
    end
    local icon = win and win.nextIcon
    if not icon then return end
    icon.adv = adv
    local t = adv.top
    if not t or C.db.nextUpgrade == false then icon:Hide() return end
    local b = t.tile
    icon:ClearAllPoints()
    if b.side == "left" then icon:SetPoint("LEFT", b, "RIGHT", 6, 0)
    elseif b.side == "right" then icon:SetPoint("RIGHT", b, "LEFT", -6, 0)
    else icon:SetPoint("BOTTOM", b, "TOP", 0, 6) end
    icon:Show()
end

-- ── Stat tooltips ─────────────────────────────────────────────────────────
-- What each number on the stats card means for you right now. A tooltip is
-- a title (the stat and its value) and lines: a string is a sentence, a
-- pair is "label ... value". Values the game hides in combat are left out.
local DIM, BODY = { 0.6, 0.6, 0.65 }, { 0.86, 0.86, 0.89 }
-- (0.1.901) TIPS: what a tooltip was made from, so a row can keep it.
-- A line { dim = "words" } is a note in the dim colour.
local TIPS = setmetatable({}, { __mode = "k" })
-- (0.1.1040) A stat tooltip's top row. Asked for with a picture of
-- Spirit's ("Spirit", then "50" on a row of its own): "have the stat name
-- left-aligned and the stat value right-aligned in the top row to save
-- some vertical space". The game writes a tooltip's first row in its
-- heading type on both sides (SharedTooltipTemplates.xml: textRight1Font
-- is GameTooltipHeaderText), so the figure is that row's right half.
-- NOT KNOWN: that the game takes a figure it hides in a fight as a row's
-- right half (it does take one as a row of its own: seen). So the row is
-- asked for under pcall, and where it is refused the tooltip is written
-- as it was, on two rows. Record: MinimalUIDB.tiphead, hidden figures only.
-- Returns "name" (no figure), "row" or "two".
function C.TipHead(tip, name, value, r, g, b)
    r, g, b = r or 1, g or 1, b or 1
    if value == nil then tip:SetText(name, r, g, b) return "name" end
    local hidden = secret(value) and true or false
    local how = "row"
    if tip.ClearLines then tip:ClearLines() end
    if not pcall(tip.AddDoubleLine, tip, name, value, r, g, b, 1, 1, 1) then
        how = "two"
        tip:SetText(name, r, g, b)
        tip:AddLine(value, 1, 1, 1)
    end
    if (hidden or how == "two") and type(MinimalUIDB) == "table" then
        local d = MinimalUIDB.tiphead
        if type(d) ~= "table" then d = {} MinimalUIDB.tiphead = d end
        local k = (hidden and "a hidden figure: " or "a plain figure: ")
            .. (how == "row" and "on the name's row" or "not taken on the name's row, two rows as before")
        d[k] = (d[k] or 0) + 1
    end
    return how
end
local function statTip(title, lines)
    -- A title that ends in its figure ("Armor  882"): name and figure.
    local name, fig = title:match("^(.-)%s%s+([%d%.]+)$")
    local fn = function(tip)
        if fig then C.TipHead(tip, name, fig, 1, 1, 1) else tip:SetText(title, 1, 1, 1) end
        for _, ln in ipairs(lines) do
            if type(ln) == "table" then
                if ln.dim then tip:AddLine(ln.dim, DIM[1], DIM[2], DIM[3], true)
                else tip:AddDoubleLine(ln[1], ln[2], DIM[1], DIM[2], DIM[3], 1, 1, 1) end
            elseif ln == "" then
                tip:AddLine(" ")
            else
                tip:AddLine(ln, BODY[1], BODY[2], BODY[3], true)
            end
        end
    end
    TIPS[fn] = { title = title, lines = lines }
    return fn
end
-- (0.1.901) A row's tooltip in a fight. Seen on 0.1.900: "on mouseover,
-- the stat cards no longer read the effects of the stat. after combat the
-- effects return". The lines of a tooltip are sums and comparisons of the
-- figures a fight hides (damage per second, base and bonus, what armor
-- takes off), so in a fight they were left out. The tooltip made at the
-- last reading out of a fight is kept (HELD, by its title less a figure
-- at its end), and a row whose figure is hidden shows that one, with a
-- note that it is from before the fight, when it has more to say than the
-- one made now. Your own rows only: a pet's could be another pet's.
C.KEPT_NOTE = "As it stood when the fight began: the game hides these figures in a fight."
local function tipKey(unit, title) return unit .. "|tip|" .. (title:gsub("%s+[%d%.]+$", "")) end
local function keptTip(unit, tooltip, hidden)
    local t = TIPS[tooltip]
    if unit ~= "player" or not t then return tooltip end
    local key = tipKey(unit, t.title)
    if not hidden then HELD[key] = t return tooltip end
    local h = HELD[key]
    if not h or #h.lines <= #t.lines then return tooltip end
    if not h.fn then
        local lines = {}
        for i, ln in ipairs(h.lines) do lines[i] = ln end
        lines[#lines + 1] = ""
        lines[#lines + 1] = { dim = C.KEPT_NOTE }
        h.fn = statTip(h.title, lines)
    end
    return h.fn
end
-- Base / bonus / penalty lines for a stat that comes as (base, +, -).
-- (0.1.1042) Only where something is added or taken: alone, the base is
-- the row's own figure said twice ("is Base necessary here? it just
-- repeats the value"). The gap written before these lines goes with them.
local function parts(lines, base, pos, neg)
    local up, down = plain(pos) and pos > 0, plain(neg) and neg < 0
    if not plain(base) or not (up or down) then
        if lines[#lines] == "" then lines[#lines] = nil end
        return
    end
    lines[#lines + 1] = { "Base", string.format("%d", base) }
    if up then lines[#lines + 1] = { "From gear and buffs", string.format("+%d", pos) } end
    if down then lines[#lines + 1] = { "From debuffs", string.format("%d", neg) } end
end
-- Share of a physical hit that armor takes off, against an attacker of a
-- given level (the game's own sum when it offers one).
local function armorCut(armor, level)
    if not plain(armor, level) then return nil end
    if _G.PaperDollFrame_GetArmorReduction then
        local ok, v = pcall(PaperDollFrame_GetArmorReduction, armor, level)
        if ok and plain(v) then return v end
    end
    local cut
    if level < 60 then cut = armor / (armor + 400 + 85 * level)
    else cut = armor / (armor + 467.5 * level - 22167.5) end
    return math.max(0, math.min(0.75, cut)) * 100
end
local function armorTip(unit, armor, base, pos, neg)
    local lines = {}
    local lvl = UnitLevel(unit)
    local same = armorCut(armor, lvl)
    if same then
        lines[#lines + 1] = string.format("Takes %.1f%% off physical damage from an attacker of your level (%d).", same, lvl)
        local up = armorCut(armor, lvl + 3)
        if up then lines[#lines + 1] = { "Against level " .. (lvl + 3), string.format("%.1f%%", up) } end
        lines[#lines + 1] = ""
    else
        lines[#lines + 1] = "Takes a share off every physical hit; the higher the attacker's level, the smaller the share."
    end
    parts(lines, base, pos, neg)
    return statTip("Armor" .. (plain(armor) and ("  " .. string.format("%d", armor)) or ""), lines)
end

-- ── What is known of a pet beyond its figures (0.1.874) ───────────────────
-- The page asked two globals for these (GetPetLoyalty,
-- GetPetTrainingPoints); this game has neither, and a read through
-- ns.Call of a function that is not there says nothing, so the page has
-- never shown them. The game's own sheet asks C_PetInfo for both
-- (Camelot/PaperDollFrame.lua, PaperDollFrame_SetPetLevel).
local PET = {}
C.Pet = PET
function PET.Loyalty()
    local f = (C_PetInfo and C_PetInfo.GetPetLoyalty) or _G.GetPetLoyalty
    local v = call(f)
    if type(v) == "string" and not secret(v) and v ~= "" then return v end
    return nil
end
-- Points not yet spent, and all there are; nil where the game has none to tell.
function PET.Points()
    local f = (C_PetInfo and C_PetInfo.GetPetTrainingPoints)
    if type(f) ~= "function" then return nil end
    local total, used = call(f)
    if not plain(total, used) or total <= 0 then return nil end
    return math.max(total - used, 0), total
end
function PET.Foods()
    local f = C_PetInfo and C_PetInfo.GetPetFoodTypes
    local t = call(f)
    if type(t) ~= "table" then return nil end
    local out = {}
    for _, w in ipairs(t) do
        if type(w) == "string" and not secret(w) and w ~= "" then out[#out + 1] = w end
    end
    return #out > 0 and out or nil
end
function PET.Eats()
    local t = PET.Foods()
    return t and table.concat(t, ", ") or nil
end
-- What it eats, in as many lines as it takes (0.1.882). Seen: a pet that
-- eats many kinds made the one line so long that its label, "Eats", was
-- squeezed out of the row. The kinds are packed into lines no wider than
-- `room` by `wide(words)`; a line that is not the last ends in its comma.
-- A kind too long for a line has that line to itself.
PET.LIST_W, PET.LETTER = 252, 6.2 -- (the card's list; a letter where nothing can be measured)
function PET.EatLines(kinds, room, wide)
    local lines, cur = {}, nil
    for i, w in ipairs(kinds) do
        local word = w .. (i < #kinds and "," or "")
        local try = cur and (cur .. " " .. word) or word
        if cur and wide(try) > room then
            lines[#lines + 1] = cur
            cur = word
        else
            cur = try
        end
    end
    if cur then lines[#lines + 1] = cur end
    return lines
end
function PET.Wide(words)
    if PET.meter == nil then
        local ok, fs = pcall(function()
            local m = UIParent:CreateFontString(nil, "ARTWORK")
            ns:SetFont(m, 11, "")
            m:Hide()
            return m
        end)
        PET.meter = ok and fs or false
    end
    local m = PET.meter
    if m then
        local ok, w = pcall(function() m:SetText(words); return m:GetStringWidth() end)
        if ok and plain(w) and w > 0 then return w end
    end
    return #words * PET.LETTER
end
-- (the row: label from 20, 8 between label and value, 8 kept clear at the right)
function PET.Room(label) return (PET.listW or PET.LIST_W) - 36 - PET.Wide(label) end

-- ── Stats ─────────────────────────────────────────────────────────────────
local SECTION_GLYPH = { Melee = "micro_stat_melee.tga", Ranged = "micro_stat_ranged.tga",
                        Spell = "micro_stat_spell.tga", Defense = "micro_stat_defense.tga" }
local function statsData(unit)
    unit = unit or "player"
    local pet = unit == "pet"
    local d = {}
    local function section(key, title, rows)
        if #rows == 0 then return end
        key = (pet and "pet_" or "") .. key
        local col = C.db.collapsed[key]
        table.insert(d, { kind = "header", text = title, collapsed = col, glyph = SECTION_GLYPH[title],
            onClick = function() C.db.collapsed[key] = not col; C:Refresh() end })
        -- Two stats to a line.
        if not col then
            for i = 1, #rows, 2 do table.insert(d, { kind = "pair", a = rows[i], b = rows[i + 1] }) end
        end
    end
    -- A number is written through `pattern` here; a hidden one (in a
    -- fight) goes to the row as it is, with the pattern, and the game
    -- writes it (setValue). `value2`: a second number for the pattern.
    -- `kept`: the figure is one kept from before the fight (a hidden
    -- value says so by itself).
    local function stat(rows, label, value, color, tooltip, pattern, value2, kept)
        if value == nil then return end
        tooltip = keptTip(unit, tooltip, (kept or secret(value) or secret(value2)) and true or false)
        local row = { kind = "stat", label = label, value = value, color = color, tooltip = tooltip }
        if secret(value) or secret(value2) then
            row.pattern, row.value2 = pattern, value2
        elseif type(value) == "number" then
            if value2 ~= nil then row.value = string.format(pattern, value, value2)
            else row.value = fmt(value, pattern) end
        end
        table.insert(rows, row)
    end
    -- A pet, itself first (0.1.874): mood, loyalty, training points, what
    -- it eats; then health and its power. The game's sheet lists for a
    -- pet: health, power, armor, damage, attack power, hit, crit, haste,
    -- expertise, dodge (Camelot/PaperDollFrameConstants.lua).
    if pet then
        local rows = {}
        local mood, dmg
        if ns.PetMoodNow then mood, dmg = ns.PetMoodNow() end
        local word = plain(mood) and C.PET_MOOD and C.PET_MOOD[mood]
        if word then
            stat(rows, "Mood", word[1], word[2],
                 statTip("Mood", { "A happy pet deals more damage and grows more loyal. Feed it to keep it happy." }))
        end
        if plain(dmg) then
            stat(rows, "Damage dealt", dmg, dmg >= 100 and GREEN or RED,
                 statTip("Damage dealt", { "How much of its damage the pet deals in this mood." }), "%d%%")
        end
        -- (the game's words for these two can be long: a line each)
        local wide = {}
        local loyal = PET.Loyalty()
        if loyal then
            wide[#wide + 1] = { kind = "stat", label = "Loyalty", value = loyal, tooltip = statTip("Loyalty", { loyal, "",
                "Grows while the pet is kept happy. Each step gives it training points." }) }
        end
        local free, all = PET.Points()
        if free then
            stat(rows, "Training points", free, free > 0 and GREEN or nil,
                 statTip("Training points", { "Not yet spent. Spend them on the pet's skills in Beast Training.", "",
                                              { "Earned so far", string.format("%d", all) } }), "%d")
        end
        local kinds = PET.Foods()
        if kinds then
            local tip = statTip("Eats", { table.concat(kinds, ", "), "",
                "The food button on the pet's bar feeds it the best of these in your bags." })
            -- (many kinds: more lines, the label on the first; 0.1.882)
            for i, line in ipairs(PET.EatLines(kinds, PET.Room("Eats"), PET.Wide)) do
                wide[#wide + 1] = { kind = "stat", label = i == 1 and "Eats" or "", value = line, tooltip = tip }
            end
        end
        if #rows == 0 and #wide > 0 then rows[1] = table.remove(wide, 1) end
        section("care", "Pet", rows)
        if #rows > 0 and not C.db.collapsed.pet_care then
            for _, w in ipairs(wide) do table.insert(d, w) end
        end
        rows = {}
        stat(rows, "Health", call(UnitHealthMax, unit), nil, statTip("Health", { "The most health it can have." }), "%d")
        local _, token = call(UnitPowerType, unit)
        local most = call(UnitPowerMax, unit)
        if most ~= nil and (secret(most) or (plain(most) and most > 0)) then
            local name = (type(token) == "string" and not secret(token) and _G[token]) or "Power"
            stat(rows, type(name) == "string" and name or "Power", most, nil, statTip(type(name) == "string" and name or "Power",
                 { "What its own abilities are paid from." }), "%d")
        end
        section("general", "General", rows)
    end
    -- Rows that need a sum (attack power is base + raised - lowered, mana
    -- regen is times five): worked out while the numbers can be read and
    -- kept; in a fight the row shows what was kept, in the dim colour,
    -- since it is the figure from before the fight. Returns text, kept.
    local function hold(key, text)
        key = unit .. key
        if text ~= nil then HELD[key] = text return text, false end
        return HELD[key], true
    end
    -- Rows shown only when the figure is over nothing (Hit, Parry, Block,
    -- the ranged rows): in a fight that can't be asked, so the row stays
    -- as it was before the fight (`default` when it was never seen).
    local function shows(key, v, default)
        key = unit .. key
        if v == nil then return false end
        if plain(v) then HELD[key] = v > 0 return v > 0 end
        if HELD[key] == nil then return default end
        return HELD[key]
    end
    local function total(a, b, c)
        if plain(a, b, c) then return a + b + c end
        return a
    end
    -- The highest of the six schools. In a fight the six can't be compared:
    -- the school that was highest before the fight is shown, live.
    local function best(fn, key)
        local m, at
        for school = 2, 7 do
            local v = call(fn, school)
            if plain(v) and (not m or v > m) then m, at = v, school end
        end
        key = unit .. key
        if m then HELD[key] = at return m end
        at = HELD[key]
        if at then return call(fn, at) end
    end
    -- Attack power: the sum while it can be made, else what it was.
    local function power(rows, key, title, b, p, n, lines)
        if b == nil then return end
        local ap = total(b, p, n)
        local txt, kept = hold(key, plain(ap) and string.format("%d", ap) or nil)
        if txt then
            stat(rows, "Attack power", txt, kept and T.textDim or buffColor(p, n), statTip(title, lines), nil, nil, kept)
        else
            stat(rows, "Attack power", ap, nil, statTip(title, lines), "%d")
        end
    end

    -- (The five attributes are tiles across the top of the card, not rows
    -- here: see ATTRS / updateAttrs.)
    local rows = {}
    local base, pos, neg = call(UnitAttackPower, unit)
    do
        local lines = {}
        local ap = total(base, pos, neg)
        if plain(ap) then lines[1] = string.format("Adds %.1f damage per second to your melee attacks.", math.max(ap, 0) / 14); lines[2] = "" end
        parts(lines, base, pos, neg)
        power(rows, "ap", "Melee attack power", base, pos, neg, lines)
    end
    local lo, hi, oLo, oHi = call(UnitDamage, unit)
    local speed, oSpeed = call(UnitAttackSpeed, unit)
    if lo ~= nil and hi ~= nil then
        local lines = { "What one swing of your main-hand weapon deals before the target's armor." }
        if plain(lo, hi, speed) and speed > 0 then lines[#lines + 1] = { "Damage per second", string.format("%.1f", (lo + hi) / 2 / speed) } end
        if plain(oLo, oHi, oSpeed) and oSpeed > 0 then
            lines[#lines + 1] = { "Off hand", string.format("%d - %d", oLo, oHi) }
            lines[#lines + 1] = { "Off hand per second", string.format("%.1f", (oLo + oHi) / 2 / oSpeed) }
        end
        stat(rows, "Damage", lo, nil, statTip("Melee damage", lines), "%d - %d", hi)
    end
    do
        local lines = { "Seconds between your main-hand swings." }
        if plain(oSpeed) and oSpeed > 0 then lines[#lines + 1] = { "Off hand", string.format("%.2f", oSpeed) } end
        stat(rows, "Speed", speed, nil, statTip("Attack speed", lines), "%.2f")
    end
    if pet then
        local crit = call(_G.GetPetCritChance)
        if shows("petcrit", crit, false) then
            stat(rows, "Crit chance", crit, nil,
                 statTip("Critical strike", { "The chance one of its attacks lands as a critical strike." }), "%.2f%%")
        end
    end
    if not pet then
        stat(rows, "Crit chance", call(GetCritChance), nil,
            statTip("Melee critical strike", { "The chance a melee attack lands as a critical strike, for double damage." }), "%.2f%%")
        local hit = call(GetHitModifier)
        if shows("hit", hit, false) then
            stat(rows, "Hit", hit, nil,
                statTip("Melee hit", { "Taken off your chance to miss with melee and ranged attacks." }), "+%d%%")
        end
    end
    section("melee", "Melee", rows)

    if pet then
        rows = {}
        local aBase, armor, _, aPos, aNeg = call(UnitArmor, unit)
        stat(rows, "Armor", armor, buffColor(aPos, aNeg), armorTip(unit, armor, aBase, aPos, aNeg), "%d")
        local dodge = call(_G.GetPetDodgeChance)
        if shows("petdodge", dodge, false) then
            stat(rows, "Dodge", dodge, nil, statTip("Dodge", { "The chance it dodges a melee attack." }), "%.2f%%")
        end
        section("defense", "Defense", rows)
        return d
    end

    rows = {}
    local rSpeed, rLo, rHi = call(UnitRangedDamage, "player")
    if shows("ranged", rSpeed, false) then
        local rb, rp, rn = call(UnitRangedAttackPower, "player")
        do
            local lines = {}
            local ap = total(rb, rp, rn)
            if plain(ap) then lines[1] = string.format("Adds %.1f damage per second to your ranged attacks.", math.max(ap, 0) / 14); lines[2] = "" end
            parts(lines, rb, rp, rn)
            power(rows, "rap", "Ranged attack power", rb, rp, rn, lines)
        end
        if rLo ~= nil and rHi ~= nil then
            local lines = { "What one shot deals before the target's armor (ammunition included)." }
            if plain(rLo, rHi, rSpeed) then lines[2] = { "Damage per second", string.format("%.1f", (rLo + rHi) / 2 / rSpeed) } end
            stat(rows, "Damage", rLo, nil, statTip("Ranged damage", lines), "%d - %d", rHi)
        end
        stat(rows, "Speed", rSpeed, nil, statTip("Ranged speed", { "Seconds between your shots." }), "%.2f")
        stat(rows, "Crit chance", call(GetRangedCritChance), nil,
            statTip("Ranged critical strike", { "The chance a shot lands as a critical strike." }), "%.2f%%")
    end
    section("ranged", "Ranged", rows)

    rows = {}
    local maxMana = call(UnitPowerMax, "player", 0)
    if not plain(maxMana) or maxMana > 0 then
        local SCHOOLS = { [2] = "Holy", [3] = "Fire", [4] = "Nature", [5] = "Frost", [6] = "Shadow", [7] = "Arcane" }
        local function bySchool(fn, f)
            local lines = {}
            for school = 2, 7 do
                local v = call(fn, school)
                if plain(v) then lines[#lines + 1] = { SCHOOLS[school], string.format(f, v) } end
            end
            return lines
        end
        do
            local lines = bySchool(GetSpellBonusDamage, "%d")
            table.insert(lines, 1, "Added to your damaging spells, in part: the longer the cast, the larger the part.")
            table.insert(lines, 2, "")
            stat(rows, "Bonus damage", best(GetSpellBonusDamage, "sd"), nil, statTip("Spell damage", lines), "%d")
        end
        stat(rows, "Bonus healing", call(GetSpellBonusHealing), nil,
            statTip("Healing", { "Added to your healing spells, in part: the longer the cast, the larger the part." }), "%d")
        local sc = best(GetSpellCritChance, "sc")
        if sc ~= nil then
            local lines = bySchool(GetSpellCritChance, "%.2f%%")
            table.insert(lines, 1, "The chance a spell lands as a critical strike.")
            table.insert(lines, 2, "")
            stat(rows, "Crit chance", sc, nil, statTip("Spell critical strike", lines), "%.2f%%")
        end
        local sh = call(GetSpellHitModifier)
        if shows("shit", sh, false) then
            stat(rows, "Hit", sh, nil, statTip("Spell hit", { "Taken off the chance your spells are resisted outright." }), "+%d%%")
        end
        local regen, casting = call(GetManaRegen)
        if regen ~= nil then
            local lines = { "Mana you get back every five seconds while you are not casting." }
            if plain(casting) then lines[#lines + 1] = { "While casting", string.format("%d / 5s", casting * 5) } end
            local txt, kept = hold("regen", plain(regen) and string.format("%d / 5s", regen * 5) or nil)
            -- (its own note only where no tooltip from before the fight is kept: that one says so itself)
            local had = HELD[tipKey(unit, "Mana regeneration")]
            if kept and not (had and #had.lines > #lines) then lines[#lines + 1] = "The figure from before the fight: it can't be worked out in one." end
            if txt then stat(rows, "Mana regen", txt, kept and T.textDim or nil, statTip("Mana regeneration", lines), nil, nil, kept) end
        end
    end
    section("spell", "Spell", rows)

    rows = {}
    local aBase, armor, _, aPos, aNeg = call(UnitArmor, "player")
    stat(rows, "Armor", armor, buffColor(aPos, aNeg), armorTip("player", armor, aBase, aPos, aNeg), "%d")
    -- (This client has no UnitDefense: the row never showed. It is asked as
    -- UnitDefenseSkill here, and failing that read from the Defense skill
    -- line, number 95.)
    local dBase, dMod
    local defFn = _G.UnitDefense or _G.UnitDefenseSkill
    if defFn then dBase, dMod = call(defFn, "player") end
    if not plain(dBase) and C_SkillInfo and C_SkillInfo.GetSkillLineInfoByID then
        local info = call(C_SkillInfo.GetSkillLineInfoByID, 95)
        if type(info) == "table" then dBase, dMod = info.rank or info.skillRank, info.modifier or info.skillModifier end
    end
    if MinimalUIDB and not MinimalUIDB.defdiag then
        MinimalUIDB.defdiag = "UnitDefense " .. tostring(_G.UnitDefense ~= nil) .. ", UnitDefenseSkill "
            .. tostring(_G.UnitDefenseSkill ~= nil) .. ", read " .. tostring(plain(dBase) and true or false)
    end
    if plain(dBase) then
        local def = dBase + (plain(dMod) and dMod or 0)
        local lines = { "Each point makes you a little harder to hit and to critically hit, and adds to your dodge, parry and block." }
        local lvl = UnitLevel("player")
        if plain(lvl) then
            -- (It read "Against your level (100)   -2", which said little.)
            local full = lvl * 5
            local over = def - full
            lines[#lines + 1] = { "Yours", string.format("%d", def) }
            lines[#lines + 1] = { "Full for level " .. lvl, string.format("%d", full) }
            if over == 0 then
                lines[#lines + 1] = "You are at full: an enemy of your level hits and crits you at the normal rate."
            else
                lines[#lines + 1] = string.format("You are %d %s, so an enemy of your level hits you and crits you %.2f%% %s often than normal.",
                    math.abs(over), over < 0 and "short" or "over", math.abs(over) * 0.04, over < 0 and "more" or "less")
            end
        end
        stat(rows, "Defense", string.format("%d", def), nil, statTip("Defense", lines))
    end
    stat(rows, "Dodge", call(GetDodgeChance), nil,
        statTip("Dodge", { "The chance a melee attack against you misses entirely. Works from the front and the sides." }), "%.2f%%")
    local parry, block = call(GetParryChance), call(GetBlockChance)
    if shows("parry", parry, true) then
        stat(rows, "Parry", parry, nil,
            statTip("Parry", { "The chance you turn aside a melee attack from the front, and swing again sooner." }), "%.2f%%")
    end
    if shows("block", block, true) then
        local lines = { "The chance your shield takes part of a melee hit from the front." }
        local amount = _G.GetShieldBlock and call(GetShieldBlock)
        if plain(amount) and amount > 0 then lines[#lines + 1] = { "Damage blocked", string.format("%d", amount) } end
        stat(rows, "Block", block, nil, statTip("Block", lines), "%.2f%%")
    end
    section("defense", "Defense", rows)
    return d
end

local RESISTS = {
    -- (Colours from the addon's one list, Theme.lua.)
    { 2, "Fire", ns.SCHOOL[4], "micro_stat_fire.tga" }, { 3, "Nature", ns.SCHOOL[8], "micro_stat_nature.tga" },
    { 4, "Frost", ns.SCHOOL[16], "micro_stat_frost.tga" }, { 5, "Shadow", ns.SCHOOL[32], "micro_stat_shadow.tga" },
    { 6, "Arcane", ns.SCHOOL[64], "micro_stat_arcane.tga" },
}

-- The five primary attributes, as a row of tiles across the top of the stats
-- card: a short colored label over the buffed value (green when raised by
-- buffs or gear effects, red when lowered). Hover for the breakdown.
local ATTRS = {
    { "Str", SPELL_STAT1_NAME or "Strength",  { 0.92, 0.48, 0.38 }, "micro_stat_str.tga" },
    { "Agi", SPELL_STAT2_NAME or "Agility",   { 0.58, 0.85, 0.42 }, "micro_stat_agi.tga" },
    { "Sta", SPELL_STAT3_NAME or "Stamina",   { 0.95, 0.72, 0.32 }, "micro_stat_sta.tga" },
    { "Int", SPELL_STAT4_NAME or "Intellect", { 0.42, 0.66, 1.00 }, "micro_stat_int.tga" },
    { "Spi", SPELL_STAT5_NAME or "Spirit",    { 0.76, 0.62, 0.96 }, "micro_stat_spi.tga" },
}

-- What an attribute is worth to this character right now, as tooltip lines:
-- { label, value } pairs. Everything comes from the client's own functions
-- (they already account for class), and a line only appears when its
-- function exists here and returns a plain positive number, so a class that
-- gets nothing from a stat simply shows fewer lines.
local function attrEffects(i, unit, eff)
    local out = {}
    if not plain(eff) then return out end
    local function add(label, v, pattern)
        if plain(v) and v > 0.005 then out[#out + 1] = { label, string.format(pattern, v) } end
    end
    local player = unit == "player"
    local function ap()
        if player and GetAttackPowerForStat then return call(GetAttackPowerForStat, i, eff) end
    end
    -- (0.1.773, asked: Agility showed no crit chance on a shaman. The
    -- functions asked here were names this game does not have, so their
    -- lines were silently left out. Read in the game's own character
    -- sheet (PaperDollFrameStats.lua, PaperDollFrame_SetStatTooltip2):
    -- it asks GetCritChanceFromStat, GetDodgeChanceFromAttribute,
    -- GetSpellCritChanceFromStat, GetHealthRegenFromSpirit and
    -- GetManaRegenFromSpirit, the chances as fractions. Those are asked
    -- first now, for yourself; the older names stay as a fallback.)
    local function pct(fn, ...)
        if not (player and type(fn) == "function") then return nil end
        local v = call(fn, ...)
        return plain(v) and v * 100 or nil
    end
    if i == 1 then -- Strength
        add("Attack power", ap(), "+%d")
    elseif i == 2 then -- Agility
        add("Attack power", ap(), "+%d")
        if player and GetRangedAttackPowerForStat then
            add("Ranged attack power", call(GetRangedAttackPowerForStat, i, eff), "+%d")
        end
        local crit = pct(GetCritChanceFromStat, i, eff)
        if crit then
            add("Crit chance", crit, "+%.2f%%")
        elseif GetCritChanceFromAgility then
            add("Crit chance", call(GetCritChanceFromAgility, unit), "+%.2f%%")
        end
        add("Dodge chance", pct(GetDodgeChanceFromAttribute), "+%.2f%%")
        if type(ARMOR_PER_AGILITY) == "number" then add("Armor", eff * ARMOR_PER_AGILITY, "+%d") end
    elseif i == 3 then -- Stamina
        local per = type(HEALTH_PER_STAMINA) == "number" and HEALTH_PER_STAMINA
            or (UnitHPPerStamina and call(UnitHPPerStamina, unit))
        if plain(per) then
            -- (The first 20 points give 1 health each on classic rules.)
            local base = type(HEALTH_PER_STAMINA) == "number" and math.min(20, eff) or 0
            add("Health", base + (eff - base) * per, "+%d")
        end
    elseif i == 4 then -- Intellect
        local hasMana = call(UnitPowerMax, unit, 0)
        if type(MANA_PER_INTELLECT) == "number" and plain(hasMana) and hasMana > 0 then
            local base = math.min(20, eff)
            add("Mana", base + (eff - base) * MANA_PER_INTELLECT, "+%d")
        end
        local scrit = pct(GetSpellCritChanceFromStat, i, eff)
        if scrit then
            add("Spell crit chance", scrit, "+%.2f%%")
        elseif GetSpellCritChanceFromIntellect then
            add("Spell crit chance", call(GetSpellCritChanceFromIntellect, unit), "+%.2f%%")
        end
    elseif i == 5 then -- Spirit
        -- (the game's sheet: per second, shown per five; health at the
        -- standing rate, three quarters)
        local hr = player and GetHealthRegenFromSpirit and call(GetHealthRegenFromSpirit)
        local mr = player and GetManaRegenFromSpirit and call(GetManaRegenFromSpirit)
        local hasMana = call(UnitPowerMax, unit, 0)
        if plain(hr) then
            add("Health regen out of combat", hr * 0.75 * 5, "%.1f per 5s")
        elseif GetUnitHealthRegenRateFromSpirit then
            add("Health regen out of combat", call(GetUnitHealthRegenRateFromSpirit, unit), "%d per tick")
        end
        if plain(mr) then
            if plain(hasMana) and hasMana > 0 then add("Mana regen while not casting", mr * 5, "%.1f per 5s") end
        elseif GetUnitManaRegenRateFromSpirit then
            local m = call(GetUnitManaRegenRateFromSpirit, unit)
            if plain(m) then add("Mana regen while not casting", m * 5, "%d per 5s") end
        end
    end
    return out
end

-- (0.1.901) The five in a fight. Seen on 0.1.900: "on mouseover, the
-- stat cards no longer read the effects of the stat. after combat the
-- effects return". UnitStat's four values are hidden in a fight, and what
-- an attribute gives is worked out from them, so a tile's tooltip was its
-- name and the live figure alone, and the graph's shapes were put away.
-- Your own five are kept at every reading that can be read (the sheet
-- drawn, a fight beginning or ending, entering the world), with the lines
-- of what each gives made THEN (whether the game's own sums take a plain
-- figure in a fight is not known). While the live ones are hidden a
-- tooltip goes by the kept ones and says so; the tile's own figure stays
-- the live one, written by the game.
local ATTR_KEPT = {}
-- (0.1.1042) An attribute's base. Seen with a picture: "Spirit 50", then
-- "Base 50" and "Bonus +10". UnitStat's FIRST value is not the base: the
-- game's own tooltip (PaperDollFrameStats.lua, PaperDollFrame_SetStatTooltip)
-- writes the base as that value less the bonus and the penalty. Ours wrote
-- the first value itself, so the base read as the total whenever there was
-- a bonus. Nothing where any of the three can't be read.
function C.AttrBase(stat, pos, neg)
    if not plain(stat, pos, neg) then return nil end
    return math.max(0, stat - pos - neg)
end
-- The lines under a tile's top row: base, bonus, penalty. The base only
-- beside a bonus or a penalty: alone it is the top row's figure again
-- ("is Base necessary here? it just repeats the value we have in the
-- first row").
function C.AttrLines(tip, base, pos, neg)
    local up, down = plain(pos) and pos > 0, plain(neg) and neg < 0
    if not (up or down) then return end
    if plain(base) then tip:AddDoubleLine("Base", string.format("%d", base), 0.6, 0.6, 0.65, 1, 1, 1) end
    if up then tip:AddDoubleLine("Bonus", string.format("+%d", pos), 0.6, 0.6, 0.65, GREEN[1], GREEN[2], GREEN[3]) end
    if down then tip:AddDoubleLine("Penalty", string.format("%d", neg), 0.6, 0.6, 0.65, RED[1], RED[2], RED[3]) end
end
-- A graph corner's tooltip: its base is written only with a part from
-- gear, from buffs, or a penalty beside it.
function C.CornerBase(bare, gear, buff, neg)
    if not plain(bare) then return false end
    return (plain(gear) and gear > 0) or (plain(buff) and buff > 0) or (plain(neg) and neg < 0) or false
end
function C.KeepAttrs()
    for i = 1, 5 do
        local base, eff, pos, neg = call(UnitStat, "player", i)
        if plain(base, eff, pos, neg) then
            base = C.AttrBase(base, pos, neg)
            local ok, fx = pcall(attrEffects, i, "player", eff)
            local k = ATTR_KEPT[i] or {}
            k.base, k.eff, k.pos, k.neg, k.fx = base, eff, pos, neg, ok and fx or {}
            ATTR_KEPT[i] = k
        end
    end
end
-- The kept figures of your attribute i, only while the live one (eff) is
-- hidden; nothing for anyone else, or when nothing was ever read.
function C.AttrKept(unit, i, eff)
    if unit ~= "player" or eff == nil or plain(eff) then return nil end
    return ATTR_KEPT[i]
end
-- What a tile's tooltip goes by: base, bonus, penalty, the lines of what
-- it gives, and whether those are from before the fight.
function C.AttrFacts(unit, i, base, eff, pos, neg)
    local k = C.AttrKept(unit, i, eff)
    if k then return k.base, k.pos, k.neg, k.fx, true end
    local ok, fx = pcall(attrEffects, i, unit, eff)
    return base, pos, neg, ok and fx or {}, false
end
-- The end of a tile's tooltip, the same for the tiles and the graph's
-- corners: what the attribute gives, and the note.
function C.AttrTail(tip, fx, kept, r, g, b)
    if fx and #fx > 0 then
        tip:AddLine(" ")
        for _, e in ipairs(fx) do tip:AddDoubleLine(e[1], e[2], r, g, b, 1, 1, 1) end
    end
    if kept then
        tip:AddLine(" ")
        tip:AddLine(C.KEPT_NOTE, 0.6, 0.6, 0.65, true)
    end
end

-- The graph's three shapes. The game gives one bonus per attribute, gear
-- and buffs together; the gear's share is added up here from what is worn
-- (the item's own stats: an enchant counts with the buffs), and the rest is
-- called buffs. Only the player has gear to add up.
local GEAR_KEY = { "ITEM_MOD_STRENGTH_SHORT", "ITEM_MOD_AGILITY_SHORT", "ITEM_MOD_STAMINA_SHORT",
                   "ITEM_MOD_INTELLECT_SHORT", "ITEM_MOD_SPIRIT_SHORT" }
local NO_GEAR = {}
local function updateRadar(card, unit, gearOver)
    local rd = card.radar
    if not rd then return end
    local gear = rd.gear
    for i = 1, 5 do gear[i] = gearOver and gearOver[i] or 0 end
    local getStats = (C_Item and C_Item.GetItemStats) or _G.GetItemStats
    if unit == "player" and getStats and not gearOver then
        for slot = 1, 19 do
            local link = GetInventoryItemLink("player", slot)
            if link then
                local ok, st = pcall(getStats, link)
                if ok and type(st) == "table" then
                    for i = 1, 5 do
                        local v = st[GEAR_KEY[i]]
                        if plain(v) then gear[i] = gear[i] + v end
                    end
                end
            end
        end
    end
    local top, bad = 0, false
    for i, src in ipairs(card.attrs) do
        local tile = card.corners[i]
        tile.bare, tile.gear, tile.buff = nil, nil, nil
        local eff, pos, neg = src.eff, src.pos, src.neg
        tile.eff, tile.pos, tile.neg, tile.unit, tile.index, tile.unknown = eff, pos, neg, src.unit, src.index, src.unknown
        tile.added = src.added
        -- (0.1.901: in a fight the shapes are those of before it)
        local k = C.AttrKept(unit, i, eff)
        if k then eff, pos, neg = k.eff, k.pos, k.neg end
        -- (Every corner is written before giving up on the shapes: it
        -- used to stop at the first unknown one, and a creature was left
        -- with the numbers of the last player looked at.)
        tile.value:SetText(fmt(src.eff, "%d") or (unit == "player" and "0" or "?"))
        rd.raw[i], rd.e[i] = src.eff, nil
        if not (plain(eff) and plain(pos) and plain(neg)) then
            bad = true
        else
            rd.e[i], rd.b[i], rd.g[i], rd.f[i] = eff, math.max(0, eff - pos - neg),
                math.min(math.max(pos, 0), gear[i]), math.max(0, pos - math.min(math.max(pos, 0), gear[i]))
            local bare = math.max(0, eff - pos - neg)
            local g = math.min(math.max(pos, 0), gear[i])
            tile.bare, tile.gear, tile.buff = bare, g, math.max(0, pos - g)
            rd.v[3][i], rd.v[2][i], rd.v[1][i] = bare, bare + g, math.max(0, eff)
            top = math.max(top, eff, bare + g)
        end
    end
    if card.bars then pcall(card.bars.fill, rd, unit) end
    if bad or top <= 0 then rd.shapes:Hide(); card.radarScale:SetText(""); return end
    local scale = math.ceil(top / 10) * 10
    for n = 1, 3 do
        for i = 1, 5 do rd.v[n][i] = math.min(1, rd.v[n][i] / scale) end
        rd.draw(rd.layers[n], rd.v[n])
    end
    card.radarScale:SetText("")
    rd.shapes:Show()
end

-- Returns whether the unit reports any attributes (some pets, demons on
-- this client, report none: their tiles are hidden).
local function updateAttrs(card, unit)
    local any = false
    if (unit or "player") == "player" then pcall(C.KeepAttrs) end
    for i, tile in ipairs(card.attrs) do
        local base, eff, pos, neg = call(UnitStat, unit or "player", i)
        tile.base, tile.eff, tile.pos, tile.neg = C.AttrBase(base, pos, neg), eff, pos, neg   -- (0.1.1042: the base, not the game's first value)
        tile.unit, tile.index, tile.unknown, tile.added = unit or "player", i, nil, nil
        tile.value:SetText(fmt(eff, "%d") or "0")
        local k = C.AttrKept(unit or "player", i, eff)
        local col = buffColor(k and k.pos or pos, k and k.neg or neg) or T.text
        tile.value:SetTextColor(col[1], col[2], col[3])
        if not plain(eff) or eff ~= 0 then any = true end
    end
    local show = any or (unit or "player") == "player"
    for _, tile in ipairs(card.attrs) do tile:SetShown(show) end
    -- (0.1.874) A unit with no attributes (a pet: "Pets no longer have
    -- primary attributes", the game's own sheet) has a card without the
    -- tiles, the graph and the switch. Only on a reading that can be
    -- judged: in a fight the five are hidden, and the card stays as it is.
    local judged = true
    for _, tile in ipairs(card.attrs) do if not plain(tile.eff) then judged = false end end
    if card.setAttrs and (judged or show ~= false and card.attrsOn == nil) then card.setAttrs(show) end
    pcall(updateRadar, card, unit or "player")
    return any
end

local function updateResists(chips, unit)
    for _, chip in ipairs(chips) do
        local _, _, totalR = call(UnitResistance, unit or "player", chip.school) -- (base, real, EFFECTIVE, bonus)
        chip.value = totalR
        chip.fs:SetText(fmt(totalR, "%d") or "0")
    end
end

-- ── Reputation ────────────────────────────────────────────────────────────
local function factionAt(i)
    local R = C_Reputation
    if R and R.GetFactionDataByIndex then return call(R.GetFactionDataByIndex, i) end
    local name, desc, standing, bMin, bMax, val, _, _, isHeader, isCollapsed, hasRep, isWatched, isChild =
        call(GetFactionInfo, i)
    if not name then return end
    return { name = name, description = desc, reaction = standing, currentReactionThreshold = bMin,
             nextReactionThreshold = bMax, currentStanding = val, isHeader = isHeader,
             isCollapsed = isCollapsed, isHeaderWithRep = hasRep, isWatched = isWatched, isChild = isChild }
end

local function toggleFactionHeader(i, collapsed)
    local R = C_Reputation or {}
    local fn = collapsed and (R.ExpandFactionHeader or _G.ExpandFactionHeader)
        or (R.CollapseFactionHeader or _G.CollapseFactionHeader)
    call(fn, i)
    C:Refresh()
end

local function watchFaction(i, watched)
    local R = C_Reputation or {}
    local fn = R.SetWatchedFactionByIndex or _G.SetWatchedFactionIndex
    call(fn, watched and 0 or i)
    C:Refresh()
end

local function repData()
    local d = {}
    local R = C_Reputation
    local n = call(R and R.GetNumFactions or _G.GetNumFactions) or 0
    for i = 1, n do
        local f = factionAt(i)
        if f and f.name then
            local indent = f.isChild and 12 or 0
            if f.isHeader and not f.isHeaderWithRep then
                table.insert(d, { kind = "header", text = f.name, collapsed = f.isCollapsed, indent = indent,
                    onClick = function() toggleFactionHeader(i, f.isCollapsed) end })
            else
                local r = f.reaction or 4
                local lo, hi, cur = f.currentReactionThreshold or 0, f.nextReactionThreshold or 1, f.currentStanding or 0
                local label = _G["FACTION_STANDING_LABEL" .. r] or REACTION_NAME[r] or ""
                local span, into = hi - lo, cur - lo
                table.insert(d, {
                    kind = "bar", label = f.name, min = 0, max = math.max(span, 1), value = into,
                    text = label .. "   " .. into .. " / " .. span,
                    color = REACTION[r] or REACTION[4], active = f.isWatched, indent = f.isHeader and indent or indent + 12,
                    onClick = function() watchFaction(i, f.isWatched) end,
                    tooltip = function(tip)
                        tip:SetText(f.name, 1, 1, 1)
                        if f.description and f.description ~= "" then tip:AddLine(f.description, 0.8, 0.8, 0.8, true) end
                        tip:AddLine(f.isWatched and "Click to stop tracking" or "Click to track on the XP bar", 0.5, 0.75, 1)
                    end,
                })
            end
        end
    end
    return d
end

-- ── Skills ────────────────────────────────────────────────────────────────
-- Classic skill lines when the client has them; otherwise professions.
local SKILL_COLOR = { 0.35, 0.62, 0.90 }

-- Skill lines: the classic globals, or Forever's C_SkillInfo (same calls in a
-- namespace; it may return a table instead of separate values).
local function skillAPI()
    local S = C_SkillInfo
    if S and S.GetNumSkillLines then
        return S.GetNumSkillLines, S.GetSkillLineInfo, S.CollapseSkillHeader, S.ExpandSkillHeader
    end
    if _G.GetNumSkillLines then
        return GetNumSkillLines, GetSkillLineInfo, _G.CollapseSkillHeader, _G.ExpandSkillHeader
    end
end

local function skillLine(getInfo, i)
    local a, b, c, d, e, f, g, h, i2, j, k, l, m = call(getInfo, i)
    if type(a) ~= "table" then return a, b, c, d, e, f, g, h, i2, j, k, l, m end
    local t = a
    local name = t.skillName or t.name
    if not name and not C.loggedSkillKeys then
        C.loggedSkillKeys = true
        local keys = {}
        for key, v in pairs(t) do table.insert(keys, tostring(key) .. "=" .. tostring(v)) end
        MinimalUIDB.skillkeys = keys
    end
    return name, t.isHeader or t.header, t.isExpanded or t.expanded,
        t.skillRank or t.rank or t.currentRank, t.numTempPoints, t.skillModifier or t.modifier,
        t.skillMaxRank or t.maxRank, nil, nil, nil, nil, nil, t.skillDescription or t.description
end

local function skillsData()
    local d = {}
    local getNum, getInfo, collapse, expand = skillAPI()
    -- One-time record of what the skill API actually returns (saved on reload).
    if getNum and not C.skillDiag then
        C.skillDiag = true
        local function ser(...)
            local t = {}
            for i = 1, select("#", ...) do
                local v = select(i, ...)
                if type(v) == "table" then
                    local kv = {}
                    for k, x in pairs(v) do kv[#kv + 1] = tostring(k) .. "=" .. tostring(x) end
                    v = "{" .. table.concat(kv, ", ") .. "}"
                end
                t[i] = tostring(v)
            end
            return table.concat(t, " | ")
        end
        local diag = { "num: " .. ser(pcall(getNum)) }
        for i = 0, 4 do table.insert(diag, "info" .. i .. ": " .. ser(pcall(getInfo, i))) end
        local S = C_SkillInfo
        if S and S.GetSkillLineInfoByID then
            for _, id in ipairs({ 95, 162, 136, 173, 228, 109 }) do
                table.insert(diag, "byID " .. id .. ": " .. ser(pcall(S.GetSkillLineInfoByID, id)))
            end
        end
        if S and S.GetSelectedSkill then table.insert(diag, "selected: " .. ser(pcall(S.GetSelectedSkill))) end
        MinimalUIDB.skilldiag = diag
    end
    if getNum then
        local n = call(getNum) or 0
        local header, seen = nil, {}
        for i = 1, (plain(n) and n or 0) do
            local name, isHeader, _, rank, _, mod, maxRank, _, _, _, _, _, desc = skillLine(getInfo, i)
            if name then
                if isHeader then
                    -- Whether a header is open is read from the list itself
                    -- (rows follow it) rather than the API's flag, which
                    -- doesn't come back in a form we can read here.
                    header = { kind = "header", text = name, collapsed = true, index = i }
                    local h = header
                    h.onClick = function()
                        call(h.collapsed and expand or collapse, h.index)
                        C:Refresh()
                    end
                    seen = {}
                    table.insert(d, h)
                elseif not seen[name] then -- the list repeats some professions
                    seen[name] = true
                    if header then header.collapsed = false end
                    local tip = desc and desc ~= "" and function(t)
                        t:SetText(name, 1, 1, 1); t:AddLine(desc, 0.8, 0.8, 0.8, true)
                    end or nil
                    if plain(maxRank) and maxRank <= 1 then
                        -- Known/not-known skills (specs, armor): no bar.
                        table.insert(d, { kind = "stat", label = name, value = "Known", color = T.textDim,
                            labelColor = T.text, indent = 12, tooltip = tip })
                    else
                        local t = tostring(rank or 0) .. " / " .. tostring(maxRank or 0)
                        if plain(mod) and mod ~= 0 then t = t .. string.format("  (%+d)", mod) end
                        table.insert(d, { kind = "bar", label = name, min = 0,
                            max = plain(maxRank) and math.max(maxRank, 1) or 1,
                            value = rank or 0, text = t, color = SKILL_COLOR, indent = 12, tooltip = tip })
                    end
                end
            end
        end
        if #d > 0 then return d end
    end

    if not _G.GetProfessions then return d end
    local p1, p2, arch, fish, cook, extra = call(GetProfessions)
    local function prof(index, rows)
        if not index then return end
        local name, icon, rank, maxRank, _, _, _, mod = call(GetProfessionInfo, index)
        if not name then return end
        local t = tostring(rank) .. " / " .. tostring(maxRank)
        if plain(mod) and mod > 0 then t = t .. string.format("  (+%d)", mod) end
        table.insert(rows, { kind = "bar", label = name, icon = icon, min = 0,
            max = plain(maxRank) and math.max(maxRank, 1) or 1, value = rank or 0, text = t, color = SKILL_COLOR })
    end
    local function group(title, list)
        local rows = {}
        for _, i in ipairs(list) do prof(i, rows) end
        if #rows == 0 then return end
        table.insert(d, { kind = "header", text = title })
        for _, r in ipairs(rows) do table.insert(d, r) end
    end
    group(PROFESSIONS_PRIMARY or "Professions", { p1 or false, p2 or false })
    group("Secondary skills", { cook or false, fish or false, arch or false, extra or false })
    return d
end

-- ── Currency ──────────────────────────────────────────────────────────────
local function currencyData()
    local d, CI = {}, C_CurrencyInfo
    local n = CI and call(CI.GetCurrencyListSize) or 0
    if not plain(n) then return d end
    for i = 1, n do
        local c = call(CI.GetCurrencyListInfo, i)
        if c and c.name then
            if c.isHeader then
                table.insert(d, { kind = "header", text = c.name, collapsed = not c.isHeaderExpanded,
                    onClick = function() call(CI.ExpandCurrencyList, i, not c.isHeaderExpanded); C:Refresh() end })
            else
                local v = fmt(c.quantity, "%d") or "0"
                if plain(c.quantity, c.maxQuantity) and c.maxQuantity > 0 then
                    v = string.format("%d / %d", c.quantity, c.maxQuantity)
                end
                table.insert(d, { kind = "stat", label = c.name, value = v, icon = c.iconFileID, indent = 12,
                    tooltip = function(tip)
                        if tip.SetCurrencyToken then tip:SetCurrencyToken(i) else tip:SetText(c.name) end
                    end })
            end
        end
    end
    return d
end

-- ── Honor ─────────────────────────────────────────────────────────────────
-- Classic honor stats; return shapes vary by client, so values are read
-- loosely: first = honorable kills, later numbers = honor.
local HONOR_COLOR = { 0.88, 0.72, 0.36 }

local function honorData()
    local d = {}
    local function sec(title, rows)
        if #rows == 0 then return end
        table.insert(d, { kind = "header", text = title })
        for _, r in ipairs(rows) do table.insert(d, r) end
    end
    local function st(rows, label, v)
        local s = fmt(v, "%d")
        if s ~= nil then table.insert(rows, { kind = "stat", label = label, value = s }) end
    end
    local function vals(fn)
        local t = { call(fn) }
        return t, table.maxn(t)
    end

    local rows = {}
    local rank = call(UnitPVPRank, "player")
    if plain(rank) and rank > 0 then
        local rname, rnum = call(GetPVPRankInfo, rank)
        local prog = call(GetPVPRankProgress)
        if rname and plain(prog) then
            table.insert(rows, { kind = "bar", label = rname, min = 0, max = 1, value = prog, color = HONOR_COLOR,
                text = string.format("Rank %d   %d%%", plain(rnum) and rnum or 0, prog * 100) })
        elseif rname then
            st(rows, rname, rnum)
        end
    end
    sec("Rank", rows)

    for _, p in ipairs({ { "Today", _G.GetPVPSessionStats }, { "Yesterday", _G.GetPVPYesterdayStats },
                         { "This week", _G.GetPVPThisWeekStats }, { "Last week", _G.GetPVPLastWeekStats } }) do
        rows = {}
        local t, n = vals(p[2])
        st(rows, "Honorable kills", t[1])
        if n >= 2 then st(rows, "Honor", p[1] == "Last week" and n >= 4 and t[3] or t[n]) end
        sec(p[1], rows)
    end

    rows = {}
    local t, n = vals(_G.GetPVPLifetimeStats)
    st(rows, "Honorable kills", t[1])
    if n >= 3 and plain(t[2]) and t[2] > 0 then st(rows, "Dishonorable kills", t[2]) end
    local highest = n >= 2 and t[n]
    if plain(highest) and highest > 0 then
        local hname = call(GetPVPRankInfo, highest)
        if hname then table.insert(rows, { kind = "stat", label = "Highest rank", value = hname }) end
    end
    sec("Lifetime", rows)
    return d
end

-- ── Statistics ────────────────────────────────────────────────────────────
-- The game's own tallies (creatures killed, deaths, gold, quests...), which
-- this client keeps but shows only inside the achievements window. The
-- categories as the game groups them: a top one as a header, the ones under
-- it as headers set in. A tally the game has nothing for yet ("--") is left
-- out, and a category with nothing left goes with it, unless "Not yet
-- counted" at the bottom is opened. Headers fold (kept in db.collapsed).
local function statisticsData()
    local d = {}
    local cats = call(GetStatisticsCategoryList)
    if type(cats) ~= "table" then return d end
    local showAll = C.db.statsAll and true or false
    local top, kids, hidden = {}, {}, 0
    for _, id in ipairs(cats) do
        local name, parent = call(GetCategoryInfo, id)
        if type(name) == "string" and not secret(name) and plain(parent) then
            if parent == -1 then top[#top + 1] = { id = id, name = name }
            else kids[parent] = kids[parent] or {}; table.insert(kids[parent], { id = id, name = name }) end
        end
    end
    local function rowsOf(id, indent)
        local rows = {}
        local n = call(GetCategoryNumAchievements, id)
        if not plain(n) then return rows end
        for k = 1, n do
            local sid, sname = call(GetAchievementInfo, id, k)
            if sid ~= nil and type(sname) == "string" and not secret(sname) then
                local v = call(GetStatistic, sid)
                local empty = v == nil or (not secret(v) and (v == "--" or v == ""))
                if empty then hidden = hidden + 1 end
                if not empty or showAll then
                    rows[#rows + 1] = { kind = "stat", label = sname, value = empty and "--" or v, indent = indent,
                                        color = empty and T.textDim or nil, labelColor = empty and T.textDim or nil }
                end
            end
        end
        return rows
    end
    local function section(c, indent, glyphless)
        local key = "stat:" .. c.id
        local col = C.db.collapsed[key]
        local own = rowsOf(c.id, indent + 12)
        local subs = {}
        for _, k in ipairs(kids[c.id] or {}) do
            local r = rowsOf(k.id, indent + 24)
            if #r > 0 then subs[#subs + 1] = { c = k, rows = r } end
        end
        if #own == 0 and #subs == 0 then return end
        table.insert(d, { kind = "header", text = c.name, collapsed = col, indent = indent,
            onClick = function() C.db.collapsed[key] = not col; C:Refresh() end })
        if col then return end
        for _, r in ipairs(own) do table.insert(d, r) end
        for _, sub in ipairs(subs) do
            local skey = "stat:" .. sub.c.id
            local scol = C.db.collapsed[skey]
            table.insert(d, { kind = "header", text = sub.c.name, collapsed = scol, indent = indent + 12,
                onClick = function() C.db.collapsed[skey] = not scol; C:Refresh() end })
            if not scol then for _, r in ipairs(sub.rows) do table.insert(d, r) end end
        end
    end
    for _, c in ipairs(top) do section(c, 0) end
    if hidden > 0 then
        table.insert(d, { kind = "header", text = "Not yet counted (" .. hidden .. ")", collapsed = not showAll,
            onClick = function() C.db.statsAll = not showAll; C:Refresh() end })
    end
    return d
end

-- ── Pet ───────────────────────────────────────────────────────────────────
local HAPPINESS = { { "Unhappy", RED }, { "Content", { 0.95, 0.80, 0.30, 1 } }, { "Happy", GREEN } }
C.PET_MOOD = HAPPINESS

local function updatePet(page)
    if not UnitExists("pet") then return end
    -- Re-set the model only when the pet changes (or the page is reopened),
    -- not on every stat/aura refresh.
    local guid = UnitGUID("pet")
    if secret(guid) or guid ~= page.guid or not page.model:IsVisible() or page.stale then
        -- (the same creature, the page only opened again, or one that
        -- can't be told in a fight: its camera is kept as it was read)
        local same = not page.stale and (secret(guid) or guid == page.guid)
        page.guid, page.stale = guid, false
        C.Stand.Begin(page.model, same)
        page.model:SetUnit("pet")
        page.model:SetFacing(page.model.facing)
        -- Pull the camera back a little: pets (and their effects, like an
        -- imp's flames) are bulkier than characters and clipped at the edges.
        pcall(page.model.SetCamDistanceScale, page.model, 1.25)
        C.Stand.Settle(page.model)
    end
    updateResists(page.card.resists, "pet")
    pcall(updateAttrs, page.card, "pet")
    local ok, d = pcall(statsData, "pet")
    if ok then page.card.list:SetData(d) end

    local cur, max = call(GetPetExperience)
    if plain(cur, max) and max > 0 then
        page.xp.bar:SetMinMaxValues(0, max)
        page.xp.bar:SetValue(cur)
        page.xp.label:SetText(string.format("Experience   %d / %d", cur, max))
        page.xp:Show()
    else
        page.xp:Hide()
    end

    local parts = {}
    -- (the game's own answer where it gives one: Bars.lua ns.PetMoodNow)
    local happy, dmg
    if ns.PetMoodNow then happy, dmg = ns.PetMoodNow() end
    local h = plain(happy) and HAPPINESS[happy]
    if h then
        local c = h[2]
        table.insert(parts, string.format("|cff%02x%02x%02x%s|r", c[1] * 255, c[2] * 255, c[3] * 255, h[1]))
        if plain(dmg) then table.insert(parts, string.format("%d%% damage", dmg)) end
    end
    -- Forever: the mood from the hidden happiness value (see Bars.lua),
    -- the matching word faded in by the client; not happy pulses.
    local curves = not h and ns.PetMoodCurves and ns.PetMoodCurves()
    local shown = false
    if curves then
        shown = pcall(function()
            for i = 1, 3 do ns.PetMoodWord(page.moodWords[i], curves, i) end
        end)
    end
    page.moodBox:SetShown(shown)
    -- (loyalty and training points are in the card's Details: PET)
    page.status:SetText(table.concat(parts, "   ·   "))
end

-- ── Build ─────────────────────────────────────────────────────────────────
-- ── Roster (0.1.670, asked for) ───────────────────────────────────────────
-- Every character of yours the addon has seen, each with its sheet as it
-- stood when it was last played with the addon on: a snapshot, and each
-- says how old. A character is a heading (click to open); under it, where
-- it was, what it has, its attributes, its professions and what it wears.
local rosterOpen = {}
-- (0.1.671: and what each one carries, from the record the item tooltips
-- already keep (MinimalUIDB.inv: bags, and the bank as of its last
-- opening). Two headings under the character, shut until clicked: a full
-- bank is a long list. Best quality first, then by name.)
local rosterRetry = false
local function carriedRows(d, who, part, title, t)
    if type(t) ~= "table" or next(t) == nil then return end
    local items, kinds, unknown = {}, 0, false
    for id, n in pairs(t) do
        if plain(id) then
            kinds = kinds + 1
            local name, _, q, _, _, _, _, _, _, tex = call((C_Item and C_Item.GetItemInfo) or GetItemInfo, id)
            if not (type(name) == "string" and not secret(name)) then
                name, unknown = nil, true
                if C_Item and C_Item.RequestLoadItemDataByID then pcall(C_Item.RequestLoadItemDataByID, id) end
            end
            items[#items + 1] = { id = id, n = plain(n) and n or 1, name = name, q = plain(q) and q or 1, tex = tex }
        end
    end
    local key = who .. "\001" .. part
    local open = rosterOpen[key] == true
    d[#d + 1] = { kind = "header", text = title .. "   |cff9a9aa5" .. kinds .. (kinds == 1 and " kind of item" or " kinds of item") .. "|r",
        collapsed = not open, indent = 12,
        onClick = function() rosterOpen[key] = not open; C:Refresh() end }
    if not open then return end
    table.sort(items, function(a, b)
        if a.q ~= b.q then return a.q > b.q end
        if (a.name or "~") ~= (b.name or "~") then return (a.name or "~") < (b.name or "~") end
        return a.id < b.id
    end)
    for _, it in ipairs(items) do
        local qc = ITEM_QUALITY_COLORS and ITEM_QUALITY_COLORS[it.q]
        local id = it.id
        d[#d + 1] = { kind = "stat", icon = it.tex, indent = 24,
            label = it.name or "|cff6e6e78...|r",
            labelColor = qc and { qc.r, qc.g, qc.b } or T.text,
            value = it.n > 1 and ("x" .. it.n) or "", color = T.textDim,
            tooltip = function(tip)
                if not pcall(tip.SetHyperlink, tip, "item:" .. id) then tip:SetText(it.name or ("item " .. id)) end
            end }
    end
    -- (Names the game had not loaded: looked at once more, a moment on.)
    if unknown and not rosterRetry then
        rosterRetry = true
        C_Timer.After(0.6, function()
            rosterRetry = false
            if win and win:IsShown() and C.tab == "roster" then C:Refresh() end
        end)
    end
end
local POWER_NAME = { MANA = "Mana", RAGE = "Rage", ENERGY = "Energy", FOCUS = "Focus" }
local STAT_NAME = { "Strength", "Agility", "Stamina", "Intellect", "Spirit" }
local function rosterData()
    local d = {}
    local A = ns.Alts
    if not (A and A.on and A.Roster) then return d end
    for _, e in ipairs(A.Roster()) do
        local ch, who = e.ch, e.who
        local open = rosterOpen[who]
        if open == nil then open = e.me end
        local cls = ch.c and (LOCALIZED_CLASS_NAMES_MALE and LOCALIZED_CLASS_NAMES_MALE[ch.c] or ch.c) or ""
        local head = A.ClassHex(ch.c) .. who .. "|r   |cff9a9aa5"
            .. (ch.l and ("level " .. ch.l .. " ") or "") .. (ch.r and (ch.r .. " ") or "") .. cls
            .. "   \194\183   " .. (e.me and "you, now" or ("seen " .. A.Ago(ch.t))) .. "|r"
        d[#d + 1] = { kind = "header", text = head, collapsed = not open,
            onClick = function() rosterOpen[who] = not open; C:Refresh() end }
        if open then
            -- (0.1.672: the whole sheet, laid out as your own is. Yours
            -- is the Character tab; another's opens in the inspection
            -- window, from what is on file.)
            d[#d + 1] = { kind = "stat", wide = true, indent = 12, labelColor = T.accent,
                label = e.me and "Open your character sheet" or "Open the full sheet", value = "",
                onClick = function()
                    if e.me then return C:SetTab("gear") end
                    local Im = ns.modules.Inspect
                    if Im and Im.OpenSnapshot then Im:OpenSnapshot(who, ch) end
                end }
            local rows = {}
            local function stat(label, value)
                if value ~= nil and value ~= "" then rows[#rows + 1] = { kind = "stat", label = label, value = value } end
            end
            -- (0.1.812: figures only from a reading taken with the
            -- character there; one taken on the way out was all zeros.)
            local seen = plain(ch.hp) and ch.hp > 0
            stat("Last seen in", ch.z)
            stat("Money", seen and ch.m and ns.Money and ns.Money(ch.m) or nil)
            if ch.xp then stat("Into this level", ch.xp .. "%" .. ((ch.rx or 0) > 0 and "  (rested)" or "")) end
            if seen then
                stat("Health", ch.hp)
                if ch.mp and ch.mp > 0 then stat(POWER_NAME[ch.pt or ""] or "Power", ch.mp) end
                stat("Armor", ch.ar)
                if type(ch.s) == "table" and plain(ch.s[3]) and ch.s[3] > 0 then
                    for i = 1, 5 do stat(STAT_NAME[i], ch.s[i]) end
                end
            end
            for i = 1, #rows, 2 do d[#d + 1] = { kind = "pair", a = rows[i], b = rows[i + 1] } end
            if type(ch.pr) == "table" and #ch.pr > 0 then
                for i = 1, #ch.pr, 3 do
                    local name, rank, max = ch.pr[i], ch.pr[i + 1], ch.pr[i + 2]
                    d[#d + 1] = { kind = "bar", label = name, min = 0, max = math.max(max or 0, 1), value = rank or 0,
                        text = tostring(rank) .. (max and max > 0 and (" / " .. max) or ""), indent = 12 }
                end
            end
            -- (0.1.809, asked for: the skills, as the Skills tab lists
            -- them. Folded until asked for: the sheet is long already.
            -- The professions above are not said twice.)
            do
                local groups, total = nil, 0
                if A.SkillGroups then groups, total = A.SkillGroups(ch) end
                if groups and total > 0 then
                    local key = who .. "\001skills"
                    local sopen = rosterOpen[key] == true
                    d[#d + 1] = { kind = "header", text = "Skills   |cff9a9aa5" .. total .. "|r", collapsed = not sopen, indent = 12,
                        onClick = function() rosterOpen[key] = not sopen; C:Refresh() end }
                    if sopen then
                        for _, g in ipairs(groups) do
                            if g.name ~= "" then
                                d[#d + 1] = { kind = "stat", wide = true, indent = 24, label = g.name, labelColor = T.text, value = "" }
                            end
                            for _, s in ipairs(g.lines) do
                                if s.max <= 1 then
                                    -- (known or not: a class's schools, armour, a language)
                                    d[#d + 1] = { kind = "stat", indent = 36, label = s.name, value = "Known", color = T.textDim }
                                else
                                    local t = s.rank .. " / " .. s.max
                                    if s.mod ~= 0 then t = t .. string.format("  (%+d)", s.mod) end
                                    d[#d + 1] = { kind = "bar", label = s.name, min = 0, max = math.max(s.max, 1), value = s.rank,
                                        text = t, color = SKILL_COLOR, indent = 36 }
                                end
                            end
                        end
                    end
                elseif not groups then
                    d[#d + 1] = { kind = "stat", wide = true, indent = 12,
                        label = "Skills: on file once this character has been played again.", value = "" }
                end
            end
            local any = false
            for _, slot in ipairs(A.SLOT_ORDER) do
                local link = type(ch.g) == "table" and ch.g[slot]
                if type(link) == "string" then
                    any = true
                    local name = link:match("%[(.-)%]") or "?"
                    local icon, q
                    if C_Item and C_Item.GetItemInfoInstant then
                        local _, _, _, _, tex = call(C_Item.GetItemInfoInstant, link)
                        icon = tex
                    end
                    if C_Item and C_Item.GetItemQualityByID then q = call(C_Item.GetItemQualityByID, link) end
                    local qc = plain(q) and ITEM_QUALITY_COLORS and ITEM_QUALITY_COLORS[q]
                    d[#d + 1] = { kind = "stat", icon = icon, indent = 12, label = name,
                        labelColor = qc and { qc.r, qc.g, qc.b } or T.text,
                        value = A.SlotName(slot), color = T.textDim,
                        onClick = function()
                            if IsModifiedClick and (IsModifiedClick("CHATLINK") or IsModifiedClick("DRESSUP")) and HandleModifiedItemClick then
                                HandleModifiedItemClick(link)
                            end
                        end,
                        tooltip = function(tip)
                            if not pcall(tip.SetHyperlink, tip, link) then tip:SetText(name) end
                        end }
                end
            end
            if not any then
                d[#d + 1] = { kind = "stat", wide = true, indent = 12, label = "Nothing worn was on file.", value = "" }
            end
            local inv = MinimalUIDB and type(MinimalUIDB.inv) == "table"
                and MinimalUIDB.inv[who .. "-" .. (ns.RealmName and ns:RealmName() or "")]
            if type(inv) == "table" then
                carriedRows(d, who, "bags", "In the bags", inv.bags)
                carriedRows(d, who, "bank", "In the bank", inv.bank)
            end
        end
    end
    return d
end

-- kw: words that identify the matching tab on Blizzard's character screen.
local TABS = {
    { key = "gear", label = "Character", kw = { "character" } },
    { key = "pet", label = "Pet", kw = { "pet" },
      available = function() return (call(HasPetUI)) and UnitExists("pet") and true or false end },
    { key = "rep", label = "Reputation", kw = { "reputation" } },
    { key = "skills", label = "Skills", kw = { "skill", "profession" },
      available = function() return skillAPI() ~= nil or _G.GetProfessions ~= nil end },
    { key = "crafts", label = "Crafts", kw = {},
      available = function()
          local A = ns.Alts
          return (A and A.on and C.db and C.db.craftMarks ~= false and A.ForMe().makers > 0) and true or false
      end },
    { key = "roster", label = "Roster", kw = {},
      available = function()
          local A = ns.Alts
          return (A and A.on and A.Roster and #A.Roster() > 0) and true or false
      end },
    { key = "currency", label = "Currency", kw = { "currency", "token" },
      available = function()
          local n = C_CurrencyInfo and call(C_CurrencyInfo.GetCurrencyListSize)
          return plain(n) and n > 0
      end },
    { key = "honor", label = "Honor", kw = { "honor", "pvp" },
      available = function() return _G.GetPVPLifetimeStats ~= nil or _G.UnitPVPRank ~= nil end },
    { key = "stats", label = "Statistics", kw = { "statistic" },
      available = function() return _G.GetStatistic ~= nil and _G.GetStatisticsCategoryList ~= nil and _G.GetCategoryInfo ~= nil end },
}
local TAB_BY_KEY = {}
for _, t in ipairs(TABS) do TAB_BY_KEY[t.key] = t end

local function tabAvailable(key)
    local t = TAB_BY_KEY[key]
    return t and (not t.available or t.available()) or false
end

-- Lay out the visible tab pills (pet comes and goes; Blizzard-only tabs are
-- shown while Blizzard shows them).
local function layoutTabs()
    local x = 20
    for _, b in ipairs(tabButtons) do
        local show
        if b.blizzTab then show = b.blizzTab:IsShown() else show = tabAvailable(b.key) end
        b:SetShown(show)
        if show then
            b:ClearAllPoints()
            b:SetPoint("TOPLEFT", win, "TOPLEFT", x, -TABS_Y)
            x = x + b:GetWidth() + 6
        end
    end
end

function C:SetTab(key)
    if not pages[key] or not tabAvailable(key) then key = "gear" end
    if key == "roster" and ns.Alts and ns.Alts.ReadNow then ns.Alts.ReadNow() end -- (your own line: of this minute)
    self.tab = key
    for k, p in pairs(pages) do p:SetShown(k == key) end
    for _, b in ipairs(tabButtons) do b.selected = (b.key == key); b:Repaint() end
    self:Refresh()
end

-- Open Blizzard's character screen on one of its own tabs.
local function openBlizzardTab(blizzTab)
    C.bypass = true
    win:Hide()
    ShowUIPanel(CharacterFrame)
    if blizzTab and blizzTab:IsEnabled() then blizzTab:Click() end
end

-- Model on a soft spotlight (tinted) with a floor shadow. The model fits
-- itself inside its frame with empty space under the feet, so the frame sits
-- DROP lower to plant the feet on the shadow; it stays at the page's own
-- frame level so tiles and bars drawn over its lower edge keep their clicks.
-- ── A model stood on its floor (0.1.874) ──────────────────────────────────
-- Reported with a picture of the pet page: "the model is not bottomed
-- out". MEASURED on it: the cat's box ran from 108 to 249 under the
-- page's top, its middle 4 off the middle of the model's frame, its feet
-- 33 over the shadow. So the game's camera looks at a creature's MIDDLE,
-- and how high the feet come depends on the creature's shape; no one
-- number moves every pet onto the floor.
-- The game's own way to take a model's camera over (Blizzard_SharedXML/
-- Mainline/ModelFrames.lua, Model_ApplyUICamera; RecruitAFriendFrame's
-- OnModelLoaded): MakeCurrentCameraCustom, then SetCameraTarget and
-- SetCameraPosition in the model's own space (height is the third
-- number there: the game's UI camera sits 4 along the first). ASSUMED,
-- not in the source: a creature's ground is height 0 in that space. So:
-- the camera stays where the game put it and is TURNED down, to the
-- ground under the point it looked at (a camera turned where it stands
-- sees the creature from the same place: the same picture, moved; one
-- lowered to the ground would look up at it). The feet are then at the
-- frame's exact middle, whatever the shape and the lens, and
-- SetViewTranslation (the artifact
-- window moves its model 88 to the left with it) moves the picture down
-- by a known amount, onto the floor's line.
-- MinimalUIDB.petstand: the last eight outcomes in words. READ IT FIRST.
local STAND = { CALLS = { "MakeCurrentCameraCustom", "GetCameraTarget", "GetCameraPosition", "SetCameraTarget",
                          "SetCameraPosition", "SetViewTranslation" },
                NEAR = 0.55, STEP = 0.08 }
C.Stand = STAND
function STAND.Note(what)
    local db = MinimalUIDB
    if type(db) ~= "table" then return end
    if type(db.petstand) ~= "table" then db.petstand = {} end
    local t = db.petstand
    if t[#t] == what then return end
    t[#t + 1] = what
    while #t > 8 do table.remove(t, 1) end
end
-- What the camera is given: the point looked at (the ground), then where
-- it stands: for `s` (the game's camera as it was read) where the game
-- had it, brought toward that point by `k` (the wheel).
function STAND.Plan(s, k)
    return s.tx, s.ty, 0, s.tx + s.dx * k, s.ty + s.dy * k, (s.tz + s.dz) * k
end
function STAND.Apply(model)
    local s = model.stand
    if not s then return false end
    local ok = pcall(function()
        local tx, ty, tz, px, py, pz = STAND.Plan(s, model.back or 1)
        model:MakeCurrentCameraCustom()
        model:SetCameraTarget(tx, ty, tz)
        model:SetCameraPosition(px, py, pz)
        model:SetViewTranslation(0, -model.floorDrop)
    end)
    return ok
end
-- Once the model is there. True when it stands on the floor.
function STAND.Aim(model)
    if not plain(model.floorDrop) then return false end
    if model.stand then return STAND.Apply(model) end
    for _, name in ipairs(STAND.CALLS) do
        if type(model[name]) ~= "function" then
            STAND.Note("not stood: a model has no " .. name .. " here")
            return false
        end
    end
    local ok, why = pcall(function()
        model:MakeCurrentCameraCustom()
        local tx, ty, tz = model:GetCameraTarget()
        local px, py, pz = model:GetCameraPosition()
        if not plain(tx, ty, tz, px, py, pz) then error("the camera can't be read", 0) end
        local dx, dy, dz = px - tx, py - ty, pz - tz
        local far = math.sqrt(dx * dx + dy * dy + dz * dz)
        if far < 0.01 then error("the camera stands on what it looks at", 0) end
        if tz < 0.02 then error(string.format("the camera looks at height %.2f, not at a creature's middle", tz), 0) end
        model.stand = { tx = tx, ty = ty, tz = tz, dx = dx, dy = dy, dz = dz }
        if not STAND.Apply(model) then error("the camera would not be moved", 0) end
        STAND.Note(string.format("stood: the game looked at height %.2f from %.2f away (%.2f higher); now the ground, the picture %d down",
                                 tz, far, dz, model.floorDrop))
    end)
    if not ok then
        model.stand = nil
        pcall(model.SetViewTranslation, model, 0, 0)
        STAND.Note("not stood: " .. tostring(why))
        return false
    end
    return true
end
-- Before a unit is set on the model. `same`: the creature it already
-- stands for (the page opened again): its camera is kept as it was read.
function STAND.Begin(model, same)
    model.loaded, model.settled = false, false
    if same and model.stand then return end
    model.stand, model.back = nil, 1
    if type(model.SetViewTranslation) == "function" then pcall(model.SetViewTranslation, model, 0, 0) end
    if type(model.RefreshCamera) == "function" then model.fresh = true end
end
-- After the unit is set and the page's own calls on the model are done.
function STAND.Settle(model)
    if model.fresh then model.fresh = false; pcall(model.RefreshCamera, model) end
    model.settled = true
    if model.stand then STAND.Apply(model) return end
    if model.loaded then STAND.Aim(model) return end
    -- (a model that says nothing of having loaded: looked at twice more)
    for _, wait in ipairs({ 0.3, 1 }) do
        C_Timer.After(wait, function()
            if model.stand or not model.settled or not model:IsVisible() then return end
            local id = call(model.GetModelFileID, model)
            if plain(id) and id > 0 then STAND.Aim(model) end
        end)
    end
end
function STAND.Loaded(model)
    model.loaded = true
    if model.settled then STAND.Aim(model) end
end
-- The wheel: nearer and back, the feet staying where they are.
function STAND.Wheel(model, delta)
    if not model.stand then return false end
    model.back = math.max(STAND.NEAR, math.min(1, (model.back or 1) - delta * STAND.STEP))
    return STAND.Apply(model)
end

local DROP = 24
local function makeModelArea(page, x1, y1, x2, y2, tint)
    local cx = (x1 + x2) / 2
    local spot = page:CreateTexture(nil, "BACKGROUND", nil, 1)
    spot:SetTexture(MEDIA .. "spot.tga")
    spot:SetSize(320, 320)
    spot:SetPoint("CENTER", page, "TOPLEFT", cx, (y1 + y2) / 2 - 2)
    if tint then spot:SetVertexColor(tint.r, tint.g, tint.b, 0.16) else spot:SetVertexColor(1, 1, 1, 0.08) end
    local floor = page:CreateTexture(nil, "BACKGROUND", nil, 2)
    floor:SetTexture(MEDIA .. "spot.tga")
    floor:SetVertexColor(0, 0, 0, 0.7)
    floor:SetSize(170, 30)
    floor:SetPoint("CENTER", page, "TOPLEFT", cx, y2 + 12)

    local model = CreateFrame("PlayerModel", nil, page)
    model:SetPoint("TOPLEFT", page, "TOPLEFT", x1, y1 - DROP)
    model:SetPoint("BOTTOMRIGHT", page, "TOPLEFT", x2, y2 - DROP)
    model:SetFrameLevel(page:GetFrameLevel())
    model.facing, model.zoom, model.floor = 0.52, 0, floor -- (turned about 30 degrees to start with)
    model:EnableMouse(true)
    model:EnableMouseWheel(true)
    model:SetScript("OnMouseDown", function(self, btn)
        if btn == "LeftButton" then self.dragX = GetCursorPosition() end
    end)
    model:SetScript("OnMouseUp", function(self) self.dragX = nil end)
    model:SetScript("OnHide", function(self) self.dragX = nil end)
    model:SetScript("OnUpdate", function(self)
        if not self.dragX then return end
        local x = GetCursorPosition()
        self.facing = self.facing + (x - self.dragX) / (UIParent:GetEffectiveScale() * 90)
        self.dragX = x
        self:SetFacing(self.facing)
    end)
    model:SetScript("OnMouseWheel", function(self, delta)
        if STAND.Wheel(self, delta) then return end -- (stood on its floor: the feet stay on it)
        self.zoom = math.max(0, math.min(0.75, self.zoom + delta * 0.1))
        pcall(self.SetPortraitZoom, self, self.zoom)
        -- Zooming lifts the feet off the floor: fade the shadow out.
        self.floor:SetAlpha(math.max(0, 1 - self.zoom / 0.3))
    end)
    return model
end

-- Stats card: resistance chips across the top, scrolling stat list below.
local statCards = {} -- (every card made: the graph's style is switched on all of them)
function C.ApplyGraphStyle() for _, c in ipairs(statCards) do c.restyle() end end
local function makeStatsCard(page, top, pageH)
    local card = CreateFrame("Frame", nil, page)
    card:SetPoint("TOPLEFT", page, "TOPLEFT", 440, top)
    card:SetPoint("BOTTOMRIGHT", page, "BOTTOMRIGHT", -20, 16)
    ns.RoundedRect(card, -6, 0, 10, unpack(CARD))

    -- Attribute tiles: the top row.
    card.attrs = {}
    local TW, TH, TG = 44, 54, 6
    local ATTR_ROW = TH + 8
    local ax0 = (W - 20 - 440) / 2 - (#ATTRS * TW + (#ATTRS - 1) * TG) / 2
    for i, a in ipairs(ATTRS) do
        local tile = CreateFrame("Frame", nil, card)
        tile:SetSize(TW, TH)
        tile:SetPoint("TOPLEFT", card, "TOPLEFT", ax0 + (i - 1) * (TW + TG), -8)
        ns.RoundedRect(tile, -4, 0, 7, T.border[1], T.border[2], T.border[3], 1)
        ns.RoundedRect(tile, -3, 1, 6, unpack(FILL))
        -- Its icon in the attribute's colour, the value, a small label.
        local glyph = tile:CreateTexture(nil, "ARTWORK")
        glyph:SetTexture(MEDIA .. a[4])
        glyph:SetSize(17, 17)
        glyph:SetPoint("TOP", 0, -6)
        glyph:SetVertexColor(a[3][1], a[3][2], a[3][3], 1)
        tile.value = text(tile, 13, true)
        tile.value:SetPoint("TOP", glyph, "BOTTOM", 0, -3)
        local label = text(tile, 9, false, T.textDim)
        label:SetPoint("BOTTOM", 0, 5)
        label:SetText(a[1])
        tile:EnableMouse(true)
        tile:SetScript("OnEnter", function(self)
            GameTooltip:SetOwner(self, "ANCHOR_TOP")
            C.TipHead(GameTooltip, a[2], fmt(self.eff, "%d"), a[3][1], a[3][2], a[3][3])   -- (0.1.1040) name and figure on one row
            if self.unknown then GameTooltip:AddLine("Not on file for this character yet. Play it once.", 0.6, 0.6, 0.65, true) end
            if self.added then GameTooltip:AddLine("Only what their gear and buffs add. The game does not tell another player's own figure.", 0.6, 0.6, 0.65, true) end
            -- (0.1.901: in a fight, by the figures kept from before it)
            local base, pos, neg, fx, kept = C.AttrFacts(self.unit or "player", self.index or i, self.base, self.eff, self.pos, self.neg)
            C.AttrLines(GameTooltip, base, pos, neg)
            -- What it gives this character.
            C.AttrTail(GameTooltip, fx, kept, a[3][1], a[3][2], a[3][3])
            GameTooltip:Show()
        end)
        tile:SetScript("OnLeave", function() GameTooltip:Hide() end)
        card.attrs[i] = tile
    end

    -- "Resistances": a divider (icon, word, hairline), then a pill for each
    -- school under the tiles: the school's icon in its colour and the value.
    local divY = -8 - TH - 12
    local dg = card:CreateTexture(nil, "ARTWORK")
    dg:SetTexture(MEDIA .. "micro_stat_resist.tga")
    dg:SetSize(14, 14)
    dg:SetPoint("LEFT", card, "TOPLEFT", ax0, divY)
    dg:SetVertexColor(0.72, 0.72, 0.76, 1)
    local dl = text(card, 10, true, T.textDim)
    dl:SetPoint("LEFT", dg, "RIGHT", 6, 0)
    dl:SetText("Resistances")
    local dr = card:CreateTexture(nil, "ARTWORK")
    dr:SetHeight(1)
    dr:SetColorTexture(T.border[1], T.border[2], T.border[3], 1)
    dr:SetPoint("LEFT", dl, "RIGHT", 8, 0)
    dr:SetPoint("RIGHT", card, "TOPLEFT", ax0 + #ATTRS * TW + (#ATTRS - 1) * TG, divY)
    card.resistHead = { dg, dl, dr }
    card.resists = {}
    local CH = 20
    for i, r in ipairs(RESISTS) do
        local chip = CreateFrame("Frame", nil, card)
        chip:SetSize(TW, CH)
        chip:SetPoint("TOPLEFT", card, "TOPLEFT", ax0 + (i - 1) * (TW + TG), divY - 12)
        ns.RoundedRect(chip, -4, 0, CH / 2, T.border[1], T.border[2], T.border[3], 1)
        ns.RoundedRect(chip, -3, 1, CH / 2 - 1, unpack(FILL))
        local glyph = chip:CreateTexture(nil, "ARTWORK")
        glyph:SetTexture(MEDIA .. r[4])
        glyph:SetSize(13, 13)
        glyph:SetPoint("LEFT", 6, 0)
        glyph:SetVertexColor(r[3][1], r[3][2], r[3][3], 1)
        chip.fs = text(chip, 10, true)
        chip.fs:SetPoint("LEFT", glyph, "RIGHT", 2, 0)
        chip.fs:SetPoint("RIGHT", -5, 0)
        chip.fs:SetJustifyH("CENTER")
        chip.school = r[1]
        chip:EnableMouse(true)
        chip:SetScript("OnEnter", function(self)
            GameTooltip:SetOwner(self, "ANCHOR_TOP")
            C.TipHead(GameTooltip, (_G["RESISTANCE" .. r[1] .. "_NAME"] or (r[2] .. " Resistance")), fmt(self.value, "%d"), r[3][1], r[3][2], r[3][3])
            GameTooltip:Show()
        end)
        chip:SetScript("OnLeave", function() GameTooltip:Hide() end)
        table.insert(card.resists, chip)
    end

    local cardW, cardH = W - 20 - 440, (pageH or (H - PAGE_TOP)) + top - 16
    local listTop = 8 + TH + 12 + 12 + CH + 8 + 20 -- tiles, divider, pills, a gap, the view switch
    -- Where the card's parts stand (0.1.874), from its top, downward:
    -- with the tiles (`attrs`) and the resistances (`res`) or without
    -- either. With both it is the card as it always was. Without the
    -- tiles there is no graph and so no switch: the resistances start
    -- the card and the list has the rest.
    local function plan(attrs, res)
        local o = {}
        o.div = attrs and (8 + TH + 12) or 16
        o.chips = o.div + 12
        local y = res and (o.chips + CH) or (attrs and (8 + TH) or 0)
        o.tabs = attrs and (y + 8) or nil
        o.list = attrs and (y + 8 + 20) or (y + (res and 10 or 8))
        o.high = cardH - o.list - 6
        return o
    end
    card.plan = plan
    -- (As wide as the row of tiles, plus the 8 the rows keep clear on the
    -- right for the scroll thumb.)
    local tilesW = #ATTRS * TW + (#ATTRS - 1) * TG
    local listH = cardH - listTop - 6
    card.list = makeList(card, tilesW + 8, listH, 20)
    PET.listW = tilesW + 8 -- (what a line of "Eats" has room for)
    card.list:SetPoint("TOPLEFT", card, "TOPLEFT", ax0, -listTop)

    -- The five attributes as a graph: a pentagon with a corner for each,
    -- and three shapes drawn one inside the next: what you have with
    -- nothing on (dim), with your gear (silver), and with buffs as well
    -- (the green outline). The gap between two shapes is that bonus. The
    -- outer edge is your highest attribute, rounded up, so the shape shows
    -- how the five compare, not how strong you are. Each corner has the
    -- attribute's icon and its total; hover it for the split. It is the
    -- card's second view, in the list's place: "Details" / "Graph" above
    -- the list switch between them.
    card.corners = {}
    local graph = CreateFrame("Frame", nil, card)
    graph:SetSize(tilesW, listH)
    graph:SetPoint("TOPLEFT", card, "TOPLEFT", ax0, -listTop)
    card.graph = graph
    -- As large as the space allows: how far out the corner labels sit, and
    -- the pentagon's radius inside them.
    local LR = math.max(40, math.min(86, (listH - 36) / 1.81))
    local RR = LR - 22
    local holder = CreateFrame("Frame", nil, graph)
    holder:SetSize(2, 2)
    holder:SetPoint("CENTER", graph, "TOP", 0, -(LR + 18))
    local ux, uy = {}, {}
    for i = 1, 5 do
        local ang = math.rad(90 - (i - 1) * 72)
        ux[i], uy[i] = math.cos(ang), math.sin(ang)
    end
    local function line(layer, sub, r, g, bl, al, thick)
        local l = holder:CreateLine(nil, layer, nil, sub or 0)
        l:SetThickness(thick or 1)
        l:SetColorTexture(r, g, bl, al)
        return l
    end
    local function span(l, x1, y1, x2, y2)
        l:SetStartPoint("CENTER", holder, x1, y1)
        l:SetEndPoint("CENTER", holder, x2, y2)
    end
    -- The grid: three rings and the five spokes.
    for ring = 1, 3 do
        local r = RR * ring / 3
        for i = 1, 5 do
            local j = i % 5 + 1
            span(line("BORDER", 0, T.border[1], T.border[2], T.border[3], ring == 3 and 1 or 0.55),
                r * ux[i], r * uy[i], r * ux[j], r * uy[j])
        end
    end
    for i = 1, 5 do
        span(line("BORDER", 0, T.border[1], T.border[2], T.border[3], 0.55), 0, 0, RR * ux[i], RR * uy[i])
    end
    local BUFF_BLUE = { 0.40, 0.68, 1.00 }
    -- The shapes. A filled wedge is a square texture with its corners
    -- moved: two onto the middle, two onto the shape's corners.
    local BOX = 4
    local shapes = CreateFrame("Frame", nil, holder)
    shapes:SetAllPoints()
    -- Three colours that can be told apart at a glance (gear and base
    -- were two greys): what you are is white, what you wear adds green
    -- (the game's colour for an item's bonus), what is cast on you adds
    -- blue. Each band shows between its own edge and the one inside it.
    local LAYERS = {
        { fill = { BUFF_BLUE[1], BUFF_BLUE[2], BUFF_BLUE[3], 0.34 }, edge = { BUFF_BLUE[1], BUFF_BLUE[2], BUFF_BLUE[3], 0.95 }, sub = 1 }, -- total
        { fill = { GREEN[1], GREEN[2], GREEN[3], 0.36 }, edge = { GREEN[1], GREEN[2], GREEN[3], 0.90 }, sub = 2 },                         -- with gear
        { fill = { 0.60, 0.62, 0.68, 0.62 }, edge = { 0.93, 0.94, 0.97, 0.90 }, sub = 3 },                                                 -- bare
    }
    local canFill = true
    for _, L in ipairs(LAYERS) do
        L.tri, L.line = {}, {}
        for i = 1, 5 do
            local t = shapes:CreateTexture(nil, "BACKGROUND", nil, L.sub)
            t:SetColorTexture(1, 1, 1, 1)
            t:SetVertexColor(L.fill[1], L.fill[2], L.fill[3], L.fill[4])
            t:SetSize(BOX, BOX)
            t:SetPoint("CENTER", holder, "CENTER")
            if not t.SetVertexOffset then canFill = false; t:Hide() end
            L.tri[i] = t
            local l = shapes:CreateLine(nil, "ARTWORK", nil, L.sub)
            l:SetThickness(1.2)
            l:SetColorTexture(L.edge[1], L.edge[2], L.edge[3], L.edge[4])
            L.line[i] = l
        end
    end
    local px, py = {}, {}
    -- vals[layer][i] in 0..1
    local function drawShape(L, v)
        for i = 1, 5 do
            local r = RR * (0.05 + 0.95 * v[i])
            px[i], py[i] = r * ux[i], r * uy[i]
        end
        for i = 1, 5 do
            local j = i % 5 + 1
            L.line[i]:SetStartPoint("CENTER", holder, px[i], py[i])
            L.line[i]:SetEndPoint("CENTER", holder, px[j], py[j])
            if canFill then
                local t, h = L.tri[i], BOX / 2
                t:SetVertexOffset(1, h, -h)                     -- upper left  -> the middle
                t:SetVertexOffset(3, -h, -h)                    -- upper right -> the middle
                t:SetVertexOffset(2, px[i] + h, py[i] + h)      -- lower left  -> one corner
                t:SetVertexOffset(4, px[j] - h, py[j] + h)      -- lower right -> the next
            end
        end
    end
    card.radar = { shapes = shapes, layers = LAYERS, draw = drawShape,
                   v = { {}, {}, {} }, gear = {}, tmp = {},
                   raw = {}, e = {}, b = {}, g = {}, f = {}, you = {} }
    -- What each shape is.
    local LEGEND = { { "Buffs", LAYERS[1].edge }, { "Gear", LAYERS[2].edge }, { "Base", LAYERS[3].edge } }
    for n, e in ipairs(LEGEND) do
        local sw = graph:CreateTexture(nil, "ARTWORK")
        sw:SetColorTexture(e[2][1], e[2][2], e[2][3], 1)
        sw:SetSize(7, 2)
        sw:SetPoint("LEFT", graph, "TOPLEFT", 0, -8 - (n - 1) * 11)
        local fs = text(graph, 9, false, T.textDim)
        fs:SetPoint("LEFT", sw, "RIGHT", 4, 0)
        fs:SetText(e[1])
    end
    card.radarScale = text(graph, 9, false, T.textDim)
    card.radarScale:SetPoint("RIGHT", graph, "TOPRIGHT", 0, -8)
    -- The corners: icon and total, and the hover.
    for i, a in ipairs(ATTRS) do
        local tile = CreateFrame("Frame", nil, graph)
        tile:SetSize(40, 32)
        tile:SetPoint("CENTER", holder, "CENTER", LR * ux[i], LR * uy[i])
        local glyph = tile:CreateTexture(nil, "ARTWORK")
        glyph:SetTexture(MEDIA .. a[4])
        glyph:SetSize(15, 15)
        glyph:SetPoint("TOP", 0, -1)
        glyph:SetVertexColor(a[3][1], a[3][2], a[3][3], 1)
        tile.value = text(tile, 12, true)
        tile.value:SetPoint("TOP", glyph, "BOTTOM", 0, -2)
        tile:EnableMouse(true)
        tile:SetScript("OnEnter", function(self)
            GameTooltip:SetOwner(self, "ANCHOR_TOP")
            C.TipHead(GameTooltip, a[2], fmt(self.eff, "%d"), a[3][1], a[3][2], a[3][3])   -- (0.1.1040) name and figure on one row
            if self.unknown then GameTooltip:AddLine("Not on file for this character yet. Play it once.", 0.6, 0.6, 0.65, true) end
            if self.added then GameTooltip:AddLine("Only what their gear and buffs add. The game does not tell another player's own figure.", 0.6, 0.6, 0.65, true) end
            -- (0.1.901: in a fight, by the figures kept from before it;
            -- `bare`, `gear` and `buff` are then already made from them)
            local _, kpos, kneg, fx, kept = C.AttrFacts(self.unit or "player", self.index or i, nil, self.eff, self.pos, self.neg)
            -- (0.1.1042: the base only beside what is added or taken)
            if C.CornerBase(self.bare, self.gear, self.buff, kneg) then
                GameTooltip:AddDoubleLine("Base", string.format("%d", self.bare), 0.6, 0.6, 0.65, 1, 1, 1)
                if self.gear and self.gear > 0 then
                    GameTooltip:AddDoubleLine("From gear", string.format("+%d", self.gear), 0.6, 0.6, 0.65, GREEN[1], GREEN[2], GREEN[3])
                end
                if self.buff and self.buff > 0 then
                    GameTooltip:AddDoubleLine("From buffs", string.format("+%d", self.buff), 0.6, 0.6, 0.65, BUFF_BLUE[1], BUFF_BLUE[2], BUFF_BLUE[3])
                end
            end
            if not plain(self.bare) and plain(kpos) and kpos > 0 then
                GameTooltip:AddDoubleLine("Bonus", string.format("+%d", kpos), 0.6, 0.6, 0.65, GREEN[1], GREEN[2], GREEN[3])
            end
            if plain(kneg) and kneg < 0 then
                GameTooltip:AddDoubleLine("Penalty", string.format("%d", kneg), 0.6, 0.6, 0.65, RED[1], RED[2], RED[3])
            end
            -- What it gives this character.
            C.AttrTail(GameTooltip, fx, kept, a[3][1], a[3][2], a[3][3])
            GameTooltip:Show()
        end)
        tile:SetScript("OnLeave", function() GameTooltip:Hide() end)
        card.corners[i] = tile
    end

    -- The same as bars (0.1.540, a setting: "Attributes as bars"): a bar
    -- for each attribute, in three lengths end to end (what the class and
    -- race have, what the gear adds, what buffs add), all five to one
    -- scale, with the total at the end and the parts spelled out under it.
    -- An attribute the class has little use for is dimmed. On someone
    -- else's card a tick on each bar marks where your own stands.
    local bars = CreateFrame("Frame", nil, card)
    bars:SetSize(tilesW, listH)
    bars:SetPoint("TOPLEFT", card, "TOPLEFT", ax0, -listTop)
    bars.rows = {}
    local ROW = math.min(46, math.floor((listH - 16) / 5))
    local BAR_Y, BAR_H = 19, 6
    local SEG = { { 0.82, 0.84, 0.88, 0.95 }, { GREEN[1], GREEN[2], GREEN[3], 0.95 }, { BUFF_BLUE[1], BUFF_BLUE[2], BUFF_BLUE[3], 0.95 } }
    for i, a in ipairs(ATTRS) do
        local r = CreateFrame("Frame", nil, bars)
        r:SetSize(tilesW, ROW)
        r:SetPoint("TOPLEFT", bars, "TOPLEFT", 0, -(i - 1) * ROW)
        local glyph = r:CreateTexture(nil, "ARTWORK")
        glyph:SetTexture(MEDIA .. a[4])
        glyph:SetSize(14, 14)
        glyph:SetPoint("TOPLEFT", 0, -1)
        glyph:SetVertexColor(a[3][1], a[3][2], a[3][3], 1)
        local name = text(r, 10, true, T.textDim)
        name:SetPoint("LEFT", glyph, "RIGHT", 5, 0)
        name:SetText(a[2])
        r.total = text(r, 12, true)
        r.total:SetPoint("TOPRIGHT", 0, -1)
        local track = r:CreateTexture(nil, "BACKGROUND")
        track:SetColorTexture(1, 1, 1, 0.07)
        track:SetHeight(BAR_H)
        track:SetPoint("TOPLEFT", 0, -BAR_Y)
        track:SetPoint("TOPRIGHT", 0, -BAR_Y)
        r.seg = {}
        for n = 1, 3 do
            local t = r:CreateTexture(nil, "ARTWORK")
            t:SetColorTexture(SEG[n][1], SEG[n][2], SEG[n][3], SEG[n][4])
            t:SetHeight(BAR_H)
            t:Hide()
            r.seg[n] = t
        end
        r.you = r:CreateTexture(nil, "OVERLAY")
        r.you:SetColorTexture(T.accent[1], T.accent[2], T.accent[3], 1)
        r.you:SetSize(2, BAR_H + 6)
        r.you:Hide()
        r.sub = text(r, 9, false, T.textDim)
        r.sub:SetPoint("TOPLEFT", 0, -(BAR_Y + BAR_H + 3))
        r:EnableMouse(true)
        r:SetScript("OnEnter", function(self)
            GameTooltip:SetOwner(self, "ANCHOR_TOP")
            GameTooltip:SetText(a[2], a[3][1], a[3][2], a[3][3])
            if self.e then
                GameTooltip:AddDoubleLine("Base", string.format("%d", self.b), 0.6, 0.6, 0.65, 1, 1, 1)
                if self.g > 0 then GameTooltip:AddDoubleLine("From gear", string.format("+%d", self.g), 0.6, 0.6, 0.65, GREEN[1], GREEN[2], GREEN[3]) end
                if self.f > 0 then GameTooltip:AddDoubleLine("From buffs", string.format("+%d", self.f), 0.6, 0.6, 0.65, BUFF_BLUE[1], BUFF_BLUE[2], BUFF_BLUE[3]) end
                if self.mine then GameTooltip:AddDoubleLine("Yours (the tick)", string.format("%d", self.mine), 0.6, 0.6, 0.65, T.accent[1], T.accent[2], T.accent[3]) end
            else
                GameTooltip:AddLine("Not known.", 0.6, 0.6, 0.65)
            end
            if self.dimmed then GameTooltip:AddLine("Of little use to this class.", 0.6, 0.6, 0.65) end
            GameTooltip:Show()
        end)
        r:SetScript("OnLeave", function() GameTooltip:Hide() end)
        bars.rows[i] = r
    end
    function bars.fill(rd, unit)
        local other = unit ~= "player"
        local top = 0
        for i = 1, 5 do
            local e = rd.e[i]
            if e and e > top then top = e end
            rd.you[i] = nil
            if other then
                local _, mine = call(UnitStat, "player", i)
                if plain(mine) then
                    rd.you[i] = mine
                    if mine > top then top = mine end
                end
            end
        end
        local scale = top > 0 and math.ceil(top / 10) * 10 or 1
        local _, class = UnitClass(unit)
        local w = ns.StatWeights and type(class) == "string" and not secret(class) and ns.StatWeights[class]
        for i, r in ipairs(bars.rows) do
            local e = rd.e[i]
            r.e, r.b, r.g, r.f, r.mine = e, rd.b[i], rd.g[i], rd.f[i], rd.you[i]
            r.dimmed = w and w[i] < 0.3 or false
            r:SetAlpha(r.dimmed and 0.45 or 1)
            if not e then
                r.total:SetText(fmt(rd.raw[i], "%d") or "?")
                r.sub:SetText("")
                for n = 1, 3 do r.seg[n]:Hide() end
                r.you:Hide()
            else
                local x = 0
                for n = 1, 3 do
                    local v = (n == 1 and r.b) or (n == 2 and r.g) or r.f
                    local px = v / scale * tilesW
                    local t = r.seg[n]
                    if px >= 0.5 then
                        t:ClearAllPoints()
                        t:SetPoint("TOPLEFT", r, "TOPLEFT", x, -BAR_Y)
                        t:SetWidth(px)
                        t:Show()
                        x = x + px
                    else
                        t:Hide()
                    end
                end
                -- (Someone whose base is not known: what is shown is only
                -- what their gear and buffs add.)
                r.total:SetText((other and r.b == 0 and e > 0) and ("+" .. e) or string.format("%d", e))
                local parts = r.b > 0 and (r.b .. " base") or ""
                if r.g > 0 then parts = parts .. (parts ~= "" and "   " or "") .. "+" .. r.g .. " gear" end
                if r.f > 0 then parts = parts .. (parts ~= "" and "   " or "") .. "+" .. r.f .. " buffs" end
                r.sub:SetText(parts)
                if r.mine then
                    r.you:ClearAllPoints()
                    r.you:SetPoint("CENTER", r, "TOPLEFT", r.mine / scale * tilesW, -(BAR_Y + BAR_H / 2))
                    r.you:Show()
                else
                    r.you:Hide()
                end
            end
        end
    end
    card.bars = bars

    -- The switch between the two views.
    local tabs = {}
    local function setView(v)
        if C.db then C.db.statsView = v end
        card.view = v
        local isGraph = v == "graph" and card.attrsOn ~= false -- (no tiles, no graph: setAttrs)
        local asBars = C.db and C.db.graphBars and true or false
        graph:SetShown(isGraph and not asBars)
        bars:SetShown(isGraph and asBars)
        card.list:SetShown(not isGraph)
        for key, t in pairs(tabs) do
            local on = key == v
            local c = on and T.text or T.textDim
            t.fs:SetTextColor(c[1], c[2], c[3])
            t.bar:SetShown(on)
        end
    end
    local tx = ax0
    for _, def in ipairs({ { "details", "Details" }, { "graph", "Graph" } }) do
        local t = CreateFrame("Button", nil, card)
        t.fs = text(t, 10, true, T.textDim)
        t.fs:SetPoint("LEFT")
        t.fs:SetText(def[2])
        t:SetSize(math.max(30, (t.fs:GetStringWidth() or 30)) + 2, 16)
        t:SetPoint("TOPLEFT", card, "TOPLEFT", tx, -(listTop - 20))
        t.bar = t:CreateTexture(nil, "ARTWORK")
        t.bar:SetHeight(1)
        t.bar:SetColorTexture(T.text[1], T.text[2], T.text[3], 0.8)
        t.bar:SetPoint("BOTTOMLEFT", 0, 0)
        t.bar:SetPoint("BOTTOMRIGHT", -2, 0)
        t:SetScript("OnClick", function() setView(def[1]) end)
        tabs[def[1]] = t
        t.x = tx
        tx = tx + t:GetWidth() + 12
    end
    setView(C.db and C.db.statsView == "graph" and "graph" or "details")
    card.restyle = function() setView(card.view or "details") end
    statCards[#statCards + 1] = card

    -- Without the resistances (someone else's card, when there is nothing
    -- to be known of theirs): the row goes and what is under it moves up.
    local function place()
        local attrs, res = card.attrsOn ~= false, card.resistsOn ~= false
        local o = plan(attrs, res)
        dg:ClearAllPoints()
        dg:SetPoint("LEFT", card, "TOPLEFT", ax0, -o.div)
        dr:ClearAllPoints()
        dr:SetPoint("LEFT", dl, "RIGHT", 8, 0)
        dr:SetPoint("RIGHT", card, "TOPLEFT", ax0 + tilesW, -o.div)
        for i, chip in ipairs(card.resists) do
            chip:ClearAllPoints()
            chip:SetPoint("TOPLEFT", card, "TOPLEFT", ax0 + (i - 1) * (TW + TG), -o.chips)
        end
        card.list:SetPoint("TOPLEFT", card, "TOPLEFT", ax0, -o.list)
        graph:SetPoint("TOPLEFT", card, "TOPLEFT", ax0, -o.list)
        bars:SetPoint("TOPLEFT", card, "TOPLEFT", ax0, -o.list)
        for _, t in pairs(tabs) do
            t:SetShown(attrs)
            if o.tabs then t:SetPoint("TOPLEFT", card, "TOPLEFT", t.x, -o.tabs) end
        end
        -- (the list is only ever made taller than it was built: with the
        -- tiles it keeps the height the graph beside it has)
        card.list:SetHigh(attrs and listH or o.high)
    end
    function card.setResists(on)
        on = on and true or false
        if card.resistsOn == on then return end
        card.resistsOn = on
        for _, o in ipairs(card.resistHead) do o:SetShown(on) end
        for _, chip in ipairs(card.resists) do chip:SetShown(on) end
        place()
    end
    -- Without the tiles (a unit that has no attributes: updateAttrs).
    function card.setAttrs(on)
        on = on and true or false
        if card.attrsOn == on then return end
        card.attrsOn = on
        for _, tile in ipairs(card.attrs) do tile:SetShown(on) end
        place()
        setView(card.view or "details")
    end

    return card
end

-- The same card for someone else (the inspect window, 0.1.533): the tiles,
-- the resistances and the graph, with the list under "Details" filled by
-- the caller. The game's own numbers are used where it gives them for the
-- unit; else base[i] (what their class and race have at that level, where
-- known) plus gear[i] (added up from what they wear); gear alone shows as
-- "+12"; with neither, "?".
C.CARD_W = W - 20 - 440
function C.MakeStatsCard(page, top, pageH) return makeStatsCard(page, top, pageH) end
-- Resistances: the game's number where it gives one above nothing, else
-- res[school] (from their gear); with neither, the row is hidden.
-- buff[i]: what their buffs add to an attribute (read from the buffs' own
-- tooltips by the caller); it goes on top and shows as the graph's blue.
-- What a tile says of an attribute that is read from the file, not from a
-- unit (0.1.895). Seen in the Roster on a character not played since its
-- figures began to be kept: "it's showing 0 agility for this guy ... it's
-- showing +N values for the rest of his stats": with nothing of its own on
-- file a tile showed its gear's part alone, "+3" or "+0", which reads as
-- the attribute itself. Now such a tile says "?" and, in green behind it,
-- what the gear adds; the tooltip says why. b: its own (before gear), g:
-- from gear, bf: what a reading of the whole sheet had over the two.
-- Returns the words, "text" or "dim", base, total, bonus, and true where
-- its own figure is not known.
-- `seen` (0.1.920): the tile is of SOMEONE LOOKED AT (the inspect window),
-- not of a character on file. The player on such a sheet, tiles reading
-- "?+5  ?+14  ?+7  ?  ?": "mostly good, but there's some weirdness with
-- stats". The game never tells another player's own figure, so a "?" on
-- every tile says nothing: there the tile says only what is known, the
-- gear's and buffs' part, "+5" in green or a dim "+0", as an item's own
-- line would ("+5 Strength"), and its tooltip says that is all it is. With
-- no gear read at all it is still "?". (A character of the player's own
-- keeps "?+5": there a figure IS expected, and "+0" was read as "0 agility".)
C.GAIN = string.format("|cff%02x%02x%02x", GREEN[1] * 255, GREEN[2] * 255, GREEN[3] * 255)
function C.OtherAttr(b, g, bf, seen)
    if (bf or 0) > 0 then g = (g or 0) + bf end
    if b then return string.format("%d", b + (g or 0)), "text", b, b + (g or 0), g or 0, false end
    local q = seen and "" or "?"
    if g and g > 0 then return q .. C.GAIN .. "+" .. g .. "|r", "dim", nil, nil, g, true end
    if g and seen then return "+0", "dim", nil, nil, 0, true end
    return "?", "dim", nil, nil, g and 0 or nil, true
end
function C.FillOtherCard(card, unit, base, gear, rows, res, buff)
    for i, tile in ipairs(card.attrs) do
        local b0, eff, pos, neg = call(UnitStat, unit, i)
        local col = T.text
        tile.unknown, tile.added = nil, nil
        if plain(eff) and eff > 0 then
            col = buffColor(pos, neg) or T.text
            b0 = C.AttrBase(b0, pos, neg)   -- (0.1.1042: the base, not the game's first value)
            tile.value:SetText(string.format("%d", eff))
        else
            -- (0.1.895) No figure of its own: "?" and what the gear adds in
            -- green, never the gear's part alone ("+3" and "+0" read as the
            -- attribute). The tooltip's "play it once" is for a character
            -- of yours on file (unit "none"), not for someone looked at.
            local words, tone, unk
            words, tone, b0, eff, pos, unk = C.OtherAttr(base and base[i], gear and gear[i], buff and buff[i], unit ~= "none")
            tile.unknown = unk and unit == "none" or nil
            -- (someone looked at, with only their gear's part to show)
            tile.added = unk and unit ~= "none" and pos ~= nil or nil
            neg = pos ~= nil and 0 or nil
            tile.value:SetText(words)
            if tone == "dim" then col = T.textDim end
        end
        tile.base, tile.eff, tile.pos, tile.neg, tile.unit, tile.index = b0, eff, pos, neg, unit, i
        tile.value:SetTextColor(col[1], col[2], col[3])
        tile:Show()
    end
    pcall(updateRadar, card, unit, gear or NO_GEAR)
    local anyRes = res ~= nil
    for _, chip in ipairs(card.resists) do
        local _, _, total = call(UnitResistance, unit, chip.school) -- (base, real, EFFECTIVE, bonus)
        if plain(total) and total > 0 then anyRes = true
        else total = res and res[chip.school] or 0 end
        chip.value = total
        chip.fs:SetText(string.format("%d", total))
    end
    card.setResists(anyRes)
    card.list:SetData(rows)
end

local function buildGear(page)
    local top = -4
    for i, s in ipairs(LEFT_SLOTS) do
        local b = makeTile(page, s)
        if b then b.side = "left"; b:SetPoint("TOPLEFT", page, "TOPLEFT", 20, top - (i - 1) * (TILE + GAP)) end
    end
    for i, s in ipairs(RIGHT_SLOTS) do
        local b = makeTile(page, s)
        if b then b.side = "right"; b:SetPoint("TOPLEFT", page, "TOPLEFT", 420 - TILE, top - (i - 1) * (TILE + GAP)) end
    end
    local weapons = {}
    for _, s in ipairs(WEAPON_SLOTS) do
        local b = makeTile(page, s)
        if b then table.insert(weapons, b) end
    end
    local rowW = #weapons * TILE + (#weapons - 1) * GAP
    local cx = (20 + 420) / 2
    for i, b in ipairs(weapons) do
        b:SetPoint("TOPLEFT", page, "TOPLEFT", cx - rowW / 2 + (i - 1) * (TILE + GAP), top - 7 * (TILE + GAP))
    end

    local _, token = UnitClass("player")
    local cc = token and RAID_CLASS_COLORS and RAID_CLASS_COLORS[token]
    win.model = makeModelArea(page, 20 + TILE + 10, top, 420 - TILE - 10, top - 7 * (TILE + GAP) + 6, cc)
    win.card = makeStatsCard(page, top)

    -- "Next upgrade" (gearAdvice, applyAdvice): the icon that sits beside
    -- the slot, over the model's edge.
    local nx = CreateFrame("Button", nil, page)
    nx:SetSize(20, 20)
    nx:SetFrameLevel(win.model:GetFrameLevel() + 5)
    local rim = nx:CreateTexture(nil, "ARTWORK", nil, 0)
    rim:SetTexture(MEDIA .. "circle.tga")
    rim:SetVertexColor(0.04, 0.04, 0.05, 1)
    rim:SetAllPoints()
    local disc = nx:CreateTexture(nil, "ARTWORK", nil, 1)
    disc:SetTexture(MEDIA .. "circle.tga")
    disc:SetVertexColor(T.accent[1], T.accent[2], T.accent[3], 1)
    disc:SetPoint("TOPLEFT", 1.5, -1.5)
    disc:SetPoint("BOTTOMRIGHT", -1.5, 1.5)
    local arrow = nx:CreateTexture(nil, "ARTWORK", nil, 2)
    arrow:SetTexture(MEDIA .. "micro_up.tga")
    arrow:SetVertexColor(0.05, 0.05, 0.06, 1)
    arrow:SetPoint("TOPLEFT", 3, -3)
    arrow:SetPoint("BOTTOMRIGHT", -3, 3)
    nx:SetScript("OnEnter", function(self)
        local adv = self.adv
        local t = adv and adv.top
        if not t then return end
        local W1, DIMC, BODYC = { 1, 1, 1 }, { 0.6, 0.6, 0.65 }, { 0.86, 0.86, 0.89 }
        -- (0.1.614: cut down to three short lines, as asked. It was a
        -- dozen, with a paragraph on how the pick is made.)
        local against = t.against == "your level" and "your level" or "your gear's average"
        ns.TipAnchor(self)
        GameTooltip:SetText("Next upgrade: " .. t.label, W1[1], W1[2], W1[3])
        if t.empty then
            GameTooltip:AddLine("Nothing worn here.", BODYC[1], BODYC[2], BODYC[3])
        else
            local d = math.floor(t.gap + 0.5)
            GameTooltip:AddLine("Item level " .. string.format("%d", t.lvl)
                .. (d > 0 and (", " .. d .. " below " .. against) or ""), BODYC[1], BODYC[2], BODYC[3])
            if t.ratio and t.ratio < 0.7 and adv.favour and adv.favour ~= "" then
                GameTooltip:AddLine((t.ratio < 0.4 and "Almost none" or "Little") .. " of your stats (" .. adv.favour .. ")",
                    BEHIND[1], BEHIND[2], BEHIND[3])
            end
        end
        local after = {}
        for i = 2, #adv.list do
            local e = adv.list[i]
            if #after >= 3 or e.score < 2 then break end
            after[#after + 1] = e.label
        end
        if #after > 0 then GameTooltip:AddLine("Then: " .. table.concat(after, ", "), DIMC[1], DIMC[2], DIMC[3]) end
        GameTooltip:Show()
    end)
    nx:SetScript("OnLeave", function() GameTooltip:Hide() end)
    nx:Hide()
    win.nextIcon = nx
end

local function buildPet(page)
    local top = -4
    page.model = makeModelArea(page, 40, top, 400, -296, { r = 0.55, g = 0.75, b = 0.45 })
    -- Stood on its floor (STAND): how far the frame's middle is over the
    -- shadow's (the frame hangs DROP under its corners), less a little,
    -- since a creature stands on the shadow's far half.
    page.model.floorDrop = (-296 + 12) - ((top - 296) / 2 - DROP)
    page.model.floorDrop = -page.model.floorDrop - 4
    pcall(page.model.SetScript, page.model, "OnModelLoaded", function(self) C.Stand.Loaded(self) end)
    page.card = makeStatsCard(page, top)

    page.xp = ns:CreatePillBar(page, 384, 12)
    page.xp:SetPoint("TOPLEFT", page, "TOPLEFT", 28, -318)
    page.xp.bar:SetStatusBarColor(0.62, 0.45, 0.95, 1)
    page.xp:SetRingColor(0.37, 0.27, 0.57, 1)
    page.xp:SetFrameLevel(page:GetFrameLevel() + 2)
    page.xp.label = page.xp:CreateText(9, nil, true)
    page.xp.label:SetPoint("CENTER", page.xp, "CENTER", 0, 0)

    page.status = text(page, 11, false, T.textDim)
    page.status:SetPoint("TOP", page, "TOPLEFT", 220, -342)
    -- Mood words, stacked in one place (only the matching one is visible).
    local box = CreateFrame("Frame", nil, page)
    box:SetSize(200, 16)
    box:SetPoint("TOP", page, "TOPLEFT", 220, -340)
    local pulse = CreateFrame("Frame", nil, box)
    pulse:SetAllPoints()
    local pag = pulse:CreateAnimationGroup()
    pag:SetLooping("BOUNCE")
    local pa = pag:CreateAnimation("Alpha")
    pa:SetFromAlpha(1); pa:SetToAlpha(0.25); pa:SetDuration(0.6); pa:SetSmoothing("IN_OUT")
    box:SetScript("OnShow", function() pag:Play() end)
    page.moodWords = {}
    for i, m in ipairs(ns.PET_MOOD or HAPPINESS) do
        local label = type(m[1]) == "string" and m[1] or HAPPINESS[i][1]
        local wf = CreateFrame("Frame", nil, i == 3 and box or pulse)
        wf:SetAllPoints(box)
        local fs = text(wf, 12, true)
        fs:SetPoint("CENTER")
        fs:SetText(label)
        fs:SetTextColor(0, 0, 0, 0)
        fs:SetShadowOffset(0, 0)
        page.moodWords[i] = fs
    end
    box:Hide()
    page.moodBox = box
end

-- ── Roster, reworked (0.1.811) ────────────────────────────────────────────
-- The player, with a screenshot of the list above: "i want to rework the
-- roster; it's far too busy." Their points, and what answers each:
--   * "lean on graphics more than text. example: xp bar"  -> a rail of
--     characters on the left, each a card: class emblem, name, level, and
--     a thin bar for how far into the level (blue while rested)
--   * "combine some of what we have in the Character panel with this
--     Roster view, for example, the graph and the details"; the paper doll
--     "is not useful"  -> the Character tab's own card on the right
--     (attribute tiles, resistances, graph, Details), filled from the
--     record; no "Open the full sheet"
--   * "gear in rows isn't easy to read. slot icon -> equipment icon&name"
--     -> one line per slot: the slot's own picture, then the piece
--   * "bags as rows is too much"  -> a grid of icons with counts, one for
--     the bags and one for the bank
--   * "class skills aren't useful", "languages aren't useful at all",
--     weapon skills only as "can use this weapon type", armour "could be
--     an icon in our style"  -> one row of emblems: the heaviest armour,
--     then each weapon kind it can hold
--   * "arrange roster alphabetically or by level, or give the option"
--     -> two pills over the rail
-- The list as it was stays behind "/men roster old" (and is what shows if
-- this view fails to build); see CLAUDE.md, "Reworks ... how they are
-- staged". Everything here is drawn from the saved record: nothing reads
-- the game in a fight.
-- A bank tab's tile in the Roster (0.1.896; asked for: "Yes, our emblem").
-- The game shows a tab given no picture with its red question mark
-- (BankFrameTemplates.lua: `tabData.icon or QUESTION_MARK_ICON`; the tab's
-- saved picture is then the mark's own number, 134400), which on a tile of
-- ours reads as something gone wrong. Such a tab, and one with no picture
-- on file yet, gets our strongbox; a picture the player chose stays.
function C.NoPicture(tex)
    if tex == nil or tex == 0 or tex == 134400 then return true end
    return type(tex) == "string" and tex:lower():find("inv_misc_questionmark", 1, true) ~= nil
end
-- t: the tile (icon, mark), b: what lies in its place (nil: nothing), tex:
-- the picture found for it. Answers whether the tile wears our emblem.
function C.TabFace(t, b, tex)
    local ours = (b and b.tab and t.mark and C.NoPicture(tex)) and true or false
    if t.mark then t.mark:SetShown(ours) end
    if b then t.icon:SetShown(not ours) end
    return ours
end
do
    local RAIL_W, CARD_H, CARD_GAP = 154, 40, 4
    local RAIL_PAD, BAG_ROW = 5, 28
    local MID_X, MID_W = 188, 242
    local ROW_H, GEAR_TOP = 17, 72
    local TILE_S, TILE_GAP, COLS = 28, 2, 8
    local XP_COLOR, RESTED_COLOR = { 0.66, 0.50, 0.90 }, { 0.35, 0.62, 0.90 }
    local ARMOR = { { "armor_cloth", "Cloth" }, { "armor_leather", "Leather" }, { "armor_mail", "Mail" }, { "armor_plate", "Plate" } }
    -- emblem, then the item subclasses it stands for (with a name to fall back on)
    local WEAPONS = {
        { "wpn_sword", { 7, "One-Handed Swords" }, { 8, "Two-Handed Swords" } },
        { "wpn_axe", { 0, "One-Handed Axes" }, { 1, "Two-Handed Axes" } },
        { "wpn_mace", { 4, "One-Handed Maces" }, { 5, "Two-Handed Maces" } },
        { "wpn_dagger", { 15, "Daggers" } },
        { "wpn_fist", { 13, "Fist Weapons" } },
        { "wpn_staff", { 10, "Staves" } },
        { "wpn_polearm", { 6, "Polearms" } },
        { "wpn_bow", { 2, "Bows" } },
        { "wpn_crossbow", { 18, "Crossbows" } },
        { "wpn_gun", { 3, "Guns" } },
        { "wpn_thrown", { 16, "Thrown" } },
        { "wpn_wand", { 19, "Wands" } },
    }
    local SLOT_FILE = { [1] = "Head", [2] = "Neck", [3] = "Shoulder", [5] = "Chest", [6] = "Waist", [7] = "Legs", [8] = "Feet",
                        [9] = "Wrist", [10] = "Hands", [11] = "Finger0", [12] = "Finger1", [13] = "Trinket0", [14] = "Trinket1",
                        [15] = "Back", [16] = "MainHand", [17] = "SecondaryHand", [18] = "Ranged" }
    local STAT_KEY = { "ITEM_MOD_STRENGTH_SHORT", "ITEM_MOD_AGILITY_SHORT", "ITEM_MOD_STAMINA_SHORT",
                       "ITEM_MOD_INTELLECT_SHORT", "ITEM_MOD_SPIRIT_SHORT" }
    local POWER = { MANA = "Mana", RAGE = "Rage", ENERGY = "Energy", FOCUS = "Focus" }
    local SMALL_PILL = { h = 18, font = 10, pad = 18, minW = 40, dimIdle = true }
    local V = {}          -- the view's parts
    local pick            -- whose sheet is open (a name)
    local part = "gear"   -- gear | bags | bank
    local list = {}       -- the roster as sorted, for the rail
    local railAt, gridAt = 0, 0
    local retry = false

    function C.RosterOld() return C.db and C.db.rosterOld == true end

    -- A record's sheet numbers are worth showing only when they were read
    -- with the character really there (0.1.811: a reading on the way out
    -- of the game wrote nothing but zeros; see Alts.lua).
    local function sheetOK(ch) return plain(ch.hp) and ch.hp > 0 end

    -- How the rail is sorted (0.1.818: ONE dropdown, where there was a
    -- pill per way). Another way is a line in SORTS and a function in BY.
    local SORTS = {
        { key = "level", label = "By level" },
        { key = "name", label = "By name" },
        { key = "recent", label = "Last played" },
    }
    local BY = {}
    function BY.name(x, y) return x.who < y.who end
    function BY.level(x, y)
        local lx, ly = x.ch.l or 0, y.ch.l or 0
        if lx ~= ly then return lx > ly end
        return x.who < y.who
    end
    function BY.recent(x, y)
        -- (you are being played now, whatever your record's time says)
        local mx, my = x.me == true, y.me == true
        if mx ~= my then return mx end
        local tx, ty = plain(x.ch.t) and x.ch.t or 0, plain(y.ch.t) and y.ch.t or 0
        if tx ~= ty then return tx > ty end
        return x.who < y.who
    end
    local function sortKey()
        local k = C.db.rosterSort
        return BY[k] and k or "level"
    end
    -- Which faction's characters the rail shows (0.1.858, asked for with a
    -- picture of the sort's list: "in the roster, let's add Faction as a
    -- filter please"). A second dropdown beside the sort; kept with the
    -- settings like the sort. A character whose side is not known (never
    -- played on this version, and the game will not say of its race) is
    -- shown under every choice.
    local SIDES = {
        { key = "all", label = "All factions", face = "All" },
        { key = "Alliance", label = type(_G.FACTION_ALLIANCE) == "string" and _G.FACTION_ALLIANCE or "Alliance" },
        { key = "Horde", label = type(_G.FACTION_HORDE) == "string" and _G.FACTION_HORDE or "Horde" },
    }
    local function sideKey()
        local k = C.db.rosterSide
        return (k == "Alliance" or k == "Horde") and k or "all"
    end
    local function sideWord(k)
        for _, o in ipairs(SIDES) do if o.key == k then return o.label end end
        return k
    end
    local function sorted()
        local A = ns.Alts
        local out = (A and A.on and A.Roster) and A.Roster() or {}
        local side = sideKey()
        if side ~= "all" and A and A.SideOf then
            local n = 0
            for i = 1, #out do
                local e = out[i]
                local ok, s = pcall(A.SideOf, e.ch)
                if not ok or s == nil or s == side then
                    n = n + 1
                    out[n] = e
                end
            end
            for i = #out, n + 1, -1 do out[i] = nil end
        end
        table.sort(out, BY[sortKey()])
        return out
    end
    C.RosterSorted = sorted -- (the test)

    -- What is worn adds up to this much of each attribute; the rest of a
    -- saved attribute is the character's own.
    local function numbers(ch)
        local sum, read = {}, 0
        for _, link in pairs(type(ch.g) == "table" and ch.g or {}) do
            local st = type(link) == "string" and ns.ItemStats and ns.ItemStats(link)
            if st then
                read = read + 1
                for k, v in pairs(st) do
                    if plain(v) then sum[k] = (sum[k] or 0) + v end
                end
            end
        end
        local base, gear, res, buff
        if read > 0 then
            gear = {}
            for i = 1, 5 do gear[i] = sum[STAT_KEY[i]] or 0 end
        end
        -- (0.1.812, asked: "are we still sure that we can't see core
        -- stats on a character?" We can. What is the character's own of
        -- each attribute, before gear and buffs, is on file: from its own
        -- last reading, or from what this account's characters of its
        -- class and race read at that level (Alts.lua A.BaseOf). Its gear
        -- goes on top; and where a reading of the whole sheet is on file,
        -- whatever that had over the two (a buff) on top of that.)
        local A = ns.Alts
        local own = A and A.BaseOf and A.BaseOf(ch)
        local seen = sheetOK(ch) and type(ch.s) == "table" and plain(ch.s[3]) and ch.s[3] > 0
        if own then
            base = { own[1], own[2], own[3], own[4], own[5] }
            if seen then
                buff = {}
                for i = 1, 5 do buff[i] = math.max(0, (ch.s[i] or 0) - base[i] - (gear and gear[i] or 0)) end
            end
        elseif seen then
            base = {}
            for i = 1, 5 do base[i] = math.max(0, (ch.s[i] or 0) - (gear and gear[i] or 0)) end
        end
        if sheetOK(ch) and type(ch.rs) == "table" then
            res = ch.rs
        elseif read > 0 then
            res = {}
            for school = 2, 6 do res[school] = sum["RESISTANCE" .. school .. "_NAME"] or 0 end
        end
        return base, gear, res, buff
    end

    -- The emblems a character gets: { file, tooltip title, tooltip line }.
    -- (0.1.816, the player on "It has the skill.": "take out the random
    -- oddly phrased sublabels". The title says it all; a line is left only
    -- where the weapons are a guess from the class.)
    local function marks(ch)
        local A, out = ns.Alts, {}
        local a = plain(ch.a) and ARMOR[ch.a]
        if a then out[#out + 1] = { a[1], a[2] .. " armor" } end
        if not (A and A.Wields) then return out end
        local can, read = A.Wields(ch)
        for _, w in ipairs(WEAPONS) do
            local names
            for i = 2, #w do
                if can[w[i][1]] then
                    local n = C_Item and C_Item.GetItemSubClassInfo and call(C_Item.GetItemSubClassInfo, 2, w[i][1])
                    if not (type(n) == "string" and not secret(n) and n ~= "") then n = w[i][2] end
                    names = names and (names .. ", " .. n) or n
                end
            end
            if names then
                out[#out + 1] = { w[1], names, not read and "Guessed from its class" or nil }
            end
        end
        return out
    end
    C.RosterMarks = marks -- (the test)

    local function ago(e)
        if e.me then return "you, now" end
        local A = ns.Alts
        local s = A and A.Ago and A.Ago(e.ch.t) or ""
        return (s:gsub(" ago$", ""):gsub("^within the hour$", "this hour"))
    end

    -- ── the rail ──
    local function makeCard(parent, i)
        local b = CreateFrame("Button", nil, parent)
        b:SetSize(RAIL_W, CARD_H)
        b:SetPoint("TOPLEFT", parent, "TOPLEFT", 0, -(i - 1) * (CARD_H + CARD_GAP))
        b.ring = ns.RoundedRect(b, -8, 0, 9, T.border[1], T.border[2], T.border[3], 1)
        b.fill = ns.RoundedRect(b, -7, 1, 8, unpack(CARD))
        b.icon = b:CreateTexture(nil, "ARTWORK")
        b.icon:SetSize(18, 18)
        b.icon:SetPoint("TOPLEFT", 9, -7)
        b.name = text(b, 11, true)
        b.name:SetPoint("TOPLEFT", 34, -6)
        b.name:SetJustifyH("LEFT")
        b.name:SetWordWrap(false)
        b.level = text(b, 11, true)
        b.level:SetPoint("TOPRIGHT", -9, -6)
        b.name:SetPoint("RIGHT", b.level, "LEFT", -4, 0)
        b.sub = text(b, 9, false, T.textDim)
        b.sub:SetPoint("TOPLEFT", 34, -20)
        b.sub:SetPoint("RIGHT", b, "RIGHT", -9, 0)
        b.sub:SetJustifyH("LEFT")
        b.sub:SetWordWrap(false)
        -- how far into the level: a hairline track with its fill
        b.track = b:CreateTexture(nil, "ARTWORK", nil, 1)
        b.track:SetColorTexture(1, 1, 1, 0.08)
        b.track:SetHeight(3)
        b.track:SetPoint("BOTTOMLEFT", 9, 5)
        b.track:SetPoint("BOTTOMRIGHT", -9, 5)
        b.bar = b:CreateTexture(nil, "ARTWORK", nil, 2)
        b.bar:SetHeight(3)
        b.bar:SetPoint("BOTTOMLEFT", 9, 5)
        b:SetScript("OnEnter", function(self)
            local e = self.e
            if not e then return end
            if e.who ~= pick then self.fill(0.14, 0.14, 0.16, 0.95) end
            local ch = e.ch
            ns.TipAnchor(self)
            local cc = ch.c and RAID_CLASS_COLORS and RAID_CLASS_COLORS[ch.c]
            GameTooltip:SetText(e.who, cc and cc.r or 1, cc and cc.g or 1, cc and cc.b or 1)
            local cls = ch.c and (LOCALIZED_CLASS_NAMES_MALE and LOCALIZED_CLASS_NAMES_MALE[ch.c] or ch.c) or ""
            GameTooltip:AddLine(string.format("Level %s %s %s", tostring(ch.l or "?"), ch.r or "", cls), 1, 1, 1)
            if plain(ch.xp) then
                GameTooltip:AddLine(ch.xp .. "% into this level" .. ((ch.rx or 0) > 0 and ", rested" or ""), 0.8, 0.8, 0.8)
            end
            local A = ns.Alts
            if not e.me then
                GameTooltip:AddLine("Seen " .. (A and A.Ago and A.Ago(ch.t) or "some time ago")
                    .. (type(ch.z) == "string" and (", in " .. ch.z) or ""), 0.6, 0.6, 0.65)
            end
            GameTooltip:Show()
        end)
        b:SetScript("OnLeave", function(self)
            if self.e and self.e.who ~= pick then self.fill(unpack(CARD)) end
            GameTooltip:Hide()
        end)
        b:SetScript("OnClick", function(self)
            if not self.e then return end
            pick, gridAt = self.e.who, 0
            C.RefreshRoster()
        end)
        return b
    end

    local function fillCard(b, e)
        b.e = e
        if not e then b:Hide() return end
        local ch = e.ch
        local file, r, g, bl = ns.ClassEmblem(ch.c)
        b.icon:SetTexture(file)
        b.icon:SetVertexColor(r, g, bl, 1)
        b.name:SetText(e.who)
        b.name:SetTextColor(r, g, bl)
        b.level:SetText(ch.l and tostring(ch.l) or "")
        b.sub:SetText((type(ch.r) == "string" and (ch.r .. "  \194\183  ") or "") .. ago(e))
        local on = e.who == pick
        if on then
            b.ring(0.62, 0.62, 0.68, 1)
            b.fill(0.16, 0.16, 0.185, 0.97)
        else
            b.ring(T.border[1], T.border[2], T.border[3], 1)
            b.fill(unpack(CARD))
        end
        local xp = plain(ch.xp) and math.max(0, math.min(100, ch.xp)) or nil
        b.track:SetShown(xp ~= nil)
        b.bar:SetShown(xp ~= nil and xp > 0)
        if xp and xp > 0 then
            local c = (ch.rx or 0) > 0 and RESTED_COLOR or XP_COLOR
            b.bar:SetColorTexture(c[1], c[2], c[3], 1)
            b.bar:SetWidth(math.max(2, (RAIL_W - 18) * xp / 100))
        end
        b.xp = xp
        b:Show()
    end

    -- ── gear: the slot's picture, then the piece ──
    local function makeGearRow(parent, i)
        local b = CreateFrame("Button", nil, parent)
        b:SetSize(MID_W, ROW_H)
        b:SetPoint("TOPLEFT", parent, "TOPLEFT", 0, -(i - 1) * ROW_H)
        b:RegisterForClicks("LeftButtonUp")
        b.hl = ns.RoundedRect(b, -8, 0, 5, 1, 1, 1, 0)
        b.slotIcon = b:CreateTexture(nil, "ARTWORK")
        b.slotIcon:SetSize(14, 14)
        b.slotIcon:SetPoint("LEFT", 2, 0)
        b.slotIcon:SetTexCoord(0.12, 0.88, 0.12, 0.88)
        b.slotIcon:SetDesaturated(true)
        b.slotIcon:SetVertexColor(0.62, 0.62, 0.68, 0.75)
        b.icon = b:CreateTexture(nil, "ARTWORK")
        b.icon:SetSize(14, 14)
        b.icon:SetPoint("LEFT", 26, 0)
        b.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
        local mask = b:CreateMaskTexture()
        mask:SetTexture(MEDIA .. "rounded.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
        mask:SetAllPoints(b.icon)
        b.icon:AddMaskTexture(mask)
        b.name = text(b, 11)
        b.name:SetPoint("LEFT", 46, 0)
        b.name:SetPoint("RIGHT", -4, 0)
        b.name:SetJustifyH("LEFT")
        b.name:SetWordWrap(false)
        b:SetScript("OnEnter", function(self)
            ns.TipAnchor(self)
            if self.link then
                self.hl(1, 1, 1, 0.05)
                if not pcall(GameTooltip.SetHyperlink, GameTooltip, self.link) then GameTooltip:SetText(self.label or "") end
            else
                GameTooltip:SetText(self.slotName or "", 1, 1, 1)
                GameTooltip:AddLine("Empty", 0.6, 0.6, 0.65)
            end
            GameTooltip:Show()
        end)
        b:SetScript("OnLeave", function(self) self.hl(1, 1, 1, 0); GameTooltip:Hide() end)
        b:SetScript("OnClick", function(self)
            if self.link and IsModifiedClick and (IsModifiedClick("CHATLINK") or IsModifiedClick("DRESSUP")) and HandleModifiedItemClick then
                HandleModifiedItemClick(self.link)
            end
        end)
        return b
    end

    local function fillGear(ch)
        local A = ns.Alts
        for i, slot in ipairs(A.SLOT_ORDER) do
            local b = V.gear[i]
            local link = type(ch.g) == "table" and ch.g[slot]
            if type(link) ~= "string" then link = nil end
            b.link, b.slotName = link, A.SlotName(slot)
            if b.slot ~= slot then
                b.slot = slot
                local _, tex = call(GetInventorySlotInfo, (SLOT_FILE[slot] or "Head") .. "Slot")
                b.slotIcon:SetTexture(tex)
            end
            if link then
                local name = link:match("%[(.-)%]") or "?"
                local tex, q
                if C_Item and C_Item.GetItemInfoInstant then
                    local _, _, _, _, t = call(C_Item.GetItemInfoInstant, link)
                    tex = t
                end
                if C_Item and C_Item.GetItemQualityByID then q = call(C_Item.GetItemQualityByID, link) end
                local qc = plain(q) and ITEM_QUALITY_COLORS and ITEM_QUALITY_COLORS[q]
                b.label = name
                b.icon:SetTexture(tex)
                b.icon:Show()
                b.name:SetText(name)
                if qc then b.name:SetTextColor(qc.r, qc.g, qc.b) else b.name:SetTextColor(unpack(T.text)) end
            else
                b.label = nil
                b.icon:Hide()
                b.name:SetText("\226\128\148")
                b.name:SetTextColor(0.32, 0.32, 0.36)
            end
        end
    end

    -- ── bags and bank: a grid of what is there, best first ──
    local function makeTileAt(parent, i)
        local b = CreateFrame("Button", nil, parent)
        b:SetSize(TILE_S, TILE_S)
        local col, row = (i - 1) % COLS, math.floor((i - 1) / COLS)
        b:SetPoint("TOPLEFT", parent, "TOPLEFT", col * (TILE_S + TILE_GAP), -row * (TILE_S + TILE_GAP))
        b.ring = ns.RoundedRect(b, -8, 0, 6, T.border[1], T.border[2], T.border[3], 1)
        ns.RoundedRect(b, -7, 1, 5, unpack(FILL))
        local mask = b:CreateMaskTexture()
        mask:SetTexture(MEDIA .. "rounded.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
        mask:SetPoint("TOPLEFT", 2, -2)
        mask:SetPoint("BOTTOMRIGHT", -2, 2)
        b.icon = b:CreateTexture(nil, "ARTWORK")
        b.icon:SetAllPoints(mask)
        b.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
        b.icon:AddMaskTexture(mask)
        local hl = b:CreateTexture(nil, "HIGHLIGHT")
        hl:SetAllPoints(mask)
        hl:SetColorTexture(1, 1, 1, 0.12)
        hl:AddMaskTexture(mask)
        b.count = text(b, 9, true)
        b.count:SetPoint("BOTTOMRIGHT", -3, 3)
        b.count:SetShadowOffset(1, -1)
        b.count:SetShadowColor(0, 0, 0, 1)
        b:RegisterForClicks("LeftButtonUp")
        b:SetScript("OnEnter", function(self)
            local it = self.it
            if not it then return end
            ns.TipAnchor(self)
            if not pcall(GameTooltip.SetHyperlink, GameTooltip, "item:" .. it.id) then GameTooltip:SetText(it.name or ("item " .. it.id)) end
            GameTooltip:AddLine(" ")
            GameTooltip:AddLine((pick or "") .. " has " .. (it.total or it.n) .. (part == "bank" and " in the bank" or " in the bags"), 0.6, 0.6, 0.65)
            GameTooltip:Show()
        end)
        b:SetScript("OnLeave", function() GameTooltip:Hide() end)
        b:SetScript("OnClick", function(self)
            local it = self.it
            if not (it and IsModifiedClick and IsModifiedClick("CHATLINK") and HandleModifiedItemClick) then return end
            local _, link = call((C_Item and C_Item.GetItemInfo) or GetItemInfo, it.id)
            if type(link) == "string" and not secret(link) then HandleModifiedItemClick(link) end
        end)
        return b
    end

    -- What a character carries in one place, best first: { id, n, name, q, tex }.
    local function carried(who, where)
        local inv = MinimalUIDB and type(MinimalUIDB.inv) == "table"
            and MinimalUIDB.inv[who .. "-" .. (ns.RealmName and ns:RealmName() or "")]
        local t = type(inv) == "table" and inv[where]
        if type(t) ~= "table" then return nil end
        local items, unknown = {}, false
        for id, n in pairs(t) do
            if plain(id) then
                local name, _, q = call((C_Item and C_Item.GetItemInfo) or GetItemInfo, id)
                if not (type(name) == "string" and not secret(name)) then
                    name, unknown = nil, true
                    if C_Item and C_Item.RequestLoadItemDataByID then pcall(C_Item.RequestLoadItemDataByID, id) end
                end
                local tex
                if C_Item and C_Item.GetItemInfoInstant then
                    local _, _, _, _, x = call(C_Item.GetItemInfoInstant, id)
                    tex = x
                end
                items[#items + 1] = { id = id, n = plain(n) and n or 1, name = name, q = plain(q) and q or 1, tex = tex }
            end
        end
        table.sort(items, function(a, b)
            if a.q ~= b.q then return a.q > b.q end
            if (a.name or "~") ~= (b.name or "~") then return (a.name or "~") < (b.name or "~") end
            return a.id < b.id
        end)
        return items, unknown
    end
    C.RosterCarried = carried -- (the test)

    -- ── bags and bank as they lie (0.1.817) ──
    -- Asked for: "an accurate representation of 'single-bag inventory'
    -- complete with empty bag slots, as well as bag inventory to show
    -- missing bags, bag sizes, bag types". Where a character's layout is
    -- on file (Extras.lua, "Where each thing lies") the grid is its bags
    -- end to end, slot for slot, empty ones too, under a row of the bags
    -- themselves: each bag's picture with its size on it, an empty place
    -- where there is none, a tinted rim on a bag for one kind of thing
    -- only (and on its empty slots in the grid); a bag under the mouse
    -- lights its own slots. Without a layout (a character not played
    -- since) the grid is the counts, best first, as before.
    local BAG_ICON = "Interface/Icons/INV_Misc_Bag_08"
    local SPECIAL = { 0.36, 0.62, 0.56 }
    local function invOf(who)
        local inv = MinimalUIDB and type(MinimalUIDB.inv) == "table"
            and MinimalUIDB.inv[who .. "-" .. (ns.RealmName and ns:RealmName() or "")]
        return type(inv) == "table" and inv or nil
    end
    -- { n = bag slots, bought = bank bag slots paid for, bags = { [0..n] =
    -- { item, size, family, special, free } }, slots = { { bag, special,
    -- id, n, total } ... }, free and plain = ordinary slots free and in all }
    local function layout(who, where)
        local inv = invOf(who)
        local lay = inv and inv[where == "bank" and "blay" or "lay"]
        if type(lay) ~= "table" then return nil end
        -- (0.1.857) A bank kept in tabs: no slots of its own, a place for
        -- each tab, each under its own name and picture (Extras.lua).
        local tabbed = where == "bank" and plain(lay.tabs) and true or false
        if not tabbed and type(lay[0]) ~= "string" then return nil end
        local totals = type(inv[where]) == "table" and inv[where] or nil
        local out = { n = plain(lay.n) and lay.n or 0, bought = plain(lay.bought) and lay.bought or nil,
                      bags = {}, slots = {}, free = 0, plain = 0 }
        if tabbed then
            out.tabbed, out.n, out.bought = true, lay.tabs, nil
            out.max = plain(lay.max) and lay.max > lay.tabs and lay.max or lay.tabs
        end
        for bag = tabbed and 1 or 0, out.n do
            local item, size, family, rest
            if type(lay[bag]) == "string" then item, size, family, rest = lay[bag]:match("^(%d+);(%d+);(%-?%d+);(.*)$") end
            size = tonumber(size)
            if size and size > 0 then
                local b = { item = tonumber(item) or 0, size = size, family = tonumber(family) or 0, free = 0 }
                if tabbed then
                    local name, icon = lay["name" .. bag], lay["icon" .. bag]
                    b.item, b.tab = 0, true
                    b.name = type(name) == "string" and name or nil
                    b.icon = (plain(icon) or type(icon) == "string") and icon or nil
                end
                b.special = b.family ~= 0
                out.bags[bag] = b
                local i = 0
                for cell in (rest .. ","):gmatch("([^,]*),") do
                    if i >= size then break end
                    i = i + 1
                    local id, n = cell:match("^(%d+)x(%d+)$")
                    id = tonumber(id or cell:match("^(%d+)$"))
                    local s = { bag = bag, special = b.special }
                    if id then
                        s.id, s.n = id, tonumber(n) or 1
                        s.total = totals and plain(totals[id]) and totals[id] or nil
                    else
                        b.free = b.free + 1
                    end
                    out.slots[#out.slots + 1] = s
                end
                for _ = i + 1, size do -- (a line cut short: the rest is empty)
                    out.slots[#out.slots + 1] = { bag = bag, special = b.special }
                    b.free = b.free + 1
                end
                if not b.special then out.free, out.plain = out.free + b.free, out.plain + size end
            end
        end
        return out
    end
    C.RosterLayout = layout -- (the test)

    -- A thing's name, quality and picture; true where the game has not loaded it yet.
    local function describe(it)
        local name, _, q = call((C_Item and C_Item.GetItemInfo) or GetItemInfo, it.id)
        local unknown = false
        if not (type(name) == "string" and not secret(name)) then
            name, unknown = nil, true
            if C_Item and C_Item.RequestLoadItemDataByID then pcall(C_Item.RequestLoadItemDataByID, it.id) end
        end
        if C_Item and C_Item.GetItemInfoInstant then
            local _, _, _, _, x = call(C_Item.GetItemInfoInstant, it.id)
            it.tex = x
        end
        it.name, it.q = name, plain(q) and q or 1
        return unknown
    end

    local function paintTile(b)
        local it = b.slot
        if not it then return end
        if V.hotBag ~= nil and it.bag == V.hotBag then
            b.ring(T.accent[1], T.accent[2], T.accent[3], 1)
            return
        end
        local qc = it.id and (it.q or 1) > 1 and ITEM_QUALITY_COLORS and ITEM_QUALITY_COLORS[it.q]
        if qc then b.ring(qc.r, qc.g, qc.b, 1)
        elseif it.special and not it.id then b.ring(SPECIAL[1] * 0.55, SPECIAL[2] * 0.55, SPECIAL[3] * 0.55, 1)
        else b.ring(T.border[1], T.border[2], T.border[3], 1) end
    end

    local function lightBag(k)
        V.hotBag = k
        for _, t in ipairs(V.tiles) do paintTile(t) end
    end

    local function makeBagTile(parent, k)
        local t = CreateFrame("Button", nil, parent)
        t:SetSize(22, 22)
        t:SetPoint("TOPLEFT", parent, "TOPLEFT", (k - 1) * 25 + (k > 1 and 5 or 0), 0)
        t.ring = ns.RoundedRect(t, -8, 0, 6, T.border[1], T.border[2], T.border[3], 1)
        ns.RoundedRect(t, -7, 1, 5, unpack(FILL))
        local mask = t:CreateMaskTexture()
        mask:SetTexture(MEDIA .. "rounded.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
        mask:SetPoint("TOPLEFT", 2, -2)
        mask:SetPoint("BOTTOMRIGHT", -2, 2)
        t.icon = t:CreateTexture(nil, "ARTWORK")
        t.icon:SetAllPoints(mask)
        t.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
        t.icon:AddMaskTexture(mask)
        t.mark = t:CreateTexture(nil, "ARTWORK")
        t.mark:SetTexture(MEDIA .. "micro_bank_tab.tga")
        t.mark:SetSize(14, 14)
        t.mark:SetPoint("CENTER")
        t.mark:SetVertexColor(T.textDim[1], T.textDim[2], T.textDim[3], 1)
        t.mark:Hide()
        t.count = text(t, 9, true)
        t.count:SetPoint("BOTTOMRIGHT", -2, 2)
        t.count:SetShadowOffset(1, -1)
        t.count:SetShadowColor(0, 0, 0, 1)
        t:SetScript("OnEnter", function(self)
            local d = self.d
            if not d then return end
            if d.bag then lightBag(self.k) end
            ns.TipAnchor(self)
            if d.bag and d.bag.item > 0 then
                if not pcall(GameTooltip.SetHyperlink, GameTooltip, "item:" .. d.bag.item) then GameTooltip:SetText(d.title, 1, 1, 1) end
                GameTooltip:AddLine(" ")
            else
                GameTooltip:SetText(d.title, 1, 1, 1)
            end
            GameTooltip:AddLine(d.bag and (d.bag.free .. " of " .. d.bag.size .. " slots free") or d.note, 0.6, 0.6, 0.65)
            GameTooltip:Show()
        end)
        t:SetScript("OnLeave", function()
            if V.hotBag ~= nil then lightBag(nil) end
            GameTooltip:Hide()
        end)
        return t
    end

    local function fillBagRow(lay)
        V.bagRow:SetShown(lay ~= nil)
        V.free:SetShown(lay ~= nil)
        V.hotBag = nil
        if not lay then return end
        local bank = part == "bank"
        local tabbed = lay.tabbed and true or false
        for i, t in ipairs(V.bagTiles) do
            -- (the first place is the backpack, or the bank's own slots; a
            -- bank in tabs has none of its own: its first place is tab 1)
            local k = tabbed and i or i - 1
            t.k = k
            t:ClearAllPoints()
            t:SetPoint("TOPLEFT", V.bagRow, "TOPLEFT", (i - 1) * 25 + ((i > 1 and not tabbed) and 5 or 0), 0)
            if k > (tabbed and lay.max or lay.n) then
                t.d = nil
                t:Hide()
            else
                local b = lay.bags[k]
                local unbought = (tabbed and not b) or (bank and k > 0 and not b and lay.bought ~= nil and k > lay.bought)
                local title = k == 0 and (bank and "Bank" or "Backpack") or ((bank and "Bank bag slot " or "Bag slot ") .. k)
                if tabbed then title = b and b.name or ("Bank tab " .. k) end
                t.d = { bag = b, note = unbought and "Not bought" or "No bag", title = title }
                if b then
                    local tex = b.icon
                    if b.item > 0 and C_Item and C_Item.GetItemInfoInstant then
                        local _, _, _, _, x = call(C_Item.GetItemInfoInstant, b.item)
                        tex = x
                    end
                    t.icon:SetTexture(tex or BAG_ICON)
                    C.TabFace(t, b, tex)
                    t.count:SetText(tostring(b.size))
                    if b.special then t.ring(SPECIAL[1], SPECIAL[2], SPECIAL[3], 1) else t.ring(T.border[1], T.border[2], T.border[3], 1) end
                    t:SetAlpha(1)
                else
                    t.icon:Hide()
                    C.TabFace(t, nil)
                    t.count:SetText("")
                    t.ring(T.border[1], T.border[2], T.border[3], 1)
                    t:SetAlpha(unbought and 0.3 or 0.65)
                end
                t:Show()
            end
        end
        V.free:SetText(lay.free .. " of " .. lay.plain .. " free")
    end

    local function fillGrid(who)
        local lay = layout(who, part)
        local items, unknown
        if lay then
            items, unknown = lay.slots, false
            for _, it in ipairs(items) do
                if it.id and describe(it) then unknown = true end
            end
        else
            items, unknown = carried(who, part)
        end
        V.lay = lay
        fillBagRow(lay)
        local rows = V.gridRows
        V.items = items or {}
        local n = #V.items
        local maxAt = math.max(0, math.ceil(n / COLS) - rows)
        gridAt = math.max(0, math.min(gridAt, maxAt))
        for i, b in ipairs(V.tiles) do
            local it = V.items[i + gridAt * COLS]
            b.slot = it
            b.it = it and it.id and it or nil
            if it then
                if it.id then
                    b.icon:SetTexture(it.tex or 134400)
                    b.icon:Show()
                    b.count:SetText(it.n > 1 and (it.n > 999 and "*" or tostring(it.n)) or "")
                else
                    b.icon:Hide()
                    b.count:SetText("")
                end
                paintTile(b)
                b:Show()
            else
                b:Hide()
            end
        end
        V.gridEmpty:SetShown(n == 0)
        if n == 0 then
            V.gridEmpty:SetText(items == nil and (part == "bank" and "Nothing on file. The bank is read when that character opens it."
                or "Nothing on file. The bags are read as that character plays.") or "Empty.")
        end
        -- (counts on file, but not where each thing lies: said once, in the bag row's place)
        V.gridNote:SetShown(lay == nil and n > 0)
        if lay == nil and n > 0 then
            V.gridNote:SetText(part == "bank" and "Open its bank once to see its real layout."
                or "Play it once to see its real layout.")
        end
        local H = V.grid:GetHeight()
        if maxAt > 0 and H and H > 0 then
            local th = H * rows / math.ceil(n / COLS)
            V.thumb:SetHeight(th)
            V.thumb:ClearAllPoints()
            V.thumb:SetPoint("TOPRIGHT", V.grid, "TOPRIGHT", 4, -(H - th) * gridAt / maxAt)
            V.thumb:Show()
        else
            V.thumb:Hide()
        end
        -- (names the game had not loaded yet: sorted again a moment on)
        if unknown and not retry then
            retry = true
            C_Timer.After(0.6, function()
                retry = false
                if win and win:IsShown() and C.tab == "roster" and not C.RosterOld() then C.RefreshRoster() end
            end)
        end
    end

    -- ── the card's Details ──
    local function details(e, attrs)
        local ch, rows = e.ch, {}
        local A = ns.Alts
        local function head(title, glyph) rows[#rows + 1] = { kind = "header", text = title, glyph = glyph } end
        local function stat(label, value)
            if value ~= nil and value ~= "" then rows[#rows + 1] = { kind = "stat", label = label, value = value } end
        end
        head(e.me and "As you stand" or "As last seen", "micro_character.tga")
        if not e.me then stat("When", A and A.Ago and A.Ago(ch.t) or nil) end
        if sheetOK(ch) then
            stat("Health", ch.hp)
            if plain(ch.mp) and ch.mp > 0 then stat(POWER[ch.pt or ""] or "Power", ch.mp) end
            if plain(ch.ar) then stat("Armor", ch.ar) end
        else
            -- (its attributes are in the tiles above all the same, where the table has them)
            rows[#rows + 1] = { kind = "stat", wide = true, value = "",
                label = attrs and "Play it once for health, power and armor." or "Play this character once for its figures." }
        end
        if type(ch.pr) == "table" and #ch.pr > 0 then
            head("Professions", "micro_profession.tga")
            for i = 1, #ch.pr, 3 do
                local max = ch.pr[i + 2]
                stat(ch.pr[i], tostring(ch.pr[i + 1]) .. (max and max > 0 and (" / " .. max) or ""))
            end
        end
        return rows
    end

    local function showPart()
        local e = V.e
        for k, b in pairs(V.partPills) do b.selected = (k == part); b:Repaint() end
        V.gearBox:SetShown(part == "gear")
        V.grid:SetShown(part ~= "gear")
        if part == "gear" then
            V.bagRow:Hide()
            V.gridNote:Hide()
            V.free:Hide()
        end
        if not e then return end
        if part == "gear" then fillGear(e.ch) else fillGrid(e.who) end
    end

    -- (0.1.1212) The Forget pill and the money beside it.
    function C.SeatForget(v, can)
        v.forget:SetShown(can and true or false)
        v.money:ClearAllPoints()
        if can then v.money:SetPoint("RIGHT", v.forget, "LEFT", -6, 0)
        else v.money:SetPoint("TOPRIGHT", v.mid, "TOPRIGHT", -2, -3) end
    end
    -- The confirm, then the forgetting (Alts.lua A.Forget) and the list
    -- made anew. The words name the character by level and class as well:
    -- two of a name's letters apart are easily taken for each other.
    C.FORGET_DIALOG = "MENISCUS_FORGET_ALT"
    function C.ForgetWords(who, ch)
        local lvl = type(ch) == "table" and plain(ch.l) and ch.l or nil
        local cls = type(ch) == "table" and type(ch.c) == "string" and _G.LOCALIZED_CLASS_NAMES_MALE and _G.LOCALIZED_CLASS_NAMES_MALE[ch.c] or nil
        local what = (lvl and ("level " .. lvl .. " ") or "") .. (type(cls) == "string" and cls or "")
        return tostring(who) .. (what ~= "" and (" (" .. what:gsub("%s+$", "") .. ")") or "")
    end
    function C.DoForget(who)
        local ok, why = false, "the alts are not loaded"
        if ns.Alts and ns.Alts.Forget then ok, why = ns.Alts.Forget(who, "by the pill") end
        if not ok then
            ns:Print("Roster: not done: " .. tostring(why) .. ".")
            return false
        end
        if pick == who then pick = nil end
        railAt = 0
        pcall(C.RefreshRoster)
        return ok
    end
    function C.AskForget(who, ch)
        -- (nothing to ask with: not done unasked)
        if not (StaticPopupDialogs and StaticPopup_Show) then
            ns:Print("Roster: this game has no dialog to ask with. /men alts forget " .. tostring(who) .. " does it.")
            return false
        end
        if not StaticPopupDialogs[C.FORGET_DIALOG] then
            StaticPopupDialogs[C.FORGET_DIALOG] = {
                text = "Forget %s?\n\nEverything on file for it is removed. It comes back if you play it.",
                button1 = "Forget", button2 = _G.CANCEL or "Cancel",
                OnAccept = function(_, data) if type(data) == "string" then C.DoForget(data) end end,
                timeout = 0, whileDead = true, hideOnEscape = true, showAlert = true, preferredIndex = 3,
            }
        end
        StaticPopup_Show(C.FORGET_DIALOG, C.ForgetWords(who, ch), nil, who)
    end

    function C.RefreshRoster()
        if not V.rail then return end
        list = sorted()
        -- (0.1.812: where each character's attributes come from, for the record)
        if MinimalUIDB and ns.Alts and ns.Alts.BaseOf then
            local own, tab, none = 0, 0, 0
            for _, e in ipairs(list) do
                local _, from = ns.Alts.BaseOf(e.ch)
                if from == "own" then own = own + 1 elseif from == "table" then tab = tab + 1 else none = none + 1 end
            end
            MinimalUIDB.rosterbase = tostring(ns.version) .. ": attributes from its own reading " .. own
                .. ", from the class and race table " .. tab .. ", from neither " .. none
        end
        local seen, mine = false, nil
        for _, e in ipairs(list) do
            if e.who == pick then seen = true end
            if e.me then mine = e.who end
        end
        if not seen then pick = mine or (list[1] and list[1].who) or nil end
        V.sort:Refresh()
        if V.side then V.side:Refresh() end
        local maxAt = math.max(0, #list - #V.cards)
        railAt = math.max(0, math.min(railAt, maxAt))
        -- (the rail's scrollbar: there only when there are more characters than cards)
        V.railThumb:SetShown(maxAt > 0)
        V.railTrack:SetShown(maxAt > 0)
        if maxAt > 0 then
            local th = math.max(18, V.railTrackH * #V.cards / #list)
            V.railThumb:SetHeight(th)
            V.railThumb:ClearAllPoints()
            V.railThumb:SetPoint("TOPRIGHT", V.railPanel, "TOPRIGHT", -3, -(RAIL_PAD + (V.railTrackH - th) * railAt / maxAt))
        end
        local sel
        for i, b in ipairs(V.cards) do
            local e = list[i + railAt]
            fillCard(b, e)
        end
        for _, e in ipairs(list) do if e.who == pick then sel = e end end
        V.e = sel
        V.none:SetShown(sel == nil)
        if not sel then
            local side = sideKey()
            V.none:SetText(side == "all" and "No characters on file yet."
                or ("No " .. sideWord(side) .. " characters on file."))
        end
        V.mid:SetShown(sel ~= nil)
        V.card:SetShown(sel ~= nil)
        if not sel then return end
        local ch = sel.ch
        V.zone:SetText(type(ch.z) == "string" and ch.z or "")
        V.money:SetText(sheetOK(ch) and plain(ch.m) and ns.Money and ns.Money(ch.m) or "")
        C.SeatForget(V, not sel.me)
        local ms = marks(ch)
        for i, m in ipairs(V.marks) do
            local d = ms[i]
            m.d = d
            if d then
                m.tex:SetTexture(MEDIA .. "micro_" .. d[1] .. ".tga")
                m:Show()
            else
                m:Hide()
            end
        end
        showPart()
        local base, gear, res, buff = numbers(ch)
        C.FillOtherCard(V.card, "none", base, gear, details(sel, base ~= nil), res, buff)
    end

    local function fillView(view)
        -- the rail: how it is sorted, then a card per character. (0.1.818,
        -- the player: "i would rather do choices like the roster sort,
        -- with dropdown-style elements instead of buttons so that this is
        -- scalable and slimmer".)
        V.sort = ns.Dropdown(view, {
            options = function() return SORTS end,
            get = sortKey,
            set = function(k)
                C.db.rosterSort = k
                railAt = 0
                C.RefreshRoster()
            end,
        })
        V.sort:SetPoint("TOPLEFT", view, "TOPLEFT", 20 - RAIL_PAD, -4)
        V.side = ns.Dropdown(view, {
            options = function() return SIDES end,
            get = sideKey,
            set = function(k)
                C.db.rosterSide = k ~= "all" and k or nil
                railAt = 0
                C.RefreshRoster()
            end,
            menuW = 96,
        })
        V.side:SetPoint("LEFT", V.sort, "RIGHT", 4, 0)
        -- (0.1.817, the player on a screenshot of seven cards with more
        -- characters than that: "we need a 'panel' or something we can
        -- have a scrollbar in, for the alt tiles". A sunk panel holds the
        -- cards; down its right edge a bar that shows where you are among
        -- them, and can be dragged. The wheel works anywhere on it.)
        local railH = (H - PAGE_TOP) - 30 - 16
        local nCards = math.max(1, math.floor((railH + CARD_GAP) / (CARD_H + CARD_GAP)))
        local panel = CreateFrame("Frame", nil, view)
        panel:SetPoint("TOPLEFT", view, "TOPLEFT", 20 - RAIL_PAD, -(30 - RAIL_PAD))
        panel:SetSize(RAIL_W + RAIL_PAD + 9, nCards * (CARD_H + CARD_GAP) - CARD_GAP + 2 * RAIL_PAD)
        ns.RoundedRect(panel, -8, 0, 12, T.border[1], T.border[2], T.border[3], 1)
        ns.RoundedRect(panel, -7, 1, 11, 0.04, 0.04, 0.047, 1)
        local rail = CreateFrame("Frame", nil, panel)
        rail:SetPoint("TOPLEFT", panel, "TOPLEFT", RAIL_PAD, -RAIL_PAD)
        rail:SetSize(RAIL_W, panel:GetHeight() - 2 * RAIL_PAD)
        V.rail, V.railPanel, V.cards = rail, panel, {}
        for i = 1, nCards do V.cards[i] = makeCard(rail, i) end
        panel:EnableMouseWheel(true)
        panel:SetScript("OnMouseWheel", function(_, delta)
            railAt = railAt - delta
            C.RefreshRoster()
        end)
        V.railTrackH = rail:GetHeight()
        V.railTrack = panel:CreateTexture(nil, "ARTWORK")
        V.railTrack:SetColorTexture(1, 1, 1, 0.05)
        V.railTrack:SetSize(3, V.railTrackH)
        V.railTrack:SetPoint("TOPRIGHT", panel, "TOPRIGHT", -3, -RAIL_PAD)
        local thumb = CreateFrame("Button", nil, panel)
        thumb:SetWidth(3)
        thumb.tex = thumb:CreateTexture(nil, "OVERLAY")
        thumb.tex:SetAllPoints()
        thumb.tex:SetColorTexture(T.border[1] + 0.22, T.border[2] + 0.22, T.border[3] + 0.24, 1)
        pcall(thumb.SetHitRectInsets, thumb, -6, -3, 0, 0)
        thumb:SetScript("OnEnter", function(self) self.tex:SetColorTexture(T.accent[1], T.accent[2], T.accent[3], 1) end)
        thumb:SetScript("OnLeave", function(self)
            if not self.dragY then self.tex:SetColorTexture(T.border[1] + 0.22, T.border[2] + 0.22, T.border[3] + 0.24, 1) end
        end)
        thumb:SetScript("OnMouseDown", function(self)
            local _, y = GetCursorPosition()
            self.dragY, self.dragAt = y / self:GetEffectiveScale(), railAt
        end)
        local function drop(self)
            self.dragY = nil
            self.tex:SetColorTexture(T.border[1] + 0.22, T.border[2] + 0.22, T.border[3] + 0.24, 1)
        end
        thumb:SetScript("OnMouseUp", drop)
        thumb:SetScript("OnHide", drop)
        thumb:SetScript("OnUpdate", function(self)
            if not self.dragY then return end
            if not IsMouseButtonDown("LeftButton") then return drop(self) end
            local maxAt = math.max(0, #list - #V.cards)
            local room = V.railTrackH - self:GetHeight()
            if maxAt == 0 or room <= 0 then return end
            local _, y = GetCursorPosition()
            local at = math.floor(self.dragAt + (self.dragY - y / self:GetEffectiveScale()) / room * maxAt + 0.5)
            at = math.max(0, math.min(maxAt, at))
            if at ~= railAt then
                railAt = at
                C.RefreshRoster()
            end
        end)
        V.railThumb = thumb

        V.none = text(view, 11, false, T.textDim)
        V.none:SetPoint("TOP", view, "TOP", 0, -60)
        V.none:SetText("No characters on file yet.")

        -- the middle: where and what it has, what it can wear, then its things
        local mid = CreateFrame("Frame", nil, view)
        mid:SetPoint("TOPLEFT", view, "TOPLEFT", MID_X, -4)
        mid:SetSize(MID_W, (H - PAGE_TOP) - 4 - 16)
        V.mid = mid
        V.zone = text(mid, 11, false, T.textDim)
        V.zone:SetPoint("TOPLEFT", 2, -3)
        V.zone:SetJustifyH("LEFT")
        V.zone:SetWordWrap(false)
        V.money = text(mid, 11)
        V.money:SetPoint("TOPRIGHT", -2, -3)
        V.zone:SetPoint("RIGHT", V.money, "LEFT", -6, 0)
        -- (0.1.1212) Forget: the picked character taken off the file (a
        -- deleted one: nothing tells the addon it is gone), behind a
        -- confirm. Not there for the character you are on. It stands at
        -- the row's right end and the money gives way to it.
        V.forget = ns.Pill(mid, "Forget", function()
            local e = V.e
            if e and not e.me then C.AskForget(e.who, e.ch) end
        end, SMALL_PILL)
        V.forget:SetPoint("TOPRIGHT", mid, "TOPRIGHT", 0, 1)
        V.forget:Hide()
        V.marks = {}
        for i = 1, #WEAPONS + 1 do
            local m = CreateFrame("Frame", nil, mid)
            m:SetSize(16, 16)
            m:SetPoint("TOPLEFT", mid, "TOPLEFT", (i - 1) * 18 + (i > 1 and 8 or 0), -22)
            m.tex = m:CreateTexture(nil, "ARTWORK")
            m.tex:SetAllPoints()
            m.tex:SetVertexColor(0.72, 0.72, 0.78, 1)
            m:EnableMouse(true)
            m:SetScript("OnEnter", function(self)
                if not self.d then return end
                self.tex:SetVertexColor(1, 1, 1, 1)
                GameTooltip:SetOwner(self, "ANCHOR_TOP")
                GameTooltip:SetText(self.d[2], 1, 1, 1)
                if self.d[3] then GameTooltip:AddLine(self.d[3], 0.6, 0.6, 0.65, true) end
                GameTooltip:Show()
            end)
            m:SetScript("OnLeave", function(self) self.tex:SetVertexColor(0.72, 0.72, 0.78, 1); GameTooltip:Hide() end)
            V.marks[i] = m
        end
        V.partPills = {}
        x = 0
        for _, k in ipairs({ "gear", "bags", "bank" }) do
            local b = ns.Pill(mid, k == "gear" and "Gear" or (k == "bags" and "Bags" or "Bank"), function()
                part, gridAt = k, 0
                showPart()
            end, SMALL_PILL)
            b:SetPoint("TOPLEFT", mid, "TOPLEFT", x, -46)
            x = x + b:GetWidth() + 4
            V.partPills[k] = b
        end
        local gearBox = CreateFrame("Frame", nil, mid)
        gearBox:SetPoint("TOPLEFT", mid, "TOPLEFT", 0, -GEAR_TOP)
        gearBox:SetSize(MID_W, #ns.Alts.SLOT_ORDER * ROW_H)
        V.gearBox, V.gear = gearBox, {}
        for i = 1, #ns.Alts.SLOT_ORDER do V.gear[i] = makeGearRow(gearBox, i) end

        -- the bags themselves, over the grid of what is in them
        V.free = text(mid, 10, false, T.textDim)
        V.free:SetPoint("TOPRIGHT", mid, "TOPRIGHT", -2, -50)
        V.free:Hide()
        local bagRow = CreateFrame("Frame", nil, mid)
        bagRow:SetPoint("TOPLEFT", mid, "TOPLEFT", 0, -GEAR_TOP)
        bagRow:SetSize(MID_W, 22)
        bagRow:Hide()
        V.bagRow, V.bagTiles = bagRow, {}
        for k = 1, 9 do V.bagTiles[k] = makeBagTile(bagRow, k) end
        V.gridNote = text(mid, 10, false, T.textDim)
        V.gridNote:SetPoint("TOPLEFT", mid, "TOPLEFT", 2, -(GEAR_TOP + 5))
        V.gridNote:SetPoint("RIGHT", mid, "RIGHT", -2, 0)
        V.gridNote:SetJustifyH("LEFT")
        V.gridNote:SetWordWrap(false)
        V.gridNote:Hide()

        local gridH = mid:GetHeight() - GEAR_TOP - BAG_ROW
        local rows = math.max(1, math.floor((gridH + TILE_GAP) / (TILE_S + TILE_GAP)))
        local grid = CreateFrame("Frame", nil, mid)
        grid:SetPoint("TOPLEFT", mid, "TOPLEFT", 0, -(GEAR_TOP + BAG_ROW))
        grid:SetSize(COLS * (TILE_S + TILE_GAP) - TILE_GAP, rows * (TILE_S + TILE_GAP) - TILE_GAP)
        V.grid, V.tiles, V.gridRows = grid, {}, rows
        for i = 1, rows * COLS do V.tiles[i] = makeTileAt(grid, i) end
        V.gridEmpty = text(grid, 11, false, T.textDim)
        V.gridEmpty:SetPoint("TOPLEFT", 2, -8)
        V.gridEmpty:SetPoint("RIGHT", -2, 0)
        V.gridEmpty:SetJustifyH("LEFT")
        V.thumb = grid:CreateTexture(nil, "OVERLAY")
        V.thumb:SetWidth(3)
        V.thumb:SetColorTexture(T.border[1] + 0.1, T.border[2] + 0.1, T.border[3] + 0.1, 1)
        grid:EnableMouseWheel(true)
        grid:SetScript("OnMouseWheel", function(_, delta)
            gridAt = gridAt - delta
            if V.e then fillGrid(V.e.who) end
        end)

        -- the Character tab's own card, for whoever is picked
        V.card = makeStatsCard(view, -4)
    end

    -- The view, or nil and why (a view half made is put away, and the list
    -- as it was shows instead).
    function C.BuildRoster(page)
        local view = CreateFrame("Frame", nil, page)
        view:SetAllPoints()
        local ok, err = pcall(fillView, view)
        if not ok then
            view:Hide()
            V.rail = nil
            return nil, err
        end
        return view
    end
end

local function buildListPage(page)
    page.list = makeList(page, W - 40, H - PAGE_TOP - 20, 22, 384)
    page.list:SetPoint("TOPLEFT", 20, -4)
end

local function build()
    win = CreateFrame("Frame", "MinimalUICharacter", UIParent)
    win:SetSize(W, H)
    win:SetFrameStrata("HIGH")
    win:SetToplevel(true)
    win:SetClampedToScreen(true)
    win:EnableMouse(true)
    win:SetMovable(true)
    win:RegisterForDrag("LeftButton")
    win:SetScript("OnDragStart", function(self)
        if C.HideGearCovers then pcall(C.HideGearCovers) end
        self:StartMoving()
    end)
    win:SetScript("OnDragStop", function(self) self:StopMovingOrSizing(); savePos() end)
    local pos = C.db.pos
    if pos then win:SetPoint(pos[1], UIParent, pos[2], pos[3], pos[4]) else win:SetPoint("CENTER", 0, 40) end
    win:Hide()
    table.insert(UISpecialFrames, "MinimalUICharacter")

    ns.RoundedRect(win, -8, 0, 14, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(win, -7, 1, 13, unpack(FILL))

    win.shell = ns:CreateShell(win)

    for _, t in ipairs(TABS) do
        local b = pillButton(win, t.label, function() C:SetTab(t.key) end)
        b.key = t.key
        table.insert(tabButtons, b)
        local page = CreateFrame("Frame", nil, win)
        page:SetPoint("TOPLEFT", 0, -PAGE_TOP)
        page:SetPoint("BOTTOMRIGHT")
        page:Hide()
        pages[t.key] = page
    end

    -- Any tab on Blizzard's screen that has no page here (or whose page the
    -- client can't support) gets a pill that opens Blizzard's screen on it.
    local i = 1
    while _G["CharacterFrameTab" .. i] do
        local bt = _G["CharacterFrameTab" .. i]
        local fs = bt.Text or _G[bt:GetName() .. "Text"]
        local label = (fs and fs:GetText()) or (bt.GetText and bt:GetText())
        if label and not secret(label) and label ~= "" then
            local low, native = label:lower(), nil
            for _, t in ipairs(TABS) do
                for _, w in ipairs(t.kw) do
                    if low:find(w, 1, true) then native = t end
                end
            end
            if not native or (native.available and not native.available()) then
                local b = pillButton(win, label, function() openBlizzardTab(bt) end)
                b.blizzTab = bt
                b.fs:SetTextColor(unpack(T.textDim))
                table.insert(tabButtons, b)
            end
        end
        i = i + 1
    end

    local line = win:CreateTexture(nil, "BORDER")
    line:SetColorTexture(T.border[1], T.border[2], T.border[3], 0.8)
    line:SetHeight(1)
    line:SetPoint("TOPLEFT", 20, -(TABS_Y + 32))
    line:SetPoint("TOPRIGHT", -20, -(TABS_Y + 32))

    buildGear(pages.gear)
    buildPet(pages.pet)
    for _, k in ipairs({ "rep", "skills", "crafts", "roster", "currency", "honor", "stats" }) do buildListPage(pages[k]) end
    pages.crafts.list.empty:SetText("Nothing your characters can craft beats what you wear.")
    -- (0.1.811: the Roster as a rail, a sheet and grids. The list made
    -- just above stays: for "/men roster old", and for when this fails.)
    do
        local view, err = C.BuildRoster(pages.roster)
        pages.roster.view = view
        if view then view:Hide() end
        if MinimalUIDB then MinimalUIDB.rosterview = view and nil or (tostring(ns.version) .. " build: " .. tostring(err)) end
    end

    win:SetScript("OnShow", function()
        call(PlaySound, SOUNDKIT and SOUNDKIT.IG_CHARACTER_INFO_OPEN)
        C.headStale = true
        win.model:SetUnit("player")
        win.model:SetFacing(win.model.facing)
        layoutTabs()
        C:Refresh()
    end)
    win:SetScript("OnHide", function()
        if C.HideGearCovers then pcall(C.HideGearCovers) end
        pages.pet.stale = true
        call(PlaySound, SOUNDKIT and SOUNDKIT.IG_CHARACTER_INFO_CLOSE)
    end)
end

local LIST_DATA = { rep = repData, skills = skillsData, crafts = craftsData, roster = rosterData, currency = currencyData, honor = honorData,
                    stats = statisticsData }

function C:Refresh()
    if not win or not win:IsShown() then return end
    for _, b in ipairs(tiles) do pcall(updateTile, b) end
    pcall(updateHeader)
    pcall(applyAdvice)
    pcall(applyCrafts)
    if self.tab == "gear" then
        pcall(updateResists, win.card.resists, "player")
        pcall(updateAttrs, win.card, "player")
        local ok, d = pcall(statsData, "player")
        if ok then win.card.list:SetData(d) else ns:Print("Character stats: " .. tostring(d)) end
    elseif self.tab == "pet" then
        local ok, err = pcall(updatePet, pages.pet)
        if not ok then ns:Print("Pet: " .. tostring(err)) end
    elseif self.tab == "roster" and pages.roster.view and not C.RosterOld() and (pcall(C.RefreshRoster)) then
        pages.roster.list:Hide()
        pages.roster.view:Show()
    elseif LIST_DATA[self.tab] then
        if self.tab == "roster" then
            -- (the list as it was: asked for, or the new view failed just now)
            if pages.roster.view then pages.roster.view:Hide() end
            pages.roster.list:Show()
            if not C.RosterOld() and MinimalUIDB then
                local okR, errR = pcall(C.RefreshRoster)
                if not okR then MinimalUIDB.rosterview = tostring(ns.version) .. " fill: " .. tostring(errR) end
            end
        end
        local ok, d = pcall(LIST_DATA[self.tab])
        if ok then pages[self.tab].list:SetData(d) else ns:Print(self.tab .. ": " .. tostring(d)) end
    end
end

function C:Open(tab)
    if not win then build() end
    win:Show()
    self:SetTab(tab or self.tab or "gear")
end

function C:Toggle(tab)
    if win and win:IsShown() and (tab == nil or tab == self.tab) then win:Hide() else self:Open(tab) end
end

-- ── Taking over Blizzard's character screen ──────────────────────────────
local TAB_FOR = { PaperDollFrame = "gear", PetPaperDollFrame = "pet", ReputationFrame = "rep",
                  SkillFrame = "skills", TokenFrame = "currency", HonorFrame = "honor" }

local function subFrameTab()
    for frameName, key in pairs(TAB_FOR) do
        local f = _G[frameName]
        if f and f:IsShown() then return key end
    end
end

-- want: the tab the caller asked for. Forever has no SkillFrame, so for K
-- (ToggleCharacter("SkillFrame")) no sub-frame ever shows: Blizzard's window
-- opened empty and invisible (just the sound) and we never took over.
local function takeOver(want)
    if C.bypass or not CharacterFrame or not CharacterFrame:IsShown() then return end
    -- (0.1.854: in a fight the game lets no addon put its window away, and says so on the screen)
    if InCombatLockdown() then return end
    local tab = want or subFrameTab()
    if not tab or not tabAvailable(tab) then return end
    HideUIPanel(CharacterFrame)
    return tab
end

-- ── The character key in a fight ──────────────────────────────────────────
-- (0.1.854, reported with a screenshot: in a fight the character key opened
-- the game's window AND ours.) READ in the game's source
-- (Blizzard_UIParentPanelManager, CheckProtectedFunctionsAllowed): "We no
-- longer allow addons to show or hide UI panels in combat": HideUIPanel
-- from an addon in a fight does nothing but raise the game's "blocked"
-- message. So the game's window, once the game's key has shown it, can't be
-- put away until the fight ends, and ours opened beside it.
-- Therefore the key never reaches the game in a fight: as a fight begins
-- (PLAYER_REGEN_DISABLED, before the lock) the keys bound to the character
-- window and to reputation are given to two plain buttons of ours, whose
-- click toggles OUR window (it holds nothing guarded, so it may be shown
-- and hidden in a fight); they go back to the game as the fight ends. Out
-- of a fight nothing changes.
-- What still goes through the game's toggle in a fight (the micro menu's
-- button; a fight already locked when the keys were to be taken): its
-- window is up and can't be put away, so OURS stays shut: one window, the
-- game's, until it is closed. Nothing of ours calls HideUIPanel in a fight.
-- `MinimalUIDB.fightkeys` counts what happened.
local function keyNote(what)
    if type(MinimalUIDB) ~= "table" then return end
    local t = MinimalUIDB.fightkeys
    if type(t) ~= "table" then
        t = {}
        MinimalUIDB.fightkeys = t
    end
    t[what] = (t[what] or 0) + 1
end
C.FIGHT_KEYS = { { "TOGGLECHARACTER0", "MeniscusCharacterKey", "PaperDollFrame" },
                 { "TOGGLECHARACTER2", "MeniscusReputationKey", "ReputationFrame" } }
-- The game's own toggle has run (a hook after it).
function C.GameToggled(frameName)
    local tab = TAB_FOR[frameName]
    if C.bypass or not tab or not tabAvailable(tab) then return end
    local up = CharacterFrame:IsShown() and true or false
    -- (its own window, left up in a fight, was closed by this very toggle: that is the whole press)
    if not up and C.gameShutAt and C.gameShutAt == GetTime() then return end
    if up and InCombatLockdown() then
        C.gameUp = true
        if win and win:IsShown() then win:Hide() end
        keyNote("character: the game's window came up in a fight, not by our key; ours kept shut")
        return
    end
    local wasOpen = win and win:IsShown() and C.tab == tab
    -- Blizzard's window may or may not have opened (no SkillFrame on
    -- Forever); either way it goes, and ours toggles.
    takeOver(tab)
    if wasOpen then win:Hide() else C:Open(tab) end
end
-- One of our two buttons was clicked: the key, while it is ours.
function C.FightClick(frameName)
    local tab = TAB_FOR[frameName]
    if not tab or not tabAvailable(tab) then tab = "gear" end
    local g = _G.CharacterFrame
    if g and g:IsShown() and InCombatLockdown() then
        if not C.saidUp then
            C.saidUp = true
            ns:Print("The game's own character window is open, and Meniscus can't close it in a fight: its X or Escape does.")
        end
        keyNote("character: key pressed with the game's window up in a fight")
        return
    end
    keyNote(InCombatLockdown() and "character: key pressed in a fight, our window toggled"
        or "character: key pressed out of a fight while still ours")
    C:Toggle(tab)
end
function C.FightKeys()
    if C.keyOwner then return end
    local owner = CreateFrame("Frame")
    C.keyOwner = owner
    for _, k in ipairs(C.FIGHT_KEYS) do
        local b = CreateFrame("Button", k[2], UIParent)
        b:SetScript("OnClick", function() C.FightClick(k[3]) end)
    end
    -- on: take the keys (a fight begins); else give them back.
    function C.BindFight(on)
        if InCombatLockdown() then
            keyNote(on and "character: the keys could not be taken (the fight's lock had begun)"
                or "character: the keys could not be given back yet")
            return false
        end
        ClearOverrideBindings(owner)
        if not on or C.bypass then return true end
        local n = 0
        for _, k in ipairs(C.FIGHT_KEYS) do
            local k1, k2 = GetBindingKey(k[1])
            if k1 then SetOverrideBindingClick(owner, false, k1, k[2]) n = n + 1 end
            if k2 then SetOverrideBindingClick(owner, false, k2, k[2]) n = n + 1 end
        end
        keyNote(n > 0 and "character: keys taken as a fight began" or "character: no key is bound")
        return true
    end
    owner:RegisterEvent("PLAYER_REGEN_DISABLED")
    owner:RegisterEvent("PLAYER_REGEN_ENABLED")
    owner:SetScript("OnEvent", function(_, e) pcall(C.BindFight, e == "PLAYER_REGEN_DISABLED") end)
end
-- ── end of the character key in a fight ───────────────────────────────────

local function attach()
    if C.attached or not _G.CharacterFrame then return end
    C.attached = true
    if ToggleCharacter then
        hooksecurefunc("ToggleCharacter", function(frameName) C.GameToggled(frameName) end)
    end
    -- Anything else that shows Blizzard's window (other addons, direct calls).
    CharacterFrame:HookScript("OnShow", function()
        C_Timer.After(0, function()
            local tab = takeOver()
            if tab then C:Open(tab) end
        end)
    end)
    CharacterFrame:HookScript("OnHide", function()
        C.bypass = false
        if C.gameUp then C.gameUp, C.gameShutAt = nil, GetTime() end
    end)
    pcall(C.FightKeys)
end

function C:OnInit(db)
    self.db = db
    db.collapsed = db.collapsed or {}
    -- (a crafted item's details arrived, or a recipe went on file: marks and the tab may change)
    if ns.Alts and ns.Alts.Listen then
        ns.Alts.Listen(function()
            if win and win:IsShown() then
                pcall(layoutTabs)
                C:Refresh()
            end
        end)
    end

    -- Using something that has to be applied to a piece of gear (an armor
    -- kit, a sharpening stone, an enchant) turns the cursor into "apply to
    -- what?". Blizzard's bag buttons open the character window at that
    -- point; our bag tiles don't run that code, so we do it here.
    --
    -- Applying it is a protected action: our gear tiles' own click
    -- (PickupInventoryItem) gets "blocked from an action only available to
    -- the Blizzard UI" while the cursor is targeting. So while it is, each
    -- gear slot is covered by an invisible secure button that applies the
    -- pending item / spell to that slot (a "/use <slot>" macro, plus the
    -- secure button's own target-slot attribute as a second route).
    -- The covers are separate frames placed over the tiles by screen
    -- position, not children of the window and not anchored to it, so the
    -- window itself stays free to open and close in combat. They can only
    -- be shown out of combat; in combat, use /men blizzchar.
    local covers = {}
    -- Can the thing on the cursor go on what is in this slot? Blizzard's own
    -- test for dimming non-matching items (an armor kit: chest, legs, hands,
    -- feet). An empty slot never can. If the client doesn't have the test,
    -- any slot with an item counts.
    local function validSlot(slot)
        local id = GetInventoryItemID and GetInventoryItemID("player", slot)
        if type(id) ~= "number" or id <= 0 then return false end
        local test = C_Item and C_Item.DoesItemMatchTargetEnchantingSpell
        if test and ItemLocation and ItemLocation.CreateFromEquipmentSlot then
            local ok, res = pcall(function()
                local loc = ItemLocation:CreateFromEquipmentSlot(slot)
                if C_Item.DoesItemExist and not C_Item.DoesItemExist(loc) then return false end
                return test(loc)
            end)
            if ok and res ~= nil and not (issecretvalue and issecretvalue(res)) then return res and true or false end
        end
        return true
    end
    local function hideCovers()
        if InCombatLockdown() then C.coversStale = true return end
        C.coversStale = false
        for _, cv in ipairs(covers) do cv:Hide() end
    end
    local function showCovers()
        if InCombatLockdown() then
            ns:Print("Can't target gear from this window in combat. Use /men blizzchar for Blizzard's.")
            return
        end
        for i, tile in ipairs(tiles) do
            local cv = covers[i]
            if not cv then
                cv = CreateFrame("Button", nil, UIParent, "SecureActionButtonTemplate")
                cv:SetFrameStrata("DIALOG")
                cv:RegisterForClicks("AnyDown", "AnyUp")
                -- A light wash in the accent color: "this is a valid target".
                -- (A wash, not a ring: the gear icon has to stay visible.)
                ns.RoundedRect(cv, 0, 0, 7, T.accent[1], T.accent[2], T.accent[3], 0.22, "OVERLAY")
                cv:SetScript("OnEnter", function(self)
                    local t = self.tile
                    local fn = t and t:GetScript("OnEnter")
                    if fn then pcall(fn, t) end
                end)
                cv:SetScript("OnLeave", function() GameTooltip:Hide() end)
                covers[i] = cv
            end
            cv.tile = tile
            local slot = tile.slot
            local l, b = tile:GetLeft(), tile:GetBottom()
            if slot and l and b and tile:IsVisible() and validSlot(slot) then
                local k = tile:GetEffectiveScale() / UIParent:GetEffectiveScale()
                cv:SetAttribute("type", "macro")
                cv:SetAttribute("macrotext", "/use " .. slot)
                cv:SetAttribute("target-slot", slot)
                cv:ClearAllPoints()
                cv:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", l * k, b * k)
                cv:SetSize(tile:GetWidth() * k, tile:GetHeight() * k)
                cv:Show()
            else
                cv:Hide()
            end
        end
    end
    C.HideGearCovers = hideCovers

    local aim = CreateFrame("Frame")
    for _, e in ipairs({ "CURRENT_SPELL_CAST_CHANGED", "CURSOR_CHANGED", "PLAYER_REGEN_ENABLED" }) do
        pcall(aim.RegisterEvent, aim, e)
    end
    local queued = false
    aim:SetScript("OnEvent", function()
        if queued then return end
        queued = true
        C_Timer.After(0, function()
            queued = false
            C.AimLook()
        end)
    end)
    -- ── the sheet and a spell that wants an item
    -- (0.1.831, see Bags.lua "A spell that wants an item": the sheet came
    -- up for Disenchant, which wants something out of the bags, and came
    -- up again at every change of the cursor after its X was pressed.
    -- Opened once for each time a spell starts waiting, and not at all for
    -- a spell that wants something out of the bags.)
    local aimSt = {}
    function C.AimLook()
        if not (SpellIsTargeting and SpellCanTargetItem) then return end
        local ok, want = pcall(function() return SpellIsTargeting() and SpellCanTargetItem() end)
        want = ok and want and true or false
        -- (Feed Pet, Disenchant...: the bags open, Bags.lua)
        local bags = want and ns.AimsAtBags and ns.AimsAtBags() ~= nil or false
        local open = ns.AimStep and ns.AimStep(aimSt, want, bags)
        if want and not bags then
            if open == "sheet" and not (win and win:IsShown() and C.tab == "gear") then pcall(C.Open, C, "gear") end
            -- After the window has laid its tiles out.
            C_Timer.After(0, function()
                if win and win:IsShown() and C.tab == "gear" then pcall(showCovers) end
            end)
        else
            pcall(hideCovers)
        end
    end
    -- ── end of the sheet and a spell that wants an item

    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "ADDON_LOADED", "PLAYER_EQUIPMENT_CHANGED", "UPDATE_INVENTORY_DURABILITY",
                         "ITEM_LOCK_CHANGED", "BAG_UPDATE_COOLDOWN", "PLAYER_LEVEL_UP", "UPDATE_FACTION",
                         "SKILL_LINES_CHANGED", "PLAYER_GUILD_UPDATE", "COMBAT_RATING_UPDATE",
                         "CHARACTER_POINTS_CHANGED", "PET_UI_UPDATE", "CURRENCY_DISPLAY_UPDATE",
                         "PLAYER_PVP_KILLS_CHANGED", "PLAYER_PVP_RANK_CHANGED", "TRADE_SKILL_LIST_UPDATE" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    for _, e in ipairs({ "UNIT_INVENTORY_CHANGED", "UNIT_STATS", "UNIT_AURA", "UNIT_ATTACK_POWER",
                         "UNIT_RANGED_ATTACK_POWER", "UNIT_DAMAGE", "UNIT_RANGEDDAMAGE", "UNIT_ATTACK_SPEED",
                         "UNIT_RESISTANCES", "UNIT_DEFENSE", "UNIT_MODEL_CHANGED", "UNIT_PET",
                         "UNIT_HAPPINESS", "UNIT_PET_EXPERIENCE", "UNIT_LEVEL", "UNIT_NAME_UPDATE" }) do
        pcall(ev.RegisterUnitEvent, ev, e, "player", "pet")
    end
    -- Coalesce bursts of events into one refresh.
    local dirty, model = false, false
    ev:SetScript("OnEvent", function(_, event)
        if event == "ADDON_LOADED" then attach(); return end
        if not win or not win:IsShown() then return end
        if event == "UNIT_PET" or event == "PET_UI_UPDATE" then
            layoutTabs()
            if C.tab == "pet" and not tabAvailable("pet") then C:SetTab("gear") end
        end
        dirty = true
        if event == "UNIT_MODEL_CHANGED" or event == "PLAYER_EQUIPMENT_CHANGED" then model = true end
    end)
    -- (0.1.802) The figures a fight hides are kept from the last reading
    -- before it (HELD): so one reading is taken as a fight starts, as it
    -- ends and on entering the world, sheet open or not. A reading made
    -- once the numbers are hidden keeps nothing, so it can do no harm.
    -- An open sheet is drawn again, for the dim figures to light up.
    local keep = CreateFrame("Frame")
    for _, e in ipairs({ "PLAYER_REGEN_DISABLED", "PLAYER_REGEN_ENABLED", "PLAYER_ENTERING_WORLD" }) do
        pcall(keep.RegisterEvent, keep, e)
    end
    keep:SetScript("OnEvent", function()
        pcall(statsData, "player")
        pcall(C.KeepAttrs)
        if win and win:IsShown() then dirty = true end
    end)
    local acc = 0
    ev:SetScript("OnUpdate", function(_, dt)
        if not dirty then return end
        acc = acc + dt
        if acc < 0.15 then return end
        acc, dirty = 0, false
        if model and win.model then win.model:SetUnit("player"); win.model:SetFacing(win.model.facing) end
        model = false
        C:Refresh()
    end)
    attach()
end

-- /men char : open Meniscus's character window.
-- /men blizzchar : open Blizzard's character screen instead (this once).
ns.commands.char = function() if C.db then C:Toggle("gear") end end
ns.commands.blizzchar = function()
    C.bypass = true
    if ToggleCharacter then ToggleCharacter("PaperDollFrame") else ShowUIPanel(CharacterFrame) end
end

-- /men roster old | new : the Roster tab as the list it was, or as the
-- reworked view (0.1.811).
ns.commands.roster = function(rest)
    local how = type(rest) == "string" and rest:match("^%s*(%a+)") or ""
    if how == "old" then C.db.rosterOld = true elseif how == "new" then C.db.rosterOld = nil end
    ns:Print("Roster tab: " .. (C.db.rosterOld and "the list as it was (/men roster new changes back)."
        or "the reworked view (/men roster old brings the list back)."))
    if MinimalUIDB and MinimalUIDB.rosterview then ns:Print("  the view failed: " .. tostring(MinimalUIDB.rosterview)) end
    C:Refresh()
end

-- /men charprobe : record what this client offers for names and skills into
-- MinimalUIDB.charprobe (/reload afterwards to save it).
ns.commands.charprobe = function()
    local out = {}
    local function add(...)
        local t = {}
        for i = 1, select("#", ...) do t[i] = tostring((select(i, ...))) end
        table.insert(out, table.concat(t, " | "))
    end
    add("UnitName", UnitName("player"))
    add("GetUnitName(true)", call(GetUnitName, "player", true))
    add("UnitFullName", call(UnitFullName, "player"))
    add("UnitPVPName", call(UnitPVPName, "player"))
    add("GetRealmName", call(GetRealmName), call(GetNormalizedRealmName))
    local i = 1
    while _G["CharacterFrameTab" .. i] do
        local bt = _G["CharacterFrameTab" .. i]
        local fs = bt.Text or _G[bt:GetName() .. "Text"]
        add("tab", i, fs and fs:GetText(), bt:IsShown())
        i = i + 1
    end
    for _, n in ipairs({ "SkillFrame", "SkillFrameScrollFrame", "SkillListScrollFrame", "SkillDetailScrollFrame" }) do
        add("frame", n, _G[n] ~= nil)
    end
    local g = {}
    for k, v in pairs(_G) do
        if type(k) == "string" and k:lower():find("skill") and type(v) == "function" then table.insert(g, k) end
    end
    table.sort(g)
    add("skill functions", table.concat(g, ", "))
    for k, v in pairs(_G) do
        if type(k) == "string" and k:match("^C_") and type(v) == "table" then
            local fns = {}
            for fk in pairs(v) do
                if type(fk) == "string" and (fk:lower():find("skill") or k:lower():find("skill")) then
                    table.insert(fns, fk)
                end
            end
            if #fns > 0 then table.sort(fns); add(k, table.concat(fns, ", ")) end
        end
    end
    MinimalUIDB.charprobe = out
    ns:Print("Recorded " .. #out .. " lines. /reload to save them.")
end