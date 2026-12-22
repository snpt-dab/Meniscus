local _, ns = ...
local CreateFrame = ns.CreateFrame or CreateFrame
local T = ns.Theme

-- Pins (0.1.1213, a prototype): recipes kept in sight while you gather.
--
-- Asked for: "a recipe-pin feature like FF14 has, where you can pin several
-- recipes and then go gather the materials without having to check the
-- panel over and over", shown as "another tab in the Quests wing".
--
-- A recipe is pinned from its card in the professions window, with how many
-- times you mean to make it. What it needs is already on file
-- (MinimalUIDB.recipes, written while the profession's window is open:
-- Extras.lua ns.RecordRecipe), so the list works with that window shut.
--
--   MinimalUIDB.pins[<Name-Realm>] = { { id = recipe, n = times }, ... }
--   (in the order pinned)
--
--   PN.Pin(id, n) / PN.Step(id, by) / PN.Unpin(id) / PN.Clear()
--   PN.Plan()   every pin with its materials: how many are needed, how many
--               you carry, how many lie in your bank or with your others.
--               What you carry is shared out in the order pinned: twenty
--               ore held for the first recipe is not counted again for the
--               second.
--   PN.Build(P, tabH)   the tab's list in the console's wing (Tracker.lua)
--   PN.Face(pill, id, linked)   the pill on the recipe's card (Professions.lua)
--   PN.TipLine(tip, item)       a material's tooltip: how many more are needed
--
-- NOT done in this prototype: a material that is itself crafted (bars from
-- ore) is shown as the need, not broken down; nothing is said about where a
-- material is found or bought.
-- A craft counts its pin down. Two signs are taken, whichever comes, once
-- per craft: your cast succeeding with the recipe's number (on the game's
-- own professions a recipe's number is its spell's: that it is so on THIS
-- game is NOT KNOWN), and the game's word that an item was crafted
-- (TRADE_SKILL_ITEM_CRAFTED_RESULT, its data's itemID) being what a pinned
-- recipe makes. MinimalUIDB.pinlog counts which sign it was.
local PN = ns:NewModule("Pins", { enabled = true })
ns.Pins = PN

local function secret(v) return issecretvalue and issecretvalue(v) end
local function num(v) return type(v) == "number" and not secret(v) end
local function str(v) return type(v) == "string" and not secret(v) and v ~= "" end
local function call(fn, ...)
    if type(fn) ~= "function" then return nil end
    local ok, a, b, c, d, e = pcall(fn, ...)
    if ok then return a, b, c, d, e end
    return nil
end

PN.MAX = 99          -- the most times one recipe is pinned for
PN.BIG = 5           -- a step with Shift held
local listeners = {}
function PN.Listen(fn) listeners[#listeners + 1] = fn end

function PN.Tally(what)
    local db = MinimalUIDB
    if not db then return end
    db.pinlog = type(db.pinlog) == "table" and db.pinlog or {}
    db.pinlog[what] = (db.pinlog[what] or 0) + 1
end

-- ── What is pinned ────────────────────────────────────────────────────────
function PN.Key() return ns.CharKey and ns:CharKey() or "?" end
function PN.Book(create)
    local db = MinimalUIDB
    if not db then return nil end
    if type(db.pins) ~= "table" then
        if not create then return nil end
        db.pins = {}
    end
    local key = PN.Key()
    local book = db.pins[key]
    if type(book) ~= "table" then
        if not create then return nil end
        book = {}
        db.pins[key] = book
    end
    return book
end
function PN.Find(id)
    local book = PN.Book(false)
    if not book or not num(id) then return nil end
    for i, e in ipairs(book) do
        if type(e) == "table" and e.id == id then return i, e end
    end
    return nil
end
-- Is anything pinned? (the wing's "auto" then shows the pins out of a fight)
function PN.Any()
    local book = PN.Book(false)
    return book ~= nil and #book > 0
end
function PN.Count(id)
    local _, e = PN.Find(id)
    return e and num(e.n) and e.n or 0
end
function PN.Dirty() PN.cache = nil end
function PN.Changed()
    PN.Dirty()
    PN.stale = true
    for _, fn in ipairs(listeners) do pcall(fn) end
    PN.Queue()
end
-- n times; nothing or less than one: unpinned.
function PN.Pin(id, n)
    if not num(id) then return 0 end
    n = num(n) and math.floor(n) or 1
    if n > PN.MAX then n = PN.MAX end
    local i, e = PN.Find(id)
    if n < 1 then
        if i then table.remove(PN.Book(false), i) end
        PN.Changed()
        return 0
    end
    if e then
        e.n = n
    else
        local book = PN.Book(true)
        if not book then return 0 end
        book[#book + 1] = { id = id, n = n }
    end
    PN.Changed()
    return n
end
function PN.Step(id, by) return PN.Pin(id, PN.Count(id) + (num(by) and by or 1)) end
function PN.Unpin(id) return PN.Pin(id, 0) end
function PN.Clear()
    local book = PN.Book(false)
    if book then wipe(book) end
    PN.Changed()
end

-- ── What a recipe needs, and what there is ────────────────────────────────
-- The recipe as on file: { n = name, r = { [item] = how many }, o = what it
-- makes, p = profession }; nil where it was never written down.
function PN.Recipe(id)
    local db = MinimalUIDB
    local mine = db and type(db.recipes) == "table" and db.recipes[PN.Key()]
    local rec = type(mine) == "table" and mine[id] or nil
    return type(rec) == "table" and rec or nil
end
-- In your bags now (the game's own count; else as last written down).
function PN.Carried(item)
    local n = C_Item and call(C_Item.GetItemCount, item)
    if num(n) then return n end
    local db = MinimalUIDB
    local inv = db and type(db.inv) == "table" and db.inv[PN.Key()]
    n = type(inv) == "table" and type(inv.bags) == "table" and inv.bags[item] or 0
    return num(n) and n or 0
end
-- In your bank, as of your last visit.
function PN.Banked(item)
    local db = MinimalUIDB
    local inv = db and type(db.inv) == "table" and db.inv[PN.Key()]
    local n = type(inv) == "table" and type(inv.bank) == "table" and inv.bank[item] or 0
    return num(n) and n or 0
end
-- With your other characters of this realm, bags and bank, as last seen.
function PN.Others(item)
    local db = MinimalUIDB
    if not (db and type(db.inv) == "table") then return 0 end
    local me = PN.Key()
    local realm = me:match("^[^%-]+%-(.+)$")
    if not realm then return 0 end
    local tail, total = "-" .. realm, 0
    for key, inv in pairs(db.inv) do
        if key ~= me and type(key) == "string" and type(inv) == "table" and key:sub(-#tail) == tail then
            for _, part in ipairs({ "bags", "bank" }) do
                local n = type(inv[part]) == "table" and inv[part][item] or nil
                if num(n) then total = total + n end
            end
        end
    end
    return total
end
function PN.ItemName(item)
    local name = C_Item and call(C_Item.GetItemInfo, item)
    if str(name) then return name end
    if C_Item and C_Item.RequestLoadItemDataByID then pcall(C_Item.RequestLoadItemDataByID, item) end
    PN.waiting = true
    return nil
end

-- Every pin with its materials. `count` answers how many of an item you
-- carry (PN.Carried unless given: a test's own).
--   { id, n, name, known (the recipe is on file), ready (all in hand),
--     mats = { { item, need, have, short, bank, others } } }
-- have: what of your bags goes to THIS pin, never more than it needs; the
-- pins are served in the order pinned. Materials still short come first.
-- What is still short comes first, in a pin's materials and in the total.
local function shortFirst(a, b)
    if (a.short > 0) ~= (b.short > 0) then return a.short > 0 end
    return a.item < b.item
end
-- Asked for often (a tooltip asks at every drawing): the answer is kept
-- for PN.KEEP seconds, and until something changes (PN.Dirty).
PN.KEEP = 1
function PN.Plan(count)
    local own = count == nil
    if own and PN.cache and GetTime() - PN.cacheAt < PN.KEEP then return PN.cache end
    count = count or PN.Carried
    local out, pool = {}, {}
    for _, e in ipairs(PN.Book(false) or {}) do
        if type(e) == "table" and num(e.id) and num(e.n) and e.n >= 1 then
            local rec = PN.Recipe(e.id)
            local pin = { id = e.id, n = e.n, name = rec and str(rec.n) and rec.n or nil, known = rec ~= nil, ready = rec ~= nil, mats = {} }
            for item, per in pairs(rec and type(rec.r) == "table" and rec.r or {}) do
                if num(item) and num(per) and per > 0 then
                    if pool[item] == nil then
                        local c = count(item)
                        pool[item] = num(c) and c > 0 and c or 0
                    end
                    local need = per * e.n
                    local have = math.min(need, pool[item])
                    pool[item] = pool[item] - have
                    local m = { item = item, need = need, have = have, short = need - have }
                    if m.short > 0 then
                        pin.ready = false
                        m.bank, m.others = PN.Banked(item), PN.Others(item)
                    end
                    pin.mats[#pin.mats + 1] = m
                end
            end
            table.sort(pin.mats, shortFirst)
            out[#out + 1] = pin
        end
    end
    if own then PN.cache, PN.cacheAt = out, GetTime() end
    return out
end
-- (0.1.1216) The player: "also need a "total" materials for all pinned items
-- so i can see how many of a thing to get to satisfy all pinned crafts".
-- Every material of every pin added up: { item, need, have, short, bank,
-- others }, what is short first. The list shows it on top from two pins on
-- (with one pin it would say that pin's own lines twice).
function PN.Totals(plan)
    local out, by = {}, {}
    for _, pin in ipairs(plan or PN.Plan()) do
        for _, m in ipairs(pin.mats) do
            local t = by[m.item]
            if not t then
                t = { item = m.item, need = 0, have = 0, short = 0 }
                by[m.item] = t
                out[#out + 1] = t
            end
            t.need, t.have, t.short = t.need + m.need, t.have + m.have, t.short + m.short
            if m.short > 0 then t.bank, t.others = m.bank, m.others end
        end
    end
    table.sort(out, shortFirst)
    return out
end
PN.TOTAL_FROM = 2 -- pins before the total is shown
-- How many more of an item the pins need beyond what you carry, and for how
-- many recipes.
function PN.Short(item, count)
    local short, recipes = 0, 0
    for _, pin in ipairs(PN.Plan(count)) do
        for _, m in ipairs(pin.mats) do
            if m.item == item and m.short > 0 then short, recipes = short + m.short, recipes + 1 end
        end
    end
    return short, recipes
end

-- ── A material's tooltip ──────────────────────────────────────────────────
function PN.TipLine(tip, item)
    if not (PN.db and PN.db.enabled ~= false) or not num(item) then return false end
    local book = PN.Book(false)
    if not book or #book == 0 then return false end
    local short, recipes = PN.Short(item)
    if short <= 0 then return false end
    tip:AddDoubleLine("Pinned", short .. " more", 0.6, 0.6, 0.65, 1.00, 0.78, 0.35)
    return true
end

-- ── The pill on a recipe's card, and the count's chevrons ────────────────
-- (0.1.1219) Seen on the first version, where a click on the pill pinned
-- once more and a right click once less: "i would rather have some chevrons
-- or something for up/down to change the quantity". So the pill only pins
-- and unpins ("Pin" / "Unpin"), and the count is a stepper: a chevron down,
-- the number, a chevron up (Shift: five at a step; down from one unpins).
-- The same stepper stands on every pinned recipe's line in the list.
function PN.FaceWords(n) return n > 0 and "Unpin" or "Pin" end
function PN.Face(b, id, linked, st)
    if not b then return end
    local on = num(id) and not linked and PN.db and PN.db.enabled ~= false
    b:SetShown(on and true or false)
    local n = on and PN.Count(id) or 0
    if st then
        st:SetShown(n > 0)
        if n > 0 then PN.StepperSet(st, id) end
    end
    if not on then return end
    b.pinID = id
    b:SetLabel(PN.FaceWords(n))
    b:Repaint()
end
function PN.Toggle(id)
    if not num(id) then return 0 end
    if PN.Count(id) > 0 then
        PN.Tally("unpinned by the pill")
        return PN.Unpin(id)
    end
    PN.Tally("pinned by the pill")
    return PN.Pin(id, 1)
end
function PN.Bump(id, by, shift)
    if not num(id) then return 0 end
    by = (by < 0 and -1 or 1) * (shift and PN.BIG or 1)
    PN.Tally(by > 0 and "a chevron: more" or "a chevron: less")
    return PN.Step(id, by)
end
PN.CHEV_UP, PN.CHEV_DOWN = "Interface/AddOns/Meniscus/Media/micro_chev_up.tga", "Interface/AddOns/Meniscus/Media/micro_chev_down.tga"
PN.STEP_NUM = 20 -- room for the number between the chevrons
-- d: a chevron's button; icon: its picture; font: the number's size.
function PN.Stepper(parent, d, icon, font)
    local st = CreateFrame("Frame", nil, parent)
    st:SetSize(d * 2 + PN.STEP_NUM, d)
    local dim, lit = T.textDim, T.text
    local function chevron(tex, by)
        local a = CreateFrame("Button", nil, st)
        a:SetSize(d, d)
        a.tex = a:CreateTexture(nil, "OVERLAY")
        a.tex:SetTexture(tex)
        a.tex:SetSize(icon, icon)
        a.tex:SetPoint("CENTER")
        a.tex:SetVertexColor(dim[1], dim[2], dim[3], 1)
        a:SetScript("OnEnter", function(self) self.tex:SetVertexColor(lit[1], lit[2], lit[3], 1) end)
        a:SetScript("OnLeave", function(self) self.tex:SetVertexColor(dim[1], dim[2], dim[3], 1) end)
        a:SetScript("OnClick", function()
            if st.pinID then PN.Bump(st.pinID, by, IsShiftKeyDown and IsShiftKeyDown()) end
        end)
        return a
    end
    st.down = chevron(PN.CHEV_DOWN, -1)
    st.down:SetPoint("LEFT", st, "LEFT", 0, 0)
    st.up = chevron(PN.CHEV_UP, 1)
    st.up:SetPoint("RIGHT", st, "RIGHT", 0, 0)
    st.num = st:CreateFontString(nil, "OVERLAY")
    ns:SetFont(st.num, font, "", true)
    st.num:SetPoint("CENTER")
    st.num:SetTextColor(lit[1], lit[2], lit[3])
    return st
end
function PN.StepperSet(st, id)
    st.pinID = id
    st.num:SetText(PN.Count(id))
end

-- ── A pinned recipe's name clicked: the recipe itself ────────────────────
-- (0.1.1219) "have a click on the recipe name open the actual recipe in the
-- profession book so that it's easy to access and craft what's pinned".
-- The game's own tracker of recipes does it with C_TradeSkillUI.OpenRecipe
-- (Blizzard_ObjectiveTracker/Blizzard_ProfessionsRecipeTracker.lua); our
-- professions window is told which recipe is wanted and picks it when its
-- list comes (Professions.lua P.Want). NOT KNOWN: that the game takes that
-- call from an addon. So a second on, with no profession's window up, it is
-- said in chat; and the wish stands for half a minute, so the profession
-- opened by hand in that time still lands on the recipe. Never in a fight
-- (a window may not be shown from addon code there). MinimalUIDB.pinlog.
PN.OPEN_LOOK = 1
function PN.Open(id)
    if not num(id) then return false end
    local PR = ns.modules and ns.modules.Professions
    if PR and PR.Has and PR.Has(id) then
        PN.Tally("a name clicked: its profession was open, the recipe picked")
        PR.Want(id)
        return true
    end
    if InCombatLockdown and InCombatLockdown() then
        PN.Tally("a name clicked in a fight: nothing done")
        ns:Print("Pins: not in a fight.")
        return false
    end
    local open = C_TradeSkillUI and C_TradeSkillUI.OpenRecipe
    if type(open) ~= "function" then
        PN.Tally("a name clicked: this game has no call to open a recipe")
        ns:Print("Pins: this game can't open a recipe from here.")
        return false
    end
    if PR and PR.Want then PR.Want(id) end
    local ok, err = pcall(open, id)
    if not ok then
        PN.Tally("a name clicked: the game's call raised")
        if MinimalUIDB then MinimalUIDB.pinfail = "open: " .. tostring(err):sub(1, 200) end
        ns:Print("Pins: the game would not open it. Open the profession and it will be picked.")
        return false
    end
    PN.Tally("a name clicked: the game was asked to open the recipe")
    C_Timer.After(PN.OPEN_LOOK, function()
        if ns.profTradeOpen then
            PN.Tally("a name clicked: a profession's window was up a second later")
        else
            PN.Tally("a name clicked: NO profession's window a second later")
            ns:Print("Pins: the game did not open it. Open the profession and it will be picked.")
        end
    end)
    return true
end

-- ── The tab's list in the console's wing ──────────────────────────────────
-- (0.1.1218) The player: "let's color the sections or put a checkmark or
-- something (including the Totals section) to show that you have everything
-- you need". Green is "in hand" throughout (the objectives' own green for a
-- finished quest): a material's count, a recipe's name with a check before
-- it once all its materials are held, and the TOTAL heading with a check
-- once everything for every pin is. Amber stays "still short".
local AMBER, DIM, GREEN = { 1.00, 0.78, 0.35 }, { 0.45, 0.45, 0.50 }, { 0.42, 0.92, 0.50 }
PN.GREEN, PN.CHECK, PN.CHECK_D = GREEN, "Interface/AddOns/Meniscus/Media/micro_check.tga", 10
-- Is every line of a total in hand? (nothing to get: not "done")
function PN.AllIn(totals)
    if not totals or #totals == 0 then return false end
    for _, m in ipairs(totals) do if m.short > 0 then return false end end
    return true
end
local function hex(c) return string.format("%02x%02x%02x", c[1] * 255 + 0.5, c[2] * 255 + 0.5, c[3] * 255 + 0.5) end
PN.ROW_GAP, PN.INDENT = 2, 12
PN.BAR_W, PN.BAR_IN, PN.BAR_MIN, PN.BAR_ROOM = 4, 3, 18, 9 -- the scroll bar: width, inset, least thumb, room kept for it
PN.STEP_D, PN.STEP_ICON = 14, 10 -- a line's chevrons
-- A recipe's line, and a material's, in words (colours written in).
function PN.RecipeWords(pin)
    return pin.name or (pin.known and "Recipe" or "A recipe not on file")
end
function PN.MatWords(m, name, icon)
    local pic = icon and ("|T" .. tostring(icon) .. ":12:12:0:0:64:64:5:59:5:59|t ") or ""
    name = name or "..."
    if m.short <= 0 then
        return pic .. "|cff" .. hex(GREEN) .. m.have .. "/" .. m.need .. "|r  |cff" .. hex(DIM) .. name .. "|r"
    end
    local s = pic .. "|cff" .. hex(AMBER) .. m.have .. "/" .. m.need .. "|r  " .. name
    local more = {}
    if (m.bank or 0) > 0 then more[#more + 1] = "bank " .. m.bank end
    if (m.others or 0) > 0 then more[#more + 1] = "alts " .. m.others end
    if #more > 0 then s = s .. "  |cff" .. hex(DIM) .. table.concat(more, "  ") .. "|r" end
    return s
end

function PN.Build(P, tabH)
    if P.pinHolder then return P.pinHolder end
    local holder = CreateFrame("Frame", nil, P)
    holder:SetPoint("TOPLEFT", P, "TOPLEFT", 0, -tabH - 2)
    holder:SetPoint("BOTTOMRIGHT", P, "BOTTOMRIGHT", 0, 0)
    holder:SetClipsChildren(true)
    holder:EnableMouse(true)
    holder:EnableMouseWheel(true)
    holder:Hide()
    local content = CreateFrame("Frame", nil, holder)
    content:SetPoint("TOPLEFT")
    content:SetSize(10, 10)
    local V = { holder = holder, content = content, rows = {}, used = 0, offset = 0, total = 0 }
    PN.view = V
    -- (0.1.1219) "it needs an obvious scroll bar": a track down the list's
    -- right edge and a light thumb on it, there whenever the list is longer
    -- than its room; the thumb can be dragged, and a press on the track
    -- brings it there. The lines end short of it.
    local bar = CreateFrame("Frame", nil, holder)
    bar:SetWidth(PN.BAR_W)
    bar:SetPoint("TOPRIGHT", holder, "TOPRIGHT", -1, -PN.BAR_IN)
    bar:SetPoint("BOTTOMRIGHT", holder, "BOTTOMRIGHT", -1, PN.BAR_IN)
    bar:SetFrameLevel(holder:GetFrameLevel() + 6)
    bar:EnableMouse(true)
    bar.track = bar:CreateTexture(nil, "BACKGROUND")
    bar.track:SetAllPoints()
    bar.track:SetColorTexture(1, 1, 1, 0.07)
    bar.thumb = bar:CreateTexture(nil, "ARTWORK")
    bar.thumb:SetColorTexture(0.62, 0.64, 0.70, 1)
    bar.thumb:SetWidth(PN.BAR_W)
    bar:Hide()
    V.bar = bar
    local function place()
        local view = holder:GetHeight()
        local max = math.max(0, V.total - view)
        if V.offset > max then V.offset = max end
        if V.offset < 0 then V.offset = 0 end
        content:ClearAllPoints()
        content:SetPoint("TOPLEFT", holder, "TOPLEFT", 0, V.offset)
        if max > 0.5 then
            local room = math.max(1, view - PN.BAR_IN * 2)
            local th = math.max(PN.BAR_MIN, math.min(room, room * view / V.total))
            bar.thumbH, bar.room = th, room
            bar.thumb:SetHeight(th)
            bar.thumb:ClearAllPoints()
            bar.thumb:SetPoint("TOPRIGHT", bar, "TOPRIGHT", 0, -(room - th) * (V.offset / max))
            bar:Show()
        else
            bar:Hide()
        end
    end
    V.place = place
    -- The list moved so that the thumb's middle is `down` under the track's top.
    function V.ThumbTo(down)
        local max = math.max(0, V.total - holder:GetHeight())
        local free = (bar.room or 0) - (bar.thumbH or 0)
        if max <= 0 or free <= 0 then return end
        local f = (down - (bar.thumbH or 0) / 2) / free
        if f < 0 then f = 0 elseif f > 1 then f = 1 end
        V.offset = f * max
        place()
    end
    local function follow()
        local top, scale = bar:GetTop(), bar:GetEffectiveScale()
        local _, cy = GetCursorPosition()
        if not (top and scale and cy and scale > 0) then return end
        V.ThumbTo(top - cy / scale)
    end
    bar:SetScript("OnMouseDown", function(self)
        self.thumb:SetColorTexture(0.86, 0.89, 0.94, 1)
        self:SetScript("OnUpdate", follow)
        follow()
    end)
    bar:SetScript("OnMouseUp", function(self)
        self.thumb:SetColorTexture(0.62, 0.64, 0.70, 1)
        self:SetScript("OnUpdate", nil)
    end)
    bar:SetScript("OnHide", function(self)
        self.thumb:SetColorTexture(0.62, 0.64, 0.70, 1)
        self:SetScript("OnUpdate", nil)
    end)
    -- (0.1.1219) "a divider/hr between the Total section and the line items"
    V.rule = content:CreateTexture(nil, "ARTWORK")
    V.rule:SetColorTexture(T.border[1], T.border[2], T.border[3], 1)
    V.rule:SetHeight(1)
    V.rule:Hide()
    holder:SetScript("OnMouseWheel", function(_, d) V.offset = V.offset - d * 34; place() end)
    holder:SetScript("OnShow", function() if PN.stale ~= false then PN.Fill() end end)

    -- A row: a line of words that can be pointed at and clicked.
    local function take()
        V.used = V.used + 1
        local b = V.rows[V.used]
        if not b then
            b = CreateFrame("Button", nil, content)
            b:RegisterForClicks("LeftButtonUp", "RightButtonUp")
            b.fs = b:CreateFontString(nil, "OVERLAY")
            b.fs:SetJustifyH("LEFT")
            b.fs:SetJustifyV("TOP")
            b.fs:SetWordWrap(true)
            b.fs:SetShadowOffset(1, -1)
            b.fs:SetShadowColor(0, 0, 0, 0.8)
            b.fs:SetPoint("TOPLEFT")
            b.dot = b:CreateTexture(nil, "OVERLAY")
            b.dot:SetTexture(PN.CHECK)
            b.dot:SetSize(PN.CHECK_D, PN.CHECK_D)
            b.dot:SetPoint("TOPLEFT", b, "TOPLEFT", -PN.CHECK_D - 3, -1)
            b.dot:SetVertexColor(GREEN[1], GREEN[2], GREEN[3], 1)
            b:SetScript("OnClick", function(self, button)
                if self.pinID and button == "LeftButton" then PN.Open(self.pinID) end
            end)
            b:SetScript("OnEnter", function(self)
                if self.pinID or self.item then self.fs:SetAlpha(0.75) end
                if self.item then
                    GameTooltip:SetOwner(self, "ANCHOR_LEFT")
                    if not pcall(GameTooltip.SetItemByID, GameTooltip, self.item) then GameTooltip:Hide() end
                end
            end)
            b:SetScript("OnLeave", function(self) self.fs:SetAlpha(1); GameTooltip:Hide() end)
            V.rows[V.used] = b
        end
        b.pinID, b.item, b.title, b.total = nil, nil, nil, nil
        b.dot:Hide()
        if b.step then b.step:Hide() end
        b:Show()
        return b
    end

    function V.fill()
        -- (0.1.1220) Seen with a picture, pins made one after another: three
        -- sets of chevrons left standing under the one recipe still pinned.
        -- A line's chevrons were a child of the LIST, not of the line, and
        -- were put away only when their line was used again: a list grown
        -- shorter left the unused lines' chevrons up. They are the line's
        -- own child now, and every line's are put away before the drawing.
        for i = 1, #V.rows do
            local r = V.rows[i]
            r:Hide()
            if r.step then r.step:Hide() end
        end
        V.used = 0
        PN.waiting = false
        local width = math.max(60, holder:GetWidth() - 10 - PN.BAR_ROOM)
        content:SetWidth(width + 10)
        V.rule:Hide()
        local yy = 4
        -- room: kept clear at the line's right end (a recipe's chevrons)
        local function put(b, size, bold, words, indent, gap, room)
            room = room or 0
            ns:SetFont(b.fs, size, "", bold)
            b.fs:SetWidth(width - indent - room)
            b.fs:SetText(words)
            local h = b.fs:GetStringHeight() or 12
            if not num(h) or h < 8 then h = 12 end
            b:ClearAllPoints()
            b:SetPoint("TOPLEFT", content, "TOPLEFT", 5 + indent, -yy)
            b:SetSize(width - indent - room, h)
            yy = yy + h + gap
        end
        local stepW = PN.STEP_D * 2 + PN.STEP_NUM
        local plan = PN.Plan()
        if #plan == 0 then
            local b = take()
            b.fs:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
            put(b, 11, false, "No recipes pinned.", 0, 4)
        end
        -- Everything the pins need together, on top.
        local totals = #plan >= PN.TOTAL_FROM and PN.Totals(plan) or nil
        if totals and #totals > 0 then
            local h = take()
            h.total = true
            local all = PN.AllIn(totals)
            local c = all and GREEN or T.textDim
            h.fs:SetTextColor(c[1], c[2], c[3])
            h.dot:SetShown(all)
            put(h, 9, true, "TOTAL", all and PN.CHECK_D + 3 or 0, 3)
            for _, m in ipairs(totals) do
                local r = take()
                r.item, r.total = m.item, true
                r.fs:SetTextColor(T.text[1], T.text[2], T.text[3])
                put(r, 11, false, PN.MatWords(m, PN.ItemName(m.item), C_Item and call(C_Item.GetItemIconByID, m.item)), 0, PN.ROW_GAP)
            end
            yy = yy + 4
            V.rule:ClearAllPoints()
            V.rule:SetPoint("TOPLEFT", content, "TOPLEFT", 5, -yy)
            V.rule:SetWidth(width)
            V.rule:Show()
            yy = yy + 1 + 8
        end
        for i, pin in ipairs(plan) do
            if i > 1 then yy = yy + 6 end
            local b = take()
            b.pinID, b.title = pin.id, pin.name
            local c = pin.ready and GREEN or T.text
            b.fs:SetTextColor(c[1], c[2], c[3])
            b.dot:SetShown(pin.ready)
            local top = yy
            put(b, 11, true, PN.RecipeWords(pin), pin.ready and PN.CHECK_D + 3 or 0, 3, stepW + 4)
            -- how many times: a chevron down, the number, a chevron up
            if not b.step then
                b.step = PN.Stepper(b, PN.STEP_D, PN.STEP_ICON, 11)
                b.step:SetFrameLevel(content:GetFrameLevel() + 3)
            end
            b.step:ClearAllPoints()
            b.step:SetPoint("TOPRIGHT", content, "TOPLEFT", 5 + width, -top + 1)
            PN.StepperSet(b.step, pin.id)
            b.step:Show()
            for _, m in ipairs(pin.mats) do
                local r = take()
                r.item = m.item
                r.fs:SetTextColor(T.text[1], T.text[2], T.text[3])
                put(r, 11, false, PN.MatWords(m, PN.ItemName(m.item), C_Item and call(C_Item.GetItemIconByID, m.item)), PN.INDENT, PN.ROW_GAP)
            end
        end
        V.total = yy + 6
        content:SetHeight(V.total)
        place()
    end
    P.pinHolder = holder
    return holder
end

-- Filled when it is in sight; otherwise the next time it is.
function PN.Fill()
    local V = PN.view
    if not V then return end
    PN.Dirty()
    if not V.holder:IsShown() then PN.stale = true return end
    PN.stale = false
    local ok, err = pcall(ns.Timed, "pins", V.fill)
    if not ok and MinimalUIDB then MinimalUIDB.pinfail = tostring(err):sub(1, 200) end
end
function PN.Queue()
    if PN.queued then return end
    PN.queued = true
    C_Timer.After(0.2, function()
        PN.queued = false
        PN.Fill()
    end)
end

-- ── Wiring ────────────────────────────────────────────────────────────────
PN.SAME = 0.4 -- two signs of one craft come within this many seconds
local madeAt = {}
local function countDown(id, sign)
    local now = GetTime()
    local was = madeAt[id]
    if was and was.sign ~= sign and now - was.at < PN.SAME then
        PN.Tally("a craft said twice (cast and item): counted once")
        return false
    end
    madeAt[id] = madeAt[id] or {}
    madeAt[id].at, madeAt[id].sign = now, sign
    PN.Tally("a pinned recipe was made, by " .. sign .. ": counted down")
    PN.Step(id, -1)
    return true
end
-- Your cast succeeded: a pinned recipe's own number?
function PN.Made(spell)
    if not num(spell) then return false end
    local _, e = PN.Find(spell)
    if not e then return false end
    return countDown(spell, "the cast")
end
-- An item was crafted: what a pinned recipe makes? (the first such pin)
function PN.MadeItem(item)
    if not num(item) or item == 0 then return false end
    for _, e in ipairs(PN.Book(false) or {}) do
        local rec = type(e) == "table" and PN.Recipe(e.id)
        if rec and rec.o == item then return countDown(e.id, "the item") end
    end
    return false
end

function PN:OnInit(db)
    self.db = db
    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "BAG_UPDATE_DELAYED", "GET_ITEM_INFO_RECEIVED", "BANKFRAME_CLOSED", "PLAYER_ENTERING_WORLD",
                         "TRADE_SKILL_ITEM_CRAFTED_RESULT", "TRADE_SKILL_LIST_UPDATE" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    pcall(ev.RegisterUnitEvent, ev, "UNIT_SPELLCAST_SUCCEEDED", "player")
    ev:SetScript("OnEvent", function(_, e, a, _, spell)
        if e == "UNIT_SPELLCAST_SUCCEEDED" then
            pcall(PN.Made, spell)
        elseif e == "TRADE_SKILL_ITEM_CRAFTED_RESULT" then
            pcall(PN.MadeItem, type(a) == "table" and a.itemID or nil)
        elseif e == "GET_ITEM_INFO_RECEIVED" then
            if PN.waiting then PN.Queue() end
        else
            PN.Dirty()
            local book = PN.Book(false)
            if book and #book > 0 then PN.Queue() end
        end
    end)
end

-- /men pins: what is pinned, in chat; /men pins clear.
ns.commands.pins = function(rest)
    if rest == "clear" then
        PN.Clear()
        ns:Print("Pins: cleared.")
        return
    end
    local plan = PN.Plan()
    if #plan == 0 then ns:Print("Pins: no recipes pinned. Pin one from its card in the professions window.") return end
    for _, pin in ipairs(plan) do
        local parts = {}
        for _, m in ipairs(pin.mats) do
            parts[#parts + 1] = m.have .. "/" .. m.need .. " " .. (PN.ItemName(m.item) or ("item " .. m.item))
        end
        ns:Print("Pins: " .. (pin.name or ("recipe " .. pin.id)) .. " x" .. pin.n .. (pin.ready and " (ready)" or "") .. ": " .. table.concat(parts, ", "))
    end
    if #plan >= PN.TOTAL_FROM then
        local parts = {}
        for _, m in ipairs(PN.Totals(plan)) do
            parts[#parts + 1] = m.have .. "/" .. m.need .. " " .. (PN.ItemName(m.item) or ("item " .. m.item))
        end
        if #parts > 0 then ns:Print("Pins: total: " .. table.concat(parts, ", ")) end
    end
end
