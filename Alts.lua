local _, ns = ...
local CreateFrame = ns.CreateFrame or CreateFrame

-- Alts: what your characters could craft for one another.
--
-- An addon only sees the character you are on, so each one leaves two
-- things on file as it plays (MinimalUIDB.roster[realm][name]):
--   what it wears    c class, l level, a heaviest armour, w weapon kinds it
--                    has the skill for, g = { [slot] = link }, t when
--   what it crafts   p[profession] = { t when, r = { [item made] =
--                    { n = recipe, m = { reagent, count, ... } } } }
--                    (gear only; written while its profession window is
--                    open: recipes can't be read at any other time)
--
-- From those, two questions are answered:
--   A.ForMe()        on any character: which crafted pieces, from any of
--                    your characters' recipes, beat what you wear now
--                    (the character window marks the slots and lists them)
--   A.ForAlts(item)  on a crafter: which of your other characters, as last
--                    seen, a piece would be an upgrade for (the professions
--                    window marks those recipes)
-- Both go by the same judging as the upgrade arrows in the bags
-- (ns.JudgeUpgrade, Theme.lua). Pieces wearable within AHEAD levels are
-- included and say from which level. Bind on pickup pieces count only for
-- the character that makes them.

local A = ns:NewModule("Alts", { enabled = true })
ns.Alts = A

local AHEAD = 3
local function secret(v) return issecretvalue and issecretvalue(v) end
local function plainStr(v) return type(v) == "string" and not secret(v) and v ~= "" end
local function plainNum(v) return type(v) == "number" and not secret(v) end

local GEAR_SLOTS = { 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18 }
local SLOT_NAME = { [1] = "Head", [2] = "Neck", [3] = "Shoulders", [5] = "Chest", [6] = "Belt", [7] = "Legs",
                    [8] = "Boots", [9] = "Bracers", [10] = "Gloves", [11] = "Ring", [12] = "Ring", [13] = "Trinket",
                    [14] = "Trinket", [15] = "Cloak", [16] = "Main hand", [17] = "Off hand", [18] = "Ranged" }
function A.SlotName(slot) return SLOT_NAME[slot] or "Gear" end
A.SLOT_ORDER = { 16, 17, 18, 1, 2, 3, 15, 5, 9, 10, 6, 7, 8, 11, 12, 13, 14 }

-- The skill line behind each kind of weapon (item subclass -> skill).
local WEAPON_SKILL = { [0] = 44, [1] = 172, [2] = 45, [3] = 46, [4] = 54, [5] = 160, [6] = 229, [7] = 43, [8] = 55,
                       [10] = 136, [13] = 162, [15] = 173, [16] = 176, [18] = 226, [19] = 228 }
-- Where a character's own skills were not to be read: what its class can
-- ever learn to hold.
local function set(...)
    local t = {}
    for i = 1, select("#", ...) do t[(select(i, ...))] = true end
    return t
end
local CLASS_WEAPON = {
    WARRIOR = set(0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 13, 15, 16, 18),
    PALADIN = set(0, 1, 4, 5, 6, 7, 8),
    HUNTER  = set(0, 1, 2, 3, 6, 7, 8, 10, 13, 15, 16, 18),
    ROGUE   = set(2, 3, 4, 7, 13, 15, 16, 18),
    PRIEST  = set(4, 10, 15, 19),
    MAGE    = set(7, 10, 15, 19),
    WARLOCK = set(7, 10, 15, 19),
    SHAMAN  = set(0, 1, 4, 5, 10, 13, 15),
    DRUID   = set(4, 5, 6, 10, 13, 15),
}
local SHIELD = { WARRIOR = true, PALADIN = true, SHAMAN = true }
-- The weapon kinds a character on file can hold, as a set by item
-- subclass, and whether that is from its own skills (true) or only what
-- its class can learn (the Roster's row of emblems, 0.1.811). The skill
-- behind fist weapons is Unarmed, which everybody has: they count only
-- where the class can hold them.
function A.Wields(ch)
    local out = {}
    local cw = CLASS_WEAPON[ch.c]
    if type(ch.w) == "table" then
        for sub in pairs(ch.w) do
            if sub ~= 13 or (cw and cw[13]) then out[sub] = true end
        end
        return out, true
    end
    for sub in pairs(cw or {}) do out[sub] = true end
    return out, false
end
local TOOL = { [14] = true, [20] = true }

-- ── The book ──────────────────────────────────────────────────────────────
-- (0.1.654: GetRealmName() answers "" on this client, which is why nothing
-- was ever put on file. The realm is asked three ways; with none of them
-- answering, everything goes in one book, "-". Should a realm name turn
-- up later, that book is folded into the realm's.)
local NOREALM = "-"
local function ident()
    local name = UnitName("player")
    if not plainStr(name) then return end
    -- (The one realm name the whole addon goes by: Core's, remembered
    -- from a login where the game gave it.)
    local realm = ns.RealmName and ns:RealmName() or nil
    if not plainStr(realm) then realm = nil end
    local db = MinimalUIDB
    local roster = db and type(db.roster) == "table" and db.roster or nil
    -- (0.1.673: books kept under another spelling of this realm are
    -- folded in as well. For a few versions the realm was asked three
    -- ways, and one of them answers without the spaces: characters read
    -- then sat in a book of their own and the Roster never showed them.
    -- Of two records of one character, the later reading stays.)
    if realm and roster then
        local function bare(r) return (r:gsub("[%s%-']", "")):lower() end
        local mine = bare(realm)
        local fold = {}
        for k, book in pairs(roster) do
            -- (Or a short form of it: one of the three ways gave only
            -- the realm name's first word.)
            local bk = type(k) == "string" and bare(k) or ""
            if k ~= realm and type(k) == "string" and type(book) == "table"
                and (k == NOREALM or bk == mine or (#bk >= 4 and mine:sub(1, #bk) == bk)) then
                fold[#fold + 1] = k
            end
        end
        for _, k in ipairs(fold) do
            roster[realm] = type(roster[realm]) == "table" and roster[realm] or {}
            for who, ch in pairs(roster[k]) do
                local had = roster[realm][who]
                if type(had) ~= "table" or (type(ch) == "table" and (ch.t or 0) > (had.t or 0)) then
                    roster[realm][who] = ch
                end
            end
            roster[k] = nil
        end
    end
    return name, realm or NOREALM
end
local function realmBook(create)
    local db = MinimalUIDB
    if not db then return end
    local name, realm = ident()
    if not name then return end
    if create then
        db.roster = db.roster or {}
        db.roster[realm] = db.roster[realm] or {}
    end
    local book = type(db.roster) == "table" and db.roster[realm] or nil
    if type(book) ~= "table" then return end
    return book, name
end

local makers            -- [item] = { { who, prof, n, m, me, c }, ... }
local mine              -- A.ForMe()'s answer, until something changes
local verdict = {}      -- [item] = false / an entry: settled answers for this character
local altVerdict = {}   -- [item] = false / a list: settled answers for the others
local selfVerdict = {}  -- [item] = false / an entry: A.ForSelf's settled answers (0.1.877)
local waiting = false   -- something was asked of the game and has not come
local listeners = {}
function A.Listen(fn) listeners[#listeners + 1] = fn end
local fireQueued = false
local function fire()
    if fireQueued then return end
    fireQueued = true
    C_Timer.After(0.4, function()
        fireQueued = false
        for _, fn in ipairs(listeners) do pcall(fn) end
    end)
end
local function forget(all)
    mine = nil
    if all then
        makers = nil
        wipe(verdict)
        wipe(altVerdict)
        wipe(selfVerdict)
    end
end

-- ── One character taken off the file (0.1.1212) ───────────────────────────
-- Asked: "how will the Roster section handle deleted characters?" It did
-- not: an addon sees only the character you are on and is never told that
-- another is gone, so a deleted one stayed in the Roster, its recipes in
-- "Can be crafted by", its gear in "An upgrade for". Nothing tells a
-- deleted character from one not played for a while, so it is the player's
-- to say: A.Forget(name) (the Roster's Forget pill, behind a confirm, and
-- /men alts forget <name>). What goes: its record in the roster,
-- everything kept under "Name-Realm" in any table of the saved file (what
-- it carried, its recipes, the settings of one character), and its name in
-- the mail's list of your own characters. What stays: the layouts
-- (profiles: one may be shared) and the card game's tables (they are the
-- account's). Never the character you are on: it would be read again at
-- once.
-- And a character found under a name whose record is of ANOTHER CLASS is a
-- new one: its record is begun anew, in place (FG.Remade). The same class
-- under the same name can't be told from the old one (whether a level can
-- go down on this game is not known): that one is the pill's.
-- MinimalUIDB.altforget: the last eight, in words.
local FG = { KEEP = { profiles = true, roster = true, chars = true } }
A.Forgetting = FG
function FG.Note(line)
    local db = MinimalUIDB
    if not db then return end
    local list = type(db.altforget) == "table" and db.altforget or {}
    db.altforget = list
    list[#list + 1] = tostring(ns.version or "?") .. " " .. date("%m-%d %H:%M") .. ": " .. line
    while #list > 8 do table.remove(list, 1) end
end
function FG.Bare(r) return type(r) == "string" and (r:gsub("[%s%-']", "")):lower() or "" end
-- Every place the saved file keeps something of one character:
-- { t = the table, k = the key in it, what = the table's name }.
--   realm: the roster's book; keyRealm: the realm of "Name-Realm".
function FG.Places(db, name, realm, keyRealm)
    local out = {}
    if type(db) ~= "table" or not plainStr(name) then return out end
    local book = type(db.roster) == "table" and plainStr(realm) and db.roster[realm] or nil
    if type(book) == "table" and book[name] ~= nil then out[#out + 1] = { t = book, k = name, what = "roster" } end
    local key = name .. "-" .. (plainStr(keyRealm) and keyRealm or "")
    local names = {}
    for what, t in pairs(db) do
        if type(what) == "string" and type(t) == "table" and not FG.KEEP[what] and not what:find("^arena") and t[key] ~= nil then
            names[#names + 1] = what
        end
    end
    table.sort(names)
    for _, what in ipairs(names) do out[#out + 1] = { t = db[what], k = key, what = what } end
    local chars = type(db.chars) == "table" and db.chars or nil
    if chars then
        -- (which layout it used: "Name-Realm" = the layout's name)
        if type(chars[key]) == "string" then out[#out + 1] = { t = chars, k = key, what = "layout" } end
        -- (the mail's list of your own names, kept under the realm written
        -- without its spaces: "First", or "First Second")
        local mineBare, found = FG.Bare(keyRealm), {}
        for rk, list in pairs(chars) do
            if type(list) == "table" and mineBare ~= "" and FG.Bare(rk) == mineBare then
                for full in pairs(list) do
                    if type(full) == "string" and (full == name or full:sub(1, #name + 1) == name .. " ") then
                        found[#found + 1] = { t = list, k = full, what = "mail" }
                    end
                end
            end
        end
        table.sort(found, function(x, y) return x.k < y.k end)
        for _, p in ipairs(found) do out[#out + 1] = p end
    end
    return out
end
-- The name as it is on file, for one typed in any case.
function A.FindName(word)
    local book = realmBook(false)
    if not book or not plainStr(word) then return nil end
    if type(book[word]) == "table" then return word end
    local low = word:lower()
    for name, ch in pairs(book) do
        if type(ch) == "table" and type(name) == "string" and name:lower() == low then return name end
    end
    return nil
end
-- true and how many places it was taken from; or false and why not.
function A.Forget(name, how)
    if not A.on then return false, "the alts are switched off" end
    local book, myName = realmBook(false)
    if not book or not plainStr(name) then return false, "nothing on file" end
    if name == myName then return false, "you are on that character" end
    local ch = book[name]
    if type(ch) ~= "table" then return false, "no such character on file" end
    local _, realm = ident()
    local places = FG.Places(MinimalUIDB, name, realm, ns.RealmName and ns:RealmName() or "")
    local from = {}
    for _, p in ipairs(places) do
        p.t[p.k] = nil
        from[#from + 1] = p.what
    end
    forget(true)
    if ns.RecipeIndexReset then pcall(ns.RecipeIndexReset) end
    FG.Note((how or "by the pill") .. ": a level " .. tostring(plainNum(ch.l) and ch.l or "?") .. " "
        .. tostring(plainStr(ch.c) and ch.c or "?") .. " taken off the file, from " .. #from .. " places (" .. table.concat(from, ", ") .. ")")
    fire()
    return true, #from
end
-- Another class under a name on file: the old one's record emptied IN
-- PLACE (other code may hold the tables), its recipes too, and what it
-- carried but for the bags, which are read again as you play.
function FG.Remade(me, name, was, now)
    wipe(me)
    local db = MinimalUIDB
    local key = name .. "-" .. (ns.RealmName and ns:RealmName() or "")
    local did = { "roster" }
    local rec = db and type(db.recipes) == "table" and db.recipes[key]
    if type(rec) == "table" then wipe(rec); did[#did + 1] = "recipes" end
    local inv = db and type(db.inv) == "table" and db.inv[key]
    if type(inv) == "table" then
        for k, v in pairs(inv) do
            if k ~= "bags" then inv[k] = type(v) == "table" and {} or nil end
        end
        did[#did + 1] = "what it carried, but for the bags"
    end
    forget(true)
    if ns.RecipeIndexReset then pcall(ns.RecipeIndexReset) end
    FG.Note("another class under a name on file (" .. tostring(was) .. " then, " .. tostring(now) .. " now): begun anew ("
        .. table.concat(did, ", ") .. ")")
end

-- ── Skills, for the roster (0.1.809) ──────────────────────────────────────
-- Asked: "is there a way to include Skills in the roster for alts?" The
-- game's skill list (the one the Skills tab shows: weapon skills, Defense,
-- languages, armour, professions) is read as the character plays and kept
-- as ch.sk, a flat list of four per line: name, rank, most, bonus; a
-- heading is a line whose rank is -1. Measured on this client (skilldiag):
-- C_SkillInfo.GetSkillLineInfo(i) gives a table with name, isHeader, rank,
-- maxRank, modifier.
--   * The list leaves out the lines under a heading that is folded shut
--     (the Skills tab folds them through the game). A heading read with
--     no lines under it keeps the lines it had on file.
--   * Anything hidden or unreadable: nil, and the last reading stays whole.
-- old: the list on file, or nil.
function A.ReadSkills(old)
    local S = _G.C_SkillInfo
    if not (S and S.GetNumSkillLines and S.GetSkillLineInfo) then return nil end
    local okN, n = pcall(S.GetNumSkillLines)
    if not okN or not plainNum(n) or n < 1 then return nil end
    local kept = {}
    if type(old) == "table" then
        local cur
        for i = 1, #old - 3, 4 do
            if old[i + 1] == -1 then
                cur = {}
                kept[old[i]] = cur
            elseif cur then
                cur[#cur + 1] = i
            end
        end
    end
    local out, seen, head, under = {}, {}, nil, 0
    local function fold()
        -- (the heading just ended had nothing under it: what it had on file)
        if head and under == 0 and kept[head] then
            for _, i in ipairs(kept[head]) do
                for k = 0, 3 do out[#out + 1] = old[i + k] end
            end
        end
    end
    for i = 1, n do
        local ok, t = pcall(S.GetSkillLineInfo, i)
        if not ok or type(t) ~= "table" or not plainStr(t.name) then return nil end
        if secret(t.isHeader) then return nil end
        if t.isHeader then
            fold()
            head, under, seen = t.name, 0, {}
            out[#out + 1] = t.name; out[#out + 1] = -1; out[#out + 1] = 0; out[#out + 1] = 0
        elseif not seen[t.name] then -- (the list repeats some professions)
            if not (plainNum(t.rank) and plainNum(t.maxRank)) then return nil end
            seen[t.name] = true
            under = under + 1
            out[#out + 1] = t.name
            out[#out + 1] = t.rank
            out[#out + 1] = t.maxRank
            out[#out + 1] = plainNum(t.modifier) and t.modifier or 0
        end
    end
    fold()
    return out
end

-- A character's skills on file, as groups for the Roster tab:
-- { { name = heading, lines = { { name, rank, max, mod }, ... } }, ... }, and
-- how many lines in all. Professions already shown as bars (ch.pr) are
-- left out, and so is a heading with nothing left under it. nil: none on
-- file (a character not seen since 0.1.809).
function A.SkillGroups(ch)
    local sk = type(ch) == "table" and ch.sk
    if type(sk) ~= "table" or #sk < 4 then return nil end
    local shown = {}
    if type(ch.pr) == "table" then
        for i = 1, #ch.pr, 3 do shown[ch.pr[i]] = true end
    end
    local groups, cur, total = {}, nil, 0
    for i = 1, #sk - 3, 4 do
        local name, rank, max, mod = sk[i], sk[i + 1], sk[i + 2], sk[i + 3]
        if type(name) == "string" and type(rank) == "number" then
            if rank == -1 then
                cur = { name = name, lines = {} }
                groups[#groups + 1] = cur
            elseif not shown[name] then
                if not cur then cur = { name = "", lines = {} }; groups[#groups + 1] = cur end
                cur.lines[#cur.lines + 1] = { name = name, rank = rank, max = type(max) == "number" and max or 0,
                    mod = type(mod) == "number" and mod or 0 }
                total = total + 1
            end
        end
    end
    for i = #groups, 1, -1 do
        if #groups[i].lines == 0 then table.remove(groups, i) end
    end
    return groups, total
end

-- (0.1.652: after a client restart the record held no roster and no note
-- at all, and every call here was under a bare pcall, so there was nothing
-- to say why. Now each step leaves a word in MinimalUIDB.alttrail, and a
-- failure leaves its message.)
local trail = {}
local function mark(k, v)
    trail[k] = v
    local db = MinimalUIDB
    if not db then return end
    local parts = {}
    for name, val in pairs(trail) do parts[#parts + 1] = name .. ": " .. tostring(val) end
    table.sort(parts)
    db.alttrail = table.concat(parts, " | ")
end
local function kind(v) return v == nil and "nil" or (secret(v) and "hidden") or (v == "" and "empty") or type(v) end
-- ── Reading this character ────────────────────────────────────────────────
-- (0.1.812. Asked: "are we still sure that we can't see core stats on a
-- character?" The saved file and its backup of 2026-12-02 settle what was
-- only assumed in 0.1.811. The file a REAL logout wrote holds, for the
-- character just played, a plain 0 for health, power, armour, money, every
-- attribute and resistance and the rested state, no weapon kinds and no
-- professions; the file a "/reload" wrote holds them all. So at
-- PLAYER_LOGOUT of a real logout the character is already gone, and every
-- character had been wiped on its way out since the roster began. 0.1.811's
-- guard kept the figures and still let weapon kinds and professions go.
-- Now:
--   * a reading with the character gone writes NOTHING but the time
--   * what moves while you play (money, the level bar, rested, where,
--     health, armour, attributes) is read as it changes, so the record is
--     a few seconds old at most when you leave
--   * an empty reading of weapon kinds or professions never replaces a
--     list on file
--   * what each moment around leaving could read is written down
--     (MinimalUIDB.altleave), so the next saved file says which moments
--     still have the character. Leaving the world is only looked at, not
--     read from, until that record says the character is whole then.)
local function isThere()
    local ok, hp = pcall(UnitHealthMax, "player")
    if not ok or secret(hp) then return true end -- (hidden in a fight: it is there)
    return type(hp) == "number" and hp > 0
end

-- How often each asker found the character there, and gone.
local reads = {}
local function count(why, there)
    local c = reads[why]
    if not c then c = { 0, 0 }; reads[why] = c end
    local k = there and 1 or 2
    c[k] = c[k] + 1
end

-- Each thing is kept only when the game gives it plainly: in a fight some
-- of it is hidden, and the last good reading stays.
local function keep(me, key, fn, ...)
    local ok, v = pcall(fn, ...)
    if ok and (plainNum(v) or plainStr(v)) then me[key] = v end
end
local function readRace(n) return (select(n, UnitRace("player"))) end
local function readZone() return (GetRealZoneText and GetRealZoneText()) or GetZoneText() end
local function readPowerKind() local _, token = UnitPowerType("player"); return token end
local function readArmor() local _, eff = UnitArmor("player"); return eff end
local function readXP()
    local x, mx = UnitXP("player"), UnitXPMax("player")
    if plainNum(x) and plainNum(mx) and mx > 0 then return math.floor(x / mx * 100 + 0.5) end
end
local function readRested()
    local e = GetXPExhaustion and GetXPExhaustion()
    if secret(e) then return nil end
    return plainNum(e) and e or 0
end

-- What moves while you play, into the record: level, where, money, health,
-- power, armour, how far into the level, rested, the five attributes as
-- the sheet shows them (s) and what is the character's own of each before
-- gear and buffs (sb: the total less the game's own count of what was
-- added and what was taken away), the resistances. Only for a character
-- that is there. Makes no table once the record has its own.
local EFF, BARE, RES = {}, {}, {}
local function figures(me)
    local lvl = UnitLevel("player")
    if plainNum(lvl) and lvl > 0 then me.l = lvl end
    keep(me, "z", readZone)
    keep(me, "m", GetMoney)
    keep(me, "hp", UnitHealthMax, "player")
    keep(me, "mp", UnitPowerMax, "player")
    keep(me, "pt", readPowerKind)
    keep(me, "ar", readArmor)
    keep(me, "xp", readXP)
    keep(me, "rx", readRested)
    local full, bare = true, true
    for i = 1, 5 do
        local ok, _, eff, pos, neg = pcall(UnitStat, "player", i)
        if ok and plainNum(eff) then
            EFF[i] = eff
            if plainNum(pos) and plainNum(neg) then BARE[i] = eff - pos - neg else bare = false end
        else
            full = false
        end
    end
    if full and EFF[3] > 0 then
        if type(me.s) ~= "table" then me.s = {} end
        for i = 1, 5 do me.s[i] = EFF[i] end
        if bare and BARE[3] > 0 then
            if type(me.sb) ~= "table" then me.sb = {} end
            for i = 1, 5 do me.sb[i] = BARE[i] end
        end
    end
    local all = true
    for school = 2, 6 do
        local ok, _, _, total = pcall(UnitResistance, "player", school) -- (base, real, EFFECTIVE, bonus: the game shows the third)
        if ok and plainNum(total) then RES[school] = total else all = false end
    end
    if all then
        if type(me.rs) ~= "table" then me.rs = {} end
        for school = 2, 6 do me.rs[school] = RES[school] end
    end
end

-- What could be read at the moments around leaving, one line a session in
-- MinimalUIDB.altleave (the last twelve sessions), like
--   "12-02 12:14 0.1.812 SHAMAN 16: login there (health+ money+ ...) |
--    camping there (...) | leaving world gone (health0 money0 ...) |
--    logout gone (...) | in play 41 there, 0 gone"
-- After each thing: "+" a number above 0 or a word, "0" a plain 0, "-"
-- nothing, "?" hidden, "!" the call failed. Class and level only: no name.
local LEAVING = { login = true, camping = true, quitting = true, ["leaving world"] = true, logout = true }
local leaveKeys, leaveSaid, leaveN = {}, {}, {}
local leaveAt, leaveHead
local function sign(ok, v)
    if not ok then return "!" end
    if v == nil then return "-" end
    if secret(v) then return "?" end
    if type(v) == "number" then return v > 0 and "+" or "0" end
    return v == "" and "0" or "+"
end
local function skillLines()
    local S = _G.C_SkillInfo
    return S and S.GetNumSkillLines and S.GetNumSkillLines() or nil
end
local function stateWord()
    local okH, hp = pcall(UnitHealthMax, "player")
    local okM, m = pcall(GetMoney)
    local okL, lv = pcall(UnitLevel, "player")
    local okX, mx = pcall(UnitXPMax, "player")
    local okS, _, st = pcall(UnitStat, "player", 3)
    local okK, nk = pcall(skillLines)
    local okG, link = pcall(GetInventoryItemLink, "player", 16)
    return "health" .. sign(okH, hp) .. " money" .. sign(okM, m) .. " level" .. sign(okL, lv) .. " next" .. sign(okX, mx)
        .. " stamina" .. sign(okS, st) .. " skills" .. sign(okK, nk) .. " weapon" .. sign(okG, link)
end
local function noteLeave(why)
    local db = MinimalUIDB
    if not db then return end
    local okW, word = pcall(stateWord)
    if not leaveSaid[why] then leaveKeys[#leaveKeys + 1] = why end
    leaveN[why] = (leaveN[why] or 0) + 1
    leaveSaid[why] = why .. (isThere() and " there" or " gone") .. " (" .. (okW and word or "could not ask") .. ")"
    if not leaveHead then
        local _, cls = UnitClass("player")
        local lvl = UnitLevel("player")
        leaveHead = (date and date("%m-%d %H:%M") or "?") .. " " .. tostring(ns.version) .. " "
            .. (plainStr(cls) and cls or "?") .. " " .. (plainNum(lvl) and tostring(lvl) or "?")
    end
    local parts = {}
    for _, k in ipairs(leaveKeys) do
        parts[#parts + 1] = leaveSaid[k] .. (leaveN[k] > 1 and (" x" .. leaveN[k]) or "")
    end
    local play, lost = 0, 0
    for k, c in pairs(reads) do
        if not LEAVING[k] then play, lost = play + c[1], lost + c[2] end
    end
    local log = type(db.altleave) == "table" and db.altleave or {}
    db.altleave = log
    if not leaveAt then
        while #log >= 12 do table.remove(log, 1) end
        leaveAt = #log + 1
    end
    log[leaveAt] = leaveHead .. ": " .. table.concat(parts, " | ") .. " | in play " .. play .. " there, " .. lost .. " gone"
end

-- This session's book and name, once a whole reading has found them (the
-- looks in play go straight to the record: no search, nothing made).
local myBook, myName
-- The whole record. fromChange: it follows a change of gear (an empty
-- reading of the gear is then believed). why: who asked, for the counts.
-- True when it was read with the character there, false when it was gone.
local function snapshot(fromChange, why)
    local there = isThere()
    count(why or "other", there)
    if not there then
        -- (only the time: it was played until now)
        local book, name = realmBook(false)
        local me = book and book[name]
        if type(me) == "table" then me.t = time() end
        mark("figures", "not there (health reads 0): nothing written but the time")
        return false
    end
    local book, name = realmBook(true)
    if not book then
        local okN, n = pcall(UnitName, "player")
        local okR, r = pcall(GetRealmName)
        mark("no book", "saved table " .. kind(MinimalUIDB) .. ", name " .. (okN and kind(n) or "failed")
            .. ", realm " .. (okR and kind(r) or "failed"))
        return
    end
    mark("book", "ok")
    mark("figures", "read")
    local me = book[name]
    if type(me) ~= "table" then me = {}; book[name] = me end
    myBook, myName = book, name
    local _, cls = UnitClass("player")
    -- (0.1.1212: another class under this name is a new character)
    if plainStr(cls) and plainStr(me.c) and me.c ~= cls then pcall(FG.Remade, me, name, me.c, cls) end
    if plainStr(cls) then me.c = cls end
    -- (0.1.707: which side it is on, "Alliance" / "Horde". Kept, not yet
    -- used: whether this game lets your characters of opposite sides send
    -- each other things is for the player to say, not for us to assume.)
    local okF, side = pcall(UnitFactionGroup, "player")
    if okF and plainStr(side) then me.fa = side end
    local okA, best = pcall(ns.BestArmor)
    if okA and plainNum(best) then me.a = best end
    -- (0.1.974: dw, whether it can hold a weapon in each hand, as the game
    -- says it. Only a plain answer is written; a no takes the mark away.
    -- Theme.lua's judging reads it for a one-hander and an empty off hand.)
    if ns.DualWields then
        local okD, dual, known = pcall(ns.DualWields)
        if okD and known then me.dw = dual and true or nil end
    end
    me.t = time()
    local g, any = {}, false
    for _, slot in ipairs(GEAR_SLOTS) do
        local ok, link = pcall(GetInventoryItemLink, "player", slot)
        if ok and plainStr(link) then g[slot] = link; any = true end
    end
    -- (Right after logging in the game may not have your gear yet: an
    -- empty reading only replaces a full one when it follows a change.)
    if any or fromChange or type(me.g) ~= "table" then me.g = g end
    local S = _G.C_SkillInfo
    if S and S.GetSkillLineInfoByID then
        local w, n = {}, 0
        for subID, skill in pairs(WEAPON_SKILL) do
            local ok, info = pcall(S.GetSkillLineInfoByID, skill)
            local rank = ok and type(info) == "table" and (info.maxRank or info.rank) or nil
            if plainNum(rank) and rank > 0 then w[subID] = true; n = n + 1 end
        end
        -- (None at all, or every one of them: the reading says nothing,
        -- and since 0.1.812 the last reading that said something stays.)
        if n > 0 and n < 15 then me.w = w end
        if MinimalUIDB then MinimalUIDB.altdiag = "weapon skills read: " .. n .. " of 15 known" end
    end
    -- (0.1.809: the whole skill list, for the Roster tab)
    local okS, sk = pcall(A.ReadSkills, me.sk)
    if okS and sk then me.sk = sk end
    mark("skills", okS and (sk and (#sk / 4) .. " lines" or "not read, the last reading kept") or tostring(sk):sub(1, 80))
    -- (0.1.670, for the Roster tab: the rest of a character's sheet as it
    -- stood. 0.1.672: race number and sex, to stand a model up in its
    -- gear. 0.1.812: rf, the race as the game's files spell it, which is
    -- how the table of base attributes is keyed.)
    keep(me, "r", readRace, 1)
    keep(me, "rf", readRace, 2)
    keep(me, "ri", readRace, 3)
    keep(me, "sx", UnitSex, "player")
    if MinimalUIDB and plainNum(me.ri) and plainStr(me.rf) then
        if type(MinimalUIDB.raceFile) ~= "table" then MinimalUIDB.raceFile = {} end
        MinimalUIDB.raceFile[me.ri] = me.rf
    end
    figures(me)
    -- Professions and their ranks (primary, then secondary).
    if GetProfessions and GetProfessionInfo then
        local okP, a, b, arch, fish, cook, aid = pcall(GetProfessions)
        if okP then
            local list = {}
            for _, idx in ipairs({ a or false, b or false, cook or false, fish or false, aid or false, arch or false }) do
                if idx then
                    local okI, pname, _, rank, maxRank = pcall(GetProfessionInfo, idx)
                    if okI and plainStr(pname) and plainNum(rank) then
                        list[#list + 1] = pname
                        list[#list + 1] = rank
                        list[#list + 1] = plainNum(maxRank) and maxRank or 0
                    end
                end
            end
            -- (0.1.812: a reading with none never replaces a list on
            -- file. One taken before the game had them did, at login.)
            if #list > 0 or type(me.pr) ~= "table" then me.pr = list end
        end
    end
    mark("snapshot", "done")
    return true
end
local snapN = 0
local function snap(fromChange, why)
    snapN = snapN + 1
    local ok, got = pcall(snapshot, fromChange, why)
    mark("calls", snapN .. " (last: " .. why .. ")")
    if not ok then mark("failed", tostring(got):sub(1, 200)) return nil end
    return got
end

-- Only what moves while you play, into the record the session's first
-- whole reading found or made (before that one: nothing).
local function glance(why)
    local there = isThere()
    count(why, there)
    if not there then return false end
    local me = myBook and myBook[myName]
    if type(me) ~= "table" or not me.c then return false end
    me.t = time()
    figures(me)
    return true
end
-- At once, then not again for a few seconds; whatever came in between is
-- read once at the end of them. Not between leaving the world and entering
-- it again (`away`): what the game sends while it takes the character
-- down is not to be believed, whatever health says at that instant.
local GLANCE_GAP = 4
local glanceBusy, glanceAgain = false, nil
local away = false
local glanceSoon
local function glanceRest()
    glanceBusy = false
    local again = glanceAgain
    glanceAgain = nil
    if again then glanceSoon(again) end
end
function glanceSoon(why)
    if away then return end
    if glanceBusy then glanceAgain = why return end
    glanceBusy = true
    pcall(glance, why)
    C_Timer.After(GLANCE_GAP, glanceRest)
end

-- A character's own attributes before gear and buffs, five numbers, and
-- where they are from: "own" (its last reading with the character there),
-- or "table": what this account's characters of that class and race read
-- at that level (MinimalUIDB.baseStats, written by Probe.lua as you play,
-- first kept for the inspect window). The table is how a character not
-- played since its figures were wiped shows its attributes all the same:
-- on 2026-12-02 it held the very level of every character on file. Nothing
-- of the classic game's tables is used.
local function raceFileOf(ch)
    if plainStr(ch.rf) then return ch.rf end
    if not plainNum(ch.ri) then return nil end
    local learned = MinimalUIDB and type(MinimalUIDB.raceFile) == "table" and MinimalUIDB.raceFile[ch.ri]
    if plainStr(learned) then return learned end
    local CI = _G.C_CreatureInfo
    if CI and CI.GetRaceInfo then
        local ok, info = pcall(CI.GetRaceInfo, ch.ri)
        local f = ok and type(info) == "table" and info.clientFileString
        if plainStr(f) then return f end
    end
end
-- (Last, where none of those says: the race's own name with its spaces
-- taken out is how the files spell most of them. Only a spelling the
-- table really has for that class is taken.)
local function raceFileByName(ch)
    local all = MinimalUIDB and MinimalUIDB.baseStats
    if type(all) ~= "table" or not plainStr(ch.r) or not plainStr(ch.c) then return nil end
    local want = (ch.r:gsub("[%s%-']", "")):lower()
    for key in pairs(all) do
        local cls, race = tostring(key):match("^(.-)|(.+)$")
        if cls == ch.c and race:lower() == want then return race end
    end
end
function A.BaseOf(ch)
    if type(ch) ~= "table" then return nil end
    local sb = ch.sb
    if type(sb) == "table" and plainNum(sb[1]) and plainNum(sb[2]) and plainNum(sb[3]) and plainNum(sb[4])
        and plainNum(sb[5]) and sb[3] > 0 then
        return sb, "own"
    end
    local all = MinimalUIDB and MinimalUIDB.baseStats
    local race = raceFileOf(ch) or raceFileByName(ch)
    if type(all) ~= "table" or not race or not plainStr(ch.c) or not plainNum(ch.l) then return nil end
    local t = all[ch.c .. "|" .. race]
    local line = type(t) == "table" and t[ch.l]
    if type(line) ~= "string" then return nil end
    local out, n = {}, 0
    for v in line:gmatch("[^,]+") do
        n = n + 1
        out[n] = tonumber(v)
    end
    if n == 5 and out[1] and out[2] and out[3] and out[4] and out[5] and out[3] > 0 then return out, "table" end
end
-- ── end of reading this character ─────────────────────────────────────────

-- A recipe that makes gear, as the professions window reads it.
function ns.RecordCraft(prof, name, item, list)
    if not A.on then return end
    if not (plainStr(prof) and plainStr(name) and plainNum(item)) then return end
    local ok, _, _, _, loc = pcall(C_Item.GetItemInfoInstant, item)
    if not ok or not (ns.EquipSlots and ns.EquipSlots[loc]) then return end
    local book, me = realmBook(true)
    if not book then return end
    local ch = book[me]
    if type(ch) ~= "table" then ch = {}; book[me] = ch end
    ch.p = type(ch.p) == "table" and ch.p or {}
    local P = ch.p[prof]
    if type(P) ~= "table" or type(P.r) ~= "table" then P = { r = {} }; ch.p[prof] = P end
    P.t = time()
    local m = {}
    for _, rg in ipairs(type(list) == "table" and list or {}) do
        if plainNum(rg.itemID) then
            m[#m + 1] = rg.itemID
            m[#m + 1] = plainNum(rg.need) and rg.need or 1
        end
    end
    local old = P.r[item]
    P.r[item] = { n = name, m = m }
    if not old then
        makers = nil
        mine = nil
        fire()
    end
end

-- One side only (0.1.708; the player, 2026-11-25: characters of opposite
-- sides can't send each other gear in this game). A character's side is
-- what it wrote down when last played (fa), else what the game says of its
-- race; where neither is known it is let through, as before.
local function sideOf(ch)
    if plainStr(ch.fa) then return ch.fa end
    local CI = _G.C_CreatureInfo
    if plainNum(ch.ri) and CI and CI.GetFactionInfo then
        local ok, info = pcall(CI.GetFactionInfo, ch.ri)
        if ok and type(info) == "table" and plainStr(info.groupTag) then return info.groupTag end
    end
end
A.SideOf = sideOf -- (the Roster's faction filter, 0.1.858)
local function sameSide(ch)
    local ok, mine = pcall(UnitFactionGroup, "player")
    local theirs = sideOf(ch)
    if not (ok and plainStr(mine) and theirs) then return true end
    return mine == theirs
end
A.SameSide = sameSide
-- (0.1.928, for "Can be crafted by": the side of a character named as the
-- recipes' book names it, "Name-Realm", whatever realm; nil where nothing
-- on file says. And your own.)
function A.SideOfKey(key)
    if not plainStr(key) then return nil end
    local name, realm = key:match("^([^%-]+)%-(.+)$")
    local db = MinimalUIDB
    local book = name and db and type(db.roster) == "table" and db.roster[realm] or nil
    local ch = type(book) == "table" and book[name] or nil
    if type(ch) ~= "table" then return nil end
    return sideOf(ch)
end
function A.MySide()
    local ok, mine = pcall(UnitFactionGroup, "player")
    return ok and plainStr(mine) and mine or nil
end

local function buildMakers()
    makers = {}
    local book, myName = realmBook()
    if not book then return end
    for name, ch in pairs(book) do
        if type(ch) == "table" and type(ch.p) == "table" and (name == myName or sameSide(ch)) then
            for prof, P in pairs(ch.p) do
                if type(P) == "table" and type(P.r) == "table" then
                    for item, rec in pairs(P.r) do
                        if type(item) == "number" and type(rec) == "table" then
                            local t = makers[item]
                            if not t then t = {}; makers[item] = t end
                            t[#t + 1] = { who = name, prof = prof, n = rec.n, m = rec.m, me = name == myName, c = ch.c }
                        end
                    end
                end
            end
        end
    end
end

-- What the game knows of an item; nil (and asked for, once) when it has
-- not fetched it this session.
local asked = {}
local function ask(id)
    waiting = true
    if asked[id] then return end
    asked[id] = true
    if C_Item and C_Item.RequestLoadItemDataByID then pcall(C_Item.RequestLoadItemDataByID, id) end
end
local function itemInfo(id)
    local ok, name, link, quality, _, minLevel, _, _, _, loc, icon, _, classID, subID, bind = pcall(C_Item.GetItemInfo, id)
    if not ok or not plainStr(name) or not plainStr(link) then ask(id) return nil end
    return name, link, quality, minLevel, loc, icon, classID, subID, bind
end

-- ── On any character: what could be made for you ─────────────────────────
local function levelLine(why, minLevel)
    local fmt = _G.ITEM_MIN_LEVEL
    if type(fmt) == "string" then
        local ok, s = pcall(string.format, fmt, minLevel)
        if ok and s == why then return true end
    end
    return why:find("%f[%d]" .. minLevel .. "%f[%D]") ~= nil and why:lower():find("level", 1, true) ~= nil
end
-- (0.1.741, MinimalUIDB.craftwhy: the mark was said not to come for empty
-- slots. For a craftable piece that goes in a slot of yours that is EMPTY,
-- what was decided and why. Item names only. Rewritten each session.)
local craftwhy
local function whyMine(name, loc, minLevel, word)
    if not MinimalUIDB then return end
    local slots = ns.EquipSlots and ns.EquipSlots[loc]
    if type(slots) ~= "table" then return end
    local bare
    for _, s in ipairs(slots) do
        if not GetInventoryItemLink("player", s) then bare = s break end
    end
    if not bare then return end
    if not craftwhy then craftwhy = { n = 0 }; MinimalUIDB.craftwhy = craftwhy end
    local key = name .. " (slot " .. bare .. ", needs level " .. tostring(minLevel) .. ")"
    if craftwhy[key] == nil then
        if craftwhy.n >= 80 then return end
        craftwhy.n = craftwhy.n + 1
    end
    craftwhy[key] = word
end
local function judgeMine(item, who, lvl)
    local name, link, quality, minLevel, loc, icon, _, _, bind = itemInfo(item)
    if not name then return nil end
    local res, slot, gain = ns.JudgeUpgrade(link)
    if res == nil then waiting = true whyMine(name, loc, minLevel, "its figures have not come yet") return nil end
    if not res then whyMine(name, loc, minLevel, "judged no better than what is worn") return false end
    local from = {}
    for _, m in ipairs(who) do
        if m.me or bind ~= 1 then from[#from + 1] = m end
    end
    if #from == 0 then whyMine(name, loc, minLevel, "binds to its maker, who is not you") return false end
    local soon
    local why = ns.ItemUnusable(link)
    if why then
        if plainNum(minLevel) and plainNum(lvl) and minLevel > lvl and minLevel - lvl <= AHEAD and levelLine(why, minLevel) then
            soon = minLevel
        elseif plainNum(minLevel) and plainNum(lvl) and minLevel > lvl and levelLine(why, minLevel) then
            -- (0.1.742) Too many levels away for a mark, but worth a line
            -- in the slot's tooltip: what is coming, and from when.
            whyMine(name, loc, minLevel, "later: more than " .. AHEAD .. " levels away")
            return { item = item, link = link, name = name, icon = icon, q = quality, slot = slot, gain = gain or 0,
                     later = minLevel, from = from }
        else
            whyMine(name, loc, minLevel, "you can't use it: " .. tostring(why))
            return false
        end
    end
    whyMine(name, loc, minLevel, "marked, slot " .. tostring(slot))
    return { item = item, link = link, name = name, icon = icon, q = quality, slot = slot, gain = gain or 0, soon = soon, from = from }
end

local EMPTY = { bySlot = {}, list = {}, later = {}, pending = false, makers = 0 }
local ORDER_OF = {}
for i, slot in ipairs(A.SLOT_ORDER) do ORDER_OF[slot] = i end
local function byGain(a, b)
    if (a.soon and 1 or 0) ~= (b.soon and 1 or 0) then return not a.soon end
    if a.gain ~= b.gain then return a.gain > b.gain end
    return a.name < b.name
end
local function bySlotThenGain(a, b)
    local oa, ob = ORDER_OF[a.slot] or 99, ORDER_OF[b.slot] or 99
    if oa ~= ob then return oa < ob end
    return byGain(a, b)
end
function A.ForMe()
    if not A.on then return EMPTY end
    if mine then return mine end
    if not makers then buildMakers() end
    local out = { bySlot = {}, list = {}, later = {}, pending = false, makers = 0 }
    local lvl = UnitLevel("player")
    for item, who in pairs(makers) do
        out.makers = out.makers + 1
        local v = verdict[item]
        if v == nil then
            local ok, r = pcall(judgeMine, item, who, lvl)
            if ok then v = r else v = false end
            if v ~= nil then verdict[item] = v end
        end
        if v == nil then
            out.pending = true
        elseif v and v.later then
            local slot = v.slot or 0
            local t = out.later[slot]
            if not t then t = {}; out.later[slot] = t end
            t[#t + 1] = v
        elseif v then
            out.list[#out.list + 1] = v
            local slot = v.slot or 0
            local t = out.bySlot[slot]
            if not t then t = {}; out.bySlot[slot] = t end
            t[#t + 1] = v
        end
    end
    table.sort(out.list, bySlotThenGain)
    for _, t in pairs(out.bySlot) do table.sort(t, byGain) end
    for _, t in pairs(out.later) do
        table.sort(t, function(a, b) if a.later ~= b.later then return a.later < b.later end return a.name < b.name end)
    end
    mine = out
    return out
end

-- ── On a crafter: is a piece an upgrade for the one crafting (0.1.877) ───
-- Asked: "it doesn't seem obvious when a craftable equipment is an upgrade
-- for the crafting character. it's great for alts, but i'm not seeing
-- "upgrade for YOU" anywhere". The professions window marked a recipe for
-- your OTHER characters only; what you could make for yourself was shown in
-- the character window alone (the Crafts tab, a disc on the slot). This is
-- the same judging as those (`judgeMine`), for one item, so the two windows
-- can't disagree: better than what is worn in its slot, usable by you, or
-- usable within AHEAD levels (`soon` = from which). A piece further off
-- than that is not an upgrade yet. nil: no, or not known yet (the game was
-- asked; the listeners are told when its answer comes).
local SELF = { { me = true } }
function A.ForSelf(item)
    if not A.on or not plainNum(item) then return nil end
    local v = selfVerdict[item]
    if v ~= nil then return v or nil end
    local ok, _, _, _, loc = pcall(C_Item.GetItemInfoInstant, item)
    if not ok or not (ns.EquipSlots and ns.EquipSlots[loc]) then selfVerdict[item] = false return nil end
    local okJ, r = pcall(judgeMine, item, SELF, UnitLevel("player"))
    if not okJ then r = false end
    if r == nil then return nil end
    if r and r.later then r = false end
    selfVerdict[item] = r
    return r or nil
end

-- ── On a crafter: who a piece would be an upgrade for ────────────────────
local function usableBy(ch, minLevel, classID, subID)
    if plainNum(minLevel) and minLevel > ch.l + AHEAD then return false end
    local soon = plainNum(minLevel) and minLevel > ch.l and minLevel or nil
    if classID == 4 and type(subID) == "number" then
        if subID >= 1 and subID <= 4 then
            if plainNum(ch.a) and subID > ch.a then return false end
        elseif subID == 6 then
            if not SHIELD[ch.c] then return false end
        elseif subID > 6 then
            return false
        end
    elseif classID == 2 then
        if TOOL[subID] then return false end
        if type(ch.w) == "table" then
            if not ch.w[subID] then return false end
        else
            local cw = CLASS_WEAPON[ch.c]
            if cw and not cw[subID] then return false end
        end
    end
    return true, soon
end
local gearAsked = {}
local function askGear(name, ch)
    waiting = true
    if gearAsked[name] then return end
    gearAsked[name] = true
    for _, link in pairs(ch.g) do
        local id = type(link) == "string" and tonumber(link:match("item:(%d+)"))
        if id then ask(id) end
    end
end
-- (0.1.813, asked with a screenshot of the cards in name order: "listed in
-- the comparisons, descending by level". Same level: by name.)
function A.UpgradeOrder(a, b)
    local la, lb = a.l or 0, b.l or 0
    if la ~= lb then return la > lb end
    return a.who < b.who
end
function A.ForAlts(item)
    if not A.on or not plainNum(item) then return nil end
    local v = altVerdict[item]
    if v ~= nil then return v or nil end
    local ok, _, _, _, loc = pcall(C_Item.GetItemInfoInstant, item)
    if not ok or not (ns.EquipSlots and ns.EquipSlots[loc]) then altVerdict[item] = false return nil end
    local book, myName = realmBook()
    if not book then return nil end
    local name, link, _, minLevel, _, _, classID, subID, bind = itemInfo(item)
    if not name then return nil end
    if bind == 1 then altVerdict[item] = false return nil end
    local list, pending = {}, false
    for altName, ch in pairs(book) do
        if altName ~= myName and type(ch) == "table" and type(ch.g) == "table" and plainStr(ch.c) and plainNum(ch.l) and sameSide(ch) then
            local can, soon = usableBy(ch, minLevel, classID, subID)
            -- (0.1.733, MinimalUIDB.altwhy: for a weapon, what was decided
            -- for each of the others, by class and level only: no names.)
            local function why(word)
                if classID ~= 2 or not MinimalUIDB then return end
                local t = MinimalUIDB.altwhy
                if type(t) ~= "table" then t = {}; MinimalUIDB.altwhy = t end
                local key = tostring(item) .. " (kind " .. tostring(subID) .. ", needs level " .. tostring(minLevel) .. ") for " .. ch.c .. " " .. ch.l
                if t[key] == nil then
                    local n = 0
                    for _ in pairs(t) do n = n + 1 end
                    if n >= 80 then return end
                end
                t[key] = word
            end
            if not can then
                why((plainNum(minLevel) and minLevel > ch.l + AHEAD) and "left out: more than " .. AHEAD .. " levels away"
                    or "left out: cannot hold this kind")
            end
            if can then
                local okJ, res, slot, gain = pcall(ns.JudgeUpgrade, link, ch)
                if not okJ then res = false end
                why(res == nil and "waiting for its gear to be read" or (res and ("upgrade, slot " .. tostring(slot) .. ", gain " .. tostring(gain))
                    or "not better than what is worn"))
                if res == nil then
                    pending = true
                    askGear(altName, ch)
                elseif res then
                    list[#list + 1] = { who = altName, c = ch.c, l = ch.l, slot = slot, soon = soon, gain = gain or 0,
                                        worn = slot and ch.g[slot] or nil, t = ch.t, link = link }
                end
            end
        end
    end
    table.sort(list, A.UpgradeOrder)
    if not pending then altVerdict[item] = #list > 0 and list or false end
    return #list > 0 and list or nil
end

-- How many of your other characters are on file with their gear (the
-- professions window only offers its filter when there is one).
function A.Others()
    if not A.on then return 0 end
    local book, myName = realmBook()
    local n = 0
    for name, ch in pairs(book or {}) do
        if name ~= myName and type(ch) == "table" and type(ch.g) == "table" and next(ch.g) and sameSide(ch) then n = n + 1 end
    end
    return n
end

-- Everyone on file, for the Roster tab: you first, then by level, then
-- by name. Each: { who, me, ch } (ch is the saved record itself: read it,
-- do not write to it).
function A.Roster()
    local out = {}
    if not A.on then return out end
    local book, myName = realmBook()
    for name, ch in pairs(book or {}) do
        if type(ch) == "table" then out[#out + 1] = { who = name, me = name == myName, ch = ch } end
    end
    table.sort(out, function(x, y)
        if x.me ~= y.me then return x.me end
        local lx, ly = x.ch.l or 0, y.ch.l or 0
        if lx ~= ly then return lx > ly end
        return x.who < y.who
    end)
    return out
end
-- Read this character now (the Roster tab asks when it is opened, so that
-- your own line is of this minute).
function A.ReadNow() pcall(snapshot, false, "roster tab") end

-- "3 days ago", for how old a character's last reading is.
function A.Ago(t)
    if not plainNum(t) then return "some time ago" end
    local d = time() - t
    if d < 3600 then return "within the hour" end
    if d < 86400 then return math.floor(d / 3600) .. " h ago" end
    local days = math.floor(d / 86400)
    return days .. (days == 1 and " day ago" or " days ago")
end
-- The "An upgrade for" list as cards in a tooltip (0.1.803; Tooltip.lua
-- ns.TipCards), one per character: level and name, when its gear was last
-- seen, then the slot, what it gains and from which level it may wear it.
-- Where cards can't be made the same is written as lines, as before.
A.TOO_LOW = { 0.93, 0.36, 0.33 } -- a level too low for the piece
function A.UpgradeCards(tip, list)
    -- (0.1.804, the player's word on the first cards: the class emblem
    -- between level and name; and no "from level 4": the character's own
    -- level in red says the piece is not for its level yet.)
    local cards = {}
    for i, a in ipairs(list) do
        local file, r, g, b
        if ns.ClassEmblem then file, r, g, b = ns.ClassEmblem(a.c) end
        cards[i] = { badge = a.l, badgeColor = a.soon and A.TOO_LOW or nil,
                     icon = file, iconColor = file and { r, g, b } or nil,
                     title = A.ClassHex(a.c) .. a.who .. "|r",
                     corner = "seen " .. A.Ago(a.t),
                     label = A.SlotName(a.slot),
                     body = ns.CompareWith and ns.CompareWith(a.link, a.worn) or nil }
    end
    if ns.TipCards and ns.TipCards(tip, cards) then return end
    for _, a in ipairs(list) do
        tip:AddLine(A.ClassHex(a.c) .. a.who .. "|r   " .. A.SlotName(a.slot)
            .. (a.soon and ("   |cffe0b060from level " .. a.soon .. "|r") or ""), 1, 1, 1)
        local line = ns.CompareWith and ns.CompareWith(a.link, a.worn)
        if line then tip:AddLine(line) end
        tip:AddLine("Level " .. a.l .. ", gear seen " .. A.Ago(a.t), 0.6, 0.6, 0.65)
    end
end
function A.ClassHex(c)
    local cc = c and RAID_CLASS_COLORS and RAID_CLASS_COLORS[c]
    if not cc then return "|cffdbdbe3" end
    return string.format("|cff%02x%02x%02x", cc.r * 255, cc.g * 255, cc.b * 255)
end

-- The body this character wears, as the game numbers it (0.1.675): what
-- another character of yours needs to stand a figure of this one up on its
-- full sheet (Inspect.lua), since no model here can be told a race and
-- sex. Measured the way the bestiary measures a creature's look: an unseen
-- model is shown you and asked what it drew. Kept as `di` (the body) and
-- `mf` (its model file). Not while a druid or shaman wears another shape.
local figFrame
local function measureFigure(tries)
    tries = tries or 0
    local book, name = realmBook(false)
    local me = book and book[name]
    if type(me) ~= "table" then
        if tries < 5 then C_Timer.After(10, function() pcall(measureFigure, tries + 1) end) end
        return
    end
    local _, cls = UnitClass("player")
    if cls == "DRUID" or cls == "SHAMAN" then
        local okF, form = pcall(GetShapeshiftForm)
        if not (okF and plainNum(form) and form == 0) then
            if tries < 20 then C_Timer.After(60, function() pcall(measureFigure, tries + 1) end) end
            return
        end
    end
    if not figFrame then
        local ok, m = pcall(CreateFrame, "PlayerModel", nil, UIParent)
        if not ok or not m then return end
        m:SetSize(4, 4)
        m:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 0, 0)
        m:SetAlpha(0)
        m:EnableMouse(false)
        figFrame = m
    end
    local m = figFrame
    local function say(str) if MinimalUIDB then MinimalUIDB.figdiag = str end end
    if type(m.GetDisplayInfo) ~= "function" then return say("own body: the model can not be asked") end
    m:Show()
    if not pcall(m.SetUnit, m, "player") then return say("own body: the model would not be shown you") end
    local n = 0
    local function read()
        n = n + 1
        local okD, d = pcall(m.GetDisplayInfo, m)
        local okM, mf = false, nil
        if type(m.GetModelFileID) == "function" then okM, mf = pcall(m.GetModelFileID, m) end
        local got = okD and plainNum(d) and d > 0
        if got then me.di = d end
        if okM and plainNum(mf) and mf > 0 then me.mf = mf end
        if got or n >= 8 then
            pcall(m.ClearModel, m)
            m:Hide()
            say("own body: number " .. (got and tostring(d) or "not had") .. ", model file " .. tostring(me.mf or "not had")
                .. ", race " .. tostring(me.ri) .. ", sex " .. tostring(me.sx))
        else
            C_Timer.After(0.5, read)
        end
    end
    C_Timer.After(0.5, read)
end

function A:OnInit(db)
    self.db = db
    A.on = true
    C_Timer.After(9, function() pcall(measureFigure, 0) end)
    mark("started", date and date("%H:%M:%S") or "yes")
    -- (0.1.812: what moves while you play is read as it changes, and the
    -- moments around leaving are looked at; see "Reading this character".)
    local GLANCE = { PLAYER_MONEY = "money", PLAYER_XP_UPDATE = "xp", UPDATE_EXHAUSTION = "rested",
                     PLAYER_UPDATE_RESTING = "rested", ZONE_CHANGED_NEW_AREA = "zone", PLAYER_REGEN_ENABLED = "fight over" }
    local LEAVE = { PLAYER_CAMPING = "camping", PLAYER_QUITING = "quitting", PLAYER_LEAVING_WORLD = "leaving world" }
    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "PLAYER_EQUIPMENT_CHANGED", "PLAYER_LEVEL_UP", "SKILL_LINES_CHANGED", "GET_ITEM_INFO_RECEIVED",
                         "PLAYER_LOGOUT" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    for e in pairs(GLANCE) do pcall(ev.RegisterEvent, ev, e) end
    for e in pairs(LEAVE) do pcall(ev.RegisterEvent, ev, e) end
    pcall(ev.RegisterEvent, ev, "PLAYER_ENTERING_WORLD")
    -- (0.1.974: a weapon in each hand, learned while playing. Which event
    -- says so on this game is not known; the spells' own is heard, and
    -- acted on only when the game's answer has changed.)
    pcall(ev.RegisterEvent, ev, "SPELLS_CHANGED")
    local dualWas = ns.DualWields and select(2, pcall(ns.DualWields)) or false
    local snapQueued = false
    ev:SetScript("OnEvent", function(_, e)
        if e == "GET_ITEM_INFO_RECEIVED" then
            if waiting then
                waiting = false
                if mine and mine.pending then mine = nil end
                fire()
            end
        elseif e == "SPELLS_CHANGED" then
            local okD, dual = false, false
            if ns.DualWields then okD, dual = pcall(ns.DualWields) end
            dual = okD and dual or false
            if dual == dualWas then return end
            dualWas = dual
            if not snapQueued then
                snapQueued = true
                C_Timer.After(1, function()
                    snapQueued = false
                    snap(false, "SPELLS_CHANGED")
                    wipe(verdict)
                    wipe(selfVerdict)
                    mine = nil
                    fire()
                end)
            end
        elseif GLANCE[e] then
            glanceSoon(GLANCE[e])
        elseif e == "PLAYER_ENTERING_WORLD" then
            away = false
        elseif e == "PLAYER_LOGOUT" then
            -- (a "/reload" comes through here with the character there,
            -- a real logout with it gone: the reading tells them apart)
            snap(false, "logout")
            pcall(noteLeave, "logout")
        elseif LEAVE[e] then
            -- (At once: there may be no later. You stand in the world
            -- while a logout counts down, so that is read; leaving the
            -- world is only looked at, and nothing is read from then
            -- until the world is entered again.)
            if e == "PLAYER_LEAVING_WORLD" then away = true else pcall(glance, LEAVE[e]) end
            pcall(noteLeave, LEAVE[e])
        elseif not snapQueued then
            snapQueued = true
            local change = e == "PLAYER_EQUIPMENT_CHANGED"
            C_Timer.After(1, function()
                snapQueued = false
                snap(change, e)
                wipe(verdict)
                wipe(selfVerdict)
                mine = nil
                fire()
            end)
        end
    end)
    -- (Asked again every ten seconds, six times at most, while the game
    -- has no name yet or the character is not there to be read.)
    local function loginRead(n)
        local got = snap(false, "login")
        pcall(noteLeave, "login")
        if got ~= true and n < 6 then C_Timer.After(10, function() loginRead(n + 1) end) end
    end
    C_Timer.After(6, function() loginRead(1) end)
end

-- /men alts: who is on file, and when each was last read.
ns.commands.alts = function(rest, raw)
    -- (0.1.1212) /men alts forget <name>: one character, a deleted one say.
    local word = type(raw) == "string" and raw:match("^%s*[Ff][Oo][Rr][Gg][Ee][Tt]%s+(%S.-)%s*$") or nil
    if word then
        local name = A.FindName(word)
        if not name then
            ns:Print("Alts: no character of that name on file for this realm.")
            return
        end
        local ok, why = A.Forget(name, "by the command")
        if ok then ns:Print("Alts: " .. name .. " was taken off the file.")
        else ns:Print("Alts: not done: " .. tostring(why) .. ".") end
        return
    end
    if rest == "forget" then
        local db = MinimalUIDB
        local _, realm = ident()
        if db and db.roster and realm then db.roster[realm] = nil end
        forget(true)
        pcall(snapshot, false, "forget")
        ns:Print("Alts: the characters on file for this realm were cleared. Each one is read again when you next play it.")
        return
    end
    local book, myName = realmBook()
    if not A.on or not book then
        ns:Print("Alts: nothing on file yet.", A.on and ("(" .. tostring(MinimalUIDB and MinimalUIDB.alttrail) .. ")") or "(switched off)")
        return
    end
    for name, ch in pairs(book) do
        if type(ch) == "table" then
            local profs = {}
            for prof, P in pairs(type(ch.p) == "table" and ch.p or {}) do
                local n = 0
                for _ in pairs(type(P) == "table" and type(P.r) == "table" and P.r or {}) do n = n + 1 end
                profs[#profs + 1] = prof .. " (" .. n .. " gear recipes)"
            end
            ns:Print(A.ClassHex(ch.c) .. name .. "|r" .. (name == myName and " (you)" or "") .. ": level " .. tostring(ch.l or "?")
                .. ", gear read " .. A.Ago(ch.t) .. (#profs > 0 and ("; " .. table.concat(profs, ", ")) or "; no recipes read"))
        end
    end
end
