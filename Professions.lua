local _, ns = ...
local CreateFrame = ns.CreateFrame
local T = ns.Theme

-- Professions: Meniscus's crafting window, replacing the look of Blizzard's
-- professions frame (which stays open but invisible; this drives the same
-- C_TradeSkillUI calls).
--
--   header   shared band: profession icon ring, name, "N recipes · M
--            craftable" line, skill chip; search + Have materials / Skill-ups
--   list     recipes grouped by category (click a heading to fold it); a
--            dot in the skill-up color, craftable count on the right
--   detail   the selected recipe: icon (tooltip), skill-up odds, tools,
--            cooldown, description, reagent tiles (have / need)
--   footer   Close bottom-left; quantity stepper, Create all (N), Create
-- /men prof blizz   use Blizzard's window instead (reloads); again to undo.

local P = ns:NewModule("Professions", { enabled = true, collapsed = {} })

local MEDIA = "Interface/AddOns/Meniscus/Media/"
local CIRCLE = "Interface/CharacterFrame/TempPortraitAlphaMask"
local W, LIST_W = 760, 300
local ROW_H, ROWS = 30, 13
local LIST_TOP = (ns.SHELL_H or 92) + 14
local LIST_H = ROWS * ROW_H
local FOOTER_H = 52
local H = LIST_TOP + LIST_H + 12 + FOOTER_H
local DETAIL_X = 18 + LIST_W + 16
local DETAIL_W = W - DETAIL_X - 18
local TILES = 10
local FILL = { 0.06, 0.06, 0.07, 0.98 }
local CARD = { 0.10, 0.10, 0.115, 1 }
local CARD_HOVER = { 0.13, 0.13, 0.15, 1 }
local CARD_SEL = { 0.15, 0.15, 0.18, 1 }
local PILL_OFF = { 0.15, 0.15, 0.17, 1 }
local PILL_HOVER = { 0.21, 0.21, 0.24, 1 }
local PILL_ON = { 0.86, 0.86, 0.89, 1 }
local TEXT_DARK = { 0.08, 0.08, 0.09, 1 }
local GREEN = { 0.45, 0.85, 0.50, 1 }
local RED = { 0.95, 0.42, 0.40, 1 }

-- Enum.TradeskillRelativeDifficulty: 0 optimal, 1 medium, 2 easy, 3 trivial.
local DIFF = {
    [0] = { c = { 1.00, 0.56, 0.25 }, label = "Skill-up" },
    [1] = { c = { 1.00, 0.86, 0.30 }, label = "Likely skill-up" },
    [2] = { c = { 0.42, 0.80, 0.46 }, label = "Unlikely skill-up" },
    [3] = { c = { 0.50, 0.50, 0.54 }, label = "No skill-up" },
}

local TU = _G.C_TradeSkillUI or {}

local call = ns.Call
local function secret(v) return issecretvalue and issecretvalue(v) end
local function num(v) return type(v) == "number" and not secret(v) end
local function str(v) return type(v) == "string" and not secret(v) and v ~= "" and v or nil end

local function text(parent, size, bold, color)
    local fs = parent:CreateFontString(nil, "OVERLAY")
    ns:SetFont(fs, size, "", bold)
    fs:SetTextColor(unpack(color or T.text))
    return fs
end

local PILL_OPTS = { h = 24, ring = true, pad = 26, minW = 54 }
local PILL_PRIMARY = { h = 24, ring = true, pad = 26, minW = 54, primary = true }
local function pill(parent, label, onClick, primary)
    return ns.Pill(parent, label, onClick, primary and PILL_PRIMARY or PILL_OPTS)
end

local function iconBox(parent, size, radius)
    local box = CreateFrame("Frame", nil, parent)
    box:SetSize(size, size)
    ns.RoundedRect(box, -8, 0, radius, T.border[1], T.border[2], T.border[3], 1)
    local mask = box:CreateMaskTexture()
    mask:SetTexture(MEDIA .. "rounded.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
    mask:SetPoint("TOPLEFT", 1, -1); mask:SetPoint("BOTTOMRIGHT", -1, 1)
    box.icon = box:CreateTexture(nil, "ARTWORK")
    box.icon:SetAllPoints(mask)
    box.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    box.icon:AddMaskTexture(mask)
    return box
end

-- ── Data ──────────────────────────────────────────────────────────────────
local function profInfo()
    local info = call(TU.GetChildProfessionInfo)
    if type(info) ~= "table" or not str(info.professionName) then info = call(TU.GetBaseProfessionInfo) end
    return type(info) == "table" and info or {}
end

local function profIcon(info)
    local tex = num(info.professionID) and call(TU.GetTradeSkillTexture, info.professionID)
    if tex then return tex end
    if _G.GetProfessions then
        local list = { call(GetProfessions) }
        for i = 1, 6 do
            local idx = list[i]
            if idx then
                local name, icon = call(GetProfessionInfo, idx)
                if name and (name == info.professionName or name == info.parentProfessionName) then return icon end
            end
        end
    end
    return "Interface/Icons/INV_Misc_Gear_01"
end

local catCache = {}
local function catName(id)
    if not num(id) then return "Other" end
    if catCache[id] == nil then
        local c = call(TU.GetCategoryInfo, id)
        catCache[id] = (type(c) == "table" and str(c.name)) or false
    end
    return catCache[id] or "Other"
end

-- Bag counts, looked up once per item per refresh (wiped in recipes()).
local counts = {}
local function itemCount(id)
    local c = counts[id]
    if c then return c end
    local f = (C_Item and C_Item.GetItemCount) or _G.GetItemCount
    if not f then return 0 end
    local ok, n = pcall(f, id, false, false, true)
    c = (ok and num(n)) and n or 0
    counts[id] = c
    return c
end

local function itemNameIcon(id)
    local name = C_Item and C_Item.GetItemNameByID and call(C_Item.GetItemNameByID, id)
    local icon = C_Item and C_Item.GetItemIconByID and call(C_Item.GetItemIconByID, id)
    if not name and _G.GetItemInfo then
        local n, _, _, _, _, _, _, _, _, ic = call(GetItemInfo, id)
        name, icon = n, icon or ic
    end
    -- (The name-by-ID call only answers from what is already known, and
    -- for an item this character has never held nothing is: the full
    -- lookup both answers when it can and asks the server when it can't.)
    if not name and C_Item and C_Item.GetItemInfo then
        local n = call(C_Item.GetItemInfo, id)
        if type(n) == "string" and n ~= "" then name = n end
    end
    if not name and C_Item and C_Item.RequestLoadItemDataByID then call(C_Item.RequestLoadItemDataByID, id) end
    return name, icon
end

local craftableCount -- defined after reagents()
local recordAll      -- defined after schematic()

-- The item a recipe makes (looked up once per recipe), and which of your
-- other characters it would be an upgrade for (Alts.lua): nil for none.
local function outItem(e)
    if e.out == nil then
        local o = call(TU.GetRecipeOutputItemData, e.id)
        e.out = type(o) == "table" and num(o.itemID) and o.itemID or false
    end
    return e.out or nil
end
local function altsFor(e)
    local A = ns.Alts
    if not (A and A.on) then return nil end
    local item = outItem(e)
    return item and A.ForAlts(item) or nil
end
local function altTip(tip, list)
    ns.Alts.UpgradeCards(tip, list) -- (0.1.803: a card per character)
end

-- ── What a recipe makes binds to its maker (0.1.865) ─────────────────────
-- Asked for: "i really could have used a hint that something i was crafting
-- was soulbound on pickup, so i can't craft it for anyone else. we should
-- come up with a good way to really make it obvious."
-- Until now the window said it only as one white line among the made
-- item's own tooltip lines on the card. Two sources, each checked against
-- the other where both are on hand: the item's own figure
-- (`C_Item.GetItemInfo`'s fourteenth value; `Enum.ItemBind`: 1 binds when
-- acquired, 4 is a quest item) and the words of its tooltip (the game's
-- own "Binds when picked up" / "Quest Item" line). Either saying so is a
-- yes. The tooltip is read for every recipe only where the game gives no
-- figure, and for the recipe looked at in any case (its lines are read for
-- the card anyway). Shown four ways: a padlock on the recipe's row (in the
-- "upgrade for an alt" arrow's place: a piece that binds is never that), a
-- padlock on the made item's picture, a band across the top of the card,
-- and the words beside Create. Which of this game's recipes bind is not
-- known here: `MinimalUIDB.bindmade` counts what each source said.
local BD = { COLOR = { 0.95, 0.69, 0.28 }, HEX = "f2b048", BAND_H = 38, known = {}, said = {} }
P.Bound = BD
function BD.Note(what, name)
    if not MinimalUIDB then return end
    local t = type(MinimalUIDB.bindmade) == "table" and MinimalUIDB.bindmade or {}
    MinimalUIDB.bindmade = t
    t[what] = (t[what] or 0) + 1
    if name then
        -- (the last twelve things found to bind, by name: to hold against what was made)
        local l = type(t.list) == "table" and t.list or {}
        t.list = l
        for i = #l, 1, -1 do if l[i] == name then table.remove(l, i) end end
        l[#l + 1] = name
        while #l > 12 do table.remove(l, 1) end
    end
end
-- The game's own lines that mean "its maker keeps it".
function BD.Words()
    local w = BD.words
    if not w then
        w = { ["Binds when picked up"] = true }
        for _, g in ipairs({ "ITEM_BIND_ON_PICKUP", "ITEM_BIND_QUEST" }) do
            local line = _G[g]
            if type(line) == "string" and line ~= "" then w[line] = true end
        end
        BD.words = w
    end
    return w
end
-- Do these tooltip lines (ns.ItemLines) say it binds?
function BD.InLines(lines)
    if type(lines) ~= "table" then return false end
    local w = BD.Words()
    for _, ln in ipairs(lines) do
        if type(ln[1]) == "string" and w[ln[1]] then return true end
    end
    return false
end
-- Does what this recipe makes bind to whoever makes it? true or false;
-- nothing while the game has not the item yet (it is asked for).
function BD.Of(e)
    local item = outItem(e)
    if not item then return false end
    local v = BD.known[item]
    if v ~= nil then return v end
    if not (C_Item and C_Item.GetItemInfo) then return nil end
    local ok, name, link, _, _, _, _, _, _, _, _, _, _, _, bind = pcall(C_Item.GetItemInfo, item)
    if not ok or not str(name) then
        if C_Item.RequestLoadItemDataByID then call(C_Item.RequestLoadItemDataByID, item) end
        return nil
    end
    if num(bind) then
        v = bind == 1 or bind == 4
        BD.Note(v and "binds: by the item's own figure" or "does not bind, by the item's own figure", v and name or nil)
    else
        local lines
        if ns.ItemLines and str(link) then lines = ns.ItemLines(link, 14) end
        if not lines then return nil end
        v = BD.InLines(lines)
        BD.Note(v and "binds: by its tooltip's line (the game gave no figure)" or "does not bind, by its tooltip (the game gave no figure)", v and name or nil)
    end
    BD.known[item] = v
    return v
end
-- The recipe looked at: its tooltip's lines are on hand, and a "binds"
-- among them counts whatever the figure said. True when that changed the
-- answer.
function BD.Seen(e, lines)
    local item = outItem(e)
    if not item or type(lines) ~= "table" then return false end
    local known, says = BD.known[item], BD.InLines(lines)
    if says and known ~= true then
        if known == false then BD.Note("the figure said no, the tooltip says it binds: taken as binding", e.name) end
        BD.known[item] = true
        return true
    end
    if known == true and not says and not BD.said[item] then
        BD.said[item] = true
        BD.Note("the figure says it binds, its tooltip has no such line: kept as binding")
    end
    return false
end
function BD.Linked() return (call(TU.IsTradeSkillLinked) or call(TU.IsTradeSkillGuild) or call(TU.IsNPCCrafting)) and true or false end
function BD.Title(linked) return linked and "Binds to its maker" or "Binds to you when made" end
function BD.Why(linked)
    return linked and "It can't be traded, so this crafter can't make it for you."
        or "It can't be traded, mailed or auctioned: you can't make it for anyone else."
end
function BD.Tip(tip)
    local linked = BD.Linked()
    tip:SetText(BD.Title(linked), BD.COLOR[1], BD.COLOR[2], BD.COLOR[3])
    tip:AddLine(BD.Why(linked), 0.80, 0.80, 0.83, true)
end

-- ── What a recipe makes is an upgrade for YOU (0.1.877) ──────────────────
-- Asked: "it doesn't seem obvious when a craftable equipment is an upgrade
-- for the crafting character. it's great for alts, but i'm not seeing
-- "upgrade for YOU" anywhere. am i missing something?" Nothing was missed:
-- this window marked a recipe for your other characters only. Now, by the
-- character window's own judging (Alts.lua `A.ForSelf`): the bags' green
-- badge on the recipe's row (beside the padlock or the alts' arrow, never
-- in their place: what binds to you is the very piece you make for
-- yourself), a green band on the card with the slot and what changes, the
-- row's tooltip, and a choice in the header's list ("Upgrades": for me,
-- for alts, for anyone), which takes the "For alts" pill's place.
-- In another crafter's list a piece that binds to its maker is no upgrade
-- for you: it can't be handed over.
local UP = { COLOR = { 0.36, 0.92, 0.46 }, INK = { 0.03, 0.16, 0.06 }, BAND_H = 38, others = 0 }
P.Mine = UP
function UP.Of(e)
    local A = ns.Alts
    if not (A and A.on and A.ForSelf) then return nil end
    local item = outItem(e)
    local m = item and A.ForSelf(item) or nil
    if not m then return nil end
    if BD.Of(e) == true and BD.Linked() then return nil end
    return m
end
function UP.Title(m)
    return "An upgrade for you" .. (m.soon and (", from level " .. m.soon) or "")
end
-- The slot it goes in and what changes there, in one line.
function UP.Why(m)
    local A = ns.Alts
    local slot = A and A.SlotName and A.SlotName(m.slot) or "Gear"
    local gain
    if ns.CompareWith and m.link and m.slot then
        gain = call(ns.CompareWith, m.link, call(GetInventoryItemLink, "player", m.slot))
    end
    return slot .. (str(gain) and ("    " .. gain) or "")
end
-- (0.1.881) The same for your OTHER characters, on the card. The player, of
-- the green band: "looks good, but i'd like for the alt upgrades to also be
-- in a frame like the green self-upgrade is". It was one grey line of
-- names. Now a band of its own in the blue the bags give "an upgrade for
-- another character": a row per character (whose, and from which level;
-- the slot and what changes against what THEY wear), `UP.ALT_MAX` rows at
-- most and a last line for how many more.
UP.ALT = { 0.45, 0.70, 1.00 }
UP.ALT_MAX, UP.ALT_ROW, UP.ALT_MORE = 3, 30, 14
function UP.AltTitle(a)
    local A = ns.Alts
    return "An upgrade for " .. (A and A.ClassHex and A.ClassHex(a.c) or "") .. tostring(a.who) .. "|r"
        .. (a.soon and (", from level " .. a.soon) or "")
end
function UP.AltWhy(a)
    local A = ns.Alts
    local slot = A and A.SlotName and A.SlotName(a.slot) or "Gear"
    local gain
    if ns.CompareWith and a.link then gain = call(ns.CompareWith, a.link, a.worn) end
    return slot .. (str(gain) and ("    " .. gain) or "")
end
-- How high the band is for a list, how many rows it shows, how many it leaves out.
function UP.AltPlan(n)
    local shown = math.min(n, UP.ALT_MAX)
    local rest = n - shown
    return 8 + shown * UP.ALT_ROW + (rest > 0 and UP.ALT_MORE or 0), shown, rest
end
function UP.Tip(tip, m)
    tip:SetText(UP.Title(m), UP.COLOR[1], UP.COLOR[2], UP.COLOR[3])
    tip:AddLine(UP.Why(m), 0.86, 0.86, 0.89)
end
-- The header's list: which recipes are shown. The session's alone, like
-- the other filters of this window. The two that speak of other characters
-- are offered once one of them is on file.
UP.ALL = { key = "all", label = "All recipes", face = "Upgrades" }
UP.ME = { key = "me", label = "Upgrades for me", face = "For me" }
UP.ALTS = { key = "alts", label = "Upgrades for alts", face = "For alts" }
UP.ANY = { key = "any", label = "Upgrades for anyone", face = "For anyone" }
UP.OPTS = {}
function UP.Options()
    local o = UP.OPTS
    wipe(o)
    o[1], o[2] = UP.ALL, UP.ME
    if UP.others > 0 then o[3], o[4] = UP.ALTS, UP.ANY end
    return o
end
function UP.Show() return P.upFor or "all" end
function UP.Passes(e, which)
    if which == "me" then return UP.Of(e) ~= nil end
    if which == "alts" then return altsFor(e) ~= nil end
    if which == "any" then return UP.Of(e) ~= nil or altsFor(e) ~= nil end
    return true
end

-- The recipe list is read from the client only when it can have changed
-- (opened, learned a recipe, skill changed): that read makes a table per
-- recipe. Bag changes and casts only recount what's craftable from it.
-- baseDirty: true = re-read; "maybe" = the client said the list updated
-- (it does after every craft), which only matters if the number of recipes
-- or the skill level (the difficulty colours) changed since the last read.
local base, baseDirty, baseAt, total = {}, true, 0, 0
local byId, baseSig = {}, nil
local function buildBase()
    local ids = call(TU.GetAllRecipeIDs)
    if type(ids) ~= "table" then wipe(base); total = 0; baseSig = nil return end
    local info = call(TU.GetChildProfessionInfo)
    local lvl = type(info) == "table" and num(info.skillLevel) and info.skillLevel or -1
    local sig = #ids .. ":" .. lvl
    if baseDirty == "maybe" and sig == baseSig and total > 0 then return end
    baseSig = sig
    wipe(base)
    total = 0
    for _, id in ipairs(ids) do
        local r = call(TU.GetRecipeInfo, id)
        if type(r) == "table" and r.learned and str(r.name) and not r.isDummyRecipe and not r.isRecraft then
            total = total + 1
            -- One entry per recipe, kept and updated in place.
            local e = byId[id]
            if not e then e = { id = id, n = 0 }; byId[id] = e end
            if e.name ~= r.name then e.name, e.lname = r.name, r.name:lower() end
            e.icon = r.icon
            e.diff = num(r.relativeDifficulty) and r.relativeDifficulty or 3
            e.cat = catName(r.categoryID)
            e.info = r
            base[total] = e
        end
    end
end

-- Best skill-ups first, then by name.
local function byDiffName(a, b)
    if a.diff ~= b.diff then return a.diff < b.diff end
    return a.name < b.name
end

local groups, order = {}, {}
local function recipes()
    if baseDirty then
        buildBase()
        baseDirty, baseAt = false, GetTime()
        if recordAll then pcall(recordAll) end
    end
    wipe(counts)
    for _, g in pairs(groups) do wipe(g) end
    wipe(order)
    local craftable = 0
    local q = P.search
    if q == "" then q = nil end
    for _, e in ipairs(base) do
        local n = craftableCount(e.id)
        e.n = n
        if n > 0 then craftable = craftable + 1 end
        if (not q or e.lname:find(q, 1, true))
                and (not P.haveMats or n > 0) and (not P.skillUps or e.diff < 3)
                and UP.Passes(e, P.upFor) then
            local g = groups[e.cat]
            if not g then g = {}; groups[e.cat] = g end
            if #g == 0 then order[#order + 1] = e.cat end
            g[#g + 1] = e
        end
    end
    -- The list and its header entries are reused from one refresh to the next.
    local list = P.__list or {}
    P.__list = list
    local heads = P.__heads or {}
    P.__heads = heads
    wipe(list)
    for ci, cat in ipairs(order) do
        local g = groups[cat]
        table.sort(g, byDiffName)
        local folded = P.db.collapsed[cat] and not q
        local h = heads[ci]
        if not h then h = { header = true }; heads[ci] = h end
        h.name, h.count, h.folded = cat, #g, folded
        list[#list + 1] = h
        if not folded then for _, e in ipairs(g) do list[#list + 1] = e end end
    end
    return list, total, craftable
end

-- What a recipe needs never changes, so its schematic (a large table from
-- the client) is read once and kept; only the "have" counts are refreshed.
local BASIC = Enum and Enum.CraftingReagentType and Enum.CraftingReagentType.Basic
local schemCache = {}
local NO_SCHEM = { list = {} }
local function schematic(id)
    local c = schemCache[id]
    if c then return c end
    local s = call(TU.GetRecipeSchematic, id, false)
    if type(s) ~= "table" then return NO_SCHEM end -- not kept: try again next time
    c = { list = {}, quantityMin = s.quantityMin, quantityMax = s.quantityMax }
    for _, slot in ipairs(s.reagentSlotSchematics or {}) do
        local basic = slot.required or slot.reagentType == nil or (BASIC and slot.reagentType == BASIC)
        local first = slot.reagents and slot.reagents[1]
        if basic and first and first.itemID then
            -- Quality tiers are separate items; any of them counts.
            local ids = {}
            for _, rg in ipairs(slot.reagents) do if rg.itemID then ids[#ids + 1] = rg.itemID end end
            c.list[#c.list + 1] = { itemID = first.itemID, ids = ids,
                need = num(slot.quantityRequired) and slot.quantityRequired or 1, have = 0 }
        end
    end
    schemCache[id] = c
    return c
end

-- What each recipe needs is also written down for item tooltips ("Used
-- in ... can make 3", Extras.lua): a few recipes a frame, so opening a
-- profession with a long list doesn't hitch.
local recordTicker
function recordAll()
    if not ns.RecordRecipe then return end
    if recordTicker then recordTicker:Cancel() end
    local i = 0
    -- (Gear recipes also go on file for your other characters, Alts.lua:
    -- your own recipes only, not a list someone linked you.)
    local info = profInfo()
    local prof = str(info.parentProfessionName) or str(info.professionName)
    local own = not (call(TU.IsTradeSkillLinked) or call(TU.IsTradeSkillGuild) or call(TU.IsNPCCrafting))
    recordTicker = C_Timer.NewTicker(0.05, function(self)
        for _ = 1, 8 do
            i = i + 1
            local e = base[i]
            if not e then self:Cancel(); recordTicker = nil return end
            local c = schematic(e.id)
            if c ~= NO_SCHEM then
                -- (0.1.911: what it makes and its profession go on file too,
                -- for "Can be crafted by"; of your OWN recipes only: a list
                -- someone linked you says nothing of what you can make)
                if own then
                    pcall(ns.RecordRecipe, e.id, e.name, c.list, outItem(e) or false, prof)
                else
                    pcall(ns.RecordRecipe, e.id, e.name, c.list, false)
                end
                if own and prof and ns.RecordCraft then
                    local item = outItem(e)
                    if item then pcall(ns.RecordCraft, prof, e.name, item, c.list) end
                end
            end
        end
    end)
end

local function reagents(id)
    local c = schematic(id)
    for _, rg in ipairs(c.list) do
        local have = 0
        for _, iid in ipairs(rg.ids) do have = have + itemCount(iid) end
        rg.have = have
    end
    return c.list, c
end

-- How many you can make now. Forever leaves numAvailable at 0 (it showed
-- "0 craftable" with 31 / 3 reagents), so take the best of: the recipe's
-- own count, GetCraftableCount, and what the reagents in your bags allow.
function craftableCount(id, r)
    local n = (r and num(r.numAvailable)) and r.numAvailable or 0
    local api = call(TU.GetCraftableCount, id)
    if num(api) and api > n then n = api end
    if n > 0 then return n end
    local list = reagents(id)
    if #list == 0 then return 0 end
    local best
    for _, rg in ipairs(list) do
        local k = math.floor(rg.have / math.max(rg.need, 1))
        best = best and math.min(best, k) or k
    end
    return best or 0
end

-- ── Window ────────────────────────────────────────────────────────────────
local win, rows, offset, data = nil, {}, 0, {}
local closing = false
local current -- selected list entry

local function crafting()
    local left = call(TU.GetRemainingRecasts)
    return (num(left) and left > 0) or call(TU.IsRecipeRepeating) == true, num(left) and left or 0
end

local function paintRow(r)
    local e = r.entry
    if not e or e.header then return end
    if current and current.id == e.id then
        r.ring(unpack(T.accent)); r.fill(unpack(CARD_SEL))
    elseif r.hover then
        r.ring(T.border[1] + 0.08, T.border[2] + 0.08, T.border[3] + 0.08, 1); r.fill(unpack(CARD_HOVER))
    else
        r.ring(T.border[1], T.border[2], T.border[3], 1); r.fill(unpack(CARD))
    end
end

-- ── A click with a key held: a link into the chat box ─────────────────────
-- (0.1.1139) Reported: "shift+left click to link in chat doesn't work from
-- our profession windows, for recipe materials specifically, or recipes
-- themselves". READ: a material's tile asked the global `GetItemInfo` for
-- its link, through a call that says nothing when handed nothing, and this
-- game has no such global (it is `C_Item.GetItemInfo`): no link, ever. A
-- recipe's row had no handling of a held key at all: the click picked the
-- recipe. NOW as the game's own window does (Blizzard_ProfessionsTemplates:
-- a row's left click with a key held hands `C_TradeSkillUI.GetRecipeLink`
-- to `HandleModifiedItemClick` and does NOT pick the row; a material's
-- link is `C_Item.GetItemInfo`'s second value; the made item's picture
-- hands over the made item's link): the row, each material's tile and the
-- picture of what is made. The game's handler writes a link only into a
-- chat box that is open. Where the game gives no recipe link the made
-- item's is used. MinimalUIDB.proflink counts every outcome in words.
local LK = {}
P.Link = LK
function LK.Held()
    local ok, v = pcall(IsModifiedClick)
    return ok and v and true or false
end
function LK.Note(what)
    local db = MinimalUIDB
    if type(db) ~= "table" then return end
    local t = db.proflink
    if type(t) ~= "table" then t = {}; db.proflink = t end
    t[what] = (t[what] or 0) + 1
end
local function lkStr(v) return type(v) == "string" and not (issecretvalue and issecretvalue(v)) and v ~= "" and v or nil end
-- An item's link by its number (nil while the game does not know the item
-- yet: it is asked for).
function LK.Item(id)
    local CI = C_Item
    if not (id and CI and CI.GetItemInfo) then return nil end
    local ok, _, link = pcall(CI.GetItemInfo, id)
    link = ok and lkStr(link) or nil
    if not link and CI.RequestLoadItemDataByID then pcall(CI.RequestLoadItemDataByID, id) end
    return link
end
-- What a recipe makes, as a link.
function LK.Made(id)
    local TS = C_TradeSkillUI
    if not (id and TS) then return nil end
    if TS.GetRecipeOutputItemData then
        local ok, out = pcall(TS.GetRecipeOutputItemData, id)
        local link = ok and type(out) == "table" and lkStr(out.hyperlink) or nil
        if link then return link end
        if ok and type(out) == "table" and out.itemID then
            link = LK.Item(out.itemID)
            if link then return link end
        end
    end
    if TS.GetRecipeItemLink then
        local ok, link = pcall(TS.GetRecipeItemLink, id)
        return ok and lkStr(link) or nil
    end
    return nil
end
-- A recipe's own link, and whether it is the made item's in its place.
function LK.Recipe(id)
    local TS = C_TradeSkillUI
    if id and TS and TS.GetRecipeLink then
        local ok, link = pcall(TS.GetRecipeLink, id)
        link = ok and lkStr(link) or nil
        if link then return link, false end
    end
    local link = LK.Made(id)
    return link, link ~= nil
end
-- The link handed to the game: true when the game took it.
function LK.Give(link, what)
    if not link then
        LK.Note(what .. ": the game gave no link for it")
        return false
    end
    local ok, took = pcall(HandleModifiedItemClick, link)
    if ok and took then
        LK.Note(what .. ": taken by the game (a link in the chat box, the dressing room)")
        return true
    end
    local box = ChatFrameUtil and ChatFrameUtil.GetActiveWindow and ChatFrameUtil.GetActiveWindow()
    LK.Note(what .. ": not taken (" .. (box and "a chat box was open" or "no chat box was open") .. ")")
    return false
end
-- The three clicks. Each answers true when a key was held (the click is
-- then nothing else).
function LK.Row(e)
    if not (type(e) == "table" and not e.header and LK.Held()) then return false end
    local link, made = LK.Recipe(e.id)
    LK.Give(link, made and "recipe, by the link of what it makes" or "recipe")
    return true
end
function LK.Tile(itemID)
    if not (itemID and LK.Held()) then return false end
    LK.Give(LK.Item(itemID), "material")
    return true
end
function LK.Picture(e)
    if not (type(e) == "table" and LK.Held()) then return false end
    LK.Give(LK.Made(e.id), "what is made")
    return true
end
-- ── end of a click with a key held

local showDetail -- defined below

local function makeRow(i)
    local r = CreateFrame("Button", nil, win)
    r:SetSize(LIST_W, ROW_H - 4)
    r:SetPoint("TOPLEFT", win, "TOPLEFT", 18, -(LIST_TOP + (i - 1) * ROW_H))
    r.ring = ns.RoundedRect(r, -8, 0, 8, T.border[1], T.border[2], T.border[3], 1)
    r.fill = ns.RoundedRect(r, -7, 1, 7, unpack(CARD))
    r.box = iconBox(r, 20, 6)
    r.box:SetPoint("LEFT", 4, 0)
    r.dot = r:CreateTexture(nil, "OVERLAY")
    r.dot:SetTexture(CIRCLE)
    r.dot:SetSize(7, 7)
    r.dot:SetPoint("LEFT", r.box, "RIGHT", 8, 0)
    r.count = text(r, 10, true, GREEN)
    r.count:SetPoint("RIGHT", -10, 0)
    -- an upgrade for one of your other characters (Alts.lua)
    r.alt = r:CreateTexture(nil, "OVERLAY")
    r.alt:SetTexture(MEDIA .. "micro_up.tga")
    r.alt:SetSize(13, 13)
    r.alt:SetVertexColor(T.accent[1], T.accent[2], T.accent[3], 1)
    r.alt:SetPoint("RIGHT", r.count, "LEFT", -5, 0)
    r.alt:Hide()
    -- what it makes binds to its maker (0.1.865): a padlock, in the arrow's place
    r.lock = r:CreateTexture(nil, "OVERLAY")
    r.lock:SetTexture(MEDIA .. "micro_bound.tga")
    r.lock:SetSize(13, 13)
    r.lock:SetVertexColor(BD.COLOR[1], BD.COLOR[2], BD.COLOR[3], 1)
    r.lock:SetPoint("RIGHT", r.count, "LEFT", -5, 0)
    r.lock:Hide()
    -- an upgrade for YOU (0.1.877): the bags' green badge. At the arrow's
    -- place when it stands alone, left of the arrow or padlock otherwise
    -- (`rowMarks`).
    r.mine = CreateFrame("Frame", nil, r)
    r.mine:SetSize(14, 14)
    r.mine:SetPoint("RIGHT", r.alt, "RIGHT", 0, 0)
    r.mine.rim = r.mine:CreateTexture(nil, "OVERLAY", nil, 0)
    r.mine.rim:SetTexture(MEDIA .. "circle.tga")
    r.mine.rim:SetVertexColor(0.04, 0.04, 0.05, 1)
    r.mine.rim:SetAllPoints()
    r.mine.disc = r.mine:CreateTexture(nil, "OVERLAY", nil, 1)
    r.mine.disc:SetTexture(MEDIA .. "circle.tga")
    r.mine.disc:SetVertexColor(UP.COLOR[1], UP.COLOR[2], UP.COLOR[3], 1)
    r.mine.disc:SetPoint("TOPLEFT", 1, -1)
    r.mine.disc:SetPoint("BOTTOMRIGHT", -1, 1)
    r.mine.arrow = r.mine:CreateTexture(nil, "OVERLAY", nil, 2)
    r.mine.arrow:SetTexture(MEDIA .. "micro_up.tga")
    r.mine.arrow:SetVertexColor(UP.INK[1], UP.INK[2], UP.INK[3], 1)
    r.mine.arrow:SetPoint("TOPLEFT", 2, -2)
    r.mine.arrow:SetPoint("BOTTOMRIGHT", -2, 2)
    r.mine:Hide()
    r.name = text(r, 11, true)
    r.name:SetPoint("LEFT", r.dot, "RIGHT", 7, 0)
    r.name:SetPoint("RIGHT", r.alt, "LEFT", -5, 0)
    r.name:SetJustifyH("LEFT")
    r.name:SetWordWrap(false)
    r.head = text(r, 11, true, T.textDim)
    r.head:SetPoint("LEFT", 6, 0)
    r.headCount = text(r, 10, false, T.textDim)
    r.headCount:SetPoint("RIGHT", -10, 0)
    r:SetScript("OnEnter", function(self)
        self.hover = true
        paintRow(self)
        local e = self.entry
        local list = e and not e.header and altsFor(e)
        local me = e and not e.header and UP.Of(e)
        if me then
            -- (yours first; then that it binds, or who else it is for)
            ns.TipAnchor(self)
            UP.Tip(GameTooltip, me)
            if BD.Of(e) then
                local linked = BD.Linked()
                GameTooltip:AddLine(" ")
                GameTooltip:AddLine(BD.Title(linked), BD.COLOR[1], BD.COLOR[2], BD.COLOR[3])
                GameTooltip:AddLine(BD.Why(linked), 0.80, 0.80, 0.83, true)
            elseif list then
                GameTooltip:AddLine(" ")
                GameTooltip:AddLine("Also an upgrade for", 1, 1, 1)
                altTip(GameTooltip, list)
            end
            GameTooltip:Show()
        elseif e and not e.header and BD.Of(e) then
            ns.TipAnchor(self)
            BD.Tip(GameTooltip)
            GameTooltip:Show()
        elseif list then
            ns.TipAnchor(self)
            GameTooltip:SetText("An upgrade for", 1, 1, 1)
            altTip(GameTooltip, list)
            GameTooltip:Show()
        end
    end)
    r:SetScript("OnLeave", function(self) self.hover = false; paintRow(self); GameTooltip:Hide() end)
    r:SetScript("OnClick", function(self)
        local e = self.entry
        if not e then return end
        if LK.Row(e) then return end -- (a key held: its link, and the row is not picked)
        if e.header then
            P.db.collapsed[e.name] = not P.db.collapsed[e.name] or nil
            P:Refresh()
        else
            current = e
            P.selected = e.id
            P.qty = 1
            BD.Unask() -- (a question about the recipe before goes with it)
            for _, o in ipairs(rows) do paintRow(o) end
            showDetail()
        end
    end)
    return r
end

-- A row's marks: the padlock (it binds) or the arrow (for another of your
-- characters) at the count's left, never both; your own badge (0.1.877) in
-- that place when it stands alone, else to their left. The name ends short
-- of whichever is leftmost.
local function rowMarks(r, e)
    local bound = BD.Of(e)
    -- (not known yet: the row is filled again when the item's data arrives)
    if bound == nil then BD.waiting = true end
    local alts = bound ~= true and altsFor(e) ~= nil
    local me = UP.Of(e) ~= nil
    local beside = bound == true or alts
    r.lock:SetShown(bound == true)
    r.alt:SetShown(alts)
    r.mine:SetShown(me)
    r.mine:ClearAllPoints()
    r.mine:SetPoint("RIGHT", r.alt, beside and "LEFT" or "RIGHT", beside and -4 or 0, 0)
    r.name:SetPoint("RIGHT", (me and beside) and r.mine or r.alt, "LEFT", -5, 0)
end
local function fillRow(r, e)
    r.entry = e
    if not e then r:Hide(); return end
    r:Show()
    if e.header then
        r.ring(0, 0, 0, 0); r.fill(0, 0, 0, 0)
        r.box:Hide(); r.dot:Hide(); r.name:Hide(); r.count:Hide(); r.alt:Hide(); r.lock:Hide(); r.mine:Hide()
        r.head:SetText((e.folded and "+  " or "–  ") .. e.name)
        r.headCount:SetText(e.count)
        r.head:Show(); r.headCount:Show()
        return
    end
    r.head:Hide(); r.headCount:Hide()
    r.box:Show(); r.dot:Show(); r.name:Show(); r.count:Show()
    r.box.icon:SetTexture(e.icon)
    local d = DIFF[e.diff] or DIFF[3]
    r.dot:SetVertexColor(d.c[1], d.c[2], d.c[3], 1)
    r.name:SetText(e.name)
    -- Always white: the gray dot (and the detail panel) say "no skill-up";
    -- dimmed names read as "can't make this".
    r.name:SetTextColor(unpack(T.text))
    r.count:SetText(e.n > 0 and ("×" .. e.n) or "")
    rowMarks(r, e)
    paintRow(r)
end
-- The padlocks of the rows showing, after an answer changed.
function BD.Rows()
    for _, r in ipairs(rows) do
        local e = r.entry
        if e and not e.header and r:IsShown() and BD.Of(e) == true then rowMarks(r, e) end
    end
end

local function updateThumb()
    local th = win.thumb
    local maxOff = math.max(0, #data - ROWS)
    if maxOff == 0 then th:Hide(); return end
    th:Show()
    local size = math.max(24, LIST_H * ROWS / #data)
    th:SetHeight(size)
    th:ClearAllPoints()
    th:SetPoint("TOPLEFT", win, "TOPLEFT", 18 + LIST_W + 6, -(LIST_TOP + (LIST_H - size - 4) * offset / maxOff))
end

local function scroll(delta)
    offset = math.max(0, math.min(offset - delta * 3, math.max(0, #data - ROWS)))
    for i, r in ipairs(rows) do fillRow(r, data[i + offset]) end
    updateThumb()
end

-- ── Detail ────────────────────────────────────────────────────────────────
-- THE CARD SCROLLS (0.1.885). Reported with a picture: a recipe with a band,
-- eight lines of the made thing and five reagents ran out of the card's
-- foot and over the buttons ("no scroll and bottoming out"). The card is
-- LIST_H - 4 high and everything on it is placed from its top by a running
-- y; nothing ever asked whether it fitted. Now the card is a frame that
-- cuts what is in it (`card.clip`), and what the fill places is a frame of
-- its own inside (`d`, still `win.detail`: the fill is untouched) that the
-- wheel moves up and down. A thumb at the right edge says where you are;
-- the cut edges fade into the card (no hard edge). A part that is out of
-- sight takes no mouse (a reagent under the buttons would take their
-- clicks). A new recipe starts at the top; the same one filled again (a
-- bag changed) stays where it is.
local DS = { STEP = 44, EDGE = 5, PAD = 14, FADE = 22, at = 0, max = 0 }
P.DetailScroll = DS
DS.HIGH = LIST_H - 4
-- How far the card can be moved: `bottom` is the lowest edge of what was
-- placed (from the content's top, so a negative number).
function DS.Max(bottom, high) return math.max(0, math.ceil(-(bottom or 0) + DS.PAD - (high or DS.HIGH))) end
-- Is a part whose top is `top` (from the content's top) and which is `h`
-- high in sight, by its middle?
function DS.Seen(top, h, at, high)
    local mid = top + at - h / 2
    return mid < -DS.EDGE and mid > -(high or DS.HIGH) + DS.EDGE
end
function DS.Thumb(at, max, high)
    high = high or DS.HIGH
    if max <= 0 then return nil end
    local room = high - 2 * DS.EDGE
    local size = math.max(24, room * high / (high + max))
    return size, -(DS.EDGE + (room - size) * at / max)
end
function DS.Place()
    local d = win and win.detail
    local card = d and d.card
    if not card then return end
    DS.at = math.max(0, math.min(DS.at, DS.max))
    d:ClearAllPoints()
    d:SetPoint("TOPLEFT", card, "TOPLEFT", 0, DS.at)
    local size, y = DS.Thumb(DS.at, DS.max)
    card.thumb:SetShown(size ~= nil)
    if size then
        card.thumb:SetHeight(size)
        card.thumb:ClearAllPoints()
        card.thumb:SetPoint("TOPRIGHT", card, "TOPRIGHT", -4, y)
    end
    if card.fadeTop then card.fadeTop:SetShown(DS.at > 0) end
    if card.fadeBottom then card.fadeBottom:SetShown(DS.at < DS.max) end
    d.box:EnableMouse(DS.Seen(-16, 46, DS.at))
    for _, t in ipairs(d.tiles) do
        if t:IsShown() then t:EnableMouse(DS.Seen(t.top or 0, 38, DS.at)) end
    end
end
-- After a fill: how far it can move now; another recipe starts at the top.
function DS.Fit(bottom, id)
    if id ~= DS.id then DS.id, DS.at = id, 0 end
    DS.max = DS.Max(bottom)
    DS.Place()
end
function DS.Wheel(delta)
    if DS.max <= 0 then return end
    DS.at = DS.at - delta * DS.STEP
    DS.Place()
end
local function buildDetail()
    local card = CreateFrame("Frame", nil, win)
    card:SetPoint("TOPLEFT", win, "TOPLEFT", DETAIL_X, -LIST_TOP)
    card:SetSize(DETAIL_W, DS.HIGH)
    ns.RoundedRect(card, -8, 0, 12, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(card, -7, 1, 11, unpack(CARD))
    card.clip = CreateFrame("Frame", nil, card)
    card.clip:SetPoint("TOPLEFT", card, "TOPLEFT", 2, -DS.EDGE)
    card.clip:SetPoint("BOTTOMRIGHT", card, "BOTTOMRIGHT", -2, DS.EDGE)
    card.clip:SetClipsChildren(true)
    local d = CreateFrame("Frame", nil, card.clip)
    d:SetSize(DETAIL_W, DS.HIGH)
    d:SetPoint("TOPLEFT", card, "TOPLEFT", 0, 0)
    d.card = card
    win.detail = d
    -- (over what is cut: the thumb, and the two fades in the card's colour)
    card.over = CreateFrame("Frame", nil, card)
    card.over:SetAllPoints(card.clip)
    card.over:SetFrameLevel(card:GetFrameLevel() + 30)
    card.thumb = card.over:CreateTexture(nil, "OVERLAY")
    card.thumb:SetWidth(3)
    card.thumb:SetColorTexture(0.32, 0.32, 0.36, 1)
    card.thumb:Hide()
    if CreateColor then
        for _, top in ipairs({ true, false }) do
            local f = card.over:CreateTexture(nil, "ARTWORK")
            f:SetColorTexture(1, 1, 1, 1)
            f:SetHeight(DS.FADE)
            f:SetPoint(top and "TOPLEFT" or "BOTTOMLEFT", card.over, top and "TOPLEFT" or "BOTTOMLEFT", 0, 0)
            f:SetPoint(top and "TOPRIGHT" or "BOTTOMRIGHT", card.over, top and "TOPRIGHT" or "BOTTOMRIGHT", -8, 0)
            -- (strong at the cut edge, nothing a fade's height in)
            local ok = f.SetGradient and pcall(f.SetGradient, f, "VERTICAL", CreateColor(CARD[1], CARD[2], CARD[3], top and 0 or 1),
                                               CreateColor(CARD[1], CARD[2], CARD[3], top and 1 or 0))
            f:Hide()
            if ok then card[top and "fadeTop" or "fadeBottom"] = f end
        end
    end
    card:EnableMouseWheel(true)
    card:SetScript("OnMouseWheel", function(_, delta) DS.Wheel(delta) end)

    d.box = iconBox(d, 46, 10)
    d.box:SetPoint("TOPLEFT", 16, -16)
    d.box:EnableMouse(true)
    d.box:SetScript("OnEnter", function(self)
        if not current then return end
        ns.TipAnchor(self)
        local ok = pcall(GameTooltip.SetRecipeResultItem, GameTooltip, current.id)
        if not ok then
            local out = call(TU.GetRecipeOutputItemData, current.id)
            if type(out) == "table" and out.hyperlink then ok = pcall(GameTooltip.SetHyperlink, GameTooltip, out.hyperlink)
            elseif type(out) == "table" and out.itemID then ok = pcall(GameTooltip.SetItemByID, GameTooltip, out.itemID) end
        end
        if not ok then GameTooltip:SetText(current.name) end
        GameTooltip:Show()
    end)
    d.box:SetScript("OnLeave", function() GameTooltip:Hide() end)
    d.box:SetScript("OnMouseUp", function(_, button)
        if button == "LeftButton" then LK.Picture(current) end
    end)
    d.makes = text(d.box, 10, true)
    d.makes:SetPoint("BOTTOMRIGHT", -3, 3)
    -- (0.1.865) What it makes binds to its maker: a padlock on the picture's
    -- corner, and a band across the card, the first thing under the name.
    d.lock = CreateFrame("Frame", nil, d.box)
    d.lock:SetSize(18, 18)
    d.lock:SetPoint("CENTER", d.box, "TOPLEFT", 3, -3)
    d.lock:SetFrameLevel(d.box:GetFrameLevel() + 3)
    d.lock.disc = d.lock:CreateTexture(nil, "BACKGROUND")
    d.lock.disc:SetTexture(MEDIA .. "circle.tga")
    d.lock.disc:SetAllPoints()
    d.lock.disc:SetVertexColor(0.06, 0.06, 0.07, 1)
    d.lock.icon = d.lock:CreateTexture(nil, "ARTWORK")
    d.lock.icon:SetTexture(MEDIA .. "micro_bound.tga")
    d.lock.icon:SetSize(12, 12)
    d.lock.icon:SetPoint("CENTER")
    d.lock.icon:SetVertexColor(BD.COLOR[1], BD.COLOR[2], BD.COLOR[3], 1)
    d.lock:Hide()
    d.bound = CreateFrame("Frame", nil, d)
    d.bound:SetSize(DETAIL_W - 32, BD.BAND_H)
    ns.RoundedRect(d.bound, -8, 0, 9, BD.COLOR[1] * 0.62, BD.COLOR[2] * 0.62, BD.COLOR[3] * 0.62, 1)
    ns.RoundedRect(d.bound, -7, 1, 8, 0.17, 0.125, 0.06, 1)
    d.bound.icon = d.bound:CreateTexture(nil, "ARTWORK")
    d.bound.icon:SetTexture(MEDIA .. "micro_bound.tga")
    d.bound.icon:SetSize(18, 18)
    d.bound.icon:SetPoint("LEFT", 10, 0)
    d.bound.icon:SetVertexColor(BD.COLOR[1], BD.COLOR[2], BD.COLOR[3], 1)
    d.bound.title = text(d.bound, 12, true, BD.COLOR)
    d.bound.title:SetPoint("TOPLEFT", d.bound, "TOPLEFT", 38, -6)
    d.bound.why = text(d.bound, 10, false, T.textDim)
    d.bound.why:SetPoint("TOPLEFT", d.bound.title, "BOTTOMLEFT", 0, -3)
    d.bound.why:SetPoint("RIGHT", d.bound, "RIGHT", -10, 0)
    d.bound.why:SetJustifyH("LEFT")
    d.bound.why:SetWordWrap(false)
    d.bound:Hide()
    -- (0.1.877) What it makes is an upgrade for you: a green band, the
    -- first thing under the name (the binding band then comes under it).
    d.mine = CreateFrame("Frame", nil, d)
    d.mine:SetSize(DETAIL_W - 32, UP.BAND_H)
    ns.RoundedRect(d.mine, -8, 0, 9, UP.COLOR[1] * 0.55, UP.COLOR[2] * 0.55, UP.COLOR[3] * 0.55, 1)
    ns.RoundedRect(d.mine, -7, 1, 8, 0.06, 0.15, 0.085, 1)
    d.mine.icon = d.mine:CreateTexture(nil, "ARTWORK")
    d.mine.icon:SetTexture(MEDIA .. "micro_up.tga")
    d.mine.icon:SetSize(18, 18)
    d.mine.icon:SetPoint("LEFT", 10, 0)
    d.mine.icon:SetVertexColor(UP.COLOR[1], UP.COLOR[2], UP.COLOR[3], 1)
    d.mine.title = text(d.mine, 12, true, UP.COLOR)
    d.mine.title:SetPoint("TOPLEFT", d.mine, "TOPLEFT", 38, -6)
    d.mine.why = text(d.mine, 10, false, T.textDim)
    d.mine.why:SetPoint("TOPLEFT", d.mine.title, "BOTTOMLEFT", 0, -3)
    d.mine.why:SetPoint("RIGHT", d.mine, "RIGHT", -10, 0)
    d.mine.why:SetJustifyH("LEFT")
    d.mine.why:SetWordWrap(false)
    d.mine:Hide()
    -- (0.1.881) ... and for your other characters.
    d.alts = CreateFrame("Frame", nil, d)
    d.alts:SetSize(DETAIL_W - 32, UP.BAND_H)
    ns.RoundedRect(d.alts, -8, 0, 9, UP.ALT[1] * 0.55, UP.ALT[2] * 0.55, UP.ALT[3] * 0.55, 1)
    ns.RoundedRect(d.alts, -7, 1, 8, 0.07, 0.11, 0.17, 1)
    d.alts.icon = d.alts:CreateTexture(nil, "ARTWORK")
    d.alts.icon:SetTexture(MEDIA .. "micro_up.tga")
    d.alts.icon:SetSize(18, 18)
    d.alts.icon:SetPoint("TOPLEFT", 10, -10)
    d.alts.icon:SetVertexColor(UP.ALT[1], UP.ALT[2], UP.ALT[3], 1)
    d.alts.rows = {}
    for i = 1, UP.ALT_MAX do
        local row = {}
        row.title = text(d.alts, 12, true, UP.ALT)
        row.title:SetPoint("RIGHT", d.alts, "RIGHT", -10, 0)
        row.title:SetPoint("TOPLEFT", d.alts, "TOPLEFT", 38, -6 - (i - 1) * UP.ALT_ROW)
        row.title:SetJustifyH("LEFT")
        row.title:SetWordWrap(false)
        row.why = text(d.alts, 10, false, T.textDim)
        row.why:SetPoint("TOPLEFT", row.title, "BOTTOMLEFT", 0, -3)
        row.why:SetPoint("RIGHT", d.alts, "RIGHT", -10, 0)
        row.why:SetJustifyH("LEFT")
        row.why:SetWordWrap(false)
        d.alts.rows[i] = row
    end
    d.alts.more = text(d.alts, 10, false, T.textDim)
    d.alts.more:SetPoint("BOTTOMLEFT", d.alts, "BOTTOMLEFT", 38, 7)
    d.alts:Hide()

    d.name = text(d, 15, true)
    d.name:SetPoint("TOPLEFT", d.box, "TOPRIGHT", 12, -4)
    d.name:SetPoint("RIGHT", d, "RIGHT", -16, 0)
    d.name:SetJustifyH("LEFT")
    d.name:SetWordWrap(false)
    d.sub = text(d, 11, false, T.textDim)
    d.sub:SetPoint("TOPLEFT", d.name, "BOTTOMLEFT", 0, -6)
    d.sub:SetPoint("RIGHT", d, "RIGHT", -16, 0)
    d.sub:SetJustifyH("LEFT")

    d.info = text(d, 11, false, T.textDim)
    d.info:SetWidth(DETAIL_W - 32)
    d.info:SetJustifyH("LEFT")
    d.info:SetSpacing(3)
    d.desc = text(d, 11, false, T.textDim)
    d.desc:SetWidth(DETAIL_W - 32)
    d.desc:SetJustifyH("LEFT")
    d.desc:SetSpacing(2)
    pcall(d.desc.SetMaxLines, d.desc, 4)
    -- (0.1.719) What the made item's own tooltip says, on the card.
    d.item = text(d, 11, false)
    d.item:SetWidth(DETAIL_W - 32)
    d.item:SetJustifyH("LEFT")
    d.item:SetSpacing(3)
    d.section = text(d, 10, true, T.textDim)
    d.section:SetText("REAGENTS")

    local tw = math.floor((DETAIL_W - 32 - 8) / 2)
    d.tiles = {}
    for i = 1, TILES do
        local t = CreateFrame("Frame", nil, d)
        t:SetSize(tw, 38)
        t.ring = ns.RoundedRect(t, -8, 0, 9, T.border[1], T.border[2], T.border[3], 1)
        ns.RoundedRect(t, -7, 1, 8, 0.075, 0.075, 0.085, 1)
        t.box = iconBox(t, 28, 7)
        t.box:SetPoint("LEFT", 5, 0)
        t.count = text(t, 11, true)
        t.count:SetPoint("RIGHT", -10, 0)
        t.name = text(t, 11, false)
        t.name:SetPoint("LEFT", t.box, "RIGHT", 8, 0)
        t.name:SetPoint("RIGHT", t.count, "LEFT", -6, 0)
        t.name:SetJustifyH("LEFT")
        t.name:SetWordWrap(false)
        t:EnableMouse(true)
        t:SetScript("OnEnter", function(self)
            if not self.itemID then return end
            ns.TipAnchor(self)
            if not pcall(GameTooltip.SetItemByID, GameTooltip, self.itemID) then GameTooltip:SetText(self.name:GetText() or "") end
            GameTooltip:Show()
        end)
        t:SetScript("OnLeave", function() GameTooltip:Hide() end)
        t:SetScript("OnMouseUp", function(self, button)
            -- Shift-click links the reagent, like everywhere else.
            if button == "LeftButton" then LK.Tile(self.itemID) end
        end)
        t:Hide()
        d.tiles[i] = t
    end
    d.empty = text(d, 12, false, T.textDim)
    d.empty:SetPoint("CENTER")
end

local missingNames = false
local nameTries = 0
local DETAIL_PARTS = { "box", "name", "sub", "info", "desc", "item", "section" }
local RING_SHORT = { 0.42, 0.20, 0.20, 1 }
function showDetail()
    if not win or not win:IsShown() then return end
    local d = win.detail
    local e = current
    local linked = call(TU.IsTradeSkillLinked) or call(TU.IsTradeSkillGuild) or call(TU.IsNPCCrafting)
    if not e then
        for _, k in ipairs(DETAIL_PARTS) do d[k]:Hide() end
        for _, t in ipairs(d.tiles) do t:Hide() end
        d.empty:SetText(#data == 0 and "No recipes match." or "Pick a recipe.")
        d.empty:Show()
        d.bound:Hide(); d.lock:Hide(); d.mine:Hide(); d.alts:Hide()
        DS.Fit(0, nil)
        win.create:SetEnabled(false); win.createAll:SetEnabled(false)
        win.minus:SetEnabled(false); win.plus:SetEnabled(false)
        if win.pin then win.pin:Hide() end
        if win.pinStep then win.pinStep:Hide() end
        return
    end
    d.empty:Hide()
    for _, k in ipairs(DETAIL_PARTS) do d[k]:Show() end
    -- Fresh info: counts change as you craft and loot.
    wipe(counts)
    local r = call(TU.GetRecipeInfo, e.id) or e.info
    local n = craftableCount(e.id, r)
    local diff = num(r.relativeDifficulty) and r.relativeDifficulty or e.diff
    local dd = DIFF[diff] or DIFF[3]

    d.box.icon:SetTexture(r.icon or e.icon)
    d.name:SetText(r.name or e.name)
    local ups = num(r.numSkillUps) and r.numSkillUps > 1 and diff == 0 and (" ×" .. r.numSkillUps) or ""
    d.sub:SetText(string.format("|cff%02x%02x%02x%s%s|r   ·   %s", math.floor(dd.c[1] * 255), math.floor(dd.c[2] * 255), math.floor(dd.c[3] * 255),
        dd.label, ups, catName(r.categoryID)))

    local list, s = reagents(e.id)
    local qmin, qmax = s.quantityMin, s.quantityMax
    if num(qmin) and num(qmax) and qmax > 1 then
        d.makes:SetText(qmin == qmax and qmin or (qmin .. "-" .. qmax))
    else
        d.makes:SetText("")
    end

    -- (0.1.865) The made item's tooltip lines (also shown on the card,
    -- below), and whether it binds to its maker.
    local outLink, outLines, outWait
    do
        local out = call(TU.GetRecipeOutputItemData, e.id)
        outLink = type(out) == "table" and str(out.hyperlink) or str(call(TU.GetRecipeItemLink, e.id))
        if outLink and ns.ItemLines then outLines, outWait = ns.ItemLines(outLink, 14) end
    end
    local bound = BD.Of(e)
    if BD.Seen(e, outLines) then
        bound = true
        BD.Rows()
    end

    -- Tools / places, cooldown: one quiet line each.
    local lines = {}
    local req = call(TU.GetRecipeRequirements, e.id)
    if type(req) == "table" and #req > 0 then
        local parts = {}
        for _, q in ipairs(req) do
            if str(q.name) then table.insert(parts, (q.met and "|cff8fd19e" or "|cfff26b66") .. q.name .. "|r") end
        end
        if #parts > 0 then table.insert(lines, "Requires  " .. table.concat(parts, ", ")) end
    end
    local cd = call(TU.GetRecipeCooldown, e.id)
    if num(cd) and cd > 0 then
        table.insert(lines, "|cfff26b66Cooldown  " .. (SecondsToTime and SecondsToTime(cd) or (math.ceil(cd / 60) .. " min")) .. "|r")
    end
    -- (the other characters it is an upgrade for: a band of their own since 0.1.881)
    local forAlts = altsFor(e)
    if forAlts and #forAlts == 0 then forAlts = nil end
    d.info:SetText(table.concat(lines, "\n"))
    local y = -78
    local me = UP.Of(e)
    d.mine:SetShown(me ~= nil)
    if me then
        d.mine.title:SetText(UP.Title(me))
        d.mine.why:SetText(UP.Why(me))
        d.mine:ClearAllPoints()
        d.mine:SetPoint("TOPLEFT", d, "TOPLEFT", 16, y)
        y = y - UP.BAND_H - 8
    end
    d.alts:SetShown(forAlts ~= nil)
    if forAlts then
        local h, shown, rest = UP.AltPlan(#forAlts)
        for i, row in ipairs(d.alts.rows) do
            local a = i <= shown and forAlts[i] or nil
            row.title:SetShown(a ~= nil)
            row.why:SetShown(a ~= nil)
            if a then
                row.title:SetText(UP.AltTitle(a))
                row.why:SetText(UP.AltWhy(a))
            end
        end
        d.alts.more:SetShown(rest > 0)
        if rest > 0 then d.alts.more:SetText("and " .. rest .. " more: point at its arrow in the list") end
        d.alts:SetHeight(h)
        d.alts:ClearAllPoints()
        d.alts:SetPoint("TOPLEFT", d, "TOPLEFT", 16, y)
        y = y - h - 8
    end
    d.bound:SetShown(bound == true)
    d.lock:SetShown(bound == true)
    if bound == true then
        d.bound.title:SetText(BD.Title(linked))
        d.bound.why:SetText(BD.Why(linked))
        d.bound:ClearAllPoints()
        d.bound:SetPoint("TOPLEFT", d, "TOPLEFT", 16, y)
        y = y - BD.BAND_H - 8
    end
    d.info:ClearAllPoints()
    d.info:SetPoint("TOPLEFT", d, "TOPLEFT", 16, y)
    if #lines > 0 then y = y - d.info:GetStringHeight() - 10 end

    -- The made item's tooltip, under its name: what it does, without a
    -- mouseover. (A recipe that makes no item has none; its description
    -- below covers it.)
    local itemText, itemWait = nil, false
    do
        local link = outLink
        if link and ns.ItemLines then
            local got, wait = outLines, outWait
            if got and bound == true then
                -- (the band says it: not once more among the lines)
                local kept, w = {}, BD.Words()
                for _, ln in ipairs(got) do
                    if not w[ln[1]] then kept[#kept + 1] = ln end
                end
                got = kept
            end
            itemWait = wait and true or false
            if got and #got > 0 then
                local parts = {}
                for _, ln in ipairs(got) do
                    -- (0.1.744, asked for: a stat line gets its picture in
                    -- front, as in item tooltips. "55 Armor", "+1 Agility",
                    -- "(6.9 damage per second)".)
                    local t = ln[1]
                    if type(t) == "string" and ns.StatMarkByName and not t:find("|T", 1, true) then
                        local stat = t:match("^[+-]?[%d,%.]+%s+(.+)$") or t:match("^%([%d,%.]+%s+(.+)%)$")
                        -- (0.1.745: two pixels lower than in a tooltip; seen sitting high here.)
                        -- (0.1.770: still high by about three pixels in a
                        -- screenshot; three lower. Each place that draws
                        -- these passes its own drop, nothing is shared, so
                        -- this does not move the tooltips' pictures.)
                        local mark = stat and ns.StatMarkByName(stat, 14, -4)
                        if mark then ln[1] = mark .. " " .. t end
                    end
                    parts[#parts + 1] = string.format("|cff%02x%02x%02x%s|r", math.floor(ln[2] * 255 + 0.5), math.floor(ln[3] * 255 + 0.5), math.floor(ln[4] * 255 + 0.5), ln[1])
                end
                itemText = table.concat(parts, "\n")
            end
        end
    end
    d.item:SetText(itemText or "")
    d.item:ClearAllPoints()
    d.item:SetPoint("TOPLEFT", d, "TOPLEFT", 16, y)
    if itemText then y = y - d.item:GetStringHeight() - 14 end

    local desc = str(call(TU.GetRecipeDescription, e.id, {}))
    -- (Not twice, when the description is the item's own "Use:" line.)
    if desc and itemText and itemText:find(desc, 1, true) then desc = nil end
    d.desc:SetText(desc or "")
    d.desc:ClearAllPoints()
    d.desc:SetPoint("TOPLEFT", d, "TOPLEFT", 16, y)
    if desc then y = y - d.desc:GetStringHeight() - 14 end

    d.section:ClearAllPoints()
    d.section:SetPoint("TOPLEFT", d, "TOPLEFT", 16, y)
    d.section:SetShown(#list > 0)
    y = y - 18
    missingNames = itemWait
    for i, t in ipairs(d.tiles) do
        local rg = list[i]
        if rg then
            local name, icon = itemNameIcon(rg.itemID)
            if not name then missingNames = true end
            if not name and _G.Item and Item.CreateFromItemID then
                -- Told when this one's data arrives, whatever event the
                -- client does or doesn't send for it.
                pcall(function()
                    local it = Item:CreateFromItemID(rg.itemID)
                    it:ContinueOnItemLoad(function() P:QueueDetail() end)
                end)
            end
            t.itemID = rg.itemID
            t.box.icon:SetTexture(icon or 134400)
            t.name:SetText(name or "…")
            local enough = rg.have >= rg.need
            t.count:SetText(rg.have .. " / " .. rg.need)
            t.count:SetTextColor(unpack(enough and GREEN or RED))
            t.name:SetTextColor(unpack(enough and T.text or T.textDim))
            t.ring(unpack(enough and T.border or RING_SHORT))
            t:ClearAllPoints()
            local col, row = (i - 1) % 2, math.floor((i - 1) / 2)
            t:SetPoint("TOPLEFT", d, "TOPLEFT", 16 + col * (t:GetWidth() + 8), y - row * 44)
            t.top = y - row * 44
            t:Show()
        else
            t.itemID = nil
            t:Hide()
        end
    end
    -- (0.1.885) the lowest edge of what was placed: the last row of reagents,
    -- or the text above where there are none.
    do
        local tileRows = math.ceil(math.min(#list, #d.tiles) / 2)
        DS.Fit(tileRows > 0 and (y - (tileRows - 1) * 44 - 38) or (y + 18), e.id)
    end
    -- And a plain second look, a few times, while a name is still missing.
    if missingNames then
        nameTries = (nameTries or 0) + 1
        if nameTries <= 6 then C_Timer.After(0.6, function() if missingNames then P:QueueDetail() end end) end
    else
        nameTries = 0
    end

    -- Footer: quantity, Create all, Create (or Stop while repeating).
    if win.pin then ns.Pins.Face(win.pin, e.id, linked, win.pinStep) end
    local busy, left = crafting()
    local can = not linked and n > 0
    P.qty = math.max(1, math.min(P.qty or 1, math.max(n, 1)))
    win.qty:SetText(P.qty)
    win.minus:SetEnabled(can and P.qty > 1)
    win.plus:SetEnabled(can and P.qty < n)
    win.createAll:SetLabel(n > 0 and string.format("Create all (%d)", n) or "Create all")
    win.createAll:SetEnabled(can and not busy)
    if busy then
        win.create:SetLabel("Stop", 84)
        win.create:SetEnabled(true)
        win.status:SetText(left > 0 and string.format("Crafting…  %d left", left) or "Crafting…")
    else
        win.create:SetLabel(CREATE_PROFESSION or "Create", 84)
        win.create:SetEnabled(can)
        -- (0.1.865: beside Create, the last place looked at before the press)
        local mark = bound == true and ("|cff" .. BD.HEX .. BD.Title(linked) .. "|r") or nil
        win.status:SetText(linked and ("Viewing only" .. (mark and ("   ·   " .. mark) or "")) or mark or "")
    end
end

-- ── Asked before making what binds (0.1.866) ─────────────────────────────
-- The player, offered it after the padlock: "Yes, add a confirm". A press
-- on Create or Create all for a recipe whose result binds to you is asked
-- about first, in the game's own dialog (as every other confirm of ours).
-- Once you have said yes for a recipe it is not asked about again that
-- session: making five of a thing for yourself is one question, and a new
-- session asks anew. Never in the way of a craft: with no dialog to show,
-- a thing the game has not fetched yet, or the setting off, the craft goes
-- ahead as before. A yes counts only for the recipe still looked at;
-- picking another recipe, changing the count or closing the window takes
-- the question away. The game hides a dialog after an answer only when the
-- answer's function returns nothing (Blizzard_StaticPopup: `hide = not
-- OnAccept(...)`), and it calls OnCancel with NO dialog when it could not
-- show one, so neither function returns anything and the "no" is counted
-- only with a dialog. Not known: that the game takes a craft asked for
-- from the dialog's button as it does one from our pill (both are a
-- click); `MinimalUIDB.bindmade` says whether a craft was seen under way
-- after each yes.
BD.agreed = {}
BD.DIALOG = "MENISCUS_BIND_CRAFT"
BD.LOOK = 0.4
function BD.Asks() return not (P.db and P.db.bindAsk == false) end
function BD.Unask() if StaticPopup_Hide then call(StaticPopup_Hide, BD.DIALOG) end end
function BD.Make(id, count)
    call(TU.CraftRecipe, id, count)
    C_Timer.After(0.2, showDetail)
end
function BD.Yes(d)
    if type(d) ~= "table" then return end
    if not (win and win:IsShown() and current and current.id == d.id) then
        BD.Note("asked: a yes for a recipe no longer looked at, nothing made")
        return
    end
    BD.agreed[d.id] = true
    BD.Note("asked: made after a yes")
    BD.Make(d.id, d.count)
    C_Timer.After(BD.LOOK, function()
        local under = crafting() or call(_G.UnitCastingInfo, "player") ~= nil
        BD.Note(under and "after a yes: a craft was under way" or "after a yes: no craft seen a moment later")
    end)
end
function BD.No(dialog) if dialog then BD.Note("asked: not made") end end
function BD.Define()
    if type(StaticPopupDialogs) ~= "table" then return false end
    if not StaticPopupDialogs[BD.DIALOG] then
        StaticPopupDialogs[BD.DIALOG] = {
            text = "%s binds to you when made.\nYou can't trade, mail or auction it.\n\n%s",
            button1 = "Make it", button2 = CANCEL or "Cancel",
            OnAccept = function(_, d) BD.Yes(d) end,
            OnCancel = function(dialog) BD.No(dialog) end,
            timeout = 0, hideOnEscape = true, showAlert = true, preferredIndex = 3,
        }
    end
    return true
end
-- Is this press to be asked about first? (Never in another crafter's list:
-- nothing can be made there.)
function BD.MustAsk(e)
    if not e or not BD.Asks() or BD.agreed[e.id] or BD.Linked() then return false end
    return BD.Of(e) == true
end
-- The question is put. False where no dialog could be shown.
function BD.Ask(e, count)
    if not (StaticPopup_Show and BD.Define()) then
        BD.Note("no dialog to ask with: made without asking")
        return false
    end
    BD.Unask()
    local shown = StaticPopup_Show(BD.DIALOG, e.name, count > 1 and string.format("Make %d anyway?", count) or "Make it anyway?",
                                   { id = e.id, count = count })
    if not shown then
        BD.Note("the game showed no dialog: made without asking")
        return false
    end
    BD.Note("asked before making")
    return true
end
-- ── end of asking

local function craft(count)
    if not current then return end
    local busy = crafting()
    if busy then call(TU.StopRecipeRepeat); return end
    if BD.MustAsk(current) and BD.Ask(current, count) then return end
    BD.Make(current.id, count)
end

-- ── A recipe asked for from outside (0.1.1219) ───────────────────────────
-- The player, of the pinned recipes: "have a click on the recipe name open
-- the actual recipe in the profession book so that it's easy to access and
-- craft what's pinned". Pins.lua asks the game to open the recipe and tells
-- this window which one is wanted (P.Want); the next drawings of the list
-- pick it. What would hide it is let go first, once: the search, the two
-- filters, the "upgrade for" choice, its heading's fold. A wish not met in
-- WT.FOR seconds is dropped (the list of another profession, or none came).
local WT = { FOR = 30, LEAD = 3 }
P.Wanted = WT
function WT.Live(now)
    if not P.wanted then return nil end
    if (now or GetTime()) - (P.wantedAt or 0) > WT.FOR then P.wanted = nil return nil end
    return P.wanted
end
function WT.At(list, id)
    for i, e in ipairs(list) do if not e.header and e.id == id then return i end end
    return nil
end
-- True when something that hid the recipe was let go (the list is to be made again).
function WT.Unhide(id, all, list)
    if WT.At(list, id) then return false end
    local e
    for _, b in ipairs(all) do if b.id == id then e = b break end end
    if not e then return false end -- (not in this profession's list, or the list has not come yet)
    P.search = ""
    P.haveMats, P.skillUps, P.upFor = false, false, nil
    if e.cat ~= nil and P.db and P.db.collapsed then P.db.collapsed[e.cat] = nil end
    WT.clearBox = true
    return true
end
-- The wanted recipe is the one picked: where the list should start so that
-- it is in sight, and the wish is done.
function WT.Done(list, picked, shown)
    local id = P.wanted
    if not (id and picked and picked.id == id) then return nil end
    P.wanted = nil
    local at = WT.At(list, id) or 1
    return math.max(0, math.min(at - WT.LEAD, math.max(0, #list - shown)))
end
-- ── end of a recipe asked for
function P.Has(id)
    if not (win and win:IsShown()) then return false end
    for _, b in ipairs(base) do if b.id == id then return true end end
    return false
end
function P.Want(id)
    if type(id) ~= "number" then return end
    P.wanted, P.wantedAt = id, GetTime()
    if win and win:IsShown() then P:Refresh() end
end

-- ── Refresh ───────────────────────────────────────────────────────────────
local function refresh()
    local total, craftable
    data, total, craftable = recipes()
    local want = WT.Live()
    if want then
        if WT.Unhide(want, base, data) then data, total, craftable = recipes() end
        if WT.At(data, want) then P.selected = want end
    end
    -- Keep the selection when it's still listed; otherwise the first recipe.
    current = nil
    for _, e in ipairs(data) do
        if not e.header and e.id == P.selected then current = e; break end
    end
    if not current then
        for _, e in ipairs(data) do if not e.header then current = e; P.selected = e.id; break end end
    end
    if want then
        local at = WT.Done(data, current, ROWS)
        if at then
            offset = at
            P.qty = 1
            BD.Unask()
        end
        if WT.clearBox then
            WT.clearBox = nil
            if win.search and (win.search:GetText() or "") ~= "" then win.search:SetText("") end
        end
    end
    offset = math.min(offset, math.max(0, #data - ROWS))
    scroll(0)

    local info = profInfo()
    local sh = win.shell
    sh:SetTitle(str(info.professionName) or str(call(TU.GetTradeSkillDisplayName, info.professionID)) or (TRADE_SKILLS or "Professions"))
    sh:SetIcon(profIcon(info))
    if num(info.skillLevel) and num(info.maxSkillLevel) and info.maxSkillLevel > 0 then
        local done = info.skillLevel >= info.maxSkillLevel
        sh:SetChip(info.skillLevel .. " / " .. info.maxSkillLevel, done and GREEN or T.accent)
    else
        sh:SetChip(nil)
    end
    sh:SetSubtitle(string.format("%d recipes   ·   %d craftable now", total, craftable))
    win.haveMats.on = P.haveMats and true or false; win.haveMats:Repaint()
    -- (0.1.877) The list of upgrades: "for alts" and "for anyone" are only
    -- offered once another character of yours is on file.
    UP.others = ns.Alts and ns.Alts.Others and ns.Alts.Others() or 0
    if UP.others == 0 and (P.upFor == "alts" or P.upFor == "any") then P.upFor = nil end
    if win.upFor then win.upFor:Refresh() end
    win.search:ClearAllPoints()
    win.search:SetPoint("RIGHT", win.upFor or win.haveMats, "LEFT", -10, 0)
    win.skillUps.on = P.skillUps and true or false; win.skillUps:Repaint()
    showDetail()
end

function P:Refresh()
    if not win or not win:IsShown() then return end
    ns.Timed("professions", refresh)
end

local queued, detailQueued = false, false
local function runQueued() queued = false; P:Refresh() end
local function runDetail()
    detailQueued = false
    if not queued then showDetail() end
end
-- structural: the recipe list itself may have changed (not just counts).
-- The client can fire list updates in bursts, so the list is re-read at
-- most once a second.
function P:QueueRefresh(structural)
    if structural == true then baseDirty = true
    elseif structural and not baseDirty then baseDirty = "maybe" end
    if queued or not win or not win:IsShown() then return end
    queued = true
    local wait = 0.15
    if baseDirty then wait = math.max(wait, 1 - (GetTime() - baseAt)) end
    C_Timer.After(wait, runQueued)
end
-- Casting starts/stops only change the footer (Create / Stop, "N left").
function P:QueueDetail()
    if detailQueued or not win or not win:IsShown() then return end
    detailQueued = true
    C_Timer.After(0.1, runDetail)
end
function P:ResetData()
    wipe(schemCache); wipe(catCache); wipe(base); wipe(byId)
    baseDirty, baseAt, baseSig = true, 0, nil
end

-- ── Build ─────────────────────────────────────────────────────────────────
local function build()
    win = CreateFrame("Frame", "MinimalUIProfessions", UIParent)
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
        P.db.pos = { p, rp, x, y }
    end)
    local pos = P.db.pos
    if pos then win:SetPoint(pos[1], UIParent, pos[2], pos[3], pos[4])
    else win:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 40, -120) end
    win:Hide()
    table.insert(UISpecialFrames, "MinimalUIProfessions")
    ns.RoundedRect(win, -8, 0, 14, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(win, -7, 1, 13, unpack(FILL))

    win.shell = ns:CreateShell(win)
    win.shell:SetRing(T.accent)
    win.shell:SetSubtitleWidth(300)

    -- Header controls: search, Have materials, Skill-ups.
    -- (0.1.867, asked for: "i need 'skill ups' filter to reset after
    -- reload/logoff/character change". It is the session's alone now, like
    -- "For alts": kept on the module, never in the saved settings. Have
    -- materials the same since 0.1.868: "Yes, reset it too".)
    win.skillUps = pill(win, "Skill-ups", function()
        P.skillUps = not P.skillUps; offset = 0; P:Refresh()
    end)
    win.skillUps:SetPoint("BOTTOMRIGHT", win.shell.band, "BOTTOMRIGHT", -14, 14)
    win.haveMats = pill(win, "Have materials", function()
        P.haveMats = not P.haveMats; offset = 0; P:Refresh()
    end)
    win.haveMats:SetPoint("RIGHT", win.skillUps, "LEFT", -6, 0)
    -- (0.1.877) Only the recipes that make an upgrade: for you, for another
    -- character of yours, or for anyone. A choice among ways, so a list
    -- (the addon's dropdown), where the "For alts" pill stood. Under
    -- pcall: a fault here must not cost the window.
    local okU, errU = pcall(function()
        local dd = ns.Dropdown(win, { options = UP.Options, get = UP.Show, h = 24, font = 11, minW = 84, menuW = 150,
            set = function(k)
                P.upFor = k ~= "all" and k or nil
                offset = 0
                P:Refresh()
            end })
        dd:SetPoint("RIGHT", win.haveMats, "LEFT", -6, 0)
        dd:HookScript("OnEnter", function(self)
            ns.TipAnchor(self)
            GameTooltip:SetText("Upgrades", 1, 1, 1)
            GameTooltip:AddLine("Only the recipes that make an upgrade: for you, going by what you wear now, or for another of your characters, going by what each wore when you last played it.",
                0.86, 0.86, 0.89, true)
            GameTooltip:Show()
        end)
        dd:HookScript("OnLeave", function() GameTooltip:Hide() end)
        win.shell:Lift(dd)
        win.upFor = dd
    end)
    if not okU and MinimalUIDB then MinimalUIDB.profup = tostring(errU) end
    local box = CreateFrame("EditBox", nil, win)
    box:SetAutoFocus(false)
    box:SetSize(140, 24)
    box:SetPoint("RIGHT", win.haveMats, "LEFT", -10, 0)
    box:SetTextInsets(10, 10, 0, 0)
    ns:SetFont(box, 11, "")
    box:SetTextColor(unpack(T.text))
    local ring = ns.RoundedRect(box, -8, 0, 12, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(box, -7, 1, 11, 0.05, 0.05, 0.06, 1)
    local hint = text(box, 11, false, T.textDim)
    hint:SetPoint("LEFT", 10, 0)
    hint:SetText("Search recipes")
    box:SetScript("OnEscapePressed", function(self) self:SetText(""); self:ClearFocus() end)
    box:SetScript("OnEnterPressed", function(self) self:ClearFocus() end)
    box:SetScript("OnTextChanged", function(self)
        local t = self:GetText() or ""
        hint:SetShown(t == "" and not self:HasFocus())
        P.search = t:lower()
        offset = 0
        P:QueueRefresh()
    end)
    box:SetScript("OnEditFocusGained", function() hint:Hide(); ring(unpack(T.accent)) end)
    box:SetScript("OnEditFocusLost", function(self)
        hint:SetShown((self:GetText() or "") == "")
        ring(T.border[1], T.border[2], T.border[3], 1)
    end)
    if ns.SearchX then ns.SearchX.Add(box) end
    win.search = box
    win.shell:Lift(box, win.haveMats, win.skillUps)

    for i = 1, ROWS do rows[i] = makeRow(i) end
    win.thumb = win:CreateTexture(nil, "OVERLAY")
    win.thumb:SetWidth(3)
    win.thumb:SetColorTexture(0.32, 0.32, 0.36, 1)
    local wheel = CreateFrame("Frame", nil, win)
    wheel:SetPoint("TOPLEFT", win, "TOPLEFT", 18, -LIST_TOP)
    wheel:SetSize(LIST_W + 10, LIST_H)
    wheel:EnableMouseWheel(true)
    wheel:SetScript("OnMouseWheel", function(_, dl) scroll(dl) end)

    buildDetail()

    -- Footer band.
    win.footer = ns:CreateFooter(win, FOOTER_H)
    local f = win.footer
    win.close = pill(f, CLOSE or "Close", function() win:Hide() end)
    win.close:SetPoint("LEFT", f, "LEFT", 14, 0)
    win.create = pill(f, CREATE_PROFESSION or "Create", function() craft(P.qty or 1) end, true)
    win.create:SetPoint("RIGHT", f, "RIGHT", -14, 0)
    win.createAll = pill(f, "Create all", function()
        local r = current and call(TU.GetRecipeInfo, current.id)
        local n = r and craftableCount(current.id, r) or 0
        if n > 0 then craft(n) end
    end)
    win.createAll:SetPoint("RIGHT", win.create, "LEFT", -8, 0)
    win.plus = pill(f, "+", function() BD.Unask(); P.qty = (P.qty or 1) + 1; showDetail() end)
    win.plus:SetLabel("+", 26)
    win.plus:SetPoint("RIGHT", win.createAll, "LEFT", -14, 0)
    win.qty = text(f, 12, true)
    win.qty:SetWidth(30)
    win.qty:SetPoint("RIGHT", win.plus, "LEFT", -2, 0)
    win.minus = pill(f, "–", function() BD.Unask(); P.qty = math.max(1, (P.qty or 1) - 1); showDetail() end)
    win.minus:SetLabel("–", 26)
    win.minus:SetPoint("RIGHT", win.qty, "LEFT", -2, 0)
    win.status = text(f, 11, false, T.textDim)
    win.status:SetPoint("LEFT", win.close, "RIGHT", 14, 0)
    -- (0.1.1213) Pin: the recipe is kept in sight in the console's wing with
    -- what it still needs (Pins.lua). (0.1.1219) The pill pins and unpins;
    -- how many times is two chevrons and the count beside it, while pinned.
    if ns.Pins then
        win.pin = pill(f, "Pin", function()
            if not current then return end
            ns.Pins.Toggle(current.id)
            ns.Pins.Face(win.pin, current.id, false, win.pinStep)
        end)
        win.pin:SetPoint("RIGHT", win.minus, "LEFT", -14, 0)
        win.pin:Hide()
        local okS, st = pcall(ns.Pins.Stepper, f, 22, 12, 12)
        if okS and st then
            win.pinStep = st
            st:SetPoint("RIGHT", win.pin, "LEFT", -6, 0)
            st:Hide()
        end
    end

    win:SetScript("OnHide", function()
        GameTooltip:Hide()
        BD.Unask()
        if not closing then call(TU.CloseTradeSkill) end
    end)
end

-- ── Blizzard's frame: open but invisible ─────────────────────────────────
-- Only while a profession is open (TRADE_SKILL_SHOW .. CLOSE). The same
-- frame is also Forever's professions book (K, ToggleProfessionsBook) with
-- no profession open: that stays Blizzard's and visible.
local BLIZZ = { "ProfessionsFrame", "TradeSkillFrame" }
local tradeOpen = false
-- (0.1.855, on record from a fight: "ADDON_ACTION_BLOCKED ...
-- ProfessionsFrame:SetScale()" and ":EnableMouse()", sixteen in a session.)
-- The game's frame is a guarded one: in a fight only its alpha is ours to
-- set. Scale and mouse wait for the fight's end (`P.ghostLater`).
local function apply(f)
    if not f then return end
    local locked = InCombatLockdown()
    if tradeOpen and P.db.enabled ~= false then
        f:SetAlpha(0)
        if locked then P.ghostLater = true else f:SetScale(0.001); f:EnableMouse(false) end
        f.__muiHidden = true
    elseif f.__muiHidden then
        f:SetAlpha(1)
        if locked then
            P.ghostLater = true
        else
            f.__muiHidden = nil
            f:SetScale(1); f:EnableMouse(true)
        end
    end
end
local function ghost(f)
    if not f or f.__muiGhost then return end
    f.__muiGhost = true
    -- Blizzard can show the frame before our TRADE_SKILL_SHOW handler runs,
    -- so tradeOpen may still be false here: hide it now regardless, and
    -- give it back next frame if no profession turned out to be open.
    f:HookScript("OnShow", function(self)
        if P.db.enabled == false then return end
        self:SetAlpha(0)
        if InCombatLockdown() then P.ghostLater = true else self:SetScale(0.001); self:EnableMouse(false) end
        self.__muiHidden = true
        C_Timer.After(0, function() apply(self) end)
    end)
    if f:IsShown() then apply(f) end
end
do
    -- The fight over: what could not be done in it.
    local after = CreateFrame("Frame")
    after:RegisterEvent("PLAYER_REGEN_ENABLED")
    after:SetScript("OnEvent", function()
        if not P.ghostLater then return end
        P.ghostLater = nil
        for _, n in ipairs(BLIZZ) do apply(_G[n]) end
    end)
end
local function ghostAll()
    for _, n in ipairs(BLIZZ) do
        local f = _G[n]
        ghost(f)
        if f then apply(f) end
    end
end

local function open()
    if not win then build() end
    ghostAll()
    if not win:IsShown() then
        offset = 0
        win:Show()
    end
    baseDirty = true
    P:Refresh()
end

local function close()
    if win and win:IsShown() then
        closing = true
        win:Hide()
        closing = false
    end
end

-- ── Put away, not closed (0.1.1240) ─────────────────────────────────────
-- Asked for: "if i want to craft 80 Bolt of Linen Cloth, that the Curios
-- game is available without interrupting the crafting". READ: Curios and
-- the map are windows over the middle, which close the docked ones
-- (Windows.lua), and this window's OnHide closes the profession, which ends
-- the game's own repeating. So while something is being made the docks are
-- told to put this window away instead (ns.WindowAway): it is hidden as
-- TRADE_SKILL_CLOSE hides it, without closing the profession, and shown
-- again when the window over the middle has gone. Nothing being made:
-- closed as before. NOT KNOWN until seen: that the game goes on making
-- with our window hidden (its own frame stays as it was, shown and unseen).
-- KNOWN to end it all the same: Escape, which hides the game's own panels
-- with everything else. MinimalUIDB.profaway counts each outcome in words.
local AW = {}
P.Away = AW
function AW.Note(what)
    local db = MinimalUIDB
    if type(db) ~= "table" then return end
    db.profaway = type(db.profaway) == "table" and db.profaway or {}
    db.profaway[what] = (db.profaway[what] or 0) + 1
end
function AW.Away(f)
    if not (win and f == win and win:IsShown() and tradeOpen) or InCombatLockdown() then return false end
    if not crafting() then
        AW.Note("a window over the middle opened, nothing being made: closed, as before")
        return false
    end
    closing = true
    win:Hide()
    closing = false
    AW.on = true
    AW.Note("a window over the middle opened while making: put away, the profession left open")
    return true
end
function AW.Back()
    if not AW.on then return end
    AW.on = false
    if not tradeOpen then return end
    if InCombatLockdown() then
        AW.later = true
        AW.Note("the window over the middle closed in a fight: back after it")
        return
    end
    local busy = crafting()
    open()
    AW.Note(busy and "back, still making" or "back, the making over")
end
-- The profession closed (TRADE_SKILL_CLOSE): while put away, that is the
-- making ended by something else, and how much was left says what it cost.
function AW.Closed()
    local was = AW.on and not (win and win:IsShown())
    AW.on, AW.later, AW.opener = false, nil, nil
    if not was then return end
    if AW.pressedAt and GetTime() - AW.pressedAt <= AW.SAME then
        AW.Note("the profession closed while put away, by a press on a button of ours not known as its opener")
    else
        AW.Note("the profession closed while put away (Escape does)")
    end
end
function AW.Fought()
    for b in pairs(AW.held) do AW.Free(b) end
    if not AW.later then return end
    AW.later = nil
    if tradeOpen and win and not win:IsShown() then
        open()
        AW.Note("back after the fight")
    end
end
-- (0.1.1241) THE PROFESSION'S OWN BUTTON WHILE THE WINDOW IS AWAY. Seen the
-- day it shipped: "i had to click the Tailoring window twice to get it to
-- open; the first click post-battle was i guess closing the invisible
-- window". READ (the record of that session was not on file yet): while
-- away the profession is OPEN and unseen, and the game's own rule for a
-- profession's spell cast while it is open is to close it; the second
-- press opened it. So a press on one of our profession buttons (the book's
-- cards and pills, the profession row) is told here at the press:
--   * which spell opened the open profession is LEARNED, not ruled: a
--     press of ours followed within AW.SAME seconds by TRADE_SKILL_SHOW is
--     its opener (so no names, and no rule about which ability opens what);
--   * while away, a left press of that spell casts nothing for that one
--     click (the button's "type1" is the game's word for "none here" from
--     the press to the release) and the window is shown instead: what is
--     being made goes on.
-- A profession opened another way (an action bar, the spellbook) has no
-- known opener: a press then closes it as before, and the record says so.
AW.SAME, AW.FREE, AW.held = 1.5, 2, {}
function AW.Free(b)
    if not b.__awHeld then AW.held[b] = nil return end
    if InCombatLockdown() then return end -- (at the fight's end: AW.Fought)
    b:SetAttribute("type1", b.__awType)
    b.__awHeld, b.__awType = nil, nil
    AW.held[b] = nil
end
function AW.Press(b, button)
    local spell = b:GetAttribute("spell")
    if spell == nil then return end
    AW.pressed, AW.pressedAt = spell, GetTime()
    if b.__awHeld or button ~= "LeftButton" or InCombatLockdown() then return end
    if not (AW.on and tradeOpen and win and not win:IsShown() and AW.opener ~= nil and spell == AW.opener) then return end
    b.__awHeld, b.__awType = true, b:GetAttribute("type1")
    b:SetAttribute("type1", _G.ATTRIBUTE_NOOP or "")
    AW.held[b] = true
    C_Timer.After(AW.FREE, function() AW.Free(b) end) -- (a release never heard)
    AW.on = false
    local busy = crafting()
    open()
    AW.Note(busy and "its button pressed while away: shown, still making" or "its button pressed while away: shown, the making over")
end
function AW.Release(b, button, down)
    if b.__awHeld and not down then AW.Free(b) end
end
-- The profession came up (TRADE_SKILL_SHOW): by a press of ours a moment
-- ago, or by something else.
function AW.Shown()
    AW.opener = (AW.pressedAt and GetTime() - AW.pressedAt <= AW.SAME) and AW.pressed or nil
    AW.on = false -- (a profession coming up brings the window with it)
end
function ns.ProfButton(b)
    b:HookScript("PreClick", function(self, button) pcall(AW.Press, self, button) end)
    b:HookScript("PostClick", function(self, button, down) pcall(AW.Release, self, button, down) end)
end
-- ── end of put away, not closed

-- Close a trade skill that Blizzard opened on its own (K reopening the last
-- profession) and put its frame away, without flashing our crafting window.
function ns.ProfSuppressTrade()
    call(TU.CloseTradeSkill)
    tradeOpen = false
    ns.profTradeOpen = false
    close()
    for _, n in ipairs(BLIZZ) do
        local f = _G[n]
        if f and f:IsShown() then
            if HideUIPanel then HideUIPanel(f) else f:Hide() end
        end
        apply(f)
    end
end

ns.commands.prof = function(rest)
    if rest == "blizz" then
        local db = ns.db.modules.Professions
        db.enabled = db.enabled == false
        ns:Print(db.enabled and "Professions: Meniscus window (reloading)." or "Professions: Blizzard's window (reloading).")
        ReloadUI()
    elseif win then
        if win:IsShown() then win:Hide() else open() end
    end
end

-- (0.1.744) Beast Training was said to open nothing, with the sound of a
-- window opening. What the game does for it is not in its interface source
-- (the old "craft" window's show function is called there but defined
-- nowhere), so the next cast writes down what happens in the two seconds
-- after it: MinimalUIDB.beastdiag. To be removed once it is understood.
local function beastWatch()
    local f = CreateFrame("Frame")
    local log, open
    local EV = { "CRAFT_SHOW", "CRAFT_CLOSE", "CRAFT_UPDATE", "TRADE_SKILL_SHOW", "TRADE_SKILL_CLOSE", "TRADE_SKILL_LIST_UPDATE",
                 "TRADE_SKILL_DATA_SOURCE_CHANGED", "PET_STABLE_SHOW", "TRAINER_SHOW", "PET_BAR_UPDATE", "ADDON_LOADED",
                 "UI_ERROR_MESSAGE", "PLAYER_INTERACTION_MANAGER_FRAME_SHOW" }
    for _, e in ipairs(EV) do pcall(f.RegisterEvent, f, e) end
    pcall(f.RegisterUnitEvent, f, "UNIT_SPELLCAST_SUCCEEDED", "player")
    f:SetScript("OnEvent", function(_, e, a, b, c)
        if e == "UNIT_SPELLCAST_SUCCEEDED" then
            local ok, n = pcall(C_Spell.GetSpellName, c)
            if not (ok and type(n) == "string" and not issecretvalue(n) and n:find("Beast Training", 1, true)) then return end
            log = { "cast " .. tostring(c) .. " at " .. date("%H:%M:%S") .. ", version " .. tostring(ns.version) }
            if MinimalUIDB then MinimalUIDB.beastdiag = log end
            open = true
            C_Timer.After(2, function()
                open = false
                local function say(s) log[#log + 1] = s end
                for _, g in ipairs({ "ShowCraftFrame", "CraftFrame_LoadUI", "GetNumCrafts", "GetCraftInfo", "GetCraftDisplaySkillLine",
                                     "CloseCraft", "DoCraft" }) do
                    say("global " .. g .. ": " .. type(_G[g]))
                end
                for _, g in ipairs({ "CraftFrame", "ProfessionsFrame", "TradeSkillFrame", "ClassTrainerFrame", "PetStableFrame" }) do
                    local fr = _G[g]
                    local okS, shown = pcall(function() return fr and fr:IsShown() end)
                    local okA, al = pcall(function() return fr and fr:GetAlpha() end)
                    say("frame " .. g .. ": " .. (fr and ("shown " .. tostring(okS and shown) .. ", alpha " .. tostring(okA and al)) or "none"))
                end
                say("ours shown: " .. tostring(win and win:IsShown() or false) .. ", tradeOpen " .. tostring(tradeOpen))
                for _, k in ipairs({ "IsNPCCrafting", "IsTradeSkillReady", "GetBaseProfessionInfo", "GetChildProfessionInfo" }) do
                    local fn = TU and TU[k]
                    if type(fn) == "function" then
                        local okC, r = pcall(fn)
                        if okC and type(r) == "table" then
                            r = "name " .. tostring(r.professionName) .. ", id " .. tostring(r.professionID) .. ", parent " .. tostring(r.parentProfessionName)
                        end
                        say("TradeSkillUI." .. k .. ": " .. tostring(r))
                    else
                        say("TradeSkillUI." .. k .. ": missing")
                    end
                end
                if type(_G.GetNumCrafts) == "function" then
                    local okN, nC = pcall(_G.GetNumCrafts)
                    say("GetNumCrafts(): " .. tostring(okN and nC))
                end
                local okK, kids = pcall(function() return { UIParent:GetChildren() } end)
                local nShown = 0
                for _, k in ipairs(okK and kids or {}) do
                    local okF, nm, w, h = pcall(function()
                        if k:IsForbidden() or not k:IsShown() then return nil end
                        return k:GetName(), k:GetWidth(), k:GetHeight()
                    end)
                    if okF and nm and type(w) == "number" and not issecretvalue(w) and w > 250 and h > 250 and w < 1200 and nShown < 25 then
                        nShown = nShown + 1
                        say("showing: " .. nm .. " " .. math.floor(w) .. "x" .. math.floor(h))
                    end
                end
            end)
        elseif open and log and #log < 60 then
            log[#log + 1] = "event " .. e .. " " .. tostring(type(a) == "string" and not issecretvalue(a) and a or type(a) == "number" and a or "")
                .. " " .. tostring(type(b) == "string" and not issecretvalue(b) and b or "")
        end
    end)
end

function P:OnInit(db)
    self.db = db
    pcall(beastWatch)
    db.collapsed = db.collapsed or {}
    db.skillUps = nil -- (the Skill-ups filter as it was kept before 0.1.867)
    db.haveMats = nil -- (Have materials, kept until 0.1.868)
    -- (an item of another character's gear arrived from the game: the marks may change)
    if ns.Alts and ns.Alts.Listen then ns.Alts.Listen(function() P:QueueRefresh() end) end
    -- (a pin counted down by a craft: the pill's words)
    if ns.Pins and ns.Pins.Listen then ns.Pins.Listen(function() P:QueueDetail() end) end
    if MinimalUIDB then MinimalUIDB.proftrace = nil end -- old debug trail
    if ns.WindowAway then ns.WindowAway("MinimalUIProfessions", AW.Away, AW.Back) end
    local ev = CreateFrame("Frame")
    pcall(ev.RegisterEvent, ev, "PLAYER_REGEN_ENABLED")
    for _, e in ipairs({ "TRADE_SKILL_SHOW", "TRADE_SKILL_CLOSE", "TRADE_SKILL_LIST_UPDATE",
                         "TRADE_SKILL_DATA_SOURCE_CHANGED", "NEW_RECIPE_LEARNED", "BAG_UPDATE_DELAYED",
                         "GET_ITEM_INFO_RECEIVED", "SKILL_LINES_CHANGED", "TRADE_SKILL_ITEM_CRAFTED_RESULT",
                         "ADDON_LOADED" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    for _, e in ipairs({ "UNIT_SPELLCAST_START", "UNIT_SPELLCAST_STOP", "UNIT_SPELLCAST_SUCCEEDED",
                         "UNIT_SPELLCAST_INTERRUPTED" }) do
        pcall(ev.RegisterUnitEvent, ev, e, "player")
    end
    ev:SetScript("OnEvent", function(_, e, arg)
        if e == "PLAYER_REGEN_ENABLED" then
            AW.Fought()
        elseif e == "ADDON_LOADED" then
            if arg == "Blizzard_Professions" or arg == "Blizzard_TradeSkillUI" then ghostAll() end
        elseif e == "TRADE_SKILL_SHOW" then
            -- Blizzard shows its frame on this event too; ghost it next frame.
            tradeOpen = true
            ns.profTradeOpen = true
            ns.profTradeShownAt = GetTime()
            AW.Shown()
            P:ResetData()
            -- K (ToggleProfessionsBook) makes Blizzard reopen the last
            -- profession. If this show came from a K press, it's that
            -- auto-reopen, not the player opening a profession: undo it.
            local kAt = ns.profBookKeyAt
            if kAt and GetTime() - kAt < 0.5 then
                ns.ProfSuppressTrade()
                return
            end
            C_Timer.After(0, function() if tradeOpen then open() end end)
        elseif e == "TRADE_SKILL_CLOSE" then
            tradeOpen = false
            ns.profTradeOpen = false
            ns.profTradeClosedAt = GetTime()
            AW.Closed()
            close()
            ghostAll() -- un-hide, in case Blizzard's book stays up
        elseif e == "GET_ITEM_INFO_RECEIVED" then
            if missingNames then P:QueueDetail() end
            if BD.waiting then
                BD.waiting = false
                P:QueueRefresh()
            end
        elseif e == "TRADE_SKILL_DATA_SOURCE_CHANGED" then
            P:ResetData()
            P:QueueRefresh(true)
        elseif e == "NEW_RECIPE_LEARNED" or e == "SKILL_LINES_CHANGED" then
            P:QueueRefresh(true)
        elseif e == "TRADE_SKILL_LIST_UPDATE" then
            P:QueueRefresh("maybe")
        elseif e == "BAG_UPDATE_DELAYED" or e == "TRADE_SKILL_ITEM_CRAFTED_RESULT" then
            P:QueueRefresh()
        else
            P:QueueDetail() -- spell cast start / stop
        end
    end)
end
