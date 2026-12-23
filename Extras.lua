local _, ns = ...
local CreateFrame = ns.CreateFrame
local T = ns.Theme

-- Extras: small helpers that surface what the game already knows.
--   notices    a row of round marks above the console's left wing that only
--              appear when there is something to say: gear wearing out, mail
--              waiting, a whisper you haven't answered
--   owned      "you own" counts on item tooltips: bags, bank, other characters
--   restock    per-item amounts to keep in your bags; one pill at a vendor
--              buys up to them (Alt-click a vendor item to set its amount)
--   pet food   hunters: how much food the pet will eat is in your bags, on a
--              button above the pet's pill that feeds the pet when clicked
-- Each part has its own switch in /men (Bags page).

local EX = ns:NewModule("Extras", { enabled = true, durability = true, owned = true, petFood = true })
local MEDIA = "Interface/AddOns/Meniscus/Media/"
local call = ns.Call
local CC = C_Container or {}

local function secret(v) return issecretvalue and issecretvalue(v) end
local function num(v) return type(v) == "number" and not secret(v) end
local function itemCount(id, bank)
    local f = (C_Item and C_Item.GetItemCount) or _G.GetItemCount
    local n = f and call(f, id, bank or false)
    return num(n) and n or 0
end
local function itemName(id)
    local f = (C_Item and C_Item.GetItemNameByID) or nil
    local n = f and call(f, id)
    if type(n) == "string" and not secret(n) and n ~= "" then return n end
    return "item " .. tostring(id)
end

-- ── Notices ───────────────────────────────────────────────────────────────
-- Round marks in a row, left to right in the order they were made; a mark
-- takes no room while it has nothing to say.
local strip, chips = nil, {}

local function placeStrip()
    if not strip then return end
    local B = ns.modules.Bars
    local plate = B and B.plate
    local x, y
    if plate and plate:IsShown() then
        -- On top of the chat wing, at its left end (they used to sit in
        -- the corner where the wing meets the lower panel).
        local well = plate.chatWell
        if well and well:IsShown() then
            x, y = well:GetLeft() + 4, well:GetTop()
        else
            x, y = plate:GetLeft(), plate:GetTop()
        end
    end
    strip:ClearAllPoints()
    if num(x) and num(y) then
        strip:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", x + 6, y + 6)
    else
        strip:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", 24, 240)
    end
end

local function layoutChips()
    local x = 0
    for _, c in ipairs(chips) do
        if c.on then
            c:ClearAllPoints()
            c:SetPoint("LEFT", strip, "LEFT", x, 0)
            c:Show()
            x = x + 26
        else
            c:Hide()
        end
    end
    strip:SetWidth(math.max(x, 1))
end

local function ensureStrip()
    if strip then return end
    strip = CreateFrame("Frame", "MeniscusNotices", UIParent)
    strip:SetSize(1, 22)
    strip:SetFrameStrata("LOW")
    strip:SetFrameLevel(20)
    placeStrip()
    -- The console is laid out after login, and again when its layout changes.
    local f = CreateFrame("Frame")
    f:RegisterEvent("PLAYER_ENTERING_WORLD")
    f:RegisterEvent("UI_SCALE_CHANGED")
    f:RegisterEvent("DISPLAY_SIZE_CHANGED")
    f:SetScript("OnEvent", function()
        C_Timer.After(1, placeStrip)
        C_Timer.After(4, placeStrip)
    end)
end

-- A mark: chip:Set(on, r, g, b, urgent). chip.tip(tooltip) fills its tooltip.
function EX:Chip(icon)
    ensureStrip()
    local c = CreateFrame("Button", nil, strip)
    c:SetSize(22, 22)
    c.ring = ns.RoundedRect(c, -8, 0, 11, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(c, -7, 1, 10, 0.06, 0.06, 0.07, 0.97)
    local holder = CreateFrame("Frame", nil, c)
    holder:SetAllPoints()
    c.icon = holder:CreateTexture(nil, "ARTWORK")
    c.icon:SetTexture(MEDIA .. icon)
    c.icon:SetSize(14, 14)
    c.icon:SetPoint("CENTER")
    local ag = holder:CreateAnimationGroup()
    ag:SetLooping("BOUNCE")
    local a = ag:CreateAnimation("Alpha")
    a:SetFromAlpha(1); a:SetToAlpha(0.3); a:SetDuration(0.7); a:SetSmoothing("IN_OUT")
    c.on = false
    function c:Set(on, r, g, b, urgent)
        on = on and true or false
        if on then
            self.icon:SetVertexColor(r, g, b, 1)
            self.ring(r * 0.75, g * 0.75, b * 0.75, 1)
            if urgent then if not ag:IsPlaying() then ag:Play() end else ag:Stop(); holder:SetAlpha(1) end
        else
            ag:Stop()
        end
        if on ~= self.on then
            self.on = on
            layoutChips()
        end
    end
    c:SetScript("OnEnter", function(self)
        if not self.tip then return end
        GameTooltip:SetOwner(self, "ANCHOR_TOP", 0, 4)
        self.tip(GameTooltip)
        GameTooltip:Show()
    end)
    c:SetScript("OnLeave", function() GameTooltip:Hide() end)
    c:SetScript("OnClick", function(self) if self.click then self.click() end end)
    -- A quiet reflection (0.1.562, the mail chip): a soft bar of light that
    -- rolls across the chip every few seconds, as on the skill-up pills
    -- but fainter, kept to the chip's round face by a mask. For a chip
    -- that should be noticed in passing, not one that calls for you (those
    -- pulse: "urgent").
    function c:Sheen(on, r, g, b)
        local f = self.sheenF
        if on and not f then
            local EVERY, TIME, PEAK = 5.5, 1.5, 0.30
            f = CreateFrame("Frame", nil, self)
            f:SetAllPoints()
            f:SetFrameLevel(self:GetFrameLevel() + 3)
            local mask = f:CreateMaskTexture()
            mask:SetTexture(MEDIA .. "circle.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
            mask:SetPoint("TOPLEFT", 1, -1)
            mask:SetPoint("BOTTOMRIGHT", -1, 1)
            local tx = f:CreateTexture(nil, "OVERLAY")
            tx:SetTexture(MEDIA .. "spot.tga")
            tx:SetBlendMode("ADD")
            tx:SetSize(18, 54)
            tx:AddMaskTexture(mask)
            tx:SetVertexColor(1, 1, 1, 0)
            f.col = { 1, 1, 1 }
            local t = 0
            f:SetScript("OnShow", function() t = 0 end)
            f:SetScript("OnUpdate", function(_, dt)
                t = t + dt
                if t >= EVERY then t = t - EVERY end
                local k = t / TIME
                if k >= 1 then
                    if f.lit then f.lit = false; tx:SetVertexColor(1, 1, 1, 0) end
                    return
                end
                f.lit = true
                local e = k * k * (3 - 2 * k)
                tx:ClearAllPoints()
                tx:SetPoint("CENTER", f, "LEFT", -10 + 42 * e, 0)
                tx:SetVertexColor(f.col[1], f.col[2], f.col[3], PEAK * math.sin(k * math.pi))
            end)
            self.sheenF = f
        end
        if not f then return end
        if on and r then f.col[1], f.col[2], f.col[3] = r, g, b end
        f:SetShown(on and true or false)
    end
    c:Hide()
    chips[#chips + 1] = c
    return c
end

-- ── Durability ────────────────────────────────────────────────────────────
-- A wrench once any piece is at 30% or less: amber, then red and pulsing at
-- 10% or when something is broken. The tooltip lists the worn pieces.
local WORN, BAD = 0.30, 0.10
local function buildDurability()
    local chip = EX:Chip("micro_repair.tga")
    local function lowest()
        local low
        for slot = 1, 18 do
            local cur, max = call(GetInventoryItemDurability, slot)
            if num(cur) and num(max) and max > 0 then
                local p = cur / max
                if not low or p < low then low = p end
            end
        end
        return low
    end
    local function refresh()
        local low = lowest()
        if low and low <= BAD then chip:Set(true, 0.95, 0.38, 0.36, true)
        elseif low and low <= WORN then chip:Set(true, 0.95, 0.76, 0.32, false)
        else chip:Set(false) end
    end
    chip.tip = function(tip)
        tip:AddLine("Your gear needs repair", 1, 1, 1)
        for slot = 1, 18 do
            local cur, max = call(GetInventoryItemDurability, slot)
            if num(cur) and num(max) and max > 0 and cur / max <= 0.5 then
                local link = GetInventoryItemLink("player", slot)
                local name = type(link) == "string" and link:match("%[(.-)%]") or ("slot " .. slot)
                local p = cur / max
                local r, g, b = 0.95, 0.76, 0.32
                if p <= BAD then r, g, b = 0.95, 0.38, 0.36 end
                tip:AddDoubleLine(name, cur == 0 and "broken" or string.format("%d%%", p * 100 + 0.5), 0.86, 0.86, 0.89, r, g, b)
            end
        end
        tip:AddLine("Any vendor with an anvil can repair it.", 0.6, 0.6, 0.65)
    end
    local f = CreateFrame("Frame")
    for _, e in ipairs({ "UPDATE_INVENTORY_DURABILITY", "PLAYER_ENTERING_WORLD", "PLAYER_EQUIPMENT_CHANGED",
                         "PLAYER_UNGHOST", "PLAYER_ALIVE", "MERCHANT_CLOSED" }) do
        pcall(f.RegisterEvent, f, e)
    end
    local queued = false
    f:SetScript("OnEvent", function()
        if queued then return end
        queued = true
        C_Timer.After(0.5, function() queued = false; pcall(refresh) end)
    end)
end

-- ── What you own ──────────────────────────────────────────────────────────
-- Each character's bag and bank contents are remembered (the bank whenever
-- it is opened), so a tooltip can say what the others hold.
local function invRecord()
    local db = MinimalUIDB
    if not db then return nil end
    db.inv = db.inv or {}
    local key = ns:CharKey()
    local rec = db.inv[key]
    if not rec then
        rec = { bags = {}, bank = {} }
        db.inv[key] = rec
    end
    return rec
end

local function scanBag(t, bag)
    local n = call(CC.GetContainerNumSlots or _G.GetContainerNumSlots, bag)
    if not num(n) then return end
    for slot = 1, n do
        local id, count
        if CC.GetContainerItemInfo then
            local info = call(CC.GetContainerItemInfo, bag, slot)
            if type(info) == "table" then id, count = info.itemID, info.stackCount end
        else
            local _, c, _, _, _, _, _, _, _, i = call(_G.GetContainerItemInfo, bag, slot)
            id, count = i, c
        end
        if num(id) then t[id] = (t[id] or 0) + (num(count) and count or 1) end
    end
end

-- The same walk, for which items are there and nothing more: asked for by
-- item number alone, which makes no table. (Asking for a slot's full
-- details makes one table per slot; over a hundred slots, on every change
-- to the bags, that was most of the addon's memory churn.)
local function scanIDs(t, bag)
    local getID = CC.GetContainerItemID
    if not getID then return scanBag(t, bag) end
    local n = call(CC.GetContainerNumSlots or _G.GetContainerNumSlots, bag)
    if not num(n) then return end
    for slot = 1, n do
        local id = call(getID, bag, slot)
        if num(id) then t[id] = true end
    end
end

local seenIDs = {}
local function scanBags()
    local rec = invRecord()
    if not rec then return end
    wipe(rec.bags)
    local last = _G.NUM_TOTAL_EQUIPPED_BAG_SLOTS or _G.NUM_BAG_SLOTS or 4
    local count = C_Item and C_Item.GetItemCount
    if CC.GetContainerItemID and count then
        -- Which items, then how many of each from the game's own count
        -- (which takes in a copy you are wearing, too).
        wipe(seenIDs)
        for bag = 0, last do scanIDs(seenIDs, bag) end
        for id in pairs(seenIDs) do
            local n = call(count, id)
            rec.bags[id] = (num(n) and n > 0) and n or 1
        end
        return
    end
    for bag = 0, last do scanBag(rec.bags, bag) end
end

-- ── The bank, each container once (0.1.857) ───────────────────────────────
-- (See Core.lua, "the bank's own slots, and a bank kept in tabs": the
-- keyring was counted as the bank's, and every tab twice.)
local seenBag = {}
local function bankOnce(t, bag)
    if not num(bag) or seenBag[bag] then return end
    seenBag[bag] = true
    scanBag(t, bag)
end
local function scanBank()
    local rec = invRecord()
    if not rec then return end
    wipe(rec.bank)
    wipe(seenBag)
    bankOnce(rec.bank, ns.BankOwn())
    local first = ns.BankBagFirst() -- (0.1.826: bag 5 was counted as the bank's; it is one you carry)
    for bag = first, first + (_G.NUM_BANKBAGSLOTS or 7) - 1 do bankOnce(rec.bank, bag) end
    local tabs = ns.BankTabs()
    if tabs then
        for _, tab in ipairs(tabs) do
            if type(tab) == "table" then bankOnce(rec.bank, tab.ID) end
        end
    end
end
EX.ScanBank = scanBank -- (the test)
-- ── end of the bank, each container once ──────────────────────────────────

-- ── Where each thing lies (0.1.817) ───────────────────────────────────────
-- Asked for with a screenshot of the Roster's bag grid (what a character
-- carries, sorted best first): "an accurate representation of 'single-bag
-- inventory' complete with empty bag slots, as well as bag inventory to
-- show missing bags, bag sizes, bag types". The counts above say how many
-- of each thing; this says where. One line of text for each bag:
--     "the bag's own item;slots;kind;slot,slot,..."
-- where a slot is nothing (empty), an item number, or "number x count".
--   rec.lay   the bags: [0] the backpack, [1..n] the bag slots, n = how
--             many bag slots this game says there are;
--   rec.blay  the bank: [0] its own slots, [1..n] its bag slots, bought =
--             how many of those are paid for.
-- A slot with no bag in it has no line. Two calls a slot and no table
-- made (the count through one reused item place, where the game has
-- those). Nothing is written while the backpack reads no slots: a
-- character on its way out of the game reads empty (CLAUDE.md, "A
-- character's figures across a logout").
-- A BANK KEPT IN TABS (0.1.857; this game's): rec.blay then has
--   tabs = how many tabs are bought, max = how many the game sells,
--   [1..tabs] a line each (its "bag's own item" 0), and beside them
--   name1.. / icon1.. as the game names and pictures each tab.
-- No [0]: such a bank has no slots of its own. Records written before
-- 0.1.857 held the keyring as [0] and the tabs as bags, and the counts
-- beside them double: `LAY.mend` puts those right once, from the layout.
local LAY = {}
do
    local parts, place = {}, nil
    local function slots(bag)
        local n = call(CC.GetContainerNumSlots or _G.GetContainerNumSlots, bag)
        return num(n) and n or 0
    end
    -- What is in a slot: its number and how many.
    local function at(bag, slot)
        local getID = CC.GetContainerItemID
        local count = C_Item and C_Item.GetStackCount
        local IL = _G.ItemLocation
        if getID and count and IL and IL.CreateEmpty then
            local id = call(getID, bag, slot)
            if not num(id) then return nil end
            place = place or IL:CreateEmpty()
            place:SetBagAndSlot(bag, slot)
            local c = call(count, place)
            return id, num(c) and c or 1
        end
        if CC.GetContainerItemInfo then
            local info = call(CC.GetContainerItemInfo, bag, slot)
            if type(info) == "table" and num(info.itemID) then return info.itemID, num(info.stackCount) and info.stackCount or 1 end
            return nil
        end
        local _, c, _, _, _, _, _, _, _, id = call(_G.GetContainerItemInfo, bag, slot)
        if num(id) then return id, num(c) and c or 1 end
    end
    function LAY.line(bag, bagItem)
        local n = slots(bag)
        if n <= 0 then return nil end
        local _, family = call(CC.GetContainerNumFreeSlots or _G.GetContainerNumFreeSlots, bag)
        wipe(parts)
        for slot = 1, n do
            local id, c = at(bag, slot)
            parts[slot] = id and (c > 1 and (id .. "x" .. c) or tostring(id)) or ""
        end
        return (num(bagItem) and bagItem or 0) .. ";" .. n .. ";" .. (num(family) and family or 0) .. ";" .. table.concat(parts, ",", 1, n)
    end
    local function bagItem(bag)
        local inv = call(CC.ContainerIDToInventoryID or _G.ContainerIDToInventoryID, bag)
        local id = num(inv) and call(GetInventoryItemID, "player", inv)
        return num(id) and id or 0
    end
    local function fresh(rec, key)
        local lay = rec[key]
        if type(lay) == "table" then wipe(lay) else lay = {}; rec[key] = lay end
        return lay
    end
    function LAY.bags(rec)
        if slots(0) <= 0 then return false end
        -- (As the bag window counts them: the ordinary bag slots, and one
        -- more only where the game has a reagent bag that holds slots. A
        -- slot this game never fills would stand there empty for ever.)
        local last = _G.NUM_BAG_SLOTS or 4
        if _G.NUM_REAGENTBAG_SLOTS and _G.NUM_REAGENTBAG_SLOTS > 0 and slots(last + 1) > 0 then last = last + 1 end
        local lay = fresh(rec, "lay")
        lay.n = last
        lay[0] = LAY.line(0, 0)
        for bag = 1, last do lay[bag] = LAY.line(bag, bagItem(bag)) end
        return true
    end
    function LAY.bank(rec)
        local tabs = ns.BankTabs and ns.BankTabs()
        if tabs then
            -- (nothing is written while no tab reads a slot: the bank is shut)
            local open = false
            for _, tab in ipairs(tabs) do
                if type(tab) == "table" and num(tab.ID) and slots(tab.ID) > 0 then open = true break end
            end
            if not open then return false end
            local lay = fresh(rec, "blay")
            local n = 0
            for _, tab in ipairs(tabs) do
                if type(tab) == "table" and num(tab.ID) then
                    n = n + 1
                    lay[n] = LAY.line(tab.ID, 0)
                    if type(tab.name) == "string" and not secret(tab.name) and tab.name ~= "" then lay["name" .. n] = tab.name end
                    if num(tab.icon) or (type(tab.icon) == "string" and not secret(tab.icon)) then lay["icon" .. n] = tab.icon end
                end
            end
            lay.tabs = n
            local most = C_Bank.FetchMaxNumBankTabs and call(C_Bank.FetchMaxNumBankTabs, Enum.BankType.Character)
            lay.max = num(most) and most or nil
            return true
        end
        local BANK = _G.BANK_CONTAINER or -1
        if ns.BankOwn then BANK = ns.BankOwn() end
        if not BANK or slots(BANK) <= 0 then return false end
        local first, n = ns.BankBagFirst(), _G.NUM_BANKBAGSLOTS or 7
        local lay = fresh(rec, "blay")
        lay.n = n
        local bought = call(_G.GetNumBankSlots)
        lay.bought = num(bought) and bought or nil
        lay[0] = LAY.line(BANK, 0)
        for i = 1, n do lay[i] = LAY.line(first + i - 1, bagItem(first + i - 1)) end
        return true
    end
    -- Records of before 0.1.857 on a game whose bank is in tabs: the
    -- keyring out of the layout, the tabs as tabs, and the counts made
    -- again from the layout (they were written by the same look, double).
    -- Returns how many records were mended.
    function LAY.mend(db)
        if not (type(db) == "table" and type(db.inv) == "table" and ns.BankInTabs and ns.BankInTabs()) then return 0 end
        local mended = 0
        for _, rec in pairs(db.inv) do
            local bl = type(rec) == "table" and rec.blay
            if type(bl) == "table" and bl.tabs == nil and type(bl[0]) == "string" then
                local last = num(bl.n) and bl.n or 0
                local counts = type(rec.bank) == "table" and wipe(rec.bank) or {}
                rec.bank = counts
                local n = 0
                for i = 1, last do
                    local line = bl[i]
                    bl[i] = nil
                    if type(line) == "string" then
                        local size, family, rest = line:match("^%d+;(%d+);(%-?%d+);(.*)$")
                        if size then
                            n = n + 1
                            bl[n] = "0;" .. size .. ";" .. family .. ";" .. rest
                            for cell in (rest .. ","):gmatch("([^,]*),") do
                                local id, c = cell:match("^(%d+)x(%d+)$")
                                id = tonumber(id or cell:match("^(%d+)$"))
                                if id then counts[id] = (counts[id] or 0) + (tonumber(c) or 1) end
                            end
                        end
                    end
                end
                bl[0], bl.n, bl.bought = nil, nil, nil
                bl.tabs = n
                mended = mended + 1
            end
        end
        if mended > 0 then db.bankmend = (num(db.bankmend) and db.bankmend or 0) + mended end
        return mended
    end
    function LAY.scan(bank)
        local rec = invRecord()
        if not rec then return end
        if bank then return LAY.bank(rec) end
        return LAY.bags(rec)
    end
end
EX.Layout = LAY -- (the test)
-- ── end of where each thing lies ──────────────────────────────────────────

local madeLines -- defined further down ("Used in")
local function ownedLines(tip, id)
    local db = MinimalUIDB
    if not (db and db.inv) then return end
    local bags = itemCount(id)
    local bank = math.max(itemCount(id, true) - bags, 0)
    local spaced = false
    local function line(text)
        if not spaced then tip:AddLine(" "); spaced = true end
        tip:AddLine(text, 0.6, 0.6, 0.65)
    end
    if bags + bank >= 2 or bank > 0 then
        line("You have " .. bags .. " in bags" .. (bank > 0 and (", " .. bank .. " in the bank") or ""))
    end
    local me, shown = ns:CharKey(), 0
    for key, rec in pairs(db.inv) do
        if key ~= me and type(rec) == "table" and shown < 4 then
            local n = ((rec.bags and rec.bags[id]) or 0) + ((rec.bank and rec.bank[id]) or 0)
            if n > 0 then
                line((key:match("^(.-)%-") or key) .. " has " .. n)
                shown = shown + 1
            end
        end
    end
end

local function buildOwned()
    local bankOpen, dirty = false, false
    pcall(LAY.mend, MinimalUIDB) -- (records of before 0.1.857; counted in MinimalUIDB.bankmend)
    local f = CreateFrame("Frame")
    for _, e in ipairs({ "BAG_UPDATE_DELAYED", "PLAYER_ENTERING_WORLD", "BANKFRAME_OPENED", "BANKFRAME_CLOSED",
                         "PLAYERBANKSLOTS_CHANGED", "PLAYERBANKBAGSLOTS_CHANGED" }) do
        pcall(f.RegisterEvent, f, e)
    end
    f:SetScript("OnEvent", function(_, e)
        if e == "BANKFRAME_OPENED" then bankOpen = true
        elseif e == "BANKFRAME_CLOSED" then
            -- (One last look while its contents can still be read.)
            pcall(scanBank)
            pcall(LAY.scan, true)
            bankOpen = false
            return
        end
        if dirty then return end
        dirty = true
        C_Timer.After(2, function()
            dirty = false
            ns.Timed("Extras owned scan", function()
                pcall(scanBags)
                pcall(LAY.scan, false)
                if bankOpen then
                    pcall(scanBank)
                    pcall(LAY.scan, true)
                end
            end)
        end)
    end)
    if TooltipDataProcessor and Enum and Enum.TooltipDataType then
        TooltipDataProcessor.AddTooltipPostCall(Enum.TooltipDataType.Item, function(tip, data)
            if tip ~= GameTooltip and tip ~= _G.ItemRefTooltip then return end
            local id = type(data) == "table" and data.id
            -- (Where the tooltip's data carries no plain id, take it from
            -- the item's link.)
            if not num(id) and tip.GetItem then
                local ok, _, link = pcall(tip.GetItem, tip)
                if ok and type(link) == "string" and not secret(link) then id = tonumber(link:match("item:(%d+)")) end
            end
            local diag = MinimalUIDB and { at = date("%H:%M:%S"), id = secret(id) and "secret" or tostring(id) }
            if num(id) then
                local ok1, e1 = pcall(ownedLines, tip, id)
                if ns.Pins then pcall(ns.Pins.TipLine, tip, id) end -- (0.1.1213: still needed for a pinned recipe)
                local ok2, e2 = true, nil
                if EX.db and EX.db.canMake ~= false then ok2, e2 = pcall(madeLines, tip, id) end
                if diag then diag.owned, diag.made = ok1 and "ok" or tostring(e1), ok2 and "ok" or tostring(e2) end
            end
            if diag then MinimalUIDB.tipdiag = diag end
        end)
    end
end

-- ── Restock ───────────────────────────────────────────────────────────────
-- Amounts to keep in your bags, per character: MinimalUIDB.restock[char][id].
local R = {}
ns.Restock = R

local function restockTable(create)
    local db = MinimalUIDB
    if not db then return nil end
    db.restock = db.restock or {}
    local key = ns:CharKey()
    if create and not db.restock[key] then db.restock[key] = {} end
    return db.restock[key]
end

local function merchantID(i)
    local id = _G.GetMerchantItemID and call(_G.GetMerchantItemID, i)
    if num(id) then return id end
    local link = _G.GetMerchantItemLink and call(_G.GetMerchantItemLink, i)
    if type(link) == "string" and not secret(link) then return tonumber(link:match("item:(%d+)")) end
end
R.MerchantID = merchantID

local function merchantInfo(i)
    local MF = C_MerchantFrame
    if MF and MF.GetItemInfo then
        local info = call(MF.GetItemInfo, i)
        if type(info) == "table" and info.name then return info.name, info.price, info.stackCount end
    end
    local name, _, price, qty = call(_G.GetMerchantItemInfo, i)
    return name, price, qty
end

-- Restock buys only what is paid for in coin alone (0.1.908). It went by
-- the coin price, which is nothing for a ware paid for in a currency, so
-- it would have spent that currency unasked and without limit.
function R.Coin(i)
    local MF = C_MerchantFrame
    if MF and MF.GetItemInfo then
        local info = call(MF.GetItemInfo, i)
        if type(info) == "table" and info.name then return info.hasExtendedCost ~= true end
    end
    local _, _, _, _, _, _, _, ext = call(_G.GetMerchantItemInfo, i)
    return ext ~= true
end

function R.Get(id)
    local t = restockTable()
    return t and id and t[id] or nil
end

function R.Set(id, n)
    local t = restockTable(true)
    if not (t and id) then return end
    t[id] = (num(n) and n > 0) and math.floor(n) or nil
end

-- How many of this vendor's items are below their amount.
function R.Pending()
    local t = restockTable()
    if not t or next(t) == nil then return 0 end
    local n = 0
    for i = 1, (call(_G.GetMerchantNumItems) or 0) do
        local id = merchantID(i)
        if id and t[id] and R.Coin(i) and itemCount(id) < t[id] then n = n + 1 end
    end
    return n
end

function R.Run()
    local t = restockTable()
    if not t then return end
    local money = call(GetMoney)
    money = num(money) and money or 0
    local done, short = {}, false
    for i = 1, (call(_G.GetMerchantNumItems) or 0) do
        local id = merchantID(i)
        local target = id and R.Coin(i) and t[id]
        local need = target and (target - itemCount(id)) or 0
        if need > 0 then
            local name, price, lot = merchantInfo(i)
            price = num(price) and price or 0
            lot = (num(lot) and lot > 0) and lot or 1
            local got = 0
            if lot > 1 then
                -- Sold in lots (arrows, 200 at a time): whole lots until the
                -- amount is reached.
                for _ = 1, math.min(math.ceil(need / lot), 40) do
                    if price > money then short = true break end
                    call(_G.BuyMerchantItem, i)
                    money, got = money - price, got + lot
                end
            else
                local maxStack = call(_G.GetMerchantItemMaxStack, i)
                maxStack = (num(maxStack) and maxStack > 0) and maxStack or 1
                local left, guard = need, 0
                while left > 0 and guard < 40 do
                    guard = guard + 1
                    local q = math.min(left, maxStack)
                    if price * q > money then q = price > 0 and math.floor(money / price) or 0 end
                    if q <= 0 then short = true break end
                    call(_G.BuyMerchantItem, i, q)
                    money, got, left = money - price * q, got + q, left - q
                end
            end
            if got > 0 then done[#done + 1] = got .. " x " .. tostring(name or itemName(id)) end
        end
    end
    if #done > 0 then ns:Print("Restocked: " .. table.concat(done, ", ") .. ".") end
    if short then ns:Print("|cfff26b66Not enough money to restock everything.|r") end
    if #done == 0 and not short then ns:Print("Nothing to restock here.") end
end

if StaticPopupDialogs then
    local function boxOf(self) return self.EditBox or self.editBox or (self.GetEditBox and self:GetEditBox()) end
    local function accept(self, data)
        local eb = boxOf(self)
        local n = eb and tonumber(eb:GetText())
        if not (data and data.id and n) then return end
        R.Set(data.id, n)
        if n > 0 then ns:Print("Restock: keeping " .. math.floor(n) .. " x " .. tostring(data.name) .. " in your bags.")
        else ns:Print("Restock: no longer restocking " .. tostring(data.name) .. ".") end
        local M = ns.modules.Merchant
        if M and M.Refresh then pcall(M.Refresh, M) end
    end
    StaticPopupDialogs["MENISCUS_RESTOCK"] = {
        text = "Keep how many %s in your bags?\n(0 stops restocking it)",
        button1 = ACCEPT or "Accept",
        button2 = CANCEL or "Cancel",
        hasEditBox = true, editBoxWidth = 80, maxLetters = 5,
        OnShow = function(self, data)
            local eb = boxOf(self)
            if not eb then return end
            if eb.SetNumeric then eb:SetNumeric(true) end
            local cur = data and R.Get(data.id)
            eb:SetText(cur and tostring(cur) or "")
            eb:SetFocus(); eb:HighlightText()
        end,
        OnAccept = accept,
        EditBoxOnEnterPressed = function(self)
            local parent = self:GetParent()
            accept(parent, parent.data)
            parent:Hide()
        end,
        EditBoxOnEscapePressed = function(self) self:GetParent():Hide() end,
        timeout = 0, whileDead = true, hideOnEscape = true,
    }
end

-- Ask for the amount to keep of the vendor's i-th item.
function R.Ask(i)
    local id = merchantID(i)
    if not id or not StaticPopup_Show then return end
    if not R.Coin(i) then return ns:Print("Restock only buys what is paid for in coin.") end
    local name = merchantInfo(i)
    StaticPopup_Show("MENISCUS_RESTOCK", tostring(name or itemName(id)), nil, { id = id, name = name or itemName(id) })
end

-- ── Pet food ──────────────────────────────────────────────────────────────
-- Forever has no call for what a pet eats, so it is worked out two ways: a
-- starting list (the usual diets per family, and the common vendor foods of
-- each kind), and what actually happens when you feed the pet: food it took
-- is remembered as good, food it refused as bad, per family
-- (MinimalUIDB.petFood[family][itemID] = true / false / the pet's level when
-- the food was too low for it).
local DIET = {
    Bat = "FrFu", Bear = "BrChFiFrFuMe", Boar = "BrChFiFrFuMe", ["Carrion Bird"] = "FiMe", Cat = "FiMe",
    Crab = "BrFiFrFu", Crocolisk = "FiMe", Gorilla = "FrFu", Hyena = "FrMe", Owl = "Me", Raptor = "Me",
    Scorpid = "Me", Spider = "Me", Tallstrider = "ChFrFu", Turtle = "FiFrFu", ["Wind Serpent"] = "BrChFi",
    Wolf = "Me",
}
local SEED = {
    Me = { 117, 2287, 3770, 3771, 4599, 8952 },   -- jerky .. roasted quail
    Br = { 4540, 4541, 4542, 4544, 4601, 8950 },  -- bread
    Fi = { 787, 4592, 4593, 4594, 21552, 8957 },  -- fish
    Ch = { 2070, 414, 422, 1707, 3927, 8932 },    -- cheese
    Fr = { 4536, 4537, 4538, 4539, 4602, 8953 },  -- fruit
    Fu = { 4604, 4605, 4606, 4607, 4608, 8948 },  -- fungus
}
local SEED_KIND = {}
for kind, list in pairs(SEED) do for _, id in ipairs(list) do SEED_KIND[id] = kind end end
local FEED_PET = 6991

local function petFamily()
    local fam = UnitExists("pet") and UnitCreatureFamily and UnitCreatureFamily("pet")
    if type(fam) == "string" and not secret(fam) then return fam end
end
local function petLevel()
    local l = UnitLevel("pet")
    return num(l) and l or nil
end
local function learned(fam, create)
    local db = MinimalUIDB
    if not (db and fam) then return nil end
    db.petFood = db.petFood or {}
    if create and not db.petFood[fam] then db.petFood[fam] = {} end
    return db.petFood[fam]
end
-- (0.1.704) The game's own word on a food: C_PetInfo.CanPetEatItem(itemID),
-- which its bags use (Blizzard_FrameXMLUtil/ItemUtil.lua). Whether the call
-- works on this client is not yet seen, so a "no" counts only once it has
-- said "yes" to something this session (a call that answers no to
-- everything would otherwise empty the button). true / false / nil (no
-- word). "/men petmood old" switches it off along with the mood.
local foodAlive, foodSaid = false, {}
local function gameSays(id)
    if MinimalUIDB and MinimalUIDB.petMoodOld then return nil end
    local f = C_PetInfo and C_PetInfo.CanPetEatItem
    if type(f) ~= "function" then return nil end
    local ok, v = pcall(f, id)
    if not ok or secret(v) or type(v) ~= "boolean" then return nil end
    if v then foodAlive = true end
    foodSaid[id] = v
    if v then return true end
    return foodAlive and false or nil
end
-- What the pet eats, in the game's words ("Meat", "Fish"), or nil.
local function gameDiet()
    if MinimalUIDB and MinimalUIDB.petMoodOld then return nil end
    local f = C_PetInfo and C_PetInfo.GetPetFoodTypes
    if type(f) ~= "function" then return nil end
    local ok, t = pcall(f)
    if not ok or type(t) ~= "table" then return nil end
    local out = {}
    for _, s in ipairs(t) do
        if type(s) == "string" and not secret(s) and s ~= "" then out[#out + 1] = s end
    end
    return #out > 0 and table.concat(out, ", ") or nil
end
-- What the food button's tooltip says (0.1.874; asked for with a picture
-- of five plain lines: "the tooltip might benefit from some styling and
-- sections"). A card for what a click feeds (the food's own picture,
-- how many feedings the bags hold), one for what is kept back for you,
-- one for what it eats; the mood beside the title. `o`: food (its name,
-- or nil with nothing to feed), picture, feedings, kept, eats, untested,
-- mood (1 to 3, where the game tells). Returns the title, the word
-- beside it, the cards, and the same in plain lines for a tooltip that
-- takes no cards.
local FEED_MOOD = { { "Unhappy", { 0.95, 0.40, 0.40 } }, { "Content", { 0.95, 0.80, 0.30 } }, { "Happy", { 0.40, 0.85, 0.45 } } }
function EX.FeedTip(o)
    local out = { title = "Feed pet", cards = {}, lines = {} }
    local DIMC, RED, AMBER = { 0.6, 0.6, 0.65 }, { 0.95, 0.38, 0.36 }, { 0.95, 0.78, 0.36 }
    local mood = type(o.mood) == "number" and not secret(o.mood) and FEED_MOOD[o.mood]
    if mood then out.right, out.rightColor = mood[1], mood[2] end
    local function line(text, c) out.lines[#out.lines + 1] = { text, c[1], c[2], c[3] } end
    local n = (type(o.feedings) == "number" and o.feedings) or 0
    if o.food then
        local left = n == 1 and "1 feeding left" or (n .. " feedings left")
        out.cards[#out.cards + 1] = { icon = o.picture or (MEDIA .. "micro_food.tga"), iconColor = (not o.picture) and T.accent or nil,
                                      title = o.food, corner = n .. " left", label = "Click to feed" }
        line("Click to feed: " .. o.food, { 0.86, 0.86, 0.89 })
        line(left, DIMC)
    else
        out.cards[#out.cards + 1] = { icon = MEDIA .. "micro_food.tga", iconColor = RED, title = "Nothing to feed it",
                                      label = "Nothing in your bags it eats" }
        line("Nothing in your bags it eats", RED)
    end
    if (o.kept or 0) > 0 then
        out.cards[#out.cards + 1] = { icon = MEDIA .. "micro_bound.tga", iconColor = AMBER, title = "Kept for you",
                                      label = o.kept == 1 and "1 buff food, never fed to it" or (o.kept .. " buff foods, never fed to it") }
        line("Buff food kept for you: " .. o.kept, DIMC)
    end
    if o.eats or (o.untested or 0) > 0 then
        local un = (o.untested or 0) > 0 and (o.untested == 1 and "1 untested food: try feeding it by hand"
            or (o.untested .. " untested foods: try feeding them by hand")) or nil
        out.cards[#out.cards + 1] = { icon = MEDIA .. "micro_class_druid.tga", iconColor = DIMC, title = "Eats",
                                      corner = o.eats or "", label = un or "" }
        if o.eats then line("Eats: " .. o.eats, DIMC) end
        if un then line(un, DIMC) end
    end
    return out
end
-- true: the pet eats it. false: it doesn't. nil: not known yet.
-- Order: what feeding it showed, then the game's word, then the starting list.
local function verdict(fam, id)
    local t = learned(fam)
    local v = t and t[id]
    local g = gameSays(id)
    -- (How the game's word sits with what feeding showed and with the
    -- starting list: MinimalUIDB.petcheck, so the old tables can go once
    -- it is seen to be right.)
    if g ~= nil and MinimalUIDB then
        local known = v
        if type(known) ~= "boolean" then
            local diet, kind = DIET[fam], SEED_KIND[id]
            known = nil
            if type(v) ~= "number" and diet and kind then known = diet:find(kind, 1, true) ~= nil end
        end
        if known ~= nil then
            local db = MinimalUIDB
            db.petcheck = type(db.petcheck) == "table" and db.petcheck or {}
            db.petfoodseen = type(db.petfoodseen) == "table" and db.petfoodseen or {}
            local key = fam .. ":" .. id
            if db.petfoodseen[key] ~= g then
                db.petfoodseen[key] = g
                local said = "food: the game's word " .. (known == g and "agrees with" or "DISAGREES with") .. " ours"
                db.petcheck[said] = (db.petcheck[said] or 0) + 1
                if known ~= g then db.petcheck["food: disagreed on item " .. id .. " for " .. fam] = (g and "game yes" or "game no") end
            end
        end
    end
    if v == true or v == false then return v end
    if type(v) == "number" then
        local l = petLevel()
        if not l or l >= v then return false end
    end
    if g ~= nil then return g end
    local diet, kind = DIET[fam], SEED_KIND[id]
    if diet and kind then return diet:find(kind, 1, true) ~= nil end
    return nil
end
local function isFood(id)
    local f = C_Item and C_Item.GetItemInfoInstant
    if not f then return false end
    local ok, _, _, _, _, _, classID, subID = pcall(f, id)
    return ok and classID == 0 and subID == 5
end

-- (0.1.720) Food that gives you a buff is yours, not the pet's: the feed
-- button never offers it. Told from the item's own tooltip: plain food only
-- "Restores N health over N sec. Must remain seated while eating."; a buff
-- food goes on about becoming well fed and what you gain. true / false, or
-- nil while the game is still fetching the item (not offered until known).
local buffSaid = {}
local function buffFood(id)
    local v = buffSaid[id]
    if v ~= nil then return v end
    if not ns.ItemLines then return false end
    local lines, wait = ns.ItemLines("item:" .. id)
    if wait or not lines or #lines == 0 then return nil end
    v = false
    for _, ln in ipairs(lines) do
        local s = ln[1]:lower()
        if s:find("well fed", 1, true) or s:find("increas", 1, true) or s:find("you will", 1, true) or s:find(" gain", 1, true) then
            v = true
            break
        end
    end
    buffSaid[id] = v
    return v
end

-- Bags: feedings of good food, the food to use (lowest level first, so the
-- good stuff is kept), how many foods are still unknown, how many buff
-- foods it would eat are being kept back, and whether any food's tooltip
-- was still loading.
local foodSeen = {}
local function surveyFood()
    local fam = petFamily()
    wipe(foodSeen)
    local good, unknown, best, bestLevel = 0, 0, nil, nil
    local kept, waiting = 0, false
    if not fam then return 0, 0, nil, 0, false end
    for bag = 0, (_G.NUM_BAG_SLOTS or 4) do
        local n = call(CC.GetContainerNumSlots or _G.GetContainerNumSlots, bag)
        for slot = 1, (num(n) and n or 0) do
            local info = CC.GetContainerItemInfo and call(CC.GetContainerItemInfo, bag, slot)
            local id = type(info) == "table" and info.itemID
            if num(id) and isFood(id) then
                local v = verdict(fam, id)
                local count = num(info.stackCount) and info.stackCount or 1
                local buff = v == true and buffFood(id)
                if v == true and buff ~= false then
                    if buff then kept = kept + count else waiting = true end
                elseif v == true then
                    good = good + count
                    local _, _, _, _, minLevel = call((C_Item and C_Item.GetItemInfo) or _G.GetItemInfo, id)
                    minLevel = num(minLevel) and minLevel or 0
                    if not bestLevel or minLevel < bestLevel then best, bestLevel = id, minLevel end
                elseif v == nil and not foodSeen[id] then
                    foodSeen[id] = true
                    unknown = unknown + 1
                end
            end
        end
    end
    return good, unknown, best, kept, waiting
end

local function buildPetFood()
    local _, class = UnitClass("player")
    if class ~= "HUNTER" then return end
    local btn = CreateFrame("Button", "MeniscusFeedPet", UIParent, "SecureActionButtonTemplate")
    btn:SetSize(46, 16)
    btn:SetFrameStrata("LOW")
    btn:SetFrameLevel(30)
    btn:RegisterForClicks("AnyDown", "AnyUp")
    btn:SetAttribute("type", "macro")
    local ring = ns.RoundedRect(btn, -8, 0, 8, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(btn, -7, 1, 7, 0.06, 0.06, 0.07, 0.97)
    local icon = btn:CreateTexture(nil, "ARTWORK")
    icon:SetTexture(MEDIA .. "micro_food.tga")
    icon:SetSize(10, 10)
    icon:SetPoint("LEFT", 6, 0)
    local text = ns:CreateText(btn, 10, T.textDim)
    text:SetPoint("LEFT", icon, "RIGHT", 4, 0)
    text:SetPoint("RIGHT", -6, 0)
    text:SetJustifyH("CENTER")
    btn:Hide()

    local good, unknown, best, kept = 0, 0, nil, 0
    local placed, wantMacro = false, nil
    local again = 0
    local function feedName()
        local f = C_Spell and C_Spell.GetSpellName
        local n = f and call(f, FEED_PET)
        return (type(n) == "string" and n ~= "") and n or "Feed Pet"
    end
    local function show()
        local r, g, b = T.textDim[1], T.textDim[2], T.textDim[3]
        if good == 0 then r, g, b = 0.95, 0.38, 0.36 elseif good < 5 then r, g, b = 0.95, 0.76, 0.32 end
        text:SetText((good == 0 and unknown > 0) and "?" or good)
        text:SetTextColor(r, g, b)
        icon:SetVertexColor(r, g, b, 1)
    end
    -- Attributes and placement only out of combat (it is a secure button).
    local function apply()
        if InCombatLockdown() then return end
        local B = ns.modules.Bars
        local w = B and B.petWell
        if w and w.on and w.pill then
            btn:ClearAllPoints()
            -- On the panel's top edge, at its right end, half over the
            -- border. (It sat just above the name pill, which is where the
            -- last pet button is: the button covered it.)
            btn:SetPoint("RIGHT", w, "TOPRIGHT", -12, 0)
            if not placed then
                placed = true
                RegisterStateDriver(btn, "visibility", "[pet,nodead] show; hide")
            end
        elseif placed then
            placed = false
            UnregisterStateDriver(btn, "visibility")
            btn:Hide()
        end
        local macro = best and ("/cast " .. feedName() .. "\n/use item:" .. best) or ""
        if macro ~= wantMacro then
            wantMacro = macro
            btn:SetAttribute("macrotext", macro)
        end
    end
    local function refresh()
        local waiting
        good, unknown, best, kept, waiting = surveyFood()
        show()
        apply()
        -- (A food whose tooltip was still loading: look again shortly.)
        if waiting and again < 6 then
            again = again + 1
            C_Timer.After(1, function() pcall(refresh) end)
        elseif not waiting then
            again = 0
        end
    end
    -- The pet is less than happy (Content or Unhappy): a gold wash breathes
    -- over the button, out of combat, until it is fed. The mood is a hidden
    -- value: nothing here can read it, so the ring is always there and
    -- breathing, and its opacity is what the game works out from the mood
    -- through a curve (1 below "happy", 0 from there up), the way the mood
    -- word on the pet's name pill is done.
    local nag = CreateFrame("Frame", nil, btn)
    nag:SetAllPoints()
    nag:SetFrameLevel(btn:GetFrameLevel() + 2)
    local nagPaint = ns.RoundedRect(nag, -6, -2, 10, 0.95, 0.78, 0.36, 0, "OVERLAY")
    local nagAnim = nag:CreateAnimationGroup()
    nagAnim:SetLooping("BOUNCE")
    local na = nagAnim:CreateAnimation("Alpha")
    na:SetFromAlpha(1); na:SetToAlpha(0.25); na:SetDuration(0.9); na:SetSmoothing("IN_OUT")
    local needCurve
    local function nagNow()
        if InCombatLockdown() then nag:Hide() return end
        -- The game's own answer first (0.1.703): less than happy, the wash is on.
        local h = ns.PetMoodNow and ns.PetMoodNow()
        if h then
            if h < 3 and pcall(nagPaint, 0.95, 0.78, 0.36, 0.3) then
                nag:Show()
                if not nagAnim:IsPlaying() then nagAnim:Play() end
            else
                nag:Hide()
            end
            return
        end
        if not (ns.PetMoodPct and C_CurveUtil and C_CurveUtil.CreateCurve) then
            nag:Hide()
            return
        end
        if needCurve == nil then
            needCurve = false
            local okC, c = pcall(C_CurveUtil.CreateCurve)
            if okC and c and pcall(function()
                -- (0.3, not 1: it is a wash of gold over the button, and
                -- at full strength would hide the count under it.)
                c:AddPoint(0, 0.3); c:AddPoint(0.664, 0.3); c:AddPoint(0.666, 0); c:AddPoint(1, 0)
            end) then needCurve = c end
        end
        if not needCurve then return nag:Hide() end
        local okP, a = pcall(ns.PetMoodPct, needCurve)
        if okP and a ~= nil and pcall(nagPaint, 0.95, 0.78, 0.36, a) then
            nag:Show()
            if not nagAnim:IsPlaying() then nagAnim:Play() end
        else
            nag:Hide()
        end
    end
    local nev = CreateFrame("Frame")
    for _, e in ipairs({ "PLAYER_REGEN_ENABLED", "PLAYER_REGEN_DISABLED", "PLAYER_ENTERING_WORLD" }) do pcall(nev.RegisterEvent, nev, e) end
    pcall(nev.RegisterUnitEvent, nev, "UNIT_PET", "player")
    pcall(nev.RegisterUnitEvent, nev, "UNIT_POWER_UPDATE", "pet")
    pcall(nev.RegisterUnitEvent, nev, "UNIT_HAPPINESS", "pet")
    nev:SetScript("OnEvent", function(_, e, _, token)
        if e == "UNIT_POWER_UPDATE" and type(token) == "string" and token ~= "HAPPINESS" then return end
        if e == "PLAYER_REGEN_DISABLED" then nag:Hide() return end
        C_Timer.After(0.2, function() pcall(nagNow) end)
    end)
    btn:SetScript("PreClick", function() if best then ns.lastFed, ns.lastFedAt = best, GetTime() end end)
    btn:SetScript("OnEnter", function(self)
        ring(unpack(T.accent))
        GameTooltip:SetOwner(self, "ANCHOR_TOP", 0, 4)
        local mood
        if ns.PetMoodNow then mood = ns.PetMoodNow() end
        local picture = best and C_Item and C_Item.GetItemIconByID and ns.Call(C_Item.GetItemIconByID, best)
        local tip = EX.FeedTip({ food = best and itemName(best) or nil, picture = picture, feedings = good, kept = kept,
                                 eats = gameDiet(), untested = unknown, mood = mood })
        if tip.right then
            GameTooltip:AddDoubleLine(tip.title, tip.right, 1, 1, 1, tip.rightColor[1], tip.rightColor[2], tip.rightColor[3])
        else
            GameTooltip:AddLine(tip.title, 1, 1, 1)
        end
        -- (cards where the tooltip takes them; the same in lines where not)
        if not (ns.TipCards and ns.TipCards(GameTooltip, tip.cards)) then
            for _, l in ipairs(tip.lines) do GameTooltip:AddLine(l[1], l[2], l[3], l[4]) end
        end
        GameTooltip:Show()
    end)
    btn:SetScript("OnLeave", function()
        ring(T.border[1], T.border[2], T.border[3], 1)
        GameTooltip:Hide()
    end)

    local f = CreateFrame("Frame")
    for _, e in ipairs({ "BAG_UPDATE_DELAYED", "PLAYER_ENTERING_WORLD", "PLAYER_REGEN_ENABLED", "UI_ERROR_MESSAGE" }) do
        pcall(f.RegisterEvent, f, e)
    end
    pcall(f.RegisterUnitEvent, f, "UNIT_PET", "player")
    pcall(f.RegisterUnitEvent, f, "UNIT_SPELLCAST_SUCCEEDED", "player")
    local queued = false
    local function soon(delay)
        if queued then return end
        queued = true
        C_Timer.After(delay or 0.5, function() queued = false; pcall(refresh) end)
    end
    -- What became of the food just handed to Feed Pet.
    local function learn(v)
        local id, at = ns.lastFed, ns.lastFedAt
        if not (id and at and GetTime() - at < 3) then return end
        ns.lastFed = nil
        local t = learned(petFamily(), true)
        if not t then return end
        if v == "low" then t[id] = petLevel() or false else t[id] = v end
        soon(0.2)
    end
    f:SetScript("OnEvent", function(_, e, a, b, c)
        if e == "UI_ERROR_MESSAGE" then
            if type(b) ~= "string" or secret(b) then return end
            if b == _G.SPELL_FAILED_WRONG_PET_FOOD then learn(false)
            elseif b == _G.SPELL_FAILED_FOOD_LOWLEVEL then learn("low") end
        elseif e == "UNIT_SPELLCAST_SUCCEEDED" then
            if num(c) and c == FEED_PET then learn(true) end
        else
            soon(e == "PLAYER_ENTERING_WORLD" and 3 or 0.5)
        end
    end)
end

-- ── Mend Pet, beside Feed Pet (0.1.805) ───────────────────────────────────
-- Asked for: "a Mend Pet button on the hunter pet frame ... a similar pip
-- beside the Feed Pet element". A small pill left of the food pill on the
-- pet panel's top edge; a click casts Mend Pet. It is a casting button, so
-- it is made here once, placed and given its spell out of a fight only,
-- and shown by the game itself while a pet is out, in a fight too. Only
-- once the spell is known.
--
-- (0.1.806, the player: "i like the revive pet idea ... swap the icon when
-- it is Revive Pet", and the cross was to be "multiple plus signs like we
-- did for First Aid so that it doesn't look like a plus sign".) While the
-- pet is dead the same pill casts Revive Pet and shows a heart instead of
-- the two crosses. One macro does both ("[@pet,dead]" picks), so it holds
-- in a fight; and the two faces are plain frames each shown by a state
-- driver of its own, so the game swaps them, in a fight too, with nothing
-- of ours reading whether the pet lives.
--
-- A dead pet's body goes after a while and then there is no pet at all,
-- which looks the same to the game as a pet sent away. So it is noted
-- when the pet is SEEN dead (kept per character, for the next login); as
-- long as that stands and no pet is out, the pill stays, as Revive Pet.
-- That switch can only be thrown out of a fight: a pet that dies and
-- whose body goes within one fight has no pill until the fight is over.
--
-- The spells: 136 and 982 are Mend Pet's first rank and Revive Pet in the
-- classic game. The numbers are used only to ASK THE GAME FOR THE NAMES
-- (Feed Pet's classic number, 6991, is right on this client); the casts
-- are by name, so whatever rank you have is cast. What was found is in
-- MinimalUIDB.menddiag.
local MEND_PET, REVIVE_PET = 136, 982
-- (0.1.872, seen in game: "it did not turn into a heart until i clicked it.
-- the dead pet frame remained with the mend pet icon". The faces were
-- shown by "[pet,nodead]": in the game's conditions "dead" asks about the
-- unit the condition is aimed at, which is your TARGET unless it says
-- otherwise, and "pet" only that you have one. So the crosses stood for
-- "you have a pet and your target lives". The macro itself said
-- "[@pet,dead]" and was right, which is why the click revived. Every
-- condition here now names the pet.)
local PET_LIVES, PET_DEAD = "[@pet,exists,nodead]", "[@pet,dead]"
EX.PetPill = { LIVES = PET_LIVES, DEAD = PET_DEAD }
local function buildPetMend()
    local _, class = UnitClass("player")
    if class ~= "HUNTER" then return end
    local W, H = 24, 16
    local btn = CreateFrame("Button", "MeniscusMendPet", UIParent, "SecureActionButtonTemplate")
    btn:SetSize(W, H)
    btn:SetFrameStrata("LOW")
    btn:SetFrameLevel(30)
    btn:RegisterForClicks("AnyDown", "AnyUp")
    btn:SetAttribute("type", "macro")
    local ring = ns.RoundedRect(btn, -8, 0, 8, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(btn, -7, 1, 7, 0.06, 0.06, 0.07, 0.97)
    -- The two faces. (Plain frames, not casting buttons: a state driver
    -- may show and hide them at any time.)
    local function face(file, r, g, b)
        local fr = CreateFrame("Frame", nil, btn)
        fr:SetAllPoints()
        local t = fr:CreateTexture(nil, "ARTWORK")
        t:SetTexture(MEDIA .. file)
        t:SetSize(13, 13)
        t:SetPoint("CENTER", 0, 0)
        t:SetVertexColor(r, g, b, 1)
        return fr
    end
    local mendFace = face("micro_prof_cross.tga", 0.45, 0.85, 0.55)
    local reviveFace = face("micro_revive.tga", 0.95, 0.47, 0.45)
    reviveFace:Hide()
    btn:Hide()

    local diag = {}
    -- A spell's name and the number of the rank you have; nil until it is
    -- learned (asked by name, the game answers only for what you know).
    local function find(number, word)
        local name = C_Spell and C_Spell.GetSpellName and call(C_Spell.GetSpellName, number)
        local asked = type(name) == "string" and not secret(name) and name ~= ""
        if not asked then name = word end
        local info = C_Spell and C_Spell.GetSpellInfo and call(C_Spell.GetSpellInfo, name)
        local id = type(info) == "table" and num(info.spellID) and info.spellID or nil
        local k
        if id then
            if C_SpellBook and C_SpellBook.IsSpellKnown then k = call(C_SpellBook.IsSpellKnown, id) end
            if k == nil and _G.IsSpellKnown then k = call(_G.IsSpellKnown, id) end
        end
        diag[#diag + 1] = word .. ": name " .. (asked and "from the game" or "assumed") .. " " .. tostring(name)
            .. ", found by name " .. tostring(id) .. ", known " .. tostring(k)
        if id and k ~= false then return name, id end
        return nil
    end
    -- Was the pet last seen dead? Kept per character.
    local function book()
        if not MinimalUIDB then return nil end
        if type(MinimalUIDB.petDied) ~= "table" then MinimalUIDB.petDied = {} end
        return MinimalUIDB.petDied
    end
    local key = ns.CharKey and ns:CharKey() or "?"
    local died = (book() or {})[key] == true
    -- True when what is known of the pet changed.
    local function look()
        local ex = UnitExists("pet")
        if secret(ex) or not ex then return false end
        local dead = UnitIsDead("pet")
        if secret(dead) then return false end
        dead = dead and true or false
        if dead == died then return false end
        died = dead
        local t = book()
        if t then t[key] = dead or nil end
        return true
    end

    local placed, wantMacro, wantVis, mendID, reviveID = false, nil, nil, nil, nil
    local faces
    -- Attributes, placement and the state drivers only out of a fight.
    local function apply()
        if InCombatLockdown() then return end
        look()
        local B = ns.modules.Bars
        local w = B and B.petWell
        wipe(diag)
        local mend, mid = find(MEND_PET, "Mend Pet")
        local rev, rid = find(REVIVE_PET, "Revive Pet")
        mendID, reviveID = mid, rid
        diag[#diag + 1] = "pet last seen dead: " .. tostring(died)
        if MinimalUIDB then MinimalUIDB.menddiag = table.concat(diag, " | ") end
        if (mend or rev) and w and w.on and w.pill then
            local macro
            if mend and rev then macro = "/cast [@pet,dead][nopet] " .. rev .. "; " .. mend
            elseif mend then macro = "/cast " .. mend
            else macro = "/cast " .. rev end
            if macro ~= wantMacro then
                wantMacro = macro
                btn:SetAttribute("macrotext", macro)
            end
            btn:ClearAllPoints()
            -- Left of the food pill where there is one (it is 46 wide, its
            -- right end 12 in from the panel's corner), else in its place.
            local food = _G.MeniscusFeedPet
            local x = -12
            if food and EX.db.petFood ~= false then x = x - (food:GetWidth() or 46) - 4 end
            btn:SetPoint("RIGHT", w, "TOPRIGHT", x, 0)
            -- When it shows: with Mend Pet only, for a living pet; with
            -- Revive Pet too, for any pet, and with none while the pet was
            -- last seen dead.
            local vis
            if not rev then vis = PET_LIVES .. " show; hide"
            elseif died then vis = mend and "show" or (PET_LIVES .. " hide; show")
            else vis = mend and "[pet] show; hide" or (PET_DEAD .. " show; hide") end
            if vis ~= wantVis then
                wantVis = vis
                RegisterStateDriver(btn, "visibility", vis)
            end
            placed = true
            local f = (mend and "m" or "") .. (rev and "r" or "")
            if f ~= faces then
                faces = f
                RegisterStateDriver(mendFace, "visibility", mend and (rev and (PET_LIVES .. " show; hide") or "show") or "hide")
                RegisterStateDriver(reviveFace, "visibility", rev and (mend and (PET_LIVES .. " hide; show") or "show") or "hide")
            end
        elseif placed then
            placed, wantVis = false, nil
            UnregisterStateDriver(btn, "visibility")
            btn:Hide()
        end
    end
    btn:SetScript("OnEnter", function(self)
        ring(unpack(T.accent))
        GameTooltip:SetOwner(self, "ANCHOR_TOP", 0, 4)
        -- (the face that shows says which it would be)
        local revive = reviveFace:IsShown()
        local id = revive and reviveID or mendID
        if not (id and GameTooltip.SetSpellByID and pcall(GameTooltip.SetSpellByID, GameTooltip, id)) then
            GameTooltip:SetText(revive and "Revive Pet" or "Mend Pet", 1, 1, 1)
        end
        GameTooltip:Show()
    end)
    btn:SetScript("OnLeave", function()
        ring(T.border[1], T.border[2], T.border[3], 1)
        GameTooltip:Hide()
    end)
    local f = CreateFrame("Frame")
    for _, e in ipairs({ "PLAYER_ENTERING_WORLD", "PLAYER_REGEN_ENABLED", "SPELLS_CHANGED", "PLAYER_LEVEL_UP" }) do
        pcall(f.RegisterEvent, f, e)
    end
    pcall(f.RegisterUnitEvent, f, "UNIT_PET", "player")
    pcall(f.RegisterUnitEvent, f, "UNIT_HEALTH", "pet")
    local queued = false
    f:SetScript("OnEvent", function(_, e)
        -- (the pet's health moves all through a fight: only its dying or
        -- coming back is of interest)
        if e == "UNIT_HEALTH" and not look() then return end
        if queued then return end
        queued = true
        C_Timer.After(e == "PLAYER_ENTERING_WORLD" and 3.2 or 0.7, function() queued = false; pcall(apply) end)
    end)
end

-- ── Mail waiting ──────────────────────────────────────────────────────────
local function buildMail()
    local chip = EX:Chip("micro_mail.tga")
    local function refresh()
        local has = _G.HasNewMail and call(_G.HasNewMail)
        chip:Set(has == true, 0.95, 0.80, 0.35, false)
        chip:Sheen(has == true, 1.00, 0.90, 0.60)
    end
    chip.tip = function(tip)
        tip:AddLine("You have mail", 1, 1, 1)
        if _G.GetLatestThreeSenders then
            local a, b, c = call(_G.GetLatestThreeSenders)
            for _, who in ipairs({ a, b, c }) do
                if type(who) == "string" and not secret(who) then tip:AddLine("From " .. who, 0.86, 0.86, 0.89) end
            end
        end
        tip:AddLine("Collect it at any mailbox.", 0.6, 0.6, 0.65)
    end
    local f = CreateFrame("Frame")
    for _, e in ipairs({ "UPDATE_PENDING_MAIL", "PLAYER_ENTERING_WORLD", "MAIL_CLOSED", "MAIL_INBOX_UPDATE" }) do
        pcall(f.RegisterEvent, f, e)
    end
    f:SetScript("OnEvent", function() C_Timer.After(1, function() pcall(refresh) end) end)
end

-- ── Whispers you haven't answered ─────────────────────────────────────────
-- Lights up when someone whispers you; goes out when you whisper back (to
-- anyone) or click it, which also opens a reply.
local function buildWhisper()
    local chip = EX:Chip("micro_chat.tga")
    local from, count = {}, 0
    local function refresh() chip:Set(count > 0, T.accent[1], T.accent[2], T.accent[3], false) end
    local function clear() count = 0; wipe(from); refresh() end
    chip.tip = function(tip)
        tip:AddLine(count == 1 and "A whisper you haven't answered" or (count .. " whispers you haven't answered"), 1, 1, 1)
        for i = math.max(1, #from - 2), #from do tip:AddLine("From " .. from[i], 0.86, 0.86, 0.89) end
        tip:AddLine("Click to reply.", 0.6, 0.6, 0.65)
    end
    chip.click = function()
        local reply = (_G.ChatFrameUtil and _G.ChatFrameUtil.ReplyTell) or _G.ChatFrame_ReplyTell
        clear()
        GameTooltip:Hide()
        if reply then pcall(reply) end
    end
    local f = CreateFrame("Frame")
    for _, e in ipairs({ "CHAT_MSG_WHISPER", "CHAT_MSG_BN_WHISPER", "CHAT_MSG_WHISPER_INFORM", "CHAT_MSG_BN_WHISPER_INFORM" }) do
        pcall(f.RegisterEvent, f, e)
    end
    f:SetScript("OnEvent", function(_, e, _, sender)
        if e == "CHAT_MSG_WHISPER" or e == "CHAT_MSG_BN_WHISPER" then
            count = count + 1
            local who = (type(sender) == "string" and not secret(sender)) and (Ambiguate and Ambiguate(sender, "short") or sender) or "someone"
            if from[#from] ~= who then
                if #from >= 6 then table.remove(from, 1) end
                from[#from + 1] = who
            end
            refresh()
        else
            clear()
        end
    end)
end

-- ── Aggro ring ────────────────────────────────────────────────────────────
-- In a group, a thin ring just outside the health orb: amber when you are
-- close to pulling something off the tank, red and pulsing once it is on
-- you. Not shown solo (everything is on you then) or when you are the tank.
local function buildAggro()
    local O = ns.modules.Orbs
    local orb = O and O.health
    if not orb then return end
    local f = CreateFrame("Frame", nil, orb)
    local S = (orb:GetWidth() + 8) / 0.80 -- the ring's outer edge is at 0.80 of the texture (dist/crest.py)
    f:SetSize(S, S)
    f:SetPoint("CENTER")
    f:SetFrameLevel(math.max(orb:GetFrameLevel() - 1, 0))
    local ring = f:CreateTexture(nil, "ARTWORK")
    ring:SetAllPoints()
    ring:SetTexture(MEDIA .. "crest_ring.tga")
    local ag = f:CreateAnimationGroup()
    ag:SetLooping("BOUNCE")
    local a = ag:CreateAnimation("Alpha")
    a:SetFromAlpha(1); a:SetToAlpha(0.3); a:SetDuration(0.45); a:SetSmoothing("IN_OUT")
    f:Hide()
    local function refresh()
        local status = UnitThreatSituation and UnitThreatSituation("player")
        if not num(status) then status = 0 end
        local grouped = IsInGroup and IsInGroup()
        local tank = UnitGroupRolesAssigned and UnitGroupRolesAssigned("player") == "TANK"
        if not grouped or tank or status < 1 then
            ag:Stop(); f:Hide()
            return
        end
        f:Show()
        if status >= 2 then
            ring:SetVertexColor(0.95, 0.30, 0.28, 1)
            if not ag:IsPlaying() then ag:Play() end
        else
            ag:Stop(); f:SetAlpha(1)
            ring:SetVertexColor(0.95, 0.76, 0.32, 1)
        end
    end
    local ev = CreateFrame("Frame")
    pcall(ev.RegisterUnitEvent, ev, "UNIT_THREAT_SITUATION_UPDATE", "player")
    for _, e in ipairs({ "GROUP_ROSTER_UPDATE", "PLAYER_REGEN_ENABLED", "PLAYER_REGEN_DISABLED", "PLAYER_ENTERING_WORLD" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    ev:SetScript("OnEvent", function() pcall(refresh) end)
end

-- ── What hits you, on the health orb ──────────────────────────────────────
-- Damage you take, heals you receive, and what you avoid (dodge, parry,
-- block, miss, resist, absorb) rise out of the health orb and fade: the
-- number or the word, where your health already is. Damage is red (magic
-- in its school's colour), heals green, avoidance pale blue; a critical
-- hit is larger. The amounts can be hidden values in combat: they go
-- straight into the text, unformatted when they are.
local ORB_WORDS = { DODGE = "Dodge", PARRY = "Parry", BLOCK = "Block", MISS = "Miss", RESIST = "Resist",
                    ABSORB = "Absorb", IMMUNE = "Immune", EVADE = "Evade", DEFLECT = "Deflect", REFLECT = "Reflect" }
local SCHOOL_TINT = ns.SCHOOL -- (Theme.lua: one list for the whole addon)
local function buildOrbText()
    local O = ns.modules.Orbs
    local orb = O and O.health
    if not orb then return end
    local holder = CreateFrame("Frame", nil, orb)
    holder:SetAllPoints()
    holder:SetFrameLevel(orb:GetFrameLevel() + 30)
    holder:Hide()
    local LIFE, RISE = 1.1, 38
    local pool, turn = {}, 0
    for i = 1, 8 do
        local fs = holder:CreateFontString(nil, "OVERLAY")
        ns:SetFont(fs, 16, "OUTLINE", true)
        fs:SetShadowOffset(1, -1)
        fs:SetShadowColor(0, 0, 0, 0.9)
        fs:Hide()
        pool[i] = fs
    end
    holder:SetScript("OnUpdate", function(self, dt)
        local any = false
        for i = 1, #pool do
            local fs = pool[i]
            if fs.age then
                fs.age = fs.age + dt
                local k = fs.age / LIFE
                if k >= 1 then
                    fs.age = nil
                    fs:Hide()
                else
                    any = true
                    -- Up quickly, then slowing; fading over the last 40%.
                    local e = 1 - (1 - k) ^ 2
                    fs:SetPoint("CENTER", orb, "CENTER", fs.x, fs.y + RISE * e)
                    fs:SetAlpha(k < 0.08 and k / 0.08 or (k > 0.6 and (1 - k) / 0.4) or 1)
                end
            end
        end
        if not any then self:Hide() end
    end)
    -- set(fs) writes the text; big = a critical.
    local function pop(set, r, g, b, big)
        turn = turn % #pool + 1
        local fs = pool[turn]
        ns:SetFont(fs, big and 22 or 16, "OUTLINE", true)
        set(fs)
        fs:SetTextColor(r, g, b)
        fs.age = 0
        -- Alternating sides of the middle, so quick hits don't overprint.
        fs.x = ((turn % 2 == 0) and 1 or -1) * (6 + math.random() * 16)
        fs.y = -4 + math.random() * 10
        fs:ClearAllPoints()
        fs:SetPoint("CENTER", orb, "CENTER", fs.x, fs.y)
        fs:SetAlpha(0)
        fs:Show()
        holder:Show()
    end
    local ev = CreateFrame("Frame")
    pcall(ev.RegisterUnitEvent, ev, "UNIT_COMBAT", "player")
    local healsOnly = ns.modules.Extras.db and ns.modules.Extras.db.orbText == false
    ev:SetScript("OnEvent", function(_, _, _, action, indicator, amount, school)
        -- (Switched off: the damage and the dodges go, heals stay.)
        if healsOnly and (secret(action) or action ~= "HEAL") then return end
        -- (Heals on you are drawn up with the other numbers now, 0.1.608.)
        if not secret(action) and action == "HEAL" and ns.HealsInZone and ns.HealsInZone() then return end
        if secret(action) then
            -- Nothing to go on but the number itself.
            if amount ~= nil then pop(function(fs) fs:SetText(amount) end, 1.0, 0.86, 0.84, false) end
            return
        end
        local big = not secret(indicator) and (indicator == "CRITICAL" or indicator == "CRUSHING")
        if action == "WOUND" then
            if num(amount) and amount <= 0 then
                -- A hit for nothing: what took it is in the indicator.
                local w = not secret(indicator) and ORB_WORDS[indicator]
                if w then pop(function(fs) fs:SetText(w) end, 0.80, 0.90, 1.00, false) end
                return
            end
            local c = num(school) and school ~= 1 and SCHOOL_TINT[school]
            local r, g, b = 1.0, 0.36, 0.32
            if c then r, g, b = c[1], c[2], c[3] end
            pop(function(fs)
                if not pcall(fs.SetFormattedText, fs, "-%d", amount) then fs:SetText(amount) end
            end, r, g, b, big)
        elseif action == "HEAL" then
            pop(function(fs)
                if not pcall(fs.SetFormattedText, fs, "+%d", amount) then fs:SetText(amount) end
            end, 0.45, 0.92, 0.52, big)
        else
            local w = ORB_WORDS[action]
            if w then pop(function(fs) fs:SetText(w) end, 0.80, 0.90, 1.00, false) end
        end
    end)
end

-- ── A dot over the quest objective ────────────────────────────────────────
-- An addon can't draw in the world, but the game can: its own waypoint sits
-- over the objective of the quest being followed, and slides to the edge of
-- the screen when that is behind you. It is off by default in this client
-- and nothing chooses a quest for it. So: the game setting is turned on,
-- the quest you focused is followed (a map pin you set yourself is left
-- alone), and the game's large marker is redrawn as a
-- small silver dot with the distance under it.
-- The focused quest: one quest per character, chosen by you (right-click a
-- quest in the objectives panel, or "Focus" in the quest log). It is what
-- the dot points at. MinimalUIDB.questFocus[character] = quest id.
local focusApply -- set once the waypoint is built
ns.QuestFocus = { listeners = {} }
function ns.QuestFocus.Get()
    local t = MinimalUIDB and MinimalUIDB.questFocus
    return t and t[ns:CharKey()] or nil
end
function ns.QuestFocus.Set(id)
    if not MinimalUIDB then return end
    MinimalUIDB.questFocus = MinimalUIDB.questFocus or {}
    MinimalUIDB.questFocus[ns:CharKey()] = id
    if focusApply then pcall(focusApply) end
    for _, fn in ipairs(ns.QuestFocus.listeners) do pcall(fn) end
end
function ns.QuestFocus.Toggle(id)
    ns.QuestFocus.Set(ns.QuestFocus.Get() ~= id and id or nil)
end
function ns.QuestFocus.Available() return focusApply ~= nil end
function ns.QuestFocus.Override() end
function ns.QuestFocus.EndOverride() end

local function buildWaypoint()
    local ST, NV, F = _G.C_SuperTrack, _G.C_Navigation, _G.SuperTrackedFrame
    if not (ST and NV and F and ST.SetSuperTrackedQuestID and C_QuestLog) then return end
    local setcv = (C_CVar and C_CVar.SetCVar) or _G.SetCVar
    if setcv then pcall(setcv, "showInGameNavigation", "1") end
    EX.db.waypointSet = true

    local GR, GG, GB = 0.86, 0.89, 0.94
    local halo = F:CreateTexture(nil, "ARTWORK")
    halo:SetTexture(MEDIA .. "spot.tga")
    halo:SetSize(30, 30)
    halo:SetPoint("CENTER")
    halo:SetVertexColor(GR, GG, GB)
    halo:SetAlpha(0.30)
    halo:SetBlendMode("ADD")
    local dot = F:CreateTexture(nil, "OVERLAY")
    dot:SetTexture(MEDIA .. "circle.tga")
    dot:SetSize(9, 9)
    dot:SetPoint("CENTER")
    dot:SetVertexColor(GR, GG, GB)
    dot:SetAlpha(0.95)
    pcall(function()
        local ag = halo:CreateAnimationGroup()
        ag:SetLooping("BOUNCE")
        local a = ag:CreateAnimation("Alpha")
        a:SetFromAlpha(0.16); a:SetToAlpha(0.42); a:SetDuration(1.6); a:SetSmoothing("IN_OUT")
        ag:Play()
    end)
    local function restyle()
        if F.Icon then F.Icon:SetAlpha(0) end
        if F.IconBorder then F.IconBorder:SetAlpha(0) end
        if F.Arrow then
            pcall(F.Arrow.SetScale, F.Arrow, 0.55)
            -- The game's arrow art is gold itself: a tint only multiplies
            -- it, so the colour is taken out first.
            pcall(F.Arrow.SetDesaturated, F.Arrow, true)
            F.Arrow:SetVertexColor(GR, GG, GB)
            F.Arrow:SetAlpha(0.75)
        end
        local d = F.DistanceText
        if d then
            ns:SetFont(d, 11, "OUTLINE")
            d:SetTextColor(T.text[1], T.text[2], T.text[3])
            d:SetAlpha(0.65)
            d:ClearAllPoints()
            d:SetPoint("TOP", dot, "BOTTOM", 0, -6)
        end
    end
    restyle()
    if type(F.UpdateIcon) == "function" then pcall(hooksecurefunc, F, "UpdateIcon", restyle) end

    -- Where it waits when the objective is off screen. The game holds it on
    -- a small oval round the middle of the screen, close to your character.
    -- This puts it on a much larger one instead: out near the screen's
    -- sides, and at the bottom just above the console. Same direction from
    -- the centre as the game's, so its arrow still points the right way.
    local EDGE_X, EDGE_Y = 0.42, 0.34 -- the oval's half-width / half-height, as a share of the screen
    local FAR, BLEND, HORIZON = 90, 30, 0.60 -- yards; yards; the horizon's height as a share of the screen
    pcall(F.HookScript, F, "OnUpdate", function(self)
        if not (NV.WasClampedToScreen and NV.GetFrame) then return end
        local clamped = NV.WasClampedToScreen()
        if secret(clamped) then return end
        local nav = NV.GetFrame()
        if not nav then return end
        local nx, ny = nav:GetCenter()
        local cx, cy = UIParent:GetCenter()
        if not (num(nx) and num(ny) and num(cx) and num(cy)) then return end
        local k = nav:GetEffectiveScale() / UIParent:GetEffectiveScale()
        if not clamped then
            -- Far away the game doesn't know how high the objective is (the
            -- ground there isn't loaded) and draws the marker far too low:
            -- at your feet instead of in the distance. Its direction is
            -- right, so beyond FAR yards the dot keeps its place across the
            -- screen and is lifted to the horizon; it settles onto the real
            -- spot as you close in (blended over the last BLEND yards).
            local dist = NV.GetDistance and NV.GetDistance()
            if not num(dist) or dist <= FAR then return end
            local t = math.min(1, (dist - FAR) / BLEND)
            local y = ny * k
            local lifted = y + (UIParent:GetHeight() * HORIZON - y) * t
            if lifted <= y then return end
            self:ClearAllPoints()
            self:SetPoint("CENTER", UIParent, "BOTTOMLEFT", nx * k, lifted)
            return
        end
        local dx, dy = nx * k - cx, ny * k - cy
        local a, b = UIParent:GetWidth() * EDGE_X, UIParent:GetHeight() * EDGE_Y
        local d = math.sqrt((dx / a) ^ 2 + (dy / b) ^ 2)
        if d < 0.0001 then return end
        self:ClearAllPoints()
        self:SetPoint("CENTER", UIParent, "CENTER", dx / d, dy / d)
    end)

    -- The game rates its target here as "invalid" (state 0) for every
    -- quest tried, a finished one with a plain turn-in spot among them,
    -- and holds its marker at no opacity for it, while still giving the
    -- marker a valid and steady place on screen (0.1.555, from /men dot's
    -- trace). So the dot is shown by that instead: whenever the game says
    -- the place on screen is valid, and you have not arrived.
    -- 0.1.551 did this without asking whether the place was valid, and
    -- without what follows, and the dot leapt about on quests whose
    -- objective is an area. While the marker is held at the screen's edge,
    -- or the target is far off, it is an indicator and not a point in the
    -- world, so there it is eased toward where the game puts it (about a
    -- fifth of a second behind) and a leap becomes a glide. Near and on
    -- screen it is left exactly where the game has it.
    local ARRIVED, EASE = 12, 0.22
    local sx, sy, sAt = nil, nil, 0
    -- 0.1.602. The game was patched on the evening the dot went missing
    -- (its program file is dated 20:30 that day) and has not shown its
    -- marker by itself since, so keeping it visible is the rule now and
    -- "/men dotforce" is the way to turn that off. (It was off unless
    -- asked for, 0.1.557; whoever had it off is put back on, once.)
    if EX.db.dotRev ~= 2 then EX.db.dotForce = nil; EX.db.dotRev = 2 end
    ns.commands.dotforce = function()
        EX.db.dotForce = EX.db.dotForce == false and true or false
        sx = nil
        ns:Print("Quest dot: " .. (EX.db.dotForce and "kept visible by Meniscus." or "left to the game (which has not shown it since its patch)."))
    end
    -- And where it is put while the objective is far off or off screen.
    -- The place the game gives its marker there is not to be trusted any
    -- more: it shot from one edge of the screen to the other as you turned
    -- and settled on nothing. So that place is not used. The dot is put by
    -- reckoning instead, as a compass needle is: where the quest is on the
    -- map, where you are on it, and which way you face give how far round
    -- from straight ahead the objective lies, and that alone decides the
    -- spot. Ahead of you (within 50 degrees either side) it sits on the
    -- horizon, further across the further round it is; beyond that it
    -- slides down the side of the screen and along the bottom, to bottom
    -- centre for directly behind. It moves only when you turn or travel,
    -- and smoothly. Near and in view (not held at the edge, within FAR
    -- yards) the dot is still left where the game has it: that is the
    -- thing itself, and was always steady.
    -- (By the way you face, not the way the camera looks: the game tells
    -- addons the first and not the second. With the camera swung round to
    -- your side the dot is off by that much.)
    local tgt, me = { at = -10 }, { at = -10 }
    local function bearing(now)
        if now - tgt.at > 2 then
            tgt.at, tgt.x = now, nil
            local q = ST.GetSuperTrackedQuestID and ST.GetSuperTrackedQuestID()
            local map = C_Map and C_Map.GetBestMapForUnit and C_Map.GetBestMapForUnit("player")
            local tries = 0
            while num(q) and q > 0 and num(map) and tries < 3 and not tgt.x do
                local list = C_QuestLog.GetQuestsOnMap and C_QuestLog.GetQuestsOnMap(map)
                if type(list) == "table" then
                    for i = 1, #list do
                        local e = list[i]
                        if e.questID == q and num(e.x) and num(e.y) then tgt.x, tgt.y, tgt.map = e.x, e.y, map break end
                    end
                end
                if not tgt.x then
                    local info = C_Map.GetMapInfo and C_Map.GetMapInfo(map)
                    map = info and info.parentMapID
                    tries = tries + 1
                end
            end
        end
        if not tgt.x then return nil end
        if now - me.at > 0.1 or me.map ~= tgt.map then -- (ten times a second: asking makes a small table each time)
            me.at, me.map, me.x = now, tgt.map, nil
            local pos = C_Map.GetPlayerMapPosition(tgt.map, "player")
            if pos then
                local x, y = pos:GetXY()
                if num(x) and num(y) then me.x, me.y = x, y end
            end
        end
        if not me.x then return nil end
        local facing = GetPlayerFacing and GetPlayerFacing()
        if not num(facing) then return nil end
        -- (a map is half as wide again as it is tall; north is up, y runs down)
        local dx, dy = (tgt.x - me.x) * 1.5, tgt.y - me.y
        if dx == 0 and dy == 0 then return nil end
        -- clockwise from north to the objective, and you face that far anticlockwise of north
        local rel = math.atan2(dx, -dy) + facing
        return (rel + math.pi) % (2 * math.pi) - math.pi
    end
    local AHEAD = math.rad(50)
    local function spot(rel)
        local W, H = UIParent:GetWidth(), UIParent:GetHeight()
        local a = W * EDGE_X
        local hy, by = H * HORIZON, H * (0.5 - EDGE_Y)
        local side, m = rel < 0 and -1 or 1, math.abs(rel)
        if m <= AHEAD then return W / 2 + side * a * (math.tan(m) / math.tan(AHEAD)), hy end
        local u = (m - AHEAD) / (math.pi - AHEAD) * (math.pi / 2)
        return W / 2 + side * a * math.cos(u), hy - (hy - by) * math.sin(u)
    end
    local reckoned = false
    local function arrow(on)
        if reckoned == not on then return end
        reckoned = not on
        -- (the game's arrow points from where the game had the marker: not shown with a reckoned dot)
        if F.Arrow then F.Arrow:SetAlpha(on and 0.75 or 0) end
    end
    -- 0.1.604: the dot is put away altogether for now. Since the game's
    -- patch its marker can't be trusted, and what has been tried in its
    -- place has not been good enough to be worth having on screen. Focusing
    -- a quest still works (the list marks it, the map still shows it); only
    -- the dot over the world is not drawn. "/men dotshow" brings it back,
    -- with everything above, for trying things.
    ns.commands.dotshow = function()
        EX.db.dotShow = not EX.db.dotShow
        sx = nil
        ns:Print("Quest dot: " .. (EX.db.dotShow and "shown again (placed by Meniscus)." or "hidden."))
    end
    -- 0.1.707, a TRIAL ("/men dotpin"). The marker's place is the game
    -- engine's (its interface code only copies it), and for a quest the
    -- engine has none worth having here: it rates every quest "invalid".
    -- A map pin is an exact place. So: your one map pin is put on the
    -- focused quest's spot and the marker told to follow the pin, and for
    -- as long as the trial runs nothing of ours hides, holds or moves the
    -- marker: what is seen is the game's own doing. What the engine says
    -- meanwhile (ten seconds, four times a second) goes to
    -- MinimalUIDB.dotpin. "/men dotpin" again ends it and clears the pin.
    -- "/men dotpin force" also asks the game's own code to keep the marker
    -- seen for an "invalid" target (its SetTargetAlphaForState).
    local pinTrial, pinForced
    ns.commands.dotpin = function(rest)
        local M = C_Map
        local INVALID = Enum and Enum.NavigationState and Enum.NavigationState.Invalid
        local function unforce()
            if pinForced and INVALID and F.SetTargetAlphaForState then pcall(F.SetTargetAlphaForState, F, INVALID, 0) end
            pinForced = nil
        end
        if pinTrial and not (rest and rest:find("force")) then
            pinTrial = nil
            unforce()
            if M and M.ClearUserWaypoint then pcall(M.ClearUserWaypoint) end
            if focusApply then focusApply() end
            ns:Print("Quest dot trial: ended, the map pin is cleared. /reload and I can read what the game said.")
            return
        end
        if not pinTrial then
            local q = ns.QuestFocus.Get()
            if not q then return ns:Print("Quest dot trial: focus a quest first (right-click it in the objectives list).") end
            if not (M and M.SetUserWaypoint and UiMapPoint and UiMapPoint.CreateFromCoordinates and ST.SetSuperTrackedUserWaypoint) then
                return ns:Print("Quest dot trial: this client has no map pin to give.")
            end
            if M.HasUserWaypoint and M.HasUserWaypoint() then
                return ns:Print("Quest dot trial: you have a map pin of your own set. Clear it first (the trial needs the one pin there is).")
            end
            local map = M.GetBestMapForUnit and M.GetBestMapForUnit("player")
            local x, y, tries = nil, nil, 0
            while num(map) and tries < 3 and not x do
                local list = C_QuestLog.GetQuestsOnMap and C_QuestLog.GetQuestsOnMap(map)
                for i = 1, type(list) == "table" and #list or 0 do
                    local e = list[i]
                    if e.questID == q and num(e.x) and num(e.y) then x, y = e.x, e.y break end
                end
                if not x then
                    local info = M.GetMapInfo and M.GetMapInfo(map)
                    map = info and info.parentMapID
                    tries = tries + 1
                end
            end
            if not x then return ns:Print("Quest dot trial: the focused quest has no place on the map where you are. Try in its own zone.") end
            if M.CanSetUserWaypointOnMap and not M.CanSetUserWaypointOnMap(map) then
                return ns:Print("Quest dot trial: the game allows no map pin on this map.")
            end
            local ok, err = pcall(function() return M.SetUserWaypoint(UiMapPoint.CreateFromCoordinates(map, x, y)) end)
            if not ok then return ns:Print("Quest dot trial: the pin was refused (" .. tostring(err) .. ").") end
            local okT, errT = pcall(ST.SetSuperTrackedUserWaypoint, true)
            pinTrial = true
            local out = { "at " .. date("%H:%M:%S") .. ", quest " .. tostring(q) .. ", map " .. tostring(map) .. string.format(" at %.3f, %.3f", x, y)
                .. "; pin " .. tostring(err) .. "; followed " .. (okT and "yes" or ("refused: " .. tostring(errT))) }
            if MinimalUIDB then MinimalUIDB.dotpin = out end
            local function show(v) if secret(v) then return "<hidden>" end return tostring(v) end
            C_Timer.NewTicker(0.25, function()
                if not pinTrial then return end
                pcall(function()
                    local nav = NV.GetFrame and NV.GetFrame()
                    local nx, ny
                    if nav then nx, ny = nav:GetCenter() end
                    local dist = NV.GetDistance and NV.GetDistance()
                    out[#out + 1] = "state " .. show(NV.GetTargetState and NV.GetTargetState()) .. " place " .. show(NV.HasValidScreenPosition and NV.HasValidScreenPosition())
                        .. " edge " .. show(NV.WasClampedToScreen and NV.WasClampedToScreen()) .. " yards " .. (num(dist) and math.floor(dist) or show(dist))
                        .. " at " .. (num(nx) and math.floor(nx) or show(nx)) .. "," .. (num(ny) and math.floor(ny) or show(ny))
                        .. " seen " .. (num(F:GetAlpha()) and string.format("%.2f", F:GetAlpha()) or "?") .. (F:IsShown() and "" or " (frame hidden)")
                        .. " kind " .. show(ST.GetHighestPrioritySuperTrackingType and ST.GetHighestPrioritySuperTrackingType())
                        .. (pinForced and " forced" or "")
                end)
            end, 40)
            ns:Print("Quest dot trial: your map pin is on the focused quest's spot and the game's marker follows it. For ten seconds: turn right round, then walk toward it. Is there a dot, does it stay over one place, and does it slide to the screen's edge when the place is behind you? /men dotpin ends the trial. No dot at all: /men dotpin force.")
        end
        if rest and rest:find("force") then
            if INVALID and F.SetTargetAlphaForState then
                pinForced = true
                pcall(F.SetTargetAlphaForState, F, INVALID, 1)
                ns:Print("Quest dot trial: the game is asked to keep its marker seen even for a place it rates invalid. Same questions.")
            else
                ns:Print("Quest dot trial: this client's marker has no such setting.")
            end
        end
    end
    pcall(F.HookScript, F, "OnUpdate", function(self)
        if pinTrial then return end -- (the game's own doing, untouched)
        if not EX.db.dotShow then
            local al = self:GetAlpha()
            if secret(al) or al > 0 then self:SetAlpha(0) end
            return
        end
        if EX.db.dotForce == false then return end
        local valid = NV.GetFrame and NV.GetFrame() and NV.HasValidScreenPosition and NV.HasValidScreenPosition()
        if secret(valid) or not valid then sx = nil return end
        local dist = NV.GetDistance and NV.GetDistance()
        local a = self:GetAlpha()
        -- (Every frame, not only once it has sunk: the game pulls it down a
        -- little each frame, and it shimmered between 0.9 and 1.)
        if not secret(a) and a < 1 and not (num(dist) and dist < ARRIVED) then self:SetAlpha(1) end
        local clamped = NV.WasClampedToScreen and NV.WasClampedToScreen()
        if secret(clamped) or not (clamped or (num(dist) and dist > FAR)) then sx = nil; arrow(true) return end
        local x, y = self:GetCenter()
        if not (num(x) and num(y)) then return end
        local now = GetTime()
        local ease = EASE
        local ok, rel = pcall(bearing, now)
        if ok and rel then
            local px, py = spot(rel)
            -- (coming in from far off, in view: over the last BLEND yards it goes over to the game's own spot)
            local t = (not clamped and num(dist)) and math.min(1, (dist - FAR) / BLEND) or 1
            x, y = x + (px - x) * t, y + (py - y) * t
            ease = 0.09
            arrow(false)
            if F.Arrow then F.Arrow:SetAlpha(0) end -- (each frame: the game's restyle brings it back)
        else
            arrow(true)
        end
        if not sx or now - sAt > 0.5 then
            sx, sy = x, y
        else
            local k = 1 - math.exp(-(now - sAt) / ease)
            sx, sy = sx + (x - sx) * k, sy + (y - sy) * k
        end
        sAt = now
        self:ClearAllPoints()
        self:SetPoint("CENTER", UIParent, "BOTTOMLEFT", sx, sy)
    end)

    -- Which quest the dot is for: the one you focused (ns.QuestFocus), and
    -- nothing else. No focus, no dot. A map pin you set yourself is left
    -- alone, and a rare that has just appeared borrows the dot for a while
    -- (ns.QuestFocus.Override).
    local born = GetTime()
    local override, hadOverride
    local missWant, missAt
    local function apply()
        local rec = { at = date("%H:%M:%S") }
        if MinimalUIDB then MinimalUIDB.waypoint = rec end
        if override and GetTime() > override.till then override = nil end
        if override then
            hadOverride = true
            rec.override = true
            if ST.SetSuperTrackedVignette then pcall(ST.SetSuperTrackedVignette, override.guid) end
            return
        end
        if hadOverride then
            hadOverride = nil
            if ST.ClearAllSuperTracked then pcall(ST.ClearAllSuperTracked) end
        end
        if (ST.IsSuperTrackingMapPin and ST.IsSuperTrackingMapPin())
            or (ST.IsSuperTrackingUserWaypoint and ST.IsSuperTrackingUserWaypoint())
            or (ST.IsSuperTrackingCorpse and ST.IsSuperTrackingCorpse()) then rec.left = "pin"; return end
        local want = ns.QuestFocus.Get()
        -- The quest is no longer in your log: the focus goes with it. (Not
        -- in the first seconds after login, while the log is still empty.)
        -- (0.1.547: and only once it has been missing for ten seconds on
        -- end. One look that came up empty, as the log can during a loading
        -- screen, used to be enough to drop the focus for good.)
        if want and GetTime() - born > 15 and C_QuestLog.GetLogIndexForQuestID
            and not C_QuestLog.GetLogIndexForQuestID(want) then
            local now = GetTime()
            if missWant ~= want then missWant, missAt = want, now end
            if now - missAt >= 10 then
                missWant = nil
                rec.left = "quest gone: focus dropped"
                ns.QuestFocus.Set(nil)
            else
                rec.left = "quest missing: waiting"
                C_Timer.After(10.5 - (now - missAt), function() if focusApply then focusApply() end end)
            end
            return
        end
        missWant = nil
        local cur = ST.GetSuperTrackedQuestID and ST.GetSuperTrackedQuestID()
        if secret(cur) then return end
        if cur == 0 then cur = nil end
        rec.want, rec.cur = want, cur
        -- While the world map is open the game's own quest list is in use
        -- there, and it follows whichever quest is "super-tracked": putting
        -- that back to the focused quest snapped the list straight back to
        -- it whenever another quest was clicked. So nothing is forced while
        -- the map is up; the focus is put back when it closes.
        -- (0.1.607: and what you pick there IS the focus from then on. It
        -- was put back to the old focus, or to none, as the map closed: you
        -- clicked a quest yellow in the map's list and it did not stay.)
        local wm = _G.WorldMapFrame
        if wm and wm:IsShown() then
            if cur and cur ~= want and C_QuestLog.GetLogIndexForQuestID and C_QuestLog.GetLogIndexForQuestID(cur) then
                rec.left = "map open: the quest picked there is the focus now"
                ns.QuestFocus.Set(cur)
            else
                rec.left = "map open"
            end
            return
        end
        if want then
            if cur ~= want then pcall(ST.SetSuperTrackedQuestID, want) end
        elseif cur then
            if ST.ClearAllSuperTracked then pcall(ST.ClearAllSuperTracked) else pcall(ST.SetSuperTrackedQuestID, 0) end
        end
        pcall(function()
            rec.frame = NV.GetFrame and NV.GetFrame() ~= nil
            local dist = NV.GetDistance and NV.GetDistance()
            rec.dist = secret(dist) and "secret" or dist
            rec.shown = F:IsShown()
        end)
    end
    local due = false
    local function soon()
        if due then return end
        due = true
        C_Timer.After(0.3, function() due = false; pcall(apply) end)
    end
    focusApply = soon
    -- /men dot: everything about the dot at this moment, for when it is
    -- not to be seen: said in chat in short, and in full in
    -- MinimalUIDB.dotprobe (read after a reload).
    ns.commands.dot = function()
        local out = {}
        local function show(v) if secret(v) then return "<hidden>" end return tostring(v) end
        local function add(k, fn)
            local ok, a, b, c, d = pcall(fn)
            out[#out + 1] = k .. " " .. (ok and (show(a) .. (b ~= nil and (" " .. show(b)) or "") .. (c ~= nil and (" " .. show(c)) or "")
                .. (d ~= nil and (" " .. show(d)) or "")) or ("error " .. tostring(a)))
        end
        add("at", function() return date("%H:%M:%S") end)
        add("focus", function() return ns.QuestFocus.Get() end)
        add("supertracked quest", function() return ST.GetSuperTrackedQuestID() end)
        add("in log at", function() return C_QuestLog.GetLogIndexForQuestID(ns.QuestFocus.Get()) end)
        add("pin/waypoint/corpse", function()
            return ST.IsSuperTrackingMapPin and ST.IsSuperTrackingMapPin(), ST.IsSuperTrackingUserWaypoint and ST.IsSuperTrackingUserWaypoint(),
                ST.IsSuperTrackingCorpse and ST.IsSuperTrackingCorpse()
        end)
        add("override", function() return override ~= nil end)
        add("forced by Meniscus", function() return EX.db.dotForce ~= false end)
        add("cvar showInGameNavigation", function() return GetCVar("showInGameNavigation") end)
        add("nav frame", function() local n = NV.GetFrame(); return n ~= nil, n and n:IsShown(), n and n:GetCenter() end)
        add("nav distance", function() return NV.GetDistance() end)
        add("nav clamped", function() return NV.WasClampedToScreen() end)
        add("nav target state", function() return NV.GetTargetState and NV.GetTargetState() end)
        add("marker shown/visible", function() return F:IsShown(), F:IsVisible() end)
        add("marker alpha/effective", function() return F:GetAlpha(), F:GetEffectiveAlpha() end)
        add("marker scale/effective", function() return F:GetScale(), F:GetEffectiveScale() end)
        add("marker centre", function() return F:GetCenter() end)
        add("marker size", function() return F:GetSize() end)
        add("marker strata/level", function() return F:GetFrameStrata(), F:GetFrameLevel() end)
        add("marker parent", function() local p = F:GetParent(); return p and (p.GetName and p:GetName() or "unnamed"), p and p:IsShown(), p and p:GetAlpha() end)
        add("screen", function() return UIParent:GetWidth(), UIParent:GetHeight(), UIParent:GetEffectiveScale() end)
        add("dot alpha/shown", function() return dot:GetAlpha(), dot:IsShown(), dot:IsVisible() end)
        add("world map open", function() return _G.WorldMapFrame and _G.WorldMapFrame:IsShown() end)
        -- Where the quest is on the map, by every way this client has of
        -- saying it, and where you are and which way you face.
        local q = ns.QuestFocus.Get()
        local map = C_Map and C_Map.GetBestMapForUnit and C_Map.GetBestMapForUnit("player")
        add("map", function() return map end)
        add("you at", function()
            local p = C_Map.GetPlayerMapPosition(map, "player")
            local x, y = p:GetXY()
            return x, y, GetPlayerFacing()
        end)
        add("C_QuestLog.GetNextWaypoint", function() return C_QuestLog.GetNextWaypoint(q) end)
        add("C_QuestLog.GetNextWaypointForMap", function() return C_QuestLog.GetNextWaypointForMap(q, map) end)
        add("C_SuperTrack.GetNextWaypointForMap", function() return ST.GetNextWaypointForMap(map) end)
        add("C_Navigation.GetNextWaypointForMap", function() return NV.GetNextWaypointForMap(map) end)
        add("Nav.HasValidScreenPosition", function() return NV.HasValidScreenPosition() end)
        add("on map", function()
            for _, e in ipairs(C_QuestLog.GetQuestsOnMap(map) or {}) do
                if e.questID == q then return e.x, e.y, e.type, e.inProgress end
            end
            return "not listed"
        end)
        add("is complete / objectives", function()
            local n = 0
            for _ in ipairs(C_QuestLog.GetQuestObjectives(q) or {}) do n = n + 1 end
            return C_QuestLog.IsComplete(q), n
        end)
        if MinimalUIDB then MinimalUIDB.dotprobe = out end
        for _, l in ipairs(out) do ns:Print(l) end
        -- And six seconds of the game's marker, ten times a second: where
        -- its frame is, whether held at the edge, how far, how it rates
        -- the target, and the marker's opacity.
        local trace, n = {}, 0
        if MinimalUIDB then MinimalUIDB.dottrace = trace end
        local tk
        tk = C_Timer.NewTicker(0.1, function()
            n = n + 1
            pcall(function()
                local nav = NV.GetFrame()
                local x, y = 0, 0
                if nav then x, y = nav:GetCenter() end
                local fx, fy = F:GetCenter()
                trace[#trace + 1] = string.format("%.1f nav %s,%s clamp %s dist %s state %s valid %s alpha %s marker %s,%s",
                    n / 10, show(x and math.floor(x)), show(y and math.floor(y)), show(NV.WasClampedToScreen()),
                    show(NV.GetDistance()), show(NV.GetTargetState and NV.GetTargetState()),
                    show(NV.HasValidScreenPosition and NV.HasValidScreenPosition()), show(F:GetAlpha()),
                    show(fx and math.floor(fx)), show(fy and math.floor(fy)))
            end)
            if n >= 60 then tk:Cancel(); ns:Print("Dot trace done: /reload to save it.") end
        end)
    end
    function ns.QuestFocus.Override(guid, seconds)
        override = { guid = guid, till = GetTime() + (seconds or 60) }
        soon()
        C_Timer.After((seconds or 60) + 0.5, soon)
    end
    function ns.QuestFocus.EndOverride() if override then override.till = 0; soon() end end
    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "PLAYER_ENTERING_WORLD", "QUEST_WATCH_LIST_CHANGED", "QUEST_LOG_UPDATE",
                         "ZONE_CHANGED_NEW_AREA", "QUEST_POI_UPDATE", "SUPER_TRACKING_CHANGED" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    ev:SetScript("OnEvent", function(_, e)
        if e == "SUPER_TRACKING_CHANGED" then restyle() end
        soon()
    end)
    C_Timer.NewTicker(5, soon)
    if _G.WorldMapFrame and _G.WorldMapFrame.HookScript then
        _G.WorldMapFrame:HookScript("OnHide", function()
            -- (a quest picked in the list a moment before closing: taken as
            -- the focus now, before the focus is put back over it)
            pcall(function()
                local cur = ST.GetSuperTrackedQuestID and ST.GetSuperTrackedQuestID()
                if secret(cur) or not cur or cur == 0 or cur == ns.QuestFocus.Get() then return end
                if override then return end
                if C_QuestLog.GetLogIndexForQuestID and C_QuestLog.GetLogIndexForQuestID(cur) then ns.QuestFocus.Set(cur) end
            end)
            soon()
        end)
    end
end

-- ── A profession at its cap ───────────────────────────────────────────────
-- A skill that has reached the most its training allows (75, 150, 225)
-- stops going up, and nothing says so: you can skin for an hour and gain
-- nothing. So every time you use a profession that is sitting at such a
-- cap (gathering, or making something), a warning pill says it is capped
-- and to see a trainer. A skill at its final cap (300 or more) says nothing.
local CAP_SPELL = { ["Skinning"] = 393, ["Mining"] = 186, ["Herb Gathering"] = 182, ["Herbalism"] = 182,
                    ["Fishing"] = 356, ["Disenchant"] = 333, ["Smelting"] = 186 }
local CAP_FINAL = 300
-- Professions only: the recipe lookup below also answers for ordinary
-- spells, with their class skill ("Shadow Magic"), which is no profession.
local CAP_PROF = { [164] = true, [165] = true, [171] = true, [182] = true, [185] = true, [186] = true,
                   [197] = true, [202] = true, [333] = true, [356] = true, [393] = true, [129] = true }
local function buildSkillCap()
    local S = _G.C_SkillInfo
    if not (S and S.GetSkillLineInfoByID) then return end
    local last = 0
    local function skillOf(spellID)
        local name = C_Spell and C_Spell.GetSpellName and call(C_Spell.GetSpellName, spellID)
        if type(name) == "string" and not secret(name) and CAP_SPELL[name] then return CAP_SPELL[name] end
        -- Something being made: the recipe knows its profession.
        local f = C_TradeSkillUI and C_TradeSkillUI.GetTradeSkillLineForRecipe
        if f then
            local ok, id = pcall(f, spellID)
            if ok and num(id) and CAP_PROF[id] then return id end
        end
    end
    local function check(spellID)
        if not num(spellID) then return end
        local id = skillOf(spellID)
        if not id then return end
        local ok, info = pcall(S.GetSkillLineInfoByID, id)
        if not (ok and type(info) == "table") then return end
        local rank, max, name = info.rank, info.maxRank, info.name
        if not (num(rank) and num(max) and type(name) == "string") then return end
        if max < 75 or max >= CAP_FINAL or rank < max then return end
        local now = GetTime()
        if now - last < 1 then return end
        last = now
        local icon = C_Spell and C_Spell.GetSpellTexture and call(C_Spell.GetSpellTexture, spellID)
        if secret(icon) then icon = nil end
        if ns.FloatWarning then
            ns.FloatWarning(icon or "Interface/Icons/INV_Misc_QuestionMark", name .. " capped at " .. max, "See a trainer")
        elseif UIErrorsFrame then
            UIErrorsFrame:AddMessage(name .. " is capped at " .. max .. ": see a trainer.", 1, 0.4, 0.35)
        end
    end
    local ev = CreateFrame("Frame")
    pcall(ev.RegisterUnitEvent, ev, "UNIT_SPELLCAST_SUCCEEDED", "player")
    ev:SetScript("OnEvent", function(_, _, _, _, spellID) pcall(check, spellID) end)
end

-- ── "Used in": what a reagent makes ───────────────────────────────────────
-- Your recipes and what they need are written down whenever a profession
-- window is open (Professions.lua calls ns.RecordRecipe), per character:
-- MinimalUIDB.recipes[char][recipeID] = { n = name, r = { [itemID] = need } }.
-- An item's tooltip then lists the recipes of yours that use it, and how
-- many of each you could make with what is in your bags.
-- (0.1.911) Also kept: o = the item the recipe makes (false: it makes no
-- item), p = its profession's name. Records of before have neither.
local useIndex, makeIndex, makeNames, makeClass
function ns.RecordRecipe(id, name, list, out, prof)
    local db = MinimalUIDB
    if not (db and num(id) and type(name) == "string" and type(list) == "table") then return end
    local r = {}
    for _, rg in ipairs(list) do
        if num(rg.itemID) then r[rg.itemID] = num(rg.need) and rg.need or 1 end
    end
    if not next(r) then return end
    db.recipes = db.recipes or {}
    local key = ns:CharKey()
    db.recipes[key] = db.recipes[key] or {}
    local rec = { n = name, r = r }
    if out ~= nil then rec.o = num(out) and out or false end
    if type(prof) == "string" and not secret(prof) and prof ~= "" then rec.p = prof end
    -- (a list someone linked you comes with `false`: it must not undo what
    -- is on file of the same recipe as your own)
    local old = db.recipes[key][id]
    if rec.o == false and type(old) == "table" and num(old.o) then rec.o, rec.p = old.o, rec.p or old.p end
    db.recipes[key][id] = rec
    useIndex, makeIndex = nil, nil
end
-- (0.1.1212: a character taken off the file, Alts.lua: the indexes are made anew)
function ns.RecipeIndexReset() useIndex, makeIndex = nil, nil end

-- "CAN BE CRAFTED BY" (0.1.911). Asked for with a picture of a reagent's
-- tooltip (a potion a recipe needs): "can we add a note on Minor Mana
-- Potion that says something like 'can be crafted by'?" The recipes on file
-- (every character that has had a profession window open) said what each
-- NEEDS, not what it MAKES. From 0.1.911 a record also holds the item made
-- (`o`); a character's records are written anew whenever its profession
-- window opens. UNTIL THEN a record with no `o` is taken to make the item
-- whose name is the recipe's name, letter for letter (a GUESS: true of the
-- recipes seen on this game, "Minor Mana Potion", "Novice Arcanist's Sash";
-- an enchant's recipe names no item and so matches none). A record written
-- since (`o` a number or false) is never guessed at.
-- Listed: you first (with how many you could make now, as "Used in" does),
-- then your other characters by name, CB.MAX at most, each with its
-- profession where that is on file. Every character on file was listed.
-- 0.1.928, the player on seeing it: "same-faction only please, but it's
-- working". A character whose side is on file (what it wrote down when last
-- played, else its race's) and is not yours is left out (CB.Other); one
-- whose side nothing says is still listed, as the Roster's filter does.
-- Another realm's of your side stay.
-- MinimalUIDB.craftedby counts how each note was found: READ IT FIRST.
local CB = { MAX = 4 }
EX.CraftedBy = CB
function CB.Tally(what)
    local db = MinimalUIDB
    if not db then return end
    db.craftedby = type(db.craftedby) == "table" and db.craftedby or {}
    db.craftedby[what] = (db.craftedby[what] or 0) + 1
end
function CB.Index()
    if makeIndex then return makeIndex, makeNames end
    makeIndex, makeNames, makeClass = {}, {}, nil
    CB.side = nil
    local db = MinimalUIDB
    for key, book in pairs(db and type(db.recipes) == "table" and db.recipes or {}) do
        if type(key) == "string" and type(book) == "table" then
            for _, rec in pairs(book) do
                if type(rec) == "table" and type(rec.r) == "table" then
                    local t
                    if num(rec.o) then
                        t = makeIndex[rec.o]
                        if not t then t = {}; makeIndex[rec.o] = t end
                    elseif rec.o == nil and type(rec.n) == "string" and rec.n ~= "" then
                        local k = rec.n:lower()
                        t = makeNames[k]
                        if not t then t = {}; makeNames[k] = t end
                    end
                    if t then t[#t + 1] = { key = key, rec = rec } end
                end
            end
        end
    end
    return makeIndex, makeNames
end
-- The item's name as the game has it now; nil while it is not fetched.
function CB.Name(id)
    local f = C_Item and C_Item.GetItemNameByID
    if type(f) ~= "function" then return nil end
    local ok, n = pcall(f, id)
    if ok and type(n) == "string" and not secret(n) and n ~= "" then return n end
end
-- A character's class colour, where the Roster knows it (this realm's).
function CB.Hex(key)
    local A = ns.Alts
    if not (A and A.Roster and A.ClassHex) then return "|cffdbdbe3" end
    if not makeClass then
        makeClass = {}
        local ok, list = pcall(A.Roster)
        local realm = "-" .. tostring(ns:RealmName())
        for _, e in ipairs(ok and type(list) == "table" and list or {}) do
            if type(e) == "table" and type(e.who) == "string" and type(e.ch) == "table" then
                makeClass[e.who .. realm] = e.ch.c
            end
        end
    end
    return A.ClassHex(makeClass[key])
end
-- Is this character on the other side, by what is on file? (Kept until
-- the recipes change.)
function CB.Other(key)
    local kept = CB.side
    if not kept then kept = {}; CB.side = kept end
    if kept[key] == nil then
        local A = ns.Alts
        local other = false
        if A and A.SideOfKey and A.MySide then
            local ok, mine = pcall(A.MySide)
            local ok2, theirs = pcall(A.SideOfKey, key)
            other = ok and ok2 and type(mine) == "string" and type(theirs) == "string" and mine ~= theirs
        end
        kept[key] = other
    end
    return kept[key]
end
-- Who can make item `id`: { key, who, me, prof, can, guessed }, one per
-- character, you first, then by name; and how many were left out for
-- being on the other side.
function CB.Who(id)
    local byID, byName = CB.Index()
    local me = ns:CharKey()
    local seen, out, left = {}, {}, 0
    local function take(list, guessed)
        for _, m in ipairs(list or {}) do
            local e = seen[m.key]
            if e == nil and m.key ~= me and CB.Other(m.key) then
                seen[m.key] = false
                left = left + 1
            elseif e == false then
                -- (left out already)
            elseif not e then
                e = { key = m.key, who = m.key:match("^(.-)%-") or m.key, me = m.key == me, guessed = guessed, can = 0 }
                seen[m.key] = e
                out[#out + 1] = e
            end
            e = seen[m.key]
            if e and not e.prof and type(m.rec.p) == "string" then e.prof = m.rec.p end
            if e and e.me then
                local can
                for item, need in pairs(m.rec.r) do
                    local k = math.floor(itemCount(item) / math.max(num(need) and need or 1, 1))
                    can = can and math.min(can, k) or k
                end
                if (can or 0) > e.can then e.can = can end
            end
        end
    end
    take(byID[id], false)
    if next(byName) then
        local name = CB.Name(id)
        if name then take(byName[name:lower()], true) end
    end
    table.sort(out, function(a, b)
        if a.me ~= b.me then return a.me end
        return a.who < b.who
    end)
    return out, left
end
function CB.Lines(tip, id)
    local list, left = CB.Who(id)
    if left > 0 and CB.toldLeft ~= id then
        CB.toldLeft = id
        CB.Tally("left out: a character of the other side")
    end
    if #list == 0 then return false end
    tip:AddLine(" ")
    tip:AddLine("Can be crafted by", 0.6, 0.6, 0.65)
    local guessed = false
    for i = 1, math.min(#list, CB.MAX) do
        local e = list[i]
        guessed = guessed or e.guessed
        local left = e.me and "You" or (CB.Hex(e.key) .. e.who .. "|r")
        if e.me and e.can > 0 then
            tip:AddDoubleLine(left, "can make " .. e.can, 0.86, 0.89, 0.94, 0.40, 0.85, 0.45)
        else
            tip:AddDoubleLine(left, e.prof or " ", 0.86, 0.89, 0.94, 0.55, 0.57, 0.63)
        end
    end
    if #list > CB.MAX then tip:AddLine("and " .. (#list - CB.MAX) .. " more", 0.5, 0.5, 0.55) end
    if CB.told ~= id then
        CB.told = id
        CB.Tally(guessed and "shown: by the recipe's name (a record of before 0.1.911)" or "shown: by the item made, as on file")
    end
    return true
end

local madeBuf = {}
function madeLines(tip, id)
    pcall(CB.Lines, tip, id)
    local db = MinimalUIDB
    local mine = db and db.recipes and db.recipes[ns:CharKey()]
    if not mine then return end
    if not useIndex then
        useIndex = {}
        for _, rec in pairs(mine) do
            if type(rec) == "table" and type(rec.r) == "table" then
                for item in pairs(rec.r) do
                    useIndex[item] = useIndex[item] or {}
                    table.insert(useIndex[item], rec)
                end
            end
        end
    end
    local list = useIndex[id]
    if not list then return end
    wipe(madeBuf)
    for _, rec in ipairs(list) do
        local can
        for item, need in pairs(rec.r) do
            local k = math.floor(itemCount(item) / math.max(need, 1))
            can = can and math.min(can, k) or k
        end
        rec.can = can or 0
        madeBuf[#madeBuf + 1] = rec
    end
    table.sort(madeBuf, function(a, b)
        if a.can ~= b.can then return a.can > b.can end
        return tostring(a.n) < tostring(b.n)
    end)
    tip:AddLine(" ")
    tip:AddLine("Used in", 0.6, 0.6, 0.65)
    for i = 1, math.min(#madeBuf, 5) do
        local rec = madeBuf[i]
        if rec.can > 0 then
            tip:AddDoubleLine(rec.n, "can make " .. rec.can, 0.86, 0.89, 0.94, 0.40, 0.85, 0.45)
        else
            tip:AddDoubleLine(rec.n, " ", 0.55, 0.57, 0.63, 1, 1, 1)
        end
    end
    if #madeBuf > 5 then tip:AddLine("and " .. (#madeBuf - 5) .. " more", 0.5, 0.5, 0.55) end
end

-- ── Nearly at a profession's cap ──────────────────────────────────────────
-- A skill-up that leaves a profession within five points of the most its
-- training allows: one pill, once per cap, so you can train before the
-- points stop coming. MinimalUIDB.skillNudge[char][skill] = the cap told.
local PROFS = { 164, 165, 171, 182, 185, 186, 197, 202, 333, 356, 393, 129 }
local function buildNudge()
    local S = _G.C_SkillInfo
    if not (S and S.GetSkillLineInfoByID) then return end
    local function look()
        local db = MinimalUIDB
        if not db then return end
        db.skillNudge = db.skillNudge or {}
        local key = ns:CharKey()
        db.skillNudge[key] = db.skillNudge[key] or {}
        local told = db.skillNudge[key]
        for _, id in ipairs(PROFS) do
            local ok, info = pcall(S.GetSkillLineInfoByID, id)
            if ok and type(info) == "table" and num(info.rank) and num(info.maxRank) and type(info.name) == "string" then
                local rank, max = info.rank, info.maxRank
                if max > 0 and max < 300 and rank < max and max - rank <= 5 and told[id] ~= max then
                    told[id] = max
                    local icon = C_Spell and C_Spell.GetSpellTexture and call(C_Spell.GetSpellTexture, info.name)
                    if secret(icon) then icon = nil end
                    if ns.FloatWarning then
                        ns.FloatWarning(icon or "Interface/Icons/INV_Misc_Book_09", info.name .. " " .. rank .. " / " .. max, "Train soon")
                    end
                end
            end
        end
    end
    local f = CreateFrame("Frame")
    f:RegisterEvent("CHAT_MSG_SKILL")
    f:SetScript("OnEvent", function() C_Timer.After(0.5, function() pcall(look) end) end)
end

-- ── Node memory ───────────────────────────────────────────────────────────
-- Where you have picked herbs and mined ore is remembered (the spot, what
-- it was), and shown on the world map as dots (and, optionally, faintly on
-- the minimap). They are places a node has been, not nodes that are up now.
-- Each kind of ore and herb has its own colour (0.1.528: all ore was amber
-- and every herb green, so tin could not be told from copper), ore is a
-- diamond and a herb a ring, and the world map lists what is on it: click
-- a name there to see only that. Treasure you have opened is kept too
-- (0.1.871: a square, pale gold; see "Treasure" below).
-- MinimalUIDB.nodes[instance] = { { x, y, kind, name }, ... }; a node
-- within 15 yards of one already known is the same node.
local NODE_SPELL = { ["Mining"] = "ore", ["Herb Gathering"] = "herb", ["Herbalism"] = "herb" }
local NODE_TINT = { ore = { 0.95, 0.72, 0.32 }, herb = { 0.50, 0.85, 0.45 }, treasure = { 1.00, 0.86, 0.42 } }
-- (0.1.871) The lists under the map, in the player's order: "multiple
-- flyouts for herbs, mineral deposits, and treasure". A kind of node not
-- named here counts with the deposits (as its colour always has).
local NODE_CATS = {
    { kind = "herb", label = "Herbs" },
    { kind = "ore", label = "Deposits" },
    { kind = "treasure", label = "Treasure" },
}
local NODE_CAT = { herb = 1, ore = 2, treasure = 3 }
local NODE_WORD = { herb = "Herb", ore = "Ore", treasure = "Treasure" }
-- By a word in the node's name, first match wins (so "dark iron" is ahead
-- of "iron"). A name not here (another language, a new node) gets its
-- kind's plain colour above.
local NODE_HUES = {
    ore = {
        { "dark iron", 0.80, 0.30, 0.24 }, { "truesilver", 0.62, 0.95, 0.88 }, { "copper", 0.90, 0.52, 0.28 },
        { "tin", 0.74, 0.86, 0.96 }, { "silver", 1.00, 1.00, 1.00 }, { "iron", 0.56, 0.60, 0.70 },
        { "gold", 1.00, 0.84, 0.22 }, { "mithril", 0.42, 0.72, 1.00 }, { "thorium", 0.40, 0.88, 0.52 },
        { "incendicite", 1.00, 0.45, 0.18 }, { "bloodstone", 0.78, 0.16, 0.22 }, { "indurium", 0.70, 0.55, 0.90 },
    },
    herb = {
        { "silversage", 0.82, 0.88, 0.94 }, { "golden sansam", 1.00, 0.76, 0.28 }, { "black lotus", 0.50, 0.38, 0.62 },
        { "purple lotus", 0.72, 0.40, 0.92 }, { "peacebloom", 0.98, 0.96, 0.84 }, { "silverleaf", 0.66, 0.90, 0.80 },
        { "earthroot", 0.76, 0.56, 0.36 }, { "mageroyal", 0.92, 0.46, 0.78 }, { "briarthorn", 0.60, 0.74, 0.26 },
        { "stranglekelp", 0.22, 0.68, 0.62 }, { "bruiseweed", 0.60, 0.52, 0.90 }, { "steelbloom", 0.64, 0.72, 0.82 },
        { "grave moss", 0.46, 0.58, 0.42 }, { "kingsblood", 0.94, 0.34, 0.34 }, { "liferoot", 0.40, 0.88, 0.44 },
        { "fadeleaf", 0.58, 0.76, 0.72 }, { "goldthorn", 0.96, 0.82, 0.34 }, { "whisker", 0.70, 0.80, 0.98 },
        { "wintersbite", 0.80, 0.93, 1.00 }, { "firebloom", 1.00, 0.50, 0.22 }, { "sungrass", 0.96, 0.92, 0.44 },
        { "blindweed", 0.58, 0.46, 0.64 }, { "mushroom", 0.74, 0.86, 0.92 }, { "gromsblood", 0.78, 0.20, 0.26 },
        { "arthas", 0.66, 0.56, 0.98 }, { "dreamfoil", 0.48, 0.80, 0.98 }, { "plaguebloom", 0.68, 0.78, 0.24 },
        { "icecap", 0.74, 0.96, 1.00 },
    },
    treasure = {}, -- (one colour: a "Silver-bound" chest is not silver ore)
}
local hueOf = {} -- name -> its row above, or false
local function nodeTint(n)
    local name = n[4]
    if type(name) == "string" then
        local h = hueOf[name]
        if h == nil then
            h = false
            local low = name:lower()
            for _, row in ipairs(NODE_HUES[n[3]] or NODE_HUES.ore) do
                if low:find(row[1], 1, true) then h = row break end
            end
            hueOf[name] = h
        end
        if h then return h[2], h[3], h[4] end
    end
    local c = NODE_TINT[n[3]] or NODE_TINT.ore
    return c[1], c[2], c[3]
end
-- What a node is called in the list on the map, and what "only this" is
-- kept as (EX.db.nodeOnly).
local function nodeKey(n) return type(n[4]) == "string" and n[4] or NODE_WORD[n[3]] or "Ore" end
-- (0.1.863) Reported with a picture of the map: three pills on the band
-- and none for a herb with nine rings on that very map. The band had room
-- for three of the map's six kinds, and the rest were dropped without a
-- word; a last pill, "N more", was made to stand for what did not fit.
-- (0.1.870) The player, having used that list: "let's change this so that
-- none of the node pills are shown; i like the flyout only, with a node
-- pill only shown if it's selected from the list". So there is ONE pill,
-- "N kinds", which opens the list of every kind on the map; a kind picked
-- there is shown alone and gets a pill (the only kind pill there ever
-- is; a click on it brings everything back), and the list pill beside it
-- then says "N more".
-- (0.1.871) The player again: "let's sort it instead by multiple flyouts
-- for herbs, mineral deposits, and treasure". So a list pill for each of
-- those that has something on the open map (NODE_CATS), each with every
-- kind of its sort, the one looked at alone included (in the accent's
-- colour; picking it again brings everything back, as a click on its pill
-- does). The kind's own pill stands AFTER the list pills, so those do not
-- move under the mouse when a kind is picked.
local NODE_GAP = 6
local NODE_RING, NODE_DIAMOND, NODE_SQUARE = MEDIA .. "micro_node.tga", MEDIA .. "micro_node_ore.tga", MEDIA .. "micro_node_chest.tga"
local function nodePath(kind) return kind == "ore" and NODE_DIAMOND or kind == "treasure" and NODE_SQUARE or NODE_RING end
local function nodeTex(tex, kind)
    local path = nodePath(kind)
    if tex.__path == path then return end
    tex.__path = path
    -- (Where the game does not have the diamond's or the square's file,
    -- the ring stands in.)
    if tex:SetTexture(path) == false then tex:SetTexture(NODE_RING) end
end
local nodeOnlyRev = 0
local YARDS_OUT = { 466.67, 400, 333.33, 266.67, 200, 133.33 }
local YARDS_IN = { 300, 240, 180, 120, 80, 50 }
local function playerPos()
    if not UnitPosition then return end
    local ok, y, x, _, inst = pcall(UnitPosition, "player")
    if ok and num(x) and num(y) and num(inst) then return x, y, inst end
end
-- The remembered nodes on the world map: a dot for each, on whichever map
-- is open (zone or continent), green for herbs and amber for ore; hover one
-- for what it was. The game turns a place in the world into a place on the
-- open map (C_Map.GetMapPosFromWorldPos); that is done once per map and
-- kept until the map or the list changes.
local nodeRev = 0
-- THE MARKS TAKE NO MOUSE (0.1.914). Reported: "i need to be able to click
-- through the gathering node icons on the map, it's very difficult to find
-- empty space to zoom in to a zone on the map when there's a lot of nodes
-- there". Read in the game's map code: a zone lights up and is named only
-- while the map's own canvas is what the mouse is on
-- (MapCanvasMixin:IsCanvasMouseFocus = ScrollContainer:IsMouseMotionFocus);
-- a mark that takes the mouse, even one that lets clicks through as ours
-- did, is something else under the mouse, so over a mark no zone lit up.
-- A mark is a picture and nothing more now; what it says is found by
-- asking the map where the cursor is, twenty times a second while it is up.
-- (the mark whose middle is nearest the cursor, within its own half-width;
-- places are parts of the canvas, cw and ch the canvas's size)
function EX.NodeUnder(pool, n, cx, cy, cw, ch)
    local best, bd
    for i = 1, n do
        local d = pool[i]
        if d and d.px and d.half then
            local dx, dy = (d.px - cx) * cw, (d.py - cy) * ch
            local dd = dx * dx + dy * dy
            if dd <= d.half * d.half and (not bd or dd < bd) then best, bd = d, dd end
        end
    end
    return best
end
-- (is the bare map what the mouse is on: not a pin of the game's, not a
-- pill of ours, not a window lying over it. The answer and how it was got.)
function EX.NodeMouse(sc)
    if not sc then return false end
    if sc.IsMouseMotionFocus then
        local ok, on = pcall(sc.IsMouseMotionFocus, sc)
        if ok then return on == true, "focus" end
    end
    local ok, on = pcall(sc.IsMouseOver, sc)
    return ok and on == true, "box"
end
local function buildNodeMap(db)
    local WM = _G.WorldMapFrame
    if not (WM and WM.GetMapID and C_Map and C_Map.GetMapPosFromWorldPos and CreateVector2D) then return end
    local canvas = (WM.ScrollContainer and WM.ScrollContainer.Child) or (WM.GetCanvas and WM:GetCanvas())
    if not canvas then return end
    local layer = CreateFrame("Frame", nil, canvas)
    layer:SetAllPoints()
    layer:SetFrameLevel(canvas:GetFrameLevel() + 2000)
    local pool, placed = {}, {}
    local function dotAt(i)
        local d = pool[i]
        if not d then
            d = CreateFrame("Frame", nil, layer)
            d.tex = d:CreateTexture(nil, "OVERLAY")
            d.tex:SetAllPoints()
            -- (no mouse at all: "THE MARKS TAKE NO MOUSE" above)
            d:EnableMouse(false)
            pool[i] = d
        end
        return d
    end
    -- What the mark under the cursor says. `live` = how many marks are up,
    -- `tipOn` = the one whose tooltip is ours to take down.
    local live, tipOn, tipSaid = 0, nil, {}
    local function tipNote(what, once)
        if once and tipSaid[what] then return end
        tipSaid[what] = true
        if not MinimalUIDB then return end
        local t = MinimalUIDB.nodetip
        if type(t) ~= "table" then
            t = {}
            MinimalUIDB.nodetip = t
        end
        t[what] = (t[what] or 0) + 1
    end
    local function tipOff()
        local d = tipOn
        tipOn = nil
        if d and GameTooltip:IsOwned(d) then GameTooltip:Hide() end
    end
    local function hover()
        local d
        local on, how = false, nil
        if live > 0 then on, how = EX.NodeMouse(WM.ScrollContainer) end
        if on then
            if how == "box" then tipNote("what the mouse is on can't be asked here: gone by the map's box", true) end
            local cx, cy = call(WM.GetNormalizedCursorPosition, WM)
            local cw, ch = canvas:GetSize()
            if num(cx) and num(cy) and num(cw) and num(ch) then
                d = EX.NodeUnder(pool, live, cx, cy, cw, ch)
            else
                tipNote("the map would not say where the cursor is", true)
            end
        end
        if d == tipOn then return end
        tipOff()
        if not d then return end
        tipOn = d
        GameTooltip:SetOwner(d, "ANCHOR_RIGHT")
        GameTooltip:SetText(d.name or NODE_WORD[d.kind] or "Ore", 1, 1, 1)
        GameTooltip:AddLine(d.kind == "treasure" and "You opened one here before." or "You gathered here before.", 0.7, 0.7, 0.75)
        GameTooltip:Show()
        tipNote("a mark's tooltip shown")
    end
    -- What is on the open map: a pill for herbs, one for deposits and one
    -- for treasure, each opening the list of its kinds with their colour
    -- and how many. Pick one to see only that (larger, brighter); it gets
    -- a pill, and a click on that brings everything back.
    local host = WM.ScrollContainer or WM
    -- (On the map's footer band, in a row, where there is one: 0.1.635.)
    local okF, foot = pcall(ns.MapFooter)
    foot = okF and foot or nil
    local hidePill
    local footOn = foot and foot.IsOn() or false -- (off in the full-screen map: back over the corner)
    local holder = CreateFrame("Frame", nil, foot and WM or host)
    holder:SetAllPoints()
    holder:SetFrameLevel(math.min(9000, canvas:GetFrameLevel() + 2600))
    local counts, order = {}, {}
    local cats, one = {}, nil -- (the list pills, by NODE_CATS; the pill of the kind looked at alone)
    local lone = { n = 0, node = { 0, 0, "ore" } } -- (that kind, where this map has none of it)
    local function byName(x, y) return x.key < y.key end
    -- (a click on the kind's own pill: everything again)
    local function oneClick()
        EX.db.nodeOnly, EX.db.nodeOnlyKind = nil, nil
        nodeOnlyRev = nodeOnlyRev + 1
    end
    -- (a kind picked from a list: only that, and it gets the pill; the
    -- one already looked at, picked again: everything)
    local function pickKind(key)
        if EX.db.nodeOnly == key then return oneClick() end
        local c = counts[key]
        EX.db.nodeOnly = key
        EX.db.nodeOnlyKind = c and c.node[3] or nil
        nodeOnlyRev = nodeOnlyRev + 1
    end
    local function catClick(self)
        if ns.OpenMenu then ns.OpenMenu(self, self.opts, EX.db.nodeOnly, pickKind, 150, true, true) end
    end
    local function closeLists()
        if not ns.CloseMenuOf then return end
        for i = 1, #NODE_CATS do
            if cats[i] then ns.CloseMenuOf(cats[i]) end
        end
    end
    holder:SetScript("OnHide", closeLists)
    -- (a pill with a node's mark at its left end)
    local function marked(label, click)
        local r = ns.Pill(holder, label, click, { h = 18, font = 10, pad = 36, ring = true, dimIdle = true })
        r.__muiSkin = true
        r.dot = r:CreateTexture(nil, "OVERLAY")
        r.dot:SetSize(13, 13)
        r.dot:SetPoint("LEFT", 5, 0)
        r.fs:ClearAllPoints()
        r.fs:SetPoint("CENTER", 7, 0)
        return r
    end
    -- (a list pill with its word, or short of room its mark alone)
    local function wordOf(p, bare)
        if p.bare == bare then return end
        p.bare = bare
        p:SetLabel(bare and "" or p.word)
        p.dot:ClearAllPoints()
        if bare then p.dot:SetPoint("CENTER", 0, 0) else p.dot:SetPoint("LEFT", 5, 0) end
    end
    local function after(p, prev, k, lines)
        p:ClearAllPoints()
        if not footOn then p:SetPoint("BOTTOMLEFT", host, "BOTTOMLEFT", 10, 38 + 26 + (lines - k) * 21)
        elseif not prev then p:SetPoint("LEFT", foot, "LEFT", 12, 0)
        else p:SetPoint("LEFT", prev, "RIGHT", prev == hidePill and 10 or NODE_GAP, 0) end
        p:Show()
    end
    local function legend()
        wipe(counts); wipe(order)
        for i = 3, #placed, 3 do
            local n = placed[i]
            local k = nodeKey(n)
            local c = counts[k]
            if not c then c = { n = 0, node = n, key = k }; counts[k] = c; order[#order + 1] = c end
            c.n = c.n + 1
        end
        table.sort(order, byName)
        -- Every kind on the map is a line of its sort's list.
        for i = 1, #NODE_CATS do
            local p = cats[i]
            if not p then
                local cat = NODE_CATS[i]
                p = marked(cat.label, catClick)
                p.word, p.bare, p.opts = cat.label, false, {}
                nodeTex(p.dot, cat.kind)
                local t = NODE_TINT[cat.kind]
                p.dot:SetVertexColor(t[1], t[2], t[3])
                cats[i] = p
            end
            p.n = 0
        end
        for i = 1, #order do
            local c = order[i]
            local p = cats[NODE_CAT[c.node[3]] or NODE_CAT.ore]
            p.n = p.n + 1
            local o = p.opts[p.n]
            if not o then o = {}; p.opts[p.n] = o end
            o.key, o.label = c.key, c.key .. "  " .. c.n
            -- (0.1.869, asked for: "icons as well in the flyout so that i
            -- can tell what's what without clicking on it") the kind's
            -- mark in its colour, as on its pill and on the map
            o.icon, o.iconElse = nodePath(c.node[3]), NODE_RING
            o.tint = o.tint or {}
            o.tint[1], o.tint[2], o.tint[3] = nodeTint(c.node)
        end
        local lists = 0
        for i = 1, #NODE_CATS do
            local p = cats[i]
            for k = #p.opts, p.n + 1, -1 do p.opts[k] = nil end
            if p.n > 0 then lists = lists + 1 end
        end
        -- The one kind being looked at is the only one with a pill.
        local only = EX.db.nodeOnly
        local oc = only and counts[only] or nil
        if only and not oc then -- (asked for, none on this map: say so)
            oc = lone
            lone.key, lone.node[3], lone.node[4] = only, EX.db.nodeOnlyKind or "ore", only
        end
        if oc then
            if not one then one = marked("", oneClick) end
            one.key, one.kind = oc.key, oc.node[3]
            nodeTex(one.dot, oc.node[3])
            one.dot:SetVertexColor(nodeTint(oc.node))
            one:SetLabel(oc.key .. "  " .. oc.n)
            one.selected = true
            one:Repaint()
        end
        -- On the band the row ends before the coordinates on its right:
        -- where the words would not fit, the list pills keep their marks.
        local bare = false
        if footOn then
            local room = (host:GetWidth() or 600) - 250 - (hidePill and hidePill:GetWidth() or 90)
            local wide = oc and ((one:GetWidth() or 80) + NODE_GAP) or 0
            for i = 1, #NODE_CATS do
                local p = cats[i]
                if p.n > 0 then
                    wordOf(p, false)
                    wide = wide + (p:GetWidth() or 60) + NODE_GAP
                end
            end
            bare = wide > room
        end
        -- hide pill, the lists, the kind's pill; with no band a column,
        -- the kind's pill on top
        local prev, k = hidePill, 0
        for i = 1, #NODE_CATS do
            local p = cats[i]
            if p.n > 0 then
                k = k + 1
                wordOf(p, bare)
                after(p, prev, k, lists)
                prev = p
            else
                p:Hide()
            end
        end
        if oc then after(one, prev, 0, lists)
        elseif one then one:Hide() end
        -- (a list left open speaks of the map of before)
        closeLists()
        if MinimalUIDB and type(MinimalUIDB.nodemap) == "table" then
            local m = MinimalUIDB.nodemap
            m.kinds, m.pills, m.lists, m.bare = #order, oc and 1 or 0, lists, bare or nil
        end
    end
    local lastMap, lastRev, lastScale, lastW, lastOnly
    local function place()
        local mapID = WM:GetMapID()
        local cw, ch = canvas:GetSize()
        local scale = canvas:GetScale()
        if not (num(mapID) and num(cw) and cw > 0 and num(scale) and scale > 0) then return end
        if mapID ~= lastMap or nodeRev ~= lastRev then
            lastMap, lastRev, lastW = mapID, nodeRev, nil
            wipe(placed)
            local seenAny = 0
            for inst, list in pairs(db.nodes) do
                for _, n in ipairs(list) do
                    seenAny = seenAny + 1
                    local ok, _, pos = pcall(C_Map.GetMapPosFromWorldPos, inst, CreateVector2D(n[2], n[1]), mapID)
                    if ok and pos and pos.GetXY then
                        local px, py = pos:GetXY()
                        if num(px) and num(py) and px > 0 and px < 1 and py > 0 and py < 1 and #placed < 900 then
                            placed[#placed + 1] = px
                            placed[#placed + 1] = py
                            placed[#placed + 1] = n
                        end
                    end
                end
            end
            if MinimalUIDB then MinimalUIDB.nodemap = { map = mapID, known = seenAny, shown = #placed / 3 } end
            lastOnly = nil
        end
        if nodeOnlyRev ~= lastOnly then
            lastOnly, lastW = nodeOnlyRev, nil
            pcall(legend)
        end
        if cw == lastW and scale == lastScale then return end
        lastW, lastScale = cw, scale
        -- The canvas grows as you zoom in: the dots keep their size on screen.
        local only = EX.db.nodeOnly
        local size = (only and 26 or 20) / scale -- (the ring's width; the dot inside is about 6)
        local used = 0
        for i = 1, #placed, 3 do
            local n = placed[i + 2]
            if not only or nodeKey(n) == only then
                used = used + 1
                local d = dotAt(used)
                local r, g, b = nodeTint(n)
                d.kind, d.name = n[3], n[4]
                nodeTex(d.tex, n[3])
                d.tex:SetVertexColor(r, g, b, only and 1 or 0.8)
                d:SetSize(size, size)
                d:ClearAllPoints()
                d:SetPoint("CENTER", canvas, "TOPLEFT", placed[i] * cw, -placed[i + 1] * ch)
                d.px, d.py, d.half = placed[i], placed[i + 1], size / 2
                d:Show()
            end
        end
        for i = used + 1, #pool do pool[i]:Hide() end
        -- (a mark may stand for another node now: its tooltip is asked for anew)
        live = used
        tipOff()
    end
    local acc, hacc = 1, 0
    layer:SetScript("OnUpdate", function(_, dt)
        acc, hacc = acc + dt, hacc + dt
        if acc >= 0.25 then
            acc = 0
            pcall(place)
        end
        if hacc >= 0.05 then
            hacc = 0
            if ns.Timed then ns.Timed("map marks: the one under the mouse", pcall, hover) else pcall(hover) end
        end
    end)
    layer:SetScript("OnHide", tipOff)
    -- On the map itself, a pill to hide them and bring them back (it names
    -- what a click will do). Kept between sessions.
    local pill
    local function sync()
        local on = EX.db.nodesShown ~= false
        layer:SetShown(on)
        holder:SetShown(on)
        if on then acc = 1 end
        if pill then pill:SetLabel(on and "Hide nodes" or "Show nodes") end
    end
    if ns.Pill then
        pill = ns.Pill(foot and WM or host, "Hide nodes", function()
            EX.db.nodesShown = EX.db.nodesShown == false
            sync()
        end, { h = 20, font = 10, pad = 18, ring = true, dimIdle = true })
        pill.__muiSkin = true -- (the map's skin pass leaves it alone)
        -- (One row up: the map's coordinates sit in this corner.)
        pill:SetFrameLevel(math.min(9000, canvas:GetFrameLevel() + 2600))
        hidePill = pill
        local function seatPill()
            pill:ClearAllPoints()
            if footOn then pill:SetPoint("LEFT", foot, "LEFT", 12, 0)
            else pill:SetPoint("BOTTOMLEFT", host, "BOTTOMLEFT", 10, 38) end
        end
        seatPill()
        if foot then
            foot.modeHooks[#foot.modeHooks + 1] = function(on)
                footOn = on
                seatPill()
                pcall(legend)
            end
        end
    end
    sync()
end

-- A node goes on file: one within 15 yards of one of its sort already
-- known is the same node (and takes the name, if it had none).
local function noteNode(db, x, y, inst, kind, name)
    local list = db.nodes[inst]
    if not list then list = {}; db.nodes[inst] = list end
    for _, n in ipairs(list) do
        if n[3] == kind and (n[1] - x) ^ 2 + (n[2] - y) ^ 2 < 15 * 15 then
            if name then n[4] = name end
            return false
        end
    end
    list[#list + 1] = { math.floor(x * 10) / 10, math.floor(y * 10) / 10, kind, name }
    return true
end

-- Treasure (0.1.871). Asked for with the lists: "herbs, mineral deposits,
-- and treasure". Until now a node was kept only when Mining or herb
-- gathering came off, so there was no treasure to list. What a chest IS
-- on this game is not written anywhere an addon can read, so it is taken
-- from what happens, and nothing from another game but one spell's name:
--   1. a cast of yours named "Opening..." comes off (this game has
--      "Opening" and "Opening - No Text": both were in the saved tally of
--      spells cast); what it was cast on is the thing's name, as for a herb;
--   2. within TR.WINDOW seconds a loot window opens whose things come from
--      an OBJECT of the world (the loot's source is a "GameObject", not a
--      creature or an item), and it is not a fishing catch;
--   3. something in it is not a quest's thing (a quest's crate is opened
--      the same way; it is not treasure).
-- NOT KNOWN until a chest has been opened: that a chest's opening is such
-- a cast here. MinimalUIDB.treasure says what happened: `n` counts each
-- outcome in words, `list` is the last twelve kept ("name (spell)"), and
-- `after` the casts that came before an object's loot that was NOT kept
-- (so the spell a chest does use can be read there).
local TR = { WINDOW = 5, keep = {} }
EX.Treasure = TR
function TR.Say(what)
    local db = MinimalUIDB
    if type(db) ~= "table" then return end
    local t = db.treasure
    if type(t) ~= "table" then t = {}; db.treasure = t end
    if type(t.n) ~= "table" then t.n = {} end
    t.n[what] = (t.n[what] or 0) + 1
    return t
end
-- Every cast of yours that came off: its name, the sort of node it
-- gathers (or nil), what it was cast on.
function TR.Cast(sname, kind, target, now)
    if kind then TR.nodeAt = now return end -- (a herb's or a deposit's loot is its own)
    TR.last, TR.lastAt = sname, now
    if not sname:find("^Opening") then return end
    local x, y, inst = playerPos()
    if not x then TR.open = nil TR.Say("an opening cast where the place can't be read") return end
    local o = TR.keep
    o.t, o.spell, o.name, o.x, o.y, o.inst = now, sname, target, x, y, inst
    TR.open = o
end
-- A loot window opens: where the treasure is and what it is called, or
-- nothing.
function TR.Loot(now)
    local n = call(GetNumLootItems) -- (`call` answers nothing where the game has no such call)
    if not num(n) or secret(n) then return end
    local object, worth = false, false
    for slot = 1, n do
        local src = call(GetLootSourceInfo, slot)
        if type(src) == "string" and not secret(src) and src:find("^GameObject") then
            object = true
            local _, _, _, _, _, _, quest = call(GetLootSlotInfo, slot)
            if secret(quest) or not quest then worth = true end
        end
    end
    if not object then return end
    if IsFishingLoot and call(IsFishingLoot) then return end
    if TR.nodeAt and now - TR.nodeAt <= TR.WINDOW then return end
    local o = TR.open
    TR.open = nil
    if not o or now - o.t > TR.WINDOW then
        local t = TR.Say("an object's loot with no opening cast before it")
        if t then
            local cast = (TR.lastAt and now - TR.lastAt <= TR.WINDOW) and TR.last or "no cast"
            if type(t.after) ~= "table" then t.after = {} end
            local names = 0
            for _ in pairs(t.after) do names = names + 1 end
            if t.after[cast] or names < 12 then t.after[cast] = (t.after[cast] or 0) + 1 end
        end
        return
    end
    if not worth then TR.Say("left out: only a quest's things in it") return end
    local t = TR.Say(o.name and "kept" or "kept, its name not known")
    if t then
        if type(t.list) ~= "table" then t.list = {} end
        t.list[#t.list + 1] = (o.name or "?") .. " (" .. o.spell .. ")"
        while #t.list > 12 do table.remove(t.list, 1) end
    end
    return o.x, o.y, o.inst, o.name
end

local function buildNodes()
    local db = MinimalUIDB
    if not (db and Minimap) then return end
    db.nodes = db.nodes or {}
    local sent = {}
    local ev = CreateFrame("Frame")
    pcall(ev.RegisterUnitEvent, ev, "UNIT_SPELLCAST_SENT", "player")
    pcall(ev.RegisterUnitEvent, ev, "UNIT_SPELLCAST_SUCCEEDED", "player")
    pcall(ev.RegisterEvent, ev, "LOOT_OPENED")
    local dirty = true
    ev:SetScript("OnEvent", function(_, e, _, a2, a3, a4)
        if e == "LOOT_OPENED" then
            local ok, x, y, inst, name = pcall(TR.Loot, GetTime())
            if ok and x and noteNode(db, x, y, inst, "treasure", name) then
                dirty = true
                nodeRev = nodeRev + 1
            end
            return
        end
        if e == "UNIT_SPELLCAST_SENT" then
            -- (unit, target, castGUID, spellID): the target is the node's name.
            if not secret(a3) and type(a3) == "string" then
                sent.guid, sent.name = a3, (not secret(a2) and type(a2) == "string") and a2 or nil
            end
            return
        end
        -- (unit, castGUID, spellID)
        local spellID = a3
        if not num(spellID) then return end
        local sname = C_Spell and C_Spell.GetSpellName and call(C_Spell.GetSpellName, spellID)
        if type(sname) ~= "string" or secret(sname) then return end
        local kind = NODE_SPELL[sname]
        local name = (not secret(a2) and a2 == sent.guid) and sent.name or nil
        pcall(TR.Cast, sname, kind, name, GetTime())
        if not kind then return end
        local x, y, inst = playerPos()
        if not x then return end
        if noteNode(db, x, y, inst, kind, name) then
            dirty = true
            nodeRev = nodeRev + 1
        end
    end)

    pcall(buildNodeMap, db)
    -- On the minimap too, if asked for (off by default: the minimap shows
    -- live nodes itself while you are tracking them).
    if EX.db.nodesMini ~= true then return end
    local layer = CreateFrame("Frame", nil, Minimap)
    layer:SetAllPoints()
    layer:SetFrameLevel(Minimap:GetFrameLevel() + 2)
    local pool = {}
    local function dotAt(i)
        local d = pool[i]
        if not d then
            d = layer:CreateTexture(nil, "OVERLAY")
            d:SetTexture(MEDIA .. "circle.tga")
            d:SetSize(5, 5)
            pool[i] = d
        end
        return d
    end
    local lx, ly, lz, lf, lr
    local acc = 0
    layer:SetScript("OnUpdate", function(_, dt)
        acc = acc + dt
        if acc < 0.15 then return end
        acc = 0
        local x, y, inst = playerPos()
        local used = 0
        local list = x and db.nodes[inst]
        if list and #list > 0 then
            local zoom = Minimap:GetZoom()
            local rotate = GetCVar and GetCVar("rotateMinimap") == "1"
            local facing = rotate and GetPlayerFacing and GetPlayerFacing() or 0
            if secret(facing) or type(facing) ~= "number" then facing = 0 end
            if not dirty and x == lx and y == ly and zoom == lz and facing == lf and nodeOnlyRev == lr then return end
            dirty, lx, ly, lz, lf, lr = false, x, y, zoom, facing, nodeOnlyRev
            -- (The map's "only this" holds here too.)
            local only = EX.db.nodeOnly
            local indoors = IsIndoors and IsIndoors()
            local yards = ((indoors and YARDS_IN or YARDS_OUT)[(num(zoom) and zoom or 0) + 1] or 466.67) / 2
            local half = Minimap:GetWidth() / 2
            local sin, cos = math.sin(facing), math.cos(facing)
            local reach = (yards * 0.94) ^ 2
            for _, n in ipairs(list) do
                local dx, dy = x - n[1], y - n[2]
                if dx * dx + dy * dy < reach and (not only or nodeKey(n) == only) then
                    if rotate then dx, dy = dx * cos - dy * sin, dx * sin + dy * cos end
                    used = used + 1
                    local d = dotAt(used)
                    local r, g, b = nodeTint(n)
                    d:SetVertexColor(r, g, b, only and 0.95 or 0.7)
                    d:SetSize(only and 7 or 5, only and 7 or 5)
                    d:ClearAllPoints()
                    d:SetPoint("CENTER", Minimap, "CENTER", dx / yards * half, -dy / yards * half)
                    d:Show()
                    if used >= 60 then break end
                end
            end
        else
            if lx == nil and not dirty then return end
            lx, dirty = nil, false
        end
        for i = used + 1, #pool do pool[i]:Hide() end
    end)
end

-- ── Flight timer ──────────────────────────────────────────────────────────
-- How long each flight takes is learned from your own flights (from where,
-- to where, seconds: MinimalUIDB.flights["From|To"]). On a flight you have
-- taken before, a pill bar low on the screen counts it down; on a new one
-- it shows the time flown so far.
--
-- The timer bars (flight, breath, fatigue) share one stack, low and in the
-- middle, growing upwards: the top of the screen is kept clear. Each is a
-- pill bar with its word above it on the left and the time on the right.
local TIMER_W, TIMER_H = 208, 13
local timerHolder, timerBars = nil, {}
local function timerLayout()
    local n = 0
    for i = 1, #timerBars do
        local b = timerBars[i]
        if b:IsShown() then
            b:ClearAllPoints()
            b:SetPoint("BOTTOM", timerHolder, "BOTTOM", 0, n * (TIMER_H + 20))
            n = n + 1
        end
    end
end
local function timerBar()
    if not timerHolder then
        timerHolder = CreateFrame("Frame", "MeniscusMirror", UIParent)
        timerHolder:SetSize(TIMER_W, 1)
        timerHolder:SetPoint("BOTTOM", UIParent, "BOTTOM", 0, 290)
        -- With nothing targeted (0.1.615) the room over the map, where the
        -- target's frame and portrait would be, is empty: the stack comes
        -- down into it, to just over where your cast bar shows, and goes
        -- back up when you take a target. It glides, a quarter second.
        local HIGH, y, goal = 290, 290, 290
        local function low()
            local dome = _G.MinimalUI_MinimapDome
            local top = dome and dome:IsShown() and dome:GetTop()
            if type(top) ~= "number" or secret(top) then return HIGH end
            local at = top * dome:GetEffectiveScale() / UIParent:GetEffectiveScale() + 30
            return at < HIGH and at or HIGH
        end
        local mover = CreateFrame("Frame", nil, timerHolder)
        mover:Hide()
        mover:SetScript("OnUpdate", function(self, dt)
            local k = 1 - math.exp(-dt / 0.08)
            y = y + (goal - y) * k
            if math.abs(goal - y) < 0.5 then y = goal; self:Hide() end
            timerHolder:SetPoint("BOTTOM", UIParent, "BOTTOM", 0, y)
        end)
        -- (0.1.805, seen in a screenshot: underwater against a caster the
        -- breath bar lay across the target's cast bar. In the target strip
        -- that bar sits on top of the target's health pill, which reaches
        -- to just about where the stack rests. With a target the stack
        -- now rests clear of that bar's place, casting or not, so it does
        -- not jump as casts start. Where the cast bar is somewhere else
        -- (the other layout hangs it under the frame) nothing changes.)
        local function high()
            local CB = ns.modules.CastBars
            local h = CB and CB.target
            if not h then return HIGH end
            local ok, top, cx, w, hh = pcall(function() return h:GetTop(), (h:GetCenter()), h:GetWidth(), h:GetHeight() end)
            if not ok then return HIGH end
            if top == nil or cx == nil then
                -- (the bar is hidden between casts: should it have no place
                -- of its own then, its place is worked out from what it
                -- hangs on, three over the health pill)
                local par = h:GetParent()
                local pill = par and (par.healthPill or par)
                local ok2, pt, pc = pcall(function() return pill:GetTop(), (pill:GetCenter()) end)
                if ok2 and type(pt) == "number" and not secret(pt) and type(hh) == "number" and not secret(hh) then
                    top, cx = pt + 3 + hh, pc
                end
            end
            -- (not ipairs over a list of them: that stops at the first nil)
            local function known(v) return type(v) == "number" and not secret(v) end
            if not (known(top) and known(cx) and known(w) and known(hh)) then return HIGH end
            local k = h:GetEffectiveScale() / UIParent:GetEffectiveScale()
            top, cx, w, hh = top * k, cx * k, w * k, hh * k
            local mid = UIParent:GetWidth() / 2
            if math.abs(cx - mid) >= (TIMER_W + w) / 2 then return HIGH end -- (not under the stack)
            -- (the stack: from HIGH up, a bar and its words per timer)
            if top + 8 > HIGH and top - hh < HIGH + 3 * (TIMER_H + 20) then return math.floor(top + 8.5) end
            return HIGH
        end
        local function aim()
            local has = UnitExists("target")
            goal = (secret(has) or has) and high() or low()
            if goal ~= y then mover:Show() end
        end
        local tf = CreateFrame("Frame")
        tf:RegisterEvent("PLAYER_TARGET_CHANGED")
        tf:RegisterEvent("PLAYER_ENTERING_WORLD")
        tf:SetScript("OnEvent", function() C_Timer.After(0, aim) end)
        C_Timer.After(1, aim)
    end
    local b = ns:CreatePillBar(timerHolder, TIMER_W, TIMER_H)
    b.label = ns:CreateText(b, 11, T.text)
    b.label:SetPoint("BOTTOMLEFT", b, "TOPLEFT", 6, 3)
    b.left = ns:CreateText(b, 11, T.textDim)
    b.left:SetPoint("BOTTOMRIGHT", b, "TOPRIGHT", -6, 3)
    for _, fs in ipairs({ b.label, b.left }) do
        fs:SetShadowOffset(1, -1)
        fs:SetShadowColor(0, 0, 0, 0.9)
    end
    b:Hide()
    timerBars[#timerBars + 1] = b
    return b
end

local function buildFlight()
    local db = MinimalUIDB
    if not db then return end
    db.flights = db.flights or {}
    local bar = timerBar()
    bar.bar:SetStatusBarColor(0.80, 0.86, 0.95)
    bar.bar:SetMinMaxValues(0, 1)
    local label, left = bar.label, bar.left
    local shownSec
    local src, dst, started, known, key
    local function clock(s)
        s = math.max(0, math.floor(s + 0.5))
        return string.format("%d:%02d", math.floor(s / 60), s % 60)
    end
    local onTaxi, finish
    local poll = 0
    -- "Request stop" (0.1.616): the game's own button for landing at the
    -- next flight point is a red arrow on a wooden square, out on the
    -- field. Ours is a small round one at the end of the timer, and the
    -- game's is faded out for the length of the flight.
    local M = "Interface/AddOns/Meniscus/Media/"
    local stop = CreateFrame("Button", nil, bar)
    stop:SetSize(20, 20)
    stop:SetPoint("LEFT", bar, "RIGHT", 8, 0)
    local rim = stop:CreateTexture(nil, "ARTWORK", nil, 0)
    rim:SetTexture(M .. "circle.tga"); rim:SetAllPoints()
    local disc = stop:CreateTexture(nil, "ARTWORK", nil, 1)
    disc:SetTexture(M .. "circle.tga")
    disc:SetPoint("TOPLEFT", 1.5, -1.5); disc:SetPoint("BOTTOMRIGHT", -1.5, 1.5)
    local arrow = stop:CreateTexture(nil, "OVERLAY")
    arrow:SetTexture(M .. "micro_up.tga")
    arrow:SetTexCoord(0, 1, 1, 0) -- (pointing down: to land)
    arrow:SetSize(12, 12); arrow:SetPoint("CENTER")
    local asked = false
    local function paintStop(hover)
        rim:SetVertexColor(hover and 0.42 or T.border[1], hover and 0.42 or T.border[2], hover and 0.47 or T.border[3], 1)
        disc:SetVertexColor(hover and 0.13 or 0.06, hover and 0.13 or 0.06, hover and 0.15 or 0.07, 1)
        if asked then arrow:SetVertexColor(0.95, 0.80, 0.35, 1) else arrow:SetVertexColor(0.86, 0.86, 0.89, hover and 1 or 0.8) end
    end
    local function stopTip()
        GameTooltip:SetOwner(stop, "ANCHOR_TOP", 0, 6)
        GameTooltip:SetText(asked and "Landing at the next stop" or "Land at the next stop", 1, 1, 1)
        GameTooltip:Show()
    end
    stop:SetScript("OnEnter", function() paintStop(true); stopTip() end)
    stop:SetScript("OnLeave", function() paintStop(false); GameTooltip:Hide() end)
    stop:SetScript("OnClick", function()
        if asked or not _G.TaxiRequestEarlyLanding then return end
        if pcall(_G.TaxiRequestEarlyLanding) then asked = true; paintStop(true); stopTip() end
    end)
    stop:SetShown(_G.TaxiRequestEarlyLanding ~= nil)
    local function theirs(hide)
        local b = _G.MainMenuBarVehicleLeaveButton
        if not (b and _G.TaxiRequestEarlyLanding) then return end
        pcall(b.SetAlpha, b, hide and 0 or 1)
        if not InCombatLockdown() then pcall(b.EnableMouse, b, not hide) end
    end
    bar:SetScript("OnUpdate", function(self, dt)
        if not started then self:Hide(); timerLayout() return end
        local flown = GetTime() - started
        -- Landed? (Looked at twice a second; the game's "control gained"
        -- can come a moment before the flight is really over.)
        poll = poll + dt
        if poll > 0.5 then
            poll = 0
            if flown > 3 and not onTaxi() then finish() return end
        end
        -- A known flight fills as it goes and counts down; a new one
        -- stays empty and counts up.
        self.bar:SetValue(known and math.min(1, flown / known) or 0)
        local sec = math.floor((known and (known - flown) or flown) + 0.5)
        if sec ~= shownSec then
            shownSec = sec
            left:SetText(clock(sec))
        end
    end)
    if type(_G.TakeTaxiNode) == "function" then
        hooksecurefunc("TakeTaxiNode", function(i)
            src, dst = nil, nil
            pcall(function()
                dst = TaxiNodeName(i)
                for j = 1, NumTaxiNodes() do
                    if TaxiNodeGetType(j) == "CURRENT" then src = TaxiNodeName(j) end
                end
            end)
            if type(dst) ~= "string" or secret(dst) then dst = nil end
            if type(src) ~= "string" or secret(src) then src = nil end
        end)
    end
    local ev = CreateFrame("Frame")
    ev:RegisterEvent("PLAYER_CONTROL_LOST")
    function onTaxi() local ok, v = pcall(UnitOnTaxi, "player"); return ok and not secret(v) and v == true end
    function finish()
        local took = started and (GetTime() - started) or 0
        if key and took > 8 then db.flights[key] = math.floor(took) end
        started, src, dst, known, key = nil, nil, nil, nil, nil
        theirs(false)
        bar:Hide()
        timerLayout()
    end
    ev:SetScript("OnEvent", function(_, e)
        if e == "PLAYER_CONTROL_LOST" then
            -- (Control is also lost to fear and the like: wait and see
            -- whether this is a flight.)
            C_Timer.After(1.5, function()
                if started or not onTaxi() then return end
                started = GetTime() - 1.5
                key = src and dst and (src .. "|" .. dst) or nil
                known = key and db.flights[key] or nil
                -- Just the place, without ", Zone".
                if dst then dst = dst:match("^([^,]+)") or dst end
                label:SetText(dst or "Flight")
                asked = false; paintStop(false)
                theirs(true)
                C_Timer.After(1, function() if started then theirs(true) end end) -- (it is shown a moment after take-off)
                shownSec = nil
                bar:Show()
                timerLayout()
            end)
        end
    end)
end

-- ── Rare alert ────────────────────────────────────────────────────────────
-- A rare nearby: a pill above your head and a soft ping, once per rare
-- (not again for ten minutes). Two ways of noticing one: the game's own
-- minimap marks for rares (where this client has them), in which case the
-- quest dot is borrowed for a minute and a half to point at it; and any
-- rare whose nameplate appears, or that you target or point at.
-- The fanfare (0.1.545: in the addon's own dress; 0.1.543 lit the whole
-- screen's edges, which was loud enough but not ours). A card under the top
-- of the screen, as the dialog window's header band: dark, grained, ringed
-- in the rare's colour (silver, or gold for a rare elite), with a round
-- emblem, the kind in small capitals, the name in bold and what is known
-- of it underneath. It is struck into place, and for three beats its two
-- coloured ghosts (warm and cool, as on a critical hit's number) are thrown
-- apart and drawn back while the ring flares white; then a light crosses
-- it once, as on a skill going up. The raid warning sound, on the master
-- channel so it is heard with effects off, and the game's icon flashes in
-- the taskbar. Six seconds. /men rare shows it.
local fanfare
local function rareFanfare(name, kind, note)
    if not fanfare then
        local W, H, RAD = 460, 78, 16
        local f = CreateFrame("Frame", nil, UIParent)
        f:SetSize(W, H)
        f:SetPoint("TOP", UIParent, "TOP", 0, -150)
        f:SetFrameStrata("HIGH")
        f:EnableMouse(false)
        f:Hide()
        -- the ghosts, behind the card: what shows of them is the fringe
        local ghosts = {}
        for i, c in ipairs({ { 1.00, 0.30, 0.42 }, { 0.30, 0.62, 1.00 } }) do
            local g = CreateFrame("Frame", nil, f)
            g:SetSize(W, H)
            g:SetPoint("CENTER")
            g:SetFrameLevel(f:GetFrameLevel())
            g.paint = ns.RoundedRect(g, 0, 0, RAD, c[1], c[2], c[3], 0)
            g.c = c
            ghosts[i] = g
        end
        local card = CreateFrame("Frame", nil, f)
        card:SetAllPoints()
        card:SetFrameLevel(f:GetFrameLevel() + 2)
        local ring = ns.RoundedRect(card, 0, 0, RAD, 1, 1, 1, 1)
        ns.RoundedRect(card, 1, 2, RAD - 2, 0.075, 0.075, 0.085, 0.97)
        local grain = card:CreateTexture(nil, "BORDER")
        grain:SetTexture(MEDIA .. "noise.tga", "REPEAT", "REPEAT")
        grain:SetHorizTile(true); grain:SetVertTile(true)
        grain:SetVertexColor(1, 1, 1, 0.07)
        grain:SetPoint("TOPLEFT", 6, -6)
        grain:SetPoint("BOTTOMRIGHT", -6, 6)
        -- the emblem
        local D = 50
        local em = CreateFrame("Frame", nil, card)
        em:SetSize(D, D)
        em:SetPoint("LEFT", card, "LEFT", 14, 0)
        local emRing = em:CreateTexture(nil, "ARTWORK", nil, 1)
        emRing:SetTexture(MEDIA .. "circle.tga")
        emRing:SetAllPoints()
        local emFill = em:CreateTexture(nil, "ARTWORK", nil, 2)
        emFill:SetTexture(MEDIA .. "circle.tga")
        emFill:SetPoint("TOPLEFT", 2, -2)
        emFill:SetPoint("BOTTOMRIGHT", -2, 2)
        emFill:SetVertexColor(0.05, 0.05, 0.06, 1)
        local emIcon = em:CreateTexture(nil, "OVERLAY")
        emIcon:SetTexture(MEDIA .. "micro_achievement.tga")
        emIcon:SetSize(26, 26)
        emIcon:SetPoint("CENTER")
        local function words(size, bold, color)
            local fs = card:CreateFontString(nil, "OVERLAY")
            ns:SetFont(fs, size, "", bold)
            fs:SetTextColor(unpack(color or T.text))
            fs:SetJustifyH("LEFT")
            fs:SetWordWrap(false)
            return fs
        end
        local label = words(10, true)
        label:SetPoint("TOPLEFT", em, "TOPRIGHT", 14, 0)
        local title = words(20, true)
        title:SetPoint("LEFT", em, "RIGHT", 14, -1)
        title:SetPoint("RIGHT", card, "RIGHT", -18, -1)
        local sub = words(11, false, T.textDim)
        sub:SetPoint("BOTTOMLEFT", em, "BOTTOMRIGHT", 14, 0)
        -- the light that crosses it, kept inside the card
        local clip = CreateFrame("Frame", nil, card)
        clip:SetPoint("TOPLEFT", 2, -2)
        clip:SetPoint("BOTTOMRIGHT", -2, 2)
        clip:SetClipsChildren(true)
        local sheen = clip:CreateTexture(nil, "OVERLAY")
        sheen:SetTexture(MEDIA .. "spot.tga")
        sheen:SetBlendMode("ADD")
        sheen:SetSize(120, H * 2.4)
        sheen:SetVertexColor(1, 1, 1, 0)
        local LIFE, FADE, BEAT, BEATS, SPREAD = 6, 0.6, 0.6, 3, 20
        local col = { 1, 1, 1 }
        local t0 = 0
        f:SetScript("OnUpdate", function()
            local t = GetTime() - t0
            if t >= LIFE then f:Hide() return end
            f:SetAlpha(math.min(1, t / 0.12) * (t > LIFE - FADE and (LIFE - t) / FADE or 1))
            -- struck into place
            f:SetScale(t < 0.2 and 1.14 - 0.14 * (t / 0.2) or 1)
            -- the beats: the ghosts out fast and back slowly, the ring flaring
            local out, a = 0, 0
            if t < BEAT * BEATS then
                local p = (t / BEAT) % 1
                out = p < 0.18 and (p / 0.18) or (1 - (p - 0.18) / 0.82) ^ 2
                a = p < 0.12 and p / 0.12 or 1 - (p - 0.12) / 0.88
            end
            for i, g in ipairs(ghosts) do
                local dir = i == 1 and -1 or 1
                g:ClearAllPoints()
                g:SetPoint("CENTER", f, "CENTER", dir * SPREAD * out, dir * -3 * out)
                g.paint(g.c[1], g.c[2], g.c[3], a * 0.9)
            end
            local k = a * 0.7
            local r, g, b = col[1] + (1 - col[1]) * k, col[2] + (1 - col[2]) * k, col[3] + (1 - col[3]) * k
            ring(r, g, b, 1)
            emRing:SetVertexColor(r, g, b, 1)
            -- the light, once the beats are over
            local s = (t - BEAT * BEATS) / 0.9
            if s > 0 and s < 1 then
                local e = s * s * (3 - 2 * s)
                sheen:ClearAllPoints()
                sheen:SetPoint("CENTER", clip, "LEFT", -60 + (W + 120) * e, 0)
                sheen:SetVertexColor(col[1], col[2], col[3], 0.5 * math.sin(s * math.pi))
            else
                sheen:SetVertexColor(1, 1, 1, 0)
            end
        end)
        function f.play(name, kind, note)
            local elite = kind == "rareelite"
            if elite then col[1], col[2], col[3] = 0.95, 0.76, 0.34 else col[1], col[2], col[3] = 0.62, 0.78, 0.96 end
            label:SetText(elite and "RARE ELITE" or "RARE SPAWN")
            label:SetTextColor(col[1], col[2], col[3], 1)
            emIcon:SetVertexColor(col[1], col[2], col[3], 1)
            title:SetText(name)
            sub:SetText(note or "")
            t0 = GetTime()
            f:Show()
        end
        fanfare = f
    end
    fanfare.play(name, kind, note)
    pcall(PlaySound, (SOUNDKIT and SOUNDKIT.RAID_WARNING) or 8959, "Master")
    C_Timer.After(0.6, function() pcall(PlaySound, 3175, "Master") end)
    if FlashClientIcon then pcall(FlashClientIcon) end
end
ns.commands.rare = function() rareFanfare("Rare Spawn Preview", math.random(2) == 1 and "rare" or "rareelite", "Level 20   ·   nearby") end

local function buildRare()
    local seen = {}
    local function alert(key, name, guidForDot, kind, level)
        local now = GetTime()
        if seen[key] and now - seen[key] < 600 then return end
        seen[key] = now
        local note = (guidForDot and EX.db.dotShow) and "follow the dot" or "nearby" -- (the dot is hidden for now)
        if type(level) == "number" and not secret(level) and level > 0 then note = "Level " .. level .. "   ·   " .. note end
        if not pcall(rareFanfare, name, kind, note) and ns.FloatWarning then
            ns.FloatWarning(MEDIA .. "micro_achievement.tga", "Rare: " .. name, note)
            pcall(PlaySound, 3175)
        end
        if guidForDot and ns.QuestFocus and ns.QuestFocus.Available() then ns.QuestFocus.Override(guidForDot, 90) end
    end
    local V = _G.C_VignetteInfo
    local function vignette(guid)
        if not (V and V.GetVignetteInfo) or secret(guid) or type(guid) ~= "string" then return end
        local ok, info = pcall(V.GetVignetteInfo, guid)
        if not (ok and type(info) == "table") then return end
        local name, atlas = info.name, info.atlasName
        if type(name) ~= "string" or secret(name) or name == "" then return end
        if MinimalUIDB and type(atlas) == "string" and not secret(atlas) then
            MinimalUIDB.vignettes = MinimalUIDB.vignettes or {}
            MinimalUIDB.vignettes[atlas] = name
        end
        if info.isDead then return end
        local a = type(atlas) == "string" and not secret(atlas) and atlas:lower() or ""
        if a:find("kill", 1, true) or a:find("rare", 1, true) or a:find("elite", 1, true) then
            alert("v:" .. name, name, guid, a:find("elite", 1, true) and "rareelite" or "rare")
        end
    end
    local function unit(u)
        local ok, c = pcall(UnitClassification, u)
        if not ok or secret(c) or (c ~= "rare" and c ~= "rareelite") then return end
        local dead = UnitIsDead(u)
        if secret(dead) or dead then return end
        local name = UnitName(u)
        if type(name) ~= "string" or secret(name) then return end
        if seen["v:" .. name] then seen[name] = seen["v:" .. name] end
        alert(name, name, nil, c, UnitLevel(u))
    end
    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "VIGNETTE_MINIMAP_UPDATED", "VIGNETTES_UPDATED", "NAME_PLATE_UNIT_ADDED",
                         "PLAYER_TARGET_CHANGED", "UPDATE_MOUSEOVER_UNIT" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    ev:SetScript("OnEvent", function(_, e, a1)
        if e == "VIGNETTE_MINIMAP_UPDATED" then pcall(vignette, a1)
        elseif e == "VIGNETTES_UPDATED" then
            if V and V.GetVignettes then
                local ok, list = pcall(V.GetVignettes)
                if ok and type(list) == "table" then for _, g in ipairs(list) do pcall(vignette, g) end end
            end
        elseif e == "NAME_PLATE_UNIT_ADDED" then pcall(unit, a1)
        elseif e == "PLAYER_TARGET_CHANGED" then pcall(unit, "target")
        else pcall(unit, "mouseover") end
    end)
end

-- ── The bright flash ──────────────────────────────────────────────────────
-- Made for the talent pip, now shared (the reactive spells use it too).
-- The host's shape goes white, and its two coloured ghosts (a warm one and
-- a cool one, as on a critical hit's number) are thrown apart and drawn
-- back into it; with an emblem, the emblem's own ghosts do the same.
-- Meant to be seen from the other side of the screen: three beats, one
-- after another, each with the split thrown wide, a burst of light well
-- past the host, and a ring of light running outward from it. (The one
-- place the "no halos" rule is set aside, by request.)
--   local fx = EX.Flash(host, { size, shape, emblem, emblemSize })   fx.Play()
-- A calmer one (0.1.845, for the recast rings: "similar to the talent point
-- reminder flash, but maybe not quite so obnoxious"): `beats` (3), `spread`
-- (how far the ghosts are thrown, 26), `burst` (how wide the light, 240),
-- `wave` (how far the ring of light runs, 140) and `gain` (every strength
-- times this, 1). With none of them given it is the flash it always was.
-- ON A PILL (0.1.1245, asked for by Curios for its Merge pill: one picture
-- at one size could only be round or square on it): `pill = true`. The
-- white shape, the two ghosts and the running light are then the pill's own
-- outline, round ends and all, cut as ns.RoundedRect cuts a pill's; the
-- burst of light is stretched by what the pill is wider than high. `shape`
-- is not asked for. The pill's width is read off the host at EVERY Play (a
-- pill is as wide as its words, and its words change), its height too
-- unless `size` gives it; `w` holds the width to a figure.
--   local fx = EX.Flash(pillButton, { pill = true })   fx.Play()
function EX.Flash(host, o)
    local size = o.size
    local PILL = o.pill and true or false
    if PILL and not size then size = host:GetHeight() end
    -- (how wide the shape is: a pill's width, set at every Play; else its size)
    local wide = size
    -- (0.1.872: the two ghosts' colours and the light's can be given: o.warm,
    -- o.cool, o.glow, each { r, g, b }. Without them: red, blue and gold.)
    local WR, WG, WB = 1.00, 0.30, 0.42
    local CR, CG, CB = 0.30, 0.62, 1.00
    local GR, GG, GB = 1.00, 0.86, 0.50
    local VR, VG, VB = 1.00, 0.90, 0.62
    if o.warm then WR, WG, WB = o.warm[1], o.warm[2], o.warm[3] end
    if o.cool then CR, CG, CB = o.cool[1], o.cool[2], o.cool[3] end
    if o.glow then GR, GG, GB = o.glow[1], o.glow[2], o.glow[3]; VR, VG, VB = GR, GG, GB end
    local fx = CreateFrame("Frame", nil, host)
    fx:SetAllPoints()
    fx:SetFrameLevel(o.level or (host:GetFrameLevel() + 3))
    local warm, cool, white
    if o.emblem then
        local function ghost(r, g, b)
            local t = fx:CreateTexture(nil, "OVERLAY")
            t:SetTexture(o.emblem)
            t:SetSize(o.emblemSize, o.emblemSize)
            t:SetBlendMode("ADD")
            t:SetVertexColor(r, g, b, 0)
            t:SetPoint("CENTER")
            return t
        end
        warm, cool, white = ghost(WR, WG, WB), ghost(CR, CG, CB), ghost(1, 1, 1)
    end
    -- A pill's outline as one thing that takes what a texture is told here
    -- (SetPoint, SetVertexColor, SetSize): four corners out of rounded.tga
    -- and the band between, each laid against the next by a shared point,
    -- so they neither part nor lie over each other (added light would show
    -- a doubled line). The round ends are half the height, whatever it is.
    local PQ = 14 / 64 -- (rounded.tga's corner: Theme.lua CORNER_Q)
    local function pillShape()
        local h = CreateFrame("Frame", nil, fx)
        h:SetPoint("CENTER")
        local parts = {}
        local function part(l, r, t, b)
            local x = h:CreateTexture(nil, "ARTWORK")
            if l then
                x:SetTexture(MEDIA .. "rounded.tga")
                x:SetTexCoord(l, r, t, b)
            else
                x:SetTexture("Interface/Buttons/WHITE8x8")
            end
            x:SetBlendMode("ADD")
            x:SetVertexColor(1, 1, 1, 0)
            parts[#parts + 1] = x
            return x
        end
        local tl, tr = part(0, PQ, 0, PQ), part(1 - PQ, 1, 0, PQ)
        local bl, br = part(0, PQ, 1 - PQ, 1), part(1 - PQ, 1, 1 - PQ, 1)
        local mid = part()
        tl:SetPoint("TOPLEFT", h, "TOPLEFT", 0, 0)
        tr:SetPoint("TOPRIGHT", h, "TOPRIGHT", 0, 0)
        bl:SetPoint("BOTTOMLEFT", h, "BOTTOMLEFT", 0, 0)
        br:SetPoint("BOTTOMRIGHT", h, "BOTTOMRIGHT", 0, 0)
        local s = { frame = h, parts = parts }
        function s:SetSize(w, tall)
            if w < tall then w = tall end
            local r = tall / 2
            h:SetSize(w, tall)
            tl:SetPoint("BOTTOMRIGHT", h, "LEFT", r, 0)
            bl:SetPoint("TOPRIGHT", h, "LEFT", r, 0)
            tr:SetPoint("BOTTOMLEFT", h, "RIGHT", -r, 0)
            br:SetPoint("TOPLEFT", h, "RIGHT", -r, 0)
            mid:SetPoint("TOPLEFT", h, "TOPLEFT", r, 0)
            mid:SetPoint("BOTTOMRIGHT", h, "BOTTOMRIGHT", -r, 0)
        end
        function s:SetPoint(p, x, y) h:SetPoint(p, x or 0, y or 0) end
        function s:SetVertexColor(r, g, b, a)
            for i = 1, #parts do parts[i]:SetVertexColor(r, g, b, a) end
        end
        s:SetSize(wide, size)
        return s
    end
    local function disc(sub)
        if PILL then return pillShape() end
        local t = fx:CreateTexture(nil, "ARTWORK", nil, sub)
        t:SetTexture(o.shape)
        t:SetSize(size, size)
        t:SetBlendMode("ADD")
        t:SetVertexColor(1, 1, 1, 0)
        t:SetPoint("CENTER")
        return t
    end
    local dWarm, dCool, dWhite = disc(1), disc(1), disc(2)
    local FLASH, SPREAD, BEATS = 0.6, o.spread or 26, o.beats or 3
    local BURST, WAVE, GAIN = o.burst or 240, o.wave or 140, o.gain or 1
    local burst = fx:CreateTexture(nil, "BACKGROUND")
    burst:SetTexture(MEDIA .. "spot.tga")
    burst:SetBlendMode("ADD")
    burst:SetSize(BURST, BURST)
    burst:SetPoint("CENTER")
    burst:SetVertexColor(GR, GG, GB, 0)
    local wave
    if PILL then
        wave = pillShape()
    else
        wave = fx:CreateTexture(nil, "BACKGROUND", nil, 1)
        wave:SetTexture(MEDIA .. "circle.tga")
        wave:SetBlendMode("ADD")
        wave:SetPoint("CENTER")
    end
    wave:SetVertexColor(VR, VG, VB, 0)
    -- A pill as it stands now: its width (and its height, where none was
    -- given) off the host, the shapes and the burst laid to it.
    local function lay()
        if not o.size then
            local tall = host:GetHeight()
            if type(tall) == "number" and tall > 0 then size = tall end
        end
        local w = o.w or host:GetWidth()
        if type(w) ~= "number" or w < size then w = size end
        wide = w
        dWarm:SetSize(wide, size); dCool:SetSize(wide, size); dWhite:SetSize(wide, size)
        wave:SetSize(wide, size)
        burst:SetSize(BURST + (wide - size), BURST)
    end
    local age = FLASH
    fx:Hide()
    local function rest()
        burst:SetVertexColor(GR, GG, GB, 0); wave:SetVertexColor(VR, VG, VB, 0)
        if warm then
            warm:SetVertexColor(WR, WG, WB, 0); cool:SetVertexColor(CR, CG, CB, 0); white:SetVertexColor(1, 1, 1, 0)
        end
        dWarm:SetVertexColor(WR, WG, WB, 0); dCool:SetVertexColor(CR, CG, CB, 0); dWhite:SetVertexColor(1, 1, 1, 0)
    end
    fx:SetScript("OnUpdate", function(self, dt)
        age = age + dt
        local p = age / FLASH
        if p < BEATS then p = p - math.floor(p) else p = 1 end
        if p >= 1 then
            rest()
            self:Hide()
            return
        end
        -- Out fast, back slowly; the light dies as they come home.
        local out = p < 0.18 and (p / 0.18) or (1 - (p - 0.18) / 0.82) ^ 2
        local a = (p < 0.12 and p / 0.12 or 1 - (p - 0.12) / 0.88) * GAIN
        -- The two ghosts sit opposite each other and go round the host
        -- counter-clockwise, steadily, a third of a turn to each beat. Half
        -- a turn per beat put every beat on the same line (the pair is
        -- symmetrical); a third shows the orbit at three different places,
        -- like three glimpses of something already going round.
        local th = math.pi + (2 * math.pi / 3) * (age / FLASH)
        local ox, oy = math.cos(th) * SPREAD * out, math.sin(th) * SPREAD * out
        if warm then
            warm:SetPoint("CENTER", ox, oy)
            cool:SetPoint("CENTER", -ox, -oy)
            warm:SetVertexColor(WR, WG, WB, a)
            cool:SetVertexColor(CR, CG, CB, a)
            white:SetVertexColor(1, 1, 1, a * 0.5)
        end
        dWarm:SetPoint("CENTER", ox, oy)
        dCool:SetPoint("CENTER", -ox, -oy)
        dWarm:SetVertexColor(WR, WG, WB, a * 0.55)
        dCool:SetVertexColor(CR, CG, CB, a * 0.55)
        -- (The white: hard at the start, gone by a third of the way.)
        dWhite:SetVertexColor(1, 1, 1, GAIN * (p < 0.08 and (p / 0.08) * 0.9 or math.max(0, 0.9 * (1 - (p - 0.08) / 0.28))))
        -- The burst: full at once, gone by two thirds of the beat.
        burst:SetVertexColor(GR, GG, GB, GAIN * (p < 0.06 and (p / 0.06) * 0.85 or math.max(0, 0.85 * (1 - (p - 0.06) / 0.6))))
        -- The ring of light: out from the host to seven times its width.
        local grown = WAVE * (1 - (1 - p) ^ 2)
        wave:SetSize(wide + grown, size + grown)
        wave:SetVertexColor(VR, VG, VB, GAIN * 0.32 * (1 - p) ^ 1.5)
    end)
    -- (Hidden mid-flash, as a reactive spell's picture is when the spell is
    -- pressed: put out, so it does not pick up where it left off.)
    fx:SetScript("OnHide", function() age = FLASH * BEATS; rest() end)
    function fx.Play()
        if PILL then lay() end
        age = 0
        fx:Show()
    end
    function fx.Stop() fx:Hide() end
    return fx
end

-- ── Reactive spells ───────────────────────────────────────────────────────
-- Spells that can only be pressed now and then (Overpower after a dodge,
-- Execute on a dying target, Riposte after a parry...) don't need a place
-- on the bar: each has a button above the dome that is only there while
-- the spell can be used, and pops in when it becomes so. Click it, or bind
-- a key (Key Bindings > AddOns > Meniscus > Reactive spell 1-4).
-- The buttons are made out of combat, one fixed place per spell: a secure
-- button can't be made, moved or hidden in a fight, so what comes and goes
-- is only its picture (a plain child frame). Which spells: the class list
-- below plus your own (/men reactive add <spell>), those you know.
local REACTIVE = {
    WARRIOR = { "Overpower", "Revenge", "Execute", "Victory Rush" },
    ROGUE = { "Riposte" },
    HUNTER = { "Mongoose Bite", "Counterattack" },
    PALADIN = { "Hammer of Wrath" },
}
local RX_MAX, RX_SIZE, RX_GAP = 4, 30, 6
-- The flash goes on the action bar: every button in view that holds the
-- spell (or a macro that casts it). Only a spell that is on no bar flashes
-- on its own button above the dome. True if any bar button was found.
local RX_BARS = { "ActionButton", "MultiBarBottomLeftButton", "MultiBarBottomRightButton", "MultiBarRightButton", "MultiBarLeftButton",
                  "MultiBar5Button", "MultiBar6Button", "MultiBar7Button" }
local function flashOnBars(spell, quiet) -- (quiet: only say whether it is on a bar)
    local found = false
    for p = 1, #RX_BARS do
        for i = 1, 12 do
            local b = _G[RX_BARS[p] .. i]
            local slot = b and b.action
            if num(slot) and b:IsVisible() then
                local ok, kind, id = pcall(GetActionInfo, slot)
                if ok and kind == "macro" and num(id) and GetMacroSpell then
                    kind, id = "spell", call(GetMacroSpell, id)
                end
                if ok and kind == "spell" and num(id) then
                    local name = C_Spell.GetSpellName and call(C_Spell.GetSpellName, id)
                    if type(name) == "string" and not secret(name) and name == spell then
                        if quiet then return true end
                        if b.__menFlash == nil then
                            local okF, fx = pcall(EX.Flash, b, { size = b:GetWidth() or 36, shape = MEDIA .. "rounded.tga" })
                            b.__menFlash = okF and fx or false
                        end
                        if b.__menFlash then
                            b.__menFlash.Play()
                            found = true
                        end
                    end
                end
            end
        end
    end
    return found
end
for i = 1, RX_MAX do _G["BINDING_NAME_CLICK MeniscusReactive" .. i .. ":LeftButton"] = "Reactive spell " .. i end
local function buildReactive()
    local dome = _G.MinimalUI_MinimapDome
    local anchor = dome or UIParent
    local btns = {}
    for i = 1, RX_MAX do
        local b = CreateFrame("Button", "MeniscusReactive" .. i, UIParent, "SecureActionButtonTemplate")
        b:SetSize(RX_SIZE, RX_SIZE)
        b:RegisterForClicks("AnyDown", "AnyUp")
        b:SetFrameStrata("MEDIUM")
        -- (Well up in its layer: the target's frame stands just above, and
        -- the button and its flash were being drawn behind it.)
        b:SetFrameLevel(60)
        b:Hide()
        local vis = CreateFrame("Frame", nil, b)
        vis:SetAllPoints()
        vis:Hide()
        local mask = vis:CreateMaskTexture()
        mask:SetTexture(MEDIA .. "rounded.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
        mask:SetAllPoints()
        local ring = vis:CreateTexture(nil, "BACKGROUND")
        ring:SetAllPoints()
        ring:SetColorTexture(T.accent[1], T.accent[2], T.accent[3], 1)
        ring:AddMaskTexture(mask)
        local imask = vis:CreateMaskTexture()
        imask:SetTexture(MEDIA .. "rounded.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
        imask:SetPoint("TOPLEFT", 1.5, -1.5); imask:SetPoint("BOTTOMRIGHT", -1.5, 1.5)
        local icon = vis:CreateTexture(nil, "ARTWORK")
        icon:SetAllPoints(imask)
        icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
        icon:AddMaskTexture(imask)
        local cd = CreateFrame("Cooldown", nil, vis, "CooldownFrameTemplate")
        cd:SetAllPoints(imask)
        pcall(cd.SetDrawEdge, cd, false)
        -- The pop: a little large and clear, settling to size.
        local ag = vis:CreateAnimationGroup()
        local sc = ag:CreateAnimation("Scale")
        sc:SetScaleFrom(1.35, 1.35); sc:SetScaleTo(1, 1); sc:SetDuration(0.18); sc:SetSmoothing("OUT")
        local al = ag:CreateAnimation("Alpha")
        al:SetFromAlpha(0); al:SetToAlpha(1); al:SetDuration(0.12)
        b.vis, b.icon, b.cd, b.pop = vis, icon, cd, ag
        -- (And the talent pip's flash with it, same settings to begin with.)
        b.fx = EX.Flash(vis, { size = RX_SIZE, shape = MEDIA .. "rounded.tga", level = 90 })
        b:SetScript("OnEnter", function(self)
            if not (self.spell and self.vis:IsShown()) then return end
            GameTooltip:SetOwner(self, "ANCHOR_TOP")
            local info = C_Spell.GetSpellInfo and call(C_Spell.GetSpellInfo, self.spell)
            if type(info) == "table" and num(info.spellID) and GameTooltip.SetSpellByID then
                GameTooltip:SetSpellByID(info.spellID)
            else
                GameTooltip:SetText(self.spell, 1, 1, 1)
            end
            GameTooltip:Show()
        end)
        b:SetScript("OnLeave", function() GameTooltip:Hide() end)
        btns[i] = b
    end

    local function knownInfo(name)
        local info = C_Spell.GetSpellInfo and call(C_Spell.GetSpellInfo, name)
        if type(info) ~= "table" or not num(info.spellID) then return end
        local k = C_SpellBook and C_SpellBook.IsSpellKnown and C_SpellBook.IsSpellKnown(info.spellID)
        if k == nil and IsSpellKnown then k = IsSpellKnown(info.spellID) end
        if k == false then return end
        return info
    end
    -- Which spells, and where: out of combat only.
    local stale = false
    local function assign()
        if InCombatLockdown() then stale = true return end
        stale = false
        local _, cls = UnitClass("player")
        local names, seen = {}, {}
        local function add(n)
            if type(n) == "string" and not seen[n] and #names < RX_MAX then
                local info = knownInfo(n)
                if info then seen[n] = true; names[#names + 1] = { n, info.iconID } end
            end
        end
        for _, n in ipairs(REACTIVE[cls or ""] or {}) do add(n) end
        for _, n in ipairs(EX.db.reactiveExtra or {}) do add(n) end
        local total = #names
        local width = total * RX_SIZE + math.max(0, total - 1) * RX_GAP
        for i, b in ipairs(btns) do
            local e = names[i]
            if e then
                b.spell = e[1]
                b:SetAttribute("type", "spell")
                b:SetAttribute("spell", e[1])
                b.icon:SetTexture(e[2])
                b:ClearAllPoints()
                if dome then
                    b:SetPoint("BOTTOMLEFT", anchor, "TOP", -width / 2 + (i - 1) * (RX_SIZE + RX_GAP), 44)
                else
                    b:SetPoint("BOTTOMLEFT", anchor, "BOTTOM", -width / 2 + (i - 1) * (RX_SIZE + RX_GAP), 230)
                end
                b:Show()
            else
                b.spell = nil
                b:SetAttribute("type", nil)
                b.vis:Hide()
                b:Hide()
            end
        end
    end
    EX.AssignReactive = assign

    -- Whether each can be pressed right now.
    local function update()
        for _, b in ipairs(btns) do
            if b.spell then
                local ok, usable, noMana = pcall(C_Spell.IsSpellUsable, b.spell)
                local show, dim = false, false
                if ok and not secret(usable) and not secret(noMana) then
                    if usable == true then show = true
                    elseif noMana == true then show, dim = true, true end
                end
                -- A spell that is on a bar in view is not shown above the
                -- dome as well (0.1.578): its bar button flashes, and that
                -- is the notice. Looked up once each time it comes ready.
                if show and not b.ready then
                    b.ready = true
                    local okB, onBar = pcall(flashOnBars, b.spell, true)
                    b.onBar = okB and onBar or false
                    if b.onBar and not dim then pcall(flashOnBars, b.spell) end
                elseif not show then
                    b.ready = false
                end
                if show and not b.onBar then
                    b.icon:SetDesaturated(dim)
                    b.vis:SetAlpha(dim and 0.45 or 1)
                    if not b.vis:IsShown() then
                        b.vis:Show()
                        b.pop:Stop(); b.pop:Play()
                        if not dim then b.fx.Play() end
                    end
                    local okc, c = pcall(C_Spell.GetSpellCooldown, b.spell)
                    if okc and type(c) == "table" then pcall(b.cd.SetCooldown, b.cd, c.startTime, c.duration) end
                elseif b.vis:IsShown() then
                    b.vis:Hide()
                end
            end
        end
    end
    local due = false
    local function soon()
        if due then return end
        due = true
        C_Timer.After(0.05, function() due = false; ns.Timed("reactive spells", update) end)
    end
    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "SPELL_UPDATE_USABLE", "ACTIONBAR_UPDATE_USABLE", "PLAYER_TARGET_CHANGED",
                         "UPDATE_SHAPESHIFT_FORM", "SPELL_UPDATE_COOLDOWN", "PLAYER_REGEN_ENABLED",
                         "PLAYER_REGEN_DISABLED", "SPELLS_CHANGED", "PLAYER_ENTERING_WORLD" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    ev:SetScript("OnEvent", function(_, e)
        if e == "SPELLS_CHANGED" or e == "PLAYER_ENTERING_WORLD" or (e == "PLAYER_REGEN_ENABLED" and stale) then
            pcall(assign)
        end
        soon()
    end)
    -- (The target's health, for Execute and the like, has no event of its
    -- own that is safe to read: look a few times a second in a fight.)
    C_Timer.NewTicker(0.3, function() if InCombatLockdown() then soon() end end)
    assign()
    soon()
end
ns.commands = ns.commands or {}
ns.commands.reactive = function(_, raw)
    local d = EX.db
    if not d then return end
    d.reactiveExtra = d.reactiveExtra or {}
    local verb, name = (raw or ""):match("^%s*(%S+)%s*(.-)%s*$")
    verb = verb and verb:lower()
    if verb == "add" and name ~= "" then
        table.insert(d.reactiveExtra, name)
        ns:Print("Reactive spells: added " .. name .. " (it shows above the dome while it can be used).")
    elseif verb == "remove" and name ~= "" then
        for i = #d.reactiveExtra, 1, -1 do
            if d.reactiveExtra[i]:lower() == name:lower() then table.remove(d.reactiveExtra, i) end
        end
        ns:Print("Reactive spells: removed " .. name .. ".")
    else
        ns:Print("Reactive spells you added: " .. (#d.reactiveExtra > 0 and table.concat(d.reactiveExtra, ", ") or "none")
            .. ".  /men reactive add <spell>  ·  /men reactive remove <spell>")
        return
    end
    if EX.AssignReactive then
        if InCombatLockdown() then ns:Print("It takes effect after the fight.") end
        pcall(EX.AssignReactive)
    end
end

-- ── What you actually press ───────────────────────────────────────────────
-- Every spell you cast is counted, per character, against the days you
-- have played (MinimalUIDB.usage[char] = { days, date, n = { [spell] =
-- casts }, last = { [spell] = play-day of the last cast } }). From that,
-- "/men tidy" lists the spells on your bars that you have not cast in the
-- last IDLE_DAYS days of play, each with a button that takes it off the
-- bar (it stays in your spellbook). Nothing is ever moved without a click.
-- A spell can be ignored instead (usage[char].ignore[spell]): it is kept
-- in a section at the bottom, and no longer counted in the chat notice.
local IDLE_DAYS = 4
-- FROM WHEN A SPELL COUNTS AS IDLE (0.1.940). The player, with a picture
-- of the list: "i just learned some of these yesterday. it seems like maybe
-- when the 4 day window triggers for an ability on the hotbar, maybe it
-- doesn't exclude any other non-4-day icons that are found that haven't yet
-- been used". Read: a spell never cast counted from play-day 0, so on a
-- character played five days or more a spell learned yesterday was "never
-- cast" and listed at once. Now usage[char].seen[spell] keeps the play-day
-- a spell was first found on a bar, and a spell is idle from its last cast
-- or from that day, whichever is later. A spell found on a bar with no such
-- day on file (everything, at this version's first look) counts from its
-- last cast if it has one, else from that look: nothing says how long it
-- had been there, so a never-cast spell is not listed for IDLE_DAYS days
-- more. The bars are looked at a while after login, whenever a button
-- changes, and when the list is asked for.
local TD = { IDLE = IDLE_DAYS, SOON = 3 }
EX.Tidy = TD
function TD.From(u, name)
    if type(u.seen) ~= "table" then u.seen = {} end
    local last, seen = u.last[name], u.seen[name]
    if type(last) ~= "number" then last = nil end
    if type(seen) ~= "number" then
        seen = last or u.days
        u.seen[name] = seen
    end
    if last and last > seen then return last end
    return seen
end
local function usageTable()
    local db = MinimalUIDB
    if not db then return end
    db.usage = db.usage or {}
    local key = ns:CharKey()
    local u = db.usage[key]
    if not u then u = { days = 0, n = {}, last = {} }; db.usage[key] = u end
    u.n, u.last = u.n or {}, u.last or {}
    return u
end
local function idleButtons()
    local u = usageTable()
    local out, ign, byName = {}, {}, {}
    if not (u and GetActionInfo) then return out, u, ign end
    -- (still learning what is pressed: nothing is listed, but what is on the
    -- bars is written down all the same)
    local learning = u.days <= IDLE_DAYS
    for slot = 1, 120 do
        local ok, kind, id = pcall(GetActionInfo, slot)
        if ok and kind == "spell" and num(id) then
            local name = C_Spell.GetSpellName and call(C_Spell.GetSpellName, id)
            -- (Attack, Shoot and the like are switched on, not cast: they
            -- never count as a cast, so they are never "unused".)
            local auto = (IsAttackAction and call(IsAttackAction, slot)) or (IsAutoRepeatAction and call(IsAutoRepeatAction, slot))
                or (C_Spell.IsAutoAttackSpell and call(C_Spell.IsAutoAttackSpell, id))
                or (C_Spell.IsAutoRepeatSpell and call(C_Spell.IsAutoRepeatSpell, id))
            if type(name) == "string" and not secret(name) and auto ~= true then
                local passive = C_Spell.IsSpellPassive and call(C_Spell.IsSpellPassive, id)
                local last = u.last[name] or 0
                local from = TD.From(u, name)
                -- (one you chose to ignore stays in its section as before, by
                -- its last cast alone: it must not come and go with this rule)
                local kept = u.ignore ~= nil and u.ignore[name] == true and u.days - last >= IDLE_DAYS
                if not learning and passive ~= true and (kept or u.days - from >= IDLE_DAYS) then
                    -- (One row per spell, however many buttons hold it.)
                    local e = byName[name]
                    if e then
                        e.slots[#e.slots + 1] = slot
                    else
                        e = { slot = slot, slots = { slot }, name = name, id = id, idle = kept and (u.days - last) or (u.days - from), ago = u.days - last, never = u.last[name] == nil,
                              icon = C_Spell.GetSpellTexture and call(C_Spell.GetSpellTexture, id) }
                        byName[name] = e
                        e.ignored = u.ignore ~= nil and u.ignore[name] == true
                        local to = e.ignored and ign or out
                        to[#to + 1] = e
                    end
                end
            end
        end
    end
    local function order(a, b)
        if a.idle ~= b.idle then return a.idle > b.idle end
        return a.slot < b.slot
    end
    table.sort(out, order)
    table.sort(ign, order)
    return out, u, ign
end
local tidyWin
local function showTidy()
    local list, u, ign = idleButtons()
    if not u then return end
    if u.days <= IDLE_DAYS then
        ns:Print("Still learning what you press: day " .. u.days .. " of " .. (IDLE_DAYS + 1)
            .. " played since it started counting. Try /men tidy again after that.")
        return
    end
    if #list == 0 and #ign == 0 then
        if tidyWin then tidyWin:Hide() end
        ns:Print("Every spell on your bars has been used in your last " .. IDLE_DAYS .. " days of play.")
        return
    end
    local ROWS, RH, W, FOOT = 10, 28, 470, 52
    local TOP = ns.SHELL_H + 12
    if not tidyWin then
        local w = CreateFrame("Frame", "MeniscusTidy", UIParent)
        w:SetSize(W, TOP + ROWS * RH + 26 + FOOT)
        w:SetPoint("CENTER", 0, 60)
        w:SetFrameStrata("HIGH")
        w:SetToplevel(true)
        w:SetClampedToScreen(true)
        w:EnableMouse(true)
        w:SetMovable(true)
        w:RegisterForDrag("LeftButton")
        w:SetScript("OnDragStart", w.StartMoving)
        w:SetScript("OnDragStop", w.StopMovingOrSizing)
        w:Hide()
        ns.RoundedRect(w, -8, 0, 14, T.border[1], T.border[2], T.border[3], 1)
        ns.RoundedRect(w, -7, 1, 13, 0.06, 0.06, 0.07, 0.97)
        table.insert(UISpecialFrames, "MeniscusTidy")
        -- The header band and footer the other windows have.
        w.shell = ns:CreateShell(w)
        w.shell:SetRing(T.accent)
        w.shell:SetTitle("Unused buttons")
        w.shell:SetSubtitleWidth(W - 150)
        w.rows = {}
        for i = 1, ROWS do
            local r = CreateFrame("Frame", nil, w)
            r:SetSize(W - 36, RH)
            r:SetPoint("TOPLEFT", 18, -TOP - (i - 1) * RH)
            r.icon = r:CreateTexture(nil, "ARTWORK")
            r.icon:SetSize(20, 20)
            r.icon:SetPoint("LEFT")
            r.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
            r.name = r:CreateFontString(nil, "OVERLAY")
            ns:SetFont(r.name, 11, "", true)
            r.name:SetPoint("LEFT", r.icon, "RIGHT", 8, 0)
            r.name:SetTextColor(T.text[1], T.text[2], T.text[3])
            r.note = r:CreateFontString(nil, "OVERLAY")
            ns:SetFont(r.note, 10)
            r.note:SetJustifyH("LEFT")
            r.note:SetWordWrap(false)
            r.note:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
            -- (The heading of the ignored section, on a row of its own.)
            r.head = r:CreateFontString(nil, "OVERLAY")
            ns:SetFont(r.head, 10, "", true)
            r.head:SetPoint("LEFT", 0, -3)
            r.head:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
            r.rule = r:CreateTexture(nil, "ARTWORK")
            r.rule:SetHeight(1)
            r.rule:SetColorTexture(T.border[1], T.border[2], T.border[3], 1)
            r.rule:SetPoint("LEFT", r.head, "RIGHT", 10, 0)
            r.rule:SetPoint("RIGHT")
            r.off = ns.Pill(r, "Take off bar", function()
                if InCombatLockdown() then ns:Print("Not in combat.") return end
                if r.slots and PickupAction then
                    for i = 1, #r.slots do
                        pcall(PickupAction, r.slots[i])
                        pcall(ClearCursor)
                    end
                end
                C_Timer.After(0.2, showTidy)
            end, { h = 20, font = 10 })
            r.off:SetPoint("RIGHT")
            r.ign = ns.Pill(r, "Ignore", function()
                if not r.spell then return end
                u.ignore = u.ignore or {}
                if r.ignored then u.ignore[r.spell] = nil else u.ignore[r.spell] = true end
                showTidy()
            end, { h = 20, font = 10, dimIdle = true })
            w.rows[i] = r
        end
        w.footer = ns:CreateFooter(w, FOOT)
        w.close = ns.Pill(w.footer, "Close", function() w:Hide() end, { h = 26 })
        w.close:SetPoint("LEFT", w.footer, "LEFT", 14, 0)
        w.hint = w.footer:CreateFontString(nil, "OVERLAY")
        ns:SetFont(w.hint, 10)
        w.hint:SetPoint("RIGHT", w.footer, "RIGHT", -16, 0)
        w.hint:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
        w.hint:SetText("Spells taken off stay in your spellbook.")
        w.more = w:CreateFontString(nil, "OVERLAY")
        ns:SetFont(w.more, 10)
        w.more:SetPoint("BOTTOM", w.footer, "TOP", 0, 6)
        w.more:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
        tidyWin = w
    end
    local w = tidyWin
    w.shell:SetSubtitle("On your bars, not cast in your last " .. IDLE_DAYS .. " days of play")
    w.shell:SetChip(#list == 0 and "none" or (#list .. (#list == 1 and " spell" or " spells")), T.accent)
    w.shell:SetIcon((list[1] or ign[1]).icon)
    local total = #list + (#ign > 0 and #ign + 1 or 0)
    w.more:SetText(total > ROWS and ("and " .. (total - ROWS) .. " more: clear some to see them") or "")
    -- What goes on the rows: the unused, then a heading and the ignored.
    local show = w.show or {}
    w.show = show
    for i = #show, 1, -1 do show[i] = nil end
    for i = 1, #list do show[#show + 1] = list[i] end
    if #ign > 0 then
        show[#show + 1] = "head"
        for i = 1, #ign do show[#show + 1] = ign[i] end
    end
    for i, r in ipairs(w.rows) do
        local e = show[i]
        local head = e == "head"
        r.head:SetShown(head); r.rule:SetShown(head)
        r.icon:SetShown(not head); r.name:SetShown(not head); r.note:SetShown(not head)
        if head then
            r.spell = nil
            r.head:SetText("Ignored")
            r.off:Hide(); r.ign:Hide()
            r:Show()
        elseif e then
            r.slots, r.spell, r.ignored = e.slots, e.name, e.ignored
            r.icon:SetTexture(e.icon)
            r.icon:SetDesaturated(e.ignored)
            r.icon:SetAlpha(e.ignored and 0.6 or 1)
            r.name:SetText(e.name)
            local c = e.ignored and T.textDim or T.text
            r.name:SetTextColor(c[1], c[2], c[3])
            r.note:SetText((e.never and "never cast" or ((e.ago or e.idle) .. " play days ago"))
                .. (#e.slots > 1 and ("  ·  " .. #e.slots .. " buttons") or ""))
            -- The pills on the right, and the note kept short of them.
            r.off:SetShown(not e.ignored)
            r.off:SetLabel(#e.slots > 1 and "Take off bars" or "Take off bar")
            r.ign:SetLabel(e.ignored and "Stop ignoring" or "Ignore")
            r.ign:ClearAllPoints()
            if e.ignored then r.ign:SetPoint("RIGHT") else r.ign:SetPoint("RIGHT", r.off, "LEFT", -6, 0) end
            r.ign:Show()
            r.note:ClearAllPoints()
            r.note:SetPoint("LEFT", r.name, "RIGHT", 8, 0)
            r.note:SetPoint("RIGHT", r.ign, "LEFT", -10, 0)
            r:Show()
        else
            r:Hide()
        end
    end
    w:Show()
end
ns.commands.tidy = function() pcall(showTidy) end
TD.List, TD.Usage = idleButtons, usageTable
local function buildUsage()
    local u = usageTable()
    if not u then return end
    local today = date("%Y-%m-%d")
    if u.date ~= today then u.date = today; u.days = (u.days or 0) + 1 end
    local ev = CreateFrame("Frame")
    pcall(ev.RegisterUnitEvent, ev, "UNIT_SPELLCAST_SUCCEEDED", "player")
    ev:SetScript("OnEvent", function(_, _, _, _, spellID)
        if not num(spellID) then return end
        local name = C_Spell.GetSpellName and call(C_Spell.GetSpellName, spellID)
        if type(name) ~= "string" or secret(name) then return end
        u.n[name] = (u.n[name] or 0) + 1
        u.last[name] = u.days
    end)
    -- (what is on the bars is written down whenever a button changes: a
    -- spell put there counts from that day. A login changes every button.)
    local due = false
    local ev2 = CreateFrame("Frame")
    pcall(ev2.RegisterEvent, ev2, "ACTIONBAR_SLOT_CHANGED")
    ev2:SetScript("OnEvent", function()
        if due then return end
        due = true
        C_Timer.After(TD.SOON, function() due = false; pcall(idleButtons) end)
    end)
    -- A word in chat, once per day of play, when a few have piled up.
    C_Timer.After(25, function()
        local ok, list = pcall(idleButtons)
        if u.toldDay == u.days or InCombatLockdown() then return end
        if ok and #list >= 3 then
            u.toldDay = u.days
            ns:Print(#list .. " spells on your bars haven't been cast in your last " .. IDLE_DAYS
                .. " days of play. /men tidy shows them.")
        end
    end)
end

-- ── Spells on the bag discs (0.1.814) ─────────────────────────────────────
-- Asked for: "add the Conjure Water spell and related spells (for mages)
-- to the Food and Drink menu, and do the same for Healthstones for the
-- Potions menu, both create (for warlocks) and use (for any class)".
-- (Using a healthstone was there since 0.1.621: first in the row.) The
-- spells are found in your own spellbook by name, so nothing is shown that
-- you can't cast and no spell numbers of another game are taken:
--   food     every "Conjure ..." that is not a mana gem, and "Ritual of
--            Refreshment"; of a spell with ranks, the highest;
--   potions  "Create Healthstone ..." and "Ritual of Souls"; and "Conjure
--            Mana ..." (a mage's gem is its healthstone). Where each
--            strength is a spell with its own name (Minor, Lesser, ...),
--            the one learnt at the highest level, if the game says the
--            levels; else all of them.
-- The gem a "Conjure Mana X" makes is "X" in your bags: those count as
-- potions too (DISC.gems), with the mana potions.
-- The spells go at the END of the row, after what is in your bags, and are
-- never crowded out by it. What was found: MinimalUIDB.flydiag.
local DISC = { gems = {} }
-- The family a spell belongs to (nil: not one of ours), and whether its
-- members have names of their own and are told apart by level.
function DISC.family(kind, name)
    if kind == "food" then
        if name:find("^Conjure Mana ") then return nil end
        if name:find("^Conjure ") or name == "Ritual of Refreshment" then return name, false end
    elseif kind == "potions" then
        if name:find("^Create Healthstone") then return "healthstone", true end
        if name:find("^Conjure Mana ") then return "gem", true end
        if name == "Ritual of Souls" then return name, false end
    end
end
function DISC.spells(kind, out)
    local SBk = C_SpellBook
    if kind == "potions" then wipe(DISC.gems) end
    if not (SBk and SBk.GetNumSpellBookSkillLines and SBk.GetSpellBookSkillLineInfo and SBk.GetSpellBookItemInfo) then return end
    local bank = Enum and Enum.SpellBookSpellBank and Enum.SpellBookSpellBank.Player or 0
    local SPELL = Enum and Enum.SpellBookItemType and Enum.SpellBookItemType.Spell
    local levelOf = (C_Spell and C_Spell.GetSpellLevelLearned) or _G.GetSpellLevelLearned
    local best, order, found = {}, {}, {}
    local lines = call(SBk.GetNumSpellBookSkillLines)
    for l = 1, (num(lines) and lines or 0) do
        local line = call(SBk.GetSpellBookSkillLineInfo, l)
        if type(line) == "table" and num(line.itemIndexOffset) and num(line.numSpellBookItems) then
            for slot = line.itemIndexOffset + 1, line.itemIndexOffset + line.numSpellBookItems do
                local s = call(SBk.GetSpellBookItemInfo, slot, bank)
                local name = type(s) == "table" and s.name
                local id = type(s) == "table" and (s.spellID or s.actionID)
                if type(name) == "string" and not secret(name) and num(id) and not s.isPassive and not s.isOffSpec
                    and (SPELL == nil or s.itemType == SPELL) then
                    local fam, byLevel = DISC.family(kind, name)
                    if fam then
                        if fam == "gem" then DISC.gems[name:sub(#"Conjure " + 1)] = true end
                        local sub = s.subName
                        if not (type(sub) == "string" and not secret(sub) and sub:find("%d")) then
                            sub = call(C_Spell and C_Spell.GetSpellSubtext, id)
                        end
                        local rank = type(sub) == "string" and not secret(sub) and tonumber(sub:match("%d+")) or 0
                        local lvl = call(levelOf, id)
                        lvl = num(lvl) and lvl > 0 and lvl or nil
                        found[#found + 1] = name .. (rank > 0 and (" r" .. rank) or "") .. (lvl and (" L" .. lvl) or "")
                        -- (No levels to be had: each name stands by itself.)
                        local key = (byLevel and not lvl) and (fam .. "\001" .. name) or fam
                        local a1, a2 = rank, lvl or 0
                        if byLevel then a1, a2 = lvl or 0, rank end
                        local b = best[key]
                        if not b then
                            b = { id = id, a1 = a1, a2 = a2, name = name }
                            best[key] = b
                            order[#order + 1] = b
                        elseif a1 > b.a1 or (a1 == b.a1 and a2 > b.a2) then
                            b.id, b.a1, b.a2, b.name = id, a1, a2, name
                        end
                    end
                end
            end
        end
    end
    local shown = {}
    for i, b in ipairs(order) do
        out[#out + 1] = b.id
        shown[i] = b.name
    end
    if MinimalUIDB then
        if type(MinimalUIDB.flydiag) ~= "table" then MinimalUIDB.flydiag = {} end
        MinimalUIDB.flydiag[kind] = tostring(ns.version) .. ": in your spellbook " .. (#found > 0 and table.concat(found, ", ") or "none of them")
            .. "; on the row " .. (#shown > 0 and table.concat(shown, ", ") or "none")
            .. (levelOf and "" or "; the game gives no levels for spells")
    end
end
-- What is in your bags first, the spells after it, and room kept for them.
function DISC.merge(order, asSpell, extra, most)
    wipe(asSpell)
    local nx = math.min(#extra, most)
    for i = #order, math.max(0, most - nx) + 1, -1 do order[i] = nil end
    for i = 1, nx do
        order[#order + 1] = extra[i]
        asSpell[#order] = true
    end
end
-- ── end of spells on the bag discs ────────────────────────────────────────

-- ── Potion flyout ─────────────────────────────────────────────────────────
-- A small flask on the map's rim, upper right (the queue eye's twin). Click
-- it, or press its key, and the potions in your bags open out in a row
-- beside it: click one to drink it, and the row closes. No bar slots spent.
--   * Everything that drinks is a secure button, and the row is opened and
--     closed by secure code, so it all works in a fight.
--   * Which potions are on it can only change out of combat (the game's
--     rule): one picked up mid-fight joins the row when the fight ends. A
--     stack that runs out mid-fight stays, greyed, until then.
local PO_MAX, PO_SIZE, PO_GAP = 12, 30, 4
local PO_ROW = 6 -- to a row; a second row stacks above the first
_G["BINDING_NAME_CLICK MeniscusPotions:LeftButton"] = "Potions (open or close)"
local function isPotion(id)
    local f = C_Item and C_Item.GetItemInfoInstant
    if not f then return false end
    local ok, _, _, _, _, _, classID, subID = pcall(f, id)
    if not ok or not num(classID) or classID ~= 0 then return false end
    -- Potions, and the buff ones too: elixirs and flasks. Bandages as well:
    -- the other thing you reach for when hurt.
    if subID == 1 or subID == 2 or subID == 3 or subID == 7 then return true end
    -- (Older item data files them all under plain "Consumable".)
    local n = itemName(id)
    return type(n) == "string" and (n:find("Potion") or n:find("Elixir") or n:find("Flask") or n:find("Bandage")
        or n:find("Healthstone") -- (a warlock's healthstone, 0.1.621)
        or DISC.gems[n]) and true or false -- (a mage's mana gem, known by the spell that makes it, 0.1.814)
end
-- Healing potions first, then bandages, mana, other potions, and last the
-- elixirs and flasks; within each, the stronger (later made) first.
local function potionRank(id)
    local n = itemName(id) or ""
    if n:find("Healthstone") then return -1 end -- (first: it costs nothing and has its own cooldown)
    if n:find("Elixir") or n:find("Flask") then return 5 end
    if n:find("Bandage") then return 1 end
    if DISC.gems[n] then return 2 end -- (with the mana potions)
    return (n:find("Heal") and 0) or (n:find("Mana") and 2) or (n:find("Rejuv") and 3) or 4
end
-- Food and drink: the same thing again, one place further up the rim.
-- What counts: the game's "Food & Drink" kind, or anything whose use is
-- called Food, Drink or Refreshment. Food first, then drink.
_G["BINDING_NAME_CLICK MeniscusFood:LeftButton"] = "Food and drink (open or close)"
local function useName(id)
    local f = C_Item and C_Item.GetItemSpell
    local n = f and call(f, id)
    return type(n) == "string" and not secret(n) and n or ""
end
local function isFood(id)
    local f = C_Item and C_Item.GetItemInfoInstant
    if not f then return false end
    local ok, _, _, _, _, _, classID, subID = pcall(f, id)
    if not ok or not num(classID) or classID ~= 0 then return false end
    if subID == 5 then return true end
    local n = useName(id)
    return (n:find("Food") or n:find("Drink") or n:find("Refreshment")) ~= nil
end
local function foodRank(id)
    local n = useName(id)
    return (n:find("Refreshment") and 0) or (n:find("Food") and 1) or (n:find("Drink") and 2) or 3
end
-- Professions: the third disc, on the other side of the map (above the
-- queue eye's place). What you can press for each profession: the spell
-- that opens it, and its extras (Smelting, Find Minerals, Disenchant, a
-- campfire...). Your two main professions first, then cooking, first aid
-- and fishing. A profession with nothing to press (Skinning) isn't there.
_G["BINDING_NAME_CLICK MeniscusProfs:LeftButton"] = "Professions (open or close)"
local PROF_KEEP = { smelting = true, disenchant = true, ["basic campfire"] = true, ["cooking fire"] = true,
                    prospecting = true, milling = true, survey = true, ["pick lock"] = true,
                    ["mining"] = true, ["herbalism"] = true, ["skinning"] = true, ["fishing"] = true,
                    ["first aid"] = true, ["cooking"] = true }
local function profSpells(out)
    local SBk = C_SpellBook
    if not (GetProfessions and GetProfessionInfo and SBk and SBk.GetSpellBookItemInfo) then return end
    local bank = Enum and Enum.SpellBookSpellBank and Enum.SpellBookSpellBank.Player or 0
    local p1, p2, arch, fish, cook, aid = GetProfessions()
    local seen = {}
    local function add(index)
        if not index then return end
        local name, _, _, _, numSpells, offset = call(GetProfessionInfo, index)
        if type(name) ~= "string" or not num(numSpells) or not num(offset) then return end
        -- Camping is left out: the whole profession when that is its name,
        -- and its buttons (a tent, a camp) wherever the client files them.
        -- A cook's "Basic Campfire" stays. What each profession listed is
        -- kept in MinimalUIDB.profdiag, in case one slips through.
        local diag
        if MinimalUIDB then
            MinimalUIDB.profdiag = MinimalUIDB.profdiag or {}
            diag = {}
            MinimalUIDB.profdiag[secret(name) and "?" or name] = diag
        end
        local camping = not secret(name) and name:lower():find("camp", 1, true) ~= nil
        for i = 1, numSpells do
            local info = call(SBk.GetSpellBookItemInfo, offset + i, bank)
            local id = type(info) == "table" and (info.spellID or info.actionID)
            -- (Find Herbs, Find Minerals...: there unless switched off.)
            local tracking = type(info) == "table" and type(info.name) == "string" and not secret(info.name)
                and info.name:find("^Find ") ~= nil
            local sname = type(info) == "table" and type(info.name) == "string" and not secret(info.name) and info.name or nil
            -- The camp-side crafts this client hangs under the old
            -- professions (Gardening under Herbalism, Bait and Tackle under
            -- Fishing, and whatever else of the kind): left out. Kept is
            -- what the profession has always had: its own button, its
            -- tracking, and the few named ones below. Anything else under
            -- a profession is taken for one of the new ones.
            local camp = camping
            if sname and not camp then
                local low = sname:lower()
                camp = not (low == name:lower() or tracking or PROF_KEEP[low])
            end
            if diag then diag[#diag + 1] = tostring(sname) .. (camp and "  (left out: camping)" or "") end
            if num(id) and not info.isPassive and not seen[id] and not camp and not (tracking and EX.db and EX.db.profTrack == false) then
                seen[id] = true
                out[#out + 1] = id
            end
        end
    end
    add(p1); add(p2); add(cook); add(aid); add(fish); add(arch)
end
-- spec: name (the disc, and its key binding), row, btn (frame names), glyph,
-- title, is(id), rank(id), slot (0 = lowest place on the rim, 1 = the next
-- one up), label (for /men perf). For spells instead of things in your
-- bags: spells(out) fills the list, in order. For spells AFTER the things
-- in your bags (0.1.814): extra(out). side = -1 puts the disc on the map's
-- left and opens its row leftward. nudge = { right, up }: the glyph's place
-- off the disc's middle, in units. usable = true (0.1.979): what you can't
-- use is left off the row ("What you can't use is left off a row", below).
-- ── The wait between bandages (0.1.862) ───────────────────────────────────
-- Asked for: "for first aid bandages in the potion flyout - it needs to have
-- a countdown for when the next one can be used". The row draws an item's
-- own cooldown and by that report a bandage shows none, so the wait is
-- taken to be a debuff on whoever was bandaged. WHICH debuff and how long
-- is not taken from another game; it is LEARNED here. A use is heard (the
-- spell a bandage in the row casts: its cast, or its channel's start). Out
-- of a fight the debuff that began on you with that use is read, and its
-- number and length are kept (MinimalUIDB.bandage). From then on a use in
-- a fight, where your debuffs can't be read, runs the countdown off our own
-- clock for the length learned, and out of a fight the debuff itself says
-- (so a bandage someone else put on you counts, and one you put on another
-- does not). If the wait is NOT a debuff here, nothing is learned, nothing
-- is drawn, and MinimalUIDB.bandage.said tells what was seen.
-- Shown on every bandage in the row: the dark sweep and the seconds left.
local BD = { faces = {}, spells = {}, listen = {}, BEFORE = 1.5, AFTER = 12, LEAST = 10 }
EX.Bandage = BD
function BD.Is(id)
    local n = id and itemName(id)
    return type(n) == "string" and n:find("Bandage") ~= nil
end
function BD.Book(create)
    local db = MinimalUIDB
    if type(db) ~= "table" then return nil end
    if type(db.bandage) ~= "table" then
        if not create then return nil end
        db.bandage = {}
    end
    return db.bandage
end
function BD.Note(what)
    local t = BD.Book(true)
    if not t then return end
    if type(t.said) ~= "table" then t.said = {} end
    t.said[what] = (t.said[what] or 0) + 1
end
-- The spell a bandage casts, kept as the row is filled (out of a fight).
function BD.Know(id)
    local f = C_Item and C_Item.GetItemSpell
    if not f then return end
    local ok, _, spell = pcall(f, id)
    if ok and num(spell) then BD.spells[spell] = id end
end
-- Seconds until the next bandage, or nothing.
function BD.Left(now)
    local L = BD.lock
    if not L then return nil end
    local left = L.start + L.dur - now
    if left <= 0 then return nil end
    return left
end
-- Your debuffs, read: "blind" where they can't be; else when the wait began
-- and how long it is, and the debuff; nothing where there is none. Before
-- its number is known it is the one debuff that began on you with the use
-- (from BEFORE seconds before it to AFTER after, lasting LEAST or more);
-- of several, one with "Bandage" in its name, else none (not guessed).
function BD.Find(usedAt)
    local U = C_UnitAuras
    if not (U and U.GetAuraDataByIndex) then return "blind" end
    local book = BD.Book(false)
    local known = book and book.id
    local found, named, many = nil, nil, 0
    for i = 1, 40 do
        local ok, a = pcall(U.GetAuraDataByIndex, "player", i, "HARMFUL")
        if not ok or secret(a) then return "blind" end
        if type(a) ~= "table" then break end
        local id, e, d = a.spellId, a.expirationTime, a.duration
        if num(id) and num(e) and num(d) and d > 0 then
            if known then
                if id == known then return e - d, d, a end
            elseif usedAt and (e - d) >= usedAt - BD.BEFORE and (e - d) <= usedAt + BD.AFTER and d >= BD.LEAST then
                many = many + 1
                found = a
                if type(a.name) == "string" and not secret(a.name) and a.name:find("Bandage") then named = a end
            end
        end
    end
    local a = named or (many == 1 and found) or nil
    if not a then return nil, nil, nil, many end
    return a.expirationTime - a.duration, a.duration, a
end
-- The wait set or ended; those who draw it are told.
function BD.Set(start, dur, sure)
    local was = BD.lock
    if not start then
        if not was then return end
        BD.lock = nil
    else
        if was and math.abs(was.start - start) < 0.05 and math.abs(was.dur - dur) < 0.05 then
            was.sure = sure
            return
        end
        was = was or {}
        was.start, was.dur, was.sure = start, dur, sure
        BD.lock = was
    end
    for i = 1, #BD.listen do pcall(BD.listen[i]) end
end
-- A look at your debuffs, out of a fight: the truth, and the lesson.
function BD.Read()
    if InCombatLockdown() then return end
    local s, d, a, many = BD.Find(BD.usedAt)
    if s == "blind" then
        BD.Note("your debuffs could not be read out of a fight")
        return
    end
    if s then
        local book = BD.Book(true)
        if book and not book.id then
            book.id, book.secs = a.spellId, d
            book.name = type(a.name) == "string" and not secret(a.name) and a.name or nil
            book.after = BD.usedAt and math.max(0, s - BD.usedAt) or 0
            BD.Note("learned: the debuff a bandage leaves on you")
        elseif book and math.abs((book.secs or 0) - d) > 0.5 then
            book.secs = d
        end
        BD.Set(s, d, true)
        return
    end
    -- None on you: a countdown of our own clock ends (the bandage went on
    -- someone else, or the wait is over).
    BD.Set(nil)
    local book = BD.Book(false)
    if BD.usedAt and not (book and book.id) and not BD.told and GetTime() - BD.usedAt >= BD.AFTER then
        BD.told = true
        BD.Note((many or 0) > 1 and "a bandage used: several debuffs began with it, none named for it (not guessed)"
            or "a bandage used: no debuff began on you with it")
    end
end
-- Whether a bandage used now goes on you (asked only for a use in a fight).
function BD.OnMe()
    local ok, other = pcall(function()
        return UnitExists("target") and UnitCanAssist("player", "target") and not UnitIsUnit("target", "player")
    end)
    if not ok or secret(other) then return true end
    return not other
end
-- A cast of yours: was it a bandage? Then the wait begins.
function BD.Used(spell, now)
    if not num(spell) or not BD.spells[spell] then return false end
    -- (The cast and its channel's start are one use, and so is whatever
    -- the same bandage says while its own wait runs: a channel's end.)
    if BD.usedAt and BD.usedSpell == spell and (now - BD.usedAt < 1 or BD.Left(now)) then return true end
    BD.usedAt, BD.usedSpell, BD.told = now, spell, nil
    BD.Note(InCombatLockdown() and "a bandage used, in a fight" or "a bandage used")
    local book = BD.Book(false)
    if book and num(book.secs) and book.secs > 0 and BD.OnMe() then
        BD.Set(now, book.secs + (num(book.after) and book.after or 0), false)
    end
    C_Timer.After(0.6, BD.Read)
    C_Timer.After(2, BD.Read)
    C_Timer.After(BD.AFTER + 0.5, BD.Read)
    return true
end
-- On a button of the row: the sweep and the seconds, while a bandage is on
-- it and the wait runs.
function BD.Clear(b)
    b.bdOn, b.bdS, b.bdD = nil, nil, nil
    if b.wait then b.wait:SetText("") end
    pcall(b.cd.SetCooldown, b.cd, 0, 0)
    if b.cd.SetHideCountdownNumbers then pcall(b.cd.SetHideCountdownNumbers, b.cd, false) end
end
-- A place of the row given a thing, a spell or nothing (out of a fight).
function BD.Mark(b, id)
    b.bandage = id and BD.Is(id) or nil
    if b.bandage then BD.Know(id) elseif b.bdOn then BD.Clear(b) end
end
function BD.Paint(b, now)
    local left = b.bandage and BD.Left(now) or nil
    if not left then
        if b.bdOn then BD.Clear(b) end
        return
    end
    local L = BD.lock
    -- (the sweep is set when the wait is, not at every look)
    if b.bdS ~= L.start or b.bdD ~= L.dur then
        b.bdS, b.bdD = L.start, L.dur
        pcall(b.cd.SetCooldown, b.cd, L.start, L.dur)
    end
    if not b.bdOn then
        b.bdOn = true
        -- (the seconds are ours, so the game's own are not drawn under them)
        if b.cd.SetHideCountdownNumbers then pcall(b.cd.SetHideCountdownNumbers, b.cd, true) end
        if not b.wait then
            b.wait = ns:CreateText(b.over or b, 12)
            b.wait:SetPoint("CENTER", b, "CENTER", 0, 0)
            b.wait:SetShadowOffset(1, -1)
            b.wait:SetShadowColor(0, 0, 0, 0.9)
        end
    end
    b.wait:SetText(math.ceil(left))
    BD.faces[b] = true
    if not BD.tick then
        BD.tick = CreateFrame("Frame")
        local acc = 0
        BD.tick:SetScript("OnUpdate", function(self, dt)
            acc = acc + dt
            if acc < 0.2 then return end
            acc = 0
            BD.Beat(GetTime())
        end)
    end
    BD.tick:Show()
end
-- Five times a second while a wait is drawn: the seconds; and at its end
-- the rows are told, so each draws its things' own cooldowns again.
function BD.Beat(now)
    if not BD.Left(now) then
        BD.Set(nil)
        for f in pairs(BD.faces) do
            if f.bdOn then BD.Clear(f) end
            BD.faces[f] = nil
        end
        if BD.tick then BD.tick:Hide() end
        return
    end
    for f in pairs(BD.faces) do
        BD.Paint(f, now)
        if not f.bdOn then BD.faces[f] = nil end
    end
end
function BD.Listen(fn)
    BD.listen[#BD.listen + 1] = fn
    if BD.ev then return end
    local ev = CreateFrame("Frame")
    BD.ev = ev
    pcall(ev.RegisterUnitEvent, ev, "UNIT_SPELLCAST_SUCCEEDED", "player")
    pcall(ev.RegisterUnitEvent, ev, "UNIT_SPELLCAST_CHANNEL_START", "player")
    pcall(ev.RegisterUnitEvent, ev, "UNIT_AURA", "player")
    pcall(ev.RegisterEvent, ev, "PLAYER_REGEN_ENABLED")
    pcall(ev.RegisterEvent, ev, "PLAYER_ENTERING_WORLD")
    local queued = false
    ev:SetScript("OnEvent", function(_, e, _, _, spell)
        if e == "UNIT_SPELLCAST_SUCCEEDED" or e == "UNIT_SPELLCAST_CHANNEL_START" then
            pcall(BD.Used, spell, GetTime())
            return
        end
        -- (your auras change all the time: looked at only out of a fight,
        -- at most three times a second, and only while there is something
        -- to learn or a wait that may have begun or ended)
        if e == "UNIT_AURA" then
            local book = BD.Book(false)
            if InCombatLockdown() or not ((book and book.id) or BD.usedAt) then return end
        end
        if queued then return end
        queued = true
        C_Timer.After(0.3, function()
            queued = false
            pcall(BD.Read)
        end)
    end)
end
ns.commands.bandage = function(rest)
    local book = BD.Book(false)
    if rest and rest:find("forget") then
        if book then book.id, book.secs, book.name, book.after = nil, nil, nil, nil end
        BD.Set(nil)
        ns:Print("The wait after a bandage is forgotten. Use a bandage on yourself out of a fight and it is learned again.")
        return
    end
    if book and book.id and num(book.secs) then
        ns:Print(string.format("The wait after a bandage: %d s (%s), learned from the game.  /men bandage forget: learn it again",
            math.floor(book.secs + 0.5), tostring(book.name or ("debuff " .. tostring(book.id)))))
    else
        ns:Print("The wait after a bandage is not learned yet: use a bandage on yourself out of a fight once, and from then on it counts down in a fight too.")
    end
end
-- ── end of the wait between bandages ──────────────────────────────────────

-- ── A quickslot's row kept open (0.1.959) ────────────────────────────────
-- Asked for: "let's add right-click functionality to the quickpips around
-- the minimap, right-click toggles a menu to stay open until closed".
--
-- The rows are the three that open from a disc on the map's rim: food and
-- drink, potions, professions. Until now a row closed after anything on it
-- was used and at a click anywhere else. A RIGHT click on its disc now opens
-- it KEPT: using a thing leaves it open, a click elsewhere leaves it open,
-- and in a fight the unseen button that closes a row at the next click is
-- not there. Any click on the disc closes it. A right click on a row that is
-- open and not kept keeps it.
--
-- All of it has to hold in a fight, so every opening and closing goes
-- through ONE piece of guarded code on the row (`_op`), reached from the
-- disc's click, from a row button's click, from the unseen button, and from
-- our plain code out of a fight (`FP.Run`, by the game's `Execute`). Read in
-- the game's source (Blizzard_RestrictedAddOnEnvironment): a guarded snippet
-- may show, hide and place only frames that are guarded themselves, a frame
-- placed against must be guarded too, and a snippet started by a plain
-- `Show` or `Hide` of ours is refused ("Cannot call restricted closure from
-- insecure code"): hence no show / hide template, and `Execute`.
--
-- TWO ROWS ON ONE SIDE: the potions' disc is one place up the rim from the
-- food's, 20 to 29 units higher, and a row is 30 high, so the two rows lie
-- over each other when both are open. That could not happen before (a click
-- on the second disc closed the first row). Now the upper row stands on top
-- of the lower one while that is seen, and at its own disc otherwise
-- (`_lay`), keeping its own distance from the map.
--
-- Kept open lasts until a reload or a logout (0.1.1048; "pinning a quickpip
-- menu open keeps it open forever until i close it. let's have it close on
-- reload/logout"). From 0.1.959 it was written down for the character
-- (MinimalUIDB.quickPin) and opened again at the next login: that table is
-- thrown away at the first wiring and nothing writes it any more.
-- MinimalUIDB.quickpin counts what happened, in words: READ IT FIRST.
local FP = {}
EX.FlyPin = FP
FP.GAP = 4
-- what happened, on the row (self):
--   "toggle"  a plain click on its disc      "pin"   a right click on its disc
--   "away"    a thing on it was used, or a click elsewhere
--   "lay"     nothing: places only
FP.OP = [[
    local op = ...
    local kept = self:GetAttribute("pinned")
    if op == "toggle" then
        if kept then self:SetAttribute("pinned", nil) end
        if self:IsShown() then self:Hide() else self:Show() end
    elseif op == "pin" then
        if kept and self:IsShown() then
            self:SetAttribute("pinned", nil)
            self:Hide()
        else
            self:SetAttribute("pinned", true)
            self:Show()
        end
    elseif op == "away" then
        if not kept then self:Hide() end
    end
    local hold = self:GetFrameRef("hold")
    if hold then
        if self:GetAttribute("pinned") then hold:Hide() else hold:Show() end
    end
    self:RunAttribute("_lay")
    local up = self:GetFrameRef("above")
    if up then up:RunAttribute("_lay") end
]]
-- where a row stands: on the row under it while that is seen, else at its
-- own disc. A row with none under it is never moved.
FP.LAY = [[
    local below, home = self:GetFrameRef("below"), self:GetFrameRef("home")
    if below and home then
        local p = self:GetAttribute("laypoint")
        self:ClearAllPoints()
        if below:IsVisible() then
            self:SetPoint(p, below, self:GetAttribute("layover"), self:GetAttribute("laydx") or 0, self:GetAttribute("laygap") or 0)
        else
            self:SetPoint(p, home, self:GetAttribute("layhome"), 0, 0)
        end
    end
]]
FP.CLICK = [[
    if not down then return end
    self:GetFrameRef("row"):RunAttribute("_op", button == "RightButton" and "pin" or "toggle")
]]
-- a button on the row: the row is looked at once the click is through (on
-- the way up, after the thing has been used on whichever edge the game uses)
FP.PRE = [[ if not down then return nil, "close" end ]]
FP.POST = [[ owner:RunAttribute("_op", "away") ]]
FP.CATCH = [[ self:GetFrameRef("row"):RunAttribute("_op", "away") ]]

function FP.Note(what)
    if not MinimalUIDB then return end
    local t = MinimalUIDB.quickpin
    if type(t) ~= "table" then t = {}; MinimalUIDB.quickpin = t end
    t[what] = (t[what] or 0) + 1
end
-- what 0.1.959 to 0.1.1047 kept of rows left open: let go, once
function FP.Forget()
    if not MinimalUIDB or MinimalUIDB.quickPin == nil then return false end
    MinimalUIDB.quickPin = nil
    FP.Note("rows kept open by an older version: forgotten")
    return true
end
-- From our plain code, out of a fight only: the same guarded code a click
-- runs. False where it could not be done.
function FP.Run(fly, op)
    if InCombatLockdown() then return false end
    local ok, err = pcall(function() fly:Execute('self:RunAttribute("_op", "' .. op .. '")') end)
    if ok then return true end
    FP.Note("our own code could not reach the row: " .. tostring(err):sub(1, 80))
    -- (a row not kept open must still close at a click elsewhere)
    if op == "away" and not fly:GetAttribute("pinned") then pcall(fly.Hide, fly) end
    return false
end
-- A disc and its row made into one. `o`: name (the disc's), title, side,
-- changed() (the disc is painted again). Hands back the table the row is
-- known by: anchor, fly, hold, catcher, kept (is it kept open), x (the
-- disc's distance from the map's middle, set as it is placed).
function FP.Wire(anchor, fly, btns, o)
    local w = { anchor = anchor, fly = fly, name = o.name, title = o.title or o.name, side = o.side or 1, kept = false }
    anchor:SetFrameRef("row", fly)
    anchor:SetAttribute("_onclick", FP.CLICK)
    fly:SetAttribute("_op", FP.OP)
    fly:SetAttribute("_lay", FP.LAY)
    for _, b in ipairs(btns) do
        SecureHandlerWrapScript(b, "OnClick", fly, FP.PRE, FP.POST)
        b:SetFrameLevel(fly:GetFrameLevel() + 3)
    end
    -- A click anywhere else closes a row that is not kept open.
    --   * Out of a fight the game tells us of every mouse press, and the row
    --     is put away: the click still does whatever it was for.
    --   * In a fight only guarded code may hide it, so an unseen button lies
    --     across the whole screen behind the row (there only in a fight, and
    --     only while the row is open and not kept); it closes the row, and
    --     that one click goes no further. For a row kept open its holder is
    --     hidden: nothing may lie across the screen for a whole fight.
    local hold = CreateFrame("Frame", nil, fly, "SecureHandlerBaseTemplate")
    hold:SetAllPoints(fly)
    local catcher = CreateFrame("Button", nil, hold, "SecureHandlerClickTemplate")
    catcher:SetAllPoints(UIParent)
    catcher:SetFrameLevel(fly:GetFrameLevel())
    catcher:RegisterForClicks("AnyDown")
    catcher:SetFrameRef("row", fly)
    catcher:SetAttribute("_onclick", FP.CATCH)
    if RegisterStateDriver then pcall(RegisterStateDriver, catcher, "visibility", "[combat] show; hide") else catcher:Hide() end
    fly:SetFrameRef("hold", hold)
    w.hold, w.catcher = hold, catcher
    local blur = CreateFrame("Frame")
    if pcall(blur.RegisterEvent, blur, "GLOBAL_MOUSE_DOWN") then
        blur:SetScript("OnEvent", function()
            if InCombatLockdown() or not fly:IsShown() or fly:GetAttribute("pinned") then return end
            if anchor:IsMouseOver() then return end
            for _, pb in ipairs(btns) do
                if pb:IsShown() and pb:IsMouseOver() then return end
            end
            FP.Run(fly, "away")
        end)
    end
    -- Kept or let go: guarded code decides it (in a fight too), plain code
    -- hears of it here and has the disc painted.
    fly:HookScript("OnAttributeChanged", function(_, name, value)
        if name ~= "pinned" then return end
        local on = value and true or false
        if on == w.kept then return end
        w.kept = on
        FP.Note(w.title .. (on and ": kept open" or ": let go") .. (InCombatLockdown() and ", in a fight" or ""))
        if o.changed then pcall(o.changed) end
    end)
    FP.Forget()
    return w
end
-- Two rows on one side: `up` stands on `low` while that is seen.
function FP.Link(low, up)
    if not (low and up) or InCombatLockdown() then return false end
    local left = (up.side or 1) < 0
    low.fly:SetFrameRef("above", up.fly)
    up.fly:SetFrameRef("below", low.fly)
    up.fly:SetFrameRef("home", up.anchor)
    up.fly:SetAttribute("laypoint", left and "BOTTOMRIGHT" or "BOTTOMLEFT")
    up.fly:SetAttribute("layover", left and "TOPRIGHT" or "TOPLEFT")
    up.fly:SetAttribute("layhome", left and "TOPLEFT" or "TOPRIGHT")
    up.fly:SetAttribute("laygap", FP.GAP)
    up.low, low.up = low, up
    FP.Seat(up)
    return true
end
-- After a disc has been placed: how far the upper row's own corner is from
-- the lower row's, and both rows put where they belong.
function FP.Seat(w)
    local up = w.low and w or w.up
    if not up or InCombatLockdown() then return end
    up.fly:SetAttribute("laydx", (up.x or 0) - (up.low.x or 0))
    FP.Run(up.fly, "lay")
end
-- After a row has been filled (out of a fight), `n` things on it. A row with
-- nothing on it and not kept open is put away; one kept open is left as it
-- is, unseen with its disc, and is back when there is something again.
function FP.After(w, n)
    if InCombatLockdown() then return end
    if n == 0 then FP.Run(w.fly, "away") end
    FP.Seat(w)
end
-- ── end of a quickslot's row kept open ────────────────────────────────────

-- ── What you can't use is left off a row (0.1.979) ───────────────────────
-- Asked for: "let's not place potions the character can't use, in the
-- potions quickpip". The row took everything in the bags of the right kind:
-- a potion of a level not yet reached, a bandage needing more First Aid.
-- Whether you could is asked the way the bags' red wash asks it: the game
-- writes what you fall short of in red on the thing's own tooltip
-- (ns.ItemUnusable, Theme.lua: a level, a skill, a class), and the level is
-- asked plainly besides. One rule for the potions' row and the food's.
--   FU.Can(id)   -> true / false; a second value true while the game is
--                   still fetching the thing (no verdict: it stays on the
--                   row and is asked about again)
--   FU.Pick(have, is, usable, out) -> fills out; true if any is still fetched
--   FU.Again(st, waiting) -> whether to look once more (FU.TRIES in a row)
--   FU.Wipe()    what was decided is forgotten: a level gained, a skill, a
--                new place (FU.EVENTS)
-- MinimalUIDB.flyskip: what was left off this session and the red line that
-- said so, by the thing's name. READ IT FIRST if something is missing from
-- a row.
local FU = { cant = {}, AGAIN = 1.5, TRIES = 4, KEEP = 24,
             EVENTS = { PLAYER_LEVEL_UP = true, SKILL_LINES_CHANGED = true, PLAYER_ENTERING_WORLD = true, ZONE_CHANGED_NEW_AREA = true } }
EX.FlyUse = FU
function FU.Note(id, why)
    local db = MinimalUIDB
    if not db then return end
    if not FU.noted then FU.noted = true; db.flyskip = {} end
    if type(db.flyskip) ~= "table" then db.flyskip = {} end
    local name = itemName(id)
    if db.flyskip[name] == nil then
        local n = 0
        for _ in pairs(db.flyskip) do n = n + 1 end
        if n >= FU.KEEP then return end
    end
    db.flyskip[name] = tostring(ns.version) .. ": " .. why
end
function FU.Can(id)
    local have = FU.cant[id]
    if have ~= nil then return not have, false end
    local why, known, wait = nil, false, false
    if type(ns.ItemUnusable) == "function" then
        local ok, w, again = pcall(ns.ItemUnusable, "item:" .. tostring(id))
        if ok then
            if again == true then wait = true
            else
                known = true
                if type(w) == "string" and not secret(w) and w ~= "" then why = w end
            end
        end
    end
    if not why then
        -- (the level, asked plainly: as the bags do)
        local f = (C_Item and C_Item.GetItemInfo) or _G.GetItemInfo
        local need
        if type(f) == "function" then
            local ok, _, _, _, _, lv = pcall(f, id)
            if ok then need = lv end
        end
        local mine = type(UnitLevel) == "function" and call(UnitLevel, "player") or nil
        if num(need) and num(mine) then
            known = true
            if need > mine then
                local pat = type(_G.ITEM_MIN_LEVEL) == "string" and _G.ITEM_MIN_LEVEL or "Requires Level %d"
                local ok, said = pcall(string.format, pat, need)
                why = ok and said or ("Requires Level " .. need)
            end
        end
    end
    if why then
        FU.cant[id] = true
        FU.Note(id, why)
        return false, false
    end
    if known and not wait then
        FU.cant[id] = false
        return true, false
    end
    return true, true
end
function FU.Pick(have, is, usable, out)
    local waiting = false
    for id in pairs(have) do
        if is(id) then
            local can, wait = true, false
            if usable then
                local ok, c, w = pcall(FU.Can, id)
                if ok then can, wait = c, w end
            end
            if wait then waiting = true end
            if can then out[#out + 1] = id end
        end
    end
    return waiting
end
function FU.Again(st, waiting)
    if not waiting then st.tries = 0 return false end
    if (st.tries or 0) >= FU.TRIES then return false end
    st.tries = (st.tries or 0) + 1
    return true
end
function FU.Wipe() wipe(FU.cant) end
-- ── end of what you can't use ─────────────────────────────────────────────

local function buildFlyout(spec)
    local S = 24
    local anchor = CreateFrame("Button", spec.name, UIParent, "SecureHandlerClickTemplate")
    anchor:SetSize(S, S)
    anchor:RegisterForClicks("AnyDown", "AnyUp")
    anchor:SetFrameStrata("MEDIUM")
    anchor:SetFrameLevel(6)
    anchor:Hide()
    local ring = anchor:CreateTexture(nil, "BACKGROUND")
    ring:SetAllPoints()
    ring:SetTexture(MEDIA .. "circle.tga")
    ring:SetVertexColor(T.border[1], T.border[2], T.border[3], 1)
    local fill = anchor:CreateTexture(nil, "BORDER")
    fill:SetPoint("TOPLEFT", 1.5, -1.5)
    fill:SetPoint("BOTTOMRIGHT", -1.5, 1.5)
    fill:SetTexture(MEDIA .. "circle.tga")
    fill:SetVertexColor(0.06, 0.06, 0.07, 1)
    local glyph = anchor:CreateTexture(nil, "ARTWORK")
    glyph:SetSize(17, 17)
    -- (spec.nudge: where a picture's drawing does not sit in the middle of
    -- its square. Half a unit is one pixel on the player's screen.)
    glyph:SetPoint("CENTER", spec.nudge and spec.nudge[1] or 0, spec.nudge and spec.nudge[2] or 0)
    glyph:SetTexture(MEDIA .. spec.glyph)
    glyph:SetVertexColor(T.text[1], T.text[2], T.text[3], 1)

    local fly = CreateFrame("Frame", spec.row, anchor, "SecureHandlerBaseTemplate")
    fly:SetFrameStrata("HIGH")
    local side = spec.side or 1
    if side < 0 then fly:SetPoint("BOTTOMRIGHT", anchor, "TOPLEFT", 0, 0)
    else fly:SetPoint("BOTTOMLEFT", anchor, "TOPRIGHT", 0, 0) end
    fly:SetSize(PO_SIZE, PO_SIZE)
    fly:Hide()
    -- (0.1.959: what a click on the disc does is FP's, above: a right click
    -- keeps the row open. The disc's ring stays lit while its row is kept.)
    local wire, hover = nil, false
    local function look()
        local c = (hover or (wire and wire.kept)) and T.accent or T.border
        ring:SetVertexColor(c[1], c[2], c[3], 1)
    end
    -- (No tooltip while the row is open: it sat on top of the row.)
    fly:HookScript("OnShow", function() if GameTooltip:IsOwned(anchor) then GameTooltip:Hide() end end)
    anchor:SetScript("OnEnter", function(self)
        hover = true
        look()
        if fly:IsShown() then return end
        GameTooltip:SetOwner(self, "ANCHOR_TOP")
        GameTooltip:SetText(spec.title, 1, 1, 1)
        GameTooltip:AddLine("Right-click: keep it open", 0.6, 0.6, 0.65)
        GameTooltip:Show()
    end)
    anchor:SetScript("OnLeave", function()
        hover = false
        look()
        GameTooltip:Hide()
    end)

    local btns = {}
    for i = 1, PO_MAX do
        local b = CreateFrame("Button", spec.btn .. i, fly, "SecureActionButtonTemplate")
        b:SetSize(PO_SIZE, PO_SIZE)
        b:SetPoint(side < 0 and "BOTTOMRIGHT" or "BOTTOMLEFT", fly, side < 0 and "BOTTOMRIGHT" or "BOTTOMLEFT",
            side * ((i - 1) % PO_ROW) * (PO_SIZE + PO_GAP),
            math.floor((i - 1) / PO_ROW) * (PO_SIZE + PO_GAP))
        b:RegisterForClicks("AnyDown", "AnyUp")
        -- (0.1.831: which spell this press starts, for the look that
        -- decides whether the bags or the sheet open: Bags.lua "A spell
        -- that wants an item")
        b:HookScript("PreClick", function(self) if self.spell and ns.AimHint then ns.AimHint(self.spell) end end)
        -- (0.1.1241: the professions window put away under Curios or the
        -- map: a press on its own button shows it. Professions.lua)
        if spec.btn == "MeniscusProfBtn" and ns.ProfButton then ns.ProfButton(b) end
        b:Hide()
        -- (The row closes once the click is through, unless it is kept
        -- open: FP.Wire, after the buttons are made.)
        local mask = b:CreateMaskTexture()
        mask:SetTexture(MEDIA .. "rounded.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
        mask:SetAllPoints()
        local bring = b:CreateTexture(nil, "BACKGROUND")
        bring:SetAllPoints()
        bring:SetColorTexture(T.border[1], T.border[2], T.border[3], 1)
        bring:AddMaskTexture(mask)
        local imask = b:CreateMaskTexture()
        imask:SetTexture(MEDIA .. "rounded.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
        imask:SetPoint("TOPLEFT", 1.5, -1.5); imask:SetPoint("BOTTOMRIGHT", -1.5, 1.5)
        local icon = b:CreateTexture(nil, "ARTWORK")
        icon:SetAllPoints(imask)
        icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
        icon:AddMaskTexture(imask)
        local cd = CreateFrame("Cooldown", nil, b, "CooldownFrameTemplate")
        cd:SetAllPoints(imask)
        pcall(cd.SetDrawEdge, cd, false)
        local over = CreateFrame("Frame", nil, b)
        over:SetAllPoints()
        over:SetFrameLevel(cd:GetFrameLevel() + 1)
        local count = ns:CreateText(over, 10)
        count:SetPoint("BOTTOMRIGHT", -3, 3)
        count:SetShadowOffset(1, -1)
        count:SetShadowColor(0, 0, 0, 0.9)
        b.ring, b.icon, b.cd, b.count = bring, icon, cd, count
        b.over = over
        b:SetScript("OnEnter", function(self)
            self.ring:SetColorTexture(T.accent[1], T.accent[2], T.accent[3], 1)
            if not (self.item or self.spell) then return end
            GameTooltip:SetOwner(self, "ANCHOR_TOP")
            if self.spell then
                if GameTooltip.SetSpellByID then GameTooltip:SetSpellByID(self.spell) end
            elseif GameTooltip.SetItemByID then
                GameTooltip:SetItemByID(self.item)
            end
            GameTooltip:Show()
        end)
        b:SetScript("OnLeave", function(self)
            self.ring:SetColorTexture(T.border[1], T.border[2], T.border[3], 1)
            GameTooltip:Hide()
        end)
        btns[i] = b
    end

    -- The disc's click, a click on the row, a click anywhere else, and the
    -- row kept open by a right click: "A quickslot's row kept open", above.
    wire = FP.Wire(anchor, fly, btns, { name = spec.name, title = spec.title, side = side, changed = look })

    -- Counts and cooldowns: plain drawing, fine at any time.
    local function update(spellsOnly)
        for _, b in ipairs(btns) do
            if b.spell then
                local okc, c = pcall(C_Spell.GetSpellCooldown, b.spell)
                if okc and type(c) == "table" then pcall(b.cd.SetCooldown, b.cd, c.startTime, c.duration) end
            elseif b.item and not spellsOnly then
                local n = itemCount(b.item)
                b.count:SetText(n > 1 and n or "")
                b.icon:SetDesaturated(n == 0)
                b.icon:SetAlpha(n == 0 and 0.4 or 1)
                -- (0.1.862: the wait between bandages is drawn in place of
                -- a bandage's own cooldown while it runs)
                if b.bdOn or b.bandage then BD.Paint(b, GetTime()) end
                local f = CC.GetItemCooldown or _G.GetItemCooldown
                if f and not b.bdOn then
                    local ok, start, dur = pcall(f, b.item)
                    if ok and start ~= nil and dur ~= nil then pcall(b.cd.SetCooldown, b.cd, start, dur) end
                end
            end
        end
    end
    if not spec.spells then BD.Listen(function() update() end) end
    -- Which potions, and where the flask sits: out of combat only.
    local stale, have, order = false, {}, {}
    -- (Which places of `order` are spells; the spells after the bag's
    -- things, read again only when your spells change.)
    local asSpell, extra, extraStale = {}, {}, true
    -- (0.1.979: looked at again while the game is still fetching a thing)
    local soon
    local fetch = {}
    local function byRank(a, b)
        local ra, rb = spec.rank(a), spec.rank(b)
        if ra ~= rb then return ra < rb end
        return a > b
    end
    local function assign()
        if InCombatLockdown() then stale = true return end
        stale = false
        wipe(have); wipe(order); wipe(asSpell)
        if spec.spells then
            pcall(spec.spells, order)
            for i = 1, #order do asSpell[i] = true end
        else
            -- (The spells first: a mage's gems are known by them.)
            if spec.extra and extraStale then
                extraStale = false
                wipe(extra)
                pcall(spec.extra, extra)
            end
            for bag = 0, (NUM_BAG_SLOTS or 4) do scanIDs(have, bag) end
            -- (0.1.979: what you can't use is left off: FU, above)
            local waiting = FU.Pick(have, spec.is, spec.usable, order)
            if FU.Again(fetch, waiting) then C_Timer.After(FU.AGAIN, function() soon() end) end
            table.sort(order, byRank)
            if spec.extra then DISC.merge(order, asSpell, extra, PO_MAX) end
        end
        local dome = _G.MinimalUI_MinimapDome
        anchor:ClearAllPoints()
        if dome then
            -- Low on the rim, just above the panel's top edge.
            local MMm = ns.modules.Minimap
            local rx, ry
            if MMm and MMm.RimOffset then rx, ry = MMm.RimOffset(S) end
            if not rx then rx = dome:GetWidth() / 2 * 0.7071; ry = rx end
            if (spec.slot or 0) > 0 then
                -- The next place up: one disc's width further round the rim.
                local R = math.sqrt(rx * rx + ry * ry)
                local th = math.atan2(ry, rx) + spec.slot * (S + 5) / R
                rx, ry = R * math.cos(th), R * math.sin(th)
            end
            anchor:SetPoint("CENTER", dome, "CENTER", side * rx, ry)
            wire.x = side * rx
        else
            anchor:SetPoint("BOTTOM", UIParent, "BOTTOM", side * (120 + (spec.slot or 0) * 30), 150)
            wire.x = side * (120 + (spec.slot or 0) * 30)
        end
        for i, b in ipairs(btns) do
            local id = order[i]
            if id and asSpell[i] then
                b.spell, b.item = id, nil
                BD.Mark(b, nil)
                b:SetAttribute("type", "spell")
                b:SetAttribute("spell", id)
                local tex = C_Spell.GetSpellTexture and call(C_Spell.GetSpellTexture, id)
                b.icon:SetTexture(tex or 134400)
                b.icon:SetDesaturated(false)
                b.icon:SetAlpha(1)
                b.count:SetText("")
                b:Show()
            elseif id then
                b.item, b.spell = id, nil
                BD.Mark(b, id)
                b:SetAttribute("type", "item")
                b:SetAttribute("item", "item:" .. id)
                local f = C_Item and C_Item.GetItemIconByID
                local tex = f and call(f, id)
                b.icon:SetTexture(tex or 134400)
                b:Show()
            else
                b.item, b.spell = nil, nil
                BD.Mark(b, nil)
                b:SetAttribute("type", nil)
                b:Hide()
            end
        end
        local n = math.min(#order, PO_MAX)
        local across = math.min(n, PO_ROW)
        fly:SetWidth(math.max(1, across * PO_SIZE + math.max(0, across - 1) * PO_GAP))
        -- (as high as its rows: a row standing on this one starts at its top)
        local rows = math.max(1, math.ceil(n / PO_ROW))
        fly:SetHeight(rows * PO_SIZE + (rows - 1) * PO_GAP)
        anchor:SetShown(n > 0)
        -- (put away when empty unless kept open; opened again if it was
        -- kept open when last played; the rows on this side placed)
        FP.After(wire, n)
        update()
    end
    local due = false
    soon = function()
        if due then return end
        due = true
        C_Timer.After(0.3, function()
            due = false
            ns.Timed(spec.label, function() pcall(assign); if stale then pcall(update) end end)
        end)
    end
    local ev = CreateFrame("Frame")
    for _, e in ipairs(spec.spells and { "SPELLS_CHANGED", "SKILL_LINES_CHANGED", "PLAYER_ENTERING_WORLD", "PLAYER_REGEN_ENABLED", "SPELL_UPDATE_COOLDOWN" }
                       or { "BAG_UPDATE_DELAYED", "PLAYER_ENTERING_WORLD", "PLAYER_REGEN_ENABLED", "BAG_UPDATE_COOLDOWN" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    if spec.extra then
        pcall(ev.RegisterEvent, ev, "SPELLS_CHANGED")
        pcall(ev.RegisterEvent, ev, "SPELL_UPDATE_COOLDOWN")
    end
    -- (0.1.979: a level gained, a skill, a new place: what you could not
    -- use is asked about again)
    if spec.usable then
        for e in pairs(FU.EVENTS) do pcall(ev.RegisterEvent, ev, e) end
    end
    ev:SetScript("OnEvent", function(_, e)
        -- (Spell cooldowns move at every cast: only the spells' places are
        -- looked at then, and a row with no spell on it not at all.)
        if e == "SPELL_UPDATE_COOLDOWN" then
            if spec.spells or #extra > 0 then pcall(update, true) end
            return
        end
        if e == "BAG_UPDATE_COOLDOWN" then pcall(update) return end
        if e == "SPELLS_CHANGED" or e == "PLAYER_ENTERING_WORLD" then extraStale = true end
        if spec.usable and FU.EVENTS[e] then
            FU.Wipe()
            -- (the game may not know the new level in the event's own
            -- moment: one more look)
            if e == "PLAYER_LEVEL_UP" then C_Timer.After(2, function() FU.Wipe(); soon() end) end
        end
        if e == "PLAYER_REGEN_ENABLED" and not stale then return end
        soon()
    end)
    -- (Item names may not be known the moment you log in.)
    -- (And once inside login, for a reload mid-fight: later is locked.)
    ns.AfterInit(function() pcall(assign); pcall(update) end)
    -- (And the spellbook may not be, either.)
    C_Timer.After(2, function() extraStale = true; soon() end)
    C_Timer.After(8, function() extraStale = true; soon() end)
    return wire
end

-- ── Talent points waiting ─────────────────────────────────────────────────
-- A mark in the row with the mail and whisper marks while you have talent
-- points to spend: there, quiet, until you spend them. It breathes for a
-- few seconds when a point arrives and once when you log in, and otherwise
-- sits still. Click it for the talent window.
-- How many points are waiting. The client has several ways of saying, and
-- on Forever the first one tried answered "0" with a point unspent: so all
-- of them are asked and the largest answer is taken. (What each said is
-- kept in MinimalUIDB.talentdiag.) Returns the count, or 1 when the game
-- only says "yes, some".
local function unspentTalents()
    local best, said = 0, {}
    local function note(how, n)
        said[#said + 1] = how .. "=" .. tostring(n)
        if num(n) and n > best then best = n end
    end
    if type(_G.UnitCharacterPoints) == "function" then
        local ok, n = pcall(_G.UnitCharacterPoints, "player")
        note("UnitCharacterPoints", ok and n or "err")
    end
    if type(_G.GetNumUnspentTalents) == "function" then
        local ok, n = pcall(_G.GetNumUnspentTalents)
        note("GetNumUnspentTalents", ok and n or "err")
    end
    local CT, TR = C_ClassTalents, C_Traits
    if CT and CT.GetActiveConfigID and TR and TR.GetConfigInfo and TR.GetTreeCurrencyInfo then
        local okC, cfg = pcall(CT.GetActiveConfigID)
        if okC and cfg then
            local okI, info = pcall(TR.GetConfigInfo, cfg)
            if okI and type(info) == "table" and type(info.treeIDs) == "table" then
                local sum = 0
                for _, tree in ipairs(info.treeIDs) do
                    local okT, list = pcall(TR.GetTreeCurrencyInfo, cfg, tree, false)
                    if okT and type(list) == "table" then
                        for _, c in ipairs(list) do
                            if type(c) == "table" and num(c.quantity) then sum = sum + c.quantity end
                        end
                    end
                end
                note("C_Traits", sum)
            else
                note("C_Traits", "no config info")
            end
        else
            note("C_Traits", "no active config")
        end
    end
    if CT and CT.HasUnspentTalentPoints then
        local ok, yes = pcall(CT.HasUnspentTalentPoints)
        said[#said + 1] = "HasUnspentTalentPoints=" .. tostring(ok and yes)
        if ok and yes == true and best == 0 then best = 1 end
    end
    if CT and CT.HasUnspentHeroTalentPoints then
        local ok, yes = pcall(CT.HasUnspentHeroTalentPoints)
        if ok and yes == true and best == 0 then best = 1 end
    end
    -- The talent button on the micro menu lights up when points wait: the
    -- game's own opinion, where it has one.
    for _, name in ipairs({ "PlayerSpellsMicroButton", "TalentMicroButton" }) do
        local mb = _G[name]
        if mb and type(mb.HasTalentAlertToShow) == "function" then
            local ok, yes = pcall(mb.HasTalentAlertToShow, mb)
            said[#said + 1] = name .. ".alert=" .. tostring(ok and yes)
            if ok and yes and best == 0 then best = 1 end
        end
    end
    return best, table.concat(said, ", ")
end
local function buildTalentMark()
    local chip = EX:Chip("micro_talent.tga")
    local GOLDEN = { 0.95, 0.78, 0.36 }
    local was = nil
    chip.tip = function(tip)
        local n = unspentTalents()
        tip:SetText(n == 1 and "1 talent point to spend" or (n .. " talent points to spend"), 1, 1, 1)
        tip:AddLine("Click to open your talents.", 0.7, 0.7, 0.75)
    end
    -- (0.1.824) Talents are opened by the game's own button, clicked through
    -- a secure button lying over the mark: opened from our code, the game's
    -- window places the action bars as ours and they are refused in the
    -- next fight (Spellbook.lua, "left to the game"). A secure button can't
    -- follow the mark about in a fight, so it is not the mark's child: it
    -- is put where the mark is, out of a fight only, twice a second while
    -- the mark is up. The click below is the old way, reached where the
    -- button could not be made or is put aside.
    local over = ns.TalentsClicker and ns.TalentsClicker("MeniscusTalentsMark", UIParent, "the mark")
    local function old() return not over or (MinimalUIDB ~= nil and MinimalUIDB.spellswinOld == true) end
    chip.click = function()
        if InCombatLockdown() or not old() then return end
        if PlayerSpellsUtil and PlayerSpellsUtil.ToggleClassTalentFrame then pcall(PlayerSpellsUtil.ToggleClassTalentFrame)
        elseif _G.ToggleTalentFrame then pcall(_G.ToggleTalentFrame) end
    end
    if over then
        over:SetFrameStrata("LOW")
        over:SetFrameLevel(40)
        over:SetScript("OnEnter", function() local f = chip:GetScript("OnEnter"); if f then f(chip) end end)
        over:SetScript("OnLeave", function() local f = chip:GetScript("OnLeave"); if f then f(chip) end end)
        over:SetScript("PreClick", function()
            local SBm = ns.modules.Spellbook
            if SBm and SBm.Note then SBm.Note("talents: the game's own button (mark)") end
        end)
        over:Hide()
        local function seat()
            if InCombatLockdown() then return end
            local l, b = chip:GetLeft(), chip:GetBottom()
            if old() or not chip.on or not chip:IsVisible() or not l or not b then
                if over:IsShown() then over:Hide() end
                return
            end
            local k = chip:GetEffectiveScale() / UIParent:GetEffectiveScale()
            if over.l ~= l or over.b ~= b or over.k ~= k or not over:IsShown() then
                over.l, over.b, over.k = l, b, k
                over:ClearAllPoints()
                over:SetSize(22 * k, 22 * k)
                over:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", l * k, b * k)
                over:Show()
            end
        end
        ns.SeatTalentsMark = seat
        local tick, acc = CreateFrame("Frame", nil, chip), 0
        tick:SetScript("OnUpdate", function(_, dt)
            acc = acc + (dt or 0)
            if acc < 0.5 then return end
            acc = 0
            seat()
        end)
        chip:HookScript("OnHide", seat)
        local after = CreateFrame("Frame")
        after:RegisterEvent("PLAYER_REGEN_ENABLED")
        after:SetScript("OnEvent", seat)
    end
    -- The flash: the emblem's two coloured ghosts (a warm one and a cool
    -- one, as on a critical hit's number) thrown apart and drawn back into
    -- it, with a brief brightening of the emblem itself. When a point
    -- arrives, and again every 45 seconds while one waits.
    local fx = EX.Flash(chip, { size = 22, shape = MEDIA .. "circle.tga", emblem = MEDIA .. "micro_talent.tga", emblemSize = 14 })
    local function flash()
        if not chip.on then return end
        fx.Play()
    end
    C_Timer.NewTicker(45, flash)
    local function update(fresh)
        local n, how = unspentTalents()
        if MinimalUIDB then MinimalUIDB.talentdiag = "unspent " .. tostring(n) .. " via " .. tostring(how) end
        local arrived = n > 0 and (fresh or (was ~= nil and n > was))
        was = n
        -- While a point waits the emblem breathes, all the time.
        chip:Set(n > 0, GOLDEN[1], GOLDEN[2], GOLDEN[3], n > 0)
        if arrived then flash() end
    end
    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "CHARACTER_POINTS_CHANGED", "PLAYER_LEVEL_UP", "PLAYER_TALENT_UPDATE", "TRAIT_CONFIG_UPDATED",
                         "TRAIT_TREE_CURRENCY_INFO_UPDATED", "PLAYER_ENTERING_WORLD" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    ev:SetScript("OnEvent", function(_, e)
        if e == "PLAYER_ENTERING_WORLD" then
            C_Timer.After(5, function() update(true) end)
        else
            C_Timer.After(0.5, function() update() end)
        end
    end)
end

-- ── Training points waiting (0.1.757) ─────────────────────────────────────
-- A hunter's mark beside the talent one: the pet has training points and
-- there is a skill on file they would buy now (Trainer.lua,
-- ns.PetTrainable: the list is the one last seen in the training window).
-- Its tooltip says what is waiting.
--
-- A CLICK ON IT OPENS BEAST TRAINING (0.1.876, asked for: "can the icon for
-- pet training, open the train pet panel?"). Beast Training is a spell, and
-- a spell is cast only by a guarded button, so one lies over the mark, as
-- one does over the talent mark: not the mark's child (a guarded frame
-- can't follow a plain one about in a fight) but put where the mark is, out
-- of a fight only, twice a second while the mark is up. The spell is found
-- by its name in your own book; the name is asked of the game by the number
-- seen cast on this game (5149: MinimalUIDB.beastdiag), "Beast Training"
-- where the game gives none. The cast shows the game's trainer window (the
-- same record: "ClassTrainerFrame: shown true"). What happened to each
-- click is counted in MinimalUIDB.pettrainclick.
local PT = {}
EX.PetTrain = PT
PT.NUMBER, PT.WORD = 5149, "Beast Training"
PT.BUTTON = "MeniscusPetTrainMark"
function PT.Note(what)
    if not MinimalUIDB then return end
    local t = MinimalUIDB.pettrainclick
    if type(t) ~= "table" then t = {}; MinimalUIDB.pettrainclick = t end
    t[what] = (t[what] or 0) + 1
end
-- The name to cast; or nothing, and why.
function PT.Spell()
    local name = C_Spell and C_Spell.GetSpellName and call(C_Spell.GetSpellName, PT.NUMBER)
    if not (type(name) == "string" and not secret(name) and name ~= "") then name = PT.WORD end
    local info = C_Spell and C_Spell.GetSpellInfo and call(C_Spell.GetSpellInfo, name)
    local id = type(info) == "table" and num(info.spellID) and info.spellID or nil
    if not id then return nil, "no spell named " .. name .. " in your book" end
    local k
    if C_SpellBook and C_SpellBook.IsSpellKnown then k = call(C_SpellBook.IsSpellKnown, id) end
    if k == nil and _G.IsSpellKnown then k = call(_G.IsSpellKnown, id) end
    if k == false then return nil, name .. " is not learned" end
    return name
end
-- THE FIRST CLICK OF A LOGIN CASTS IT TWICE (0.1.890, the player's choice of
-- three). On record (Trainer.lua, MinimalUIDB.petfirst): the first list of
-- a login calls every skill one to learn, stays so (six seconds watched, no
-- list update), and no filter rights it; the spell cast again does. So
-- until a pet's list has been seen in a session that began with a login
-- (not a reload: PT.fresh, from PLAYER_ENTERING_WORLD's first word) the
-- button is a macro of two casts. NOT KNOWN: that two casts leaving in one
-- instant give a right list (the second answer may be as wrong as the
-- first), or that the second is taken at all (a wait shared between spells
-- would refuse it with the game's red line). Trainer.lua's watch says what
-- the list read afterwards and how often the game announced a list, and
-- offers "Refresh list" on the window where it is still wrong.
function PT.Twice()
    if PT.fresh ~= true or PT.twiced then return false end
    local seen = ns.PetListsSeen and call(ns.PetListsSeen)
    return not (num(seen) and seen > 0)
end
function PT.Macro(name) return "/cast " .. name .. "\n/cast " .. name end
-- The guarded button: a cast on the release of any mouse button. None in a
-- fight (it can't be made there).
function PT.Clicker(parent)
    if InCombatLockdown() then return nil end
    local ok, b = pcall(CreateFrame, "Button", PT.BUTTON, parent, "SecureActionButtonTemplate")
    if not ok or not b then return nil end
    b:RegisterForClicks("AnyUp")
    b:SetAttribute("useOnKeyDown", false)
    b:SetAttribute("type", "spell")
    return b
end
-- Put over the mark and given the spell: out of a fight only. Put away
-- while the mark is not up or there is nothing to cast. True when it is up.
function PT.Seat(chip, over)
    if InCombatLockdown() then return over:IsShown() and true or false end
    local l, b = chip:GetLeft(), chip:GetBottom()
    local name, why
    if chip.on and chip:IsVisible() and l and b then name, why = PT.Spell() end
    if not name then
        if why and why ~= over.why then over.why = why; PT.Note("no click: " .. why) end
        if over:IsShown() then over:Hide() end
        return false
    end
    over.why = nil
    local twice = PT.Twice()
    if over.spell ~= name or over.twice ~= twice then
        over.spell, over.twice = name, twice
        over:SetAttribute("spell", name)
        over:SetAttribute("macrotext", PT.Macro(name))
        over:SetAttribute("type", twice and "macro" or "spell")
    end
    local k = chip:GetEffectiveScale() / UIParent:GetEffectiveScale()
    if over.l ~= l or over.b ~= b or over.k ~= k or not over:IsShown() then
        over.l, over.b, over.k = l, b, k
        over:ClearAllPoints()
        over:SetSize(22 * k, 22 * k)
        over:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", l * k, b * k)
        over:Show()
    end
    return true
end
-- What the last line of the tooltip says: what a click does, when it does.
-- The mark's comings and goings, in words (MinimalUIDB.petmark, the last
-- eight): how long after a skill was bought it went says whether it goes
-- at once (0.1.905).
function PT.MarkWords(on, points, n, since)
    local s = (on and "shown" or "gone") .. ": " .. tostring(points or "no") .. " points, "
        .. (n and (n .. " to buy") or "no list on file")
    if since and since >= 0 and since < 60 then s = s .. string.format(", %.1f s after a skill was bought", since) end
    return s
end
function PT.Mark(on, points, n)
    if not MinimalUIDB then return end
    local t = MinimalUIDB.petmark
    if type(t) ~= "table" then t = {}; MinimalUIDB.petmark = t end
    local at = ns.petBoughtAt
    t[#t + 1] = tostring(ns.version) .. " " .. PT.MarkWords(on, points, n, at and (GetTime() - at) or nil)
    while #t > 8 do table.remove(t, 1) end
end
function PT.Hint(over)
    if over and over:IsShown() then return "Click to open Beast Training." end
    return "Cast Beast Training to teach your pet."
end
local function buildPetTrainMark()
    local _, class = UnitClass("player")
    if class ~= "HUNTER" then return end
    local chip = EX:Chip("micro_class_hunter.tga")
    local GREEN = { 0.55, 0.85, 0.40 }
    chip.tip = function(tip)
        local points, list = 0, nil
        if ns.PetTrainable then points, list = ns.PetTrainable() end
        points = points or 0
        tip:SetText(points == 1 and "1 training point to spend" or (points .. " training points to spend"), 1, 1, 1)
        for i = 1, math.min(list and #list or 0, 6) do
            local e = list[i]
            tip:AddDoubleLine(e.n, e.c .. " TP", 0.9, 0.9, 0.92, 0.7, 0.7, 0.75)
        end
        if list and #list > 6 then tip:AddLine("and " .. (#list - 6) .. " more", 0.7, 0.7, 0.75) end
        tip:AddLine(PT.Hint(PT.over), 0.7, 0.7, 0.75)
    end
    -- The button over it: made at the first look out of a fight, then kept
    -- on the mark (PT.Seat). Where it can't be made the mark stays a sign.
    local function seat()
        if InCombatLockdown() then return end
        local over = PT.over
        if not over then
            if PT.failed then return end
            over = PT.Clicker(UIParent)
            if not over then
                PT.failed = true
                PT.Note("no click: the button could not be made")
                return
            end
            PT.over = over
            over:SetFrameStrata("LOW")
            over:SetFrameLevel(40)
            over:SetScript("OnEnter", function() local f = chip:GetScript("OnEnter"); if f then f(chip) end end)
            over:SetScript("OnLeave", function() local f = chip:GetScript("OnLeave"); if f then f(chip) end end)
            -- (What came of it, a moment later: is the training window up?)
            over:SetScript("PostClick", function(self)
                PT.Note("clicked")
                -- (0.1.890: that was the two casts; from here on it is one.
                -- In a fight the button stays as it is until the fight ends.)
                if self.twice then
                    PT.twiced = true
                    ns.petTwiceAt = GetTime()
                    PT.Note("the first click of a login: cast twice")
                    PT.Seat(chip, self)
                end
                C_Timer.After(1.5, function()
                    local w = _G.ClassTrainerFrame
                    local up = w and w.IsShown and w:IsShown()
                    PT.Note(up and "after a click: the training window was up" or "after a click: no training window a moment later")
                end)
            end)
            over:Hide()
        end
        PT.Seat(chip, over)
    end
    PT.Look = seat
    local tick, acc = CreateFrame("Frame", nil, chip), 0
    tick:SetScript("OnUpdate", function(_, dt)
        acc = acc + (dt or 0)
        if acc < 0.5 then return end
        acc = 0
        seat()
    end)
    chip:HookScript("OnHide", seat)
    local after = CreateFrame("Frame")
    after:RegisterEvent("PLAYER_REGEN_ENABLED")
    -- (0.1.890: did this session begin with a login? The first entering of
    -- the world says; later ones, and a reload's, do not change it.)
    pcall(after.RegisterEvent, after, "PLAYER_ENTERING_WORLD")
    after:SetScript("OnEvent", function(_, e, login)
        if e == "PLAYER_ENTERING_WORLD" and PT.fresh == nil then PT.fresh = (login == true) end
        seat()
    end)
    -- (0.1.872, seen in game: "the green hunter mark is there but not very
    -- visible like the talent point one is. this might need some
    -- green-white flash". It breathes now while it shows, as the talent
    -- mark does, and plays that mark's flash in green and white: as it
    -- comes up, and every 45 seconds while it stays.)
    local fx = EX.Flash(chip, { size = 22, shape = MEDIA .. "circle.tga", emblem = MEDIA .. "micro_class_hunter.tga", emblemSize = 14,
                                warm = { 0.40, 1.00, 0.45 }, cool = { 0.92, 1.00, 0.92 }, glow = { 0.70, 1.00, 0.65 } })
    C_Timer.NewTicker(45, function() if chip.on then fx.Play() end end)
    local due, was = false, false
    local function update()
        due = false
        local points, list = nil, nil
        if ns.PetTrainable then points, list = ns.PetTrainable() end
        local on = (points or 0) > 0 and list ~= nil and #list > 0
        chip:Set(on, GREEN[1], GREEN[2], GREEN[3], on)
        if on and not was then fx.Play() end
        if on ~= was then pcall(PT.Mark, on, points, list and #list or nil) end
        was = on
    end
    local function soon(t)
        if due then return end
        due = true
        C_Timer.After(t or 0.5, function() pcall(update); due = false end)
    end
    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "PLAYER_ENTERING_WORLD", "PET_BAR_UPDATE", "UNIT_PET_TRAINING_POINTS", "TRAINER_UPDATE", "TRAINER_CLOSED",
                         "PET_UI_UPDATE", "PLAYER_REGEN_ENABLED" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    pcall(ev.RegisterUnitEvent, ev, "UNIT_PET", "player")
    pcall(ev.RegisterUnitEvent, ev, "UNIT_LEVEL", "pet")
    ev:SetScript("OnEvent", function(_, e) soon(e == "PLAYER_ENTERING_WORLD" and 5 or 0.5) end)
    if ns.OnPetTrainList then ns.OnPetTrainList(function() soon(0.2) end) end
end

-- ── Breath, fatigue and the like ──────────────────────────────────────────
-- The game's own bar for these (wood and gold, with the word under it) was
-- left as it came: it isn't a window, and it is only on screen while you
-- are underwater. Ours instead: a pill bar with the word and the seconds
-- left on it, blue for breath, amber for fatigue. The game's is put away.
local function buildMirror()
    local COLOR = { BREATH = { 0.36, 0.66, 1.00 }, EXHAUSTION = { 0.95, 0.76, 0.32 },
                    FEIGNDEATH = { 0.90, 0.62, 0.32 }, DEATH = { 0.92, 0.36, 0.30 } }
    local bars = {}
    local layout = timerLayout
    local function get(timer)
        local b = bars[timer]
        if b then return b end
        b = timerBar()
        local acc = 0
        b:SetScript("OnUpdate", function(self, dt)
            if self.paused then return end
            local ok, v = pcall(GetMirrorTimerProgress, timer)
            if not ok or v == nil then return end
            pcall(self.bar.SetValue, self.bar, v)
            acc = acc + dt
            if acc < 0.2 then return end
            acc = 0
            if not secret(v) and type(v) == "number" then
                local sec = math.max(0, math.ceil(v / 1000))
                self.left:SetText(sec >= 60 and string.format("%d:%02d", math.floor(sec / 60), sec % 60) or (sec .. " s"))
            else
                self.left:SetText("")
            end
        end)
        bars[timer] = b
        return b
    end
    local function start(timer, value, max, _, paused, label)
        if type(timer) ~= "string" or secret(timer) then return end
        local b = get(timer)
        local c = COLOR[timer] or T.accent
        b.bar:SetStatusBarColor(c[1], c[2], c[3])
        if not pcall(b.bar.SetMinMaxValues, b.bar, 0, max) then b.bar:SetMinMaxValues(0, 1) end
        pcall(b.bar.SetValue, b.bar, value)
        b.label:SetText((type(label) == "string" and not secret(label)) and label or "")
        b.left:SetText("")
        b.paused = (not secret(paused)) and (paused == true or (type(paused) == "number" and paused > 0)) or false
        b:Show()
        layout()
    end
    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "MIRROR_TIMER_START", "MIRROR_TIMER_STOP", "MIRROR_TIMER_PAUSE", "PLAYER_ENTERING_WORLD" }) do pcall(ev.RegisterEvent, ev, e) end
    ev:SetScript("OnEvent", function(_, e, timer, a2, a3, a4, a5, a6)
        if e == "MIRROR_TIMER_START" then
            start(timer, a2, a3, a4, a5, a6)
        elseif e == "MIRROR_TIMER_STOP" then
            local b = type(timer) == "string" and not secret(timer) and bars[timer]
            if b then b:Hide(); layout() end
        elseif e == "MIRROR_TIMER_PAUSE" then
            local b = type(timer) == "string" and not secret(timer) and bars[timer]
            if b then b.paused = (not secret(a2)) and (a2 == true or (type(a2) == "number" and a2 > 0)) or false end
        else
            -- Already running at login (you came in underwater).
            if type(GetMirrorTimerInfo) == "function" then
                for i = 1, 3 do
                    local ok, t, value, max, scale, paused, label = pcall(GetMirrorTimerInfo, i)
                    if ok and type(t) == "string" and not secret(t) and t ~= "UNKNOWN" then start(t, value, max, scale, paused, label) end
                end
            end
        end
    end)
    -- The game's own: no more events, and out of sight.
    local function quiet(fr)
        if not fr or (fr.IsForbidden and fr:IsForbidden()) then return end
        pcall(fr.UnregisterAllEvents, fr)
        pcall(fr.Hide, fr)
    end
    quiet(_G.MirrorTimerContainer)
    for i = 1, 3 do quiet(_G["MirrorTimer" .. i]) end
end

-- ── Fishing pole on, and off again ────────────────────────────────────────
-- Cast Fishing without a pole in hand and the game says "Requires Fishing
-- Pole". Here that puts the pole from your bags into your hands (and notes
-- what was in them), so the next press casts. It can't be one press: a cast
-- has to come from a key or click of yours, and by the time the pole is on,
-- that press is spent.
--
-- What you were holding goes back when the fishing is over, which the game
-- never announces, so: when a fight starts (at that very moment, while
-- hands may still be changed), when you mount, or when a minute and a half
-- has gone by without a cast or a catch. Out of combat only, like any
-- change of gear by an addon. If you change weapons yourself in between,
-- that is respected and nothing is put back.
local function buildPole()
    local MH, OH = 16, 17
    local function isPole(link)
        if type(link) ~= "string" or secret(link) or not (C_Item and C_Item.GetItemInfoInstant) then return false end
        local ok, _, _, _, _, _, classID, subID = pcall(C_Item.GetItemInfoInstant, link)
        return ok and classID == 2 and subID == 20
    end
    local function inHand(slot)
        local ok, link = pcall(GetInventoryItemLink, "player", slot)
        return ok and type(link) == "string" and not secret(link) and link or nil
    end
    local function poleInBags()
        local getLink = CC.GetContainerItemLink
        if not getLink then return nil end
        for bag = 0, (NUM_BAG_SLOTS or 4) do
            local n = call(CC.GetContainerNumSlots or _G.GetContainerNumSlots, bag)
            for slot = 1, (num(n) and n or 0) do
                local link = call(getLink, bag, slot)
                if isPole(link) then return link end
            end
        end
    end
    local equip = (C_Item and C_Item.EquipItemByName) or _G.EquipItemByName
    local fishName
    local function fishing()
        if fishName == nil then
            local f = C_Spell and C_Spell.GetSpellName
            local n = f and call(f, 7620)
            fishName = (type(n) == "string" and not secret(n) and n ~= "") and n or "Fishing"
        end
        return fishName
    end
    local was, lastFish = nil, 0 -- { mh = link, oh = link } while the pole is ours
    -- fight: a fight has just begun. The game lets weapons be changed in a
    -- fight, so it is tried there and then. (It used to be skipped whenever
    -- the game said "in combat", which it already does at that moment: you
    -- were left fighting with the pole.) If the pole is still in hand a
    -- second and a half later, the change was refused: what you held is
    -- remembered again, and goes back the moment the fight is over.
    local function restore(why, fight)
        if not was then return end
        if InCombatLockdown() and not fight then return end
        local w = was
        was = nil
        if not isPole(inHand(MH)) then return end -- you changed it yourself
        if w.mh and equip then pcall(equip, w.mh, MH) end
        if w.oh and equip then C_Timer.After(0.6, function() if fight or not InCombatLockdown() then pcall(equip, w.oh, OH) end end) end
        if fight then
            C_Timer.After(1.5, function()
                if isPole(inHand(MH)) then
                    was = was or w
                    was.fought = true
                    if MinimalUIDB then MinimalUIDB.polediag = date("%H:%M:%S") .. " the weapon would not go on as the fight began; waiting for its end" end
                else
                    ns:Print("Fishing pole put away (a fight).")
                end
            end)
            return
        end
        ns:Print("Fishing pole put away" .. (why and (" (" .. why .. ")") or "") .. ".")
    end
    local function take(early)
        if was or InCombatLockdown() or not equip or EX.db.autoPole == false then return end
        if isPole(inHand(MH)) then return end
        local pole = poleInBags()
        if not pole then return end
        was = { mh = inHand(MH), oh = inHand(OH) }
        lastFish = GetTime()
        pcall(equip, pole, MH)
        ns:Print(early and "Fishing pole equipped." or "Fishing pole equipped: cast again.")
    end
    -- (Until 0.1.771 the pole also went on while the pointer rested on a
    -- Fishing button, so one click would do. Taken out, asked for: resting
    -- the pointer on the skill changed your weapons without your say. The
    -- pole now goes on only after you have tried to cast.)
    local poleWord
    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "UI_ERROR_MESSAGE", "PLAYER_REGEN_DISABLED", "PLAYER_REGEN_ENABLED", "LOOT_OPENED" }) do pcall(ev.RegisterEvent, ev, e) end
    for _, e in ipairs({ "UNIT_SPELLCAST_CHANNEL_START", "UNIT_SPELLCAST_SUCCEEDED", "UNIT_SPELLCAST_FAILED" }) do
        pcall(ev.RegisterUnitEvent, ev, e, "player")
    end
    local lastTry = 0
    ev:SetScript("OnEvent", function(_, e, a1, a2, a3)
        if e == "PLAYER_REGEN_DISABLED" then return restore("a fight", true) end
        if e == "PLAYER_REGEN_ENABLED" then
            -- (Only what a fight left undone: fishing on between fights is
            -- not interrupted, since nothing is remembered then but the pole.)
            if was and was.fought then restore("the fight is over") end
            return
        end
        if e == "LOOT_OPENED" then if was then lastFish = GetTime() end return end
        if e == "UI_ERROR_MESSAGE" then
            -- "Requires Fishing Pole", by the game's own word for the pole.
            if type(a2) ~= "string" or secret(a2) then return end
            if poleWord == nil then
                local f = (C_Item and C_Item.GetItemSubClassInfo) or _G.GetItemSubClassInfo
                local w = f and call(f, 2, 20)
                poleWord = (type(w) == "string" and not secret(w) and w ~= "") and w or "Fishing Pole"
            end
            if a2:find(poleWord, 1, true) or a2:find("Fishing Pole", 1, true) then take() end
            return
        end
        -- A cast of yours.
        if secret(a3) or type(a3) ~= "number" then return end
        local f = C_Spell and C_Spell.GetSpellName
        local n = f and call(f, a3)
        if type(n) ~= "string" or secret(n) or n ~= fishing() then return end
        if e == "UNIT_SPELLCAST_FAILED" then
            -- (Where the game gives no "requires" message: a failed Fishing
            -- with no pole in hand is the same thing.)
            if GetTime() - lastTry > 1 then lastTry = GetTime(); take() end
        elseif was then
            lastFish = GetTime()
        end
    end)
    C_Timer.NewTicker(5, function()
        if not was or InCombatLockdown() then return end
        if not isPole(inHand(MH)) then was = nil return end
        local okM, mounted = pcall(IsMounted)
        if okM and not secret(mounted) and mounted then return restore("mounted") end
        if GetTime() - lastFish > 90 then restore("no casts for a while") end
    end)
end

-- ── Tracking back on after you die ────────────────────────────────────────
-- Dying drops your minimap tracking (Find Herbs, Find Minerals and the
-- like). What you had on is remembered while you are alive, and switched
-- back on a moment after you are (through the minimap's own tracking list,
-- as its menu does). Only what a spell of yours tracks: the map's other
-- filters aren't touched by dying. What was done is kept in
-- MinimalUIDB.trackdiag.
--
-- (0.1.798, reported: with Find Treasure and Find Herbs both on, after a
-- death "it says it does in chat, but it doesn't actually" for the herbs.
-- The old way asked the game once, for everything at the same moment, and
-- the chat line said what had been ASKED for; then the next look at the
-- list forgot whatever had not come back. Why the game let that asking go
-- by is not known. A tracking spell is a cast, so the likely reasons are
-- the shared wait between casts, or the game putting one tracking back
-- itself at that moment (the record of that day: Find Treasure was on
-- again before we asked). Neither is assumed. Now: ONE is asked for, then
-- a look whether it took; asked again, a few times, until it has; the chat
-- says only what is really on, or that it could not be done; and what was
-- on is kept until that is over. Every try, with any error the game
-- showed, is in the record.)
local function buildRetrack()
    local M = C_Minimap
    if not (M and M.GetNumTrackingTypes and M.GetTrackingInfo and M.SetTracking) then
        if MinimalUIDB then MinimalUIDB.trackdiag = "this client has no tracking list for addons" end
        return
    end
    local STEP, TRIES = 1.6, 5 -- seconds between looks; askings per tracking
    local function info(i)
        local ok, a, b, c, d = pcall(M.GetTrackingInfo, i)
        if not ok then return nil end
        if type(a) == "table" then return a.name, a.active, a.type end -- (newer clients: one table)
        return a, c, d                                                  -- (older: name, texture, active, type)
    end
    local had = {} -- names of spell tracking that was on, last time you were seen alive
    local function alive()
        local ok, dead = pcall(UnitIsDeadOrGhost, "player")
        return ok and not secret(dead) and not dead
    end
    -- The spell tracking in the list now: name -> { i = its place, on = is it on }.
    local function state()
        local n = call(M.GetNumTrackingTypes)
        if not num(n) then return nil end
        local t = {}
        for i = 1, n do
            local name, active, kind = info(i)
            if type(name) == "string" and not secret(name) and kind == "spell" and not secret(active) then
                t[name] = { i = i, on = active and true or false }
            end
        end
        return t
    end
    local function note()
        if not alive() then return end
        local st = state()
        if not st then return end
        wipe(had)
        for name, s in pairs(st) do
            if s.on then had[#had + 1] = name end
        end
        table.sort(had)
    end
    local waiting = false -- dead, or putting things back: what was on is not looked at anew
    local job             -- the putting back that is under way
    local errs = CreateFrame("Frame")
    errs:SetScript("OnEvent", function(_, _, _, msg)
        if job and type(msg) == "string" and not secret(msg) then job.err = msg end
    end)
    local function say(str)
        local j = job
        if j and #j.log < 30 then j.log[#j.log + 1] = string.format("+%.1f ", GetTime() - j.t0) .. tostring(str):sub(1, 200) end
    end
    local function finish(st)
        local j = job
        if not j then return end
        local back, failed = {}, {}
        for _, name in ipairs(j.want) do
            if j.asks[name] then
                local s = st and st[name]
                if s and s.on then back[#back + 1] = name else failed[#failed + 1] = name end
            end
        end
        say("done: on " .. (#back > 0 and table.concat(back, ", ") or "none asked for")
            .. (#failed > 0 and ("; NOT on " .. table.concat(failed, ", ")) or ""))
        if MinimalUIDB then MinimalUIDB.trackdiag = j.log end
        pcall(errs.UnregisterEvent, errs, "UI_ERROR_MESSAGE")
        job, waiting = nil, false
        if #back > 0 then ns:Print("Tracking back on: " .. table.concat(back, ", ") .. ".") end
        if #failed > 0 then
            ns:Print("Tracking: the game would not switch " .. table.concat(failed, ", ")
                .. " back on. It can be switched on at the minimap.")
        end
        pcall(note)
    end
    local step
    local function run()
        local ok, e = pcall(step)
        if not ok and job then
            say("stopped by an error: " .. tostring(e))
            if MinimalUIDB then MinimalUIDB.trackdiag = job.log end
            pcall(errs.UnregisterEvent, errs, "UI_ERROR_MESSAGE")
            job, waiting = nil, false
        end
    end
    function step()
        local j = job
        if not j then return end
        if not alive() then
            -- (died again: what was on is kept, and it starts over once alive)
            say("dead again: stopped")
            if MinimalUIDB then MinimalUIDB.trackdiag = j.log end
            pcall(errs.UnregisterEvent, errs, "UI_ERROR_MESSAGE")
            job, waiting = nil, true
            return
        end
        local st = state()
        if not st then return finish(nil) end
        -- Of what is still off, the one asked for least so far.
        local pick
        local on = {}
        for _, name in ipairs(j.want) do
            local s = st[name]
            if s and s.on then
                on[#on + 1] = name
            elseif s then
                local n = j.asks[name] or 0
                if n < TRIES and (not pick or n < (j.asks[pick] or 0)) then pick = name end
            end
        end
        local seen = j.err and (" | the game said: " .. j.err) or ""
        j.err = nil
        if not pick then
            say("on: " .. table.concat(on, ", ") .. seen)
            return finish(st)
        end
        j.asks[pick] = (j.asks[pick] or 0) + 1
        local cd = ""
        if C_Spell and C_Spell.GetSpellCooldown then
            local okC, c = pcall(C_Spell.GetSpellCooldown, pick)
            if okC and type(c) == "table" and num(c.startTime) and num(c.duration) and c.duration > 0 then
                cd = string.format(" (its wait: %.1f s left)", math.max(0, c.startTime + c.duration - GetTime()))
            end
        end
        local okS, eS = pcall(M.SetTracking, st[pick].i, true)
        say("on: " .. (#on > 0 and table.concat(on, ", ") or "nothing") .. seen .. " | asking for " .. pick
            .. " (" .. j.asks[pick] .. ")" .. cd .. (okS and "" or (" REFUSED " .. tostring(eS))))
        C_Timer.After(STEP, run)
    end
    local function start()
        if job or not waiting or not alive() then return end
        if EX.db.retrack == false or #had == 0 then
            waiting = false
            pcall(note)
            return
        end
        job = { want = {}, asks = {}, t0 = GetTime(),
                log = { date("%H:%M:%S") .. " v" .. tostring(ns.version) .. " had " .. table.concat(had, ", ") } }
        for i, name in ipairs(had) do job.want[i] = name end
        pcall(errs.RegisterEvent, errs, "UI_ERROR_MESSAGE")
        run()
    end
    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "MINIMAP_UPDATE_TRACKING", "PLAYER_ENTERING_WORLD", "PLAYER_DEAD", "PLAYER_ALIVE", "PLAYER_UNGHOST" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    ev:SetScript("OnEvent", function(_, e)
        if e == "PLAYER_DEAD" then waiting = true return end
        if e == "PLAYER_ALIVE" or e == "PLAYER_UNGHOST" then
            if not waiting then return end
            -- (PLAYER_ALIVE also comes when you release to a ghost: only once
            -- you are really alive. Both may come: `start` runs once.)
            C_Timer.After(1.5, function() pcall(start) end)
            return
        end
        -- Tracking changed, or you logged in: what is on now, if you are
        -- alive and not about to have it put back.
        if not waiting then C_Timer.After(0.2, function() if not waiting then pcall(note) end end) end
    end)
end

-- ── Hearthstone on the map's rim (0.1.732) ────────────────────────────────
-- A disc of its own beside the map's left rim, so the stone needs no
-- action bar slot. One press uses it: there is no row to
-- open. While it cools the swirl dims under a sweep and the time left is
-- written over it. How this client keeps the stone is not assumed: in your
-- bags (used as a thing), else as a toy, else as a spell of yours; what was
-- found is in MinimalUIDB.hearthdiag. Nothing found, no disc.
_G["BINDING_NAME_CLICK MeniscusHearth:LeftButton"] = "Hearthstone"
local function buildHearth(slot)
    local S, ID, SPELL = 24, num(_G.HEARTHSTONE_ITEM_ID) and _G.HEARTHSTONE_ITEM_ID or 6948, 8690
    local b = CreateFrame("Button", "MeniscusHearth", UIParent, "SecureActionButtonTemplate")
    b:SetSize(S, S)
    b:RegisterForClicks("AnyDown", "AnyUp")
    b:SetFrameStrata("MEDIUM")
    b:SetFrameLevel(6)
    b:Hide()
    local ring = b:CreateTexture(nil, "BACKGROUND")
    ring:SetAllPoints()
    ring:SetTexture(MEDIA .. "circle.tga")
    ring:SetVertexColor(T.border[1], T.border[2], T.border[3], 1)
    local fill = b:CreateTexture(nil, "BORDER")
    fill:SetPoint("TOPLEFT", 1.5, -1.5)
    fill:SetPoint("BOTTOMRIGHT", -1.5, 1.5)
    fill:SetTexture(MEDIA .. "circle.tga")
    fill:SetVertexColor(0.06, 0.06, 0.07, 1)
    local glyph = b:CreateTexture(nil, "ARTWORK")
    glyph:SetSize(17, 17)
    -- (Half a unit up, asked for 12-03 as "up like 1px", and half a unit
    -- left, offered and taken: one pixel each on the player's screen.
    -- Measured: the swirl sits low and to the right in its picture, its ink
    -- rows 12 to 56 and cols 12 to 54 of 64: about 0.7 of a unit down and
    -- 0.4 right at this size.)
    glyph:SetPoint("CENTER", -0.5, 0.5)
    glyph:SetTexture(MEDIA .. "micro_hearth.tga")
    glyph:SetVertexColor(0.45, 0.80, 0.98, 1)
    local cd = CreateFrame("Cooldown", nil, b, "CooldownFrameTemplate")
    cd:SetAllPoints(fill)
    pcall(cd.SetSwipeTexture, cd, MEDIA .. "circle.tga")
    pcall(cd.SetSwipeColor, cd, 0, 0, 0, 0.65)
    pcall(cd.SetDrawEdge, cd, false)
    pcall(cd.SetHideCountdownNumbers, cd, true)
    local over = CreateFrame("Frame", nil, b)
    over:SetAllPoints()
    over:SetFrameLevel(cd:GetFrameLevel() + 1)
    local left = ns:CreateText(over, 10)
    left:SetPoint("CENTER", 0, 0)
    left:SetShadowOffset(1, -1)
    left:SetShadowColor(0, 0, 0, 0.9)

    local kind -- "item" | "toy" | "spell" | nil
    local function find()
        local bags = itemCount(ID)
        local toy = type(PlayerHasToy) == "function" and call(PlayerHasToy, ID) or false
        if secret(toy) then toy = false end
        local known = false
        for _, f in ipairs({ _G.IsPlayerSpell or false, _G.IsSpellKnown or false, C_SpellBook and C_SpellBook.IsSpellKnown or false }) do
            local v = type(f) == "function" and call(f, SPELL)
            if v and not secret(v) then known = true end
        end
        if MinimalUIDB then
            MinimalUIDB.hearthdiag = "in bags " .. tostring(bags) .. ", toy " .. tostring(toy and true or false)
                .. ", spell " .. tostring(known) .. ", item number " .. tostring(ID)
        end
        return (bags > 0 and "item") or (toy and "toy") or (known and "spell") or nil
    end
    -- Seconds left (with the start and length), or nil when it is ready.
    local function remaining()
        local start, dur
        if kind == "spell" then
            local ok, c = pcall(C_Spell.GetSpellCooldown, SPELL)
            if ok and type(c) == "table" then start, dur = c.startTime, c.duration end
        else
            local f = CC.GetItemCooldown or _G.GetItemCooldown
            if f then
                local ok, s, d = pcall(f, ID)
                if ok then start, dur = s, d end
            end
        end
        if not (num(start) and num(dur)) or dur <= 2 or start <= 0 then return nil end
        local rem = start + dur - GetTime()
        if rem <= 0 then return nil end
        return rem, start, dur
    end
    local cooling = false
    local function update()
        local rem, start, dur = remaining()
        cooling = rem ~= nil
        if rem then
            pcall(cd.SetCooldown, cd, start, dur)
            glyph:SetAlpha(0.3)
            left:SetText(rem >= 60 and math.ceil(rem / 60) or (math.ceil(rem) .. "s"))
        else
            pcall(cd.Clear, cd)
            glyph:SetAlpha(1)
            left:SetText("")
        end
    end
    local acc = 0
    over:SetScript("OnUpdate", function(_, dt)
        if not cooling then return end
        acc = acc + dt
        if acc < 1 then return end
        acc = 0
        update()
    end)

    local stale = false
    local function place()
        if InCombatLockdown() then stale = true return end
        stale = false
        kind = find()
        b:SetAttribute("type", kind)
        b:SetAttribute("item", kind == "item" and ("item:" .. ID) or nil)
        b:SetAttribute("toy", kind == "toy" and ID or nil)
        b:SetAttribute("spell", kind == "spell" and SPELL or nil)
        local dome = _G.MinimalUI_MinimapDome
        b:ClearAllPoints()
        if dome then
            local MMm = ns.modules.Minimap
            local rx, ry
            if MMm and MMm.RimOffset then rx, ry = MMm.RimOffset(S) end
            if not rx then rx = dome:GetWidth() / 2 * 0.7071; ry = rx end
            -- (0.1.733: two places up the rim it lay under the cast bar,
            -- which sits on the dome's top. It now stands OUTSIDE the rim,
            -- beside the lowest place: a second ring, one disc further out.)
            -- (0.1.736, the player's layout: on the rim itself, lowest
            -- place on the RIGHT, where the flask was.)
            b:SetPoint("CENTER", dome, "CENTER", rx, ry)
        else
            b:SetPoint("BOTTOM", UIParent, "BOTTOM", 120, 150)
        end
        b:SetShown(kind ~= nil)
        update()
    end
    b:SetScript("OnEnter", function(self)
        ring:SetVertexColor(T.accent[1], T.accent[2], T.accent[3], 1)
        GameTooltip:SetOwner(self, "ANCHOR_TOP")
        GameTooltip:SetText("Hearthstone", 1, 1, 1)
        local home = type(GetBindLocation) == "function" and call(GetBindLocation)
        if type(home) == "string" and not secret(home) and home ~= "" then
            GameTooltip:AddLine("Home: " .. home, T.text[1], T.text[2], T.text[3])
        end
        local rem = remaining()
        if rem then
            GameTooltip:AddLine(rem >= 60 and ("Ready in " .. math.ceil(rem / 60) .. " min") or ("Ready in " .. math.ceil(rem) .. " sec"),
                0.6, 0.6, 0.65)
        else
            GameTooltip:AddLine("Click to go home", 0.6, 0.6, 0.65)
        end
        GameTooltip:Show()
    end)
    b:SetScript("OnLeave", function()
        ring:SetVertexColor(T.border[1], T.border[2], T.border[3], 1)
        GameTooltip:Hide()
    end)

    local due = false
    local function soon()
        if due then return end
        due = true
        C_Timer.After(0.3, function() due = false; ns.Timed("hearth disc", function() pcall(place) end) end)
    end
    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "BAG_UPDATE_DELAYED", "PLAYER_ENTERING_WORLD", "PLAYER_REGEN_ENABLED", "BAG_UPDATE_COOLDOWN",
                         "SPELL_UPDATE_COOLDOWN", "HEARTHSTONE_BOUND", "TOYS_UPDATED" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    ev:SetScript("OnEvent", function(_, e)
        if e == "BAG_UPDATE_COOLDOWN" or e == "SPELL_UPDATE_COOLDOWN" then pcall(update) return end
        if e == "PLAYER_REGEN_ENABLED" and not stale then return end
        soon()
    end)
    ns.AfterInit(function() pcall(place) end)
    C_Timer.After(2, soon)
    C_Timer.After(8, soon)
end

-- The discs on the map's rim (the player's layout, 0.1.736):
--   left   food and drink lowest, the flask above it
--   right  the hearthstone lowest, professions above it
-- Each takes the lowest place when the one below it is switched off. The
-- queue eye, which had the lowest place on the left, stands outside the
-- rim there (Minimap.lua).
function EX:OnInit(db)
    self.db = db
    pcall(buildRetrack)
    pcall(buildPole)
    if db.mirror ~= false then pcall(buildMirror) end
    if db.talentMark ~= false then pcall(buildTalentMark) end
    if db.petTrainMark ~= false then pcall(buildPetTrainMark) end
    local potionRow, foodRow
    if db.potions ~= false then
        local ok, err = pcall(buildFlyout, { name = "MeniscusPotions", row = "MeniscusPotionRow", btn = "MeniscusPotion",
            glyph = "micro_potion.tga", title = "Potions", is = isPotion, rank = potionRank,
            -- (The flask is 0.3 to 0.4 of a unit low in its picture: one
            -- pixel up, offered with the mug's move and taken, 12-03.)
            nudge = { 0, 0.5 },
            extra = function(out) DISC.spells("potions", out) end, usable = true,
            slot = db.food ~= false and 1 or 0, side = -1, label = "potion row" })
        if ok then potionRow = err elseif MinimalUIDB then MinimalUIDB.potionErr = tostring(err) end
    end
    if db.food ~= false then
        local ok, err = pcall(buildFlyout, { name = "MeniscusFood", row = "MeniscusFoodRow", btn = "MeniscusFoodItem",
            glyph = "micro_mug.tga", title = "Food and drink", is = isFood, rank = foodRank,
            -- (Asked 12-03: "could be centered better". Measured on the
            -- screenshot and in the picture: the mug's box is in the middle
            -- but its handle is on the right, so its weight lies 0.5 to 0.7
            -- of a unit LEFT, and all of it 0.3 to 0.4 low. The professions
            -- mark, measured the same day, is within 0.35 either way: left.)
            nudge = { 0.5, 0.5 },
            extra = function(out) DISC.spells("food", out) end, usable = true,
            slot = 0, side = -1, label = "food row" })
        if ok then foodRow = err elseif MinimalUIDB then MinimalUIDB.foodErr = tostring(err) end
    end
    -- (0.1.959: both rows of the left side can be open at once now, kept
    -- open by a right click: the potions' row stands on the food's)
    if potionRow and foodRow then
        local ok, err = pcall(FP.Link, foodRow, potionRow)
        if not ok and MinimalUIDB then MinimalUIDB.potionErr = "rows not tied: " .. tostring(err) end
    end
    if db.profFly ~= false then
        local ok, err = pcall(buildFlyout, { name = "MeniscusProfs", row = "MeniscusProfRow", btn = "MeniscusProfBtn",
            glyph = "micro_profession.tga", title = "Professions", spells = profSpells,
            slot = db.hearth ~= false and 1 or 0, side = 1, label = "profession row" })
        if not ok and MinimalUIDB then MinimalUIDB.profErr = tostring(err) end
    end
    if db.hearth ~= false then
        local ok, err = pcall(buildHearth, db.profFly ~= false and 2 or 1)
        if not ok and MinimalUIDB then MinimalUIDB.hearthErr = tostring(err) end
    end
    if db.reactive ~= false then pcall(buildReactive) end
    if db.usage ~= false then pcall(buildUsage) end
    if db.skillNudge ~= false then pcall(buildNudge) end
    if db.nodes ~= false then pcall(buildNodes) end
    if db.flight ~= false then pcall(buildFlight) end
    if db.rare ~= false then pcall(buildRare) end
    if db.skillCap ~= false then pcall(buildSkillCap) end
    if db.waypoint ~= false then
        pcall(buildWaypoint)
    elseif db.waypointSet then
        -- Switched off: hand the game's setting back.
        db.waypointSet = nil
        local setcv = (C_CVar and C_CVar.SetCVar) or _G.SetCVar
        if setcv then pcall(setcv, "showInGameNavigation", "0") end
    end
    pcall(buildOrbText) -- (off: heals only; see there)
    if db.aggro ~= false then pcall(buildAggro) end
    if db.durability ~= false then pcall(buildDurability) end
    if db.mail ~= false then pcall(buildMail) end
    if db.whisper ~= false then pcall(buildWhisper) end
    if db.owned ~= false then pcall(buildOwned) end
    if db.petFood ~= false then pcall(buildPetFood) end
    if db.petMend ~= false then pcall(buildPetMend) end
end
