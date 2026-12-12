local _, ns = ...
local CreateFrame = ns.CreateFrame or CreateFrame
local T = ns.Theme

-- The Arena (0.1.912 a betting table; 0.1.913 a DECK). Asked for: "cards"
-- as very rare drops from enemies, npcs and party members; "a
-- party-building deck where the cards have their own xp, and if the card
-- dies, it's dead forever"; the party picks "a boss card to fight"; and
-- "ability rules so that the player has some control over automation and
-- battle strategy (heal x if health changes to <25%, cast stun if party
-- member is near death, etc)". A first draft.
--
-- A CARD is one find: a creature of your bestiary, someone you talked to,
-- or a player you were grouped with. It has its own level and xp, and its
-- own rules. Up to AR.PARTY cards sit in the party. A BOSS is any creature
-- of your bestiary made stronger (AR.BOSS); they stand in a ladder from the
-- weakest to the strongest. The fight is worked out by the rules below and
-- played back on the cards. A card that falls is gone for good. Nothing
-- here touches the game world. What a card can do is made up from the book:
--   level, health, attack   as before (0.1.912), times its own card level
--   Stun, Venom, Plague, Hex, Bolt, Bane   what the creature does to you
--   Mend     someone you talk to; a healing class
--   Guard    an elite or a boss; a class that carries a shield
--   Withdraw every card: leave alive, earn nothing
-- A RULE is "when <this holds>, do <that>"; a card has AR.SLOTS of them and
-- uses the first that fits each turn, else it strikes.
-- From "THE GAME" to "THE WINDOW" nothing makes a frame (the test runs it).

local AR = ns:NewModule("Arena", { enabled = true, sounds = true })
ns.Arena = AR

local function secret(v) return issecretvalue and issecretvalue(v) end
local function plain(v) return type(v) == "number" and not secret(v) end
local function str(v) return type(v) == "string" and not secret(v) and v ~= "" end
local floor, max, min, abs = math.floor, math.max, math.min, math.abs

-- ── THE GAME ──────────────────────────────────────────────────────────────
AR.SIMS = 200
AR.ROUNDS, AR.HITS = 30, 6
AR.MISS, AR.STUN, AR.TAINT, AR.CAST = 0.08, 0.18, 0.30, 0.25
AR.RANK = { elite = { hp = 2.4, atk = 1.5 }, rareelite = { hp = 2.8, atk = 1.6 },
            rare = { hp = 1.3, atk = 1.15 }, worldboss = { hp = 5, atk = 2.2 } }
AR.TOUGH = { elite = true, rareelite = true, worldboss = true }
local PLAIN_RANK = { hp = 1, atk = 1 }
AR.BOSS = { hp = 2.6, atk = 1.25 }
AR.PARTY, AR.SLOTS, AR.STARTER = 3, 3, 3
AR.LEVEL_MAX, AR.GROW, AR.NEED = 10, 0.12, 30
AR.XP_MIN, AR.XP_MAX = 4, 40
-- How rare a card is: of a kill, of a kill of something ranked, of a talk
-- (one try a day for each one talked to); and how often a kill's card in a
-- group is a card of someone in the group.
AR.DROP = { kill = 1 / 60, rare = 1 / 12, talk = 1 / 40, friend = 0.25 }
AR.MEND, AR.GUARD, AR.WARY, AR.NEAR_DEATH = 0.30, 0.40, 3, 0.25
AR.FOLK_LEVEL = 5
-- What a card of a player can do, by class: OUR game's rule, not the
-- game's. A class not listed strikes.
AR.CLASS = {
    WARRIOR = { "guard" }, PALADIN = { "guard", "mend" }, PRIEST = { "mend", "sorcery" },
    DRUID = { "mend" }, SHAMAN = { "mend", "sorcery" }, MAGE = { "sorcery" },
    WARLOCK = { "hex", "sorcery" }, ROGUE = { "stun", "venom" }, HUNTER = { "venom" },
}

-- A stream of numbers from 0 up to (not reaching) 1 that is the same for
-- the same seed, so a forecast and the test can be repeated.
function AR.Rng(seed)
    local s = floor(abs(tonumber(seed) or 1)) % 2147483646 + 1
    -- (seeds close together give first numbers close together: a few turns
    -- of the wheel before the first number is handed out.)
    for _ = 1, 4 do s = (s * 16807) % 2147483647 end
    return function()
        s = (s * 16807) % 2147483647
        return (s - 1) / 2147483646
    end
end
function AR.BaseHealth(l) return floor(30 + l * 18 + l * l * 0.9) end
function AR.BaseHit(l) return floor(4 + l * 1.7) end

local function bookOf()
    local db = MinimalUIDB
    return type(db) == "table" and type(db.bestiary) == "table" and db.bestiary or nil
end
local function rankOf(r)
    local B = ns.Bestiary
    if B and B.RankOf then
        local ok, rk = pcall(B.RankOf, r)
        if ok then return rk end
    end
    return r.cl
end
-- Health on file for a level: the nearest level's, scaled by the formula.
local function healthOnFile(r, lvl)
    local bestL, bestV
    for _, key in ipairs({ "hp", "he" }) do
        local t = r[key]
        if type(t) == "table" then
            for l, v in pairs(t) do
                if plain(l) and l > 0 and plain(v) and v > 0 and (not bestL or abs(l - lvl) < abs(bestL - lvl)) then bestL, bestV = l, v end
            end
        end
    end
    if bestL then return floor(bestV * AR.BaseHealth(lvl) / AR.BaseHealth(bestL) + 0.5) end
end
-- How the book's own plain creatures compare with the formula (the middle
-- one of all with health on file); 1 where there is nothing to go by.
function AR.BookScale()
    local book, list = bookOf(), {}
    for _, r in pairs(book or {}) do
        if type(r) == "table" and plain(r.hi) and r.hi > 0 and not AR.RANK[rankOf(r) or ""] then
            local v = healthOnFile(r, r.hi)
            if v then list[#list + 1] = v / AR.BaseHealth(r.hi) end
        end
    end
    if #list == 0 then return 1 end
    table.sort(list)
    return max(0.3, min(3, list[floor((#list + 1) / 2)]))
end
-- A creature as a fighter: nil for one with no name or no level. One you
-- only talk to is nobody's enemy: it is made only with `folk` (a card of
-- it), at `lvlIf` or AR.FOLK_LEVEL where the book has no level, and mends.
function AR.Fighter(id, k, folk, lvlIf)
    local B = ns.Bestiary
    local r = B and B.view and B.view(id)
    if type(r) ~= "table" or not str(r.n) then return nil end
    local isFolk = (r.np or r.ag == 2) and true or false
    if isFolk and not folk then return nil end
    local lvl = plain(r.hi) and r.hi or (plain(r.lo) and r.lo) or nil
    if isFolk and not (lvl and lvl >= 1) then lvl = (plain(lvlIf) and lvlIf >= 1) and lvlIf or AR.FOLK_LEVEL end
    if not lvl or lvl < 1 then return nil end
    local rk = rankOf(r)
    local mul = AR.RANK[rk or ""] or PLAIN_RANK
    local f = { id = id, name = r.n, lvl = lvl, rank = rk, t = str(r.t) and r.t or nil, f = str(r.f) and r.f or nil, keys = {}, folk = isFolk or nil }
    local hp = healthOnFile(r, lvl)
    f.hp, f.realHp = hp or max(1, floor((k or 1) * AR.BaseHealth(lvl) * mul.hp + 0.5)), hp ~= nil
    local base, real = AR.BaseHit(lvl) * mul.atk, nil
    for _, v in pairs(type(r.hit) == "table" and r.hit or {}) do
        if plain(v) and v > 0 and (not real or v > real) then real = v end
    end
    f.atk = max(1, floor((real and max(0.6 * base, min(1.8 * base, real)) or base) + 0.5))
    f.realAtk = real ~= nil
    for _, kind in pairs(type(r.cc) == "table" and r.cc or {}) do
        local word = kind ~= "UNKNOWN" and B.ControlWord and B.ControlWord(kind) or nil
        if not f.keys.stun or (str(word) and f.keys.stun == "Stun") then f.keys.stun = str(word) and word or "Stun" end
    end
    local named = {}
    for name, kind in pairs(type(r.dbt) == "table" and r.dbt or {}) do
        named[name] = true
        if kind == "Poison" then f.keys.venom = true
        elseif kind == "Disease" then f.keys.plague = true
        elseif kind == "Curse" then f.keys.hex = true
        elseif kind == "Magic" then f.keys.sorcery = true end
    end
    for name in pairs(type(r.db) == "table" and r.db or {}) do
        if not named[name] then f.keys.bane = true end
    end
    if r.mana or r.uc == "MAGE" then f.keys.sorcery = true end
    if isFolk then f.keys.mend = true end
    if AR.TOUGH[rk or ""] then f.keys.guard = true end
    return f
end
-- A player you were grouped with, as a fighter. `pc` = { n, c, l }.
function AR.Friend(pc, k)
    if type(pc) ~= "table" or not str(pc.n) or not plain(pc.l) or pc.l < 1 then return nil end
    local f = { name = pc.n, lvl = pc.l, cls = str(pc.c) and pc.c or nil, pc = true, keys = {} }
    f.hp, f.atk = max(1, floor((k or 1) * AR.BaseHealth(pc.l) + 0.5)), max(1, AR.BaseHit(pc.l))
    for _, key in ipairs(AR.CLASS[pc.c or ""] or {}) do f.keys[key] = true end
    return f
end
-- Every creature of your own book that can fight, in the order of their
-- numbers (`f.num` is its number in your set).
function AR.Pool()
    local ids, out = {}, {}
    for id, r in pairs(bookOf() or {}) do
        if plain(id) and id > 0 and type(r) == "table" and r.n ~= nil then ids[#ids + 1] = id end
    end
    table.sort(ids)
    local k = AR.BookScale()
    for _, id in ipairs(ids) do
        local ok, f = pcall(AR.Fighter, id, k)
        if ok and f then
            out[#out + 1] = f
            f.num = #out
        end
    end
    return out
end
local function might(f) return f.hp * f.atk end
local function weakerFirst(x, y)
    local px, py = might(x), might(y)
    if px ~= py then return px < py end
    return (x.id or 0) < (y.id or 0)
end
-- The bosses: the same creatures from the weakest to the strongest
-- (`f.rung` is its place).
function AR.Ladder()
    local list = AR.Pool()
    table.sort(list, weakerFirst)
    for i, f in ipairs(list) do f.rung = i end
    return list
end
-- A creature as the boss it is on the ladder.
function AR.Boss(f)
    local b = {}
    for key, v in pairs(f) do b[key] = v end
    b.hp, b.atk = max(1, floor(f.hp * AR.BOSS.hp + 0.5)), max(1, floor(f.atk * AR.BOSS.atk + 0.5))
    b.boss = true
    return b
end

-- What a card can be told to do. `key` is what the fighter must have;
-- `cd` = it can be done once every so many of its turns; `when` is the
-- rule it starts out with.
AR.ABILS = { "mend", "guard", "stun", "bolt", "venom", "plague", "hex", "bane" }
AR.ABIL = {
    strike = { word = "Strike", short = "a plain blow", long = "A plain blow at the boss." },
    mend = { key = "mend", word = "Mend", cd = 3, when = "any50", short = "heals the worst off", long = "Heals whoever in the party is worst off by three tenths of their health. Once every three turns." },
    guard = { key = "guard", word = "Guard", cd = 4, when = "ally25", short = "takes the boss's blows", long = "The boss's next two blows must land on this card, which takes two fifths less from them. Once every four turns." },
    stun = { key = "stun", word = "Stun", cd = 4, short = "the boss loses a turn", long = "A blow that, if it lands, costs the boss its next turn. A boss just stunned shrugs off the next ones for a while. Once every four turns." },
    bolt = { key = "sorcery", word = "Bolt", cd = 2, short = "a spell that never misses", long = "A much harder blow that can't miss. Every other turn." },
    venom = { key = "venom", word = "Venom", cd = 3, short = "poisons the boss", long = "A blow that, if it lands, poisons the boss: a quarter of this card's attack, three turns running. Once every three turns." },
    plague = { key = "plague", word = "Plague", cd = 4, short = "the boss hits softer", long = "A blow that, if it lands, makes the boss hit a third softer for three turns. Once every four turns." },
    hex = { key = "hex", word = "Hex", cd = 4, short = "the boss misses more", long = "A blow that, if it lands, makes the boss miss far more often for three turns. Once every four turns." },
    bane = { key = "bane", word = "Bane", cd = 2, short = "a lingering hurt", long = "A blow that, if it lands, leaves a hurt that bites for two more turns. Every other turn." },
    withdraw = { word = "Withdraw", short = "leaves the fight alive", long = "Leaves the fight alive. It earns nothing and can't come back in." },
}
-- When a rule holds: { the choice's label, the words on the card }.
AR.WHENS = { "always", "any50", "any25", "ally50", "ally25", "me50", "me25", "boss50", "bosshigh" }
AR.WHEN = {
    always = { "Always", "always" },
    any50 = { "Anyone under half", "anyone is under half" },
    any25 = { "Anyone near death", "anyone is near death" },
    ally50 = { "An ally under half", "an ally is under half" },
    ally25 = { "An ally near death", "an ally is near death" },
    me50 = { "Itself under half", "it is under half" },
    me25 = { "Itself near death", "it is near death" },
    boss50 = { "Boss under half", "the boss is under half" },
    bosshigh = { "Boss over half", "the boss is over half" },
}
function AR.Has(f, d)
    if d == "strike" or d == "withdraw" then return true end
    local ab = AR.ABIL[d]
    return (ab and ab.key and f.keys[ab.key]) and true or false
end
-- What a fighter has beyond a strike, in the order of AR.ABILS.
function AR.Abilities(f)
    local out = {}
    for _, d in ipairs(AR.ABILS) do
        if AR.Has(f, d) then out[#out + 1] = d end
    end
    return out
end
-- The rules a card starts out with: each thing it can do, when it is of use.
function AR.DefaultRules(f)
    local out = {}
    for _, d in ipairs(AR.Abilities(f)) do
        if #out < AR.SLOTS then out[#out + 1] = { w = AR.ABIL[d].when or "always", d = d } end
    end
    return out
end
-- The rules a card fights by: its own where it has been given some (those
-- that say something it can do), else the ones it starts out with.
function AR.RulesOf(card, f)
    if type(card.r) ~= "table" then return AR.DefaultRules(f) end
    local out = {}
    for i = 1, AR.SLOTS do
        local r = card.r[i]
        if type(r) == "table" and AR.WHEN[r.w] and AR.ABIL[r.d] and AR.Has(f, r.d) then out[#out + 1] = { w = r.w, d = r.d } end
    end
    return out
end
-- Slot `i` as the editor shows it: when, do ("none" for an empty one).
function AR.Slot(card, f, i)
    local r
    if type(card.r) == "table" then r = card.r[i] else r = AR.DefaultRules(f)[i] end
    if type(r) ~= "table" or not AR.WHEN[r.w] then return "always", "none" end
    return r.w, (AR.ABIL[r.d] and AR.Has(f, r.d)) and r.d or "none"
end
-- A slot changed by hand: from then on the card's rules are its own.
function AR.SetSlot(card, f, i, w, d)
    if type(card.r) ~= "table" then
        local own = {}
        for n = 1, AR.SLOTS do
            local w0, d0 = AR.Slot(card, f, n)
            own[n] = { w = w0, d = d0 }
        end
        card.r = own
    end
    for n = 1, AR.SLOTS do
        if type(card.r[n]) ~= "table" then card.r[n] = { w = "always", d = "none" } end
    end
    if i < 1 or i > AR.SLOTS then return end
    if w and AR.WHEN[w] then card.r[i].w = w end
    if d and (d == "none" or (AR.ABIL[d] and AR.Has(f, d))) then card.r[i].d = d end
end
-- A card of the deck as a fighter: its creature (or player) at the card's
-- own level, with the rules it fights by. nil for a card whose creature the
-- book no longer knows.
function AR.OfCard(card, k)
    if type(card) ~= "table" then return nil end
    local f
    if type(card.pc) == "table" then f = AR.Friend(card.pc, k)
    elseif plain(card.id) then f = AR.Fighter(card.id, k, true, card.l) end
    if not f then return nil end
    local lv = max(1, min(AR.LEVEL_MAX, plain(card.lv) and floor(card.lv) or 1))
    local mul = 1 + AR.GROW * (lv - 1)
    f.hp, f.atk = max(1, floor(f.hp * mul + 0.5)), max(1, floor(f.atk * mul + 0.5))
    f.card, f.clv, f.u = card, lv, card.u
    f.rules = AR.RulesOf(card, f)
    return f
end

-- How much harder than its card a blow lands in THIS fight, so that it
-- takes about AR.HITS blows to bring a fighter down whatever the levels.
-- The same for everyone in the fight, and the same in the trial fights.
function AR.PaceOf(fighters)
    local hp, atk = 0, 0
    for _, f in ipairs(fighters) do hp, atk = hp + f.hp, atk + f.atk end
    if atk <= 0 then return 1 end
    return max(1, hp / (atk * 0.775 * AR.HITS))
end
-- One fight of a party against a boss, to the end. Nothing handed in is
-- written to. Fighters are numbered: the party's 1 to n, the boss n + 1.
-- Each round everyone standing acts once, in a shuffled order. A party card
-- uses the first of its rules that holds and can be done, else it strikes.
-- The boss hits whoever guards, else anyone, and uses its own tricks by
-- chance. With `tell` every step is set down in `events`:
--   { k = "hit" | "spell", a, t, dmg, hp }   { k = "miss", a, t }
--   { k = "skip", a }   { k = "tick", t, dmg, hp }   { k = "down", t, round }
--   { k = "stun" | "venom" | "plague" | "hex" | "bane", a, t }
--   { k = "mend", a, t, heal, hp }   { k = "guard", a }   { k = "leave", a }
--   { k = "time" }      the last round ran out with the boss standing
-- Returns { out = "win" | "loss" | "time", won, events, rounds,
--           fell = { [i] = true }, left = { [i] = true } }.
function AR.Battle(party, boss, rng, tell)
    local n = #party
    local all = {}
    for i = 1, n do all[i] = party[i] end
    local B = n + 1
    all[B] = boss
    local pace = AR.PaceOf(all)
    local st, ev = {}, tell and {} or nil
    for i, f in ipairs(all) do st[i] = { hp = f.hp, max = f.hp, tick = 0, tickDmg = 0, weak = 0, hexed = 0, guard = 0, wary = 0, cd = {} } end
    local bs = st[B]
    local standing, fell, left, round = n, {}, {}, 0
    local function say(e) if ev then ev[#ev + 1] = e end end
    local function out(i) return st[i].dead or st[i].gone end
    local function share(i) return st[i].hp / st[i].max end
    local function drop(i)
        st[i].hp, st[i].dead = 0, true
        if i ~= B then
            standing = standing - 1
            fell[i] = true
        end
        say({ k = "down", t = i, round = round })
    end
    local function holds(w, a)
        if w == "always" then return true end
        if w == "boss50" then return share(B) < 0.5 end
        if w == "bosshigh" then return share(B) >= 0.5 end
        local line = (w == "any25" or w == "ally25" or w == "me25") and AR.NEAR_DEATH or 0.5
        if w == "me50" or w == "me25" then return share(a) < line end
        local others = w == "ally50" or w == "ally25"
        for i = 1, n do
            if not out(i) and not (others and i == a) and share(i) < line then return true end
        end
        return false
    end
    local function usable(a, d)
        if d == "strike" or d == "withdraw" then return true end
        if not AR.ABIL[d] or not AR.Has(all[a], d) or (st[a].cd[d] or 0) > 0 then return false end
        if d == "mend" then
            for i = 1, n do
                if not out(i) and st[i].hp < st[i].max then return true end
            end
            return false
        elseif d == "guard" then return st[a].guard == 0
        elseif d == "stun" then return bs.wary == 0 and not bs.stunned
        elseif d == "venom" or d == "bane" then return bs.tick == 0
        elseif d == "plague" then return bs.weak == 0
        elseif d == "hex" then return bs.hexed == 0 end
        return true
    end
    -- a blow of a's on t: true when it landed and t still stands
    local function blow(a, t, spell, soft)
        local A, me, him = all[a], st[a], st[t]
        if not spell and rng() < AR.MISS + (me.hexed > 0 and 0.35 or 0) then
            say({ k = "miss", a = a, t = t })
            return false
        end
        local dmg = max(1, floor(A.atk * (0.55 + 0.45 * rng()) * pace * (spell and 1.6 or 1) * (me.weak > 0 and 0.7 or 1) * (soft or 1)))
        him.hp = him.hp - dmg
        say({ k = spell and "spell" or "hit", a = a, t = t, dmg = dmg, hp = max(0, him.hp) })
        if him.hp <= 0 then
            drop(t)
            return false
        end
        return true
    end
    while standing > 0 and not bs.dead and round < AR.ROUNDS do
        round = round + 1
        local order = {}
        for i = 1, B do if not out(i) then order[#order + 1] = i end end
        for i = #order, 2, -1 do
            local j = 1 + floor(rng() * i)
            order[i], order[j] = order[j], order[i]
        end
        for _, a in ipairs(order) do
            if standing <= 0 or bs.dead then break end
            local A, me = all[a], st[a]
            if not out(a) and me.tick > 0 then
                me.tick = me.tick - 1
                me.hp = me.hp - me.tickDmg
                say({ k = "tick", t = a, dmg = me.tickDmg, hp = max(0, me.hp) })
                if me.hp <= 0 then drop(a) end
            end
            if not out(a) and standing > 0 and not bs.dead then
                if a == B and me.wary > 0 then me.wary = me.wary - 1 end
                if me.stunned then
                    me.stunned = false
                    say({ k = "skip", a = a })
                elseif a == B then
                    local t
                    for i = 1, n do
                        if not out(i) and st[i].guard > 0 then t = i break end
                    end
                    if not t then
                        local foes = {}
                        for i = 1, n do if not out(i) then foes[#foes + 1] = i end end
                        t = foes[1 + floor(rng() * #foes)]
                    end
                    local him = st[t]
                    local spell = A.keys.sorcery and rng() < AR.CAST
                    if blow(a, t, spell, him.guard > 0 and (1 - AR.GUARD) or 1) then
                        if A.keys.stun and not him.stunned and rng() < AR.STUN then
                            him.stunned = true
                            say({ k = "stun", a = a, t = t })
                        end
                        if (A.keys.venom or A.keys.bane) and him.tick == 0 and rng() < AR.TAINT then
                            him.tick = A.keys.venom and 3 or 2
                            him.tickDmg = max(1, floor(A.atk * pace * (A.keys.venom and 0.25 or 0.2)))
                            say({ k = A.keys.venom and "venom" or "bane", a = a, t = t })
                        end
                        if A.keys.plague and him.weak == 0 and rng() < AR.TAINT then
                            him.weak = 3
                            say({ k = "plague", a = a, t = t })
                        end
                        if A.keys.hex and him.hexed == 0 and rng() < AR.TAINT then
                            him.hexed = 3
                            say({ k = "hex", a = a, t = t })
                        end
                    end
                    for i = 1, n do
                        if st[i].guard > 0 then st[i].guard = st[i].guard - 1 end
                    end
                    if me.weak > 0 then me.weak = me.weak - 1 end
                    if me.hexed > 0 then me.hexed = me.hexed - 1 end
                else
                    for d, v in pairs(me.cd) do
                        if v > 0 then me.cd[d] = v - 1 end
                    end
                    local act = "strike"
                    for _, r in ipairs(A.rules or {}) do
                        if holds(r.w, a) and usable(a, r.d) then act = r.d break end
                    end
                    local ab = AR.ABIL[act]
                    if ab and ab.cd then me.cd[act] = ab.cd end
                    if act == "withdraw" then
                        me.gone = true
                        standing = standing - 1
                        left[a] = true
                        say({ k = "leave", a = a })
                    elseif act == "mend" then
                        local t
                        for i = 1, n do
                            if not out(i) and (not t or share(i) < share(t)) then t = i end
                        end
                        local heal = min(st[t].max - st[t].hp, max(1, floor(st[t].max * AR.MEND)))
                        st[t].hp = st[t].hp + heal
                        say({ k = "mend", a = a, t = t, heal = heal, hp = st[t].hp })
                    elseif act == "guard" then
                        me.guard = 2
                        say({ k = "guard", a = a })
                    elseif blow(a, B, act == "bolt") then
                        if act == "stun" then
                            bs.stunned, bs.wary = true, AR.WARY
                            say({ k = "stun", a = a, t = B })
                        elseif act == "venom" or act == "bane" then
                            bs.tick = act == "venom" and 3 or 2
                            bs.tickDmg = max(1, floor(A.atk * pace * (act == "venom" and 0.25 or 0.2)))
                            say({ k = act, a = a, t = B })
                        elseif act == "plague" then
                            bs.weak = 3
                            say({ k = "plague", a = a, t = B })
                        elseif act == "hex" then
                            bs.hexed = 3
                            say({ k = "hex", a = a, t = B })
                        end
                    end
                    if me.weak > 0 then me.weak = me.weak - 1 end
                    if me.hexed > 0 then me.hexed = me.hexed - 1 end
                end
            end
        end
    end
    local how = bs.dead and "win" or (standing <= 0 and "loss" or "time")
    if how == "time" then say({ k = "time" }) end
    return { out = how, won = how == "win", events = ev, rounds = round, fell = fell, left = left }
end
-- What to expect: the share of AR.SIMS unseen fights the party wins, and
-- for each card the share in which it falls.
function AR.Forecast(party, boss, seed, sims)
    sims = sims or AR.SIMS
    local win, fall = 0, {}
    for i = 1, #party do fall[i] = 0 end
    for s = 1, sims do
        local res = AR.Battle(party, boss, AR.Rng((seed or 1) + s * 7919))
        if res.won then win = win + 1 end
        for i in pairs(res.fell) do fall[i] = fall[i] + 1 end
    end
    for i = 1, #party do fall[i] = fall[i] / sims end
    return { win = win / sims, fall = fall }
end
-- What a win is worth to each card left standing: more, the less likely
-- the win was.
function AR.XpFor(p)
    p = max(0, min(1, p or 0.5))
    return floor(AR.XP_MIN + (AR.XP_MAX - AR.XP_MIN) * (1 - p) + 0.5)
end
function AR.Need(lv) return AR.NEED * lv end
-- Xp onto a card. Returns the levels it rose.
function AR.Gain(card, xp)
    card.lv = max(1, min(AR.LEVEL_MAX, plain(card.lv) and floor(card.lv) or 1))
    card.xp = (plain(card.xp) and card.xp or 0) + xp
    local rose = 0
    while card.lv < AR.LEVEL_MAX and card.xp >= AR.Need(card.lv) do
        card.xp = card.xp - AR.Need(card.lv)
        card.lv = card.lv + 1
        rose = rose + 1
    end
    if card.lv >= AR.LEVEL_MAX then card.xp = 0 end
    return rose
end

-- The deck and the record (MinimalUIDB.arena, for every character):
--   deck = { { u, id | pc = { n, c, l }, l, n, lv, xp, r, dead, by, w, got } }
--   party = { u, ... }   beaten = { [creature] = wins }   boss = creature
--   fights, won, fallen, rolls (chances so far), found, uid, starter
--   talked = { [creature] = day }, talkDay
function AR.Bank()
    local db = MinimalUIDB
    if type(db) ~= "table" then return nil end
    if type(db.arena) ~= "table" then db.arena = {} end
    local a = db.arena
    for _, key in ipairs({ "deck", "party", "beaten", "talked" }) do
        if type(a[key]) ~= "table" then a[key] = {} end
    end
    for _, key in ipairs({ "fights", "won", "fallen", "rolls", "found", "uid" }) do
        if not plain(a[key]) then a[key] = 0 end
    end
    return a
end
function AR.Find(a, u)
    for _, card in ipairs(a.deck) do
        if card.u == u then return card end
    end
end
-- A new card in the deck. `spec` = { id, l } or { pc = { n, c, l } }.
function AR.Add(a, spec, given)
    a.uid = a.uid + 1
    local card = { u = a.uid, lv = 1, xp = 0, got = time and time() or 0 }
    if type(spec.pc) == "table" then card.pc = { n = spec.pc.n, c = spec.pc.c, l = spec.pc.l }
    else card.id, card.l = spec.id, spec.l end
    local f = AR.OfCard(card, 1)
    card.n = f and f.name or nil
    a.deck[#a.deck + 1] = card
    if not given then a.found = a.found + 1 end
    return card
end
-- In the party or out of it. Returns "in", "out", or nil (full, fallen).
function AR.Seat(a, u)
    for i, v in ipairs(a.party) do
        if v == u then
            table.remove(a.party, i)
            return "out"
        end
    end
    local card = AR.Find(a, u)
    if not card or card.dead or #a.party >= AR.PARTY then return nil end
    a.party[#a.party + 1] = u
    return "in"
end
-- The party as cards and as fighters, in their seats. Who can't fight any
-- more (fallen, gone from the deck, a creature the book forgot) is unseated.
function AR.Party(a, k)
    local cards, fighters, keep = {}, {}, {}
    for _, u in ipairs(a.party) do
        local card = AR.Find(a, u)
        local f = card and not card.dead and #cards < AR.PARTY and AR.OfCard(card, k) or nil
        if f then
            cards[#cards + 1], fighters[#fighters + 1], keep[#keep + 1] = card, f, u
        end
    end
    a.party = keep
    return cards, fighters
end
-- The first time, with nothing in the deck: the three weakest plain
-- creatures of your book, seated. (Cards are rare; without these there is
-- nothing to play with for days.) Returns how many were given.
function AR.Starter(a, pool)
    if a.starter or #a.deck > 0 then return 0 end
    local list = {}
    for _, f in ipairs(pool or {}) do
        if not AR.RANK[f.rank or ""] then list[#list + 1] = f end
    end
    if #list == 0 then return 0 end
    table.sort(list, weakerFirst)
    a.starter = true
    local n = 0
    for i = 1, min(AR.STARTER, #list) do
        local card = AR.Add(a, { id = list[i].id }, true)
        AR.Seat(a, card.u)
        n = n + 1
    end
    return n
end
-- The fight is settled the moment it is worked out (a window closed
-- mid-fight changes nothing): the fallen are gone for good, the standing
-- of a win gain `xp` each. Returns the xp, and { [i] = levels risen }.
function AR.Settle(a, cards, boss, result, p)
    a.fights = a.fights + 1
    local xp, rose = result.won and AR.XpFor(p) or 0, {}
    for i, card in ipairs(cards) do
        if result.fell[i] then
            card.dead, card.by = true, boss.name
            a.fallen = a.fallen + 1
        elseif result.won and not result.left[i] then
            rose[i] = AR.Gain(card, xp)
            card.w = (plain(card.w) and card.w or 0) + 1
        end
    end
    if result.won then
        a.won = a.won + 1
        if boss.id then a.beaten[boss.id] = (plain(a.beaten[boss.id]) and a.beaten[boss.id] or 0) + 1 end
    end
    local keep = {}
    for _, u in ipairs(a.party) do
        local card = AR.Find(a, u)
        if card and not card.dead then keep[#keep + 1] = u end
    end
    a.party = keep
    return xp, rose
end

-- FINDING CARDS. A kill counted by the bestiary is one chance; so is
-- talking to someone (once a day each). `roll` is a number from 0 to 1
-- (the test hands its own).
local function dice() return math.random() end
-- Someone of your group, by chance: { n, c, l }, or nil.
function AR.GroupCard(roll)
    roll = roll or dice
    if not (IsInGroup and IsInGroup()) then return nil end
    if roll() >= AR.DROP.friend then return nil end
    local list = {}
    for i = 1, 4 do
        local unit = "party" .. i
        local okE, there = pcall(UnitExists, unit)
        if okE and there == true then
            local okN, name = pcall(UnitName, unit)
            local okC, _, token = pcall(UnitClass, unit)
            local okL, lvl = pcall(UnitLevel, unit)
            if okN and okC and okL and str(name) and str(token) and plain(lvl) and lvl > 0 then
                list[#list + 1] = { n = name, c = token, l = lvl }
            end
        end
    end
    if #list == 0 then return nil end
    return list[1 + floor(roll() * #list)]
end
function AR.Tell(card)
    if not card then return end
    ns:Print("A card! " .. (card.n or "Someone") .. " joins your deck. (/men arena)")
    AR.Sound("find")
    if AR.Found then pcall(AR.Found, card) end
end
function AR.KillRoll(id, roll)
    local a = AR.Bank()
    if not a or not plain(id) or id <= 0 then return nil end
    roll = roll or dice
    local f = AR.Fighter(id, 1)
    if not f then return nil end
    a.rolls = a.rolls + 1
    if roll() >= (AR.RANK[f.rank or ""] and AR.DROP.rare or AR.DROP.kill) then return nil end
    local pal = AR.GroupCard(roll)
    local card = AR.Add(a, pal and { pc = pal } or { id = id })
    AR.Tell(card)
    return card
end
function AR.TalkRoll(id, roll)
    local a = AR.Bank()
    if not a or not plain(id) or id <= 0 then return nil end
    roll = roll or dice
    local day = floor((time and time() or 0) / 86400)
    if a.talkDay ~= day then a.talkDay, a.talked = day, {} end
    if a.talked[id] then return nil end
    a.talked[id] = day
    local mine = (UnitLevel and select(2, pcall(UnitLevel, "player"))) or nil
    local f = AR.Fighter(id, 1, true, plain(mine) and mine or nil)
    if not f then return nil end
    a.rolls = a.rolls + 1
    if roll() >= AR.DROP.talk then return nil end
    local card = AR.Add(a, { id = id, l = f.lvl })
    AR.Tell(card)
    return card
end

-- What happened, in words (the line under the cards). `all` = the party's
-- fighters and then the boss.
function AR.Words(e, all)
    local A, D = e.a and all[e.a].name, e.t and all[e.t].name
    if e.k == "hit" then return A .. " hits " .. D .. " for " .. e.dmg .. "."
    elseif e.k == "spell" then return A .. " casts at " .. D .. " for " .. e.dmg .. "."
    elseif e.k == "miss" then return A .. " misses " .. D .. "."
    elseif e.k == "skip" then return A .. " is stunned and loses its turn."
    elseif e.k == "tick" then return D .. " suffers " .. e.dmg .. " more."
    elseif e.k == "down" then return D .. (e.t == #all and " is beaten!" or " falls, and is gone for good.")
    elseif e.k == "stun" then return D .. " is stunned!"
    elseif e.k == "venom" then return D .. " is poisoned."
    elseif e.k == "bane" then return D .. " is hurt and keeps hurting."
    elseif e.k == "plague" then return D .. " is sickened and hits softer."
    elseif e.k == "hex" then return D .. " is cursed and will miss more."
    elseif e.k == "mend" then return A .. " mends " .. (e.a == e.t and "itself" or D) .. " for " .. e.heal .. "."
    elseif e.k == "guard" then return A .. " steps in front of the others."
    elseif e.k == "leave" then return A .. " withdraws from the fight."
    elseif e.k == "time" then return "Time! The boss still stands." end
    return ""
end
-- A boss's tricks, in the order they are written on its card:
-- { key, word, short, long }. It uses them by chance.
AR.KEYS = {
    { "stun", "Stun", "its target loses a turn", "On a hit, about one time in five, its target loses its next turn." },
    { "venom", "Venom", "poison, three turns", "On a hit, about one time in three, it poisons: a quarter of its attack, three turns running." },
    { "plague", "Plague", "its target hits softer", "On a hit, about one time in three, its target hits a third softer for three turns." },
    { "hex", "Hex", "its target misses more", "On a hit, about one time in three, its target misses far more often for three turns." },
    { "sorcery", "Sorcery", "a spell that never misses", "One turn in four it casts: a much harder blow that can't miss." },
    { "bane", "Bane", "a lingering hurt", "On a hit, about one time in three, it leaves a hurt that bites for two more turns." },
}
function AR.Tricks(f)
    local out = {}
    for _, k in ipairs(AR.KEYS) do
        local v = f.keys[k[1]]
        if v then out[#out + 1] = { k[1], k[1] == "stun" and type(v) == "string" and v or k[2], k[3], k[4] } end
    end
    return out
end
-- Something it says, for the card's foot: a short line you understood.
function AR.Quote(id)
    local B = ns.Bestiary
    local r = id and B and B.view and B.view(id)
    for _, line in ipairs(type(r) == "table" and type(r.q) == "table" and r.q or {}) do
        if type(line) == "table" and str(line.t) and not line.u and line.k ~= "emote" and #line.t <= 64 then
            local words = line.t
            if B.Quotes and B.Quotes.Show then
                local ok, shown = pcall(B.Quotes.Show, words)
                if ok and str(shown) then words = shown end
            end
            if not words:find("%$") then return words end
        end
    end
end
-- The deck as it is listed: the living in the order they were found, then
-- the fallen.
function AR.DeckList(a)
    local out = {}
    for _, card in ipairs(a.deck) do if not card.dead then out[#out + 1] = card end end
    for _, card in ipairs(a.deck) do if card.dead then out[#out + 1] = card end end
    return out
end
-- Where on the ladder the boss stands: the one chosen last, else the first
-- not yet beaten, else the first.
function AR.RungOf(a, ladder)
    for i, f in ipairs(ladder) do
        if f.id == a.boss then return i end
    end
    for i, f in ipairs(ladder) do
        if not a.beaten[f.id] then return i end
    end
    return #ladder > 0 and 1 or nil
end
function AR.Seed()
    -- (the clock, and a count so that two askings in one instant differ)
    AR.seeds = (AR.seeds or 0) + 1
    local t = (GetTime and GetTime() or 0) * 1000 + (time and time() or 0) + AR.seeds * 7717
    return floor(t) % 2147483000 + 1
end
-- A party, its rules and a boss as one word, and a seed out of it: the
-- same setup is forecast the same.
function AR.Signature(party, boss)
    local parts = { tostring(boss.id), tostring(boss.hp), tostring(boss.atk) }
    for _, f in ipairs(party) do
        parts[#parts + 1] = tostring(f.u) .. "/" .. f.hp .. "/" .. f.atk
        for _, r in ipairs(f.rules or {}) do parts[#parts + 1] = r.w .. ">" .. r.d end
    end
    local sig, seed = table.concat(parts, ","), 7
    for i = 1, #sig do seed = (seed * 31 + sig:byte(i)) % 2147483000 end
    return sig, seed + 1
end

-- ── SOUNDS (0.1.917; asked: "are sounds possible for arenabattle?", then
-- "Yes, add them"). The game's OWN sounds, by the names its code gives them
-- (Blizzard_SharedXML/Mainline/SoundKitConstants.lua; the number beside each
-- name is the one that file gives, used where the table is missing). That
-- list is sounds of the game's windows: it names no blow of a sword and no
-- spell, so a hit is a clink and a win is a fanfare made for something
-- else. They were picked BY NAME, unheard: the player's ear decides.
-- A moment has a short list, best first; the first one the game will play
-- is played. PlaySound answers whether it will play; an answer of nothing
-- is taken for "played", so that a game that does not answer never gets
-- the whole list at once. One that was refused while a later one played is
-- not asked for again this session. On the "SFX" channel: the game's own
-- sound-effects volume rules it, and no sound there means none here.
AR.SND = {
    start  = { "UI_PET_BATTLE_START", 31584, "PVP_THROUGH_QUEUE", 8459, "READY_CHECK", 8960 },
    hit    = { "PUT_DOWN_SMALL_CHAIN", 1212, "IG_ABILITY_ICON_DROP", 838 },
    spell  = { "UI_POWER_AURA_GENERIC", 23287, "MAP_PING", 3175 },
    miss   = { "U_CHAT_SCROLL_BUTTON", 1115 },
    mend   = { "UI_REFORGING_REFORGE", 23291, "JEWEL_CRAFTING_FINALIZE", 10590 },
    guard  = { "ITEM_REPAIR", 7994, "KEY_RING_OPEN", 8938 },
    stun   = { "IG_CREATURE_AGGRO_SELECT", 873 },
    curse  = { "IG_QUEST_LOG_ABANDON_QUEST", 846 },
    leave  = { "IG_BACKPACK_CLOSE", 863 },
    fall   = { "LFG_DENIED", 17341, "IG_QUEST_CANCEL", 879 },
    win    = { "UI_RAID_BOSS_DEFEATED", 50111, "LFG_REWARDS", 17316, "IG_QUEST_LIST_COMPLETE", 878 },
    loss   = { "UI_GARRISON_MISSION_COMPLETE_MISSION_FAIL_STINGER", 43503, "RAID_BOSS_EMOTE_WARNING", 12197, "IG_QUEST_LOG_ABANDON_QUEST", 846 },
    time   = { "ALARM_CLOCK_WARNING_3", 12889, "READY_CHECK", 8960 },
    level  = { "UI_GARRISON_COMMAND_TABLE_FOLLOWER_LEVEL_UP", 46893, "UI_AUTO_QUEST_COMPLETE", 23404, "IG_QUEST_LIST_COMPLETE", 878 },
    find   = { "UI_EPICLOOT_TOAST", 31578, "UI_BNET_TOAST", 18019, "LOOT_WINDOW_COIN_SOUND", 120 },
    seat   = { "IG_ABILITY_ICON_DROP", 838 },
    unseat = { "IG_ABILITY_CLOSE", 835 },
    no     = { "IG_QUEST_CANCEL", 879 },
    boss   = { "IG_ABILITY_PAGE_TURN", 836 },
    pick   = { "IG_CHARACTER_INFO_TAB", 841 },
}
-- (what a step of the fight sounds like; a tick of poison, a turn lost to
-- a stun and the call of time say nothing here)
AR.SND_OF = { hit = "hit", spell = "spell", miss = "miss", mend = "mend", guard = "guard", leave = "leave", stun = "stun", venom = "curse", plague = "curse", hex = "curse", bane = "curse" }
AR.SND_GAP, AR.SND_LEVEL_AFTER = 0.08, 0.7
local snd = { dead = {}, last = {} }
AR.SoundState = snd
local function sndNote(what)
    if not MinimalUIDB then return end
    local t = MinimalUIDB.arenasound
    if type(t) ~= "table" then
        t = {}
        MinimalUIDB.arenasound = t
    end
    t[what] = (t[what] or 0) + 1
end
function AR.SoundOn() return AR.db ~= nil and AR.db.sounds ~= false end
-- The sound of a moment: the number played, or nothing.
function AR.Sound(key)
    local list = AR.SND[key]
    if not list or not AR.SoundOn() or type(PlaySound) ~= "function" then return nil end
    local now = GetTime and GetTime() or 0
    -- (the same moment twice in an instant is one sound)
    if snd.last[key] and now - snd.last[key] >= 0 and now - snd.last[key] < AR.SND_GAP then return nil end
    local first
    for i = 1, #list, 2 do
        local id = SOUNDKIT and plain(SOUNDKIT[list[i]]) and SOUNDKIT[list[i]] or list[i + 1]
        if not snd.dead[id] then
            local ok, played = pcall(PlaySound, id, "SFX")
            if ok and played ~= false then
                snd.last[key] = now
                -- (what was refused before it is not asked for again)
                for n = first or i, i - 2, 2 do
                    local was = SOUNDKIT and plain(SOUNDKIT[list[n]]) and SOUNDKIT[list[n]] or list[n + 1]
                    snd.dead[was] = true
                end
                sndNote(key .. ": played " .. list[i])
                return id
            end
            first = first or i
            sndNote(key .. ": the game would not play " .. list[i])
        end
    end
    return nil
end

-- ── THE WINDOW ────────────────────────────────────────────────────────────
-- Trading cards: a bold border in the colour of the creature's kind, a name
-- banner with the card's level in its corner, the creature itself in the
-- picture, a line of kind and level, a box with the card's rules, and
-- attack over health in the bottom corner. A rare, an elite or the boss is
-- a FOIL: its border shimmers. The look is our own; no card game's frame is
-- copied. Three seats on the left, the boss on the right; under them the
-- deck as small tiles, and the rules of the seat picked.
local MEDIA = "Interface/AddOns/Meniscus/Media/"
local CW, CH, GAP, SIDE = 186, 286, 10, 20
-- TWO SIDES (0.1.915; the player: "i'd like this to instead be side by side,
-- with my party being on the left, and the boss mob being on the right. we
-- can increase the panel size to make more room"), and then (0.1.916): "let's
-- have the party cards be vertically stacked instead of horizontal. let's
-- reduce the size of the player cards by about 30% and increase the boss
-- card by 30%." A card is made once, 186 by 286, and SCALED: a party card
-- to PK, the boss to BK (everything on it with it). The party is a column
-- in a framed side on the left, each card's line and rules written beside
-- it at full size (a card's own letters are small at seven tenths). Three
-- cards stacked are 620 high, so the deck and the rules moved from under
-- the table to under the boss, in the column right of the party.
local PK, BK = 0.7, 1.3
local PW, PH, BW, BH = CW * PK, CH * PK, CW * BK, CH * BK
local PAD, HEAD, INFO = 12, 28, 170
local TOP = (ns.SHELL_H or 92) + 16
local UNDER_H, LINE_H, FOOT_H = 18, 22, 50
local TW, TH, TGAP, PER, ROWS = 78, 46, 6, 4, 3
local PARTY_W = PAD + PW + 10 + INFO + PAD
local PANEL_H = HEAD + PH * AR.PARTY + GAP * (AR.PARTY - 1) + PAD
local RIGHT_X = SIDE + PARTY_W + 16
local DECK_W, RULES_W = PER * TW + (PER - 1) * TGAP, 290
local RIGHT_W = DECK_W + 16 + RULES_W
local BOSS_W = BW + PAD * 2
local BOSS_X = RIGHT_X + (RIGHT_W - BOSS_W) / 2
local STEP_Y = TOP + HEAD + BH + UNDER_H + 8 -- (Weaker and Stronger, under the boss)
local BOSS_H = STEP_Y - TOP + 22 + PAD
local W = floor(RIGHT_X + RIGHT_W + SIDE + 0.5)
local LOW_Y = TOP + BOSS_H + 14
local LINE_Y = TOP + PANEL_H + 9
local H = floor(TOP + PANEL_H + LINE_H + 12 + FOOT_H + 0.5)
local RULES_X = RIGHT_X + DECK_W + 16
-- (where a card stands on the window, from its left and down from its top,
-- and how large: seats 1 to 3 one under another in the party's side,
-- anything after them in the boss's)
local function cardAt(i)
    if i > AR.PARTY then return BOSS_X + PAD, TOP + HEAD, BK end
    return SIDE + PAD, TOP + HEAD + (i - 1) * (PH + GAP), PK
end
-- (the window made smaller where the screen is not high enough for it)
function AR.Fit(screenH, h)
    if type(screenH) ~= "number" or screenH <= 0 then return 1 end
    return max(0.5, min(1, (screenH - 24) / h))
end
AR.Layout = { w = W, h = H, partyX = SIDE, partyW = PARTY_W, panelH = PANEL_H, bossX = BOSS_X, bossW = BOSS_W, bossH = BOSS_H, top = TOP, rightX = RIGHT_X, rightW = RIGHT_W,
    lowY = LOW_Y, deckW = DECK_W, rulesX = RULES_X, pk = PK, bk = BK, cardW = CW, cardH = CH, CardAt = cardAt }
local FILL = { 0.06, 0.06, 0.07, 0.97 }
local GOLD, GREEN, RED = { 0.95, 0.76, 0.34 }, { 0.45, 0.85, 0.50 }, { 0.92, 0.38, 0.35 }
local FOLK = { 0.56, 0.72, 0.92 }
AR.KIND = {
    Beast = { 0.44, 0.66, 0.34 }, Humanoid = { 0.80, 0.62, 0.38 }, Undead = { 0.58, 0.50, 0.80 },
    Demon = { 0.82, 0.32, 0.32 }, Elemental = { 0.30, 0.64, 0.88 }, Dragonkin = { 0.88, 0.56, 0.22 },
    Giant = { 0.62, 0.60, 0.52 }, Mechanical = { 0.66, 0.72, 0.78 }, Critter = { 0.60, 0.72, 0.50 },
}
local NO_KIND = { 0.52, 0.52, 0.58 }
AR.RANK_WORD = { elite = "Elite", rareelite = "Rare elite", rare = "Rare", worldboss = "Boss" }
AR.STEP, AR.STEP_MIN, AR.SHOW, AR.ANIM_ATTACK, AR.ANIM_DEATH = 0.42, 0.2, 14, 16, 1
-- A long fight is shown faster: AR.SHOW seconds in all, a step never
-- quicker than AR.STEP_MIN nor slower than AR.STEP.
function AR.StepTime(steps) return max(AR.STEP_MIN, min(AR.STEP, AR.SHOW / max(1, steps))) end

local win, cards, seats, tiles, rows = nil, {}, {}, {}, {}
AR.Cards, AR.Tiles, AR.Rows, AR.Seats = cards, tiles, rows, seats -- (the test)
-- state "ready" | "fight" | "over"; cards (deck records seated), party
-- (their fighters), boss, cast (the forecast), sig, sel (the seat whose
-- rules show), page, result, at (the next event), clock, xp, rose
local S = { state = "ready", page = 1 }
AR.State = S

local function text(parent, size, bold, color)
    local fs = parent:CreateFontString(nil, "OVERLAY")
    ns:SetFont(fs, size, "", bold)
    local c = color or T.text
    fs:SetTextColor(c[1], c[2], c[3])
    return fs
end
local function hex(c) return string.format("|cff%02x%02x%02x", c[1] * 255, c[2] * 255, c[3] * 255) end
-- The colour a fighter's card is edged in.
function AR.ColorOf(f)
    if f.pc then
        local cc = f.cls and RAID_CLASS_COLORS and RAID_CLASS_COLORS[f.cls]
        if cc and plain(cc.r) then return { cc.r, cc.g, cc.b } end
        return FOLK
    end
    if f.folk then return FOLK end
    return AR.KIND[f.t or ""] or NO_KIND
end
-- A fighter's rules as the lines of its card.
function AR.RuleLines(f)
    local lines = {}
    for _, r in ipairs(f.rules or {}) do
        local ab = AR.ABIL[r.d]
        lines[#lines + 1] = hex(GOLD) .. ab.word .. "|r  " .. (r.w == "always" and ab.short or ("when " .. AR.WHEN[r.w][2]))
    end
    return lines
end
local function risk(p)
    local col = p < 0.10 and GREEN or (p < 0.35 and GOLD or RED)
    return hex(col) .. "falls " .. floor(p * 100 + 0.5) .. " in 100|r"
end

-- The creature's picture: asked for when the card is shown, and twice more
-- if nothing has come (the bestiary's page needed the same: 0.1.886).
local function askModel(m, id, try)
    local B = ns.Bestiary
    local r = B and B.view and B.view(id)
    local look
    for d in pairs(type(r) == "table" and type(r.dsp) == "table" and r.dsp or {}) do
        if plain(d) and (not look or d < look) then look = d end
    end
    local ok = false
    if look and m.SetDisplayInfo then ok = pcall(m.SetDisplayInfo, m, look)
    elseif m.SetCreature then ok = pcall(m.SetCreature, m, id) end
    if ok and m.SetFacing then pcall(m.SetFacing, m, 0.45) end
    if (try or 1) < 3 and C_Timer and C_Timer.After then
        C_Timer.After((try or 1) == 1 and 0.4 or 1.2, function()
            if m.wants ~= id or not m:IsVisible() then return end
            local okF, file = pcall(m.GetModelFileID or function() return 1 end, m)
            if not (okF and plain(file) and file > 0) then askModel(m, id, (try or 1) + 1) end
        end)
    end
end

local function makeCard(i)
    local c = CreateFrame("Button", nil, win)
    c:SetSize(CW, CH)
    c:SetFrameLevel(win:GetFrameLevel() + 4) -- (over its side's frame and an empty seat)
    c.i = i
    c.k = select(3, cardAt(i))
    c:SetScale(c.k)
    c.edge = ns.RoundedRect(c, -8, 0, 11, 0.5, 0.5, 0.56, 1)
    ns.RoundedRect(c, -7, 3, 9, 0.075, 0.075, 0.085, 1)
    -- the banner: name, and the card's level (or BOSS) in its corner
    local ban = CreateFrame("Frame", nil, c)
    ban:SetPoint("TOPLEFT", 7, -7)
    ban:SetPoint("TOPRIGHT", -7, -7)
    ban:SetHeight(24)
    c.banner = ns.RoundedRect(ban, -6, 0, 6, 0.2, 0.2, 0.22, 1)
    c.name = text(ban, 11, true)
    c.name:SetPoint("LEFT", 8, 0)
    c.name:SetPoint("RIGHT", -46, 0)
    c.name:SetJustifyH("LEFT")
    c.name:SetWordWrap(false)
    local badge = CreateFrame("Frame", nil, ban)
    badge:SetSize(40, 18)
    badge:SetPoint("RIGHT", -3, 0)
    ns.RoundedRect(badge, -4, 0, 9, 0.05, 0.05, 0.06, 0.92)
    c.badge = text(badge, 10, true, GOLD)
    c.badge:SetPoint("CENTER")
    -- the picture
    local art = CreateFrame("Frame", nil, c)
    art:SetPoint("TOPLEFT", 9, -36)
    art:SetPoint("TOPRIGHT", -9, -36)
    art:SetHeight(116)
    c.artFill = ns.RoundedRect(art, -6, 0, 6, 0.1, 0.1, 0.12, 1)
    local spot = art:CreateTexture(nil, "BACKGROUND", nil, 1)
    spot:SetTexture(MEDIA .. "spot.tga")
    spot:SetSize(150, 150)
    spot:SetPoint("CENTER", 0, -6)
    c.spot = spot
    -- (a player's card has no figure to show: the class's emblem instead)
    c.emblem = art:CreateTexture(nil, "ARTWORK")
    c.emblem:SetSize(72, 72)
    c.emblem:SetPoint("CENTER", 0, 0)
    c.emblem:Hide()
    local clip = CreateFrame("Frame", nil, art)
    clip:SetPoint("TOPLEFT", 2, -2)
    clip:SetPoint("BOTTOMRIGHT", -2, 2)
    clip:SetClipsChildren(true)
    local okM, m = pcall(CreateFrame, "PlayerModel", nil, clip)
    if okM and m then
        m:SetAllPoints(clip)
        m:SetScript("OnAnimFinished", function(self) if not self.down then pcall(self.SetAnimation, self, 0) end end)
        c.model = m
    end
    -- health, under the picture
    local bar = CreateFrame("Frame", nil, c)
    bar:SetPoint("TOPLEFT", art, "BOTTOMLEFT", 0, -4)
    bar:SetPoint("TOPRIGHT", art, "BOTTOMRIGHT", 0, -4)
    bar:SetHeight(5)
    ns.RoundedRect(bar, -6, 0, 2.5, 0.03, 0.03, 0.04, 1)
    c.hpFill = bar:CreateTexture(nil, "ARTWORK")
    c.hpFill:SetPoint("TOPLEFT", 1, -1)
    c.hpFill:SetPoint("BOTTOMLEFT", 1, 1)
    c.hpFill:SetColorTexture(GREEN[1], GREEN[2], GREEN[3], 1)
    c.hpW = CW - 18 - 2
    -- the line of kind and level
    c.kind = text(c, 9, false, T.textDim)
    c.kind:SetPoint("TOPLEFT", bar, "BOTTOMLEFT", 2, -6)
    c.level = text(c, 9, true, T.textDim)
    c.level:SetPoint("TOPRIGHT", bar, "BOTTOMRIGHT", -2, -6)
    -- the box: the card's rules (a boss's tricks), and a line it says
    local box = CreateFrame("Frame", nil, c)
    box:SetPoint("TOPLEFT", bar, "BOTTOMLEFT", 0, -22)
    box:SetPoint("TOPRIGHT", bar, "BOTTOMRIGHT", 0, -22)
    box:SetHeight(72)
    ns.RoundedRect(box, -6, 0, 6, 0.115, 0.115, 0.13, 1)
    c.rules = text(box, 9, false)
    c.rules:SetPoint("TOPLEFT", 7, -6)
    c.rules:SetPoint("TOPRIGHT", -7, -6)
    c.rules:SetJustifyH("LEFT")
    c.rules:SetJustifyV("TOP")
    c.rules:SetSpacing(2)
    c.quote = text(box, 9, false, T.textDim)
    c.quote:SetPoint("BOTTOMLEFT", 7, 6)
    c.quote:SetPoint("BOTTOMRIGHT", -7, 6)
    c.quote:SetJustifyH("LEFT")
    c.quote:SetHeight(22)
    -- the foot: its number in your set, and attack over health
    c.num = text(c, 9, false, T.textDim)
    c.num:SetPoint("BOTTOMLEFT", 11, 11)
    local plate = CreateFrame("Frame", nil, c)
    plate:SetSize(70, 20)
    plate:SetPoint("BOTTOMRIGHT", -8, 7)
    c.plateEdge = ns.RoundedRect(plate, -5, 0, 6, 0.5, 0.5, 0.56, 1)
    ns.RoundedRect(plate, -4, 1.5, 5, 0.05, 0.05, 0.06, 1)
    c.stats = text(plate, 11, true)
    c.stats:SetPoint("CENTER")
    -- numbers that rise off the card in a fight
    local over = CreateFrame("Frame", nil, c)
    over:SetAllPoints(art)
    over:SetFrameLevel(c:GetFrameLevel() + 12)
    c.floats = {}
    for n = 1, 3 do
        local fs = text(over, 15, true)
        fs:SetPoint("CENTER")
        fs:Hide()
        c.floats[n] = fs
    end
    c.over = over
    -- under the card: its level and xp and its risk; in a fight, its fate
    c.under = text(win, 10, true, T.textDim)
    if i > AR.PARTY then
        c.under:SetPoint("TOP", c, "BOTTOM", 0, -5)
    else
        -- (a party card's line stands beside it, and under that its rules
        -- at full size)
        c.under:SetPoint("TOPLEFT", c, "TOPRIGHT", 10, -8)
        c.under:SetWidth(INFO)
        c.under:SetJustifyH("LEFT")
        c.info = text(win, 9, false, T.textDim)
        c.info:SetPoint("TOPLEFT", c.under, "BOTTOMLEFT", 0, -8)
        c.info:SetWidth(INFO)
        c.info:SetJustifyH("LEFT")
        c.info:SetSpacing(3)
    end
    c:SetScript("OnClick", function(self) AR:Pick(self.i) end)
    c:SetScript("OnEnter", function(self) AR.CardTip(self) end)
    c:SetScript("OnLeave", function() GameTooltip:Hide() end)
    c.dx, c.dy, c.lift = 0, 0, 0
    return c
end

-- A card's tooltip (a card on the table, or a tile of the deck).
function AR.CardTip(c)
    local f, card = c.f, c.card
    if not f then
        if card then
            ns.TipAnchor(c)
            GameTooltip:SetText(card.n or "A card", 1, 1, 1)
            GameTooltip:AddLine("Your bestiary no longer knows this one, so it can't fight.", 0.6, 0.6, 0.65, true)
            GameTooltip:Show()
        end
        return
    end
    ns.TipAnchor(c)
    GameTooltip:SetText(f.name, 1, 1, 1)
    if f.boss then
        GameTooltip:AddLine("A boss: far tougher than its card in your set, and it fights your whole party alone. Its tricks come by chance.", 0.86, 0.89, 0.94, true)
        local a = AR.Bank()
        local wins = a and f.id and a.beaten[f.id]
        if wins then GameTooltip:AddLine("Beaten " .. wins .. (wins == 1 and " time." or " times."), GREEN[1], GREEN[2], GREEN[3]) end
    elseif card then
        if card.dead then
            GameTooltip:AddLine("Fallen" .. (card.by and (" to " .. card.by) or "") .. ". Gone for good.", RED[1], RED[2], RED[3], true)
        end
        local lv = f.clv or 1
        GameTooltip:AddDoubleLine("Card level", lv >= AR.LEVEL_MAX and (lv .. "  (the highest)") or (lv .. "  (" .. (card.xp or 0) .. " of " .. AR.Need(lv) .. " xp)"), 0.6, 0.6, 0.65, 0.86, 0.89, 0.94)
        if card.w then GameTooltip:AddDoubleLine("Bosses beaten", tostring(card.w), 0.6, 0.6, 0.65, 0.86, 0.89, 0.94) end
    end
    GameTooltip:AddLine(" ")
    GameTooltip:AddDoubleLine("Attack", tostring(f.atk), 0.6, 0.6, 0.65, 0.86, 0.89, 0.94)
    GameTooltip:AddDoubleLine("Health", tostring(f.hp), 0.6, 0.6, 0.65, 0.86, 0.89, 0.94)
    GameTooltip:AddLine("In a fight every blow lands harder than on the card, so it is over in a few rounds.", 0.6, 0.6, 0.65, true)
    if f.boss then
        for _, k in ipairs(AR.Tricks(f)) do
            GameTooltip:AddLine(" ")
            GameTooltip:AddLine(k[2], GOLD[1], GOLD[2], GOLD[3])
            GameTooltip:AddLine(k[4], 0.86, 0.89, 0.94, true)
        end
    else
        for _, d in ipairs(AR.Abilities(f)) do
            GameTooltip:AddLine(" ")
            GameTooltip:AddLine(AR.ABIL[d].word, GOLD[1], GOLD[2], GOLD[3])
            GameTooltip:AddLine(AR.ABIL[d].long, 0.86, 0.89, 0.94, true)
        end
        if c.tile and card and not card.dead then
            GameTooltip:AddLine(" ")
            GameTooltip:AddLine(c.seated and "Click to take it out of the party." or "Click to seat it in the party.", 0.6, 0.6, 0.65)
        elseif not c.tile then
            GameTooltip:AddLine(" ")
            GameTooltip:AddLine("Click to set its rules.", 0.6, 0.6, 0.65)
        end
    end
    GameTooltip:Show()
end

local function place(c)
    c:ClearAllPoints()
    -- (a scaled frame's place is counted in its own units)
    local x, y, k = cardAt(c.i)
    c:SetPoint("TOPLEFT", win, "TOPLEFT", x / k + c.dx, -(y / k) + c.dy + c.lift)
end
local function setHealth(c, hp)
    local share = c.f and c.f.hp > 0 and max(0, min(1, hp / c.f.hp)) or 0
    c.hpFill:SetWidth(max(0.5, c.hpW * share))
    local col = share > 0.5 and GREEN or (share > 0.25 and GOLD or RED)
    c.hpFill:SetVertexColor(col[1], col[2], col[3], 1)
    c.hpFill:SetShown(share > 0)
end
local function float(c, words, col)
    local fs = c.floats[1]
    for _, f in ipairs(c.floats) do if not f:IsShown() then fs = f break end end
    fs:SetText(words)
    fs:SetTextColor(col[1], col[2], col[3])
    fs.t = 0
    fs.x = (c.floatSide or 1) * 22
    c.floatSide = -(c.floatSide or 1)
    fs:Show()
end

-- A fighter onto a card of the table. The picture is asked for only when
-- the card shows someone else than before.
local function fillCard(c, f)
    local who = (f.boss and "b" or "c") .. tostring(f.u or f.id)
    c.f, c.card = f, f.card
    c:Show()
    c:SetAlpha(1)
    c.dx, c.dy, c.downAt = 0, 0, nil
    local col = AR.ColorOf(f)
    c.col, c.foil = col, (f.boss or AR.RANK[f.rank or ""] ~= nil) and true or false
    c.edge(col[1], col[2], col[3], 1)
    c.plateEdge(col[1], col[2], col[3], 1)
    c.banner(col[1] * 0.42, col[2] * 0.42, col[3] * 0.42, 1)
    c.artFill(col[1] * 0.16 + 0.03, col[2] * 0.16 + 0.03, col[3] * 0.16 + 0.03, 1)
    c.spot:SetVertexColor(col[1], col[2], col[3], 0.28)
    c.name:SetText(f.name)
    c.badge:SetText(f.boss and "BOSS" or ("Lv " .. (f.clv or 1)))
    if f.pc then
        local word = f.cls and (f.cls:sub(1, 1) .. f.cls:sub(2):lower()) or "Adventurer"
        c.kind:SetText("Player · " .. word)
    elseif f.folk then
        c.kind:SetText((f.t or "Friend") .. " · Friendly")
    else
        c.kind:SetText((f.t or "Creature") .. (f.f and (" · " .. f.f) or ""))
    end
    local rw = AR.RANK_WORD[f.rank or ""]
    c.level:SetText("Lv " .. f.lvl .. (rw and ("  " .. hex(GOLD) .. rw .. "|r") or ""))
    local lines
    if f.boss then
        lines = {}
        for n, k in ipairs(AR.Tricks(f)) do
            if n <= 3 then lines[#lines + 1] = hex(GOLD) .. k[2] .. "|r  " .. k[3] end
        end
    else
        lines = AR.RuleLines(f)
    end
    local quote = AR.Quote(f.id)
    if #lines == 0 and not quote then lines[1] = hex(T.textDim) .. (f.boss and "No tricks. It just hits." or "No rules. It just strikes.") .. "|r" end
    c.rules:SetText(table.concat(lines, "\n"))
    if c.info then c.info:SetText(table.concat(lines, "\n")) end
    c.quote:SetText(quote and #lines <= 2 and ("\"" .. quote .. "\"") or "")
    c.num:SetText(f.num and string.format("#%03d", f.num) or (f.rung and ("Rung " .. f.rung) or ""))
    c.stats:SetText(f.atk .. " / " .. f.hp)
    setHealth(c, f.hp)
    for _, fs in ipairs(c.floats) do fs:Hide() end
    if c.who ~= who then
        c.who = who
        c.emblem:Hide()
        if c.model then
            c.model.wants, c.model.down = f.id, false
            if f.pc then
                c.model:Hide()
            else
                c.model:Show()
                pcall(c.model.ClearModel, c.model)
                askModel(c.model, f.id, 1)
            end
        end
        if f.pc and ns.ClassEmblem then
            local ok, file, r, g, b = pcall(ns.ClassEmblem, f.cls)
            if ok and file then
                c.emblem:SetTexture(file)
                c.emblem:SetVertexColor(r or 1, g or 1, b or 1, 0.9)
                c.emblem:Show()
            end
        end
    elseif c.model and not f.pc then
        c.model.down = false
        pcall(c.model.SetAnimation, c.model, 0)
    end
    place(c)
end
-- The fighter number `i` of the fight on the table: the party's cards sit
-- in seats 1 to 3, the boss in the fourth.
local function cardOf(i)
    if i == #S.party + 1 then return cards[4] end
    return cards[i]
end

local function makeTile(i)
    local b = CreateFrame("Button", nil, win)
    b:SetSize(TW, TH)
    local col, row = (i - 1) % PER, floor((i - 1) / PER)
    b:SetPoint("TOPLEFT", win, "TOPLEFT", RIGHT_X + col * (TW + TGAP), -(LOW_Y + 18 + row * (TH + TGAP)))
    b.edge = ns.RoundedRect(b, -8, 0, 7, 0.3, 0.3, 0.34, 1)
    ns.RoundedRect(b, -7, 1.5, 6, 0.085, 0.085, 0.095, 1)
    b.name = text(b, 9, true)
    b.name:SetPoint("TOPLEFT", 6, -6)
    b.name:SetPoint("TOPRIGHT", -6, -6)
    b.name:SetJustifyH("LEFT")
    b.name:SetWordWrap(false)
    b.sub = text(b, 8, false, T.textDim)
    b.sub:SetPoint("BOTTOMLEFT", 6, 6)
    b.mark = text(b, 8, true, T.accent)
    b.mark:SetPoint("BOTTOMRIGHT", -6, 6)
    b.tile = true
    b:SetScript("OnClick", function(self) if self.card then AR:Toggle(self.card) end end)
    b:SetScript("OnEnter", function(self) AR.CardTip(self) end)
    b:SetScript("OnLeave", function() GameTooltip:Hide() end)
    return b
end

-- The seat whose rules the panel shows: its card and fighter, or nothing.
local function picked()
    if S.state ~= "ready" or not S.sel then return nil end
    return S.cards and S.cards[S.sel], S.party and S.party[S.sel]
end
local function makeRow(i)
    local row = { whenOpts = {}, doOpts = {} }
    local y = -(LOW_Y + 18 + (i - 1) * 28)
    row.num = text(win, 10, true, T.textDim)
    row.num:SetPoint("TOPLEFT", win, "TOPLEFT", RULES_X, y - 5)
    row.num:SetText(i .. ".")
    row.when = ns.Dropdown(win, {
        options = function()
            for n = #row.whenOpts, 1, -1 do row.whenOpts[n] = nil end
            for _, w in ipairs(AR.WHENS) do row.whenOpts[#row.whenOpts + 1] = { key = w, label = AR.WHEN[w][1] } end
            return row.whenOpts
        end,
        get = function()
            local card, f = picked()
            if not card then return "always" end
            return (AR.Slot(card, f, i))
        end,
        set = function(v)
            local card, f = picked()
            if not card then return end
            AR.SetSlot(card, f, i, v, nil)
            AR:Refresh()
        end,
        h = 22, font = 10, minW = 130 })
    row.when:SetPoint("TOPLEFT", win, "TOPLEFT", RULES_X + 16, y)
    row.act = ns.Dropdown(win, {
        options = function()
            for n = #row.doOpts, 1, -1 do row.doOpts[n] = nil end
            row.doOpts[1] = { key = "none", label = "Nothing" }
            local _, f = picked()
            for _, d in ipairs(f and AR.Abilities(f) or {}) do row.doOpts[#row.doOpts + 1] = { key = d, label = AR.ABIL[d].word } end
            row.doOpts[#row.doOpts + 1] = { key = "strike", label = "Strike" }
            row.doOpts[#row.doOpts + 1] = { key = "withdraw", label = "Withdraw" }
            return row.doOpts
        end,
        get = function()
            local card, f = picked()
            if not card then return "none" end
            local _, d = AR.Slot(card, f, i)
            return d
        end,
        set = function(v)
            local card, f = picked()
            if not card then return end
            AR.SetSlot(card, f, i, nil, v)
            AR:Refresh()
        end,
        h = 22, font = 10, minW = 86 })
    row.act:SetPoint("TOPRIGHT", win, "TOPRIGHT", -SIDE, y)
    return row
end

local function count(t)
    local n = 0
    for _ in pairs(t) do n = n + 1 end
    return n
end
-- The setup as it stands: the party's fighters, the boss, the forecast.
function AR.Setup(a)
    AR.scale = AR.scale or AR.BookScale()
    AR.ladder = AR.ladder or AR.Ladder()
    local given = AR.Starter(a, AR.ladder)
    if given > 0 then ns:Print("Your first " .. given .. (given == 1 and " card is" or " cards are") .. " in the deck: the weakest creatures you have met.") end
    S.cards, S.party = AR.Party(a, AR.scale)
    S.rung = AR.RungOf(a, AR.ladder)
    S.boss = S.rung and AR.Boss(AR.ladder[S.rung]) or nil
    if S.sel and not S.cards[S.sel] then S.sel = nil end
    if S.boss and #S.party > 0 then
        local sig, seed = AR.Signature(S.party, S.boss)
        if sig ~= S.sig then S.sig, S.cast = sig, AR.Forecast(S.party, S.boss, seed) end
    else
        S.sig, S.cast = nil, nil
    end
end
local function underWords(i)
    local card, f = S.cards[i], S.party[i]
    local lv = f.clv or 1
    local words = lv >= AR.LEVEL_MAX and ("Level " .. lv) or ("Level " .. lv .. " · " .. (card.xp or 0) .. "/" .. AR.Need(lv))
    if S.cast then words = words .. " · " .. risk(S.cast.fall[i] or 0) end
    return words
end

-- Everything on the window that follows the state.
function AR:Refresh()
    if not win then return end
    local a = AR.Bank()
    if not a then return end
    local ready, fighting = S.state == "ready", S.state == "fight"
    if ready then
        AR.Setup(a)
        for i = 1, AR.PARTY do
            local c, f = cards[i], S.party[i]
            if f then
                c.lift = S.sel == i and 8 or 0
                fillCard(c, f)
                c.under:SetText(underWords(i))
                c.under:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
            else
                c:Hide()
                c.f, c.card, c.who = nil, nil, nil
                c.under:SetText("")
                if c.info then c.info:SetText("") end
                if c.model then c.model.wants = nil end
            end
            seats[i]:SetShown(not f and S.boss ~= nil)
        end
        local bc = cards[4]
        if S.boss then
            bc.lift = 0
            fillCard(bc, S.boss)
            local wins = S.boss.id and a.beaten[S.boss.id]
            bc.under:SetText("Boss " .. S.rung .. " of " .. #AR.ladder .. (wins and (" · beaten " .. wins) or ""))
            bc.under:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
        else
            bc:Hide()
            bc.f, bc.who = nil, nil
            bc.under:SetText("")
        end
        if not S.boss then
            win.line:SetText("")
        elseif #S.party == 0 then
            win.line:SetText("Seat up to three cards from your deck. A card that falls in a fight is gone for good.")
        else
            win.line:SetText(string.format("Your party beats %s in %d of 100 trial fights. A win is worth %d xp to each card left standing.",
                S.boss.name, floor(S.cast.win * 100 + 0.5), AR.XpFor(S.cast.win)))
        end
        win.line:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
        win.partySide.note:SetText(S.boss and (#S.party .. " of " .. AR.PARTY .. " seated") or "")
        local odds = S.boss ~= nil and #S.party > 0 and S.cast ~= nil
        win.odds:SetShown(odds)
        win.oddsNote:SetShown(odds)
        if odds then
            win.odds:SetText(floor(S.cast.win * 100 + 0.5) .. " in 100")
            win.oddsNote:SetText("trial fights won\n" .. AR.XpFor(S.cast.win) .. " xp for a win")
        end
    end
    win.empty:SetShown(ready and not S.boss)
    win.vs:SetShown(S.boss ~= nil)
    -- the deck
    local list = AR.DeckList(a)
    local pages = max(1, math.ceil(#list / (PER * ROWS)))
    S.page = max(1, min(pages, S.page or 1))
    local seated = {}
    for _, u in ipairs(a.party) do seated[u] = true end
    for n, b in ipairs(tiles) do
        local card = list[(S.page - 1) * PER * ROWS + n]
        b.card = card
        b:SetShown(card ~= nil)
        if card then
            local f = AR.OfCard(card, AR.scale or 1)
            b.f, b.seated = f, seated[card.u] and true or false
            local col = f and AR.ColorOf(f) or NO_KIND
            b.name:SetText(card.n or (f and f.name) or "?")
            b.sub:SetText(f and ("Lv " .. (f.clv or 1) .. "  " .. f.atk .. "/" .. f.hp) or "unknown")
            b:SetAlpha(card.dead and 0.4 or 1)
            if card.dead then
                b.edge(0.3, 0.3, 0.34, 1)
                b.mark:SetText("Fallen")
                b.mark:SetTextColor(RED[1], RED[2], RED[3])
            elseif b.seated then
                b.edge(T.accent[1], T.accent[2], T.accent[3], 1)
                b.mark:SetText("Seated")
                b.mark:SetTextColor(T.accent[1], T.accent[2], T.accent[3])
            else
                b.edge(col[1] * 0.7, col[2] * 0.7, col[3] * 0.7, 1)
                b.mark:SetText("")
            end
        else
            b.f = nil
        end
    end
    local living = 0
    for _, card in ipairs(a.deck) do if not card.dead then living = living + 1 end end
    win.deckLabel:SetText("YOUR DECK  " .. hex(T.text) .. living .. "|r" .. (a.fallen > 0 and ("   " .. a.fallen .. " fallen") or ""))
    win.prev:SetShown(pages > 1)
    win.next:SetShown(pages > 1)
    win.pageText:SetText(pages > 1 and (S.page .. " / " .. pages) or "")
    win.finds:SetText("Cards are rare finds from kills, talks and groups: " .. a.rolls .. (a.rolls == 1 and " chance" or " chances") .. " so far, " .. a.found .. " found.")
    win.shell:SetSubtitle(a.fights == 0 and "Build a party from your deck and take on a boss."
        or (a.won .. " of " .. a.fights .. (a.fights == 1 and " fight won · " or " fights won · ") .. count(a.beaten) .. " of " .. #(AR.ladder or {}) .. " bosses beaten"))
    -- the rules of the seat picked
    local card, f = picked()
    win.rulesLabel:SetText(card and ("RULES  " .. hex(T.text) .. f.name .. "|r") or "RULES")
    win.rulesHint:SetText(card and "The first rule that fits is used each turn. Else it strikes."
        or (ready and #(S.party or {}) > 0 and "Click a card of your party to set what it does, and when." or ""))
    for _, row in ipairs(rows) do
        row.num:SetShown(card ~= nil)
        row.when:SetShown(card ~= nil)
        row.act:SetShown(card ~= nil)
        if card then
            if row.when.Refresh then row.when:Refresh() end
            if row.act.Refresh then row.act:Refresh() end
        end
    end
    -- the footer
    local canStep = ready and S.boss ~= nil
    win.weaker:SetShown(canStep)
    win.stronger:SetShown(canStep)
    win.bossLabel:SetShown(canStep)
    win.go:SetShown(S.boss ~= nil)
    win.go:SetLabel(ready and "Fight!" or (fighting and "Skip" or "Continue"))
    win.go:SetEnabled(not ready or #(S.party or {}) > 0)
    win.go:Repaint()
end

-- A card of the deck clicked: into the party or out of it.
function AR:Toggle(card)
    local a = AR.Bank()
    if not a or S.state ~= "ready" or not card or card.dead then return end
    local how = AR.Seat(a, card.u)
    S.sel = nil
    self:Refresh()
    AR.Sound(how == "in" and "seat" or (how == "out" and "unseat" or "no"))
    if not how and win then
        win.line:SetText("The party is full. Click a seated card in your deck to take it out first.")
        win.line:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    end
end
-- A card on the table clicked: its rules are shown (again: put away).
function AR:Pick(i)
    if S.state ~= "ready" or i > AR.PARTY or not (S.party and S.party[i]) then return end
    S.sel = S.sel ~= i and i or nil
    self:Refresh()
    AR.Sound("pick")
end
-- Another boss: `d` rungs up or down the ladder.
function AR:Rung(d)
    local a = AR.Bank()
    if not a or S.state ~= "ready" or not (AR.ladder and S.rung) then return end
    local at = max(1, min(#AR.ladder, S.rung + d))
    local moved = at ~= S.rung
    a.boss = AR.ladder[at].id
    self:Refresh()
    AR.Sound(moved and "boss" or "no")
end
-- The fight is worked out and settled at once; what follows is the showing.
function AR:Fight()
    local a = AR.Bank()
    if S.state ~= "ready" or not (a and S.boss and S.party and #S.party > 0) then return end
    S.result = AR.Battle(S.party, S.boss, AR.Rng(AR.Seed()), true)
    S.xp, S.rose = AR.Settle(a, S.cards, S.boss, S.result, S.cast and S.cast.win or 0.5)
    S.state, S.at, S.clock, S.sel = "fight", 1, 0, nil
    S.step = AR.StepTime(#S.result.events)
    S.all = {}
    for i, f in ipairs(S.party) do S.all[i] = f end
    S.all[#S.all + 1] = S.boss
    for i = 1, 4 do
        local c = cards[i]
        if c.f then
            c.lift = 0
            place(c)
            c.under:SetText("")
        end
    end
    self:Refresh()
    AR.Sound("start")
end
-- One step of the fight shown on the cards (`quiet`: skipped through, unheard).
function AR.Step(e, quiet)
    local A, D = e.a and cardOf(e.a), e.t and cardOf(e.t)
    if e.k == "hit" or e.k == "spell" then
        A.dy = 10
        D.dx = 7
        setHealth(D, e.hp)
        float(D, "-" .. e.dmg, e.k == "spell" and { 0.62, 0.78, 0.96 } or { 1, 1, 1 })
        if A.model then pcall(A.model.SetAnimation, A.model, AR.ANIM_ATTACK) end
    elseif e.k == "miss" then
        A.dy = 6
        float(D, "miss", T.textDim)
    elseif e.k == "tick" then
        setHealth(D, e.hp)
        float(D, "-" .. e.dmg, GREEN)
    elseif e.k == "skip" then
        float(A, "stunned", GOLD)
    elseif e.k == "mend" then
        A.dy = 6
        setHealth(D, e.hp)
        float(D, "+" .. e.heal, GREEN)
    elseif e.k == "guard" then
        A.dy = 8
        float(A, "Guard", GOLD)
    elseif e.k == "leave" then
        A:SetAlpha(0.38)
        A.under:SetText("Withdrew")
        A.under:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
    elseif e.k == "stun" or e.k == "venom" or e.k == "plague" or e.k == "hex" or e.k == "bane" then
        local word = e.k == "stun" and "Stun" or (e.k == "venom" and "Venom") or (e.k == "plague" and "Plague") or (e.k == "hex" and "Hex") or "Bane"
        float(D, word, GOLD)
    elseif e.k == "down" then
        setHealth(D, 0)
        D:SetAlpha(0.38)
        D.under:SetText(D == cards[4] and "BEATEN" or "FALLEN")
        D.under:SetTextColor(RED[1], RED[2], RED[3])
        if D.model then
            D.model.down = true
            pcall(D.model.SetAnimation, D.model, AR.ANIM_DEATH)
        end
    end
    win.line:SetText(AR.Words(e, S.all))
    win.line:SetTextColor(T.text[1], T.text[2], T.text[3])
    -- (heard only while the fight is watched step by step; the boss going
    -- down is the win's sound, a moment later)
    if not quiet then
        local key = AR.SND_OF[e.k]
        if e.k == "down" and D ~= cards[4] then key = "fall" end
        if key then AR.Sound(key) end
    end
end
-- The fight is over on the table: who stands, who is gone, what was earned.
function AR:Finish()
    local res = S.result
    S.state = "over"
    local lost = {}
    for i, f in ipairs(S.party) do
        local c = cards[i]
        if res.fell[i] then
            lost[#lost + 1] = f.name
        elseif res.left[i] then
            c.under:SetText("Withdrew")
        elseif res.won then
            local rose = S.rose and S.rose[i] or 0
            c.under:SetText(rose > 0 and "LEVEL UP" or ("+" .. S.xp .. " xp"))
            c.under:SetTextColor((rose > 0 and GOLD or GREEN)[1], (rose > 0 and GOLD or GREEN)[2], (rose > 0 and GOLD or GREEN)[3])
        else
            c.under:SetText("Still standing")
            c.under:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
        end
    end
    local gone = #lost > 0 and (" Lost for good: " .. table.concat(lost, ", ") .. ".") or ""
    if res.out == "win" then
        win.line:SetText(S.boss.name .. " is beaten! " .. S.xp .. " xp to each card left standing." .. gone)
        win.line:SetTextColor(GREEN[1], GREEN[2], GREEN[3])
    elseif res.out == "loss" then
        win.line:SetText(S.boss.name .. " wins." .. gone)
        win.line:SetTextColor(RED[1], RED[2], RED[3])
    else
        win.line:SetText("Time is called with " .. S.boss.name .. " still standing. Nothing earned." .. gone)
        win.line:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    end
    self:Refresh()
    -- (a fight ended by closing the window ends unheard)
    if win:IsShown() then
        AR.Sound(res.out == "win" and "win" or (res.out == "loss" and "loss" or "time"))
        local rose = false
        for i in ipairs(S.party) do
            if res.won and S.rose and (S.rose[i] or 0) > 0 then rose = true end
        end
        if rose then
            if C_Timer and C_Timer.After then
                C_Timer.After(AR.SND_LEVEL_AFTER, function() AR.Sound("level") end)
            else
                AR.Sound("level")
            end
        end
    end
end
-- The button on the right: fight, skip to the end, or back to the deck.
function AR:Go()
    if S.state == "ready" then return self:Fight() end
    if S.state == "fight" then
        local ev = S.result.events
        while S.at <= #ev do
            AR.Step(ev[S.at], true)
            S.at = S.at + 1
        end
        return self:Finish()
    end
    S.state, S.result, S.sig = "ready", nil, nil
    self:Refresh()
end
-- Every frame while the window is up: the fight's steps, the cards' moves,
-- the numbers rising, a foil's shimmer.
function AR.Tick(_, dt)
    if not win then return end
    S.now = (S.now or 0) + dt
    if S.state == "fight" then
        S.clock = S.clock + dt
        if S.clock >= (S.step or AR.STEP) then
            S.clock = 0
            local e = S.result.events[S.at]
            if e then
                AR.Step(e)
                S.at = S.at + 1
            else
                AR:Finish()
            end
        end
    end
    for i = 1, 4 do
        local c = cards[i]
        if c.f then
            if c.dx ~= 0 or c.dy ~= 0 then
                c.dx = abs(c.dx) < 0.5 and 0 or -c.dx * 0.6
                c.dy = c.dy < 0.5 and 0 or c.dy * 0.7
                place(c)
            end
            for _, fs in ipairs(c.floats) do
                if fs:IsShown() then
                    fs.t = fs.t + dt
                    if fs.t >= 0.8 then
                        fs:Hide()
                    else
                        fs:ClearAllPoints()
                        fs:SetPoint("CENTER", c.over, "CENTER", fs.x, 6 + fs.t * 44)
                        fs:SetAlpha(fs.t < 0.5 and 1 or max(0, 1 - (fs.t - 0.5) / 0.3))
                    end
                end
            end
            if c.foil and c.col then
                local k = 0.5 + 0.5 * math.sin(S.now * 2.2 + i * 1.3)
                c.edge(c.col[1] + (1 - c.col[1]) * k * 0.75, c.col[2] + (0.9 - c.col[2]) * k * 0.75, c.col[3] + (0.6 - c.col[3]) * k * 0.75, 1)
            end
        end
    end
end

local function build()
    win = CreateFrame("Frame", "MeniscusArena", UIParent)
    win:SetSize(W, H)
    local function fit()
        local ok, uh = pcall(UIParent.GetHeight, UIParent)
        win:SetScale(AR.Fit(ok and uh or nil, H))
    end
    win:SetFrameStrata("HIGH")
    win:SetToplevel(true)
    win:SetClampedToScreen(true)
    win:EnableMouse(true)
    win:SetMovable(true)
    win:RegisterForDrag("LeftButton")
    win:SetScript("OnDragStart", win.StartMoving)
    win:SetScript("OnDragStop", win.StopMovingOrSizing)
    win:SetPoint("CENTER", 0, 20)
    win:Hide()
    table.insert(UISpecialFrames, "MeniscusArena")
    ns.RoundedRect(win, -8, 0, 14, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(win, -7, 1, 13, unpack(FILL))
    win.shell = ns:CreateShell(win)
    win.shell:SetTitle("The Arena")
    win.shell:SetIcon("Interface/Icons/INV_Misc_Book_09")
    local back = ns.Pill(win, "Bestiary", function()
        win:Hide()
        local B = ns.Bestiary
        if B and B.Open then pcall(B.Open, B) end
    end, { h = 22, pad = 22, minW = 0 })
    back:SetPoint("TOPRIGHT", win, "TOPRIGHT", -20, -((ns.SHELL_H or 92) - 32))
    win.shell:Lift(back)
    -- the table: the party's side on the left, the boss's on the right
    local function side(x, w, h, label)
        local p = CreateFrame("Frame", nil, win)
        p:SetSize(w, h)
        p:SetPoint("TOPLEFT", win, "TOPLEFT", x, -TOP)
        p:SetFrameLevel(win:GetFrameLevel() + 1)
        ns.RoundedRect(p, -8, 0, 12, 0.15, 0.15, 0.17, 1)
        ns.RoundedRect(p, -7, 1, 11, 0.042, 0.042, 0.05, 1)
        p.label = text(p, 10, true, T.textDim)
        p.label:SetPoint("TOPLEFT", p, "TOPLEFT", PAD + 2, -8)
        p.label:SetText(label)
        p.note = text(p, 10, false, T.textDim)
        p.note:SetPoint("TOPRIGHT", p, "TOPRIGHT", -(PAD + 2), -8)
        return p
    end
    win.partySide = side(SIDE, PARTY_W, PANEL_H, "YOUR PARTY")
    win.bossSide = side(BOSS_X, BOSS_W, BOSS_H, "THE BOSS")
    -- (VS in the room left of the boss, level with its card's middle; what
    -- to expect in the room right of it)
    win.vs = text(win, 22, true, GOLD)
    win.vs:SetPoint("CENTER", win, "TOPLEFT", (SIDE + PARTY_W + BOSS_X) / 2, -(TOP + HEAD + BH / 2))
    win.vs:SetText("VS")
    win.odds = text(win, 16, true)
    win.odds:SetPoint("CENTER", win, "TOPLEFT", (BOSS_X + BOSS_W + W - SIDE) / 2, -(TOP + HEAD + BH / 2 - 10))
    win.oddsNote = text(win, 10, false, T.textDim)
    win.oddsNote:SetPoint("TOP", win.odds, "BOTTOM", 0, -6)
    win.oddsNote:SetJustifyH("CENTER")
    win.oddsNote:SetSpacing(3)
    for i = 1, AR.PARTY do
        local seat = CreateFrame("Frame", nil, win)
        local sx, sy = cardAt(i)
        seat:SetSize(PW, PH)
        seat:SetFrameLevel(win:GetFrameLevel() + 2)
        seat:SetPoint("TOPLEFT", win, "TOPLEFT", sx, -sy)
        ns.RoundedRect(seat, -8, 0, 11, 0.16, 0.16, 0.18, 1)
        ns.RoundedRect(seat, -7, 1.5, 10, 0.07, 0.07, 0.08, 1)
        local words = text(seat, 10, false, T.textDim)
        words:SetPoint("CENTER")
        words:SetText("An empty seat")
        seat:Hide()
        seats[i] = seat
    end
    for i = 1, 4 do cards[i] = makeCard(i) end
    win.empty = text(win, 12, false, T.textDim)
    win.empty:SetPoint("CENTER", win, "TOPLEFT", RIGHT_X + RIGHT_W / 2, -(TOP + HEAD + BH / 2))
    win.empty:SetText("The arena needs creatures from your bestiary. Go and meet some.")
    win.line = text(win, 11, false, T.textDim)
    win.line:SetPoint("TOP", win, "TOP", 0, -LINE_Y)
    win.line:SetWidth(W - 40)
    win.line:SetWordWrap(false)
    -- the deck
    win.deckLabel = text(win, 10, true, T.textDim)
    win.deckLabel:SetPoint("TOPLEFT", win, "TOPLEFT", RIGHT_X, -LOW_Y)
    for i = 1, PER * ROWS do tiles[i] = makeTile(i) end
    win.next = ns.Pill(win, ">", function() S.page = (S.page or 1) + 1; AR:Refresh() end, { h = 16, pad = 12, minW = 0, font = 10 })
    win.next:SetPoint("TOPRIGHT", win, "TOPLEFT", RIGHT_X + DECK_W, -(LOW_Y - 3))
    win.prev = ns.Pill(win, "<", function() S.page = (S.page or 1) - 1; AR:Refresh() end, { h = 16, pad = 12, minW = 0, font = 10 })
    win.prev:SetPoint("RIGHT", win.next, "LEFT", -4, 0)
    win.pageText = text(win, 9, false, T.textDim)
    win.pageText:SetPoint("RIGHT", win.prev, "LEFT", -6, 0)
    -- the rules of the seat picked
    win.rulesLabel = text(win, 10, true, T.textDim)
    win.rulesLabel:SetPoint("TOPLEFT", win, "TOPLEFT", RULES_X, -LOW_Y)
    for i = 1, AR.SLOTS do rows[i] = makeRow(i) end
    win.rulesHint = text(win, 9, false, T.textDim)
    win.rulesHint:SetPoint("TOPLEFT", win, "TOPLEFT", RULES_X, -(LOW_Y + 18 + AR.SLOTS * 28 + 2))
    win.rulesHint:SetWidth(RULES_W)
    win.rulesHint:SetJustifyH("LEFT")
    -- the footer: the boss's ladder, the finds, the button
    local foot = ns:CreateFooter(win, FOOT_H)
    win.foot = foot
    win.go = ns.Pill(foot, "Fight!", function() AR:Go() end, { h = 24, pad = 26, minW = 86, primary = true })
    win.go:SetPoint("RIGHT", foot, "RIGHT", -14, 0)
    -- (which boss: the two pills stand under its card, in its side)
    local stepW = (BW - 6) / 2
    win.weaker = ns.Pill(win, "Weaker", function() AR:Rung(IsShiftKeyDown and IsShiftKeyDown() and -10 or -1) end, { h = 22, pad = 16, minW = stepW })
    win.weaker:SetPoint("TOPLEFT", win, "TOPLEFT", BOSS_X + PAD, -STEP_Y)
    win.stronger = ns.Pill(win, "Stronger", function() AR:Rung(IsShiftKeyDown and IsShiftKeyDown() and 10 or 1) end, { h = 22, pad = 16, minW = stepW })
    win.stronger:SetPoint("TOPRIGHT", win, "TOPLEFT", BOSS_X + PAD + BW, -STEP_Y)
    win.bossLabel = text(foot, 10, false, T.textDim)
    win.bossLabel:SetPoint("RIGHT", win.go, "LEFT", -14, 0)
    win.bossLabel:SetText("Hold shift on Weaker or Stronger: ten rungs")
    win.finds = text(foot, 9, false, T.textDim)
    win.finds:SetPoint("LEFT", foot, "LEFT", SIDE, 0)
    win.finds:SetPoint("RIGHT", win.bossLabel, "LEFT", -12, 0)
    win.finds:SetJustifyH("LEFT")
    win.finds:SetWordWrap(false)
    local tick = CreateFrame("Frame", nil, win)
    tick:SetScript("OnUpdate", function(self, dt)
        if ns.Timed then ns.Timed("arena", AR.Tick, self, dt) else AR.Tick(self, dt) end
    end)
    win:SetScript("OnShow", function()
        pcall(fit)
        AR:Refresh()
    end)
    win:SetScript("OnHide", function()
        -- (a fight being shown is shown to its end unseen: it was settled when it began)
        if S.state == "fight" then pcall(AR.Go, AR) end
        for _, c in ipairs(cards) do
            if c.model then c.model.wants = nil end
            c.who = nil
        end
    end)
    return true
end

function AR:Open()
    if not self.db then return ns:Print("The arena is switched off.") end
    if not (ns.Bestiary and ns.Bestiary.view) then return ns:Print("The arena needs the bestiary.") end
    if not win then
        local ok, err = pcall(build)
        if not ok then
            if MinimalUIDB then MinimalUIDB.arenafail = tostring(err) end
            win = nil
            return ns:Print("The arena could not be set up (the fault is on record).")
        end
    end
    if win:IsShown() then win:Hide() else win:Show() end
end
local function command(rest)
    if rest == "sounds" then
        if not AR.db then return ns:Print("The arena is switched off.") end
        AR.db.sounds = AR.db.sounds == false
        ns:Print("Arena sounds: " .. (AR.db.sounds and "on." or "off."))
        if AR.db.sounds then AR.Sound("start") end
        return
    end
    AR:Open()
end

-- ON THE SHELF since 0.1.918 (Core.lua, `ns.FEATURES.arena`; since 0.1.927
-- a machine can have it on for itself: `/men feature arena on`). While it is
-- off nothing below runs: no `db` (so no pill on the bestiary, which asks
-- for it, and `AR:Open` and `AR.Sound` do nothing), no command, no ear on
-- kills and talks (so no card is ever found), no window. The deck in the
-- saved file is left as it is.
function AR:OnInit(db)
    if not (ns.Feature and ns.Feature("arena")) then return end
    self.db = db
    ns.commands = ns.commands or {}
    ns.commands.arena = command
    local B = ns.Bestiary
    if not B then return end
    -- (something learned changes who stands where on the ladder and what a
    -- card is worth; the setup on the table is worked out anew when shown)
    if B.OnChange then pcall(B.OnChange, function() AR.ladder, AR.scale = nil, nil end) end
    if B.OnKill then pcall(B.OnKill, function(id) pcall(AR.KillRoll, id) end) end
    if B.OnTalk then pcall(B.OnTalk, function(id) pcall(AR.TalkRoll, id) end) end
    AR.Found = function()
        if win and win:IsShown() and S.state ~= "fight" then AR:Refresh() end
    end
end
