local _, ns = ...
local CreateFrame = ns.CreateFrame
local T = ns.Theme

-- Quick Buff: out of combat, finds the next buff your class can give that
-- someone in your group (or you) is missing or about to lose, and offers it
-- on one pill button above the action bar. Click it (or its keybind) to cast;
-- it then moves on to the next one. One cast per click is a Blizzard rule.
--
-- Rules: a buff counts as "low" with under db.refresh minutes left (never
-- before 75% of a short buff has run). A weaker rank than your best counts
-- as missing (unless they're 10+ levels below you). A stronger one, or a cast
-- the game bounced ("more powerful spell"), counts as covered. Out-of-range
-- targets are skipped for 20 s. Group versions (Prayer of Fortitude...) are
-- used when db.groupMin people in one party need it and you have the reagent.
-- Combat and boss encounters: hidden (buffs are hidden from addons then, and
-- secure buttons can't retarget).

local QB = ns:NewModule("QuickBuff", { enabled = true, refresh = 2, groupMin = 3 })
local MEDIA = "Interface/AddOns/Meniscus/Media/"

BINDING_HEADER_MINIMALUI = "Meniscus"
_G["BINDING_NAME_CLICK MinimalUIQuickBuff:LeftButton"] = "Quick Buff (cast next buff)"

-- WHICH OF THE TWO LOOKS AFTER A BUFF (0.1.679, the player's rule: "let's
-- have a threshold for when one is chosen over the other"). The two had
-- begun to mix: Righteous Fury, half an hour long, sat among the rings,
-- and Battle Shout was in both.
--   under LONG_BUFF seconds   a ring (buildRecast, RECAST): something you
--                             recast all fight long, watched as it drains
--   LONG_BUFF or more         the Quick Buff pill (CLASS_BUFFS): put on
--                             between fights, offered when it is missing
--                             or nearly out
-- A buff goes in ONE of the two tables, by how long it lasts.
local LONG_BUFF = 300

-- self = only on you; any = alternatives (having any counts; best known is
-- cast); mana = mana users only; tank = tanks (or you when there's none);
-- group = the reagent version; optin = offered only once you have cast it
-- yourself on this character (see optedIn); starts = a family that never
-- ends, of which one is on at a time: any buff on you whose name begins so
-- is the buff being on, whatever its rank (see QB.Worn).
local CLASS_BUFFS = {
    PRIEST = {
        { name = "Power Word: Fortitude", group = "Prayer of Fortitude" },
        { name = "Divine Spirit", mana = true, group = "Prayer of Spirit" },
        { name = "Shadow Protection", group = "Prayer of Shadow Protection" },
        { name = "Inner Fire", self = true },
        { name = "Touch of Weakness", self = true },
        { name = "Shadowguard", self = true },
    },
    MAGE = {
        { name = "Arcane Intellect", mana = true, group = "Arcane Brilliance" },
        { name = "Armor", self = true, any = { "Mage Armor", "Ice Armor", "Frost Armor" } },
    },
    DRUID = {
        { name = "Mark of the Wild", group = "Gift of the Wild" },
        { name = "Thorns", tank = true },
    },
    SHAMAN = {
        { name = "Water Shield", self = true, any = { "Water Shield", "Lightning Shield" } },
        -- The weapon enchant: not a buff on you but on what you hold (see
        -- imbued). Whichever of them you cast last is the one offered.
        { name = "Weapon imbue", self = true, imbue = true,
          any = { "Windfury Weapon", "Flametongue Weapon", "Rockbiter Weapon", "Frostbrand Weapon" } },
    },
    WARLOCK = {
        { name = "Demon Armor", self = true, any = { "Demon Armor", "Demon Skin" } },
    },
    WARRIOR = {}, -- (Battle Shout lasts two minutes: a ring, by the rule above. It was here too until 0.1.679.)
    HUNTER = {
        { name = "Aspect of the Hawk", self = true, starts = "Aspect of the ",
          any = { "Aspect of the Hawk", "Aspect of the Monkey", "Aspect of the Cheetah", "Aspect of the Pack",
                  "Aspect of the Wild", "Aspect of the Beast", "Aspect of the Viper" } },
        { name = "Trueshot Aura", self = true },
    },
    -- (Blessings: see blessingFor. Righteous Fury, half an hour: here by
    -- the rule above, and only for a character that wants it.)
    PALADIN = { { name = "Righteous Fury", self = true, optin = true } },
}

-- Paladin blessings by role/class; the first one you know is used,
-- unless you have put another on them yourself (see BL, further down).
local BLESSINGS = {
    TANK = { "Blessing of Kings", "Blessing of Sanctuary", "Blessing of Might" },
    HEALER = { "Blessing of Wisdom", "Blessing of Kings" },
    WARRIOR = { "Blessing of Might" }, ROGUE = { "Blessing of Might" },
    DRUID = { "Blessing of Might", "Blessing of Wisdom" }, SHAMAN = { "Blessing of Might", "Blessing of Wisdom" },
    PALADIN = { "Blessing of Might", "Blessing of Wisdom" },
    HUNTER = { "Blessing of Wisdom", "Blessing of Might" },
}
local CASTER_BLESSINGS = { "Blessing of Wisdom", "Blessing of Might" }

-- ── Helpers ───────────────────────────────────────────────────────────────
local function secret(v) return issecretvalue ~= nil and issecretvalue(v) end -- never compare v itself
-- (0.1.787, in the error record: "attempt to call a nil value" where the
-- pill dims for lack of power. mapUp was written further down than its
-- first user, so that user saw nothing by the name. Named here, filled below.)
local mapUp
local function isTrue(v) return not secret(v) and v == true end
local function isFalse(v) return not secret(v) and v == false end

-- Spell info if you know it and it's castable (not passive); cached until
-- your spells change.
local knownCache = {}
local function known(name)
    if not name then return nil end
    local v = knownCache[name]
    if v == nil then
        v = false
        local ok, info = pcall(C_Spell.GetSpellInfo, name)
        if ok and info and info.spellID and not secret(info.spellID) then
            local k = C_SpellBook and C_SpellBook.IsSpellKnown and C_SpellBook.IsSpellKnown(info.spellID)
            if k == nil and IsSpellKnown then k = IsSpellKnown(info.spellID) end
            local passive = C_Spell.IsSpellPassive and C_Spell.IsSpellPassive(info.spellID)
            if k ~= false and passive ~= true then v = info end
        end
        knownCache[name] = v
    end
    return v or nil
end

local function rankOf(id)
    if not (C_Spell and C_Spell.GetSpellSubtext) then return nil end
    local ok, t = pcall(C_Spell.GetSpellSubtext, id)
    if ok and t and not secret(t) then return tonumber(t:match("%d+")) end
end

-- -1 = theirs is a weaker rank than your best, 1 = stronger, 0 = same/unknown
local function compareRank(theirID, name, u)
    if not theirID or secret(theirID) then return 0 end
    local mine = known(name)
    if not mine or mine.spellID == theirID then return 0 end
    local a, b = rankOf(theirID), rankOf(mine.spellID)
    if not a or not b or a == b then return 0 end
    if a < b then
        -- someone 10+ levels below you can't hold your best rank
        local tl, pl = UnitLevel(u), UnitLevel("player")
        if not secret(tl) and not secret(pl) and tl and pl and tl > 0 and tl < pl - 10 then return 0 end
        return -1
    end
    return 1
end

-- Rebuff threshold for a buff of duration d (seconds).
function QB:Threshold(d)
    local thr = (self.db and self.db.refresh or 2) * 60
    if d and d > 0 then thr = math.min(thr, d * 0.25) end
    return thr
end

local bounced, skipUntil = {}, {}

-- The same three answers for an aura already in hand.
function QB.StateOf(u, name, a)
    local e, d = a.expirationTime, a.duration
    if secret(e) or secret(d) then return "ok" end
    local cmp = compareRank(a.spellId, name, u)
    if cmp < 0 then return "missing" end
    if not e or e == 0 or cmp > 0 then return "ok" end
    return (e - GetTime() > QB:Threshold(d)) and "ok" or "low"
end

-- "ok" (has it, enough time left), "low", or "missing"
local function auraState(u, name)
    local b = bounced[u]
    if b and b[name] then
        if b[name] > GetTime() then return "ok" end
        b[name] = nil
    end
    local ok, a = pcall(C_UnitAuras.GetAuraDataBySpellName, u, name, "HELPFUL")
    if not ok or not a then return "missing" end
    return QB.StateOf(u, name, a)
end

local function namesOf(buff)
    if buff.any then return buff.any end
    buff.own = buff.own or { buff.name }
    return buff.own
end

-- ── A BUFF THAT IS ON, HOWEVER THE GAME NAMES IT (0.1.851) ───────────────
-- Reported by a tester on a hunter: "Aspect of the Hawk is popping up a
-- quickbuff while it's already active". There is no record from that
-- machine, so WHICH of these it was is NOT KNOWN; they are what reading
-- found that could do it, and all are closed:
--   * out of a fight the buff was asked for by its exact name and its rank
--     then read from the spell's small print: an older rank cast from a
--     bar, a buff that is another spell than the one cast, or an aspect
--     the list does not name, all read as "missing";
--   * in a fight (SELF BUFF IN A FIGHT, below) the game is given spell
--     NUMBERS: the best rank of each name, and whatever number the buff
--     was seen to carry, which was looked for only when your buffs
--     changed, out of a fight, after the pill was made, and forgotten at
--     every reload. An aspect never ends: log in wearing one, walk into a
--     fight, and nothing had changed to look at.
-- So: a buff of a family (buff.starts) is on if anything on you bears the
-- family's name, at any rank, or the game's stance bar says so; and the
-- numbers are looked for by walking your buffs (not by exact name), also
-- as the pill is made and as a fight begins, and are kept in the saved
-- file (MinimalUIDB.selfIDs: spell numbers, nothing of anyone's).
-- MinimalUIDB.selfdiag says, once a session for each buff, what was on
-- you when the pill asked for it, and when the family rule is what kept
-- it quiet: READ IT if this is reported again ("/men bug" carries it).
local function inList(list, v)
    for _, x in ipairs(list) do if x == v then return true end end
    return false
end
local function ofFamily(buff, nm)
    local st = buff.starts
    return (st and nm:sub(1, #st) == st) or inList(namesOf(buff), nm)
end
-- How many of u's buffs are this one (by any of its names, or its
-- family's); out, if given, takes their spell numbers.
function QB.Worn(u, buff, out)
    local n = 0
    if not (C_UnitAuras and type(C_UnitAuras.GetAuraDataByIndex) == "function") then return n end
    for i = 1, 60 do
        local ok, a = pcall(C_UnitAuras.GetAuraDataByIndex, u, i, "HELPFUL")
        if not ok or type(a) ~= "table" or secret(a) then break end
        local nm = a.name
        if type(nm) == "string" and not secret(nm) and ofFamily(buff, nm) then
            n = n + 1
            local id = a.spellId
            if out and type(id) == "number" and not secret(id) then out[id] = true end
        end
    end
    return n
end
-- The game's stance bar: is one of the family the active stance? (Not
-- seen on this game for a hunter; asked because it costs nothing.)
local function stanceOn(buff)
    if not buff.starts or type(GetNumShapeshiftForms) ~= "function" or type(GetShapeshiftFormInfo) ~= "function" then return false end
    local ok, n = pcall(GetNumShapeshiftForms)
    if not ok or type(n) ~= "number" or secret(n) then return false end
    for i = 1, n do
        local ok2, _, active, _, id = pcall(GetShapeshiftFormInfo, i)
        if ok2 and isTrue(active) and type(id) == "number" and not secret(id) then
            local ok3, nm = pcall(C_Spell.GetSpellName, id)
            if ok3 and type(nm) == "string" and not secret(nm) and nm:sub(1, #buff.starts) == buff.starts then return true end
        end
    end
    return false
end
local selfNoted = {}
local function auraLine(a)
    local id, e = a.spellId, a.expirationTime
    local s = tostring(a.name)
    if type(id) == "number" and not secret(id) then s = s .. " #" .. id .. " rank " .. tostring((rankOf(id))) else s = s .. " #?" end
    if secret(e) then return s .. ", end hidden" end
    if type(e) ~= "number" or e == 0 then return s .. ", no end" end
    return s .. string.format(", %.0f s left", e - GetTime())
end
-- What was on you of a buff's kind (once a session for each buff and why).
function QB.SelfNote(buff, spell, why)
    why = why or "asked for"
    local key = buff.name .. "|" .. why
    if selfNoted[key] or type(MinimalUIDB) ~= "table" then return end
    selfNoted[key] = true
    local log = MinimalUIDB.selfdiag
    if type(log) ~= "table" or log.v ~= ns.version then
        log = { v = ns.version }
        MinimalUIDB.selfdiag = log
    end
    if #log >= 16 then return end
    local mine = known(spell)
    local word = spell:match("(%S+)$") or spell
    local near, all, hid = {}, 0, 0
    for i = 1, 60 do
        local ok, a = pcall(C_UnitAuras.GetAuraDataByIndex, "player", i, "HELPFUL")
        if not ok or type(a) ~= "table" or secret(a) then break end
        all = all + 1
        local nm = a.name
        if type(nm) ~= "string" or secret(nm) then
            hid = hid + 1
        elseif #near < 6 and (ofFamily(buff, nm) or nm:find(word, 1, true)) then
            near[#near + 1] = auraLine(a)
        end
    end
    log[#log + 1] = (why .. " " .. spell .. " (yours: #" .. tostring(mine and mine.spellID) .. " rank "
        .. tostring(mine and rankOf(mine.spellID)) .. "); on you of its kind: "
        .. (#near > 0 and table.concat(near, "; ") or "nothing") .. "; " .. all .. " buffs read, " .. hid
        .. " with the name hidden; stance bar says " .. tostring(stanceOn(buff))):sub(1, 400)
end
-- ── end of a buff that is on ──────────────────────────────────────────────

-- Covered if any alternative (or the group version) is fine.
-- Is your weapon enchanted, with more left on it than the rebuff time?
-- (Yes also when it can't be told, or when you hold no weapon to enchant.)
-- (Never offered, reported for Rockbiter Weapon, 0.1.758-759. Read from
-- the record: all three of the game's functions answer here, the old
-- GetWeaponEnchantInfo too, so the first theory (a missing function) was
-- wrong. The cause was the stone: see below.)
-- has (true, false, or nil when it can't be told), seconds left
local function enchantLeft()
    -- (0.1.759, seen in game: a weapon here can carry a stone's enchant
    -- AND a shaman's at once, "Weighted +2" beside "Rockbiter 1". A stone
    -- must not count as your imbue, so the list that says which kind each
    -- is gets asked first, and only the imbue kind counts where it says.)
    if C_Item and type(C_Item.GetWeaponEnchantInfo) == "function" then
        local ok, list = pcall(C_Item.GetWeaponEnchantInfo, 0) -- (0: the main hand)
        if ok and type(list) == "table" and not secret(list) then
            local IMBUE = Enum and Enum.ItemEnchantType and Enum.ItemEnchantType.Imbue
            local any, anyLeft = false, nil
            for _, e in pairs(list) do
                if type(e) == "table" and isTrue(e.hasEnchant) then
                    local ms = e.timeLeft
                    local left = (type(ms) == "number" and not secret(ms)) and ms / 1000 or nil
                    local kind = e.enchantType
                    if IMBUE and type(kind) == "number" and not secret(kind) then
                        if kind == IMBUE then return true, left end
                    else
                        any, anyLeft = true, left
                    end
                end
            end
            if any then return true, anyLeft end
            return false
        end
    end
    local P = C_PaperDollInfo
    if P and type(P.GetTemporaryEnchantmentInfo) == "function" then
        local ok, info = pcall(P.GetTemporaryEnchantmentInfo, 16)
        if ok and not secret(info) then
            if type(info) ~= "table" then return false end
            local ms = info.remainingTimeMs
            return true, (type(ms) == "number" and not secret(ms)) and ms / 1000 or nil
        end
    end
    if type(GetWeaponEnchantInfo) == "function" then
        local ok, has, ms = pcall(GetWeaponEnchantInfo)
        if ok and not secret(has) then
            if not has then return false end
            return true, (type(ms) == "number" and not secret(ms)) and ms / 1000 or nil
        end
    end
    return nil
end
local function imbued()
    if not GetInventoryItemLink("player", 16) then return true end
    local has, left = enchantLeft()
    if has == nil then return true end
    if not has then return false end
    if not left then return true end
    -- How long the enchant lasts is not told, only what is left: the most
    -- ever seen left stands for its length (kept per enchant), so a short
    -- one is not asked for again when it has only just gone on.
    local db, long = QB.db, nil
    if db and db.imbue then
        if type(db.imbueSecs) ~= "table" then db.imbueSecs = {} end
        long = db.imbueSecs[db.imbue]
        if type(long) ~= "number" or left > long then
            long = left
            db.imbueSecs[db.imbue] = left
        end
    end
    return left > QB:Threshold(long)
end
local function covered(u, buff)
    if buff.imbue then return imbued() end
    for _, n in ipairs(namesOf(buff)) do
        if auraState(u, n) == "ok" then return true end
    end
    if buff.group and auraState(u, buff.group) == "ok" then return true end
    -- (0.1.851) One of a family that never ends: any of them on you is it.
    if buff.starts and (QB.Worn(u, buff) > 0 or (u == "player" and stanceOn(buff))) then
        pcall(QB.SelfNote, buff, buff.name, "kept quiet by the family rule:")
        return true
    end
    return false
end

local function bestSpell(buff)
    -- A weapon imbue: the one you chose last time, if you still know it.
    if buff.imbue and QB.db and QB.db.imbue then
        local info = known(QB.db.imbue)
        if info then return QB.db.imbue, info end
    end
    for _, n in ipairs(namesOf(buff)) do
        local info = known(n)
        if info then return n, info end
    end
end

local function canReceive(u)
    if not isTrue(UnitExists(u)) then return false end
    if skipUntil[u] and skipUntil[u] > GetTime() then return false end
    if u ~= "player" and isFalse(UnitIsVisible(u)) then return false end
    if isFalse(UnitIsConnected(u)) then return false end
    if isTrue(UnitIsDeadOrGhost(u)) then return false end
    -- someone fighting: their buffs are hidden, they'd all look missing
    if u ~= "player" and isTrue(UnitAffectingCombat(u)) then return false end
    if u ~= "player" then
        local inRange, checked = UnitInRange(u)
        if isTrue(checked) and isFalse(inRange) then return false end
    end
    return true
end

local rangeCache = {}
local function inSpellRange(spell, u)
    if u == "player" then return true end
    if UnitDistanceSquared then
        local d, checked = UnitDistanceSquared(u)
        if not secret(d) and isTrue(checked) and type(d) == "number" then
            local r = rangeCache[spell]
            if not r then
                local info = known(spell)
                r = info and not secret(info.maxRange) and info.maxRange
                if not r or r <= 0 then r = 30 end
                rangeCache[spell] = r
            end
            if d > r * r then return false end
        end
    end
    if C_Spell and C_Spell.IsSpellInRange then
        local ok, r = pcall(C_Spell.IsSpellInRange, spell, u)
        if ok and isFalse(r) then return false end
    end
    return true
end

local PARTY, SELF = { "player", "party1", "party2", "party3", "party4" }, { "player" }
local raidList = {}
local function groupUnits()
    if not isTrue(IsInRaid()) then return PARTY end
    local n = GetNumGroupMembers()
    if secret(n) then n = 40 end
    wipe(raidList)
    for i = 1, math.min(n, 40) do raidList[i] = "raid" .. i end
    return raidList
end

local function subgroupOf(u)
    local i = u:match("^raid(%d+)$")
    if i then
        local _, _, sub = GetRaidRosterInfo(tonumber(i))
        if not secret(sub) and sub then return sub end
    end
    return 0
end

local function isYou(u)
    if u == "player" then return true end
    local ok, same = pcall(UnitIsUnit, u, "player")
    return ok and isTrue(same)
end

local function role(u)
    local r = UnitGroupRolesAssigned(u)
    return not secret(r) and r or nil
end

local tankCache
local function groupHasTank()
    if tankCache == nil then
        tankCache = false
        for _, u in ipairs(groupUnits()) do
            if role(u) == "TANK" then tankCache = true break end
        end
    end
    return tankCache
end

local function wants(buff, u)
    if buff.mana then
        local p = UnitPowerType(u)
        if not secret(p) and p ~= 0 then return false end
    end
    if buff.tank then
        if role(u) ~= "TANK" and not (isYou(u) and not groupHasTank()) then return false end
    end
    return true
end

-- Buffs you have said not to offer (db.skip[name], set on the Quick Buff
-- settings): the pill never asks for them, whoever is missing them.
local function skipped(name)
    local s = QB.db and QB.db.skip
    return s and s[name] or false
end
-- A buff you want in one role and not in another (a tank's Righteous
-- Fury) is offered only to a character that has asked for it, and the
-- asking is CASTING it once (the player's idea, 2026-11-25; first built as
-- a ring that stayed, 0.1.667). It stops being offered when you click the
-- buff off with time still on it, or switch "Offer ..." off in the
-- settings. Kept per character in MinimalUIDB.keepBuff.
local function optedIn(name)
    local db = MinimalUIDB
    local t = db and type(db.keepBuff) == "table" and db.keepBuff[ns:CharKey()]
    return type(t) == "table" and t[name] and true or false
end
-- The buffs the pill can offer this character: for the settings list.
function QB.Offered()
    local out, seen = {}, {}
    local _, cls = UnitClass("player")
    local function add(n) if n and not seen[n] then seen[n] = true; out[#out + 1] = n end end
    for _, b in ipairs(CLASS_BUFFS[cls or ""] or {}) do add(b.name) end
    if cls == "PALADIN" then
        for _, list in pairs(BLESSINGS) do for _, n in ipairs(list) do add(n) end end
        for _, n in ipairs(CASTER_BLESSINGS) do add(n) end
    end
    return out
end

local function blessingFor(u)
    local r = role(u)
    local list
    if r == "TANK" or r == "HEALER" then
        list = BLESSINGS[r]
    else
        local _, cls = UnitClass(u)
        if secret(cls) then return nil end
        list = BLESSINGS[cls or ""] or CASTER_BLESSINGS
    end
    for _, n in ipairs(list) do if known(n) and not skipped(n) then return n end end
end

-- WHAT YOU PUT ON SOMEONE IS WHAT IS KEPT ON THEM (0.1.847). Reported: "i
-- cast Blessing of Wisdom on myself and it is reminding me to cast
-- Blessing of Might with my quickbuff". The table above was the only word
-- on which blessing someone gets, and nothing looked at what you had put
-- there yourself. Now, for each one in the group:
--   a blessing of YOURS is on them    it is your choice for them: nothing
--                                     else is offered, and it is the one
--                                     offered again as it runs low
--   none of yours is on them          the one you last put on them (you:
--                                     kept per character in the saved
--                                     file; others: by GUID, this session
--                                     only), else the table's
-- So the way to change what Quick Buff keeps on someone is to cast the
-- other one on them once. As with the weapon enchant and the seals: the
-- one you cast last is the one that is asked for.
--   * "yours" is the game's word: auras asked for with the PLAYER filter,
--     less any it marks as not from you (isFromPlayerOrPlayerPet, seen
--     filled on this client in a probe of 2026-11).
--   * a SHORT blessing of yours (under LONG_BUFF; Protection, Freedom and
--     the like, where the game has them) is no choice, but nothing is
--     offered over it either: in the classic game a paladin's second
--     blessing replaces the first, and whether that holds HERE is not
--     known. It is gone in seconds, and then the pill asks.
--   * a "Greater Blessing of X" of yours counts as X.
-- Nothing here says a paladin may hold only one blessing on someone: two
-- long ones of yours on one unit are both left alone, and the one running
-- low is the one offered.
local BL = { choice = {}, said = {} }
QB.Bless = BL
function BL.Note(what)
    local db = MinimalUIDB
    if type(db) ~= "table" then return end
    if type(db.blessdiag) ~= "table" then db.blessdiag = {} end
    db.blessdiag[what] = (db.blessdiag[what] or 0) + 1
end
function BL.Once(what) -- (once a session: the scan runs twice a second)
    if BL.said[what] then return end
    BL.said[what] = true
    BL.Note(what)
end
function BL.Plain(name) return (name:gsub("^Greater ", "")) end
-- Your own blessings on u: is there any, the long one that is your choice
-- (its plain name), and the one to cast again if one is running low.
function BL.Mine(u)
    local U = C_UnitAuras
    if not (U and type(U.GetAuraDataByIndex) == "function") then return false end
    local any, long, low = false, nil, nil
    for i = 1, 40 do
        local ok, a = pcall(U.GetAuraDataByIndex, u, i, "HELPFUL|PLAYER")
        if not ok then BL.Once("asking for your own auras raised: " .. tostring(a):sub(1, 80)) break end
        if type(a) ~= "table" then break end
        if i == 1 then BL.Once("the game lists auras when asked for yours alone") end
        local name, mine = a.name, a.isFromPlayerOrPlayerPet
        if not secret(name) and type(name) == "string" and name:find("Blessing of ", 1, true) then
            if not secret(mine) and mine == false then
                BL.Once("asked for yours alone, and the game handed over one it says is not yours")
            else
                any = true
                local d = a.duration
                if not secret(d) and type(d) == "number" and d > 0 and d < LONG_BUFF then
                    BL.Once("a short blessing of yours: no choice, and nothing offered over it")
                else
                    local plain = BL.Plain(name)
                    long = long or plain
                    local st = QB.StateOf(u, name, a)
                    local bo = bounced[u] and bounced[u][plain] -- (the game said a stronger one is on them)
                    if st ~= "ok" and not low and not (bo and bo > GetTime()) then low = plain end
                end
            end
        end
    end
    return any, long, low
end
local function blessBook()
    local db = MinimalUIDB
    if type(db) ~= "table" then return nil end
    if type(db.blessKeep) ~= "table" then db.blessKeep = {} end
    return db.blessKeep
end
local function guidOf(u)
    local ok, g = pcall(UnitGUID, u)
    if ok and not secret(g) and type(g) == "string" then return g end
end
-- The one you last put on u, if you still know it and have not said never.
function BL.Chosen(u)
    local n
    if isYou(u) then
        local book = blessBook()
        n = book and book[ns:CharKey()]
    else
        local g = guidOf(u)
        n = g and BL.choice[g]
    end
    if type(n) == "string" and known(n) and not skipped(n) then return n end
end
function BL.Remember(u, name)
    if isYou(u) then
        local book = blessBook()
        if not book then return end
        local key = ns:CharKey()
        if book[key] == name then return end
        local was = book[key] or blessingFor(u)
        book[key] = name
        BL.Note("kept on you: " .. name)
        if was ~= name then
            ns:Print("Quick Buff will keep " .. name .. " on you: it is the blessing you cast on yourself. Cast another on yourself to change that.")
        end
    else
        local g = guidOf(u)
        if g and BL.choice[g] ~= name then
            BL.choice[g] = name
            BL.Note("kept on a group member: " .. name)
        end
    end
end
-- What to cast on u, or nil.
function BL.For(u)
    local any, long, low = BL.Mine(u)
    if long then BL.Remember(u, long) end
    if any then
        if low and known(low) and not skipped(low) then return low end
        return nil
    end
    local b = BL.Chosen(u) or blessingFor(u)
    if b and auraState(u, b) ~= "ok" then return b end
end

-- ── Scan ──────────────────────────────────────────────────────────────────
local nextCast, count = nil, 0
local slot = {}
local function offer(spell, unit, icon, isGroup)
    count = count + 1
    if nextCast then return end
    slot.spell, slot.unit, slot.icon, slot.group = spell, unit, icon, isGroup
    nextCast = slot
end

local byGroup = {}
local function scan()
    nextCast, count, tankCache = nil, 0, nil
    if isTrue(UnitIsDeadOrGhost("player")) then return end
    local _, cls = UnitClass("player")
    if cls == "PALADIN" then
        for _, u in ipairs(groupUnits()) do
            local b = canReceive(u) and BL.For(u)
            if b and inSpellRange(b, u) then
                offer(b, u, known(b).iconID)
            end
        end
    end
    for _, buff in ipairs(CLASS_BUFFS[cls] or {}) do
        local spell, info = bestSpell(buff)
        if spell and not skipped(buff.name) and (not buff.optin or optedIn(buff.name)) then
            for k in pairs(byGroup) do wipe(byGroup[k]) end
            local need = {}
            for _, u in ipairs(buff.self and SELF or groupUnits()) do
                if canReceive(u) and inSpellRange(spell, u) and wants(buff, u) and not covered(u, buff) then
                    table.insert(need, u)
                    local g = subgroupOf(u)
                    byGroup[g] = byGroup[g] or {}
                    table.insert(byGroup[g], u)
                end
            end
            -- Group version when enough of one party needs it (and you have the reagent).
            local done = {}
            local gInfo = buff.group and known(buff.group)
            local usable = gInfo and (not C_Spell.IsSpellUsable or C_Spell.IsSpellUsable(buff.group) ~= false)
            if usable then
                for _, list in pairs(byGroup) do
                    if #list >= QB.db.groupMin then
                        offer(buff.group, list[1], gInfo.iconID, true)
                        for _, u in ipairs(list) do done[u] = true end
                    end
                end
            end
            if buff.self and not buff.imbue and need[1] then pcall(QB.SelfNote, buff, spell) end
            for _, u in ipairs(need) do
                if not done[u] then offer(spell, u, info.iconID) end
            end
        end
    end
end

-- ── Button ────────────────────────────────────────────────────────────────
local btn
local W, H = 200, 25 -- starting size; width follows the content
local ARROW_W = 12

local function shortName(spell)
    return (spell or ""):gsub("^Blessing of ", ""):gsub("^Power Word: ", ""):gsub("^Prayer of ", "")
end

-- A pill of any width: two round caps (circle mask) joined by a flat band,
-- drawn as a hairline rim layer under a fill layer. Returns the layer frame.
local CIRCLE = "Interface/CharacterFrame/TempPortraitAlphaMask"
local function pillLayer(parent, level, inset, r, g, b, a)
    local f = CreateFrame("Frame", nil, parent)
    f:SetAllPoints()
    f:SetFrameLevel(level)
    local d = H - inset * 2
    -- Each cap texture covers only the outer half of its circle mask, so it
    -- never overlaps the band (overlaps drew the translucent fill twice).
    local function cap(point, x)
        local m = f:CreateMaskTexture()
        m:SetTexture(CIRCLE, "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
        m:SetSize(d, d)
        m:SetPoint(point, x, 0)
        local t = f:CreateTexture(nil, "BACKGROUND")
        t:SetSize(d / 2, d)
        t:SetPoint(point, x, 0)
        t:SetColorTexture(r, g, b, a)
        t:AddMaskTexture(m)
        return t
    end
    f.parts = { cap("LEFT", inset), cap("RIGHT", -inset) }
    local band = f:CreateTexture(nil, "BACKGROUND")
    band:SetPoint("TOPLEFT", H / 2, -inset)
    band:SetPoint("BOTTOMRIGHT", -H / 2, inset)
    band:SetColorTexture(r, g, b, a)
    table.insert(f.parts, band)
    function f:SetColor(nr, ng, nb, na) for _, t in ipairs(self.parts) do t:SetColorTexture(nr, ng, nb, na) end end
    return f
end

-- ── The light that crosses the pill ───────────────────────────────────────
-- A soft bar of light sweeping left to right every few seconds, as on the
-- skill-up pills, under the text, and seen only inside the pill, a little
-- inside its rim (ns.PillLight, Theme.lua: one rectangular window cut it off
-- straight inside each round end, reported on 0.1.831).
-- Returns the function that places the light for a time.
local SHEEN_EVERY, SHEEN_TIME, SHEEN_W, SHEEN_IN = 4.2, 1.9, 130, 2
local function pillShine(btn, level)
    local place = ns.PillLight(btn, H, SHEEN_IN, level, SHEEN_W, H * 3)
    return function(time)
        local k = (time % SHEEN_EVERY) / SHEEN_TIME
        if k >= 1 then place(nil) return end
        local e = k * k * (3 - 2 * k)
        -- from wholly off the left end to wholly off the right one
        place(-(SHEEN_W / 2 + 5) + (btn:GetWidth() + SHEEN_W + 10) * e, 0.85 * math.sin(k * math.pi))
    end
end
-- ── end of the light that crosses the pill ────────────────────────────────

local function buildButton()
    btn = CreateFrame("Button", "MinimalUIQuickBuff", UIParent, "SecureActionButtonTemplate")
    btn:SetSize(W, H)
    btn:RegisterForClicks("AnyDown", "AnyUp")
    -- HIGH: Blizzard's (invisible) pet/stance bar containers sit in MEDIUM
    -- around here and were swallowing the mouse over most of the pill.
    btn:SetFrameStrata("HIGH")
    local base = btn:GetFrameLevel()

    -- rim (accent, pulsing so it's noticed) under the fill: only its edge shows
    local rim = pillLayer(btn, base + 1, 0, T.accent[1], T.accent[2], T.accent[3], 1)
    local fill = pillLayer(btn, base + 2, 1.5, 0.06, 0.06, 0.07, 0.97)
    local ag = rim:CreateAnimationGroup()
    local a = ag:CreateAnimation("Alpha")
    a:SetFromAlpha(1); a:SetToAlpha(0.35); a:SetDuration(1.8); a:SetSmoothing("IN_OUT")
    ag:SetLooping("BOUNCE")
    ag:Play()
    btn.fillLayer = fill

    -- Hard to miss, in the addon's own way: light through a lens. Behind
    -- the pill lie three copies of its shape in red, green and blue light.
    -- Exactly behind it they can't be seen; pulled apart sideways they show
    -- as coloured edges at its two ends, red one side and blue the other.
    --   * When a buff is first offered the pill flashes white and the
    --     colours start wide, then snap in (as the level-up card does).
    --   * While it waits they rest a little apart, a clear fringe all
    --     round, and every two seconds they swing out and back, like a
    --     lens refocusing.
    --   * Round all of it, a white halo, like the glow round a planet's
    --     edge: brightest against the pill and thinning outward, breathing
    --     slowly, with a ring of light travelling out through it again and
    --     again.
    if QB.db.prism ~= false then
        -- (Pale tints, a short way apart and faint: the fringe should read
        -- as light catching an edge, not as a red side and a blue side.)
        local PRISM = { { 1.00, 0.66, 0.72, -1 }, { 0.70, 1.00, 0.80, 0 }, { 0.68, 0.78, 1.00, 1 } }
        local REST, WIDE, SWING, EVERY = 1.4, 11, 5, 2.0
        local FRINGE, FRINGE_UP = 0.30, 0.22 -- its light at rest, and what a swing adds
        local HALO = { { 2, 0.26 }, { 4, 0.20 }, { 7, 0.14 }, { 11, 0.09 }, { 16, 0.05 }, { 22, 0.03 } } -- reach, light
        local WAVE = 1.4 -- seconds for the travelling ring to cross the halo
        local lights = {}
        for i, c in ipairs(PRISM) do
            local holder = CreateFrame("Frame", nil, btn)
            holder:SetFrameLevel(base)
            -- (A little larger than the pill, so they edge it all round.)
            local layer = pillLayer(holder, base, -2, c[1], c[2], c[3], 1)
            for _, t in ipairs(layer.parts) do t:SetBlendMode("ADD") end
            lights[i] = { holder = holder, dir = c[4] }
        end
        local halo = {}
        for i, hdef in ipairs(HALO) do
            local layer = pillLayer(btn, base, -hdef[1], 1, 1, 1, 1)
            for _, tx in ipairs(layer.parts) do tx:SetBlendMode("ADD") end
            layer:SetAlpha(hdef[2])
            halo[i] = { layer = layer, a = hdef[2] }
        end
        local function glow(time, boost)
            local breathe = 0.78 + 0.22 * math.sin(time * 2.4)
            local at = (time % WAVE) / WAVE * (#halo + 2) - 0.5
            for i, h in ipairs(halo) do
                local d = math.abs(i - at)
                local ring = d < 1.3 and (1 - d / 1.3) * 0.10 * (1 - (i - 1) / #halo * 0.55) or 0
                h.layer:SetAlpha(math.min(1, (h.a * breathe + ring) * boost))
            end
        end
        -- A reflection that crosses the pill (pillShine, above).
        local sweep = pillShine(btn, base + 3)
        -- A star coming round from behind a planet: a bright point on the
        -- pill's edge, half hidden behind it, with its light running along
        -- the curve of the edge to both sides and thinning out, red at one
        -- tip and blue at the other. It travels slowly round the pill, and
        -- swells and settles as it goes. (A chain of soft spots placed
        -- along the outline, which is what lets the light follow the round
        -- ends; a little of it spills over the front as glare.)
        local LAP, STEP, ARMS = 7.0, 6.5, 8
        local starF = CreateFrame("Frame", nil, btn)
        starF:SetFrameLevel(base)
        starF:SetAllPoints()
        local beads = {}
        for k = -ARMS, ARMS do
            local tx = starF:CreateTexture(nil, "ARTWORK")
            tx:SetTexture(MEDIA .. "spot.tga")
            tx:SetBlendMode("ADD")
            local far = math.abs(k) / ARMS
            -- White at the star, toward red on one arm and blue on the other.
            local tint = far * 0.4
            if k < 0 then tx:SetVertexColor(1, 1 - tint * 0.8, 1 - tint * 0.7)
            elseif k > 0 then tx:SetVertexColor(1 - tint, 1 - tint * 0.6, 1)
            else tx:SetVertexColor(1, 1, 1) end
            beads[#beads + 1] = { tx = tx, k = k, far = far }
        end
        local glareF = CreateFrame("Frame", nil, btn)
        glareF:SetFrameLevel(base + 5)
        glareF:SetAllPoints()
        local glare = glareF:CreateTexture(nil, "OVERLAY")
        glare:SetTexture(MEDIA .. "spot.tga")
        glare:SetBlendMode("ADD")
        -- A point on the pill's outline, s pixels along it from the top-left
        -- going clockwise (top edge, right end, bottom edge, left end).
        local function onEdge(s, w)
            local r = H / 2
            local L = math.max(w - 2 * r, 0)
            local arc = math.pi * r
            local P = 2 * L + 2 * arc
            s = s % P
            if s < L then return -L / 2 + s, r end
            s = s - L
            if s < arc then
                local th = math.pi / 2 - s / r
                return L / 2 + r * math.cos(th), r * math.sin(th)
            end
            s = s - arc
            if s < L then return L / 2 - s, -r end
            s = s - L
            local th = -math.pi / 2 - s / r
            return -L / 2 + r * math.cos(th), r * math.sin(th)
        end
        local function star(time, boost)
            local w = btn:GetWidth()
            local P = 2 * math.max(w - H, 0) + math.pi * H
            local s0 = (time / LAP % 1) * P
            local swell = 0.5 + 0.5 * math.sin(time * 2.1)       -- 0..1
            local reach = STEP * (0.55 + 0.75 * swell)
            local bright = math.min(0.75, (0.30 + 0.25 * swell) * boost)
            for _, b in ipairs(beads) do
                local x, y = onEdge(s0 + b.k * reach, w)
                local size = b.k == 0 and (18 + 6 * swell) or (18 - 10 * b.far)
                b.tx:SetSize(size, size)
                b.tx:ClearAllPoints()
                b.tx:SetPoint("CENTER", btn, "CENTER", x, y)
                -- (The white middle is the dimmest part now; the coloured
                -- arms carry further.)
                b.tx:SetAlpha(bright * (b.k == 0 and 0.8 or (1 - b.far) ^ 0.9 * 1.25))
            end
            local gx, gy = onEdge(s0, w)
            local gs = 26 + 12 * swell
            glare:SetSize(gs, gs)
            glare:ClearAllPoints()
            glare:SetPoint("CENTER", btn, "CENTER", gx, gy)
            glare:SetAlpha(math.min(0.3, (0.06 + 0.08 * swell) * boost))
        end
        local white = pillLayer(btn, base + 5, 0, 1, 1, 1, 1)
        for _, t in ipairs(white.parts) do t:SetBlendMode("ADD") end
        white:SetAlpha(0)
        local function spread(pull, alpha)
            for _, l in ipairs(lights) do
                local dx, dy = l.dir * pull, -l.dir * pull * 0.22
                l.holder:ClearAllPoints()
                l.holder:SetPoint("TOPLEFT", btn, "TOPLEFT", dx, dy)
                l.holder:SetPoint("BOTTOMRIGHT", btn, "BOTTOMRIGHT", dx, dy)
                l.holder:SetAlpha(alpha)
            end
        end
        local fx = CreateFrame("Frame", nil, btn)
        local t, since = 0, 0
        -- Everything here runs on one clock, at half speed: unhurried.
        local PACE = 0.5
        local owed = 0
        fx:SetScript("OnUpdate", function(_, dt)
            -- (Every other frame above ~95 fps: see the rage boil.)
            owed = owed + dt
            if owed < 0.0105 then return end
            dt, owed = owed, 0
            dt = dt * PACE
            t, since = t + dt, since + dt
            local pull, alpha = REST, FRINGE
            local boost = 1
            if t < 0.5 then
                boost = 1 + 2.2 * (1 - t / 0.5)
                -- Arriving: wide and bright, snapping in.
                local e = t / 0.5
                local k = (1 - e) * (1 - e)
                pull = REST + (WIDE - REST) * k
                alpha = FRINGE + FRINGE_UP * k
                white:SetAlpha(0.75 * (1 - e) * (1 - e) * (1 - e))
                since = 0
            else
                white:SetAlpha(0)
                if since >= EVERY then since = 0 end
                if since < 0.7 then
                    -- The refocus: out and back.
                    local s = math.sin(since / 0.7 * math.pi)
                    pull = REST + (SWING - REST) * s
                    alpha = FRINGE + FRINGE_UP * s
                    boost = 1 + 0.5 * s
                end
            end
            spread(pull, alpha)
            glow(t, boost)
            sweep(t + 0.6)
            star(t, boost)
        end)
        fx:SetScript("OnShow", function() t, since = 0, 0 end)
        btn.fxKick = function() t, since = 0, 0 end
        spread(REST, FRINGE)

        -- Cast: the pill goes up in a poof. A quick white flash of its
        -- shape, then a cloud of ice crystals shaken out of it, falling in
        -- the sun: tiny, white and ice-blue, each mostly dim and catching
        -- the light in short sharp glints (the larger ones with a thin
        -- cross of light as they do), and a little pale smoke that drifts
        -- up and thins. The pill itself has
        -- usually gone by then (the buff is on), so this is drawn by a
        -- stand-in of the same shape left where it was.
        local ghost = CreateFrame("Frame", nil, UIParent)
        ghost:SetFrameStrata("HIGH")
        ghost:SetSize(W, H)
        ghost:Hide()
        local gbase = ghost:GetFrameLevel()
        local burst = pillLayer(ghost, gbase + 2, -1, 1, 1, 1, 1)
        for _, tx in ipairs(burst.parts) do tx:SetBlendMode("ADD") end
        local CAST_TIME, SPARKS, PUFFS, FALL = 3.0, 110, 8, 95
        local GLINTS = 30 -- how many of them carry a cross of light
        local dustF = CreateFrame("Frame", nil, ghost)
        dustF:SetFrameLevel(gbase + 1)
        dustF:SetAllPoints()
        local sparks, puffs = {}, {}
        for n = 1, SPARKS do
            local tx = dustF:CreateTexture(nil, "OVERLAY")
            tx:SetTexture(MEDIA .. "spot.tga")
            tx:SetBlendMode("ADD")
            local q = { tx = tx }
            if n <= GLINTS then
                q.h = dustF:CreateTexture(nil, "OVERLAY")
                q.v = dustF:CreateTexture(nil, "OVERLAY")
                for _, g in ipairs({ q.h, q.v }) do
                    g:SetTexture(MEDIA .. "spot.tga")
                    g:SetBlendMode("ADD")
                    g:SetPoint("CENTER", tx, "CENTER")
                end
            end
            sparks[n] = q
        end
        for n = 1, PUFFS do
            local tx = dustF:CreateTexture(nil, "ARTWORK")
            tx:SetTexture(MEDIA .. "spot.tga")
            puffs[n] = { tx = tx }
        end
        local rnd = math.random
        -- A fresh scatter for each cast.
        local function scatter(w)
            for _, q in ipairs(sparks) do
                q.x, q.y = (rnd() - 0.5) * (w + 16), (rnd() - 0.5) * (H + 6)
                q.vx, q.vy = (rnd() - 0.5) * 110, -10 + rnd() * 75    -- thrown out, most of them a little upward
                q.life = 0.9 + rnd() * 1.9
                q.size = q.h and (4 + rnd() * 3) or (2 + rnd() * 3.5)
                q.wink, q.at = 5 + rnd() * 9, rnd() * 6
                q.arm = 12 + rnd() * 12
                -- White, or one of two cold blues.
                local k = rnd()
                local r, g, b = 1, 1, 1
                if k > 0.75 then r, g, b = 0.74, 0.90, 1
                elseif k > 0.45 then r, g, b = 0.88, 0.96, 1 end
                q.tx:SetVertexColor(r, g, b)
                if q.h then q.h:SetVertexColor(r, g, b); q.v:SetVertexColor(r, g, b) end
            end
            for _, q in ipairs(puffs) do
                q.x, q.y = (rnd() - 0.5) * w * 0.8, (rnd() - 0.5) * H * 0.5
                q.vx, q.vy = (rnd() - 0.5) * 12, 12 + rnd() * 14
                q.life = 1.5 + rnd() * 0.9
                q.size = 26 + rnd() * 16
                q.sway, q.at = 1.2 + rnd() * 1.4, rnd() * 6
                local g = 0.78 + rnd() * 0.14
                q.tx:SetVertexColor(g, g, g + 0.03)
            end
        end
        local gt = 0
        ghost:SetScript("OnUpdate", function(self, dt)
            gt = gt + dt
            if gt >= CAST_TIME then self:Hide() return end
            -- White: up at once, gone in a third of a second.
            burst:SetAlpha(gt < 0.06 and gt / 0.06 or math.max(0, 1 - (gt - 0.06) / 0.3))
            for _, q in ipairs(sparks) do
                local e = gt / q.life
                if e >= 1 then
                    q.tx:SetAlpha(0)
                    if q.h then q.h:SetAlpha(0); q.v:SetAlpha(0) end
                else
                    -- (The air slows the sideways throw; the fall goes on.)
                    local x = q.x + q.vx * (1 - math.exp(-2.2 * gt)) / 2.2
                    local y = q.y + q.vy * gt - 0.5 * FALL * gt * gt
                    q.tx:SetSize(q.size, q.size)
                    q.tx:ClearAllPoints()
                    q.tx:SetPoint("CENTER", self, "CENTER", x, y)
                    -- Dim, with a short hard flash each time it turns to the sun.
                    local s = 0.5 + 0.5 * math.sin(gt * q.wink + q.at)
                    local flash = s ^ 10
                    local fade = 1 - e * e
                    q.tx:SetAlpha(fade * (0.22 + 0.78 * flash))
                    if q.h then
                        local arm = q.arm * (0.4 + 0.6 * flash)
                        q.h:SetSize(arm, 2.2)
                        q.v:SetSize(2.2, arm)
                        q.h:SetAlpha(fade * flash)
                        q.v:SetAlpha(fade * flash)
                    end
                end
            end
            for _, q in ipairs(puffs) do
                local e = gt / q.life
                if e >= 1 then
                    q.tx:SetAlpha(0)
                else
                    local x = q.x + q.vx * gt + 5 * math.sin(gt * q.sway + q.at)
                    local y = q.y + q.vy * gt
                    local size = q.size * (1 + 1.3 * e)
                    q.tx:SetSize(size, size)
                    q.tx:ClearAllPoints()
                    q.tx:SetPoint("CENTER", self, "CENTER", x, y)
                    -- In quickly, then thinning the whole way up.
                    q.tx:SetAlpha(0.20 * math.min(1, gt / 0.18) * (1 - e) ^ 1.5)
                end
            end
        end)
        -- Where the pill is, kept while it shows (it may be hidden by the
        -- time the cast is known to have landed).
        local gl, gb, gw
        fx:HookScript("OnUpdate", function()
            local l, b = btn:GetLeft(), btn:GetBottom()
            if l and b then gl, gb, gw = l, b, btn:GetWidth() end
        end)
        local castEv = CreateFrame("Frame")
        pcall(castEv.RegisterUnitEvent, castEv, "UNIT_SPELLCAST_SUCCEEDED", "player")
        castEv:SetScript("OnEvent", function(_, _, _, _, spellID)
            if not (gl and btn.spellName) or secret(spellID) then return end
            local ok, name = pcall(C_Spell.GetSpellName, spellID)
            if not ok or secret(name) or name ~= btn.spellName then return end
            -- Only for a cast of what the pill was offering just now.
            if not btn:IsShown() and GetTime() - (btn.shownAt or 0) > 0.6 then return end
            -- (0.1.797: nor while it stands unseen in a fight, for the same
            -- spell cast from somewhere else)
            if btn.unseen and GetTime() - (btn.unseenAt or 0) > 0.6 then return end
            ghost:ClearAllPoints()
            ghost:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", gl, gb)
            ghost:SetWidth(gw)
            scatter(gw)
            gt = 0
            ghost:Show()
        end)
        btn:HookScript("OnHide", function() btn.shownAt = GetTime() end)
    end

    -- content sits on its own layer above the pill
    local top = CreateFrame("Frame", nil, btn)
    top:SetAllPoints()
    top:SetFrameLevel(base + 4)

    -- round spell icon in the left cap
    local d = H - 6
    local iconMask = top:CreateMaskTexture()
    iconMask:SetTexture(CIRCLE, "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
    iconMask:SetSize(d, d)
    iconMask:SetPoint("LEFT", 3, 0)
    btn.icon = top:CreateTexture(nil, "ARTWORK")
    btn.icon:SetSize(d, d)
    btn.icon:SetPoint("LEFT", 3, 0)
    btn.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    btn.icon:AddMaskTexture(iconMask)

    btn.more = top:CreateFontString(nil, "OVERLAY")
    ns:SetFont(btn.more, 11, "")
    btn.more:SetTextColor(unpack(T.textDim))
    btn.more:SetPoint("RIGHT", -H / 2 + 2, 0)
    -- "Spell  ->  Name": two single-anchor labels (they size to their text,
    -- so no truncation) with a drawn arrow between (the bundled Inter subset
    -- has no arrow glyph).
    local function label()
        local fs = top:CreateFontString(nil, "OVERLAY")
        ns:SetFont(fs, 11, "", true)
        fs:SetTextColor(unpack(T.text))
        fs:SetWordWrap(false)
        return fs
    end
    btn.spellText = label()
    btn.spellText:SetPoint("LEFT", btn.icon, "RIGHT", 6, 0)
    local arrow = CreateFrame("Frame", nil, top)
    arrow:SetSize(ARROW_W, 8)
    arrow:SetPoint("LEFT", btn.spellText, "RIGHT", 6, 0)
    for _, s in ipairs({ { -5, 0, 5, 0 }, { 5, 0, 1.5, 3.5 }, { 5, 0, 1.5, -3.5 } }) do
        local l = arrow:CreateLine(nil, "OVERLAY")
        l:SetThickness(1.4)
        l:SetColorTexture(unpack(T.textDim))
        l:SetStartPoint("CENTER", arrow, s[1], s[2])
        l:SetEndPoint("CENTER", arrow, s[3], s[4])
    end
    btn.arrow = arrow
    btn.nameText = label()
    btn.nameText:SetPoint("LEFT", arrow, "RIGHT", 6, 0)

    btn:SetScript("OnEnter", function(self)
        self.fillLayer:SetColor(0.12, 0.12, 0.14, 0.97)
        GameTooltip:SetOwner(self, "ANCHOR_TOP")
        GameTooltip:AddLine(self.spellName or "Quick Buff", 1, 1, 1)
        local key = GetBindingKey("CLICK MinimalUIQuickBuff:LeftButton")
        GameTooltip:AddLine(key and ("Click or press " .. GetBindingText(key) .. " to cast; then it moves on.")
            or "Click to cast; then it moves on. (Keybind: Options > Keybindings > AddOns > Meniscus)",
            0.8, 0.8, 0.85, true)
        GameTooltip:Show()
    end)
    btn:SetScript("OnLeave", function(self)
        self.fillLayer:SetColor(0.06, 0.06, 0.07, 0.97)
        GameTooltip:Hide()
    end)
    -- Can't pay for it yet (Battle Shout with no rage): the pill goes dim
    -- until you can, and its tooltip says what is missing. (The pill only
    -- shows out of combat, which is also when this is looked at.)
    btn:HookScript("OnEnter", function(self)
        if not self.short then return end
        local _, token = UnitPowerType("player")
        local word = (type(token) == "string" and _G[token]) or "power"
        GameTooltip:AddLine("Not enough " .. tostring(word):lower() .. " yet.", 0.95, 0.55, 0.50)
        GameTooltip:Show()
    end)
    function QB.Afford()
        if not btn:IsShown() or InCombatLockdown() then return end
        local short = false
        if btn.spellName then
            local ok, usable, noPower = pcall(C_Spell.IsSpellUsable, btn.spellName)
            if ok and not secret(usable) and not secret(noPower) and usable ~= true and noPower == true then short = true end
        end
        if btn.short ~= short then
            btn.short = short
            btn:SetAlpha((mapUp() and InCombatLockdown() and 0) or (short and 0.4 or 1))
        end
    end
    local pw = CreateFrame("Frame")
    pcall(pw.RegisterUnitEvent, pw, "UNIT_POWER_UPDATE", "player")
    pcall(pw.RegisterEvent, pw, "SPELL_UPDATE_USABLE")
    pw:SetScript("OnEvent", function() if btn:IsShown() then QB.Afford() end end)

    -- A newly offered buff opens out of its icon: a dot that widens into
    -- the pill (the loot pills' closing, run the other way), the words
    -- coming up as there is room for them. The pill is only ever offered
    -- out of combat, which is when its size may be changed; should a fight
    -- start while it is opening, it goes to full size at once.
    local OPEN_TIME = 0.42
    local opener = CreateFrame("Frame")
    opener:Hide()
    local oT, oW = 0, W
    local function words(a)
        btn.spellText:SetAlpha(a); btn.nameText:SetAlpha(a); btn.more:SetAlpha(a); arrow:SetAlpha(a)
    end
    local function finish()
        opener:Hide()
        if not InCombatLockdown() then btn:SetWidth(oW) end
        words(1)
    end
    opener:SetScript("OnUpdate", function(_, dt)
        oT = oT + dt
        if oT >= OPEN_TIME or InCombatLockdown() then finish() return end
        local o = 1 - (1 - oT / OPEN_TIME) ^ 3
        btn:SetWidth(H + (oW - H) * o)
        words(math.max(0, (o - 0.55) / 0.45))
    end)
    opener:RegisterEvent("PLAYER_REGEN_DISABLED")
    opener:SetScript("OnEvent", function() if opener:IsShown() then finish() end end)
    -- Set the pill's width: opening out to it (fresh) or at once.
    btn.SizeTo = function(w, fresh)
        oW = w
        if fresh and not InCombatLockdown() then
            oT = 0
            btn:SetWidth(H)
            words(0)
            opener:Show()
        elseif not opener:IsShown() then
            btn:SetWidth(w)
        end
    end
    -- (0.1.797, reported: in a fight "a button to the right of the real
    -- one that doesn't do anything except explode in crystal sparkles".
    -- That was this pill, set up for the weapon enchant and unseen while
    -- the enchant is on: a casting button can't be hidden in a fight, and
    -- unseen it still showed its tooltip and cast on a click. That cost
    -- was known and left, see fightArmed.) While the pill is unseen a
    -- plain frame of ours lies over it and takes the mouse: no tooltip, no
    -- cast. It is no casting button, so it may come and go in a fight. The
    -- spot is then dead to the mouse, not open to the world behind it:
    -- only hiding the button would do that.
    local guard = CreateFrame("Frame", nil, btn)
    guard:SetAllPoints(btn)
    guard:SetFrameLevel(base + 10)
    guard:EnableMouse(true)
    guard:Hide()
    local wasSeen = true
    hooksecurefunc(btn, "SetAlpha", function(_, a)
        local isSeen = not (type(a) == "number" and not secret(a) and a < 0.05)
        if wasSeen and not isSeen then btn.unseenAt = GetTime() end
        wasSeen, btn.unseen = isSeen, not isSeen
        if isSeen then guard:Hide() else guard:Show() end
    end)
    btn:Hide()
end

local placeLater
local function place()
    local B = ns.modules.Bars
    -- (The pill casts, so the game won't let it be moved mid-fight: wait.)
    if InCombatLockdown() then
        if not placeLater then
            placeLater = CreateFrame("Frame")
            placeLater:SetScript("OnEvent", function(self)
                self:UnregisterEvent("PLAYER_REGEN_ENABLED")
                pcall(QB.Place)
            end)
        end
        placeLater:RegisterEvent("PLAYER_REGEN_ENABLED")
        return
    end
    btn:ClearAllPoints()
    if B and B.main then
        -- Above the pet/stance row that sits on top of the main bar.
        local s = B.db and B.db.small
        local row = (s and s.size or 26) + 8
        local dome = _G.MinimalUI_MinimapDome
        local char = B.charSlot
        if char then
            -- Console: on top of the character panel, where your buffs are
            -- (the name pill is on its bottom edge).
            local wl = char.well
            btn:SetPoint("BOTTOM", UIParent, "BOTTOMLEFT", wl.x + wl.w / 2, wl.y + wl.h + 3 + (B.stanceLift or 0))
        elseif B.split and dome then
            -- Minimap dome in the middle: sit right on top of it.
            btn:SetPoint("BOTTOM", dome, "TOP", 0, 6)
        elseif B.split then
            local m = B.db.main
            local blockW = 3 * m.size + 2 * m.gap
            btn:SetPoint("BOTTOM", B.main, "TOPLEFT", blockW / 2, row + 10)
        else
            btn:SetPoint("BOTTOM", B.main, "TOP", 0, row + 10)
        end
    else
        btn:SetPoint("BOTTOM", UIParent, "BOTTOM", 0, 110)
    end
end

QB.Place = place

local shown = {}
local inEncounter = false
-- THE WEAPON ENCHANT IN A FIGHT (0.1.766, asked for). The pill stood down
-- for every fight, because a buff on someone is hidden from addons then
-- (the game's own documentation: aura reads give "secret" values under the
-- combat restriction) and a casting button can't be aimed anew. A weapon's
-- enchant is neither: it is not an aura, and it is yours. Read from a
-- record kept in 0.1.765, four seconds into a fight: all three of the
-- game's functions answered in the clear, time left and kind included.
-- So as a fight begins the pill is set up for your weapon enchant and
-- stays, unseen (opacity 0: a casting button can't be shown or hidden in a
-- fight), and is made visible when the enchant is missing or nearly out.
-- The cost: the unseen pill still took a click on its spot, and cast.
-- (0.1.797: a guard of ours lies over it while it is unseen, see the end
-- of buildButton. The spot is dead to the mouse then.)
local fightArmed = false
-- (0.1.1053) The enchant offered in a self buff's pill's place for this
-- fight (see "THE WEAPON ENCHANT IN THE SAME PLACE"): this pill then
-- stands down, and the look below goes to that pill.
local fightCarried = false
-- (0.1.709) The pill is drawn above the world map (it has to be high up,
-- or the game's unseen bar holders take its clicks). So while the map is
-- open the pill stands down, as if there were nothing to offer, and comes
-- back as the map closes. In a fight it can't be hidden (a casting button):
-- it is made unseen there, and hidden properly when the fight ends.
function mapUp()
    local wm = _G.WorldMapFrame
    return wm and wm.IsShown and wm:IsShown() and true or false
end
local function mapWatch()
    local wm = _G.WorldMapFrame
    if not wm or QB.mapHooked then return end
    QB.mapHooked = true
    local function changed()
        if not btn then return end
        local up = mapUp()
        if up and InCombatLockdown() then btn:SetAlpha(0) end
        if not up then btn:SetAlpha(btn.short and 0.4 or 1) end
        if (fightArmed or fightCarried) and InCombatLockdown() then pcall(QB.FightLook) end
        if QB.SelfMapLook then pcall(QB.SelfMapLook) end
        QB:Refresh()
    end
    wm:HookScript("OnShow", changed)
    wm:HookScript("OnHide", changed)
end
local function fightCast()
    local _, cls = UnitClass("player")
    for _, buff in ipairs(CLASS_BUFFS[cls] or {}) do
        if buff.imbue then
            local spell, info = bestSpell(buff)
            if spell and info and not skipped(buff.name) and GetInventoryItemLink("player", 16) then
                local has = enchantLeft()
                if has == nil then return end -- (can't be told here: stand down as before)
                return { spell = spell, unit = "player", icon = info.iconID }
            end
        end
    end
end
function QB.FightLook()
    if fightCarried then
        local ok, cov = pcall(imbued)
        if QB.SelfLook then QB.SelfLook(ok and cov == false) end
        return
    end
    if not fightArmed or not btn then return end
    local ok, cov = pcall(imbued)
    btn:SetAlpha((ok and cov == false and not mapUp()) and 1 or 0)
end
-- (force: a cast to set the pill up for as a fight begins, see above)
function QB:Refresh(force)
    if not btn then return end
    if not force and (InCombatLockdown() or inEncounter) then return end
    mapWatch()
    local c
    if force then
        c, count = force, 1
    else
        scan()
        c = nextCast
        if mapUp() then c = nil end
    end
    if not c then
        if btn:IsShown() then btn:Hide() end
        btn:SetAttribute("type", nil)
        wipe(shown)
        return
    end
    if shown.spell == c.spell and shown.unit == c.unit and shown.count == count and btn:IsShown() then return end
    -- A different buff than was showing: flash again, and open out again.
    local fresh = shown.spell ~= c.spell or shown.unit ~= c.unit or not btn:IsShown()
    if force then fresh = false end -- (no opening out: its size must be final before the fight locks it)
    if btn.fxKick and (shown.spell ~= c.spell or shown.unit ~= c.unit) then btn.fxKick() end
    shown.spell, shown.unit, shown.count = c.spell, c.unit, count
    btn:SetAttribute("type", "spell")
    btn:SetAttribute("spell", c.spell)
    btn:SetAttribute("unit", c.unit)
    btn.icon:SetTexture(c.icon)
    btn.spellName = c.spell
    local ok, n = pcall(UnitName, c.unit)
    local name = (ok and n and not secret(n)) and n or c.unit
    local who
    if c.group then
        who = isTrue(IsInRaid()) and (name .. "'s group") or "your group"
    else
        who = name -- your own name too, not "you"
    end
    btn.spellText:SetText(shortName(c.spell))
    btn.nameText:SetText(who)
    btn.more:SetText(count > 1 and ("+" .. (count - 1)) or "")
    -- Grow to fit: icon cap + spell + arrow + name + "+n" + right cap (out of combat only).
    local sw, nw = btn.spellText:GetStringWidth() or 0, btn.nameText:GetStringWidth() or 0
    if sw < 1 or (nw < 1 and who ~= "") then
        -- The text hasn't been measured yet (right after a cold start the
        -- font isn't in, and the widths read as zero, which left the pill
        -- at its shortest with the name hanging outside). Fit again
        -- shortly instead of keeping this size.
        shown.spell = nil
        if not QB.refit then
            QB.refit = true
            C_Timer.After(0.5, function() QB.refit = nil; QB:Refresh() end)
        end
    end
    local textW = sw + 6 + ARROW_W + 6 + nw + 4
    local w = 3 + (H - 6) + 6 + textW
        + (count > 1 and (4 + btn.more:GetStringWidth()) or 0) + H / 2 + 2
    btn.SizeTo(math.max(math.floor(w + 0.5), H * 3), fresh)
    if force and not InCombatLockdown() then btn:SetWidth(math.max(math.floor(w + 0.5), H * 3)) end
    place()
    if not force and not fightArmed then btn:SetAlpha(btn.short and 0.4 or 1) end
    btn:Show()
    if QB.Afford then QB.Afford() end
end

-- Is this one of your class's buffs (that you know)? Used by the player
-- aura row to flag your own buffs running low.
function QB:IsRebuffable(name)
    if secret(name) or not name then return false end -- secret first: "not" on a hidden value errors
    local _, cls = UnitClass("player")
    for _, buff in ipairs(CLASS_BUFFS[cls] or {}) do
        for _, n in ipairs(namesOf(buff)) do if n == name then return known(n) ~= nil end end
        if buff.group == name then return known(name) ~= nil end
    end
    if cls == "PALADIN" and name:find("^Blessing of ") then return known(name) ~= nil end
    return false
end

-- ── Recast rings ──────────────────────────────────────────────────────────
-- The short things you keep up yourself and recast all fight long (a
-- paladin's seal, a warrior's shout): a small disc each, the spell's
-- picture in a thin gold ring that drains as the spell runs out. Near the
-- end it turns red and breathes; once it has run out it stays, grey with a
-- red ring, until you cast it again or the fight is over.
--
-- Where (0.1.661, asked for): in the corner where the chat panel meets the
-- lower panel, where the mail mark used to sit, one ring per spell,
-- growing to the right in the order they were cast. (It was a single ring
-- beside the Quick Buff pill.)
--
-- A ring that is about to run out (or has) leaves the corner
-- for the middle of the screen, larger, where it can't be missed, and goes
-- home when you cast the spell again (0.1.662, asked
-- for: "much like we move the level-up panel"). The same manner of
-- travel as that card: gentle at both ends, along a slight arc.
--
-- Your buffs can't be read in a fight (asked for by name, the game says
-- "not there" even right after the cast), so a ring runs off your own
-- cast, for the time the spell is known to last; out of a fight the buff
-- itself says how long, and whether it is still there. Nothing ends a ring
-- early: in Forever a seal lasts its full time whatever you judge (the
-- player's own word, 2026-11-24; the classic rule, Judgement spends the
-- seal, was built in until 0.1.660 and was wrong here. Do not bring a
-- classic rule back without it being seen in this game). A ring is only a
-- picture: it can't be clicked.
local RECAST = {
    ["Seal of Righteousness"] = 30, ["Seal of the Crusader"] = 30, ["Seal of Command"] = 30,
    ["Seal of Justice"] = 30, ["Seal of Light"] = 30, ["Seal of Wisdom"] = 30,
    ["Battle Shout"] = 120,
    ["Slice and Dice"] = 9,
    ["Mana Shield"] = 60, ["Ice Barrier"] = 60,
}
for name, secs in pairs(RECAST) do
    -- (the rule at the top of this file; a long one here is a mistake)
    if secs >= LONG_BUFF then RECAST[name] = nil end
end
-- Kept rings (0.1.667): a ring that stays, red, once run out, and comes
-- back at login. Made for Righteous Fury, which since 0.1.679 is the Quick
-- Buff pill's (it lasts half an hour: see the rule at the top), and idle
-- from then until 0.1.862.
-- (0.1.862) Battle Shout, the player: "a little weird now that it's a
-- reminder in the middle like seals - it's not so obvious that i need to
-- cast it once i've been OOC for a while". A plain ring leaves six seconds
-- after running out when no fight is on, so after a walk nothing said the
-- shout was off. Kept: out of a fight it shows itself in the middle for
-- eight seconds and then waits in its corner, grey with a red ring, for as
-- long as the shout is off; as a fight begins it comes back to the middle
-- and flashes until you cast. A right-click on it says "not now" (until
-- you next cast it).
local KEEP = { ["Battle Shout"] = true }
local function keepBook(create)
    local db = MinimalUIDB
    if not db then return nil end
    if type(db.keepBuff) ~= "table" then
        if not create then return nil end
        db.keepBuff = {}
    end
    local key = ns:CharKey()
    if type(db.keepBuff[key]) ~= "table" then
        if not create then return nil end
        db.keepBuff[key] = {}
    end
    return db.keepBuff[key]
end
-- (0.1.880. Reported on 0.1.877: "the battle shout doesn't seem to be
-- working for the warrior (the reminder i mean) when it's timed out and i
-- enter combat". NOT FOUND BY READING: the stand-in plays exactly that
-- (run out with no fight on, a fight begins) and the ring comes to the
-- middle and flashes. Nothing on record said what the ring did in game, so
-- now there is: MinimalUIDB.keepring, the last twenty things a kept ring
-- did or met, in words. READ IT FIRST. Three weak places were found on the
-- way and mended, any of which gives "no reminder as a fight begins":
--   * at login the ring was brought back in ONE try five seconds in, and
--     only if the spell read as known by a check made for the Quick Buff
--     pill (the spell found by name, then asked for by number: whether
--     that number is the rank you hold is not known here). It is tried
--     again every five seconds until it can be told, and a spell found by
--     name is enough: the book says you have cast it.
--   * a fight beginning with the shout on file and NO ring made one never.
--     It is looked for there and then.
--   * a ring in the middle of the screen took the mouse, and a right-click
--     on it (the click that attacks) forgot the shout until the next cast.
--     Away from its corner a ring lets clicks through.)
local function ringNote(s)
    if not MinimalUIDB then return end
    local t = MinimalUIDB.keepring
    if type(t) ~= "table" then t = {}; MinimalUIDB.keepring = t end
    t[#t + 1] = (date and date("%H:%M:%S ") or "") .. s
    while #t > 20 do table.remove(t, 1) end
end
QB.RingNote = ringNote
-- Spells that take one another's place (one seal at a time) share a ring.
local function family(name) return name:match("^Seal of ") and "Seal" or name end
local function buildRecast()
    local D, GAP = 26, 8
    local row = CreateFrame("Frame", "MeniscusRecast", UIParent)
    row:SetSize(D, D)
    row:SetFrameStrata("LOW")
    row:SetFrameLevel(40)
    row:Hide()
    local function seat()
        local B = ns.modules.Bars
        local plate = B and B.plate
        local x, y
        if plate and plate:IsShown() then
            local well = plate.chatWell
            local okX, wx = pcall(function() return (well and well:IsShown() and well:GetRight()) or plate:GetLeft() end)
            local okY, py = pcall(plate.GetTop, plate)
            if okX and okY and type(wx) == "number" and type(py) == "number" and not secret(wx) and not secret(py) then
                x, y = wx, py
            end
        end
        row:ClearAllPoints()
        if x then
            row:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", x + 8, y + 8)
            row.hx, row.hy = x + 8, y + 8
        else
            row:SetPoint("BOTTOM", UIParent, "BOTTOM", 0, 190)
            row.hx, row.hy = UIParent:GetWidth() / 2 - D / 2, 190
        end
    end
    local function disc(parent, size, r, g, b, a, sub)
        local t = parent:CreateTexture(nil, "ARTWORK", nil, sub or 0)
        t:SetTexture(MEDIA .. "circle.tga")
        t:SetSize(size, size)
        t:SetPoint("CENTER")
        t:SetVertexColor(r, g, b, a)
        return t
    end
    local function newRing()
        local f = CreateFrame("Frame", nil, row)
        f:SetSize(D, D)
        f:Hide()
        disc(f, D, 0.04, 0.04, 0.05, 1, 0)                   -- the rim
        f.ring = disc(f, D - 2, 0.95, 0.78, 0.36, 1, 1)      -- what is left, in gold
        local cd = CreateFrame("Cooldown", nil, f, "CooldownFrameTemplate")
        cd:SetPoint("CENTER")
        cd:SetSize(D - 2, D - 2)
        pcall(cd.SetSwipeTexture, cd, MEDIA .. "circle.tga")
        cd:SetSwipeColor(0.10, 0.10, 0.12, 1)
        cd:SetReverse(true) -- the dark covers what has gone, so the gold is what remains
        if cd.SetDrawEdge then cd:SetDrawEdge(false) end
        if cd.SetDrawBling then cd:SetDrawBling(false) end
        if cd.SetHideCountdownNumbers then cd:SetHideCountdownNumbers(true) end
        f.cd = cd
        local top = CreateFrame("Frame", nil, f)
        top:SetAllPoints()
        top:SetFrameLevel(cd:GetFrameLevel() + 2)
        disc(top, D - 6, 0.05, 0.05, 0.06, 1, 0)
        local mask = top:CreateMaskTexture()
        mask:SetTexture(MEDIA .. "circle.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
        mask:SetSize(D - 8, D - 8)
        mask:SetPoint("CENTER")
        f.icon = top:CreateTexture(nil, "ARTWORK", nil, 2)
        f.icon:SetAllPoints(mask)
        f.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
        f.icon:AddMaskTexture(mask)
        f.secs = ns:CreateText(top, 10)
        f.secs:SetPoint("TOP", f, "BOTTOM", 0, -1)
        f.secs:SetShadowOffset(1, -1)
        f.secs:SetShadowColor(0, 0, 0, 0.9)
        -- (0.1.667: each ring says what it is, and a right-click sends it
        -- away. It still can not cast: only look, and be dismissed.)
        f:EnableMouse(true)
        f:SetScript("OnEnter", function(self)
            local cur = self.cur
            if not cur then return end
            GameTooltip:SetOwner(self, "ANCHOR_TOP")
            GameTooltip:AddLine(cur.name, 1, 1, 1)
            local left = cur.start + cur.dur - GetTime()
            if cur.gone or left <= 0 then
                GameTooltip:AddLine("Run out. Cast it again.", 0.95, 0.45, 0.38)
            elseif left >= 90 then
                GameTooltip:AddLine(string.format("%d min left", math.floor(left / 60 + 0.5)), 0.8, 0.8, 0.85)
            else
                GameTooltip:AddLine(string.format("%d s left", math.ceil(left)), 0.8, 0.8, 0.85)
            end
            if cur.keep then
                GameTooltip:AddLine("Kept: you are reminded of this one until you dismiss it.", 0.6, 0.6, 0.65, true)
                GameTooltip:AddLine("Right-click: dismiss, and stop reminding until you next cast it.", 0.6, 0.6, 0.65, true)
            else
                GameTooltip:AddLine("Right-click: dismiss.", 0.6, 0.6, 0.65)
            end
            GameTooltip:Show()
        end)
        f:SetScript("OnLeave", function() GameTooltip:Hide() end)
        f:SetScript("OnMouseUp", function(self, button)
            -- (only at home: see `place`)
            if button == "RightButton" and self.dismiss and (self.k or 0) <= 0 then GameTooltip:Hide(); self.dismiss(self) end
        end)
        return f
    end

    local live = {}  -- rings showing, in the order they were first cast
    local pool = {}
    local byFam = {}
    -- Where a ring is: k = 0 at home in the row, 1 in the middle of the
    -- screen. Its centre is put on the screen itself, along a curve
    -- through three points (home, a point lifted above the way, the
    -- middle), and it grows as it goes.
    local BIG, TRAVEL = 1.9, 0.9
    -- (0.1.822, reported: "when i recast, it shifts to the right slightly
    -- before then moving back in an arc ... can we align those two
    -- anchors?" A ring's place in the middle was worked out anew at every
    -- look from how many rings WANT the middle. A recast takes the ring
    -- out of that count at once, so its place moved half a step to the
    -- right, and it set off home from there. Each ring now keeps where it
    -- stands in the middle, `f.off`, measured from the screen's centre
    -- line: one on its way home leaves from that very spot, and one still
    -- in the middle whose place changes, another having come or gone,
    -- slides to it at SLIDE a second and never jumps.)
    local STEP, SLIDE = D * BIG + 14, 140
    local function place(f, i)
        local hx = (row.hx or 0) + (i - 1) * (D + GAP) + D / 2
        local hy = (row.hy or 0) + D / 2
        local k = f.k or 0
        -- (0.1.880: away from home a ring lets clicks through. In the
        -- middle of the screen it lay where the world is clicked, and a
        -- right-click there dismissed it.)
        local home = k <= 0
        if f.clicks ~= home then
            f.clicks = home
            if f.SetMouseClickEnabled then pcall(f.SetMouseClickEnabled, f, home) else f:EnableMouse(home) end
        end
        if k <= 0 then
            f:SetScale(1)
            f:ClearAllPoints()
            f:SetPoint("CENTER", UIParent, "BOTTOMLEFT", hx, hy)
            return
        end
        local e = k * k * k * (k * (k * 6 - 15) + 10)
        local W, H = UIParent:GetWidth(), UIParent:GetHeight()
        local tx = W / 2 + (f.off or 0)
        -- (0.1.738, asked for: lower, nearer the target's bar. Was 96.)
        local ty = H / 2 - 190
        local dist = math.sqrt((tx - hx) ^ 2 + (ty - hy) ^ 2)
        local cx, cy = hx + (tx - hx) * 0.72, math.max(hy, ty) + 0.10 * dist
        local u = 1 - e
        local x = u * u * hx + 2 * u * e * cx + e * e * tx
        local y = u * u * hy + 2 * u * e * cy + e * e * ty
        local sc = 1 + (BIG - 1) * e
        f:SetScale(sc)
        f:ClearAllPoints()
        f:SetPoint("CENTER", UIParent, "BOTTOMLEFT", x / sc, y / sc)
    end
    local function layout()
        local n = 0
        for _, f in ipairs(live) do
            if f.want then n = n + 1; f.mid = n end
        end
        for i, f in ipairs(live) do
            if f.want then
                f.ideal = (f.mid - (n + 1) / 2) * STEP
                -- (still at home, nothing of it to see yet: it may set out for the right place)
                if f.off == nil or (f.k or 0) <= 0 then f.off = f.ideal end
            elseif (f.k or 0) <= 0 then
                f.off, f.ideal = nil, nil
            end
            place(f, i)
        end
    end
    local function drop(f)
        for i, g in ipairs(live) do
            if g == f then table.remove(live, i) break end
        end
        byFam[f.fam] = nil
        f.cur = nil
        f.k, f.want = 0, false
        f.off, f.ideal = nil, nil
        f:SetScale(1)
        f:Hide()
        pool[#pool + 1] = f
        layout()
    end
    local function dismiss(f)
        local cur = f.cur
        if cur and cur.keep then
            local book = keepBook(false)
            if book then book[cur.name] = nil end
            ringNote(cur.name .. ": a right-click, forgotten until the next cast")
        end
        drop(f)
    end
    local function lowAt(cur) return math.max(4, math.min(10, cur.dur * 0.15)) end -- (ten seconds at most: a half-hour buff was "running out" for minutes)
    local function look(name)
        local ok, a = pcall(C_UnitAuras.GetAuraDataBySpellName, "player", name, "HELPFUL")
        if not ok or secret(a) then return "blind" end
        if type(a) == "table" then return "there", a end
        return "not there"
    end
    -- The flash (0.1.845, asked for: "i need the seal reminder ring to be
    -- more remind-y, maybe similar to the talent point reminder flash, but
    -- maybe not quite so obnoxious"). The talent mark's own flash
    -- (`EX.Flash` in Extras.lua), on the ring: once as it lands in the
    -- middle of the screen (or, where it stays in the corner, as it turns
    -- red), once the moment it runs out, and again every PING seconds while
    -- it stands there run out. How strong is the player's choice
    -- (`recastFlash`): "soft" is one beat at about half the talent mark's
    -- reach and two thirds of its light, "strong" is the talent mark's own
    -- three beats, "off" is the ring as it was. Sizes are in the ring's own
    -- units: in the middle it is drawn BIG times larger, and the flash
    -- with it.
    local PING = 3
    local FLASHES = {
        soft = { size = D, shape = MEDIA .. "circle.tga", beats = 1, spread = 8, burst = 70, wave = 48, gain = 0.7 },
        strong = { size = D, shape = MEDIA .. "circle.tga", beats = 3, spread = 14, burst = 126, wave = 74, gain = 1 },
    }
    local function flash(f, why)
        local mode = QB.db.recastFlash or "soft"
        local o = FLASHES[mode]
        if not o then return end
        f.fxs = f.fxs or {}
        local fx = f.fxs[mode]
        if fx == nil then
            -- (made at the first flash, not with the ring: Extras.lua is read after this file)
            local EX = ns.modules.Extras
            local ok, made = false, nil
            if EX and EX.Flash then ok, made = pcall(EX.Flash, f, o) end
            fx = ok and made or false
            -- (above the ring's own picture, which stands three levels up)
            if fx then pcall(fx.SetFrameLevel, fx, f:GetFrameLevel() + 6) end
            f.fxs[mode] = fx
        end
        if not fx then return end
        fx.Play()
        if MinimalUIDB then
            local t = type(MinimalUIDB.ringdiag) == "table" and MinimalUIDB.ringdiag or {}
            MinimalUIDB.ringdiag = t
            local key = "flash (" .. mode .. "): " .. why
            t[key] = (t[key] or 0) + 1
        end
    end
    local function unflash(f)
        for _, fx in pairs(f.fxs or {}) do
            if fx then fx.Stop() end
        end
    end
    local acc = 0
    row:SetScript("OnUpdate", function(self, dt)
        local moving = false
        for _, f in ipairs(live) do
            local k = f.k or 0
            local to = f.want and 1 or 0
            if k ~= to then
                k = k + (to > k and 1 or -1) * dt / TRAVEL
                f.k = math.max(0, math.min(1, k))
                moving = true
            end
            -- (in the middle, and its place there has changed: slide to it)
            if f.want and f.off and f.ideal and f.off ~= f.ideal then
                local d, by = f.ideal - f.off, SLIDE * dt
                if math.abs(d) <= by then f.off = f.ideal else f.off = f.off + (d > 0 and by or -by) end
                moving = true
            end
        end
        if moving then layout() end
        acc = acc + dt
        if acc < 0.1 then return end
        acc = 0
        if #live == 0 then return self:Hide() end
        seat()
        local now, fighting = GetTime(), InCombatLockdown()
        local changed = false
        for i = #live, 1, -1 do
            local f = live[i]
            local cur = f.cur
            local left = cur.start + cur.dur - now
            local over = cur.gone and (now - cur.gone) or -left
            -- (In a fight or out of one, since 0.1.665: out of a fight it
            -- "seemed to do nothing". There it leaves six seconds after
            -- running out, as before.)
            local want = (cur.gone or left <= lowAt(cur)) and QB.db.recastCentre ~= false or false
            -- (A kept one that has run out shows itself in the middle for
            -- eight seconds, then waits in the corner, red.)
            -- (0.1.862: out of a fight. In one it stays in the middle like any other.)
            if want and cur.keep and (cur.gone or left <= 0) and over >= 8 and not fighting then want = false end
            if want ~= (f.want or false) then f.want = want; changed = true end
            if (left <= 0 or cur.gone) and over >= 6 and not fighting and not cur.keep then
                drop(f)
            elseif left <= 0 or cur.gone then
                -- Run out: grey picture, a full red ring, a slow breath.
                f.icon:SetDesaturated(true)
                f.ring:SetVertexColor(0.92, 0.30, 0.26, 1)
                f.secs:SetText("")
                f:SetAlpha(0.72 + 0.28 * math.abs(math.sin(now * 3)))
                -- (A kept one that waits in the corner is left in peace.)
                if not cur.outLit then
                    cur.outLit, cur.pingAt = true, now + PING
                    flash(f, "run out")
                    if cur.keep then ringNote(cur.name .. ": run out, " .. (fighting and "in a fight" or "no fight on")) end
                elseif now >= cur.pingAt and not (cur.keep and over >= 8 and not fighting) then
                    cur.pingAt = now + PING
                    flash(f, "still out")
                    if cur.keep and cur.called then
                        cur.called = nil
                        ringNote(string.format("%s: flashed %s (%d%% of the way to the middle, strength \"%s\")", cur.name,
                            f.want and "in the middle" or "in its corner: the middle is switched off", math.floor((f.k or 0) * 100 + 0.5),
                            tostring(QB.db.recastFlash or "soft")))
                    end
                end
            else
                f.icon:SetDesaturated(false)
                if left <= lowAt(cur) then
                    f.ring:SetVertexColor(0.95, 0.40, 0.32, 1)
                    f:SetAlpha(0.65 + 0.35 * math.abs(math.sin(now * 4)))
                    f.secs:SetText(math.ceil(left))
                    f.secs:SetTextColor(0.95, 0.45, 0.38)
                    -- (On its way to the middle it waits until it has landed.)
                    if not cur.lowLit and (not want or (f.k or 0) >= 1) then
                        cur.lowLit = true
                        flash(f, want and "landed in the middle" or "running low")
                    end
                else
                    f.ring:SetVertexColor(0.95, 0.78, 0.36, 1)
                    f:SetAlpha(1)
                    f.secs:SetText("")
                end
            end
        end
        if changed or not moving then layout() end
    end)
    local function start(name, spellID, dur, missing)
        local fam = family(name)
        local f = byFam[fam]
        if not f then
            f = table.remove(pool) or newRing()
            f.fam = fam
            byFam[fam] = f
            live[#live + 1] = f
            layout()
        end
        f.dismiss = dismiss
        local cur = { name = name, start = GetTime(), dur = dur }
        if KEEP[name] then
            cur.keep = true
            local book = keepBook(true)
            if book then book[name] = true end
        end
        if missing then -- (a kept one found not on you at login: red from the start, in the corner)
            cur.start = GetTime() - dur
            cur.gone = GetTime() - 60
            cur.outLit, cur.pingAt = true, math.huge -- (and quiet: nothing has just run out)
        end
        if cur.keep then ringNote(name .. (missing and ": a ring made, not on you: it waits in its corner" or string.format(": a ring for %d s", dur))) end
        f.cur = cur
        unflash(f) -- (cast again: a flash still in play is put out)
        local okT, tex = false, nil
        if C_Spell and C_Spell.GetSpellTexture then okT, tex = pcall(C_Spell.GetSpellTexture, spellID) end
        f.icon:SetTexture((okT and tex and not secret(tex)) and tex or 134400)
        if missing then pcall(f.cd.SetCooldown, f.cd, 0, 0) else pcall(f.cd.SetCooldown, f.cd, cur.start, dur) end
        f:SetAlpha(1)
        f:Show()
        seat()
        row:Show()
        if missing then return end
        -- The buff's own word for how long, where it will say (out of a fight).
        C_Timer.After(0.4, function()
            if f.cur ~= cur then return end
            local res, a = look(name)
            if res ~= "there" then return end
            cur.seen = not InCombatLockdown()
            local e, d = a.expirationTime, a.duration
            if secret(e) or secret(d) or type(e) ~= "number" or type(d) ~= "number" or d <= 0 then return end
            cur.start, cur.dur = e - d, d
            if d < LONG_BUFF then
                if type(QB.db.ringSecs) ~= "table" then QB.db.ringSecs = {} end
                QB.db.ringSecs[name] = d
            end
            pcall(f.cd.SetCooldown, f.cd, cur.start, d)
        end)
    end
    local ev = CreateFrame("Frame")
    pcall(ev.RegisterUnitEvent, ev, "UNIT_SPELLCAST_SUCCEEDED", "player")
    pcall(ev.RegisterUnitEvent, ev, "UNIT_AURA", "player")
    ev:RegisterEvent("PLAYER_DEAD")
    ev:RegisterEvent("PLAYER_REGEN_ENABLED")
    ev:RegisterEvent("PLAYER_REGEN_DISABLED")
    local checkQueued = false
    ev:SetScript("OnEvent", function(_, e, _, _, spellID)
        if e == "PLAYER_DEAD" then
            -- (A kept one is not forgotten by dying: it waits, and is
            -- looked at again once you are up and out of a fight.)
            for i = #live, 1, -1 do
                local f = live[i]
                if f.cur and f.cur.keep then f.cur.died = true else drop(f) end
            end
            return
        end
        if e == "PLAYER_REGEN_DISABLED" then
            -- (0.1.862) A fight begins: a kept ring waiting in its corner,
            -- run out, is wanted in the middle again by the look above; it
            -- flashes as it lands there, and then every PING.
            local now = GetTime()
            -- (0.1.880: on file and no ring, whatever the reason: looked for now)
            if QB.db.recast ~= false then
                local book = keepBook(false)
                for name in pairs(book or {}) do
                    if KEEP[name] and RECAST[name] and not byFam[family(name)] then
                        local okA, how = pcall(QB.RingAdopt, name)
                        ringNote(name .. ": a fight begins with it on file and no ring: " .. (okA and tostring(how) or ("could not be made: " .. tostring(how))))
                    end
                end
            end
            for _, f in ipairs(live) do
                local cur = f.cur
                if cur and cur.keep then
                    if cur.gone or cur.start + cur.dur <= now then
                        cur.outLit, cur.pingAt, cur.called = true, now + TRAVEL + 0.1, true
                        ringNote(cur.name .. ": a fight begins, run out: called to the middle")
                    else
                        ringNote(string.format("%s: a fight begins, %d s left by the ring", cur.name, cur.start + cur.dur - now))
                    end
                end
            end
            return
        end
        if e == "PLAYER_REGEN_ENABLED" then
            -- (six seconds more for what ran out in the fight, then it goes)
            local now = GetTime()
            for _, f in ipairs(live) do
                local cur = f.cur
                if cur.gone or cur.start + cur.dur <= now then cur.gone = now end
            end
            return
        end
        if e == "UNIT_AURA" then
            -- Out of a fight the buff can be seen: clicked off, or replaced.
            if checkQueued or #live == 0 or InCombatLockdown() then return end
            checkQueued = true
            C_Timer.After(0.2, function()
                checkQueued = false
                if InCombatLockdown() then return end
                local okD, dead = pcall(UnitIsDeadOrGhost, "player")
                if not okD or secret(dead) or dead then return end
                for i = #live, 1, -1 do
                    local f = live[i]
                    local cur = f.cur
                    -- (One cast in a fight is first seen here, afterwards.)
                    if cur and not cur.seen and not cur.gone and look(cur.name) == "there" then cur.seen = true end
                    if cur and (cur.seen or cur.died) and not cur.gone and look(cur.name) == "not there" then
                        -- (0.1.862: a kept one taken off with time to
                        -- spare used to be dismissed for good. It is gone
                        -- like any other now, and asked for again: the
                        -- right-click on the ring is the way to say "not
                        -- now".)
                        cur.gone = GetTime()
                        pcall(f.cd.SetCooldown, f.cd, 0, 0)
                        if cur.keep then ringNote(cur.name .. ": seen gone from you, out of a fight") end
                    end
                    if cur then cur.died = nil end
                end
            end)
            return
        end
        if QB.db.recast == false then return end
        if secret(spellID) or type(spellID) ~= "number" then return end
        local ok, name = pcall(C_Spell.GetSpellName, spellID)
        if not ok or type(name) ~= "string" or secret(name) then return end
        local dur = RECAST[name]
        -- (0.1.710, the player's rule: the seal to cast again is the seal
        -- you last cast, whichever it was. Only Seal of Righteousness got a
        -- ring: the list above holds the classic game's seals by name, and
        -- this game's are not all called that. So any spell named "Seal of
        -- ..." gets the seals' ring. How long it lasts is what that buff
        -- itself last said out of a fight (kept by name), else thirty
        -- seconds until it has said.)
        local learned = type(QB.db.ringSecs) == "table" and QB.db.ringSecs[name] or nil
        if type(learned) == "number" and learned > 0 and learned < LONG_BUFF and (dur or name:find("^Seal of ")) then dur = learned end
        if not dur and name:find("^Seal of ") then dur = 30 end
        if MinimalUIDB and name:find("Seal") then
            local t = type(MinimalUIDB.ringdiag) == "table" and MinimalUIDB.ringdiag or {}
            MinimalUIDB.ringdiag = t
            local key = name .. " (" .. spellID .. "): " .. (dur and ("ring, " .. dur .. " s") or "no ring")
            t[key] = (t[key] or 0) + 1
        end
        if dur then return start(name, spellID, dur) end
    end)
    -- A kept buff on file with no ring: one is made from what is on you now.
    -- Returns what it did, in words; "wait" in them means ask again later.
    local function adopt(name)
        local okI, info = pcall(C_Spell.GetSpellInfo, name)
        if not known(name) and not (okI and info) then return "no spell of that name found (wait)" end
        local dur = type(QB.db.ringSecs) == "table" and QB.db.ringSecs[name] or nil
        if type(dur) ~= "number" or dur <= 0 or dur >= LONG_BUFF then dur = RECAST[name] end
        local res, a = look(name)
        if res == "there" then
            start(name, name, dur)
            local f = byFam[family(name)]
            local cur = f and f.cur
            if cur then
                cur.seen = true
                -- (its own time, read here: in a fight the look that follows a cast is blind)
                local e, d = a.expirationTime, a.duration
                if not secret(e) and not secret(d) and type(e) == "number" and type(d) == "number" and d > 0 then
                    cur.start, cur.dur = e - d, d
                    pcall(f.cd.SetCooldown, f.cd, cur.start, d)
                end
            end
            return "on you"
        elseif res == "not there" then
            start(name, name, dur, true)
            return "not on you"
        end
        return "your buffs can't be read (wait)"
    end
    QB.RingAdopt = adopt
    local function restore(tries)
        local book = keepBook(false)
        if not book or QB.db.recast == false then return end
        if InCombatLockdown() then
            if tries < 20 then C_Timer.After(5, function() restore(tries + 1) end) end
            return
        end
        local again = false
        for name in pairs(book) do
            if KEEP[name] and RECAST[name] and not byFam[family(name)] then
                local how = adopt(name)
                if how:find("%(wait%)") then again = true end
                if tries == 0 or not how:find("%(wait%)") or tries == 19 then
                    ringNote(name .. ": on file at login" .. (tries > 0 and (", try " .. (tries + 1)) or "") .. ": " .. how)
                end
            end
        end
        if again and tries < 20 then C_Timer.After(5, function() restore(tries + 1) end) end
    end
    C_Timer.After(5, function() pcall(restore, 0) end)
end

function QB:OnInit(db)
    self.db = db
    buildButton()
    pcall(buildRecast)

    -- Remember each click's aim; react to "out of range" / "more powerful spell".
    local lastAim, lastSpell, lastAt
    btn:HookScript("PreClick", function(self)
        lastAim, lastSpell, lastAt = self:GetAttribute("unit"), self:GetAttribute("spell"), GetTime()
    end)
    local watch = CreateFrame("Frame")
    watch:RegisterEvent("UI_ERROR_MESSAGE")
    watch:RegisterUnitEvent("UNIT_SPELLCAST_SENT", "player")
    watch:SetScript("OnEvent", function(_, event, _, msg)
        if not (lastAim and lastAt and GetTime() - lastAt < 1) then return end
        if event == "UI_ERROR_MESSAGE" then
            if secret(msg) or type(msg) ~= "string" then return end
            if msg == ERR_SPELL_OUT_OF_RANGE or msg == ERR_OUT_OF_RANGE then
                skipUntil[lastAim] = GetTime() + 20
            elseif SPELL_FAILED_AURA_BOUNCED and msg:find(SPELL_FAILED_AURA_BOUNCED, 1, true) then
                bounced[lastAim] = bounced[lastAim] or {}
                bounced[lastAim][lastSpell] = GetTime() + 600
            else
                return
            end
            lastAim = nil
            QB:Refresh()
            return
        end
        -- Cast went out at someone else (target out of sight -> self-cast): skip them a while.
        local target, wanted = msg, UnitName(lastAim)
        if lastAim ~= "player" and not secret(target) and not secret(wanted) and target and target ~= ""
            and wanted and (target:match("^[^-]+") or target) ~= (wanted:match("^[^-]+") or wanted) then
            skipUntil[lastAim] = GetTime() + 20
        end
        lastAim = nil
    end)

    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "GROUP_ROSTER_UPDATE", "SPELLS_CHANGED", "PLAYER_REGEN_ENABLED", "PLAYER_REGEN_DISABLED",
                         "PLAYER_ENTERING_WORLD", "ENCOUNTER_START", "ENCOUNTER_END", "UNIT_AURA" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    local dirty = true
    -- Which weapon imbue you cast is remembered (it is the one offered
    -- next time), and an enchant going on or wearing off is looked at.
    local imb = CreateFrame("Frame")
    pcall(imb.RegisterUnitEvent, imb, "UNIT_SPELLCAST_SUCCEEDED", "player")
    pcall(imb.RegisterUnitEvent, imb, "UNIT_INVENTORY_CHANGED", "player")
    imb:SetScript("OnEvent", function(_, e, _, _, spellID)
        dirty = true
        if e ~= "UNIT_SPELLCAST_SUCCEEDED" or secret(spellID) or type(spellID) ~= "number" then return end
        local ok, name = pcall(C_Spell.GetSpellName, spellID)
        if not ok or type(name) ~= "string" or secret(name) then return end
        local _, cls = UnitClass("player")
        for _, buff in ipairs(CLASS_BUFFS[cls or ""] or {}) do
            if buff.imbue then
                for _, n in ipairs(buff.any) do
                    if n == name and QB.db then QB.db.imbue = name end
                end
            end
            -- Cast it yourself: from now on it is offered when missing.
            if buff.optin and buff.name == name then
                local book = keepBook(true)
                if book and not book[name] then
                    book[name] = true
                    ns:Print("Quick Buff will offer " .. name .. " when it is missing. Click the buff off to stop that.")
                end
            end
        end
    end)
    -- Taken off by hand with time to spare: "not now". Seen out of a
    -- fight only (in one your buffs can't be read), and looked at twice, a
    -- moment apart, so that dying is not taken for it.
    local optSeen = {} -- [name] = when it was to run out, as last seen on you
    local function optLook()
        if InCombatLockdown() then return end
        local okD, dead = pcall(UnitIsDeadOrGhost, "player")
        if not okD or secret(dead) or dead then wipe(optSeen) return end
        local _, cls = UnitClass("player")
        for _, buff in ipairs(CLASS_BUFFS[cls or ""] or {}) do
            if buff.optin and optedIn(buff.name) then
                local name = buff.name
                local ok, a = pcall(C_UnitAuras.GetAuraDataBySpellName, "player", name, "HELPFUL")
                if ok and type(a) == "table" then
                    local e = a.expirationTime
                    optSeen[name] = (type(e) == "number" and not secret(e)) and e or nil
                elseif ok and a == nil and optSeen[name] and GetTime() < optSeen[name] - 3 then
                    optSeen[name] = nil
                    C_Timer.After(1.5, function()
                        if InCombatLockdown() then return end
                        local okD2, dead2 = pcall(UnitIsDeadOrGhost, "player")
                        if not okD2 or secret(dead2) or dead2 then return end
                        local ok2, a2 = pcall(C_UnitAuras.GetAuraDataBySpellName, "player", name, "HELPFUL")
                        if not ok2 or a2 ~= nil then return end
                        local book = keepBook(false)
                        if book and book[name] then
                            book[name] = nil
                            dirty = true
                            ns:Print("Quick Buff will no longer offer " .. name .. " (you took it off). Cast it once to be offered it again.")
                        end
                    end)
                elseif ok and a == nil then
                    optSeen[name] = nil
                end
            end
        end
    end
    local opt = CreateFrame("Frame")
    pcall(opt.RegisterUnitEvent, opt, "UNIT_AURA", "player")
    opt:RegisterEvent("PLAYER_DEAD")
    opt:RegisterEvent("PLAYER_REGEN_ENABLED")
    opt:SetScript("OnEvent", function(_, e)
        if e == "PLAYER_DEAD" then wipe(optSeen) return end
        pcall(optLook)
    end)
    C_Timer.After(6, function() pcall(optLook) end)
    ev:SetScript("OnEvent", function(_, e, unit)
        if e == "UNIT_AURA" then
            if unit and (unit == "player" or unit:find("^party") or unit:find("^raid")) then dirty = true end
            return
        end
        if e == "SPELLS_CHANGED" then wipe(knownCache); wipe(rangeCache) end
        if e == "GROUP_ROSTER_UPDATE" then wipe(bounced); wipe(skipUntil) end
        if e == "ENCOUNTER_START" then inEncounter = true end
        if e == "ENCOUNTER_END" or e == "PLAYER_ENTERING_WORLD" then inEncounter = false end
        if e == "PLAYER_REGEN_DISABLED" or e == "ENCOUNTER_START" then
            -- step aside before combat lockdown (can't retarget mid-fight);
            -- or stay, set up for the weapon enchant (see fightArmed)
            if not InCombatLockdown() then
                local okC, c = pcall(fightCast)
                fightArmed, fightCarried = false, false
                -- (0.1.1053: with a self buff's pill to stand in, the
                -- enchant is offered in that pill's place)
                local ride = false
                if okC and c and QB.SelfCarry then
                    local okK, k = pcall(QB.SelfCarry)
                    ride = okK and k == true
                end
                if okC and c and not ride then
                    wipe(shown)
                    local ok = pcall(QB.Refresh, QB, c)
                    if ok and btn:IsShown() then
                        fightArmed = true
                        pcall(QB.FightLook)
                    end
                end
                if not fightArmed then btn:SetAttribute("type", nil); btn:Hide(); wipe(shown) end
                -- (the pill for a self buff, see "SELF BUFF IN A FIGHT")
                local okS, eS = pcall(QB.SelfArm, fightArmed, ride and c or nil)
                if not okS then QB.lastError = eS end
                fightCarried = okS and QB.SelfCarried() == true
                if fightCarried then
                    -- (the pill's KEY casts the enchant in a fight, as it
                    -- did when this pill was set up for it: a key reaches
                    -- a button that is not shown)
                    btn:SetAttribute("type", "spell")
                    btn:SetAttribute("spell", c.spell)
                    btn:SetAttribute("unit", c.unit)
                    pcall(QB.FightLook)
                end
            end
            return
        end
        if (e == "PLAYER_REGEN_ENABLED" or e == "ENCOUNTER_END") and QB.SelfDisarm then pcall(QB.SelfDisarm) end
        if e == "PLAYER_REGEN_ENABLED" and fightCarried then
            -- (the key's cast is taken back; the usual looking goes on)
            fightCarried = false
            if not InCombatLockdown() then btn:SetAttribute("type", nil) end
        end
        if e == "PLAYER_REGEN_ENABLED" and fightArmed then
            -- (the fight is over: the usual looking takes it from here)
            -- (0.1.767, reported: it flashed for a split second as a
            -- fight ended with the enchant still on. It was made visible
            -- here and only hidden by the next look, up to half a second
            -- later. Now hidden first, then made visible.)
            fightArmed = false
            btn.short = nil
            if not InCombatLockdown() then btn:SetAttribute("type", nil); btn:Hide() end
            btn:SetAlpha(btn:IsShown() and 0 or 1)
            wipe(shown)
        end
        dirty = true
    end)
    -- Range and timers change without events: check on aura changes, else every 2 s.
    local ticks = 0
    C_Timer.NewTicker(0.5, function()
        ticks = ticks + 1
        if fightArmed or fightCarried then pcall(QB.FightLook) end
        if dirty or ticks % 4 == 0 then
            dirty = false
            local ok, err = pcall(QB.Refresh, QB)
            if not ok then QB.lastError = err end
        end
    end)
end

-- A SELF BUFF MISSING IN A FIGHT (asked 0.1.774 for Lightning Shield).
-- Only the weapon enchant is offered in a fight so far, see fightArmed.
--
-- WHAT WENT WRONG FIRST (0.1.774-778), kept so it is not done a third
-- time. Three records, each costing the player fights, asked the game for
-- the shield every way an addon can read a buff: by name, by spell, by the
-- buff's own id, through the UNIT_AURA event, through the game's buff
-- frame, and through the five aura functions the documentation does not
-- mark secret. All refused or hidden, and the conclusion drawn was "its
-- end can only be guessed". The measurements were right and were not new:
-- CLAUDE.md, "Auras in a fight", already said all of it (measured
-- 0.1.682-690) and said what to do instead: do not look for another way
-- to READ an aura in a fight, have it SHOWN. Quick Cure and the target's
-- row already do. (Still true and still useful from those records: your
-- own cast is told in the clear by UNIT_SPELLCAST_SUCCEEDED, spell id and
-- all.)
--
-- THE GAME'S WAY, read in its source (Blizzard_AuraContainer:
-- Blizzard_CustomAuraContainer.lua, Blizzard_AuraContainerUtil.lua,
-- Blizzard_AuraContainerShared.lua; Blizzard_SharedXMLBase/AnchorUtil.lua
-- and ForbiddenAspectTemplates.xml):
--   * candidateFilters.includeSpellIDs narrows a slot or a group to given
--     spells ("indicators for specific spells by ID", the game's words).
--     CanApplyIdentityCandidateFilters allows that in a fight for HELPFUL
--     auras on yourself and your group ("always allowed"); it is refused
--     for debuffs on friends, which is why Quick Cure goes by kind.
--   * a container with a GROUP sizes itself: 1 by 1 with nothing in it,
--     its element's size with the buff on (ApplyFlowLayout). A frame of
--     ours may be anchored TO it if it carries the "no layout scripts"
--     aspect; DisableUntrustedLayoutScriptsTemplate is in the game's files
--     for addons to do exactly that. Its children take the aspect too.
--   * aura buttons always pass mouse input on, and IsShown() on them is
--     hidden: nothing can be driven from them by us (see CLAUDE.md).
-- So a buff's ABSENCE can be shown without the addon ever learning it: a
-- clipping frame anchored between the container's right edge and a fixed
-- edge is wide while the buff is missing and a sliver while it is on, and
-- the "missing" face is that frame's child. The casting button lies under
-- it, set up before the fight, as for the weapon enchant.
--
-- SEEN WORKING IN GAME (the player, 2026-11-29, trial of 0.1.779): the
-- game-drawn icon was there only while the shield was on, the plate only
-- while it was missing, in a fight as out of one, and a click cast it.
--
-- THE PILL (0.1.781). For your first self buff that the pill would offer
-- (not skipped, asked for where it must be): a second pill, there for the
-- length of every fight, its face seen only while the buff is missing.
--   * S.holder: ours, with the casting button (set up as the fight
--     begins, before the game locks it) and the clip; shown for a fight.
--   * S.gate: the game's container, always shown (it follows your buffs
--     only while it is), drawing nothing, as wide as the pill while the
--     buff is on.
--   * the face is drawn with textures on ONE frame under the clip: no
--     frame of ours under an aspect frame is made without the aspect.
-- Beside the weapon enchant's pill when that is set up too; in its place
-- when not. Nothing is read in a fight. MinimalUIDB.selffight says what
-- the game accepted while it was built. dist/tests/self_missing.py.
do -- SELF BUFF IN A FIGHT
    -- (0.1.782: room for the halo, which reaches 22 past the face on
    -- every side: the clip shows SLACK past it, and with the buff on it
    -- begins GAP past its end.)
    local SLACK, GAP, TAIL = 26, 28, 4
    -- The usual pill's light, in its figures (buildButton): three pale
    -- copies of the shape a little apart, swinging out and back, and a
    -- white halo breathing with a ring travelling out through it.
    local PRISM = { { 1.00, 0.66, 0.72, -1 }, { 0.70, 1.00, 0.80, 0 }, { 0.68, 0.78, 1.00, 1 } }
    local REST, SWING, EVERY = 1.4, 5, 2.0
    local FRINGE, FRINGE_UP = 0.30, 0.22
    local HALO = { { 2, 0.26 }, { 4, 0.20 }, { 7, 0.14 }, { 11, 0.09 }, { 16, 0.05 }, { 22, 0.03 } }
    local WAVE = 1.4
    -- (0.1.783, asked: every buff of this kind, not only the first. One
    -- pill per self buff the usual pill would offer you, three at most,
    -- each with its own container, face and casting button.)
    local MAXPILLS = 3
    local LEARNED = {}
    -- the self buffs the pill would offer you, in the class's order
    local function eligible()
        local out = {}
        local _, cls = UnitClass("player")
        for _, bf in ipairs(CLASS_BUFFS[cls] or {}) do
            if #out < MAXPILLS and bf.self and not bf.imbue and not skipped(bf.name)
                and (not bf.optin or optedIn(bf.name)) then
                local sp, inf = bestSpell(bf)
                if sp and inf then out[#out + 1] = { bf, sp, inf } end
            end
        end
        return out
    end
    local function say(str)
        if not MinimalUIDB then return end
        local log = MinimalUIDB.selffight
        if type(log) ~= "table" or log.v ~= ns.version then
            log = { v = ns.version }
            MinimalUIDB.selffight = log
        end
        if #log < 30 then log[#log + 1] = tostring(str):sub(1, 300) end
    end
    local function try(what, fn, ...)
        if type(fn) ~= "function" then say(what .. ": no such function") return false end
        local r = { pcall(fn, ...) }
        if not r[1] then say(what .. ": REFUSED " .. tostring(r[2])) return false end
        return true, r[2]
    end
    -- (0.1.1053) What happened, counted in words: MinimalUIDB.oneplace.
    -- Counts add up across sessions and are never begun anew.
    local function note(what)
        local db = MinimalUIDB
        if type(db) ~= "table" then return end
        if type(db.oneplace) ~= "table" then db.oneplace = {} end
        db.oneplace[what] = (db.oneplace[what] or 0) + 1
    end
    -- (who took a click on the pill's spot: counted at the press)
    local function took(which)
        return function(_, _, down)
            if down == false then return end
            note((InCombatLockdown() and "in a fight: " or "out of a fight: ") .. which .. " button took a click")
        end
    end
    -- The enchant in its own pill, a row up, as before 0.1.1053 (asked for
    -- with /men oneplace old).
    local function oldWay()
        return type(MinimalUIDB) == "table" and MinimalUIDB.oneplaceOld == true
    end
    -- The numbers a buff was seen to carry. (0.1.851) Kept in the saved
    -- file as well (MinimalUIDB.selfIDs[buff][number]), and looked for by
    -- walking your buffs, not by each exact name: see QB.Worn.
    local function learnt(name)
        local t = LEARNED[name]
        if not t then
            t = {}
            LEARNED[name] = t
            local db = MinimalUIDB
            local kept = type(db) == "table" and type(db.selfIDs) == "table" and db.selfIDs[name]
            if type(kept) == "table" then
                for id, v in pairs(kept) do
                    if type(id) == "number" and v == true then t[id] = true end
                end
            end
        end
        return t
    end
    local function learn(bf)
        if InCombatLockdown() or type(QB.Worn) ~= "function" then return end
        local seen = {}
        local ok, n = pcall(QB.Worn, "player", bf, seen)
        if not ok or type(n) ~= "number" or n == 0 then return end
        local t = learnt(bf.name)
        for id in pairs(seen) do
            if type(id) == "number" and not t[id] then
                t[id] = true
                local db = MinimalUIDB
                if type(db) == "table" then
                    if type(db.selfIDs) ~= "table" then db.selfIDs = {} end
                    if type(db.selfIDs[bf.name]) ~= "table" then db.selfIDs[bf.name] = {} end
                    db.selfIDs[bf.name][id] = true
                end
                say("learned: " .. bf.name .. " carries the number " .. id)
            end
        end
    end
    -- (0.1.1255) How long a buff lasts, for its early warning in a fight
    -- (see "THE BUFF RUNNING LOW" in make). Readable only out of a fight and
    -- only while the buff is on you, so it is kept in the saved file
    -- (MinimalUIDB.selfLen[buff], seconds).
    local LOW_WIPE, LOW_M, LOW_LEAST = 0.02, 4, 60
    local LOW_RIM = { 0.95, 0.70, 0.25 }
    local function lengthOf(bf)
        local db = MinimalUIDB
        local v = type(db) == "table" and type(db.selfLen) == "table" and db.selfLen[bf.name]
        if type(v) == "number" and v > 0 then return v end
    end
    local function noteLength(bf)
        if InCombatLockdown() then return end
        for _, n in ipairs(namesOf(bf)) do
            local ok, au = pcall(C_UnitAuras.GetAuraDataBySpellName, "player", n, "HELPFUL")
            if ok and type(au) == "table" and not secret(au) then
                local d = au.duration
                if not secret(d) and type(d) == "number" and d > 0 then
                    local db = MinimalUIDB
                    if type(db) == "table" then
                        if type(db.selfLen) ~= "table" then db.selfLen = {} end
                        if db.selfLen[bf.name] ~= d then
                            db.selfLen[bf.name] = d
                            say("learned: " .. bf.name .. " lasts " .. math.floor(d + 0.5) .. " s")
                        end
                    end
                    return
                end
            end
        end
    end
    local function make(n)
    local sfx = n > 1 and tostring(n) or ""
    local S = { ids = {} }
    -- The spell numbers that count as "it is on": every spell of the buff
    -- you know, and any number the buff was seen to carry out of a fight.
    local function wantedIDs(bf)
        local m = {}
        for _, n in ipairs(namesOf(bf)) do
            local inf = known(n)
            if inf and type(inf.spellID) == "number" then m[inf.spellID] = true end
        end
        for id in pairs(learnt(bf.name)) do m[id] = true end
        return m
    end
    local function same(x, y)
        for k in pairs(x) do if not y[k] then return false end end
        for k in pairs(y) do if not x[k] then return false end end
        return true
    end
    local function sync(bf)
        local m = wantedIDs(bf)
        if same(m, S.ids) then return end
        S.ids = m
        if S.ok then
            try("list changed", S.gate.SetAuraGroupCandidateFilters, S.gate, "selfbuff", { includeSpellIDs = m })
        end
        if S.lok then
            try("list changed, the low part", S.low.gate.SetAuraSlotCandidateFilters, S.low.gate, "low", { includeSpellIDs = m })
        end
    end
    local function width(fs, text)
        fs:SetText(text)
        local w = fs:GetStringWidth()
        if type(w) ~= "number" or secret(w) or w < 1 then w = #text * 6.5 end
        return w
    end

    -- A FACE: the pill's look, drawn with textures on ONE frame under a clip
    -- the game sizes (anchor(clip) hangs the clip on the container). parent:
    -- the holder, or a plain frame of ours under it. Hands back its picture,
    -- its label and its light (F.light(time, since), run by the pill's
    -- clock; F.off = true while nothing of it can be seen).
    local function face(pre, parent, holder, base, W, d, who, anchor)
        local okClip, clip = pcall(_G.CreateFrame, "Frame", nil, parent, "DisableUntrustedLayoutScriptsTemplate")
        if not okClip or type(clip) ~= "table" then
            say(pre .. "no frame with the no-layout-scripts aspect (" .. tostring(clip) .. ")")
            return nil
        end
        if not try(pre .. "clip anchored to the container", function()
            clip:SetFrameLevel(base + 2)
            clip:SetClipsChildren(true)
            anchor(clip)
        end) then pcall(clip.Hide, clip) return nil end
        local okV, vis = pcall(_G.CreateFrame, "Frame", nil, clip,
            "DisableUntrustedScriptsTemplate, DisableUntrustedLayoutScriptsTemplate")
        if not okV or type(vis) ~= "table" then
            say(pre .. "face frame refused (" .. tostring(vis) .. ")")
            pcall(clip.Hide, clip)
            return nil
        end
        local F = { clip = clip }
        if not try(pre .. "face", function()
            vis:SetPoint("TOPLEFT", holder, "TOPLEFT", 0, 0)
            vis:SetSize(W, H)
            vis:SetFrameLevel(base + 3)
            -- The pill's shape twice, a hairline rim under a dark fill: two
            -- round caps and a band each, all on this one frame.
            local function shape(sub, inset, r, g, bl, al, add)
                local parts = {}
                local dd = H - inset * 2
                for _, c in ipairs({ { "LEFT", inset }, { "RIGHT", -inset } }) do
                    local m = vis:CreateMaskTexture()
                    m:SetTexture(CIRCLE, "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
                    m:SetSize(dd, dd)
                    m:SetPoint(c[1], vis, c[1], c[2], 0)
                    local t = vis:CreateTexture(nil, "BACKGROUND", nil, sub)
                    t:SetSize(dd / 2, dd)
                    t:SetPoint(c[1], vis, c[1], c[2], 0)
                    t:SetColorTexture(r, g, bl, al)
                    t:AddMaskTexture(m)
                    if add then t:SetBlendMode("ADD") end
                    parts[#parts + 1] = { t = t, m = m, point = c[1], x = c[2] }
                end
                local band = vis:CreateTexture(nil, "BACKGROUND", nil, sub)
                band:SetPoint("TOPLEFT", vis, "TOPLEFT", H / 2, -inset)
                band:SetPoint("BOTTOMRIGHT", vis, "BOTTOMRIGHT", -H / 2, inset)
                band:SetColorTexture(r, g, bl, al)
                if add then band:SetBlendMode("ADD") end
                parts[#parts + 1] = { t = band, band = true, inset = inset }
                return parts
            end
            -- (faded through the vertex colour: see CLAUDE.md, "Fading a texture")
            local function fade(parts, al)
                for _, pt in ipairs(parts) do pt.t:SetVertexColor(1, 1, 1, al) end
            end
            local function shift(parts, dx, dy)
                for _, pt in ipairs(parts) do
                    pt.t:ClearAllPoints()
                    if pt.band then
                        pt.t:SetPoint("TOPLEFT", vis, "TOPLEFT", H / 2 + dx, -pt.inset + dy)
                        pt.t:SetPoint("BOTTOMRIGHT", vis, "BOTTOMRIGHT", -H / 2 + dx, pt.inset + dy)
                    else
                        pt.t:SetPoint(pt.point, vis, pt.point, pt.x + dx, dy)
                        pt.m:ClearAllPoints()
                        pt.m:SetPoint(pt.point, vis, pt.point, pt.x + dx, dy)
                    end
                end
            end
            local halo, lights = {}, {}
            if not QB.db or QB.db.prism ~= false then
                for i, hd in ipairs(HALO) do
                    halo[i] = { parts = shape(-8, -hd[1], 1, 1, 1, 1, true), a = hd[2] }
                    fade(halo[i].parts, hd[2])
                end
                for i, c in ipairs(PRISM) do
                    lights[i] = { parts = shape(-6, -2, c[1], c[2], c[3], 1, true), dir = c[4] }
                    shift(lights[i].parts, c[4] * REST, -c[4] * REST * 0.22)
                    fade(lights[i].parts, FRINGE)
                end
            end
            local rim = shape(0, 0, T.accent[1], T.accent[2], T.accent[3], 1)
            shape(2, 1.5, 0.06, 0.06, 0.07, 0.97)
            -- The light: no script may run on the face's own frame, but its
            -- textures are ours to set. The pill's clock (a frame of OURS,
            -- the holder's child) calls this.
            F.light = function(time, since)
                local pull, alpha, boost = REST, FRINGE, 1
                if since < 0.7 then
                    local sn = math.sin(since / 0.7 * math.pi)
                    pull = REST + (SWING - REST) * sn
                    alpha = FRINGE + FRINGE_UP * sn
                    boost = 1 + 0.5 * sn
                end
                for _, l in ipairs(lights) do
                    shift(l.parts, l.dir * pull, -l.dir * pull * 0.22)
                    fade(l.parts, alpha)
                end
                local breathe = 0.78 + 0.22 * math.sin(time * 2.4)
                local at = (time % WAVE) / WAVE * (#halo + 2) - 0.5
                for i, h in ipairs(halo) do
                    local far = math.abs(i - at)
                    local ring = far < 1.3 and (1 - far / 1.3) * 0.10 * (1 - (i - 1) / #halo * 0.55) or 0
                    fade(h.parts, math.min(1, (h.a * breathe + ring) * boost))
                end
                fade(rim, 0.675 + 0.325 * math.cos(time * math.pi / 1.8))
            end
            local im = vis:CreateMaskTexture()
            im:SetTexture(CIRCLE, "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
            im:SetSize(d, d)
            im:SetPoint("LEFT", vis, "LEFT", 3, 0)
            local ic = vis:CreateTexture(nil, "ARTWORK")
            ic:SetSize(d, d)
            ic:SetPoint("LEFT", vis, "LEFT", 3, 0)
            ic:SetTexCoord(0.08, 0.92, 0.08, 0.92)
            ic:AddMaskTexture(im)
            F.icon = ic
            local function label()
                local fs = vis:CreateFontString(nil, "OVERLAY")
                ns:SetFont(fs, 11, "", true)
                fs:SetTextColor(unpack(T.text))
                fs:SetWordWrap(false)
                return fs
            end
            F.spellText = label()
            F.spellText:SetPoint("LEFT", ic, "RIGHT", 6, 0)
            -- (the arrow, drawn: the font has none)
            for _, ln in ipairs({ { 7, 0, 17, 0 }, { 17, 0, 13.5, 3.5 }, { 17, 0, 13.5, -3.5 } }) do
                local l = vis:CreateLine(nil, "OVERLAY")
                l:SetThickness(1.4)
                l:SetColorTexture(unpack(T.textDim))
                l:SetStartPoint("RIGHT", F.spellText, ln[1], ln[2])
                l:SetEndPoint("RIGHT", F.spellText, ln[3], ln[4])
            end
            local nm = label()
            nm:SetPoint("LEFT", F.spellText, "RIGHT", 24, 0)
            nm:SetText(who)
        end) then pcall(clip.Hide, clip) return nil end
        return F
    end

    local function build(bf, spell, info)
        if S.built or InCombatLockdown() then return end
        S.built = true
        S.ids = wantedIDs(bf)
        local who = UnitName("player")
        if secret(who) or type(who) ~= "string" then who = "you" end

        local holder = CreateFrame("Frame", "MeniscusSelfBuff" .. sfx, UIParent)
        holder:SetFrameStrata("HIGH")
        holder:Hide()
        S.holder = holder
        local base = holder:GetFrameLevel()
        -- (measured on a label of our own first: the face's width is fixed
        -- from here on, wide enough for the longest of the buff's spells)
        local probe = holder:CreateFontString(nil, "OVERLAY")
        ns:SetFont(probe, 11, "", true)
        local sw = 0
        for _, n in ipairs(namesOf(bf)) do
            if known(n) then sw = math.max(sw, width(probe, shortName(n))) end
        end
        -- (0.1.1053: and of your weapon enchants, whose face is this wide too)
        local _, cls = UnitClass("player")
        for _, b in ipairs(CLASS_BUFFS[cls] or {}) do
            if b.imbue then
                for _, n in ipairs(namesOf(b)) do
                    if known(n) then sw = math.max(sw, width(probe, shortName(n))) end
                end
            end
        end
        local nw = width(probe, who)
        probe:SetText("")
        local d = H - 6
        local W = math.max(math.floor(3 + d + 6 + sw + 24 + nw + H / 2 + 2 + 0.5), H * 3)
        S.W = W
        holder:SetSize(W + GAP + TAIL, H)
        holder:SetPoint("BOTTOM", UIParent, "BOTTOM", 0, 110)

        local sb = CreateFrame("Button", "MeniscusSelfBuffCast" .. sfx, holder, "SecureActionButtonTemplate")
        S.sb = sb
        if not try("cast button", function()
            sb:SetPoint("TOPLEFT", holder, "TOPLEFT", 0, 0)
            sb:SetSize(W, H)
            sb:SetFrameLevel(base + 1)
            sb:RegisterForClicks("AnyDown", "AnyUp")
        end) then return end
        pcall(sb.HookScript, sb, "PreClick", took("the buff's"))

        local okG, gate = pcall(CreateFrame, "AuraContainer", "MeniscusSelfBuffGate" .. sfx, UIParent, "CustomAuraContainerTemplate")
        if not okG or type(gate) ~= "table" or type(gate.AddAuraGroup) ~= "function" then
            say("no aura container with groups (" .. tostring(gate) .. "): no self buff pill in a fight")
            return
        end
        S.gate = gate
        if not try("container", function()
            gate:SetFrameStrata("HIGH")
            gate:SetSize(1, 1)
            -- Empty, it is 1 wide: it then ends SLACK short of the face.
            gate:SetPoint("TOPLEFT", holder, "TOPLEFT", -(SLACK + 1), SLACK)
            gate:SetFrameLevel(base + 4)
            gate:SetUnit("player")
            if gate.SetEditModePreviewEnabled then pcall(gate.SetEditModePreviewEnabled, gate, false) end
        end) then return end
        -- With the buff on it is this wide: it then ends GAP past the face.
        local span = SLACK + 1 + W + GAP
        local sized = 0
        if not try("group by spell number", gate.AddAuraGroup, gate, "selfbuff", "HELPFUL", {
            maxFrameCount = 1,
            candidateFilters = { includeSpellIDs = S.ids },
            -- (nothing to see on its button: only the room it takes counts)
            initializeFrame = function(fr)
                if pcall(fr.SetSize, fr, span, H) then sized = sized + 1 end
                pcall(fr.EnableMouse, fr, false)
            end,
            layout = { elementWidth = span, elementHeight = H },
        }) then return end
        local F = face("", holder, holder, base, W, d, who, function(clip)
            clip:SetPoint("TOPLEFT", gate, "TOPRIGHT", 0, 0)
            clip:SetPoint("BOTTOMRIGHT", holder, "BOTTOMRIGHT", 0, -SLACK)
        end)
        if not F then return end
        S.icon, S.spellText, S.faces = F.icon, F.spellText, { F }
        S.base, S.who = base, who
        -- The light moves by a clock on a frame of OURS (the holder's
        -- child). Should the game refuse, it stops and says so once; the
        -- face stays as it stands.
        local fx = CreateFrame("Frame", "MeniscusSelfBuffLight" .. sfx, holder)
        local time, since, owed, dead = 0, 0, 0, false
        fx:SetScript("OnUpdate", function(_, dt)
            if dead then return end
            owed = owed + dt
            if owed < 0.0105 then return end
            dt, owed = owed * 0.5, 0
            time, since = time + dt, since + dt
            if since >= EVERY then since = 0 end
            for _, f in ipairs(S.faces) do
                if not f.off then
                    local ok, e = pcall(f.light, time, since)
                    if not ok then
                        dead = true
                        say("the light stopped: " .. tostring(e))
                    end
                end
            end
        end)
        -- (0.1.797) THE SPOT IS DEAD WHILE THE BUFF IS ON. The casting
        -- button lies there for the whole fight and took a click whether
        -- its face was seen or not (reported for the enchant's pill: an
        -- unseen button that casts). It can't be hidden in a fight, and
        -- whether the buff is on can't be read. So the game says it, as it
        -- does for the face: a frame that takes the mouse, over the button,
        -- hung between the holder's top and the container's BOTTOM edge.
        -- The container is 1 high empty and the pill's height with the
        -- buff on (AnchorUtil.ApplyFlowLayout: never under 1 by 1, else
        -- the element's size), so the guard is a line one pixel high while
        -- the buff is missing and covers the button while it is on. No
        -- size goes negative. Should the game refuse it, the pill works as
        -- it did before.
        local okB, block = pcall(_G.CreateFrame, "Frame", nil, holder, "DisableUntrustedLayoutScriptsTemplate")
        if okB and type(block) == "table" and try("guard over the casting button", function()
            block:SetFrameLevel(base + 5)
            block:SetPoint("TOPLEFT", holder, "TOPLEFT", 0, 0)
            block:SetPoint("BOTTOMRIGHT", gate, "BOTTOMLEFT", SLACK + 1 + W, -SLACK)
            block:EnableMouse(true)
        end) then
            S.block = block
        else
            if okB and type(block) == "table" then pcall(block.Hide, block) end
            say("no guard over the casting button: it takes a click with the buff on, as before")
        end
        -- (and one of our own for while the world map is open: the pill is
        -- unseen then, and a click on the map at its spot cast the buff)
        local mg = CreateFrame("Frame", nil, holder)
        mg:SetAllPoints(sb)
        mg:SetFrameLevel(base + 9)
        mg:EnableMouse(true)
        mg:Hide()
        S.mapGuard = mg
        S.ok = true
        say("built for " .. bf.name .. ": " .. sized .. " unseen buttons sized, face " .. W .. " wide")
    end


    -- (0.1.1053) THE WEAPON ENCHANT IN THE SAME PLACE. Asked for 2026-12-09
    -- ("behind" the self buff's pill, not a row over it); tried as a rig of
    -- its own in 0.1.907 (/men onetest), and of that trial the player said
    -- on 2026-12-16 "everything this touches is behaving as expected". What
    -- that trial's record showed: the game made a casting button with the
    -- no-layout-scripts aspect and let it be hung on the container; out of
    -- a fight, with the buff on, that button took the click and the enchant
    -- was cast. The fight's own lines were lost (the rig began its record
    -- anew after a reload); no refusal is on record from that fight.
    --   * S.eb: the enchant's casting button, hung as the guard S.block is:
    --     one unit high while the buff is missing (the buff's button under
    --     it takes the click), the whole spot while it is on. Shown only in
    --     a fight in which the enchant is offered here.
    --   * the enchant's face, under a clip between the holder's left and
    --     the container's RIGHT edge: one unit wide, left of everything,
    --     while the buff is missing, and over the face and its halo while
    --     it is on. Its parent S.ewrap is a plain frame of ours: whether
    --     the ENCHANT is missing can be read in a fight (the usual pill
    --     goes by it), so its strength is ours to set.
    --   * a guard over S.eb, hung the same way, under a plain frame S.egw
    --     that is shown while the enchant is ON or the map is up: the spot
    --     is then dead to the mouse, as the unseen pill's was (0.1.797).
    -- Built out of a fight, once the pill itself stands and a weapon
    -- enchant is known. Should the game refuse any part, S.eok stays unset
    -- and the enchant keeps its own pill a row up.
    local function buildEnchant()
        if S.ebuilt or not S.ok or InCombatLockdown() then return end
        S.ebuilt = true
        local holder, gate, W, base = S.holder, S.gate, S.W, S.base
        local function hung(f)
            f:SetPoint("TOPLEFT", holder, "TOPLEFT", 0, 0)
            f:SetPoint("BOTTOMRIGHT", gate, "BOTTOMLEFT", SLACK + 1 + W, -SLACK)
        end
        local okE, eb = pcall(CreateFrame, "Button", "MeniscusSelfBuffCastB" .. sfx, holder,
            "SecureActionButtonTemplate, DisableUntrustedLayoutScriptsTemplate")
        if not okE or type(eb) ~= "table" then
            say("the enchant's part: no casting button with the no-layout-scripts aspect (" .. tostring(eb) .. ")")
            return
        end
        if not try("the enchant's casting button", function()
            eb:Hide()
            eb:SetFrameLevel(base + 6)
            eb:RegisterForClicks("AnyDown", "AnyUp")
        end) or not try("the enchant's casting button, hung on the container", hung, eb) then
            pcall(eb.Hide, eb)
            return
        end
        local wrap = CreateFrame("Frame", nil, holder)
        wrap:SetAllPoints(holder)
        wrap:SetAlpha(0)
        local F = face("the enchant's ", wrap, holder, base, W, H - 6, S.who, function(clip)
            clip:SetPoint("TOPLEFT", holder, "TOPLEFT", -(SLACK + 1), SLACK)
            clip:SetPoint("BOTTOMRIGHT", gate, "BOTTOMRIGHT", 0, -2 * SLACK)
        end)
        if not F then return end
        F.off = true
        local gw = CreateFrame("Frame", nil, holder)
        gw:SetAllPoints(holder)
        gw:Hide()
        local okB, eg = pcall(_G.CreateFrame, "Frame", nil, gw, "DisableUntrustedLayoutScriptsTemplate")
        if not (okB and type(eg) == "table" and try("guard over the enchant's casting button", function()
            eg:SetFrameLevel(base + 7)
            hung(eg)
            eg:EnableMouse(true)
        end)) then
            if okB and type(eg) == "table" then pcall(eg.Hide, eg) end
            pcall(F.clip.Hide, F.clip)
            say("the enchant's part: no guard over its casting button, so left out")
            return
        end
        pcall(eb.HookScript, eb, "PreClick", took("the enchant's"))
        S.faces[#S.faces + 1] = F
        S.eb, S.eface, S.ewrap, S.egw = eb, F, wrap, gw
        S.eok = true
        say("the weapon enchant's part built")
    end
    -- The enchant for this fight in this pill's place (c: what to cast), or
    -- its part put away (nothing). Out of a fight only.
    local function carry(c)
        S.carrying = false
        if not S.eok then return false end
        local eb = S.eb
        S.eseen = nil
        S.ewrap:SetAlpha(0)
        S.eface.off = true
        S.egw:Hide()
        if not c then
            eb:SetAttribute("type", nil)
            eb:Hide()
            return false
        end
        eb:SetAttribute("type", "spell")
        eb:SetAttribute("spell", c.spell)
        eb:SetAttribute("unit", "player")
        S.eface.icon:SetTexture(c.icon)
        S.eface.spellText:SetText(shortName(c.spell))
        eb:Show()
        -- (dead to the mouse until a look says the enchant is missing)
        S.egw:Show()
        S.carrying = true
        return true
    end
    -- In a fight, twice a second: is the enchant missing? Its face is then
    -- seen (where the game opens its clip: with the buff on) and its
    -- button takes the click; else nothing is seen and the guard lies over
    -- the button. Nothing guarded is touched. (The world map needs no word
    -- here: the holder is unseen while it is open, and S.mapGuard lies
    -- over the whole spot, above this button.)
    function S.elook(missing)
        if not (S.eok and S.carrying) then return end
        local on = (missing == true)
        if S.eseen == on then return end
        S.eseen = on
        S.ewrap:SetAlpha(on and 1 or 0)
        S.eface.off = not on
        if on then S.egw:Hide() else S.egw:Show() end
        S.lowLook()
    end
    -- (0.1.1255) THE BUFF RUNNING LOW. Out of a fight the usual pill offers
    -- a buff early (QB:Threshold); in a fight this pill showed only once it
    -- had gone. The time left can't be read in a fight, so the game shows it,
    -- by the road tried in 0.1.784 (/men lowtest) and seen working by the
    -- player on 2026-12-23 ("55 works"): an aura button takes a status bar
    -- of ours and runs it as a timer over the buff's whole length
    -- (Blizzard_CustomAuraButton.lua: SetDurationBar, ApplyDurationBar). The
    -- bar is far wider than the screen and unseen, filling with elapsed
    -- time; a clip from its left end to its fill's edge; the plate under
    -- the clip, at the pill's spot. The bar is set so the edge crosses the
    -- plate as the buff reaches the threshold: the plate wipes in from the
    -- left over LOW_WIPE of the buff's length, and nothing of ours learns
    -- the time.
    --   * S.low.gate: a container of its own with ONE slot (a group makes
    --     ten buttons, and which of them holds the buff can't be known).
    --     All of the plate hangs under that slot's button, so it goes with
    --     the buff (the "missing" face takes over) and starts anew when the
    --     buff is cast again. Nothing under an aura button may be touched
    --     once it is made (the game denies it while auras are secret), so
    --     the plate is dressed once and for all as the button is made.
    --   * S.low.wrap: a plain frame of ours, the container's parent, always
    --     SHOWN (a container follows your buffs only while it is) and seen
    --     by its alpha alone: in a fight, the map not up, and the enchant's
    --     face not in this place.
    --   * the time left is written by the game into a text of ours
    --     (SetDurationText); the plate stands without it if that is refused.
    -- A WARNING, NOT A BUTTON: with the buff on, the spot is dead to the
    -- mouse (S.block) or the enchant's (S.eb), as before. Letting a click
    -- through only while the buff is low needs the game to size something
    -- that takes the mouse by the time, and no way seen working does that.
    -- The buff's length must be on file (lengthOf): made at the first look
    -- after the buff has been seen on you out of a fight. The threshold is
    -- the length's as it was when this was made; another length takes a
    -- reload.
    local function buildLow(bf, spell, info)
        if S.lbuilt or not S.ok or InCombatLockdown() then return end
        local length = lengthOf(bf)
        if not length then return end
        S.lbuilt = true
        if length < LOW_LEAST then
            say("the low part: left out, " .. bf.name .. " lasts only " .. math.floor(length + 0.5) .. " s")
            return
        end
        local holder, W, base = S.holder, S.W, S.base
        local q = QB:Threshold(length) / length
        -- (for trying it without the wait: /men lowwarn <share left>)
        local asked = type(MinimalUIDB) == "table" and MinimalUIDB.lowShare
        if type(asked) == "number" then q = asked end
        q = math.max(0.05, math.min(0.95, q))
        local wrap = CreateFrame("Frame", "MeniscusSelfBuffLow" .. sfx, UIParent)
        wrap:SetFrameStrata("HIGH")
        wrap:SetSize(1, 1)
        wrap:SetPoint("TOPLEFT", holder, "TOPLEFT", 0, 0)
        wrap:SetAlpha(0)
        local okC, cont = pcall(CreateFrame, "AuraContainer", "MeniscusSelfBuffLowGate" .. sfx, wrap, "CustomAuraContainerTemplate")
        if not okC or type(cont) ~= "table" or type(cont.AddAuraSlot) ~= "function" then
            say("the low part: no aura container with slots (" .. tostring(cont) .. ")")
            return
        end
        if not try("the low part: container", function()
            cont:SetSize(W, H)
            cont:SetPoint("TOPLEFT", holder, "TOPLEFT", 0, 0)
            cont:SetFrameLevel(base + 3)
            cont:SetUnit("player")
            if cont.SetEditModePreviewEnabled then pcall(cont.SetEditModePreviewEnabled, cont, false) end
        end) then return end
        -- (our typeface, asked of a text of our own: one under an aura
        -- button must not be on the list of texts restyled later)
        local pf = holder:CreateFontString(nil, "OVERLAY")
        ns:SetFont(pf, 11, "", true)
        local okF, file, _, flags = pcall(pf.GetFont, pf)
        if not okF or type(file) ~= "string" then file = nil end
        -- The fill's edge is at (the bar's left end + long * the share gone).
        -- It stands LOW_M past the plate's right end when (1 - q) has gone,
        -- and LOW_M before its left end LOW_WIPE earlier.
        local long = (W + 2 * LOW_M) / LOW_WIPE
        local left = W + LOW_M - long * (1 - q)
        local DIR = Enum and Enum.StatusBarTimerDirection
        local d = H - 6
        local said, timed
        if not try("the low part: slot by spell number", cont.AddAuraSlot, cont, "low", "HELPFUL", {
            candidateFilters = { includeSpellIDs = S.ids },
            initializeFrame = function(fr)
                local step = "the button"
                local ok, e = pcall(function()
                    fr:SetPoint("TOPLEFT", cont, "TOPLEFT", 0, 0)
                    fr:SetSize(W, H)
                    pcall(fr.EnableMouse, fr, false)
                    step = "the bar"
                    local bar = _G.CreateFrame("StatusBar", nil, fr)
                    bar:SetSize(long, H)
                    bar:SetPoint("LEFT", fr, "LEFT", left, 0)
                    bar:SetStatusBarTexture("Interface/Buttons/WHITE8x8")
                    bar:SetStatusBarColor(1, 1, 1, 0)
                    bar:SetMinMaxValues(0, 1)
                    bar:SetValue(0)
                    local fill = bar:GetStatusBarTexture()
                    step = "the clip"
                    local clip = _G.CreateFrame("Frame", nil, fr)
                    clip:SetClipsChildren(true)
                    clip:SetPoint("TOPLEFT", bar, "TOPLEFT", 0, LOW_M)
                    clip:SetPoint("BOTTOMRIGHT", fill, "BOTTOMRIGHT", 0, -LOW_M)
                    step = "the plate"
                    local vis = _G.CreateFrame("Frame", nil, clip)
                    vis:SetPoint("TOPLEFT", fr, "TOPLEFT", 0, 0)
                    vis:SetSize(W, H)
                    -- (the pill's shape, as the faces draw it: two round caps
                    -- and a band; an amber hairline under a dark fill)
                    local function shape(sub, inset, r, g, bl, al)
                        local dd = H - inset * 2
                        for _, c in ipairs({ { "LEFT", inset }, { "RIGHT", -inset } }) do
                            local m = vis:CreateMaskTexture()
                            m:SetTexture(CIRCLE, "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
                            m:SetSize(dd, dd)
                            m:SetPoint(c[1], vis, c[1], c[2], 0)
                            local t = vis:CreateTexture(nil, "BACKGROUND", nil, sub)
                            t:SetSize(dd / 2, dd)
                            t:SetPoint(c[1], vis, c[1], c[2], 0)
                            t:SetColorTexture(r, g, bl, al)
                            t:AddMaskTexture(m)
                        end
                        local band = vis:CreateTexture(nil, "BACKGROUND", nil, sub)
                        band:SetPoint("TOPLEFT", vis, "TOPLEFT", H / 2, -inset)
                        band:SetPoint("BOTTOMRIGHT", vis, "BOTTOMRIGHT", -H / 2, inset)
                        band:SetColorTexture(r, g, bl, al)
                    end
                    shape(0, 0, LOW_RIM[1], LOW_RIM[2], LOW_RIM[3], 0.85)
                    shape(2, 1.5, 0.06, 0.06, 0.07, 0.97)
                    local im = vis:CreateMaskTexture()
                    im:SetTexture(CIRCLE, "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
                    im:SetSize(d, d)
                    im:SetPoint("LEFT", vis, "LEFT", 3, 0)
                    local ic = vis:CreateTexture(nil, "ARTWORK")
                    ic:SetSize(d, d)
                    ic:SetPoint("LEFT", vis, "LEFT", 3, 0)
                    ic:SetTexCoord(0.08, 0.92, 0.08, 0.92)
                    ic:SetTexture(info.iconID)
                    ic:AddMaskTexture(im)
                    local function label(r, g, bl)
                        local fs = vis:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
                        if file then pcall(fs.SetFont, fs, file, 11, flags or "") end
                        fs:SetTextColor(r, g, bl)
                        fs:SetWordWrap(false)
                        return fs
                    end
                    local nm = label(T.text[1], T.text[2], T.text[3])
                    nm:SetPoint("LEFT", ic, "RIGHT", 6, 0)
                    nm:SetText(shortName(spell))
                    local tm = label(LOW_RIM[1], LOW_RIM[2], LOW_RIM[3])
                    tm:SetPoint("RIGHT", vis, "RIGHT", -(H / 2 - 1), 0)
                    step = "handing the bar to the game"
                    fr:SetDurationBar(bar, { direction = DIR and DIR.ElapsedTime or 0 })
                    local okT, eT = pcall(fr.SetDurationText, fr, tm)
                    timed = okT and "written by the game" or ("REFUSED " .. tostring(eT))
                end)
                said = ok and "dressed" or ("REFUSED at " .. step .. ": " .. tostring(e))
            end,
        }) then return end
        if said ~= "dressed" then
            say("the low part: the plate " .. tostring(said or "was not dressed (the game did not run the dressing)"))
            return
        end
        S.low = { wrap = wrap, gate = cont }
        S.lok = true
        say(string.format("the low part built for %s: plate at %.0f%% left of %d s; the time left: %s",
            bf.name, q * 100, math.floor(length + 0.5), tostring(timed)))
    end
    -- Is the low plate to be seen? Only in a fight (out of one the usual
    -- pill offers the buff early), not under the map, and not where the
    -- enchant's face stands. By the wrap's alpha: nothing guarded.
    function S.lowLook()
        if not S.lok then return end
        local on = (S.lowFight and not mapUp() and not (S.carrying and S.eseen == true)) and true or false
        if S.lowSeen == on then return end
        S.lowSeen = on
        S.low.wrap:SetAlpha(on and 1 or 0)
    end
    -- (the fight is over, or this pill has no part in it)
    function S.rest()
        S.lowFight = false
        S.lowLook()
    end
    -- Made if it is not yet; is there a pill to show? (0.1.1053: and the
    -- enchant's part, once a weapon enchant is known. 0.1.1255: and the low
    -- part, once the buff's length is on file.)
    function S.ready(bf, spell, info)
        if not S.built then build(bf, spell, info) end
        if S.ok and not S.lbuilt and not InCombatLockdown() then
            local ok, e = pcall(buildLow, bf, spell, info)
            if not ok then
                S.lbuilt = true
                say("the low part: " .. tostring(e))
            end
        end
        if S.ok and not S.ebuilt and not InCombatLockdown() then
            local _, cls = UnitClass("player")
            for _, b in ipairs(CLASS_BUFFS[cls] or {}) do
                if b.imbue and bestSpell(b) then
                    local ok, e = pcall(buildEnchant)
                    if not ok then say("the enchant's part: " .. tostring(e)) end
                    break
                end
            end
        end
        return S.ok and true or false
    end
    -- Set up for this fight, its face's middle at x. c: the weapon enchant
    -- to offer in this pill's place, or nothing.
    function S.arm(bf, spell, info, rel, rp, x, y, c)
        sync(bf)
        S.icon:SetTexture(info.iconID)
        S.spellText:SetText(shortName(spell))
        local sb, holder = S.sb, S.holder
        sb:SetAttribute("type", "spell")
        sb:SetAttribute("spell", spell)
        sb:SetAttribute("unit", "player")
        holder:ClearAllPoints()
        -- (the holder is wider than the face, to its right)
        holder:SetPoint("BOTTOM", rel, rp, x + (GAP + TAIL) / 2, y)
        carry(c)
        S.lowFight = true
        S.mapLook()
        holder:Show()
    end
    -- Unseen, and dead to the mouse, while the world map is open.
    function S.mapLook()
        local up = mapUp()
        S.holder:SetAlpha(up and 0 or 1)
        if S.mapGuard then
            if up then S.mapGuard:Show() else S.mapGuard:Hide() end
        end
        S.lowLook()
    end
    S.sync = sync
    return S
    end -- make

    local pills, count = {}, 0
    local function pillFor(bf)
        local P = pills[bf.name]
        if not P then
            count = count + 1
            P = make(count)
            pills[bf.name] = P
        end
        return P
    end

    -- As a fight begins (before the game locks the buttons). withPill: the
    -- weapon enchant's pill is set up for this fight too. The first pill
    -- takes the usual pill's place, the others stand over it in the
    -- class's order, the enchant's on top: which of them will be needed
    -- can't be known, and nothing can be moved once the fight is on.
    -- (0.1.852, seen with a screenshot: "it's in an odd place in combat".
    -- Until then the others stood to the RIGHT of the first: off the
    -- character panel, across the action bar and into the orb. One over
    -- another they stay on the panel's middle; the party above makes room
    -- by QB.FightRows. A pill whose lower neighbour is not needed stands a
    -- row up with nothing under it: that can't be helped without moving it.)
    QB.ROW_STEP = H + 9
    -- How many pills can stand one over another in a fight: each self
    -- buff's, and the weapon enchant's.
    -- (0.1.1053) With a self buff the enchant stands in the first one's
    -- place and takes no row of its own, unless the old way is asked for
    -- or the game refused the part that does it.
    function QB.OnePlace()
        if oldWay() then return false end
        local e = eligible()[1]
        if not e then return false end
        local P = pills[e[1].name]
        if P and P.ebuilt and not P.eok then return false end
        return true
    end
    function QB.FightRows()
        local n = #eligible()
        local _, cls = UnitClass("player")
        for _, bf in ipairs(CLASS_BUFFS[cls] or {}) do
            if bf.imbue and not skipped(bf.name) and bestSpell(bf) then
                if not QB.OnePlace() then n = n + 1 end
                break
            end
        end
        return n
    end
    -- As a fight begins: can the first self buff's pill take the enchant?
    function QB.SelfCarry()
        if InCombatLockdown() then return false end
        local list = eligible()
        if #list == 0 then return false end
        if oldWay() then
            note("a fight began: the enchant on its own pill, as asked")
            return false
        end
        for _, e in ipairs(list) do
            local P = pillFor(e[1])
            if P.ready(e[1], e[2], e[3]) then
                if P.eok then return true end
                note("a fight began: the enchant on its own pill (its part in the buff's could not be made)")
                return false
            end
        end
        return false
    end
    -- In a fight: the enchant missing or not, told to the pill that has it.
    function QB.SelfLook(missing)
        for _, P in pairs(pills) do
            if P.carrying then P.elook(missing) end
        end
    end
    -- withPill: the usual pill is set up for the enchant and is raised over
    -- the self buffs' pills. c: the enchant is offered in the first self
    -- buff's place (then the usual pill is not set up at all). Hands back
    -- whether any pill is up; QB.SelfCarried() says whether the enchant
    -- was taken.
    local carriedNow = false
    function QB.SelfCarried() return carriedNow end
    function QB.SelfArm(withPill, c)
        if InCombatLockdown() then return false end
        carriedNow = false
        local list = eligible()
        local live = {}
        for _, e in ipairs(list) do live[e[1].name] = true end
        for name, P in pairs(pills) do
            if not live[name] and P.holder then
                P.holder:Hide()
                P.rest()
            end
        end
        local p, rel, rp, x, y
        if QB.Place then pcall(QB.Place) end -- (where the pill sits now)
        if btn then p, rel, rp, x, y = btn:GetPoint(1) end
        if not (p and rel) or secret(x) or secret(y) then p, rel, rp, x, y = "BOTTOM", UIParent, "BOTTOM", 0, 110 end
        local rows, any, carried = 0, nil, false
        for _, e in ipairs(list) do
            pcall(learn, e[1]) -- (what is on you as the fight begins, while it can be read)
            pcall(noteLength, e[1])
            local P = pillFor(e[1])
            if P.ready(e[1], e[2], e[3]) then
                P.arm(e[1], e[2], e[3], rel, rp, x, y + rows * QB.ROW_STEP, rows == 0 and c or nil)
                if P.carrying then
                    carried = true
                    note("a fight began: the enchant in the buff's place")
                end
                rows, any = rows + 1, true
            end
        end
        if withPill and btn and rows > 0 then
            btn:ClearAllPoints()
            btn:SetPoint(p, rel, rp, x, y + rows * QB.ROW_STEP)
        end
        carriedNow = carried
        return any or false
    end
    function QB.SelfDisarm()
        if InCombatLockdown() then return end
        carriedNow = false
        for _, P in pairs(pills) do
            if P.holder then
                P.holder:Hide()
                P.rest()
            end
        end
    end
    -- (the world map: the pills are drawn above it, so they go unseen
    -- while the map is open; they can't be hidden in a fight)
    function QB.SelfMapLook()
        for _, P in pairs(pills) do
            if P.holder then P.mapLook() end
        end
    end

    -- Out of a fight, each time your buffs change: does a buff carry a
    -- number its list lacks (readable then)? It is kept and the game told.
    local ev = CreateFrame("Frame")
    ev:RegisterUnitEvent("UNIT_AURA", "player")
    ev:SetScript("OnEvent", function()
        if InCombatLockdown() then return end
        pcall(function()
            for _, e in ipairs(eligible()) do
                local bf = e[1]
                learn(bf)
                noteLength(bf)
                local P = pills[bf.name]
                if P and P.ok then
                    P.sync(bf)
                    P.ready(bf, e[2], e[3]) -- (the low part, once its length is known)
                end
            end
        end)
    end)
    -- Made ahead of the first fight (a dozen frames each: not as it begins).
    C_Timer.After(6, function()
        if InCombatLockdown() then return end
        for _, e in ipairs(eligible()) do
            pcall(learn, e[1])
            pcall(noteLength, e[1])
            local ok, err = pcall(function() pillFor(e[1]).ready(e[1], e[2], e[3]) end)
            if not ok then say("building failed: " .. tostring(err)) end
        end
    end)
end

-- A SELF BUFF RUNNING LOW IN A FIGHT: the trial of 0.1.784 (/men lowtest) was
-- seen working on 2026-12-23 and is gone; the tag stage/before-low-warning has
-- it. The real thing is in the block above, "THE BUFF RUNNING LOW".

-- /men lowwarn [share | off]: for trying the low warning without the wait.
-- share: how much of the buff's length is left when the plate shows (0.9:
-- once a tenth has gone); off: the usual rule again. The plate is made once
-- a session, so either takes a /reload.
ns.commands.lowwarn = function(rest)
    if not MinimalUIDB then return end
    rest = (rest or ""):match("^%s*(.-)%s*$")
    local q = tonumber(rest)
    if rest == "off" then
        MinimalUIDB.lowShare = nil
    elseif q and q > 0 and q < 1 then
        MinimalUIDB.lowShare = q
    end
    local now = MinimalUIDB.lowShare
    ns:Print(type(now) == "number"
        and string.format("In a fight a self buff shows as running low with %.0f%% of its time left. /reload for it to take; /men lowwarn off for the usual rule.", now * 100)
        or "In a fight a self buff shows as running low by the usual rule (two minutes, or a quarter of its length). /men lowwarn 0.9 shows it early, for a try; /reload after either.")
end

-- /men oneplace [old | new]: where the weapon enchant is offered in a fight
-- for a character with a self buff (see "THE WEAPON ENCHANT IN THE SAME
-- PLACE"). The trial of 0.1.907 (/men onetest) is gone; the tag
-- stage/before-one-place has it.
ns.commands.oneplace = function(rest)
    if not MinimalUIDB then return end
    rest = (rest or ""):match("^%s*(.-)%s*$")
    if rest == "old" then
        MinimalUIDB.oneplaceOld = true
    elseif rest == "new" then
        MinimalUIDB.oneplaceOld = nil
    end
    ns:Print(MinimalUIDB.oneplaceOld
        and "In a fight your weapon enchant has its own pill, over your self buff's. /men oneplace new puts both in one place."
        or "In a fight your weapon enchant is offered in your self buff's place once that buff is on. /men oneplace old gives it its own pill again.")
    if rest == "old" or rest == "new" then
        local U = ns.modules and ns.modules.UnitFrames
        if U and U.LayoutParty then pcall(U.LayoutParty, U) end
    end
end

-- /men quickbuff : what it would cast now and why nothing shows.
ns.commands.quickbuff = function()
    if InCombatLockdown() then return ns:Print("Quick Buff is paused in combat.") end
    local ok, err = pcall(scan)
    if not ok then return ns:Print("scan error: " .. tostring(err)) end
    if nextCast then
        ns:Print(string.format("next: %s on %s (%d casts needed)", nextCast.spell, tostring(nextCast.unit), count))
    else
        ns:Print("Everyone's buffed (or nothing you know applies).")
    end
    if QB.lastError then ns:Print("last error: " .. tostring(QB.lastError)) end
end
