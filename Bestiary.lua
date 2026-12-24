local _, ns = ...
local CreateFrame = ns.CreateFrame or CreateFrame
local T = ns.Theme

-- Bestiary (0.1.560): what you have learned of the creatures you meet, kept
-- as you go and browsable (/men bestiary, or from the inspect window on a
-- creature). The record began in Inspect.lua (0.1.530) as "what you have
-- seen"; it lives here now and notes more.
--
-- One small record for each KIND of creature (not each one), written only
-- when something is learned. (A number below zero is made up: a creature
-- known by its name alone so far, met in a dungeon. See "In a dungeon".)
--   MinimalUIDB.bestiary[npcID] = {
--     n  = name,            lo, hi = levels seen,
--     t  = kind (Beast),    f = family (Cat),   cl = rank (elite, rare...),
--     ag = 1 hostile / 0 neutral,
--     z  = { [zone] = true }            where (6 at most); for an instance
--          the value is what sort it is ("party", "raid"), not true,
--     (0.1.592) mana = true (it has mana), uc = its class as the game has
--          it (MAGE, WARRIOR...), tame = true (a hunter was told so),
--          sk = how its corpse is gathered (leather / herb / rock / bolts),
--          qs = { [quest name] = true } quests it counted for (4),
--          rep = { [faction] = change per kill } (3),
--          xp = experience for a kill, xl = your level when it gave that,
--          cn = coin found on its corpses in all (copper),
--     dsp = { [display id] = true }     its looks (0.1.575, 12 at most):
--          one creature can wear several bodies (a Southsea Brigand is a
--          gnoll, a troll, a human... and still the one creature to the
--          game, with one set of numbers),
--     hp = { [level] = health }         its full health at that level,
--     hs = { [level] = { [health worked out] = times } }  the samples,
--     he = { [level] = the one most often seen },  hn = how often (below),
--     c  = { [spell name] = spell id or true }   what it casts (16): cast
--          bars, and since 0.1.579 casts with no bar (instant ones) where
--          the game says what they were,
--     cc = { [spell name] = kind }      how it takes control of you: STUN,
--          FEAR, ROOT, SILENCE... (0.1.588, from the game's own "loss of
--          control" notice, with the spell kept in c),
--     dbt = { [debuff name] = Magic / Poison / Disease / Curse },
--     db = { [debuff name] = spell id or true }  what it leaves on you (12):
--          the debuffs found on you when a fight with it ends,
--     hit = { [attack name] = hardest hit on you } (from death recaps),
--     q  = { { t = what it said, k = "yell" / "emote" / nil (said),
--              l = language, u = true when you did not understand it } } (12),
--     k  = kills,           kd = times it killed you,
--     ln = corpses of it you have looted,   lk = kills since loot was
--          counted (0.1.571): the loot rates are out of the larger,
--     l  = { [itemID] = corpses that had it }   its loot table (60 items),
--     d  = { [itemID] = times }         older tallies, from before corpses
--                                       were counted (quest items, green+)
--   }
-- Where it comes from: whatever you target, point at, or see a nameplate
-- of (name, level, kind, health when the game will say it); cast bars on
-- your target and on nameplates; a death with it targeted and yours (a
-- kill); the loot window; and the death recap, which is the only place an
-- attack without a cast bar and the size of a hit can be read: there is no
-- combat log for addons on this client.

local B = ns:NewModule("Bestiary", { enabled = true, collapsed = {} })
ns.Bestiary = B

local MEDIA = "Interface/AddOns/Meniscus/Media/"
local FILL = { 0.06, 0.06, 0.07, 0.97 }
local ELITE, RARE = { 0.95, 0.76, 0.34, 1 }, { 0.62, 0.78, 0.96, 1 }
local RED = { 0.92, 0.38, 0.35, 1 }
local RANK = { elite = "Elite", rareelite = "Rare elite", rare = "Rare", worldboss = "Boss" }
local MELEE_ICON = "Interface/Icons/Ability_MeleeDamage"

local function secret(v) return issecretvalue and issecretvalue(v) end
local call = ns.Call
local function plain(v) return type(v) == "number" and not secret(v) end
local function str(v) return type(v) == "string" and not secret(v) and v ~= "" end
local function isTrue(v) return not secret(v) and v == true end
local function count(t) local n = 0; for _ in pairs(t) do n = n + 1 end return n end
local nameIndex -- (name to id, built when first asked for; thrown away when a creature is added)

-- ── The record ────────────────────────────────────────────────────────────
local function npcOf(guid)
    if type(guid) ~= "string" or secret(guid) then return end
    local kind, id = guid:match("^(%a+)%-%d+%-%d+%-%d+%-%d+%-(%d+)%-")
    if kind == "Creature" or kind == "Vehicle" then return tonumber(id) end
end
local function npcID(unit)
    local g = call(UnitGUID, unit)
    local id = npcOf(g)
    if id then return id, g end
end
local function record(id, make)
    if not (id and MinimalUIDB) then return end
    local all = MinimalUIDB.bestiary
    if not all then
        if not make then return end
        all = {}; MinimalUIDB.bestiary = all
    end
    local r = all[id]
    if not r and make then r = {}; all[id] = r end
    return r
end
B.npcID, B.record = npcID, record

-- ── What other players have learned ───────────────────────────────────────
-- (0.1.571) BestiaryData.lua, shipped with the addon, is everyone's
-- records put together (dist/bestiary_merge.py, from the files players
-- send: "/men bestiary export", then "Share Bestiary.bat"). It is read
-- only. What is shown of a creature is that and your own record as one:
-- names and kinds from yours first, levels and health the widest, attacks,
-- zones and speech together, loot counts added up. Your kills, your
-- deaths and the list of what you have met stay your own.
-- Your own counts must not be added twice once your file is part of the
-- shipped data: the data names who is in it and which export of theirs
-- (from[who] = time of export), and each export leaves a note here of the
-- counts it sent (MinimalUIDB.bestiarySent[time]), which are taken off.
local SH = ns.BestiaryShared or {}
SH.r, SH.from = SH.r or {}, SH.from or {}
local views = {}
local function sentCounts()
    local who = MinimalUIDB and MinimalUIDB.bestiaryWho
    local at = who and SH.from[who]
    if not at then return nil, false end
    return MinimalUIDB.bestiarySent and MinimalUIDB.bestiarySent[at] or nil, true
end
local function addCount(own, shared, sent, included)
    own, shared = own or 0, shared or 0
    if not included then return own + shared end
    if sent then return math.max(own, own + shared - sent) end
    return math.max(own, shared) -- (yours is in there, how much is not known)
end
local function view(id)
    local own = record(id)
    local sh = SH.r[id]
    if not sh then return own end
    local v = views[id]
    if v then return v end
    local met = own ~= nil and own.n ~= nil
    own = own or {}
    local sent, included = sentCounts()
    local s = sent and (sent[id] or {})
    v = { shared = true, met = met, n = own.n or sh.n, t = own.t or sh.t, f = own.f or sh.f,
          cl = own.cl or sh.cl, ag = own.ag or sh.ag, k = own.k, kd = own.kd, d = own.d }
    v.lo = (own.lo and sh.lo) and math.min(own.lo, sh.lo) or own.lo or sh.lo
    v.hi = (own.hi and sh.hi) and math.max(own.hi, sh.hi) or own.hi or sh.hi
    if not v.hi then v.lo = nil end
    -- (0.1.875: who it is to talk to, where it stands and what it sells are
    -- yours alone: nothing of it is shared, so nothing of it is merged.)
    v.ro, v.sub, v.at, v.vs, v.vn, v.vt, v.np = own.ro, own.sub, own.at, own.vs, own.vn, own.vt, own.np
    v.sz = own.sz -- (0.1.1072: where in its zones, yours alone for now)
    v.sn = own.sn -- (0.1.1075: and how many were first seen at each)
    for _, key in ipairs({ "mana", "uc", "tame", "sk", "xp", "xl" }) do
        if own[key] ~= nil then v[key] = own[key] else v[key] = sh[key] end
    end
    -- (coin for a kill: your own corpses if you have any, else the others')
    if own.cn then v.cn, v.cb = own.cn, math.max(own.lk or 0, own.ln or 0)
    elseif sh.cn then v.cn, v.cb = sh.cn, math.max(sh.lk or 0, sh.ln or 0) end
    for _, key in ipairs({ "z", "c", "hp", "hit", "dsp", "db", "cc", "dbt", "qs", "rep" }) do
        if own[key] or sh[key] then
            local t = {}
            for k, val in pairs(sh[key] or {}) do t[k] = val end
            for k, val in pairs(own[key] or {}) do
                local have = t[k]
                if have == nil or have == true or (type(val) == "number" and type(have) == "number" and val > have) then t[k] = val end
            end
            v[key] = t
        end
    end
    if own.he or sh.he then
        v.he, v.hn = {}, {}
        for _, src in ipairs({ sh, own }) do
            for l, h in pairs(src.he or {}) do
                local n = src.hn and src.hn[l] or 1
                if not v.he[l] or h < v.he[l] then v.he[l] = h end
                v.hn[l] = (v.hn[l] or 0) + n
            end
        end
    end
    if own.q or sh.q then
        local q, has = {}, {}
        for _, list in ipairs({ own.q or {}, sh.q or {} }) do
            for _, line in ipairs(list) do
                if not has[line.t] and #q < 16 then has[line.t] = true; q[#q + 1] = line end
            end
        end
        v.q = q
    end
    v.ln = addCount(own.ln, sh.ln, s and (s.ln or 0), included)
    v.lk = addCount(own.lk, sh.lk, s and (s.lk or 0), included)
    if own.l or sh.l then
        v.l = {}
        for item in pairs(sh.l or {}) do v.l[item] = true end
        for item in pairs(own.l or {}) do v.l[item] = true end
        for item in pairs(v.l) do
            v.l[item] = addCount(own.l and own.l[item], sh.l and sh.l[item], s and (s.l and s.l[item] or 0), included)
        end
    end
    views[id] = v
    return v
end
B.view = view -- (read by Arena.lua too: the fields' names are not ours alone, see "COPIED ELSEWHERE" at the health row)

-- Something was learned: whoever shows it redraws (soon, not now).
local listeners = {}
function B.OnChange(fn) listeners[#listeners + 1] = fn end
-- (0.1.913, for the Arena's cards: a kill counted, and someone talked to.
-- Kept on B: the file is near its limit of names.)
B.killHeard, B.talkHeard = {}, {}
function B.OnKill(fn) B.killHeard[#B.killHeard + 1] = fn end
function B.OnTalk(fn) B.talkHeard[#B.talkHeard + 1] = fn end
local function changed(id)
    if id then views[id] = nil else wipe(views) end
    for _, fn in ipairs(listeners) do pcall(fn, id) end
end

-- "/men bestiary export": your records, without your kills and deaths, set
-- down where "Share Bestiary.bat" can lift them out of the saved file
-- (MinimalUIDB.bestiaryOut, written at the next reload or logout), under a
-- made-up id that says only "the same sender as before".
local function copy(t)
    local c = {}
    for k, v in pairs(t) do c[k] = type(v) == "table" and copy(v) or v end
    return c
end
-- (What never leaves this machine: your kills and deaths, and since 0.1.875
-- everything kept of who you talk to.)
local OWN_ONLY = { k = true, kd = true, d = true, ro = true, sub = true, at = true, vs = true, vn = true, vt = true, np = true, sz = true, sn = true }
B.OWN_ONLY = OWN_ONLY
local function export()
    local all = MinimalUIDB and MinimalUIDB.bestiary
    if not all or not next(all) then return ns:Print("Nothing in the bestiary to share yet.") end
    local who = MinimalUIDB.bestiaryWho
    if not who then
        who = string.format("%06x%06x%06x", math.random(0, 0xffffff), math.random(0, 0xffffff), math.random(0, 0xffffff))
        MinimalUIDB.bestiaryWho = who
    end
    local at = time()
    local out, snap, n = {}, {}, 0
    for id, r in pairs(all) do
        -- (not one known by its name alone: its number here is made up)
        if r.n and id > 0 and not r.np then
            local c = {}
            for k, v in pairs(r) do
                if not OWN_ONLY[k] then c[k] = type(v) == "table" and copy(v) or v end
            end
            if c.ag == 2 then c.ag = nil end -- (friendly to YOU: another reader may be of the other side)
            out[id] = B.Debuffs and B.Debuffs.Share(c) or c -- (0.1.888: no debuff known by reasoning alone)
            n = n + 1
            if r.ln or r.lk or r.l then snap[id] = { ln = r.ln, lk = r.lk, l = r.l and copy(r.l) or nil } end
        end
    end
    MinimalUIDB.bestiaryOut = { v = 1, who = who, at = at, r = out }
    local sent = MinimalUIDB.bestiarySent or {}
    MinimalUIDB.bestiarySent = sent
    sent[at] = snap
    local stamps = {}
    for t in pairs(sent) do stamps[#stamps + 1] = t end
    table.sort(stamps)
    for i = 1, #stamps - 4 do sent[stamps[i]] = nil end -- (the last four exports' notes are kept)
    ns:Print(n .. " creatures set down for sharing. Reload (/reload) or log out, then double-click \"Share Bestiary.bat\" in the Meniscus folder.")
end

local function zoneNow()
    local z = call(GetRealZoneText)
    if not str(z) then z = call(GetZoneText) end
    return str(z) and z or nil
end
B.zoneNow = zoneNow

-- ── In a dungeon (0.1.622; reworked 0.1.645) ──────────────────────────────
-- Inside an instance the game hides who a creature is: its name comes back
-- hidden and so does the rest of what observe() goes by (a whole run of the
-- Wailing Caverns left twenty creatures with loot and no name, and some 230
-- kills of "a creature not in the book"). What is still said in the clear:
--   the experience line, with the name;
--   a corpse being looted, with which creature it was (its number);
--   your target's level and rank, with no name to them;
--   a boss's name, as its fight begins (MinimalUIDB.bossNames, UnitFrames).
-- So a dungeon's creature comes into the book by two doors, and the two are
-- made one:
--   * by its NAME, the moment one dies (the experience line): a record
--     under a made-up number below zero, which holds its kills, what a kill
--     is worth, where, and the level and rank of the one that died if it was
--     your target;
--   * by its NUMBER, when you loot one: a record with no name yet, which
--     holds the loot. Its name is asked of the game's own tooltip (askName,
--     below), which only answers once you are out of the instance.
-- The moment the numbered one gets its name, the other is folded into it.
-- (Until 0.1.645 what was known by name was kept out of the book until
-- then, in MinimalUIDB.bestiaryPend: a creature killed and never looted BY
-- YOU, which in a group is most of them, was never in it at all.)
local function idByName(name)
    local all = MinimalUIDB and MinimalUIDB.bestiary
    if not all then return end
    if not nameIndex then
        nameIndex = {}
        -- (a numbered record before one known by name alone, should both be there)
        for id, r in pairs(all) do
            if r.n and (id > 0 or nameIndex[r.n] == nil) then nameIndex[r.n] = id end
        end
    end
    return nameIndex[name]
end
-- The record of a creature known by its name alone: made here.
local function nameOnly(name)
    if not (MinimalUIDB and str(name)) then return end
    local n = 0
    for id in pairs(MinimalUIDB.bestiary or {}) do if id < 0 then n = n + 1 end end
    if n >= 400 then return end
    local seq = (MinimalUIDB.bestiarySeq or 0) + 1
    MinimalUIDB.bestiarySeq = seq
    local r = record(-seq, true)
    if not r then return end
    r.n = name
    nameIndex = nil
    return -seq, r
end
-- kind: what sort of instance z is ("party", "raid"...), when it is one. A
-- place first written down plainly and then met as an instance is marked.
local function addZone(r, z, kind)
    if not z then return end
    r.z = r.z or {}
    if r.z[z] == nil then
        if count(r.z) < 6 then r.z[z] = kind or true end
    elseif kind and r.z[z] == true then
        r.z[z] = kind
    end
end
-- Where you are, for the book: inside an instance, the instance's own name
-- (the zone's name is not to be relied on in there: for a moment after you
-- come in it is still the name of the place you came from, and a whole
-- dungeon was once filed under the city at its door), and what kind of
-- instance it is; anywhere else, the zone.
-- WHERE IN ITS ZONE A CREATURE WAS SEEN (0.1.1072; the Arena thread's, on the
-- player's word). The player, of the Arena's zones: "can we split zones up
-- a bit? do we have data enough in the bestiary to have subzones like
-- Jasperlode Mine instead of elwynn forest spanning 14 levels". There was
-- none: a creature had its zones (r.z), and only who you talk to a spot
-- with its subzone (r.at). From here on r.sz = { [subzone] = the zone it
-- lies in }, SUB_MOST at most, written where you stand as one is first
-- seen, never inside an instance (its rooms' names are not places of a
-- zone). Nothing reads it yet. Yours alone (OWN_ONLY): the shared book
-- knows no such key. True when a subzone was added.
-- HOW MANY (0.1.1075; the main thread's, on the player's word): the
-- subzone is where YOU stand as you first see one, so a wolf looked at from
-- inside a town is filed under the town, and with the name alone that one
-- weighed as much as the forty seen in the woods. r.sn = { [subzone] = how
-- many were first seen there }, a list of its own beside r.sz, which is
-- left as it was written. A subzone on file from before the counts has no
-- number: it stands for one. A count going up is no change to be said
-- (nothing is drawn from it), so it answers false as before. Yours alone.
-- MAKING ROOM (0.1.1076; the Arena thread, of the six that never gave way:
-- "a creature that roams or lives in two zones fills its six with whatever
-- was seen first, and a later real home can never enter"). With SUB_MOST on
-- file the LEAST SEEN makes room for a new place, between equals the later
-- by name, and its count goes with it. So a stray leaves at the next new
-- place and where the creature lives stays; a place put out and met again
-- begins at one.
B.SUB_MOST = 6
local function subSeen(r, sub)
    local n = r.sn[sub]
    return type(n) == "number" and n >= 1 and n or 1
end
function B.AddSub(r, z, sub)
    if not (type(r) == "table" and str(z) and str(sub)) or sub == z then return false end
    if type(r.sz) ~= "table" then r.sz = {} end
    if type(r.sn) ~= "table" then r.sn = {} end
    if r.sz[sub] ~= nil then
        r.sn[sub] = subSeen(r, sub) + 1
        return false
    end
    while count(r.sz) >= B.SUB_MOST do
        local out, least
        for k in pairs(r.sz) do
            local n = subSeen(r, k)
            if out == nil or n < least or (n == least and tostring(k) > tostring(out)) then out, least = k, n end
        end
        if out == nil then return false end
        r.sz[out], r.sn[out] = nil, nil
    end
    r.sz[sub] = z
    r.sn[sub] = 1
    return true
end
local function placeNow()
    if IsInInstance then
        local inside, kind = call(IsInInstance)
        if isTrue(inside) then
            kind = str(kind) and kind or "party"
            local name = GetInstanceInfo and call(GetInstanceInfo)
            local zone = zoneNow()
            if MinimalUIDB then
                -- (What the game calls the instance beside what it calls the
                -- zone in there: kept, a dozen at most, to see how they differ.)
                local dg = MinimalUIDB.instdiag
                if type(dg) ~= "table" then dg = {}; MinimalUIDB.instdiag = dg end
                local key = tostring(str(name) and name or "(no name given)") .. " / " .. tostring(zone)
                if dg[key] or count(dg) < 12 then dg[key] = (dg[key] or 0) + 1 end
            end
            return str(name) and name or zone, kind
        end
    end
    return zoneNow(), nil
end
B.placeNow = placeNow
-- (d: level, rank, kind as read off a target; r: a record)
local function addFacts(r, d)
    if d.l then
        if not r.lo or d.l < r.lo then r.lo = d.l end
        if not r.hi or d.l > r.hi then r.hi = d.l end
    end
    if d.lo then
        if not r.lo or d.lo < r.lo then r.lo = d.lo end
        if not r.hi or d.hi > r.hi then r.hi = d.hi end
    end
    if r.cl == nil then r.cl = d.cl end
    if r.t == nil then r.t = d.t end
    if r.f == nil then r.f = d.f end
    if r.ag == nil then r.ag = d.ag end
end
-- One record of a creature folded into another of the same creature (the
-- one known by name into the one with its number).
local function fold(r, s)
    addFacts(r, s)
    for _, key in ipairs({ "mana", "uc", "tame", "sk", "xp", "xl" }) do
        if r[key] == nil then r[key] = s[key] end
    end
    for z, kind in pairs(s.z or {}) do addZone(r, z, kind ~= true and kind or nil) end
    for _, key in ipairs({ "c", "db", "dbt", "dbg", "cc", "qs", "rep", "hp", "hit", "dsp" }) do
        if s[key] then
            r[key] = r[key] or {}
            for k, v in pairs(s[key]) do
                local have = r[key][k]
                if have == nil or have == true or (type(v) == "number" and type(have) == "number" and v > have) then r[key][k] = v end
            end
        end
    end
    if s.hs then
        r.hs, r.he, r.hn = r.hs or {}, r.he or {}, r.hn or {}
        for L, h in pairs(s.hs) do
            r.hs[L] = r.hs[L] or {}
            for v, n in pairs(h) do r.hs[L][v] = (r.hs[L][v] or 0) + n end
            if r.he[L] == nil and s.he then r.he[L], r.hn[L] = s.he[L], s.hn and s.hn[L] or 1 end
        end
    end
    if s.q then
        r.q = r.q or {}
        local has = {}
        for _, line in ipairs(r.q) do has[line.t] = true end
        for _, line in ipairs(s.q) do
            if not has[line.t] and #r.q < 12 then has[line.t] = true; r.q[#r.q + 1] = line end
        end
    end
    -- (Its kills by the experience line are all of them; those counted at
    -- its corpse while it had no name are among them: the greater.)
    if (s.k or 0) > (r.k or 0) then r.k = s.k end
    if (s.lk or 0) > (r.lk or 0) then r.lk = s.lk end
    if s.kd then r.kd = (r.kd or 0) + s.kd end
end
-- (A record known by name that has been folded into a numbered one: where
-- it went, for a window that was showing it.)
local mergedTo = {}
B.mergedTo = mergedTo
local function setName(id, name)
    local r = record(id)
    if not r or r.n then return end
    local all = MinimalUIDB.bestiary
    local sid = id > 0 and idByName(name) or nil
    local s = sid and sid < 0 and all[sid] or nil
    r.n = name; nameIndex = nil
    if s then
        fold(r, s)
        all[sid] = nil
        mergedTo[sid] = id
    end
    changed(s and nil or id)
end
-- The creature you have targeted, by what can be read of it without
-- knowing which it is; and the one you had until a moment ago (the game
-- drops your target as it dies).
local tgt, tgtGone
local function noteTarget()
    if isTrue(call(UnitExists, "target")) then
        tgt = nil
        if isTrue(call(UnitIsPlayer, "target")) or isTrue(call(UnitPlayerControlled, "target")) then return end
        local react = call(UnitReaction, "target", "player")
        if not (plain(react) and react <= 4) then return end
        -- (A level of "??", which the game gives as a number below zero, is
        -- a boss: no level to keep, but its rank is as good as any. These
        -- were passed over whole until 0.1.645, and no boss had a rank.)
        local lvl = call(UnitLevel, "target")
        if not plain(lvl) then return end
        local kind = call(UnitCreatureType, "target")
        if str(kind) and kind == "Critter" then return end
        local cl, fam = call(UnitClassification, "target"), call(UnitCreatureFamily, "target")
        tgt = { l = lvl > 0 and lvl or nil, t = str(kind) and kind or nil, f = str(fam) and fam or nil,
                cl = str(cl) and RANK[cl] and cl or nil, ag = react < 4 and 1 or 0 }
    elseif tgt then
        tgtGone, tgt = tgt, nil
        tgtGone.at = GetTime()
    end
end
-- (The one that just died, if it was your target: asked once for each.)
local function deadTarget()
    if tgt and not tgt.used and isTrue(call(UnitIsDead, "target")) then tgt.used = true return tgt end
    if tgtGone and not tgtGone.used and GetTime() - tgtGone.at < 1.5 then tgtGone.used = true return tgtGone end
end
-- (What stopped a creature being read, inside an instance: counted.)
local function obsWhy(what)
    if not (MinimalUIDB and IsInInstance and isTrue((call(IsInInstance)))) then return end
    local d = MinimalUIDB.obsdiag or {}
    MinimalUIDB.obsdiag = d
    d[what] = (d[what] or 0) + 1
end

-- A creature in front of you: unit is your target, what the mouse is on,
-- or a nameplate. seen[guid]: 1 once its standing facts are written, 2 once
-- its health is too (nothing more to learn from looking at this one).
local seen, nSeen = {}, 0
local noteTip -- (below: what its tooltip says)
local function observe(unit)
    local id, guid = npcID(unit)
    if not id then
        if secret(call(UnitGUID, unit)) then obsWhy("which creature: hidden") end
        return
    end
    if seen[guid] == 2 then return end
    local can = call(UnitCanAttack, "player", unit)
    if not isTrue(can) then
        if secret(can) then obsWhy("whether it can be attacked: hidden") end
        return
    end
    if isTrue(call(UnitPlayerControlled, unit)) then return end
    local kind = call(UnitCreatureType, unit)
    if str(kind) and kind == "Critter" then return end
    local first = not seen[guid]
    if first then
        if nSeen > 600 then wipe(seen); nSeen = 0 end
        nSeen = nSeen + 1
    end
    local new = false
    local r = MinimalUIDB and MinimalUIDB.bestiary and MinimalUIDB.bestiary[id]
    if not r then r = record(id, true); new = true; nameIndex = nil end
    if not r then return end
    -- (0.1.875: one first put in the book by talking to it, and now seen to
    -- be attackable: a creature like any other from here on.)
    if r.np then r.np = nil; new = true end
    local lvl = call(UnitLevel, unit)
    local okLvl = plain(lvl) and lvl > 0
    -- (The level of the one you last had targeted, kept for its death:
    -- the game drops your target as it dies, so the kill, counted from the
    -- experience line, had no level, and its health sample went under
    -- "level not known": one in five did, and all of some creatures'. 0.1.609)
    if okLvl and unit == "target" then
        B.tl = B.tl or {}
        local e = B.tl[id] or {}
        B.tl[id] = e
        e.l, e.t = lvl, GetTime()
    end
    if first then
        local name = call(UnitName, unit)
        if str(name) then
            if r.n then r.n = name else setName(id, name) end
        else
            obsWhy(secret(name) and "read, but its name hidden" or "read, no name")
        end
        if okLvl then
            if not r.lo or lvl < r.lo then r.lo = lvl; new = true end
            if not r.hi or lvl > r.hi then r.hi = lvl; new = true end
        end
        if str(kind) then r.t = kind end
        local fam = call(UnitCreatureFamily, unit)
        if str(fam) then r.f = fam end
        local cl = call(UnitClassification, unit)
        if str(cl) and RANK[cl] then r.cl = cl end
        local react = call(UnitReaction, unit, "player")
        if plain(react) then r.ag = react < 4 and 1 or 0 end
        local pt, pm = call(UnitPowerType, unit), call(UnitPowerMax, unit, 0)
        if plain(pt) and pt == 0 and plain(pm) and pm > 0 and not r.mana then r.mana = true; new = true end
        local _, uc = call(UnitClass, unit)
        if str(uc) then r.uc = uc end
        pcall(noteTip, unit, id, r)
        local z, zk = placeNow()
        if z then
            local had = r.z and r.z[z]
            addZone(r, z, zk)
            if r.z[z] ~= had then new = true end
            if not zk and B.AddSub(r, z, call(GetSubZoneText)) then new = true end
        end
    end
    -- Its full health: only out of a fight will the game say (a hidden
    -- value otherwise), so it is asked again each time it is looked at.
    local hp = call(UnitHealthMax, unit)
    if first and MinimalUIDB then
        local dg = MinimalUIDB.hpdiag or {}
        MinimalUIDB.hpdiag = dg
        local key = (secret(hp) and "hidden" or type(hp)) .. (InCombatLockdown() and ", in a fight" or ", out of a fight")
        dg[key] = (dg[key] or 0) + 1
    end
    if okLvl and plain(hp) and hp > 0 then
        r.hp = r.hp or {}
        if (r.hp[lvl] or 0) < hp then r.hp[lvl] = hp; new = true end
        seen[guid] = 2
    else
        seen[guid] = 1
    end
    if new then changed(id) end
end

-- Its look: the game does not say which body a creature wears, but a
-- model frame shown the unit can be asked what it drew. One unseen frame,
-- pointed at your target; asked a moment later (the model takes a frame
-- or two to arrive).
local lookFrame, lookSeen = nil, {}
local function noteLook()
    local id, guid = npcID("target")
    if not id or lookSeen[guid] then return end
    local r = record(id)
    if not r then return end
    if not lookFrame then
        lookFrame = CreateFrame("PlayerModel", nil, UIParent)
        lookFrame:SetSize(4, 4)
        lookFrame:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 0, 0)
        lookFrame:SetAlpha(0)
        lookFrame:EnableMouse(false)
    end
    local function diag(key)
        if not MinimalUIDB then return end
        local dg = MinimalUIDB.lookdiag or {}
        MinimalUIDB.lookdiag = dg
        dg[key] = (dg[key] or 0) + 1
    end
    if not lookFrame.GetDisplayInfo then diag("no GetDisplayInfo") return end
    if not pcall(lookFrame.SetUnit, lookFrame, "target") then diag("SetUnit refused") return end
    C_Timer.After(0.4, function()
        local _, g2 = npcID("target")
        if g2 ~= guid then return end
        local d = call(lookFrame.GetDisplayInfo, lookFrame)
        pcall(lookFrame.ClearModel, lookFrame)
        diag(secret(d) and "hidden" or (plain(d) and (d > 0 and "got one" or "zero") or type(d)))
        if not (plain(d) and d > 0) then return end
        lookSeen[guid] = true
        r.dsp = r.dsp or {}
        if not r.dsp[d] and count(r.dsp) < 12 then r.dsp[d] = true; changed(id) end
    end)
end

-- What the game's own tooltip says of it: that a hunter can tame it, how
-- its corpse can be gathered, which of your quests it counts for.
local SKIN = {}
SKIN[_G.UNIT_SKINNABLE_LEATHER or "Skinnable"] = "leather"
SKIN[_G.UNIT_SKINNABLE_HERB or "Requires Herbalism"] = "herb"
SKIN[_G.UNIT_SKINNABLE_ROCK or "Requires Mining"] = "rock"
SKIN[_G.UNIT_SKINNABLE_BOLTS or "Requires Engineering"] = "bolts"
function noteTip(unit, id, r)
    local TI = C_TooltipInfo
    if not (TI and TI.GetUnit) then return end
    local data = call(TI.GetUnit, unit)
    local lines = type(data) == "table" and data.lines
    if type(lines) ~= "table" then return end
    local QT = Enum and Enum.TooltipDataLineType and Enum.TooltipDataLineType.QuestTitle
    local new = false
    for i = 2, #lines do
        local ln = lines[i]
        local text = type(ln) == "table" and ln.leftText
        if str(text) then
            if text == (_G.TAMEABLE or "Tameable") then
                if not r.tame then r.tame = true; new = true end
            elseif SKIN[text] then
                if r.sk ~= SKIN[text] then r.sk = SKIN[text]; new = true end
            elseif QT and not secret(ln.type) and ln.type == QT then
                r.qs = r.qs or {}
                if not r.qs[text] and count(r.qs) < 4 then r.qs[text] = true; new = true end
            end
        end
    end
    if new then changed(id) end
end
-- (A corpse: looked at again, for "Skinnable", which only a corpse says.)
local corpseSeen, nCorpse = {}, 0
local function noteCorpse(unit)
    if not isTrue(call(UnitIsDead, unit)) then return end
    local id, guid = npcID(unit)
    local r = id and record(id)
    if not r or corpseSeen[guid] then return end
    if nCorpse > 300 then wipe(corpseSeen); nCorpse = 0 end
    corpseSeen[guid] = true; nCorpse = nCorpse + 1
    noteTip(unit, id, r)
end

local function noteCast(unit, spellID, done)
    if done and MinimalUIDB then
        local dg = MinimalUIDB.castdiag or {}
        MinimalUIDB.castdiag = dg
        local key = secret(unit) and "hidden unit" or (type(unit) ~= "string" and "no unit")
            or (unit == "player" and "you") or (unit:find("^nameplate") and "a nameplate") or unit:gsub("%d+", "")
        dg["from " .. key] = (dg["from " .. key] or 0) + 1
    end
    if secret(unit) then return end
    if unit ~= "target" and not (type(unit) == "string" and unit:find("^nameplate")) then return end
    if done and MinimalUIDB then
        -- (how a cast with no bar arrives on this client: counted, to be read later)
        local dg = MinimalUIDB.castdiag or {}
        MinimalUIDB.castdiag = dg
        local key = secret(spellID) and "hidden id" or (plain(spellID) and "id" or "no id")
        dg[key] = (dg[key] or 0) + 1
        if not plain(spellID) then return end -- (no bar to ask the name of)
    end
    local id = npcID(unit)
    if not id then return end
    local name
    if plain(spellID) and C_Spell and C_Spell.GetSpellName then name = call(C_Spell.GetSpellName, spellID) end
    if not str(name) then
        name = call(UnitCastingInfo, unit)
        if not str(name) then name = call(UnitChannelInfo, unit) end
    end
    if not str(name) then return end
    local r = record(id, true)
    r.c = r.c or {}
    local have = r.c[name]
    if have == nil and count(r.c) >= 16 then return end
    if have == nil or (have == true and plain(spellID)) then
        r.c[name] = plain(spellID) and spellID or true
        changed(id)
    end
end

local seenDead, seenLoot, nDead, nLoot = {}, {}, 0, 0
local fightKills = {} -- (what died to you in the fight going on)
-- A kill. Three signs, and a death is counted by whichever comes first
-- (0.1.584; with two of them, three corpses were looted of a creature
-- that had one kill to its name):
--   seen dead: your target or a nameplate's creature, dead and not someone
--     else's, asked when its health changes and when the fight ends;
--   looted: a corpse you open was a kill of yours, whether or not it was
--     seen to die (these two know which creature it was: counted once);
--   the game's line "<name> dies, you gain N experience": yours by
--     definition, but it gives a name and no more, so it is paired with
--     the other two by name: a death counted from this line lets the next
--     sighting or looting of that name pass (within five minutes), and one
--     already sighted lets this line pass (within ten seconds).
local owedByXP, owedBySight = {}, {}
local function owe(t, name)
    local q = t[name]
    if not q then q = {}; t[name] = q end
    q[#q + 1] = GetTime()
end
local function take(t, name, within)
    local q = name and t[name]
    if not q then return false end
    local now = GetTime()
    while q[1] and now - q[1] > within do table.remove(q, 1) end
    if q[1] then table.remove(q, 1) return true end
    return false
end
local function diag(key, what)
    if not MinimalUIDB then return end
    local dg = MinimalUIDB[key]
    if type(dg) ~= "table" then dg = {}; MinimalUIDB[key] = dg end
    dg[what] = (dg[what] or 0) + 1
end
-- The name of a creature known only by its number (a looted corpse in a
-- dungeon): the game's tooltip for it, asked by that number. The first
-- asking can come back empty (the game fetches it), so it is asked again.
local function askName(id, guid)
    local r = record(id)
    if not r then return end
    if r.n then return r.n end
    local TI = C_TooltipInfo
    if not (TI and TI.GetHyperlink) then diag("namediag", "no way to ask") return end
    local data = call(TI.GetHyperlink, "unit:" .. (guid or ("Creature-0-0-0-0-" .. id .. "-0000000000")))
    local ln = type(data) == "table" and type(data.lines) == "table" and data.lines[1]
    local text = type(ln) == "table" and ln.leftText or nil
    if secret(text) then diag("namediag", "name hidden") return end
    if not str(text) or text == (_G.UNKNOWN or "Unknown") or text:find("^Retrieving") then
        diag("namediag", "no answer")
        return
    end
    diag("namediag", "named")
    -- (What the tooltip says below the name, for the first few: a creature
    -- named this way has no kind and often no level, and if the game puts
    -- "Level 16 Undead (Elite)" there, that is where to get them.)
    if MinimalUIDB then
        local td = MinimalUIDB.bestiaryTip
        if type(td) ~= "table" then td = {}; MinimalUIDB.bestiaryTip = td end
        if #td < 8 then
            local more = {}
            for i = 2, math.min(#data.lines, 5) do
                local l = data.lines[i]
                local t = type(l) == "table" and l.leftText
                more[#more + 1] = str(t) and t or (secret(t) and "(hidden)" or "(nothing)")
            end
            td[#td + 1] = text .. ": " .. (#more > 0 and table.concat(more, " | ") or "no more lines")
        end
    end
    setName(id, text)
    -- (Where it was looted. Asked later, at login, you are somewhere else:
    -- 0.1.622 filed a whole dungeon under the zone outside its door.)
    if guid then addZone(r, placeNow()) end
    return text
end
local function nameTheNameless()
    local n = 0
    for id, r in pairs(MinimalUIDB and MinimalUIDB.bestiary or {}) do
        if not r.n and n < 60 then
            n = n + 1
            askName(id)
        end
    end
    return n
end
-- Reputation for a kill: the game's line "Reputation with X increased by
-- N" names no creature. It goes to the kill it arrives with (two seconds
-- either side).
local lastKill, repWait = nil, {}
local function attachRep(id, faction, n)
    local r = record(id)
    if not r then return end
    r.rep = r.rep or {}
    if r.rep[faction] == nil and count(r.rep) >= 3 then return end
    if r.rep[faction] ~= n then r.rep[faction] = n; changed(id) end
end
local function noteRep(text)
    if not str(text) then return end
    local faction, n = text:match("eputation with (.-) increased by (%d+)")
    if faction then n = tonumber(n)
    else
        faction, n = text:match("eputation with (.-) decreased by (%d+)")
        n = faction and -tonumber(n) or nil
    end
    if not (faction and n) then return end
    local now = GetTime()
    if lastKill and now - lastKill.t < 2 then attachRep(lastKill.id, faction, n)
    elseif #repWait < 6 then repWait[#repWait + 1] = { f = faction, n = n, t = now } end
end
-- looted: counted as its corpse was opened.
-- (lk is what an item's rate is out of: kills whose corpse you could have
-- opened. On your own that is every kill, and one you walked away from
-- counts as nothing found. In a group most corpses are someone else's to
-- open: fifty-eight kills of a creature with eleven corpses opened put every
-- drop at a fifth of its true rate. There only the corpses opened count,
-- since 0.1.645.)
local function addKill(id, lvl, inFight, looted)
    local r = record(id, true)
    r.k = (r.k or 0) + 1
    if looted or not (IsInGroup and isTrue((call(IsInGroup)))) then r.lk = (r.lk or 0) + 1 end
    local now = GetTime()
    lastKill = { id = id, t = now }
    for _, w in ipairs(repWait) do
        if now - w.t < 2 then attachRep(id, w.f, w.n) end
    end
    wipe(repWait)
    if inFight then fightKills[#fightKills + 1] = { id = id, lvl = lvl } end
    changed(id)
    for _, fn in ipairs(B.killHeard) do pcall(fn, id, lvl) end
end
-- A body that is no kill of yours (0.1.1271; kept on B: the file is near its
-- limit of names). Reported by the Curios thread: a corpse skinned that was
-- never fought was counted as a kill ("counted when looted") and gave
-- Curios a throw for a card. Two roads, both read:
--   the loot window. The game says of a window only "auto loot" and "from
--     an item" (LOOT_OPENED), and IsFishingLoot; nothing says skinning or
--     gathering (LootFrame.lua, LootDocumentation.lua). So a window is told
--     by what came just before it: a cast of YOURS with a bar (its START,
--     then its SUCCEEDED) that ended within WITHIN seconds. No spell is
--     named: which spells skin and gather on this game is not known. Such
--     a window never counts a kill; on a corpse that IS a kill of yours
--     (seen to die, or opened as a corpse before) what it holds is kept as
--     before; on any other corpse nothing is kept. A window on a creature
--     that is ALIVE (your target or under the mouse: picked pockets) keeps
--     nothing either;
--   the sight of a corpse (noteDeath). Counted only for a creature seen
--     ALIVE before (as your target or by its nameplate): a corpse found
--     lying, your target as a fight ends, was no kill of yours.
-- MinimalUIDB.lootcame: the last twelve windows on a body not known as a
-- kill, each with the last cast of yours before it. READ IT FIRST.
local LH = { WITHIN = 1.0, alive = {}, old = {}, nAlive = 0, judged = {}, lying = {} }
B.LootHow = LH
function LH.Alive(unit)
    if isTrue(call(UnitIsDead, unit)) then return end
    local id, guid = npcID(unit)
    if not id or LH.alive[guid] then return end
    if LH.nAlive >= 600 then LH.old, LH.alive, LH.nAlive = LH.alive, {}, 0 end
    LH.alive[guid] = true; LH.nAlive = LH.nAlive + 1
end
function LH.WasAlive(guid) return (LH.alive[guid] or LH.old[guid]) and true or false end
-- (the three cast events of every unit come here: yours alone are kept)
function LH.Cast(e, unit, castGUID, spellID)
    if secret(unit) or unit ~= "player" then return end
    local now = GetTime()
    if e == "UNIT_SPELLCAST_START" then
        LH.barAt = now
        LH.barGUID = str(castGUID) and castGUID or nil
        LH.barSpell = plain(spellID) and spellID or nil
    elseif e == "UNIT_SPELLCAST_SUCCEEDED" then
        local bar = false
        if LH.barAt and now - LH.barAt < 15 then
            bar = (LH.barGUID ~= nil and str(castGUID) and castGUID == LH.barGUID)
                or (LH.barSpell ~= nil and plain(spellID) and spellID == LH.barSpell) or false
        end
        LH.barAt, LH.barGUID, LH.barSpell = nil, nil, nil
        LH.lastAt, LH.lastBar, LH.lastSpell = now, bar, plain(spellID) and spellID or nil
    end
end
-- (a loot window opens: asked once, before its slots are read)
function LH.Open()
    wipe(LH.judged)
    LH.gathered = (LH.lastAt ~= nil and LH.lastBar == true and GetTime() - LH.lastAt <= LH.WITHIN) or false
end
function LH.Living(guid)
    for i = 1, 2 do
        local u = i == 1 and "target" or "mouseover"
        local g = call(UnitGUID, u)
        if str(g) and g == guid then
            local d = call(UnitIsDead, u)
            if not secret(d) and d == false then return true end
        end
    end
    return false
end
function LH.Line(id, said)
    if not MinimalUIDB then return end
    local r = record(id)
    local cast = "none this session"
    if LH.lastAt then
        local name = LH.lastSpell and C_Spell and C_Spell.GetSpellName and call(C_Spell.GetSpellName, LH.lastSpell)
        cast = string.format("%s, %s, %.2f s before", str(name) and name or (LH.lastSpell and ("spell " .. LH.lastSpell) or "a hidden spell"),
            LH.lastBar and "with a bar" or "no bar", GetTime() - LH.lastAt)
    end
    if LH.barAt then cast = cast .. "; a cast with a bar was still going" end
    local log = MinimalUIDB.lootcame
    if type(log) ~= "table" then log = {}; MinimalUIDB.lootcame = log end
    log[#log + 1] = string.format("%s: %s; your last cast: %s", (r and str(r.n) and r.n) or ("creature " .. id), said, cast)
    while #log > 12 do table.remove(log, 1) end
end
-- Does what this window holds of that body go into the book?
function LH.Counts(id, guid, known)
    local j = LH.judged[guid]
    if j ~= nil then return j end
    local said
    if LH.Living(guid) then j, said = false, "a window on a living creature: nothing kept"
    elseif LH.gathered then
        j = known and true or false
        said = j and "a window by a cast of yours, on a kill of yours: what it holds kept, no kill counted"
            or "a window by a cast of yours, on a corpse that was no kill of yours: nothing kept"
    else j, said = true, "a corpse opened" end
    LH.judged[guid] = j
    if said ~= "a corpse opened" then diag("killdiag", said) end
    if not known then LH.Line(id, said) end
    return j
end
local function markDead(guid)
    if nDead > 600 then wipe(seenDead); nDead = 0 end
    seenDead[guid] = true; nDead = nDead + 1
end
local function noteDeath(unit)
    unit = unit or "target"
    if not isTrue(call(UnitIsDead, unit)) then return end
    local id, guid = npcID(unit)
    if not id or seenDead[guid] then return end
    if isTrue(call(UnitIsTapDenied, unit)) then return end
    if not LH.WasAlive(guid) then
        -- (0.1.1271: a corpse found lying. Not marked: opened as a corpse it
        -- still counts, by the loot window.)
        if not LH.lying[guid] then LH.lying[guid] = true; diag("killdiag", "seen dead, never seen alive: not counted") end
        return
    end
    markDead(guid)
    local r = record(id)
    local name = r and r.n
    if take(owedByXP, name, 300) then diag("killdiag", "seen dead, already had the experience line") return end
    if name then owe(owedBySight, name) end
    local lvl = call(UnitLevel, unit)
    diag("killdiag", "counted when seen dead")
    addKill(id, plain(lvl) and lvl > 0 and lvl or nil, true)
end
-- (from the loot window: creditLoot, below)
local function lootKill(id, guid)
    if seenDead[guid] then return end
    markDead(guid)
    local r = record(id)
    local name = (r and r.n) or askName(id, guid)
    if take(owedByXP, name, 300) then return end
    diag("killdiag", "counted when looted")
    addKill(id, nil, false, true)
end
local function noteXP(text)
    if secret(text) then diag("killdiag", "experience line hidden") return end
    if not str(text) then return end
    local name = text:match("^(.-) dies, you gain")
    if not name then diag("killdiag", "experience line, other wording") return end
    local id = idByName(name)
    local gained = tonumber(text:match("you gain (%d+) experience"))
    local mine = call(UnitLevel, "player")
    if not id then
        -- (No such creature in the book: it goes in by its name alone, and
        -- is counted like any other from here on. See "In a dungeon".)
        diag("killdiag", "experience line, creature not in the book")
        id = nameOnly(name)
        if not id then
            owe(owedByXP, name)
            return
        end
    end
    local rx = record(id)
    if rx and gained and gained > 0 then
        rx.xp, rx.xl = gained, plain(mine) and mine or nil
    end
    if take(owedBySight, name, 10) then return end
    owe(owedByXP, name)
    local lvl
    if npcID("target") == id then
        lvl = call(UnitLevel, "target")
        lvl = plain(lvl) and lvl > 0 and lvl or nil
    end
    local r = record(id)
    if not lvl and r and r.lo and r.lo == r.hi then lvl = r.lo end
    local e = not lvl and B.tl and B.tl[id]
    if e and GetTime() - e.t < 120 then lvl = e.l end
    if r and not r.uc then
        -- (One never read as a creature: known by its name, or named from
        -- its corpse, in a dungeon. Where it died is kept each time; its
        -- level and rank when the one that died was your target.)
        addZone(r, placeNow())
        local d = deadTarget()
        if d then
            addFacts(r, d)
            lvl = d.l or lvl
        end
    end
    diag("killdiag", "counted from the experience line")
    addKill(id, lvl, true)
end

-- Stuns, fears and the like (0.1.588). When you lose control of your
-- character the game says so, with what did it and what kind it is (this
-- is what its own "Stunned" banner is drawn from). It does not say who:
-- it is put down to your target if that is a creature you are fighting,
-- else kept until the fight ends and given to what you killed, if that
-- was one thing.
local CONTROL = { STUN = "Stuns", STUN_MECHANIC = "Stuns", FEAR = "Fears", FEAR_MECHANIC = "Fears", ROOT = "Roots",
                  SILENCE = "Silences", DISARM = "Disarms", CONFUSE = "Confuses", CHARM = "Charms", POSSESS = "Takes you over",
                  PACIFY = "Pacifies", PACIFYSILENCE = "Pacifies", SCHOOL_INTERRUPT = "Interrupts your casting",
                  DISORIENT = "Disorients", INCAPACITATE = "Incapacitates", SAP = "Incapacitates", CYCLONE = "Lifts you out of the fight",
                  BANISH = "Banishes", SNARE = "Slows", DAZE = "Dazes", SLEEP = "Puts you to sleep", HORROR = "Fears", POLYMORPH = "Polymorphs" }
function B.ControlWord(kind) return CONTROL[kind] or kind end
local controlWait = {}
local function creditControl(id, name, kind, sid)
    local r = id and record(id)
    if not r then return end
    r.cc = r.cc or {}
    -- (a kind learned later replaces "unknown"; a name learned later replaces "?")
    if name ~= "?" and r.cc["?"] then r.cc["?"] = nil end
    if (r.cc[name] == nil and count(r.cc) < 8) or (r.cc[name] == "UNKNOWN" and kind ~= "UNKNOWN") then
        if not (name == "?" and next(r.cc)) then r.cc[name] = kind; changed(id) end
    end
    r.c = r.c or {}
    if plain(sid) and (r.c[name] == nil or r.c[name] == true) then r.c[name] = sid end
end
local function noteControl(after)
    local L = C_LossOfControl
    local get = L and (L.GetActiveLossOfControlData or L.GetEventInfo)
    local n = L and L.GetActiveLossOfControlDataCount and call(L.GetActiveLossOfControlDataCount) or 1
    if not get then diag("ccdiag", "no way to ask") return end
    if not plain(n) then diag("ccdiag", "count hidden") return end
    for i = 1, math.min(n, 4) do
        local d = call(get, i)
        if type(d) ~= "table" then
            if not after then diag("ccdiag", "nothing given") end -- (none left on you at a fight's end is the usual thing)
        else
            local kind, sid = d.locType, d.spellID
            -- (0.1.599) In a fight the game hides what kind it was (a kodo's
            -- knock-down came through as "kind hidden", twice). That it
            -- happened at all is still worth an icon: kept as UNKNOWN, with
            -- the spell's name if that much is given. Which of the notice's
            -- fields can be read is counted, to see what else there is.
            if not str(kind) and after then
                -- (asked again as the fight ended and still not told: it is
                -- on file as UNKNOWN from the fight already)
                diag("ccdiag", "after the fight: " .. (secret(kind) and "kind still hidden" or "no kind"))
                kind = nil
            elseif not str(kind) then
                diag("ccdiag", secret(kind) and "kind hidden" or "no kind")
                for _, f in ipairs({ "spellID", "displayText", "iconTexture", "duration", "lockoutSchool", "priority" }) do
                    local v = d[f]
                    diag("ccdiag", f .. (secret(v) and " hidden" or (v == nil and " absent" or " readable")))
                end
                kind = "UNKNOWN"
            end
            if kind then
                local name = plain(sid) and C_Spell and C_Spell.GetSpellName and call(C_Spell.GetSpellName, sid)
                if not str(name) then name = str(d.displayText) and d.displayText or (kind == "UNKNOWN" and "?" or kind) end
                if not plain(sid) then sid = nil end
                diag("ccdiag", (after and "after the fight: got " or "got ") .. kind)
                local id = npcID("target")
                if id and isTrue(call(UnitCanAttack, "player", "target")) then
                    creditControl(id, name, kind, sid)
                elseif #controlWait < 8 then
                    controlWait[#controlWait + 1] = { name = name, kind = kind, sid = sid }
                end
            end
        end
    end
end

-- Health, worked out. The game hides a creature's health from addons, but
-- its own damage meter can be read once a fight is over, and it keeps the
-- fight just ended apart ("session 1").
-- 0.1.577 took how much your damage total went up by in a fight with one
-- kill. That was far off (764 for a creature of 427): anything else you
-- hit in the fight was in the sum, and kills were being missed, so a
-- fight with two looked like a fight with one.
-- 0.1.585: the meter's "enemy damage taken", where this client has it: one
-- line per enemy with what that one took and whether it died, which for
-- one that died from full is its health. Failing that, your and your
-- pet's damage in a fight with one kill, as before. Less the last blow's
-- excess when only one died (the meter keeps it apart). Every sample is
-- kept by its value (hs), and what is shown is the value seen most often,
-- the lower of two seen as often: an already hurt creature or a second
-- enemy gives an odd number once, the true figure comes up again and again.
-- The same reading says what hit you: the meter's "damage taken" lists
-- each attack with the creature that made it, which is how attacks with
-- no cast bar (and plain melee) get into the book without a death recap.
local function meterLog(line)
    if not MinimalUIDB then return end
    -- (Its own name, 0.1.589: "meterdiag" is a line of text the nameplates
    -- keep, and writing a log into that failed, which stopped the whole
    -- reading: five kills of a creature and no health to show for it.)
    local dg = MinimalUIDB.bestiaryMeter
    if type(dg) ~= "table" then dg = {}; MinimalUIDB.bestiaryMeter = dg end
    dg.log = dg.log or {}
    if #dg.log < 40 then dg.log[#dg.log + 1] = line end
end
-- Which of the samples to believe (0.1.590). What can be read is the
-- damage you did in a fight with one kill, and on this client the last
-- blow's excess is not told apart, nor is there a per-enemy view: so a
-- sample is the creature's health plus whatever the last blow did beyond
-- it, plus anything else you hit. Never less than its health, unless it
-- was already hurt. So the least sample is the nearest (a level 15 with
-- 346 had been put at 330-428: the 428 was a fight with a stray hit in
-- it). The least is passed over only when it stands well apart from the
-- next (under four fifths of it, with three samples or more): that one
-- was already hurt. hn is how many samples there are.
local function settle(r, L)
    local h = r.hs and r.hs[L]
    if not h then return end
    local vals, n = {}, 0
    for v, c in pairs(h) do vals[#vals + 1] = v; n = n + c end
    if #vals == 0 then return end
    table.sort(vals)
    local best = vals[1]
    if n >= 3 and vals[2] and vals[1] < vals[2] * 0.8 and h[vals[1]] == 1 then best = vals[2] end
    r.he, r.hn = r.he or {}, r.hn or {}
    r.he[L], r.hn[L] = best, n
end
local function healthSample(id, lvl, value)
    local r = record(id)
    local L = lvl or 0 -- (0: which level it was is not known)
    if not r or value <= 0 or (r.hp and r.hp[L]) then return end
    r.hs = r.hs or {}
    local h = r.hs[L] or {}
    r.hs[L] = h
    h[value] = (h[value] or 0) + 1
    if count(h) > 10 then -- (the rarest goes, the largest of those)
        local drop
        for v, n in pairs(h) do
            if v ~= value and (not drop or n < h[drop] or (n == h[drop] and v > drop)) then drop = v end
        end
        if drop then h[drop] = nil end
    end
    settle(r, L)
    changed(id)
end
local fightBegan -- (GetTime() as the fight going on began: DB.Whose, 0.1.888)
local function fightStart()
    wipe(fightKills)
    fightBegan = GetTime()
end
-- ── Asked by view and by creature number (0.1.706) ────────────────────────
-- The game's own code names the meter's views (Enum.DamageMeterType: "enemy
-- damage taken" is 10, "damage taken" 7) and gives each enemy in a fight by
-- its creature number (sourceCreatureID), with no GUID. readMeter below
-- looked for an enemy view by a GUID on its first line, which a creature's
-- line doesn't have: in forty fights it never found one, and health was
-- only ever your own damage in a fight with one kill.
-- So, first: the enemy view asked for by its number. One line per enemy with
-- everything it took, from everybody: its health if it died from full, in a
-- group as much as alone, however many other things were fought.
-- This stands BESIDE readMeter: where it learns nothing the old reading runs
-- as before, and "/men bestiary meter old" puts it aside. What the game said
-- is counted and kept in MinimalUIDB.metercheck.
-- And a boss fight's end (ENCOUNTER_END) lists the creatures that were its
-- bosses, by number and name: lastEnc, and MinimalUIDB.bossNames / bossIDs.
local lastEnc
local function meterCheck(what, line)
    if not MinimalUIDB then return end
    local t = MinimalUIDB.metercheck
    if type(t) ~= "table" then t = {}; MinimalUIDB.metercheck = t end
    t.n, t.log = type(t.n) == "table" and t.n or {}, type(t.log) == "table" and t.log or {}
    if what then t.n[what] = (t.n[what] or 0) + 1 end
    if line then
        if #t.log >= 60 then table.remove(t.log, 1) end
        t.log[#t.log + 1] = date("%H:%M:%S") .. " " .. line
    end
end
-- (The record a line of the meter is about: by its number, else by its name.)
local function recOfSource(cid, name)
    if cid and record(cid) then return cid end
    return name and idByName(name) or nil
end
-- Returns "hidden" while the figures can not be read yet (ask again);
-- else whether a health was learned (nil: there is no such view).
local function readEnemies(kills)
    local DM, TY = C_DamageMeter, Enum and Enum.DamageMeterType
    local view = type(TY) == "table" and TY.EnemyDamageTaken
    if not (plain(view) and DM.GetCombatSessionFromType) then meterCheck("no enemy view by number here: the old way") return nil end
    local ses = call(DM.GetCombatSessionFromType, 1, view)
    local list = type(ses) == "table" and type(ses.combatSources) == "table" and ses.combatSources or nil
    if not list then meterCheck("enemy view: nothing given") return nil end
    if #list == 0 then meterCheck("enemy view: empty") return nil end
    -- (first, who each line is about, and how many lines each creature has)
    local rows, nLine = {}, {}
    for _, src in ipairs(list) do
        if type(src) == "table" then
            if secret(src.totalAmount) then return "hidden" end
            local cid = plain(src.sourceCreatureID) and src.sourceCreatureID > 0 and src.sourceCreatureID or npcOf(src.sourceGUID)
            local name = str(src.name) and src.name or nil
            -- (0.1.715, stage 2) A creature that is in the book by its name
            -- alone (killed in a dungeon, where nothing else says which it
            -- is) or by its number alone (looted, not yet named): the meter
            -- gives both on one line, so the two are made one here and now,
            -- without waiting for a corpse to be looted and for the way out
            -- of the dungeon. Two creatures of one name: the first met keeps it.
            if cid and name then
                local byName, numbered = idByName(name), record(cid)
                if (byName and byName < 0) or (numbered and not numbered.n) then
                    numbered = numbered or record(cid, true)
                    if numbered and not numbered.n then
                        setName(cid, name)
                        meterCheck("known by name or number alone: made one by the meter", "the meter says " .. name .. " is #" .. cid
                            .. (byName and byName < 0 and ": what was kept under its name is now under its number" or ": the numbered record has its name"))
                    end
                end
            end
            local rid = recOfSource(cid, name)
            rows[#rows + 1] = { src = src, cid = cid, name = name, rid = rid }
            if rid then nLine[rid] = (nLine[rid] or 0) + 1 end
        end
    end
    local nKill, lvlOf = {}, {}
    for _, k in ipairs(kills) do
        local id = mergedTo[k.id] or k.id
        nKill[id] = (nKill[id] or 0) + 1
        lvlOf[id] = k.lvl or lvlOf[id]
    end
    local learned = false
    for _, row in ipairs(rows) do
        local src, rid = row.src, row.rid
        local total = plain(src.totalAmount) and src.totalAmount or 0
        local died = plain(src.deathTimeSeconds) and src.deathTimeSeconds > 0
        -- the last blow's excess, where the game tells it apart
        local over = 0
        if DM.GetCombatSessionSourceFromType and (row.cid or str(src.sourceGUID)) then
            local one = call(DM.GetCombatSessionSourceFromType, 1, view, str(src.sourceGUID) and src.sourceGUID or nil, row.cid)
            for _, sp in ipairs(type(one) == "table" and type(one.combatSpells) == "table" and one.combatSpells or {}) do
                if plain(sp.overkillAmount) then over = over + sp.overkillAmount end
            end
        end
        local boss
        for _, u in ipairs(lastEnc and GetTime() - lastEnc.t < 30 and lastEnc.units or {}) do
            if (row.cid and u.id == row.cid) or (row.name and u.name == row.name) then boss = u end
        end
        local said
        if total <= 0 then said = "took nothing"
        elseif not rid then said = "not a creature in the book"
        elseif not nKill[rid] then
            said = died and "died, but no kill of it was noted" or "lived"
            -- (A boss you did not kill: what it took and what it had left
            -- would give its health. Written down only, for now.)
            if boss and boss.left and boss.left > 0 and boss.left < 100 then
                said = said .. "; with " .. boss.left .. "% left that makes about " .. math.floor(total / (1 - boss.left / 100) + 0.5)
            end
        elseif nLine[rid] ~= nKill[rid] then
            said = nKill[rid] .. " died and the meter has " .. nLine[rid] .. " line(s) for them: can't be told apart"
        elseif not died and nLine[rid] > 1 then
            said = "one of several, and this one lived"
        else
            local v = math.floor(total - (over < total and over or 0) + 0.5)
            healthSample(rid, lvlOf[rid], v)
            learned = true
            said = "HEALTH " .. v .. " (level " .. tostring(lvlOf[rid] or "?") .. ")" .. (died and "" or " [the meter did not mark it dead]")
            meterCheck(boss and "a boss's health from the enemy view" or "health from the enemy view")
        end
        meterCheck(nil, "enemy: " .. tostring(row.name or "(name hidden)") .. " #" .. tostring(row.cid or "?") .. " took " .. total
            .. " excess " .. over .. " rank " .. tostring(str(src.classification) and src.classification or "?") .. (boss and " BOSS" or "") .. ": " .. said)
    end
    if not learned then meterCheck("enemy view read, no health learned") end
    return learned
end
-- What hit you: each attack in a "damage taken" line, with the creature
-- that made it (by name). Returns whether any was named.
local function creditHits(taken, tag)
    -- (0.1.717) It named nothing in 69 fights: the attacker was looked for
    -- in "creatureName", which the game's own meter uses for a PET's name.
    -- For "damage taken" its code reads the attacker from the details that
    -- come with each attack (combatSpellDetails.unitName, with whether it
    -- is a creature). That first; a player's attacks are left out.
    local got, seenAny = false, false
    for _, sp in ipairs(type(taken) == "table" and type(taken.combatSpells) == "table" and taken.combatSpells or {}) do
        local sid = sp.spellID
        local det = type(sp.combatSpellDetails) == "table" and sp.combatSpellDetails or nil
        local who
        if det and str(det.unitName) then
            local player = det.isMob == false and str(det.unitClassFilename) and det.isPet ~= true
            if not player then who = det.unitName end
        end
        who = who or (str(sp.creatureName) and sp.creatureName) or nil
        if not who and not seenAny then
            seenAny = true
            meterCheck(nil, tag .. ": an attack on you with nobody named (spell " .. tostring(plain(sid) and sid or "?") .. "; details "
                .. (det and ("unitName " .. (secret(det.unitName) and "hidden" or ("'" .. tostring(det.unitName) .. "'")) .. " creature " .. tostring(det.isMob)) or "none") .. ")")
        end
        if who then
            got = true
            meterLog(tag .. ": hit by " .. who .. " spell " .. tostring(plain(sid) and sid or "?") .. " total "
                .. tostring(plain(sp.totalAmount) and sp.totalAmount or "?"))
            local id = idByName(who)
            local r = id and record(id)
            if r and plain(sid) then
                local name = sid == 6603 and "Melee" or (C_Spell and C_Spell.GetSpellName and call(C_Spell.GetSpellName, sid))
                if str(name) then
                    r.c = r.c or {}
                    if (r.c[name] == nil and count(r.c) < 16) or r.c[name] == true then
                        r.c[name] = sid
                        changed(id)
                    end
                end
            end
        end
    end
    return got
end
local function noteEncounter(id, name, success, units)
    local out, list = {}, {}
    for _, u in ipairs(type(units) == "table" and units or {}) do
        if type(u) == "table" then
            local cid = plain(u.creatureID) and u.creatureID or nil
            local nm = str(u.creatureName) and u.creatureName or nil
            local left = plain(u.remainingHealthPercent) and u.remainingHealthPercent or nil
            list[#list + 1] = { id = cid, name = nm, left = left }
            out[#out + 1] = tostring(nm or "(name hidden)") .. " #" .. tostring(cid or "?") .. " " .. tostring(left or "?") .. "% left"
            if MinimalUIDB then
                if cid then
                    MinimalUIDB.bossIDs = type(MinimalUIDB.bossIDs) == "table" and MinimalUIDB.bossIDs or {}
                    MinimalUIDB.bossIDs[cid] = true
                end
                -- (the bosses of a fight are not always called what the fight is)
                if nm then
                    MinimalUIDB.bossNames = type(MinimalUIDB.bossNames) == "table" and MinimalUIDB.bossNames or {}
                    if not MinimalUIDB.bossNames[nm] then
                        MinimalUIDB.bossNames[nm] = true
                        local rid = recOfSource(cid, nm)
                        if rid then changed(rid) end
                    end
                end
            end
        end
    end
    lastEnc = { t = GetTime(), units = list, won = plain(success) and success == 1 }
    meterCheck("a boss fight's end heard", "boss fight ended: " .. tostring(str(name) and name or "?") .. " (" .. tostring(plain(id) and id or "?") .. "), "
        .. (lastEnc.won and "won" or "not won") .. ", " .. #list .. " boss(es): " .. table.concat(out, "; "))
end

-- (0.1.587) Five kills and nothing learned: the meter was asked 0.6 s
-- after the fight, when its figures are still hidden (they were plain
-- when a probe asked 4 s after), and this client has no list of the
-- meter's views by name (Enum.DamageMeterType), so the two views wanted
-- were never asked for at all. Now: asked again, later, until the figures
-- can be read (readMeter says false while they can't); and the views are
-- found by what is in them. One that lists creatures is taken for "what
-- each enemy took" only if what it says they took, all together, is close
-- to what you and your pet did, in a fight you fought alone.
local function readMeter(kills)
    local DM = C_DamageMeter
    if not (DM and DM.GetCombatSessionSourceFromType) then return true end
    local me = call(UnitGUID, "player")
    if not str(me) then return true end
    local mine = call(DM.GetCombatSessionSourceFromType, 1, 0, me)
    if type(mine) == "table" and secret(mine.totalAmount) then return false end
    local nKilled, levelOf, killed = #kills, {}, {}
    for _, k in ipairs(kills) do
        levelOf[k.id] = k.lvl or levelOf[k.id]
        killed[k.id] = true
    end
    -- what you and your pet did in the fight, and the excess of the last blows
    local done, over = 0, 0
    for _, g in ipairs({ me, call(UnitGUID, "pet") }) do
        local src = str(g) and call(DM.GetCombatSessionSourceFromType, 1, 0, g)
        if type(src) == "table" then
            if plain(src.totalAmount) then done = done + src.totalAmount end
            for _, sp in ipairs(type(src.combatSpells) == "table" and src.combatSpells or {}) do
                if plain(sp.overkillAmount) then over = over + sp.overkillAmount end
            end
        end
    end
    local alone = not (IsInGroup and isTrue(call(IsInGroup)))
    meterLog("fight read: you did " .. done .. ", excess " .. over .. ", kills noted " .. nKilled)
    -- (0.1.706) The enemy view by its number first; what follows only if
    -- that learned nothing, or has been put aside.
    local sampled, byView = false, false
    if not (MinimalUIDB and MinimalUIDB.bestMeterOld) then
        local okV, res = pcall(readEnemies, kills)
        if not okV then meterCheck("enemy view: error", "error: " .. tostring(res))
        elseif res == "hidden" then return false
        elseif res == true then sampled, byView = true, true end
        if okV and res == true and alone and nKilled == 1 and done > over then
            meterCheck(nil, "(the old way would have said " .. math.floor(done - over + 0.5) .. ")")
        end
    end
    if not sampled and DM.GetCombatSessionFromType and nKilled > 0 and done > 0 then
        for n = 1, 15 do
            local ses = call(DM.GetCombatSessionFromType, 1, n)
            local list = type(ses) == "table" and type(ses.combatSources) == "table" and ses.combatSources or nil
            if list and list[1] and npcOf(list[1].sourceGUID) then
                local sum = 0
                for _, src in ipairs(list) do
                    if plain(src.totalAmount) then sum = sum + src.totalAmount end
                    meterLog("view " .. n .. ": " .. tostring(str(src.name) and src.name or "?") .. " " .. tostring(plain(src.totalAmount) and src.totalAmount or "?")
                        .. " death " .. tostring(plain(src.deathTimeSeconds) and src.deathTimeSeconds or "?"))
                end
                if not sampled and alone and sum >= done * 0.9 and sum <= done * 1.05 + 1 then
                    for _, src in ipairs(list) do
                        local id = npcOf(src.sourceGUID)
                        local total = src.totalAmount
                        if id and killed[id] and plain(total) and total > 0 then
                            local v = total
                            if nKilled == 1 and over < v then v = v - over end
                            healthSample(id, levelOf[id], math.floor(v + 0.5))
                            sampled = true
                        end
                    end
                end
            end
        end
    end
    if not sampled and nKilled == 1 and done > over and alone then
        healthSample(kills[1].id, kills[1].lvl, math.floor(done - over + 0.5))
    end
    -- In a group (0.1.647): a fight in which one thing died, which in a
    -- dungeon is mostly a boss. What the whole group did to it, everyone's
    -- damage and their pets' together, less the last blow's excess, is its
    -- health: the same sum as on your own, with more hands in it. Only when
    -- every member's figure can be read (one still hidden: asked again
    -- later, like your own). It runs high if something else was hit and
    -- lived, low if the creature was already hurt or healed itself: a
    -- sample like any other, shown with "~" until it comes up again.
    -- (MinimalUIDB.grouphp counts how these readings went.)
    if not alone and nKilled == 1 and not byView then
        local sum, ov, hidden, hands, seenG = done, over, false, done > 0 and 1 or 0, { [me] = true }
        local raid = IsInRaid and isTrue((call(IsInRaid)))
        for i = 1, raid and 40 or 4 do
            for _, unit in ipairs({ (raid and "raid" or "party") .. i, (raid and "raidpet" or "partypet") .. i }) do
                local g = call(UnitGUID, unit)
                if str(g) and not seenG[g] then
                    seenG[g] = true
                    local src = call(DM.GetCombatSessionSourceFromType, 1, 0, g)
                    if type(src) == "table" then
                        if secret(src.totalAmount) then hidden = true
                        elseif plain(src.totalAmount) and src.totalAmount > 0 then
                            sum, hands = sum + src.totalAmount, hands + 1
                            for _, sp in ipairs(type(src.combatSpells) == "table" and src.combatSpells or {}) do
                                if plain(sp.overkillAmount) then ov = ov + sp.overkillAmount end
                            end
                        end
                    end
                end
            end
        end
        if hidden then
            diag("grouphp", "a member's figure still hidden: asked again")
            return false
        elseif hands < 2 then
            diag("grouphp", "nobody's damage but yours could be read: no sample")
        elseif sum > ov then
            diag("grouphp", "sampled")
            healthSample(kills[1].id, kills[1].lvl, math.floor(sum - ov + 0.5))
        end
    end
    -- what hit you: a view in which your own line lists attacks by creature
    -- (0.1.706: the "damage taken" view by its number first; then, as
    -- before, whichever view has such a line.)
    local got = false
    local TY = Enum and Enum.DamageMeterType
    if type(TY) == "table" and plain(TY.DamageTaken) and not (MinimalUIDB and MinimalUIDB.bestMeterOld) then
        got = creditHits(call(DM.GetCombatSessionSourceFromType, 1, TY.DamageTaken, me), "view " .. TY.DamageTaken .. " (by number)")
        meterCheck(got and "what hit you, from the view by number" or "what hit you: the view by number named nothing")
    end
    for n = 1, 15 do
        if got then break end
        got = creditHits(call(DM.GetCombatSessionSourceFromType, 1, n, me), "view " .. n)
    end
    return true
end
-- Whose a debuff found on you at a fight's end is (0.1.888). Reported with
-- a picture of a cat's page, "Can apply Decayed Strength (disease)": "this
-- isn't true ... the leper gnomes in the area do, and sometimes the animals
-- join the fight, but they're not the ones casting or inflicting it". The
-- rule was: a debuff whose caster is a unit still about goes to that
-- creature; one with NO caster left goes to the fight's kill, if that was
-- one thing. A debuff outlasts the fight it came from (minutes), so the
-- next thing killed alone was given it: in the book of that day one debuff
-- stood on nine unrelated creatures. Now one with no caster left is the
-- lone kill's only if it was put on you DURING this fight (its end less its
-- length is not before the fight began; one with no end can't be told),
-- and only from the second fight that ends so: until then it waits in
-- r.dbw. What was learned this way and not from a caster is marked in
-- r.dbg, so a later change of rule can tell the two apart without emptying
-- anything, and is not shared. MinimalUIDB.dbdiag counts every outcome.
-- (0.1.893. Seen on 0.1.892: "the other mobs seem fine, but now the leper
-- gnome no longer shows disease ability or behavior". Its debuffs went with
-- everyone's at the step to rev 10 and are to be met again; the record of
-- that day has two debuffs looked at since, both "its caster is no creature
-- to be found", and counts alone do not say WHICH debuff or what the game
-- named as its caster. So: MinimalUIDB.dbseen keeps the last DB.KEEP debuffs
-- looked at, in words (name, on whom, the caster's word, the outcome); a
-- caster that is no creature is told apart (DB.Named: you or your pet,
-- another player, hidden, or a word no unit stands behind any more, which is
-- a caster GONE and goes by the lone kill like one not named); and your
-- pet's debuffs are read as your own are (DB.ON), since a pet that takes the
-- blows takes what they leave. A debuff on both of you is one sighting.)
local DB = { SLACK = 0.5, TWICE = 2, MAX = 12, KEEP = 16, ON = { "player", "pet" } }
B.Debuffs = DB
DB.WHY = { self = "its caster is you or your pet", player = "its caster is another player", hidden = "its caster is hidden" }
function DB.Note(what)
    if type(MinimalUIDB) ~= "table" then return end
    local t = MinimalUIDB.dbdiag
    if type(t) ~= "table" then t = {}; MinimalUIDB.dbdiag = t end
    t[what] = (t[what] or 0) + 1
end
-- "caster" (id is its creature's), "kill" (the lone kill's, by reasoning),
-- or nil and why not. `casterID`: the creature the game names as the one
-- who cast it; `named`: the game names SOMEONE (a unit, or a hidden word).
-- What the game's word for a caster stands for when it is no creature:
-- "self", "player", "hidden", "gone", or true (there, and nothing to name).
function DB.Named(src)
    if src == nil then return nil end
    if not str(src) then return "hidden" end
    local okE, there = pcall(UnitExists, src)
    if not okE or secret(there) then return true end
    if not there then return "gone" end
    for _, u in ipairs(DB.ON) do
        local okU, is = pcall(UnitIsUnit, src, u)
        if okU and not secret(is) and is then return "self" end
    end
    local okP, pl = pcall(UnitIsPlayer, src)
    if okP and not secret(pl) and pl then return "player" end
    return true
end
function DB.Line(a, on, src, said, r)
    if type(MinimalUIDB) ~= "table" then return end
    local t = MinimalUIDB.dbseen
    if type(t) ~= "table" then t = {}; MinimalUIDB.dbseen = t end
    t[#t + 1] = string.format("%s%s, cast by %s: %s%s", a.name, on == "pet" and " (on your pet)" or "",
        (src == nil and "nobody the game names") or (str(src) and src) or "someone hidden", said,
        r and str(r.n) and (" [" .. r.n .. "]") or "")
    while #t > DB.KEEP do table.remove(t, 1) end
end
function DB.Whose(a, began, kills, casterID, named)
    if casterID then return "caster" end
    if named and named ~= "gone" then return nil, DB.WHY[named] or "its caster is no creature to be found" end
    if kills ~= 1 then return nil, kills == 0 and "nothing was killed" or "several were killed" end
    if not plain(began) then return nil, "the fight's start is not known" end
    local d, e = a.duration, a.expirationTime
    if not (plain(d) and plain(e) and d > 0 and e > 0) then return nil, "it has no end to go by" end
    if e - d < began - DB.SLACK then return nil, "it was on you before the fight" end
    return "kill"
end
local function drop(r, key, name)
    if r[key] then
        r[key][name] = nil
        if not next(r[key]) then r[key] = nil end
    end
end
function DB.Credit(r, a, how)
    local name = a.name
    if how == "kill" and not (r.db and r.db[name] ~= nil) then
        -- (by reasoning, and not known of it yet: the second time counts)
        local n = (r.dbw and r.dbw[name] or 0) + 1
        if n < DB.TWICE then
            r.dbw = r.dbw or {}
            if r.dbw[name] or count(r.dbw) < DB.MAX then r.dbw[name] = n end
            return "seen once after a lone kill: waits for a second time"
        end
    end
    local new = not (r.db and r.db[name] ~= nil)
    if new and r.db and count(r.db) >= DB.MAX then return "not kept: the creature's list is full" end
    r.db = r.db or {}
    if new then r.db[name] = plain(a.spellId) and a.spellId or true end
    if str(a.dispelName) then
        r.dbt = r.dbt or {}
        r.dbt[name] = a.dispelName
    end
    drop(r, "dbw", name)
    if how == "kill" then
        if new then
            r.dbg = r.dbg or {}
            r.dbg[name] = true
        end
        return new and "kept: twice after a lone kill" or "known already", new
    end
    local was = r.dbg and r.dbg[name]
    drop(r, "dbg", name)
    return new and "kept: by its caster" or (was and "known by reasoning, now by its caster" or "known already"), new or was
end
-- What a creature's shared copy may say of its debuffs: those learned from
-- a caster only.
function DB.Share(c)
    for name in pairs(c.dbg or {}) do
        drop(c, "db", name)
        drop(c, "dbt", name)
    end
    c.dbg, c.dbw = nil, nil
    return c
end
-- The book of before (0.1.888): nothing in it says how a debuff was
-- learned, so every creature's debuffs are let go once and met again.
function DB.Forget(book)
    local n = 0
    for _, r in pairs(book or {}) do
        if type(r) == "table" and (r.db or r.dbt) then
            r.db, r.dbt, r.dbg, r.dbw = nil, nil, nil, nil
            n = n + 1
        end
    end
    return n
end
local function fightEnd(kills, try)
    if InCombatLockdown() then return end
    local ok, read = pcall(readMeter, kills)
    if not ok then meterLog("error: " .. tostring(read)) end
    if ok and read == false then
        if try < 6 then
            C_Timer.After(try < 3 and 1 or 3, function() fightEnd(kills, try + 1) end)
        else
            meterLog("the meter stayed hidden for 12 s after a fight")
        end
        return
    end
    local fightKills = kills
    if #kills == 1 then
        for _, w in ipairs(controlWait) do creditControl(kills[1].id, w.name, w.kind, w.sid) end
    end
    wipe(controlWait)
    -- What it left on you: your debuffs, now that they can be read. One
    -- the game ties to a creature still about goes to that creature; one
    -- with no owner left goes to what you killed, if that was one thing
    -- and the debuff came in this fight (DB.Whose, above). Your pet's are
    -- read the same way (0.1.893).
    pcall(function()
        local U = C_UnitAuras
        if not (U and U.GetAuraDataByIndex) then return end
        local done = {} -- (one on you AND on your pet is one sighting)
        for _, on in ipairs(DB.ON) do
            local okE, there = pcall(UnitExists, on)
            if on == "player" or (okE and not secret(there) and there) then
                for i = 1, 16 do
                    local a = U.GetAuraDataByIndex(on, i, "HARMFUL")
                    if type(a) ~= "table" then break end
                    local name, src = a.name, a.sourceUnit
                    if str(name) and not done[name] then
                        done[name] = true
                        local casterID = str(src) and npcID(src) or nil
                        local named = (not casterID) and DB.Named(src) or nil
                        local how, why = DB.Whose(a, fightKills.began, #fightKills, casterID, named)
                        local id = (how == "caster" and casterID) or (how == "kill" and fightKills[1].id) or nil
                        local r = id and record(id)
                        local said
                        if r then
                            local new
                            said, new = DB.Credit(r, a, how)
                            if new then changed(id) end
                        elseif how then
                            said = "not kept: the creature is not in the book"
                        else
                            said = "not kept: " .. why
                        end
                        DB.Note(said)
                        DB.Line(a, on, src, said, r)
                    end
                end
            end
        end
    end)
end

-- Its loot table (0.1.569): every item on every corpse you open, and how
-- many corpses of it you have opened, so each item has a rate: corpses
-- that had it out of corpses looted. A corpse is counted once (seenLoot by
-- its id), an item once per corpse whatever the stack. A slot can come
-- from several corpses at once (looting a heap): each is credited.
-- A corpse with nothing on it can't be opened, so it is never counted:
-- the rates are "of those that had anything", a little high.
local coinNow -- (the coin in the slot being read: to the first corpse it came from)
local function creditLoot(item, guid, ...)
    if guid == nil then return end
    local id = npcOf(guid)
    if id and LH.Counts(id, guid, seenDead[guid] or seenLoot[guid] ~= nil) then
        local r = record(id, true)
        if coinNow then
            r.cn = (r.cn or 0) + coinNow
            coinNow = nil
        end
        if not seenLoot[guid] then
            if nLoot > 600 then wipe(seenLoot); nLoot = 0 end
            seenLoot[guid] = {}; nLoot = nLoot + 1
            r.ln = (r.ln or 0) + 1
            pcall(lootKill, id, guid)
            changed(id)
        end
        local had = seenLoot[guid]
        if item and not had[item] then
            had[item] = true
            r.l = r.l or {}
            if r.l[item] or count(r.l) < 60 then r.l[item] = (r.l[item] or 0) + 1; changed(id) end
        end
    end
    return creditLoot(item, select(2, ...)) -- (guid, quantity, guid, quantity...)
end
local coinSeen = {}
local function noteLoot()
    if not (GetNumLootItems and GetLootSourceInfo and GetLootSlotLink) then return end
    local n = call(GetNumLootItems)
    if not plain(n) then return end
    LH.Open()
    for slot = 1, n do
        local link = call(GetLootSlotLink, slot)
        local item = str(link) and tonumber(link:match("item:(%d+)")) or nil
        coinNow = nil
        if not item and GetLootSlotInfo then
            -- (a slot with no item is coin: "1 Silver 20 Copper", read once for each corpse)
            local _, text = call(GetLootSlotInfo, slot)
            local src = call(GetLootSourceInfo, slot)
            if str(text) and str(src) and not coinSeen[src] then
                local c = (tonumber(text:match("(%d+) Gold")) or 0) * 10000 + (tonumber(text:match("(%d+) Silver")) or 0) * 100
                    + (tonumber(text:match("(%d+) Copper")) or 0)
                if c > 0 then coinNow = c; coinSeen[src] = true end
            end
        end
        pcall(function() creditLoot(item, GetLootSourceInfo(slot)) end)
        coinNow = nil
    end
end

-- What it says (0.1.568): a creature's say, yell and emote lines, for one
-- already in the book (the line comes with the speaker's name only, so it
-- is matched by name). Your own name in a line is kept as $N. A line in a
-- language you don't speak arrives already scrambled by the game, and the
-- scramble can't be undone later: it is kept as heard, marked as not
-- understood, with the language's name. Once you know the language and
-- hear the creature again, its lines come in clear, and the scrambled
-- ones in that language are dropped then.
local function understood(lang)
    if not str(lang) then return true end
    if not (GetNumLanguages and GetLanguageByIndex) then return true end
    local n = call(GetNumLanguages)
    if not plain(n) or n == 0 then return true end
    for i = 1, n do
        local name = call(GetLanguageByIndex, i)
        if str(name) and name == lang then return true end
    end
    return false
end
-- "grabs for her poisoned dagger" and "grabs for his poisoned dagger" are
-- one line said by two creatures of a kind: kept once, as "their" (0.1.608).
local THEY = { his = "their", her = "their", himself = "themselves", herself = "themselves" }
local function neutral(text)
    return (text:gsub("%f[%a]([Hh][ie]%a+)%f[%A]", function(w)
        local to = THEY[w:lower()]
        if not to then return nil end
        return w:sub(1, 1) == "H" and (to:sub(1, 1):upper() .. to:sub(2)) or to
    end))
end
-- ONE LINE SAID TO MANY (0.1.873). Asked for with a page that read "Me
-- smash High Elf!" and "Me smash Dwarf!" as two lines: "combine the [race]
-- quotes for when they say the character's race, name, gender, etc, so we
-- don't have repeat entries". The game writes the listener's race, class
-- or a word for their sex into such a line. Nothing says so in the line
-- itself, so it is taken from EVIDENCE only: two lines of one creature
-- that are the same but for a race's name, a class's name, or one of a
-- few paired words (lad / lass), in the same place, are one line. It is
-- then kept once, with a mark where they differ ($R, $C, $G<pair> or
-- $g<pair> for a small first letter; your name has always been $N), and
-- shown with the reader's own race, class and word. A line heard by one
-- race only is left as it was heard: "Dwarf" in it may be its own word.
-- Race and class names are asked of the game (QT.Known), never listed.
local QT = { PAIRS = { { "lad", "lass" }, { "laddie", "lassie" }, { "boy", "girl" }, { "man", "woman" }, { "sir", "madam" },
                       { "brother", "sister" }, { "son", "daughter" }, { "lord", "lady" }, { "king", "queen" },
                       { "master", "mistress" } } }
B.Quotes = QT
local function longer(a, b) if #a ~= #b then return #a > #b end return a < b end
function QT.Known()
    if QT.words then return QT.words end
    local races, classes, seen = {}, {}, {}
    local function add(list, w) if str(w) and not seen[w] then seen[w] = true; list[#list + 1] = w end end
    add(races, (call(UnitRace, "player")))
    if C_CreatureInfo and C_CreatureInfo.GetRaceInfo then
        for i = 1, 90 do
            local info = call(C_CreatureInfo.GetRaceInfo, i)
            if type(info) == "table" then add(races, info.raceName) end
        end
    end
    add(classes, (call(UnitClass, "player")))
    -- (0.1.883. Seen: "Time to die, Paladin." and "Time to die, Shaman."
    -- kept as two lines. READ in the game's Blizzard_FrameXMLBase.toc: the
    -- file that makes LOCALIZED_CLASS_NAMES_MALE / _FEMALE is loaded for the
    -- mainline game type only, so on this one both are nil and the only
    -- class known was your own. The game's own maker of those tables,
    -- LocalizedClassList, is asked here, and the classes by number.)
    local lists = { _G.LOCALIZED_CLASS_NAMES_MALE, _G.LOCALIZED_CLASS_NAMES_FEMALE }
    if type(_G.LocalizedClassList) == "function" then
        lists[#lists + 1] = call(_G.LocalizedClassList, false) or false
        lists[#lists + 1] = call(_G.LocalizedClassList, true) or false
    end
    for i = 1, 4 do
        local t = lists[i]
        if type(t) == "table" then for _, w in pairs(t) do add(classes, w) end end
    end
    if C_CreatureInfo and C_CreatureInfo.GetClassInfo then
        for i = 1, 40 do
            local info = call(C_CreatureInfo.GetClassInfo, i)
            if type(info) == "table" then add(classes, info.className) end
        end
    end
    table.sort(races, longer)
    table.sort(classes, longer)
    QT.words = { races = races, classes = classes, kind = {} }
    for _, n in ipairs(classes) do QT.words.kind[n] = "$C" end
    for _, n in ipairs(races) do QT.words.kind[n] = "$R" end
    if MinimalUIDB then
        local d = type(MinimalUIDB.quotemerge) == "table" and MinimalUIDB.quotemerge or {}
        MinimalUIDB.quotemerge = d
        d.known = #races .. " races and " .. #classes .. " classes known by name"
    end
    return QT.words
end
-- What the game wrote where the listener's race or class stands, when it
-- is no name the game gives for one. On file: an ogre's "Me smash High
-- Order Skyborne!" beside "Me smash Dwarf!". A name: one to four words of
-- letters, each beginning with a capital.
QT.NAME_WORDS, QT.NAME_LEN = 4, 40
function QT.NameLike(s)
    if not str(s) or #s > QT.NAME_LEN then return false end
    local n = 0
    for w in s:gmatch("%S+") do
        n = n + 1
        if n > QT.NAME_WORDS or not w:find("^%u[%a'%-]*$") then return false end
    end
    return n > 0 and not s:find("^%s") and not s:find("%s$") and not s:find("%s%s")
end
local function quoteNote(what)
    if not MinimalUIDB then return end
    local d = type(MinimalUIDB.quotemerge) == "table" and MinimalUIDB.quotemerge or {}
    MinimalUIDB.quotemerge = d
    d.loose = type(d.loose) == "table" and d.loose or {}
    for _, w in ipairs(d.loose) do if w == what then return end end
    d.loose[#d.loose + 1] = what
    while #d.loose > 12 do table.remove(d.loose, 1) end
end
-- A line taken apart: the words between, and each place where a race, a
-- class or a paired word stands (what stands there, and its mark).
local scanned, scannedN = {}, 0
local function scan(text)
    local got = scanned[text]
    if got then return got end
    local w = QT.Known()
    local found = {}
    local function free(a, b)
        for _, f in ipairs(found) do if a <= f[2] and b >= f[1] then return false end end
        return true
    end
    local function marks(pattern)
        local init = 1
        while true do
            local a, b = text:find(pattern, init)
            if not a then break end
            if free(a, b) then found[#found + 1] = { a, b, text:sub(a, b) } end
            init = b + 1
        end
    end
    marks("%$[RC]")
    marks("%$[Gg]%d+")
    local function each(word, mark, fold)
        local hay = fold and text:lower() or text
        local init = 1
        while true do
            local a, b = hay:find(word, init, true)
            if not a then break end
            local before = a > 1 and hay:sub(a - 1, a - 1) or " "
            local after = b < #hay and hay:sub(b + 1, b + 1) or " "
            if not before:find("[%w$]") and not after:find("%w") and free(a, b) then
                local m = mark
                if fold then m = (text:sub(a, a):find("%u") and "$G" or "$g") .. mark end
                found[#found + 1] = { a, b, m }
            end
            init = b + 1
        end
    end
    for _, n in ipairs(w.races) do each(n, "$R") end
    for _, n in ipairs(w.classes) do each(n, "$C") end
    for i, p in ipairs(QT.PAIRS) do each(p[1], tostring(i), true); each(p[2], tostring(i), true) end
    table.sort(found, function(x, y) return x[1] < y[1] end)
    local lits, spans, mk, at = {}, {}, {}, 1
    for i, f in ipairs(found) do
        lits[i] = text:sub(at, f[1] - 1)
        spans[i], mk[i] = text:sub(f[1], f[2]), f[3]
        at = f[2] + 1
    end
    lits[#found + 1] = text:sub(at)
    got = { lits = lits, spans = spans, marks = mk, canon = table.concat(lits, "\1") .. "\2" .. table.concat(mk, "\1") }
    if scannedN > 300 then scanned, scannedN = {}, 0 end
    scanned[text], scannedN = got, scannedN + 1
    return got
end
-- Two lines that are one line said to two listeners: that line, with a
-- mark at each place where they differ. Nil when they are not.
-- The second way (0.1.883): one of the two has a race or a class (or the
-- mark of one) at a place where the other, the same line before and after
-- it, has some other NAME. The game's word for a listener's race is not
-- always a name it gives for a race, so the one known name is the evidence
-- and the other is taken for the same thing. `x` is the scanned line with
-- the known name, `other` the other line whole. Returns the line and what
-- the unknown name was.
local function loose(text, x, other)
    local at = 1
    for i = 1, #x.spans do
        local from = at + #x.lits[i]
        local to = from + #x.spans[i] - 1
        at = to + 1
        local mark = x.marks[i]
        if mark == "$R" or mark == "$C" then
            local pre, post = text:sub(1, from - 1), text:sub(to + 1)
            if #other > #pre + #post and other:sub(1, #pre) == pre and (post == "" or other:sub(-#post) == post) then
                local mid = other:sub(#pre + 1, #other - #post)
                -- (a race where the other has a class is two lines, not
                -- one; a known name of the same kind there is the first
                -- way's business, and a mark is no name)
                if QT.Known().kind[mid] == nil and QT.NameLike(mid) then
                    return pre .. mark .. post, mid
                end
            end
        end
    end
end
function QT.Merge(a, b)
    if a == b or not (str(a) and str(b)) then return nil end
    local x, y = scan(a), scan(b)
    if x.canon ~= y.canon then
        local m, word = loose(a, x, b)
        if not m then m, word = loose(b, y, a) end
        if m then quoteNote("\"" .. word .. "\" taken for the listener in: " .. m) end
        return m
    end
    if #x.spans == 0 then return nil end
    local out = {}
    for i = 1, #x.spans do
        out[#out + 1] = x.lits[i]
        out[#out + 1] = x.spans[i] == y.spans[i] and x.spans[i] or x.marks[i]
    end
    out[#out + 1] = x.lits[#x.spans + 1]
    return table.concat(out)
end
-- A creature's lines with those folded together (a new list; the lines
-- on file are not touched: a page may be a view over several records).
local function foldOnce(lines)
    local out = {}
    for _, line in ipairs(lines) do
        local done = false
        if not line.u then
            for i, o in ipairs(out) do
                if not o.u and o.k == line.k then
                    local m = o.t == line.t and o.t or QT.Merge(o.t, line.t)
                    if m then
                        if m ~= o.t then out[i] = { t = m, k = o.k, l = o.l } end
                        done = true
                        break
                    end
                end
            end
        end
        if not done then out[#out + 1] = line end
    end
    return out
end
-- (Until nothing more folds: a line that got its mark from a later one may
-- be what an earlier, unknown name now folds into. Twelve lines at most.)
function QT.Fold(lines)
    local out = foldOnce(lines)
    for _ = 1, 4 do
        local n = #out
        if n < 2 then break end
        out = foldOnce(out)
        if #out == n then break end
    end
    return out
end
-- A line as the reader is shown it: their own name, race, class and word.
function QT.Show(text, me)
    if not str(text) then return text end
    local race, class = call(UnitRace, "player"), call(UnitClass, "player")
    local sex = call(UnitSex, "player")
    local she = plain(sex) and sex == 3
    text = text:gsub("%$([Gg])(%d+)", function(case, i)
        local p = QT.PAIRS[tonumber(i)]
        if not p then return nil end
        local wd = she and p[2] or p[1]
        return case == "G" and (wd:sub(1, 1):upper() .. wd:sub(2)) or wd
    end)
    if str(race) then text = text:gsub("%$R", function() return race end) end
    if str(class) then text = text:gsub("%$C", function() return class end) end
    if str(me) then text = text:gsub("%$N", function() return me end) end
    return text
end
function QT.Marked(text) return str(text) and (text:find("%$[RC]") or text:find("%$[Gg]%d")) and true or false end
-- (0.1.899) A line as the BOOK shows it. Seen on 0.1.898: "it looks like
-- these have all been merged into maybe the last class they saw? i'm no
-- longer seeing duplicates, but i'm also not seeing variables like [class]
-- that i would expect": a folded line was written out with the reader's
-- own race and class (QT.Show), which reads as one more line said to one
-- more class. The page now names the PLACE: [race], [class], [name],
-- [lad/lass], in the accent colour so it is not taken for the creature's
-- own words. As said to you is in the row's tooltip.
QT.VARS = { R = "race", C = "class", N = "name" }
function QT.Tint()
    local c = T and T.accent
    if type(c) ~= "table" or type(c[1]) ~= "number" or type(c[2]) ~= "number" or type(c[3]) ~= "number" then return nil end
    return string.format("|cff%02x%02x%02x", c[1] * 255 + 0.5, c[2] * 255 + 0.5, c[3] * 255 + 0.5)
end
-- (0.1.931) The player on seeing that: "it looks correct now - can we use
-- the current logged-in character to dynamically fill in the blank here,
-- while still blue and in brackets?" QT.Own(me): the words of whoever is
-- logged in, only those the game says plainly: R the race, C the class, N
-- the name, sex 2 a man / 3 a woman. QT.Vars(text, tint, own): a place
-- whose word is in `own` shows THAT word in the brackets ("[Paladin]",
-- "[lass]"); one whose word is not known keeps the place's name
-- ("[race]", "[lad/lass]"), as does every place when no `own` is given.
function QT.Own(me)
    local race, class = call(UnitRace, "player"), call(UnitClass, "player")
    local sex = call(UnitSex, "player")
    return { R = str(race) and race or nil, C = str(class) and class or nil, N = str(me) and me or nil,
             sex = plain(sex) and sex or nil }
end
function QT.Vars(text, tint, own)
    if not str(text) then return text end
    if type(own) ~= "table" then own = nil end
    local function var(w) return (tint or "") .. "[" .. w .. "]" .. (tint and "|r" or "") end
    text = text:gsub("%$([Gg])(%d+)", function(case, i)
        local p = QT.PAIRS[tonumber(i)]
        if not p then return nil end
        local a, b = p[1], p[2]
        if case == "G" then a, b = a:sub(1, 1):upper() .. a:sub(2), b:sub(1, 1):upper() .. b:sub(2) end
        if own and own.sex == 2 then return var(a) end
        if own and own.sex == 3 then return var(b) end
        return var(a .. "/" .. b)
    end)
    text = text:gsub("%$([RCN])", function(k) return var(own and str(own[k]) and own[k] or QT.VARS[k]) end)
    return text
end
local function noteSpeech(kind, text, who, lang)
    if not (str(text) and str(who)) then return end
    local id = idByName(who)
    local r = id and record(id)
    if not r then return end
    local me = call(UnitName, "player")
    if str(me) then text = text:gsub(me:gsub("%p", "%%%0"), "$N") end
    local clear = understood(lang)
    if clear then text = neutral(text) end
    r.q = r.q or {}
    for _, line in ipairs(r.q) do if line.t == text then return end end
    -- (the same line as one on file, said to another race, class or sex:
    -- that one is kept, once, with a mark where they differ)
    if clear then
        for _, line in ipairs(r.q) do
            if not line.u and line.k == kind then
                local m = QT.Merge(line.t, text)
                if m then
                    if m ~= line.t then line.t = m; changed(id) end
                    return
                end
            end
        end
    end
    if clear and str(lang) then
        for i = #r.q, 1, -1 do
            if r.q[i].u and r.q[i].l == lang then table.remove(r.q, i) end
        end
    end
    if #r.q >= 12 then return end
    r.q[#r.q + 1] = { t = text, k = kind, l = str(lang) and lang or nil, u = (not clear) or nil }
    changed(id)
end
B.NoteSpeech = noteSpeech

-- The death recap (DeathRecap.lua hands it over when it is opened): who
-- hit you, with what, and how hard. It names the attacker and nothing
-- else, so it is matched to a record by name; the killing blow is first.
-- A recap looked at twice is counted once (its time is remembered).
function B.Recap(events)
    local all = MinimalUIDB and MinimalUIDB.bestiary
    if type(events) ~= "table" or not all or not events[1] then return end
    local stamp = events[1].time
    if stamp and MinimalUIDB.bestiaryRecap == stamp then return end
    MinimalUIDB.bestiaryRecap = stamp
    local byName = {}
    for id, r in pairs(all) do if r.n then byName[r.n] = id end end
    for i, e in ipairs(events) do
        local id = e.source and byName[e.source]
        local r = id and all[id]
        if r then
            if i == 1 then r.kd = (r.kd or 0) + 1 end
            local name = e.spellId and e.name or "Melee"
            if type(name) == "string" and name ~= "" then
                if e.spellId then
                    r.c = r.c or {}
                    if r.c[name] == nil or r.c[name] == true then r.c[name] = e.spellId end
                end
                if type(e.amount) == "number" and e.amount > 0 then
                    r.hit = r.hit or {}
                    if (r.hit[name] or 0) < e.amount then r.hit[name] = e.amount end
                end
            end
            changed(id)
        end
    end
end

-- ── Who you can talk to (0.1.875) ────────────────────────────────────────
-- Asked for: "can we also include NPCs in our bestiary?", and then: "yes
-- build it, but with "Non-hostile" or something similar. "People" may be
-- too exclusive of friendlies that may not be "people". also, i'm good with
-- vendor stock as long as we don't start to bloat too much, and as long as
-- we have a good location system for the NPC".
--
-- The book kept only what can be attacked (observe). Whoever you TALK to is
-- kept now too, in the same table under the same creature number, at the
-- moment one of its windows opens: what it is to you (its roles: r.ro), the
-- line under its name (r.sub), where you stood (r.at: three places at
-- most, each a map, a spot on it in ten-thousandths and the subzone) and,
-- of a vendor, what it had to sell (r.vs: ONE string, "item:price[:lx]"
-- joined by ";", eighty things at most, no names: those are asked of the
-- game when shown). r.np marks one made by talking that was never seen to
-- be attackable; r.ag == 2 is "friendly". Nothing is kept of anyone merely
-- pointed at: a town walked through would fill the book.
--
-- None of it is shared (view, export). Counts of what happened are in
-- MinimalUIDB.npctalk, the last eight map pins in MinimalUIDB.npcpin.
local NPC = {}
B.NPC = NPC
-- (key, what it is called, its emblem, what the emblem's tooltip says; in
-- the order they are told, the most telling first)
NPC.ROLES = {
    { "inn", "Innkeeper", "micro_hearth.tga", "Offers to make this place your hearthstone's home." },
    { "flight", "Flight master", "micro_flight.tga", "Opens the flight map." },
    { "trainer", "Trainer", "micro_talent.tga", "Has things to teach." },
    { "vendor", "Vendor", "micro_store.tga", "Sells things: what it had when you last looked is further down." },
    { "repair", "Repairs", "micro_repair.tga", "Mends your gear." },
    { "bank", "Banker", "micro_collection.tga", "Opens your bank." },
    { "auction", "Auctioneer", "micro_coins.tga", "Opens the auction house." },
    { "stable", "Stable master", "micro_class_druid.tga", "Keeps a hunter's pets." },
    { "quest", "Quests", "micro_quest.tga", "Has offered you a quest or taken one in." },
    { "talk", "Talks", "micro_chat.tga", "Has something to say." },
}
-- The window that opened says what it is. A quest's window is read off
-- the unit "questnpc" (a quest begun from a thing in your bags has you
-- there, and is then not kept), every other off "npc".
NPC.EVENTS = { GOSSIP_SHOW = "talk", MERCHANT_SHOW = "vendor", TRAINER_SHOW = "trainer", TAXIMAP_OPENED = "flight",
    QUEST_GREETING = "quest", QUEST_DETAIL = "quest", QUEST_PROGRESS = "quest", QUEST_COMPLETE = "quest",
    BANKFRAME_OPENED = "bank", CONFIRM_BINDER = "inn", PET_STABLE_SHOW = "stable", AUCTION_HOUSE_SHOW = "auction" }
-- (the same, by the game's names for PLAYER_INTERACTION_MANAGER_FRAME_SHOW)
NPC.TYPES = { Gossip = "talk", QuestGiver = "quest", Merchant = "vendor", TaxiNode = "flight", Trainer = "trainer",
    Banker = "bank", Binder = "inn", Auctioneer = "auction", StableMaster = "stable" }
NPC.PLACES = 3      -- places kept for one of them
NPC.APART = 200     -- two places this far apart or less (ten-thousandths of the map) are one
NPC.UNIT = 10000
NPC.STOCK = 80      -- things kept of one vendor's stock
NPC.SHOWN = 12      -- of which the page lists this many until opened
NPC.open = {}       -- (vendors whose whole stock is open on the page: this session)

local function tally(what)
    if not (MinimalUIDB and what) then return end
    local t = MinimalUIDB.npctalk
    if type(t) ~= "table" then t = {}; MinimalUIDB.npctalk = t end
    t[what] = (t[what] or 0) + 1
end
NPC.Tally = tally

-- Is it one of them: made by talking, or a creature that has a window too
-- (a neutral vendor who can be attacked).
function NPC.Is(r)
    return r ~= nil and (r.np == true or (type(r.ro) == "table" and next(r.ro) ~= nil))
end
-- Its roles, most telling first; "Talks" only where it is nothing else.
function NPC.Roles(r)
    local out = {}
    local ro = r and r.ro
    if type(ro) ~= "table" then return out end
    for _, role in ipairs(NPC.ROLES) do
        if ro[role[1]] and (role[1] ~= "talk" or #out == 0) then out[#out + 1] = role end
    end
    return out
end
-- The one word for it in a list ("Innkeeper"); nothing for one who only talks.
function NPC.Word(r)
    local first = NPC.Roles(r)[1]
    if first and first[1] ~= "talk" then return first[2] end
end

-- The line under its name ("Innkeeper", "Leatherworking Supplies"). The
-- tooltip's words are the game's own and no source says their order, so a
-- line is taken for it only when it is the SECOND line and the line after
-- it is the level's (which begins with the game's word for "Level").
function NPC.LevelWord()
    local l = _G.LEVEL
    return str(l) and l or "Level"
end
function NPC.Title(unit)
    local TI = C_TooltipInfo
    if not (TI and TI.GetUnit) then return nil, "title: the game gives no tooltip to read" end
    local data = call(TI.GetUnit, unit)
    local lines = type(data) == "table" and data.lines
    if type(lines) ~= "table" then return nil, "title: no tooltip lines" end
    local function text(i)
        local ln = lines[i]
        local t = type(ln) == "table" and ln.leftText
        return str(t) and t or nil
    end
    local word = NPC.LevelWord()
    local second, third = text(2), text(3)
    if not second then return nil, "title: no second line" end
    if second:find(word, 1, true) == 1 then return nil, "title: none (the level's line comes second)" end
    if not (third and third:find(word, 1, true) == 1) then return nil, "title: the second line is not followed by the level's" end
    return second:sub(1, 80), "title: read"
end

-- Where you stand: the map, the spot on it, the subzone.
function NPC.Here()
    local M = C_Map
    if not (M and M.GetBestMapForUnit and M.GetPlayerMapPosition) then return nil, "the game has no map calls" end
    local m = call(M.GetBestMapForUnit, "player")
    if not plain(m) then return nil, "no map for where you stand" end
    local pos = call(M.GetPlayerMapPosition, m, "player")
    if type(pos) ~= "table" or not pos.GetXY then return nil, "no spot on that map (a dungeon)" end
    local x, y = call(pos.GetXY, pos)
    if not (plain(x) and plain(y)) or (x <= 0 and y <= 0) then return nil, "the spot could not be read" end
    local sub = call(GetSubZoneText)
    return m, math.floor(x * NPC.UNIT + 0.5), math.floor(y * NPC.UNIT + 0.5), str(sub) and sub or nil
end
-- True when the record changed. A spot near one on file is that one; past
-- the most kept, the oldest goes (one who walks about has its latest).
function NPC.AddPlace(r, m, x, y, sub)
    if type(r.at) ~= "table" then r.at = {} end
    for _, p in ipairs(r.at) do
        if p.m == m and math.abs(p.x - x) <= NPC.APART and math.abs(p.y - y) <= NPC.APART then
            if sub and not p.s then p.s = sub; return true end
            return false
        end
    end
    r.at[#r.at + 1] = { m = m, x = x, y = y, s = sub }
    while #r.at > NPC.PLACES do table.remove(r.at, 1) end
    return true
end
-- A place in words: what to call it, the spot, the map's name.
function NPC.PlaceWords(p)
    local info = C_Map and C_Map.GetMapInfo and call(C_Map.GetMapInfo, p.m)
    local map = type(info) == "table" and str(info.name) and info.name or nil
    return p.s or map or "On the map", string.format("%.1f, %.1f", p.x / 100, p.y / 100), map
end

-- The map pin. The game has one pin of the player's own (the dotpin trial
-- of 0.1.707 found it taken and followed on this client): a click on a
-- place sets it there and opens the map on that map; a click on the place
-- that holds it takes it away. In a fight the map is left shut (a panel
-- shown from addon code is refused there); the pin is set all the same.
local function pinNote(what)
    if not MinimalUIDB then return end
    local t = MinimalUIDB.npcpin
    if type(t) ~= "table" then t = {}; MinimalUIDB.npcpin = t end
    t[#t + 1] = what
    while #t > 8 do table.remove(t, 1) end
end
local function pinKey(p) return p.m .. ":" .. p.x .. ":" .. p.y end
function NPC.IsPinned(p)
    if NPC.pinned ~= pinKey(p) then return false end
    local M = C_Map
    if M and M.HasUserWaypoint and not isTrue(call(M.HasUserWaypoint)) then NPC.pinned = nil return false end
    return true
end
function NPC.Pin(p, name)
    local M, ST = C_Map, C_SuperTrack
    local label, xy, map = NPC.PlaceWords(p)
    if not (M and M.SetUserWaypoint and UiMapPoint and UiMapPoint.CreateFromCoordinates) then
        pinNote("no pin: this game has no map pin to set")
        ns:Print("This game has no map pin to set.")
        return false
    end
    if NPC.IsPinned(p) and M.ClearUserWaypoint then
        pcall(M.ClearUserWaypoint)
        NPC.pinned = nil
        pinNote("pin taken away")
        return "cleared"
    end
    if M.CanSetUserWaypointOnMap and not isTrue(call(M.CanSetUserWaypointOnMap, p.m)) then
        pinNote("no pin: the game takes none on map " .. p.m)
        ns:Print("The game takes no pin on that map" .. (map and (" (" .. map .. ")") or "") .. ". It is at " .. xy .. ".")
        return false
    end
    local ok, err = pcall(function() M.SetUserWaypoint(UiMapPoint.CreateFromCoordinates(p.m, p.x / NPC.UNIT, p.y / NPC.UNIT)) end)
    if not ok then
        pinNote("no pin: " .. tostring(err))
        ns:Print("The pin could not be set. It is at " .. xy .. (map and (" in " .. map) or "") .. ".")
        return false
    end
    NPC.pinned = pinKey(p)
    local followed = ST and ST.SetSuperTrackedUserWaypoint and pcall(ST.SetSuperTrackedUserWaypoint, true) or false
    local fight = InCombatLockdown and InCombatLockdown()
    local opened = not fight and _G.OpenWorldMap ~= nil and pcall(_G.OpenWorldMap, p.m)
    pinNote("pin set on map " .. p.m .. " at " .. xy .. "; " .. (followed and "followed" or "not followed") .. "; "
        .. (opened and "map opened" or (fight and "in a fight, the map left shut" or "the map not opened")))
    ns:Print((name or "It") .. " is pinned on the map: " .. label .. (map and map ~= label and (", " .. map) or "") .. " (" .. xy .. ")."
        .. (opened and "" or " Open the map to see it."))
    return "set"
end

-- What a line costs that is not coin, in letters (0.1.908): "45c1901" is
-- 45 of currency 1901, "3i4306" three of item 4306, several joined by "+".
-- Read by the merchant window's own reader (Merchant.lua "Paid for with
-- something other than coin"); nil where any part can't be told, so a cost
-- is on file whole or not at all.
function NPC.CostOf(i)
    local P = ns.MerchantPay
    if not (P and P.Parts) then return nil end
    local ok, parts = pcall(P.Parts, i, true)
    if not ok or type(parts) ~= "table" or #parts == 0 then return nil end
    local bits = {}
    for _, p in ipairs(parts) do
        if not (plain(p.n) and p.n == math.floor(p.n) and (p.kind == "c" or p.kind == "i") and plain(p.id)) then return nil end
        bits[#bits + 1] = p.n .. p.kind .. p.id
    end
    return table.concat(bits, "+")
end
-- The same back as a list of { n, kind, id }; nil for anything else.
function NPC.Cost(s)
    if not str(s) then return nil end
    local out = {}
    for bit in s:gmatch("[^+]+") do
        local n, kind, id = bit:match("^(%d+)([ci])(%d+)$")
        if not n then return nil end
        out[#out + 1] = { n = tonumber(n), kind = kind, id = tonumber(id) }
    end
    return #out > 0 and out or nil
end
-- A cost's name and picture, as far as the game says.
function NPC.CostFace(c)
    if c.kind == "c" then
        local CI = C_CurrencyInfo
        local info = CI and CI.GetCurrencyInfo and call(CI.GetCurrencyInfo, c.id)
        if type(info) == "table" then return str(info.name) and info.name or nil, info.iconFileID end
    else
        local name = C_Item and C_Item.GetItemInfo and call(C_Item.GetItemInfo, c.id)
        local icon = C_Item and C_Item.GetItemIconByID and call(C_Item.GetItemIconByID, c.id)
        return str(name) and name or nil, icon
    end
end
-- A row's words for a price not in coin, and the tooltip's: "45 <picture>"
-- and "45 Merchant's Favor"; nil where a picture or a name is missing.
function NPC.CostWords(cost)
    local short, long = {}, {}
    for _, c in ipairs(cost or {}) do
        local name, icon = NPC.CostFace(c)
        if not (name and icon) then return nil end
        short[#short + 1] = c.n .. " |T" .. icon .. ":12:12:0:0|t"
        long[#long + 1] = c.n .. " " .. name
    end
    if #short == 0 then return nil end
    return table.concat(short, "  "), table.concat(long, " and ")
end
-- A vendor's stock. One line of the merchant window: the thing's number,
-- its price in coin, whether it is in limited supply, whether it is paid
-- for with something other than coin, and that cost.
local function merchantLine(i)
    local item = _G.GetMerchantItemID and call(_G.GetMerchantItemID, i)
    if not plain(item) then
        local link = _G.GetMerchantItemLink and call(_G.GetMerchantItemLink, i)
        item = str(link) and tonumber(link:match("item:(%d+)")) or nil
    end
    if not (plain(item) and item > 0) then return end
    local price, avail, other
    local MF = C_MerchantFrame
    local info = MF and MF.GetItemInfo and call(MF.GetItemInfo, i)
    if type(info) == "table" then
        price, avail, other = info.price, info.numAvailable, info.hasExtendedCost
    elseif _G.GetMerchantItemInfo then
        local _
        _, _, price, _, avail, _, _, other = call(_G.GetMerchantItemInfo, i)
    end
    return item, plain(price) and price or nil, plain(avail) and avail >= 0, isTrue(other),
        isTrue(other) and NPC.CostOf(i) or nil
end
-- The open merchant window as one string, how many things it has in all,
-- and whether every one of those kept could be read with its price.
function NPC.ReadStock()
    local n = _G.GetMerchantNumItems and call(_G.GetMerchantNumItems)
    if not (plain(n) and n > 0) then return nil end
    local bits, whole = {}, true
    for i = 1, math.min(n, NPC.STOCK) do
        local item, price, limited, other, cost = merchantLine(i)
        if not item then
            whole = false
        else
            if not price then whole = false end
            local flags = (limited and "l" or "") .. (other and "x" or "")
            bits[#bits + 1] = item .. ":" .. (price or 0) .. (flags ~= "" and (":" .. flags) or "")
                .. ((other and cost) and (":" .. cost) or "")
        end
    end
    if #bits == 0 then return nil end
    return table.concat(bits, ";"), n, whole
end
-- True when what is on file changed. A reading with holes in it (the game
-- had not fetched a thing yet) never replaces one on file: the window says
-- so again a moment later (MERCHANT_UPDATE) and that one is whole.
function NPC.Stock(r)
    local s, n, whole = NPC.ReadStock()
    if not s then tally("stock: nothing could be read") return false end
    if not whole and r.vs then tally("stock: a reading with holes, the one on file kept") return false end
    local was = r.vs
    r.vs, r.vn, r.vt = s, n > NPC.STOCK and n or nil, time()
    tally(whole and "stock: read whole" or "stock: read with holes (nothing on file before)")
    return was ~= s
end
-- What is on file, as a list of { id, price, limited, other, cost }.
function NPC.Sells(r)
    local out = {}
    if not (r and str(r.vs)) then return out end
    for bit in r.vs:gmatch("[^;]+") do
        local id, price, flags = bit:match("^(%d+):(%d+):?(%a*)$")
        local cost
        if not id then
            id, price, flags, cost = bit:match("^(%d+):(%d+):(%a+):([%dci+]+)$")
        end
        if id then
            out[#out + 1] = { id = tonumber(id), price = tonumber(price),
                limited = flags:find("l", 1, true) ~= nil, other = flags:find("x", 1, true) ~= nil,
                cost = NPC.Cost(cost) }
        end
    end
    return out
end
function NPC.Ago(t)
    if not plain(t) then return "As it was when you last looked." end
    local days = math.floor((time() - t) / 86400)
    if days <= 0 then return "As it was when you looked today." end
    return "As it was when you last looked, " .. days .. (days == 1 and " day ago." or " days ago.")
end

-- One of its windows has opened.
function NPC.Talk(role, unit)
    unit = unit or "npc"
    local id = npcID(unit)
    if not id then
        local g = call(UnitGUID, unit)
        tally(secret(g) and "not kept: which one it is, hidden"
            or (str(g) and "not kept: not a creature (an object, a player)" or "not kept: nobody there to read"))
        return
    end
    if isTrue(call(UnitPlayerControlled, unit)) then tally("not kept: a player's creature") return end
    -- (The game says the same opening twice, by its own event and by the
    -- interaction's: once is enough.)
    local now = GetTime and GetTime() or 0
    if NPC.lastKey == id .. role and now - (NPC.lastAt or 0) < 1 then return id end
    NPC.lastKey, NPC.lastAt = id .. role, now
    local had = record(id)
    local r = had or record(id, true)
    if not r then return end
    local new = false
    local can = call(UnitCanAttack, "player", unit)
    if not had then
        nameIndex = nil
        new = true
        if not isTrue(can) then r.np = true end
    end
    local name = call(UnitName, unit)
    if str(name) then
        if r.n then r.n = name else setName(id, name) end
    else
        tally("its name could not be read")
    end
    local lvl = call(UnitLevel, unit)
    if plain(lvl) and lvl > 0 then
        if not r.lo or lvl < r.lo then r.lo = lvl; new = true end
        if not r.hi or lvl > r.hi then r.hi = lvl; new = true end
    end
    local kind = call(UnitCreatureType, unit)
    if str(kind) and r.t ~= kind then r.t = kind; new = true end
    local cl = call(UnitClassification, unit)
    if str(cl) and RANK[cl] and r.cl ~= cl then r.cl = cl; new = true end
    -- (Friendly or neutral: only of one that can't be attacked. What can
    -- be is read by observe, as hostile or neutral.)
    local react = call(UnitReaction, unit, "player")
    if plain(react) and not secret(can) and can ~= true then
        local ag = (react >= 5 and 2) or (react == 4 and 0) or nil
        if ag and r.ag ~= ag then r.ag = ag; new = true end
    end
    local sub, why = NPC.Title(unit)
    tally(why)
    if sub and r.sub ~= sub then r.sub = sub; new = true end
    local z, zk = placeNow()
    if z then
        local hadZ = r.z and r.z[z]
        addZone(r, z, zk)
        if r.z[z] ~= hadZ then new = true end
    end
    local m, x, y, s = NPC.Here()
    if m then
        if NPC.AddPlace(r, m, x, y, s) then new = true end
    else
        tally("place: " .. tostring(x))
    end
    if type(r.ro) ~= "table" then r.ro = {} end
    if not r.ro[role] then r.ro[role] = true; new = true end
    if role == "vendor" then
        if not r.ro.repair and isTrue(_G.CanMerchantRepair and call(_G.CanMerchantRepair)) then r.ro.repair = true; new = true end
        NPC.vendor = id
        if NPC.Stock(r) then new = true end
    end
    tally("kept: " .. role)
    if new then changed(id) end
    for _, fn in ipairs(B.talkHeard) do pcall(fn, id, role) end
    return id
end
-- (The merchant window says its stock again: whole now, or changed.)
function NPC.Restock()
    NPC.stockWait = nil
    local id = NPC.vendor
    local r = id and record(id)
    if r and npcID("npc") == id and NPC.Stock(r) then changed(id) end
end
function NPC.Heard(e, a1)
    if e == "MERCHANT_CLOSED" then NPC.vendor = nil return end
    if e == "MERCHANT_UPDATE" then
        if not NPC.vendor or NPC.stockWait then return end
        if C_Timer and C_Timer.After then
            NPC.stockWait = true
            C_Timer.After(0.3, function() pcall(NPC.Restock) end)
        else
            NPC.Restock()
        end
        return
    end
    local role = NPC.EVENTS[e]
    if e == "PLAYER_INTERACTION_MANAGER_FRAME_SHOW" then role = plain(a1) and NPC.byType and NPC.byType[a1] or nil end
    if not role then return end
    return NPC.Talk(role, role == "quest" and "questnpc" or "npc")
end
function NPC.Listen()
    if NPC.frame then return end
    local f = CreateFrame("Frame")
    NPC.frame = f
    for e in pairs(NPC.EVENTS) do pcall(f.RegisterEvent, f, e) end
    for _, e in ipairs({ "MERCHANT_UPDATE", "MERCHANT_CLOSED", "PLAYER_INTERACTION_MANAGER_FRAME_SHOW" }) do pcall(f.RegisterEvent, f, e) end
    local byType = {}
    local PT = Enum and Enum.PlayerInteractionType
    if type(PT) == "table" then
        for name, role in pairs(NPC.TYPES) do
            if PT[name] ~= nil then byType[PT[name]] = role end
        end
    end
    NPC.byType = byType
    f:SetScript("OnEvent", function(_, e, a1) pcall(NPC.Heard, e, a1) end)
end

-- ── What is known of one, as rows ─────────────────────────────────────────
-- (The character window's list rows: header / stat.) full: the standing
-- facts too (the inspect window has those from the creature itself).
local function levels(r)
    if not r.lo then return nil end
    return r.lo == r.hi and tostring(r.lo) or (r.lo .. "-" .. r.hi)
end
local function levelLabel(r) return r.lo ~= r.hi and "Level range" or "Level" end
local function head(rows, title, glyph) rows[#rows + 1] = { kind = "header", text = title, glyph = glyph } end
local function stat(rows, label, value, color)
    if value == nil then return end
    rows[#rows + 1] = { kind = "stat", label = label, value = value, color = color }
end
-- Behavior (0.1.576): what a creature is seen to do, read off its emotes
-- ("%s attempts to run away in fear!"). The emote is kept as it was heard
-- (in q, with what it says); the label is decided here when it is shown,
-- so this list can grow and be reworded and what is already written down
-- follows. An emote that matches nothing stays under "Says".
--   { words to find in the emote (lower case, any of them), label, what it means }
local BEHAVIORS = {
    { { "run away in fear", "attempts to flee", "flees" }, "Runs away in fear",
      "Runs when badly hurt, and may come back with others.", "micro_pointer.tga" },
    -- ("lets out a shriek, calling for help!": the Sunscale Screecher, 0.1.603)
    { { "for help", "for aid", "for assistance", "calls for reinforcements" }, "Calls for help",
      "Brings nearby allies into the fight.", "micro_group.tga" },
    { { "enrage" }, "Enrages", "Hits harder or faster once it is hurt.", "micro_stat_str.tga" },
    { { "frenzy" }, "Goes into a frenzy", "Attacks faster for a while.", "micro_stat_str.tga" },
}
local function behaviorOf(line)
    if line.k ~= "emote" or type(line.t) ~= "string" then return end
    local low = line.t:lower()
    for _, b in ipairs(BEHAVIORS) do
        for _, w in ipairs(b[1]) do
            if low:find(w, 1, true) then return b end
        end
    end
end
B.BehaviorOf = behaviorOf

-- Its rank, as shown. A dungeon's boss is plain "elite" to the game (or
-- has no rank read at all, its level being "??"): it is a boss here if a
-- boss fight of its name has been begun (MinimalUIDB.bossNames, kept by the
-- unit frames since they first marked bosses).
local function rankOf(r)
    local names = MinimalUIDB and MinimalUIDB.bossNames
    if r.n and type(names) == "table" and names[r.n] and r.cl ~= "rare" then return "worldboss" end
    return r.cl
end
B.RankOf = rankOf
-- A confirmed boss's mark in the list on the left (0.1.820, asked for: "a
-- boss indicator (skull or something) beside the name in the list ... for
-- confirmed bosses"): our skull (dist/icons.py), in the gold of an elite's
-- name, after the name. Confirmed is what rankOf calls a boss: the game's
-- own rank for it, or a boss fight of its name begun.
local SKULL = "  |T" .. MEDIA .. "micro_skull.tga:13:13:0:0:64:64:0:64:0:64:242:194:87|t"
local function bossMark(r) return rankOf(r) == "worldboss" and SKULL or "" end
B.BossMark = bossMark
-- A rare's mark (0.1.849, asked for: "add a star for rares in the list"):
-- our star in the pale blue of a rare's name, after the name. A rare elite
-- carries it too, after its gold name: gold says elite, the star says rare.
local STAR = "  |T" .. MEDIA .. "micro_star.tga:12:12:0:0:64:64:0:64:0:64:158:199:245|t"
local function isRare(rk) return rk == "rare" or rk == "rareelite" end
local function rankMark(r)
    local rk = rankOf(r)
    if rk == "worldboss" then return SKULL end
    if isRare(rk) then return STAR end
    return ""
end
B.RankMark = rankMark
-- WHICH CREATURES THE LIST SHOWS (0.1.849, asked for: "a rares filter"): a
-- dropdown beside the search box. Kept for the session only: a book that
-- opens on a handful of rares a week later looks like a book gone empty.
-- (0.1.875: "Non-hostile", the player's word: whoever you have talked to.
-- One known ONLY that way is in no other choice, the ranks included; a
-- search under "All creatures" finds it all the same, so "who sells
-- arrows" needs no choice made first.)
B.SHOWS = { { key = "all", label = "All creatures" }, { key = "rare", label = "Rares" },
            { key = "elite", label = "Elites" }, { key = "boss", label = "Bosses" },
            { key = "nonhostile", label = "Non-hostile" } }
local show = "all"
function B.Passes(r, which, searching)
    which = which or show
    if which == "nonhostile" then return NPC.Is(r) end
    if r.np then return which == "all" and searching == true end
    if which == "all" then return true end
    local rk = rankOf(r)
    if which == "rare" then return isRare(rk) end
    if which == "elite" then return rk == "elite" or rk == "rareelite" end
    if which == "boss" then return rk == "worldboss" end
    return true
end

-- The traits (0.1.592): what is true of a creature that a small picture
-- can say, each with a tooltip. The bestiary shows them as a strip of
-- round icons under its name, in place of rows of words.
local BLUE, GOLD, GREEN, GREY = { 0.45, 0.68, 1.00 }, { 0.95, 0.80, 0.35 }, { 0.45, 0.85, 0.50 }, { 0.62, 0.62, 0.68 }
local FOLK = { 0.62, 0.84, 0.92 } -- (a role's mark: vendor, trainer, flight master ...)
local DISPEL = { Poison = { "micro_dispel_poison.tga", { 0.45, 0.85, 0.40 } }, Disease = { "micro_dispel_disease.tga", { 0.80, 0.62, 0.35 } },
                 Curse = { "micro_dispel_curse.tga", { 0.72, 0.45, 0.95 } }, Magic = { "micro_dispel_magic.tga", { 0.45, 0.68, 1.00 } } }
local GATHER = { leather = { "Skinnable", "Its corpse can be skinned." }, herb = { "Herbs on its corpse", "Its corpse can be gathered with Herbalism." },
                 rock = { "Ore on its corpse", "Its corpse can be mined." }, bolts = { "Parts on its corpse", "Its corpse can be salvaged with Engineering." } }
local VERB = { Pacifies = "pacify", Banishes = "banish" } -- ("Stuns" gives "stun" by itself; these don't)
function B.Traits(id)
    local r = id and view(id)
    local t = {}
    if not r then return t end
    local function add(tex, c, title, text) t[#t + 1] = { tex = MEDIA .. tex, c = c, title = title, text = text } end
    if r.ag == 1 then add("micro_stat_melee.tga", RED, "Hostile", "Attacks you on sight.")
    elseif r.ag == 0 then add("micro_stat_melee.tga", GOLD, "Neutral", r.np and "Neither friend nor foe to you." or "Leaves you alone unless you attack it.")
    elseif r.ag == 2 then add("micro_character.tga", GREEN, "Friendly", "Friendly to you.") end
    -- (0.1.875: what it is to talk to, one mark each)
    for _, role in ipairs(NPC.Roles(r)) do add(role[3], role[1] == "quest" and GOLD or FOLK, role[2], role[4]) end
    local rk = rankOf(r)
    -- (0.1.849: a rare's emblem is the star of the list; a rare elite has both.)
    if isRare(rk) then add("micro_star.tga", RARE, "Rare", "A rare spawn: not often there.") end
    -- (0.1.1252: the rank's name alone. The player on 0.1.884's sentences under it: "it reads like AI really badly".)
    if rk == "worldboss" then add("micro_skull.tga", ELITE, "Boss")
    elseif rk == "rareelite" then add("micro_achievement.tga", ELITE, "Elite")
    elseif rk and rk ~= "rare" then add("micro_achievement.tga", ELITE, RANK[rk] or "Elite") end
    if r.mana or r.uc == "MAGE" then add("micro_stat_spell.tga", BLUE, "Caster", "Has mana and casts spells.")
    elseif r.uc == "PALADIN" then add("micro_stat_spell.tga", GREY, "Fighter with spells", "Fights hand to hand, with some mana to call on.") end
    local seenB = {}
    for _, line in ipairs(r.q or {}) do
        local b = B.BehaviorOf(line)
        if b and not seenB[b] then
            seenB[b] = true
            add(b[4] or "micro_eye.tga", GREY, b[2], b[3])
        end
    end
    local said = {} -- (abilities an icon has already spoken for)
    for name, kind in pairs(r.cc or {}) do
        local word = B.ControlWord(kind)
        local verb = VERB[word] or (not word:find(" ") and word:lower():gsub("s$", "")) or nil
        if kind == "UNKNOWN" then
            add("micro_stat_resist.tga", RED, "Disables you",
                "Can stun you, knock you down or otherwise take control of your character" .. (name ~= "?" and (" with " .. name) or "")
                .. ".")
        else
            add("micro_stat_resist.tga", RED, word, verb and ("Can " .. verb .. " you with " .. name .. ".") or (word .. ", with " .. name .. "."))
        end
        if name ~= "?" then said[name] = true end
    end
    local byKind = {}
    for name, kind in pairs(r.dbt or {}) do
        if DISPEL[kind] then
            byKind[kind] = byKind[kind] or {}
            table.insert(byKind[kind], name)
            said[name] = true
        end
    end
    for kind, list in pairs(byKind) do
        table.sort(list)
        local same = #list == 1 and list[1]:lower() == kind:lower()
        add(DISPEL[kind][1], DISPEL[kind][2], kind, "Can apply " .. (same and kind:lower() or (table.concat(list, ", ") .. " (" .. kind:lower() .. ")")) .. ".")
    end
    -- (Its attacks and abilities stood here too, each as the spell's own
    -- picture, 0.1.595. The player on that, 0.1.872: "the spell icon doesn't
    -- look natural alongside our custom behavior icons". They are rows of
    -- their own now, lower down: B.Abilities.)
    if r.tame then add("micro_class_hunter.tga", GREEN, "Tameable", "A hunter can tame it." .. (r.f and (" Family: " .. r.f .. ".") or ""))
    elseif r.t == "Beast" and r.f then add("micro_class_hunter.tga", GREY, "Likely tameable", "A beast of the " .. r.f .. " family.") end
    if r.sk and GATHER[r.sk] then add(r.sk == "leather" and "micro_skin.tga" or (r.sk == "rock" and "micro_node_ore.tga" or "micro_node.tga"), GOLD, GATHER[r.sk][1], GATHER[r.sk][2]) end
    if r.qs and next(r.qs) then
        local names = {}
        for q in pairs(r.qs) do names[#names + 1] = q end
        table.sort(names)
        add("micro_quest.tga", GOLD, "Quest target", "Counted for: " .. table.concat(names, ", ") .. ".")
    end
    if r.rep and next(r.rep) then
        local bits, gain = {}, false
        for f, n in pairs(r.rep) do bits[#bits + 1] = f .. " " .. (n > 0 and "+" or "") .. n; if n > 0 then gain = true end end
        table.sort(bits)
        add("micro_guild.tga", gain and GREEN or RED, "Reputation", "For a kill: " .. table.concat(bits, ", ") .. ".")
    end
    return t
end
-- Its attacks and abilities (0.1.873): what it was seen to cast, what hit
-- you, what it put on you. Rows under the loot, each with the spell's own
-- picture, as the loot's rows have the item's. Asked for: "another section
-- with rows at the bottom". What a row says at its end: how hard it has
-- hit you, else what kind of thing it puts on you.
function B.Abilities(id)
    local r = id and view(id)
    local out = {}
    if not r then return out end
    local names, list = {}, {}
    for name in pairs(r.c or {}) do names[name] = true end
    for name in pairs(r.hit or {}) do names[name] = true end
    for name in pairs(r.db or {}) do names[name] = true end
    for name in pairs(r.dbt or {}) do names[name] = true end
    for name in pairs(r.cc or {}) do if name ~= "?" then names[name] = true end end
    for name in pairs(names) do list[#list + 1] = name end
    table.sort(list, function(x, y) if (x == "Melee") ~= (y == "Melee") then return x == "Melee" end return x < y end)
    for _, name in ipairs(list) do
        local sid = (r.c and type(r.c[name]) == "number" and r.c[name]) or (r.db and type(r.db[name]) == "number" and r.db[name]) or nil
        local hit = r.hit and r.hit[name]
        local tex = name == "Melee" and MELEE_ICON or (sid and C_Spell and C_Spell.GetSpellTexture and call(C_Spell.GetSpellTexture, sid)) or nil
        local control = r.cc and r.cc[name]
        local kind = r.dbt and r.dbt[name]
        local bits = {}
        if control then bits[#bits + 1] = control == "UNKNOWN" and "Takes control of your character." or (B.ControlWord(control) .. ".") end
        if (r.db and r.db[name] ~= nil) or kind then
            bits[#bits + 1] = "Can apply " .. name .. (DISPEL[kind] and (" (" .. kind:lower() .. ")") or "") .. "."
        end
        if r.c and r.c[name] ~= nil and name ~= "Melee" then bits[#bits + 1] = "Seen using it." end
        if hit then bits[#bits + 1] = "Hardest hit on you: " .. hit .. "." end
        local says = hit and ("hits up to " .. hit) or (control and (control == "UNKNOWN" and "disables" or B.ControlWord(control):lower()))
            or (DISPEL[kind] and kind:lower()) or ((r.db and r.db[name] ~= nil) and "debuff") or ""
        if name ~= "Melee" or hit then
            out[#out + 1] = { name = name, icon = (str(tex) or plain(tex)) and tex or "Interface/Icons/INV_Misc_QuestionMark",
                              sid = name ~= "Melee" and sid or nil, says = says, text = table.concat(bits, " ") }
        end
    end
    return out
end
local function coins(c) return ns.Money(c) or "" end

local lootOpen = {} -- (creatures whose whole loot list is open: this session)
-- An item's name is only known once the game has fetched the item, which
-- it has not for things you looked at in another session (a dungeon's loot,
-- a day later, read "Item 6631": 0.1.648). One with no name yet is asked
-- for, once, and the page it is on is drawn again when the answer comes.
local itemWait, itemAsked = {}, {}
local function wantItem(item, id)
    itemWait[item] = id
    if not itemAsked[item] then
        itemAsked[item] = true
        local req = C_Item and C_Item.RequestLoadItemDataByID
        if req then pcall(req, item) end
    end
end
do
    local iw = CreateFrame("Frame")
    pcall(iw.RegisterEvent, iw, "GET_ITEM_INFO_RECEIVED")
    pcall(iw.RegisterEvent, iw, "ITEM_DATA_LOAD_RESULT") -- (0.1.928: what an asking by number is answered with)
    iw:SetScript("OnEvent", function(_, _, item)
        -- (0.1.928: the search waits for names too: B.Search.Arrived)
        if B.Search and B.Search.Arrived then pcall(B.Search.Arrived, item) end
        local id = type(item) == "number" and not secret(item) and itemWait[item]
        if id then
            itemWait[item] = nil
            changed(id)
        end
    end)
end
function B.Rows(rows, id, full)
    local r = id and view(id)
    if not r then
        rows[#rows + 1] = { kind = "stat", value = "",
            label = id and "Nothing yet: it fills in as you meet it" or "Nothing is kept for this one" }
        return rows
    end
    if full then
        -- (Type, rank and disposition are in the header line and the icons.)
        head(rows, "About", "micro_character.tga")
        if r.f then stat(rows, "Family", r.f) end
        if r.lo then stat(rows, levelLabel(r), levels(r)) end
    elseif r.lo then
        stat(rows, levelLabel(r), levels(r))
    end
    if r.shared and not r.met then
        rows[#rows + 1] = { kind = "stat", label = "Met by you", value = "not yet", color = T.textDim }
    elseif not (r.np and not r.k) then -- (one you only talk to has no kills to count)
        stat(rows, "Kills", string.format("%d", r.k or 0))
    end
    if r.kd then stat(rows, "Killed you", string.format("%d", r.kd), RED) end
    -- health, by level
    -- Health, on one line (0.1.586, as asked):
    --   "~345"     still being worked out: a figure, or "~307-345", from
    --              too few samples to stand on;
    --   "307-345"  settled: every level it comes in has a figure that has
    --              come up at least SURE times (or that the game gave outright),
    --              lowest level's to highest's; one level, one number.
    -- The tooltip has each level's figure and how often it has come up.
    -- COPIED ELSEWHERE (2026-12-22, the Curios thread's word): Arena.lua
    -- AR.HealthSettled decides "health settled" by this same rule, on the
    -- record it reads through B.view(id): lo and hi there, and for every
    -- level between them hp[l], or he[l] with hn[l] >= 3. Before SURE or the
    -- rule below changes, or lo / hi / hp / he / hn are renamed: tell the
    -- Curios thread (through the player), or the two will say different things.
    do
        local SURE = 3
        local function big(n) return BreakUpLargeNumbers and BreakUpLargeNumbers(n) or tostring(n) end
        local by, lv = {}, {}
        for l, h in pairs(r.he or {}) do by[l] = { h = h, n = r.hn and r.hn[l] or 1 } end
        for l, h in pairs(r.hp or {}) do by[l] = { h = h, n = SURE, exact = true } end
        local leveled = false
        for l in pairs(by) do if l > 0 then leveled = true end end
        if leveled then by[0] = nil end -- (a sample whose level is not known: only when there is nothing else)
        for l in pairs(by) do lv[#lv + 1] = l end
        table.sort(lv)
        if #lv == 0 and r.np then
            -- (0.1.883, the player: "if Health is not discoverable, let's
            -- remove it from NPCs". One never seen attackable is never
            -- killed, and health is only learned from a kill: no row.)
        elseif #lv == 0 then
            rows[#rows + 1] = { kind = "stat", label = "Health", value = "not learned yet", color = T.textDim,
                tooltip = function(tip)
                    tip:SetText("Health", 1, 1, 1)
                    tip:AddLine("The game hides a creature's health from addons. It is worked out from the damage it takes when you kill one.",
                        0.86, 0.86, 0.89, true)
                    if not r.t and not r.uc then
                        tip:AddLine(" ")
                        tip:AddLine("In a group it is worked out from everyone's damage, in a fight where nothing else dies: for a boss, the next time you kill it.",
                            0.6, 0.6, 0.65, true)
                    end
                end }
        else
            local lowest, highest
            for _, l in ipairs(lv) do
                local h = by[l].h
                if not lowest or h < lowest then lowest = h end
                if not highest or h > highest then highest = h end
            end
            -- settled: a sure figure for every level from its lowest to its highest
            local settled = r.lo ~= nil
            if settled then
                for l = r.lo, r.hi do
                    if not (by[l] and by[l].n >= SURE) then settled = false break end
                end
            end
            if settled then
                lowest, highest = by[r.lo].h, by[r.hi].h
                if lowest > highest then lowest, highest = highest, lowest end
            end
            local value = (settled and "" or "~") .. (lowest == highest and big(lowest) or (big(lowest) .. "-" .. big(highest)))
            rows[#rows + 1] = { kind = "stat", label = "Health", value = value, color = settled and T.text or T.textDim,
                tooltip = function(tip)
                    tip:SetText("Health", 1, 1, 1)
                    for _, l in ipairs(lv) do
                        local e = by[l]
                        tip:AddDoubleLine(l > 0 and ("Level " .. l) or "Level not known", big(e.h)
                            .. (e.exact and "" or ("   from " .. e.n .. (e.n == 1 and " kill" or " kills"))),
                            0.86, 0.86, 0.89, 1, 1, 1)
                    end
                    tip:AddLine(" ")
                    tip:AddLine(settled and "Settled: every level it comes in has a figure from three kills or more."
                        or "Still being worked out (~): it settles once every level it comes in has a figure from three kills.",
                        0.6, 0.6, 0.65, true)
                    tip:AddLine("The game hides a creature's health from addons: these are worked out from the damage it took to kill one.",
                        0.6, 0.6, 0.65, true)
                end }
        end
    end
    -- Where it stands and what it sells (0.1.875): of one you have talked
    -- to. A place is a row to click: the map's pin goes there and the map
    -- opens; again, and the pin is taken away. Newest place first.
    -- (0.1.883, the player: "Found In and Where seem redundant". A place
    -- now says its zone after its name, and the zones a place has named
    -- are not listed again; a zone with no place on file is a line at the
    -- end of "Where". "Found in" stays for what has no place at all.)
    local placed
    if type(r.at) == "table" and #r.at > 0 then
        placed = {}
        head(rows, "Where", "micro_pointer.tga")
        for i = #r.at, 1, -1 do
            local p = r.at[i]
            local label, xy, map = NPC.PlaceWords(p)
            local on = NPC.IsPinned(p)
            placed[label] = true
            if map then placed[map] = true end
            local shown = (map and map ~= label) and (label .. "   |cff9a9aa5" .. map .. "|r") or label
            rows[#rows + 1] = { kind = "stat", label = shown, labelColor = on and T.accent or T.text,
                value = on and (xy .. "   pinned") or xy, color = T.textDim,
                onClick = function() NPC.Pin(p, r.n); B:Refresh() end,
                tooltip = function(tip)
                    tip:SetText(label, 1, 1, 1)
                    if map and map ~= label then tip:AddLine(map, 0.86, 0.86, 0.89) end
                    tip:AddLine(xy, 0.86, 0.86, 0.89)
                    tip:AddLine(" ")
                    tip:AddLine(on and "Click to take the pin off the map."
                        or "Click to pin this place on the map and open the map there. It takes the place of a map pin of your own.",
                        0.6, 0.6, 0.65, true)
                    tip:AddLine("Kept from where you stood when you talked to it.", 0.6, 0.6, 0.65, true)
                end }
        end
        if full and r.z then
            local zs = {}
            for z in pairs(r.z) do if not placed[z] then zs[#zs + 1] = z end end
            table.sort(zs)
            for _, z in ipairs(zs) do
                rows[#rows + 1] = { kind = "stat", label = z, labelColor = T.text, value = r.z[z] ~= true and "dungeon" or "", color = T.textDim }
            end
        end
    end
    local sells = NPC.Sells(r)
    if #sells > 0 then
        head(rows, "Sells   (" .. (r.vn or #sells) .. ")", "micro_store.tga")
        local open = NPC.open[id] == true
        local few = #sells <= NPC.SHOWN + 2
        local shownN = (open or few) and #sells or NPC.SHOWN
        for i = 1, shownN do
            local it = sells[i]
            local _, link = nil, nil
            if C_Item and C_Item.GetItemInfo then _, link = call(C_Item.GetItemInfo, it.id) end
            if not str(link) then wantItem(it.id, id) end
            local icon = C_Item and C_Item.GetItemIconByID and call(C_Item.GetItemIconByID, it.id)
            local value = it.other and "other cost" or coins(it.price)
            local paid, paidLong = nil, nil
            if it.other and it.cost then paid, paidLong = NPC.CostWords(it.cost) end
            if paid then value = ((it.price or 0) > 0 and (coins(it.price) .. "  ") or "") .. paid end
            if it.limited then value = "|cff9a9aa5limited|r   " .. value end
            rows[#rows + 1] = { kind = "stat", label = str(link) and link or "|cff6e6e78...|r", labelColor = T.text,
                icon = icon, value = value, color = (it.other and not paid) and T.textDim or nil,
                tooltip = function(tip)
                    pcall(tip.SetHyperlink, tip, "item:" .. it.id)
                    tip:AddLine(" ")
                    if it.limited then tip:AddLine("In limited supply: it can be sold out.", 0.95, 0.80, 0.35, true) end
                    if paidLong then tip:AddLine("Paid for with " .. paidLong .. ".", 0.95, 0.80, 0.35, true)
                    elseif it.other then tip:AddLine("Paid for with something other than coin.", 0.95, 0.80, 0.35, true) end
                    tip:AddLine(NPC.Ago(r.vt), 0.6, 0.6, 0.65, true)
                    tip:Show()
                end }
        end
        if not few then
            rows[#rows + 1] = { kind = "stat", value = "", labelColor = T.textDim, indent = 14, folded = not open,
                label = open and ("Show only the first " .. NPC.SHOWN) or ((#sells - shownN) .. " more"),
                onClick = function() NPC.open[id] = not open; changed(id) end }
        end
        if r.vn and (open or few) then
            rows[#rows + 1] = { kind = "stat", value = "", labelColor = T.textDim, indent = 14,
                label = "The first " .. #sells .. " of " .. r.vn .. " are kept" }
        end
    end
    -- (What it does was a section of rows here, "Attacks and abilities":
    -- each is an icon in the strip now, 0.1.595.)
    if (r.l and next(r.l)) or (r.d and next(r.d)) or r.cn then
        -- (Out of kills, where those were counted: a corpse with nothing
        -- on it can't be opened, so corpses looted alone runs high. A kill
        -- you walked away from without looting counts as nothing found.)
        local looted = r.ln or 0
        local ln = math.max(looted, r.lk or 0)
        -- The coin it carries, on the heading itself (0.1.598: it was a row,
        -- "Coin per kill"): an average, so "~"; what it is, on hover.
        local base = r.cb or ln
        local coin = r.cn and base > 0 and coins(r.cn / base) or nil
        -- (Out of corpses, said as such, where there were more kills than
        -- that: kills in a group, whose corpses were mostly not yours to open.)
        local one, many = "kill", "kills"
        if looted > 0 and (r.k or 0) > ln then one, many = "corpse", "corpses" end
        head(rows, (ln > 0 and ("Loot   (" .. ln .. " " .. (ln == 1 and one or many) .. ")") or "Loot")
            .. (coin and ("     |cffeeeef2~" .. coin .. "|r") or ""), "micro_journal.tga")
        if coin then
            rows[#rows].tooltip = function(tip)
                tip:SetText("Coin", 1, 1, 1)
                tip:AddLine("About " .. coin .. " on each one (averaged over " .. base .. " " .. (base == 1 and one or many) .. ").", 0.86, 0.86, 0.89, true)
            end
        end
        -- (A row "Nothing on it  50%" stood here: not wanted, 0.1.605. Each
        -- item's rate is out of kills already, empty corpses included.)
        local ids = {}
        for item in pairs(r.l or {}) do ids[#ids + 1] = item end
        for item in pairs(r.d or {}) do if not (r.l and r.l[item]) then ids[#ids + 1] = item end end
        local function share(item) return r.l and r.l[item] or -1 end
        table.sort(ids, function(a, b) if share(a) ~= share(b) then return share(a) > share(b) end return a < b end)
        -- The list is kept short (0.1.591): a rare or a boss shows
        -- everything it has dropped; any other shows what drops at least
        -- one time in five, and quest items, with the rest folded under
        -- one row that opens. (0.1.873: an ELITE was shown whole too, and
        -- an elite's page of eight kills listed every grey at 11%. The
        -- player: "i thought we were only showing loot over a certain drop
        -- rate, and collapsing the rest?" An elite is cut like any other
        -- now; a rare's and a boss's drops are what their page is for.)
        local COMMON = 0.20 -- (was 0.30)
        local lootRank = rankOf(r)
        local keeps = lootRank == "worldboss" or isRare(lootRank)
        local whole = keeps or lootOpen[id] == true
        local all, folded = ids, 0
        ids = {}
        for _, item in ipairs(all) do
            local n = r.l and r.l[item]
            local common = n and ln > 0 and n / ln >= COMMON
            local quest = false
            if not common and not whole and C_Item and C_Item.GetItemInfoInstant then
                local _, _, _, _, _, classID = call(C_Item.GetItemInfoInstant, item)
                quest = classID == 12
            end
            if whole or common or quest then ids[#ids + 1] = item else folded = folded + 1 end
        end
        for _, item in ipairs(ids) do
            local _, link = nil, nil
            if C_Item and C_Item.GetItemInfo then _, link = call(C_Item.GetItemInfo, item) end
            if not str(link) then wantItem(item, id) end
            local icon = C_Item and C_Item.GetItemIconByID and call(C_Item.GetItemIconByID, item)
            local n = r.l and r.l[item]
            local value, color
            if n and ln > 0 then
                value = string.format("%d%%", math.floor(n / ln * 100 + 0.5)) -- (the counts are in the tooltip)
            else
                value, color = "seen" .. (r.d and (r.d[item] or 0) > 1 and (" x" .. r.d[item]) or ""), T.textDim
            end
            -- (a quest item: marked as one, 0.1.594: "!" before the rate, in the quest gold)
            local isQuest = false
            if C_Item and C_Item.GetItemInfoInstant then
                local _, _, _, _, _, classID = call(C_Item.GetItemInfoInstant, item)
                isQuest = classID == 12
            end
            if isQuest then value = "|cfff2cc59Quest|r   " .. value end
            rows[#rows + 1] = { kind = "stat", label = str(link) and link or "|cff6e6e78...|r", -- (0.1.654: was "Item 1234" for the moment the game takes to name it)
                labelColor = T.text, icon = icon, value = value, color = color,
                tooltip = function(tip)
                    pcall(tip.SetHyperlink, tip, "item:" .. item)
                    tip:AddLine(" ")
                    if isQuest then tip:AddLine("A quest item: it only drops while you are on its quest.", 0.95, 0.80, 0.35, true) end
                    if n and ln > 0 then
                        tip:AddLine(string.format("On %d of %d %s%s.", n, ln, many, r.shared and ", yours and other players'" or ""), 0.6, 0.6, 0.65, true)
                        if ln < 20 then tip:AddLine("Few " .. many .. " so far: the rate will settle.", 0.6, 0.6, 0.65, true) end
                    else
                        tip:AddLine("Seen before corpses were counted: no rate yet.", 0.6, 0.6, 0.65, true)
                    end
                    tip:Show()
                end }
        end
        if folded > 0 or (lootOpen[id] and not keeps and #all > 0) then
            local open = lootOpen[id] == true
            rows[#rows + 1] = { kind = "stat", value = "", labelColor = T.textDim,
                label = open and "Show only the common drops" or (folded .. (folded == 1 and " rarer drop" or " rarer drops") .. " (under 20%)"),
                folded = not open, indent = 14,
                onClick = function() lootOpen[id] = not open; changed(id) end }
        end
    end
    local abilities = B.Abilities(id)
    if #abilities > 0 then
        head(rows, "Abilities", "micro_stat_spell.tga")
        for _, ab in ipairs(abilities) do
            rows[#rows + 1] = { kind = "stat", icon = ab.icon, label = ab.name, labelColor = T.text, value = ab.says, color = T.textDim,
                tooltip = function(tip)
                    if not (ab.sid and pcall(tip.SetSpellByID, tip, ab.sid)) then
                        tip:SetText(ab.name, 1, 1, 1)
                    elseif ab.text ~= "" then
                        tip:AddLine(" ")
                    end
                    if ab.text ~= "" then tip:AddLine(ab.text, 0.86, 0.86, 0.89, true) end
                    tip:Show()
                end }
        end
    end
    -- what it does, then what it says (an emote that is a known behavior
    -- is listed as that, once)
    local does, says = {}, {}
    for _, line in ipairs(r.q or {}) do
        local b = behaviorOf(line)
        if b then
            if not does[b] then does[b] = line; does[#does + 1] = b end
        else
            says[#says + 1] = line
        end
    end
    if #says > 0 then
        head(rows, "Says", "micro_chat.tga")
        local me = call(UnitName, "player")
        local own = QT.Own(me) -- (0.1.931: the brackets hold your own words)
        for _, line in ipairs(QT.Fold(says)) do
            local said = QT.Show(line.t, me)
            local shown = QT.Vars(line.t, QT.Tint(), own)
            local toYou = shown ~= line.t
            if r.n then
                said = said:gsub("%%s", (r.n:gsub("%%", "%%%%")))
                shown = shown:gsub("%%s", (r.n:gsub("%%", "%%%%")))
            end
            local how = line.k == "yell" and "Yells" or (line.k == "emote" and "Emote") or "Says"
            rows[#rows + 1] = { kind = "stat", wide = true, value = "",
                label = line.k == "emote" and shown or ("\"" .. shown .. "\""),
                labelColor = line.u and T.textDim or T.text,
                tooltip = function(tip)
                    tip:SetText(how .. (line.l and (", in " .. line.l) or ""), 1, 1, 1)
                    tip:AddLine(said, 0.86, 0.86, 0.89, true)
                    if toYou then
                        tip:AddLine(" ")
                        tip:AddLine("The words in brackets are your own: they change with whoever it is said to.", 0.6, 0.6, 0.65, true)
                    end
                    if line.u then
                        tip:AddLine(" ")
                        tip:AddLine("You don't speak " .. (line.l or "this language") .. ": this is how it sounded to you. "
                            .. "It is replaced with the real words when you hear this creature after learning the language.",
                            0.6, 0.6, 0.65, true)
                    end
                end }
        end
    end
    if full and not placed and r.z and next(r.z) then
        head(rows, "Found in", "micro_journal.tga")
        local zs = {}
        for z in pairs(r.z) do zs[#zs + 1] = z end
        table.sort(zs)
        for _, z in ipairs(zs) do
            rows[#rows + 1] = { kind = "stat", label = z, labelColor = T.text, value = r.z[z] ~= true and "dungeon" or "", color = T.textDim }
        end
    end
    return rows
end

-- ── The window ────────────────────────────────────────────────────────────
-- The header band; on the left every creature known, under the zones it
-- was met in (the zone you are in is open, the rest fold); on the right
-- the one picked: what it looks like, where the game will draw it, and
-- what is known.
local PAGE_TOP = (ns.SHELL_H or 92) + 14
local LIST_W, CARD_W, ROW_H = 300, 372, 22
local LIST_ROWS = 20
local LIST_H = LIST_ROWS * ROW_H
local MODEL_H = 154
local W, H = 14 + LIST_W + 10 + CARD_W + 14, PAGE_TOP + LIST_H + 12 + 14
local ELSEWHERE = "Met before zones were kept"
local win, picked, stale
-- Search (0.1.568): every word typed must be found somewhere in what is
-- known of the creature: its name, type and family, rank, disposition, the
-- zones, its attacks, what it says, what it drops. A number is a level
-- (12 finds everything whose range takes in 12; 14-18 everything that
-- overlaps that). The text searched is put together once for a record
-- and thrown away when the record changes.
local query, hay = "", {}
local openNames = {} -- (names with several forms that are open in the list: this session)
-- WORDS OF ONE THING ARE FOUND IN ONE THING (0.1.906). Seen with a picture:
-- "light hide" found a creature that drops Light Feather and Deviate Hide.
-- The rule was "every word somewhere in what is known", over one long
-- text. What is known is now kept as PIECES, each of a kind: the name; what
-- it is (type, family, rank, disposition, title); a place; a thing (a
-- drop, a vendor's ware); something it does (a cast, a debuff, a hit, a
-- disable); a mark on its page; a line it says; a quest; a reputation.
-- Words may still be spread over kinds ("elite beast", "wailing coiler",
-- "serpent feather"), but the words that fall to one kind must all stand
-- in ONE piece of it: two words of a thing's name in one thing. A word
-- found in several kinds is tried in each (S.Together).
local S = {}
B.Search = S
-- A NAME THE GAME HAS NOT FETCHED YET (0.1.928). Seen on 0.1.926: "light
-- hide wasn't showing up as any results. i had to find the bear, expand the
-- <20% list, and then the search results started working". Read: a drop's
-- name is asked of the game as the text is put together, and the game
-- knows an item's name only once it has fetched the item this session. A
-- drop with no name yet was left out and the text KEPT without it, and
-- nothing asked the game for it; a page's loot list does ask (wantItem),
-- which is why opening the list mended the search. Now a thing with no
-- name yet is asked for (S.BATCH at a time, every S.PACE seconds: a whole
-- book can be some thousands of things), the text of a creature that waits
-- for a name is not kept, and when the name comes that creature's text is
-- thrown away and the list drawn again (at most every S.SETTLE seconds).
-- A thing the game answers for and still does not name, and one not
-- answered for S.GIVEUP seconds, is no longer waited for.
-- S.asked[item]: nil = never; "q" = waiting its turn; a number = when the
-- game was asked; "no" = no way to ask; true = the game has answered.
S.asked, S.wait, S.queue = {}, {}, {}
S.GIVEUP, S.BATCH, S.PACE, S.SETTLE = 10, 40, 0.05, 0.25
function S.Note(what) diag("bestsearch", what) end
function S.Pump()
    S.pumping = false
    local req = C_Item and C_Item.RequestLoadItemDataByID
    local now = GetTime and GetTime() or 0
    local n = 0
    while S.queue[1] and n < S.BATCH do
        local item = table.remove(S.queue)
        if S.asked[item] == "q" then
            S.asked[item] = now
            if req then pcall(req, item) end
            n = n + 1
        end
    end
    if S.queue[1] then
        if C_Timer and C_Timer.After then
            S.pumping = true
            C_Timer.After(S.PACE, S.Pump)
        else
            return S.Pump()
        end
    end
end
-- A thing with no name: is its name still to come? (true = do not keep
-- the text yet.) id: the creature whose text wants it.
function S.Want(item, id, now)
    if not plain(item) then return false end
    local a = S.asked[item]
    if a == true then
        if not S.nameless then S.nameless = {} end
        if not S.nameless[item] then
            S.nameless[item] = true
            S.Note("a thing the game answered for and still does not name")
        end
        return false
    end
    local w = S.wait[item]
    if not w then w = {}; S.wait[item] = w end
    w[id] = true -- (a name that comes late, after the giving up too, still mends this creature's text)
    if a == nil then
        if not (C_Item and C_Item.RequestLoadItemDataByID) then
            S.asked[item] = "no"
            S.Note("a name not fetched: no way to ask for it")
            return false
        end
        S.asked[item] = "q"
        S.queue[#S.queue + 1] = item
        S.Note("a name not fetched: asked for")
        if not S.pumping then
            if C_Timer and C_Timer.After then
                S.pumping = true
                C_Timer.After(0, S.Pump)
            else
                S.Pump()
            end
        end
        return true
    end
    if a == "no" then return false end
    if a == "q" then return true end
    if now - a < S.GIVEUP then return true end
    if not S.gaveUp then S.gaveUp = {} end
    if not S.gaveUp[item] then
        S.gaveUp[item] = true
        S.Note("a name asked for and not answered in " .. S.GIVEUP .. " s: no longer waited for")
    end
    return false
end
-- The game has answered for a thing (either of its two events).
function S.Arrived(item)
    if not plain(item) then return end
    local w = S.wait[item]
    if not w then return end
    S.wait[item] = nil
    S.asked[item] = true
    for id in pairs(w) do hay[id] = nil end
    S.Note("a name came after the asking")
    S.Again()
end
-- The list drawn again, if a search is on: once for all that came in
-- S.SETTLE seconds.
function S.Again()
    if query == "" or S.pending then return end
    if not (C_Timer and C_Timer.After) then B:Refresh() return end
    S.pending = true
    C_Timer.After(S.SETTLE, function()
        S.pending = false
        if query ~= "" then B:Refresh() end
    end)
end
local function piece(h, kind, text)
    if str(text) and text ~= "" then h[#h + 1] = { c = kind, t = text:lower() } end
end
local function haystack(id, r)
    local h = hay[id]
    if h then return h end
    h = {}
    local rk = rankOf(r)
    piece(h, "name", r.n)
    piece(h, "is", r.t); piece(h, "is", r.f); piece(h, "is", rk and RANK[rk] or nil)
    piece(h, "is", r.ag == 1 and "hostile" or (r.ag == 0 and "neutral" or nil))
    piece(h, "is", r.sub); piece(h, "is", NPC.Is(r) and "non-hostile npc" or nil)
    -- (0.1.875: where it stands, and what a vendor sells by name, so the
    -- search answers "who sells this". A name the game has not fetched yet
    -- leaves the text unkept, to be put together again at the next look.)
    local missing = false
    local now = GetTime and GetTime() or 0
    for _, p in ipairs(type(r.at) == "table" and r.at or {}) do piece(h, "place", p.s) end
    for _, it in ipairs(NPC.Sells(r)) do
        local name = C_Item and C_Item.GetItemNameByID and call(C_Item.GetItemNameByID, it.id)
        if str(name) then piece(h, "thing", name) elseif S.Want(it.id, id, now) then missing = true end
    end
    for z, kind in pairs(r.z or {}) do
        piece(h, "place", str(z) and (kind ~= true and (z .. " dungeon") or z) or nil)
    end
    for name in pairs(r.c or {}) do piece(h, "does", name) end
    for name in pairs(r.db or {}) do
        local kind = type(r.dbt) == "table" and r.dbt[name]
        piece(h, "does", str(name) and (str(kind) and (name .. " " .. kind) or name) or nil)
    end
    for name, kind in pairs(r.dbt or {}) do
        if not (type(r.db) == "table" and r.db[name]) then piece(h, "does", kind) end
    end
    for _, tr in ipairs(B.Traits(id)) do piece(h, "mark", tr.title) end
    for q in pairs(r.qs or {}) do piece(h, "quest", q) end
    for f in pairs(r.rep or {}) do piece(h, "rep", f) end
    for name, kind in pairs(r.cc or {}) do
        local word = CONTROL[kind] or kind
        piece(h, "does", str(name) and (str(word) and (name .. " " .. word) or name) or nil)
    end
    for name in pairs(r.hit or {}) do piece(h, "does", name) end
    for _, line in ipairs(r.q or {}) do
        piece(h, "says", line.t)
        local b = behaviorOf(line)
        if b then piece(h, "mark", b[2]) end
    end
    local drops = {}
    for item in pairs(r.d or {}) do drops[item] = true end
    for item in pairs(r.l or {}) do drops[item] = true end
    for item in pairs(drops) do
        local name = C_Item and C_Item.GetItemNameByID and call(C_Item.GetItemNameByID, item)
        -- (0.1.928: one with no name yet is asked for, and the text not kept)
        if str(name) then piece(h, "thing", name) elseif S.Want(item, id, now) then missing = true end
    end
    local all = {}
    for i, p in ipairs(h) do all[i] = p.t end
    h.all = table.concat(all, "\n")
    if not missing then hay[id] = h end
    return h
end
-- Can every word be given a kind, so that the words of one kind all stand
-- in one piece of it? pieces: { { c = kind, t = lower text }, ... }.
function S.Together(pieces, words)
    local n = #words
    if n == 0 then return true end
    -- (per word and kind: the pieces it stands in)
    local found = {}
    for i = 1, n do
        local f, any = {}, false
        for k, p in ipairs(pieces) do
            if p.t:find(words[i], 1, true) then
                f[p.c] = f[p.c] or {}
                f[p.c][k] = true
                any = true
            end
        end
        if not any then return false end
        found[i] = f
    end
    if n == 1 then return true end
    local held = {} -- (kind -> the pieces every word given to it so far stands in)
    local function give(i)
        if i > n then return true end
        for kind, set in pairs(found[i]) do
            local was = held[kind]
            local now, some = set, true
            if was then
                now, some = {}, false
                for k in pairs(set) do
                    if was[k] then now[k] = true; some = true end
                end
            end
            if some then
                held[kind] = now
                if give(i + 1) then return true end
                held[kind] = was
            end
        end
        return false
    end
    return give(1)
end
-- THE SECOND REPORT (0.1.909): "light hide" still found the Deviate Coiler
-- on 0.1.907. Read in the saved book, not guessed: it drops Light Feather
-- (a thing) and is wanted for the quest "Deviate Hides" (a quest), and
-- words may be spread over kinds. No rule about kinds mends that without
-- breaking "elite beast" or "wailing coiler". So a find has a GRADE: 2
-- when every word stands in ONE piece (close: the words belong together),
-- 1 when they are only spread over pieces (S.Together). The list shows the
-- close finds alone whenever there is one (S.Best), and the spread ones
-- only when nothing is close.
function S.Grade(pieces, words)
    if #words < 2 then return 2 end
    for _, p in ipairs(pieces) do
        local all = true
        for _, w in ipairs(words) do
            if not p.t:find(w, 1, true) then all = false break end
        end
        if all then return 2 end
    end
    return S.Together(pieces, words) and 1 or nil
end
-- Of what was found (a list of { id =, grade = }): the close finds if
-- there is one, else everything.
function S.Best(list)
    local close = {}
    for _, e in ipairs(list) do
        if e.grade == 2 then close[#close + 1] = e end
    end
    return #close > 0 and close or list
end
-- false, or the find's grade.
local function matches(id, r, words)
    local h, text
    for _, w in ipairs(words) do
        local a, b = w:match("^(%d+)%-(%d+)$")
        local n = tonumber(w)
        if a then
            a, b = tonumber(a), tonumber(b)
            if not (r.lo and r.hi >= math.min(a, b) and r.lo <= math.max(a, b)) then return false end
        elseif n then
            if not (r.lo and n >= r.lo and n <= r.hi) then return false end
        else
            h = h or haystack(id, r)
            -- (the quick no: a word that is nowhere at all)
            if not h.all:find(w, 1, true) then return false end
            text = text or {}
            text[#text + 1] = w
        end
    end
    if text and #text > 1 then return S.Grade(h, text) or false end
    return 2
end

local function card(parent, w, h)
    local f = CreateFrame("Frame", nil, parent)
    f:SetSize(w, h)
    ns.RoundedRect(f, -6, 0, 10, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(f, -5, 1, 9, 0.085, 0.085, 0.095, 1)
    return f
end

-- (What a row says at its end: a creature's levels; of one you talk to,
-- what it is, "Innkeeper". 0.1.875)
local function rowValue(r)
    if r.np or show == "nonhostile" then
        local word = NPC.Word(r)
        if word then return word end
    end
    return levels(r) or ""
end
local function listData()
    local d = {}
    local all = MinimalUIDB and MinimalUIDB.bestiary or {}
    -- (A dungeon has a heading of its own, apart from a zone of the same
    -- name: the Ruins of Lordaeron are both.)
    local DUNGEON = "  (dungeon)"
    local here, hereKind = placeNow()
    if here and hereKind then here = here .. DUNGEON end
    local zones, total, kills, found, folk = {}, 0, 0, 0, 0
    local words
    if query ~= "" then
        words = {}
        for w in query:gmatch("%S+") do words[#words + 1] = w end
    end
    local ids, hits = {}, {}
    for id in pairs(all) do ids[id] = true end
    for id in pairs(SH.r) do ids[id] = true end
    for id in pairs(ids) do
        local r = view(id) or {}
        -- (0.1.875: one you only talk to is no kind of creature met: it is
        -- counted with the non-hostile.)
        if r.n and not r.np then
            total = total + 1
            kills = kills + (r.k or 0)
        end
        if r.n and NPC.Is(r) then folk = folk + 1 end
        local grade = r.n and B.Passes(r, nil, words ~= nil) and (not words or matches(id, r, words))
        if grade then hits[#hits + 1] = { id = id, grade = grade, z = r.z } end
    end
    -- (0.1.909: where some find has the words together, only such are shown)
    for _, e in ipairs(words and S.Best(hits) or hits) do
        local id = e.id
        found = found + 1
        if e.z and next(e.z) then
            for z, kind in pairs(e.z) do
                if kind ~= true then z = z .. DUNGEON end
                zones[z] = zones[z] or {}; table.insert(zones[z], id)
            end
        else
            zones[ELSEWHERE] = zones[ELSEWHERE] or {}; table.insert(zones[ELSEWHERE], id)
        end
    end
    local names = {}
    for z in pairs(zones) do names[#names + 1] = z end
    local function rank(z) return z == here and 0 or (z == ELSEWHERE and 2 or 1) end
    table.sort(names, function(a, b) if rank(a) ~= rank(b) then return rank(a) < rank(b) end return a < b end)
    for _, z in ipairs(names) do
        local col = B.db.collapsed[z]
        if col == nil then col = z ~= here end
        if words or show ~= "all" then col = false end -- (a search, or a filter, shows what it found)
        local shownName = z
        if z:sub(-#DUNGEON) == DUNGEON then shownName = z:sub(1, -#DUNGEON - 1) .. "   |cff7d7d88dungeon|r" end
        table.insert(d, { kind = "header", text = shownName .. "   |cff7d7d88" .. #zones[z] .. "|r", collapsed = col,
            onClick = function() B.db.collapsed[z] = not col; B:Refresh() end })
        if not col then
            local ids = zones[z]
            -- (by the lowest level of the name, so its forms sit together)
            local nameLow = {}
            for _, id in ipairs(ids) do
                local v = view(id)
                if v.lo and (not nameLow[v.n] or v.lo < nameLow[v.n]) then nameLow[v.n] = v.lo end
            end
            table.sort(ids, function(a, b)
                local ra, rb = view(a), view(b)
                if ra.n == rb.n then
                    if (ra.lo or 0) ~= (rb.lo or 0) then return (ra.lo or 0) < (rb.lo or 0) end
                    return a < b
                end
                local la, lb = nameLow[ra.n] or 0, nameLow[rb.n] or 0
                if la ~= lb then return la < lb end
                return ra.n < rb.n
            end)
            -- Creatures of one name that are not one creature (a Southsea
            -- Brigand is a gnoll here, a troll there: each its own kind
            -- to the game, with its own look) go under one row that
            -- opens. Shut, it stands for the first; open, each is a row.
            local function color(r, on)
                local rk = rankOf(r)
                return on and T.accent or (r.shared and not r.met and T.textDim)
                    or ((rk == "elite" or rk == "worldboss" or rk == "rareelite") and ELITE)
                    or (rk == "rare" and RARE) or T.text
            end
            local i = 1
            while i <= #ids do
                local id = ids[i]
                local r = view(id)
                local j = i
                while ids[j + 1] and view(ids[j + 1]).n == r.n do j = j + 1 end
                if j == i then
                    local nl = 0
                    for _ in pairs(r.dsp or {}) do nl = nl + 1 end
                    table.insert(d, { kind = "stat", label = r.n .. rankMark(r) .. (nl > 1 and ("   |cff7d7d88" .. nl .. " forms|r") or ""),
                        labelColor = color(r, id == picked), indent = 10,
                        value = rowValue(r), color = T.textDim,
                        onClick = function() B:Pick(id) end })
                else
                    local key = z .. "\n" .. r.n
                    local isOpen = words ~= nil or openNames[key] == true
                    local lo, hi, has, sameType = nil, nil, false, true
                    for k = i, j do
                        local v = view(ids[k])
                        if v.lo and (not lo or v.lo < lo) then lo = v.lo end
                        if v.hi and (not hi or v.hi > hi) then hi = v.hi end
                        if ids[k] == picked then has = true end
                        if (v.f or v.t) ~= (r.f or r.t) then sameType = false end
                    end
                    -- (the mark of the first form that has one: a name
                    -- with a rare among its forms shows the star shut)
                    local mark = ""
                    for k = i, j do
                        if mark == "" then mark = rankMark(view(ids[k])) end
                    end
                    table.insert(d, { kind = "stat", label = r.n .. mark .. "   |cff7d7d88" .. (j - i + 1) .. " forms|r",
                        labelColor = color(r, has and not isOpen), indent = 10, folded = not isOpen,
                        value = lo and (lo == hi and tostring(lo) or (lo .. "-" .. hi)) or "", color = T.textDim,
                        onClick = function()
                            openNames[key] = not isOpen
                            if not isOpen and not has then B:Pick(id) else B:Refresh() end
                        end })
                    if isOpen then
                        for k = i, j do
                            local vid = ids[k]
                            local v = view(vid)
                            local what = not sameType and (v.f or v.t) or nil
                            table.insert(d, { kind = "stat", label = "Form " .. (k - i + 1) .. rankMark(v) .. (what and ("   |cff7d7d88" .. what .. "|r") or ""),
                                labelColor = color(v, vid == picked), indent = 24,
                                value = rowValue(v), color = T.textDim,
                                onClick = function() B:Pick(vid) end })
                        end
                    end
                end
                i = j + 1
            end
        end
    end
    return d, total, kills, (words or show ~= "all") and found or nil, folk
end

B.ListData = listData -- (for dist/tests: the list as rows, with no window needed)
-- (What is typed in the search box, tidied: the box hands it here.)
function B.SetQuery(text)
    query = tostring(text or ""):lower():gsub("^%s+", ""):gsub("%s+$", "")
    if win and win.list then win.list.offset = 0 end
    B:Refresh()
end
function B.Show() return show end
function B.SetShow(key)
    local ok = false
    for _, o in ipairs(B.SHOWS) do if o.key == key then ok = true end end
    show = ok and key or "all"
    if win then
        if win.list then win.list.offset = 0 end
        if win.show then win.show:Refresh() end
    end
    B:Refresh()
end

local formAt = 1
local function looksOf(id)
    local r = id and view(id)
    local list = {}
    for d in pairs(r and r.dsp or {}) do list[#list + 1] = d end
    table.sort(list)
    return list
end
-- The page's picture (0.1.886). Reported: "pages in the bestiary only load
-- the unit model after i click it a second time. after that it seems to
-- stay forever". No look is on file for any creature (noteLook is not
-- run), so a page asks the game by the creature's number, and it asked
-- with the model frame not yet shown. The game's own code shows a model
-- frame and THEN asks (GuildNews.lua). Whether the first asking came to
-- nothing for the frame being hidden, or for the creature not being known
-- to the client yet, is NOT known, so both are met: the frame is shown
-- first, and looked at again a moment later; while nothing has arrived it
-- is asked again, as the second click did. MinimalUIDB.bestmodel counts
-- how each went.
local MD = { WAITS = { 0.15, 0.4, 1, 2 }, token = 0 }
B.Model = MD
function MD.Note(what)
    if type(MinimalUIDB) ~= "table" then return end
    local t = MinimalUIDB.bestmodel
    if type(t) ~= "table" then t = {}; MinimalUIDB.bestmodel = t end
    t[what] = (t[what] or 0) + 1
end
-- Which way a creature's picture is asked for: how, with what, and which
-- form's pill that is (nil: none of them).
function MD.Which(id, form, looks, targetID, m)
    if not id then return nil end
    if form and looks[form] and m.SetDisplayInfo then return "display", looks[form], form end
    if targetID == id and m.SetUnit then return "unit", "target", 0 end -- (the one in front of you, whichever it is)
    if looks[1] and m.SetDisplayInfo then return "display", looks[1], 1 end
    if m.SetCreature and id > 0 then return "creature", id end
    return nil
end
function MD.Ask(m, how, arg)
    local fn = (how == "display" and m.SetDisplayInfo) or (how == "unit" and m.SetUnit) or (how == "creature" and m.SetCreature)
    if not fn then return false end
    local ok = pcall(fn, m, arg)
    if ok then pcall(m.SetFacing, m, m.facing or 0.52) end
    return ok
end
local function fileOf(m)
    if not m.GetModelFileID then return nil end
    local ok, f = pcall(m.GetModelFileID, m)
    if ok and type(f) == "number" and not (issecretvalue and issecretvalue(f)) and f > 0 then return f end
    return nil
end
-- Has a model arrived since the last asking? By the frame's own word
-- (OnModelLoaded), or by the file it names (not where a cleared frame
-- still names one).
function MD.Has(m)
    if m.muiLoaded == MD.token then return "its own word" end
    if not MD.stale and fileOf(m) then return "its file" end
    return nil
end
function MD.Loaded(m) m.muiLoaded = MD.token end
function MD.Watch(m, how, arg, tok, n)
    local wait = MD.WAITS[n]
    if not (wait and C_Timer and C_Timer.After) then return end
    C_Timer.After(wait, function()
        if tok ~= MD.token or not m:IsVisible() then return end
        local by = MD.Has(m)
        if by then
            MD.Note((n == 1 and "drawn at the first asking" or ("drawn at asking " .. n)) .. ", by " .. how .. " (known by " .. by .. ")")
            return
        end
        if n >= #MD.WAITS then MD.Note("not drawn after " .. n .. " askings, by " .. how) return end
        MD.Ask(m, how, arg)
        MD.Watch(m, how, arg, tok, n + 1)
    end)
end
function MD.Stop() MD.token = MD.token + 1 end
function MD.Show(m, how, arg)
    MD.token = MD.token + 1
    m:Show() -- (before it is asked: the game's own order)
    pcall(m.ClearModel, m)
    MD.stale = fileOf(m) ~= nil
    if MD.stale then MD.Note("a cleared frame still names a file") end
    if not MD.Ask(m, how, arg) then return false end
    MD.Watch(m, how, arg, MD.token, 1)
    return true
end
local function showModel(id, form)
    local m = win.model
    local shown = false
    local looks = looksOf(id)
    local how, arg, at = MD.Which(id, form, looks, id and npcID("target"), m)
    if how then
        if at then formAt = at end
        shown = MD.Show(m, how, arg)
    end
    if not shown then MD.Stop() end
    m:SetShown(shown)
    win.modelNote:SetShown(not shown)
    win.modelNote:SetText(id and "No picture of it: target one with this open" or "Pick a creature")
    -- "Forms 1 2 3": the looks known, when there is more than one
    local many = #looks > 1
    win.formLabel:SetShown(many)
    for i = 1, math.max(#looks, #win.formPills) do
        local b = win.formPills[i]
        if many and i <= #looks and i <= 8 then
            if not b then
                b = ns.Pill(win.top, tostring(i), function() showModel(picked, i) end, { h = 18, pad = 12, minW = 0, font = 10 })
                if i == 1 then b:SetPoint("LEFT", win.formLabel, "RIGHT", 8, 0)
                else b:SetPoint("LEFT", win.formPills[i - 1], "RIGHT", 4, 0) end
                win.formPills[i] = b
            end
            b.selected = i == formAt
            b:Repaint()
            b:Show()
        elseif b then
            b:Hide()
        end
    end
end

-- The strip of trait icons, for either window: f:Set(id) fills it and
-- says how many rows of icons it came to.
function B.MakeStrip(parent, perRow)
    local f = CreateFrame("Frame", nil, parent)
    f:SetSize(perRow * 28, 24)
    f.btns = {}
    function f:Set(id)
        local list = id and B.Traits(id) or {}
        local shown = 0
        for i = 1, math.max(#list, #self.btns) do
            local b, d = self.btns[i], list[i]
            if d and i <= perRow * 2 then
                if not b then
                    b = CreateFrame("Button", nil, self)
                    b:SetSize(24, 24)
                    b.rim = b:CreateTexture(nil, "ARTWORK", nil, 0)
                    b.rim:SetTexture(MEDIA .. "circle.tga")
                    b.rim:SetAllPoints()
                    b.fill = b:CreateTexture(nil, "ARTWORK", nil, 1)
                    b.fill:SetTexture(MEDIA .. "circle.tga")
                    b.fill:SetPoint("TOPLEFT", 1.5, -1.5)
                    b.fill:SetPoint("BOTTOMRIGHT", -1.5, 1.5)
                    b.fill:SetVertexColor(0.06, 0.06, 0.07, 1)
                    b.icon = b:CreateTexture(nil, "OVERLAY")
                    b.icon:SetSize(14, 14)
                    b.icon:SetPoint("CENTER")
                    -- (an ability's own picture: full colour, cut round)
                    b.mask = b:CreateMaskTexture()
                    b.mask:SetTexture(MEDIA .. "circle.tga", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
                    b.mask:SetPoint("TOPLEFT", 2, -2)
                    b.mask:SetPoint("BOTTOMRIGHT", -2, 2)
                    b.pic = b:CreateTexture(nil, "OVERLAY")
                    b.pic:SetAllPoints(b.mask)
                    b.pic:SetTexCoord(0.08, 0.92, 0.08, 0.92)
                    b.pic:AddMaskTexture(b.mask)
                    b:SetPoint("TOPLEFT", self, "TOPLEFT", ((i - 1) % perRow) * 28, -math.floor((i - 1) / perRow) * 28)
                    b:SetScript("OnEnter", function(btn)
                        local d2 = btn.d
                        if not d2 then return end
                        btn.fill:SetVertexColor(0.13, 0.13, 0.15, 1)
                        -- (over the icon it belongs to, not beside the window: 0.1.595)
                        GameTooltip:SetOwner(btn, "ANCHOR_TOP", 0, 6)
                        if not (d2.sid and pcall(GameTooltip.SetSpellByID, GameTooltip, d2.sid)) then
                            GameTooltip:SetText(d2.title, d2.c[1], d2.c[2], d2.c[3])
                        elseif d2.text and d2.text ~= "" then
                            GameTooltip:AddLine(" ")
                        end
                        if d2.text and d2.text ~= "" then GameTooltip:AddLine(d2.text, 0.86, 0.86, 0.89, true) end
                        GameTooltip:Show()
                    end)
                    b:SetScript("OnLeave", function(btn) btn.fill:SetVertexColor(0.06, 0.06, 0.07, 1); GameTooltip:Hide() end)
                    self.btns[i] = b
                end
                b.d = d
                if d.raw then
                    b.pic:SetTexture(d.raw)
                    b.pic:Show(); b.icon:Hide()
                    b.rim:SetVertexColor(0.30, 0.30, 0.34, 1)
                else
                    b.icon:SetTexture(d.tex)
                    b.icon:SetVertexColor(d.c[1], d.c[2], d.c[3], 1)
                    b.icon:Show(); b.pic:Hide()
                    b.rim:SetVertexColor(d.c[1] * 0.55, d.c[2] * 0.55, d.c[3] * 0.55, 1)
                end
                b:Show()
                shown = i
            elseif b then
                b:Hide()
            end
        end
        return math.ceil(shown / perRow)
    end
    return f
end
local function showTraits(id)
    if win.strip then win.strip:Set(id) end
end

function B:Pick(id)
    picked = id
    if win then showModel(id) end
    self:Refresh()
end

-- The line under the window's title, and what an empty list says.
function B.Subtitle(total, kills, found, folk)
    if show == "nonhostile" then
        if query ~= "" then return string.format("%d of %d non-hostile match", found or 0, folk or 0) end
        if (folk or 0) == 0 then return "Nobody talked to yet" end
        return string.format("%d non-hostile on file   ·   kept as you talk to them", folk)
    end
    return total == 0 and "Nothing met yet"
        or (found and string.format(query ~= "" and "%d of %d kinds of creature match" or "%d of %d kinds of creature shown", found, total))
        or string.format("%d kinds of creature known   ·   %d killed by you", total, kills)
end
function B.EmptyWords(found)
    if show == "nonhostile" and query == "" then return "Nobody yet. Talk to a vendor, a trainer or a flight master: they are kept here." end
    return found and "Nothing in the book matches that." or "Nothing met yet. Target or point at a creature."
end
-- The line under a page's name: its title first, of one that has one.
function B.PageLine(id, r)
    local rk = rankOf(r)
    local bits = {}
    if r.sub then bits[#bits + 1] = r.sub end
    if levels(r) then bits[#bits + 1] = "Level " .. levels(r) end
    if rk and RANK[rk] then bits[#bits + 1] = RANK[rk] end
    if r.t then bits[#bits + 1] = r.t end
    -- (One met only inside a dungeon, where the game hides what a
    -- creature is: said, so a bare page explains itself.)
    if not r.t and not r.uc and not r.np then
        bits[#bits + 1] = id < 0 and "known by name: loot one to learn more" or "met in a dungeon"
    end
    return table.concat(bits, "   ·   ")
end
function B:Refresh()
    if not win or not win:IsShown() then return end
    stale = false
    -- (One known by name that has since been given its number: follow it.)
    if picked and mergedTo[picked] then picked = mergedTo[picked] end
    local d, total, kills, found, folk = listData()
    win.list:SetData(d)
    win.list.empty:SetText(B.EmptyWords(found))
    win.shell:SetSubtitle(B.Subtitle(total, kills, found, folk))
    local r = picked and view(picked)
    if r then
        win.name:SetText(r.n or "")
        local rk = rankOf(r)
        local c = ((rk == "elite" or rk == "worldboss" or rk == "rareelite") and ELITE) or (rk == "rare" and RARE) or T.text
        win.name:SetTextColor(c[1], c[2], c[3])
        win.sub:SetText(B.PageLine(picked, r))
        win.detail:SetData(B.Rows({}, picked, true))
        showTraits(picked)
    else
        win.name:SetText("")
        win.sub:SetText("")
        win.detail:SetData({})
        showTraits(nil)
    end
end

-- The journal's two tabs (0.1.564): "Quests" and "Bestiary", in the same
-- place on the header band of the quest log and of this window, the one
-- you are on lit. They are two windows, each put away as the other comes
-- up (in the same dock), so L opens the journal on Quests and the
-- bestiary is one click from there.
function B.JournalTabs(w, here)
    if not B.db then return end -- (the bestiary is switched off)
    local opts = { h = 22, pad = 22, minW = 0 }
    local function go(which)
        if which == here then return end
        w:Hide()
        if which == "bestiary" then
            B:Open()
        else
            local Q = ns.modules.QuestLog
            if Q and Q.Open then pcall(Q.Open, Q) end
        end
    end
    local bst = ns.Pill(w, "Bestiary", function() go("bestiary") end, opts)
    bst:SetPoint("TOPRIGHT", w, "TOPRIGHT", -20, -((ns.SHELL_H or 92) - 32))
    local qst = ns.Pill(w, QUESTS_LABEL or "Quests", function() go("quests") end, opts)
    qst:SetPoint("RIGHT", bst, "LEFT", -6, 0)
    bst.selected, qst.selected = here == "bestiary", here == "quests"
    bst:Repaint(); qst:Repaint()
    if w.shell and w.shell.Lift then w.shell:Lift(bst, qst) end
    -- (0.1.912) The arena, a minigame on the book: its pill stands on the
    -- bestiary only, left of the two tabs.
    local AR = ns.Arena
    if here == "bestiary" and AR and AR.db and AR.Open then
        local ar = ns.Pill(w, "Curios", function() w:Hide(); pcall(AR.Open, AR) end, opts)
        ar:SetPoint("RIGHT", qst, "LEFT", -6, 0)
        if w.shell and w.shell.Lift then w.shell:Lift(ar) end
        return ar
    end
    return qst
end

local function build()
    local Cm = ns.modules.Character
    if not (Cm and Cm.MakeList) then return false end
    win = CreateFrame("Frame", "MinimalUIBestiary", UIParent)
    win:SetSize(W, H)
    win:SetFrameStrata("HIGH")
    win:SetToplevel(true)
    win:SetClampedToScreen(true)
    win:EnableMouse(true)
    win:SetMovable(true)
    win:RegisterForDrag("LeftButton")
    win:SetScript("OnDragStart", win.StartMoving)
    win:SetScript("OnDragStop", win.StopMovingOrSizing)
    win:SetPoint("CENTER", 0, 40)
    win:Hide()
    table.insert(UISpecialFrames, "MinimalUIBestiary")
    ns.RoundedRect(win, -8, 0, 14, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(win, -7, 1, 13, unpack(FILL))
    win.shell = ns:CreateShell(win)
    win.shell:SetTitle("Bestiary")
    win.shell:SetIcon("Interface/Icons/INV_Misc_Book_09")
    local Qm = ns.modules.QuestLog
    local tabs = Qm and Qm.db and Qm.Open and B.JournalTabs(win, "bestiary") or nil
    local box = CreateFrame("EditBox", nil, win)
    box:SetAutoFocus(false)
    -- (0.1.912: the Arena pill takes its width off the search box)
    local narrow = tabs and ns.Arena and ns.Arena.db and ns.Arena.Open
    box:SetSize(narrow and 190 or 250, 22)
    if tabs then box:SetPoint("RIGHT", tabs, "LEFT", -10, 0)
    else box:SetPoint("TOPRIGHT", win, "TOPRIGHT", -20, -((ns.SHELL_H or 92) - 32)) end
    box:SetTextInsets(10, 10, 0, 0)
    ns:SetFont(box, 11, "")
    box:SetTextColor(unpack(T.text))
    ns.RoundedRect(box, -8, 0, 11, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(box, -7, 1, 10, 0.05, 0.05, 0.06, 1)
    local hint = box:CreateFontString(nil, "OVERLAY")
    ns:SetFont(hint, 11, "")
    hint:SetTextColor(unpack(T.textDim))
    hint:SetPoint("LEFT", 10, 0)
    hint:SetText(narrow and "Search: name, zone, attack..." or "Search: name, type, zone, level, attack...")
    box:SetScript("OnEscapePressed", function(self) self:SetText(""); self:ClearFocus() end)
    box:SetScript("OnEnterPressed", function(self) self:ClearFocus() end)
    box:SetScript("OnTextChanged", function(self)
        local t = self:GetText() or ""
        hint:SetShown(t == "" and not self:HasFocus())
        B.SetQuery(t)
    end)
    box:SetScript("OnEditFocusGained", function() hint:Hide() end)
    box:SetScript("OnEditFocusLost", function(self) hint:SetShown((self:GetText() or "") == "") end)
    if ns.SearchX then ns.SearchX.Add(box) end
    win.shell:Lift(box)
    -- (0.1.849) Which creatures the list shows: all, rares, elites, bosses.
    -- (Under pcall: a fault here must not cost the window.)
    local okS, errS = pcall(function()
        local dd = ns.Dropdown(win, { options = function() return B.SHOWS end, get = B.Show, set = B.SetShow,
                                      h = 22, font = 11, minW = 118 })
        dd:SetPoint("RIGHT", box, "LEFT", -8, 0)
        win.shell:Lift(dd)
        win.show = dd
    end)
    if not okS and MinimalUIDB then MinimalUIDB.bestshow = tostring(errS) end

    local left = card(win, LIST_W, LIST_H + 12)
    left:SetPoint("TOPLEFT", 14, -PAGE_TOP)
    win.list = Cm.MakeList(left, LIST_W - 8, LIST_H, ROW_H, 100)
    win.list:SetPoint("TOPLEFT", 4, -6)
    win.list.empty:SetText("Nothing met yet. Target or point at a creature.")

    local top = card(win, CARD_W, MODEL_H)
    top:SetPoint("TOPLEFT", left, "TOPRIGHT", 10, 0)
    local spot = top:CreateTexture(nil, "BACKGROUND", nil, 1)
    spot:SetTexture(MEDIA .. "spot.tga")
    spot:SetSize(220, 220)
    spot:SetPoint("CENTER", top, "LEFT", 78, 0)
    spot:SetVertexColor(1, 1, 1, 0.07)
    local clip = CreateFrame("Frame", nil, top)
    clip:SetPoint("TOPLEFT", 2, -2)
    clip:SetPoint("BOTTOMRIGHT", -2, 2)
    clip:SetClipsChildren(true)
    local m = CreateFrame("PlayerModel", nil, clip)
    m:SetPoint("TOPLEFT", top, "TOPLEFT", 6, -6)
    m:SetSize(144, MODEL_H - 12)
    m.facing = 0.52
    m:EnableMouse(true)
    m:SetScript("OnMouseDown", function(self) self.dragX = GetCursorPosition() end)
    m:SetScript("OnMouseUp", function(self) self.dragX = nil end)
    m:SetScript("OnHide", function(self) self.dragX = nil end)
    m:SetScript("OnUpdate", function(self)
        if not self.dragX then return end
        local x = GetCursorPosition()
        self.facing = self.facing + (x - self.dragX) / (UIParent:GetEffectiveScale() * 90)
        self.dragX = x
        self:SetFacing(self.facing)
    end)
    pcall(m.SetScript, m, "OnModelLoaded", MD.Loaded)
    m:Hide()
    win.model = m
    local function words(size, bold, color)
        local fs = top:CreateFontString(nil, "OVERLAY")
        ns:SetFont(fs, size, "", bold)
        fs:SetTextColor(unpack(color or T.text))
        fs:SetJustifyH("LEFT")
        return fs
    end
    win.modelNote = words(10, false, T.textDim)
    win.modelNote:SetPoint("CENTER", top, "LEFT", 78, 0)
    win.modelNote:SetWidth(120)
    win.modelNote:SetJustifyH("CENTER")
    win.name = words(16, true)
    win.name:SetPoint("TOPLEFT", top, "TOPLEFT", 162, -40)
    win.name:SetPoint("RIGHT", top, "RIGHT", -12, 0)
    win.name:SetWordWrap(true)
    win.sub = words(11, false, T.textDim)
    win.sub:SetPoint("TOPLEFT", win.name, "BOTTOMLEFT", 0, -6)
    win.sub:SetPoint("RIGHT", top, "RIGHT", -12, 0)
    win.sub:SetWordWrap(true)
    win.top, win.formPills = top, {}
    win.strip = B.MakeStrip(top, 7)
    win.strip:SetPoint("TOPLEFT", win.sub, "BOTTOMLEFT", 0, -10)
    -- (A pill "My target" stood in this corner, 0.1.583: the book turned to
    -- what you had targeted. The player, 0.1.872: "i've never used, let's
    -- remove it". The book still opens on your target.)
    win.formLabel = words(10, true, T.textDim)
    win.formLabel:SetPoint("BOTTOMLEFT", top, "BOTTOMLEFT", 162, 16)
    win.formLabel:SetText("FORMS")
    win.formLabel:Hide()

    local dh = LIST_H + 12 - MODEL_H - 10
    local bottom = card(win, CARD_W, dh)
    bottom:SetPoint("TOPLEFT", top, "BOTTOMLEFT", 0, -10)
    local rowsFit = math.floor((dh - 12) / ROW_H)
    win.detail = Cm.MakeList(bottom, CARD_W - 8, rowsFit * ROW_H, ROW_H, 100)
    win.detail:SetPoint("TOPLEFT", 4, -6)
    win.detail.empty:SetText("Pick a creature on the left.")

    win:SetScript("OnShow", function()
        -- what you have targeted, if it is in the book; else the last pick
        local id = npcID("target")
        if id and view(id) then picked = id end
        showModel(picked)
        B:Refresh()
    end)
    -- (records change in bursts: one redraw for the lot)
    local acc = 0
    win:SetScript("OnUpdate", function(_, dt)
        if not stale then return end
        acc = acc + dt
        if acc < 0.3 then return end
        acc = 0
        B:Refresh()
    end)
    return true
end

function B:Open(id)
    if not win and not build() then return ns:Print("The bestiary needs the character window module.") end
    if id then picked = id end
    if win:IsShown() and not id then win:Hide() return end
    if win:IsShown() then showModel(picked); self:Refresh() else win:Show() end
end
ns.commands = ns.commands or {}
-- "/men bestiary hp 346": the health you can read on your target's frame
-- (the game shows it to you and hides it from addons), set down as the
-- exact figure for that creature at that level. It replaces the estimate.
local function setHealth(n)
    local id = npcID("target")
    local lvl = call(UnitLevel, "target")
    if not (id and plain(lvl) and lvl > 0) then return ns:Print("Target the creature first (one you can attack).") end
    if not (n and n > 0 and n < 1e9) then return ns:Print("Say its full health as a number:  /men bestiary hp 346") end
    pcall(observe, "target")
    local r = record(id, true)
    r.hp = r.hp or {}
    r.hp[lvl] = math.floor(n)
    changed(id)
    ns:Print((r.n or "It") .. ", level " .. lvl .. ": health set to " .. math.floor(n) .. ".")
end
ns.commands.bestiary = function(rest)
    if type(rest) == "string" and rest:find("^%s*export") then return export() end
    -- "/men bestiary meter old | new": how a fight is read afterwards
    local how = type(rest) == "string" and rest:match("^%s*meter%s*(%a*)")
    if how then
        if how == "old" then MinimalUIDB.bestMeterOld = true elseif how == "new" then MinimalUIDB.bestMeterOld = nil end
        local t = type(MinimalUIDB.metercheck) == "table" and MinimalUIDB.metercheck.n or {}
        ns:Print("Bestiary, after a fight: " .. (MinimalUIDB.bestMeterOld and "read as before 0.1.706 (/men bestiary meter new changes back)."
            or "each enemy asked of the game's meter by its number first (/men bestiary meter old puts that aside)."))
        for what, n in pairs(t) do ns:Print("  " .. what .. ": " .. n) end
        return
    end
    local hp = type(rest) == "string" and rest:match("^%s*hp%s*(%d*)")
    if hp then return setHealth(tonumber(hp)) end
    B:Open()
end

function B:OnInit(db)
    self.db = db
    db.collapsed = db.collapsed or {}
    -- A fresh book (0.1.582, agreed): what was kept before kills were
    -- counted properly had loot without kills and tallies from three
    -- different ways of counting. Everything is met again from here.
    -- (0.1.588: this read "~= 2", so once the number went past 2 it emptied
    -- the book at every reload: loot, speech and health all gone each time.)
    if MinimalUIDB and (MinimalUIDB.bestiaryRev or 0) < 2 then
        MinimalUIDB.bestiary, MinimalUIDB.bestiaryOut, MinimalUIDB.bestiarySent = nil, nil, nil
        MinimalUIDB.hpdiag, MinimalUIDB.castdiag, MinimalUIDB.lookdiag = nil, nil, nil
        MinimalUIDB.bestiaryRev = 2
        nameIndex = nil
    end
    if MinimalUIDB and MinimalUIDB.bestiaryRev == 2 then -- (0.1.585: the first health estimates were far off)
        for _, r in pairs(MinimalUIDB.bestiary or {}) do r.he, r.hn, r.hs = nil, nil, nil end
        MinimalUIDB.bestiaryRev = 3
    end
    if MinimalUIDB and MinimalUIDB.bestiaryRev == 3 then MinimalUIDB.bestiaryRev = 4 end
    if MinimalUIDB and MinimalUIDB.bestiaryRev == 4 then -- (0.1.590: the samples are read differently)
        for _, r in pairs(MinimalUIDB.bestiary or {}) do
            r.he, r.hn = nil, nil
            for L in pairs(r.hs or {}) do settle(r, L) end
        end
        MinimalUIDB.bestiaryRev = 5
    end
    if MinimalUIDB and MinimalUIDB.bestiaryRev == 5 then -- (0.1.608: "his"/"her" lines made one)
        for _, r in pairs(MinimalUIDB.bestiary or {}) do
            if type(r.q) == "table" then
                local have = {}
                for i = #r.q, 1, -1 do
                    local line = r.q[i]
                    if str(line.t) and not line.u then line.t = neutral(line.t) end
                    if have[line.t] then table.remove(r.q, i) else have[line.t] = true end
                end
            end
        end
        MinimalUIDB.bestiaryRev = 6
    end
    if MinimalUIDB and MinimalUIDB.bestiaryRev == 6 then
        -- (0.1.622: the kills inside instances that went uncounted, their
        -- creatures having no name here, are read back out of the record of
        -- play, where there is one: "/men record".)
        for _, list in pairs(type(MinimalUIDB.journal) == "table" and MinimalUIDB.journal or {}) do
            local inside, zone, mine = false, nil, nil
            for _, line in ipairs(type(list) == "table" and list or {}) do
                local what, rest = nil, nil
                if type(line) == "string" then what, rest = line:match("^[%d%.]+|([%u_]+)|(.*)$") end
                if what == "S" then
                    inside = false
                    mine = tonumber((select(5, strsplit("|", rest))))
                elseif what == "WORLD" then
                    local z, _, _, _, _, kind = strsplit("|", rest)
                    zone = z ~= "" and z or nil
                    inside = kind ~= nil and kind ~= "" and kind ~= "none"
                elseif what == "COMBAT_XP_GAIN" and inside then
                    local name = rest:match("^(.-) dies, you gain")
                    local id = name and idByName(name)
                    local p
                    if name and not id then id, p = nameOnly(name) elseif id and id < 0 then p = record(id) end
                    if p then
                        p.k = (p.k or 0) + 1
                        local gained = tonumber(rest:match("you gain (%d+) experience"))
                        if gained and gained > 0 then p.xp, p.xl = gained, mine end
                        addZone(p, zone, "party")
                    end
                end
            end
        end
        MinimalUIDB.bestiaryRev = 7
    end
    if MinimalUIDB and MinimalUIDB.bestiaryRev == 7 then
        -- (0.1.624: the first reading found none of the Wailing Caverns'
        -- kills, the record of play having been cut short above the line
        -- that says "inside an instance", and the creatures, named at login,
        -- were filed under where you stood. Read again: for every creature
        -- named from its number and never read as one, its experience lines
        -- wherever they are, and the zone they were in.)
        local want, tally = {}, {}
        for _, r in pairs(MinimalUIDB.bestiary or {}) do
            if r.n and not r.t and not r.lo then want[r.n] = r; r.z = nil end
        end
        for _, list in pairs(type(MinimalUIDB.journal) == "table" and MinimalUIDB.journal or {}) do
            local zone, mine, first, early = nil, nil, true, {}
            for _, line in ipairs(type(list) == "table" and list or {}) do
                local what, rest = nil, nil
                if type(line) == "string" then what, rest = line:match("^[%d%.]+|([%u_]+)|(.*)$") end
                if what == "S" then
                    mine = tonumber((select(5, strsplit("|", rest))))
                elseif what == "WORLD" or what == "ZONE" then
                    local z, _, _, _, _, kind = strsplit("|", rest)
                    if first then
                        -- (Lines above the first place named: the same
                        -- instance, if this is one being come back into.)
                        first = false
                        if what == "WORLD" and z ~= "" and kind and kind ~= "" and kind ~= "none" then
                            for name in pairs(early) do addZone(want[name], z) end
                        end
                    end
                    zone = z ~= "" and z or nil
                elseif what == "COMBAT_XP_GAIN" then
                    local name = rest:match("^(.-) dies, you gain")
                    local r = name and want[name]
                    if r then
                        tally[name] = (tally[name] or 0) + 1
                        local gained = tonumber(rest:match("you gain (%d+) experience"))
                        if gained and gained > 0 and mine then r.xp, r.xl = gained, mine end
                        if zone then addZone(r, zone) elseif first then early[name] = true end
                    end
                end
            end
        end
        for name, n in pairs(tally) do
            local r = want[name]
            if n > (r.k or 0) then r.k = n end
            if n > (r.lk or 0) then r.lk = n end
        end
        MinimalUIDB.bestiaryRev = 8
    end
    if MinimalUIDB and MinimalUIDB.bestiaryRev == 8 then
        -- (0.1.645, see "In a dungeon". Three things put right in what is
        -- already written down.)
        local all = MinimalUIDB.bestiary or {}
        MinimalUIDB.bestiary = all
        -- 1. Which zone names are instances, and which were only the place
        --    you had just come from. The record of play has, as you come
        --    into an instance, the old zone's name on the line for coming in
        --    and the instance's own a moment later: the 0.1.622 reading
        --    went by the first, and filed a dungeon under the city at its door.
        local stale, inst = {}, {}
        for _, list in pairs(type(MinimalUIDB.journal) == "table" and MinimalUIDB.journal or {}) do
            local was, wasAt
            for _, line in ipairs(type(list) == "table" and list or {}) do
                local at, what, rest
                if type(line) == "string" then at, what, rest = line:match("^([%d%.]+)|([%u_]+)|(.*)$") end
                if what == "WORLD" or what == "ZONE" then
                    local z, _, _, _, _, kind = strsplit("|", rest)
                    local inside = kind ~= nil and kind ~= "" and kind ~= "none" and z ~= nil and z ~= ""
                    at = tonumber(at) or 0
                    if inside then inst[z] = kind end
                    if what == "WORLD" then
                        was, wasAt = inside and z or nil, at
                    else
                        if was and inside and z ~= was and at >= wasAt and at - wasAt <= 5 then stale[was] = z end
                        was = nil
                    end
                elseif what == "S" then
                    was = nil
                end
            end
        end
        -- (A zone some creature was read in the ordinary way is a zone, not an instance.)
        local plainZone = {}
        for _, r in pairs(all) do
            if r.uc or r.t then
                for z, kind in pairs(r.z or {}) do if kind == true then plainZone[z] = true end end
            end
        end
        local function dungeonZones(r)
            if not r.z then return end
            local z2 = {}
            for z in pairs(r.z) do
                local to = stale[z] or z
                z2[to] = (inst[to] or not plainZone[to]) and (inst[to] or "party") or true
            end
            r.z = z2
        end
        -- 2. Creatures never read as creatures: named from a corpse, in a
        --    dungeon. Their zones as above; and an item's rate out of the
        --    corpses you opened, not out of every kill the group made.
        for _, r in pairs(all) do
            if r.n and not r.uc and not r.t then
                dungeonZones(r)
                if (r.lk or 0) > (r.ln or 0) then r.lk = r.ln end
            end
        end
        -- 3. What was known by name and kept out of the book comes into it.
        nameIndex = nil
        for name, pd in pairs(type(MinimalUIDB.bestiaryPend) == "table" and MinimalUIDB.bestiaryPend or {}) do
            if str(name) and type(pd) == "table" then
                local id = idByName(name)
                local r = id and record(id)
                if not r then id, r = nameOnly(name) end
                if r then
                    dungeonZones(pd)
                    fold(r, pd)
                end
            end
        end
        MinimalUIDB.bestiaryPend = nil
        nameIndex = nil
        MinimalUIDB.bestiaryRev = 9
    end
    if MinimalUIDB and MinimalUIDB.bestiaryRev == 9 then -- (0.1.888: debuffs were given to the wrong creatures)
        local n = DB.Forget(MinimalUIDB.bestiary)
        if n > 0 then DB.Note("the book of before: " .. n .. " creatures' debuffs let go, to be met again") end
        MinimalUIDB.bestiaryRev = 10
    end
    -- (Creatures with a number and no name: asked now, and once more for
    -- those the game had to fetch.)
    C_Timer.After(6, function()
        if pcall(nameTheNameless) then C_Timer.After(8, function() pcall(nameTheNameless) end) end
    end)
    B.OnChange(function(id)
        if id then hay[id] = nil end
        if win and win:IsShown() then stale = true end
    end)
    local ev = CreateFrame("Frame")
    for _, e in ipairs({ "PLAYER_TARGET_CHANGED", "UPDATE_MOUSEOVER_UNIT", "NAME_PLATE_UNIT_ADDED", "LOOT_OPENED",
                         "PLAYER_REGEN_ENABLED", "PLAYER_REGEN_DISABLED", "PLAYER_ENTERING_WORLD", "CHAT_MSG_COMBAT_FACTION_CHANGE", "LOSS_OF_CONTROL_ADDED", "CHAT_MSG_COMBAT_XP_GAIN", "UNIT_SPELLCAST_SUCCEEDED", "UNIT_SPELLCAST_START", "UNIT_SPELLCAST_CHANNEL_START",
                         "CHAT_MSG_MONSTER_SAY", "CHAT_MSG_MONSTER_YELL", "CHAT_MSG_MONSTER_EMOTE" }) do
        pcall(ev.RegisterEvent, ev, e)
    end
    local SPEECH = { CHAT_MSG_MONSTER_SAY = "say", CHAT_MSG_MONSTER_YELL = "yell", CHAT_MSG_MONSTER_EMOTE = "emote" }
    ev:SetScript("OnEvent", function(_, e, a1, a2, a3)
        if SPEECH[e] then
            -- (text, speaker, language)
            pcall(noteSpeech, SPEECH[e] ~= "say" and SPEECH[e] or nil, a1, a2, a3)
            return
        end
        if e == "PLAYER_REGEN_DISABLED" then pcall(fightStart) return end
        if e == "PLAYER_ENTERING_WORLD" then
            pcall(LH.Alive, "target") -- (a target kept across a /reload has no "target changed")
            C_Timer.After(3, function() if not InCombatLockdown() then pcall(fightStart) end end)
            -- (Out of a dungeon: the creatures looted in there can be asked
            -- their names now; inside, the answer comes back hidden. 0.1.626)
            C_Timer.After(6, function()
                if IsInInstance and IsInInstance() == true then return end
                if pcall(nameTheNameless) then C_Timer.After(8, function() pcall(nameTheNameless) end) end
            end)
            return
        end
        if e == "CHAT_MSG_COMBAT_XP_GAIN" then pcall(noteXP, a1) return end
        if e == "LOSS_OF_CONTROL_ADDED" then pcall(noteControl) return end
        if e == "CHAT_MSG_COMBAT_FACTION_CHANGE" then pcall(noteRep, a1) return end
        if e == "PLAYER_TARGET_CHANGED" then pcall(LH.Alive, "target"); pcall(noteTarget); pcall(noteCorpse, "target") end
        if e == "PLAYER_REGEN_ENABLED" then
            -- (0.1.884) What took control of you is hidden in a fight (207
            -- of 207 on record). One still on you as the fight ends is
            -- asked about again, now and a moment on (before the fight's
            -- kills are settled at 0.6): the hiding is the fight's.
            pcall(noteControl, true)
            C_Timer.After(0.3, function() pcall(noteControl, true) end)
            C_Timer.After(0.3, function() pcall(noteDeath, "target") end)
            local began = fightBegan -- (this fight's, whatever begins before its kills are settled)
            C_Timer.After(0.6, function()
                local kills = { began = began }
                for i, k in ipairs(fightKills) do kills[i] = k end
                wipe(fightKills)
                pcall(fightEnd, kills, 1)
            end)
        end
        if e == "PLAYER_TARGET_CHANGED" or e == "PLAYER_REGEN_ENABLED" then pcall(observe, "target")
            -- (noteLook is not run: the game answered 0 for every creature
            -- asked, 39 of 39, so its forms can't be learned this way.)
        elseif e == "UPDATE_MOUSEOVER_UNIT" then pcall(observe, "mouseover"); pcall(noteCorpse, "mouseover")
        elseif e == "NAME_PLATE_UNIT_ADDED" then if type(a1) == "string" then pcall(LH.Alive, a1); pcall(observe, a1) end
        elseif e == "LOOT_OPENED" then pcall(noteLoot)
        else pcall(LH.Cast, e, a1, a2, a3); pcall(noteCast, a1, a3, e == "UNIT_SPELLCAST_SUCCEEDED") end
    end)
    -- (0.1.706) A boss fight's end names its bosses, by number and name.
    local enc = CreateFrame("Frame")
    pcall(enc.RegisterEvent, enc, "ENCOUNTER_END")
    enc:SetScript("OnEvent", function(_, _, id, name, _, _, success, units) pcall(noteEncounter, id, name, success, units) end)
    local hp = CreateFrame("Frame")
    pcall(hp.RegisterEvent, hp, "UNIT_HEALTH")
    hp:SetScript("OnEvent", function(_, _, unit)
        if type(unit) ~= "string" or secret(unit) then return end
        if unit == "target" or unit:find("^nameplate") then pcall(noteDeath, unit) end
    end)
    -- (0.1.875) Who you talk to: its own frame, so a fault in it costs the
    -- creatures nothing.
    local okNPC, errNPC = pcall(NPC.Listen)
    if not okNPC and MinimalUIDB then MinimalUIDB.npcfail = tostring(errNPC) end
end
