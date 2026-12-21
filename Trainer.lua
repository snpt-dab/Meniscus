local _, ns = ...
local CreateFrame = ns.CreateFrame
local T = ns.Theme

-- Trainer: Meniscus's trainer window (shared header with the trainer's 3D
-- head; "N to learn" chip; Train all and Show / Hide unavailable pills). Spells as
-- cards: icon, name and rank, cost (red when you can't afford it), and a
-- level chip for ones you can't learn yet. Click a card to learn it.
-- Blizzard's trainer frame stays open but invisible.

local TR = ns:NewModule("Trainer", { enabled = true, showUnavailable = true })

local MEDIA = "Interface/AddOns/Meniscus/Media/"
local W = 460
local ROW_H = 44
local ROWS = 9
local HEAD_H = 26                 -- a heading's share of the list (a row's is ROW_H)
local AREA = ROWS * ROW_H         -- the list's height
local FRAMES = ROWS + 6           -- row frames: headings are slim, so more than ROWS can be in view
local LIST_TOP = (ns.SHELL_H or 92) + 14
local FOOT_H = 50
local H = LIST_TOP + ROWS * ROW_H + 18 + FOOT_H
local FILL = { 0.06, 0.06, 0.07, 0.98 }
local CARD = { 0.10, 0.10, 0.115, 1 }
local PILL_OFF = { 0.15, 0.15, 0.17, 1 }
local PILL_HOVER = { 0.21, 0.21, 0.24, 1 }
local PILL_ON = { 0.86, 0.86, 0.89, 1 }
local TEXT_DARK = { 0.08, 0.08, 0.09, 1 }
local GREEN = { 0.45, 0.85, 0.50, 1 }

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
    if not num(c) or c <= 0 then return "" end
    local g, s, cp = math.floor(c / 10000), math.floor(c / 100) % 100, c % 100
    local parts = {}
    local col = red and "|cfff26b66" or "|cffeeeef2"
    if g > 0 then table.insert(parts, col .. g .. "|r|TInterface/AddOns/Meniscus/Media/circle.tga:9:9:2:0:32:32:0:32:0:32:230:194:90|t") end
    if s > 0 then table.insert(parts, col .. s .. "|r|TInterface/AddOns/Meniscus/Media/circle.tga:9:9:2:0:32:32:0:32:0:32:184:188:198|t") end
    if cp > 0 then table.insert(parts, col .. cp .. "|r|TInterface/AddOns/Meniscus/Media/circle.tga:9:9:2:0:32:32:0:32:0:32:201:138:82|t") end
    return table.concat(parts, " ")
end

-- ── Ranks ─────────────────────────────────────────────────────────────────
-- Forever's GetTrainerServiceInfo has no rank, so read the service's spell
-- from a hidden tooltip (SetTrainerService + GetSpell) and take its rank
-- from the spell's subtext ("Rank 2"), or from the tooltip's rank text.
local scan
local function serviceSpell(i)
    if not scan then
        scan = CreateFrame("GameTooltip", "MinimalUITrainerScan", UIParent, "GameTooltipTemplate")
    end
    scan:SetOwner(UIParent, "ANCHOR_NONE")
    scan:ClearLines()
    if not pcall(scan.SetTrainerService, scan, i) then return end
    local _, id = call(scan.GetSpell, scan)
    local rank = id and call(C_Spell and C_Spell.GetSpellSubtext, id)
    if not (type(rank) == "string" and rank:find("%d")) then
        rank = nil
        for _, side in ipairs({ "Right", "Left" }) do
            for l = 1, math.min(scan:NumLines(), 3) do
                local fs = _G["MinimalUITrainerScan" .. "Text" .. side .. l]
                local t = fs and fs:GetText()
                if type(t) == "string" and not secret(t) and t:match("^%a+ %d+$") then rank = t end
            end
        end
    end
    scan:Hide()
    return id, rank
end

local function rankNum(r) return type(r) == "string" and tonumber(r:match("(%d+)")) end

-- What you already know, by spell name: the highest rank and its spell.
local known
local function knownSpells()
    if known then return known end
    known = {}
    local SB = C_SpellBook
    local bank = Enum and Enum.SpellBookSpellBank and Enum.SpellBookSpellBank.Player or 0
    local lines = call(SB and SB.GetNumSpellBookSkillLines) or 0
    for l = 1, (num(lines) and lines or 0) do
        local info = call(SB.GetSpellBookSkillLineInfo, l)
        if type(info) == "table" then
            local first = (info.itemIndexOffset or 0) + 1
            for slot = first, first + (info.numSpellBookItems or 0) - 1 do
                local s = call(SB.GetSpellBookItemInfo, slot, bank)
                if type(s) == "table" and type(s.name) == "string" then
                    local id = s.spellID or s.actionID
                    local sub = s.subName
                    if not (type(sub) == "string" and sub:find("%d")) and id then
                        sub = call(C_Spell and C_Spell.GetSpellSubtext, id)
                    end
                    local n = rankNum(sub) or 0
                    local k = known[s.name]
                    if not k or n > k.n then known[s.name] = { n = n, id = id, rank = sub } end
                end
            end
        end
    end
    return known
end

-- ── What changes from the rank you have ───────────────────────────────────
-- Old against new rank text, like an item's stat comparison: the new text
-- with a green "(+15)" after each changed number (the number itself keeps
-- the line's colour), and the old text with its changed numbers in red.
-- (0.1.1138) Reported with a picture of Mark of the Wild, Rank 2 against
-- Rank 1: "i'm not seeing the value differential ... like i see for attack
-- abilities". READ: the two texts were compared only when they were the
-- same but for their numbers; a rank that ADDS something ("and all
-- attributes by 3") or says its length another way ("1 hour" for "30 min")
-- has other words and got nothing at all. Now such a pair is compared WORD
-- BY WORD (`RK.Other`): words in the same order are lined up, a number
-- between words that line up gets its "(+15)", words only the new rank has
-- are green, words only the old rank has are red. A number whose very next
-- word was swapped for another ("30 min" / "1 hour") is not subtracted: it
-- is another measure. Texts with under half their words in common are not
-- marked; the old rank's text is shown as it is. A rank whose text the game
-- has not loaded yet is asked for and looked at again (`RK.Later`).
-- WHICH of these Mark of the Wild was is NOT KNOWN (its Rank 1 text was not
-- on file): MinimalUIDB.rankcmp counts how each comparison went, and
-- MinimalUIDB.rankwords keeps the two texts of up to eight spells whose
-- wording differed.
local RK = {}
TR.Rank = RK
RK.NUM = "%d+%.?%d*"
RK.GREEN, RK.RED, RK.END = "|cff5fd38a", "|cffe06060", "|r"
RK.ALIKE = 0.5   -- words in common, of the shorter text, for a marking
RK.TRIES, RK.WAIT = 4, 0.3
local function rkPlain(v) return type(v) == "string" and not (issecretvalue and issecretvalue(v)) end
-- The same text with the numbers blanked: two ranks line up when these match.
function RK.Shape(s) return (s:gsub(RK.NUM, "#")) end
-- A number as written, less a full stop that only ends the sentence.
function RK.Cut(s)
    if s:sub(-1) == "." then return s:sub(1, -2), "." end
    return s, ""
end
function RK.Delta(v, was)
    local d = v - was
    return (d == math.floor(d)) and string.format("%+d", d) or string.format("%+.1f", d)
end
-- Two texts (or two words) of one shape. Nil when nothing changed.
function RK.Same(old, new)
    local olds, news = {}, {}
    for n in old:gmatch(RK.NUM) do olds[#olds + 1] = tonumber((RK.Cut(n))) end
    for n in new:gmatch(RK.NUM) do news[#news + 1] = tonumber((RK.Cut(n))) end
    local i, changed = 0, false
    local newOut = new:gsub(RK.NUM, function(s)
        i = i + 1
        local body, stop = RK.Cut(s)
        local v, was = tonumber(body), olds[i]
        if not (v and was) or v == was then return s end
        changed = true
        return body .. " " .. RK.GREEN .. "(" .. RK.Delta(v, was) .. ")" .. RK.END .. stop
    end)
    if not changed then return end
    i = 0
    local oldOut = old:gsub(RK.NUM, function(s)
        i = i + 1
        local body, stop = RK.Cut(s)
        if tonumber(body) == news[i] then return s end
        return RK.RED .. body .. RK.END .. stop
    end)
    return newOut, oldOut
end
-- A text as its words, each with the space before it and its shape.
function RK.Words(s)
    local out = {}
    for sp, w in s:gmatch("(%s*)(%S+)") do out[#out + 1] = { sp = sp, w = w, k = RK.Shape(w) } end
    return out
end
-- The longest run of words both have in the same order (by shape), the
-- earliest pairing of equals. to[j] = the old word the new word j lines up
-- with, from[i] the other way; and how many pairs.
function RK.Match(a, b)
    local n, m = #a, #b
    local L = {}
    for i = n + 1, 1, -1 do
        local row = {}
        L[i] = row
        for j = m + 1, 1, -1 do
            if i > n or j > m then row[j] = 0
            elseif a[i].k == b[j].k then row[j] = L[i + 1][j + 1] + 1
            else
                local x, y = L[i + 1][j], row[j + 1]
                row[j] = x >= y and x or y
            end
        end
    end
    local to, from, i, j = {}, {}, 1, 1
    while i <= n and j <= m do
        if a[i].k == b[j].k then to[j], from[i] = i, j; i, j = i + 1, j + 1
        elseif L[i + 1][j] >= L[i][j + 1] then i = i + 1
        else j = j + 1 end
    end
    return to, from, L[1] and L[1][1] or 0
end
-- Words written out, those marked `tint` in one coloured run each.
function RK.Join(words, say, tint)
    local out, open = {}, false
    for i = 1, #words do
        local t = words[i]
        local s = say[i]
        if s == true then
            out[#out + 1] = t.sp .. (open and "" or tint) .. t.w
            open = true
        else
            if open then out[#out + 1] = RK.END; open = false end
            out[#out + 1] = t.sp .. (s or t.w)
        end
    end
    if open then out[#out + 1] = RK.END end
    return table.concat(out)
end
-- Two texts of other wording. Returns the new text marked, the old text
-- marked; or nil and "apart" (too little in common), nil and "equal".
function RK.Other(old, new)
    local a, b = RK.Words(old), RK.Words(new)
    if #a == 0 or #b == 0 then return nil, "apart" end
    local to, from, pairs_ = RK.Match(a, b)
    if pairs_ < RK.ALIKE * math.min(#a, #b) then return nil, "apart" end
    local sayNew, sayOld, changed = {}, {}, false
    for j = 1, #b do
        local i = to[j]
        if not i then
            sayNew[j], changed = true, true
        elseif a[i].w ~= b[j].w then
            -- (the same place, another number. Not if the very next word was
            -- swapped for another: "30 min" / "1 hour" is another measure.)
            local swapped = a[i + 1] and b[j + 1] and not from[i + 1] and not to[j + 1]
            -- (And a word that differs only by a full stop is no change.)
            if swapped then
                sayNew[j], sayOld[i], changed = true, true, true
            else
                local n, o = RK.Same(a[i].w, b[j].w)
                if n then sayNew[j], sayOld[i], changed = n, o, true end
            end
        end
    end
    for i = 1, #a do
        if not from[i] then sayOld[i], changed = true, true end
    end
    if not changed then return nil, "equal" end
    return RK.Join(b, sayNew, RK.GREEN), RK.Join(a, sayOld, RK.RED)
end
-- The comparison: new text marked (or nil), old text (marked, or as it is),
-- and how it went, in the record's words.
RK.HOW = {
    wait = "no text yet for one of the two ranks: the game was asked for it",
    none = "no text for one of the two ranks",
    same = "the same wording: numbers compared",
    equal = "the two ranks read the same: nothing to mark",
    other = "other wording: compared word by word",
    apart = "other wording, too little in common: the old rank's text shown as it is",
}
function RK.Compare(old, new)
    if not (rkPlain(old) and rkPlain(new)) then return nil, nil, "none" end
    if old == "" or new == "" then return nil, nil, "wait" end
    if RK.Shape(old) == RK.Shape(new) then
        local n, o = RK.Same(old, new)
        if n then return n, o, "same" end
        return nil, nil, "equal"
    end
    local n, o = RK.Other(old, new)
    if n then return n, o, "other" end
    if o == "apart" then return nil, old, "apart" end
    return nil, nil, "equal"
end
function RK.Note(how, name, old, new)
    local db = MinimalUIDB
    if type(db) ~= "table" then return end
    local t = db.rankcmp
    if type(t) ~= "table" then t = {}; db.rankcmp = t end
    local what = RK.HOW[how] or tostring(how)
    t[what] = (t[what] or 0) + 1
    if (how == "other" or how == "apart") and rkPlain(name) then
        local w = db.rankwords
        if type(w) ~= "table" then w = {}; db.rankwords = w end
        local n = 0
        for _ in pairs(w) do n = n + 1 end
        if w[name] or n < 8 then w[name] = old .. " || " .. new end
    end
end
-- Written into a tooltip that already shows the new rank. `e` is the
-- trainer's line (`have` = the rank you know: n, id), `describe` the game's
-- call for a spell's text. Answers how it went (nil: nothing to compare).
function RK.Write(tip, e, describe)
    local have = e.have
    if e.rank and rkPlain(e.rank) then
        tip:AddLine(e.rank .. (have and have.n > 0 and ("  (you have Rank " .. have.n .. ")") or ""), 0.6, 0.6, 0.65)
    end
    if not (have and have.id and e.spellID and have.id ~= e.spellID and describe) then return nil end
    local okO, old = pcall(describe, have.id)
    local okN, new = pcall(describe, e.spellID)
    old, new = okO and old or nil, okN and new or nil
    local newOut, oldOut, how = RK.Compare(old, new)
    RK.Note(how, e.name, old, new)
    if newOut then
        -- The changes go into the tooltip's own (yellow) description line.
        local target, placed = RK.Shape(new), false
        local name = tip.GetName and tip:GetName()
        for l = 1, (name and tip:NumLines() or 0) do
            local fs = _G[name .. "TextLeft" .. l]
            local t = fs and fs:GetText()
            if rkPlain(t) and RK.Shape(t) == target then
                fs:SetText(newOut)
                placed = true
                break
            end
        end
        if not placed then tip:AddLine(newOut, 1, 0.82, 0, true) end
    end
    if oldOut then
        -- The rank you have follows below, what it loses in red.
        tip:AddLine(" ")
        tip:AddLine(have.n > 0 and ("Rank " .. have.n .. ":") or "What you know now:", 0.6, 0.6, 0.65)
        tip:AddLine(oldOut, 0.85, 0.85, 0.88, true)
    end
    return how
end
-- A text not loaded yet: ask the game for both ranks and look again while
-- the mouse is still on that row.
function RK.Later(row, e, again)
    row.rankTry = (row.rankTry or 0) + 1
    if row.rankTry > RK.TRIES then return false end
    local ask = C_Spell and C_Spell.RequestLoadSpellData
    if ask then
        pcall(ask, e.have.id)
        pcall(ask, e.spellID)
    end
    C_Timer.After(RK.WAIT, function()
        if row.entry ~= e then return end
        local ok, mine = pcall(GameTooltip.IsOwned, GameTooltip, row)
        if ok and mine then again(row) end
    end)
    return true
end
-- ── end of what changes from the rank you have

-- ── Data ──────────────────────────────────────────────────────────────────
-- A profession's own next level ("Expert Mining") is not one more recipe:
-- those are lifted out into a section of their own at the top of the list.
-- Known by its name: a level's word, then the profession the trainer's
-- other entries ask for.
local TIERS = { "Apprentice", "Journeyman", "Expert", "Artisan", "Master", "Grand Master", "Illustrious", "Zen Master" }
local function isTier(name, skills)
    if type(name) ~= "string" or secret(name) then return false end
    for i = 1, #TIERS do
        local t = TIERS[i]
        if name:sub(1, #t + 1) == t .. " " then
            local rest = name:sub(#t + 2)
            if skills[rest] or next(skills) == nil then return true end
            -- (0.1.769, seen at a cooking trainer: the level is named for
            -- the person, "Journeyman Cook", not the skill, "Cooking";
            -- likewise Fisherman, Blacksmith, Herbalist. One word that
            -- begins as the skill does counts. One word only, so a recipe
            -- like "Master Engineer's Goggles" does not.)
            if not rest:find("[%s']") and #rest >= 4 then
                for skill in pairs(skills) do
                    if skill:sub(1, 4):lower() == rest:sub(1, 4):lower() then return true end
                end
            end
        end
    end
    return false
end
local function sectioned(list)
    local skills = {}
    for _, e in ipairs(list) do
        if type(e.skillName) == "string" and not secret(e.skillName) then skills[e.skillName] = true end
    end
    local top, rest = {}, {}
    for _, e in ipairs(list) do
        if not e.header and isTier(e.name, skills) then top[#top + 1] = e else rest[#rest + 1] = e end
    end
    if #top == 0 then return list end
    local out = { { header = true, section = true, name = "Skill level" } }
    for _, e in ipairs(top) do out[#out + 1] = e end
    if #rest > 0 and not rest[1].header then
        out[#out + 1] = { header = true, section = true, name = next(skills) and "Recipes" or "Everything else" }
    end
    for _, e in ipairs(rest) do out[#out + 1] = e end
    return out
end
local function services()
    known = nil -- re-read the spellbook each refresh (you may just have learned something)
    local list, avail = {}, 0
    local n = call(_G.GetNumTrainerServices) or 0
    for i = 1, (num(n) and n or 0) do
        local name, rank, category, expanded = call(_G.GetTrainerServiceInfo, i)
        -- Two shapes exist: classic (name, rank, type, expanded) and modern
        -- (name, type, icon, levelReq). Detect by where the type word sits.
        local icon, levelReq
        local TYPES = { available = true, unavailable = true, used = true, header = true }
        if type(rank) == "string" and TYPES[rank] and not TYPES[category] then
            icon, levelReq = category, expanded
            category, rank, expanded = rank, nil, true
        end
        if name then
            if category == "header" then
                table.insert(list, { header = true, name = name, index = i, expanded = expanded })
            elseif category ~= "used" and (category == "available" or TR.db.showUnavailable) then
                if category == "available" then avail = avail + 1 end
                -- Profession trainers: the skill each recipe needs.
                local skillName, skillRank, skillMet = call(_G.GetTrainerServiceSkillReq, i)
                local spellID, scanRank = serviceSpell(i)
                if not (type(rank) == "string" and rank ~= "") then rank = scanRank end
                local have = knownSpells()[name]
                table.insert(list, { spellID = spellID, have = have, skillName = skillName, skillRank = skillRank, skillMet = (skillMet and skillMet ~= 0) or category == "available", name = name, rank = rank, index = i, available = category == "available",
                                     cost = call(_G.GetTrainerServiceCost, i),
                                     level = call(_G.GetTrainerServiceLevelReq, i) or levelReq,
                                     icon = call(_G.GetTrainerServiceIcon, i) or icon })
            end
        end
    end
    return sectioned(list), avail
end

-- Your own level in a skill, by its name (0.1.630: shown on the header at a
-- profession trainer, where every row says what it needs and nothing said
-- what you have). The skill list first, then the professions.
local PROF_EMBLEM = {
    ["Alchemy"] = "potion", ["Blacksmithing"] = "profession", ["Cooking"] = "food", ["Enchanting"] = "stat_spell",
    ["Engineering"] = "prof_gear", ["First Aid"] = "prof_aid", ["Fishing"] = "prof_hook", ["Herbalism"] = "prof_herb",
    ["Leatherworking"] = "prof_hide", ["Mining"] = "prof_pick", ["Skinning"] = "skin", ["Tailoring"] = "prof_needle",
}
local function mySkill(want)
    local S = C_SkillInfo
    local getNum = (S and S.GetNumSkillLines) or _G.GetNumSkillLines
    local getInfo = (S and S.GetSkillLineInfo) or _G.GetSkillLineInfo
    if getNum and getInfo then
        local n = call(getNum)
        for i = 1, (num(n) and n or 0) do
            local name, _, _, rank, _, _, max = call(getInfo, i)
            if type(name) == "table" then
                local t = name
                name, rank, max = t.skillName or t.name, t.skillRank or t.rank or t.currentRank, t.skillMaxRank or t.maxRank
            end
            if name == want and num(rank) then
                local SP = C_Spell
                local icon = SP and SP.GetSpellTexture and call(SP.GetSpellTexture, want)
                return rank, num(max) and max or nil, icon
            end
        end
    end
    if _G.GetProfessions and _G.GetProfessionInfo then
        local a, b, c, d, e, f = call(GetProfessions)
        for _, idx in ipairs({ a or false, b or false, c or false, d or false, e or false, f or false }) do
            if idx then
                local name, icon, rank, max = call(GetProfessionInfo, idx)
                if name == want and num(rank) then return rank, num(max) and max or nil, icon end
            end
        end
    end
end

-- ── Window ────────────────────────────────────────────────────────────────
local win, rows, offset, data = nil, {}, 0, {}
local closing = false
local trainingAll = false

local function makeRow(i)
    local r = CreateFrame("Button", nil, win)
    r:SetSize(W - 44, ROW_H - 6)
    r:SetPoint("TOPLEFT", win, "TOPLEFT", 18, -(LIST_TOP + (i - 1) * ROW_H))
    r.ring = ns.RoundedRect(r, -8, 0, 10, T.border[1], T.border[2], T.border[3], 1)
    r.fill = ns.RoundedRect(r, -7, 1, 9, unpack(CARD))
    local box = CreateFrame("Frame", nil, r)
    box:SetSize(30, 30)
    box:SetPoint("LEFT", 5, 0)
    ns.RoundedRect(box, -8, 0, 7, T.border[1], T.border[2], T.border[3], 1)
    local mask = box:CreateMaskTexture()
    mask:SetTexture(MEDIA .. "rounded.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
    mask:SetPoint("TOPLEFT", 2, -2); mask:SetPoint("BOTTOMRIGHT", -2, 2)
    r.icon = box:CreateTexture(nil, "ARTWORK")
    r.icon:SetAllPoints(mask)
    r.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    r.icon:AddMaskTexture(mask)
    r.box = box
    r.name = text(r, 12, true)
    r.name:SetPoint("TOPLEFT", box, "TOPRIGHT", 10, -2)
    r.name:SetJustifyH("LEFT")
    r.sub = text(r, 10, false, T.textDim)
    r.sub:SetPoint("BOTTOMLEFT", box, "BOTTOMRIGHT", 10, 2)
    r.cost = text(r, 11, true)
    r.cost:SetPoint("RIGHT", r, "RIGHT", -12, 0)
    r.chip = CreateFrame("Frame", nil, r)
    r.chip:SetSize(44, 16)
    r.chip:SetPoint("RIGHT", r.cost, "LEFT", -8, 0)
    ns.RoundedRect(r.chip, -6, 0, 8, 0.18, 0.18, 0.2, 1)
    r.chipText = text(r.chip, 10, true, T.textDim)
    r.chipText:SetPoint("CENTER")
    r.head = text(r, 10, true, T.textDim)
    r.head:SetPoint("LEFT", 4, -2)
    r.rule = r:CreateTexture(nil, "ARTWORK")
    r.rule:SetHeight(1)
    r.rule:SetColorTexture(T.border[1], T.border[2], T.border[3], 1)
    r.rule:SetPoint("LEFT", r.head, "RIGHT", 10, 0)
    r.rule:SetPoint("RIGHT", r, "RIGHT", -2, -2)
    r:SetScript("OnEnter", function(self)
        local e = self.entry
        if not e or e.header then return end
        self.ring(unpack(e.available and T.accent or T.border)); self.fill(0.13, 0.13, 0.15, 1)
        ns.TipAnchor(self)
        if not pcall(GameTooltip.SetTrainerService, GameTooltip, e.index) then GameTooltip:SetText(e.name) end
        -- Rank, and what changes from the rank you have.
        local how = RK.Write(GameTooltip, e, C_Spell and C_Spell.GetSpellDescription)
        if how == "wait" then RK.Later(self, e, self:GetScript("OnEnter")) else self.rankTry = nil end
        GameTooltip:Show()
    end)
    r:SetScript("OnLeave", function(self)
        local e = self.entry
        if e and not e.header then
            self.ring(T.border[1], T.border[2], T.border[3], 1); self.fill(unpack(CARD))
        end
        self.rankTry = nil
        GameTooltip:Hide()
    end)
    r:SetScript("OnClick", function(self)
        local e = self.entry
        if not e then return end
        if e.header then
            if not e.section then call(e.expanded and _G.CollapseTrainerSkillLine or _G.ExpandTrainerSkillLine, e.index) end
            return
        end
        if e.available then call(_G.BuyTrainerService, e.index) end
    end)
    return r
end

local function fillRow(r, e)
    r.entry = e
    if not e then r:Hide(); return end
    r:Show()
    if e.header then
        r:SetHeight(HEAD_H - 6)
        r.ring(0, 0, 0, 0); r.fill(0, 0, 0, 0)
        r.box:Hide(); r.name:Hide(); r.sub:Hide(); r.cost:Hide(); r.chip:Hide()
        r.head:SetText(e.name); r.head:Show(); r.rule:Show()
        return
    end
    r:SetHeight(ROW_H - 6)
    r.head:Hide(); r.rule:Hide()
    r.box:Show(); r.name:Show(); r.sub:Show(); r.cost:Show()
    r.ring(T.border[1], T.border[2], T.border[3], 1); r.fill(unpack(CARD))
    r.icon:SetTexture(e.icon)
    r.icon:SetDesaturated(not e.available)
    r.name:SetText(e.name)
    r.name:SetTextColor(unpack(e.available and T.text or T.textDim))
    local rank = (e.rank and not secret(e.rank) and e.rank ~= "") and e.rank or nil
    -- Say whether it's new or replaces a rank you have.
    if rank and e.have then
        rank = rank .. "  ·  upgrade" .. (e.have.n > 0 and (" from " .. e.have.n) or "")
    elseif rank and e.skillRank == nil and not e.have and e.spellID then
        rank = rank .. "  ·  new"
    end
    local needSkill = num(e.skillRank) and e.skillRank > 0
    if e.available then
        r.sub:SetText(rank and (rank .. "  ·  |cff5fd38aLearnable|r") or "|cff5fd38aLearnable|r")
    elseif needSkill and not e.skillMet then
        r.sub:SetText(string.format("Requires %s %d", type(e.skillName) == "string" and e.skillName or "skill", e.skillRank))
    else
        r.sub:SetText(rank or "")
    end
    r.icon:SetAlpha(e.available and 1 or 0.55)
    r.box:SetAlpha(e.available and 1 or 0.7)
    local myMoney = GetMoney()
    r.cost:SetText(money(e.cost, num(e.cost) and num(myMoney) and e.cost > myMoney))
    -- Chip: the skill a recipe needs (green when you have it), else the
    -- level a spell needs.
    if needSkill then
        r.chipText:SetText("Skill " .. e.skillRank)
        r.chipText:SetTextColor(unpack(e.skillMet and GREEN or { 0.95, 0.45, 0.42, 1 }))
        r.chip:SetWidth(r.chipText:GetStringWidth() + 16)
        r.chip:Show()
    elseif not e.available and num(e.level) and e.level > 0 then
        r.chipText:SetText("Lv " .. e.level)
        r.chipText:SetTextColor(unpack(T.textDim))
        r.chip:SetWidth(r.chipText:GetStringWidth() + 16)
        r.chip:Show()
    else
        r.chip:Hide()
    end
    r.name:SetPoint("RIGHT", r.chip:IsShown() and r.chip or r.cost, "LEFT", -8, 0)
end

-- Headings take less room than rows, so the list is laid out from the top
-- by each entry's own height, and how far it can be scrolled is found by
-- walking up from the end until the window is full.
local function tall(e) return e.header and HEAD_H or ROW_H end
local function lastOffset()
    local sum, first = 0, #data + 1
    for i = #data, 1, -1 do
        sum = sum + tall(data[i])
        if sum > AREA + 0.5 then break end
        first = i
    end
    return math.max(0, first - 1)
end
local barDrag
local function scroll(delta, to)
    local maxOff = lastOffset()
    offset = math.max(0, math.min(to or (offset - delta * 2), maxOff))
    local y, idx, shown = 0, offset, 0
    for _, r in ipairs(rows) do
        local e = data[idx + 1]
        if e and y + tall(e) <= AREA + 0.5 then
            idx = idx + 1
            shown = shown + 1
            r:SetPoint("TOPLEFT", win, "TOPLEFT", 18, -(LIST_TOP + y))
            fillRow(r, e)
            y = y + tall(e)
        else
            idx = #data -- (nothing after the first that does not fit)
            fillRow(r, nil)
        end
    end
    -- The scroll bar: there only when there is more than fits.
    local track = win.track
    if maxOff > 0 then
        local th = math.max(28, AREA * shown / #data)
        win.thumb:SetHeight(th)
        win.thumb:SetPoint("TOP", track, "TOP", 0, -(AREA - 6 - th) * (offset / maxOff))
        track.maxOff, track.th = maxOff, th
        track:Show()
    else
        track:Hide()
    end
    if barDrag then return end
    -- The rows have new contents under a mouse that hasn't moved (you just
    -- learned the one it was on, or turned the wheel): show the tooltip of
    -- what is under it now, or none.
    for _, r in ipairs(rows) do
        if r:IsShown() and r:IsMouseOver() then
            local enter = r:GetScript("OnEnter")
            if enter then pcall(enter, r) end
            return
        end
    end
    for _, r in ipairs(rows) do
        if GameTooltip:IsOwned(r) then GameTooltip:Hide() end
    end
end

-- THE GAME'S FILTERS UNDER OUR WINDOW (0.1.910). Reported with a picture:
-- "this 'Show Unavailable' button doesn't seem to do anything. i had to
-- disable the addon, turn on 'Available' in the filters, and then turn
-- Meniscus back on to see any of my abilities". READ: our window lists what
-- GetTrainerServiceInfo gives, and the game gives only the kinds its own
-- three filters let through ("available", "unavailable", "used":
-- Get / SetTrainerServiceTypeFilter; its own window has a menu for them,
-- ours hides that window). Our pill only chose among what came through. On
-- file: a hunter's Beast Training lists read "filters on/off/off" since
-- 2026-12-07 ("unavailable" on before). Our pet-list code has set these
-- filters in 0.1.872, 0.1.879 and 0.1.889 (the last left "unavailable" off
-- when the list changed under it; taken out in 0.1.890). Whether that is
-- what switched it off is NOT KNOWN; nor who switched "available" off for
-- the reporter, nor whether the game keeps the filters per character.
-- NOW, for an NPC's list (never the pet's, which is the game's own window):
-- as our window opens, and at every look while it is up, "available" and
-- "unavailable" are switched on if they read off, so our own pill is the
-- one switch there is ("used" is left: what you know is never listed). A
-- filter that will not stay on is tried NF.TRIES times an opening, no more
-- (every change makes the game announce the list again). As the window
-- goes, "unavailable" is put back as it was found, for the game's own
-- window (Beast Training); "available" is left on.
-- MinimalUIDB.trainfilter counts every outcome: READ IT FIRST.
local NF = { KEYS = { "available", "unavailable" }, WORD = { available = "can learn", unavailable = "can't yet" }, TRIES = 3 }
TR.NpcFilter = NF
function NF.Tally(what)
    local db = MinimalUIDB
    if not db then return end
    db.trainfilter = type(db.trainfilter) == "table" and db.trainfilter or {}
    db.trainfilter[what] = (db.trainfilter[what] or 0) + 1
end
-- true / false, or nil where the game does not say.
function NF.Read(k)
    if type(GetTrainerServiceTypeFilter) ~= "function" then return nil end
    local ok, on = pcall(GetTrainerServiceTypeFilter, k)
    if not ok or secret(on) then return nil end
    return on and true or false
end
-- Our window opens on an NPC's list: what the filters were is kept (once a
-- visit), then they are made sure of. Returns how many were switched.
function NF.Begin()
    if not NF.was then
        NF.was = {}
        for _, k in ipairs(NF.KEYS) do NF.was[k] = NF.Read(k) end
    end
    NF.tries = {}
    return NF.Ensure()
end
function NF.Ensure()
    if TR.pass or not NF.was or type(SetTrainerServiceTypeFilter) ~= "function" then return 0 end
    local set = 0
    NF.tries = NF.tries or {}
    for _, k in ipairs(NF.KEYS) do
        if NF.Read(k) == false then
            local n = (NF.tries[k] or 0) + 1
            NF.tries[k] = n
            if n <= NF.TRIES then
                pcall(SetTrainerServiceTypeFilter, k, true)
                set = set + 1
                NF.Tally(NF.WORD[k] .. (n == 1 and ": off in the game's filters, switched on" or ": off again, switched on again"))
            elseif n == NF.TRIES + 1 then
                NF.Tally(NF.WORD[k] .. ": would not stay on, left")
            end
        end
    end
    return set
end
-- Our window goes: "unavailable" as it was found.
function NF.End()
    local was = NF.was
    NF.was, NF.tries = nil, nil
    if not was or type(SetTrainerServiceTypeFilter) ~= "function" then return end
    if was.unavailable == false and NF.Read("unavailable") == true then
        pcall(SetTrainerServiceTypeFilter, "unavailable", false)
        NF.Tally(NF.Read("unavailable") == false and "closing: can't yet put back off, as it was found"
            or "closing: can't yet could not be put back off")
    end
end

function TR:Refresh()
    if not win or not win:IsShown() then return end
    -- (the game's filters let through what our own pill chooses among)
    local okF, set = pcall(NF.Ensure)
    if okF and num(set) and set > 0 and C_Timer and C_Timer.After then
        C_Timer.After(0.2, function() TR:Refresh() end)
    end
    local avail
    data, avail = services()
    scroll(0)
    win.empty:SetShown(#data == 0)
    local sh = win.shell
    sh:SetTitle(UnitExists("npc") and UnitName("npc") or (TRAINER or "Trainer"))
    local greet = call(_G.GetTrainerGreetingText)
    local zone = GetSubZoneText and GetSubZoneText()
    if not zone or zone == "" then zone = GetZoneText and GetZoneText() end
    sh:SetSubtitle(zone or "")
    win.money:SetText(money(GetMoney()))
    -- Your level in what is taught here (up to two skills), on the band:
    -- the skill's icon and the numbers, its name on hover (0.1.632).
    local seen, shown = {}, 0
    for _, e in ipairs(data) do
        local sn = e.skillName
        if type(sn) == "string" and sn ~= "" and not seen[sn] and shown < 2 then
            seen[sn] = true
            local rank, max, icon = mySkill(sn)
            if rank then
                shown = shown + 1
                local b = win.skills[shown]
                b.name, b.rank, b.max = sn, rank, max
                b.fs:SetText(max and (rank .. " / " .. max) or tostring(rank))
                b.icon:SetTexture(MEDIA .. "micro_" .. (PROF_EMBLEM[sn] or "profession") .. ".tga")
                -- (First aid: a little white case with a red cross on it, in
                -- the same ring as the rest. A bare white cross read as a
                -- "plus" button: 0.1.636.)
                if sn == "First Aid" then
                    b.icon:SetTexture(MEDIA .. "micro_prof_kit.tga")
                    b.icon:SetSize(16, 16)
                    b.over:SetTexture(MEDIA .. "micro_prof_aid.tga")
                    b.over:SetVertexColor(0.86, 0.18, 0.16)
                    b.over:Show()
                    b.rim:SetVertexColor(0.86, 0.86, 0.89, 1)
                else
                    b.icon:SetSize(13, 13)
                    b.over:Hide()
                    b.rim:SetVertexColor(0.42, 0.42, 0.47, 1)
                end
                b.fill:SetVertexColor(0.06, 0.06, 0.07, 1)
                b.icon:SetVertexColor(T.text[1], T.text[2], T.text[3])
                b:SetWidth(22 + 6 + b.fs:GetStringWidth())
                b:Show()
            end
        end
    end
    for i = shown + 1, #win.skills do win.skills[i]:Hide() end
    -- The count lives on the button; the chip shows the trainer's attitude.
    win.trainAll:SetLabel(avail > 0 and string.format("Train all (%d)", avail) or "Train all")
    win.trainAll:SetEnabled(avail > 0)
    -- (0.1.910: the pill names what a click will do, and is never lit:
    -- lit while it read "Show unavailable" it looked like a thing to press
    -- that had been pressed)
    local say = self.db.showUnavailable and "Hide unavailable" or "Show unavailable"
    if win.unavail.said ~= say then
        win.unavail.said = say
        win.unavail:SetLabel(say)
    end
    win.unavail.on = false
    win.unavail:Repaint()
    -- Train all: every one you can afford, asked for there and then, inside
    -- the click itself. (It used to learn one, wait for the list to come
    -- back, and learn the next from there: but buying is something the game
    -- only lets an addon do as part of a click, and every one after the
    -- first raised its "blocked from an action" box.) From the bottom of
    -- the list up, so one being learned can't shift those still to come.
    if trainingAll then
        trainingAll = false
        local left = GetMoney()
        if not num(left) then left = math.huge end
        for i = #data, 1, -1 do
            local e = data[i]
            if not e.header and e.available then
                local cost = num(e.cost) and e.cost or 0
                if cost <= left then
                    left = left - cost
                    call(_G.BuyTrainerService, e.index)
                end
            end
        end
    end
end

local function build()
    win = CreateFrame("Frame", "MinimalUITrainer", UIParent)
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
        TR.db.pos = { p, rp, x, y }
    end)
    local pos = TR.db.pos
    if pos then win:SetPoint(pos[1], UIParent, pos[2], pos[3], pos[4])
    else win:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 40, -140) end
    win:Hide()
    table.insert(UISpecialFrames, "MinimalUITrainer")
    ns.RoundedRect(win, -8, 0, 14, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(win, -7, 1, 13, unpack(FILL))

    win.shell = ns:CreateShell(win)
    win.shell:SetRing({ 0.45, 0.85, 0.50 })
    win.skills = {}
    for i = 1, 2 do
        local b = CreateFrame("Frame", nil, win)
        b:SetSize(80, 22)
        if i == 1 then b:SetPoint("TOPRIGHT", win, "TOPRIGHT", -20, -58)
        else b:SetPoint("RIGHT", win.skills[1], "LEFT", -14, 0) end
        -- (Our own emblem in a ring, as on the inspection panel: 0.1.633.)
        local box = CreateFrame("Frame", nil, b)
        box:SetSize(22, 22)
        box:SetPoint("LEFT")
        local rim = box:CreateTexture(nil, "ARTWORK", nil, 0)
        rim:SetTexture(MEDIA .. "circle.tga")
        rim:SetAllPoints()
        rim:SetVertexColor(0.42, 0.42, 0.47, 1)
        local fill = box:CreateTexture(nil, "ARTWORK", nil, 1)
        b.rim, b.fill = rim, fill
        fill:SetTexture(MEDIA .. "circle.tga")
        fill:SetPoint("TOPLEFT", 1.5, -1.5)
        fill:SetPoint("BOTTOMRIGHT", -1.5, 1.5)
        fill:SetVertexColor(0.06, 0.06, 0.07, 1)
        b.icon = box:CreateTexture(nil, "OVERLAY")
        b.icon:SetSize(13, 13)
        b.icon:SetPoint("CENTER")
        b.icon:SetVertexColor(T.text[1], T.text[2], T.text[3])
        b.over = box:CreateTexture(nil, "OVERLAY", nil, 1) -- (a second colour laid on the emblem)
        b.over:SetAllPoints(b.icon)
        b.over:Hide()
        b.fs = text(b, 12, true)
        b.fs:SetPoint("LEFT", box, "RIGHT", 6, 0)
        b:EnableMouse(true)
        b:SetScript("OnEnter", function(self)
            GameTooltip:SetOwner(self, "ANCHOR_NONE")
            ns.TipAnchor(self)
            GameTooltip:SetText(self.name or "", 1, 1, 1)
            GameTooltip:AddLine(self.max and string.format("Your skill: %d of %d", self.rank, self.max)
                or ("Your skill: " .. tostring(self.rank)), 0.7, 0.7, 0.75)
            GameTooltip:Show()
        end)
        b:SetScript("OnLeave", function() GameTooltip:Hide() end)
        if win.shell.Lift then win.shell:Lift(b) end
        box:SetFrameLevel(b:GetFrameLevel() + 1)
        b:Hide()
        win.skills[i] = b
    end
    -- Footer: what you have to spend on the left, the actions on the right
    -- (the header keeps to who the trainer is).
    local foot = ns:CreateFooter(win, FOOT_H)
    win.foot = foot
    local lbl = text(foot, 10, false, T.textDim)
    lbl:SetPoint("LEFT", foot, "LEFT", 20, 0)
    lbl:SetText("YOUR MONEY")
    win.money = text(foot, 12, true)
    win.money:SetPoint("LEFT", lbl, "RIGHT", 10, 0)
    win.trainAll = pill(foot, "Train all", function() trainingAll = true; TR:Refresh() end)
    win.trainAll:SetPoint("RIGHT", foot, "RIGHT", -14, 0)
    win.unavail = pill(foot, "Show unavailable", function(self)
        TR.db.showUnavailable = not TR.db.showUnavailable
        TR:Refresh()
    end)
    win.unavail:SetPoint("RIGHT", win.trainAll, "LEFT", -6, 0)

    for i = 1, FRAMES do rows[i] = makeRow(i) end
    -- The scroll bar, down the right of the list: a rail with a lighter
    -- thumb. Click or drag anywhere on the rail.
    local track = CreateFrame("Frame", nil, win)
    track:SetSize(12, AREA - 6)
    track:SetPoint("TOPRIGHT", win, "TOPRIGHT", -8, -LIST_TOP)
    track:EnableMouse(true)
    track:Hide()
    local rail = track:CreateTexture(nil, "BACKGROUND")
    rail:SetWidth(4)
    rail:SetPoint("TOP"); rail:SetPoint("BOTTOM")
    rail:SetColorTexture(0.13, 0.13, 0.15, 1)
    win.thumb = track:CreateTexture(nil, "ARTWORK")
    win.thumb:SetWidth(4)
    win.thumb:SetColorTexture(0.42, 0.42, 0.47, 1)
    win.thumb:SetPoint("TOP")
    local function follow(self)
        local _, cy = GetCursorPosition()
        local top = self:GetTop()
        if not (cy and top and self.maxOff) then return end
        cy = cy / self:GetEffectiveScale()
        local room = (AREA - 6) - self.th
        local frac = room > 0 and (top - cy - self.th / 2) / room or 0
        frac = math.max(0, math.min(1, frac))
        local to = math.floor(frac * self.maxOff + 0.5)
        if to ~= offset then scroll(0, to) end
    end
    track:SetScript("OnMouseDown", function(self)
        barDrag = true
        win.thumb:SetColorTexture(0.62, 0.62, 0.68, 1)
        follow(self)
        self:SetScript("OnUpdate", follow)
    end)
    local function drop(self)
        barDrag = nil
        win.thumb:SetColorTexture(0.42, 0.42, 0.47, 1)
        self:SetScript("OnUpdate", nil)
    end
    track:SetScript("OnMouseUp", drop)
    track:SetScript("OnHide", drop)
    win.track = track
    win:EnableMouseWheel(true)
    win:SetScript("OnMouseWheel", function(_, d) scroll(d) end)
    win.empty = text(win, 11, false, T.textDim)
    win.empty:SetPoint("TOP", win, "TOP", 0, -(LIST_TOP + 40))
    win.empty:SetText("Nothing to learn here right now.")

    win:SetScript("OnHide", function()
        trainingAll = false
        win.shell:ClearModel()
        pcall(TR.NpcFilter.End)
        if not closing then call(_G.CloseTrainer) end
    end)
end

-- TR.pass: this is not an NPC's list but one a spell of yours opened (a
-- hunter's Beast Training, out in the world): the game's own window is left
-- in charge. Teaching a pet from our window raised the game's "blocked from
-- an action" box: what the game's window does there is evidently more than
-- the plain "buy" an addon may make from a click.
-- (0.1.746, asked for) The game's window in our look, for as long as it is
-- the one in charge. Recolouring only: nothing of the game's is replaced
-- or moved, and teaching stays the game's own click. The rows are made
-- anew as the list scrolls, so they are gone over a few times a second
-- while the window shows.
local petRowWidths
local function petDressRow(b)
    if b.__muiPetRow then return end
    b.__muiPetRow = true
    -- (0.1.754, asked for: a row is picked as the button goes DOWN, not
    -- when it comes up, and marked at once and not at the next pass. The
    -- game's own click still does the picking; it is only heard earlier.
    -- Picking a row is not a guarded act; teaching is the Train button's.)
    if b.selectedTex and b.RegisterForClicks and b.HookScript then
        pcall(b.RegisterForClicks, b, "LeftButtonDown")
        pcall(b.HookScript, b, "OnClick", function()
            local f = _G.ClassTrainerFrame
            local sb = f and f.ScrollBox
            if sb and sb.ForEachFrame and petRowWidths then pcall(sb.ForEachFrame, sb, petRowWidths) end
        end)
    end
    local function grey(t, r, g, bl, a)
        if t and t.SetDesaturated then
            pcall(t.SetDesaturated, t, true)
            pcall(t.SetVertexColor, t, r, g, bl, a or 1)
        end
    end
    if b.GetNormalTexture then grey(b:GetNormalTexture(), 0.30, 0.30, 0.34) end
    if b.GetHighlightTexture then grey(b:GetHighlightTexture(), 0.55, 0.55, 0.60, 0.6) end
    grey(b.selectedTex, T.accent[1], T.accent[2], T.accent[3])
    for _, k in ipairs({ "LeftPiece", "RightPiece", "CenterPiece" }) do grey(b[k], 0.32, 0.32, 0.36) end
    for _, k in ipairs({ "name", "Label" }) do
        local fs = b[k]
        if fs and fs.SetTextColor then
            pcall(fs.SetTextColor, fs, T.text[1], T.text[2], T.text[3])
            pcall(fs.SetShadowColor, fs, 0, 0, 0, 0)
        end
    end
    for _, k in ipairs({ "subText", "nameSubText" }) do
        local fs = b[k]
        if fs and fs.SetTextColor then pcall(fs.SetTextColor, fs, T.textDim[1], T.textDim[2], T.textDim[3]) end
    end
    if b.icon and b.icon.SetTexCoord then pcall(b.icon.SetTexCoord, b.icon, 0.08, 0.92, 0.08, 0.92) end
end
-- Names cut short ("Great Stami...", seen in game 0.1.748-749). The game
-- gives each name a fixed width, measured when the row is filled. Read
-- from the record (petrowdiag, 0.1.750): the width asked for was right
-- every time, the words' own, and yet rows showed cut until clicked; so
-- the measure a row gives can be out of date when its typeface has just
-- been changed, and a fixed width from it cuts the words. No fixed width,
-- then: width 0 lets a line be as wide as its words (as the game's own
-- plain version of this window has it), the rank following on. Only a
-- name longer than the row's room is held to that room.
-- And the selected row (0.1.751, asked for): the game's own mark is a
-- gold glow that our recolouring leaves all but unseen. Ours: an accent
-- wash over the row and a bar down its left, shown while the game's mark
-- is.
-- THE PICKED ROW'S MARKS FOLLOW THE CARD (0.1.892). Seen with a picture:
-- "there's a fill issue on this, both the background for the card and the
-- left border fill". MEASURED on it: the wash was a plain rectangle two
-- units inside the row, so its square corners lay over the card's rounded
-- border and a dark line of the card's own fill showed above and below it;
-- the bar was a square strip three wide laid over the card's rounded left
-- edge, stopping five short of top and bottom. The card is the skin's
-- (Skins.lua, deepRow): a border of radius min(8, h / 2) and a fill one
-- unit inside it, one less round. Now the wash is that fill's very shape
-- (ns.RoundedRect, inset 1; its parts do not overlap, so it is one even
-- strength; on the row itself, ARTWORK -8, under picture and words, and
-- every part listed in __muiOwn so the skin's pass leaves it), and the bar
-- is a SPINE: the card's own outline in the accent colour seen through a
-- window SEL.SPINE wide at the row's left (a clipping frame; its textures
-- on a child of the clip, as clipping needs), so it follows the rounded
-- corners and tapers into them.
local SEL = { SPINE = 4, WASH = 0.20, ROUND = 8 }
TR.PetSel = SEL
function SEL.Radius(b)
    local h = b.GetHeight and b:GetHeight()
    if not num(h) or h <= 0 then return SEL.ROUND end
    return math.min(SEL.ROUND, h / 2)
end
function SEL.Make(b)
    local rad = SEL.Radius(b)
    local had = {}
    for _, r in ipairs({ b:GetRegions() }) do had[r] = true end
    ns.RoundedRect(b, -8, 1, math.max(rad - 1, 0.5), T.accent[1], T.accent[2], T.accent[3], SEL.WASH, "ARTWORK")
    local wash = {}
    b.__muiOwn = b.__muiOwn or {}
    for _, r in ipairs({ b:GetRegions() }) do
        if not had[r] then
            wash[#wash + 1] = r
            b.__muiOwn[r] = true -- (so the deep pass leaves them be)
        end
    end
    local clip = CreateFrame("Frame", nil, b)
    clip.__muiOurs = true
    clip:SetPoint("TOPLEFT", b, "TOPLEFT", 0, 0)
    clip:SetPoint("BOTTOMLEFT", b, "BOTTOMLEFT", 0, 0)
    clip:SetWidth(SEL.SPINE)
    clip:SetClipsChildren(true)
    local inner = CreateFrame("Frame", nil, clip)
    inner:SetPoint("TOPLEFT", b, "TOPLEFT", 0, 0)
    inner:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", 0, 0)
    ns.RoundedRect(inner, 0, 0, rad, T.accent[1], T.accent[2], T.accent[3], 1, "ARTWORK")
    clip.inner = inner
    return wash, clip
end
function SEL.Show(b, on)
    on = on and true or false
    if b.__muiSelOn == on then return end
    b.__muiSelOn = on
    for _, r in ipairs(b.__muiSel) do r:SetShown(on) end
    b.__muiSelBar:SetShown(on)
end
function petRowWidths(b)
    local name, sub = b.name, b.nameSubText
    -- (0.1.755, seen in game: the cost flashed yellow on the row picked
    -- and the row left. The game refills those two rows and colours the
    -- cost its dark yellow each time (red when you have too few points);
    -- the yellow is put right here, in the click itself and at every
    -- pass, and the red is left.)
    local cost = b.alternateCost
    if cost and cost.GetTextColor then
        local r, g = cost:GetTextColor()
        if type(g) == "number" and not (issecretvalue and issecretvalue(g)) and g > 0.5
            and math.abs(g - T.text[2]) > 0.02 then
            cost:SetTextColor(T.text[1], T.text[2], T.text[3])
        end
    end
    if name and name.SetWidth and b.GetWidth then
        local room = b:GetWidth() - 48 - 52
        local need = name.GetUnboundedStringWidth and name:GetUnboundedStringWidth()
        if type(room) == "number" and type(need) == "number" and room > 40 and need > room then
            name:SetWidth(room)
        else
            name:SetWidth(0)
        end
        if sub and sub.SetWidth then sub:SetWidth(0) end
    end
    local st = b.selectedTex
    if st and st.IsShown and b.CreateTexture then
        local on = st:IsShown() and true or false
        if on and not b.__muiSel and not b.__muiSelFail then
            local ok, wash, spine = pcall(SEL.Make, b)
            if ok and wash and spine then b.__muiSel, b.__muiSelBar = wash, spine else b.__muiSelFail = true end
        end
        if b.__muiSel then SEL.Show(b, on) end
    end
end
local function petDress(f)
    if not f.__muiPetOnce then
        f.__muiPetOnce = true
        -- (0.1.749, asked for: the name in the middle of the window. The
        -- game's title leaves room on the left for a portrait we no longer
        -- show, so it sat right of the middle, and high.)
        local tc = f.TitleContainer
        if tc and tc.ClearAllPoints then
            pcall(function()
                tc:ClearAllPoints()
                tc:SetPoint("TOPLEFT", f, "TOPLEFT", 34, -5)
                tc:SetPoint("TOPRIGHT", f, "TOPRIGHT", -34, -5)
            end)
        end
        for _, o in ipairs({ f.BG, _G.ClassTrainerFrameMoneyBg }) do
            if o and o.SetAlpha then pcall(o.SetAlpha, o, 0) end
        end
        local tp = f.trainingPoints and f.trainingPoints.text
        if tp and tp.SetTextColor then pcall(tp.SetTextColor, tp, T.textDim[1], T.textDim[2], T.textDim[3]) end
    end
    local sb = f.ScrollBox
    if sb and sb.ForEachFrame then
        pcall(sb.ForEachFrame, sb, petDressRow)
        pcall(sb.ForEachFrame, sb, petRowWidths)
    end
    if f.skillStepButton then pcall(petDressRow, f.skillStepButton) end
end
-- ── Training points to spend (0.1.757, asked for) ─────────────────────────
-- A reminder, like the talent one, that the pet has training points and
-- something to spend them on. What a pet can be taught is only known to
-- the game while the training window is open, so the list is written down
-- whenever it is (MinimalUIDB.petTrain, per character and pet name): each
-- skill not yet taught that costs points, its cost, the pet level it
-- needs, and whether anything but level stood in its way. Away from the
-- window the reminder is worked out from that list, the points the pet
-- has now and its level now. Skills that cost no points are left out (the
-- player's rule: a reminder to SPEND points, not to buy skills).
local function petBook(create)
    local db = MinimalUIDB
    if not db then return nil end
    if type(db.petTrain) ~= "table" then
        if not create then return nil end
        db.petTrain = {}
    end
    local key = ns:CharKey()
    if type(db.petTrain[key]) ~= "table" then
        if not create then return nil end
        db.petTrain[key] = {}
    end
    return db.petTrain[key]
end
local function petName()
    local ok, n = pcall(UnitName, "pet")
    if ok and type(n) == "string" and not secret(n) and n ~= "" then return n end
    return nil
end
local petListeners = {}
function ns.OnPetTrainList(fn) petListeners[#petListeners + 1] = fn end
-- WHAT IS WRITTEN DOWN, AND WHAT IS NOT (0.1.1052). Seen on a tester's
-- hunter: "the green mark shows up on login and shows a lot of abilities
-- she's already learned". READ, two faults that add up:
--   1. The first list of a login, got by ONE cast of Beast Training, calls
--      every skill one the pet can learn, the known ones too (on record,
--      0.1.889: "7 lines (7 can learn, 0 can't yet, 0 known)" where one was
--      to learn). The mark's own first click casts twice and gets a right
--      list (0.1.890); the spellbook or a bar casts once. That wrong list
--      was written down like any other.
--   2. A window that lists NOTHING was never written down (an empty list
--      is also a window still filling), and a pet with nothing left to
--      learn has an empty right list: so what fault 1 wrote stayed on file
--      for good, and the mark came up from it at every login.
-- Now: a list in which every line reads as one to learn, while it is the
-- first of a login, not got by the mark's two casts, and nothing has been
-- bought, is not written (FILE.Doubt; what is on file stays). And a window
-- that lists nothing for a second, with "can learn" shown, takes the
-- skills to learn off the list on file; those for a later level stay
-- unless the window would list them too ("can't yet" shown).
-- MinimalUIDB.petfile counts what was done, in words.
local FILE = { WAIT = 0.9, RUN = 1.6 }
TR.PetFile = FILE
function FILE.Note(what)
    if not MinimalUIDB then return end
    local t = MinimalUIDB.petfile
    if type(t) ~= "table" then t = {}; MinimalUIDB.petfile = t end
    t[what] = (t[what] or 0) + 1
end
function FILE.Filter(k)
    if type(GetTrainerServiceTypeFilter) ~= "function" then return nil end
    local ok, on = pcall(GetTrainerServiceTypeFilter, k)
    if not ok or secret(on) then return nil end
    return on and true or false
end
-- The time of the wrong list: the first list of a session that began with
-- a login (FILE.fresh, from the module's events), the mark not having cast
-- twice (ns.petTwiceAt, Extras.lua), nothing bought yet.
function FILE.Doubt()
    local pf = TR.PetFilter
    return FILE.fresh == true and (pf and pf.openings or 0) <= 1 and ns.petTwiceAt == nil and ns.petBoughtAt == nil
end
-- The mark of the wrong list (the rule of PF.Suspect below): several lines,
-- every one to learn.
function FILE.Suspect(n, avail) return num(n) and n > 1 and avail == n end
-- What is left of a list when the window lists nothing: the skills for a
-- later level, unless the window would be listing those too.
function FILE.Emptied(old, cantYetShown)
    local new = {}
    if not cantYetShown then
        for _, e in ipairs(old) do
            if type(e) == "table" and e.a ~= true then new[#new + 1] = e end
        end
    end
    return new
end
function FILE.Empty(pet)
    local now = GetTime()
    if not FILE.emptyLast or now - FILE.emptyLast > FILE.RUN then FILE.emptyFirst = now end
    FILE.emptyLast = now
    if now - FILE.emptyFirst < FILE.WAIT then return false end
    if FILE.Filter("available") ~= true then return false end
    local book = petBook(false)
    local old = book and book[pet]
    if type(old) ~= "table" or #old == 0 then return false end
    local new = FILE.Emptied(old, FILE.Filter("unavailable") == true)
    if #new == #old then return false end
    book[pet] = new
    FILE.Note("the window lists nothing: the skills to learn taken off the list on file")
    for _, fn in ipairs(petListeners) do pcall(fn) end
    return true
end
local function petCache()
    if not TR.pass then return end
    local pet = petName()
    local n = type(GetNumTrainerServices) == "function" and call(GetNumTrainerServices) or 0
    if not pet or not num(n) then return end
    if n == 0 then FILE.Empty(pet) return end
    local list, avail = {}, 0
    for i = 1, n do
        local okI, name, typ, _, req, sub = pcall(GetTrainerServiceInfo, i)
        local okC, cost = pcall(GetTrainerServiceCost, i)
        if okI and typ == "available" then avail = avail + 1 end
        if okI and okC and type(name) == "string" and not secret(name) and typ ~= "used" and typ ~= "header"
            and num(cost) and cost > 0 then
            local free = true -- nothing but the pet's level in the way
            if type(GetTrainerServiceNumAbilityReq) == "function" then
                local na = call(GetTrainerServiceNumAbilityReq, i)
                for k = 1, num(na) and na or 0 do
                    local okA, _, has = pcall(GetTrainerServiceAbilityReq, i, k)
                    if okA and not has then free = false end
                end
            end
            if type(GetTrainerServiceSkillReq) == "function" then
                local okS, skill, _, has = pcall(GetTrainerServiceSkillReq, i)
                if okS and skill and has == false then free = false end
            end
            list[#list + 1] = { n = name .. ((type(sub) == "string" and sub ~= "") and (" (" .. sub .. ")") or ""),
                                c = cost, l = num(req) and req or 0, free = free, a = typ == "available" }
        end
    end
    if FILE.Doubt() and FILE.Suspect(n, avail) then
        if not FILE.doubted then
            FILE.doubted = true
            FILE.Note("not written: the first list of a login, every line called one to learn")
        end
        return
    end
    local book = petBook(true)
    if not book then return end
    book[pet] = list
    for _, fn in ipairs(petListeners) do pcall(fn) end
end
-- points to spend now, and the skills on file that they would buy now.
-- nil when there is no pet, or its list has never been seen.
function ns.PetTrainable()
    local pet = petName()
    if not pet or not (C_PetInfo and C_PetInfo.GetPetTrainingPoints) then return nil end
    local okP, total, used = pcall(C_PetInfo.GetPetTrainingPoints)
    if not (okP and num(total) and num(used)) then return nil end
    local points = math.max(total - used, 0)
    local book = petBook(false)
    local list = book and book[pet]
    if type(list) ~= "table" then return points, nil end
    local lvl = call(UnitLevel, "pet")
    local out = {}
    for _, e in ipairs(list) do
        if type(e) == "table" and num(e.c) and e.c <= points then
            local ready = e.a or (e.free and num(lvl) and num(e.l) and e.l > 0 and lvl >= e.l)
            if ready then out[#out + 1] = e end
        end
    end
    return points, out
end

-- A SKILL BOUGHT LEAVES THE LIST ON FILE AT ONCE (0.1.905). Seen on
-- 0.1.904: "after learning the last available ability, it remained
-- flashing on screen for maybe 6 seconds then vanished finally". Read: the
-- list on file is written from the open window once a second, and NOT AT
-- ALL while that window lists nothing (petCache returns on an empty list,
-- since an empty list is also what a window still filling looks like). So
-- with the last skill bought the window was empty, the skill stayed on
-- file as one to buy, and the mark went only when something else changed.
-- What that was after six seconds is NOT KNOWN (the points read late, or
-- the window closed and opened): MinimalUIDB.petmark, written by the mark,
-- says how long after a purchase it went, with the points and the count.
-- The game buys with BuyTrainerService(index) (its Train button; read in
-- Blizzard_TrainerUI). After each such call in a pet's window the skill of
-- that index is taken off the list on file and the mark told, and told
-- again one and two and a half seconds on, for points that arrive late. A
-- purchase the game refused comes back with the next writing of the list.
local BOUGHT = { AGAIN = { 1, 2.5 } }
TR.PetBought = BOUGHT
function BOUGHT.Key(name, sub)
    if type(name) ~= "string" or secret(name) then return nil end
    return name .. ((type(sub) == "string" and not secret(sub) and sub ~= "") and (" (" .. sub .. ")") or "")
end
-- Takes the skill off the pet's list on file; how many lines went.
function BOUGHT.Drop(key)
    local pet = petName()
    local book = petBook(false)
    local list = pet and book and book[pet]
    if type(list) ~= "table" or not key then return 0 end
    local gone = 0
    for i = #list, 1, -1 do
        if type(list[i]) == "table" and list[i].n == key then
            table.remove(list, i)
            gone = gone + 1
        end
    end
    return gone
end
function BOUGHT.Tell()
    for _, fn in ipairs(petListeners) do pcall(fn) end
end
function BOUGHT.On(index)
    if not TR.pass then return end
    local okI, name, _, _, _, sub = pcall(GetTrainerServiceInfo, index)
    if not okI then return end
    ns.petBoughtAt = GetTime()
    BOUGHT.Drop(BOUGHT.Key(name, sub))
    BOUGHT.Tell()
    for _, s in ipairs(BOUGHT.AGAIN) do C_Timer.After(s, BOUGHT.Tell) end
end
if type(BuyTrainerService) == "function" then
    hooksecurefunc("BuyTrainerService", function(index) pcall(BOUGHT.On, index) end)
end

local function petTicker(f)
    if f.__muiPetTick then return end
    local t = CreateFrame("Frame", nil, f)
    f.__muiPetTick = t
    local acc = 1
    t:SetScript("OnUpdate", function(_, dt)
        if not TR.pass then return end
        -- (0.1.756, asked for: the Train button answers the mouse. Our
        -- buttons light up through hooks on entering and leaving, and the
        -- game's code for this window sets those two scripts afresh each
        -- time the list changes (read in its source), which drops the
        -- hooks. So the pointer is looked for here, each frame.)
        local tb = f.TrainButton or _G.ClassTrainerTrainButton
        if tb and tb.__muiPaint then
            local over = tb:IsEnabled() and tb:IsMouseOver() and true or false
            if over ~= tb.__muiPetOver then
                tb.__muiPetOver = over
                if over then tb.__muiPaint(T.accent[1], T.accent[2], T.accent[3], 0.85, 0.12) else tb.__muiRepaint() end
            end
        end
        acc = acc + dt
        if acc < 0.1 then return end
        acc = 0
        -- (0.1.890: the "Refresh list" pill's guarded button keeps to the pill)
        local ag = TR.PetFilter and TR.PetFilter.Again
        if ag and (ag.on or ag.up) then pcall(ag.Seat) end
        -- (the list on file, once a second while the window is up)
        f.__muiPetCacheN = (f.__muiPetCacheN or 0) + 1
        if f.__muiPetCacheN % 10 == 1 then pcall(petCache) end
        ns.Timed("pet training look", petDress, f)
    end)
end

-- (0.1.872, seen in game: "when i opened the training panel, they were all
-- shown as if no filter was applied ... i purchased one and then the
-- filters applied automatically and ... the already known ones vanished".
-- The three filters (available, not yet, known) are the game's own
-- settings, and its window lists by them; the first list of a visit comes
-- before they have been applied. So a moment after a pet's list opens each
-- filter is set to the other way and back to what it was: the game then
-- goes over its list as it does after a purchase. Nothing of the game's
-- frame is written to. Whether that does it is NOT known until seen:
-- MinimalUIDB.petfilter says what each filter read and how many lines the
-- list had before and after.)
-- (0.1.879, the second report, on 0.1.877: the first Beast Training of a
-- session "opens with all 'inclusive' filters turned on (available, not
-- available, already known). clicking it a second time keeps the window
-- open but then the filters are correct in that it only shows me what i can
-- learn. reloading ... only shows me the one ability i can currently
-- learn". So setting each filter the other way and back in ONE moment
-- (0.1.872) did not do it. READ in the game's files: nothing in its Lua sets
-- these filters on this game (the saved choices are loaded for the classic
-- game type only), and its own filter menu changes ONE filter a click, the
-- list coming again with TRAINER_UPDATE. WHY the first list of a session is
-- the odd one is NOT known: either the filters all begin switched on, or
-- the first list comes before they are applied. Both are met:
--   1. once a session, at the first pet list: "already known" is switched
--      off if it reads on (what the player calls correct; a choice made in
--      the game's menu afterwards stays for the session);
--   2. 0.4 s on the list is LOOKED AT: lines of a kind its filter leaves
--      out mean the list does not follow its filters, and that filter is
--      switched on, and a quarter second later off again, as two clicks in
--      the game's menu would; twice at most.
-- MinimalUIDB.petfilter is a list now, a line per opening (the last eight):
-- what the filters and the list read at opening, what was done, what they
-- read afterwards. READ IT FIRST.)
local PET_FILTERS = { "available", "unavailable", "used" }
local PET_WORD = { available = "can learn", unavailable = "can't yet", used = "known" }
local PF = { at = 0, openings = 0, usedSet = false, ROUNDS = 2, LOOK = 0.4, BACK = 0.25 }
TR.PetFilter = PF
function PF.Flags()
    local t = {}
    for _, k in ipairs(PET_FILTERS) do
        local on = call(GetTrainerServiceTypeFilter, k)
        if secret(on) then t[k] = "hidden" else t[k] = on and true or false end
    end
    return t
end
function PF.Lines()
    local n = call(GetNumTrainerServices)
    local c = { available = 0, unavailable = 0, used = 0, other = 0 }
    if type(n) ~= "number" or secret(n) then return nil, c end
    for i = 1, n do
        local ok, _, typ = pcall(GetTrainerServiceInfo, i)
        if ok and type(typ) == "string" and not secret(typ) and c[typ] then c[typ] = c[typ] + 1 else c.other = c.other + 1 end
    end
    return n, c
end
function PF.Words(flags, n, c)
    local bits = {}
    for _, k in ipairs(PET_FILTERS) do
        local f = flags[k]
        bits[#bits + 1] = PET_WORD[k] .. " " .. (f == "hidden" and "hidden" or (f and "shown" or "left out")) .. " (" .. tostring(c[k]) .. ")"
    end
    return table.concat(bits, ", ") .. "; " .. tostring(n) .. " lines"
end
-- The kinds the list holds although their filter leaves them out.
function PF.Odd(flags, c)
    local odd
    for _, k in ipairs(PET_FILTERS) do
        if flags[k] == false and (c[k] or 0) > 0 then odd = odd or {}; odd[#odd + 1] = k end
    end
    return odd
end
function PF.Say(line)
    if not MinimalUIDB then return end
    local t = MinimalUIDB.petfilter
    if type(t) ~= "table" then t = {}; MinimalUIDB.petfilter = t end
    t[#t + 1] = line
    while #t > 8 do table.remove(t, 1) end
end
-- (0.1.889, the third report, and the first one READ from the record. The
-- first opening of a login: "can learn shown (7), can't yet shown (0),
-- known left out (0); 7 lines", and the same half a second on; the second
-- opening: "can learn shown (1), can't yet left out (0)". So the filters
-- were never the fault: on the first list of a login THE GAME calls every
-- skill one the pet can learn, and nothing was "odd" for the code above to
-- act on. Also on record: "can't yet" went from shown to left out between
-- the two openings, set by nothing in the game's Lua or ours.
-- What makes the game put it right, short of casting the spell again, is
-- NOT known. So the first list of a session is WATCHED: read again at
-- PF.LOOKS seconds, with the count of list updates the game sent; and if
-- at the first look every line reads as one to learn (the mark of the
-- wrong list) a refresh is offered on the window (0.1.890, below; 0.1.889
-- switched "can't yet" off there instead, which never ran: it read off).
-- MinimalUIDB.petfirst keeps the last six watches in words: READ IT FIRST.)
PF.LOOKS = { 0.5, 1.5, 3, 6 }
PF.updates, PF.shows = 0, 0
-- (for the pet training mark, Extras.lua: has a pet's list been seen yet?)
function ns.PetListsSeen() return PF.openings end
function PF.Short()
    local fl = PF.Flags()
    local n, c = PF.Lines()
    local function w(v) return v == "hidden" and "hidden" or (v and "on" or "off") end
    return tostring(n) .. " lines (" .. c.available .. " can learn, " .. c.unavailable .. " can't yet, " .. c.used .. " known"
        .. (c.other > 0 and (", " .. c.other .. " other") or "") .. "), filters " .. w(fl.available) .. "/" .. w(fl.unavailable) .. "/" .. w(fl.used), n, c, fl
end
-- The mark of the wrong first list: several lines, every one to learn.
function PF.Suspect(n, c)
    return type(n) == "number" and n > 1 and c.available == n
end
-- (0.1.891: a watch writes its line as it goes, each look in the place of
-- the one before: the first watch of 0.1.890 was lost to a reload made
-- before its last look. `was` is what this watch wrote last.)
function PF.First(line, was)
    if not MinimalUIDB then return line end
    local t = MinimalUIDB.petfirst
    if type(t) ~= "table" then t = {}; MinimalUIDB.petfirst = t end
    local at
    if was ~= nil then
        for i = #t, 1, -1 do if t[i] == was then at = i; break end end
    end
    t[at or (#t + 1)] = line
    while #t > 6 do table.remove(t, 1) end
    return line
end
local function petListUp()
    local f = _G.ClassTrainerFrame
    return (TR.pass and f and f:IsShown()) and true or false
end
-- ── The first list of a login, asked for again (0.1.890) ──────────────────
-- READ from the record of 0.1.889 (a login, one click, ten seconds): "first
-- list: 7 lines (7 can learn, 0 can't yet, 0 known), filters on/off/off",
-- and the same at 0.5, 1.5, 3 and 6 s with no list update heard. "Can't
-- yet" read off at that login, so 0.1.889's switching of it never ran. No
-- more is tried with filters: 0.1.872 set all three the other way and back
-- on such a list and it stayed, and the game's source has no call that
-- asks for a trainer's list anew. What does right it: the spell cast again
-- (seen twice), or a skill bought. So, the player's choice of three: the
-- pet training mark's first click of a login casts twice (Extras.lua,
-- PT.Twice), and where the first list of a session still reads as the
-- wrong one half a second on, a pill "Refresh list" stands on the window,
-- left of its Filters: a click casts Beast Training once more. A cast
-- needs a guarded button: the pill is a plain one of the window's
-- (AG.face), the guarded one (AG.over, a child of the screen, as over the
-- marks) is laid on it out of a fight only and put away as a fight begins;
-- in a fight the pill is words only. Every line "to learn" is also what a
-- pet new to everything shows: the pill is then offered for nothing, and
-- goes at the click. MinimalUIDB.petagain counts what came of it.
local AG = { BUTTON = "MeniscusPetListAgain", LABEL = "Refresh list", X = 14, MID = 46, H = 20, on = false, up = false }
PF.Again = AG
function AG.Note(what)
    if not MinimalUIDB then return end
    local t = MinimalUIDB.petagain
    if type(t) ~= "table" then t = {}; MinimalUIDB.petagain = t end
    t[what] = (t[what] or 0) + 1
end
-- The spell's name as the pet training mark finds it; nothing where it is
-- not in your book.
function AG.Spell()
    local ex = ns.modules and ns.modules.Extras
    local pt = ex and ex.PetTrain
    if not (pt and pt.Spell) then return nil end
    local ok, name = pcall(pt.Spell)
    return ok and name or nil
end
function AG.Tip(tip)
    tip:SetText("The first list after logging in", 1, 1, 1)
    tip:AddLine("The game can list skills your pet already knows as ones to learn.", 0.7, 0.7, 0.75, true)
    tip:AddLine(AG.up and "Click to ask for the list again." or "Cast Beast Training once more to put it right.", 0.7, 0.7, 0.75, true)
end
-- How far under the window's top the pill's middle stands: level with the
-- game's "Filters".
function AG.Mid(f)
    local fd = f and f.FilterDropdown
    if type(fd) == "table" and fd.GetTop and fd.GetBottom and f.GetTop then
        local top, a, b = f:GetTop(), fd:GetTop(), fd:GetBottom()
        if num(top) and num(a) and num(b) then
            local mid = top - (a + b) / 2
            if mid > 10 and mid < 120 then return mid end
        end
    end
    return AG.MID
end
-- The pill on the game's window: a plain one of ours, made once.
function AG.Face(f)
    if AG.face then return AG.face end
    if AG.noFace or not (f and ns.Pill) then return nil end
    local ok, b = pcall(ns.Pill, f, AG.LABEL, nil, { h = AG.H, font = 10, ring = true })
    if not (ok and b) then
        AG.noFace = true
        AG.Note("the pill could not be made")
        return nil
    end
    b.__muiOurs = true -- (the skin's pass steps over it)
    pcall(b.SetFrameLevel, b, (num(f:GetFrameLevel()) and f:GetFrameLevel() or 1) + 20)
    b:HookScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_NONE")
        ns.TipAnchor(self)
        AG.Tip(GameTooltip)
        GameTooltip:Show()
    end)
    b:HookScript("OnLeave", function() GameTooltip:Hide() end)
    b:Hide()
    AG.face = b
    return b
end
-- The guarded button: a cast on the release. None in a fight (it can't be
-- made there); where the game will not make it, the pill stays words.
function AG.Clicker()
    if AG.over or AG.failed then return AG.over end
    if InCombatLockdown() then return nil end
    local ok, b = pcall(CreateFrame, "Button", AG.BUTTON, UIParent, "SecureActionButtonTemplate")
    if not (ok and b) then
        AG.failed = true
        AG.Note("the button could not be made")
        return nil
    end
    b:RegisterForClicks("AnyUp")
    b:SetAttribute("useOnKeyDown", false)
    b:SetAttribute("type", "spell")
    b:SetFrameStrata("DIALOG") -- (the window is lifted to HIGH while it is the one in charge)
    b:SetScript("OnEnter", function() local f = AG.face; local fn = f and f:GetScript("OnEnter"); if fn then fn(f) end end)
    b:SetScript("OnLeave", function() local f = AG.face; local fn = f and f:GetScript("OnLeave"); if fn then fn(f) end end)
    b:SetScript("PostClick", function() AG.Note("clicked") end)
    b:Hide()
    AG.over = b
    return b
end
-- The pill follows AG.on at any time. The guarded button is put on it and
-- given the spell, or put away, out of a fight only.
function AG.Seat()
    local f = _G.ClassTrainerFrame
    local want = (AG.on and petListUp()) and true or false
    local face = want and AG.Face(f) or AG.face
    if face then
        if want then
            local mid = AG.Mid(f)
            if face.mid ~= mid then
                face.mid = mid
                face:ClearAllPoints()
                face:SetPoint("LEFT", f, "TOPLEFT", AG.X, -mid)
            end
            if not face:IsShown() then face:Show(); AG.Note("offered") end
        elseif face:IsShown() then
            face:Hide()
        end
    end
    if AG.held or InCombatLockdown() then return end
    local name = (want and face) and AG.Spell() or nil
    local l, b, w, h
    if name then l, b, w, h = face:GetLeft(), face:GetBottom(), face:GetWidth(), face:GetHeight() end
    local over = (name and num(l) and num(b) and num(w) and num(h)) and AG.Clicker() or nil
    if not over then
        if AG.over and AG.over:IsShown() then AG.over:Hide() end
        AG.up = false
        return
    end
    if over.spell ~= name then over.spell = name; over:SetAttribute("spell", name) end
    local k = face:GetEffectiveScale() / UIParent:GetEffectiveScale()
    if over.l ~= l or over.b ~= b or over.k ~= k or over.w ~= w or not over:IsShown() then
        over.l, over.b, over.k, over.w = l, b, k, w
        over:ClearAllPoints()
        over:SetSize(w * k, h * k)
        over:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", l * k, b * k)
        over:Show()
    end
    AG.up = true
end
function AG.Offer()
    AG.on = true
    AG.Seat()
end
function AG.Withdraw(why)
    if AG.on and why then AG.Note(why) end
    AG.on = false
    AG.Seat()
end
-- The list has changed (a skill bought): is it still the wrong one?
function AG.Look()
    if not AG.on then return end
    local n, c = PF.Lines()
    if not PF.Suspect(n, c) then AG.Withdraw("taken back: the list was put right") end
end
-- A fight begins (heard before its lock): the guarded button is put away
-- while that can still be done; at its end it is seated again.
function AG.Fight(begins)
    if begins then
        if AG.over and AG.over:IsShown() and not InCombatLockdown() then AG.over:Hide() end
        AG.up, AG.held = false, true
    else
        AG.held = false
        AG.Seat()
    end
end
function PF.Watch()
    local twice = type(ns.petTwiceAt) == "number" and GetTime() - ns.petTwiceAt < 5
    local said = { (date and date("%H:%M:%S") or "") .. " first list" .. (twice and ", the mark having cast twice" or "") .. ": " .. (PF.Short()) }
    PF.updates = 0
    local again, mine
    local function write() mine = PF.First(table.concat(said, "; "), mine) end
    write()
    local function look(i)
        C_Timer.After(PF.LOOKS[i] - (PF.LOOKS[i - 1] or 0), function()
            if not petListUp() then
                said[#said + 1] = "the window had gone by " .. PF.LOOKS[i] .. " s"
                return write()
            end
            local words, n, c = PF.Short()
            said[#said + 1] = "at " .. PF.LOOKS[i] .. " s: " .. words .. ", " .. PF.updates .. " list updates"
                .. (i == 1 and (", a list announced " .. (PF.shows or 0) .. " times") or "")
            if PF.openings > 1 and not again then
                again = true
                said[#said + 1] = "the spell had been cast again by then"
            end
            local wrong = PF.Suspect(n, c)
            if i == 1 and wrong then
                AG.Offer()
                said[#said + 1] = "every line reads as one to learn: a refresh is offered"
            elseif i > 1 and AG.on and not wrong then
                AG.Withdraw("taken back: the list was put right")
                said[#said + 1] = "no longer so: the offer is taken back"
            end
            write()
            if i < #PF.LOOKS then look(i + 1) end
        end)
    end
    look(1)
end
local function petFilters()
    local now = GetTime()
    if now - PF.at < 1 then return end
    PF.at = now
    if type(GetTrainerServiceTypeFilter) ~= "function" or type(SetTrainerServiceTypeFilter) ~= "function" then
        PF.Say("this game has no call for the list's filters")
        return
    end
    PF.openings = PF.openings + 1
    local nth = PF.openings
    -- (0.1.890: a list after the first of the session is one asked for again)
    if nth > 1 then AG.Withdraw("taken back: the spell was cast again") end
    -- (0.1.890: two casts in one instant may put the window away and bring
    -- it back; a window not up at the look is looked for twice more.)
    local function begin(try)
        if not petListUp() then
            if try < 3 then C_Timer.After(0.3, function() begin(try + 1) end) end
            return
        end
        local flags = PF.Flags()
        local n, c = PF.Lines()
        local said = { (date and date("%H:%M:%S") or "") .. " opening " .. nth .. " of the session: " .. PF.Words(flags, n, c) }
        -- 1. Once a session: what the pet already knows is left out.
        if not PF.usedSet and flags.used ~= "hidden" then
            PF.usedSet = true
            if flags.used == true then
                pcall(SetTrainerServiceTypeFilter, "used", false)
                said[#said + 1] = "known ones were shown: switched off"
            end
        end
        -- 2. Does the list follow its filters?
        local function settle(round)
            C_Timer.After(PF.LOOK, function()
                if not petListUp() then
                    said[#said + 1] = "the window had gone"
                    return PF.Say(table.concat(said, "; "))
                end
                local fl = PF.Flags()
                local n2, c2 = PF.Lines()
                local odd = PF.Odd(fl, c2)
                if odd and round <= PF.ROUNDS then
                    said[#said + 1] = "the list held " .. table.concat(odd, " and ") .. " lines its filter leaves out: switched on, and off again (" .. round .. ")"
                    for _, k in ipairs(odd) do pcall(SetTrainerServiceTypeFilter, k, true) end
                    C_Timer.After(PF.BACK, function()
                        for _, k in ipairs(odd) do pcall(SetTrainerServiceTypeFilter, k, false) end
                        settle(round + 1)
                    end)
                    return
                end
                said[#said + 1] = "then: " .. PF.Words(fl, n2, c2) .. (odd and " (STILL NOT AS ITS FILTERS SAY)" or "")
                PF.Say(table.concat(said, "; "))
            end)
        end
        settle(1)
        if nth == 1 then PF.Watch() end
    end
    C_Timer.After(0.1, function() begin(1) end)
end
TR.PetFilters = petFilters

-- Is this list one a spell of yours opened (no NPC in front of you)?
local function passNow()
    local okN, npc = pcall(UnitExists, "npc")
    if issecretvalue and issecretvalue(npc) then npc = true end
    return (okN and not npc and TR.db and TR.db.petBlizz ~= false) and true or false
end
local function ghostApply(self)
    -- (0.1.747, seen in game: the first Beast Training after a reload came
    -- up as an empty window; closed and cast again, it was full. The
    -- game's trainer window is loaded on that first use, and it was put
    -- away (shrunk to nothing) the moment it loaded, because "is this a
    -- pet's list" was only decided a frame later; it was then brought
    -- back, but its list had been laid out while it was nothing wide and
    -- stayed empty. Whose list it is is now decided right here, so a
    -- pet's list is never shrunk at all.)
    TR.pass = passNow()
    if TR.pass then
        pcall(petTicker, self)
        pcall(petDress, self)
        pcall(petFilters)
        self:SetAlpha(1); self:SetScale(1); self:EnableMouse(true)
        -- (0.1.745, seen in game: it opened BEHIND our spell book, which
        -- is where Beast Training is cast from. It is lifted over our
        -- windows while it is the one in charge.)
        if not self.__muiStrata then self.__muiStrata = self:GetFrameStrata() end
        pcall(self.SetFrameStrata, self, "HIGH")
        -- (0.1.748, the real cause of the empty list, read off the two
        -- screenshots: the game gives the list and its scroll bar a layer
        -- of their own, HIGH, above the window's. Lifting the window to
        -- HIGH put them in the SAME layer as the window's own panels, and
        -- which came out on top was luck: empty on the first open, with no
        -- scroll arrows either, full after a click raised it. They go one
        -- layer above the window again.)
        for _, k in ipairs({ "ScrollBox", "ScrollBar" }) do
            local part = self[k]
            if part and part.SetFrameStrata then
                if not part.__muiStrata then part.__muiStrata = part:GetFrameStrata() end
                pcall(part.SetFrameStrata, part, "DIALOG")
            end
        end
        pcall(self.Raise, self)
    else
        if self.__muiStrata then pcall(self.SetFrameStrata, self, self.__muiStrata) end
        for _, k in ipairs({ "ScrollBox", "ScrollBar" }) do
            local part = self[k]
            if part and part.__muiStrata then pcall(part.SetFrameStrata, part, part.__muiStrata) end
        end
        self:SetAlpha(0); self:SetScale(0.001); self:EnableMouse(false)
    end
end
local function ghost(f)
    if not f then return end
    if not f.__muiGhost then
        f.__muiGhost = true
        f:HookScript("OnShow", ghostApply)
        -- (0.1.890: the window gone, the offer to ask for its list again goes too)
        f:HookScript("OnHide", function() pcall(PF.Again.Withdraw) end)
    end
    if f:IsShown() then ghostApply(f) end
end

local function open()
    local okN, npc = pcall(UnitExists, "npc")
    if issecretvalue and issecretvalue(npc) then npc = true end
    TR.pass = okN and not npc and TR.db.petBlizz ~= false
    if MinimalUIDB then MinimalUIDB.trainerdiag = date("%H:%M:%S") .. (TR.pass and " no NPC: the game's own window" or " an NPC: our window") end
    if TR.pass then
        ghost(_G.ClassTrainerFrame)
        if win and win:IsShown() then
            closing = true
            win:Hide()
            closing = false
        end
        return
    end
    if not win then build() end
    offset = 0
    ghost(_G.ClassTrainerFrame)
    win.shell:SetUnit("npc")
    win.shell:SetAttitude("npc")
    if not win:IsShown() then win:Show() end
    pcall(TR.NpcFilter.Begin)
    TR:Refresh()
end

local function close()
    if win and win:IsShown() then
        closing = true
        win:Hide()
        closing = false
    end
end

function TR:OnInit(db)
    self.db = db
    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "TRAINER_SHOW", "TRAINER_CLOSED", "TRAINER_UPDATE", "PLAYER_MONEY", "ADDON_LOADED",
                         "PLAYER_REGEN_DISABLED", "PLAYER_REGEN_ENABLED", "PLAYER_ENTERING_WORLD" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    ev:SetScript("OnEvent", function(_, e, arg)
        if e == "ADDON_LOADED" then
            if arg == "Blizzard_TrainerUI" then ghost(_G.ClassTrainerFrame) end
        elseif e == "PLAYER_ENTERING_WORLD" then
            -- (0.1.1052: did this session begin with a login? The first
            -- entering of the world says; for the pet's list on file.)
            if TR.PetFile.fresh == nil then TR.PetFile.fresh = (arg == true) end
        elseif e == "TRAINER_SHOW" then
            PF.shows = (PF.shows or 0) + 1 -- (how often the game announced a list: the first list's watch says)
            -- Blizzard loads and shows its frame on this event too; ghost it next frame.
            C_Timer.After(0, function() ghost(_G.ClassTrainerFrame); open() end)
        elseif e == "TRAINER_CLOSED" then
            close()
            pcall(PF.Again.Withdraw)
        elseif e == "PLAYER_REGEN_DISABLED" or e == "PLAYER_REGEN_ENABLED" then
            pcall(PF.Again.Fight, e == "PLAYER_REGEN_DISABLED")
        else
            if e == "TRAINER_UPDATE" then
                PF.updates = (PF.updates or 0) + 1 -- (counted for the first list's watch)
                pcall(PF.Again.Look)
            end
            TR:Refresh()
        end
    end)
end
