local _, ns = ...
local CreateFrame = ns.CreateFrame or CreateFrame
local T = ns.Theme

-- The Arena (0.1.912): a betting minigame on the bestiary. Asked for: a
-- place to bet on monster fights, "with our bestiary", "with a MTG or
-- trading card kind of vibe (comic cards from the 90s were cool)".
--
-- Three or four creatures YOU HAVE MET are drawn as trading cards; odds are
-- posted; you pick one and bet play tokens; the fight is worked out by the
-- rules below and played back on the cards. Nothing here touches the game
-- world, real gold or other players. Everything is made up from the book:
--   level          the highest level seen (r.hi)
--   health         its real health where the book has it (r.hp exact, r.he
--                  estimated; the nearest level's, scaled), else worked out
--                  from its level, its rank and how the book's own
--                  creatures compare with the formula (AR.BookScale)
--   attack         the hardest hit on record (r.hit, from death recaps),
--                  held near what its level and rank give; else that
--   tricks         Stun (it takes control of you: r.cc), Venom (a poison),
--                  Plague (a disease), Hex (a curse), Sorcery (it has mana
--                  or a magic debuff), Bane (some other debuff)
-- The odds are not reasoned: the same fight is run AR.SIMS times unseen
-- and the share each creature wins is its chance; a bet pays the stake
-- times AR.EDGE / chance. The purse is play tokens (MinimalUIDB.arena, for
-- every character): AR.START to begin with; one that can't cover the
-- smallest bet is made up to AR.FLOOR.
-- From "THE FIGHT" to "THE WINDOW" nothing makes a frame (the test runs it).

local AR = ns:NewModule("Arena", { enabled = true })
ns.Arena = AR

local function secret(v) return issecretvalue and issecretvalue(v) end
local function plain(v) return type(v) == "number" and not secret(v) end
local function str(v) return type(v) == "string" and not secret(v) and v ~= "" end
local floor, max, min, abs, log = math.floor, math.max, math.min, math.abs, math.log

-- ── THE FIGHT ─────────────────────────────────────────────────────────────
AR.START, AR.FLOOR = 100, 25
AR.BETS = { 5, 10, 25, 50, 100 }
AR.SIMS, AR.EDGE, AR.MAXPAY, AR.MINPAY = 300, 0.95, 30, 1.1
AR.MIN, AR.NEAR, AR.TRIES, AR.LOPSIDED = 3, 8, 6, 0.70
AR.ROUNDS, AR.HITS = 40, 5
AR.MISS, AR.STUN, AR.TAINT, AR.CAST = 0.08, 0.18, 0.30, 0.25
AR.RANK = { elite = { hp = 2.4, atk = 1.5 }, rareelite = { hp = 2.8, atk = 1.6 },
            rare = { hp = 1.3, atk = 1.15 }, worldboss = { hp = 5, atk = 2.2 } }
local PLAIN_RANK = { hp = 1, atk = 1 }

-- A stream of numbers from 0 up to (not reaching) 1 that is the same for
-- the same seed, so odds and the test can be repeated.
function AR.Rng(seed)
    local s = floor(abs(tonumber(seed) or 1)) % 2147483646 + 1
    -- (seeds close together give first numbers close together: found on the
    -- real book, where three small seeds all drew the same first creature.
    -- A few turns of the wheel before the first number is handed out.)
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
-- Health on file for a level: at that level, else the nearest level's
-- scaled by the formula. nil when the book has none.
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
-- A creature's card: nil for one that can't fight (no name, no level, one
-- you only talk to).
function AR.Fighter(id, k)
    local B = ns.Bestiary
    local r = B and B.view and B.view(id)
    if type(r) ~= "table" or not str(r.n) or r.np or r.ag == 2 then return nil end
    local lvl = plain(r.hi) and r.hi or (plain(r.lo) and r.lo) or nil
    if not lvl or lvl < 1 then return nil end
    local rk = rankOf(r)
    local mul = AR.RANK[rk or ""] or PLAIN_RANK
    local f = { id = id, name = r.n, lvl = lvl, rank = rk, t = str(r.t) and r.t or nil, f = str(r.f) and r.f or nil, keys = {} }
    local hp = healthOnFile(r, lvl)
    f.hp, f.realHp = hp or max(1, floor((k or 1) * AR.BaseHealth(lvl) * mul.hp + 0.5)), hp ~= nil
    local base, real = AR.BaseHit(lvl) * mul.atk, nil
    for _, v in pairs(type(r.hit) == "table" and r.hit or {}) do
        if plain(v) and v > 0 and (not real or v > real) then real = v end
    end
    f.atk = max(1, floor((real and max(0.6 * base, min(1.8 * base, real)) or base) + 0.5))
    f.realAtk = real ~= nil
    -- its tricks
    for name, kind in pairs(type(r.cc) == "table" and r.cc or {}) do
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
    return f
end
-- Everyone in your own book who can fight, in the order of their numbers.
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

-- How much harder than its card a blow lands in THIS fight, so that it
-- takes about AR.HITS blows to bring a fighter down whatever the levels
-- (tried on the real book: at level 2 a fight was 30 steps, between elites
-- of level 11 it was 47, twenty seconds). The same for every fighter of the
-- card, and the same in the trial fights, so the odds are of this fight.
function AR.PaceOf(fighters)
    local hp, atk = 0, 0
    for _, f in ipairs(fighters) do hp, atk = hp + f.hp, atk + f.atk end
    if atk <= 0 then return 1 end
    return max(1, hp / (atk * 0.775 * AR.HITS))
end
-- One fight to the end. `fighters` is not written to. With `tell` every
-- step is set down in `events`:
--   { k = "hit" | "spell", a, t, dmg, hp }   a blow on t, its health after
--   { k = "miss", a, t }      { k = "skip", a } (a was stunned)
--   { k = "tick", t, dmg, hp } (poison)      { k = "down", t, round }
--   { k = "stun" | "venom" | "plague" | "hex" | "bane", a, t }
--   { k = "time" }            the last round ran out: the healthiest wins
function AR.Sim(fighters, rng, tell)
    local n = #fighters
    local pace = AR.PaceOf(fighters)
    local st, ev, alive = {}, tell and {} or nil, n
    for i, f in ipairs(fighters) do st[i] = { hp = f.hp, tick = 0, tickDmg = 0, weak = 0, hexed = 0 } end
    local function say(e) if ev then ev[#ev + 1] = e end end
    local function drop(i, round)
        st[i].hp, st[i].dead = 0, true
        alive = alive - 1
        say({ k = "down", t = i, round = round })
    end
    local round = 0
    while alive > 1 and round < AR.ROUNDS do
        round = round + 1
        local order = {}
        for i = 1, n do if not st[i].dead then order[#order + 1] = i end end
        for i = #order, 2, -1 do
            local j = 1 + floor(rng() * i)
            order[i], order[j] = order[j], order[i]
        end
        for _, a in ipairs(order) do
            local A, me = fighters[a], st[a]
            if alive <= 1 then break end
            if not me.dead and me.tick > 0 then
                me.tick = me.tick - 1
                me.hp = me.hp - me.tickDmg
                say({ k = "tick", t = a, dmg = me.tickDmg, hp = max(0, me.hp) })
                if me.hp <= 0 then drop(a, round) end
            end
            if not me.dead and alive > 1 then
                if me.stunned then
                    me.stunned = false
                    say({ k = "skip", a = a })
                else
                    local foes = {}
                    for i = 1, n do if i ~= a and not st[i].dead then foes[#foes + 1] = i end end
                    local t = foes[1 + floor(rng() * #foes)]
                    local him = st[t]
                    local spell = A.keys.sorcery and rng() < AR.CAST
                    if not spell and rng() < AR.MISS + (me.hexed > 0 and 0.35 or 0) then
                        say({ k = "miss", a = a, t = t })
                    else
                        local dmg = max(1, floor(A.atk * (0.55 + 0.45 * rng()) * pace * (spell and 1.6 or 1) * (me.weak > 0 and 0.7 or 1)))
                        him.hp = him.hp - dmg
                        say({ k = spell and "spell" or "hit", a = a, t = t, dmg = dmg, hp = max(0, him.hp) })
                        if him.hp <= 0 then
                            drop(t, round)
                        else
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
                    end
                    if me.weak > 0 then me.weak = me.weak - 1 end
                    if me.hexed > 0 then me.hexed = me.hexed - 1 end
                end
            end
        end
    end
    local winner, bestShare
    for i = 1, n do
        if not st[i].dead then
            local share = st[i].hp / fighters[i].hp
            if not winner or share > bestShare then winner, bestShare = i, share end
        end
    end
    if alive > 1 then say({ k = "time" }) end
    return { winner = winner, events = ev, rounds = round }
end
-- Each fighter's share of AR.SIMS unseen fights.
function AR.Odds(fighters, seed, sims)
    sims = sims or AR.SIMS
    local wins = {}
    for i = 1, #fighters do wins[i] = 0 end
    for s = 1, sims do
        local res = AR.Sim(fighters, AR.Rng((seed or 1) + s * 7919))
        if res.winner then wins[res.winner] = wins[res.winner] + 1 end
    end
    for i = 1, #fighters do wins[i] = wins[i] / sims end
    return wins
end
-- What a stake is multiplied by for a chance of `p`.
function AR.Pay(p)
    if not (p and p > 0) then return AR.MAXPAY end
    return max(AR.MINPAY, min(AR.MAXPAY, floor(AR.EDGE / p * 10 + 0.5) / 10))
end
-- A card: fighters near one another in strength, with their chances.
-- { fighters, p, pay, seed, top }, or nil with too few in the book.
function AR.Draw(rng, pool)
    if type(pool) ~= "table" or #pool < AR.MIN then return nil end
    local best
    for _ = 1, AR.TRIES do
        local a = pool[1 + floor(rng() * #pool)]
        local pa, near = log(a.hp * a.atk), {}
        for _, f in ipairs(pool) do if f ~= a then near[#near + 1] = f end end
        table.sort(near, function(x, y)
            local dx, dy = abs(log(x.hp * x.atk) - pa), abs(log(y.hp * y.atk) - pa)
            if dx ~= dy then return dx < dy end
            return x.id < y.id
        end)
        local want = (#pool >= 4 and rng() < 0.5) and 4 or 3
        local idx, set = {}, { a }
        for i = 1, min(#near, AR.NEAR) do idx[i] = i end
        for _ = 1, want - 1 do set[#set + 1] = near[table.remove(idx, 1 + floor(rng() * #idx))] end
        local seed = 1 + floor(rng() * 2147483000)
        local p, pay, top = AR.Odds(set, seed), {}, 0
        for i, v in ipairs(p) do
            pay[i] = AR.Pay(v)
            if v > top then top = v end
        end
        local card = { fighters = set, p = p, pay = pay, seed = seed, top = top }
        if not best or top < best.top then best = card end
        if top <= AR.LOPSIDED then break end
    end
    return best
end

-- The purse and the record (for every character of the account).
function AR.Bank()
    local db = MinimalUIDB
    if type(db) ~= "table" then return nil end
    if type(db.arena) ~= "table" then db.arena = {} end
    local a = db.arena
    if not plain(a.purse) then a.purse = AR.START end
    a.fights, a.won, a.best = plain(a.fights) and a.fights or 0, plain(a.won) and a.won or 0, plain(a.best) and a.best or 0
    if type(a.champs) ~= "table" then a.champs = {} end
    return a
end
-- A purse that can't cover the smallest bet is made up. true when it was.
function AR.Stake(a)
    if a.purse >= AR.BETS[1] then return false end
    a.purse = AR.FLOOR
    a.staked = (a.staked or 0) + 1
    return true
end
-- The largest bet on the list the purse covers, not over `want`.
function AR.BetFor(a, want)
    local bet = AR.BETS[1]
    for _, b in ipairs(AR.BETS) do
        if b <= a.purse and b <= (want or b) then bet = b end
    end
    return bet
end
-- The bet is settled the moment the fight is worked out (a window closed
-- mid-fight changes nothing). Returns what came back (0 for a loss), the bet.
function AR.Settle(a, card, pick, bet, result)
    bet = min(AR.BetFor(a, bet), a.purse)
    a.purse = a.purse - bet
    a.fights = a.fights + 1
    local w = result.winner and card.fighters[result.winner]
    if w then a.champs[w.id] = (a.champs[w.id] or 0) + 1 end
    if result.winner ~= pick then return 0, bet end
    local back = floor(bet * card.pay[pick] + 0.5)
    a.purse = a.purse + back
    a.won = a.won + 1
    if back - bet > a.best then a.best = back - bet end
    return back, bet
end

-- What happened, in words (the line under the cards).
function AR.Words(e, fighters)
    local A, D = e.a and fighters[e.a].name, e.t and fighters[e.t].name
    if e.k == "hit" then return A .. " hits " .. D .. " for " .. e.dmg .. "."
    elseif e.k == "spell" then return A .. " casts at " .. D .. " for " .. e.dmg .. "."
    elseif e.k == "miss" then return A .. " misses " .. D .. "."
    elseif e.k == "skip" then return A .. " is stunned and loses its turn."
    elseif e.k == "tick" then return D .. " suffers " .. e.dmg .. " from poison."
    elseif e.k == "down" then return D .. " is down."
    elseif e.k == "stun" then return D .. " is stunned!"
    elseif e.k == "venom" then return D .. " is poisoned."
    elseif e.k == "bane" then return D .. " is hurt and keeps hurting."
    elseif e.k == "plague" then return D .. " is sickened and hits softer."
    elseif e.k == "hex" then return D .. " is cursed and will miss more."
    elseif e.k == "time" then return "Time! The healthiest one standing takes it." end
    return ""
end
-- A card's tricks, in the order they are written on it:
-- { key, word, short, long }.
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
    local r = B and B.view and B.view(id)
    for _, line in ipairs(type(r) == "table" and type(r.q) == "table" and r.q or {}) do
        if type(line) == "table" and str(line.t) and not line.u and line.k ~= "emote" and #line.t <= 64 then
            local text = line.t
            if B.Quotes and B.Quotes.Show then
                local ok, shown = pcall(B.Quotes.Show, text)
                if ok and str(shown) then text = shown end
            end
            if not text:find("%$") then return text end
        end
    end
end

-- ── THE WINDOW ────────────────────────────────────────────────────────────
-- Trading cards: a bold border in the colour of the creature's kind, a name
-- banner with the payout in its corner, the creature itself in the picture,
-- a line of kind and level, a box of tricks and a line it says, and attack
-- over health in the bottom corner. A rare, an elite or a boss is a FOIL:
-- its border shimmers. The look is our own; no card game's frame is copied.
local MEDIA = "Interface/AddOns/Meniscus/Media/"
local CW, CH, GAP, SIDE = 186, 286, 12, 20
local TOP = (ns.SHELL_H or 92) + 22
local UNDER_H, LINE_H, FOOT_H = 18, 22, 50
local W = SIDE * 2 + CW * 4 + GAP * 3
local H = TOP + CH + UNDER_H + LINE_H + 14 + FOOT_H
local FILL = { 0.06, 0.06, 0.07, 0.97 }
local GOLD, GREEN, RED = { 0.95, 0.76, 0.34 }, { 0.45, 0.85, 0.50 }, { 0.92, 0.38, 0.35 }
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

local win, cards = nil, {}
AR.Cards = cards -- (the test)
local S = { state = "empty" } -- card, pick, bet, result, at (the next event), clock, back
AR.State = S

local function text(parent, size, bold, color)
    local fs = parent:CreateFontString(nil, "OVERLAY")
    ns:SetFont(fs, size, "", bold)
    local c = color or T.text
    fs:SetTextColor(c[1], c[2], c[3])
    return fs
end
local function hex(c) return string.format("|cff%02x%02x%02x", c[1] * 255, c[2] * 255, c[3] * 255) end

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
    c.i = i
    c.edge = ns.RoundedRect(c, -8, 0, 11, 0.5, 0.5, 0.56, 1)
    ns.RoundedRect(c, -7, 3, 9, 0.075, 0.075, 0.085, 1)
    -- the banner: name, and the payout in its corner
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
    c.pay = text(badge, 10, true, GOLD)
    c.pay:SetPoint("CENTER")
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
    -- the box: tricks, and a line it says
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
    -- under the card: your pick, the winner, when it fell
    c.under = text(win, 10, true, T.textDim)
    c.under:SetPoint("TOP", c, "BOTTOM", 0, -5)
    c:SetScript("OnClick", function(self) AR:Pick(self.i) end)
    c:SetScript("OnEnter", function(self) AR.CardTip(self) end)
    c:SetScript("OnLeave", function() GameTooltip:Hide() end)
    c.dx, c.dy, c.lift = 0, 0, 0
    return c
end

function AR.CardTip(c)
    local f = c.f
    if not f then return end
    ns.TipAnchor(c)
    GameTooltip:SetText(f.name, 1, 1, 1)
    local p = S.card and S.card.p[c.i]
    if p then
        GameTooltip:AddLine(string.format("Won %d of every 100 trial fights. A winning bet pays %.1f times the stake.", floor(p * 100 + 0.5), S.card.pay[c.i]), 0.86, 0.89, 0.94, true)
    end
    GameTooltip:AddLine(" ")
    GameTooltip:AddDoubleLine("Attack", f.atk .. (f.realAtk and "  (its hardest hit on you)" or "  (from its level)"), 0.6, 0.6, 0.65, 0.86, 0.89, 0.94)
    GameTooltip:AddLine("In the arena every blow lands harder than on the card, so a fight is over in a few rounds.", 0.6, 0.6, 0.65, true)
    GameTooltip:AddDoubleLine("Health", f.hp .. (f.realHp and "  (as your bestiary has it)" or "  (from its level)"), 0.6, 0.6, 0.65, 0.86, 0.89, 0.94)
    for _, k in ipairs(AR.Tricks(f)) do
        GameTooltip:AddLine(" ")
        GameTooltip:AddLine(k[2], GOLD[1], GOLD[2], GOLD[3])
        GameTooltip:AddLine(k[4], 0.86, 0.89, 0.94, true)
    end
    local a = AR.Bank()
    local wins = a and a.champs[f.id]
    if wins then
        GameTooltip:AddLine(" ")
        GameTooltip:AddLine("Arena wins: " .. wins, 0.6, 0.6, 0.65)
    end
    GameTooltip:Show()
end

local function place(c, n)
    local x0 = (W - (n * CW + (n - 1) * GAP)) / 2
    c:ClearAllPoints()
    c:SetPoint("TOPLEFT", win, "TOPLEFT", x0 + (c.i - 1) * (CW + GAP) + c.dx, -(TOP) + c.dy + c.lift)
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

local function fillCard(c, f, card)
    c.f = f
    c:Show()
    c:SetAlpha(1)
    c.dx, c.dy, c.lift, c.downAt = 0, 0, 0, nil
    local col = AR.KIND[f.t or ""] or NO_KIND
    c.col, c.foil = col, AR.RANK[f.rank or ""] ~= nil
    c.edge(col[1], col[2], col[3], 1)
    c.plateEdge(col[1], col[2], col[3], 1)
    c.banner(col[1] * 0.42, col[2] * 0.42, col[3] * 0.42, 1)
    c.artFill(col[1] * 0.16 + 0.03, col[2] * 0.16 + 0.03, col[3] * 0.16 + 0.03, 1)
    c.spot:SetVertexColor(col[1], col[2], col[3], 0.28)
    c.name:SetText(f.name)
    c.pay:SetText(string.format("x%.1f", card.pay[c.i]))
    c.kind:SetText((f.t or "Creature") .. (f.f and (" · " .. f.f) or ""))
    local rw = AR.RANK_WORD[f.rank or ""]
    c.level:SetText("Lv " .. f.lvl .. (rw and ("  " .. hex(GOLD) .. rw .. "|r") or ""))
    local lines = {}
    for n, k in ipairs(AR.Tricks(f)) do
        if n <= 3 then lines[#lines + 1] = hex(GOLD) .. k[2] .. "|r  " .. k[3] end
    end
    local quote = AR.Quote(f.id)
    if #lines == 0 and not quote then lines[1] = hex(T.textDim) .. "No tricks. It just hits.|r" end
    c.rules:SetText(table.concat(lines, "\n"))
    c.quote:SetText(quote and #lines <= 2 and ("\"" .. quote .. "\"") or "")
    c.num:SetText(string.format("#%03d", f.num or 0))
    c.stats:SetText(f.atk .. " / " .. f.hp)
    c.under:SetText("")
    c.under:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
    setHealth(c, f.hp)
    for _, fs in ipairs(c.floats) do fs:Hide() end
    if c.model then
        c.model.wants, c.model.down = f.id, false
        c.model:Show()
        pcall(c.model.ClearModel, c.model)
        askModel(c.model, f.id, 1)
    end
    place(c, #card.fighters)
end

local function purseWords(a)
    return tostring(a.purse)
end
local function recordWords(a)
    if a.fights == 0 then return "Pick a card, place a bet. The creatures are the ones you have met." end
    return a.fights .. (a.fights == 1 and " fight" or " fights") .. " · " .. a.won .. " won · best win " .. a.best
end

-- Everything on the window that follows the state.
function AR:Refresh()
    if not win then return end
    local a = AR.Bank()
    local card = S.card
    win.empty:SetShown(not card)
    for i, c in ipairs(cards) do
        if not (card and card.fighters[i]) then
            c:Hide()
            c.under:SetText("")
            c.f = nil
        end
    end
    if a then
        win.purse:SetText(purseWords(a))
        win.shell:SetSubtitle(recordWords(a))
    end
    local betting, fighting, over = S.state == "bet", S.state == "fight", S.state == "over"
    if card then
        for i, c in ipairs(cards) do
            if card.fighters[i] and c.f then
                if betting then
                    c.lift = S.pick == i and 8 or 0
                    c.under:SetText(S.pick == i and "YOUR PICK" or "")
                    c.under:SetTextColor(T.accent[1], T.accent[2], T.accent[3])
                    place(c, #card.fighters)
                end
            end
        end
    end
    win.bet:SetShown(card ~= nil and betting)
    if win.bet.Refresh then win.bet:Refresh() end
    win.redraw:SetShown(card ~= nil and betting)
    win.go:SetShown(card ~= nil)
    win.go:SetLabel(betting and "Fight!" or (fighting and "Skip" or "Next card"))
    win.go:SetEnabled(not betting or S.pick ~= nil)
    win.go:Repaint()
    if betting then
        win.line:SetText(S.pick and ("You back " .. card.fighters[S.pick].name .. " for " .. AR.BetFor(a, S.bet) .. ".") or "Click a card to back it.")
        win.line:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
    end
end

-- A new card on the table.
function AR:Deal()
    local a = AR.Bank()
    if not a then return end
    if AR.Stake(a) then ns:Print("The arena stakes you " .. AR.FLOOR .. " tokens to get you back on your feet.") end
    AR.pool = AR.pool or AR.Pool()
    local rng = AR.Rng(AR.Seed())
    S.card = AR.Draw(rng, AR.pool)
    S.pick, S.result, S.at, S.clock = nil, nil, nil, 0
    S.state = S.card and "bet" or "empty"
    S.bet = AR.BetFor(a, S.bet or 10)
    if S.card and win then
        for i, f in ipairs(S.card.fighters) do fillCard(cards[i], f, S.card) end
    end
    self:Refresh()
end
function AR.Seed()
    -- (the clock, and a count so that two askings in one instant differ)
    AR.seeds = (AR.seeds or 0) + 1
    local t = (GetTime and GetTime() or 0) * 1000 + (time and time() or 0) + AR.seeds * 7717
    return floor(t) % 2147483000 + 1
end
function AR:Pick(i)
    if S.state ~= "bet" or not (S.card and S.card.fighters[i]) then return end
    S.pick = i
    self:Refresh()
end
-- The fight is worked out and the bet settled at once; what follows is the
-- showing of it.
function AR:Fight()
    local a = AR.Bank()
    if S.state ~= "bet" or not (a and S.card and S.pick) then return end
    S.result = AR.Sim(S.card.fighters, AR.Rng(AR.Seed()), true)
    S.back, S.staked = AR.Settle(a, S.card, S.pick, S.bet, S.result)
    S.state, S.at, S.clock = "fight", 1, 0
    S.step = AR.StepTime(#S.result.events)
    for _, c in ipairs(cards) do
        if c.f then
            c.lift = 0
            place(c, #S.card.fighters)
        end
    end
    self:Refresh()
end
-- One step of the fight shown on the cards.
function AR.Step(e)
    local card = S.card
    local A, D = e.a and cards[e.a], e.t and cards[e.t]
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
    elseif e.k == "stun" or e.k == "venom" or e.k == "plague" or e.k == "hex" or e.k == "bane" then
        local word = e.k == "stun" and "Stun" or (e.k == "venom" and "Venom") or (e.k == "plague" and "Plague") or (e.k == "hex" and "Hex") or "Bane"
        float(D, word, GOLD)
    elseif e.k == "down" then
        setHealth(D, 0)
        D:SetAlpha(0.38)
        D.under:SetText("Down, round " .. (e.round or "?"))
        D.under:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
        if D.model then
            D.model.down = true
            pcall(D.model.SetAnimation, D.model, AR.ANIM_DEATH)
        end
    end
    win.line:SetText(AR.Words(e, card.fighters))
    win.line:SetTextColor(T.text[1], T.text[2], T.text[3])
end
-- The fight is over on the table: the winner, and what came back.
function AR:Finish()
    local card, res = S.card, S.result
    S.state = "over"
    local w = res.winner and cards[res.winner]
    if w then
        w:SetAlpha(1)
        w.lift = 8
        place(w, #card.fighters)
        w.under:SetText("WINNER")
        w.under:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    end
    local name = res.winner and card.fighters[res.winner].name or "Nobody"
    if res.winner == S.pick then
        win.line:SetText(name .. " wins! Your " .. S.staked .. " comes back as " .. S.back .. ".")
        win.line:SetTextColor(GREEN[1], GREEN[2], GREEN[3])
    else
        win.line:SetText(name .. " wins. Your " .. S.staked .. " on " .. card.fighters[S.pick].name .. " is gone.")
        win.line:SetTextColor(RED[1], RED[2], RED[3])
    end
    self:Refresh()
end
-- The button on the right: fight, skip to the end, or the next card.
function AR:Go()
    if S.state == "bet" then return self:Fight() end
    if S.state == "fight" then
        local ev = S.result.events
        while S.at <= #ev do
            AR.Step(ev[S.at])
            S.at = S.at + 1
        end
        return self:Finish()
    end
    self:Deal()
end
-- Every frame while the window is up: the fight's steps, the cards' moves,
-- the numbers rising, a foil's shimmer.
function AR.Tick(_, dt)
    if not (win and S.card) then return end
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
    local n = #S.card.fighters
    for i = 1, n do
        local c = cards[i]
        if c.dx ~= 0 or c.dy ~= 0 then
            c.dx = abs(c.dx) < 0.5 and 0 or -c.dx * 0.6
            c.dy = c.dy < 0.5 and 0 or c.dy * 0.7
            place(c, n)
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

local function build()
    win = CreateFrame("Frame", "MeniscusArena", UIParent)
    win:SetSize(W, H)
    win:SetFrameStrata("HIGH")
    win:SetToplevel(true)
    win:SetClampedToScreen(true)
    win:EnableMouse(true)
    win:SetMovable(true)
    win:RegisterForDrag("LeftButton")
    win:SetScript("OnDragStart", win.StartMoving)
    win:SetScript("OnDragStop", win.StopMovingOrSizing)
    win:SetPoint("CENTER", 0, 30)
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
    for i = 1, 4 do cards[i] = makeCard(i) end
    win.empty = text(win, 12, false, T.textDim)
    win.empty:SetPoint("CENTER", win, "TOP", 0, -(TOP + CH / 2))
    win.empty:SetText("The arena needs at least three creatures in your bestiary. Go and meet some.")
    win.line = text(win, 11, false, T.textDim)
    win.line:SetPoint("TOP", win, "TOP", 0, -(TOP + CH + UNDER_H + 8))
    win.line:SetWidth(W - 60)
    win.line:SetWordWrap(false)
    local foot = ns:CreateFooter(win, FOOT_H)
    win.foot = foot
    local lbl = text(foot, 10, false, T.textDim)
    lbl:SetPoint("LEFT", foot, "LEFT", 20, 0)
    lbl:SetText("YOUR TOKENS")
    win.purse = text(foot, 13, true, GOLD)
    win.purse:SetPoint("LEFT", lbl, "RIGHT", 10, 0)
    win.go = ns.Pill(foot, "Fight!", function() AR:Go() end, { h = 24, pad = 26, minW = 86, primary = true })
    win.go:SetPoint("RIGHT", foot, "RIGHT", -14, 0)
    win.redraw = ns.Pill(foot, "Another card", function() AR:Deal() end, { h = 24, pad = 22, minW = 0 })
    win.redraw:SetPoint("RIGHT", win.go, "LEFT", -6, 0)
    local opts = {}
    win.bet = ns.Dropdown(foot, {
        options = function()
            local a = AR.Bank()
            for i = #opts, 1, -1 do opts[i] = nil end
            for _, b in ipairs(AR.BETS) do
                if a and (b <= a.purse or b == AR.BETS[1]) then opts[#opts + 1] = { key = b, label = "Bet " .. b } end
            end
            return opts
        end,
        get = function() local a = AR.Bank(); return a and AR.BetFor(a, S.bet) or AR.BETS[1] end,
        set = function(v) S.bet = v; AR:Refresh() end,
        h = 24, font = 11, minW = 86 })
    win.bet:SetPoint("RIGHT", win.redraw, "LEFT", -6, 0)
    local tick = CreateFrame("Frame", nil, win)
    tick:SetScript("OnUpdate", function(self, dt)
        if ns.Timed then ns.Timed("arena", AR.Tick, self, dt) else AR.Tick(self, dt) end
    end)
    win:SetScript("OnShow", function()
        if S.state == "empty" or not S.card then AR.pool = nil; AR:Deal() else AR:Refresh() end
    end)
    win:SetScript("OnHide", function()
        -- (a fight being shown is shown to its end unseen: the bet was settled when it began)
        if S.state == "fight" then pcall(AR.Go, AR) end
        for _, c in ipairs(cards) do if c.model then c.model.wants = nil end end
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
ns.commands = ns.commands or {}
ns.commands.arena = function() AR:Open() end

function AR:OnInit(db)
    self.db = db
    local B = ns.Bestiary
    -- (a creature learned of changes who can be drawn, not the card on the table)
    if B and B.OnChange then pcall(B.OnChange, function() AR.pool = nil end) end
end
