local _, ns = ...
local CreateFrame = ns.CreateFrame
local T = ns.Theme

-- Merchant: Meniscus's vendor window (shared header: the vendor's 3D head,
-- name, zone; Sell junk and Repair pills in the band). Buy / Buy back tabs,
-- items as cards in a 2-column grid with price (red when you can't afford
-- it; in coin, in a currency or in things: "Paid for with something other
-- than coin" below), stack and stock. Click or right-click buys one lot (as listed, e.g.
-- 200 arrows); shift-click picks a
-- quantity; ctrl/shift-click with chat open links. Drop an item from your
-- bags onto the window to sell it (right-clicking it in the bags also sells).
-- Blizzard's merchant frame stays open but invisible (closing it would end
-- the visit).

local M = ns:NewModule("Merchant", { enabled = true })

local MEDIA = "Interface/AddOns/Meniscus/Media/"
local W = 560
local COLS, ROWS = 2, 6
local PER = COLS * ROWS
local CARD_W, CARD_H = (W - 36 - 8) / 2, 46
local TABS_Y = (ns.SHELL_H or 92) + 12
local GRID_TOP = TABS_Y + 36
local H = GRID_TOP + ROWS * (CARD_H + 6) + 48
local FILL = { 0.06, 0.06, 0.07, 0.98 }
local CARD = { 0.10, 0.10, 0.115, 1 }
local PILL_OFF = { 0.15, 0.15, 0.17, 1 }
local PILL_HOVER = { 0.21, 0.21, 0.24, 1 }
local PILL_ON = { 0.86, 0.86, 0.89, 1 }
local TEXT_DARK = { 0.08, 0.08, 0.09, 1 }
local RED = { 0.95, 0.42, 0.40, 1 }

local call = ns.Call
local function secret(v) return issecretvalue and issecretvalue(v) end
local function num(v) return type(v) == "number" and not secret(v) end

local function text(parent, size, bold, color)
    local fs = parent:CreateFontString(nil, "OVERLAY")
    ns:SetFont(fs, size, "", bold)
    fs:SetTextColor(unpack(color or T.text))
    return fs
end

local PILL_OPTS = { h = 22, pad = 24, minW = 50 }
local function pill(parent, label, onClick)
    return ns.Pill(parent, label, onClick, PILL_OPTS)
end

local function money(c, red)
    if not num(c) then return "" end
    local g, s, cp = math.floor(c / 10000), math.floor(c / 100) % 100, c % 100
    local parts = {}
    local col = red and "|cfff26b66" or "|cffeeeef2"
    if g > 0 then table.insert(parts, col .. g .. "|r|TInterface/AddOns/Meniscus/Media/circle.tga:9:9:2:0:32:32:0:32:0:32:230:194:90|t") end
    if s > 0 then table.insert(parts, col .. s .. "|r|TInterface/AddOns/Meniscus/Media/circle.tga:9:9:2:0:32:32:0:32:0:32:184:188:198|t") end
    if cp > 0 or #parts == 0 then table.insert(parts, col .. cp .. "|r|TInterface/AddOns/Meniscus/Media/circle.tga:9:9:2:0:32:32:0:32:0:32:201:138:82|t") end
    return table.concat(parts, " ")
end

-- ── Data ──────────────────────────────────────────────────────────────────
local function merchantItem(i)
    local MF = C_MerchantFrame
    if MF and MF.GetItemInfo then
        local info = call(MF.GetItemInfo, i)
        if type(info) == "table" and info.name then
            return info.name, info.texture, info.price, info.stackCount, info.numAvailable, info.isUsable,
                info.hasExtendedCost
        end
    end
    local name, tex, price, qty, avail, _, usable, ext = call(_G.GetMerchantItemInfo, i)
    return name, tex, price, qty, avail, usable, ext
end

-- How many things there are to buy back, by whichever way this client has.
local function buybackCount()
    local n = call(_G.GetNumBuybackItems)
    if not num(n) then
        local MF = C_MerchantFrame
        n = MF and MF.GetNumBuybackItems and call(MF.GetNumBuybackItems)
    end
    return num(n) and n or 0
end
local function buybackItem(i)
    local name, tex, price, qty, avail, usable = call(_G.GetBuybackItemInfo, i)
    if name == nil then
        local MF = C_MerchantFrame
        local info = MF and MF.GetBuybackItemInfo and call(MF.GetBuybackItemInfo, i)
        if type(info) == "table" then
            return info.name, info.texture, info.price, info.stackCount, info.numAvailable, info.isUsable
        end
    end
    return name, tex, price, qty, avail, usable
end

-- ── Paid for with something other than coin (0.1.908) ─────────────────────
-- Reported with two pictures: a vendor whose every ware costs 45 of a
-- currency (Merchant's Favor, 55 held), the window's foot saying only
-- "YOUR MONEY" in silver and copper. A card did show "45" and the
-- currency's picture; nothing said how much of it you hold, a price you
-- could not pay looked like one you could, and a click spent it with no
-- question (the game's own window asks first, and restock went by the coin
-- price alone, which is nothing for such a ware).
-- READ in the game's merchant frame (Blizzard_UIPanels_Game/Mainline/
-- MerchantFrame.lua; this game loads the Mainline files): a line's other
-- costs are GetMerchantItemCostItem(line, 1..3) -> picture, amount, link,
-- currency name (the name only for a currency; an item has a link and no
-- name); what the vendor takes at all: C_MerchantFrame.
-- GetMerchantCurrencies() -> currency numbers; how much you hold:
-- C_CurrencyInfo.GetCurrencyInfo(number).quantity, and for an item
-- C_Item.GetItemCount(link, false, false, true); the game's window says
-- so again at CURRENCY_DISPLAY_UPDATE and BAG_UPDATE; a ware with another
-- cost is bought only after a question (MerchantFrame_
-- ConfirmExtendedItemCost; the cost of n is the amount times n over the
-- lot's size).
local PAY = { MAX = 3, SHOWN = 3, SCAN = 200, ROOM = 170, DIALOG = "MENISCUS_BUY_OTHER" }
M.Pay = PAY
ns.MerchantPay = PAY
local function words(v) return type(v) == "string" and not secret(v) and v ~= "" end

-- What a cost is, from its link: "c" and the currency's number, "i" and
-- the item's.
function PAY.Kind(link)
    if not words(link) then return nil end
    local id = tonumber(link:match("currency:(%d+)"))
    if id then return "c", id end
    id = tonumber(link:match("item:(%d+)"))
    if id then return "i", id end
end
-- A currency: its name, picture and how much you hold (nil where the game
-- does not say).
function PAY.Currency(id)
    local CI = C_CurrencyInfo
    local info = CI and CI.GetCurrencyInfo and call(CI.GetCurrencyInfo, id)
    if type(info) ~= "table" then return nil end
    return words(info.name) and info.name or nil, info.iconFileID, num(info.quantity) and info.quantity or nil
end
-- How much of it you hold; nil when that can't be known.
function PAY.Have(kind, id, link)
    if kind == "c" then
        local _, _, q = PAY.Currency(id)
        return q
    elseif kind == "i" then
        local q = C_Item and C_Item.GetItemCount and call(C_Item.GetItemCount, link or id, false, false, true)
        return num(q) and q or nil
    end
end
-- The currencies this vendor takes, by the game's own list.
function PAY.Taken()
    local MF = C_MerchantFrame
    local list = MF and MF.GetMerchantCurrencies and call(MF.GetMerchantCurrencies)
    return type(list) == "table" and list or nil
end
-- A currency's number by its name, among those the vendor takes (for a
-- cost the game names and gives no link for).
function PAY.ByName(name)
    if not words(name) then return nil end
    for _, id in ipairs(PAY.Taken() or {}) do
        if num(id) and PAY.Currency(id) == name then return id end
    end
end
-- The parts of line i's price that are not coin: { tex, n, link, name,
-- kind, id, have }. bare: without asking how much you hold.
function PAY.Parts(i, bare)
    local out = {}
    if not _G.GetMerchantItemCostItem then return out end
    for j = 1, PAY.MAX do
        local tex, n, link, name = call(_G.GetMerchantItemCostItem, i, j)
        if tex and not secret(tex) and num(n) and n > 0 then
            local kind, id = PAY.Kind(link)
            if not kind then
                id = PAY.ByName(name)
                kind = id and "c" or nil
            end
            out[#out + 1] = { tex = tex, n = n, link = words(link) and link or nil, name = words(name) and name or nil,
                kind = kind, id = id, have = (not bare) and PAY.Have(kind, id, link) or nil }
        end
    end
    return out
end
-- Whether a part can't be paid: yes, no, or nil when what you hold is not
-- known.
function PAY.Short(p, times)
    if not num(p.have) then return nil end
    return p.have < p.n * (times or 1)
end
-- A card's words for those parts: the amount (red when you hold less; red
-- too where what you hold is not known and the game says the line can't be
-- afforded though the coin is there) and the picture.
function PAY.Text(parts, unaffordable)
    local bits = {}
    for _, p in ipairs(parts) do
        local short = PAY.Short(p)
        if short == nil then short = unaffordable == true end
        bits[#bits + 1] = (short and "|cfff26b66" or "|cffeeeef2") .. p.n .. "|r |T" .. p.tex .. ":14:14:0:0|t"
    end
    return table.concat(bits, "  ")
end
-- Everything this vendor takes that is not coin, each once, in the order
-- met: the game's list of currencies first, then what the lines ask for
-- (an item as a price is in no list).
function PAY.Purse()
    local list, seen = {}, {}
    local function add(kind, id, tex, name, link)
        local key = kind .. id
        if seen[key] then return end
        seen[key] = true
        local e = { kind = kind, id = id, tex = tex, name = name, link = link }
        if kind == "c" then
            local n, icon, q = PAY.Currency(id)
            e.name, e.tex, e.have = n or name, icon or tex, q
        else
            e.have = PAY.Have(kind, id, link)
            e.name = name or (link and link:match("%[(.-)%]")) or nil
        end
        if e.tex then list[#list + 1] = e end
    end
    for _, id in ipairs(PAY.Taken() or {}) do
        if num(id) then add("c", id) end
    end
    local n = call(_G.GetMerchantNumItems)
    for i = 1, math.min(num(n) and n or 0, PAY.SCAN) do
        for _, p in ipairs(PAY.Parts(i, true)) do
            if p.kind then add(p.kind, p.id, p.tex, p.name, p.link) end
        end
    end
    return list
end
-- How wide words come out; by the letters where the game says nothing.
function PAY.Wide(fs, str, pics)
    local w = fs.GetStringWidth and call(fs.GetStringWidth, fs)
    if num(w) and w > 0 then return w end
    return #str * 6.2 + (pics or 0) * 16
end
-- The foot's right end: what you hold of each. One kind: its name before
-- it, as "YOUR MONEY" stands before the coin. Laid from the right edge
-- leftward; what would run into the page buttons is left out.
function PAY.Foot(w, list)
    w.purse = w.purse or {}
    local shown, used, prev = 0, 0, nil
    for k = 1, math.max(#list, #w.purse) do
        local e, chip = list[k], w.purse[k]
        if e and shown < PAY.SHOWN then
            if not chip then
                chip = CreateFrame("Button", nil, w)
                chip:SetHeight(18)
                chip.text = text(chip, 12, true)
                chip.text:SetPoint("RIGHT", chip, "RIGHT", 0, 0)
                chip:SetScript("OnEnter", function(self)
                    local it = self.entry
                    if not it then return end
                    ns.TipAnchor(self)
                    local ok = false
                    if it.kind == "c" and GameTooltip.SetCurrencyByID then
                        ok = pcall(GameTooltip.SetCurrencyByID, GameTooltip, it.id)
                    elseif it.kind == "i" then
                        ok = pcall(GameTooltip.SetHyperlink, GameTooltip, it.link or ("item:" .. it.id))
                    end
                    if not ok then GameTooltip:SetText(it.name or "") end
                    GameTooltip:Show()
                end)
                chip:SetScript("OnLeave", function() GameTooltip:Hide() end)
                w.purse[k] = chip
            end
            local str = (num(e.have) and e.have or "?") .. " |T" .. e.tex .. ":14:14:0:0|t"
            chip.text:SetText(str)
            local wide = PAY.Wide(chip.text, tostring(num(e.have) and e.have or "?") .. " ", 1)
            if used + wide + (shown > 0 and 14 or 0) > PAY.ROOM then
                chip:Hide()
            else
                chip.entry = e
                chip:SetWidth(wide)
                chip:ClearAllPoints()
                if prev then chip:SetPoint("RIGHT", prev, "LEFT", -14, 0)
                else chip:SetPoint("BOTTOMRIGHT", w, "BOTTOMRIGHT", -20, 16) end
                chip:Show()
                used, shown, prev = used + wide + (shown > 0 and 14 or 0), shown + 1, chip
            end
        elseif chip then
            chip.entry = nil
            chip:Hide()
        end
    end
    if not w.purseLbl then
        w.purseLbl = text(w, 10, false, T.textDim)
    end
    local one = (#list == 1 and shown == 1) and list[1].name or nil
    local cap = one and one:upper() or nil
    if cap and used + 10 + #cap * 6.2 <= PAY.ROOM then
        w.purseLbl:ClearAllPoints()
        w.purseLbl:SetPoint("RIGHT", prev, "LEFT", -10, 0)
        w.purseLbl:SetText(cap)
        w.purseLbl:Show()
    else
        w.purseLbl:Hide()
    end
    return shown
end
-- The number of the thing on line i (to know, when a question is answered,
-- that the line is still the same thing).
function PAY.LineID(i)
    local id = _G.GetMerchantItemID and call(_G.GetMerchantItemID, i)
    if num(id) then return id end
    local link = _G.GetMerchantItemLink and call(_G.GetMerchantItemLink, i)
    return words(link) and tonumber(link:match("item:(%d+)")) or nil
end
function PAY.Send(i, n)
    if num(n) then call(_G.BuyMerchantItem, i, n) else call(_G.BuyMerchantItem, i) end
end
-- The question's words: "Buy <thing> for 45 <picture> Merchant's Favor?"
function PAY.Ask(what, parts, times, price)
    local bits = {}
    for _, p in ipairs(parts) do
        local n = p.n * times
        if n ~= math.floor(n) then n = math.ceil(n) end
        bits[#bits + 1] = n .. " |T" .. p.tex .. ":14:14:0:0|t " .. (p.name or p.link or "")
    end
    if num(price) and price > 0 then bits[#bits + 1] = money(price * times) end
    return "Buy " .. what .. " for " .. table.concat(bits, " and ") .. "?"
end
-- Buying line i (n of it, or one lot as listed). Paid in coin alone: as
-- ever. With another cost: asked first, as the game's own window does;
-- where you hold too little it is sent as it is and the game says what is
-- missing.
function PAY.Buy(i, n)
    local name, _, price, lot, _, _, ext = merchantItem(i)
    local parts = ext and PAY.Parts(i) or nil
    if not (parts and #parts > 0) then return PAY.Send(i, n), "sent" end
    local times = 1
    if num(n) and num(lot) and lot > 0 then times = n / lot end
    for _, p in ipairs(parts) do
        if PAY.Short(p, times) then return PAY.Send(i, n), "short" end
    end
    if not (StaticPopup_Show and StaticPopupDialogs and StaticPopupDialogs[PAY.DIALOG]) then
        return PAY.Send(i, n), "sent"
    end
    local link = _G.GetMerchantItemLink and call(_G.GetMerchantItemLink, i)
    local what = (words(link) and link) or (words(name) and name) or "this"
    if num(n) and n > 1 then what = n .. " x " .. what
    elseif not num(n) and num(lot) and lot > 1 then what = lot .. " x " .. what end
    StaticPopup_Show(PAY.DIALOG, PAY.Ask(what, parts, times, price), nil, { i = i, n = n, id = PAY.LineID(i) })
    return nil, "asked"
end
if StaticPopupDialogs then
    StaticPopupDialogs[PAY.DIALOG] = {
        text = "%s", button1 = YES or "Yes", button2 = NO or "No",
        OnAccept = function(_, data)
            if type(data) ~= "table" then return end
            -- (the list can change while the question stands: a filter, a restock)
            if data.id ~= PAY.LineID(data.i) then
                return ns:Print("That is no longer for sale on that line: nothing was bought.")
            end
            PAY.Send(data.i, data.n)
        end,
        timeout = 0, whileDead = false, hideOnEscape = true, preferredIndex = 3,
    }
end

local function qualityOf(link)
    if not link or secret(link) then return nil end
    return call(C_Item and C_Item.GetItemQualityByID, link)
end

-- Things a quest of yours asks for: an unfinished objective that names the
-- item ("Toxic Skullcap: 0/1"). Collected once per refresh; questFor(name)
-- answers with the quest's title.
local wanted = {}
local function collectWanted()
    for i = #wanted, 1, -1 do wanted[i] = nil end
    local QL = C_QuestLog
    if not (QL and QL.GetNumQuestLogEntries and QL.GetInfo and QL.GetQuestObjectives) then return end
    local n = call(QL.GetNumQuestLogEntries)
    if not num(n) then return end
    for i = 1, n do
        local info = call(QL.GetInfo, i)
        if type(info) == "table" and not info.isHeader and num(info.questID) then
            local objs = call(QL.GetQuestObjectives, info.questID)
            if type(objs) == "table" then
                for _, o in ipairs(objs) do
                    if type(o) == "table" and not o.finished and type(o.text) == "string" and not secret(o.text) then
                        wanted[#wanted + 1] = o.text
                        wanted[#wanted + 1] = info.title or "a quest"
                    end
                end
            end
        end
    end
end
local function questFor(name)
    if type(name) ~= "string" or secret(name) or name == "" then return nil end
    for i = 1, #wanted, 2 do
        if wanted[i]:find(name, 1, true) then return wanted[i + 1] end
    end
end

-- ── Window ────────────────────────────────────────────────────────────────
local win, cards, tabBtns = nil, {}, {}
local closing = false

local function newCard(i)
    local c = CreateFrame("Button", nil, win)
    c:SetSize(CARD_W, CARD_H)
    c:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    c.ring = ns.RoundedRect(c, -8, 0, 10, T.border[1], T.border[2], T.border[3], 1)
    c.fill = ns.RoundedRect(c, -7, 1, 9, unpack(CARD))
    local box = CreateFrame("Frame", nil, c)
    box:SetSize(36, 36)
    box:SetPoint("LEFT", 5, 0)
    c.boxRing = ns.RoundedRect(box, -8, 0, 7, T.border[1], T.border[2], T.border[3], 1)
    local mask = box:CreateMaskTexture()
    mask:SetTexture(MEDIA .. "rounded.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
    mask:SetPoint("TOPLEFT", 2, -2); mask:SetPoint("BOTTOMRIGHT", -2, 2)
    c.icon = box:CreateTexture(nil, "ARTWORK")
    c.icon:SetAllPoints(mask)
    c.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    c.icon:AddMaskTexture(mask)
    c.count = box:CreateFontString(nil, "OVERLAY")
    ns:SetFont(c.count, 10, "OUTLINE", true)
    c.count:SetPoint("BOTTOMRIGHT", -2, 2)
    c.name = text(c, 12)
    c.name:SetPoint("TOPLEFT", box, "TOPRIGHT", 8, -2)
    c.name:SetPoint("RIGHT", c, "RIGHT", -8, 0)
    c.name:SetJustifyH("LEFT")
    c.name:SetWordWrap(false)
    c.price = text(c, 11, true)
    c.price:SetPoint("BOTTOMLEFT", box, "BOTTOMRIGHT", 8, 2)
    c.stock = text(c, 10, false, T.textDim)
    c.stock:SetPoint("BOTTOMRIGHT", c, "BOTTOMRIGHT", -10, 7)
    -- A quest wants this: the bags' gold "!" badge on the picture's corner
    -- (and a gold ring round the card).
    local bang = CreateFrame("Frame", nil, c)
    bang:SetSize(16, 16)
    bang:SetPoint("CENTER", box, "TOPLEFT", 3, -3)
    bang:SetFrameLevel(box:GetFrameLevel() + 3)
    local bRim = bang:CreateTexture(nil, "OVERLAY", nil, 0)
    bRim:SetTexture(MEDIA .. "circle.tga")
    bRim:SetVertexColor(0.04, 0.04, 0.05, 1)
    bRim:SetAllPoints()
    local bDisc = bang:CreateTexture(nil, "OVERLAY", nil, 1)
    bDisc:SetTexture(MEDIA .. "circle.tga")
    bDisc:SetVertexColor(1.0, 0.80, 0.20, 1)
    bDisc:SetPoint("TOPLEFT", 1.5, -1.5)
    bDisc:SetPoint("BOTTOMRIGHT", -1.5, 1.5)
    local bMark = bang:CreateTexture(nil, "OVERLAY", nil, 2)
    bMark:SetTexture(MEDIA .. "micro_quest.tga")
    bMark:SetVertexColor(0.10, 0.07, 0.02, 1)
    bMark:SetAllPoints()
    bang:Hide()
    c.bang = bang
    c:SetScript("OnEnter", function(self)
        self.ring(unpack(T.accent)); self.fill(0.13, 0.13, 0.15, 1)
        ns.TipAnchor(self)
        if M.tab == "buyback" then pcall(GameTooltip.SetBuybackItem, GameTooltip, self.index)
        else pcall(GameTooltip.SetMerchantItem, GameTooltip, self.index) end
        GameTooltip:Show()
        if M.tab ~= "buyback" and _G.GetMerchantItemLink then
            pcall(ns.AddCompare, GameTooltip, call(_G.GetMerchantItemLink, self.index))
        end
        if self.quest then
            GameTooltip:AddLine("Needed for: " .. self.quest, 1.0, 0.80, 0.20, true)
            GameTooltip:Show()
        end
        if M.tab ~= "buyback" and ns.Restock and (not ns.Restock.Coin or ns.Restock.Coin(self.index)) then
            local keep = ns.Restock.Get(ns.Restock.MerchantID(self.index))
            GameTooltip:AddLine(keep and ("Restock: keeping " .. keep .. " in your bags (Alt-click to change)")
                or "Alt-click: keep a set amount of this in your bags", 0.6, 0.6, 0.65)
            GameTooltip:Show()
        end
        -- The coin "buy" pointer, as the game's own vendor window shows it
        -- (its functions pick the right one: buy, or greyed when unaffordable).
        if not CursorHasItem() then
            local show = (M.tab == "buyback") and _G.ShowBuybackSellCursor or _G.ShowMerchantSellCursor
            if not (show and pcall(show, self.index)) then pcall(SetCursor, "BUY_CURSOR") end
        end
    end)
    c:SetScript("OnLeave", function(self)
        self.ring(self.rr or T.border[1], self.rg or T.border[2], self.rb or T.border[3], 1)
        self.fill(unpack(CARD))
        GameTooltip:Hide()
        if ResetCursor then ResetCursor() end
    end)
    c.SplitStack = function(self, n) if n and n > 0 then PAY.Buy(self.index, n) end end
    c:SetScript("OnClick", function(self, button)
        if CursorHasItem() then call(_G.PickupMerchantItem, 0); return end -- sell what's on the cursor
        local i = self.index
        if M.tab == "buyback" then call(_G.BuybackItem, i); return end
        if IsAltKeyDown() and ns.Restock then ns.Restock.Ask(i); return end
        if IsModifiedClick() then
            local link = call(_G.GetMerchantItemLink, i)
            if link and HandleModifiedItemClick and HandleModifiedItemClick(link) then return end
            if IsShiftKeyDown() then
                local maxStack = call(_G.GetMerchantItemMaxStack, i) or 1
                if num(maxStack) and maxStack > 1 then
                    if StackSplitFrame and StackSplitFrame.OpenStackSplitFrame then
                        StackSplitFrame:OpenStackSplitFrame(maxStack, self, "BOTTOMLEFT", "TOPLEFT")
                    elseif OpenStackSplitFrame then
                        OpenStackSplitFrame(maxStack, self, "BOTTOMLEFT", "TOPLEFT")
                    end
                    return
                end
            end
        end
        -- No quantity: buys one lot as listed (e.g. arrows come 200 at a
        -- time). Passing 1 bought a single arrow for the lot's display.
        -- (what costs something other than coin is asked about first)
        PAY.Buy(i)
    end)
    c:SetScript("OnReceiveDrag", function() if CursorHasItem() then call(_G.PickupMerchantItem, 0) end end)
    local col, row = (i - 1) % COLS, math.floor((i - 1) / COLS)
    c:SetPoint("TOPLEFT", win, "TOPLEFT", 18 + col * (CARD_W + 8), -(GRID_TOP + row * (CARD_H + 6)))
    return c
end

function M:Refresh()
    if not win or not win:IsShown() then return end
    for _, b in ipairs(tabBtns) do b.on = (b.key == self.tab); b:Repaint() end
    local myMoney = GetMoney()
    local total = self.tab == "buyback" and buybackCount() or (call(_G.GetMerchantNumItems) or 0)
    if self.tab == "buyback" and MinimalUIDB then
        MinimalUIDB.buybackdiag = date("%H:%M:%S") .. " count " .. tostring(total) .. " (global fn "
            .. tostring(_G.GetNumBuybackItems ~= nil) .. ", C_MerchantFrame fn "
            .. tostring(C_MerchantFrame and C_MerchantFrame.GetNumBuybackItems ~= nil) .. ") first: "
            .. tostring((buybackItem(1)))
    end
    local pages = math.max(1, math.ceil(total / PER))
    self.page = math.max(1, math.min(self.page or 1, pages))
    pcall(collectWanted)
    for slot = 1, PER do
        local c = cards[slot]
        local i = (self.page - 1) * PER + slot
        if i > total then
            c:Hide()
        else
            local name, tex, price, qty, avail, usable, ext, link
            if self.tab == "buyback" then
                name, tex, price, qty, avail, usable = buybackItem(i)
                link = call(_G.GetBuybackItemLink, i)
            else
                name, tex, price, qty, avail, usable, ext = merchantItem(i)
                link = call(_G.GetMerchantItemLink, i)
            end
            c.index = i
            c.icon:SetTexture(tex)
            c.icon:SetDesaturated(usable == false)
            c.icon:SetVertexColor(1, usable == false and 0.5 or 1, usable == false and 0.5 or 1)
            c.count:SetText(num(qty) and qty > 1 and qty or "")
            local q = qualityOf(link)
            local col = num(q) and q >= 2 and ITEM_QUALITY_COLORS and ITEM_QUALITY_COLORS[q]
            c.name:SetText(name or "")
            if col then c.name:SetTextColor(col.r, col.g, col.b) else c.name:SetTextColor(unpack(T.text)) end
            c.rr, c.rg, c.rb = col and col.r * 0.6 or T.border[1], col and col.g * 0.6 or T.border[2],
                col and col.b * 0.6 or T.border[3]
            c.quest = self.tab ~= "buyback" and questFor(name) or nil
            c.bang:SetShown(c.quest ~= nil)
            if c.quest then c.rr, c.rg, c.rb = 1.0, 0.80, 0.20 end
            c.ring(c.rr, c.rg, c.rb, 1)
            if c.quest then c.boxRing(1.0, 0.80, 0.20, 1)
            else c.boxRing(col and col.r or T.border[1], col and col.g or T.border[2], col and col.b or T.border[3], 1) end
            local priceText = ""
            if num(price) and price > 0 then priceText = money(price, num(myMoney) and price > myMoney) end
            if ext then
                -- (red where you hold too little; where what you hold can't
                -- be known, by the game's own word on the whole line)
                local coinOK = not (num(price) and num(myMoney) and price > myMoney)
                local no = coinOK and _G.CanAffordMerchantItem and call(_G.CanAffordMerchantItem, i) == false
                local ct = PAY.Text(PAY.Parts(i), no)
                priceText = (priceText ~= "" and (priceText .. "  ") or "") .. ct
            end
            c.price:SetText(priceText)
            c.stock:SetText(num(avail) and avail >= 0 and (avail .. " left") or "")
            c:Show()
        end
    end
    win.pageText:SetText(pages > 1 and string.format("%d / %d", self.page, pages) or "")
    win.prev:SetShown(pages > 1); win.next:SetShown(pages > 1)
    win.empty:SetShown(total == 0)
    win.empty:SetText(self.tab == "buyback" and "Nothing to buy back." or "Nothing for sale.")

    -- Header: vendor, zone, money; Repair and Sell junk pills.
    local sh = win.shell
    local name = UnitExists("npc") and UnitName("npc") or (MERCHANT or "Merchant")
    sh:SetTitle(name)
    local zone = GetSubZoneText and GetSubZoneText()
    if not zone or zone == "" then zone = GetZoneText and GetZoneText() end
    sh:SetSubtitle(zone or "")
    win.money:SetText(money(myMoney))
    -- What you hold of whatever else this vendor takes: the foot's right end.
    local okP, purse = pcall(PAY.Purse)
    pcall(PAY.Foot, win, (okP and type(purse) == "table") and purse or {})
    local canRepair = call(_G.CanMerchantRepair)
    local cost, need = call(_G.GetRepairAllCost)
    if canRepair and need and num(cost) and cost > 0 then
        win.repair:SetLabel("Repair  " .. money(cost, num(myMoney) and cost > myMoney))
        win.repair:SetEnabled(num(myMoney) and cost <= myMoney)
        win.repair:Show()
    else
        win.repair:Hide()
    end
    local MF = C_MerchantFrame
    local junk = MF and MF.GetNumJunkItems and call(MF.GetNumJunkItems)
    if num(junk) and junk > 0 and MF.SellAllJunkItems then
        win.junk:SetLabel(string.format("Sell junk (%d)", junk))
        win.junk:Show()
    else
        win.junk:Hide()
    end
    win.junk:ClearAllPoints()
    if win.repair:IsShown() then win.junk:SetPoint("RIGHT", win.repair, "LEFT", -6, 0)
    else win.junk:SetPoint("BOTTOMRIGHT", sh.band, "BOTTOMRIGHT", -14, 14) end
    -- Restock: only while this vendor sells something you are short of.
    local short = ns.Restock and ns.Restock.Pending() or 0
    win.restock:SetShown(short > 0)
    if short > 0 then
        win.restock:SetLabel(string.format("Restock (%d)", short))
        win.restock:ClearAllPoints()
        local left = (win.junk:IsShown() and win.junk) or (win.repair:IsShown() and win.repair) or nil
        if left then win.restock:SetPoint("RIGHT", left, "LEFT", -6, 0)
        else win.restock:SetPoint("BOTTOMRIGHT", sh.band, "BOTTOMRIGHT", -14, 14) end
    end
end

local function build()
    win = CreateFrame("Frame", "MinimalUIMerchant", UIParent)
    win:SetSize(W, H)
    win:SetFrameStrata("HIGH")
    win:SetToplevel(true)
    win:SetClampedToScreen(true)
    win:EnableMouse(true)
    win:SetMovable(true)
    win:RegisterForDrag("LeftButton")
    win:SetScript("OnDragStart", win.StartMoving)
    win:SetScript("OnDragStop", function(self)
        self:StopMovingOrSizing()
        local p, _, rp, x, y = self:GetPoint(1)
        M.db.pos = { p, rp, x, y }
    end)
    local pos = M.db.pos
    if pos then win:SetPoint(pos[1], UIParent, pos[2], pos[3], pos[4])
    else win:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 40, -140) end
    win:Hide()
    table.insert(UISpecialFrames, "MinimalUIMerchant")
    ns.RoundedRect(win, -8, 0, 14, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(win, -7, 1, 13, unpack(FILL))
    -- Dropping an item from the bags anywhere on the window sells it.
    win:SetScript("OnReceiveDrag", function() if CursorHasItem() then call(_G.PickupMerchantItem, 0) end end)
    win:SetScript("OnMouseUp", function() if CursorHasItem() then call(_G.PickupMerchantItem, 0) end end)

    win.shell = ns:CreateShell(win)
    win.shell:SetRing({ 0.95, 0.80, 0.35 })
    win.repair = pill(win, "Repair", function() call(_G.RepairAllItems); C_Timer.After(0.2, function() M:Refresh() end) end)
    win.repair:SetPoint("BOTTOMRIGHT", win.shell.band, "BOTTOMRIGHT", -14, 14)
    win.junk = pill(win, "Sell junk", function()
        local MF = C_MerchantFrame
        if not (MF and MF.SellAllJunkItems) then return end
        -- Say what it came to: the difference in your money a moment later.
        local before = call(_G.GetMoney)
        local function report()
            C_Timer.After(1.2, function()
                local after = call(_G.GetMoney)
                if num(before) and num(after) and after > before then
                    ns:Print("Sold junk for " .. money(after - before) .. ".")
                end
                M:Refresh()
            end)
        end
        -- One at a time, as if you had dropped each on the merchant: the
        -- game's own "sell all junk" sells them where they can't be bought
        -- back, and nothing it sold showed on the Buy back page. (Only the
        -- last twelve things sold can be bought back, however they went.)
        -- Whatever is left after that (or all of it, if this client won't
        -- sell this way) goes by the game's own call.
        local CC = C_Container
        local list = {}
        if CC and CC.GetContainerNumSlots and CC.GetContainerItemInfo and CC.PickupContainerItem and _G.PickupMerchantItem then
            for bag = 0, (_G.NUM_BAG_SLOTS or 4) do
                local n = call(CC.GetContainerNumSlots, bag)
                for slot = 1, (num(n) and n or 0) do
                    local info = call(CC.GetContainerItemInfo, bag, slot)
                    if type(info) == "table" and info.quality == 0 and not info.hasNoValue and not info.isLocked then
                        list[#list + 1] = bag * 1000 + slot
                    end
                end
            end
        end
        if #list == 0 or CursorHasItem() then
            pcall(MF.SellAllJunkItems)
            return report()
        end
        local at = 0
        C_Timer.NewTicker(0.08, function(self)
            at = at + 1
            local key = list[at]
            local ok = key and win:IsShown() and not CursorHasItem()
            if ok then
                call(CC.PickupContainerItem, math.floor(key / 1000), key % 1000)
                if CursorHasItem() then call(_G.PickupMerchantItem, 0) end
                if CursorHasItem() then ClearCursor(); ok = false end -- (refused: the rest by the game's call)
            end
            if not ok or at >= #list then
                self:Cancel()
                C_Timer.After(0.4, function()
                    local left = MF.GetNumJunkItems and call(MF.GetNumJunkItems)
                    if win:IsShown() and num(left) and left > 0 then pcall(MF.SellAllJunkItems) end
                    report()
                end)
            end
        end)
    end)
    win.restock = pill(win, "Restock", function()
        if ns.Restock then ns.Restock.Run() end
        C_Timer.After(0.5, function() M:Refresh() end)
    end)
    win.shell:Lift(win.repair, win.junk, win.restock)

    local x = 18
    for _, t in ipairs({ { "buy", MERCHANT or "Buy" }, { "buyback", BUYBACK or "Buy back" } }) do
        local b = pill(win, t[2], function() M.tab = t[1]; M.page = 1; M:Refresh() end)
        b.key = t[1]
        b:SetPoint("TOPLEFT", win, "TOPLEFT", x, -TABS_Y)
        x = x + b:GetWidth() + 6
        table.insert(tabBtns, b)
    end
    for i = 1, PER do cards[i] = newCard(i) end
    win.empty = text(win, 11, false, T.textDim)
    win.empty:SetPoint("TOP", win, "TOP", 0, -(GRID_TOP + 40))

    win.pageText = text(win, 11, true, T.textDim)
    win.pageText:SetPoint("BOTTOM", win, "BOTTOM", 0, 20)
    -- What you have to spend: bottom left, level with the page controls.
    local lbl = text(win, 10, false, T.textDim)
    lbl:SetPoint("BOTTOMLEFT", win, "BOTTOMLEFT", 20, 21)
    lbl:SetText("YOUR MONEY")
    win.money = text(win, 12, true)
    win.money:SetPoint("LEFT", lbl, "RIGHT", 10, 0)
    win.prev = pill(win, "Previous", function() M.page = (M.page or 1) - 1; M:Refresh() end)
    win.prev:SetPoint("RIGHT", win.pageText, "LEFT", -14, 0)
    win.next = pill(win, "Next", function() M.page = (M.page or 1) + 1; M:Refresh() end)
    win.next:SetPoint("LEFT", win.pageText, "RIGHT", 14, 0)
    -- Mouse wheel turns pages (down = next). Refresh clamps to the range.
    win:EnableMouseWheel(true)
    win:SetScript("OnMouseWheel", function(_, d)
        local before = M.page or 1
        M.page = before - d
        M:Refresh()
        if M.page ~= before then PlaySound(SOUNDKIT and SOUNDKIT.IG_ABILITY_PAGE_TURN or 836) end
    end)

    win:SetScript("OnHide", function()
        win.shell:ClearModel()
        if not closing then call(_G.CloseMerchant) end
    end)
end

local function open()
    if not win then build() end
    M.tab, M.page = "buy", 1
    win.shell:SetUnit("npc")
    win.shell:SetAttitude("npc")
    if not win:IsShown() then win:Show() end
    M:Refresh()
end

local function close()
    if win and win:IsShown() then
        closing = true
        win:Hide()
        closing = false
        if StaticPopup_Hide then pcall(StaticPopup_Hide, PAY.DIALOG) end
    end
end

-- Blizzard's merchant frame: open but invisible and unclickable.
local function ghost(f)
    if not f or f.__muiGhost then return end
    f.__muiGhost = true
    f:HookScript("OnShow", function(self)
        self:SetAlpha(0)
        self:SetScale(0.001)
        self:EnableMouse(false)
    end)
end

function M:OnInit(db)
    self.db = db
    ghost(_G.MerchantFrame)
    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "MERCHANT_SHOW", "MERCHANT_CLOSED", "MERCHANT_UPDATE", "MERCHANT_FILTER_ITEM_UPDATE",
                         "PLAYER_MONEY", "CURRENCY_DISPLAY_UPDATE", "BAG_UPDATE_DELAYED", "UPDATE_INVENTORY_DURABILITY", "GET_ITEM_INFO_RECEIVED" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    local dirty, acc = false, 0
    ev:SetScript("OnEvent", function(_, e)
        if e == "MERCHANT_SHOW" then open()
        elseif e == "MERCHANT_CLOSED" then close()
        elseif win and win:IsShown() then dirty = true end
    end)
    -- The buy-back page is also looked at twice a second while it is up:
    -- what you just sold can reach that list a moment after the last event
    -- about the sale, and the page stayed empty until you came back to it.
    local seenN, seenFirst, look = -1, nil, 0
    ev:SetScript("OnUpdate", function(_, dt)
        if win and win:IsShown() and M.tab == "buyback" then
            look = look + dt
            if look >= 0.5 then
                look = 0
                local n, first = buybackCount(), (buybackItem(1))
                if secret(first) then first = nil end
                if n ~= seenN or first ~= seenFirst then
                    seenN, seenFirst = n, first
                    dirty = true
                end
            end
        end
        if not dirty then return end
        acc = acc + dt
        if acc < 0.1 then return end
        acc, dirty = 0, false
        M:Refresh()
    end)
end
