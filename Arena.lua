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
-- own rules. Up to AR.PARTY cards sit in the party, in two rows. What it fights
-- is met in a ZONE of your bestiary (AR.Lands, AR.Meet): a pack of the
-- zone's plain creatures, or one of rank alone, made stronger (a BOSS,
-- AR.BOSS). The fight is worked out by the rules below and
-- played back on the cards. A card that falls was gone for good until the
-- rework below: now it is spent, and rests. Nothing
-- here touches the game world. What a card can do is made up from the book:
--   level, health, attack   as before (0.1.912), times its own card level
--   Stun, Venom, Plague, Hex, Bolt, Bane   what the creature does to you
--   Mend     someone you talk to; a healing class
--   Guard    an elite or a boss; a class that carries a shield
--   Withdraw every card: leave alive, earn nothing
-- A RULE is "when <this holds>, do <that>"; a card has a list of them, as
-- long as you make it (see THE RULES ARE A LIST), and uses the first that
-- fits each turn, else it strikes.
--
-- THE REWORK (0.1.929; the player, 2026-12-12 and 13; tag
-- `stage/before-arena-rework`). Three things changed, each in the player's
-- words:
--   NO DEATH. "i'm also reverting the idea of permanent death of cards ...
--     maybe there can be exhaustion or something that zeroes out on defeat",
--     then "rest to recover". A card has STAMINA (AR.STAMINA pips). A fight
--     costs each card in it one; a card brought to nothing is emptied. With
--     none left it can't be seated. Pips come back only while YOU rest (an
--     inn, a city: the game's own resting), logged in or out.
--   TIERS. "getting a higher rarity should be a big deal, and there should
--     be extreme rares. maybe 5 tiers to start." A tier belongs to the COPY
--     found (`card.q`, AR.TIERS): any creature in any tier, the kind of kill
--     setting the least it can be. Finds are more common, tiers ration.
--   DUPLICATES. "let's have duplicates mergeable with a 1point increase to
--     any stat on the card, or anything that doesn't end up overpowered-ing
--     a card ... maybe duplicates can be spent also on 'chance modifiers'
--     to improve drop odds". A second card of one creature can be FOLDED
--     into the other (a point of attack or health, and its xp), or OFFERED
--     for luck (the next finds roll their tier twice and keep the better).
--   SUITS (0.1.930). "some sort of minigame-type thing like a
--     rock-paper-scissors type weakness vs strength", then "sure let's
--     start with three". Every fighter, the boss too, has one of three
--     suits (AR.SUIT), worked out from what your book knows of it. Might
--     beats Guile, Guile beats Sorcery, Sorcery beats Might: a blow at the
--     suit yours beats lands AR.EDGE harder, at the suit that beats yours
--     as much softer (0.15: the player was told "a quarter"; see AR.EDGE). So the party is picked to answer the boss.
--   STATS (0.1.965). "can we do stats for the cards then? ... i want to
--     develop cards in a kind of dungeon crawler carl type way, so that i
--     can spend cards to bump a point of spirit up slightly". A card is
--     five numbers (AR.STATS) and its fight is worked out from them; ANY
--     card can be SPENT for points (AR.Spend; since 0.1.1033 they wait
--     in the deck for any card), which takes the place of folding in a
--     duplicate. The pips a fight costs are "vigor"
--     in every word the player reads (the code still says stamina, pips):
--     Stamina is the stat for health. Step 1 of four: dist/ARENA.md.
-- From "THE GAME" to "THE WINDOW" nothing makes a frame (the test runs it).

local AR = ns:NewModule("Arena", { enabled = true, sounds = true })
ns.Arena = AR

local function secret(v) return issecretvalue and issecretvalue(v) end
local function plain(v) return type(v) == "number" and not secret(v) end
local function str(v) return type(v) == "string" and not secret(v) and v ~= "" end
local floor, max, min, abs = math.floor, math.max, math.min, math.abs

-- ── THE GAME ──────────────────────────────────────────────────────────────
AR.SIMS = 200
AR.ROUNDS, AR.HITS = 60, 6
-- MORE OF A PACK ARRIVE IN A FIGHT THAT DRAGS (0.1.1101). The player, of a
-- fight that stopped at 30 rounds with both sides standing: "why do we have
-- a 30 round limit? that seems arbitrary to me", and then "can we instead
-- have reinforcement cards arrive for the mobs after 20 rounds?" From round
-- `from` on, as each round begins, one more of the pack's own joins it: in
-- a place the pack left free (its side holds AR.PACK_MAX; AR.Pack makes
-- those who may come, `aid`), else in the place of one that fell, fresh.
-- With every place taken by one standing, nobody comes. A BOSS ALONE HAS
-- NOBODY TO COME: its side is one card. AR.ROUNDS is still where any fight
-- stops, so that none can hang the game, but twice as far out (60, was 30).
-- Who comes (the pack's last first), one a round, and the 60: Claude's.
AR.AID = { from = 20 }
-- A BOSS ALONE ENRAGES (0.1.1102). It has nobody to come: its side is one
-- card. The player: "boss fight should enrage after a set number of
-- rounds, that's passable because wow uses that for boss fights already".
-- From round `from` its blows land `by` harder, and `by` more with every
-- round after (half again, twice, two and a half times ...), so the fight
-- ends. Both numbers: Claude's.
AR.ENRAGE = { from = 20, by = 0.5 }
AR.MISS, AR.STUN, AR.TAINT, AR.CAST = 0.08, 0.18, 0.30, 0.25
AR.RANK = { elite = { hp = 2.4, atk = 1.5 }, rareelite = { hp = 2.8, atk = 1.6 },
            rare = { hp = 1.3, atk = 1.15 }, worldboss = { hp = 5, atk = 2.2 } }
AR.TOUGH = { elite = true, rareelite = true, worldboss = true }
local PLAIN_RANK = { hp = 1, atk = 1 }
-- FIVE SEATS IN TWO ROWS (0.1.971). The player, of the party: "let's
-- switch this up to a 5-card party, with front-row back-row typical
-- functionality. that should help define a "tank" position vs ranged", and,
-- asked whether the party should hold five now: "Build five seats". So:
-- AR.PARTY cards, each in the FRONT row or the BACK (AR.ROW at most in a
-- row). The boss's plain blows land in front while anyone stands there; its
-- spells reach anyone. From the back a card without reach (AR.Reach)
-- strikes AR.FAR as hard. Guard is the front row's. A round goes in the
-- order of Agility, and the boss strikes AR.BLOWS times in it: in its turn
-- and at the round's end. A card that fell in a WON fight earns as the
-- standing do and pays AR.FALL pips, not all. (AR.BOSS was 2.6 / 1.25 for a
-- party of three and one blow a round; measured anew, see dist/ARENA.md.)
AR.BOSS = { hp = 6.0, atk = 0.7 }
AR.BLOWS, AR.FAR, AR.FALL = 2, 0.7, 2
-- (AR.SLOTS: the most rules a card had until 0.1.1032, by its tier; of use
-- now only to read a deck of before, see `a.rulesOpen` in AR.Bank)
AR.PARTY, AR.ROW, AR.SLOTS, AR.STARTER = 5, 3, 4, 5
-- PACKS (0.1.972). The player: "let's make room for non-boss battles that
-- include more than 1 enemy. roving packs of wolves, cultists, bandits,
-- etc". So the enemy's side of a fight is a LIST (AR.FoesOf): a boss alone,
-- as before, or a pack of AR.PACK_MIN to AR.PACK_MAX plain creatures of one
-- kind (AR.KindOf: beasts by family, the others by the first word of
-- their names: wolves, Defias, kobolds). One of a pack is its creature
-- times AR.PACK, strikes ONCE a round, and stands in a front or a back
-- row of AR.PACK_ROW like a card of yours (those with reach behind). A
-- pack's members are within AR.PACK_NEAR levels of its strongest. Every
-- number and rule of it is Claude's first go, unasked beyond the sentence
-- above; measured on the player's book (dist/ARENA.md, "Packs").
-- (0.1.991: a pack is no longer one of a ladder of packs, each of one
-- kind: it is what the party met in a zone, AR.Meet, mostly of one kind.)
AR.PACK = { hp = 2.0, atk = 0.5 }
-- A GROUP HAS SIX PLACES (0.1.1056). The player: "for mob groups, let's
-- increase the count to a possible 6 mobs, with bosses counting as 6, and
-- elites counting as 3". So a group is AR.PACK_MIN to AR.PACK_MAX (3 to 6)
-- places, three to a row; a plain creature takes one, an elite three, a
-- boss all six (AR.PLACES, AR.PlacesOf; a rare takes two: Claude's, it
-- was not said). What follows from it, each Claude's:
--  * a boss is met alone, as before (AR.Boss);
--  * an elite or a rare is no longer met as a boss: it LEADS a group
--    (`meet.led`) of three to six places like any other, takes its own
--    of them, and plain creatures of the zone not above it take the rest
--    (so an elite in a group of three places stands alone, as three plain
--    ones would); in a zone with nothing plain (a dungeon) the group is
--    full: two elites, mostly;
--  * in a group one of rank is made as any other of it (AR.PACK on its
--    own numbers, which carry its rank's) and STRIKES TWICE a round, as a
--    boss does (AR.BlowsOf): two blows of an elite are what three plain
--    ones strike, which is what makes it count for three.
-- HOW OFTEN EACH SIZE (AR.PACK_ODDS, for 3, 4, 5 and 6 places: 3, 4, 2
-- and 1 in ten; Claude's). MEASURED 2026-12-16 on the player's own book
-- and deck (its five highest cards, all of level 2, against the three
-- zones about their level, 400 meetings each): three plain ones are
-- beaten 90 to 99 times in a hundred, four 90 to 95, five 77 to 81, SIX
-- 39 to 66, and an elite with three 17 to 38 (few of those were met). So
-- the large groups are the rare ones.
AR.PACK_MIN, AR.PACK_MAX, AR.PACK_ROW, AR.PACK_NEAR = 3, 6, 3, 3
AR.PACK_ODDS = { 3, 4, 2, 1 }
-- How many places a group has, by one throw.
function AR.PackSize(rng)
    local sum = 0
    for i = 1, AR.PACK_MAX - AR.PACK_MIN + 1 do sum = sum + (AR.PACK_ODDS[i] or 0) end
    local r = rng() * sum
    for i = 1, AR.PACK_MAX - AR.PACK_MIN + 1 do
        r = r - (AR.PACK_ODDS[i] or 0)
        if r < 0 then return AR.PACK_MIN + i - 1 end
    end
    return AR.PACK_MAX
end
AR.PLACES = { worldboss = 6, elite = 3, rareelite = 3, rare = 2 }
function AR.PlacesOf(f) return type(f) == "table" and AR.PLACES[f.rank or ""] or 1 end
-- How often an enemy strikes in a round.
-- ONE GUARD AT A TIME (0.1.1063). The player: "how can we mitigate 2 units
-- guarding at the same time?" Two of the party guarding was a turn thrown
-- away: the enemy strikes the FIRST that guards, and every attack counts
-- one off EVERY guard, so the second ran out untouched. The fight does not
-- use what would do nothing (a heal at full health, an affliction on one
-- who carries it); so now: a Guard, and what guards as part of what it
-- does (Bulwark, Oath), is not used while another of the party guards.
-- No rule is needed for it. CLAUDE'S, in answer to the question.
function AR.Guarded(st, n, but)
    for i = 1, n do
        local s = st[i]
        if i ~= but and s.guard > 0 and not s.dead and not s.gone then return i end
    end
    return nil
end
-- HOW MANY ABILITIES OF THE PARTY ARE COOLING (0.1.1063), for the rules
-- "Party: 2+ cooling" and "Party: 3+ cooling". The player: "how can we
-- mitigate cards like [a card of mine] casting Rally when nobody has used
-- any cooldowns yet (using Rule permutations i mean)?" The fight already
-- kept Rally until SOMETHING was cooling; one cooldown a round old was
-- enough. These two let a rule wait until more are.
function AR.Cooling(st, n)
    local c = 0
    for i = 1, n do
        local s = st[i]
        if not s.dead and not s.gone then
            for _, v in pairs(s.cd) do
                if v > 0 then c = c + 1 end
            end
        end
    end
    return c
end
function AR.BlowsOf(f)
    if type(f) ~= "table" then return 1 end
    return (f.boss or (f.foe and AR.RANK[f.rank or ""] ~= nil)) and AR.BLOWS or 1
end
-- (AR.GROW, 0.12 of a card's numbers a level, went in 0.1.966: a card
-- level is a level of the game's own curve now, see AR.Build)
AR.LEVEL_MAX, AR.NEED = 10, 30
AR.XP_MIN, AR.XP_MAX = 4, 40
-- THE TIERS, lowest first. `mul`: health and attack times this; `cap`: the
-- highest card level; `every`: one more point to place at every so many
-- levels (see AR.Earned); `slots`: how many rules; `share`: of a hundred finds;
-- `luck`: lucky finds for one offered; `color`: ours, used where the game's
-- own colour for that quality can't be read (the lowest is always ours: the
-- game's is plain white). Every number is Claude's, to be tuned in play.
-- A TIER IS WHAT A CARD CAN BECOME, NOT WHAT IT IS THE DAY IT IS FOUND
-- (0.1.967). Asked what else than health could tell elites and tiers
-- apart, Claude proposed points to place at the find, by tier, and smaller
-- multipliers; the player: "build 1 and 4 now, unless you think it might be
-- better to have an extra point per tier awarded more often. so acquiring
-- higher tiers is more about potential growth than immediate reward".
-- Claude's pick: the second. So `mul` went from 1 / 1.15 / 1.35 / 1.6 / 2
-- to the numbers here, nothing is given at the find, and every card earns
-- points as it levels, a higher tier more of them and for longer.
AR.TIERS = {
    { word = "Common", mul = 1, cap = 10, slots = 2, share = 0.60, luck = 2, color = { 0.66, 0.66, 0.70 } },
    { word = "Uncommon", mul = 1.06, cap = 12, every = 4, slots = 3, share = 0.27, luck = 4, color = { 0.12, 1.00, 0.00 } },
    { word = "Rare", mul = 1.12, cap = 15, every = 3, slots = 3, share = 0.10, luck = 8, color = { 0.00, 0.44, 0.87 } },
    { word = "Epic", mul = 1.18, cap = 18, every = 2, slots = 4, share = 0.027, luck = 16, color = { 0.64, 0.21, 0.93 } },
    { word = "Legendary", mul = 1.25, cap = 20, every = 1, slots = 4, share = 0.003, luck = 32, color = { 1.00, 0.50, 0.00 } },
}
-- How often a kill is a card, and the least its tier can be, by what was
-- killed. An ELITE is found as often as anything (every creature of a
-- dungeon is one) and is Uncommon at least; a rare creature Rare; a boss
-- Epic. `talk`: someone talked to (one try a day each); `friend`: how often
-- a kill's card in a group is a card of someone in the group.
-- HALVED (0.1.958). The player, told the odds (a kill 1 in 25, a rare 1 in
-- 6, a boss 1 in 3, a talk 1 in 20): "let's lower all chances by 50%".
-- `friend` is not how often a card is found but whose it is when one is,
-- so it is as it was; so are the tiers' shares.
-- A TALK: 1 in 60 (0.1.977; 1 in 40 before). The player: "let's also
-- decrease the odds of an NPC "chat" card award a bit". "A bit" read as a
-- third fewer: Claude's number.
AR.DROP = { kill = 1 / 50, talk = 1 / 60, friend = 0.25 }
-- A RARE SPAWN: 1 in 4 (0.1.978; 1 in 12 before). The player: "let's
-- make rare spawns have a 25% card drop chance". A rare elite is a rare
-- spawn too and goes with it (Claude's reading). NOT asked and not
-- changed: a boss is still 1 in 6, so now found less often than a rare.
AR.FIND = {
    elite = { chance = 1 / 50, floor = 2 }, rare = { chance = 1 / 3, floor = 3 },
    rareelite = { chance = 1 / 3, floor = 3 }, worldboss = { chance = 1 / 6, floor = 4 },
}
-- Stamina: pips a card, and the seconds of your own rest that give one back.
AR.STAMINA, AR.REST = 3, 300
-- THE STATS (0.1.965). The player, after rows and roles had been
-- whiteboarded: "can we do stats for the cards then? i don't necessarily
-- want a card to have a "Mend" that does a flat 30%, i want to develop
-- cards in a kind of dungeon crawler carl type way, so that i can spend
-- cards to bump a point of spirit up slightly ... it's possible some cards
-- will become overpowered, and that's ok". So a card is FIVE numbers, in
-- the game's own words, AR.ORDINARY being ordinary for its level:
--   str  how hard its blows land          sta  its health
--   int  how hard its Bolt lands          spi  how much its Mend heals
--   agi  how early it acts, how often a blow at it misses
-- `key`: what a fighter must be able to do for the stat to be of use to it
-- (`lack`: said where it can't). Who acts first is Agility's too, since
-- the fight of five (0.1.971).
AR.STATS = { "str", "agi", "sta", "int", "spi" }
AR.STAT = {
    str = { word = "Strength", does = "Affects attack power" },
    agi = { word = "Agility", does = "Affects turn order, extra turns and dodge" },
    sta = { word = "Stamina", does = "Affects health" },
    int = { word = "Intellect", does = "Affects spell power", key = "sorcery", lack = "it has no spell" },
    spi = { word = "Spirit", does = "Affects healing power", key = "mend", lack = "it has no healing" },
}
-- Whether a stat does anything for a fighter now. Intellect needs a spell
-- and Spirit a healing: ANY it has, its own or slotted (0.1.1015; until
-- then only a Bolt and a Mend counted, from before the ability cards, so a
-- card with Tempest slotted was told "no spell yet").
function AR.StatUsed(f, k)
    local st = AR.STAT[k or ""]
    if not st then return false end
    if not st.key then return true end
    if type(f) ~= "table" or type(f.keys) ~= "table" then return false end
    -- (a caster's weapon: its Attack runs on Intellect, AR.ARCANE)
    if k == "int" and AR.ArmArcane and AR.ArmArcane(f.arm) then return true end
    for _, ab in pairs(AR.ABIL) do
        if ab.key and f.keys[ab.key] and AR.AbilStat(ab) == k then return true end
    end
    return false
end
-- As a card is born: Stamina and Strength are its creature's health and hit
-- against the ordinary ones of its level in the world; what casts has the Intellect of its
-- Strength, AR.ORDINARY at least, what mends AR.ORDINARY Spirit, the rest
-- AR.UNSCHOOLED of each; a Guile card AR.NIMBLE Agility. A point is a tenth
-- of what is ordinary at the card's level. Each point of Spirit heals AR.MEND_PT of an ordinary
-- card's health (MEASURED in a scratch copy of the fight, a mender behind
-- four plain cards that win 50 in 100 without it: 0.3 of a card a Mend 29,
-- 0.45 48, 0.6 58, 0.8 70, a whole card and over 75: so ten points 0.6).
-- Each point of Agility over AR.ORDINARY makes a blow at it miss
-- AR.DODGE_PT more often, never under AR.DODGE_MIN or over AR.DODGE_MAX.
-- Every number is Claude's.
AR.ORDINARY, AR.UNSCHOOLED, AR.NIMBLE = 10, 5, 12
-- A CARD'S SUIT LEANS ITS STATS (0.1.1089). The player, of the row of
-- stats on the cards: "does it make sense that these sorcerers have the
-- same str that the other "classes" have?" It did not, and nobody had
-- chosen it: a card's Strength is its creature's hit against the ordinary
-- one, the book has no hit on file for any creature, so every plain card
-- was born with 10, and a caster's Intellect is its Strength: it struck as
-- hard as a fighter, cast harder, and from the back row. Offered stats by
-- suit, the player: "yes, by suit please". So, ON A CARD ONLY (an enemy's
-- attack and health are its creature's in the world, to the unit), after
-- what an elite keeps (AR.Tempered) and before the points spent: each stat
-- named here is that much more or less, and a Sorcery card has Intellect
-- `least.int` at least before that, whether or not it has a spell yet (the
-- suit of Intellect). A Guile card's Agility is AR.NIMBLE as ever, both
-- sides, and this much more on a card. No stat under 1. So a plain card is
-- born: Might Str 12 Sta 11; Guile Agi 14 Str 11; Sorcery Str 7 Int 12.
-- The numbers are Claude's, chosen by the measurements (dist/ARENA.md):
-- five plain cards of ONE suit won 2 to 5 in 100 as Might or Guile and 22
-- to 29 as casters before; with these every suit wins 10 to 43.
-- (false: the way of before, which the older checks were written down in.)
AR.SUIT_LEAN = {
    might = { str = 2, sta = 1 },
    guile = { agi = 2, str = 1 },
    sorcery = { str = -3, int = 2, least = { int = AR.ORDINARY } },
}
-- A card's stat as its suit leans it. `v`: the stat as born and tempered.
function AR.Leaned(f, k, v)
    local lean = AR.SUIT_LEAN and type(f) == "table" and AR.SUIT_LEAN[f.suit or ""] or nil
    if not lean then return v end
    if lean.least and lean.least[k] and v < lean.least[k] then v = lean.least[k] end
    return max(1, v + (lean[k] or 0))
end
AR.MEND_PT, AR.DODGE_PT, AR.DODGE_MIN, AR.DODGE_MAX = 0.06, 0.015, 0.02, 0.6
-- NO TWO CARDS OF A CREATURE ARE QUITE ALIKE (0.1.1119; `AR.VARY = nil`:
-- alike, as before). The player: "let's add some slight variation to the
-- card starting stats, like a margin of +-1 or so. maybe we have starting
-- stats randomize but lean towards type, and add up to the same number for
-- any starter card?" So a creature's card, as it comes into the deck, has
-- a point moved from one stat to another, once or twice or (one time in
-- five) not at all (`card.v`, { str = 1, spi = -1 }): no stat moves by
-- more than one, what is gained is what is lost, so every card of a
-- creature adds up to the same. What gains is drawn with its suit's stats
-- `lean` times as likely as another (Might: Strength, Stamina; Guile:
-- Agility, Strength; Sorcery, or any that casts: Intellect; any that
-- mends: Spirit); what loses, evenly among the rest, none under `low`. So
-- a roll can be a good one (a Might card with Strength for Spirit) or a
-- poor one, which is the point of finding another. A player's card is its
-- class's and does not vary; an enemy is its creature. Cards found before
-- this have no roll and are as they were. The numbers and that reading of
-- "the same number" are this thread's: the stats of two DIFFERENT
-- creatures still add up differently, since a card's Stamina is its
-- creature's health in the world.
AR.VARY = { most = 2, none = 0.2, lean = 3, low = 2,
    suits = { might = { str = true, sta = true }, guile = { agi = true, str = true }, sorcery = { int = true } } }
-- (one of `list` drawn by its weight; `x`: 0 to 1)
function AR.VaryPick(list, weight, x)
    local sum = 0
    for _, k in ipairs(list) do sum = sum + weight(k) end
    if sum <= 0 then return nil end
    local at, last = x * sum, nil
    for _, k in ipairs(list) do
        local w = weight(k)
        if w > 0 then
            last = k
            if at < w then return k end
            at = at - w
        end
    end
    return last
end
-- What a card just made (`f`, its fighter as built) is found with; nil for
-- none. `roll`: 0 to 1.
function AR.VaryRoll(f, roll)
    local V = AR.VARY
    if not V or type(f) ~= "table" or type(f.stats) ~= "table" then return nil end
    roll = roll or V.dice or math.random
    local x = roll()
    if x < V.none then return nil end
    local n = min(V.most, 1 + floor((x - V.none) / (1 - V.none) * V.most))
    local keys = type(f.keys) == "table" and f.keys or {}
    local suit = V.suits[f.suit or ""] or {}
    local function leans(k) return suit[k] or (k == "int" and keys.sorcery) or (k == "spi" and keys.mend) or false end
    local v, used, any = {}, {}, false
    for _ = 1, n do
        local up = AR.VaryPick(AR.STATS, function(k) return used[k] and 0 or (leans(k) and V.lean or 1) end, roll())
        if not up then break end
        used[up] = true
        local down = AR.VaryPick(AR.STATS, function(k) return (used[k] or (f.stats[k] or 0) - 1 < V.low) and 0 or 1 end, roll())
        if not down then break end
        used[down] = true
        v[up], v[down], any = 1, -1, true
    end
    return any and v or nil
end
-- What a card was found with, as kept (`card.v`): a whole point up or down
-- a stat, and nothing where what is kept is not that.
function AR.VaryOf(card)
    local v = AR.VARY and type(card) == "table" and type(card.v) == "table" and card.v or nil
    if not v then return nil end
    local out, any = {}, false
    for _, k in ipairs(AR.STATS) do
        local d = v[k]
        if plain(d) and (d >= 1 or d <= -1) then out[k], any = d > 0 and 1 or -1, true end
    end
    return any and out or nil
end
-- A card SPENT: the points it gives, by its tier, and, where there is
-- another card of its creature, the xp it is worth to that one beside its
-- own, for each tier of it. No card has a
-- most it can hold (before 0.1.965: ten, a twentieth each, of attack or
-- health, and only from another of its own creature).
AR.PAY = { 1, 2, 3, 5, 8 }
-- What a card gives when it is spent: its tier's points, and the points it
-- had earned by levelling and not placed (they are not lost with it).
function AR.Worth(card) return (AR.PAY[(AR.TierOf(card))] or 1) + AR.Owed(card) end
-- POINTS OR THE ABILITY (0.1.1007). The player, of what spending a card
-- does with an ability it came with (lost with it until now): "i like the
-- idea of having to choose stat points or the ability, with the higher tier
-- cards being a bigger tradeoff. also if any cards start with multiple
-- abilities, only choose one on spend." So a card with an ability of its
-- own can be given up for that ability in the place of everything else:
-- no points, no xp, nothing of what had been spent on it, and one ability
-- alone where it has several. The ability comes into the tray at a level by
-- the card's tier (AR.CLAIM_LV), since the points given up grow with the
-- tier too (AR.PAY): that the level follows the tier is Claude's reading of
-- "a bigger tradeoff", and the levels are Claude's.
AR.FOLD_XP = 15
AR.MEND, AR.GUARD, AR.WARY, AR.NEAR_DEATH = 0.30, 0.40, 3, 0.25
-- BOONS AND A GUARD LAST ROUNDS (0.1.1087). The player, after a fight
-- against a pack: "it looks like, for example, the Guard buff that puts a
-- shield on [a card of mine], is disappearing after his turn, instead of
-- fading after the entire turn is over ... i want buffs to be for the
-- actual turn and not the card's turn". READ and replayed: a Guard was "the
-- enemy's next 4 attacks" (written when the enemy was one boss with two
-- blows: two rounds of it), so against a pack of five it was gone four
-- enemy turns after it was raised, before the round was out; and a boon
-- wore off at the end of its HOLDER'S own turn, so one given to a card
-- that acts next was a turn shorter before any enemy had moved. Now both
-- are counted in rounds from when they were put: one goes at the end of
-- each later turn of the card that PUT it (so "a round" is every other
-- fighter's turn once, whatever the order); where that card is gone, at
-- the round's end. An affliction still goes by its holder's own turns (it
-- bites, or spoils an attack, in them). A Guard: 2 rounds (AR.GUARD_ROUNDS:
-- what four attacks were against one boss of two blows; Oath 2, Bulwark
-- 3): Claude's numbers, as is the rule's shape. A guard's third number in
-- the abilities' list is what it was in attacks (the older way).
AR.BY_ROUND, AR.GUARD_ROUNDS = true, 2
AR.FOLK_LEVEL = 5
-- What a card of a player can do, by class: OUR game's rule, not the
-- game's. A class not listed strikes.
AR.CLASS = {
    WARRIOR = { "guard" }, PALADIN = { "guard", "mend" }, PRIEST = { "mend", "sorcery" },
    DRUID = { "mend" }, SHAMAN = { "mend", "sorcery" }, MAGE = { "sorcery" },
    WARLOCK = { "hex", "sorcery" }, ROGUE = { "stun", "venom" }, HUNTER = { "venom" },
}
-- THE SUITS, in the order each beats the next (the last beats the first).
-- `icon`: one of the addon's own emblems; `color`: Claude's picks, as are
-- the names and AR.EDGE.
AR.SUITS = { "might", "guile", "sorcery" }
AR.SUIT = {
    might = { word = "Might", beats = "guile", icon = "micro_stat_str", color = { 0.93, 0.47, 0.33 } },
    guile = { word = "Guile", beats = "sorcery", icon = "micro_wpn_dagger", color = { 0.47, 0.86, 0.52 } },
    sorcery = { word = "Sorcery", beats = "might", icon = "micro_wpn_wand", color = { 0.58, 0.64, 1.00 } },
}
-- (MEASURED, 400 trial fights a party, three even cards against a Might
-- boss they beat 32 times in 100 with no suit in it: at a quarter each way
-- one card of the right suit made that 65 and three made it 99, more than a
-- tier is worth; at 0.15 it is 52, 75 and 90, and three of the wrong suit 4.)
AR.EDGE = 0.15
-- The suit that beats `key`.
function AR.Bane(key)
    for _, k in ipairs(AR.SUITS) do
        if AR.SUIT[k].beats == key then return k end
    end
end
-- A suit in words: what it beats and what beats it.
function AR.SuitWords(key)
    local suit = AR.SUIT[key or ""]
    if not suit then return nil end
    return suit.word .. ": beats " .. AR.SUIT[suit.beats].word .. ", loses to " .. AR.SUIT[AR.Bane(key)].word .. "."
end
-- (0.1.992: no arrow on a card and no words say how its suit stands
-- against the foe: the foe is not known until the fight. The player: "the
-- forecast and the suit arrows aren't necessary, i'd rather have the
-- random reveal". AR.EdgeWords and the arrows are gone.)
AR.SUIT_CLASS = {
    WARRIOR = "might", PALADIN = "might", ROGUE = "guile", HUNTER = "guile", DRUID = "guile",
    MAGE = "sorcery", WARLOCK = "sorcery", PRIEST = "sorcery", SHAMAN = "sorcery",
}
-- A fighter's suit, from what the book knows of it: what has mana, casts,
-- curses or mends (so: anyone you talk to) is Sorcery; what poisons,
-- sickens or stuns, and any beast, is Guile; all else is Might. A player's
-- goes by class. (So a creature's suit can change when your book learns
-- more of it.) MEASURED on the player's own book, 2026-12-13, 268
-- creatures: with "casts or curses" alone Sorcery was 11 of them, and a
-- triangle with one corner missing is no triangle; so mana and mending
-- count, and the three sources of cards are the three suits: beasts hunted,
-- fighters fought, casters and people talked to.
function AR.SuitOf(f)
    if type(f) ~= "table" then return "might" end
    if f.pc then return AR.SUIT_CLASS[f.cls or ""] or "might" end
    local k = f.keys or {}
    -- (anyone you talk to, whatever it can do: f.folk)
    if k.sorcery or k.hex or k.mend or f.mana or f.folk then return "sorcery" end
    if k.venom or k.plague or k.stun or f.t == "Beast" then return "guile" end
    return "might"
end
-- REACH: who fights from the back row at full strength. Every Sorcery card
-- (what casts, has mana or mends: its emblem is on the card), and a hunter.
-- Claude's rule, asked and not answered: the player's to change.
function AR.Reach(f)
    if type(f) ~= "table" then return false end
    return (f.suit == "sorcery" or (f.pc and f.cls == "HUNTER")) and true or false
end
-- The same with what it holds (a polearm, a wand, what shoots or is thrown).
function AR.Reaches(f)
    if AR.Reach(f) then return true end
    local arm = AR.ArmIn and AR.ArmIn(f) or nil
    return (arm and arm.reach) and true or false
end
-- How suit `mine` stands against suit `theirs`: 1 (mine beats it), -1 (it
-- beats mine), 0 (the same suit, or one of them has none).
function AR.Stands(mine, theirs)
    local m, t = AR.SUIT[mine or ""], AR.SUIT[theirs or ""]
    if not m or not t then return 0 end
    if m.beats == theirs then return 1 end
    if t.beats == mine then return -1 end
    return 0
end
-- What a blow of suit `mine` at suit `theirs` is multiplied by.
function AR.Edge(mine, theirs) return 1 + AR.EDGE * AR.Stands(mine, theirs) end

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
-- A card's tier: its number (1 to #AR.TIERS; a card of before the tiers is
-- the lowest) and its line of AR.TIERS.
function AR.TierOf(card)
    local q = type(card) == "table" and plain(card.q) and floor(card.q) or 1
    q = max(1, min(#AR.TIERS, q))
    return q, AR.TIERS[q]
end
function AR.CapOf(card) return (select(2, AR.TierOf(card))).cap end
-- (how many rules a card's tier let it have until 0.1.1032)
function AR.SlotsOf(card) return min(AR.SLOTS, (select(2, AR.TierOf(card))).slots) end
-- The tier of a find: `roll` (0 to 1) laid along the shares, lowest tier
-- first, and never under `least`.
function AR.TierRoll(roll, least)
    local x, q, sum = roll(), #AR.TIERS, 0
    for i, tier in ipairs(AR.TIERS) do
        sum = sum + tier.share
        if x < sum then q = i break end
    end
    return max(q, max(1, min(#AR.TIERS, plain(least) and floor(least) or 1)))
end
-- The points spent on a card, stat by stat (a table made anew), and how
-- many in all. `card.p` holds them; a card of before the stats has `pa` and
-- `ph` (attack, health), which are Strength and Stamina.
function AR.Points(card)
    local out, sum = {}, 0
    local p = type(card) == "table" and type(card.p) == "table" and card.p or nil
    for _, k in ipairs(AR.STATS) do
        local v = p and plain(p[k]) and p[k] > 0 and floor(p[k]) or 0
        out[k], sum = v, sum + v
    end
    if type(card) == "table" then
        local pa = plain(card.pa) and card.pa > 0 and floor(card.pa) or 0
        local ph = plain(card.ph) and card.ph > 0 and floor(card.ph) or 0
        out.str, out.sta, sum = out.str + pa, out.sta + ph, sum + pa + ph
    end
    return out, sum
end
-- POINTS A CARD EARNS BY LEVELLING (0.1.967): one at every level it
-- rises, and one more at every `every` levels for a tier that has it
-- (Uncommon every fourth, Rare every third, Epic every second, Legendary
-- every level). Nothing at level 1. At its highest level a Common card has
-- earned 9, an Uncommon 13, a Rare 18, an Epic 25, a Legendary 38. Worked
-- out from the level, never kept: a card levelled before this has them too.
function AR.Earned(card)
    if type(card) ~= "table" then return 0 end
    local _, tier = AR.TierOf(card)
    local up = max(1, min(tier.cap, plain(card.lv) and floor(card.lv) or 1)) - 1
    return up + (tier.every and floor(up / tier.every) or 0)
end
-- ... and how many of them wait to be placed (`card.lp`: placed so far).
function AR.Owed(card)
    if type(card) ~= "table" then return 0 end
    return max(0, AR.Earned(card) - (plain(card.lp) and card.lp > 0 and floor(card.lp) or 0))
end
-- A card's points written down (and those of before the stats let go).
local function setPoints(card, p)
    local keep = {}
    for _, s in ipairs(AR.STATS) do if p[s] > 0 then keep[s] = p[s] end end
    card.p, card.pa, card.ph = keep, nil, nil
end
-- THE DECK'S POINTS (0.1.1033). `a.pts`: the points of cards spent, which
-- wait for any card as a level's points wait for their own (the player:
-- "spend it for a stat point to be queued for use just like a level up is,
-- and instead we select a card to spend it on (not in a pop up list)").
-- How many can be placed on a card now: its own and the deck's; of the
-- deck's none on a card of a party locked in (the player, 0.1.996, of
-- spending on such a card: "block that too").
function AR.ToPlace(a, card)
    if type(card) ~= "table" then return 0 end
    local pool = (type(a) == "table" and plain(a.pts) and a.pts > 0) and floor(a.pts) or 0
    if pool > 0 and AR.Locked(a) then
        for _, v in ipairs(a.party) do if v == card.u then pool = 0 end end
    end
    return AR.Owed(card) + pool
end
-- One of them placed on a stat: any of the five, the player's pick, and
-- for good. A card's own points go first (Claude's pick: the deck's can go
-- anywhere, so they are kept). Returns the card and how many are left.
function AR.Place(a, u, stat)
    local card = AR.Find(a, u)
    if not card or not AR.STAT[stat or ""] or AR.ToPlace(a, card) < 1 then return nil end
    local own = AR.Owed(card) >= 1
    local p = AR.Points(card)
    p[stat] = p[stat] + 1
    setPoints(card, p)
    if own then
        card.lp = (plain(card.lp) and card.lp > 0 and floor(card.lp) or 0) + 1
    else
        a.pts = a.pts - 1
    end
    return card, AR.ToPlace(a, card)
end
-- WHAT A POINT WOULD DO, BEFORE IT IS PLACED (0.1.1146; `AR.POINT_SAYS =
-- nil`: no such tooltip). The player: "it would also be nice, when spending
-- stat points, for mouseover to show what effect the stat change will have
-- if that stat is selected to have a point added to it". So the plus under
-- a stat's tile says, pointed at: the stat as it stands and as it would,
-- and every number of the card that would change with it (Attack Base,
-- Dodge, Health, Spell Base, Healing Base: the lines of the stats' own
-- tooltips, AR.StatLines), each "was > would be". Worked out by placing
-- the point on a COPY of the card and building it as the page does; the
-- card is not touched. A stat that does nothing for the card yet says so
-- ("No spell yet"). Returns { { words, was, now } ... }, the first the stat.
AR.POINT_SAYS = true
function AR.PointSays(card, key, k)
    if not AR.POINT_SAYS or type(card) ~= "table" or not AR.STAT[key or ""] then return nil end
    local copy = {}
    for kk, v in pairs(card) do copy[kk] = v end
    local p = AR.Points(copy)
    p[key] = p[key] + 1
    setPoints(copy, p)
    local now, nxt = AR.OfCard(card, k), AR.OfCard(copy, k)
    if not now or not nxt then return nil end
    local A, B = AR.StatLines(now, card), AR.StatLines(nxt, copy)
    local out, idle = {}, nil
    local function tail(s) return tostring(s):match("^(.-)%s*(%-?[%d%.]+%%?)$") end
    for i, l in ipairs(A) do
        local m = B[i]
        if m and l[1] == key then
            table.insert(out, 1, { l[2], tostring(l[3]), tostring(m[3]) })
            if l[5] == m[5] and not tail(l[5]) then idle = l[5] end
        end
    end
    for i, l in ipairs(A) do
        local m = B[i]
        if m and l[5] ~= m[5] then
            local w1, v1 = tail(l[5])
            local w2, v2 = tail(m[5])
            if w1 and w2 and w1 == w2 then out[#out + 1] = { w1, v1, v2 }
            else out[#out + 1] = { "", tostring(l[5]), tostring(m[5]) } end
        end
    end
    -- (and each of its abilities whose numbers the point would move:
    -- AR.TIP_NUM. Its name before the first such line, the line's own
    -- first words before another)
    if AR.TIP_NUM and AR.Abilities and AR.AbilLines then
        local tok = "[%d%.]+%-?[%d%.]*"
        for _, d in ipairs(AR.Abilities(now) or {}) do
            local ab = AR.ABIL[d]
            local lv = (type(now.alv) == "table" and plain(now.alv[d])) and now.alv[d] or 1
            local la, lb = ab and AR.AbilLines(d, now, lv) or {}, ab and AR.AbilLines(d, nxt, lv) or {}
            local first = true
            for i, l in ipairs(la) do
                local m = lb[i]
                if m and m ~= l then
                    local nb, j = {}, 0
                    for v in m:gmatch(tok) do nb[#nb + 1] = v end
                    for s, v, e in l:gmatch("()(" .. tok .. ")()") do
                        j = j + 1
                        if nb[j] and nb[j] ~= v then
                            local head = l:sub(1, s - 1):gsub("^Self: ", ""):gsub("[%s,:]+$", "")
                            out[#out + 1] = { (first or head == "") and ab.word or head, v, nb[j] }
                            first = false
                            break
                        end
                    end
                end
            end
        end
    end
    return out, idle
end
function AR.PointTip(owner, card, key)
    local rows, idle = AR.PointSays(card, key, AR.scale or 1)
    if not rows or not rows[1] then return false end
    local st = AR.PAGE_STAT and AR.PAGE_STAT[key] or nil
    local c = st and st[2] or { 1, 1, 1 }
    local to = " " .. AR.Ico("micro_right", { 0.6, 0.6, 0.65 }, 10) .. " "
    local lines = { { AR.STAT[key].word .. " +1", c[1], c[2], c[3] } }
    for _, r in ipairs(rows) do
        lines[#lines + 1] = { (r[1] ~= "" and (r[1] .. "  ") or "") .. r[2] .. to .. r[3], 0.86, 0.86, 0.9 }
    end
    if idle then lines[#lines + 1] = { idle, 0.5, 0.5, 0.54 } end
    return AR.ShowTip(owner, lines)
end
-- AN ELITE'S CARD IS A TOUGHER CARD, NOT A WALL (0.1.967; the player on a
-- level 1 Hogger: "way too much for what this is"). Of what a creature has
-- over the ordinary in Strength, Stamina and Intellect, a card keeps
-- AR.TEMPER: an elite of three times the health is a card of Stamina 15.
-- What it has under the ordinary it keeps whole. A boss is not a card.
AR.TEMPER = 0.25
AR.TEMPERED = { str = true, sta = true, int = true }
function AR.Tempered(k, v)
    if AR.TEMPERED[k] and v > AR.ORDINARY then return AR.ORDINARY + (v - AR.ORDINARY) * AR.TEMPER end
    return v
end
-- What is ordinary at a level: health (by the book's scale `k`) and hit.
function AR.Ordinary(lvl, k)
    return max(1, floor((k or 1) * AR.BaseHealth(lvl) + 0.5)), max(1, AR.BaseHit(lvl))
end
-- AN ATTACK IS THE DAMAGE IT DEALS; HEALTH IS SQUISHED TO IT (0.1.1070).
-- Until now a card said 7 attack and 52 health and its blow took 23: every
-- attack and spell of a fight was multiplied by one number worked out from
-- who was in it (AR.PaceOf, 2.9 to 4.6 for the player's party), because
-- the game's health grows faster by the level than its hits do. Told so,
-- the player: "i really feel like maybe the HP for the mobs should be
-- scaled instead then, since that's obfuscated from the player. this makes
-- sense technically, but it's confusing on its face, because the attack
-- for cards is shown. can we squish all mob card HP to accommodate?
-- obviously i don't want to squish everything so that my party always
-- wins, but for level 1-3 ish i should still be able to win almost all of
-- them". So nothing is multiplied in a fight any more, and EVERYONE'S
-- health (a card's and an enemy's alike, or one side would never fall)
-- and what Spirit heals are a share of what they were: at every level an
-- ordinary creature has AR.HEALTH_HITS times the health an ordinary one
-- hits for. A creature's SHAPE (its stats, how it compares with others of
-- its level) is as it was. 3: MEASURED, the player's own fights are as
-- long as they were, and a round shorter by level 10 (dist/ARENA.md); the
-- number is Claude's.
-- (nil: health as it is in the world and attacks at the fight's pace, the
-- way of before, which the older checks' fights were written down in.)
AR.HEALTH_HITS = 3
function AR.Squish(lvl)
    if not AR.HEALTH_HITS then return 1 end
    lvl = (plain(lvl) and lvl >= 1) and lvl or 1
    return AR.HEALTH_HITS * AR.BaseHit(lvl) / AR.BaseHealth(lvl)
end
-- A fighter's numbers from its stats: what it is born with (`f.born`), the
-- points spent on it (`pts`, or none) and what its card's tier multiplies
-- everything by (`mul`).
-- A CARD'S NUMBERS GO BY ITS CARD LEVEL (`lv`), NOT BY THE LEVEL ITS
-- CREATURE HAS IN THE WORLD (0.1.966). SEEN in game on the first look at
-- the stats: a level 1 card of Hogger (a level 11 elite, Epic) at 53 attack
-- and 1158 health beside level 1 cards of 5 and 42. The player: "we have to
-- do something about the HP spread. hogger has way too much for what this
-- is. since he comes in at level 11, then at level one we'd need to do some
-- maths to reduce that HP pool". So a card's stats are its SHAPE (an elite's
-- Stamina is the same at any level; tempered, see AR.Tempered), and each stat is counted against what is
-- ordinary at the card's own level: a card of level 1 is its creature as a
-- level 1 one, and every card level is a level of the game's own curve
-- (AR.BaseHealth, AR.BaseHit), which takes the place of AR.GROW a level.
-- Without `lv` (a creature as it is in the world: a boss, the ladder) the
-- numbers are the ones it was born with, to the unit.
function AR.Build(f, pts, mul, lv)
    local b, o, s = f.born, f.ord, {}
    mul = mul or 1
    for _, k in ipairs(AR.STATS) do s[k] = (lv and AR.Leaned(f, k, AR.Tempered(k, b[k])) or b[k]) + (pts and pts[k] or 0) end
    f.stats = s
    f.dodge = (s.agi - AR.ORDINARY) * AR.DODGE_PT
    if lv then
        local hp, atk = AR.Ordinary(lv, f.k)
        hp = hp * AR.Squish(lv)
        local function at(stat, ord) return max(1, floor(stat / AR.ORDINARY * ord * mul + 0.5)) end
        f.hp, f.atk, f.spell = at(s.sta, hp), at(s.str, atk), at(s.int, atk)
        f.heal = max(1, floor(s.spi * AR.MEND_PT * hp * mul + 0.5))
        return f
    end
    -- as it is in the world: the numbers it was made with (points are a
    -- card's, and a card always has a level)
    local function of(base) return max(1, floor(base * mul + 0.5)) end
    local sq = AR.Squish(o.lvl or f.lvl)
    f.hp, f.atk = of(f.hp0 * sq), of(f.atk0)
    f.spell = of(b.int == b.str and f.atk0 or b.int * o.atk / AR.ORDINARY)
    f.heal = max(1, floor(b.spi * AR.MEND_PT * o.hp * sq * mul + 0.5))
    return f
end
-- A fighter just made is given the stats it is born with. `lvl`: its level
-- in the world; `k`: the book's scale of health.
function AR.Shape(f, lvl, k)
    local ordHp, ordAtk = AR.Ordinary(lvl, k)
    f.k = k or 1
    f.ord = { hp = ordHp, atk = ordAtk, lvl = lvl }
    f.hp0, f.atk0 = f.hp, f.atk
    local strength = AR.ORDINARY * f.atk / f.ord.atk
    f.born = {
        str = strength, sta = AR.ORDINARY * f.hp / f.ord.hp,
        int = (f.keys.sorcery or f.schooled == "int") and max(AR.ORDINARY, strength) or AR.UNSCHOOLED,
        spi = (f.keys.mend or f.schooled == "spi") and AR.ORDINARY or AR.UNSCHOOLED,
        agi = f.suit == "guile" and AR.NIMBLE or AR.ORDINARY,
    }
    return AR.Build(f, nil, 1)
end
-- A stat as it is shown: a whole number, 1 at least.
function AR.StatOf(f, k)
    local v = type(f) == "table" and type(f.stats) == "table" and f.stats[k] or nil
    return v and max(1, floor(v + 0.5)) or nil
end
-- AN ENEMY'S STATS SAY THE NUMBERS IT FIGHTS WITH (0.1.1117; `AR.FOE_STATS
-- = nil`: the stats it was born with, as before). The player, with a
-- picture of a pack marked Lv 2 (a Frostmane Novice of Stamina 11 with 61
-- health beside a Rockjaw Trogg of Stamina 11 with 43): "i still think the
-- HP differences don't make a lot of sense re: stamina amounts on the
-- mob-side of things ... is this because the level isn't the real level?
-- if there's nothing to do for the hp vs stamina value, then let's just no
-- longer show the stat values on the mob cards". READ in the player's own
-- book: the Novice is a creature of level 4 with 94 health, the Trogg one
-- of level 2 with 56. So yes: a creature's stats said how it compares
-- with what is ordinary AT ITS OWN LEVEL IN THE WORLD (both a tenth over:
-- 11), its health and attack came from the world's numbers, halved or
-- doubled for a pack and brought to the pack's one strength (AR.FoeMatch),
-- and the badge says the level it is a match for (0.1.1107). Three
-- measures on one card. THERE IS SOMETHING TO DO, so the stats stay: an
-- enemy's Stamina, Strength and (where it casts) Intellect are now read
-- back from the health, attack and spell it fights with, against what is
-- ordinary at the level its card says: the same sum a card of the
-- player's is made by, so equal Stamina at equal level is equal health,
-- on both sides of the table. NOTHING OF A FIGHT CHANGES: the stats are
-- only what is shown (AR.StatSaid; the fight reads AR.StatOf). Agility and
-- Spirit are as they were. CLAUDE'S, in place of taking them off.
AR.FOE_STATS = true
function AR.FoeSays(m, lvl)
    if not AR.FOE_STATS or type(m) ~= "table" or not plain(lvl) or lvl < 1 then return nil end
    local hp, atk = AR.Ordinary(lvl, m.k)
    hp = hp * AR.Squish(lvl)
    if not (plain(m.hp) and plain(m.atk) and hp > 0 and atk > 0) then return nil end
    local s = { sta = AR.ORDINARY * m.hp / hp, str = AR.ORDINARY * m.atk / atk }
    if plain(m.spell) and AR.StatUsed(m, "int") then s.int = AR.ORDINARY * m.spell / atk end
    return s
end
-- A stat as a card SAYS it: an enemy matched to a level its numbers' own
-- (`f.says`), anyone else's as AR.StatOf has it.
function AR.StatSaid(f, k)
    local s = (AR.FOE_STATS and type(f) == "table" and type(f.says) == "table") and f.says[k] or nil
    -- (and what the abilities that are always on give it as its side
    -- stands: AR.STAT_BUFF)
    local up = (AR.STAT_BUFF and type(f) == "table" and type(f.sb) == "table" and plain(f.sb[k])) and f.sb[k] or 0
    if plain(s) then return max(1, floor(s + up + 0.5)) end
    if up == 0 then return AR.StatOf(f, k) end
    local v = type(f.stats) == "table" and f.stats[k] or nil
    return v and max(1, floor(v + up + 0.5)) or nil
end
-- A STAT ON THE TABLE SAYS WHAT THE FIGHT WILL USE (0.1.1144; `AR.STAT_BUFF
-- = nil`: the card's own, as before). The player, with a picture of a card
-- of Agility 10 that has Drill ("Agility +1.5 for each other Humanoid in
-- the party"): "i have 4 other humanoids in my party - this guy's AGI
-- score should raise up to reflect the ability buff IMO". The fight has
-- always counted it (who moves first, who is missed: AR.PassOf); the card
-- said its own number. So a card standing on the table says its Agility
-- with what the always-on abilities of its side give it AS THE SIDE
-- STANDS: worked out by the fight's own sums (AR.PassSet, AR.KinCount,
-- AR.PassOf) at full health before the first turn, so what needs a hurt
-- card or a fallen one adds nothing yet. Its number is green, as one with
-- points placed is, and its tooltip's dodge is counted from it. Agility is
-- the one stat such an ability gives (`AR.STAT_BUFF.keys`). NOT on the
-- card's page or in the deck's rows: those are the card by itself, where
-- points are placed. Claude's: all of it. Nothing of a fight changes.
AR.STAT_BUFF = { keys = { "agi" } }
function AR.StatBuffs(list)
    local B = AR.STAT_BUFF
    if type(list) ~= "table" then return false end
    for _, f in ipairs(list) do
        if type(f) == "table" then f.sb = nil end
    end
    local n, st = #list, {}
    if not B or n == 0 then return false end
    for i, f in ipairs(list) do
        if type(f) ~= "table" or not plain(f.hp) then return false end
        st[i] = { hp = f.hp, max = f.hp, fx = {}, tick = 0, weak = 0, hexed = 0 }
    end
    if not AR.PassSet(list, n, st) then return false end
    AR.KinCount(list, n, st)
    local any = false
    for i, f in ipairs(list) do
        for _, k in ipairs(B.keys) do
            local up = AR.PassOf(st, i, k)
            if plain(up) and up ~= 0 then
                f.sb = f.sb or {}
                f.sb[k], any = up, true
            end
        end
    end
    return any
end
-- How often a blow at `f` misses (a spell never does).
function AR.MissAt(f, hexed)
    return min(AR.DODGE_MAX, max(AR.DODGE_MIN, AR.MISS + (hexed and 0.35 or 0) + (type(f) == "table" and f.dodge or 0)))
end
-- A card's stamina: pips left (a card that never fought has them all).
function AR.Pips(card)
    local st = type(card) == "table" and card.st
    if not plain(st) then return AR.STAMINA end
    return max(0, min(AR.STAMINA, floor(st)))
end
-- A fight's toll: one pip, or all of them (`all`: it was brought to nothing).
function AR.Tire(card, all)
    card.st = all and 0 or max(0, AR.Pips(card) - 1)
end
-- `secs` of your own rest, onto every card that is short. Returns the pips
-- given back.
function AR.Rest(a, secs)
    if not plain(secs) or secs <= 0 then return 0 end
    local got = 0
    for _, card in ipairs(a.deck) do
        local st = AR.Pips(card)
        if st < AR.STAMINA then
            local sr = (plain(card.sr) and card.sr > 0 and card.sr or 0) + secs
            local n = min(AR.STAMINA - st, floor(sr / AR.REST))
            st, sr, got = st + n, sr - n * AR.REST, got + n
            if st >= AR.STAMINA then card.st, card.sr = nil, nil else card.st, card.sr = st, sr end
        elseif card.st ~= nil or card.sr ~= nil then
            card.st, card.sr = nil, nil
        end
    end
    return got
end
-- WHAT VIGOR IS, WHERE ITS PIPS ARE (0.1.1124; `AR.VIGOR_TIP = nil`: no
-- tooltip). The player asked "what's the cooldown on a vigor pip?" and, of
-- the answer: "maybe we need to add a tooltip to the vigor pip section
-- that says as much". The Vigor row of a card's page says, pointed at,
-- what takes a pip and what gives one back, its numbers read from the
-- rules themselves (AR.FALL, AR.REST), and for a card that is short how
-- much rest its next pip is away. The words are this thread's.
AR.VIGOR_TIP = { rows = true, pad = 3, h = 16 }
function AR.VigorSays(card)
    local body = { 0.86, 0.86, 0.9 }
    local all = AR.FALL >= AR.STAMINA
    local rows = {
        { "Vigor", 1, 1, 1 },
        { "A fight costs 1", body[1], body[2], body[3] },
        { all and "Falling costs all" or ("Falling costs " .. AR.FALL .. " in a win, all in a loss"), body[1], body[2], body[3] },
        { "A mission costs 1 a zone, not a fight", body[1], body[2], body[3] },
        { "+1 per " .. AR.Span(AR.REST) .. " of rest at an inn or in a city, logged out too", 0.12, 1, 0 },
    }
    local left = type(card) == "table" and AR.RestLeft(card) or nil
    if left then rows[#rows + 1] = { "Next after " .. AR.Span(left) .. " of rest", 1, 0.82, 0 } end
    return rows
end
function AR.VigorTipMake(vig, p)
    if not AR.VIGOR_TIP or type(vig) ~= "table" or not vig.SetScript then return end
    vig:EnableMouse(true)
    vig:SetScript("OnEnter", function(h)
        if AR.VIGOR_TIP then AR.ShowTip(h, AR.VigorSays(type(p) == "table" and p.card or nil)) end
    end)
    vig:SetScript("OnLeave", function() GameTooltip:Hide() end)
end
-- THE SAME OVER THE PIPS OF A ROW OF THE DECK (0.1.1124; `AR.VIGOR_TIP.rows
-- = nil`: not there). The player: "add the same tooltip to the pips on the
-- deck rows". A frame over the row's pips that takes the mouse's pointing
-- and NOT its buttons (SetMouseClickEnabled: READ in the game's source for
-- this build, SimpleScriptRegionAPIDocumentation.lua, and used by the
-- game's own frames; not tried here), so a click or a drag begun on the
-- pips is still the row's. Without that call the frame is not made: a row
-- that can't be clicked on its pips would be worse than no tooltip. The
-- row stays lit while the pips are pointed at.
function AR.VigorHover(b)
    local V = AR.VIGOR_TIP
    if type(V) ~= "table" or not V.rows or type(b) ~= "table" or b.vigTip then return end
    local t = CreateFrame("Frame", nil, b)
    if not t.SetMouseClickEnabled then
        t:Hide()
        return
    end
    t:SetSize((AR.STAMINA - 1) * 7 + 5 + V.pad * 2, V.h)
    t:SetPoint("RIGHT", b, "RIGHT", -8 + V.pad, 0)
    t:SetFrameLevel(b:GetFrameLevel() + 2)
    t:EnableMouse(true)
    t:SetMouseClickEnabled(false)
    t:SetScript("OnEnter", function(self)
        b.over = true
        AR.RowPaint(b)
        if type(AR.VIGOR_TIP) == "table" and AR.VIGOR_TIP.rows and b.card then AR.ShowTip(self, AR.VigorSays(b.card)) end
    end)
    t:SetScript("OnLeave", function()
        b.over = false
        AR.RowPaint(b)
        GameTooltip:Hide()
    end)
    b.vigTip = t
end
-- Seconds of rest until a card's next pip (nothing for a card not short).
function AR.RestLeft(card)
    if AR.Pips(card) >= AR.STAMINA then return nil end
    return max(1, AR.REST - (plain(card.sr) and card.sr > 0 and card.sr or 0))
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
-- WHAT A CARD OF SOMEONE YOU TALKED TO CAN DO (0.1.1010). Until now every
-- one of them mended. The player: "i'd like to discontinue having all NPC
-- 'chat' card gains receive Mend, let's see if we can't use a bit of
-- context to give them something more interesting, if there's anything
-- available for that in the data". There is: the book keeps the line under
-- its name (r.sub: "Priest Trainer", "Innkeeper", "Journeyman Blacksmith";
-- MEASURED on the player's book, 169 of 241 have one) and what it is to
-- you (r.ro: vendor, trainer, flight, ...). So: the first line of
-- AR.FOLK_SUB whose word stands in its title (a Lua pattern, lower case;
-- the narrower words first), else the first of AR.FOLK_ROLE it is, else
-- AR.FOLK_ANY; of that line's abilities, the one its number picks (so two
-- smiths need not be alike, and one smith is always the same). ONE
-- ability, as before. Every line here is Claude's.
AR.FOLK_SUB = {
    { "warrior trainer", { "sweep", "brace", "rally", "riposte" } },
    { "paladin trainer", { "oath", "aegis", "halo" } },
    { "priest trainer", { "absolve", "chorus", "reprieve" } },
    { "druid trainer", { "bloom", "bramble", "thrive" } },
    { "shaman trainer", { "arc", "quicken", "salve" } },
    { "mage trainer", { "sear", "freeze", "arc" } },
    { "warlock trainer", { "siphon", "dread", "malice" } },
    { "demon trainer", { "siphon", "dread", "malice" } },
    { "rogue trainer", { "stiletto", "smoke", "slip" } },
    { "hunter trainer", { "needle", "expose", "tangle" } },
    { "weapon master", { "flurry", "riposte", "deathblow" } },
    { "pet trainer", { "howl", "pounce", "frenzy" } },
    { "stable", { "howl", "pounce", "frenzy" } },
    { "handler", { "howl", "pounce", "frenzy" } },
    { "gryphon", { "quicken", "pounce", "slip" } },
    { "wind rider", { "quicken", "pounce", "slip" } },
    { "hippogryph", { "quicken", "pounce", "slip" } },
    { "flight", { "quicken", "pounce", "slip" } },
    { "physician", { "mend", "reprieve", "salve" } },
    { "first aid", { "mend", "reprieve", "salve" } },
    { "drunk", { "daze", "abandon" } },
    { "gun", { "needle", "expose", "exploit" } },
    { "%f[%a]bow", { "needle", "expose", "exploit" } },
    { "ranged", { "needle", "expose", "exploit" } },
    { "engineer", { "spark", "jolt", "overload" } },
    { "enchant", { "attune", "quicken", "mirror", "jinx" } },
    { "arcane", { "attune", "quicken", "mirror", "jinx" } },
    { "reagent", { "attune", "quicken", "mirror", "jinx" } },
    { "alchem", { "lace", "salve", "spore" } },
    { "herbal", { "lace", "salve", "spore" } },
    { "skinn", { "gash", "hobble", "rind" } },
    { "leather", { "gash", "hobble", "rind" } },
    { "butcher", { "gash", "stiletto" } },
    { "barber", { "gash", "stiletto" } },
    { "fish", { "tangle", "hobble" } },
    { "smith", { "brace", "bulwark", "breach" } },
    { "armor", { "brace", "bulwark", "breach" } },
    { "shield", { "brace", "bulwark", "breach" } },
    { "weapon", { "breach", "crusher", "deathblow" } },
    { "mining", { "crusher", "tremor", "brace" } },
    { "miner", { "crusher", "tremor", "brace" } },
    { "architect", { "crusher", "tremor", "brace" } },
    { "tailor", { "aegis", "rime", "haven" } },
    { "cloth", { "aegis", "rime", "haven" } },
    { "innkeeper", { "salve", "boon", "vigil", "thrive" } },
    { "cook", { "salve", "boon", "vigil", "thrive" } },
    { "baker", { "salve", "boon", "vigil", "thrive" } },
    { "food", { "salve", "boon", "vigil", "thrive" } },
    { "drink", { "salve", "boon", "vigil", "thrive" } },
    { "bartender", { "salve", "boon", "vigil", "thrive" } },
    { "barmaid", { "salve", "boon", "vigil", "thrive" } },
    { "vintner", { "salve", "boon", "vigil", "thrive" } },
    { "%f[%a]wine", { "salve", "boon", "vigil", "thrive" } },
    { "%f[%a]ale%f[%A]", { "salve", "boon", "vigil", "thrive" } },
    { "banker", { "fortune", "tithe", "haven" } },
    { "auction", { "fortune", "tithe", "haven" } },
    { "guild", { "fortune", "tithe", "haven" } },
    { "tabard", { "fortune", "tithe", "haven" } },
    { "militia", { "rally", "oath", "bellow" } },
    { "league", { "rally", "oath", "bellow" } },
    { "dawn", { "rally", "oath", "bellow" } },
    { "officer", { "rally", "oath", "bellow" } },
    { "quartermaster", { "rally", "oath", "bellow" } },
    { "adventurer", { "flurry", "boon" } },
    { "suppl", { "fortune", "boon", "rally" } },
    { "goods", { "fortune", "boon", "rally" } },
    { "trade", { "fortune", "boon", "rally" } },
    { "merchant", { "fortune", "boon", "rally" } },
    { "vendor", { "fortune", "boon", "rally" } },
}
AR.FOLK_ROLE = {
    { "inn", { "salve", "boon", "vigil" } },
    { "flight", { "quicken", "pounce", "slip" } },
    { "stable", { "howl", "pounce", "frenzy" } },
    { "repair", { "brace", "bulwark", "breach" } },
    { "trainer", { "rally", "attune", "boon" } },
    { "bank", { "fortune", "tithe", "haven" } },
    { "auction", { "fortune", "tithe", "haven" } },
    { "vendor", { "fortune", "boon", "rally" } },
    { "quest", { "boon", "rally", "omen", "aegis", "oath" } },
}
AR.FOLK_ANY = { "fortune", "omen", "boon", "jinx", "salve", "calm" }
function AR.FolkAbil(id, sub, ro)
    local pool
    local title = str(sub) and sub:lower() or nil
    if title then
        for _, l in ipairs(AR.FOLK_SUB) do
            if title:find(l[1]) then pool = l[2] break end
        end
    end
    if not pool and type(ro) == "table" then
        for _, l in ipairs(AR.FOLK_ROLE) do
            if ro[l[1]] then pool = l[2] break end
        end
    end
    pool = pool or AR.FOLK_ANY
    return pool[(plain(id) and floor(id) or 0) % #pool + 1]
end
-- A card of one of them keeps what it could do when it was first looked at
-- (`card.fa`): the book may learn its title later, and a card does not
-- change under its owner. One found before this (it mended) is given its
-- own the same way, and a rule of its that said Mend says that instead;
-- unless a Mend is slotted on it, whose rule that then is.
function AR.FolkKeep(card, d)
    card.fa = d
    if d == "mend" or type(card.r) ~= "table" then return end
    for _, item in ipairs(type(card.ab) == "table" and card.ab or {}) do
        if type(item) == "table" and item.d == "mend" then return end
    end
    for k, r in pairs(card.r) do
        if type(r) == "table" and r.d == "mend" then card.r[k] = AR.RuleFor(d) end
    end
end
-- A creature as a fighter: nil for one with no name or no level. One you
-- only talk to is nobody's enemy: it is made only with `folk` (a card of
-- it), at `lvlIf` or AR.FOLK_LEVEL where the book has no level, and can do
-- `fa` (its card's own) or what AR.FolkAbil says.
function AR.Fighter(id, k, folk, lvlIf, fa)
    local B = ns.Bestiary
    local r = B and B.view and B.view(id)
    -- (a faction's hero the Arena saw itself and the book has not: AR.HeroSheet)
    if (type(r) ~= "table" or not str(r.n)) and AR.HeroSheet then r = AR.HeroSheet(id) end
    if type(r) ~= "table" or not str(r.n) then return nil end
    local isFolk = (r.np or r.ag == 2) and true or false
    if isFolk and not folk then return nil end
    local lvl = plain(r.hi) and r.hi or (plain(r.lo) and r.lo) or nil
    if isFolk and not (lvl and lvl >= 1) then lvl = (plain(lvlIf) and lvlIf >= 1) and lvlIf or AR.FOLK_LEVEL end
    if not lvl or lvl < 1 then return nil end
    local rk = rankOf(r)
    local mul = AR.RANK[rk or ""] or PLAIN_RANK
    local f = { id = id, name = r.n, lvl = lvl, rank = rk, t = str(r.t) and r.t or nil, f = str(r.f) and r.f or nil, keys = {}, folk = isFolk or nil }
    -- (where it was met, by name and in order: the zones to fight in are
    -- made of these, AR.Lands)
    if type(r.z) == "table" then
        local zs = {}
        for name in pairs(r.z) do
            if str(name) then zs[#zs + 1] = name end
        end
        table.sort(zs)
        if #zs > 0 then f.zs = zs end
    end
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
    -- (for its suit: the game's own word for a creature that has mana. On
    -- file the book has three such words, WARRIOR, PALADIN and MAGE; that
    -- the middle one means "fights and has mana" is taken from the game's
    -- family, not measured here.)
    if r.mana or r.uc == "MAGE" or r.uc == "PALADIN" then f.mana = true end
    if isFolk then
        local d = (str(fa) and AR.ABIL[fa]) and fa or AR.FolkAbil(id, r.sub, r.ro)
        f.fa, f.keys[AR.ABIL[d].key] = d, true
        -- (the stat its ability goes by is one it was born with)
        f.schooled = AR.AbilStat(AR.ABIL[d])
    end
    if AR.TOUGH[rk or ""] then f.keys.guard = true end
    f.suit = AR.SuitOf(f)
    return AR.Shape(f, lvl, k)
end
-- A player you were grouped with, as a fighter. `pc` = { n, c, l }.
function AR.Friend(pc, k)
    if type(pc) ~= "table" or not str(pc.n) or not plain(pc.l) or pc.l < 1 then return nil end
    local f = { name = pc.n, lvl = pc.l, cls = str(pc.c) and pc.c or nil, pc = true, keys = {} }
    f.hp, f.atk = max(1, floor((k or 1) * AR.BaseHealth(pc.l) + 0.5)), max(1, AR.BaseHit(pc.l))
    for _, key in ipairs(AR.CLASS[pc.c or ""] or {}) do f.keys[key] = true end
    f.suit = AR.SuitOf(f)
    return AR.Shape(f, pc.l, k)
end
-- Every creature of your own book that can fight, in the order of their
-- numbers.
function AR.Pool()
    local ids, out = {}, {}
    for id, r in pairs(bookOf() or {}) do
        if plain(id) and id > 0 and type(r) == "table" and r.n ~= nil then ids[#ids + 1] = id end
    end
    table.sort(ids)
    local k = AR.BookScale()
    for _, id in ipairs(ids) do
        local ok, f = pcall(AR.Fighter, id, k)
        if ok and f then out[#out + 1] = f end
    end
    return out
end
local function might(f) return f.hp * f.atk end
local function weakerFirst(x, y)
    local px, py = might(x), might(y)
    if px ~= py then return px < py end
    return (x.id or 0) < (y.id or 0)
end
-- Every creature that can fight, from the weakest to the strongest
-- (`f.rung` is its place): the starter cards are its first, and the zones
-- are made of it (AR.Lands). Until 0.1.991 it was the ladder of bosses.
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
    b.spell = max(1, floor((f.spell or f.atk) * AR.BOSS.atk + 0.5))
    b.boss = true
    return b
end

-- What kind a creature is, for a pack: a key, its word ("Wolf", "Defias"),
-- what such a group is called, and whether the word is taken from its NAME
-- (a beast with no family on file: the name's last word; anything else:
-- its first). None for one that is no pack's: someone you talk to, an
-- elite, a rare, a boss of the world.
function AR.KindOf(f)
    if type(f) ~= "table" or not str(f.name) or f.folk or AR.RANK[f.rank or ""] then return nil end
    if f.t == "Beast" then
        local word = str(f.f) and f.f or f.name:match("(%S+)%s*$")
        if not word then return nil end
        return "beast:" .. word:lower(), word, "pack", not str(f.f)
    end
    local word = f.name:match("^(%S+)")
    if not word then return nil end
    return (str(f.t) and f.t:lower() or "creature") .. ":" .. word:lower(), word, "band", true
end
-- A pack out of creatures (the strongest first; one may be there more than
-- once): each a fighter of its own, made by AR.PACK, in its row. Those
-- with reach stand behind, AR.PACK_ROW to a row, and somebody always stands
-- in front; the front row comes first in the list.
function AR.Pack(key, name, members)
    local made, count, suits = {}, { front = 0, back = 0 }, {}
    local hp, atk = 0, 0
    for _, f in ipairs(members) do
        local m = {}
        for k, v in pairs(f) do m[k] = v end
        m.hp, m.atk = max(1, floor(f.hp * AR.PACK.hp + 0.5)), max(1, floor(f.atk * AR.PACK.atk + 0.5))
        m.spell = max(1, floor((f.spell or f.atk) * AR.PACK.atk + 0.5))
        m.foe, m.boss, m.rung = true, nil, nil
        local row = AR.Reach(m) and "back" or "front"
        if count[row] >= AR.PACK_ROW then row = row == "back" and "front" or "back" end
        count[row] = count[row] + 1
        m.row = row
        hp, atk = hp + m.hp, atk + m.atk
        if m.suit then suits[m.suit] = (suits[m.suit] or 0) + 1 end
        made[#made + 1] = m
    end
    if count.front == 0 then
        for i = 1, min(AR.PACK_ROW, #made) do made[i].row = "front" end
    end
    local list = {}
    for _, row in ipairs({ "front", "back" }) do
        for _, m in ipairs(made) do
            if m.row == row then list[#list + 1] = m end
        end
    end
    -- (the pack's suit, for the arrow on a card of yours: the suit most of
    -- it have, the earlier of AR.SUITS between equals)
    local suit
    for _, k in ipairs(AR.SUITS) do
        if suits[k] and (not suit or suits[k] > suits[suit]) then suit = k end
    end
    -- (those who may come later, AR.AID: the pack's own again, its last
    -- first, one for each place it leaves free, in the row with room)
    local aid
    if AR.AID and #list > 0 and #list < AR.PACK_MAX then
        aid = {}
        local rows = { front = 0, back = 0 }
        for _, m in ipairs(list) do rows[m.row] = rows[m.row] + 1 end
        for j = 1, AR.PACK_MAX - #list do
            local from, m = list[#list - ((j - 1) % #list)], {}
            for k, v in pairs(from) do m[k] = v end
            local row = from.row
            if rows[row] >= AR.PACK_ROW then row = row == "back" and "front" or "back" end
            rows[row] = rows[row] + 1
            m.row, m.aid = row, true
            aid[#aid + 1] = m
        end
    end
    return { pack = true, key = key, name = name, list = list, suit = suit, might = hp * atk, lvl = members[1] and members[1].lvl, aid = aid }
end
-- ZONES IN THE PLACE OF THE LADDERS (0.1.991). The player, of the two
-- pills under the boss: "this "weaker stronger" concept is one i'm not a
-- big fan of; i think i would rather select a "zone" with level ranges and
-- have the party venture into that zone and encounter mobs generally from
-- that zone, with randomized exceptions". Until then every creature of the
-- book stood on one ladder as a boss, and every pack on another (0.1.972,
-- `AR.Packs`, gone), walked a rung at a time.
--   A ZONE is a zone of your own bestiary: every creature that can fight is
-- of the zones it was met in (one with none on file: AR.NOWHERE). Its
-- LEVELS are those of its creatures, less the strays: from the middle one
-- outward for as long as the next is no more than AR.MEET.gap levels off
-- (MEASURED on the player's book, 20 zones: one creature of level 40 made
-- The Barrens "11 to 40", a level 10 one Stormwind City "10 to 26").
--   WHAT IS MET there is drawn by the dice (AR.Meet) AS FIGHT IS PRESSED
-- (0.1.992; in 0.1.991 it stood on the board before the fight, until
-- beaten or left): three or four plain creatures of the zone, their leader
-- within AR.MEET.near levels of the party's own level (held to the zone's
-- levels), the others its own kind mostly, none above it and none more
-- than AR.PACK_NEAR under it. THE EXCEPTIONS, each by its own throw: an
-- elite or a rare of the zone alone, as a boss (`lone`, only one near the
-- party's level); a leader of any level the zone has (`wild`); one of the
-- group a creature of another zone (`stray`).
--   Every number and every rule of this is CLAUDE'S, the first go.
AR.MEET = { near = 2, gap = 3, lone = 1 / 6, wild = 1 / 8, stray = 1 / 6, kin = 2 / 3 }
AR.NOWHERE = "Parts unknown"
local function byLevel(x, y)
    if x.lvl ~= y.lvl then return x.lvl < y.lvl end
    return (x.id or 0) < (y.id or 0)
end
-- The levels of a zone, out of its creatures in the order of their levels:
-- the lowest and the highest, strays left out.
function AR.LandLevels(list)
    local n = #list
    if n == 0 then return nil end
    local lo = floor((n + 1) / 2)
    local hi = lo
    while lo > 1 and list[lo].lvl - list[lo - 1].lvl <= AR.MEET.gap do lo = lo - 1 end
    while hi < n and list[hi + 1].lvl - list[hi].lvl <= AR.MEET.gap do hi = hi + 1 end
    return list[lo].lvl, list[hi].lvl
end
-- The zones of a book, the lowest first: { name, lo, hi, list (all that
-- fight there), plain, ranked (elite, rare, boss), has = { [id] = true } }.
function AR.Lands(pool)
    local at, out = {}, {}
    for _, f in ipairs(pool or AR.Pool()) do
        if plain(f.lvl) and not f.folk then
            for _, name in ipairs((type(f.zs) == "table" and #f.zs > 0) and f.zs or { AR.NOWHERE }) do
                local z = at[name]
                if not z then
                    z = { name = name, list = {}, plain = {}, ranked = {}, has = {} }
                    at[name], out[#out + 1] = z, z
                end
                if not z.has[f.id] then
                    z.has[f.id] = true
                    z.list[#z.list + 1] = f
                    local t = AR.RANK[f.rank or ""] and z.ranked or z.plain
                    t[#t + 1] = f
                end
            end
        end
    end
    for _, z in ipairs(out) do
        table.sort(z.list, byLevel)
        table.sort(z.plain, byLevel)
        table.sort(z.ranked, byLevel)
        z.lo, z.hi = AR.LandLevels(z.list)
    end
    table.sort(out, function(x, y)
        if x.lo ~= y.lo then return x.lo < y.lo end
        if x.hi ~= y.hi then return x.hi < y.hi end
        return x.name < y.name
    end)
    return out
end
-- The zone that is up: the one chosen, else the first (the lowest).
function AR.LandOf(a, lands)
    for _, z in ipairs(lands) do
        if z.name == a.land then return z end
    end
    return lands[1]
end
-- A zone's levels in a few signs ("1-12", "8").
function AR.LevelSpan(z) return z.lo == z.hi and tostring(z.lo) or (z.lo .. "-" .. z.hi) end
-- How high a party stands: its cards' own levels, the mean (none: nil).
function AR.PartyLevel(party)
    local n, sum = 0, 0
    for _, f in ipairs(party or {}) do
        n, sum = n + 1, sum + (plain(f.clv) and f.clv or 1)
    end
    if n == 0 then return nil end
    return floor(sum / n + 0.5)
end
-- The level a party of level `lvl` meets its foes at in a zone: its own,
-- held to the zone's levels (no party: the zone's lowest); or `want`, the
-- level chosen (AR:Level), held to the zone's the same.
function AR.MeetLevel(zone, lvl, want)
    if plain(want) then return max(zone.lo, min(zone.hi, floor(want))) end
    return max(zone.lo, min(zone.hi, plain(lvl) and lvl or zone.lo))
end
local function nearest(list, L)
    local best, out = nil, {}
    for _, f in ipairs(list) do
        local d = abs(f.lvl - L)
        if not best or d < best then best, out = d, { f }
        elseif d == best then out[#out + 1] = f end
    end
    return out
end
local function oneOf(list, rng) return list[min(#list, floor(rng() * #list) + 1)] end
-- What a party of level `lvl` meets in a zone, by the dice: { z = the
-- zone's name, ids = the creatures (the leader first), lv = the level it
-- was drawn at, lone = a boss alone, led = one of rank leads the group,
-- wild = a leader from outside the party's levels, stray = which of `ids`
-- is no creature of the zone }.
-- `pool`: every creature of the book (strays come out of it).
function AR.Meet(zone, lvl, rng, pool, want)
    if type(zone) ~= "table" or #zone.list == 0 then return nil end
    local M = AR.MEET
    local L = AR.MeetLevel(zone, lvl, want)
    local meet = { z = zone.name, ids = {}, lv = L }
    -- (one of rank alone: only one near the party's level, so that a party
    -- of the first level does not walk into the zone's elite; a zone with
    -- nothing plain, a dungeon, has nothing else to meet)
    local lone = {}
    for _, f in ipairs(zone.ranked) do
        if f.lvl >= L - AR.PACK_NEAR and f.lvl <= L + M.near then lone[#lone + 1] = f end
    end
    if #zone.plain == 0 and #lone == 0 then lone = nearest(zone.ranked, L) end
    local function places() return AR.PackSize(rng) end
    if #lone > 0 and (#zone.plain == 0 or rng() < M.lone) then
        local head = oneOf(lone, rng)
        meet.ids[1] = head.id
        local used = AR.PlacesOf(head)
        -- (a boss fills a group by itself)
        if used >= AR.PACK_MAX then
            meet.lone = true
            return meet
        end
        -- (an elite or a rare leads: plain ones of the zone not above it
        -- nor far under it for the places left; where there are none,
        -- others of rank that fit (a boss never does), and in a zone with
        -- nothing plain the group is full)
        meet.led = true
        local room = #zone.plain == 0 and AR.PACK_MAX or max(used, places())
        local under, peers = {}, {}
        for _, f in ipairs(zone.plain) do
            if f.lvl <= head.lvl and f.lvl >= head.lvl - AR.PACK_NEAR then under[#under + 1] = f end
        end
        for _, f in ipairs(zone.ranked) do
            if f.lvl <= head.lvl and f.lvl >= head.lvl - AR.PACK_NEAR then peers[#peers + 1] = f end
        end
        while used < room do
            if #under > 0 then
                meet.ids[#meet.ids + 1] = oneOf(under, rng).id
                used = used + 1
            else
                local fit = {}
                for _, f in ipairs(peers) do
                    if used + AR.PlacesOf(f) <= room then fit[#fit + 1] = f end
                end
                if #fit == 0 then break end
                local f = oneOf(fit, rng)
                meet.ids[#meet.ids + 1] = f.id
                used = used + AR.PlacesOf(f)
            end
        end
        return meet
    end
    local wild = rng() < M.wild
    local cands = {}
    if wild then
        cands = zone.plain
    else
        for _, f in ipairs(zone.plain) do
            if abs(f.lvl - L) <= M.near then cands[#cands + 1] = f end
        end
        if #cands == 0 then cands = nearest(zone.plain, L) end
    end
    local lead = oneOf(cands, rng)
    if wild and abs(lead.lvl - L) > M.near then meet.wild = true end
    local size = places()
    local key = AR.KindOf(lead)
    local kin, any = {}, {}
    for _, f in ipairs(zone.plain) do
        if f.lvl <= lead.lvl and f.lvl >= lead.lvl - AR.PACK_NEAR then
            any[#any + 1] = f
            if key and AR.KindOf(f) == key then kin[#kin + 1] = f end
        end
    end
    meet.ids[1] = lead.id
    for n = 2, size do
        local from = (#kin > 0 and rng() < M.kin) and kin or any
        meet.ids[n] = oneOf(from, rng).id
    end
    if rng() < M.stray then
        local out = {}
        for _, f in ipairs(pool or {}) do
            if not zone.has[f.id] and not AR.RANK[f.rank or ""] and not f.folk and plain(f.lvl)
                and f.lvl <= lead.lvl and f.lvl >= lead.lvl - AR.PACK_NEAR then out[#out + 1] = f end
        end
        if #out > 0 then
            local at = 2 + min(size - 2, floor(rng() * (size - 1)))
            meet.ids[at], meet.stray = oneOf(out, rng).id, at
        end
    end
    return meet
end
-- What a group is called: its kind's word where all are of one kind
-- ("Wolf pack", "Defias band"; not for a word out of ONE creature's name),
-- the creature's own name where all are the same creature, else a band.
function AR.MeetName(members)
    local first = members[1]
    if not first then return "" end
    -- (a group led by one of rank is its leader's)
    if AR.RANK[first.rank or ""] and #members > 1 then return "Band of " .. first.name end
    local key, word, sort, named = AR.KindOf(first)
    local oneKind, oneCreature = key ~= nil, true
    for _, f in ipairs(members) do
        if AR.KindOf(f) ~= key then oneKind = false end
        if f.id ~= first.id then oneCreature = false end
    end
    if oneKind and not (named and oneCreature) then return word .. " " .. sort end
    if oneCreature then return first.name end
    return "Roaming band"
end
-- WHAT IS MET IS A MATCH FOR FIVE CARDS NOTHING WAS DONE TO (0.1.1071). The
-- player: "i want it to be that if i have 5 gray tier cards with no added
-- abilities and no added weapons, and no rules set to focus-fire mobs,
-- then i will likely lose. i want abilities and weapons and spending extra
-- cards for stats and building rulesets to matter, and to set them
-- improperly or not at all, to result in losses". MEASURED before it
-- (dist/ARENA.md): such a party won 84 fights in 100, and what decided a
-- fight was the dice of the pack: how many it was (3 to 6) and how its
-- levels fell, its health times its attack anywhere from a third of the
-- party's to three times it. So a pack (or a boss alone) is now brought to
-- ONE strength: AR.FOE.power times that of AR.PARTY Common cards of the
-- level it is met at with their levels' points spent and nothing else
-- (AR.BarePower: all their health times all their attack, the number that
-- told the fights apart), give or take `spread` by who is in it; its
-- members keep how they compare with one another, and `split` of the
-- change goes to health, the rest to attack. And a card whose rules do not
-- say whom goes for ANY enemy in reach, not the weakest (AR.AIM, in
-- AR.Battle). The three numbers are Claude's, chosen by the measurements.
-- (nil / "weak": the way of before, which the older checks' fights were
-- written down in.)
-- `lean` (0.1.1090): a suit leans a card's stats now (AR.SUIT_LEAN), so
-- five plain cards are more than the yardstick says, and the packs were
-- left as they were. Told so (a plain party of two Might and a Guile in
-- front of two casters won 21 in 100 at level 1 before the lean and 52
-- after), and asked whether the packs should be made stronger to match,
-- the player: "Strengthen packs". So while the lean is on a pack (or a
-- boss alone) is this much stronger again: 1.35 times the yardstick in
-- all. Claude's number, by the measurements (dist/ARENA.md): the one at
-- which the four plain parties measured win, between them, as often as
-- before the lean.
-- EACH OF A GROUP IS WHAT IT IS, HOWEVER MANY COME (0.1.1129). The player,
-- shown that at one level a group of three large ones beat every hand
-- measured and one of six small ones lost to most (the one strength above
-- shared out among fewer): "i want this randomized, not set up so that
-- everything is the same fight just a different shape. i think the mobs
-- should be what they are regardless of how many show up. if i get lucky
-- and get a group of 3, great, some xp. if i get unlucky and get a group of
-- 6, well crap, i'll do what i can and flee if it gets hairy." So the one
-- strength is that of a group of `per` PLACES (AR.PlacesOf: a plain one
-- takes one, a rare two, an elite three), and each of a group is made as
-- one of such a group whatever the group's size: a group of three places
-- has (3 / per) squared of that strength, one of six (6 / per) squared. A
-- boss alone is as it was. `per` is Claude's number, by the measurements
-- (dist/ARENA.md). nil: every group the one strength, as before.
AR.FOE = { power = 1.2, spread = 0.12, split = 0.4, lean = 1.125, per = 4.5 }
AR.AIM = "any"
function AR.BarePower(lvl)
    lvl = (plain(lvl) and lvl >= 1) and lvl or 1
    local up = 1 + (lvl - 1) / (2 * AR.ORDINARY)
    return (AR.PARTY * AR.BaseHealth(lvl) * AR.Squish(lvl) * up) * (AR.PARTY * AR.BaseHit(lvl) * up)
end
-- (`foe`: a pack or a boss just made, its fighters its own; `ids`: who is
-- in it, for the spread)
function AR.FoeMatch(foe, lvl, ids)
    local F = AR.FOE
    if not F or type(foe) ~= "table" then return foe end
    local list = foe.list or { foe }
    local hp, atk = 0, 0
    for _, m in ipairs(list) do hp, atk = hp + m.hp, atk + m.atk end
    if hp <= 0 or atk <= 0 then return foe end
    local sum = 0
    for _, id in ipairs(type(ids) == "table" and ids or {}) do sum = sum + (plain(id) and id or 0) * 31 end
    local by = AR.BarePower(lvl) * F.power * (AR.SUIT_LEAN and F.lean or 1) * (1 + F.spread * (2 * (sum % 100) / 100 - 1)) / (hp * atk)
    -- (each of a group is what it is: AR.FOE.per)
    if foe.list and plain(F.per) and F.per > 0 then
        local places = 0
        for _, m in ipairs(list) do places = places + AR.PlacesOf(m) end
        by = by * (places / F.per) ^ 2
    end
    local kh, ka = by ^ F.split, by ^ (1 - F.split)
    hp, atk = 0, 0
    for _, m in ipairs(list) do
        m.hp, m.atk = max(1, floor(m.hp * kh + 0.5)), max(1, floor(m.atk * ka + 0.5))
        if m.spell then m.spell = max(1, floor(m.spell * ka + 0.5)) end
        hp, atk = hp + m.hp, atk + m.atk
        -- (the level it is a match for, which its card says: 0.1.1107)
        if plain(lvl) then m.mlv = lvl end
        m.says = AR.FoeSays(m, lvl)
    end
    if foe.list then foe.might = hp * atk end
    -- (those who may come later are a match the same)
    for _, m in ipairs(type(foe.aid) == "table" and foe.aid or {}) do
        m.hp, m.atk = max(1, floor(m.hp * kh + 0.5)), max(1, floor(m.atk * ka + 0.5))
        if m.spell then m.spell = max(1, floor(m.spell * ka + 0.5)) end
        if plain(lvl) then m.mlv = lvl end
        m.says = AR.FoeSays(m, lvl)
    end
    return foe
end
-- What was met, as the foe of a fight: a boss, or a pack (AR.Pack), which
-- knows its zone. None where it was met in another zone, or nothing of it
-- is in the book any more.
function AR.MeetFoe(meet, zone, byId)
    if type(meet) ~= "table" or type(zone) ~= "table" or type(byId) ~= "table" or meet.z ~= zone.name or type(meet.ids) ~= "table" then return nil end
    -- (a group is called after those of the zone, not after its stranger)
    local members, own = {}, {}
    for n, id in ipairs(meet.ids) do
        local f = byId[id]
        if f then
            members[#members + 1] = f
            if n ~= meet.stray then own[#own + 1] = f end
        end
    end
    if #members == 0 then return nil end
    local foe = meet.lone and AR.Boss(members[1]) or AR.Pack(nil, AR.MeetName(#own > 0 and own or members), members)
    AR.FoeMatch(foe, plain(meet.lv) and meet.lv or zone.lo, meet.ids)
    foe.zone = zone.name
    return foe
end

-- What a card can be told to do. `key` is what the fighter must have;
-- `cd` = it can be done once every so many of its turns; `when` is the
-- rule it starts out with.
AR.ABILS = { "mend", "guard", "stun", "bolt", "venom", "plague", "hex", "bane" }
AR.ABIL = {
    strike = { word = "Attack", short = "a plain attack", stat = "str", lines = { "Damage 100% Base" } },
    mend = { key = "mend", word = "Mend", cd = 3, when = "any50", short = "heals the worst off", to = "ally", stat = "spi", lines = { "Heals 100% Base" } },
    guard = { key = "guard", word = "Guard", cd = 4, when = "ally25", short = "takes the attacks", to = "self", lines = { "Takes the enemy's attacks for 2 rounds, 40% softer", "Front row only" } },
    stun = { key = "stun", word = "Stun", cd = 4, short = "stuns", stat = "str", lines = { "Damage 100% Base", "Stun: 1 round" } },
    bolt = { key = "sorcery", word = "Bolt", cd = 2, short = "a spell that never misses", stat = "int", lines = { "Spell damage 100% Base" } },
    venom = { key = "venom", word = "Venom", cd = 3, short = "poisons", stat = "str", lines = { "Damage 100% Base", "Poison 25% Base a round, 3 rounds" } },
    plague = { key = "plague", word = "Plague", cd = 4, short = "weakens", stat = "str", lines = { "Damage 100% Base", "Weak: hits 30% softer, 3 rounds" } },
    hex = { key = "hex", word = "Hex", cd = 4, short = "blinds", stat = "str", lines = { "Damage 100% Base", "Blind: misses more, 3 rounds" } },
    bane = { key = "bane", word = "Bane", cd = 2, short = "a lingering hurt", stat = "str", lines = { "Damage 100% Base", "Poison 20% Base a round, 2 rounds" } },
    withdraw = { word = "Withdraw", short = "leaves the fight alive", lines = { "Leaves the fight alive", "Earns nothing" } },
}
-- A HUNDRED ABILITIES (0.1.1003). The player: "we're going to need a
-- shitload more abilities, i want to be able to create a really unique
-- card character from like 100 abilities" (and before: "i want to mix
-- abilities a lot, from all classes and mobs"). The eight above stay as
-- they are, in the fight's own code; every other one is DATA (AR.ARTS),
-- done by one piece of the fight (`perform` in AR.Battle), and its words
-- are made from that data (AR.ArtText), so a tooltip can't say what the
-- fight does not do. Names, numbers, schools and statuses are all Claude's,
-- none taken from another game's list.
-- THE STATUSES. `bad`: an affliction (counted by "for each affliction",
-- taken off by a cleansing, looked at by "Enemy: not afflicted"); `dot`: a
-- hurt by the round; `scales`: worth more at a higher level of the ability;
-- `cap`: and never more than this. { ..., word, what is said as it lands }
AR.DOTS = { "burn", "bleed", "rot" }
AR.FX = {
    poison = { bad = true, dot = true, word = "Poison", is = "is poisoned", verb = "is poisoned for" },
    burn = { bad = true, dot = true, word = "Burn", is = "is burning", verb = "burns for" },
    bleed = { bad = true, dot = true, word = "Bleed", is = "is bleeding", verb = "bleeds for" },
    rot = { bad = true, dot = true, word = "Rot", is = "is rotting", verb = "rots for" },
    weak = { bad = true, word = "Weak", is = "hits softer" },
    blind = { bad = true, word = "Blind", is = "will miss more" },
    mark = { bad = true, scales = true, word = "Mark", is = "is marked" },
    seal = { bad = true, word = "Seal", is = "is sealed" },
    ward = { cap = 0.8, word = "Ward", is = "is warded" },
    might = { scales = true, word = "Might", is = "hits harder" },
    blur = { cap = 0.6, word = "Blur", is = "is hard to hit" },
    thorns = { scales = true, word = "Thorns", is = "will hit back" },
    shield = { word = "Shield", is = "is shielded" },
    regen = { word = "Regen", is = "is recovering" },
}
-- THE SCHOOLS: what an ability's small card is edged in, and what kind of
-- creature tends to drop it (AR.LEANS). `emblem` (0.1.1017): its mark in
-- the tooltip, asked for as "can we additionally icon these in a
-- simple-icon way that aligns with our icon set"; five drawn for it
-- (dist/icons.py: school_*), five the solid school emblems the set had.
AR.SCHOOLS = { "fang", "venom", "iron", "ember", "frost", "storm", "grave", "grace", "wild", "hex" }
AR.SCHOOL = {
    fang = { word = "Fang", color = { 0.90, 0.55, 0.35 }, emblem = "micro_school_fang" },
    venom = { word = "Venom", color = { 0.62, 0.86, 0.36 }, emblem = "micro_school_venom" },
    iron = { word = "Iron", color = { 0.80, 0.80, 0.86 }, emblem = "micro_school_iron" },
    ember = { word = "Ember", color = { 1.00, 0.55, 0.25 }, emblem = "micro_stat_fire_dmg" },
    frost = { word = "Frost", color = { 0.55, 0.85, 1.00 }, emblem = "micro_stat_frost_dmg" },
    storm = { word = "Storm", color = { 0.58, 0.64, 1.00 }, emblem = "micro_school_storm" },
    grave = { word = "Grave", color = { 0.66, 0.46, 0.86 }, emblem = "micro_stat_shadow_dmg" },
    grace = { word = "Grace", color = { 1.00, 0.90, 0.50 }, emblem = "micro_stat_holy_dmg" },
    wild = { word = "Wild", color = { 0.45, 0.86, 0.52 }, emblem = "micro_stat_nature_dmg" },
    hex = { word = "Hex", color = { 0.72, 0.52, 0.95 }, emblem = "micro_school_hex" },
}
AR.OLD_SCHOOL = { mend = "grace", guard = "iron", stun = "iron", bolt = "storm", venom = "venom", plague = "grave", hex = "hex", bane = "grave" }
for d, s in pairs(AR.OLD_SCHOOL) do AR.ABIL[d].school = s end
-- { id, name, school, emblem, cooldown, what it does }. What it does:
--   to     "foe" (said by nothing), "foes" (every enemy in reach), "ally",
--          "party", "self"
--   hit    a blow, this hard (1 = a plain one); hits: that many
--   spell  from Intellect, can't miss, reaches the back row (as a Bolt)
--   reach  reaches the back row;  sure  can't miss
--   low / high = { share, times }: harder on an enemy under / at or over
--          that share of its health
--   per    harder by this for each affliction on the enemy
--   fury   harder, the less health the card has: up to 1 + this
--   drain  heals the card by this share of the hurt done
--   cost   costs the card this share of its full health (never its last)
--   burst  ends that hurt-by-the-round on the enemy ("any": all of them)
--          and deals what was left at once, burstX times
--   stun   the enemy loses that many rounds (and is wary after, as Stun)
--   on     { { status, turns, worth } }: on whom it is for (a blow first
--          has to land);  me: the same, on the card itself afterwards
--   heal   heals, this many times what a Mend of the card's gives
--   cleanse  takes afflictions (and a stun) off;  cool: cooldowns shorter
--   guard  { the enemy's blows, the share taken off them }: as Guard
--   pick   "strong": with no one found by the rule, the hardest hitter
--   kin    { kind, share }: everything it does is that share more (under
--          nothing: less) for each OTHER one of that kind on its side
-- WHO IT IS PARTIED WITH (0.1.1058). The player: "let's add some ability
-- cards in that give bonuses to "partied with {beasts|demons|humanoids}"
-- or the inverse, "partied with {demons} reduces power by x" or whatever."
-- CLAUDE'S, each unasked: that these are abilities a card USES, as every
-- other is, with their strength going by the party (not something that is
-- always on); the six of them, their names and numbers; that the others
-- are counted as the fight begins, fallen later or not, never the card
-- itself; that a player's card is a Humanoid (as for what holds a
-- weapon); and that an ability never does less than AR.KIN_MIN of itself.
-- A creature's kind is the game's own word for it, from the bestiary.
AR.KIN_MIN = 0.25
function AR.KinOf(f)
    if type(f) ~= "table" then return nil end
    return (str(f.t) and f.t) or (f.pc ~= nil and "Humanoid") or nil
end
-- For each who fights, how many others of its own side are of each kind
-- (`n`: the party's size; set on what the fight keeps of each, `st`).
function AR.KinCount(all, n, st)
    for i = 1, #all do
        local kin = {}
        for j = (i <= n and 1 or n + 1), (i <= n and n or #all) do
            local kind = (j ~= i and not st[j].away) and AR.KinOf(all[j]) or nil
            if kind then kin[kind] = (kin[kind] or 0) + 1 end
        end
        st[i].kin = kin
    end
end
function AR.KinPower(ab, kin)
    if type(ab) ~= "table" or type(ab.kin) ~= "table" then return 1 end
    local with = type(kin) == "table" and kin[ab.kin[1]] or 0
    return max(AR.KIN_MIN, 1 + ab.kin[2] * with)
end
AR.ARTS = {
    -- FANG
    { "gash", "Gash", "fang", "wpn_fist", 3, { hit = 1, on = { { "bleed", 3, 0.25 } } } },
    { "maul", "Maul", "fang", "class_druid", 3, { hit = 1.6 } },
    { "flurry", "Flurry", "fang", "stat_agi", 3, { hit = 0.7, hits = 3 } },
    { "pounce", "Pounce", "fang", "class_hunter", 4, { hit = 1.3, reach = true, high = { 0.9, 1.4 } } },
    { "hobble", "Hobble", "fang", "prof_hide", 4, { hit = 0.8, on = { { "weak", 3 } } } },
    { "frenzy", "Frenzy", "fang", "stat_ap", 4, { to = "self", on = { { "might", 3, 0.5 } } } },
    { "savage", "Savage", "fang", "skin", 3, { hit = 1, fury = 1 } },
    { "howl", "Howl", "fang", "group", 5, { to = "party", on = { { "might", 2, 0.25 } } } },
    { "jugular", "Jugular", "fang", "stat_melee", 4, { hit = 1.1, low = { 0.35, 1.8 } } },
    { "packhunt", "Packhunt", "fang", "group", 3, { hit = 1, kin = { "Beast", 0.25 } } },
    { "lonefang", "Lonefang", "fang", "class_hunter", 4, { hit = 2, kin = { "Beast", -0.25 } } },
    -- VENOM
    { "needle", "Needle", "venom", "wpn_dagger", 2, { hit = 1.1, sure = true } },
    { "fester", "Fester", "venom", "dispel_poison", 3, { hit = 0.8, burst = "poison", burstX = 1.5 } },
    { "smoke", "Smoke", "venom", "class_rogue", 4, { to = "foes", on = { { "blind", 2 } }, grow = { lv = 2, me = { { "blur", 2, 0.12 } } } } },
    { "stiletto", "Stiletto", "venom", "wpn_thrown", 3, { hit = 1, reach = true, on = { { "bleed", 2, 0.2 } } } },
    { "daze", "Daze", "venom", "potion", 5, { stun = 1, on = { { "blind", 1 } }, grow = { lv = 2, on = { { "poison", 2, 0.12 } } } } },
    { "lace", "Lace", "venom", "potion", 4, { on = { { "poison", 4, 0.3 } } } },
    { "twinfang", "Twinfang", "venom", "wpn_dagger", 3, { hit = 0.8, hits = 2 } },
    { "expose", "Expose", "venom", "eye", 4, { hit = 0.7, sure = true, on = { { "mark", 2, 0.2 } } } },
    { "exploit", "Exploit", "venom", "class_rogue", 2, { hit = 1, per = 0.4 } },
    { "slip", "Slip", "venom", "stat_agi", 4, { to = "self", on = { { "blur", 2, 0.4 } } } },
    -- IRON
    { "sweep", "Sweep", "iron", "wpn_axe", 3, { to = "foes", hit = 0.8 } },
    { "breach", "Breach", "iron", "wpn_polearm", 4, { hit = 1, on = { { "mark", 3, 0.2 } } } },
    { "bulwark", "Bulwark", "iron", "stat_defense", 5, { to = "self", guard = { 3, 0.45, 5 } } },
    { "brace", "Brace", "iron", "armor_plate", 4, { to = "self", on = { { "ward", 2, 0.4 } } } },
    { "riposte", "Riposte", "iron", "wpn_sword", 4, { to = "self", on = { { "thorns", 3, 0.5 } } } },
    { "deathblow", "Deathblow", "iron", "class_warrior", 4, { hit = 1, low = { 0.3, 2.5 } } },
    { "crusher", "Crusher", "iron", "wpn_mace", 4, { hit = 2, me = { { "weak", 1 } } } },
    { "rally", "Rally", "iron", "leader", 5, { to = "party", cool = 1, grow = { lv = 2, on = { { "might", 2, 0.08 } } } } },
    { "ram", "Ram", "iron", "stat_str", 5, { hit = 0.6, sure = true, stun = 1 } },
    { "abandon", "Abandon", "iron", "wpn_axe", 3, { hit = 1.9, me = { { "mark", 2, 0.3 } } } },
    { "bellow", "Bellow", "iron", "class_warrior", 5, { to = "foes", on = { { "weak", 2 } }, grow = { lv = 2, me = { { "ward", 2, 0.1 } } } } },
    { "muster", "Muster", "iron", "leader", 5, { to = "party", on = { { "might", 2, 0.2 } }, kin = { "Humanoid", 0.2 } } },
    -- EMBER
    { "sear", "Sear", "ember", "stat_fire", 2, { spell = true, hit = 0.7, on = { { "burn", 2, 0.2 } } } },
    { "cinder", "Cinder", "ember", "stat_fire", 3, { spell = true, hit = 0.5, on = { { "burn", 4, 0.2 } } } },
    -- (Blaze: 0.6 until 0.1.1148. READ in the player's fight record: a
    -- level 1 card of attack 5 with it did the most damage in each of its
    -- three wins, 70 of a pack's 154 health in one. Offered 45%; the
    -- player: "i'm good with lowering blaze". Sleet and Tempest, of the
    -- same shape, are as they were: not asked.)
    { "blaze", "Blaze", "ember", "stat_fire_dmg", 4, { to = "foes", spell = true, hit = 0.45, on = { { "burn", 2, 0.12 } } } },
    { "flashover", "Flashover", "ember", "stat_fire_dmg", 3, { spell = true, hit = 0.6, burst = "burn", burstX = 2 } },
    { "pyre", "Pyre", "ember", "stat_fire_dmg", 4, { spell = true, hit = 1.3 } },
    { "brand", "Brand", "ember", "stat_fire", 4, { spell = true, hit = 0.6, on = { { "mark", 3, 0.25 } } } },
    { "wildfire", "Wildfire", "ember", "stat_fire", 4, { to = "foes", spell = true, on = { { "burn", 3, 0.18 } } } },
    { "stoke", "Stoke", "ember", "stat_fire_dmg", 4, { to = "self", cost = 0.1, on = { { "might", 3, 0.6 } } } },
    -- FROST
    { "chill", "Chill", "frost", "stat_frost", 3, { spell = true, hit = 0.5, on = { { "weak", 2 } } } },
    { "rime", "Rime", "frost", "stat_frost", 4, { to = "ally", on = { { "ward", 3, 0.3 } } } },
    { "freeze", "Freeze", "frost", "stat_frost_dmg", 5, { spell = true, hit = 0.3, stun = 1 } },
    { "fracture", "Fracture", "frost", "stat_frost_dmg", 3, { spell = true, hit = 0.8, per = 0.35 } },
    { "sleet", "Sleet", "frost", "stat_frost_dmg", 4, { to = "foes", spell = true, hit = 0.6 } },
    { "hoarfrost", "Hoarfrost", "frost", "stat_frost", 5, { to = "party", on = { { "ward", 2, 0.25 } } } },
    { "numb", "Numb", "frost", "stat_frost", 4, { spell = true, on = { { "blind", 2 }, { "weak", 2 } }, grow = { lv = 2, me = { { "shield", 2, 0.3 } } } } },
    { "shard", "Shard", "frost", "stat_frost_dmg", 2, { spell = true, hit = 0.8, low = { 0.5, 1.5 } } },
    -- STORM
    { "arc", "Arc", "storm", "stat_arcane_dmg", 3, { spell = true, hit = 0.6, hits = 2 } },
    -- (Tempest: 0.9 until 0.1.1149. The player, after Blaze went to 45%:
    -- "lower sleet and tempest to match if you think it's necessary, i
    -- haven't seen them yet". By the round, to every enemy, in Spell Base:
    -- Blaze 0.45 x 1.6 + its burn 0.24 = 0.96 in 4 rounds, 0.24 a round;
    -- Sleet 0.6 x 1.6 = 0.96 in 4, the same, so LEFT; Tempest 0.9 x 1.6 =
    -- 1.44 in 5, 0.29 a round: a fifth over. 0.75 makes it 1.2 in 5, 0.24.
    -- Claude's.)
    { "tempest", "Tempest", "storm", "stat_arcane_dmg", 5, { to = "foes", spell = true, hit = 0.75 } },
    { "jolt", "Jolt", "storm", "wpn_wand", 4, { spell = true, hit = 0.6, on = { { "seal", 2 } } } },
    { "static", "Static", "storm", "stat_arcane", 4, { to = "self", on = { { "thorns", 3, 0.6 } } } },
    { "overload", "Overload", "storm", "stat_arcane_dmg", 4, { spell = true, hit = 1.4, cost = 0.15 } },
    { "quicken", "Quicken", "storm", "focus", 5, { to = "ally", cool = 2, pick = "strong", grow = { lv = 2, on = { { "blur", 2, 0.1 } } } } },
    { "attune", "Attune", "storm", "wpn_staff", 4, { to = "self", on = { { "might", 2, 0.8 } } } },
    { "rift", "Rift", "storm", "stat_arcane", 4, { spell = true, hit = 0.9, me = { { "blur", 1, 0.3 } } } },
    { "spark", "Spark", "storm", "spell", 2, { spell = true, hit = 0.75, high = { 0.5, 1.4 } } },
    { "calm", "Calm", "storm", "class_mage", 5, { to = "self", cool = 3, grow = { lv = 2, on = { { "ward", 2, 0.1 } } } } },
    -- GRAVE
    { "leech", "Leech", "grave", "stat_shadow", 3, { hit = 0.9, drain = 0.6 } },
    { "siphon", "Siphon", "grave", "stat_shadow_dmg", 3, { spell = true, hit = 0.7, drain = 0.8 } },
    { "wither", "Wither", "grave", "stat_shadow", 4, { spell = true, on = { { "weak", 3 }, { "mark", 2, 0.15 } } } },
    { "decay", "Decay", "grave", "dispel_disease", 4, { on = { { "rot", 4, 0.32 } } } },
    { "tithe", "Tithe", "grave", "skull", 3, { hit = 1.8, cost = 0.15 } },
    { "dread", "Dread", "grave", "class_warlock", 5, { spell = true, on = { { "seal", 3 }, { "weak", 2 } }, grow = { lv = 2, on = { { "rot", 2, 0.1 } } } } },
    { "harvest", "Harvest", "grave", "stat_shadow_dmg", 3, { hit = 1, low = { 0.5, 1.4 }, drain = 0.4 } },
    { "reap", "Reap", "grave", "skull", 4, { hit = 0.8, burst = "any", burstX = 1.3 } },
    { "bloodgift", "Bloodgift", "grave", "class_warlock", 4, { to = "ally", heal = 1.5, cost = 0.15 } },
    { "pact", "Pact", "grave", "bound", 3, { spell = true, hit = 0.9, drain = 0.5, kin = { "Demon", 0.25 } } },
    -- GRACE
    { "salve", "Salve", "grace", "prof_aid", 3, { to = "ally", on = { { "regen", 3, 0.5 } } } },
    { "boon", "Boon", "grace", "buff", 4, { to = "ally", pick = "strong", on = { { "might", 3, 0.5 } } } },
    { "aegis", "Aegis", "grace", "class_paladin", 4, { to = "ally", on = { { "shield", 3, 1.2 } } } },
    { "absolve", "Absolve", "grace", "class_priest", 3, { to = "ally", cleanse = true, heal = 0.4 } },
    { "chorus", "Chorus", "grace", "role_healer", 5, { to = "party", heal = 0.5 } },
    -- (0.1.1128, mine: a fifth of the Healing Base a round; a quarter until
    -- then, which with the rounding was 2 a round on a level-1 card of 11
    -- health, to every card hurt, for one turn in five: AR.REGEN)
    { "vigil", "Vigil", "grace", "stat_spi", 5, { to = "party", on = { { "regen", 3, 0.2 } } } },
    { "haven", "Haven", "grace", "stat_holy_dmg", 5, { to = "party", on = { { "shield", 2, 0.5 } } } },
    { "reprieve", "Reprieve", "grace", "revive", 5, { to = "ally", heal = 2 } },
    { "halo", "Halo", "grace", "stat_holy_dmg", 4, { to = "self", on = { { "ward", 2, 0.3 }, { "regen", 2, 0.4 } } } },
    { "oath", "Oath", "grace", "class_paladin", 5, { to = "self", guard = { 2, 0.4, 4 }, on = { { "regen", 3, 0.3 } } } },
    { "shun", "Shun", "grace", "stat_holy_dmg", 4, { spell = true, hit = 1.6, kin = { "Demon", -0.3 } } },
    -- (0.1.1151, with AR.KIND_VS: Grace had one ability that hurts, so a
    -- kind "weak to Grace" was weak to next to nothing. Three more; names,
    -- numbers and what they do are Claude's, by the others of their kind:
    -- Gleam after a spell with a status, Daystar after Sleet less what it
    -- gives back, Scour after the ones that grow with afflictions.)
    { "gleam", "Gleam", "grace", "stat_holy_dmg", 3, { spell = true, hit = 0.9, on = { { "blind", 2 } } } },
    { "daystar", "Daystar", "grace", "class_priest", 4, { to = "foes", spell = true, hit = 0.45, drain = 0.5 } },
    { "scour", "Scour", "grace", "class_paladin", 3, { spell = true, hit = 0.9, per = 0.25 } },
    -- WILD
    { "bramble", "Bramble", "wild", "stat_nature", 4, { to = "ally", on = { { "thorns", 3, 0.4 } } } },
    { "bloom", "Bloom", "wild", "prof_herb", 4, { to = "ally", heal = 0.6, on = { { "regen", 2, 0.3 } } } },
    { "rind", "Rind", "wild", "stat_nature", 4, { to = "ally", on = { { "ward", 3, 0.2 }, { "thorns", 3, 0.2 } } } },
    { "locusts", "Locusts", "wild", "stat_nature_dmg", 4, { to = "foes", on = { { "bleed", 3, 0.15 } } } },
    { "tangle", "Tangle", "wild", "prof_herb", 4, { hit = 0.6, reach = true, on = { { "weak", 3 } } } },
    { "thrive", "Thrive", "wild", "food", 5, { to = "party", on = { { "might", 2, 0.15 }, { "regen", 2, 0.15 } } } },
    { "spore", "Spore", "wild", "stat_nature_dmg", 3, { on = { { "poison", 3, 0.2 }, { "blind", 2 } } } },
    { "tremor", "Tremor", "wild", "class_shaman", 5, { to = "foes", hit = 0.6, sure = true } },
    { "shed", "Shed", "wild", "skin", 4, { to = "self", cleanse = true, heal = 0.5 } },
    { "untamed", "Untamed", "wild", "skin", 4, { to = "self", on = { { "might", 3, 0.7 } }, kin = { "Humanoid", -0.3 } } },
    -- HEX
    { "jinx", "Jinx", "hex", "dispel_curse", 3, { reach = true, on = { { "mark", 4, 0.2 } } } },
    { "mute", "Mute", "hex", "dispel_magic", 4, { reach = true, on = { { "seal", 4 } }, grow = { lv = 2, on = { { "mark", 2, 0.08 } } } } },
    { "omen", "Omen", "hex", "eye", 5, { reach = true, on = { { "mark", 2, 0.5 } } } },
    { "mirror", "Mirror", "hex", "dispel_magic", 4, { to = "ally", on = { { "thorns", 2, 0.8 } } } },
    { "glare", "Glare", "hex", "eye", 3, { spell = true, hit = 0.5, on = { { "blind", 2 } } } },
    { "enervate", "Enervate", "hex", "bound", 4, { spell = true, hit = 0.6, drain = 0.5, on = { { "weak", 2 } } } },
    { "fortune", "Fortune", "hex", "star", 5, { to = "party", on = { { "blur", 2, 0.25 } } } },
    { "malice", "Malice", "hex", "dispel_curse", 3, { spell = true, hit = 0.7, on = { { "rot", 3, 0.15 } } } },
    -- ALWAYS ON (0.1.1060; see "ABILITIES THAT ARE ALWAYS ON"): a cooldown
    -- of 0, and `always`. By who is in the party first, as asked.
    -- (fang)
    { "packbond", "Pack Bond", "fang", "group", 0, { always = { { "might", 0.08, kin = "Beast" } } } },
    { "alpha", "Alpha", "fang", "leader", 0, { always = { { "might", 0.08, to = "Beast" } } } },
    { "bloodscent", "Bloodscent", "fang", "stat_melee", 0, { always = { { "might", 0.2, prey = 0.5 } } } },
    { "topple", "Topple", "fang", "stat_str", 0, { always = { { "might", 0.15, rank = true } } } },
    -- (venom)
    { "venomtip", "Venomtip", "venom", "dispel_poison", 0, { always = { { "onhit", { "poison", 2, 0.12 } } } } },
    { "barbs", "Barbs", "venom", "wpn_thrown", 0, { always = { { "thorns", 0.15 } } } },
    { "elusive", "Elusive", "venom", "class_rogue", 0, { always = { { "blur", 0.08 } } } },
    { "firstblood", "First Blood", "venom", "wpn_dagger", 0, { always = { { "might", 0.3, turns = 2 } } } },
    { "opportunist", "Opportunist", "venom", "potion", 0, { always = { { "might", 0.2, hurt = true } } } },
    -- (iron)
    { "closeranks", "Close Ranks", "iron", "armor_mail", 0, { always = { { "ward", 0.06, kin = "Humanoid" } } } },
    { "drill", "Drill", "iron", "wpn_polearm", 0, { always = { { "agi", 1.5, kin = "Humanoid" } } } },
    { "vanguard", "Vanguard", "iron", "armor_plate", 0, { always = { { "ward", 0.12, row = "front" } } } },
    { "phalanx", "Phalanx", "iron", "stat_defense", 0, { always = { { "ward", 0.06, to = "row" } } } },
    { "grit", "Grit", "iron", "stat_sta", 0, { always = { { "ward", 0.2, under = 0.4 } } } },
    { "unshaken", "Unshaken", "iron", "stat_resist", 0, { always = { { "shrug", 0.4 } } } },
    -- (ember)
    { "kindle", "Kindle", "ember", "stat_fire", 0, { always = { { "might", 0.08, kin = "Elemental" } } } },
    { "singe", "Singe", "ember", "stat_fire_dmg", 0, { always = { { "onhit", { "burn", 2, 0.12 } } } } },
    { "smolder", "Smolder", "ember", "stat_fire", 0, { always = { { "might", 0.3, fury = true } } } },
    { "bonfire", "Bonfire", "ember", "stat_fire_dmg", 0, { always = { { "might", 0.05, to = "party" } } } },
    -- (frost)
    { "glaze", "Glaze", "frost", "stat_frost", 0, { always = { { "open", { "shield", 3, 0.8 } } } } },
    { "snowblind", "Snowblind", "frost", "stat_frost_dmg", 0, { always = { { "blur", 0.1, row = "back" } } } },
    { "stillness", "Stillness", "frost", "stat_frost", 0, { always = { { "might", 0.15, over = 0.8 } } } },
    { "permafrost", "Permafrost", "frost", "armor_plate", 0, { always = { { "ward", 0.08 } } } },
    { "clarity", "Clarity", "frost", "stat_int", 0, { always = { { "spell", 0.15 } } } },
    -- (storm)
    { "quicksilver", "Quicksilver", "storm", "stat_agi", 0, { always = { { "agi", 3 } } } },
    { "tailwind", "Tailwind", "storm", "flight", 0, { always = { { "agi", 2, to = "party" } } } },
    { "highground", "High Ground", "storm", "stat_ranged", 0, { always = { { "might", 0.12, row = "back" } } } },
    { "trueaim", "True Aim", "storm", "focus", 0, { always = { { "aim", 0.06 } } } },
    -- (grave)
    { "host", "Host", "grave", "skull", 0, { always = { { "ward", 0.06, kin = "Undead" } } } },
    { "gorge", "Gorge", "grave", "stat_shadow", 0, { always = { { "leech", 0.15 } } } },
    { "mourner", "Mourner", "grave", "stat_shadow_dmg", 0, { always = { { "might", 0.12, fallen = true } } } },
    { "holdout", "Holdout", "grave", "bound", 0, { always = { { "ward", 0.3, last = true } } } },
    -- (grace)
    { "demonbane", "Demonbane", "grace", "stat_holy_dmg", 0, { always = { { "might", 0.25, vs = { "Demon", "Undead" } }, { "might", -0.08, kin = "Demon" } } } },
    { "wellspring", "Wellspring", "grace", "stat_heal", 0, { sta = true, always = { { "regen", 0.03 } } } },
    { "mercy", "Mercy", "grace", "role_healer", 0, { always = { { "heal", 0.2 } } } },
    { "shelter", "Shelter", "grace", "class_paladin", 0, { always = { { "ward", 0.05, to = "party" } } } },
    { "shepherd", "Shepherd", "grace", "class_priest", 0, { always = { { "regen", 0.02, to = "others" } } } },
    -- (wild)
    { "herd", "Herd", "wild", "prof_hide", 0, { always = { { "ward", 0.06, kin = "Beast" } } } },
    { "feral", "Feral", "wild", "skin", 0, { always = { { "might", 0.2, nokin = "Humanoid" } } } },
    { "swarm", "Swarm", "wild", "stat_nature_dmg", 0, { always = { { "might", 0.1, kin = "Critter" } } } },
    { "thickhide", "Thick Hide", "wild", "armor_leather", 0, { always = { { "hp", 0.12 } } } },
    { "cornered", "Cornered", "wild", "stat_nature", 0, { always = { { "agi", 6, under = 0.5 } } } },
    -- (hex)
    { "coven", "Coven", "hex", "dispel_curse", 0, { always = { { "might", 0.09, kin = "Demon" } } } },
    { "circle", "Binding Circle", "hex", "star", 0, { always = { { "ward", 0.08, to = "Demon" } } } },
    { "evileye", "Evil Eye", "hex", "eye", 0, { always = { { "onhit", { "mark", 2, 0.08 } } } } },
    { "darkbargain", "Dark Bargain", "hex", "bound", 0, { always = { { "might", 0.25 }, { "ward", -0.15 } } } },
    -- FED BY STAMINA (0.1.1067). Asked "do we have any abilities that scale
    -- with Stamina?" and told none, the player: "yes, add as many as you can
    -- think of that doesn't start to bloat. i don't imagine we'll get as
    -- many as the other types, but that's ok." `sta = true`: what it deals,
    -- heals or shields is a share of the HEALTH ITS OWN CARD HAS AT THE
    -- MOST, which is what Stamina gives; nothing of the fight's pace, of a
    -- weapon or of another stat is in it, so its line is the number itself
    -- ("Damage 50% of own Health"). Seven, last in the list so that no
    -- older one moves: which, their names and every share are Claude's.
    { "barge", "Barge", "iron", "armor_mail", 3, { sta = true, hit = 0.5 } },
    { "hunker", "Hunker", "iron", "stat_defense", 4, { sta = true, to = "self", on = { { "shield", 3, 0.3 } } } },
    { "palisade", "Palisade", "iron", "armor_plate", 5, { sta = true, to = "party", on = { { "shield", 2, 0.15 } } } },
    { "overrun", "Overrun", "wild", "prof_hide", 5, { sta = true, to = "foes", hit = 0.25 } },
    { "lickwounds", "Lick Wounds", "fang", "skin", 4, { sta = true, to = "self", heal = 0.3 } },
    { "heft", "Heft", "iron", "stat_sta", 0, { sta = true, always = { { "heft", 0.04 } } } },
    { "carapace", "Carapace", "wild", "armor_leather", 0, { sta = true, always = { { "open", { "shield", 3, 0.2 } } } } },
}
-- An ability's words, made from what it does: the short ones (a rule's
-- line) and the long ones (its tooltip).
local COUNT = { "One", "Two", "Three", "Four", "Five", "Six" }
local function pct(v) return floor(v * 100 + 0.5) .. "%" end
local function span(n, foe)
    local w = foe and "round" or "turn"
    return n .. " " .. w .. (n == 1 and "" or "s")
end
-- WHAT AN ABILITY SAYS (0.1.1006). The player, of the tooltips of
-- 0.1.1003 (whole sentences: "A blow that, if it lands, ..."): "simplify
-- text on all tooltips, don't add flavor text, keep it simple". So an
-- ability's words are LINES, one for each thing it does, a few words
-- each (`ab.lines`), and who it is for, what stat feeds it and how often
-- it can be done are facts apart (AR.AbilTo, AR.AbilStat, `ab.cd`), shown
-- as marks on its small card and as one line of its tooltip.
-- (a status, as a line: its name, what it does, how long)
-- EVERY SHARE THAT GROWS WITH AN ABILITY'S LEVEL SAYS SO (0.1.1116;
-- `AR.LV_SAYS = nil`: as before). Until now a hit, a hurt by the round, a
-- heal, a shield and a regen said their share at the ability's level, and
-- everything else the first level's at every level, though the fight has
-- always grown it: a Mark, a Might, a Thorns (`scales`), a Ward and a Blur
-- (to their `cap`), what a drain heals, what is dealt at once of what
-- lingers, how much softer a guard takes attacks. Seen on the report of
-- 0.1.1115, where a grown Howl had nothing to show; offered, the player:
-- "Write them in". The numbers are the fight's own (`worth`, `perform`).
--   A SMALL SHARE KEEPS ONE DECIMAL (AR.Pct: under 10% and not whole,
-- "Takes 6.6% less"), or a level of it would read as nothing: 6% is 7, 7,
-- 8, 8 in whole numbers. CLAUDE'S.
AR.LV_SAYS = true
function AR.Pct(v)
    local x = v * 100
    if x < 10 and abs(x - floor(x + 0.5)) > 0.049 then return string.format("%.1f%%", x) end
    return floor(x + 0.5) .. "%"
end
-- NUMBERS, NOT SHARES OF A BASE (0.1.1150; `AR.TIP_NUM = nil`: shares, as
-- since 0.1.1044 and 0.1.1046). The player, with Blaze's tooltip ("Spell
-- damage 45% Base / Burn 12% Base a round, 2 rounds"): "can we do the math
-- on these tooltips, instead of saying % of base? i can't recall if i had
-- it set this way with percents for a reason, or if i'm contradicting my
-- earlier read on this, but it would be way more useful to see the numbers
-- rise when i added a point of INT." (The record: a healing was its amount
-- in 0.1.1031 by the player's word, and a share "of Base" again in
-- 0.1.1044, so that it tied to the stat's "Healing Base N"; damage was
-- never a number: "what a hit does depends on who is hit".) So where the
-- card is known a line says what the fight would do, before whom it meets
-- (no suit, no ward, no row): a hit as the dice leave it, "3-7" (`low`:
-- the least of a hit, the 0.55 of AR.Battle's `blow`; its most is never
-- the whole number itself, the dice stopping short of 1), a hurt by the
-- round, a healing, a shield and a regen as the fight rounds them. With no
-- card known (the inventory with no page open) the share is said still.
-- The report of a level risen says shares still (AR.UpAbil). Claude's: the
-- range and not one number, and all of the above but the asking.
AR.TIP_NUM = { low = 0.55 }
function AR.NumRange(x)
    local T = AR.TIP_NUM or {}
    local hi = max(1, floor(x - 1e-9))
    local lo = min(hi, max(1, floor(x * (T.low or 0.55))))
    return lo == hi and tostring(hi) or (lo .. "-" .. hi)
end
function AR.NumWhole(x) return tostring(max(1, floor(x + 0.5))) end
function AR.NumFrac(x)
    local t = floor(x * 10 + 0.5)
    return t % 10 == 0 and tostring(t / 10) or (floor(t / 10) .. "." .. (t % 10))
end
-- (what the lines of the ability `d` are made from on the fighter `f`:
-- `hit` what a whole hit is a share of, `dot` a hurt by the round, `heal`
-- a healing; `up` and `pw` the ability's level as AR.AbilLines has them)
function AR.TipNums(f, ab, d, up, pw)
    if not AR.TIP_NUM or type(f) ~= "table" or type(ab) ~= "table" or not plain(f.atk) then return nil end
    local spell = (ab.spell or d == "bolt") and true or false
    local sp = plain(f.spell) and f.spell or f.atk
    local N = { hit = spell and sp * 1.6 or f.atk, dot = spell and sp or f.atk, heal = plain(f.heal) and f.heal or nil, up = up, pw = pw }
    if d == "strike" and AR.AttackBase then N.hit = (AR.AttackBase(f)) or N.hit end
    if ab.sta then
        N.heal = plain(f.hp) and f.hp or nil
        N.hit = N.heal and N.heal * (spell and 1.6 or 1) or nil
    end
    return N
end
function AR.FxSays(o, spell, foe, bare, up, pw, of, N)
    local k, n, v = o[1], o[2], o[3]
    of = of or " Base"
    local fx = AR.FX[k]
    -- (its share as the fight has it at the ability's level: `worth`)
    local g = AR.LV_SAYS and pw or 1
    local x = fx.cap and min(fx.cap, (v or 0) * g) or ((fx.scales and v) and v * g or v)
    local P = AR.LV_SAYS and AR.Pct or pct
    -- (0.1.1087: a boon lasts ROUNDS, whoever holds it: AR.BY_ROUND)
    local r = span(n, foe or not fx.bad)
    -- (a hurt by the round: its share of the Attack or Spell Base, as a
    -- hit's is: see AR.ArtText)
    if fx.dot and N and N.dot then return fx.word .. " " .. max(1, floor(N.dot * v * (N.pw or pw or 1))) .. " a " .. (foe and "round" or "turn") .. ", " .. r end
    if fx.dot then return fx.word .. " " .. pct(v * (pw or 1)) .. " Base a " .. (foe and "round" or "turn") .. ", " .. r end
    if N and N.heal and k == "shield" then return "Shield " .. AR.NumWhole(N.heal * v * (N.up or up or 1)) .. ", " .. r end
    if N and N.heal and k == "regen" then
        local x = N.heal * v * (N.up or up or 1)
        return "Regen " .. ((AR.REGEN and AR.REGEN.frac) and AR.NumFrac(x) or AR.NumWhole(x)) .. " a round, " .. r
    end
    -- (what comes of a card's healing: its share of the card's Healing
    -- Base, `up` times as much for the ability's level)
    if k == "shield" then return "Shield " .. pct(v * (up or 1)) .. of .. ", " .. r end
    if k == "regen" then return "Regen " .. pct(v * (up or 1)) .. of .. " a round, " .. r end
    local does = k == "weak" and "hits 30% softer" or k == "blind" and "misses more" or k == "mark" and ("takes " .. P(x) .. " more")
        or k == "seal" and "no spells or tricks" or k == "ward" and ("takes " .. P(x) .. " less") or k == "might" and ("hits " .. P(x) .. " harder")
        or k == "blur" and ("missed " .. P(x) .. " more") or k == "thorns" and ("returns " .. P(x) .. " of attacks") or ""
    return (bare and "" or (fx.word .. ": ")) .. does .. ", " .. r
end
-- ABILITIES THAT ARE ALWAYS ON (0.1.1060). The player, of the six that go
-- by who is in the party (0.1.1058, built as abilities a card USES): "i
-- think i meant "always on" for the buff abilities. let's build to support
-- "always on" and feel free to get creative and really expand our ability
-- roster to accommodate this new dimension of abilities", and "build out
-- support for Passive ability cards". So an ability may be one that is
-- never used: it has no cooldown and no rule, takes a slot like any other,
-- and works for as long as its card stands. In the data it is a row of
-- AR.ARTS with a cooldown of 0 and `always = { effect, ... }`; an effect is
-- { what, how much, ...when and for whom }:
--   what: "might" (hits harder), "spell" (spells harder), "ward" (takes
--   less), "blur" (missed more), "aim" (misses less), "thorns", "agi"
--   (Agility: the round's order, further turns and being missed), "hp"
--   (health: built into the card's own, AR.AlwaysBuild, so that its bar
--   and its page know it), "leech" (heals itself a share of its damage),
--   "regen" (a share of its health each turn of its own), "heal" (heals
--   more), "shrug" (what an enemy's attack would leave fails so often),
--   "onhit" { status, turns, worth } (its plain Attacks leave it), "open"
--   { status, turns, worth } (it has it from its first turn), "heft" (its
--   attacks add a share of its own health: 0.1.1067);
--   when: kin = kind (FOR EACH other of that kind in the party), nokin =
--   kind (with none), row = "front" | "back" (its own seat), under / over
--   = a share of its health, fury (by the health it has lost), turns = n
--   (its first n turns), last (nobody else of its side stands), fallen
--   (for each of its side that fell), and of the one it strikes or is
--   struck by: vs = { kinds }, rank (an elite, a rare, a boss), prey = a
--   share of health it is under, hurt (it carries an affliction);
--   for whom (`to`): itself (none), "party", "others" (the party but
--   itself), "row" (those in its row), or a kind ("Beast": every Beast of
--   the party, itself too if it is one). What is for others ends when the
--   card that has it falls.
-- A share GROWS WITH THE ABILITY'S LEVEL as any ability's does
-- (AR.AbilPower); what makes a card worse does not grow. CLAUDE'S, all of
-- it but the request: the list, every number, that the six of 0.1.1058
-- stay as they are beside the new ones, that an always-on ability counts
-- as used once for every AR.ALWAYS_PACE turns its card took (so it levels
-- about as fast as one that is used), and that an Attack in a further
-- turn leaves what "onhit" leaves (it is a plain Attack).
AR.ALWAYS_PACE = 3
AR.KIND_MANY = { Undead = "Undead", Dragonkin = "Dragonkin" }
function AR.KindMany(kind) return AR.KIND_MANY[kind] or (kind .. "s") end
AR.OWN = " of own Health"
function AR.AlwaysSays(e, pw, up, of, N)
    local k, v = e[1], e[2]
    pw = (type(v) == "number" and v < 0) and 1 or (pw or 1)
    local many = e.to ~= nil
    local P = AR.LV_SAYS and AR.Pct or pct
    local s
    local function num(x)
        x = floor(abs(x) * 10 + 0.5) / 10
        return x == floor(x) and string.format("%d", x) or string.format("%.1f", x)
    end
    if k == "might" then
        s = (many and "hit " or "Hits ") .. (e.fury and "up to " or "") .. P(abs(v) * pw) .. (v < 0 and " softer" or " harder")
    elseif k == "spell" then s = (many and "spells hit " or "Spells hit ") .. P(v * pw) .. " harder"
    elseif k == "ward" then s = (many and "take " or "Takes ") .. P(abs(v) * pw) .. (v < 0 and " more" or " less")
    elseif k == "blur" then s = (many and "missed " or "Missed ") .. P(v * pw) .. " more"
    elseif k == "aim" then s = (many and "miss " or "Misses ") .. P(v * pw) .. " less"
    elseif k == "thorns" then s = (many and "return " or "Returns ") .. P(v * pw) .. " of attacks"
    elseif k == "agi" then s = "Agility " .. (v < 0 and "-" or "+") .. num(v * pw)
    elseif k == "hp" then s = "Health +" .. P(v * pw)
    elseif k == "leech" then s = (many and "heal " or "Heals itself ") .. P(v * pw) .. " of " .. (many and "their" or "its") .. " damage"
    elseif k == "regen" then s = (many and "heal " or "Heals ") .. P(v * pw) .. " health a turn"
    elseif k == "heal" then s = (many and "heal " or "Heals ") .. P(v * pw) .. " more"
    elseif k == "shrug" then s = "Resists stun, poison, weak and blind: " .. P(min(1, v * pw))
    elseif k == "onhit" then s = "Attacks leave " .. AR.FxSays(v, false, true, nil, nil, pw, nil, N)
    elseif k == "heft" then s = "Attacks add " .. P(v * pw) .. AR.OWN
    elseif k == "open" then s = "First turn: " .. AR.FxSays(v, false, false, nil, up, AR.LV_SAYS and pw or nil, of, N) end
    if not s then return "" end
    if e.fury then s = s .. " as its health drops" end
    if e.kin then s = s .. " for each other " .. e.kin .. " in the party" end
    if e.nokin then s = s .. " with no other " .. e.nokin .. " in the party" end
    if e.row then s = s .. " in the " .. e.row .. " row" end
    if e.under then s = s .. " under " .. pct(e.under) .. " health" end
    if e.over then s = s .. " over " .. pct(e.over) .. " health" end
    if e.turns then s = s .. " in its first " .. span(e.turns) end
    if e.last then s = s .. " when the last standing" end
    if e.fallen then s = s .. " for each fallen ally" end
    if e.vs then
        local list = {}
        for i, kind in ipairs(e.vs) do list[i] = AR.KindMany(kind) end
        s = s .. " against " .. table.concat(list, " and ")
    end
    if e.rank then s = s .. " against elites, rares and bosses" end
    if e.prey then s = s .. " against enemies under " .. pct(e.prey) .. " health" end
    if e.hurt then s = s .. " against the afflicted" end
    if e.to == "party" then s = "Party: " .. s
    elseif e.to == "others" then s = "Allies: " .. s
    elseif e.to == "row" then s = "Its row: " .. s
    elseif e.to then s = AR.KindMany(e.to) .. " in the party: " .. s end
    return s
end
-- What the fight keeps of each for it (`st[i]`): its side's first and last
-- number, its kind, its row, whether it is of rank, the turns it has
-- taken, and `pas`, its always-on effects at their level; `any` on all of
-- a side where one of it has some. Returns whether anyone has.
function AR.PassSet(all, n, st)
    local side = {}
    for i, f in ipairs(all) do
        local s = st[i]
        s.lo, s.hi = i <= n and 1 or n + 1, i <= n and n or #all
        s.kind, s.back, s.turns = AR.KinOf(f), f.row == "back", 0
        s.ranked = (f.boss or AR.RANK[f.rank or ""] ~= nil) and true or false
        if type(f.keys) == "table" then
            for _, d in ipairs(AR.ALWAYS) do
                if f.keys[d] then
                    local pw = AR.AbilPower(type(f.alv) == "table" and f.alv[d] or 1)
                    s.pas = s.pas or {}
                    for _, e in ipairs(AR.ABIL[d].always) do s.pas[#s.pas + 1] = { e = e, pw = pw, d = d } end
                    side[s.lo] = true
                end
            end
        end
    end
    for i = 1, #all do st[i].any = side[st[i].lo] or nil end
    return next(side) ~= nil
end
-- How much of an effect holds now: 0 where its "when" is not met, else
-- what it is to be multiplied by. `b`: what the fight keeps of the card
-- that has it (number `j`); `o`: the one it strikes or is struck by.
function AR.PassWhen(e, b, st, j, o)
    local w = 1
    if e.kin then w = w * ((b.kin and b.kin[e.kin]) or 0) end
    if e.nokin and ((b.kin and b.kin[e.nokin]) or 0) > 0 then return 0 end
    if e.row and (e.row == "back") ~= b.back then return 0 end
    if e.under and not (b.hp / b.max < e.under) then return 0 end
    if e.over and not (b.hp / b.max >= e.over) then return 0 end
    if e.turns and b.turns > e.turns then return 0 end
    if e.fury then w = w * max(0, 1 - b.hp / b.max) end
    if e.last or e.fallen then
        local up, down = 0, 0
        for i = b.lo, b.hi do
            if i ~= j then
                if st[i].dead then down = down + 1 elseif not st[i].gone then up = up + 1 end
            end
        end
        if e.last and up > 0 then return 0 end
        if e.fallen then w = w * down end
    end
    if e.vs or e.rank or e.prey or e.hurt then
        local t = o and st[o]
        if not t then return 0 end
        if e.vs then
            local is = false
            for _, kind in ipairs(e.vs) do
                if t.kind == kind then is = true end
            end
            if not is then return 0 end
        end
        if e.rank and not t.ranked then return 0 end
        if e.prey and not (t.hp / t.max < e.prey) then return 0 end
        if e.hurt then
            local bad = t.tick > 0 or t.weak > 0 or t.hexed > 0
            for k in pairs(t.fx) do
                if AR.FX[k] and AR.FX[k].bad then bad = true end
            end
            if not bad then return 0 end
        end
    end
    return w
end
-- What `i` has of `k` just now, from its own always-on abilities and from
-- those of its side that are for it.
function AR.PassOf(st, i, k, o)
    local s = st[i]
    if not s.any then return 0 end
    local sum = 0
    for j = s.lo, s.hi do
        local b = st[j]
        if b.pas and not b.dead and not b.gone then
            for _, p in ipairs(b.pas) do
                local e = p.e
                if e[1] == k then
                    local to = e.to
                    local mine
                    if to == nil then mine = j == i
                    elseif to == "party" then mine = true
                    elseif to == "others" then mine = j ~= i
                    elseif to == "row" then mine = b.back == s.back
                    else mine = s.kind == to end
                    if mine then
                        local w = AR.PassWhen(e, b, st, j, o)
                        if w ~= 0 then sum = sum + e[2] * w * (e[2] > 0 and p.pw or 1) end
                    end
                end
            end
        end
    end
    return sum
end
-- (AR.PassOf by giver, 0.1.1112: what each of `i`'s side gives it of `k`
-- just now, times `x`, added to `into[giver]`; only what adds. Returns
-- what was added. For the report's shares, AR.CREDIT.)
function AR.PassBy(st, i, k, o, into, x)
    local s = st[i]
    if not s.any then return 0 end
    local sum = 0
    for j = s.lo, s.hi do
        local b = st[j]
        if b.pas and not b.dead and not b.gone then
            for _, p in ipairs(b.pas) do
                local e = p.e
                if e[1] == k then
                    local to = e.to
                    local mine
                    if to == nil then mine = j == i
                    elseif to == "party" then mine = true
                    elseif to == "others" then mine = j ~= i
                    elseif to == "row" then mine = b.back == s.back
                    else mine = s.kind == to end
                    if mine then
                        local w = AR.PassWhen(e, b, st, j, o)
                        local v = e[2] * w * (e[2] > 0 and p.pw or 1) * (x or 1)
                        if v > 0 then into[j], sum = (into[j] or 0) + v, sum + v end
                    end
                end
            end
        end
    end
    return sum
end
-- WHAT EACH CARD DID FOR THE FIGHT (0.1.1112; `AR.CREDIT = nil`: the star
-- goes by damage and healing as before). The player, told the star went to
-- the most damage dealt and healing done: "count damage taken, damage
-- mitigated, healing done, enemy likely output prevented (stuns, dmg
-- reduction, etc). i would like to consider anything as contribution,
-- weighted of course to what most determines the outcome of a battle", and
-- then: "what about dodges? putting points into agility to dodge should
-- probably count, as there's no health loss, no healing needed, etc".
--   ONE MEASURE, health: a point taken off the enemy is worth one part in
-- the enemy side's whole health, a point given back to the party or kept
-- off it one part in the party's whole health (a fight is a race to empty
-- the other side, so each point is its share of that side). Claude's.
--   WHOSE IT IS is worked out where the hit is (it knows everything on
-- it) and said on the fight's events, `cr`; nothing of it is thrown for,
-- so a fight goes exactly as it did, and an unseen fight says nothing.
--   `taken`: what a point of damage a card TOOK counts for, beside a point
-- kept off (the party lost that health whoever took it; what standing in
-- front adds is that it did not land on a weaker card, which cannot be
-- measured: half is Claude's judgment, and the one made-up number here).
--   `dice`: the middle of a hit's throw, for an attack that missed.
AR.CREDIT = { taken = 0.5, dice = 0.775, weak = 0.3 }
-- (the hurts left on `s`, by the round, that a cleansing takes off: no more
-- than the health it has)
function AR.DotsLeft(s)
    local left = (s.tick or 0) * (s.tickDmg or 0)
    for _, k in ipairs(AR.DOTS) do
        local x = s.fx[k]
        if x then left = left + (x.n or 0) * (x.v or 0) end
    end
    return min(left, max(0, s.hp))
end
-- A HIT's shares, for its event: { [who] = health }. `who`: a fighter (an
-- always-on ability's giver), or the name of what did it (the report
-- knows who put it on). The party's hit on an enemy (`a` <= `n` < `t`):
-- what of `dmg` Might and Mark added. An enemy's on the party: what Ward,
-- Weak and a Guard (`gc`, its cut) took off it, of what the card had to
-- lose (`hb`: its health and shield before; `full`: the hit before the
-- shield).
function AR.HitCredit(st, n, a, t, spell, dmg, full, hb, gc)
    local C = AR.CREDIT
    if not C or (a <= n) == (t <= n) then return nil end
    local me, him = st[a], st[t]
    local w, sum, cr = {}, 0, nil
    if a <= n then
        local mt = me.fx.might and me.fx.might.v or 0
        if mt > 0 then w.might, sum = mt, mt end
        sum = sum + AR.PassBy(st, a, "might", t, w, 1) + (spell and AR.PassBy(st, a, "spell", t, w, 1) or 0)
        local up = 1 + sum
        local mk = him.fx.mark and him.fx.mark.v or 0
        if mk > 0 then w.mark, sum, up = mk, sum + mk, up * (1 + mk) end
        if sum <= 0 or dmg <= 0 then return nil end
        local extra = dmg * (1 - 1 / up)
        for k, v in pairs(w) do
            if k ~= a then
                cr = cr or {}
                cr[k] = extra * v / sum
            end
        end
        return cr
    end
    local wd = him.fx.ward and him.fx.ward.v or 0
    if wd > 0 then w.ward, sum = wd, wd end
    sum = sum + AR.PassBy(st, t, "ward", a, w, 1)
    -- (as the hit has it: nine tenths at most)
    local cut = min(0.9, sum)
    if sum > 0 then
        for k, v in pairs(w) do w[k] = v * cut / sum end
    end
    sum = cut
    local keep = 1 - cut
    if me.weak > 0 then w.weak, sum, keep = C.weak, sum + C.weak, keep * (1 - C.weak) end
    if gc and gc > 0 then w.guard, sum, keep = gc, sum + gc, keep * (1 - gc) end
    if sum <= 0 or keep <= 0 then return nil end
    local saved = min(full / keep, hb) - min(full, hb)
    if saved <= 0 then return nil end
    for k, v in pairs(w) do
        cr = cr or {}
        cr[k] = saved * v / sum
    end
    return cr
end
-- AN ENEMY'S ATTACK THAT MISSED a card of the party: what it `would` have
-- done, shared by what made it miss: the card's own dodging (`f` the card,
-- `dodge` its weapon's), a Blind on the enemy, a Blur on the card, and
-- what always-on abilities give. The part every attack misses by (AR.MISS)
-- is nobody's.
function AR.MissCredit(st, n, a, t, f, would, dodge)
    if not AR.CREDIT or a <= n or t > n then return nil end
    local me, him = st[a], st[t]
    local base = AR.MissAt(f, false)
    local luck = min(base, AR.MISS)
    local w, sum = {}, luck
    local own = base - luck + (dodge or 0)
    if own > 0 then w[t], sum = own, sum + own end
    local bl = me.hexed > 0 and AR.MissAt(f, true) - base or 0
    if bl > 0 then w.blind, sum = bl, sum + bl end
    local br = him.fx.blur and him.fx.blur.v or 0
    if br > 0 then w.blur, sum = br, sum + br end
    sum = sum + AR.PassBy(st, t, "blur", a, w, 1) + AR.PassBy(st, t, "agi", a, w, AR.DODGE_PT)
    would = min(would, max(0, him.hp) + (him.fx.shield and him.fx.shield.v or 0))
    if sum <= 0 or would <= 0 then return nil end
    local cr
    for k, v in pairs(w) do
        cr = cr or {}
        cr[k] = would * v / sum
    end
    return cr
end
-- (whether what an enemy's attack would leave on `t` fails: a throw, and
-- only where `t` has something that makes it fail)
function AR.Shrugs(st, t, rng)
    local v = AR.PassOf(st, t, "shrug")
    return v > 0 and rng() < v
end
-- (health an always-on ability gives is the card's own from the start)
function AR.AlwaysBuild(f)
    local up = 0
    for _, d in ipairs(AR.ALWAYS or {}) do
        if f.keys[d] then
            for _, e in ipairs(AR.ABIL[d].always) do
                if e[1] == "hp" then up = up + e[2] * AR.AbilPower(type(f.alv) == "table" and f.alv[d] or 1) end
            end
        end
    end
    if up ~= 0 then f.hp = max(1, floor(f.hp * (1 + up) + 0.5)) end
end
-- What a card can DO beyond an Attack: what it has, less what is always on.
function AR.Acts(f)
    local out = {}
    for _, d in ipairs(AR.Abilities(f)) do
        if not AR.ABIL[d].always then out[#out + 1] = d end
    end
    return out
end
-- DAMAGE IS A SHARE OF THE BASE TOO (0.1.1046). Asked "Should damage lines
-- say "Base" too, like "Damage 160% Base"?", the player: "Add Base to
-- damage". So "Damage 100% Base", "Spell damage 100% Base", "3 hits, 40%
-- Base each", and a hurt by the round the same ("Poison 25% Base a
-- round": Claude's, it is a share of the same number). AND THE SHARE IS
-- THE ONE THE FIGHT USES AT THE ABILITY'S LEVEL (`pw`, AR.AbilPower: the
-- fight has always multiplied a hit and a hurt by the round by it, and
-- the line said the first level's share at every level): Claude's, after
-- what a heal's line does; and a HIT's share has the weapon's bonus in
-- it as a heal's has (`hw`, AR.HitUp: the fight multiplies every hit by
-- the weapon's share for attacks or for spells; a hurt by the round it
-- does not). What else a level strengthens (a ward's share, a guard's)
-- is still said as at the first.
function AR.ArtText(ab, up, pw, hw, N)
    if ab.always then
        local lines = {}
        for i, e in ipairs(ab.always) do lines[i] = AR.AlwaysSays(e, pw, up, ab.sta and AR.OWN or nil, N) end
        return "always on", lines
    end
    local of = ab.sta and AR.OWN or " Base"
    local to = ab.to or "foe"
    local foe = to == "foe" or to == "foes"
    local out, tags = {}, {}
    -- (what else the level grows in the fight: AR.LV_SAYS)
    local g = AR.LV_SAYS and pw or 1
    if foe then
        local each = to == "foes"
        if ab.hit then
            local n = ab.hits or 1
            -- ("Damage", not "Blow", and its share always said, since
            -- 0.1.1017: the player, "i'm questioning the "Blow" term")
            local s = n > 1 and (n .. (ab.spell and " spells" or " hits")) or (ab.spell and "Spell damage" or "Damage")
            s = s .. (n > 1 and ", " or " ") .. ((N and N.hit) and AR.NumRange(N.hit * ab.hit * (hw or pw or 1)) or (pct(ab.hit * (hw or pw or 1)) .. of)) .. (n > 1 and " each" or "")
            out[#out + 1] = s
            if ab.sure and not ab.spell then out[#out + 1] = "Can't miss" end
            tags[1] = (n > 1 and (n .. (ab.spell and " spells" or " attacks")) or (ab.spell and "a spell" or (ab.hit >= 1.5 and "a hard attack" or "an attack"))) .. (each and ", all" or "")
        end
        if ((ab.reach and not ab.spell) or (ab.spell and not ab.hit)) and not each then out[#out + 1] = "Reaches the back row" end
        if ab.burst then
            out[#out + 1] = "Ends " .. (ab.burst == "any" and "poison, burn, bleed and rot" or AR.FX[ab.burst].word:lower()) .. ": deals the rest at once" .. ((ab.burstX or 1) * g ~= 1 and (", " .. pct((ab.burstX or 1) * g)) or "")
            tags[#tags + 1] = "ends " .. (ab.burst == "any" and "what lingers" or AR.FX[ab.burst].word:lower())
        end
        if ab.low then out[#out + 1] = "+" .. pct(ab.low[2] - 1) .. " under " .. pct(ab.low[1]) .. " health" end
        if ab.high then out[#out + 1] = "+" .. pct(ab.high[2] - 1) .. " over " .. pct(ab.high[1]) .. " health" end
        if ab.per then out[#out + 1] = "+" .. pct(ab.per) .. " per affliction" end
        if ab.fury then out[#out + 1] = "Up to +" .. pct(ab.fury) .. " as its health drops" end
        if ab.drain then
            out[#out + 1] = "Heals itself " .. pct(ab.drain * g) .. " of the damage"
            tags[#tags + 1] = "drains"
        end
        if ab.stun then
            out[#out + 1] = "Stun: " .. span(ab.stun, true)
            table.insert(tags, ab.hit and 2 or 1, "stuns")
        end
        for _, o in ipairs(ab.on or {}) do
            out[#out + 1] = AR.FxSays(o, ab.spell, true, nil, nil, pw, nil, N)
            if #tags < 2 then tags[#tags + 1] = AR.FX[o[1]].word:lower() end
        end
    else
        if ab.heal then out[#out + 1] = "Heals " .. ((N and N.heal) and AR.NumWhole(N.heal * ab.heal * (up or 1)) or (pct(ab.heal * (up or 1)) .. of)) end
        if ab.cleanse then out[#out + 1] = "Cleanse" end
        if ab.cool then out[#out + 1] = "Other cooldowns " .. span(ab.cool) .. " shorter" end
        for _, o in ipairs(ab.on or {}) do out[#out + 1] = AR.FxSays(o, ab.spell, false, nil, up, AR.LV_SAYS and pw or nil, of, N) end
        if ab.guard then
            out[#out + 1] = "Takes the enemy's attacks for " .. (ab.guard[1] == 1 and "a round" or span(ab.guard[1], true)) .. ", " .. pct(min(0.9, ab.guard[2] * g)) .. " softer"
            out[#out + 1] = "Front row only"
        end
        local head = to == "self" and "self" or (to == "party" and "party" or "ally")
        if ab.guard then tags[#tags + 1] = "takes the attacks" end
        if ab.heal then tags[#tags + 1] = head .. ": heal" end
        if ab.cleanse and #tags < 2 then tags[#tags + 1] = head .. ": cleanse" end
        if ab.cool and #tags < 2 then tags[#tags + 1] = head .. ": cooldowns" end
        for _, o in ipairs(ab.on or {}) do
            if #tags < 2 then tags[#tags + 1] = (#tags == 0 and (head .. ": ") or "") .. AR.FX[o[1]].word:lower() end
        end
    end
    if ab.kin then out[#out + 1] = pct(abs(ab.kin[2])) .. (ab.kin[2] > 0 and " more" or " less") .. " for each other " .. ab.kin[1] .. " in the party" end
    if ab.cost then out[#out + 1] = "Costs " .. pct(ab.cost) .. " health" end
    for _, o in ipairs(ab.me or {}) do out[#out + 1] = "Self: " .. AR.FxSays(o, ab.spell, false, not (AR.FX[o[1]].dot or o[1] == "shield" or o[1] == "regen"), amt, nil, nil, N) end
    return table.concat(tags, ", "), out
end
-- Who an ability is for, as words, and the key of it.
-- WHO IT IS CAST ON IS ALWAYS SAID (0.1.1015). The player: "let's add a bit
-- to the ability cards so i know what they're doing and who it's cast on.
-- i can't tell if some of these are cast on me, or cast on the enemies.
-- also let's convert the Strength and other stats to their icons for the
-- ability cards. we need to use icons where we can." Until now one enemy,
-- the plain case, was said by NOTHING: no mark on the small card, no word
-- in the tooltip, and the marks there were had one dim colour. Now every
-- ability has its mark and its word, in the colour of the SIDE it is cast
-- on (AR.SIDE: red the enemy's, green your own), with a mark beside it for
-- what it does (AR.AbilDoes); and the tooltip's line says the stat and the
-- turns as their emblems (AR.Ico). Which emblems, the colours and the
-- places: Claude's.
AR.SIDE = { foe = { 0.92, 0.38, 0.35 }, own = { 0.45, 0.85, 0.50 } }
function AR.AbilTo(ab)
    if type(ab) == "table" and ab.always then
        local to = ab.always[1].to
        if to == nil then return "Self", "self" end
        return (to == "party" and "Party") or (to == "others" and "Allies") or (to == "row" and "Its row") or AR.KindMany(to), "party"
    end
    local to = type(ab) == "table" and ab.to or "foe"
    if to == "foes" then return (ab.spell or ab.reach) and "All enemies" or "Front row", "foes" end
    if to == "ally" then return ab.pick == "strong" and "Strongest ally" or "Ally", "ally" end
    if to == "party" then return "Party", "party" end
    if to == "self" then return "Self", "self" end
    return "Enemy", "foe"
end
-- The side it is cast on: "foe" or "own".
function AR.AbilSide(ab)
    local _, key = AR.AbilTo(ab)
    return (key == "foe" or key == "foes") and "foe" or "own"
end
-- What it does, as an emblem and a key: the first of these that it does.
-- A guard; a healing; a spell; a blow; a cleansing; a stun; what it
-- leaves (an affliction, a ward or shield, a mending, a boon); cooldowns.
function AR.AbilDoes(d)
    local ab = AR.ABIL[d or ""]
    if not ab or d == "withdraw" then return nil end
    if ab.always then
        local e = ab.always[1]
        local k = e[1]
        if k == "onhit" then return "micro_dispel_curse", "curse" end
        if k == "open" then k = e[2][1] end
        if k == "ward" or k == "thorns" or k == "shrug" or k == "blur" or k == "shield" then return "micro_stat_defense", "ward" end
        if k == "hp" or k == "regen" or k == "leech" or k == "heal" then return "micro_stat_heal", "heal" end
        return "micro_buff", "boon"
    end
    if d == "guard" or ab.guard then return "micro_stat_guard", "guard" end
    if d == "mend" or ab.heal then return "micro_stat_heal", "heal" end
    if d == "bolt" or (ab.art and ab.hit and ab.spell) then return "micro_stat_spell", "spell" end
    if not ab.art or ab.hit or ab.burst then return "micro_stat_melee", "blow" end
    if ab.cleanse then return "micro_dispel_magic", "cleanse" end
    if ab.stun then return "micro_wpn_mace", "stun" end
    local o = (type(ab.on) == "table" and ab.on[1]) or (type(ab.me) == "table" and ab.me[1]) or nil
    if o and AR.FX[o[1]] then
        if AR.FX[o[1]].bad then return "micro_dispel_curse", "curse" end
        if o[1] == "shield" or o[1] == "ward" then return "micro_stat_defense", "ward" end
        if o[1] == "regen" then return "micro_stat_heal", "heal" end
        return "micro_buff", "boon"
    end
    if ab.cool then return "micro_hearth", "cool" end
    return nil
end
-- The stat that makes it worth more: Strength a blow and what a blow
-- leaves, Intellect a spell, Spirit a healing and a shield, Stamina what
-- is a share of its own health (`sta`: 0.1.1067). None for what
-- is worth the same on any card (a ward, a mark, a guard).
function AR.AbilStat(ab)
    if type(ab) ~= "table" then return nil end
    if not ab.art then return ab.stat end
    if ab.sta then return "sta" end
    if ab.always then
        for _, e in ipairs(ab.always) do
            if e[1] == "onhit" and AR.FX[e[2][1]].dot then return "str" end
            if e[1] == "open" and (e[2][1] == "shield" or e[2][1] == "regen") then return "spi" end
        end
        return nil
    end
    local dot, heals = false, ab.heal and true or false
    for _, list in ipairs({ ab.on or {}, ab.me or {} }) do
        for _, o in ipairs(list) do
            if AR.FX[o[1]].dot then dot = true end
            if o[1] == "regen" or o[1] == "shield" then heals = true end
        end
    end
    if ab.hit or dot then return ab.spell and "int" or "str" end
    return heals and "spi" or nil
end
-- (the rule a data ability starts out with)
local function artWhen(ab)
    local to = ab.to or "foe"
    if to == "self" then return ab.heal and "me50" or "always" end
    if to == "ally" or to == "party" then return (ab.heal or ab.cleanse) and "any50" or "always" end
    return ab.low and "boss50" or "always"
end
AR.ALWAYS = {}
for _, x in ipairs(AR.ARTS) do
    local d, ab = x[1], x[6]
    ab.art, ab.key, ab.word, ab.school, ab.emblem, ab.cd = true, d, x[2], x[3], "micro_" .. x[4], x[5] > 0 and x[5] or nil
    if ab.always then
        ab.to = "self"
        AR.ALWAYS[#AR.ALWAYS + 1] = d
    end
    ab.when = artWhen(ab)
    ab.short, ab.lines = AR.ArtText(ab)
    AR.ABIL[d] = ab
    AR.ABILS[#AR.ABILS + 1] = d
end
-- (`long`: its lines as one string, for whoever wants them so)
for _, ab in pairs(AR.ABIL) do ab.long = table.concat(ab.lines, ". ") .. "." end
-- A RULE PICKS ITS TARGET (0.1.999). The player: "rules that pick targets
-- like DA please" (of the rules: "intended to be similar to dragon age
-- style rules"). A rule is "who, in what state: do this", read from the
-- top, the first that fits is done, and what it does lands on the one it
-- found where that is someone the action can land on: a Mend on the one
-- of the party found, a blow or a spell on the enemy found. A rule that
-- finds someone the action is not for (an ally, for a blow) only says
-- WHEN, and the action goes where it would by itself (a Mend to the worst
-- off, a blow to the one in front with least health left). An enemy is
-- found among those the action can reach: a blow the front row, a Bolt
-- anyone. { the choice's label, the words on the card }. The enemy's five
-- further choices are Claude's; "Enemy: under half" and "over half" looked
-- at the enemy's side as a whole until this version, and look at each
-- enemy now.
AR.WHENS = { "always", "me50", "me25", "ally50", "ally25", "any50", "any25", "anyguard", "cool2", "cool3", "boss50", "bosshigh", "foeweak", "foestrong", "foehard", "foeclean", "foeback" }
-- "PARTY" IS "ANYONE" (0.1.1055). The player, of the menu: "what's the
-- difference between Party: under half and Ally: under half?" An Ally's
-- rule looks at the others of the party, never the card that acts; these
-- three at everyone, the acting card too. Offered "Anyone" for them, the
-- word the card's own line already had: "yes, rename Party to Anyone".
AR.WHEN = {
    always = { "Always", "always" },
    me50 = { "Self: under half", "self under half" },
    me25 = { "Self: near death", "self near death" },
    ally50 = { "Ally: under half", "ally under half" },
    ally25 = { "Ally: near death", "ally near death" },
    any50 = { "Anyone: under half", "anyone under half" },
    any25 = { "Anyone: near death", "anyone near death" },
    -- (0.1.1050. The player: "i need to expand the rules a bit to at least
    -- include Party Member - Is Guarding so that i can heal them instead of
    -- the other guy who's also at low health but not taking any more hits".
    -- Whoever of the party guards, the acting card too; of two, the worse
    -- off. What it is for goes to that one where it is of use to them.)
    anyguard = { "Anyone: guarding", "whoever guards" },
    -- (0.1.1063: AR.Cooling. Nobody is found by them: what the rule does
    -- goes where it goes by itself.)
    cool2 = { "Party: 2+ cooling", "two or more cooling" },
    cool3 = { "Party: 3+ cooling", "three or more cooling" },
    boss50 = { "Enemy: under half", "enemy under half" },
    bosshigh = { "Enemy: over half", "enemy over half" },
    foeweak = { "Enemy: least health", "weakest enemy" },
    foestrong = { "Enemy: most health", "healthiest enemy" },
    foehard = { "Enemy: hits hardest", "hardest hitter" },
    foeclean = { "Enemy: not afflicted", "unafflicted enemy" },
    foeback = { "Enemy: back row", "enemy in back" },
}
-- A RULE NOTHING GETS PAST (0.1.1031). The player, after a fight on
-- 0.1.1030: "hogger and emogg, in the front row, don't seem to use their
-- abilities. they appeared to exclusively use Strike. [...] if the abilities
-- have a row requirement, it should say so clearly on the card". Read from
-- the saved deck and fought again thirty times: both had "Strike" at
-- "Enemy: least health" as their FIRST rule. A Strike is never on a timer
-- and that condition always finds someone, so the first rule fitted every
-- turn and the three under it were never looked at. No row had a part in
-- it. So that is SAID: a rule under such a one has its number in red on the
-- page and says why when pointed at, and its disc on the card is faint.
-- `AR.WHEN_SURE`: the conditions that always find someone while an enemy
-- stands (AR.Battle's `pick`).
AR.WHEN_SURE = { always = true, foeweak = true, foestrong = true, foehard = true }
AR.RULE_DEAD = { 0.6, 0.34, 0.34 }
AR.FX_KEEP = true
function AR.RuleBlocks(r)
    r = AR.RuleNew(r)
    return (r ~= nil and (r.d == "strike" or r.d == "withdraw") and #r.c == 0) or false
end
-- A RULE'S SECOND CONDITION (0.1.1064). The player: "do we need to do some
-- logic maths for these, such as: cast Reprieve: guarding AND hp below
-- half; or something like cast Guard: party is below half AND no one else
-- is guarding"; offered one "and" a rule, no "or" (two rules are one
-- already) and no brackets: "build the "and" and i think that'll likely
-- cover what we need from the conditions for now." A rule is { w, d, w2 }.
-- BOTH must hold. Where both look at the party, or both at the enemy
-- (AR.WHEN_SIDE), they must hold of the SAME one, who is whom the rule
-- found: "Anyone: guarding" and "Anyone: under half" is the one guarding
-- who is under half. One that looks at nobody, or at the acting card alone
-- ("gate"), is a yes or no beside the other. One of each side finds one of
-- each: what the rule does goes where it goes. "Always" as a second says
-- nothing and is none; so is the first said twice. All of it Claude's
-- design, proposed and accepted.
AR.WHEN_SIDE = { always = "gate", cool2 = "gate", cool3 = "gate", me50 = "gate", me25 = "gate",
    ally50 = "party", ally25 = "party", any50 = "party", any25 = "party", anyguard = "party",
    boss50 = "foe", bosshigh = "foe", foeweak = "foe", foestrong = "foe", foehard = "foe", foeclean = "foe", foeback = "foe" }
AR.WHEN_SELF = { me50 = true, me25 = true }
function AR.RuleAlso(w2, w)
    return (type(w2) == "string" and w2 ~= "always" and w2 ~= w and AR.WHEN[w2]) and w2 or nil
end
-- A RULE IS "USE THIS, ON WHOM, WHEN" (0.1.1081). The player, shown that a
-- second Fortune takes the first one's place and asked about it: "i think
-- i would rather explore the possibility of scaling up the rules system a
-- bit" (with a drawing of rules as "Use [ability] on [whom]" and lines of
-- conditions under it), then: "i really just need this to be scalable
-- [...] i'll defer to your understanding of how this already works, but i
-- would like to be able to set the target for Boon instead of having it
-- default to strongest group member. granular control and scalability,
-- please, in a serviceable UI/UX".
--   Until now a rule was { w, d, w2 }: one of seventeen conditions (AR.WHEN)
--   that said WHEN and, by the way, WHOM ("Enemy: least health"), and a
--   second of the same. Every new thing to ask would have been a line for
--   each side it can be asked of, and whom an ability for the party went
--   to could not be said at all (a Boon: whoever hits hardest).
--   NOW a rule is { d = what, to = whom, c = { conditions } }:
--   `to` (AR.PICK): whom of those it can go to. An enemy: any (the dice),
--     least health, most health, hits hardest. One of the party: least
--     health (by its share), most health, hits hardest, self. Nothing: the
--     ability's own way (an enemy: any; one of the party: the worst off, or
--     for a Boon and a Quicken whoever hits hardest). Only what goes to ONE
--     has it (AR.Aims).
--   `c`: up to AR.RULE_CONDS conditions, ALL of which must hold, each
--     { s = who, t = what is asked, v = the answer wanted }:
--     who (AR.WHO): t the target, me the card itself, ally another of the
--       party, any anyone of the party, all the whole party, foe an enemy,
--       foes every enemy.
--     what (AR.TEST): hp its health, has / lacks an effect ("bad": any
--       affliction, "good": any boon, or one by name), guard, row, cool
--       (so many of its abilities cooling; of the whole party: of all of
--       them together, as "Party: 2+ cooling" was), stun, other (the
--       target is not the card itself).
--   THE TARGET IS CHOSEN AMONG THOSE THE RULE CAN BE DONE TO: an enemy in
--   reach the ability is of use on (an affliction with no blow is of no
--   use on one who carries it), one of the party it is of use to, and of
--   those the ones the target's conditions hold of; `to` picks among them.
--   With nobody left the rule does not fit and the next is tried. (Until
--   now an enemy was picked first and the rule passed over if the ability
--   was of no use on that one, though it was on the next.) Conditions on
--   anyone else are a yes or no; two that ask of "an ally" (or "anyone",
--   or "an enemy") must hold of the SAME one, as two of a side did.
--   The old form is still read (AR.RuleNew), so a saved card fights as it
--   did: what its condition said of the one the action lands on is a
--   condition on the target and a `to`, everything else a yes or no.
-- The names, the lists and every word are Claude's; the drawing's own
-- questions were put to the player with what the fight did, and answered
-- "i'll defer".
AR.RULE_CONDS = 3
-- (whom: { in the menu, on a card for an enemy, on a card for one of the party })
AR.TO_LIST = { foe = { "any", "weak", "strong", "hard" }, ally = { "weak", "strong", "hard", "self" } }
AR.PICK = {
    any = { "Any enemy", "", "" },
    weak = { "Least health", "weakest enemy", "worst off" },
    strong = { "Most health", "healthiest enemy", "healthiest" },
    hard = { "Hits hardest", "hardest hitter", "hardest hitter" },
    self = { "Self", "", "self" },
}
-- (who: { in the menu, on the button, on a card })
AR.WHOS = { "t", "me", "ally", "any", "all", "foe", "foes" }
AR.WHO = {
    t = { "Target", "Target", "target" },
    me = { "Self", "Self", "self" },
    ally = { "An ally", "Ally", "ally" },
    any = { "Anyone", "Anyone", "anyone" },
    all = { "Whole party", "Party", "party" },
    foe = { "An enemy", "Enemy", "enemy" },
    foes = { "Every enemy", "Enemies", "enemies" },
}
-- (what is asked: `vals` the answers there are ("fx": AR.FXVALS), `side`
-- the only side it can be asked of, `only` the only one)
AR.TESTS = { "hp", "has", "lacks", "guard", "row", "cool", "stun", "other" }
AR.TEST = {
    hp = { "Health", vals = { "lt50", "lt25", "ge50" } },
    has = { "Has", vals = "fx" },
    lacks = { "Lacks", vals = "fx" },
    guard = { "Guarding", side = "party" },
    row = { "Row", vals = { "front", "back" } },
    cool = { "Cooling", vals = { 1, 2, 3 }, side = "party" },
    stun = { "Stunned" },
    other = { "Not self", side = "party", only = "t" },
}
-- (an answer: { in the menu, on a card })
AR.VAL = {
    lt50 = { "Under half", "under half" }, lt25 = { "Near death", "near death" }, ge50 = { "Over half", "over half" },
    front = { "Front", "in front" }, back = { "Back", "in back" },
    [1] = { "1+", "1+" }, [2] = { "2+", "2+" }, [3] = { "3+", "3+" },
    bad = { "Affliction", "affliction" }, good = { "Boon", "boon" },
}
AR.FXVALS = { "bad", "good", "poison", "burn", "bleed", "rot", "weak", "blind", "mark", "seal", "ward", "might", "blur", "thorns", "shield", "regen" }
-- Whom what a card does lands on: "foe" one enemy, "ally" one of the party,
-- nothing for what goes to all of a side, to the card itself or nowhere.
function AR.Aims(d)
    if d == "strike" then return "foe" end
    local ab = AR.ABIL[d or ""]
    if not ab or d == "withdraw" then return nil end
    local to = ab.to or "foe"
    return (to == "foe" or to == "ally") and to or nil
end
-- Whom a rule's action goes to: what the rule says, else the ability's own way.
function AR.PickOf(r)
    local kind = AR.Aims(r.d)
    if not kind then return nil end
    for _, k in ipairs(AR.TO_LIST[kind]) do
        if k == r.to then return k end
    end
    if kind == "foe" then return "any" end
    return AR.ABIL[r.d].pick == "strong" and "hard" or "weak"
end
-- The side a condition's "who" is of, in a rule that does `d`.
function AR.WhoSide(s, d)
    if s == "t" then
        local kind = AR.Aims(d)
        return kind and (kind == "foe" and "foe" or "party") or nil
    end
    if s == "foe" or s == "foes" then return "foe" end
    return AR.WHO[s or ""] and "party" or nil
end
-- What a condition's menus offer: who, what of that one, which answers.
function AR.CondWhos(d)
    local out = {}
    for _, s in ipairs(AR.WHOS) do
        if AR.WhoSide(s, d) then out[#out + 1] = s end
    end
    return out
end
function AR.CondTests(d, s)
    local out, side = {}, AR.WhoSide(s, d)
    for _, t in ipairs(AR.TESTS) do
        local T = AR.TEST[t]
        if side and (not T.side or T.side == side) and (not T.only or T.only == s) then out[#out + 1] = t end
    end
    return out
end
function AR.CondVals(t)
    local v = AR.TEST[t or ""] and AR.TEST[t].vals
    return v == "fx" and AR.FXVALS or v or nil
end
-- A condition as it may stand in a rule that does `d` (a copy), or nothing.
function AR.CondOk(c, d)
    if type(c) ~= "table" or not AR.TEST[c.t or ""] then return nil end
    local side, T = AR.WhoSide(c.s, d), AR.TEST[c.t]
    if not side or (T.side and T.side ~= side) or (T.only and T.only ~= c.s) then return nil end
    local vals, v = AR.CondVals(c.t), nil
    if vals then
        for _, x in ipairs(vals) do
            if x == c.v then v = x end
        end
        if v == nil then return nil end
    end
    return { s = c.s, t = c.t, v = v }
end
-- THE OLD FORM READ INTO THE NEW. An old condition: { who it asked of, what,
-- the answer, whom it sent the action to }.
AR.OLD_COND = {
    me50 = { "me", "hp", "lt50" }, me25 = { "me", "hp", "lt25" },
    ally50 = { "ally", "hp", "lt50" }, ally25 = { "ally", "hp", "lt25" },
    any50 = { "any", "hp", "lt50" }, any25 = { "any", "hp", "lt25" }, anyguard = { "any", "guard" },
    cool2 = { "all", "cool", 2 }, cool3 = { "all", "cool", 3 },
    boss50 = { "foe", "hp", "lt50", "weak" }, bosshigh = { "foe", "hp", "ge50", "strong" },
    foeweak = { "foe", nil, nil, "weak" }, foestrong = { "foe", nil, nil, "strong" }, foehard = { "foe", nil, nil, "hard" },
    foeclean = { "foe", "lacks", "bad", "weak" }, foeback = { "foe", "row", "back", "weak" },
}
-- A rule in the new form (a copy, with only what may stand in it), from
-- either form; nothing for what is no rule. `to` is left out where it is
-- the ability's own way.
function AR.RuleNew(r)
    if type(r) ~= "table" or not AR.ABIL[r.d or ""] then return nil end
    local d = r.d
    local kind = AR.Aims(d)
    local out = { d = d, c = {} }
    if r.w == nil then
        out.to = r.to
        for i = 1, type(r.c) == "table" and #r.c or 0 do
            if #out.c < AR.RULE_CONDS then out.c[#out.c + 1] = AR.CondOk(r.c[i], d) end
        end
    else
        if not AR.WHEN[r.w] then return nil end
        local w2 = AR.RuleAlso(r.w2, r.w)
        local s1, s2 = AR.WHEN_SIDE[r.w], w2 and AR.WHEN_SIDE[w2] or nil
        local party = s1 == "party" or s2 == "party"
        local others = r.w == "ally50" or r.w == "ally25" or w2 == "ally50" or w2 == "ally25"
        -- (which of two that look at the enemy said whom: AR.Battle's old `pick`)
        local by = r.w
        if s1 ~= "foe" or (s2 == "foe" and not AR.WHEN_SURE[r.w] and AR.WHEN_SURE[w2]) then by = w2 end
        for k = 1, 2 do
            local w = k == 1 and r.w or w2
            local o = w and AR.OLD_COND[w]
            if o and o[2] then
                local s = o[1]
                if AR.WHEN_SIDE[w] == "party" then
                    s = (kind == "ally" and "t") or (others and "ally") or s
                elseif AR.WHEN_SIDE[w] == "foe" and kind == "foe" then
                    s = "t"
                end
                out.c[#out.c + 1] = { s = s, t = o[2], v = o[3] }
            end
        end
        if kind == "ally" then
            if party then
                out.to = "weak"
                if others then out.c[#out.c + 1] = { s = "t", t = "other" } end
            elseif AR.WHEN_SELF[r.w] or (w2 and AR.WHEN_SELF[w2]) then
                out.to = "self"
            end
        elseif kind == "foe" and (s1 == "foe" or s2 == "foe") then
            out.to = AR.OLD_COND[by][4]
        end
    end
    if out.to ~= nil and AR.PickOf(out) ~= out.to then out.to = nil end
    if out.to ~= nil and AR.PickOf({ d = d }) == out.to then out.to = nil end
    return out
end
-- THE RULES ARE A LIST, AND ABILITIES COME BEFORE STRIKES (0.1.1032). The
-- player, told why two cards only struck and asked whether a Strike rule
-- should stop blocking what stands under it: "change it. we really need to
-- overhaul rules a bit anyway. i don't want to have rule limits; it needs to
-- be an add/remove situation, and reorderable. agreed that Strike should be
-- fallback if no other abilities are available, but maybe a toggle for that
-- override would make more sense. (Prioritize ability casts over Strikes or
-- similar)".
--   A card's rules are a list of any length (`card.r`; nothing kept: one for
--   each thing it can do, AR.DefaultRules). A rule is added, taken out and
--   moved (AR.RuleAdd, AR.RuleDrop, AR.RuleMove); the tier has no say.
--   THE ORDER THEY ARE TRIED IN (AR.RuleOrder): abilities first: every rule
--   that is no Strike, as listed, then the Strike rules, as listed (a Strike
--   rule then only says WHOM a plain attack goes for); or, for a card set so
--   (`card.ro` = 1, the fighter's `asIs`), as listed, which is what it was
--   until now. With no rule that fits a card strikes, as ever.
--   A rule of something the card cannot do just now (its ability taken out)
--   stays in `card.r`, is not shown and not used, and is back with the
--   ability. An ability put on a card that has rules of its own gets a rule
--   (AR.AbilGive).
-- All names, the default (abilities first) and the rule an ability gets are
-- Claude's.
AR.RULE_MOST = 24 -- (a list that could not be scrolled through helps nobody)
AR.RULE_WAYS = { { key = "first", label = "Abilities first" }, { key = "listed", label = "As listed" } }
-- The places of a list of rules in the order they are tried.
function AR.RuleOrder(rules, asIs)
    local out = {}
    rules = type(rules) == "table" and rules or {}
    if asIs then
        for i = 1, #rules do out[i] = i end
        return out
    end
    for i, r in ipairs(rules) do
        if type(r) ~= "table" or r.d ~= "strike" then out[#out + 1] = i end
    end
    for i, r in ipairs(rules) do
        if type(r) == "table" and r.d == "strike" then out[#out + 1] = i end
    end
    return out
end
-- Of a list of rules ({ w, d }): { [a rule never reached] = the rule that
-- stops it }, tried in their order.
function AR.RulesDead(rules, asIs)
    local out, stop = {}, nil
    rules = type(rules) == "table" and rules or {}
    for _, i in ipairs(AR.RuleOrder(rules, asIs)) do
        local r = rules[i]
        if type(r) == "table" then
            if stop then out[i] = stop elseif AR.RuleBlocks(r) then stop = i end
        end
    end
    return out
end
-- The same of a card's rules as its page lists them.
function AR.RuleStops(card, f)
    return AR.RulesDead(AR.RuleList(card, f), AR.RuleAsIs(card))
end
-- A RULE THE ONES ABOVE IT LEAVE NO TURN (0.1.1144; `AR.STARVE = nil`:
-- none marked). The player: "is it going to become a weird contention
-- between cooldowns and automation rules, to where a short cooldown
-- happens often enough that if i have 4 abilities, maybe one on a higher
-- number rule (lower on the priority list) will never fire?" It can: each
-- turn a card takes the first rule that is ready and fits, an ability of
-- cooldown 2 is ready every second turn, one of 3 every third, and where
-- the rules above take every turn the ones under them are never looked at
-- (2 and 2 over anything; 2, 3 and 4 over a fourth). Nothing said so. Told
-- with the numbers, and asked whether to mark it: "Mark it". So such a
-- rule is marked as one under a rule nothing gets past is: its number red,
-- its menus dim, "Never used" when pointed at, with the rules that take
-- the turns; dull red in the card's tooltip.
-- ONLY WHAT IS CERTAIN IS MARKED. A rule is counted as taking its turn
-- every time it is ready only where nothing can stop it (AR.AbilSure): it
-- asks nothing (no condition), and what it does is a blow at an enemy that
-- needs nothing of the enemy or of the card: not a stun (an enemy stunned
-- is wary of the next), not an affliction with no blow to it, not a
-- healing or a shield, nothing that needs the front row. Every other rule
-- is taken to leave the turn free. The turns are played out from the
-- fight's first, `turns` of them (a fight's most); a rule reached even
-- once is not marked. An Attack rule is never marked by this: a card's
-- further turn in a round is an Attack whatever is ready. Nothing in a
-- fight makes a cooldown longer, so the fight can only be worse for the
-- rule than this count. Claude's: all of it.
AR.STARVE = { turns = 60 }
function AR.AbilSure(d)
    local ab = AR.ABIL[d or ""]
    if type(ab) ~= "table" or ab.always or not plain(ab.cd) or ab.cd <= 0 then return false end
    if not ab.art then return d == "bolt" end
    local to = ab.to or "foe"
    if (to ~= "foe" and to ~= "foes") or ab.guard or ab.stun or ab.burst then return false end
    return (ab.hit or not ab.on) and true or false
end
-- Of a list of rules: { [a rule that gets no turn] = the rules that take
-- them, in their places }.
function AR.RulesStarved(rules, asIs)
    local out, V = {}, AR.STARVE
    rules = type(rules) == "table" and rules or {}
    if type(V) ~= "table" then return out end
    local order, dead = AR.RuleOrder(rules, asIs), AR.RulesDead(rules, asIs)
    local sure, cd, reached, any = {}, {}, {}, false
    for _, i in ipairs(order) do
        local r = AR.RuleNew(rules[i])
        if r and not dead[i] and #r.c == 0 and AR.AbilSure(r.d) then sure[i], any = r.d, true end
    end
    if not any then return out end
    for _ = 1, plain(V.turns) and V.turns or 60 do
        for d, v in pairs(cd) do
            if v > 0 then cd[d] = v - 1 end
        end
        for _, i in ipairs(order) do
            if dead[i] then break end
            reached[i] = true
            local d = sure[i]
            if d and (cd[d] or 0) == 0 then
                cd[d] = AR.ABIL[d].cd
                break
            end
            if AR.RuleBlocks(rules[i]) then break end
        end
    end
    for k, i in ipairs(order) do
        local r = AR.RuleNew(rules[i])
        if r and not reached[i] and not dead[i] and r.d ~= "strike" and r.d ~= "withdraw" then
            local by = {}
            for n = 1, k - 1 do
                if sure[order[n]] then by[#by + 1] = order[n] end
            end
            table.sort(by)
            out[i] = by
        end
    end
    return out
end
-- Both: a rule under one nothing gets past, and one that gets no turn.
function AR.RulesNever(rules, asIs)
    local out = {}
    for i, v in pairs(AR.RulesDead(rules, asIs)) do out[i] = v end
    for i, v in pairs(AR.RulesStarved(rules, asIs)) do
        if out[i] == nil then out[i] = v end
    end
    return out
end
-- "1 and 2", "1, 2 and 3".
function AR.RuleNums(list)
    local s = ""
    for k, v in ipairs(type(list) == "table" and list or {}) do
        s = s .. (k == 1 and "" or (k == #list and " and " or ", ")) .. tostring(v)
    end
    return s
end
function AR.RuleAsIs(card)
    return type(card) == "table" and card.ro == 1 or false
end
-- The row an ability needs its card to stand in: "front" for what takes the
-- enemy's attacks (AR.Battle's `usable`), nothing for every other.
function AR.RowNeed(d)
    local ab = AR.ABIL[d or ""]
    return (ab and (d == "guard" or ab.guard)) and "front" or nil
end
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
-- The rule an ability starts out with: when it is of use (`when`, in the
-- old form's words).
function AR.RuleFor(d)
    return AR.RuleNew({ w = AR.ABIL[d].when or "always", d = d })
end
-- The rules a card starts out with: each thing it can do, when it is of
-- use.
function AR.DefaultRules(f)
    local out = {}
    for _, d in ipairs(AR.Acts(f)) do out[#out + 1] = AR.RuleFor(d) end
    return out
end
-- A card's rules as its page lists them, each in the new form: its own
-- where it has been given some (those that say something it can do; `at`:
-- the place in `card.r`), else the ones it starts out with.
function AR.RuleList(card, f)
    if type(card.r) ~= "table" then return AR.DefaultRules(f) end
    local out = {}
    for i = 1, #card.r do
        local r = AR.RuleNew(card.r[i])
        if r and not AR.ABIL[r.d].always and AR.Has(f, r.d) then
            r.at = i
            out[#out + 1] = r
        end
    end
    return out
end
-- The rules a card fights by.
function AR.RulesOf(card, f)
    local out = AR.RuleList(card, f)
    for _, r in ipairs(out) do r.at = nil end
    return out
end
-- A list written as the card's own: what is shown, in its order, and after
-- it what the card has a rule for and cannot do just now.
function AR.RuleWrite(card, f, list)
    local own = {}
    for _, r in ipairs(list) do own[#own + 1] = AR.RuleNew(r) end
    if type(card.r) == "table" then
        for i = 1, #card.r do
            local r = AR.RuleNew(card.r[i])
            if r and not AR.Has(f, r.d) then own[#own + 1] = r end
        end
    end
    card.r = own
    return own
end
-- A rule changed by hand (`change(rule)`; false from it: nothing is
-- written): from then on the card's rules are its own.
function AR.RuleEdit(card, f, i, change)
    local list = AR.RuleList(card, f)
    local r = list[i]
    if not r or change(r) == false then return false end
    AR.RuleWrite(card, f, list)
    return true
end
-- What rule `i` does ("none" takes the rule out). Whom it goes to is the
-- new ability's own way where that goes to another side; a condition that
-- cannot be asked beside it goes.
function AR.RuleDo(card, f, i, d)
    if d == "none" then return AR.RuleDrop(card, f, i) end
    if not (d and AR.ABIL[d] and not AR.ABIL[d].always and AR.Has(f, d)) then return false end
    return AR.RuleEdit(card, f, i, function(r)
        if AR.Aims(d) ~= AR.Aims(r.d) then r.to = nil end
        r.d = d
    end)
end
-- Whom rule `i` goes to (AR.PICK; the ability's own way is not written down).
function AR.RuleOn(card, f, i, to)
    return AR.RuleEdit(card, f, i, function(r)
        local kind, ok = AR.Aims(r.d), false
        for _, k in ipairs(kind and AR.TO_LIST[kind] or {}) do
            if k == to then ok = true end
        end
        if not ok then return false end
        r.to = to
    end)
end
-- A condition added to rule `i`: its place, or nothing where it has
-- AR.RULE_CONDS. It asks of the target where there is one, else of anyone.
function AR.CondAdd(card, f, i)
    local at
    local ok = AR.RuleEdit(card, f, i, function(r)
        if #r.c >= AR.RULE_CONDS then return false end
        r.c[#r.c + 1] = { s = AR.Aims(r.d) and "t" or "any", t = "hp", v = "lt50" }
        at = #r.c
    end)
    return ok and at or nil
end
function AR.CondDrop(card, f, i, k)
    return AR.RuleEdit(card, f, i, function(r)
        if not r.c[k] then return false end
        table.remove(r.c, k)
    end)
end
-- One part of condition `k` of rule `i` set: `part` "s" who, "t" what, "v"
-- the answer. What no longer goes with it becomes the first that does.
function AR.CondSet(card, f, i, k, part, v)
    return AR.RuleEdit(card, f, i, function(r)
        local c = r.c[k]
        if not c or (part ~= "s" and part ~= "t" and part ~= "v") then return false end
        local was = c[part]
        c[part] = v
        if not AR.WhoSide(c.s, r.d) or not AR.TEST[c.t or ""] then
            c[part] = was
            return false
        end
        local ok = false
        for _, t in ipairs(AR.CondTests(r.d, c.s)) do
            if t == c.t then ok = true end
        end
        if not ok then c.t = "hp" end
        local vals = AR.CondVals(c.t)
        ok = false
        for _, x in ipairs(vals or {}) do
            if x == c.v then ok = true end
        end
        if not vals then c.v = nil elseif not ok then c.v = vals[1] end
    end)
end
-- A rule added at the list's end: for the first thing the card can do that
-- no rule of it says, when that is of use; with none left, an Attack on
-- the enemy with the least health. Its place, or nothing where the list is full.
function AR.RuleAdd(card, f)
    local list = AR.RuleList(card, f)
    if #list >= AR.RULE_MOST then return nil end
    local has = {}
    for _, r in ipairs(list) do has[r.d] = true end
    local new = { d = "strike", to = "weak" }
    for _, x in ipairs(AR.Acts(f)) do
        if not has[x] then new = AR.RuleFor(x) break end
    end
    list[#list + 1] = new
    AR.RuleWrite(card, f, list)
    return #list
end
function AR.RuleDrop(card, f, i)
    local list = AR.RuleList(card, f)
    if not list[i] then return false end
    table.remove(list, i)
    AR.RuleWrite(card, f, list)
    return true
end
-- Rule `from` put where rule `to` stands; those between move up or down one.
function AR.RuleMove(card, f, from, to)
    local list = AR.RuleList(card, f)
    if not list[from] or not list[to] or from == to then return false end
    local r = table.remove(list, from)
    table.insert(list, to, r)
    AR.RuleWrite(card, f, list)
    return true
end
-- An answer in words: in a menu, or (`onCard`) in a card's line.
function AR.ValWord(v, onCard)
    local V = AR.VAL[v]
    if V then return V[onCard and 2 or 1] end
    if AR.FX[v] then return onCard and AR.FX[v].word:lower() or AR.FX[v].word end
    return tostring(v)
end
-- A condition in a card's words. `who`: the word for the one it asks of
-- ("" where the line has said whom already).
function AR.CondSay(c, who)
    local t, lead = c.t, who ~= "" and (who .. " ") or ""
    if t == "hp" then return lead .. AR.ValWord(c.v, true)
    elseif t == "has" or t == "lacks" then
        if c.v == "bad" then return (t == "has" and "afflicted" or "unafflicted") .. (who ~= "" and (" " .. who) or "") end
        return lead .. (t == "has" and "has " or "lacks ") .. (c.v == "good" and "a boon" or AR.ValWord(c.v, true))
    elseif t == "guard" or t == "stun" then return lead .. AR.TEST[t][1]:lower()
    elseif t == "row" then return lead .. AR.ValWord(c.v, true)
    elseif t == "cool" then return lead .. AR.ValWord(c.v, true) .. " cooling"
    elseif t == "other" then return "not self" end
    return ""
end
-- A rule in a card's words: whom, then what must hold; where it says
-- neither, what the ability does.
function AR.RuleSay(r)
    r = AR.RuleNew(r)
    if not r then return "" end
    local kind, parts, said = AR.Aims(r.d), {}, false
    if r.to and kind then
        local w = AR.PICK[r.to][kind == "foe" and 2 or 3]
        if w ~= "" then parts[1], said = w, true end
    end
    for _, c in ipairs(r.c) do
        local who = AR.WHO[c.s][3]
        -- (the target is named once: by whom it is, else at its first condition)
        if c.s == "t" then who, said = said and "" or (kind == "foe" and "enemy" or "anyone"), true end
        parts[#parts + 1] = AR.CondSay(c, who)
    end
    if #parts == 0 then return AR.ABIL[r.d].short end
    return table.concat(parts, ", ")
end
-- A rule as one word of the fight's signature.
function AR.RuleKey(r)
    r = AR.RuleNew(r)
    if not r then return "?" end
    local parts = { r.d, r.to or "" }
    for _, c in ipairs(r.c) do parts[#parts + 1] = c.s .. "." .. c.t .. (c.v ~= nil and ("." .. tostring(c.v)) or "") end
    return table.concat(parts, ">")
end
-- ABILITY SLOTS (0.1.1000). The player: "let's have "slotted" abilities that
-- can be added to rules"; "i want to mix abilities a lot, from all classes
-- and mobs, and end up with random drops so that i can really build unique
-- cards. maybe have a limited number of ability slots that is locked on
-- battle start (not reveal)"; "their own count, rule slots are their own. we
-- may want to look at a mix based on different variables (tier, elite, boss,
-- rare spawn, etc, whatever)"; "inventoried, not spent. interchangeable
-- outside of combat and leveled up individually."
-- An ability found is a thing of its own, { u, d, lv, xp }: in the bank's
-- `abils` while no card holds it, in a card's `ab` while one does. A card
-- with one slotted knows it as it knows its own (AR.Has), at the ability's
-- level; any card takes any ability. Every number here is Claude's: slots by
-- tier, one more for a card of an elite, a rare or a world boss; the levels,
-- what one is worth and what it takes; how often a kill gives one.
AR.ASLOTS = 4
AR.ASLOT_TIER = { 1, 1, 2, 2, 3 }
AR.ABIL_TOP, AR.ABIL_LV = 5, 0.1
-- (USES, to rise from level i. 0.1.1018; the player: "skyrim-style ability
-- leveling - go for it". Until then it was fights WON in which it was used:
-- 3, 6, 10, 15. An ability is used about twice in a fight, so a fight won
-- is worth what it was; a fight lost counts now, and one used more often
-- rises sooner. The numbers are Claude's.)
-- (0.1.1031; the player, on 0.1.1030: "we need to maybe make ability levelup
-- xp costs about 5x what it is now. i don't want abilities leveling up after
-- a single battle. 5x may not be enough either." They were 6, 12, 20, 30.
-- The player's own party, fought thirty times from the saved deck, used an
-- ability two to three and a half times a fight: so about 10, 20, 33 and 50
-- fights a level now. What a held ability has counted stays counted.)
AR.ABIL_NEED = { 30, 60, 100, 150 }
-- A USE IS WORTH THE ROUNDS IT TAKES TO COME BACK (0.1.1108). The player:
-- "abilities with shorter cooldowns are going to level faster than longer
-- cooldown abilities. should the "uses" be multiplied by 5, and then become
-- "xp" or something similar, and gain xp equal to the amount of cooldown
-- rounds for the ability?" MEASURED FIRST: the found abilities cool 2, 3, 4
-- or 5 turns (5, 27, 47 and 24 of them), so one of 2 could be used two and
-- a half times as often as one of 5. So: a use gives the ability's `cd` in
-- xp, and a level takes AR.ABIL_NEED times `per` (150, 300, 500, 750). One
-- that is always on (no `cd`) counted a use every AR.ALWAYS_PACE turns and
-- is worth that many. NEVER MORE IN A FIGHT THAN THE TURNS ITS CARD TOOK
-- (Claude's): without that, one of 5 used on the last turn of a short fight
-- would gain five turns' worth and the long ones would be the fast ones.
-- KEPT AS IT WAS KEPT: `item.xp` stays in uses of old (a use of an ability
-- of `cd` 5 is one, of 2 is two fifths), so nothing saved is rewritten and
-- the switch off (AR.ABIL_XP = nil) is the old count again; only what is
-- SHOWN is times `per` (AR.AbilUses).
AR.ABIL_XP = { per = 5 }
-- What `times` uses of `d` in a fight are worth to it, where its card took
-- `turns` turns: in uses of old.
function AR.AbilWorth(d, times, turns)
    if times == true then times = 1 end
    if not plain(times) or times <= 0 then return 0 end
    local X, ab = AR.ABIL_XP, AR.ABIL[d or ""]
    if not X or not ab then return times end
    local xp = times * (plain(ab.cd) and ab.cd or AR.ALWAYS_PACE)
    if plain(turns) and turns >= 1 then xp = min(xp, turns) end
    return xp / X.per
end
AR.ABIL_DROP = { kill = 1 / 30, elite = 1 / 10, rare = 1 / 3, rareelite = 1 / 3, worldboss = 1 / 2 }
function AR.Slottable(d)
    for _, x in ipairs(AR.ABILS) do
        if x == d then return true end
    end
    return false
end
function AR.AbilSlots(card, f)
    local q = AR.TierOf(card)
    return min(AR.ASLOTS, (AR.ASLOT_TIER[q] or 1) + ((type(f) == "table" and AR.FIND[f.rank or ""]) and 1 or 0))
end
function AR.AbilLv(item)
    return max(1, min(AR.ABIL_TOP, (type(item) == "table" and plain(item.lv)) and floor(item.lv) or 1))
end
-- (its name: "Mend", and "Mend +2" at its third level)
function AR.AbilWord(item)
    local ab = type(item) == "table" and AR.ABIL[item.d]
    if not ab then return "" end
    local lv = AR.AbilLv(item)
    return ab.word .. (lv > 1 and (" +" .. (lv - 1)) or "")
end
-- What an ability does at its level, against what it does at its first.
function AR.AbilPower(lv)
    return 1 + AR.ABIL_LV * ((plain(lv) and lv or 1) - 1)
end
function AR.AbilNew(a, d)
    if not AR.Slottable(d) then return nil end
    a.auid = a.auid + 1
    local item = { u = a.auid, d = d, lv = 1, xp = 0 }
    a.abils[#a.abils + 1] = item
    return item
end
-- What a card holds in its slots, in their order.
function AR.Slotted(card, f)
    local out = {}
    if type(card) ~= "table" or type(card.ab) ~= "table" then return out end
    local n = AR.AbilSlots(card, f)
    for _, item in ipairs(card.ab) do
        if #out < n and type(item) == "table" and AR.Slottable(item.d) then out[#out + 1] = item end
    end
    return out
end
-- The ability `au` of the bank into a slot of `card`: a free one, or slot
-- `at`, whose own goes back to the bank. Returns it (and the one that went
-- back), or nil and why not: "gone", "has" (the card knows it already),
-- "full".
function AR.AbilPut(a, card, au, at)
    if type(card) ~= "table" or AR.Find(a, card.u) ~= card then return nil end
    for _, item in ipairs(a.abils) do
        if type(item) == "table" and item.u == au then return AR.AbilGive(a, item, nil, nil, card, at) end
    end
    return nil, "gone"
end
-- The same for the ability itself, from wherever it is: the bank (`from`
-- nil) or slot `i` of the card `from`. From one card to another it moves;
-- within one card two slots change places ("same" where nothing would
-- change).
function AR.AbilGive(a, item, from, i, card, at)
    if type(item) ~= "table" or not AR.Slottable(item.d) or type(card) ~= "table" or AR.Find(a, card.u) ~= card then return nil end
    local inBank
    if from then
        if AR.Find(a, from.u) ~= from or type(from.ab) ~= "table" or from.ab[i] ~= item then return nil, "gone" end
        if from == card then
            if not at or at == i or not from.ab[at] then return "same" end
            from.ab[i], from.ab[at] = from.ab[at], item
            return item
        end
    else
        for n, it in ipairs(a.abils) do
            if it == item then inBank = n break end
        end
        if not inBank then return nil, "gone" end
    end
    local f = AR.OfCard(card, 1)
    if not f then return nil end
    if type(card.ab) ~= "table" then card.ab = {} end
    local old = at and card.ab[at] or nil
    if AR.Has(f, item.d) and not (old and old.d == item.d) then return nil, "has" end
    if not old and #card.ab >= AR.AbilSlots(card, f) then return nil, "full" end
    if from then table.remove(from.ab, i) else table.remove(a.abils, inBank) end
    if old then
        card.ab[at] = item
        a.abils[#a.abils + 1] = old
    else
        card.ab[#card.ab + 1] = item
    end
    -- (a card with rules of its own would not use it until one was made:
    -- it gets one, at the list's end, unless a rule for it waited there)
    if type(card.r) == "table" and AR.ABIL[item.d] and not AR.ABIL[item.d].always then
        local has = false
        for n = 1, #card.r do
            if type(card.r[n]) == "table" and card.r[n].d == item.d then has = true end
        end
        if not has then card.r[#card.r + 1] = AR.RuleFor(item.d) end
    end
    return item, old
end
-- What the bank holds, as its tray shows it: by name, the highest level
-- first.
-- (`school`: those of that school alone, the tray's filter)
function AR.SchoolOf(d)
    local ab = AR.ABIL[d]
    return ab and (ab.school or AR.OLD_SCHOOL[d]) or nil
end
-- A CREATURE'S KIND AGAINST AN ABILITY'S SCHOOL (0.1.1151; `AR.KIND_VS =
-- nil`: none of it). The player, with a picture of the ten schools' menu:
-- "can we add weakness/strength gauges to mobs based on the "type"? would
-- that add another layer of rock/paper/scissors that leaves the triangle
-- in place without having to adapt that?", then "both weakness and
-- resistance. i like it, let's draft it", and of the draft: "give me the
-- bullet list of features and gameplay aspects first, then build it". The
-- triangle is card against card; this is what is done against what it is
-- done to. A kind is WEAK to two schools (`weak` more of the damage) and
-- RESISTS two (`soft` less); any other, and a kind not in the table, is
-- even. Only damage: a hit and a hurt by the round. The plain Attack has no
-- school and is always even. BOTH WAYS: an enemy's ability meets a card's
-- kind as a card's meets the enemy's (a person's card is a Humanoid,
-- AR.KinOf). Every pairing and both numbers are Claude's, none from
-- another game; the kinds are the nine of AR.KIND.
-- (`even`: a hit within this much of a plain one has no arrow; `mark`,
-- `strip`: the size of an arrow or an emblem after a hit's number and in
-- the round's list; `room`: how much higher a page's STATS box is for the
-- row of pills, AR.VsPills)
AR.KIND_VS = { weak = 0.20, soft = 0.20, even = 0.05, mark = 14, strip = 10, room = 22, kinds = {
    Beast = { weak = { "ember", "iron" }, soft = { "fang", "wild" } },
    Humanoid = { weak = { "venom", "grave" }, soft = { "iron", "hex" } },
    Undead = { weak = { "grace", "ember" }, soft = { "grave", "venom" } },
    Demon = { weak = { "grace", "wild" }, soft = { "ember", "hex" } },
    Elemental = { weak = { "storm", "hex" }, soft = { "fang", "venom" } },
    Dragonkin = { weak = { "frost", "iron" }, soft = { "ember", "storm" } },
    Giant = { weak = { "fang", "venom" }, soft = { "iron", "storm" } },
    Mechanical = { weak = { "storm", "frost" }, soft = { "venom", "grave" } },
} }
AR.KIND_VS.kinds.Critter = AR.KIND_VS.kinds.Beast
-- (a kind's row, or nil)
function AR.VsRow(kind)
    local V = AR.KIND_VS
    return (V and str(kind)) and V.kinds[kind] or nil
end
-- What damage of `school` comes to on one of `kind`, and which way: 1
-- harder, -1 softer, 0 even. `relic`: the one its party carries, where it
-- is a card of the party (the first talisman: AR.RELICS.charm).
function AR.KindVs(kind, school, relic)
    local V = AR.KIND_VS
    if not V or not str(school) then return 1, 0 end
    local m, row = 1, AR.VsRow(kind)
    if row then
        for _, s in ipairs(row.weak) do if s == school then m = m * (1 + V.weak) end end
        for _, s in ipairs(row.soft) do if s == school then m = m * (1 - V.soft) end end
    end
    local R = (str(relic) and AR.RELICS) and AR.RELICS[relic] or nil
    if R and type(R.resist) == "table" and R.resist[school] then m = m * (1 - (plain(R.by) and R.by or V.soft)) end
    -- (a weakness under the talisman comes to about even: no way said)
    local ev = plain(V.even) and V.even or 0
    return m, (m > 1 + ev and 1) or (m < 1 - ev and -1) or 0
end
-- How many the bank holds of each school, and in all.
function AR.AbilCounts(a)
    local by, n = {}, 0
    for _, item in ipairs(a.abils) do
        if type(item) == "table" and AR.Slottable(item.d) then
            local sk = AR.SchoolOf(item.d)
            if sk then by[sk] = (by[sk] or 0) + 1 end
            n = n + 1
        end
    end
    return by, n
end
function AR.AbilList(a, school)
    local list = {}
    for _, item in ipairs(a.abils) do
        if type(item) == "table" and AR.Slottable(item.d) and (not school or AR.SchoolOf(item.d) == school) then list[#list + 1] = item end
    end
    table.sort(list, function(x, y)
        if x.d ~= y.d then return AR.ABIL[x.d].word < AR.ABIL[y.d].word end
        if AR.AbilLv(x) ~= AR.AbilLv(y) then return AR.AbilLv(x) > AR.AbilLv(y) end
        return x.u < y.u
    end)
    return list
end
-- The tray's first row for a list of `n`, `rows` shown of `cols` each,
-- asked for row `top`: held to what there is.
function AR.TrayTop(n, top, cols, rows)
    local last = max(0, math.ceil(n / cols) - rows)
    return max(0, min(last, plain(top) and floor(top) or 0))
end
-- Slot `i` of `card` emptied: what it held goes back to the bank.
function AR.AbilTake(a, card, i)
    if type(card) ~= "table" or AR.Find(a, card.u) ~= card or type(card.ab) ~= "table" or type(card.ab[i]) ~= "table" then return nil end
    local item = table.remove(card.ab, i)
    a.abils[#a.abils + 1] = item
    return item
end
-- Used `n` times (once, where no number is given): true when it rose a
-- level. What is over goes on to the next level.
function AR.AbilGain(item, n)
    local lv = AR.AbilLv(item)
    item.lv = lv
    if lv >= AR.ABIL_TOP then
        item.xp = 0
        return false
    end
    -- (a part of a use counts since a use is worth its `cd`: AR.ABIL_XP)
    item.xp = (plain(item.xp) and item.xp or 0) + ((plain(n) and n >= 0) and (AR.ABIL_XP and floor(n * 1000 + 0.5) / 1000 or floor(n)) or 1)
    item.xp = floor(item.xp * 1000 + 0.5) / 1000
    local rose = false
    while lv < AR.ABIL_TOP and item.xp >= AR.ABIL_NEED[lv] do
        item.xp, lv, rose = item.xp - AR.ABIL_NEED[lv], lv + 1, true
    end
    item.lv = lv
    if lv >= AR.ABIL_TOP then item.xp = 0 end
    item.xp = floor(item.xp * 1000 + 0.5) / 1000
    return rose
end
-- WHAT A CARD CAME WITH GROWS TOO (0.1.1037). The player: "regarding
-- Innate abilities - is this going to be a burden on the card rather than a
-- boon? innate abilities don't seem to have levelups, so while getting a
-- cool ability as an innate sounds good, really it sucks because then you
-- can't slot that ability and level it up to get stronger". It was so: one
-- a card came with had no level (it fought at the first, for ever), and a
-- card can't slot a second copy of what it knows. Offered, and the player:
-- "Yes, level them". So it grows by use exactly as a slotted one does
-- (AR.AbilGain, AR.ABIL_NEED; AR.Settle), and its level is KEPT ON THE
-- CARD: `card.al[d] = { d, lv, xp, own = true }`, there only once it has
-- been used. It fights at that level (AR.OfCard: `f.alv`), shows it as a
-- slotted one does ("+2", the bar of uses, "n / m to level"). It starts at the
-- first level on every tier: Claude's, as offered. It is never taken off
-- its card, and is lost with it (0.1.1039).
-- `make`: kept from now on (else nil where it has never been used).
function AR.OwnItem(card, d, make)
    if type(card) ~= "table" or not AR.ABIL[d or ""] then return nil end
    if type(card.al) ~= "table" then
        if not make then return nil end
        card.al = {}
    end
    local item = card.al[d]
    if type(item) ~= "table" then
        if not make then return nil end
        item = { lv = 1, xp = 0 }
        card.al[d] = item
    end
    item.d, item.own = d, true
    return item
end
-- (to show: the kept one, or one at its first level that is kept nowhere)
function AR.OwnShown(card, d)
    return AR.OwnItem(card, d) or { d = d, lv = 1, xp = 0, own = true }
end
-- How far an ability is to its next level: the uses it has and those it
-- takes; nothing at its last level, and for what is no ability found.
function AR.AbilUses(item)
    if type(item) ~= "table" or not AR.ABIL[item.d] or not (item.u or item.own) then return nil end
    local lv = AR.AbilLv(item)
    if lv >= AR.ABIL_TOP then return nil end
    -- (shown as xp, AR.ABIL_XP: what is kept times `per`)
    local per = AR.ABIL_XP and AR.ABIL_XP.per or 1
    return max(0, min(AR.ABIL_NEED[lv] * per, plain(item.xp) and floor(item.xp * per + 0.0001) or 0)), AR.ABIL_NEED[lv] * per
end
-- What can go into a slot of `card`, as the lines of a menu: what the bank
-- holds that the card does not know (by name, the highest level first), and
-- for a slot that holds one (`held`), taking it out.
function AR.AbilChoices(a, card, f, held)
    local out, list = {}, {}
    for _, item in ipairs(a.abils) do
        if type(item) == "table" and AR.Slottable(item.d) and (not AR.Has(f, item.d) or (held and held.d == item.d)) then list[#list + 1] = item end
    end
    table.sort(list, function(x, y)
        if x.d ~= y.d then return AR.ABIL[x.d].word < AR.ABIL[y.d].word end
        if AR.AbilLv(x) ~= AR.AbilLv(y) then return AR.AbilLv(x) > AR.AbilLv(y) end
        return x.u < y.u
    end)
    for _, item in ipairs(list) do out[#out + 1] = { key = "put:" .. item.u, label = AR.AbilWord(item) } end
    if held then out[#out + 1] = { key = "take", label = "Take out" } end
    return out
end
-- A card of the deck as a fighter: its creature (or player) at the card's
-- own level, with the rules it fights by. nil for a card whose creature the
-- book no longer knows.
function AR.OfCard(card, k)
    if type(card) ~= "table" then return nil end
    local f
    if type(card.pc) == "table" then f = AR.Friend(card.pc, k)
    elseif plain(card.id) then f = AR.Fighter(card.id, k, true, card.l, card.fa) end
    if not f then return nil end
    if f.fa and card.fa ~= f.fa then AR.FolkKeep(card, f.fa) end
    -- (the ability it was found with: its own, and the stat that goes by is
    -- one it was born with. AR.GIFT)
    local gift = AR.GiftOf(card)
    if gift then
        local ab = AR.ABIL[gift]
        if not f.keys[ab.key] then f.keys[ab.key], f.gift = true, gift end
        if AR.GIFT.school and type(f.born) == "table" then
            local st = AR.AbilStat(ab)
            local rise = (st == "int" or st == "spi") and AR.ORDINARY - f.born[st] or 0
            if rise > 0 then
                f.born[st] = AR.ORDINARY
                -- (and the others pay for it, an equal part each)
                local from = type(AR.GIFT.from) == "table" and AR.GIFT.from or {}
                for _, k in ipairs(from) do f.born[k] = max(1, f.born[k] - rise / #from) end
            end
        end
    end
    local q, tier = AR.TierOf(card)
    local lv = max(1, min(tier.cap, plain(card.lv) and floor(card.lv) or 1))
    -- (the points placed on it, and what it was found with: AR.VARY)
    local pts, vary = AR.Points(card), AR.VaryOf(card)
    if vary then
        for k, d in pairs(vary) do pts[k] = (pts[k] or 0) + d end
    end
    AR.Build(f, pts, tier.mul, lv)
    f.card, f.clv, f.u, f.q, f.pips = card, lv, card.u, q, AR.Pips(card)
    f.label = AR.Label(card)
    -- (what is slotted on it: known to it as its own is, at its own level)
    for _, item in ipairs(AR.Slotted(card, f)) do
        local key = AR.ABIL[item.d].key
        if not f.keys[key] then
            f.keys[key] = true
            f.alv, f.slot = f.alv or {}, f.slot or {}
            f.alv[item.d], f.slot[item.d] = AR.AbilLv(item), item
        end
    end
    -- (what it came with, at the level it has reached on this card)
    if type(card.al) == "table" then
        for d, item in pairs(card.al) do
            if AR.ABIL[d] and AR.Has(f, d) and not (f.slot and f.slot[d]) then
                f.alv = f.alv or {}
                f.alv[d] = AR.AbilLv(item)
            end
        end
    end
    AR.AlwaysBuild(f)
    f.rules = AR.RulesOf(card, f)
    f.asIs = AR.RuleAsIs(card) or nil
    -- (its weapon, where it has hands for one: 0.1.1027)
    if type(card.arm) == "table" and AR.ARM and AR.ARM[card.arm.k or ""] and AR.ArmFits(f) then f.arm = card.arm end
    -- (and one without hands fights with what it was born with: its tier)
    if AR.ArmFits and not AR.ArmFits(f) then f.wild = q end
    return f
end

-- How much harder than its card a blow lands in THIS fight, so that it
-- takes about AR.HITS blows to bring a fighter down whatever the levels.
-- The same for everyone in the fight, and the same in the trial fights.
-- NOT AT ALL since 0.1.1070: health is squished instead (AR.HEALTH_HITS),
-- and an attack is the damage it deals.
function AR.PaceOf(fighters)
    if AR.HEALTH_HITS then return 1 end
    local hp, atk = 0, 0
    for _, f in ipairs(fighters) do hp, atk = hp + f.hp, atk + f.atk end
    if atk <= 0 then return 1 end
    return max(1, hp / (atk * 0.775 * AR.HITS))
end
-- One fight of a party against a boss, to the end. Nothing handed in is
-- written to. A fighter's stats come into it as `atk` (Strength), `hp`
-- (Stamina), `spell` (Intellect: a Bolt's blow; none = `atk`), `heal`
-- (Spirit: what its Mend gives; none = AR.MEND of the mended one's health,
-- the rule of before the stats) and `dodge` (Agility: AR.MissAt). Fighters are numbered: the party's 1 to n, the boss n + 1.
-- A party fighter's `row` is "back" or anything else (the front).
-- Each round everyone standing acts in the order of Agility, the highest
-- first, the dice between equals; the boss strikes AR.BLOWS times: in its
-- turn, and again when all have acted. A party card uses the first of its
-- rules that holds and can be done, else it strikes (from the back without
-- reach: AR.FAR as hard). The boss hits whoever guards; else a spell of
-- its lands on anyone and a plain blow on one of the FRONT row (the back
-- row is the front once nobody in front stands), and it uses its own
-- tricks by chance. What is left on the boss (venom, plague, hex) wears
-- off by the round. With `tell` every step is set down in `events`:
--   { k = "hit" | "spell", a, t, dmg, hp, s }   { k = "miss", a, t }
--     (s: 1 where the striker's suit beats the struck one's, -1 the other
--      way round, nothing where suits do not come into it)
--   { k = "skip", a }   { k = "tick", t, dmg, hp, fx }   { k = "down", t, round }
--   { k = "stun" | "venom" | "plague" | "hex" | "bane", a, t }
--   { k = "mend", a, t, heal, hp }   { k = "guard", a }   { k = "leave", a }
--   { k = "time" }      the last round ran out with the boss standing
-- Returns { out = "win" | "loss" | "time", won, events, rounds,
--           fell = { [i] = true }, left = { [i] = true } }.
function AR.FoesOf(foe)
    if type(foe) == "table" and type(foe.list) == "table" then return foe.list end
    return { foe }
end
-- BY HAND (0.1.1020). The player: "can we make this turn-based instead of
-- what it is now? maybe that'll help with the "i have no idea what's
-- happening" part." With `choose` the fight ASKS what a card of the party
-- does when its turn has come: `choose(a, menu, def)` is handed whose turn
-- it is, everything it could do now and what its rules would pick, and
-- answers `d, t, al` (the ability, the enemy it is for, the one of the
-- party it is for). `menu` is a list of
--   { d, ok, cd = turns it still cools, foes = { enemies it can be aimed
--     at }, allies = { those of the party it can be given to } }
-- a strike first, then what the card has in the order of AR.ABILS, leaving
-- last; neither list where there is nobody to choose (itself, the whole
-- party, a whole row). An answer that can't be done is not taken: the
-- rules' pick stands. `def` = { d, t, al, r = the round }. A stunned card
-- is not asked. Without `choose` the rules decide, as ever. `tell` may be
-- the list the events are set down in (the table shows a fight by hand
-- while it is still being fought: AR.LiveStart).
-- FURTHER TURNS BY AGILITY (0.1.1059). The player: "let's also have a
-- round have an agility score based on whatever you think makes sense, but
-- to where i could go all out in buffing a card's agility and have it
-- fight twice or more in a round. ideas?" Proposed, and answered: a
-- further turn is a "plain attack", enemies get them the same way ("yes"),
-- and "cap works" (three turns a round). A ROUND'S AGILITY is the mean of
-- everyone standing as it begins. Whoever is quicker than that saves up
-- the difference, round by round, and for each whole round's Agility saved
-- takes a further turn once all have acted: 15 against 10 a second turn
-- every other round, 20 one every round, 30 two. Never more than
-- AR.HASTE.most turns a round in all, and what can't be spent is not
-- hoarded past one turn's worth. `order`: those standing, the quickest
-- first; `st[i].bank`: what it has saved; `st[i].blows`: the turns an
-- enemy of rank has anyway. Returns who takes a further turn, in the
-- order they are taken (each one's first before anyone's second), and the
-- round's Agility.
-- CLAUDE'S, against what was proposed and agreed: a boss, an elite and a
-- rare KEEP their two turns a round and can earn one more by this rule,
-- where the proposal said the rule would take the place of the two. Read
-- afterwards: a boss has ordinary Agility, so by the rule alone it would
-- attack once a round, half as often as now, and a second turn earned by
-- Agility is a plain attack with none of its tricks; and a stun and what
-- wears off an enemy are counted in its two turns. The player's to
-- overturn.
AR.HASTE = { most = 3 }
-- The round's number as the table writes it, with the round's Agility
-- beside it (its emblem and the number, a tenth where it is not whole).
function AR.RoundWords(r, ag)
    local s = "ROUND " .. tostring(r)
    if plain(ag) and ag > 0 then
        local n = floor(ag * 10 + 0.5) / 10
        s = s .. "  " .. AR.Ico("micro_stat_agi", { 0.58, 0.85, 0.42 }, 13) .. " " .. (n == floor(n) and string.format("%d", n) or string.format("%.1f", n))
    end
    return s
end
function AR.TurnsMore(order, quick, st)
    local sum = 0
    for _, i in ipairs(order) do sum = sum + quick[i] end
    local tempo = #order > 0 and sum / #order or 0
    local more, each = {}, {}
    if tempo <= 0 then return more, tempo end
    for _, i in ipairs(order) do
        local s = st[i]
        s.bank = (s.bank or 0) + max(0, quick[i] - tempo)
        local k = max(0, min(AR.HASTE.most - (s.blows or 1), floor(s.bank / tempo + 1e-9)))
        s.bank = min(tempo, s.bank - k * tempo)
        each[i] = k
    end
    for pass = 1, AR.HASTE.most do
        for _, i in ipairs(order) do
            if each[i] >= pass then more[#more + 1] = i end
        end
    end
    return more, tempo
end
-- (`pause`: asked at each round's end while both sides stand, with the
-- round; true: the party leaves, and the fight is "fled": AR.FLEE_MID)
function AR.Battle(party, boss, rng, tell, choose, pause)
    local n = #party
    local foes = AR.FoesOf(boss)
    local all = {}
    for i = 1, n do all[i] = party[i] end
    for j, f in ipairs(foes) do all[n + j] = f end
    local N = #all
    local pace = AR.PaceOf(all)
    -- (those of a pack who may come later, AR.AID: fighters from the
    -- start, away until they join; `here`: the enemies there at first)
    local here = N - n
    if AR.AID and type(boss) == "table" and type(boss.list) == "table" and type(boss.aid) == "table" then
        for _, f in ipairs(boss.aid) do all[#all + 1] = f end
        N = #all
    end
    local st, ev = {}, (type(tell) == "table" and tell) or (tell and {} or nil)
    -- (what each card's rules chose, turn by turn: AR.TRACE)
    local trace = (ev and AR.TRACE) and {} or nil
    if trace then trace.who = AR.TraceWho(all, n) end
    -- (the party's relic: AR.RELICS)
    st.relic = AR.RELICS and type(party) == "table" and type(party.relic) == "string" and AR.RELICS[party.relic] and party.relic or nil
    for i, f in ipairs(all) do st[i] = { hp = f.hp, max = f.hp, tick = 0, tickDmg = 0, weak = 0, hexed = 0, guard = 0, wary = 0, cd = {}, fx = {} } end
    -- (an enemy's `stunned` is a count of the blows it loses, a card's a
    -- yes or no; a boss strikes AR.BLOWS times a round, one of a pack once)
    for i = n + 1, N do st[i].stunned, st[i].blows = 0, AR.BlowsOf(all[i]) end
    for i = n + here + 1, N do st[i].gone, st[i].away = true, true end
    AR.KinCount(all, n, st)
    -- (what is always on: AR.PassSet, read where it counts by AR.PassOf)
    AR.PassSet(all, n, st)
    local standing, alive, fell, left, round = n, here, {}, {}, 0
    -- (a mission's wounds, 0.1.1099: a card of the party begins at `hpNow`
    -- where it has one, and one at nothing lies out the whole fight)
    for i = 1, n do
        local at = all[i].hpNow
        if plain(at) and at < st[i].hp then
            st[i].hp = max(0, floor(at))
            if st[i].hp <= 0 then st[i].dead, standing, left[i] = true, standing - 1, true end
        end
    end
    -- (every event carries whose turn it is said in and the round's number:
    -- `by`, `r`. For the table: AR.ActShow.)
    local now = {}
    local function say(e)
        if ev then
            e.by, e.r, e.tn, e.ag, e.more = now.a, now.r, now.tn, now.ag, now.more
            -- (the first thing said in a round carries the round's order:
            -- 0.1.1029, for the strip the table shows)
            if now.order then e.order, now.order = now.order, nil end
            ev[#ev + 1] = e
        end
    end
    local function out(i) return st[i].dead or st[i].gone end
    -- WHAT IS ON EACH (0.1.1029): { [fighter] = { status = turns left } } of
    -- those still standing, set on the last event said before a turn
    -- begins and on the fight's last (`e.sts`), so that the table can keep
    -- a mark on a card for as long as the thing lasts. The fight's old
    -- statuses under the names the new ones have, a stun and a guard too.
    local function snap()
        if not ev or #ev == 0 then return end
        -- (`e.amt`, 0.1.1121: what each is worth, where it has a number:
        -- { [fighter] = { status = amount } }: AR.AMOUNTS)
        local res, amt = {}, {}
        for i = 1, N do
            local s = st[i]
            if not out(i) then
                local t, u
                local function add(k, v, w)
                    if plain(v) and v > 0 then
                        t = t or {}
                        t[k] = v
                        if plain(w) and w > 0 then
                            u = u or {}
                            u[k] = w
                        end
                    end
                end
                add("poison", s.tick, s.tickDmg)
                add("weak", s.weak)
                add("blind", s.hexed)
                add("guard", s.guard)
                add("stun", s.stunned == true and 1 or s.stunned)
                for k, x in pairs(s.fx) do add(k, x.n, x.v) end
                res[i], amt[i] = t, u
            end
        end
        ev[#ev].sts = res
        ev[#ev].amt = amt
    end
    -- (rows: who stands behind, who has reach, how quick each is)
    local back, reach, quick = {}, {}, {}
    -- (weapons, 0.1.1027: what each fighter's is worth, AR.ArmIn; a fighter
    -- with none throws no dice for one, so a fight without weapons is the
    -- fight it was)
    local arm = {}
    for i = 1, N do arm[i] = AR.ArmIn and AR.ArmIn(all[i]) or false end
    for i = 1, N do back[i], reach[i] = all[i].row == "back", AR.Reach(all[i]) or (arm[i] and arm[i].reach) or false end
    for i = 1, N do
        st[i].agi0 = (AR.StatOf(all[i], "agi") or AR.ORDINARY) + (arm[i] and arm[i].quick or 0)
        quick[i] = st[i].agi0
    end
    -- (`foe`: of the enemy's side, else of the party's)
    local function frontUp(foe)
        for i = foe and n + 1 or 1, foe and N or n do
            if not out(i) and not back[i] then return true end
        end
        return false
    end
    -- (in the front row, or in the back with nobody of its side left before it)
    local function inFront(i) return not back[i] or not frontUp(i > n) end
    -- ONLY MELEE IS SOFTER FROM THE BACK (0.1.1064). The player: "i would
    -- rather ranged, spells and wands be normal damage in the back row, and
    -- only melee be reduced from back row." Until then every hit of a card
    -- without reach was, its spells too. `cast`: a spell, or an ability that
    -- reaches any enemy (what reaches is thrown or leapt, not swung:
    -- Claude's reading of "ranged"). A wand has reach now (AR.ARM.wand.far).
    local function far(a, cast) return (cast or inFront(a) or reach[a]) and 1 or AR.FAR end
    local function share(i) return st[i].hp / st[i].max end
    -- THE STATUSES (0.1.1003; AR.FX). Three of them are the fight's old
    -- ones under their old names (poison = `tick`, weak, blind = `hexed`);
    -- the rest are `fx[name] = { n = turns, v = what it is worth }`.
    local function has(i, k)
        local s = st[i]
        if k == "poison" then return s.tick > 0 elseif k == "weak" then return s.weak > 0 elseif k == "blind" then return s.hexed > 0 end
        return s.fx[k] ~= nil
    end
    local function val(i, k)
        local x = st[i].fx[k]
        return x and x.v or 0
    end
    -- (how many afflictions `i` carries; a stun is none of them)
    local function afflicted(i)
        local s = st[i]
        local c = (s.tick > 0 and 1 or 0) + (s.weak > 0 and 1 or 0) + (s.hexed > 0 and 1 or 0)
        for k in pairs(s.fx) do
            if AR.FX[k] and AR.FX[k].bad then c = c + 1 end
        end
        return c
    end
    -- (`a` puts `k` on `t`. What a card puts on itself is put on in its own
    -- turn, at whose end a turn of it goes: one more, so it lasts as said.)
    local function put(a, t, k, turns, v)
        local s = st[t]
        -- (0.1.1087: a boon is the putter's, and counted in rounds: lapse)
        local mine = AR.BY_ROUND and AR.FX[k] and not AR.FX[k].bad
        if a == t and not mine then turns = turns + 1 end
        if k == "poison" then s.tick, s.tickDmg = turns, v
        elseif k == "weak" then s.weak = turns
        elseif k == "blind" then s.hexed = turns
        else
            -- (0.1.1081: a stronger one already there stays as it is. The
            -- player, told that a second Fortune takes the first one's
            -- place: "keep the stronger".)
            local x = s.fx[k]
            if AR.FX_KEEP and x and x.v and v and x.v > v then turns = x.n else s.fx[k] = { n = turns, v = v, by = mine and a or nil, r = mine and round or nil } end
        end
        say({ k = "fx", a = a, t = t, fx = k, n = turns, v = (k == "poison" and s.tickDmg) or (s.fx[k] and s.fx[k].v) or nil })
    end
    local function wear(s)
        for k, x in pairs(s.fx) do
            if not x.by then
                x.n = x.n - 1
                if x.n <= 0 then s.fx[k] = nil end
            end
        end
    end
    -- (what `a` put, a round shorter: every boon it gave, on whoever holds
    -- it, and its own guard; not what was put in this very round)
    local lapsedAt = {}
    local function lapse(a)
        lapsedAt[a] = round
        for i = 1, N do
            for k, x in pairs(st[i].fx) do
                if x.by == a and x.r < round then
                    x.n = x.n - 1
                    if x.n <= 0 then st[i].fx[k] = nil end
                end
            end
        end
        local s = st[a]
        if AR.BY_ROUND and s.guard > 0 and (s.guardR or 0) < round then s.guard = s.guard - 1 end
    end
    -- (who a card strikes where no rule of its says whom: of the enemies it
    -- can reach, in front, or anywhere with a spell, ANY ONE, by the dice
    -- (AR.AIM, 0.1.1071). Until then: the one with the least health left,
    -- "so that the party finishes what it began", which is what a rule
    -- "Enemy: least health" is for; between equals the first.)
    local function aim(spell)
        local t, list = nil, AR.AIM ~= "weak" and {} or nil
        for i = n + 1, N do
            if not out(i) and (spell or inFront(i)) then
                if list then list[#list + 1] = i
                elseif not t or st[i].hp < st[t].hp then t = i end
            end
        end
        if list and #list > 0 then t = list[min(#list, floor(rng() * #list) + 1)] end
        return t
    end
    -- (suits: how a's stands against t's, and what its blows are worth)
    local function stands(a, t) return AR.Stands(all[a].suit, all[t].suit) end
    local function edge(a, t) return 1 + AR.EDGE * stands(a, t) end
    -- (kinds: what `school` comes to on t, AR.KIND_VS; `st.sch` is the
    -- school of what is being done)
    local function vs(t, school)
        if not AR.KIND_VS or not school then return 1, 0 end
        return AR.KindVs(AR.KinOf(all[t]), school, t <= n and st.relic or nil)
    end
    local function drop(i)
        -- (the Collar: the first of the party to fall stands again, once)
        if i <= n and st.relic == "collar" and not st.stood then
            st.stood = true
            st[i].hp = max(1, floor(st[i].max * AR.RELICS.collar.up))
            say({ k = "stand", t = i, hp = st[i].hp })
            return
        end
        st[i].hp, st[i].dead = 0, true
        if i <= n then
            standing = standing - 1
            fell[i] = true
        else
            alive = alive - 1
            -- (the Banner: every enemy down, the party's attacks harder)
            if st.relic == "banner" then
                for j = 1, n do st[j].zeal = min(AR.RELICS.banner.most, (st[j].zeal or 0) + AR.RELICS.banner.by) end
            end
        end
        say({ k = "down", t = i, round = round })
    end
    -- Whether a rule of a's fits, and WHOM it found: an enemy, one of the
    -- party, both or nobody ("always"). `spell`: for an action that reaches
    -- any enemy; else those a blow can reach. `w2`: its second condition
    -- (AND, 0.1.1064; see AR.WHEN_SIDE): both must hold, and two that look
    -- at the party (or two at the enemy) must hold of the SAME one.
    -- (0.1.1081, A RULE IS "USE THIS, ON WHOM, WHEN": what a condition asks,
    -- of `i`; `a`: the card that acts)
    local function holds(c, i, a)
        local t, v, s = c.t, c.v, st[i]
        if t == "hp" then
            local x = share(i)
            if v == "lt25" then return x < AR.NEAR_DEATH elseif v == "ge50" then return x >= 0.5 end
            return x < 0.5
        elseif t == "has" or t == "lacks" then
            local y = false
            if v == "bad" then y = afflicted(i) > 0
            elseif v == "good" then
                for k in pairs(s.fx) do
                    if AR.FX[k] and not AR.FX[k].bad then y = true end
                end
            else y = has(i, v) end
            return (t == "has") == (y and true or false)
        elseif t == "guard" then return s.guard > 0
        elseif t == "row" then return (v == "back") == (back[i] and true or false)
        elseif t == "cool" then
            local k = 0
            for _, x in pairs(s.cd or {}) do
                if x > 0 then k = k + 1 end
            end
            return k >= v
        elseif t == "stun" then return s.stunned == true or (type(s.stunned) == "number" and s.stunned > 0)
        elseif t == "other" then return i ~= a end
        return false
    end
    -- (every condition of `r` that asks of `who` holds of `i`)
    local function meets(r, who, i, a)
        for _, c in ipairs(r.c) do
            if c.s == who and not holds(c, i, a) then return false end
        end
        return true
    end
    -- (the conditions that ask of anyone but the target: each a yes or no;
    -- those of "an ally", "anyone" or "an enemy" must hold of the same one)
    local function gates(r, a)
        local c = r.c
        for k = 1, #c do
            local s, first = c[k].s, true
            for j = 1, k - 1 do
                if c[j].s == s then first = false end
            end
            if s ~= "t" and first then
                if s == "me" then
                    if not meets(r, s, a, a) then return false end
                elseif s == "all" or s == "foes" then
                    for j = k, #c do
                        if c[j].s == s then
                            if s == "all" and c[j].t == "cool" then
                                if AR.Cooling(st, n) < c[j].v then return false end
                            else
                                for i = s == "all" and 1 or n + 1, s == "all" and n or N do
                                    if not out(i) and not holds(c[j], i, a) then return false end
                                end
                            end
                        end
                    end
                else
                    local found = false
                    for i = s == "foe" and n + 1 or 1, s == "foe" and N or n do
                        if not found and not out(i) and not (s == "ally" and i == a) and meets(r, s, i, a) then found = true end
                    end
                    if not found then return false end
                end
            end
        end
        return true
    end
    -- (what a's ability `d` is worth for its level: a slotted one's)
    local used = {}
    local function power(a, d)
        local lv = all[a].alv and all[a].alv[d]
        return lv and AR.AbilPower(lv) or 1
    end
    -- (`t`: the enemy the action would land on)
    -- A DATA ABILITY (`ab.art`; AR.ARTS): whether it is of use to `i` of
    -- the party now, and whom of the party it is for: the one its rule
    -- found if it is of use to that one, else the worst off of those it is
    -- of use to (`pick = "strong"`: the one who hits hardest).
    -- (`a`: who does it; its own wait for this very ability is not one to shorten)
    local function helps(ab, i, a)
        if out(i) then return false end
        local s = st[i]
        if ab.heal and s.hp < s.max then return true end
        if ab.cleanse and (afflicted(i) > 0 or s.stunned == true) then return true end
        if ab.cool then
            for k, v in pairs(s.cd) do
                if v > 0 and not (i == a and k == ab.key) then return true end
            end
        end
        for _, o in ipairs(ab.on or {}) do
            if not has(i, o[1]) then return true end
        end
        return false
    end
    local function whom(a, ab, al)
        if ab.to == "self" then return helps(ab, a, a) and a or nil end
        if al and helps(ab, al, a) then return al end
        local t
        for i = 1, n do
            if helps(ab, i, a) then
                if not t then t = i
                elseif ab.pick == "strong" then
                    if all[i].atk > all[t].atk then t = i end
                elseif share(i) < share(t) then t = i end
            end
        end
        return t
    end
    local function inReach(ab)
        local list = {}
        for i = n + 1, N do
            if not out(i) and (ab.spell or ab.reach or inFront(i)) then list[#list + 1] = i end
        end
        return list
    end
    -- (an affliction with no blow to it is not thrown at one who carries
    -- it already; a blow is a blow whatever it leaves)
    local function fresh(ab, t)
        if ab.hit or ab.stun or not ab.on then return true end
        for _, o in ipairs(ab.on) do
            if not has(t, o[1]) then return true end
        end
        return false
    end
    local function artUsable(a, ab, t, al)
        local to = ab.to or "foe"
        if ab.guard and not (st[a].guard == 0 and inFront(a) and not AR.Guarded(st, n, a)) then return false end
        if to == "foe" then
            if not t then return false end
            local him = st[t]
            if ab.stun and (him.wary > 0 or him.stunned > 0) then return false end
            if ab.burst and not (ab.burst == "any" and (him.tick > 0 or him.fx.burn or him.fx.bleed or him.fx.rot) or has(t, ab.burst)) then return false end
            return fresh(ab, t)
        elseif to == "foes" then
            for _, i in ipairs(inReach(ab)) do
                if fresh(ab, i) then return true end
            end
            return false
        elseif to == "party" then
            for i = 1, n do
                if helps(ab, i, a) then return true end
            end
            return false
        end
        if ab.guard and not ab.on and not ab.heal then return true end
        return whom(a, ab, al) ~= nil
    end
    local function usable(a, d, t, al)
        if d == "strike" or d == "withdraw" then return true end
        if not AR.ABIL[d] or not AR.Has(all[a], d) or (st[a].cd[d] or 0) > 0 then return false end
        if AR.ABIL[d].art then return artUsable(a, AR.ABIL[d], t, al) end
        local him = st[t]
        if d == "mend" then
            for i = 1, n do
                if not out(i) and st[i].hp < st[i].max then return true end
            end
            return false
        elseif d == "guard" then return st[a].guard == 0 and inFront(a) and not AR.Guarded(st, n, a)
        elseif d == "stun" then return him.wary == 0 and him.stunned == 0
        elseif d == "venom" or d == "bane" then return him.tick == 0
        elseif d == "plague" then return him.weak == 0
        elseif d == "hex" then return him.hexed == 0 end
        return true
    end
    -- (rule `r` of `a`, in the new form: whether it fits now, and whom it
    -- found: the enemy, or the one of the party. `near`: whom a plain
    -- attack of this turn goes for where nothing says whom.)
    local function rule(a, r, near)
        local d = r.d
        if d ~= "strike" and d ~= "withdraw" and (not AR.ABIL[d] or not AR.Has(all[a], d) or (st[a].cd[d] or 0) > 0) then return false end
        if not gates(r, a) then return false end
        local kind, to = AR.Aims(d), AR.PickOf(r)
        if kind == "foe" then
            local ab = AR.ABIL[d]
            -- (`wide`: it reaches any enemy, not the front row alone. `far`:
            -- and with nobody said it goes for any of them, as a spell and
            -- a shot do; a blow that reaches goes for the front row first,
            -- as it did before 0.1.1081.)
            local far = d == "bolt" or (ab.art and ab.spell) or (d == "strike" and arm[a] and arm[a].shot) or false
            local wide = far or (ab.art and ab.reach) or false
            local any = to == "any"
            local t, best, list, isNear
            for pass = (any and wide and not far) and 1 or 2, 2 do
                for i = n + 1, N do
                    if not out(i) and (pass == 2 and wide or inFront(i)) and usable(a, d, i, nil) and meets(r, "t", i, a) then
                        if any and AR.AIM ~= "weak" then
                            list = list or {}
                            list[#list + 1] = i
                            if i == near and not far then isNear = true end
                        else
                            local v = (to == "strong" and st[i].hp) or (to == "hard" and all[i].atk) or -st[i].hp
                            if not best or v > best then t, best = i, v end
                        end
                    end
                end
                if t or list then break end
            end
            -- (any of them, by the dice: the one this turn's plain attack
            -- had drawn where that is one of them)
            if list then t = isNear and near or list[min(#list, floor(rng() * #list) + 1)] end
            if not t then return false end
            return true, t, nil
        elseif kind == "ally" then
            local ab = AR.ABIL[d]
            local t, best
            for i = 1, n do
                if (to ~= "self" or i == a) and ((ab.art and helps(ab, i, a)) or (not ab.art and not out(i) and st[i].hp < st[i].max)) and meets(r, "t", i, a) then
                    local v = (to == "hard" and all[i].atk) or (to == "strong" and st[i].hp) or -share(i)
                    if not best or v > best then t, best = i, v end
                end
            end
            if not t or not usable(a, d, near, t) then return false end
            return true, nil, t
        end
        if not usable(a, d, near, nil) then return false end
        return true, nil, nil
    end
    -- (BY HAND: everything `a` could do now, for the asking)
    local function options(a)
        local A, me, list, front = all[a], st[a], {}, {}
        for i = n + 1, N do
            if not out(i) and inFront(i) then front[#front + 1] = i end
        end
        -- (a Strike with what shoots or is thrown: any enemy standing)
        if arm[a] and arm[a].shot then
            front = {}
            for i = n + 1, N do
                if not out(i) then front[#front + 1] = i end
            end
        end
        list[1] = { d = "strike", ok = #front > 0, foes = front }
        for _, d in ipairs(AR.Acts(A)) do
            local ab = AR.ABIL[d]
            local o = { d = d, ok = false }
            local cooling = me.cd[d] or 0
            if cooling > 0 then
                o.cd = cooling
            else
                local to = ab.art and (ab.to or "foe") or (d == "mend" and "ally" or (d == "guard" and "self" or "foe"))
                if to == "foe" then
                    local wide = d == "bolt" or (ab.art and (ab.spell or ab.reach))
                    o.foes = {}
                    for i = n + 1, N do
                        if not out(i) and (wide or inFront(i)) and usable(a, d, i, nil) then o.foes[#o.foes + 1] = i end
                    end
                    o.ok = #o.foes > 0
                elseif to == "ally" then
                    o.allies = {}
                    for i = 1, n do
                        if (ab.art and helps(ab, i, a)) or (not ab.art and not out(i) and st[i].hp < st[i].max) then o.allies[#o.allies + 1] = i end
                    end
                    o.ok = #o.allies > 0
                else
                    o.ok = usable(a, d, nil, nil) and true or false
                end
            end
            list[#list + 1] = o
        end
        list[#list + 1] = { d = "withdraw", ok = true }
        return list
    end
    -- a blow of a's on t: true when it landed and t still stands
    -- (`sure`: a blow that can't miss. `doing`: the data ability the blow
    -- is part of, said with it. Also returned: what it took, nothing for
    -- a miss. Might, a mark and a ward make it harder or softer; a shield
    -- takes it first; thorns give a share of it back.)
    local doing
    -- (`base`: the blow is of this much and not of its Attack at the
    -- fight's pace: an ability fed by Stamina, a share of its health.
    -- A weapon's share is not in such a one.)
    -- (how hard: everything on the hit but its throw, `dice`; apart since
    -- 0.1.1112, so that an attack that missed can be valued, AR.CREDIT)
    -- (`own`: the blow is of this much at the fight's pace and not of its
    -- Attack: an Attack with a caster's weapon, of its Spell Base, AR.ARCANE.
    -- Everything else of an attack holds for it.)
    local function force(a, t, spell, soft, base, dice, own)
        local A, me = all[a], st[a]
        local m = max(0.1, 1 + val(a, "might") + AR.PassOf(st, a, "might", t) + (spell and AR.PassOf(st, a, "spell", t) or 0)) * (1 + val(t, "mark"))
            * (1 - min(0.9, val(t, "ward") + AR.PassOf(st, t, "ward", a))) * (base and 1 or (arm[a] and (spell and arm[a].spell or arm[a].atk) or 1))
        local raw = (base or own or (spell and A.spell or A.atk)) * dice * (base and 1 or pace) * (spell and 1.6 or 1) * (me.weak > 0 and 0.7 or 1) * (soft or 1) * edge(a, t) * m * (vs(t, st.sch))
        -- (always on: its attacks add a share of its own health)
        local hf = (not spell and not base) and AR.PassOf(st, a, "heft", t) or 0
        if hf > 0 then raw = raw + me.max * hf * dice * (me.weak > 0 and 0.7 or 1) * (soft or 1) * edge(a, t) * m end
        -- (a boss enraged: AR.ENRAGE)
        if me.rage then raw = raw * me.rage end
        -- (the party's Banner: AR.RELICS)
        if me.zeal then raw = raw * (1 + me.zeal) end
        return raw
    end
    -- (`gc`: the cut of the Guard that is in `soft`, for the report)
    local function blow(a, t, spell, soft, sure, base, gc, own)
        local me, him = st[a], st[t]
        if not spell and not sure and rng() < AR.MissAt(all[t], me.hexed > 0) + val(t, "blur") + (arm[t] and arm[t].dodge or 0)
            + AR.PassOf(st, t, "blur", a) + AR.PassOf(st, t, "agi", a) * AR.DODGE_PT - AR.PassOf(st, a, "aim", t) then
            local e = { k = "miss", a = a, t = t, d = doing }
            if ev and AR.CREDIT and a > n and t <= n then
                e.cr = AR.MissCredit(st, n, a, t, all[t], max(1, floor(force(a, t, spell, soft, base, AR.CREDIT.dice, own))), arm[t] and arm[t].dodge or 0)
            end
            say(e)
            return false
        end
        local dmg = max(1, floor(force(a, t, spell, soft, base, 0.55 + 0.45 * rng(), own)))
        local full, hb = dmg, max(0, him.hp) + (him.fx.shield and him.fx.shield.v or 0)
        local sh, soak = him.fx.shield, nil
        if sh then
            soak = min(dmg, sh.v)
            dmg, sh.v = dmg - soak, sh.v - soak
            if sh.v <= 0 then him.fx.shield = nil end
        end
        him.hp = him.hp - dmg
        local s = stands(a, t)
        local e = { k = spell and "spell" or "hit", a = a, t = t, dmg = dmg, hp = max(0, him.hp), s = s ~= 0 and s or nil, d = doing, soak = soak }
        -- (kinds: `kv` which way its school went on the one hit, `sc` that
        -- school; `up`: the suits and the kind together)
        if AR.KIND_VS then
            local km, kv = vs(t, st.sch)
            local net = edge(a, t) * km
            if kv ~= 0 then e.kv, e.sc = kv, st.sch end
            e.up = (net > 1 + AR.KIND_VS.even and 1) or (net < 1 - AR.KIND_VS.even and -1) or 0
        end
        if ev and AR.CREDIT then e.cr = AR.HitCredit(st, n, a, t, spell and true or false, dmg, full, hb, gc) end
        say(e)
        local dead = him.hp <= 0
        if dead then drop(t) end
        -- (always on: a share of what it dealt, back as health)
        if dmg > 0 and me.any and not out(a) and me.hp < me.max then
            local lc = AR.PassOf(st, a, "leech", t)
            if lc > 0 then
                local heal = min(me.max - me.hp, max(1, floor(dmg * lc)))
                me.hp = me.hp + heal
                say({ k = "mend", a = a, t = a, heal = heal, hp = me.hp })
            end
        end
        local th = val(t, "thorns") + AR.PassOf(st, t, "thorns", a)
        if th > 0 and dmg > 0 and not spell and not out(a) then
            local ret = max(1, floor(dmg * th))
            me.hp = me.hp - ret
            say({ k = "tick", t = a, dmg = ret, hp = max(0, me.hp), fx = "thorns", src = t })
            if me.hp <= 0 then drop(a) end
        end
        return not dead and not out(a), dmg
    end
    -- What a status is worth, put by `a` on `t` with the ability `ab` at
    -- `pw` (its level): a hurt by the round from the striker's attack (a
    -- spell's from its Intellect), a healing or a shield from what its
    -- Mend gives, the rest a share.
    local function worth(a, t, k, v, ab, pw)
        local fx = AR.FX[k]
        if fx.dot then return max(1, floor((ab.spell and all[a].spell or all[a].atk) * pace * v * edge(a, t) * far(a, ab.spell or ab.reach) * pw * (vs(t, ab.school)))) end
        -- (AR.REGEN: what is recovered by the round is kept as it is)
        local exact = k == "regen" and AR.REGEN and AR.REGEN.frac
        if (k == "regen" or k == "shield") and ab.sta then
            local x = st[a].max * v * pw * (1 + AR.PassOf(st, a, "heal"))
            return exact and x or max(1, floor(x + 0.5))
        end
        if k == "regen" or k == "shield" then
            local x = (all[a].heal or floor(st[t].max * AR.MEND)) * v * pw * (arm[a] and arm[a].spell or 1) * (1 + AR.PassOf(st, a, "heal"))
            return exact and x or max(1, floor(x + 0.5))
        end
        if fx.cap then return min(fx.cap, v * pw) end
        return fx.scales and v * pw or v
    end
    -- A DATA ABILITY DONE. `tgt`: the enemy it goes for; `al`: the one of
    -- the party its rule found.
    local function perform(a, d, ab, tgt, al)
        local A, me = all[a], st[a]
        local pw = power(a, d) * AR.KinPower(ab, me.kin)
        -- (what it does besides from a level on: AR.LEVEL_FX)
        local grown = AR.GrowOf(ab, (A.alv and A.alv[d]) or 1)
        local to = ab.to or "foe"
        doing = d
        st.sch = ab.school
        if ab.cost then
            local pay = min(me.hp - 1, max(1, floor(me.max * ab.cost)))
            if pay > 0 then
                me.hp = me.hp - pay
                say({ k = "pay", a = a, d = d, dmg = pay, hp = me.hp })
            end
        end
        if to == "foe" or to == "foes" then
            local list = to == "foes" and inReach(ab) or { tgt or aim(ab.spell) }
            if not ab.hit then say({ k = "use", a = a, d = d }) end
            for _, t in ipairs(list) do
                if out(a) then break end
                local him = st[t]
                -- (what lingers on it, ended and dealt at once)
                if ab.burst and not out(t) then
                    local left = 0
                    if (ab.burst == "any" or ab.burst == "poison") and him.tick > 0 then left, him.tick = left + him.tick * him.tickDmg, 0 end
                    for _, k in ipairs(AR.DOTS) do
                        local x = him.fx[k]
                        if x and (ab.burst == "any" or ab.burst == k) then left, him.fx[k] = left + x.n * x.v, nil end
                    end
                    if left > 0 then
                        local dmg = max(1, floor(left * (ab.burstX or 1) * pw))
                        him.hp = him.hp - dmg
                        say({ k = "tick", t = t, dmg = dmg, hp = max(0, him.hp), fx = ab.burst ~= "any" and ab.burst or nil, src = a })
                        if him.hp <= 0 then drop(t) end
                    end
                end
                local landed, total = not out(t), 0
                if ab.hit and not out(t) then
                    local m = ab.hit * far(a, ab.spell or ab.reach) * pw
                    if ab.low and share(t) < ab.low[1] then m = m * ab.low[2] end
                    if ab.high and share(t) >= ab.high[1] then m = m * ab.high[2] end
                    if ab.per then m = m * (1 + ab.per * afflicted(t)) end
                    if ab.fury then m = m * (1 + ab.fury * (1 - share(a))) end
                    landed = false
                    for _ = 1, ab.hits or 1 do
                        if out(t) or out(a) then break end
                        local _, dmg = blow(a, t, ab.spell, m, ab.sure, ab.sta and me.max or nil)
                        if dmg then landed, total = true, total + dmg end
                    end
                    landed = landed and not out(t)
                    if ab.drain and total > 0 and not out(a) and me.hp < me.max then
                        local heal = min(me.max - me.hp, max(1, floor(total * ab.drain * pw)))
                        me.hp = me.hp + heal
                        say({ k = "mend", a = a, t = a, heal = heal, hp = me.hp })
                    end
                end
                if landed and not out(a) then
                    if ab.stun and him.wary == 0 and him.stunned == 0 then
                        him.stunned, him.wary = him.blows * ab.stun, AR.WARY
                        say({ k = "stun", a = a, t = t, n = him.stunned == true and 1 or him.stunned })
                    end
                    for _, o in ipairs(ab.on or {}) do put(a, t, o[1], o[2], worth(a, t, o[1], o[3], ab, pw)) end
                    for _, o in ipairs(grown and grown.on or {}) do put(a, t, o[1], o[2], worth(a, t, o[1], o[3], ab, pw)) end
                end
            end
        else
            local list = {}
            if to == "party" then
                for i = 1, n do
                    if not out(i) then list[#list + 1] = i end
                end
            else
                list[1] = whom(a, ab, al) or (to == "self" and a or nil)
            end
            say({ k = "use", a = a, d = d })
            for _, t in ipairs(list) do
                local s = st[t]
                if ab.heal and s.hp < s.max then
                    local heal = min(s.max - s.hp, max(1, floor((ab.sta and me.max or (A.heal or floor(s.max * AR.MEND))) * ab.heal * pw * (ab.sta and 1 or (arm[a] and arm[a].spell or 1)) * (1 + AR.PassOf(st, a, "heal")) + 0.5)))
                    s.hp = s.hp + heal
                    say({ k = "mend", a = a, t = t, heal = heal, hp = s.hp })
                end
                if ab.cleanse and (afflicted(t) > 0 or s.stunned == true) then
                    -- (what was still to come of its hurts: the report's)
                    local saved = (ev and AR.CREDIT and a <= n and t <= n) and AR.DotsLeft(s) or 0
                    s.tick, s.weak, s.hexed = 0, 0, 0
                    if s.stunned == true then s.stunned = false end
                    for k in pairs(s.fx) do
                        if AR.FX[k] and AR.FX[k].bad then s.fx[k] = nil end
                    end
                    say({ k = "cleanse", a = a, t = t, saved = saved > 0 and saved or nil })
                end
                if ab.cool then
                    local cut, left = false, {}
                    for k, v in pairs(s.cd) do
                        if not (t == a and k == d) then
                            if v > 0 then cut = true end
                            s.cd[k] = max(0, v - ab.cool)
                        end
                        left[k] = s.cd[k]
                    end
                    -- (said only where something was cooling: 0.1.1045)
                    if cut then say({ k = "cool", a = a, t = t, n = ab.cool, cds = left }) end
                end
                for _, o in ipairs(ab.on or {}) do put(a, t, o[1], o[2], worth(a, t, o[1], o[3], ab, pw)) end
                for _, o in ipairs(grown and grown.on or {}) do put(a, t, o[1], o[2], worth(a, t, o[1], o[3], ab, pw)) end
            end
            if ab.guard then
                me.guard = AR.BY_ROUND and ab.guard[1] or ab.guard[3] or 4
                me.guardR = round
                me.cut = min(0.9, ab.guard[2] * pw)
                say({ k = "guard", a = a, n = me.guard })
            end
        end
        -- (what it leaves on the one who did it)
        if not out(a) then
            for _, o in ipairs(ab.me or {}) do put(a, a, o[1], o[2], worth(a, a, o[1], o[3], ab, 1)) end
            for _, o in ipairs(grown and grown.me or {}) do put(a, a, o[1], o[2], worth(a, a, o[1], o[3], ab, pw)) end
        end
        doing = nil
        st.sch = nil
    end
    while standing > 0 and alive > 0 and round < AR.ROUNDS do
        round = round + 1
        now.r = round
        -- (one more of a pack joins: AR.AID)
        local came, fresh
        if AR.AID and round >= AR.AID.from and type(boss) == "table" and type(boss.list) == "table" then
            for i = n + 1, N do
                if st[i].away then
                    came, fresh = i, true
                    break
                end
            end
            if not came then
                for i = n + 1, N do
                    if st[i].dead then
                        came = i
                        break
                    end
                end
            end
            if came then
                local s = st[came]
                s.away, s.gone, s.dead = nil, nil, nil
                s.hp, s.tick, s.tickDmg, s.weak, s.hexed, s.guard, s.wary, s.cd, s.fx, s.stunned = s.max, 0, 0, 0, 0, 0, 0, {}, {}, 0
                alive = alive + 1
                AR.KinCount(all, n, st)
            end
        end
        -- (the round's order: by Agility, the dice between equals; a
        -- boss's further blows come when all have acted)
        local order, dice, acted = {}, {}, {}
        for i = 1, N do
            if st[i].any then quick[i] = st[i].agi0 + AR.PassOf(st, i, "agi") end
        end
        for i = 1, N do
            if not out(i) then order[#order + 1], dice[i] = i, rng() end
        end
        table.sort(order, function(x, y)
            -- (the Compass: in round 1 the party before any enemy)
            if round == 1 and st.relic == "compass" and (x <= n) ~= (y <= n) then return x <= n end
            if quick[x] ~= quick[y] then return quick[x] > quick[y] end
            return dice[x] < dice[y]
        end)
        local standingNow = {}
        for i, x in ipairs(order) do standingNow[i] = x end
        for i = n + 1, N do
            if not out(i) then
                for _ = 2, st[i].blows do order[#order + 1] = i end
            end
        end
        -- (and the further turns by Agility, last: AR.TurnsMore)
        local main = #order
        local further, tempo = AR.TurnsMore(standingNow, quick, st)
        for _, i in ipairs(further) do order[#order + 1] = i end
        now.order, now.ag = order, tempo
        -- (a boss alone enrages: AR.ENRAGE; said the round it begins)
        if AR.ENRAGE and round >= AR.ENRAGE.from and type(boss) == "table" and type(boss.list) ~= "table" then
            for i = n + 1, N do st[i].rage = 1 + AR.ENRAGE.by * (round - AR.ENRAGE.from + 1) end
            if round == AR.ENRAGE.from then
                now.a, now.more = nil, nil
                say({ k = "rage", t = n + 1 })
            end
        end
        if came then
            now.a, now.more = nil, nil
            say({ k = "join", t = came, hp = st[came].hp, f = fresh and all[came] or nil })
        end
        for at, a in ipairs(order) do
            if standing <= 0 or alive <= 0 then break end
            snap()
            local more = at > main
            now.a, now.tn, now.more = a, (now.tn or 0) + 1, more or nil
            local A, me = all[a], st[a]
            local foe = a > n
            -- (what wears off an enemy does so once a round: a poison bites
            -- at its first blow of the round, the rest goes after its last;
            -- nothing bites or wears off in a further turn)
            local again = more or (foe and (acted[a] or 0) > 0)
            if foe then acted[a] = (acted[a] or 0) + 1 end
            local last = foe and not more and acted[a] >= me.blows
            if not again then
                me.turns = me.turns + 1
                if me.pas and not out(a) then
                    for _, p in ipairs(me.pas) do
                        local o = p.e[2]
                        if p.e[1] == "open" and me.turns == 1 then put(a, a, o[1], o[2], worth(a, a, o[1], o[3], AR.ABIL[p.d], p.pw)) end
                    end
                end
            end
            if not out(a) and me.tick > 0 and not again then
                me.tick = me.tick - 1
                me.hp = me.hp - me.tickDmg
                say({ k = "tick", t = a, dmg = me.tickDmg, hp = max(0, me.hp), fx = "poison" })
                if me.hp <= 0 then drop(a) end
            end
            if not again and next(me.fx) then
                for _, k in ipairs(AR.DOTS) do
                    local x = me.fx[k]
                    if x and not out(a) then
                        me.hp = me.hp - x.v
                        say({ k = "tick", t = a, dmg = x.v, hp = max(0, me.hp), fx = k })
                        if me.hp <= 0 then drop(a) end
                    end
                end
                local rg = me.fx.regen
                if rg and not out(a) and me.hp < me.max then
                    -- (AR.REGEN: the whole part now, the rest kept; nothing
                    -- is put by while it is whole)
                    local heal = min(me.max - me.hp, (AR.REGEN and AR.REGEN.frac) and AR.RegenStep(me, rg.v) or rg.v)
                    if heal > 0 then
                        me.hp = me.hp + heal
                        say({ k = "regen", t = a, heal = heal, hp = me.hp })
                    end
                end
            end
            if not again and me.any and not out(a) and me.hp < me.max then
                local rg = AR.PassOf(st, a, "regen")
                if rg > 0 then
                    local heal = min(me.max - me.hp, (AR.REGEN and AR.REGEN.frac and AR.REGEN.always) and AR.RegenStep(me, me.max * rg) or max(1, floor(me.max * rg)))
                    if heal > 0 then
                        me.hp = me.hp + heal
                        say({ k = "regen", t = a, heal = heal, hp = me.hp })
                    end
                end
            end
            if not out(a) and standing > 0 and alive > 0 then
                if foe and me.wary > 0 and not again then me.wary = me.wary - 1 end
                -- (`left`: the turns it will still lose)
                -- (A FURTHER TURN is not taken by one that is stunned or
                -- lost its turn this round, and costs it nothing)
                if more and (me.lost == round or (foe and me.stunned > 0) or (not foe and me.stunned)) then
                elseif foe and me.stunned > 0 then
                    me.stunned, me.lost = me.stunned - 1, round
                    say({ k = "skip", a = a, left = me.stunned })
                elseif not foe and me.stunned then
                    me.stunned, me.lost = false, round
                    say({ k = "skip", a = a, left = 0 })
                elseif foe then
                    -- (a further turn: a plain attack, no spell, no tricks)
                    local spell = not more and A.keys.sorcery and not me.fx.seal and rng() < AR.CAST
                    local t
                    for i = 1, n do
                        if not out(i) and st[i].guard > 0 then t = i break end
                    end
                    if not t then
                        local targets = {}
                        for i = 1, n do
                            if not out(i) and (spell or inFront(i)) then targets[#targets + 1] = i end
                        end
                        t = targets[1 + floor(rng() * #targets)]
                    end
                    local him = st[t]
                    -- (its spell is a Bolt: of that school, AR.KIND_VS)
                    st.sch = spell and AR.SchoolOf("bolt") or nil
                    local hitOk = blow(a, t, spell, (him.guard > 0 and (1 - (him.cut or AR.GUARD)) or 1) * far(a, spell), nil, nil, him.guard > 0 and (him.cut or AR.GUARD) or nil)
                    st.sch = nil
                    if hitOk and not me.fx.seal and not more then
                        if A.keys.stun and not him.stunned and rng() < AR.STUN / me.blows and not AR.Shrugs(st, t, rng) then
                            him.stunned = true
                            say({ k = "stun", a = a, t = t, n = him.stunned == true and 1 or him.stunned })
                        end
                        if (A.keys.venom or A.keys.bane) and him.tick == 0 and rng() < AR.TAINT / me.blows and not AR.Shrugs(st, t, rng) then
                            him.tick = A.keys.venom and 3 or 2
                            him.tickDmg = max(1, floor(A.atk * pace * (A.keys.venom and 0.25 or 0.2) * edge(a, t) * (vs(t, AR.SchoolOf(A.keys.venom and "venom" or "bane")))))
                            say({ k = A.keys.venom and "venom" or "bane", a = a, t = t, n = him.tick, v = him.tickDmg })
                        end
                        if A.keys.plague and him.weak == 0 and rng() < AR.TAINT / me.blows and not AR.Shrugs(st, t, rng) then
                            him.weak = 3
                            say({ k = "plague", a = a, t = t, n = him.weak })
                        end
                        if A.keys.hex and him.hexed == 0 and rng() < AR.TAINT / me.blows and not AR.Shrugs(st, t, rng) then
                            him.hexed = 3
                            say({ k = "hex", a = a, t = t, n = him.hexed })
                        end
                    end
                    -- (until 0.1.1087 a guard was a number of the enemy's attacks)
                    if not AR.BY_ROUND then
                        for i = 1, n do
                            if st[i].guard > 0 then st[i].guard = st[i].guard - 1 end
                        end
                    end
                    if last then
                        if me.weak > 0 then me.weak = me.weak - 1 end
                        if me.hexed > 0 then me.hexed = me.hexed - 1 end
                        wear(me)
                    end
                else
                    -- (a card's further turn: an Attack where its Attack rules
                    -- send it; nothing cools, nothing is asked, nothing wears off)
                    if not more then
                        for d, v in pairs(me.cd) do
                            if v > 0 then me.cd[d] = v - 1 end
                        end
                    end
                    -- (`tgt`: the enemy the rule's action goes for; `ally`:
                    -- the one of the party the rule found)
                    local act, tgt, ally = "strike", nil, nil
                    local near = aim(false)
                    -- (0.1.1032, AR.RuleOrder written out: abilities first, then
                    -- the Strike rules; a fighter `asIs`: once through, as listed)
                    local found, ri = false, 0
                    for pass = 1, (A.asIs and 1 or 2) do
                        for ri0, r0 in ipairs(A.rules or {}) do
                            -- (a rule in the old form is read into the new)
                            local r = (type(r0) == "table" and r0.w == nil and type(r0.c) == "table") and r0 or AR.RuleNew(r0)
                            if r and (A.asIs or ((r.d == "strike") == (pass == 2))) and (not more or r.d == "strike") then
                                local fits, foeAt, al = rule(a, r, near)
                                if fits then
                                    act, tgt, ally = r.d, foeAt, al
                                    found, ri = true, ri0
                                    break
                                end
                            end
                        end
                        if found then break end
                    end
                    -- (BY HAND: asked; what can't be done is not taken)
                    if choose and not more then
                        local menu = options(a)
                        local rab = AR.ABIL[act]
                        -- (`order`, `tn`: the round's order and the turn's number,
                        -- for the strip the table shows while it asks: 0.1.1029)
                        local def = { d = act, t = tgt, al = ally, r = round, order = order, tn = now.tn, ag = now.ag }
                        for _, o in ipairs(menu) do
                            if o.d == act then
                                if o.foes and not def.t then def.t = ((act == "bolt" or (rab and rab.art and rab.spell) or (act == "strike" and arm[a] and arm[a].shot)) and aim(true)) or near end
                                if o.allies and not def.al then def.al = (rab and rab.art and whom(a, rab, nil)) or o.allies[1] end
                            end
                        end
                        local d, t, al = choose(a, menu, def)
                        for _, o in ipairs(menu) do
                            if o.d == d and o.ok then
                                local fits = true
                                if o.foes then
                                    fits, al = false, nil
                                    for _, i in ipairs(o.foes) do if i == t then fits = true end end
                                elseif o.allies then
                                    fits, t = false, nil
                                    for _, i in ipairs(o.allies) do if i == al then fits = true end end
                                else
                                    t, al = nil, nil
                                end
                                if fits then
                                    if d ~= def.d or t ~= def.t or al ~= def.al then ri = -1 end
                                    act, tgt, ally = d, t, al
                                end
                                break
                            end
                        end
                    end
                    if trace and a <= n then AR.TraceTurn(trace, round, a, ri, act, tgt, ally, near, st, n, N, more) end
                    local ab = AR.ABIL[act]
                    if ab and ab.cd then
                        me.cd[act] = ab.cd
                        used[a] = used[a] or {}
                        used[a][act] = (used[a][act] or 0) + 1
                    end
                    -- (the first thing said in this turn will carry what
                    -- is cooling now: the marks on the card, AR.Step)
                    local told = ev and #ev
                    if ab and ab.art then
                        perform(a, act, ab, tgt, ally)
                    elseif act == "withdraw" then
                        me.gone = true
                        standing = standing - 1
                        left[a] = true
                        say({ k = "leave", a = a })
                    elseif act == "mend" then
                        -- (one found by a rule who needs none: the worst off)
                        local t = (ally and st[ally].hp < st[ally].max) and ally or nil
                        if not t then
                            for i = 1, n do
                                if not out(i) and (not t or share(i) < share(t)) then t = i end
                            end
                        end
                        local heal = min(st[t].max - st[t].hp, max(1, floor((A.heal or floor(st[t].max * AR.MEND)) * power(a, "mend") * (arm[a] and arm[a].spell or 1) * (1 + AR.PassOf(st, a, "heal")) + 0.5)))
                        st[t].hp = st[t].hp + heal
                        say({ k = "mend", a = a, t = t, heal = heal, hp = st[t].hp })
                    elseif act == "guard" then
                        me.guard = AR.BY_ROUND and AR.GUARD_ROUNDS or 2 * AR.BLOWS
                        me.guardR = round
                        me.cut = min(0.9, AR.GUARD * power(a, "guard"))
                        say({ k = "guard", a = a, n = me.guard })
                    else
                        local W = arm[a] or nil
                        local t = tgt or ((act == "bolt" or (act == "strike" and W and W.shot)) and aim(true) or near)
                        local him = st[t]
                        local pw = power(a, act)
                        st.sch = AR.SchoolOf(act)
                        local hitOk = blow(a, t, act == "bolt", far(a, act == "bolt") * pw, nil, nil, nil, (act == "strike" and W and W.int and A.spell) or nil)
                        st.sch = nil
                        if hitOk then
                            -- (always on: what its Attacks leave, where it is not there yet)
                            if act == "strike" and me.pas then
                                for _, p in ipairs(me.pas) do
                                    local o = p.e[2]
                                    if p.e[1] == "onhit" and not has(t, o[1]) then put(a, t, o[1], o[2], worth(a, t, o[1], o[3], AR.ABIL[p.d], p.pw)) end
                                end
                            end
                            -- (a Strike with an axe or a mace)
                            if act == "strike" and W and W.bleed and rng() < W.bleed then
                                local B = AR.ARMS.fx.bleed
                                put(a, t, "bleed", B[3], max(1, floor(A.atk * pace * B[4] * edge(a, t) * far(a))))
                            elseif act == "strike" and W and W.stun and him.wary == 0 and him.stunned == 0 and rng() < W.stun then
                                him.stunned, him.wary = him.blows, AR.WARY
                                say({ k = "stun", a = a, t = t, n = him.stunned == true and 1 or him.stunned })
                            end
                            if act == "stun" then
                                him.stunned, him.wary = him.blows, AR.WARY
                                say({ k = "stun", a = a, t = t, n = him.stunned == true and 1 or him.stunned })
                            elseif act == "venom" or act == "bane" then
                                him.tick = act == "venom" and 3 or 2
                                him.tickDmg = max(1, floor(A.atk * pace * (act == "venom" and 0.25 or 0.2) * edge(a, t) * far(a) * pw * (vs(t, AR.SchoolOf(act)))))
                                say({ k = act, a = a, t = t, n = him.tick, v = him.tickDmg })
                            elseif act == "plague" then
                                him.weak = 3
                                say({ k = "plague", a = a, t = t, n = him.weak })
                            elseif act == "hex" then
                                him.hexed = 3
                                say({ k = "hex", a = a, t = t, n = him.hexed })
                            end
                        end
                    end
                    if told and ev[told + 1] and next(me.cd) then
                        local cd = {}
                        for d, v in pairs(me.cd) do cd[d] = v end
                        ev[told + 1].cd = cd
                    end
                    if not more then
                        if me.weak > 0 then me.weak = me.weak - 1 end
                        if me.hexed > 0 then me.hexed = me.hexed - 1 end
                        wear(me)
                    end
                end
            end
            -- (a turn of `a` is over, taken or lost to a stun: what it put is
            -- a round shorter. Not a further turn, and of an enemy's blows
            -- the round's last.)
            if not out(a) and not more and (not foe or last) then lapse(a) end
        end
        -- (one who is gone has no turn: what it put goes by the round's end)
        for a = 1, N do
            if out(a) and lapsedAt[a] ~= round then lapse(a) end
        end
        -- (the party may leave between rounds: AR.FLEE_MID)
        if pause and standing > 0 and alive > 0 and round < AR.ROUNDS and pause(round) then
            now.fled = true
            break
        end
    end
    for a = 1, n do
        if st[a].pas and st[a].turns > 0 then
            used[a] = used[a] or {}
            for _, p in ipairs(st[a].pas) do used[a][p.d] = max(1, floor(st[a].turns / AR.ALWAYS_PACE)) end
        end
    end
    local how = now.fled and "fled" or (alive <= 0 and "win" or (standing <= 0 and "loss" or "time"))
    now.a = nil
    if how == "time" then say({ k = "time" }) end
    snap()
    local res = { out = how, won = how == "win", events = ev, rounds = round, fell = fell, left = left, used = used, hp = {}, turns = {}, trace = trace }
    -- (the turns each card of the party took: what its abilities' uses
    -- are worth at most, AR.AbilWorth)
    for a = 1, n do res.turns[a] = st[a].turns end
    -- (the health each card of the party ends with, for a mission)
    for a = 1, n do res.hp[a] = st[a].dead and 0 or max(0, st[a].hp) end
    -- (how much of the health of the enemies that are there is gone: what
    -- leaving is worth, AR.FledXp)
    do
        local had, has = 0, 0
        for i = n + 1, N do
            if not st[i].away then
                had = had + st[i].max
                if not st[i].dead then has = has + max(0, min(st[i].max, st[i].hp)) end
            end
        end
        res.dealt = had > 0 and (had - has) / had or 0
    end
    -- (the whole health of everyone who was there, for the report: AR.CREDIT)
    if ev then
        res.max = {}
        for i = 1, N do
            if not st[i].away then res.max[i] = st[i].max end
        end
    end
    return res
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
-- A CARD THAT FELL IN A WIN EARNS HALF (0.1.1078). The player: "is there any
-- consequence to a card falling in battle if the remaining party
-- triumphs? i feel like there should be SOME detriment to that card as a
-- result". There was one, AR.FALL pips of vigor for the one a fight costs,
-- and it earned what the standing earned ("a card that takes the blows
-- must be able to grow": the front row falls in most fights it wins).
-- Offered, and the player: "Half experience". Halves round up, so the
-- least a win pays (AR.XP_MIN) is not nothing to the fallen.
-- (1: the way of before, which the older checks were written down in.)
-- ALL OF IT AGAIN (0.1.1127). The player, after the fight record was read
-- (12 fights: in the 6 won, 6 of the front row's 12 cards fell and none of
-- the back row's 18, so the front row levelled at half the pace for taking
-- the attacks), and offered full xp for the front row alone: "full xp
-- regardless, then, if a fight is ultimately won." What a fall costs in a
-- win is the further pip of vigor (AR.FALL). 0.5: the half of 0.1.1078.
AR.FALL_XP = 1
-- HEALTH RECOVERED BY THE ROUND KEEPS ITS FRACTIONS (0.1.1128; mine, on the
-- player's "do whatever you think is best based on the data"). Asked: "how
-- can we nerf vigil and still scale it without forcing low level nerf?"
-- What a Regen gave each round was rounded to a whole number and never
-- under 1: a quarter of a level-1 card's 7 was 1.75, given as 2, and any
-- smaller share gave 2 again or 1, so at level 1 a cut did nothing or
-- halved it. What is always on was worse: 3% of 11 health is 0.33, given as
-- 1 every round. Now the amount is kept as it is and each holder keeps what
-- is left over (`racc`) for its next round: 1.4 a round gives 1, 2, 1, and a
-- share means the same at every level. `start`: what a holder has put by at
-- first, a half, so that the whole is neither rounded up nor down over a
-- fight. `always`: the same for what is always on (false: 1 at least, as it
-- was). nil: all as before 0.1.1128. A Shield is one amount and stays whole.
AR.REGEN = { frac = true, start = 0.5, always = true }
-- LEAVING BETWEEN ROUNDS (0.1.1131). The player: "we could allow fleeing
-- between rounds to keep a fraction of xp, but no cards drop unless the
-- encounter is won", and of a group of six: "i'll do what i can and flee if
-- it gets hairy". The terms are Claude's, offered and taken ("3. yes"):
--  * a fight by rules is fought a round at a time now (AR.Battle's `pause`),
--    and while it is held at a round's end the party may leave (Flee in
--    the footer; `sure`: it asks twice);
--  * each card that stayed earns `xp` of what the win was worth times the
--    share of the enemies' health that is gone (AR.FledXp), the fallen
--    with them;
--  * it costs what a fight costs, a pip each, and a fallen card AR.FALL of
--    them as in a win, not all it had;
--  * nothing is found, it is no win, and the meeting is let go.
-- Not on a mission, and not by hand (Withdraw is that way's). nil: a fight
-- by rules is worked out and settled at once, as before.
AR.FLEE_MID = { xp = 0.5, sure = true }
function AR.FledXp(p, dealt)
    local F = AR.FLEE_MID
    if not F or not plain(dealt) then return 0 end
    return floor(AR.XpFor(p) * F.xp * min(1, max(0, dealt)) + 0.5)
end
-- What whole health `me` recovers this round of `v` a round.
function AR.RegenStep(me, v)
    local acc = (me.racc or (AR.REGEN and AR.REGEN.start) or 0) + (plain(v) and v or 0)
    local heal = floor(acc + 1e-9)
    me.racc = acc - heal
    return heal
end
function AR.FellXp(xp) return floor((plain(xp) and xp or 0) * AR.FALL_XP + 0.5) end
-- Xp onto a card. Returns the levels it rose. Its tier says how high.
function AR.Gain(card, xp)
    local cap = AR.CapOf(card)
    card.lv = max(1, min(cap, plain(card.lv) and floor(card.lv) or 1))
    card.xp = (plain(card.xp) and card.xp or 0) + xp
    local rose = 0
    while card.lv < cap and card.xp >= AR.Need(card.lv) do
        card.xp = card.xp - AR.Need(card.lv)
        card.lv = card.lv + 1
        rose = rose + 1
    end
    if card.lv >= cap then card.xp = 0 end
    return rose
end
-- All the xp a card has ever been given: its levels and what is over.
function AR.XpOf(card)
    local lv, sum = max(1, plain(card.lv) and floor(card.lv) or 1), plain(card.xp) and card.xp > 0 and card.xp or 0
    for l = 1, lv - 1 do sum = sum + AR.Need(l) end
    return sum
end

-- The deck and the record (MinimalUIDB.arena, for every character):
--   deck = { { u, id | pc = { n, c, l }, l, n, lv, xp, r, w, got,
--              q (tier; none = the lowest), st (pips left; none = all),
--              sr (seconds rested toward the next), p = { str, agi, sta,
--              int, spi } (points spent on it; before the stats: pa, ph) } }
--   party = { u, ... }   back = { [u] = true } (who of the party stands in
--   the back row)   beaten = { [creature] = wins }   boss = creature
--   foe = "pack" while packs are fought (none: bosses), pack = the key of
--   the pack chosen, packs = { [a pack's key] = wins }
--   fights, won, fallen, rolls (chances so far), found, uid, starter
--   talked = { [creature] = day }, talkDay
--   luck (lucky finds left), folded (cards spent on another), offered
--   inn = { [character] = the time its rest is counted up to, while it rests }
--   rev (2 since the rework: a deck of before it had `dead` cards)
--   earned = { [zone] = { a = the game's achievement, t = when it was seen
--              done, u = its card (none: the card is owed), id = whose card,
--              told = the owing has been said } }, feats (cards earned)
--   and on an earned card: z = the zone it is the signature of
--   heroes = { ["<faction>:<standing>"] = { t, u = its card (none: owed),
--              id, got, told } }, heroSeen = { [creature] = { n, l, cl, t } }
--   (a hero the Arena itself saw), rep = { [faction] = { id, r, n } } (as
--   the game last told it); on a hero's card: h = the faction, hs = the
--   standing it was earned at
function AR.Bank()
    local db = MinimalUIDB
    if type(db) ~= "table" then return nil end
    if type(db.arena) ~= "table" then db.arena = {} end
    local a = db.arena
    for _, key in ipairs({ "deck", "party", "back", "beaten", "packs", "talked", "earned", "lands", "abils", "heroes", "heroSeen", "rep", "arms", "armKnown" }) do
        if type(a[key]) ~= "table" then a[key] = {} end
    end
    for _, key in ipairs({ "fights", "won", "fallen", "rolls", "found", "uid", "luck", "folded", "offered", "feats", "auid", "wuid", "pts" }) do
        if not plain(a[key]) then a[key] = 0 end
    end
    -- (the parties, 0.1.1056: the board as it stands is the first)
    if type(a.teams) ~= "table" then
        a.teams, a.team = {}, 1
        AR.TeamKeep(a)
    end
    -- (0.1.1027 made a card of every weapon it saw, and 0.1.1028, which
    -- made them a kill's drop, let those stay. The player, asked on
    -- 0.1.1029 whether to keep them: "Take them back". So ONCE (`armBack`)
    -- every weapon card there is goes, the free and the held, and what
    -- each was of stays known, so that a kill can give it. One that
    -- dropped between 0.1.1028 and 0.1.1030 cannot be told from them and
    -- goes too. `armSeen`: 0.1.1027's list, of no use since.)
    a.armSeen = nil
    -- (0.1.1032: the rules are a list. Once for a deck: a card's own rules
    -- are cut to what its tier let it have until now and lose their empty
    -- rows, so it fights by the same rules as before, tried abilities first.)
    if a.rulesOpen ~= 1 then
        a.rulesOpen = 1
        for _, card in ipairs(a.deck or {}) do
            if type(card) == "table" and type(card.r) == "table" then
                local keep = {}
                for i = 1, AR.SlotsOf(card) do
                    local r = card.r[i]
                    -- (0.1.1081: kept in the new form, AR.RuleNew)
                    if AR.RuleNew(r) then keep[#keep + 1] = AR.RuleNew(r) end
                end
                card.r = keep
            end
        end
    end
    -- (0.1.1081: a rule is "use this, on whom, when". Once for a deck every
    -- rule a card has is written in the new form, AR.RuleNew; one that
    -- is none goes.)
    if a.rulesForm ~= 2 then
        a.rulesForm = 2
        for _, card in ipairs(a.deck or {}) do
            if type(card) == "table" and type(card.r) == "table" then
                local keep = {}
                for i = 1, #card.r do keep[#keep + 1] = AR.RuleNew(card.r[i]) end
                card.r = keep
            end
        end
    end
    if a.armBack ~= 1 then
        a.armBack = 1
        local function learn(w)
            if type(w) == "table" and plain(w.id) and str(w.k) and (not AR.ARM or AR.ARM[w.k]) and not a.armKnown[w.id] then a.armKnown[w.id] = { k = w.k, p = w.p, n = w.n } end
        end
        for _, card in ipairs(a.deck) do
            if type(card) == "table" and card.arm ~= nil then
                learn(card.arm)
                card.arm = nil
            end
        end
        for i = #a.arms, 1, -1 do
            learn(a.arms[i])
            a.arms[i] = nil
        end
    end
    -- (the player: "i'm also reverting the idea of permanent death of
    -- cards". The fallen of a deck of before the rework come back, rested.)
    if a.rev ~= 2 then
        a.rev = 2
        for _, card in ipairs(a.deck) do
            if type(card) == "table" and card.dead then
                card.dead, card.by, card.st, card.sr = nil, nil, nil, nil
                a.raised = (plain(a.raised) and a.raised or 0) + 1
            end
        end
    end
    return a
end
function AR.Find(a, u)
    for _, card in ipairs(a.deck) do
        if card.u == u then return card end
    end
end
-- An EARNED card (a zone's signature, a faction's hero) is never given up.
function AR.Kept(card) return type(card) == "table" and (card.z ~= nil or card.h ~= nil) end
-- A CARD'S LABEL (0.1.1092). The player: "i was thinking about adding a
-- "rename" feature to a non-named card, but perhaps just for any card
-- except ones that are given for non-mob kills and can be guaranteed named
-- (like, don't rename Thrall, for example)", then: "lock rares, lock earned
-- player cards. can we add a Display Name or Label field that is swapped
-- in for "shown" values, while keeping the correct name in the background,
-- so that lookups still work?" So: `card.label` is what a player reads in
-- the place of the creature's name, on that ONE card; `card.n` and a
-- fighter's `name` stay the creature's own, and everything that LOOKS A
-- NAME UP goes on asking those (a pack's kind, AR.KindOf; a zone's
-- signature, AR.PICKS; a hero, AR.IsHero; a friend's card, AR.Friend; what
-- a creature says goes by its number). What is WRITTEN asks AR.Shown.
-- No label for: an earned card (a zone's signature, a faction's hero), a
-- friend's card (it is a player's name), a rare spawn. A boss of the world
-- is locked with the rares: Claude's pick, it is one of a kind as they are.
AR.NAMED_RANK = { rare = true, rareelite = true, worldboss = true }
AR.LABEL_MOST = 20
function AR.Label(card)
    return (type(card) == "table" and str(card.label)) and card.label or nil
end
-- What is written for a card or a fighter: its label, else its own name.
function AR.Shown(x)
    if type(x) ~= "table" then return nil end
    if str(x.label) then return x.label end
    if str(x.name) then return x.name end
    return str(x.n) and x.n or nil
end
-- Whether a card may be given a label (`f`: its fighter, where the caller
-- has it).
function AR.CanName(card, f)
    if type(card) ~= "table" or AR.Kept(card) or type(card.pc) == "table" then return false end
    if type(f) ~= "table" then
        local ok, got = pcall(AR.OfCard, card, 1)
        f = ok and got or nil
    end
    if type(f) ~= "table" then return false end
    return not AR.NAMED_RANK[f.rank or ""]
end
-- What was typed, as a label: no colour or picture codes (the game reads a
-- bar as the start of one), one space between words, AR.LABEL_MOST letters
-- at most (whole letters, whatever the alphabet). Nothing left: none.
function AR.CleanLabel(s)
    if type(s) ~= "string" then return nil end
    s = s:gsub("|", "")
    s = s:gsub("%c", " ")
    s = s:gsub("%s+", " ")
    s = s:gsub("^ ", "")
    local n, cut = 0, #s
    for i = 1, #s do
        local b = s:byte(i)
        if b < 128 or b >= 192 then
            n = n + 1
            if n > AR.LABEL_MOST then cut = i - 1; break end
        end
    end
    s = s:sub(1, cut)
    s = s:gsub(" $", "")
    if s == "" then return nil end
    return s
end
-- Give a card its label. Empty, or the creature's own name: none, and the
-- name is back. Answers whether it could, and the label it has now.
function AR.SetLabel(card, s)
    if not AR.CanName(card) then return false end
    local l = AR.CleanLabel(s)
    if l and l == card.n then l = nil end
    card.label = l
    return true, l
end
-- A FOUND CARD COMES WITH AN ABILITY OF ITS OWN (0.1.1140; `AR.GIFT =
-- nil`: none drawn, and one a card carries is not known to it). The
-- player, of a new card: "i feel like it's not a big balance problem to
-- hand a random ability to a new card on acquisition?", and, offered one
-- in a slot: "no i mean an innate ability, so can't be transferred ... i
-- don't necessarily want a new vector of ability card acquisition, i just
-- want new cards to not completely suck". So a card that is FOUND (a kill,
-- a talk, someone of the group) draws one ability of them all
-- (`card.gift`, kept with the card): its own, as what its creature can do
-- is. It takes no slot, is never in the inventory, cannot be moved, rises
-- with use on this card (AR.OwnItem) and is lost with the card (0.1.1039).
-- Claude's, each told: any of them all, evenly, as a won fight gives (one
-- the card's creature can do already is drawn again, `tries` times); every
-- found card draws, also one whose creature can do something; the stat its
-- ability goes by is one the card was born with, as for one talked to
-- (`school`: a card of Intellect 5 drawn a spell would hold a dud); not the
-- first hand (each of those has one in its slot), not an earned card or a
-- faction's hero (those are made, not found), not a card already in a deck.
-- PAID FOR, AND THE CARDS OF BEFORE (0.1.1141). The player: ""the card
-- gets the stat to use it" is fine as long as other stats are reduced to
-- account for the stat move. let's do it, please give my existing cards
-- an ability, and random. i like how [a card of mine] has an innate
-- ability that's FRONT ROW ONLY but he's a sorcerer - it makes it fun to
-- mix it up, but randomly." So:
--  * `from`: what the stat rises by is taken from these, an equal part
--    each, so what the card was born with adds up to what it did. The stat
--    rises to the ordinary (10) and no further (0.1.1140 took Intellect to
--    the card's Strength; a move that large would cost a strong card most
--    of what it is). A card that has the stat already moves nothing. Which
--    stats pay is Claude's: the three every card fights with. `from = nil`:
--    nothing is paid.
--  * ONCE for a deck (`a.gifted`), every card in it that has none draws
--    one, any of them all: AR.GiftOld, when the table is set up. Not an
--    earned card or a faction's hero (made, not found: Claude's). A deck
--    begun after this has nothing to give then, so its first hand, drawn
--    right after, stays as it is.
-- ONLY A CARD WITH NOTHING OF ITS OWN (0.1.1142; `lone`, nil: every card
-- draws, as in 0.1.1140 and 0.1.1141). The player, the cards of the deck
-- having drawn: "some of these cards already had innate abilities, and now
-- they have 2. was that intended?" It was Claude's pick, and told wrong the
-- turn before ("every card without an innate ability draws one"). Put to
-- them: "Take it back". So a card whose creature (or class) can do
-- something of its own draws nothing (AR.BornWith), and ONCE for a deck
-- that drew under the older rule (`a.gifted` 1) what such a card drew is
-- taken off it again, with the level it had reached on it: its stats are
-- as before, since they are worked out from what it holds.
AR.GIFT = { tries = 8, school = true, from = { "str", "sta", "agi" }, lone = true }
-- What a card's creature (or class) can do by itself: not what is slotted
-- on the card, not what it drew.
function AR.BornWith(card)
    if type(card) ~= "table" then return {} end
    local f
    if type(card.pc) == "table" then f = AR.Friend(card.pc, 1)
    elseif plain(card.id) then f = AR.Fighter(card.id, 1, true, card.l, card.fa) end
    return f and AR.Abilities(f) or {}
end
-- Once for a deck. Returns how many drew, and how many gave one back.
function AR.GiftOld(a, roll)
    local G = AR.GIFT
    if not G or type(a) ~= "table" or type(a.deck) ~= "table" then return 0, 0 end
    local was = a.gifted
    if was == 2 or (was and not G.lone) then return 0, 0 end
    a.gifted = G.lone and 2 or 1
    local n, back = 0, 0
    for _, card in ipairs(a.deck) do
        if type(card) == "table" and not AR.Kept(card) then
            -- (also in a deck that never drew: a card found under the
            -- older rule before the table was ever set up)
            if card.gift ~= nil and #AR.BornWith(card) > 0 then
                if type(card.al) == "table" then card.al[card.gift] = nil end
                card.gift = nil
                back = back + 1
            elseif not was and AR.GiftRoll(card, roll) then n = n + 1 end
        end
    end
    return n, back
end
function AR.GiftOf(card)
    if not AR.GIFT or type(card) ~= "table" then return nil end
    local d = card.gift
    return (str(d) and AR.ABIL[d] and AR.ABIL[d].key) and d or nil
end
-- The draw, once: the ability, or nil (none drawn, or it has one).
function AR.GiftRoll(card, roll)
    local G = AR.GIFT
    if not G or type(card) ~= "table" or card.gift ~= nil then return nil end
    roll = roll or math.random
    local f = AR.OfCard(card, 1)
    if not f then return nil end
    -- (one whose creature can do something of its own draws nothing)
    if G.lone and #AR.BornWith(card) > 0 then return nil end
    for _ = 1, plain(G.tries) and G.tries or 1 do
        local d = AR.ABILS[min(#AR.ABILS, floor(roll() * #AR.ABILS) + 1)]
        if d and not AR.Has(f, d) then
            card.gift = d
            return d
        end
    end
    return nil
end
-- A CARD NOT LOOKED AT YET (0.1.1137; `AR.UNSEEN = nil`: no card is
-- marked and none shows). The player: "let's highlight new cards in the
-- deck when they haven't been left-clicked in the roster yet". So a card
-- that comes into the deck is marked (`card.new`, kept with it over a
-- reload), its row in the deck stands on a ground leaning to gold with a
-- gold bar at its left end, and the row's left click (the one that opens
-- its page) takes the mark off. Nothing else does: not the right click
-- that seats it, not a click on it on the table (the player named the
-- click). Claude's: the look; that the cards of the first hand are not
-- marked (they are seated at once, on the table in front of the player);
-- that cards already in a deck before this build are not (nothing says
-- which of them were looked at).
AR.UNSEEN = { tint = { 0.09, 0.065, 0 }, bar = 2 }
function AR.IsUnseen(card) return AR.UNSEEN ~= nil and type(card) == "table" and card.new == true end
function AR.SeenNow(card)
    if type(card) ~= "table" or not card.new then return false end
    card.new = nil
    return true
end
-- A new card in the deck. `spec` = { id, l } or { pc = { n, c, l } }, with
-- `q` its tier (none: the lowest).
function AR.Add(a, spec, given)
    a.uid = a.uid + 1
    local card = { u = a.uid, lv = 1, xp = 0, got = time and time() or 0 }
    if type(spec.pc) == "table" then card.pc = { n = spec.pc.n, c = spec.pc.c, l = spec.pc.l }
    else card.id, card.l = spec.id, spec.l end
    if plain(spec.q) and spec.q > 1 then card.q = (AR.TierOf(spec)) end
    local f = AR.OfCard(card, 1)
    card.n = f and f.name or nil
    -- (a creature's card is found with a point or two moved: AR.VARY)
    if f and not card.pc then card.v = AR.VaryRoll(f) end
    a.deck[#a.deck + 1] = card
    if not given then a.found = a.found + 1 end
    if AR.UNSEEN then card.new = true end
    return card
end
-- In the party or out of it. Returns "in", "out", or nil and why not
-- ("full"; "spent": no stamina left; nothing for a card not in the deck).
function AR.RowOf(a, u) return a.back[u] and "back" or "front" end
-- The cards of the party that stand in `row`, in the order of their seats.
function AR.RowList(a, row)
    local out = {}
    for _, u in ipairs(a.party) do
        if AR.RowOf(a, u) == row then out[#out + 1] = u end
    end
    return out
end
local function setRow(a, u, row) a.back[u] = row == "back" and true or nil end
-- Nobody is in a row who is not in the party.
function AR.Tidy(a)
    local seated = {}
    for _, u in ipairs(a.party) do seated[u] = true end
    for u in pairs(a.back) do
        if not seated[u] then a.back[u] = nil end
    end
end
-- The row a card takes when none is named: the back for one with reach,
-- else the front; the other where that one is full.
function AR.Home(a, card)
    local want = AR.Reach(AR.OfCard(card, 1)) and "back" or "front"
    if #AR.RowList(a, want) >= AR.ROW then want = want == "back" and "front" or "back" end
    return want
end
-- LOCKED IN (0.1.994). The player: ""reveal" need to lock into that
-- battle, but still have a window to shift tactics but not group members.
-- then a "fight" button will initiate battle". While a foe is revealed
-- (`a.meet`, kept with the deck so that closing the window or a reload is
-- no way out) nobody joins or leaves the party: AR.Seat, AR.Unseat, a card
-- of the deck dropped on the board (AR.DropKind), Clear board, and a card
-- of the party spent or offered up are refused, "locked". Rules, and a
-- card of the party moved to another place or row, are tactics: free.
-- (0.1.995, "block that too": nor is a card of the deck spent ON a card
-- of the party.)
function AR.Locked(a) return type(a) == "table" and (type(a.meet) == "table" or type(a.run) == "table") end
local function held(a, u)
    if not AR.Locked(a) then return false end
    for _, v in ipairs(a.party) do if v == u then return true end end
    return false
end
-- FLEE (0.1.995). The player: "give me an unlock button while we test, so
-- that i don't get locked into higher-tier battles, or let's do a "flee"
-- button that has a change to reduce the vigorpips". The way out of a foe
-- revealed: the meeting is let go, and AR.FLEE of the time (Claude's
-- number, and Claude's reading: ONE throw for the whole party) every card
-- of the party pays a pip, what a fight it stood through costs. Returns
-- the pips paid (0: clean away), or nil where nobody is locked in.
AR.FLEE = 1 / 2
function AR.Escape(a, rng)
    -- (nor on a mission: its way out is to give up, AR:RunQuit)
    if type(a) ~= "table" or type(a.meet) ~= "table" or type(a.run) == "table" then return nil end
    a.meet = nil
    if rng() >= AR.FLEE then return 0 end
    local n = 0
    for _, u in ipairs(a.party) do
        local card = AR.Find(a, u)
        if card then
            AR.Tire(card)
            n = n + 1
        end
    end
    return n
end
-- A card into the party (in the row AR.Home gives it) or out of it: "in",
-- "out", or nil and why ("full", "spent", "locked"); nil alone for no such
-- card.
function AR.Seat(a, u)
    if AR.Locked(a) then return nil, "locked" end
    for i, v in ipairs(a.party) do
        if v == u then
            table.remove(a.party, i)
            a.back[u] = nil
            AR.TeamKeep(a)
            return "out"
        end
    end
    local card = AR.Find(a, u)
    if not card then return nil end
    if AR.Pips(card) <= 0 then return nil, "spent" end
    if #a.party >= AR.PARTY then return nil, "full" end
    local row = AR.Home(a, card)
    a.party[#a.party + 1] = u
    setRow(a, u, row)
    AR.TeamKeep(a)
    return "in"
end
-- A ROW IS AS LONG AS ITS CARDS (0.1.977). Until now a row was three
-- places, drawn full or empty, and a card dropped on a card changed places
-- with it or sent it away. The player: "instead of 6 slots, let's have 5,
-- but have it adapt to where i drop the cards. if i drop one card on an
-- empty board on either row, have it occupy the vertical center. all other
-- placements stay hidden. if i drag a second card in and put it into the
-- empty row, have it occupy that center, or if i go to place it in the same
-- row as the first, then it switches to a 2-row (vertically centered)
-- column. only if i place a third card in that row should it switch to 3
-- row column." So a row has no empty places: it shows the cards it holds,
-- centred, and a card dropped on a row JOINS it, at the turn the mouse is
-- nearest to. Five cards, three to a row at most (Claude's reading of "5":
-- the party as it was, with no sixth place drawn).
-- What a drop of card `u` on `row` would be: "add" and how many the row
-- then holds (the card joins it, or is one of it and takes another turn);
-- "onto" and how many it holds (no room: the row full, or the party full
-- and the card from the deck: it goes onto one of the row's cards); nil
-- and why ("spent", "full"), nil alone for no such card or row.
function AR.DropKind(a, u, row)
    local card = AR.Find(a, u)
    if not card or (row ~= "front" and row ~= "back") then return nil end
    local seated, m = false, 0
    for _, v in ipairs(a.party) do
        if v == u then seated = true elseif AR.RowOf(a, v) == row then m = m + 1 end
    end
    if not seated and AR.Locked(a) then return nil, "locked" end
    if not seated and AR.Pips(card) <= 0 then return nil, "spent" end
    if m < AR.ROW and (seated or #a.party < AR.PARTY) then return "add", m + 1 end
    if m > 0 then return "onto", m end
    return nil, "full"
end
-- A card dropped on `row` at turn `n` (past the row's end: its last).
-- "add": it stands at that turn of the row, the others after it one turn
-- on. "onto": a card of the party changes places (seat and row) with the
-- card at that turn; one from the deck takes its place, and that card
-- leaves. Returns "in" (and the u of a card that left), "moved", or "same"
-- (nothing changed); nil for no such card, row or turn; nil, "spent";
-- nil, "full".
function AR.SeatAt(a, u, row, n)
    if not plain(n) or n < 1 or n > AR.ROW then return nil end
    local kind, count = AR.DropKind(a, u, row)
    if not kind then return nil, count end
    n = min(floor(n), count)
    local list, at = {}, nil
    for i, v in ipairs(a.party) do
        if v == u then at = i elseif AR.RowOf(a, v) == row then list[#list + 1] = v end
    end
    local function seatOf(v)
        for i, w in ipairs(a.party) do if w == v then return i end end
    end
    if kind == "onto" then
        local there = list[n]
        local its = seatOf(there)
        if at then
            local mine = AR.RowOf(a, u)
            a.party[at], a.party[its] = there, u
            setRow(a, u, row)
            setRow(a, there, mine)
            AR.TeamKeep(a)
            return "moved"
        end
        a.party[its] = u
        a.back[there] = nil
        setRow(a, u, row)
        AR.TeamKeep(a)
        return "in", there
    end
    local was = at and (table.concat(a.party, ",") .. AR.RowOf(a, u)) or nil
    if at then table.remove(a.party, at) end
    -- (before the card whose turn it takes; after the row's last; a row
    -- with nobody else: the seat it had, or the party's last)
    local pos
    if list[n] then pos = seatOf(list[n])
    elseif #list > 0 then pos = seatOf(list[#list]) + 1
    else pos = at or (#a.party + 1) end
    table.insert(a.party, min(pos, #a.party + 1), u)
    setRow(a, u, row)
    AR.TeamKeep(a)
    if not at then return "in" end
    return (table.concat(a.party, ",") .. row) == was and "same" or "moved"
end
-- What the board would show were card `u` dropped on `row` at turn `n`,
-- with nothing changed: { spots = { [u of a card of the party] = { row, n,
-- of } }, hole = the place a card from the deck would take, aim = the u of
-- the card it would send away }; nil where the drop would be refused.
function AR.Peek(a, u, row, n)
    if type(a) ~= "table" then return nil end
    local b = { deck = a.deck, party = {}, back = {}, meet = a.meet }
    local seated = false
    for i, v in ipairs(a.party) do
        b.party[i] = v
        if v == u then seated = true end
    end
    for v, on in pairs(a.back) do b.back[v] = on end
    local how, there = AR.SeatAt(b, u, row, n)
    if not how then return nil end
    local out = { spots = {}, how = how }
    local count, seen = { front = 0, back = 0 }, { front = 0, back = 0 }
    for _, v in ipairs(b.party) do
        local r = AR.RowOf(b, v)
        count[r] = count[r] + 1
    end
    for _, v in ipairs(b.party) do
        local r = AR.RowOf(b, v)
        seen[r] = seen[r] + 1
        out.spots[v] = { row = r, n = seen[r], of = count[r] }
    end
    if not seated then
        if there then out.aim = there else out.hole = out.spots[u] end
        out.spots[u] = nil
    end
    return out
end
-- Out of the party: "out", or nothing for a card that was not in it.
function AR.Unseat(a, u)
    if AR.Locked(a) then return nil, "locked" end
    for i, v in ipairs(a.party) do
        if v == u then
            table.remove(a.party, i)
            a.back[u] = nil
            AR.TeamKeep(a)
            return "out"
        end
    end
end
-- The party as cards and as fighters, in their seats, each fighter with
-- its `row`. Who can't fight (spent, gone from the deck, a creature the
-- book forgot) is unseated; a row never holds more than AR.ROW (one too
-- many stands in the other).
function AR.Party(a, k)
    local cards, fighters, keep = {}, {}, {}
    -- (on a mission a card out of vigor stays: a mission's toll is paid as
    -- each zone begins)
    local on = type(a.run) == "table"
    for _, u in ipairs(a.party) do
        local card = AR.Find(a, u)
        local f = card and (on or AR.Pips(card) > 0) and #cards < AR.PARTY and AR.OfCard(card, k) or nil
        if f then
            cards[#cards + 1], fighters[#fighters + 1], keep[#keep + 1] = card, f, u
        elseif card and not on and AR.Pips(card) <= 0 then
            -- (spent: it rests, and is of its party still)
            AR.TeamRest(a, u)
        end
    end
    a.party = keep
    AR.Tidy(a)
    local count = { front = 0, back = 0 }
    for i, u in ipairs(keep) do
        local row = AR.RowOf(a, u)
        if count[row] >= AR.ROW then
            row = row == "back" and "front" or "back"
            setRow(a, u, row)
        end
        count[row] = count[row] + 1
        fighters[i].row = row
    end
    return cards, fighters
end
-- SAVED PARTIES (0.1.1056). The player: "i also want to have saved
-- "Parties", where the cards used for battle are saved in selectable group
-- templates". Built as AR.TEAMS numbered parties ("Party 1" ...; the
-- number of them, and that they are places kept by themselves with no
-- Save to press, are Claude's): `a.teams[i] = { p = { the cards' u, in
-- their seats }, b = { [u] = true for the back row } }`, `a.team` the one
-- that is up. Whatever is done to the board (a card seated, moved, taken
-- out) is written into the party that is up (AR.TeamKeep, from AR.Seat,
-- AR.SeatAt and AR.Unseat); choosing another (AR.TeamPick) clears the
-- board and seats that one's cards. A CARD THAT IS SPENT STAYS IN ITS
-- PARTY: the board lets it go (AR.Party), the party does not: it is
-- marked as resting (`t.r[u]`, AR.TeamRest) and seated again by itself
-- once it can stand (AR.TeamBack, at every look at the setup while nobody
-- is locked in). Only one so marked comes back: a card taken out by hand
-- is out of the party; Clear board empties it; a card that leaves the deck
-- leaves every party. Locked in, no other party can be chosen.
AR.TEAMS = 5
-- Which party is up, and its table (made where there is none).
function AR.TeamAt(a)
    if type(a.teams) ~= "table" then a.teams = {} end
    local i = (plain(a.team) and a.team >= 1 and a.team <= AR.TEAMS) and floor(a.team) or 1
    a.team = i
    local t = a.teams[i]
    if type(t) ~= "table" then
        t = {}
        a.teams[i] = t
    end
    if type(t.p) ~= "table" then t.p = {} end
    if type(t.b) ~= "table" then t.b = {} end
    if type(t.r) ~= "table" then t.r = {} end
    return i, t
end
-- A card of the party that is up has left the board because it is spent.
function AR.TeamRest(a, u)
    if type(a) ~= "table" or type(a.teams) ~= "table" then return end
    local _, t = AR.TeamAt(a)
    for _, v in ipairs(t.p) do
        if v == u then t.r[u] = true end
    end
end
-- The board written into the party that is up: those on it, in their
-- seats, then those of the party that rest (AR.TeamRest), while there is
-- room.
function AR.TeamKeep(a)
    if type(a) ~= "table" or type(a.teams) ~= "table" or type(a.party) ~= "table" or type(a.back) ~= "table" then return end
    local _, t = AR.TeamAt(a)
    local p, b, r, on = {}, {}, {}, {}
    for _, u in ipairs(a.party) do
        p[#p + 1], on[u] = u, true
        if a.back[u] then b[u] = true end
    end
    for _, u in ipairs(t.p) do
        if not on[u] and t.r[u] and #p < AR.PARTY and AR.Find(a, u) then
            p[#p + 1], on[u], r[u] = u, true, true
            if t.b[u] then b[u] = true end
        end
    end
    t.p, t.b, t.r = p, b, r
end
-- Those of the party that is up who rest and can stand again, seated in
-- their rows and in their own seats (the board follows the party's order;
-- a card on the board that the party does not know of stands after them):
-- how many.
function AR.TeamBack(a)
    if type(a) ~= "table" or type(a.teams) ~= "table" or AR.Locked(a) then return 0 end
    local _, t = AR.TeamAt(a)
    local on, n = {}, 0
    for _, u in ipairs(a.party) do on[u] = true end
    for _, u in ipairs(t.p) do
        if not on[u] and t.r[u] and #a.party < AR.PARTY then
            local card = AR.Find(a, u)
            if card and AR.Pips(card) > 0 then
                a.party[#a.party + 1], on[u], t.r[u] = u, true, nil
                setRow(a, u, t.b[u] and "back" or "front")
                n = n + 1
            end
        end
    end
    if n > 0 then
        local order, placed = {}, {}
        for _, u in ipairs(t.p) do
            if on[u] and not placed[u] then order[#order + 1], placed[u] = u, true end
        end
        for _, u in ipairs(a.party) do
            if not placed[u] then order[#order + 1], placed[u] = u, true end
        end
        for i, u in ipairs(order) do a.party[i] = u end
    end
    return n
end
-- Party `i` chosen: how many of it stand on the board now and how many do
-- not (spent); 0, "same" for the one that is up; nil, "locked"; nil alone
-- for no such party.
function AR.TeamPick(a, i)
    if type(a) ~= "table" or type(a.teams) ~= "table" or not plain(i) or i < 1 or i > AR.TEAMS or i ~= floor(i) then return nil end
    if AR.Locked(a) then return nil, "locked" end
    if AR.TeamAt(a) == i then return 0, "same" end
    -- (the board is the party's already: every change of it was written)
    a.team = i
    for n = #a.party, 1, -1 do a.party[n] = nil end
    for u in pairs(a.back) do a.back[u] = nil end
    -- (every card of it is asked to stand; who can't, rests)
    local _, t = AR.TeamAt(a)
    for _, u in ipairs(t.p) do t.r[u] = true end
    local n = AR.TeamBack(a)
    local away = 0
    for _, u in ipairs(t.p) do
        if AR.Find(a, u) then away = away + 1 end
    end
    return n, away - n
end
-- A card that has left the deck is of no party.
function AR.TeamDrop(a, u)
    for _, t in pairs(type(a.teams) == "table" and a.teams or {}) do
        if type(t) == "table" and type(t.p) == "table" then
            for i = #t.p, 1, -1 do
                if t.p[i] == u then table.remove(t.p, i) end
            end
            if type(t.b) == "table" then t.b[u] = nil end
            if type(t.r) == "table" then t.r[u] = nil end
        end
    end
end
-- The party that is up emptied (Clear board).
function AR.TeamClear(a)
    if type(a) ~= "table" or type(a.teams) ~= "table" then return end
    local _, t = AR.TeamAt(a)
    t.p, t.b, t.r = {}, {}, {}
end
-- What a party is called in the menu: its number, and how many it holds.
function AR.TeamLabel(a, i)
    local t = type(a) == "table" and type(a.teams) == "table" and a.teams[i] or nil
    local n = (type(t) == "table" and type(t.p) == "table") and #t.p or 0
    return "Party " .. i .. ": " .. (n == 0 and "empty" or (n .. (n == 1 and " card" or " cards")))
end
-- Where each of a party stands: { { row, n (its turn in the row), of (how
-- many the row holds) }, ... }.
function AR.Spots(fighters)
    local out, count = {}, { front = 0, back = 0 }
    for i, f in ipairs(fighters or {}) do
        local row = f.row == "back" and "back" or "front"
        count[row] = count[row] + 1
        out[i] = { row = row, n = count[row] }
    end
    for _, sp in ipairs(out) do sp.of = count[sp.row] end
    return out
end
-- The first time, with nothing in the deck: the AR.STARTER weakest plain
-- creatures of your book, seated (five since the party is five, 0.1.971:
-- a boss is made for a full party, and three level 1 cards beat the first
-- one 23 times in 100). (Cards are rare; without these there is
-- nothing to play with for days.) Returns how many were given.
-- THE FIRST HAND IS DRAWN, AND EACH CARD OF IT COMES WITH ONE ABILITY
-- (0.1.1130). MEASURED: the five weakest with nothing but their attacks won
-- 0 of 900 fights at level 1 (stand-ins, dist/ARENA.md). The player:
-- "someone just starting out (we probably need to have a random "pack" of 5
-- cards on install of the addon) could have 5 commons, lose constantly,
-- think "this addon is stupid", and uninstall it"; offered one ability
-- each, drawn within a job (a heal, one that hits all, a stun or a guard):
-- "needs to be randomized, not set. i want to have a tough fight with a new
-- pack of common cards, but with rules refined and tuned just right, i
-- should be able to scrape through a few random battles with level 1
-- mobs." So, each Claude's reading of it:
--  * `random`: the five are DRAWN from the plain creatures of the book, no
--    creature twice while there are others (the weakest five until then);
--  * `fill`: a book with fewer than five plain creatures still gives five,
--    some of them twice (until then it gave as many as it had and no more,
--    ever: a.starter);
--  * `abil`: each comes with one ability, any of them all (AR.ABILS, as a
--    won fight gives), in its slot; one the card cannot hold (it has it
--    already) is drawn again, `tries` times.
-- nil: the weakest, with what they have, as before.
AR.START = { random = true, fill = true, abil = true, tries = 8 }
function AR.Starter(a, pool, roll)
    if a.starter then return 0 end
    roll = roll or math.random
    -- (an earned card is no deck to play with: one who explored a zone
    -- before ever opening the arena still gets the first three)
    for _, card in ipairs(a.deck) do
        if not AR.Kept(card) then return 0 end
    end
    local list = {}
    for _, f in ipairs(pool or {}) do
        if not AR.RANK[f.rank or ""] then list[#list + 1] = f end
    end
    if #list == 0 then return 0 end
    table.sort(list, weakerFirst)
    local ST = type(AR.START) == "table" and AR.START or {}
    if ST.random then
        -- (drawn: each place of the first five changes with one at or
        -- after it)
        for i = 1, min(AR.STARTER, #list - 1) do
            local j = i + min(#list - i, floor(roll() * (#list - i + 1)))
            list[i], list[j] = list[j], list[i]
        end
    end
    a.starter = true
    local n, have = 0, #list
    for i = 1, ST.fill and AR.STARTER or min(AR.STARTER, have) do
        local f = list[i] or list[min(have, floor(roll() * have) + 1)]
        local card = AR.Add(a, { id = f.id }, true)
        card.how = "start"
        -- (seated at once, in front of the player: not marked as new)
        card.new = nil
        AR.Seat(a, card.u)
        n = n + 1
        if ST.abil then
            for _ = 1, plain(ST.tries) and ST.tries or 1 do
                local item = AR.AbilNew(a, AR.ABILS[min(#AR.ABILS, floor(roll() * #AR.ABILS) + 1)])
                if not item then break end
                if AR.AbilGive(a, item, nil, nil, card) then break end
                -- (not one this card can hold: it is not kept)
                for k = #a.abils, 1, -1 do
                    if a.abils[k] == item then table.remove(a.abils, k) end
                end
            end
        end
    end
    return n
end
-- The fight is settled the moment it is worked out (a window closed
-- mid-fight changes nothing): it costs every card in it a pip of vigor; a
-- card that fell pays AR.FALL of them in a won fight and all it had in a
-- lost one. Every card of a win that did not withdraw gains `xp`, the
-- fallen half of it (AR.FellXp; all of it until 0.1.1078: the front row
-- falls in most fights it wins, and a card that takes the blows must be
-- able to grow). Who has no vigor left leaves its
-- seat. Returns the xp, { [i] = levels risen }, and
-- { [i] = true } for each card now spent.
function AR.Settle(a, cards, boss, result, p)
    a.fights = a.fights + 1
    -- (left between rounds: AR.FLEE_MID)
    local fled = AR.FLEE_MID and result.out == "fled" or false
    local xp, rose, spent, grew = result.won and AR.XpFor(p) or (fled and AR.FledXp(p, result.dealt) or 0), {}, {}, {}
    for i, card in ipairs(cards) do
        if result.fell[i] then
            if result.won or fled then
                for _ = 1, AR.FALL do AR.Tire(card) end
            else
                AR.Tire(card, true)
            end
            a.fallen = a.fallen + 1
        else
            AR.Tire(card)
        end
        if result.won and not result.left[i] then
            rose[i] = AR.Gain(card, result.fell[i] and AR.FellXp(xp) or xp)
            card.w = (plain(card.w) and card.w or 0) + 1
        elseif fled and xp > 0 and not result.left[i] then
            rose[i] = AR.Gain(card, result.fell[i] and AR.FellXp(xp) or xp)
        end
        -- (what it has slotted is nearer its next level by every use of it
        -- in this fight, won or lost, whether its card stood to the end)
        local used = type(result.used) == "table" and result.used[i]
        if type(used) == "table" then
            local f = AR.OfCard(card, 1)
            for _, item in ipairs(AR.Slotted(card, f)) do
                local times = used[item.d]
                if times == true then times = 1 end
                if plain(times) and times > 0 and AR.AbilGain(item, AR.AbilWorth(item.d, times, type(result.turns) == "table" and result.turns[i] or nil)) then grew[#grew + 1] = { i = i, item = item } end
            end
            -- (and what it came with, the same: AR.OwnItem)
            for _, d in ipairs(f and AR.Abilities(f) or {}) do
                local times = used[d]
                if times == true then times = 1 end
                if not (f.slot and f.slot[d]) and plain(times) and times > 0 then
                    local item = AR.OwnItem(card, d, true)
                    if AR.AbilGain(item, AR.AbilWorth(d, times, type(result.turns) == "table" and result.turns[i] or nil)) then grew[#grew + 1] = { i = i, item = item, own = true } end
                end
            end
        end
        if AR.Pips(card) <= 0 then spent[i] = true end
    end
    if result.won then
        a.won = a.won + 1
        if boss.list then
            if boss.key then a.packs[boss.key] = (plain(a.packs[boss.key]) and a.packs[boss.key] or 0) + 1 end
        elseif boss.id then
            a.beaten[boss.id] = (plain(a.beaten[boss.id]) and a.beaten[boss.id] or 0) + 1
        end
    end
    -- (the zone's own count, shown nowhere yet)
    if str(boss.zone) then
        local t = a.lands[boss.zone]
        if type(t) ~= "table" then
            t = {}
            a.lands[boss.zone] = t
        end
        t.f = (plain(t.f) and t.f or 0) + 1
        if result.won then
            t.w = (plain(t.w) and t.w or 0) + 1
        end
    end
    local keep = {}
    for _, u in ipairs(a.party) do
        local card = AR.Find(a, u)
        if card and AR.Pips(card) > 0 then keep[#keep + 1] = u
        elseif card then AR.TeamRest(a, u) end
    end
    a.party = keep
    AR.Tidy(a)
    return xp, rose, spent, grew
end

-- A RECORD OF EVERY FIGHT (0.1.1120; `AR.RECORD = nil`: none kept). The
-- player: "are you keeping logs of all these curios battles so you can do
-- a balance pass later or assess the current balances?" Nothing was kept
-- but how many were fought and won; what was measured was measured on
-- fights the tests fight. Asked whether to keep one: "Keep a record". So
-- each fight that is settled leaves a small table in the saved file
-- (`MinimalUIDB.arenalog`: `n`, every fight ever counted; `list`, the last
-- `most`, oldest first): when, the build, how it ended and in how many
-- rounds, where and at what level, what was foretold (`cast`), by hand or
-- not, the mission's zone and step; each card of the party as it went in
-- (its creature's number or, for a player's card, its class; level, tier,
-- suit, row, health, attack, spell, the five stats, its abilities with
-- their levels, its weapon) and how it came out (health left, fallen, its
-- damage, what it took, prevented and healed, its share of the report's
-- score); each enemy the same, shorter. NO NAME IS KEPT: not a card's, not
-- a label, not a player's. Read from the saved file after a reload or a
-- logout (the game writes it only then). What is kept and how much are
-- this thread's.
AR.RECORD = { most = 300 }
function AR.RecordOf(party, boss, res, with)
    if type(res) ~= "table" or type(party) ~= "table" or type(boss) ~= "table" then return nil end
    with = type(with) == "table" and with or {}
    local meet = type(with.meet) == "table" and with.meet or {}
    local n = #party
    local function whole(v) return plain(v) and floor(v + 0.5) or nil end
    local rec = { t = time and time() or 0, v = ns.version, out = res.out, r = res.rounds, z = boss.zone or meet.z, lv = meet.lv,
        lone = (not boss.list) and true or nil, hand = with.hand and true or nil, cast = plain(with.cast) and floor(with.cast * 100 + 0.5) or nil,
        run = with.run, step = with.step, relic = with.relic, p = {}, e = {} }
    local okR, rep = pcall(AR.ReportOf, res, party, { boss = boss })
    local rows = okR and type(rep) == "table" and type(rep.rows) == "table" and rep.rows or {}
    for i, f in ipairs(party) do
        local row, ab, st = rows[i] or {}, {}, {}
        for _, d in ipairs(AR.Abilities(f) or {}) do ab[#ab + 1] = d .. tostring((type(f.alv) == "table" and plain(f.alv[d]) and f.alv[d]) or 1) end
        for j, k in ipairs(AR.STATS) do st[j] = whole(type(f.stats) == "table" and f.stats[k] or nil) or 0 end
        rec.p[i] = { id = (not f.pc) and f.id or nil, pc = f.pc and (str(f.cls) and f.cls or "?") or nil, lv = f.clv, q = f.q, s = f.suit, row = f.row == "back" and "b" or "f",
            hp = f.hp, atk = f.atk, sp = f.spell, st = table.concat(st, ","), ab = #ab > 0 and table.concat(ab, ",") or nil,
            arm = type(f.arm) == "table" and (tostring(f.arm.k) .. tostring(AR.ArmPower(f.arm.p))) or nil,
            left = whole(type(res.hp) == "table" and res.hp[i] or nil), fell = (type(res.fell) == "table" and res.fell[i]) and true or nil,
            gone = (type(res.left) == "table" and res.left[i]) and true or nil,
            d = whole(row.did or row.dealt), tk = whole(row.soaked or row.taken), pv = whole(row.prevented), hl = whole(row.healed),
            sc = plain(row.share) and floor(row.share * 100 + 0.5) or nil }
    end
    -- (the enemies: those there at first, then those who joined; what each
    -- had left is the last the fight said of it)
    local foes, left, fell = {}, {}, {}
    for _, f in ipairs(AR.FoesOf(boss) or {}) do foes[#foes + 1] = f end
    local here = #foes
    for _, f in ipairs(type(boss.aid) == "table" and boss.aid or {}) do foes[#foes + 1] = f end
    for _, e in ipairs(type(res.events) == "table" and res.events or {}) do
        if plain(e.t) and e.t > n then
            if plain(e.hp) then left[e.t] = e.hp end
            if e.k == "down" then fell[e.t] = true end
        end
    end
    for j, f in ipairs(foes) do
        local i = n + j
        local there = j <= here or (type(res.max) == "table" and res.max[i] ~= nil)
        if there then
            rec.e[#rec.e + 1] = { id = f.id, lv = f.mlv or f.lvl, rank = f.rank, hp = f.hp, atk = f.atk, sp = f.spell, row = f.row == "back" and "b" or "f",
                left = fell[i] and 0 or whole(left[i] or f.hp), fell = fell[i] or nil, aid = j > here and true or nil }
        end
    end
    return rec
end
-- (kept: the newest last, the oldest dropped past `most`)
function AR.RecordKeep(rec)
    local R = AR.RECORD
    if not R or type(rec) ~= "table" or type(MinimalUIDB) ~= "table" then return nil end
    local log = MinimalUIDB.arenalog
    if type(log) ~= "table" or type(log.list) ~= "table" then
        log = { n = 0, list = {} }
        MinimalUIDB.arenalog = log
    end
    log.n = (plain(log.n) and log.n or 0) + 1
    rec.n = log.n
    log.list[#log.list + 1] = rec
    while #log.list > R.most do table.remove(log.list, 1) end
    return log
end
-- WHAT EACH CARD'S RULES CHOSE, TURN BY TURN (0.1.1126; `AR.TRACE = nil`:
-- nothing kept). The player, of a card whose rules were "Attack, any enemy,
-- target has Mark / Attack, least health / Omen, any enemy", abilities
-- first: "it looks like [a card of mine] isn't abiding by the rules as
-- i've set and understand them - he wasn't targeting the lowest health mob
-- like everyone else, but there was no mark on a mob and Omen cooldown
-- wasn't ready." READ AND REPLAYED before anything was changed: the rules
-- on file are those of the picture; the party of that fight, by its rules
-- on file, over 60 and 300 dice, the way a live fight runs: of thousands of
-- that card's plain attacks NOT ONE went anywhere but to the least health
-- in its reach or to a marked enemy. A fight keeps no account of its
-- turns, so what was seen could not be read back. NOW IT CAN: for each
-- turn of a card, one line: the round ("+": a further turn), the card's
-- place in the party, the rule that fit by its place in the card's list
-- ("norule": none did; "hand": chosen by hand), what it did and on whom
-- (">7": the enemy at place 7; "~7": nobody said whom, the dice did;
-- ">p2": one of the party), every enemy's health then ("x": down or not
-- there yet) and which of them carried a Mark; and once for the fight,
-- who stands at which place (`who`: AR.TraceWho). The last `fights`
-- fights are kept in MinimalUIDB.arenatrace, newest last.
-- A plain attack without something that shoots reaches the front row
-- alone while one of it stands: "least health" is the least of THOSE.
AR.TRACE = { fights = 5, most = 600 }
function AR.TraceTurn(trace, round, a, ri, act, tgt, ally, near, st, n, N, more)
    local T = AR.TRACE
    if not T or type(trace) ~= "table" or #trace >= T.most then return end
    local hp, mk = {}, {}
    for i = n + 1, N do
        local s = st[i]
        hp[#hp + 1] = (s.dead or s.gone or s.away or s.hp <= 0) and "x" or tostring(floor(s.hp + 0.5))
        if s.fx and s.fx.mark and not (s.dead or s.away) then mk[#mk + 1] = i end
    end
    local on = (tgt and (">" .. tgt)) or (ally and (">p" .. ally)) or ((act == "strike" and near) and ("~" .. near)) or ""
    trace[#trace + 1] = "r" .. round .. (more and "+" or "") .. " p" .. a .. " " .. (ri > 0 and ("rule" .. ri) or (ri < 0 and "hand" or "norule"))
        .. " " .. tostring(act) .. on .. " | " .. table.concat(hp, " ") .. (#mk > 0 and (" | mark " .. table.concat(mk, " ")) or "")
end
-- WHO IS WHO in those lines (asked the same day: "why are we not keeping
-- names?"). There was no good reason: the file is the player's own and
-- has every card's name already; what is never repeated is a PLAYER'S
-- name, and a label is the player's own word for a card. So: a creature
-- by its own name, a player's card by its class and level, a label never.
function AR.TraceWho(all, n)
    local out = {}
    for i, f in ipairs(type(all) == "table" and all or {}) do
        local name = type(f) ~= "table" and "?" or (f.pc and ((str(f.cls) and f.cls or "player") .. " " .. tostring(f.clv or f.lvl or "?"))) or (str(f.name) and f.name or "?")
        out[i] = (i <= n and "p" or "") .. i .. " " .. name
    end
    return out
end
function AR.TraceKeep(res)
    local T = AR.TRACE
    if not T or type(res) ~= "table" or type(res.trace) ~= "table" or type(MinimalUIDB) ~= "table" then return nil end
    local log = MinimalUIDB.arenatrace
    if type(log) ~= "table" then
        log = {}
        MinimalUIDB.arenatrace = log
    end
    local who = res.trace.who
    res.trace.who = nil
    log[#log + 1] = { t = time and time() or 0, v = ns.version, out = res.out, r = res.rounds, who = who, turns = res.trace }
    while #log > T.fights do table.remove(log, 1) end
    return log
end
-- DUPLICATES. Two cards are of one kind when they are the same creature, or
-- the same player.
function AR.Same(x, y)
    if type(x) ~= "table" or type(y) ~= "table" or x == y then return false end
    if type(x.pc) == "table" or type(y.pc) == "table" then
        return type(x.pc) == "table" and type(y.pc) == "table" and str(x.pc.n) and x.pc.n == y.pc.n and x.pc.c == y.pc.c or false
    end
    return plain(x.id) and x.id == y.id or false
end
-- The other cards of a card's kind, in the order they were found.
function AR.Copies(a, card)
    local out = {}
    for _, other in ipairs(a.deck) do
        if AR.Same(card, other) then out[#out + 1] = other end
    end
    return out
end
local function takeOut(a, card)
    -- (what it had slotted is not lost with it: "inventoried, not spent")
    if type(card.ab) == "table" then
        for _, item in ipairs(card.ab) do
            if type(item) == "table" then a.abils[#a.abils + 1] = item end
        end
        card.ab = nil
    end
    if type(card.arm) == "table" then
        a.arms[#a.arms + 1] = card.arm
        card.arm = nil
    end
    for i = #a.deck, 1, -1 do
        if a.deck[i] == card then table.remove(a.deck, i) end
    end
    for i = #a.party, 1, -1 do
        if a.party[i] == card.u then table.remove(a.party, i) end
    end
    AR.TeamDrop(a, card.u)
    AR.Tidy(a)
end
-- The card of its kind a spent card's xp goes to: of the others of its
-- creature the one that has been given the most, the first found among
-- equals; none of a party locked in. (Claude's pick: until 0.1.1033 the xp
-- went to the card it was spent ON, where that was of its kind.)
function AR.Twin(a, card)
    local best, most = nil, -1
    for _, other in ipairs(AR.Copies(a, card)) do
        local xp = AR.XpOf(other)
        if not held(a, other.u) and xp > most then best, most = other, xp end
    end
    return best
end
-- What a card gives when it is spent for points: what its tier is worth
-- and what it had not placed (AR.Worth), and every point placed on it.
function AR.SpendGives(card)
    local _, had = AR.Points(card)
    return AR.Worth(card) + had
end
-- A CARD SPENT (0.1.1033): it is gone, and its points wait in the deck
-- (`a.pts`) to be placed on any card, as a level's points are. All the xp
-- it was ever given, and AR.FOLD_XP for each tier of it, goes to another
-- card of its creature where there is one (AR.Twin). What was slotted on it
-- and the weapon it held are in the tray again (takeOut). An earned card is
-- never given up, nor a card of a party locked in. Returns the points, the
-- twin, the xp, the levels the twin rose; or nil (nothing is lost by the
-- asking).
-- (Until 0.1.1033 a card was spent ON a card of the party, for points of a
-- stat the spent one was good at, picked from a menu of every card and
-- stat. The player: "we need to adjust this "spend" as well".)
function AR.Spend(a, u)
    local card = AR.Find(a, u)
    if not card or AR.Kept(card) or held(a, u) then return nil end
    local got = AR.SpendGives(card)
    local twin, xp, rose = AR.Twin(a, card), 0, 0
    if twin then
        xp = AR.XpOf(card) + AR.FOLD_XP * (AR.TierOf(card))
        rose = AR.Gain(twin, xp)
    end
    takeOut(a, card)
    a.pts = a.pts + got
    a.folded = a.folded + 1
    return got, twin, xp, rose
end
-- A card given up for luck. Returns the lucky finds it gave, or nil.
-- (Until 0.1.1057 only a card there was another of. The player: "how do i
-- offer a card for luck? all i see is Spend, and then it pops up offering
-- 1 stat point. seems like "offering" should also be available?")
function AR.Offer(a, u)
    local card = AR.Find(a, u)
    if not card or AR.Kept(card) or held(a, u) then return nil end
    local luck = (select(2, AR.TierOf(card))).luck
    takeOut(a, card)
    a.luck, a.offered = a.luck + luck, a.offered + 1
    return luck
end
-- What a card came with: its abilities, less what is slotted on it.
function AR.Innate(card, k)
    local out = {}
    local f = type(card) == "table" and AR.OfCard(card, k) or nil
    if not f then return out end
    for _, d in ipairs(AR.Abilities(f)) do
        if not (f.slot and f.slot[d]) then out[#out + 1] = d end
    end
    return out
end
-- WHAT A CARD CAME WITH IS NEVER TAKEN OFF IT (0.1.1039). From 0.1.1004
-- a card could be given up for ONE ability it came with (AR.Claim, the
-- menu's "abil:<d>"), at a level by its tier. The player, 2026-12-16:
-- "innate should never be removed, spent, or salvaged. if a card is spent,
-- the innate is lost with it." So there is no such choice any more: a card
-- is spent for points or offered for luck, and what it came with, and the
-- level that had reached (AR.OwnItem), goes with it.

-- REST. Stamina comes back only while YOU rest (the player: "rest to
-- recover"): the game's own resting, at an inn or in a city, logged in or
-- out. `a.rest` is the time rest is counted up to, there only while you
-- rest; so logging out at an inn you have rested when you come back.
-- ONE CLOCK FOR ALL YOUR CHARACTERS (0.1.980). The player: "despite the
-- cards being shared between characters, if i log over to an alternate
-- character, the vigor pips all return. is this expected?" It was what
-- the code did and nobody's intent: the clock was kept per character
-- (`a.inn[character]`), so every character left at an inn went on resting
-- for as long as it was not played, and logging onto it handed the shared
-- deck hours of rest at once (on file that day: seven such clocks, one
-- running 32 hours). Now the deck has one clock: it runs while the
-- character you are ON rests, and through a logout made from a resting
-- character until the next login, whoever logs in. The clocks of before
-- are let go and give nothing. READ in the game's source for this build, not
-- tried: `IsResting()` (PlayerScriptDocumentation.lua; the game's own xp bar
-- and player frame ask it) and PLAYER_UPDATE_RESTING. At a real logout the
-- character is already gone when PLAYER_LOGOUT comes (Alts.lua, 0.1.812),
-- so resting is believed only while the character is there, and the logout
-- goes by the last answer. What happened is counted in words in
-- MinimalUIDB.arenarest: READ IT FIRST.
local function restNote(what)
    if not MinimalUIDB then return end
    local t = MinimalUIDB.arenarest
    if type(t) ~= "table" then
        t = {}
        MinimalUIDB.arenarest = t
    end
    t[what] = (t[what] or 0) + 1
end
local function there()
    local ok, hp = pcall(UnitHealthMax, "player")
    if not ok or secret(hp) then return true end
    return type(hp) == "number" and hp > 0
end
-- Are you resting: asked of the game while the character is there, else
-- the last answer.
function AR.Resting()
    if type(IsResting) ~= "function" then
        if not AR.noRest then
            AR.noRest = true
            restNote("the game has no way to ask whether you rest")
        end
    elseif there() then
        local ok, r = pcall(IsResting)
        if ok and not secret(r) then AR.resting = r and true or false end
    end
    return AR.resting == true
end
-- The rest this character has had since it was last counted, onto the
-- deck. Returns the pips given back.
function AR.RestNow()
    local a = AR.Bank()
    if not a then return 0 end
    local was, now = a.rest, time and time() or 0
    if not plain(was) then return 0 end
    a.rest = now
    if now <= was then return 0 end
    return AR.Rest(a, now - was)
end
-- A look: what was rested until now is counted, then the game is asked
-- anew. `why`: "login" counts the time away. Returns the pips given back.
function AR.RestLook(why)
    local a = AR.Bank()
    if not a then return 0 end
    if a.inn ~= nil then
        a.inn = nil
        restNote("the rest clocks kept for each character were let go")
    end
    local got = AR.RestNow()
    if why == "login" and got > 0 then restNote("came back rested: stamina given back") end
    local was = AR.resting
    local on = AR.Resting()
    if on and not plain(a.rest) then a.rest = time and time() or 0 end
    if not on then a.rest = nil end
    if was ~= nil and on ~= (was == true) then restNote(on and "resting began" or "resting ended") end
    return got
end
-- You are leaving: counted up to now by the last answer, and nothing asked.
function AR.RestLeave()
    AR.RestNow()
    restNote(AR.resting == true and "left while resting" or "left while not resting")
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
-- The colour of a tier: the game's own for that quality where it can be
-- read (not for the lowest, whose is plain white), else ours.
function AR.TierColor(q)
    local c = q > 1 and ITEM_QUALITY_COLORS and ITEM_QUALITY_COLORS[q]
    if type(c) == "table" and plain(c.r) and plain(c.g) and plain(c.b) then return { c.r, c.g, c.b } end
    return AR.TIERS[q].color
end
function AR.Tell(card, lucky)
    if not card then return end
    local q, tier = AR.TierOf(card)
    local c = AR.TierColor(q)
    local word = string.format("|cff%02x%02x%02x%s|r", c[1] * 255, c[2] * 255, c[3] * 255, q >= 4 and tier.word:upper() or tier.word)
    ns:Print("A card! " .. (card.n or "Someone") .. " (" .. word .. ") joins your deck." .. (lucky and " A lucky find." or "") .. " (/men curios)")
    AR.Sound(q >= 4 and "great" or "find")
    if AR.Fanfare then pcall(AR.Fanfare, card, lucky) end
    if AR.Found then pcall(AR.Found, card) end
end
-- The tier of a find, never under `least`. With luck left it is rolled
-- twice and the better kept, and one lucky find is spent. Returns the
-- tier, and whether luck was spent.
function AR.FindTier(a, roll, least)
    local q = AR.TierRoll(roll, least)
    if a.luck <= 0 then return q, false end
    a.luck = a.luck - 1
    return max(q, AR.TierRoll(roll, least)), true
end
function AR.TellAbil(item)
    if not item then return end
    ns:Print("An ability! " .. AR.AbilWord(item) .. ". (/men curios)")
    AR.Sound("find")
    if AR.AbilFanfare then pcall(AR.AbilFanfare, item) end
end
-- A kill's other throw, apart from the card's: an ability, any of them from
-- any creature ("from all classes and mobs ... random drops"). Its own throw,
-- so that a card is found as often as before.
-- WHAT DROPS WHAT (0.1.1003; Claude's): a creature leans to the schools
-- of its kind and of what it does itself. AR.ABIL_LEAN of its abilities
-- are of those schools, the rest any of the hundred.
AR.ABIL_LEAN = 0.6
AR.LEANS = {
    Beast = { "fang", "wild", "venom" }, Critter = { "fang", "wild" }, Humanoid = { "iron" }, Undead = { "grave", "hex" },
    Demon = { "hex", "ember", "grave" }, Elemental = { "ember", "frost", "storm" }, Dragonkin = { "ember", "iron" },
    Giant = { "iron", "wild" }, Mechanical = { "iron", "storm" },
}
AR.LEAN_KEYS = { { "sorcery", "storm" }, { "sorcery", "frost" }, { "sorcery", "ember" }, { "mend", "grace" }, { "venom", "venom" }, { "plague", "grave" }, { "bane", "grave" }, { "hex", "hex" }, { "stun", "iron" } }
function AR.SchoolsOf(f)
    local set = {}
    if type(f) ~= "table" then return set end
    for _, s in ipairs(AR.LEANS[f.t or ""] or {}) do set[s] = true end
    for _, k in ipairs(AR.LEAN_KEYS) do
        if type(f.keys) == "table" and f.keys[k[1]] then set[k[2]] = true end
    end
    return set
end
function AR.AbilPool(f)
    local set, out = AR.SchoolsOf(f), {}
    for _, d in ipairs(AR.ABILS) do
        if set[AR.ABIL[d].school or ""] then out[#out + 1] = d end
    end
    return out
end
function AR.AbilRoll(a, f, roll)
    if roll() >= (AR.ABIL_DROP[f.rank or ""] or AR.ABIL_DROP.kill) then return nil end
    local pool, own = AR.ABILS, AR.AbilPool(f)
    if #own > 0 and roll() < AR.ABIL_LEAN then pool = own end
    local item = AR.AbilNew(a, pool[min(#pool, floor(roll() * #pool) + 1)])
    AR.TellAbil(item)
    return item
end
-- WHERE THINGS COME FROM (0.1.1098; the draft of 2026-12-19, see
-- dist/ARENA.md). The player: "let's draft this with cards only" (what a
-- real kill gives), and abilities from the fights of the table: "let's not
-- try to tie ability drops to whether the enemy is using that ability,
-- there's too many cool abilities that could drop to tie it to a target's
-- loadout IMO". So a kill no longer throws for an ability (AR.KILL_ALSO:
-- what a kill throws for beside its card; the weapon's throw stays until a
-- run gives weapons), and a WON fight does: any ability of them all, more
-- often the less likely the win looked ("the chance of an ability rises
-- with how tough the pack was": Claude's, confirmed; otherwise the weakest
-- pack is the best farm). The numbers are Claude's, from the pace of
-- before: a pack is about five creatures and a kill was 1 in 30, so an
-- even fight is about 1 win in 6.
-- MORE OFTEN (0.1.1136). The player: "let's tweak the drop rate on
-- abilities a bit. it feels like i'm not getting anything." READ FIRST, the
-- record of fights (16 kept): 9 won, 8 of them foretold at 100 in 100 and
-- one at 85; every fight foretold under 70 was lost or fled. So the wins
-- there are, are the sure ones, and each paid the least: 1 in 25, less
-- than half an ability over the nine. The slope pays for wins that mostly
-- do not happen; it is the least that decides the pace. From 1 in 25 to
-- 1 in 10 where the win was sure, from about 1 in 6 to 1 in 4 where it
-- was even, from 3 in 10 to 2 in 5 where it looked lost (before:
-- `{ least = 0.04, most = 0.30 }`). The numbers are Claude's.
-- THE PLAYER'S OWN NUMBERS (0.1.1137): "let's do 1 in 15, 1 in 6, 1 in
-- 3." Three points and no longer a straight line (halfway between 1 in 15
-- and 1 in 3 is 1 in 5), so the even fight has a number of its own
-- (`even`; none: halfway) and the chance runs straight from the sure win
-- to the even one and from the even one to the one that looked lost.
AR.KILL_ALSO = { abil = false, arm = false }
AR.WIN_ABIL = { least = 1 / 15, even = 1 / 6, most = 1 / 3 }
-- How often a win forecast at `p` (0 to 1) gives an ability.
function AR.WinChance(p)
    local W = AR.WIN_ABIL
    if type(W) ~= "table" then return 0 end
    p = max(0, min(1, plain(p) and p or 0.5))
    local mid = plain(W.even) and W.even or (W.least + W.most) / 2
    if p >= 0.5 then return mid + (W.least - mid) * (p - 0.5) * 2 end
    return W.most + (mid - W.most) * p * 2
end
-- A fight's own throw: the ability found, in the tray and not yet told
-- (the table tells it when the fight is over on it), or nil.
function AR.WinFind(a, result, p, roll)
    if type(a) ~= "table" or type(result) ~= "table" or not result.won then return nil end
    local chance = AR.WinChance(p)
    if chance <= 0 then return nil end
    roll = roll or dice
    if roll() >= chance then return nil end
    return AR.AbilNew(a, AR.ABILS[min(#AR.ABILS, floor(roll() * #AR.ABILS) + 1)])
end
local function killCard(a, id, f, roll)
    local how = AR.FIND[f.rank or ""]
    if roll() >= (how and how.chance or AR.DROP.kill) then return nil end
    local pal = AR.GroupCard(roll)
    local q, lucky = AR.FindTier(a, roll, how and how.floor or 1)
    local card = AR.Add(a, pal and { pc = pal, q = q } or { id = id, q = q })
    card.how, card.at = pal and "group" or "kill", AR.Where()
    pcall(AR.GiftRoll, card, roll)
    AR.Tell(card, lucky)
    return card
end
function AR.KillRoll(id, roll)
    local a = AR.Bank()
    if not a or not plain(id) or id <= 0 then return nil end
    roll = roll or dice
    local f = AR.Fighter(id, 1)
    if not f then return nil end
    -- (a faction's hero is earned by standing, never found: no throw for
    -- its card. The throw for an ability is as for anything killed.)
    local also = type(AR.KILL_ALSO) == "table" and AR.KILL_ALSO or {}
    if AR.IsHero(id, f.name) then
        local item = also.abil and AR.AbilRoll(a, f, roll) or nil
        return nil, item, also.arm and AR.ArmRoll(a, f, roll) or nil
    end
    a.rolls = a.rolls + 1
    local card = killCard(a, id, f, roll)
    -- (the ability's throw, then the weapon's: 0.1.1028; which of them a
    -- kill still makes: AR.KILL_ALSO)
    local item = also.abil and AR.AbilRoll(a, f, roll) or nil
    return card, item, also.arm and AR.ArmRoll(a, f, roll) or nil
end
function AR.TalkRoll(id, roll)
    local a = AR.Bank()
    if not a or not plain(id) or id <= 0 then return nil end
    roll = roll or dice
    -- (nor does a talk with a faction's hero throw for its card)
    if AR.IsHero(id) then return nil end
    local day = floor((time and time() or 0) / 86400)
    if a.talkDay ~= day then a.talkDay, a.talked = day, {} end
    if a.talked[id] then return nil end
    a.talked[id] = day
    local mine = (UnitLevel and select(2, pcall(UnitLevel, "player"))) or nil
    local f = AR.Fighter(id, 1, true, plain(mine) and mine or nil)
    if not f then return nil end
    a.rolls = a.rolls + 1
    if roll() >= AR.DROP.talk then return nil end
    local q, lucky = AR.FindTier(a, roll, 1)
    local card = AR.Add(a, { id = id, l = f.lvl, q = q })
    card.how, card.at = "talk", AR.Where()
    pcall(AR.GiftRoll, card, roll)
    AR.Tell(card, lucky)
    return card
end

-- EARNED CARDS (0.1.934). The player: "how to leverage achievements to
-- 'earn' cards. discover the whole zone? earn a card that represents
-- something happening in that zone's story or quests or discoveries (elwynn
-- forest, Hogger, example)"; and to the plan as put to them: "Build it".
-- ON RECORD (/men arena legacy, 2026-12-13): the game has an achievement
-- "Explore <zone>" for each of 43 zones ("Explore X, revealing the covered
-- areas of the world map."), and its calls answer before the Legacy panel
-- opens. They are found by those English words, not by their numbers.
-- A zone explored gives that zone's SIGNATURE card: never found, only
-- earned, of the tier AR.FEAT_TIER, and never given up. Whose card it is:
-- the pick for the zone (AR.PICKS, by the creature's name) once you have
-- killed it; with no pick, the best creature of rank you have killed there
-- (AR.ZoneCards). While there is none the card is OWED and comes with the
-- kill. MEASURED on the player's own book that day: the rule alone ties
-- Hogger with another elite of his level, and has nobody for a zone that
-- was explored with no creature of rank killed in it: hence pick and owing.
-- What was seen and done is in MinimalUIDB.arenafeat, in words.
AR.FEAT_TIER, AR.FEAT_LINES = 4, 3
AR.PICKS = { ["Elwynn Forest"] = "Hogger" }
AR.EXPLORE, AR.EXPLORE_SAYS = "^Explore (.+)$", "revealing"
-- How good a signature a creature of rank makes: a boss; a rare one (each
-- is one of a kind); an elite. An elite met at several levels is most often
-- one of many, and comes after every elite of one level.
AR.SIGN = { worldboss = 4, rareelite = 3, rare = 3, elite = 2 }
local function featNote(what)
    local db = MinimalUIDB
    if type(db) ~= "table" then return end
    if type(db.arenafeat) ~= "table" then db.arenafeat = {} end
    local t = db.arenafeat
    t[#t + 1] = what
    while #t > 12 do table.remove(t, 1) end
end
-- The game's "Explore <zone>" achievements: { zone, id, done, mine (earned
-- by this character) }, by zone; or nil and why not.
function AR.Explored()
    if type(GetCategoryList) ~= "function" or type(GetCategoryNumAchievements) ~= "function" or type(GetAchievementInfo) ~= "function" then
        return nil, "the game's achievement calls are not there"
    end
    local okC, cats = pcall(GetCategoryList)
    if not okC or type(cats) ~= "table" then return nil, "the game gave no list of categories" end
    local out, seen = {}, {}
    for _, cat in ipairs(cats) do
        local okN, total = pcall(GetCategoryNumAchievements, cat)
        total = okN and plain(total) and total or 0
        for i = 1, min(total, 400) do
            local okA, id, name, _, complete, _, _, _, desc, _, _, _, _, mine = pcall(GetAchievementInfo, cat, i)
            local zone = okA and str(name) and name:match(AR.EXPLORE) or nil
            if zone and str(desc) and desc:lower():find(AR.EXPLORE_SAYS, 1, true) and not seen[zone] then
                seen[zone] = true
                out[#out + 1] = { zone = zone, id = plain(id) and id or nil, done = complete == true, mine = mine == true }
            end
        end
    end
    table.sort(out, function(x, y) return x.zone < y.zone end)
    return out
end
-- The creatures of rank you have KILLED in a zone, the best signature
-- first: { id, name, lvl, w }. From your own record alone (what others
-- sent says nothing of what you did).
function AR.ZoneCards(zone)
    local out = {}
    for id, r in pairs(bookOf() or {}) do
        if plain(id) and id > 0 and type(r) == "table" and str(r.n) and type(r.z) == "table" and r.z[zone] ~= nil and plain(r.k) and r.k > 0 and not AR.IsHero(id, r.n) then
            local w = AR.SIGN[rankOf(r) or ""]
            local ok, f = pcall(AR.Fighter, id, 1)
            if w and ok and f then
                if w == AR.SIGN.elite and plain(r.lo) and plain(r.hi) and r.lo ~= r.hi then w = w - 1 end
                out[#out + 1] = { id = id, name = f.name, lvl = f.lvl, w = w }
            end
        end
    end
    table.sort(out, function(x, y)
        if x.w ~= y.w then return x.w > y.w end
        if x.lvl ~= y.lvl then return x.lvl > y.lvl end
        if x.name ~= y.name then return x.name < y.name end
        return x.id < y.id
    end)
    return out
end
-- Whose card a zone's signature is, now: the creature's number, or nil
-- while it is owed; and the pick's name where the zone has one.
function AR.ZoneSign(zone)
    local pick = AR.PICKS[zone]
    if not pick then
        local list = AR.ZoneCards(zone)
        return list[1] and list[1].id or nil, nil
    end
    local best
    for id, r in pairs(bookOf() or {}) do
        if plain(id) and id > 0 and type(r) == "table" and r.n == pick and plain(r.k) and r.k > 0 and (not best or id < best) then
            local ok, f = pcall(AR.Fighter, id, 1)
            if ok and f then best = id end
        end
    end
    return best, pick
end
-- What an owed card waits for, in words.
function AR.OwedWords(zone)
    local pick = AR.PICKS[zone]
    if pick then return "Its signature card is " .. pick .. ": defeat " .. pick .. " and the card is yours." end
    return "Its signature card will be the first rare or elite creature you defeat there."
end
-- A zone seen explored: its card if there is one to give, else the owing
-- is said (once). What is to be told goes into `lines`.
local function featGive(a, zone, rec, lines)
    local id = AR.ZoneSign(zone)
    if not id then
        if not rec.told then
            rec.told = true
            lines[#lines + 1] = { zone = zone, words = zone .. " is explored. " .. AR.OwedWords(zone) }
        end
        return nil
    end
    local card = AR.Add(a, { id = id, q = AR.FEAT_TIER }, true)
    card.z = zone
    rec.u, rec.id, rec.got = card.u, id, time and time() or 0
    a.feats = a.feats + 1
    local q, tier = AR.TierOf(card)
    local c = AR.TierColor(q)
    lines[#lines + 1] = { zone = zone, card = card, words = zone .. " is explored! " .. (card.n or "Its creature") .. " ("
        .. string.format("|cff%02x%02x%02x%s|r", c[1] * 255, c[2] * 255, c[3] * 255, tier.word:upper()) .. ") joins your deck as its signature card. (/men curios)" }
    return card
end
-- What a look or a kill brought, said: each line, or one line for many (a
-- first look can find a whole continent explored). Returns the cards given.
function AR.FeatSay(lines)
    if #lines == 0 then return 0 end
    local given = 0
    for _, l in ipairs(lines) do
        if l.card then given = given + 1 end
        featNote(l.card and ("given: " .. l.zone .. " = " .. (l.card.n or "?")) or ("owed: " .. l.zone))
    end
    if #lines <= AR.FEAT_LINES then
        for _, l in ipairs(lines) do ns:Print(l.words) end
    else
        local owed = #lines - given
        ns:Print(#lines .. " zones are explored: " .. given .. (given == 1 and " signature card joins" or " signature cards join") .. " your deck"
            .. (owed > 0 and (", " .. owed .. (owed == 1 and " is" or " are") .. " owed") or "") .. ". (/men curios)")
    end
    if given > 0 then AR.Sound("great") end
    -- (each signature card given is shown, as many as may wait)
    for _, l in ipairs(lines) do
        if l.card and AR.Fanfare then pcall(AR.Fanfare, l.card) end
    end
    if AR.Found then pcall(AR.Found) end
    return given
end
-- The game asked which zones are explored (`earnedID`: an achievement the
-- game has just announced, taken as done whatever the list says yet).
-- Returns the cards given.
function AR.FeatLook(why, earnedID)
    local a = AR.Bank()
    if not a then return 0 end
    local list, err = AR.Explored()
    if not list then
        if AR.featLast ~= err then
            AR.featLast = err
            featNote((why or "look") .. ": " .. err)
        end
        return 0
    end
    local lines, done, mine = {}, 0, 0
    for _, e in ipairs(list) do
        if e.done or (earnedID ~= nil and e.id == earnedID) then
            done = done + 1
            if e.mine then mine = mine + 1 end
            local rec = a.earned[e.zone]
            if type(rec) ~= "table" then
                rec = { a = e.id, t = time and time() or 0 }
                a.earned[e.zone] = rec
            end
            if not rec.u then featGive(a, e.zone, rec, lines) end
        end
    end
    AR.zones = #list
    local sum = #list .. " zones to explore, " .. done .. " explored (" .. mine .. " by this character)"
    if AR.featLast ~= sum then
        AR.featLast = sum
        featNote((why or "look") .. ": " .. sum)
    end
    return AR.FeatSay(lines)
end
-- Something was killed: a card owed may be there to give now.
function AR.FeatKill()
    local a = AR.Bank()
    if not a then return 0 end
    local zones, lines = {}, {}
    for zone, rec in pairs(a.earned) do
        if type(rec) == "table" and not rec.u then zones[#zones + 1] = zone end
    end
    if #zones == 0 then return 0 end
    table.sort(zones)
    for _, zone in ipairs(zones) do featGive(a, zone, a.earned[zone], lines) end
    return AR.FeatSay(lines)
end
-- The zones explored, by name: { zone, name (its card's; none: owed),
-- q (the card's tier), owed (what it waits for) }.
function AR.FeatList(a)
    local out = {}
    for zone, rec in pairs(a.earned) do
        if type(rec) == "table" then
            local card = rec.u and AR.Find(a, rec.u) or nil
            local f = (not card and plain(rec.id)) and AR.Fighter(rec.id, 1) or nil
            out[#out + 1] = { zone = zone, name = rec.u and (card and card.n or (f and f.name) or "its card") or nil,
                q = card and (AR.TierOf(card)) or AR.FEAT_TIER, owed = not rec.u and AR.OwedWords(zone) or nil }
        end
    end
    table.sort(out, function(x, y) return x.zone < y.zone end)
    return out
end
-- The same in a few words, for the window's foot: "" with none explored.
function AR.FeatLine(a)
    local cards, owed = 0, 0
    for _, z in ipairs(AR.FeatList(a)) do
        if z.name then cards = cards + 1 else owed = owed + 1 end
    end
    if cards + owed == 0 then return "" end
    return "Explorer: " .. (cards > 0 and (cards .. (cards == 1 and " card" or " cards")) or "") .. (cards > 0 and owed > 0 and " · " or "") .. (owed > 0 and (owed .. " owed") or "")
end

-- FACTION HEROES (0.1.1014). The player: "let's do faction heroes as
-- faction reputation grows. different heroes at different tiers of
-- reputation, and ensure that random drops don't occur for those NPCs".
-- READ AND MEASURED FIRST: the game has no call from a creature to the
-- faction it is of (its reputation calls go by the faction, its unit calls
-- say Alliance or Horde and no more), and the book keeps a faction only
-- for what a kill paid (five on file). So WHO a faction's heroes are is a
-- list kept here, by the faction's name and the hero's (AR.HEROES), as
-- AR.PICKS is for a zone's signature. EVERY NAME IN IT IS CLAUDE'S, from
-- the old world's people, UNSEEN in this game (the creatures' numbers on
-- file are the old world's for the seven that could be checked; that says
-- nothing of who stands where today). A second name in a list is another
-- name the same hero may go by. A name the game never shows is a card
-- never given: /men arena heroes says who is waited for.
-- A STANDING REACHED gives that standing's hero (AR.HERO_AT: the game's
-- number for the standing -> the card's tier; Honored a Rare card, Revered
-- an Epic, Exalted a Legendary: Claude's, and so is leaving Friendly out:
-- whether a character begins Friendly with its own people is not known
-- here). Never found, only earned, never given up, as a zone's signature
-- card is. The card needs the creature: from the book where it is in it,
-- else from the Arena's own sight of it (AR.HeroSee: a hero targeted or
-- pointed at is kept; the book keeps nobody merely pointed at). Until
-- then the card is OWED.
-- NO CHANCE GIVES ONE OF THEM: a kill or a talk throws for no card of a
-- hero (AR.IsHero), whatever your standing, and a zone's signature is
-- never one. A kill's throw for an ABILITY is as it was (Claude's
-- reading: "random drops ... for those NPCs" is their cards).
AR.HERO_AT = { [6] = 3, [7] = 4, [8] = 5 }
AR.STANDING = { [6] = "Honored", [7] = "Revered", [8] = "Exalted" }
AR.HEROES = {
    { f = { "Stormwind" }, [6] = { "General Marcus Jonathan" }, [7] = { "Highlord Bolvar Fordragon" }, [8] = { "Anduin Wrynn", "King Anduin Wrynn", "King Varian Wrynn", "Varian Wrynn" } },
    { f = { "Ironforge" }, [6] = { "Senator Barin Redstone" }, [7] = { "High Explorer Magellas" }, [8] = { "King Magni Bronzebeard", "Magni Bronzebeard" } },
    { f = { "Darnassus" }, [6] = { "Shandris Feathermoon" }, [7] = { "Arch Druid Fandral Staghelm", "Fandral Staghelm" }, [8] = { "Tyrande Whisperwind" } },
    { f = { "Gnomeregan Exiles", "Gnomeregan" }, [6] = { "Tinkmaster Overspark" }, [7] = { "Master Mechanic Castpipe" }, [8] = { "High Tinker Mekkatorque" } },
    { f = { "Orgrimmar" }, [6] = { "Nazgrel" }, [7] = { "Eitrigg" }, [8] = { "Thrall" } },
    { f = { "Thunder Bluff" }, [6] = { "Baine Bloodhoof" }, [7] = { "Arch Druid Hamuul Runetotem", "Hamuul Runetotem" }, [8] = { "Cairne Bloodhoof" } },
    { f = { "Undercity" }, [6] = { "Bethor Iceshard" }, [7] = { "Varimathras" }, [8] = { "Lady Sylvanas Windrunner", "Sylvanas Windrunner" } },
    { f = { "Darkspear Trolls" }, [6] = { "Master Vornal" }, [7] = { "Master Gadrin" }, [8] = { "Vol'jin" } },
    { f = { "Booty Bay" }, [6] = { "\"Sea Wolf\" MacKinley" }, [7] = { "Fleet Master Seahorn" }, [8] = { "Baron Revilgaz" } },
    { f = { "Ratchet" }, [6] = { "Sputtervalve" }, [7] = { "Wharfmaster Dizzywig" }, [8] = { "Gazlowe" } },
    { f = { "Gadgetzan" }, [6] = { "Senior Surveyor Fizzledowser" }, [7] = { "Chief Engineer Bilgewhizzle" }, [8] = { "Marin Noggenfogger" } },
}
-- What was seen and done is in MinimalUIDB.arenahero, in words (the last
-- twelve).
function AR.HeroNote(what)
    local db = MinimalUIDB
    if type(db) ~= "table" then return end
    if type(db.arenahero) ~= "table" then db.arenahero = {} end
    local t = db.arenahero
    t[#t + 1] = what
    while #t > 12 do table.remove(t, 1) end
end
-- The standings a hero comes at, the lowest first.
function AR.HeroSteps()
    local out = {}
    for s in pairs(AR.HERO_AT) do out[#out + 1] = s end
    table.sort(out)
    return out
end
-- The game's own word for a standing.
function AR.StandingWord(s)
    local word = _G["FACTION_STANDING_LABEL" .. tostring(s)]
    return str(word) and word or AR.STANDING[s] or ("Standing " .. tostring(s))
end
-- Every hero's name: [name] = { e = its faction's entry, s = the standing }.
function AR.HeroNames()
    if AR.heroSet and AR.heroOf == AR.HEROES then return AR.heroSet end
    local set = {}
    for _, e in ipairs(AR.HEROES) do
        for s in pairs(AR.HERO_AT) do
            for _, name in ipairs(type(e[s]) == "table" and e[s] or {}) do set[name] = { e = e, s = s } end
        end
    end
    AR.heroSet, AR.heroOf = set, AR.HEROES
    return set
end
-- A hero the Arena saw and the book has not, as the book would give it.
function AR.HeroSheet(id)
    local db = MinimalUIDB
    local seen = type(db) == "table" and type(db.arena) == "table" and type(db.arena.heroSeen) == "table" and db.arena.heroSeen or nil
    local s = seen and seen[id] or nil
    if type(s) ~= "table" or not str(s.n) then return nil end
    local lvl = (plain(s.l) and s.l >= 1) and s.l or nil
    return { n = s.n, lo = lvl, hi = lvl, cl = str(s.cl) and s.cl or nil, t = str(s.t) and s.t or nil, np = true }
end
-- Whether a creature is one of the heroes (`name`: its name, where known).
function AR.IsHero(id, name)
    if not str(name) then
        local B = ns.Bestiary
        local ok, r = pcall(function() return B and B.view and B.view(id) end)
        name = (ok and type(r) == "table") and r.n or nil
        if not str(name) then
            local s = AR.HeroSheet(id)
            name = s and s.n or nil
        end
    end
    return str(name) and AR.HeroNames()[name] ~= nil or false
end
-- A hero's card, in words.
function AR.HeroWords(card)
    return "A hero of " .. tostring(card.h) .. ", earned at " .. AR.StandingWord(card.hs) .. ". Can't be given up."
end
-- The standings as the game tells them: { [faction] = { id, r, name } }
-- and how many; or nil and why not. (A faction under a header folded shut
-- is not in the game's list: AR.HeroLook asks for those by number.)
function AR.Standings()
    local R = C_Reputation
    if type(R) ~= "table" or type(R.GetNumFactions) ~= "function" or type(R.GetFactionDataByIndex) ~= "function" then
        return nil, "the game's reputation calls are not there"
    end
    local okN, total = pcall(R.GetNumFactions)
    if not okN or not plain(total) then return nil, "the game gave no count of factions" end
    local out, n = {}, 0
    for i = 1, min(total, 400) do
        local ok, d = pcall(R.GetFactionDataByIndex, i)
        if ok and type(d) == "table" and str(d.name) and plain(d.reaction) and not (d.isHeader == true and d.isHeaderWithRep ~= true) then
            if not out[d.name] then n = n + 1 end
            out[d.name] = { id = plain(d.factionID) and d.factionID or nil, r = d.reaction, name = d.name }
        end
    end
    return out, n
end
-- Whose card a standing's hero is, now: the creature's number, or nil
-- while nobody of those names is in the book or was seen. The name first
-- in the list before a later one, the lowest number of a name.
function AR.HeroId(a, names)
    local want, best, bestAt = {}, nil, nil
    for i, name in ipairs(type(names) == "table" and names or {}) do want[name] = i end
    local function try(id, name)
        local at = (plain(id) and id > 0 and str(name)) and want[name] or nil
        if not at or (bestAt and (at > bestAt or (at == bestAt and id >= best))) then return end
        local ok, f = pcall(AR.Fighter, id, 1, true)
        if ok and f then best, bestAt = id, at end
    end
    for id, r in pairs(bookOf() or {}) do
        if type(r) == "table" then try(id, r.n) end
    end
    for id, s in pairs(type(a.heroSeen) == "table" and a.heroSeen or {}) do
        if type(s) == "table" then try(id, s.n) end
    end
    return best
end
-- A standing seen reached: its hero's card if the hero is known, else the
-- owing is said (once). What is to be told goes into `lines`.
function AR.HeroGive(a, e, s, rec, lines)
    local fac, word = e.f[1], AR.StandingWord(s)
    local id = AR.HeroId(a, e[s])
    if not id then
        if not rec.told then
            rec.told = true
            lines[#lines + 1] = { fac = fac, s = s, words = word .. " with " .. fac .. ". Meet " .. e[s][1] .. " for the card." }
        end
        return nil
    end
    local mine = (UnitLevel and select(2, pcall(UnitLevel, "player"))) or nil
    local okF, f = pcall(AR.Fighter, id, 1, true, plain(mine) and mine or nil)
    local card = AR.Add(a, { id = id, l = (okF and f) and f.lvl or nil, q = AR.HERO_AT[s] }, true)
    card.h, card.hs = fac, s
    rec.u, rec.id, rec.got = card.u, id, time and time() or 0
    a.feats = a.feats + 1
    local q, tier = AR.TierOf(card)
    local c = AR.TierColor(q)
    lines[#lines + 1] = { fac = fac, s = s, card = card, words = word .. " with " .. fac .. "! " .. (card.n or "Its hero") .. " ("
        .. string.format("|cff%02x%02x%02x%s|r", c[1] * 255, c[2] * 255, c[3] * 255, tier.word:upper()) .. ") joins your deck. (/men curios)" }
    return card
end
-- What a look brought, said: each line, or one line for many. Returns the
-- cards given.
function AR.HeroSay(lines)
    if #lines == 0 then return 0 end
    local given = 0
    for _, l in ipairs(lines) do
        if l.card then given = given + 1 end
        AR.HeroNote(l.card and ("given: " .. l.fac .. " " .. l.s .. " = " .. (l.card.n or "?")) or ("owed: " .. l.fac .. " " .. l.s))
    end
    if #lines <= AR.FEAT_LINES then
        for _, l in ipairs(lines) do ns:Print(l.words) end
    else
        local owed = #lines - given
        ns:Print(#lines .. " standings reached: " .. given .. (given == 1 and " hero joins" or " heroes join") .. " your deck"
            .. (owed > 0 and (", " .. owed .. (owed == 1 and " is" or " are") .. " owed") or "") .. ". (/men curios)")
    end
    if given > 0 then AR.Sound("great") end
    for _, l in ipairs(lines) do
        if l.card and AR.Fanfare then pcall(AR.Fanfare, l.card) end
    end
    if AR.Found then pcall(AR.Found) end
    return given
end
-- The game asked how you stand with each faction that has heroes: a hero
-- for every standing reached. Returns the cards given.
function AR.HeroLook(why)
    local a = AR.Bank()
    if not a then return 0 end
    local list, err = AR.Standings()
    if not list then
        if AR.heroLast ~= err then
            AR.heroLast = err
            AR.HeroNote((why or "look") .. ": " .. err)
        end
        return 0
    end
    local lines, told, steps, R = {}, {}, AR.HeroSteps(), C_Reputation
    for _, e in ipairs(AR.HEROES) do
        local fac, d = e.f[1], nil
        for _, name in ipairs(e.f) do d = d or list[name] end
        local was = type(a.rep[fac]) == "table" and a.rep[fac] or nil
        -- (not in the list: under a header folded shut, asked for by number)
        if not d and was and plain(was.id) and type(R.GetFactionDataByID) == "function" then
            local ok, got = pcall(R.GetFactionDataByID, was.id)
            if ok and type(got) == "table" and plain(got.reaction) then d = { id = was.id, r = got.reaction, name = str(got.name) and got.name or was.n } end
        end
        if d then
            a.rep[fac] = { id = d.id or (was and was.id) or nil, r = d.r, n = d.name }
            told[#told + 1] = fac .. " " .. d.r
            for _, s in ipairs(steps) do
                if d.r >= s and type(e[s]) == "table" and str(e[s][1]) then
                    local key = fac .. ":" .. s
                    local rec = a.heroes[key]
                    if type(rec) ~= "table" then
                        rec = { t = time and time() or 0 }
                        a.heroes[key] = rec
                    end
                    if not rec.u then AR.HeroGive(a, e, s, rec, lines) end
                end
            end
        end
    end
    local sum = #AR.HEROES .. " factions with heroes, " .. #told .. " told by the game" .. (#told > 0 and (" (" .. table.concat(told, ", ") .. ")") or "")
    if AR.heroLast ~= sum then
        AR.heroLast = sum
        AR.HeroNote((why or "look") .. ": " .. sum)
    end
    return AR.HeroSay(lines)
end
-- A standing changed: one look a moment on, however many the game says.
function AR.HeroSoon()
    if AR.heroWait then return end
    AR.heroWait = true
    local function go()
        AR.heroWait = nil
        pcall(AR.HeroLook, "a standing changed")
    end
    if not (C_Timer and C_Timer.After and pcall(C_Timer.After, 1, go)) then go() end
end
-- Someone targeted or pointed at: a hero is kept (its number, level, rank
-- and kind), and a card owed for it is given. Returns whether it was one.
function AR.HeroSee(unit)
    local a = AR.Bank()
    if not a or type(UnitName) ~= "function" or type(UnitGUID) ~= "function" then return false end
    local okN, name = pcall(UnitName, unit)
    if not okN or not str(name) or not AR.HeroNames()[name] then return false end
    local okP, isP = pcall(UnitIsPlayer, unit)
    if not okP or secret(isP) or isP then return false end
    local okG, guid = pcall(UnitGUID, unit)
    if not okG or not str(guid) then return false end
    local kind, num = guid:match("^(%a+)%-%d+%-%d+%-%d+%-%d+%-(%d+)%-")
    local id = (kind == "Creature" or kind == "Vehicle") and tonumber(num) or nil
    if not id or id <= 0 then return false end
    local s, new = a.heroSeen[id], false
    if type(s) ~= "table" then
        s, new = {}, true
        a.heroSeen[id] = s
    end
    s.n = name
    local okL, lvl = pcall(UnitLevel, unit)
    if okL and plain(lvl) and lvl >= 1 then s.l = lvl end
    local okC, rank = pcall(UnitClassification, unit)
    if okC and str(rank) then s.cl = rank ~= "normal" and rank or nil end
    local okT, kindOf = pcall(UnitCreatureType, unit)
    if okT and str(kindOf) then s.t = kindOf end
    if new then
        AR.HeroNote("seen: " .. name)
        pcall(AR.HeroLook, "a hero seen")
    end
    return true
end
-- The standings reached, in the list's order: { fac, s, word, hero (the
-- name waited for), name (its card's; none: owed), q }.
function AR.HeroList(a)
    local out = {}
    for _, e in ipairs(AR.HEROES) do
        for _, s in ipairs(AR.HeroSteps()) do
            local rec = type(a.heroes) == "table" and a.heroes[e.f[1] .. ":" .. s] or nil
            if type(rec) == "table" then
                local card = rec.u and AR.Find(a, rec.u) or nil
                local f = (not card and plain(rec.id)) and AR.Fighter(rec.id, 1, true) or nil
                out[#out + 1] = { fac = e.f[1], s = s, word = AR.StandingWord(s), hero = type(e[s]) == "table" and e[s][1] or nil,
                    name = rec.u and (card and card.n or (f and f.name) or "its card") or nil, q = card and (AR.TierOf(card)) or AR.HERO_AT[s] }
            end
        end
    end
    return out
end
-- The same in a few words, for the window's foot: "" with none reached.
function AR.HeroLine(a)
    local cards, owed = 0, 0
    for _, h in ipairs(AR.HeroList(a)) do
        if h.name then cards = cards + 1 else owed = owed + 1 end
    end
    if cards + owed == 0 then return "" end
    return "Heroes: " .. (cards > 0 and (cards .. (cards == 1 and " card" or " cards")) or "") .. (cards > 0 and owed > 0 and " · " or "") .. (owed > 0 and (owed .. " owed") or "")
end
-- /men arena heroes: each faction the game told of, your standing, and
-- its heroes (yours, owed, or still ahead).
function AR.HeroReport(a)
    local out = {}
    for _, e in ipairs(AR.HEROES) do
        local fac = e.f[1]
        local d = type(a.rep[fac]) == "table" and a.rep[fac] or nil
        if d and plain(d.r) then
            local parts = {}
            for _, s in ipairs(AR.HeroSteps()) do
                local rec = a.heroes[fac .. ":" .. s]
                local state = type(rec) == "table" and (rec.u and "yours" or "owed") or nil
                if type(e[s]) == "table" and str(e[s][1]) then
                    parts[#parts + 1] = AR.StandingWord(s) .. " " .. e[s][1] .. (state and (" (" .. state .. ")") or "")
                end
            end
            out[#out + 1] = fac .. ", " .. AR.StandingWord(d.r) .. ": " .. table.concat(parts, " · ")
        end
    end
    if #out == 0 then out[1] = "None of the factions with heroes is in your reputation list yet." end
    return out
end

-- What happened, in words (the line under the cards). `all` = the party's
-- fighters and then the boss.
function AR.Words(e, all)
    local A, D = e.a and AR.Shown(all[e.a]), e.t and AR.Shown(all[e.t])
    if e.k == "hit" or e.k == "spell" then
        -- (a blow that suits made harder or softer says so)
        local sa, sd = AR.SUIT[all[e.a].suit or ""], AR.SUIT[all[e.t].suit or ""]
        local why = (e.s and sa and sd) and (e.s > 0 and (" " .. sa.word .. " beats " .. sd.word .. ".") or (" " .. sd.word .. " blunts " .. sa.word .. ".")) or ""
        if e.kv and AR.SCHOOL[e.sc or ""] then why = why .. (e.kv > 0 and " Weak to " or " Resists ") .. AR.SCHOOL[e.sc].word .. "." end
        return ((e.d and AR.ABIL[e.d]) and (AR.ABIL[e.d].word .. ": ") or "") .. A .. (e.k == "hit" and " hits " or " casts at ") .. D .. (e.more and " again" or "") .. " for " .. e.dmg .. "." .. why
    elseif e.k == "miss" then return A .. " misses " .. D .. "."
    elseif e.k == "skip" then return A .. " is stunned and loses its turn."
    elseif e.k == "tick" then return D .. " suffers " .. e.dmg .. " more."
    elseif e.k == "down" then return D .. ((e.t == #all or all[e.t].foe) and " is beaten!" or " falls.")
    elseif e.k == "stun" then return D .. " is stunned!"
    elseif e.k == "venom" then return D .. " is poisoned."
    elseif e.k == "bane" then return D .. " is hurt and keeps hurting."
    elseif e.k == "plague" then return D .. " is sickened and hits softer."
    elseif e.k == "hex" then return D .. " is cursed and will miss more."
    elseif e.k == "mend" then return A .. " mends " .. (e.a == e.t and "itself" or D) .. " for " .. e.heal .. "."
    elseif e.k == "guard" then return A .. " steps in front of the others."
    elseif e.k == "use" then return A .. ": " .. AR.ABIL[e.d].word .. "."
    elseif e.k == "fx" then return D .. " " .. AR.FX[e.fx].is .. "."
    elseif e.k == "regen" then return D .. " recovers " .. e.heal .. "."
    elseif e.k == "cleanse" then return D .. " is cleansed."
    elseif e.k == "cool" then return D .. " is ready " .. e.n .. (e.n == 1 and " turn" or " turns") .. " sooner."
    elseif e.k == "pay" then return A .. " pays " .. e.dmg .. " for " .. AR.ABIL[e.d].word .. "."
    elseif e.k == "leave" then return A .. " withdraws from the fight."
    elseif e.k == "join" then return D .. " joins the fight."
    elseif e.k == "rage" then return D .. " is enraged."
    elseif e.k == "stand" then return D .. " stands again."
    elseif e.k == "time" then return (type(all) == "table" and all[#all] and all[#all].foe) and "Time! The pack still stands." or "Time! The boss still stands." end
    return ""
end
-- A boss's tricks, in the order they are written on its card:
-- { key, word, short, long }. It uses them by chance.
AR.KEYS = {
    { "stun", "Stun", "its target loses a turn", "About one round in five an attack of its costs its target its next turn." },
    { "venom", "Venom", "poison, three turns", "About one round in three an attack of its poisons: a quarter of its attack, three turns running." },
    { "plague", "Plague", "its target hits softer", "About one round in three an attack of its makes its target hit a third softer for three turns." },
    { "hex", "Hex", "its target misses more", "About one round in three an attack of its makes its target miss far more often for three turns." },
    { "sorcery", "Sorcery", "a spell that never misses", "One attack in four it casts: a much harder attack that can't miss, and that reaches your back row." },
    { "bane", "Bane", "a lingering hurt", "About one round in three an attack of its leaves a hurt that bites for two more turns." },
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
function AR.Quotes(id)
    local B = ns.Bestiary
    local r = id and B and B.view and B.view(id)
    local out = {}
    for _, line in ipairs(type(r) == "table" and type(r.q) == "table" and r.q or {}) do
        if type(line) == "table" and str(line.t) and not line.u and line.k ~= "emote" and #line.t <= 64 then
            local words = line.t
            if B.Quotes and B.Quotes.Show then
                local ok, shown = pcall(B.Quotes.Show, words)
                if ok and str(shown) then words = shown end
            end
            if not words:find("%$") then out[#out + 1] = words end
        end
    end
    return out
end
function AR.Quote(id) return AR.Quotes(id)[1] end
-- (any one of them: the back of its card)
function AR.QuoteAny(id, roll)
    local list = AR.Quotes(id)
    if #list == 0 then return nil end
    local r = type(roll) == "function" and roll() or math.random()
    return list[max(1, min(#list, floor((plain(r) and r or 0) * #list) + 1))]
end
-- The deck as it is listed. `how`: "found" (the order the cards were
-- found in; also for a word not known), "party" (the party's first, in
-- their places), "strong" (attack times health, the most first), "tier",
-- "suit" (in the ring's order), "name". Cards alike in that stay in the
-- order found. `k`: the book's scale (for strength).
AR.SORTS = {
    { key = "found", label = "As found" }, { key = "party", label = "Party first" }, { key = "strong", label = "Strongest" },
    { key = "tier", label = "Tier" }, { key = "suit", label = "Suit" }, { key = "name", label = "Name" },
}
function AR.DeckList(a, how, k)
    local out, at = {}, {}
    for i, card in ipairs(a.deck) do out[i], at[card] = card, i end
    if how == "party" then
        local seat = {}
        for i, u in ipairs(a.party) do seat[u] = i end
        table.sort(out, function(x, y)
            local sx, sy = seat[x.u] or 99, seat[y.u] or 99
            if sx ~= sy then return sx < sy end
            return at[x] < at[y]
        end)
    elseif how == "strong" or how == "tier" or how == "suit" or how == "name" then
        local key = {}
        for _, card in ipairs(out) do
            local f = AR.OfCard(card, k or 1)
            local strength = f and f.hp * f.atk or -1
            if how == "strong" then key[card] = { -strength }
            elseif how == "tier" then key[card] = { -(AR.TierOf(card)), -strength }
            elseif how == "suit" then
                local n = #AR.SUITS + 1
                for i, sk in ipairs(AR.SUITS) do if f and f.suit == sk then n = i end end
                key[card] = { n, -strength }
            else key[card] = { tostring(AR.Shown(card) or (f and f.name) or "~"):lower() } end
        end
        table.sort(out, function(x, y)
            local kx, ky = key[x], key[y]
            for i = 1, #kx do
                if kx[i] ~= ky[i] then return kx[i] < ky[i] end
            end
            return at[x] < at[y]
        end)
    end
    return out
end
-- The list's thumb for `n` cards with the first in sight being number
-- `top` + 1, in a list `h` high showing `rows`: its height and how far
-- down it stands; nothing when all are in sight.
function AR.DeckThumb(n, top, rows, h)
    if n <= rows then return nil end
    local th = max(16, floor(h * rows / n + 0.5))
    return th, floor((h - th) * top / (n - rows) + 0.5)
end
-- How long, in words, for a tooltip: "5 min", "40 s".
function AR.Span(secs)
    if secs >= 90 then return floor(secs / 60 + 0.5) .. " min" end
    return max(1, floor(secs + 0.5)) .. " s"
end
-- THE GAME'S OWN ACHIEVEMENTS, for the earned cards to come. READ in the
-- game's source (Blizzard_LegacySystem; its "challenges" are achievements:
-- GetCategoryList, GetCategoryNumAchievements, GetAchievementInfo, and the
-- events ACHIEVEMENT_EARNED and CRITERIA_UPDATE). The player: the Legacy
-- panel opens only once a first legacy point is earned; whether the calls
-- answer before that is NOT KNOWN. `/men arena legacy` asks and writes what
-- they say to MinimalUIDB.arenalegacy (the gate's own number, the
-- categories with how many each holds and how many are done, and the ones
-- whose name or description speaks of exploring). Returns a line to print.
function AR.LegacyLook()
    local out = {}
    local function say(s) out[#out + 1] = s end
    if MinimalUIDB then MinimalUIDB.arenalegacy = out end
    local okR, renown = pcall(function() return C_MajorFactions.GetCurrentRenownLevel(Constants.LegacyConsts.LEGACY_REWARD_TRACK_FACTION_ID) end)
    say("the panel's gate (legacy renown, over nothing = open): " .. (okR and tostring(renown) or "can't be asked"))
    if type(GetCategoryList) ~= "function" then
        say("no GetCategoryList in this game")
        return "The game's achievement calls are not there. (On record.)"
    end
    local okC, cats = pcall(GetCategoryList)
    if not okC or type(cats) ~= "table" then
        say("GetCategoryList gave no list: " .. tostring(cats))
        return "The game gave no list of categories. (On record.)"
    end
    local all, done, explore = 0, 0, 0
    for _, cat in ipairs(cats) do
        local okI, title, parent = pcall(GetCategoryInfo, cat)
        local okN, total, completed = pcall(GetCategoryNumAchievements, cat)
        total, completed = okN and plain(total) and total or 0, okN and plain(completed) and completed or 0
        all, done = all + total, done + completed
        if #out < 140 then say("category " .. tostring(cat) .. " " .. (okI and str(title) and title or "?") .. (okI and plain(parent) and parent > 0 and (" (under " .. parent .. ")") or "") .. ": " .. total .. ", done " .. completed) end
        for i = 1, min(total, 400) do
            local okA, id, name, _, complete, _, _, _, desc = pcall(GetAchievementInfo, cat, i)
            if okA and str(name) then
                local words = (name .. " " .. (str(desc) and desc or "")):lower()
                if words:find("explor", 1, true) or words:find("discover", 1, true) then
                    explore = explore + 1
                    if #out < 220 then say("  exploring: " .. name .. " [" .. tostring(id) .. "]" .. (complete and " (done)" or "") .. (str(desc) and (": " .. desc) or "")) end
                end
            end
        end
    end
    say("in all: " .. #cats .. " categories, " .. all .. " achievements, " .. done .. " done, " .. explore .. " that speak of exploring")
    return "The game's achievements: " .. #cats .. " categories, " .. all .. " in all, " .. done .. " done, " .. explore .. " about exploring. (On record after a /reload.)"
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
    if boss.list then
        parts = { "pack" }
        for _, m in ipairs(boss.list) do parts[#parts + 1] = tostring(m.id) .. "/" .. m.hp .. "/" .. m.atk .. (m.row == "back" and "/b" or "") end
    end
    for _, f in ipairs(party) do
        parts[#parts + 1] = tostring(f.u) .. "/" .. f.hp .. "/" .. f.atk .. (f.row == "back" and "/b" or "")
        for _, r in ipairs(f.rules or {}) do parts[#parts + 1] = AR.RuleKey(r) end
        if f.asIs then parts[#parts + 1] = "listed" end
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
    -- (0.1.1035, "swap them all please": the fight sounds as the game's own
    -- auto-battles do, the adventures table's, each first in its list with
    -- what it took the place of after it. Which of them goes where is
    -- Claude's, by their names and by when the game's own code plays them
    -- (Blizzard_AdventuresCompleteScreen.lua); unheard. A miss, a stun, a
    -- withdrawal, the start and the call of time have none of that set.)
    hit    = { "UI_ADVENTURES_DAMAGE_SWEETENER_MEDIUM", 165960, "PUT_DOWN_SMALL_CHAIN", 1212, "IG_ABILITY_ICON_DROP", 838 },
    spell  = { "UI_ADVENTURES_DAMAGE_SWEETENER_LARGE", 165961, "UI_POWER_AURA_GENERIC", 23287, "MAP_PING", 3175 },
    miss   = { "U_CHAT_SCROLL_BUTTON", 1115 },
    -- (0.1.1034. The player: "right now Regen sounds like an anvil being
    -- struck": it was the reforging sound, which is one. First now the heal
    -- of the game's own auto-battles, the adventures table's; unheard too.)
    mend   = { "UI_ADVENTURES_HEAL_FOLLOWER", 169288, "JEWEL_CRAFTING_FINALIZE", 10590 },
    -- (a guard, and a status that helps)
    guard  = { "UI_ADVENTURES_DEFENSIVE_SWEETENER", 166780, "ITEM_REPAIR", 7994, "KEY_RING_OPEN", 8938 },
    stun   = { "IG_CREATURE_AGGRO_SELECT", 873 },
    -- (a status that harms; and what takes them off)
    curse  = { "UI_ADVENTURES_AURA_APPLY", 165942, "IG_QUEST_LOG_ABANDON_QUEST", 846 },
    cleanse = { "UI_ADVENTURES_AURA_REMOVE", 165943, "UI_ADVENTURES_HEAL_FOLLOWER", 169288, "JEWEL_CRAFTING_FINALIZE", 10590 },
    leave  = { "IG_BACKPACK_CLOSE", 863 },
    fall   = { "UI_ADVENTURES_DEATH_FRIENDLY", 165950, "LFG_DENIED", 17341, "IG_QUEST_CANCEL", 879 },
    -- (an enemy down while another stands; the last one down is the win's)
    slain  = { "UI_ADVENTURES_DEATH_ENEMY", 165951 },
    win    = { "UI_ADVENTURES_ADVENTURE_SUCCESS_COMPLETE", 165974, "UI_RAID_BOSS_DEFEATED", 50111, "LFG_REWARDS", 17316, "IG_QUEST_LIST_COMPLETE", 878 },
    loss   = { "UI_ADVENTURES_ADVENTURE_FAILURE_COMPLETE", 165976, "UI_GARRISON_MISSION_COMPLETE_MISSION_FAIL_STINGER", 43503, "RAID_BOSS_EMOTE_WARNING", 12197, "IG_QUEST_LOG_ABANDON_QUEST", 846 },
    time   = { "ALARM_CLOCK_WARNING_3", 12889, "READY_CHECK", 8960 },
    level  = { "UI_GARRISON_COMMAND_TABLE_FOLLOWER_LEVEL_UP", 46893, "UI_AUTO_QUEST_COMPLETE", 23404, "IG_QUEST_LIST_COMPLETE", 878 },
    find   = { "UI_EPICLOOT_TOAST", 31578, "UI_BNET_TOAST", 18019, "LOOT_WINDOW_COIN_SOUND", 120 },
    -- (a find of one of the two highest tiers; a card folded or offered)
    great  = { "UI_LEGENDARY_LOOT_TOAST", 63971, "UI_EPICLOOT_TOAST", 31578, "UI_BNET_TOAST", 18019 },
    fold   = { "UI_REFORGING_REFORGE", 23291, "IG_ABILITY_ICON_DROP", 838 },
    seat   = { "IG_ABILITY_ICON_DROP", 838 },
    unseat = { "IG_ABILITY_CLOSE", 835 },
    no     = { "IG_QUEST_CANCEL", 879 },
    boss   = { "IG_ABILITY_PAGE_TURN", 836 },
    pick   = { "IG_CHARACTER_INFO_TAB", 841 },
}
-- THE PLAYER'S OWN SOUNDS (0.1.1051). The player, having listened: "sounds,
-- to start: wand = 569185; unarmed, randomized: 3748783, 3748781, 3748773,
-- 3748777; miss = 1302923; claws, randomized: 1332481, 1332478, 1332480,
-- 1332475, 1332476; heal = 1696828; stun = 567833". Numbers that large are
-- sound FILES, not the kits PlaySound takes (ASSUMED from their size; the
-- interface's source for this game names no call that plays a file, so
-- whether `PlaySoundFile` is here is NOT KNOWN: the saved `arenasound`
-- record says "played file N", "would not play file N" or "no
-- PlaySoundFile in this game"). So each is tried as a file, then as a kit,
-- and then the moment's list above is played as before. One of several by
-- the dice. A HIT'S SOUND GOES BY WHO HITS (AR.HitSound; the rule is
-- Claude's): with a wand "wand", with any other weapon "hit" as before,
-- with none "claws" for a beast and "unarmed" for anyone else, on either
-- side. Each of the three falls to a hit's list.
AR.SND.wand, AR.SND.unarmed, AR.SND.claws = AR.SND.hit, AR.SND.hit, AR.SND.hit
AR.SND_FILE = {
    wand = { 569185 },
    unarmed = { 3748783, 3748781, 3748773, 3748777 },
    claws = { 1332481, 1332478, 1332480, 1332475, 1332476 },
    miss = { 1302923 },
    mend = { 1696828 },
    stun = { 567833 },
    -- (0.1.1110; the player: "level up sound: 569593 in case we need it for
    -- levelups". Played first; what stood for it follows where the game
    -- will not play it.)
    level = { 569593 },
}
function AR.HitSound(f)
    if type(f) ~= "table" then return "hit" end
    if type(f.arm) == "table" then return f.arm.k == "wand" and "wand" or "hit" end
    return f.t == "Beast" and "claws" or "unarmed"
end
function AR.SndRoll(n) return math.random(n) end
-- A STUN IS HEARD IN THE HIT'S PLACE (0.1.1058). A turn has one sound, its
-- first, so a hit that stunned sounded as a hit and the stun's own sound
-- was never heard. Asked whether it should be ("Stun sound wins" / "Leave
-- it"), the player: "stun sound instead of hit sound". `at`: where `e`
-- stands in the fight's events; true where the same turn still stuns.
function AR.StunIn(ev, at, e)
    if type(ev) ~= "table" or type(e) ~= "table" or e.tn == nil or ev[at] ~= e then return false end
    local i = at
    while ev[i] and ev[i].tn == e.tn do
        if ev[i].k == "stun" then return true end
        i = i + 1
    end
    return false
end
-- (what a step of the fight sounds like; a tick of poison, a turn lost to
-- a stun and the call of time say nothing here)
AR.SND_OF = { hit = "hit", spell = "spell", miss = "miss", mend = "mend", guard = "guard", leave = "leave", stun = "stun", venom = "curse", plague = "curse", hex = "curse", bane = "curse", regen = "mend", cleanse = "cleanse" }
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
-- A sound by its number: a kit's (a number) or a sound file's ("f" and its
-- number). Whether the game played it.
function AR.SndPlay(ref)
    local file = type(ref) == "string" and tonumber(ref:match("^f(%d+)$")) or nil
    if file then
        if type(PlaySoundFile) ~= "function" then
            sndNote("no PlaySoundFile in this game")
            return false
        end
        local ok, will = pcall(PlaySoundFile, file, "SFX")
        if ok and will == true then snd.fileAnswers = true end
        return (ok and (will == true or (will == nil and not snd.fileAnswers))) and true or false
    end
    if not plain(ref) or type(PlaySound) ~= "function" then return false end
    local ok, played = pcall(PlaySound, ref, "SFX")
    if ok and played == true and not snd.answers then
        snd.answers = true
        sndNote("the game answers")
    end
    return (ok and (played == true or (played == nil and not snd.answers))) and true or false
end
-- SOUNDS BY EAR (0.1.1050). The player: "the sounds are still off, so i'll
-- do the sound auditions thing in a bit". The game plays any sound it has
-- by its number, but the interface's source names only the sounds of its
-- windows, so the numbers of real blows and spells are looked up outside
-- and heard here: `/men arena sound <n>` plays number n; `/men arena sound
-- <moment>` plays what a moment of the fight plays now; `/men arena sound
-- <moment> <n>` plays n and KEEPS it as that moment's sound
-- (`AR.db.sndPick`, played before the moment's own list; 0 lets it go);
-- `/men arena sound` names the moments. What is kept then goes into AR.SND.
function AR.SoundTry(words)
    if not AR.db then return "Curios is switched off." end
    local a, b = (type(words) == "string" and words or ""):match("^(%S*)%s*(%S*)$")
    -- (a number: tried as a kit, then as a sound file; "f" and a number: a
    -- file only. Answers "kit", "file" or nothing.)
    local function ref(w) return tonumber(w) ~= nil or w:match("^f%d+$") ~= nil end
    local function play(w)
        if tonumber(w) then
            if AR.SndPlay(tonumber(w)) then return "kit" end
            return AR.SndPlay("f" .. w) and "file" or nil
        end
        return AR.SndPlay(w) and "file" or nil
    end
    if ref(a) and b == "" then
        local how = play(a)
        return how and ("Sound " .. a .. (how == "file" and " (a sound file)." or ".")) or ("Sound " .. a .. ": the game would not play it.")
    end
    if a ~= "" and AR.SND[a] then
        if b == "" then
            snd.last[a] = nil
            local id = AR.Sound(a)
            return a .. ": " .. (id and ("sound " .. tostring(id) .. ".") or "nothing was played.")
        end
        if ref(b) then
            if type(AR.db.sndPick) ~= "table" then AR.db.sndPick = {} end
            if tonumber(b) and tonumber(b) <= 0 then
                AR.db.sndPick[a] = nil
                return a .. ": its own sound again."
            end
            local how = play(b)
            AR.db.sndPick[a] = (how == "file" and tonumber(b)) and ("f" .. b) or (tonumber(b) or b)
            return a .. ": sound " .. b .. " from now on (0 lets it go)" .. (how and "." or "; the game would not play it now.")
        end
    end
    local keys = {}
    for k in pairs(AR.SND) do keys[#keys + 1] = k end
    table.sort(keys)
    return "/men curios sound <number>, or <moment> <number> to keep it. Moments: " .. table.concat(keys, ", ") .. "."
end
-- The sound of a moment: the number played, or nothing.
function AR.Sound(key)
    local list = AR.SND[key]
    if not list or not AR.SoundOn() or type(PlaySound) ~= "function" then return nil end
    local now = GetTime and GetTime() or 0
    -- (the same moment twice in an instant is one sound)
    if snd.last[key] and now - snd.last[key] >= 0 and now - snd.last[key] < AR.SND_GAP then return nil end
    -- (the one kept for this moment with `/men arena sound <moment> <n>`)
    local kept = type(AR.db.sndPick) == "table" and AR.db.sndPick[key] or nil
    if kept and AR.SndPlay(kept) then
        snd.last[key] = now
        sndNote(key .. ": played the kept " .. tostring(kept))
        return kept
    end
    -- (the player's own: a sound file, one of several by the dice; as a kit
    -- where the game will not play it as a file)
    local files = AR.SND_FILE[key]
    if type(files) == "table" and #files > 0 then
        local id = files[min(#files, max(1, AR.SndRoll(#files)))]
        if AR.SndPlay("f" .. id) then
            snd.last[key] = now
            sndNote(key .. ": played file " .. id)
            return id
        end
        sndNote(key .. ": would not play file " .. id)
        if AR.SndPlay(id) then
            snd.last[key] = now
            sndNote(key .. ": played " .. id .. " as a kit")
            return id
        end
    end
    local first
    for i = 1, #list, 2 do
        local id = SOUNDKIT and plain(SOUNDKIT[list[i]]) and SOUNDKIT[list[i]] or list[i + 1]
        if not snd.dead[id] then
            local ok, played = pcall(PlaySound, id, "SFX")
            -- (A GAME THAT HAS ANSWERED ONCE ANSWERS ALWAYS, 0.1.1035: from
            -- then nothing is a refusal, and the next of the list is tried.
            -- So a sound this game does not have falls to the one it took
            -- the place of, and is not a silence.)
            if ok and played == true and not snd.answers then
                snd.answers = true
                sndNote("the game answers")
            end
            if ok and (played == true or (played == nil and not snd.answers)) then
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
-- deck as a list, and the rules of the seat picked.
local MEDIA = "Interface/AddOns/Meniscus/Media/"
-- One of the addon's emblems inside a line of words, in a colour (none: the
-- dim one of words), `size` high (12).
function AR.Ico(file, c, size)
    if not str(file) then return "" end
    c = type(c) == "table" and c or { 0.6, 0.6, 0.65 }
    size = plain(size) and size or 12
    return string.format("|T%s%s.tga:%d:%d:0:0:64:64:0:64:0:64:%d:%d:%d|t", MEDIA, (file:gsub("%.tga$", "")), size, size, floor(c[1] * 255), floor(c[2] * 255), floor(c[3] * 255))
end
-- AN ABILITY'S TOOLTIP IS ROWS (0.1.1017). Until now its second line held
-- everything side by side ("Iron · skulls All in front · fist · spiral
-- 3"). The player, with a picture of Sweep's: "let's have the tooltips
-- show vertical row information instead of everything inline
-- horizontally", and "let's remain consistent about whether we're using
-- only icon or both icon and words". So: the SMALL CARD is marks alone
-- (the player: "i do like all the icons being on the actual ability card
-- though with no other text except the name of it"), and the TOOLTIP is
-- a row for each fact, every row a mark and then its words: the school,
-- who it is cast on (in the side's colour), the stat that feeds it, the
-- rounds between two uses, then what it does (the first of those lines
-- with the mark of what it does, the rest under it in the words' column).
-- A list of { words, r, g, b } for AR.ShowTip, the first its title. That
-- the stat is a row and not a mark beside the name: Claude's (one rule
-- for every row).
--
-- A HEALING IS ITS AMOUNT (0.1.1036). The player, of "Heal 200%" on
-- Reprieve: "how does this work? 200%?", and then: "the answer is yes to
-- the "heals x amount" rather than "200%" or whatever. it's too confusing
-- as it is now". The share was of the card's own healing (what its Spirit
-- gives; its page says "a healing of N"), which the words never said. So
-- where the card is known (`f`, with the ability at level `lv`) a heal, a
-- regen and a shield say what they give, worked out as the fight does
-- (AR.Battle: the card's healing, the share, the ability's level, a
-- weapon's bonus to spells; never less than 1); where no card is known the
-- share is still said, and now of what: "of its healing". The card is
-- AR.TipCaster's: whose turn it is, in a fight by hand; else the card
-- whose page is open. DAMAGE STAYS A SHARE: what a hit does depends on who
-- is hit (its armour, its row), so no one number would be true.
--
-- A HEALING IS A SHARE OF THE HEALING BASE (0.1.1044). The player, once
-- Spirit's tooltip read "Healing Base - 31", of "Heals 62" on Reprieve:
-- "then this would make more sense the way you had it, but adjusted some
-- ... Heals 200% Base (or something similar)". So a heal, a regen and a
-- shield say their share again, and of what: "Heals 200% Base", "Shield
-- 150% Base, 3 turns", "Regen 40% Base a turn, 3 turns". The share is the
-- one the card would do it at (AR.HealUp): the ability's level and a
-- weapon's bonus to spells are in it, so Base times the share is what it
-- heals, and a level risen shows. That they are in it: Claude's.
function AR.HealUp(f, lv)
    local arm = (type(f) == "table" and AR.ArmIn) and AR.ArmIn(f) or nil
    return AR.AbilPower(lv) * ((arm and plain(arm.spell)) and arm.spell or 1)
end
-- (a hit's: the level, and the weapon's share for attacks or for spells)
function AR.HitUp(f, lv, spell)
    local arm = (type(f) == "table" and AR.ArmIn) and AR.ArmIn(f) or nil
    local w = arm and (spell and arm.spell or arm.atk) or nil
    return AR.AbilPower(lv) * (plain(w) and w or 1)
end
-- A LEVEL THAT ADDS SOMETHING (0.1.1123; `AR.LEVEL_FX = nil`: none). The
-- player, of a Rally +1 whose tooltip read as at its first level: "what
-- are we going to do about feeling cheated with Rally doesn't level up
-- into anything new?" READ: a level makes shares 10% larger, and nine
-- abilities have no share: everything they do is counted in whole turns
-- (Rally, Quicken, Calm: cooldowns; Smoke, Daze, Bellow, Numb, Dread,
-- Mute: Blind, Weak, Seal, a stun). Offered: two larger levels (a shorter
-- cooldown, then a longer effect). The player: "let's instead add
-- additional behavior to it. don't decrease round counts, just add
-- functionality. your pick." So each of the nine does ONE MORE THING from
-- its second level (`ab.grow = { lv, on = what it leaves on whom it is
-- for, me = on the one who does it }`), and that thing has a share, so
-- every level after makes it larger as a level does everywhere else:
--   Rally: Might on the party.     Quicken: Blur on the one quickened.
--   Calm: Ward on itself.          Smoke: Blur on itself.
--   Daze: a poison.                Bellow: Ward on itself.
--   Numb: a Shield on itself.      Dread: a rot.       Mute: a Mark.
-- Which thing, how much and for how long are this thread's, small on
-- purpose and NOT MEASURED in fights. Its line is written from that level
-- (AR.AbilLines); before it the tooltip says what the level will bring
-- (`hint`: "+1: ...", dim); the report says "New: Might 8.8%" as the level
-- is reached (AR.UpAbil). An enemy's abilities have no levels: never
-- theirs. What a rule takes for "of use" is as it was.
AR.LEVEL_FX = { hint = true }
function AR.GrowOf(ab, lv)
    local g = (AR.LEVEL_FX and type(ab) == "table") and ab.grow or nil
    return (type(g) == "table" and plain(lv) and lv >= g.lv) and g or nil
end
-- (its lines at level `lv`, as if it had it: { words, status })
function AR.GrowSays(d, f, lv, share)
    local ab, out = AR.ABIL[d or ""], {}
    local g = (AR.LEVEL_FX and ab) and ab.grow or nil
    if type(g) ~= "table" then return out end
    local up, pw = AR.HealUp(f, lv), AR.AbilPower(lv)
    if ab.sta then up = pw end
    local N = (not share and AR.TipNums) and AR.TipNums(f, ab, d, up, pw) or nil
    local foe = (ab.to or "foe") == "foe" or ab.to == "foes"
    for _, o in ipairs(g.on or {}) do
        out[#out + 1] = { foe and AR.FxSays(o, ab.spell, true, nil, nil, pw, nil, N) or AR.FxSays(o, ab.spell, false, nil, up, AR.LV_SAYS and pw or nil, nil, N), o[1] }
    end
    for _, o in ipairs(g.me or {}) do
        local whole = AR.FX[o[1]].dot or o[1] == "shield" or o[1] == "regen"
        out[#out + 1] = { "Self: " .. AR.FxSays(o, ab.spell, false, not whole, up, AR.LV_SAYS and pw or nil, nil, N), o[1] }
    end
    return out
end
-- (`share`: its lines as shares of a Base whatever is known of the card,
-- for the report of a level risen)
function AR.AbilLines(d, f, lv, share)
    local ab = AR.ABIL[d or ""]
    if not ab then return nil end
    local up, pw = AR.HealUp(f, lv), AR.AbilPower(lv)
    local hw = AR.HitUp(f, lv, ab.spell or d == "bolt")
    if ab.sta then up, hw = pw, pw end
    local N = (not share and AR.TipNums) and AR.TipNums(f, ab, d, up, pw) or nil
    if AR.GrowOf(ab, lv) then
        local _, lines = AR.ArtText(ab, up, pw, hw, N)
        for _, l in ipairs(AR.GrowSays(d, f, lv, share)) do lines[#lines + 1] = l[1] end
        return lines
    end
    if not N and up == 1 and pw == 1 and hw == 1 then return ab.lines end
    if d == "mend" then return { "Heals " .. ((N and N.heal) and AR.NumWhole(N.heal * up) or (pct(up) .. " Base")) } end
    if not ab.art then
        -- (the few whose lines are written out: their shares of the Base
        -- at this level, on a copy)
        if not N and pw == 1 and hw == 1 then return ab.lines end
        local out = {}
        for i, l in ipairs(ab.lines) do
            local hit = l:find("amage ", 1, true) and true or false
            local by = hit and hw or pw
            out[i] = l:gsub("(%d+)%% Base", function(n)
                local x = tonumber(n) / 100 * by
                if N and hit and N.hit then return AR.NumRange(N.hit * x) end
                if N and not hit and N.dot then return tostring(max(1, floor(N.dot * x))) end
                return pct(x) .. " Base"
            end)
            if AR.LV_SAYS and d == "guard" then out[i] = out[i]:gsub("%d+%% softer", pct(min(0.9, AR.GUARD * pw)) .. "%% softer") end
        end
        return out
    end
    local _, lines = AR.ArtText(ab, up, pw, hw, N)
    return lines
end
function AR.AbilRows(d, title, f, lv)
    local ab = AR.ABIL[d or ""]
    if not ab then return nil end
    local body = { 0.86, 0.86, 0.9 }
    local rows = { { str(title) and title or ab.word, 1, 1, 1 } }
    local function row(mark, words, c) rows[#rows + 1] = { mark .. " " .. words, c[1], c[2], c[3] } end
    local sc = AR.SCHOOL[ab.school or AR.OLD_SCHOOL[d] or ""]
    if sc then row(AR.Ico(sc.emblem, sc.color), sc.word, sc.color) end
    local side = AR.SIDE[AR.AbilSide(ab)]
    if d ~= "withdraw" then
        local who, key = AR.AbilTo(ab)
        local mark = AR.TO_MARK and AR.TO_MARK[key] or nil
        row(AR.Ico(mark, side) .. (key == "foes" and AR.Ico(mark, side) or ""), who, side)
    end
    local sk = AR.AbilStat(ab)
    local stat = AR.PAGE_STAT and AR.PAGE_STAT[sk or ""] or nil
    if stat then row(AR.Ico(stat[3], stat[2]), AR.STAT[sk].word, body) end
    if ab.cd then row(AR.Ico("micro_hearth"), ab.cd .. (ab.cd == 1 and " round" or " rounds"), body)
    elseif ab.always then row(AR.Ico("micro_check"), "Always on", body) end
    local does = AR.AbilDoes(d)
    local blank = "|T" .. MEDIA .. "blank.tga:12:12|t"
    for i, l in ipairs(AR.AbilLines(d, f, lv)) do row((i == 1 and does) and AR.Ico(does, side) or blank, l, body) end
    local G = AR.LEVEL_FX
    if G and G.hint and type(ab.grow) == "table" and not AR.GrowOf(ab, lv or 1) then
        for _, l in ipairs(AR.GrowSays(d, f, ab.grow.lv)) do row(blank, "+" .. (ab.grow.lv - 1) .. ": " .. l[1], { 0.5, 0.5, 0.54 }) end
    end
    return rows
end
-- A CARD FOUND, PLAYED ON THE SCREEN (0.1.973). The player: "when cards
-- are acquired, let's have it be a bigger deal, like a level up is, where
-- the card is thrown onto the center of the screen shortly and then moved
-- off to the left to sit for a bit, with lights and flashing and etc for a
-- bit, differing in pomp and circumstance depending on the quality of the
-- card". So a find is five moments: the card FLIES up into the middle of
-- the screen, is HELD there, DRIFTS up to the top left, SITS, and FADES
-- (0.1.975, the player on the first build, which sat small at the left's
-- middle: "let's have the card drift up to the top left, and end up about
-- 60% larger than it is finishing right now, and stay at the top left for
-- about 3 seconds longer than it does now"). What a
-- tier adds is AR.POMP: how big the card is thrown (k), how long it is
-- held and sits, how many BEATS of light (a flash and a ring running
-- outward, each AR.FAN.beat after the one before, the first as the card
-- lands), how many rays stand turning behind it, how many sparks a beat
-- throws, and how strong all of that is (glow). The two highest tiers keep
-- a few rays and their rim's shimmer while they sit. (Lights that bleed
-- past the card are against the window recipe; set aside here by request,
-- as in EX.Flash.) Every number is Claude's first go.
AR.POMP = {
    { k = 0.90, hold = 0.8, sit = 5.5, beats = 1, rays = 0, sparks = 0, glow = 0.45 },
    { k = 1.00, hold = 1.0, sit = 6.0, beats = 1, rays = 6, sparks = 6, glow = 0.60 },
    { k = 1.10, hold = 1.4, sit = 7.0, beats = 2, rays = 10, sparks = 12, glow = 0.75 },
    { k = 1.20, hold = 1.9, sit = 8.0, beats = 3, rays = 14, sparks = 20, glow = 0.90 },
    { k = 1.30, hold = 2.6, sit = 9.5, beats = 4, rays = 20, sparks = 32, glow = 1.00 },
}
-- (fly, slide, fade: seconds; beat: from one flash to the next; flash: how
-- long one lasts; rest: the card's size while it sits, of its size in the
-- middle (0.6 at first, 0.96 since the player's "about 60% larger", 1.2
-- since "increase the top-left card award preview by 25% please", 0.9
-- since "it's too large now. reduce size by 25% please", 0.1.992); edge:
-- how far the sitting card's left and top edges stand from the screen's;
-- (up and rise, how high it was held and from how low it came, went with
-- the throw in 0.1.985); hurry: how long one sits while
-- another waits; most: how many may wait; spin: the rays' turn. The slide
-- was 0.55 s to the left's middle; to the top left it is a longer way and
-- "drift" was the word, so 0.9.)
-- (w, h: a card as made, the same numbers as CW and CH further down)
AR.FAN = { fly = 0.32, slide = 0.9, fade = 0.6, beat = 0.3, flash = 0.55, rest = 0.9, edge = 40, hurry = 0.8, most = 6, spin = 0.25, spark = 0.9, w = 186, h = 286 }
function AR.FanPlan(q)
    q = max(1, min(#AR.POMP, plain(q) and floor(q) or 1))
    local p, F = AR.POMP[q], AR.FAN
    local plan = { q = q, k = p.k, beats = p.beats, rays = p.rays, sparks = p.sparks, glow = p.glow,
        fly = F.fly, hold = p.hold, slide = F.slide, sit = p.sit, fade = F.fade }
    plan.total = plan.fly + plan.hold + plan.slide + plan.sit + plan.fade
    return plan
end
-- Another find waits: the one on the screen sits no longer than
-- AR.FAN.hurry in all (one that has sat longer goes now).
function AR.FanCut(plan, t)
    local sitAt = plan.fly + plan.hold + plan.slide
    local sat = max(0, (plain(t) and t or 0) - sitAt)
    -- (one already fading has sat its whole time: nothing changes for it)
    plan.sit = min(plan.sit, max(sat, AR.FAN.hurry))
    plan.total = sitAt + plan.sit + plan.fade
    return plan
end
-- Where the card is `t` seconds in, on a screen `sw` by `sh`: its middle
-- from the screen's middle (right and up), its size, how strongly it is
-- shown, and which moment this is. Nothing once it is over.
-- IT APPEARS IN ITS PLACE AND NEVER MOVES (0.1.985). Until then it was
-- thrown up in the screen's middle, held, and drifted to the top left
-- growing (0.1.975). The player, after three trials had shown that a
-- head-and-shoulders picture is hurt by any change of its frame's size:
-- "if it's easier, we can just have the card pop at the top left corner
-- and never move". So one place (the top left, AR.FAN.edge from both
-- edges) and one size (its tier's, times AR.FAN.rest) from the first frame
-- to the last; only how strongly it is shown changes. The moments keep the
-- times they had, since the lights go by them: "pop" (plan.fly: it comes
-- up out of nothing in a third of that), "hold" (the rays stand), "ease"
-- (plan.slide: the rays close), "sit", "fade". The plan's fields keep
-- their names from when the card flew and slid.
function AR.FanPose(plan, t, sw, sh)
    if type(plan) ~= "table" or not plain(t) or t < 0 or t >= plan.total then return nil end
    local F = AR.FAN
    local k = plan.k * F.rest
    local x, y = -sw / 2 + F.edge + F.w * k / 2, sh / 2 - F.edge - F.h * k / 2
    if t < plan.fly then return x, y, k, min(1, t / plan.fly * 3), "pop" end
    t = t - plan.fly
    if t < plan.hold then return x, y, k, 1, "hold" end
    t = t - plan.hold
    if t < plan.slide then return x, y, k, 1, "ease" end
    t = t - plan.slide
    if t < plan.sit then return x, y, k, 1, "sit" end
    return x, y, k, 1 - (t - plan.sit) / plan.fade, "fade"
end
-- The lights, each a number worked out from the time alone.
function AR.FanBeatAt(plan, b) return plan.fly + (b - 1) * AR.FAN.beat end
-- (the flash behind the card: the strongest of the beats still showing)
function AR.FanFlash(plan, t)
    local best = 0
    for b = 1, plan.beats do
        local u = (t - AR.FanBeatAt(plan, b)) / AR.FAN.flash
        if u >= 0 and u < 1 then best = max(best, (1 - u) * (1 - u)) end
    end
    return best * plan.glow
end
-- (the ring of beat `i`: how wide, in card heights, and how strong; nothing
-- before its beat and once it has run out)
function AR.FanRing(plan, t, i)
    if i > plan.beats then return nil end
    local u = (t - AR.FanBeatAt(plan, i)) / (AR.FAN.flash * 1.4)
    if u < 0 or u >= 1 then return nil end
    return 1 + 1.6 * (1 - (1 - u) ^ 2), (1 - u) * 0.7 * plan.glow
end
-- (the rays: opened as the card lands, full while it is held, gone by the
-- end of the slide; the two highest tiers keep three tenths while they sit)
function AR.FanRays(plan, t)
    if plan.rays == 0 then return 0 end
    local a = t - plan.fly
    if a < 0 then return 0 end
    if a < plan.hold then return min(1, a / 0.25) end
    local low = plan.q >= 4 and 0.3 or 0
    local u = (a - plan.hold) / plan.slide
    if u < 1 then return 1 + (low - 1) * u end
    local s = a - plan.hold - plan.slide
    if s < plan.sit then return low end
    return low * max(0, 1 - (s - plan.sit) / plan.fade)
end
-- (spark `i`: thrown by its beat, the sparks shared among the beats in
-- turn; where it is from the card's middle, in card heights, and how
-- strong. Each goes its own way, the same way every time.)
function AR.FanSpark(plan, t, i)
    if i > plan.sparks then return nil end
    local u = (t - AR.FanBeatAt(plan, (i - 1) % plan.beats + 1)) / AR.FAN.spark
    if u < 0 or u >= 1 then return nil end
    local th = i * 2.39996
    local far = (0.55 + 0.45 * ((i * 0.618) % 1)) * (1 - (1 - u) ^ 2)
    return math.cos(th) * far, math.sin(th) * far - 0.15 * u * u, (1 - u) * plan.glow
end
function AR.FanOn() return AR.db ~= nil and AR.db.fanfare ~= false end
-- AN ABILITY FOUND, SLAMMED ONTO THE SCREEN (0.1.1010). The player: "i need
-- ability cards to also suffer some pomp and celebration. i received one
-- and didn't even realize it. let's also slam it onto the screen at the top
-- left with some chroma and flashes". Until now an ability found was a line
-- in the chat and a sound. Now it has the card's place at the top left and
-- waits its turn with the cards (AR.fanQueue), and comes otherwise:
--   THE SLAM: it comes at AR.ABFAN.from times its size and is down in
--     AR.ABFAN.slam seconds, faster and faster; where it lands it gives
--     (dent, for squash seconds) and shakes (shakeBy, dying over shake).
--   THE CHROMA: the card split in two colours, a red one to its left and a
--     cyan one to its right (AR.CHROMA): two ghosts of the card behind it
--     and two of its emblem on it, splitBy apart as it lands and together
--     again in split seconds; each ring of light has a red one inside it
--     and a cyan one outside.
--   THE FLASHES: the card itself goes white at the blow (white seconds),
--     the light behind it is white at the blow and the school's colour
--     after; every later beat flashes and splits again, weaker (again).
-- What a level adds is AR.ABPOMP (beats, rays, sparks, glow, how long it
-- sits), read as the card's AR.POMP is, so the card's lights serve
-- (AR.FanLights). An ability's small card has no creature's picture, so
-- unlike a card it can change its size every frame. Every number is
-- Claude's first go.
AR.ABPOMP = {
    { beats = 2, rays = 6, sparks = 10, glow = 0.80, sit = 5.0 },
    { beats = 2, rays = 8, sparks = 14, glow = 0.85, sit = 5.5 },
    { beats = 3, rays = 10, sparks = 18, glow = 0.90, sit = 6.0 },
    { beats = 3, rays = 12, sparks = 24, glow = 0.95, sit = 6.5 },
    { beats = 4, rays = 14, sparks = 32, glow = 1.00, sit = 7.0 },
}
-- (k: the small card's size on the screen, of its size in the tray; w, h:
-- the small card as made, the same numbers as AC_W and AC_H further down)
-- (`k`: 2.8 until 0.1.1065. The player: "let's reduce ability and weapon
-- cards in the acquisition toast by about 30% please".)
AR.ABFAN = { k = 2.0, from = 2.4, slam = 0.16, squash = 0.14, dent = 0.10, shake = 0.35, shakeBy = 8, split = 0.7, splitBy = 14, again = 0.4, white = 0.22, hold = 1.0, w = 60, h = 66 }
AR.CHROMA = { { 1, 0.12, 0.30 }, { 0.10, 0.90, 1 } }
function AR.AbFanPlan(lv)
    lv = max(1, min(#AR.ABPOMP, plain(lv) and floor(lv) or 1))
    local p, F, B = AR.ABPOMP[lv], AR.FAN, AR.ABFAN
    -- (fly: the fall, so that the first beat is the blow, as a card's first
    -- beat is its landing)
    local plan = { abil = true, q = 1, lv = lv, k = B.k, beats = p.beats, rays = p.rays, sparks = p.sparks, glow = p.glow,
        fly = B.slam, hold = B.hold, slide = F.slide, sit = p.sit, fade = F.fade }
    plan.total = plan.fly + plan.hold + plan.slide + plan.sit + plan.fade
    return plan
end
-- Where the ability's card rests on a screen `sw` by `sh`: its middle from
-- the screen's middle. The card's own place: the same edges.
function AR.AbFanRest(plan, sw, sh)
    local F, B = AR.FAN, AR.ABFAN
    return -sw / 2 + F.edge + B.w * plan.k / 2, sh / 2 - F.edge - B.h * plan.k / 2
end
-- Where it is `t` seconds in: its middle, its size, how strongly it is
-- shown, which moment. Nothing once it is over.
function AR.AbFanPose(plan, t, sw, sh)
    if type(plan) ~= "table" or not plain(t) or t < 0 or t >= plan.total then return nil end
    local B = AR.ABFAN
    local k = plan.k
    local x, y = AR.AbFanRest(plan, sw, sh)
    if t < plan.fly then
        local u = t / plan.fly
        return x, y, k * (B.from + (1 - B.from) * u * u), min(1, u * 2.5), "slam"
    end
    local s = t - plan.fly
    if s < B.shake then
        local left = (1 - s / B.shake) ^ 2
        x, y = x + B.shakeBy * left * math.sin(s * 70), y - B.shakeBy * 0.6 * left * math.cos(s * 55)
    end
    if s < B.squash then return x, y, k * (1 - B.dent * math.sin(math.pi * s / B.squash)), 1, "hit" end
    if s < plan.hold then return x, y, k, 1, "hold" end
    s = s - plan.hold
    if s < plan.slide then return x, y, k, 1, "ease" end
    s = s - plan.slide
    if s < plan.sit then return x, y, k, 1, "sit" end
    return x, y, k, 1 - (s - plan.sit) / plan.fade, "fade"
end
-- (how far apart the two colours stand, to each side: opening as it falls,
-- widest at the blow, together again after; a later beat parts them again)
function AR.AbFanSplit(plan, t)
    local B = AR.ABFAN
    if t < 0 then return 0 end
    if t < plan.fly then return B.splitBy * t / plan.fly end
    local best = 0
    for b = 1, plan.beats do
        local u = (t - AR.FanBeatAt(plan, b)) / (b == 1 and B.split or B.split / 2)
        if u >= 0 and u < 1 then best = max(best, (b == 1 and 1 or B.again) * B.splitBy * (1 - u) ^ 2) end
    end
    return best
end
-- (how white the card is: whole at the blow, less at a later beat)
function AR.AbFanWhite(plan, t)
    local best = 0
    for b = 1, plan.beats do
        local u = (t - AR.FanBeatAt(plan, b)) / AR.ABFAN.white
        if u >= 0 and u < 1 then best = max(best, (b == 1 and 1 or AR.ABFAN.again) * (1 - u) ^ 2) end
    end
    return best
end
local CW, CH, GAP, SIDE = 186, 286, 24, 20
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
local PAD, HEAD = 12, 28
local TOP = (ns.SHELL_H or 92) + 16
local UNDER_H, LINE_H, FOOT_H = 18, 22, 50
-- THE DECK IS A LIST (0.1.938). The player, on the tiles of 0.1.936: "i'm
-- not a fan of the 'bench' concept as-is, i think a list of cards is better
-- once this gets to be a larger roster. also, 'Seated' is weird, let's use
-- a checkbox or a styled border instead." So: a row a card, LIST_ROWS in
-- sight, the wheel moves it, a dropdown sorts it; a card of the party has
-- its box ticked and its row ringed. (MEASURED on that version's
-- screenshot: 4.2 wide a character at the tile's size.)
-- THREE SIDES (0.1.939). The player, on that list: "let's add a third
-- section to this panel, at the left, to house the list of bench cards,
-- instead of borrowing space from the boss zone." So the deck has a framed
-- side of its own, the leftmost, as high as the party's: its heading and
-- the sorting on top, then as many rows as the height holds. The party is
-- the middle side; the boss stands in the right one, with room for VS
-- left of it (until 0.1.954 the same room stood right of it too, for what
-- to expect; see RIGHT_W), and the rules of a card are alone under the
-- boss, as wide as its side.
local DECK_W, RH, RGAP = 330, 20, 1
-- THE PARTY'S SIDE IS AS WIDE AS ITS CARDS (0.1.943). The player, shown its
-- right half empty on 0.1.939: "Narrow it". READ then, not guessed: that
-- half was never meant to be empty. A card's line (level, xp, its risk;
-- after a fight its fate) and its rules were written there, and the
-- boss's line under the boss, as texts of the WINDOW; the sides are
-- frames of the window with a filled ground (0.1.915), and a frame's own
-- texts are drawn under its child frames. So none of those lines has been
-- seen since: on three screenshots there is nothing beside a card or
-- under the boss. Now such words belong to `win.words`, a frame over the
-- sides; a party card's line is under the card, as the boss's is (the
-- gap between two cards is 24 for it, 18 under the last), and the rules
-- beside a card are gone (the card shows them, and the rules' rows).
-- TWO ROWS (0.1.971): the party's side is two columns of AR.ROW places,
-- the BACK row on the left and the FRONT row on the right, nearer the
-- boss; a card stands at the place its row and its turn in the row give
-- it (AR.Spots), so the window is one card and COL_GAP wider. (Six places
-- were drawn for a party of five until 0.1.977; none is drawn now: a row
-- is as long as its cards, see AR.DropKind.)
local COL_GAP = 12
local PARTY_W = PAD + PW + COL_GAP + PW + PAD
local LANE_PAD, LANE_FOOT = 4, 6
local PANEL_H = HEAD + PH * AR.ROW + GAP * (AR.ROW - 1) + UNDER_H + PAD
local DECK_X, DECK_PW = SIDE, PAD + DECK_W + PAD
-- THE ABILITY TRAY (0.1.1001). The player, of abilities kept in a menu: "i'd
-- rather these be cards themselves, maybe much smaller than the playable
-- cards, and i'd like to have an actual inventory for them, and
-- drag-and-drop slotting". So an ability is a small card (AC_W by AC_H:
-- its emblem, its name, its level), the bank's are laid out in a tray under
-- the deck's list, which gave up rows for it, and a card's slots on its
-- page are places for such cards. The sizes and the place are Claude's.
-- ITS OWN HEADER, ITS MARKS (0.1.1006). The player: "redesign the ability
-- cards so that they have their own header with the name inside", and
-- "let's add some icons to it. rounds for cooldown, stat that affects it,
-- etc." So: a band across its top in its school's colour with the name in
-- it; under it the emblem; at its foot three marks: how often (a spiral
-- and the turns), who it is for where that is not one enemy (AR.TO_MARK),
-- and the stat that feeds it. A card's own ability has a lock and can't be
-- carried ("make any innate 'came with the card' ability locked and
-- immovable"). Which emblems, and where they stand: Claude's.
local AC_W, AC_H, AC_GAP, AC_HEAD = 60, 66, 5, 16
AR.TO_MARK = { foe = "micro_skull", foes = "micro_skull", ally = "micro_character", party = "micro_group", self = "micro_up" }
local TRAY_COLS, TRAY_ROWS, TRAY_HEAD = 5, 2, 20
local TRAY_H = TRAY_HEAD + TRAY_ROWS * AC_H + (TRAY_ROWS - 1) * AC_GAP
-- TWO PANELS, ONE OVER THE OTHER (0.1.1008). The player, of the rule that
-- 0.1.1007 drew between the list and the tray: "i think i would rather the
-- card sections be their own over/under panel instead of a
-- horizontal-rule-separated single border-radiused panel". So the deck's
-- side is two panels of the same look: the deck's list over the tray of
-- abilities, SPLIT_GAP apart, together as tall as the party's panel. The
-- tray's panel begins TRAYP_TOP over the tray, which puts the tray's own
-- heading where a panel's heading stands. The rule is gone. The gap and
-- that the tray's panel is the lower one are Claude's.
local SPLIT_GAP, TRAYP_TOP = 10, 5
local TRAYP_H = TRAYP_TOP + TRAY_H + PAD
local DECKP_H = PANEL_H - TRAYP_H - SPLIT_GAP
local LIST_ROWS = floor((DECKP_H - HEAD - PAD + RGAP) / (RH + RGAP))
local LIST_H = LIST_ROWS * (RH + RGAP) - RGAP
-- A CARD'S PAGE (0.1.968, moved in 0.1.969). The player, of the long
-- tooltip of a card: "let's move this tooltip thing into a real panel, use
-- the left side of this panel as a right-click option to open and pin a
-- card's full stats and info panel over there, please. let's also add some
-- styling that matches our other meniscus styles". 0.1.968 read that as the
-- deck's side of the window and put the page under the list. The player,
-- with a picture and the place ringed in red: "sorry, i meant off to the
-- side here. also, we can reuse the stat tiles/cards like we have for our
-- character menu." So the page is a panel of its own BESIDE the window, on
-- its left (on its right where the left has no room: AR.PageSide), as tall
-- as the window, and the five stats are tiles as on the character sheet.
-- Opened from the right-click menu of a row ("Open its page"), or by a
-- right click on a card of the party. The deck's list keeps all its rows.
local PAGE_W, PAGE_GAP, PAGE_PAD = 300, 10, 14
-- (the five stats as the character sheet shows its own: Character.lua's
-- ATTRS, which is that file's own; the same short words, colours, emblems)
local PAGE_STAT = {
    str = { "Str", { 0.92, 0.48, 0.38 }, "micro_stat_str.tga" },
    agi = { "Agi", { 0.58, 0.85, 0.42 }, "micro_stat_agi.tga" },
    sta = { "Sta", { 0.95, 0.72, 0.32 }, "micro_stat_sta.tga" },
    int = { "Int", { 0.42, 0.66, 1.00 }, "micro_stat_int.tga" },
    spi = { "Spi", { 0.76, 0.62, 0.96 }, "micro_stat_spi.tga" },
}
AR.PAGE_STAT = PAGE_STAT
local PARTY_X = DECK_X + DECK_PW + 16
local RIGHT_X = PARTY_X + PARTY_W + 16
local ROOM = 140
local BOSS_W = BW + PAD * 2
-- (NO ROOM RIGHT OF THE BOSS, 0.1.954. It held what to expect of the
-- trial fights; that taken out, the player, on a strip 140 wide and as
-- high as the window with nothing in it: "we have some real estate we're
-- not utilizing". The boss's side now ends where the window's margin
-- begins; VS keeps its room on the left.)
local RIGHT_W = ROOM + BOSS_W
local BOSS_X = RIGHT_X + ROOM
-- (the side ended under its card and the line under that from 0.1.992
-- to 0.1.1012)
-- THE ENEMY'S SIDE IS AS HIGH AS THE BOARD (0.1.1013). The player:
-- "increase the badguy side of the board to fit the full height of the
-- board, and vertically center the VS, and put the speed control at the
-- bottom of the center vertical lane, please. also rearrange the possible
-- slot positions for the badguys so that however many pack mobs show up,
-- they can be centered as best as is possible". So the side is the
-- party's height; everything on it stands about ONE middle line, the
-- middle of the height the party's three cards take (boardMid: the
-- party's middle seat is on it too): the boss's card, the card face down
-- before a foe is known, VS in the room between the sides. The speed's
-- menu stands at that room's foot.
local BOSS_H = PANEL_H
-- (A PACK on the boss's side, 0.1.972: two columns of cards where the
-- boss's one card stands, the FRONT row on the left, nearer your party;
-- small enough that two fill the boss's width. Since 0.1.1013 a column is
-- as long as its cards and stands about the middle line, as a row of the
-- party does, QSTEP from card to card; and a pack all in one row stands
-- at the side's middle across as well.)
local QK = 0.62
local QW, QH = CW * QK, CH * QK
local QGAP = BW - 2 * QW
local QSTEP = QH + GAP
local W = floor(RIGHT_X + RIGHT_W + SIDE + 0.5)
local LINE_Y = TOP + PANEL_H + 9
local H = floor(TOP + PANEL_H + LINE_H + 12 + FOOT_H + 0.5)
-- (a place of the party's side, from the window's left and down from its
-- top: the back row is the left column, `n` counts from the top, and a
-- row of `of` cards stands in the column's middle: one alone at half
-- height, two about it, three filling it. `of` not given: three.)
local function rowTop(of)
    of = (plain(of) and of >= 1) and min(AR.ROW, floor(of)) or AR.ROW
    return TOP + HEAD + (AR.ROW - of) * (PH + GAP) / 2
end
local function spotAt(row, n, of)
    return PARTY_X + PAD + (row == "back" and 0 or PW + COL_GAP), rowTop(of) + (n - 1) * (PH + GAP)
end
-- The turn of a row of `count` cards nearest to a point `down` under the
-- window's top (in the window's units); not known: the row's last.
function AR.TurnAt(down, count)
    count = (plain(count) and count >= 1) and min(AR.ROW, floor(count)) or 1
    if not plain(down) then return count end
    return max(1, min(count, floor((down - rowTop(count) + GAP / 2) / (PH + GAP)) + 1))
end
-- (where a card stands on the window and how large: one of the party at
-- the place AR.spots gives its seat (not known: the front row, by its
-- number), anything after the party in the boss's side)
-- (the middle line of the board: half way down the height the party's
-- three cards take)
local function boardMid() return TOP + HEAD + (PH * AR.ROW + GAP * (AR.ROW - 1)) / 2 end
-- (`n` of `of` in its row; `alone`: the pack stands in one row only. A
-- column of more cards than the height holds at QSTEP stands closer.)
local function foeAt(row, n, of, alone)
    of = (plain(of) and of >= 1) and floor(of) or 1
    n = (plain(n) and n >= 1) and n or 1
    local room = PH * AR.ROW + GAP * (AR.ROW - 1)
    local step = of > 1 and min(QSTEP, (room - QH) / (of - 1)) or 0
    local x = BOSS_X + PAD + (alone and (BW - QW) / 2 or (row == "back" and QW + QGAP or 0))
    return x, boardMid() - (QH + (of - 1) * step) / 2 + (n - 1) * step
end
-- Whether a pack stands in one row only (AR.Spots' list).
function AR.OneRow(spots)
    local row
    for _, sp in ipairs(type(spots) == "table" and spots or {}) do
        if row and sp.row ~= row then return false end
        row = sp.row
    end
    return row ~= nil
end
local function cardAt(i)
    if i > AR.PARTY + 1 then
        -- (one of a pack: the place AR.foeSpots gives it)
        local sp = AR.foeSpots and AR.foeSpots[i - AR.PARTY - 1]
        local x, y = foeAt(sp and sp.row or "front", sp and sp.n or 1, sp and sp.of or 1, AR.OneRow(AR.foeSpots))
        return x, y, QK
    end
    if i > AR.PARTY then return BOSS_X + PAD, boardMid() - BH / 2, BK end
    -- (while a card is carried over a row: where each would stand were
    -- it let go there, AR.peek)
    local sp = AR.spots and AR.spots[i]
    local st = AR.State
    local held = AR.peek and st and st.cards and st.cards[i]
    sp = held and AR.peek.spots[held.u] or sp
    local x, y = spotAt(sp and sp.row or "front", sp and sp.n or min(i, AR.ROW), sp and sp.of)
    return x, y, PK
end
-- (the window made smaller where the screen is not high enough for it, or,
-- since it has three sides, not wide enough; never under half; a measure
-- that can't be read is left out)
-- AND LARGER WHERE THERE IS ROOM (0.1.954). The player, same message:
-- "... and could increase the size of the elements some as a result".
-- Three cards one under another fill the window's height, so a card can
-- only grow with the window. Asked which way (the whole window larger, or
-- the party in a row at full size, undoing the column of 0.1.916): "Grow
-- the whole window". So: up to AR.LARGER times its size, as far as the
-- screen holds it, and only where BOTH measures of the screen were read
-- (a window grown blind could stand past an edge nobody measured).
AR.LARGER = 1.2
function AR.Fit(screenH, h, screenW, w)
    local k, read = AR.LARGER, 0
    if type(screenH) == "number" and screenH > 0 then k, read = min(k, (screenH - 24) / h), read + 1 end
    if type(screenW) == "number" and screenW > 0 and type(w) == "number" then k, read = min(k, (screenW - 24) / w), read + 1 end
    if read < 2 then k = min(k, 1) end
    return max(0.5, k)
end
-- The parties' menu (AR.TEAMS; see "SAVED PARTIES"): after the word over
-- the back row, as the zones' menu stands after the word over the enemy.
-- (the button says the party's number alone: the room between the two
-- rows' headings is 84 wide)
AR.TEAM_MENU = { x = 68, w = 66, menuW = 130 }
function AR.TeamsMake(w)
    local M = AR.TEAM_MENU
    w.teamOpts = {}
    w.teams = ns.Dropdown(w, {
        options = function()
            local o, a = w.teamOpts, AR.Bank()
            for n = #o, 1, -1 do o[n] = nil end
            for i = 1, AR.TEAMS do o[#o + 1] = { key = i, label = AR.TeamLabel(a, i), face = "Party " .. i } end
            return o
        end,
        get = function()
            local a = AR.Bank()
            return a and (AR.TeamAt(a)) or 1
        end,
        set = function(key) AR:Team(key) end,
        h = 16, font = 9, minW = M.w, menuW = M.menuW,
    })
    w.teams:SetPoint("TOPLEFT", w, "TOPLEFT", PARTY_X + PAD + M.x, -(TOP + 5))
    w.teams:SetFrameLevel(w:GetFrameLevel() + 3)
    return w.teams
end
AR.Layout = { w = W, h = H, deckX = DECK_X, deckPW = DECK_PW, partyX = PARTY_X, partyW = PARTY_W, room = ROOM, panelH = PANEL_H, bossX = BOSS_X, bossW = BOSS_W, bossH = BOSS_H, top = TOP, rightX = RIGHT_X, rightW = RIGHT_W,
    deckW = DECK_W, rowH = RH, rowGap = RGAP, listRows = LIST_ROWS, trayH = TRAY_H, deckH = DECKP_H, trayPH = TRAYP_H, splitGap = SPLIT_GAP, trayCols = TRAY_COLS, trayRows = TRAY_ROWS, trayHead = TRAY_HEAD, acW = AC_W, acH = AC_H, acHead = AC_HEAD, lanePad = LANE_PAD, laneFoot = LANE_FOOT, acGap = AC_GAP, listH = LIST_H, pageW = PAGE_W, pageGap = PAGE_GAP, pk = PK, bk = BK, cardW = CW, cardH = CH, CardAt = cardAt, colGap = COL_GAP, SpotAt = spotAt, qk = QK, FoeAt = foeAt, midY = boardMid(), qStep = QSTEP, pad = PAD }
local FILL = { 0.06, 0.06, 0.07, 0.97 }
local GOLD, GREEN, RED = { 0.95, 0.76, 0.34 }, { 0.45, 0.85, 0.50 }, { 0.92, 0.38, 0.35 }
local FOLK = { 0.56, 0.72, 0.92 }
AR.KIND = {
    Beast = { 0.44, 0.66, 0.34 }, Humanoid = { 0.80, 0.62, 0.38 }, Undead = { 0.58, 0.50, 0.80 },
    Demon = { 0.82, 0.32, 0.32 }, Elemental = { 0.30, 0.64, 0.88 }, Dragonkin = { 0.88, 0.56, 0.22 },
    Giant = { 0.62, 0.60, 0.52 }, Mechanical = { 0.66, 0.72, 0.78 }, Critter = { 0.60, 0.72, 0.50 },
}
local NO_KIND = { 0.52, 0.52, 0.58 }
-- (a rare creature is "Rare spawn" on a card: "Rare" alone is a tier now)
AR.RANK_WORD = { elite = "Elite", rareelite = "Rare elite", rare = "Rare spawn", worldboss = "Boss" }
-- THE PACE (0.1.1009). The player: "let's slow the battles down some, with
-- a speed adjustment available for folks who want to speed things up." A
-- step took 0.42 s, and 0.2 in a fight of seventy steps (14 s in all); now
-- 0.75 and never under 0.5 (45 s in all), and a menu under "VS" plays it
-- two or four times as fast (AR.SPEEDS, kept in the settings; twice is
-- about what it was). The numbers and the menu's place are Claude's.
AR.STEP, AR.STEP_MIN, AR.SHOW, AR.ANIM_ATTACK, AR.ANIM_DEATH = 0.75, 0.5, 45, 16, 1
-- A long fight is shown faster: AR.SHOW seconds in all, a step never
-- quicker than AR.STEP_MIN nor slower than AR.STEP.
function AR.StepTime(steps) return max(AR.STEP_MIN, min(AR.STEP, AR.SHOW / max(1, steps))) end
AR.SPEEDS = { { key = "1", label = "Speed 1x", k = 1 }, { key = "2", label = "Speed 2x", k = 2 }, { key = "4", label = "Speed 4x", k = 4 } }
-- How many times as fast the fight is shown, and that choice's key.
function AR.Speed()
    local key = AR.db and AR.db.speed
    for _, o in ipairs(AR.SPEEDS) do
        if o.key == key then return o.k, o.key end
    end
    return 1, "1"
end
-- The seconds a step of the fight shown takes now.
-- (how long the table waits before the next event: AR.StepNow, with THE
-- FIGHT IN ROUNDS)

local win, cards, seats, tiles, rows = nil, {}, {}, {}, {}
AR.Cards, AR.Tiles, AR.Rows, AR.Seats = cards, tiles, rows, seats -- (the test; `tiles`: the rows of the deck's list)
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
-- A fighter's rules as lines, every one (they stood on the card's face,
-- five at most, until 0.1.1082; now in its tooltip, AR.CardTip).
function AR.RuleLines(f)
    local lines = {}
    -- (a rule under one nothing gets past: the whole line in a dull red,
    -- see A RULE NOTHING GETS PAST; and one that gets no turn, AR.STARVE)
    local dead = AR.RulesNever(f.rules, f.asIs)
    local rules = f.rules or {}
    for i = 1, #rules do
        local r = rules[i]
        local ab = AR.ABIL[r.d]
        local when = AR.RuleSay(r)
        if dead[i] then
            lines[#lines + 1] = hex(AR.RULE_DEAD) .. ab.word .. "  " .. when .. "|r"
        else
            lines[#lines + 1] = hex(GOLD) .. ab.word .. "|r  " .. when
        end
    end
    return lines
end
-- THE RULES ARE IN THE TOOLTIP, THE TOOLTIP BESIDE THE CARD (0.1.1082). The
-- player, with a picture of a party card (five rule lines in its box, and
-- "Level 2 · 10/60" under it): "the level underneath seems redundant, let's
-- adjust the mouseover tooltip for cards to show up right beside the card,
-- and move the rules from the card front to the tooltip instead. i like the
-- little quote on the card like the kobold has". So a card's box holds the
-- line it says and nothing else; what it does is in its tooltip: a card of
-- yours its rules, an enemy's what it does (AR.Tricks: Claude's reading of
-- "the rules" for an enemy, so every face is alike).
AR.QUOTE_ROWS = 5
-- WHAT A KIND IS WEAK TO AND RESISTS, SHOWN (AR.KIND_VS). In 0.1.1151 an
-- arrow up and two emblems, an arrow down and two, at the right end of the
-- line of a card's kind and after a page's line. The player, 0.1.1152,
-- with a picture of the table and one of the character sheet's resistances:
-- "let's remove the weaknesses and strengths for types from the card faces
-- and leave that in the card maximize panel instead (we don't need it
-- during combat for glance-reference), but let's add it as a section in
-- with the primary stats, in the same format, with tooltips appropriate to
-- it. they can be smaller than the regular stat cards, maybe similar to
-- the difference between stats on the character panel and the resistance
-- pills there". So: nothing on a face, nothing after the page's line; in
-- the page's STATS, under the tiles and their pluses, a row of four pills,
-- a school's emblem and what damage of it comes to on this card ("+20%",
-- "-20%"; under the relic the party carries, what is left: "-4%"), each
-- with a tooltip (the school; the kind's share; the relic's). The box is
-- `room` higher for it. A card's TOOLTIP still names them (AR.VsLines):
-- an enemy has no page, and it is the one place its row is said. Claude's:
-- no heading over the pills, red for more and green for less, the number
-- with the relic in it, and that the tooltip's rows stay.
function AR.VsRoom() return AR.KIND_VS and (AR.KIND_VS.room or 22) or 0 end
-- (a card's pills: { k, n (percent, signed), words, emblem, color, tip })
function AR.VsPills(f, relic)
    local V, out = AR.KIND_VS, {}
    local kind = type(f) == "table" and AR.KinOf(f) or nil
    local row = V and AR.VsRow(kind) or nil
    if not row then return out end
    local R = (str(relic) and AR.RELICS) and AR.RELICS[relic] or nil
    local function add(k, way)
        local sc = AR.SCHOOL[k]
        local m = AR.KindVs(kind, k, relic)
        local n = floor((m - 1) * 100 + 0.5)
        local tip = { { sc.word, sc.color[1], sc.color[2], sc.color[3] } }
        tip[2] = { kind .. ": takes " .. floor((way > 0 and V.weak or V.soft) * 100 + 0.5) .. "% " .. (way > 0 and "more" or "less"), 0.86, 0.89, 0.94 }
        if R and type(R.resist) == "table" and R.resist[k] then
            tip[3] = { R.name .. ": takes " .. floor((plain(R.by) and R.by or V.soft) * 100 + 0.5) .. "% less", GOLD[1], GOLD[2], GOLD[3] }
        end
        out[#out + 1] = { k = k, n = n, words = (n > 0 and "+" or "") .. n .. "%", emblem = sc.emblem, color = sc.color, tip = tip }
    end
    for _, k in ipairs(row.weak) do add(k, 1) end
    for _, k in ipairs(row.soft) do add(k, -1) end
    return out
end
-- (made once on the page, in its STATS box: `x0` and `w` the tiles' left
-- end and width, `y` how far under the box's top)
function AR.VsPillsMake(p, sb, x0, w, y)
    if not AR.KIND_VS or type(p) ~= "table" or p.vsPills then return end
    p.vsPills = {}
    local n, gap = 4, 6
    local pw = floor((w - (n - 1) * gap) / n)
    for i = 1, n do
        local b = CreateFrame("Button", nil, sb)
        b:SetSize(pw, 18)
        b:SetPoint("TOPLEFT", sb, "TOPLEFT", x0 + (i - 1) * (pw + gap), -y)
        ns.RoundedRect(b, -4, 0, 9, T.border[1], T.border[2], T.border[3], 1)
        ns.RoundedRect(b, -3, 1, 8, unpack(FILL))
        b.glyph = b:CreateTexture(nil, "ARTWORK")
        b.glyph:SetSize(11, 11)
        b.glyph:SetPoint("LEFT", 7, 0)
        b.num = text(b, 9, true)
        b.num:SetPoint("RIGHT", -7, 0)
        b:SetScript("OnEnter", function(self) if self.tip then AR.ShowTip(self, self.tip) end end)
        b:SetScript("OnLeave", function() GameTooltip:Hide() end)
        b:Hide()
        p.vsPills[i] = b
    end
end
function AR.VsPillsFill(p, f)
    local pills = type(p) == "table" and p.vsPills or nil
    if not pills then return end
    local a = AR.Bank()
    local list = AR.VsPills(f, a and AR.RelicWorn(a) or nil)
    for i, b in ipairs(pills) do
        local x = list[i]
        if x then
            b.glyph:SetTexture(MEDIA .. x.emblem .. ".tga")
            b.glyph:SetVertexColor(x.color[1], x.color[2], x.color[3], 1)
            b.num:SetText(x.words)
            local c = (x.n > 0 and RED) or (x.n < 0 and GREEN) or T.textDim
            b.num:SetTextColor(c[1], c[2], c[3])
            b.tip, b.key = x.tip, x.k
            b:Show()
        else
            b.tip, b.key = nil, nil
            b:Hide()
        end
    end
end
function AR.VsLines(f)
    local V = AR.KIND_VS
    local row = (V and type(f) == "table" and not f.veiled) and AR.VsRow(AR.KinOf(f)) or nil
    if not row then return {} end
    local FL = AR.FLOAT
    local function names(list)
        local t = {}
        for i, k in ipairs(list) do t[i] = hex(AR.SCHOOL[k].color) .. AR.SCHOOL[k].word .. "|r" end
        return table.concat(t, ", ")
    end
    return { AR.Ico("micro_up", FL.hardCol) .. " " .. names(row.weak), AR.Ico("micro_down", FL.softCol) .. " " .. names(row.soft) }
end
function AR.CardLines(f)
    if type(f) ~= "table" then return {} end
    if f.boss or f.foe then
        -- (on a mission, one never met and never fought: AR.SCOUT)
        if f.veiled then return { "|cff9a9aa6Not met yet|r" } end
        local lines = {}
        for _, k in ipairs(AR.Tricks(f)) do lines[#lines + 1] = hex(GOLD) .. k[2] .. "|r  " .. k[3] end
        for _, l in ipairs(AR.VsLines(f)) do lines[#lines + 1] = l end
        return lines
    end
    local lines = AR.RuleLines(f)
    if AR.KIND_VS then
        local out = {}
        for i, l in ipairs(lines) do out[i] = l end
        for _, l in ipairs(AR.VsLines(f)) do out[#out + 1] = l end
        return out
    end
    return lines
end
-- The tooltip's place: its top beside the card's top, to the card's right;
-- to its left where the right would run off the screen (a tooltip's width
-- is not known when it is placed: AR.TIP_ROOM is the room asked for).
AR.TIP_GAP, AR.TIP_ROOM = 6, 260
function AR.TipSide(c)
    local r = type(c.GetRight) == "function" and c:GetRight() or nil
    local k = type(c.GetEffectiveScale) == "function" and c:GetEffectiveScale() or nil
    local uk, uw = UIParent:GetEffectiveScale(), UIParent:GetWidth()
    if not (plain(r) and plain(k) and plain(uk) and plain(uw)) or uk <= 0 then return "right" end
    return (r * k / uk + AR.TIP_GAP + AR.TIP_ROOM > uw) and "left" or "right"
end
function AR.TipBeside(c)
    local ok, side = pcall(AR.TipSide, c)
    GameTooltip:SetOwner(c, "ANCHOR_NONE")
    GameTooltip:ClearAllPoints()
    if ok and side == "left" then
        GameTooltip:SetPoint("TOPRIGHT", c, "TOPLEFT", -AR.TIP_GAP, 0)
    else
        GameTooltip:SetPoint("TOPLEFT", c, "TOPRIGHT", AR.TIP_GAP, 0)
    end
end
-- Stamina as pips: `n` of them lit, the rest dim; nothing shown for nil (a
-- boss). (`p.on` is for the test: a texture does not say its colour.)
local PIP_ON, PIP_OFF = { 0.95, 0.76, 0.34, 1 }, { 0.32, 0.32, 0.36, 0.9 }
local function makePips(parent, size, step, point, x, y)
    local list = {}
    for n = 1, AR.STAMINA do
        local p = parent:CreateTexture(nil, "OVERLAY")
        p:SetTexture(MEDIA .. "circle.tga")
        p:SetSize(size, size)
        p:SetPoint(point, parent, point, x + (n - 1) * step, y)
        p:Hide()
        list[n] = p
    end
    return list
end
local function setPips(list, n)
    for i, p in ipairs(list) do
        local on = n ~= nil and i <= n
        local col = on and PIP_ON or PIP_OFF
        p.on = on
        p:SetVertexColor(col[1], col[2], col[3], col[4])
        p:SetShown(n ~= nil)
    end
end
AR.REST_LOOK = 5
-- A suit's emblem (on a dark disc where `disc`), and beside it an arrow: up
-- and green where this suit beats the boss's on the table, down and red
-- where the boss's beats it. (`s.key`, `s.sign` are for the test.)
local function makeSuit(parent, size, point, x, y, disc)
    local s = {}
    if disc then
        s.disc = parent:CreateTexture(nil, "ARTWORK")
        s.disc:SetTexture(MEDIA .. "circle.tga")
        s.disc:SetVertexColor(0.05, 0.05, 0.06, 0.82)
        s.disc:SetSize(size, size)
        s.disc:SetPoint(point, parent, point, x, y)
        s.disc:Hide()
    end
    s.icon = parent:CreateTexture(nil, "OVERLAY")
    local inner = disc and floor(size * 0.72 + 0.5) or size
    s.icon:SetSize(inner, inner)
    if disc then s.icon:SetPoint("CENTER", s.disc, "CENTER", 0, 0) else s.icon:SetPoint(point, parent, point, x, y) end
    s.icon:Hide()
    return s
end
local function setSuit(s, key)
    local suit = AR.SUIT[key or ""]
    s.key = suit and key or nil
    if s.disc then s.disc:SetShown(suit ~= nil) end
    s.icon:SetShown(suit ~= nil)
    if suit then
        s.icon:SetTexture(MEDIA .. suit.icon .. ".tga")
        s.icon:SetVertexColor(suit.color[1], suit.color[2], suit.color[3], 1)
    end
end
-- WHAT IS COOLING (0.1.997). The player, told that a Mend comes back
-- every third turn and nothing shows it: "can we have a gauge on it or an
-- icon that "cools down" like we see on the player action bar, or if you
-- have a better idea?" A mark for each thing the card's rules name that
-- takes turns to come back (AR.Marks), in the rules' order: a dark disc
-- with the ability's emblem on the picture's lower edge (pips and suit
-- have its upper corners). Used, it goes dark from the top; each of the
-- card's turns after gives a share of it back from the bottom up
-- (AR.CoolShare: turns left of the turns it takes), eased; whole, it can
-- be used again. Turns are counted, not seconds, so the game's own sweep
-- (which runs by the clock) is not used. Emblems and colours: Claude's.
AR.MARK = {
    mend = { "micro_stat_heal", { 0.45, 0.86, 0.52 } },
    guard = { "micro_stat_guard", { 0.95, 0.76, 0.34 } },
    stun = { "micro_wpn_mace", { 0.93, 0.60, 0.33 } },
    bolt = { "micro_stat_spell", { 0.58, 0.64, 1.00 } },
    venom = { "micro_dispel_poison", { 0.62, 0.86, 0.36 } },
    plague = { "micro_dispel_disease", { 0.80, 0.66, 0.40 } },
    hex = { "micro_dispel_curse", { 0.72, 0.52, 0.95 } },
    bane = { "micro_stat_shadow_dmg", { 0.66, 0.46, 0.86 } },
}
for _, d in ipairs(AR.ABILS) do
    local ab = AR.ABIL[d]
    if ab.art then AR.MARK[d] = { ab.emblem, AR.SCHOOL[ab.school].color } end
end
-- EVERY ABILITY, AND A TIMER THAT RUNS (0.1.1009). The player: "let's set a
-- cooldown timer on all equipped abilities and show them all on each
-- character's card on the board, and have the timer transition to the next
-- phase gradually instead of jolting abrupt fill marks". Until now a mark
-- stood for what the card's RULES named, on a card of the party only, and
-- its dark part gave way by a share at each of the card's turns. Now:
-- a mark for every ability the card has, slotted or its own (those its
-- rules name first, in their order; one no rule uses is faint: it is never
-- done), up to AR.MARK_MOST; the party's cards alone, since nothing of an
-- enemy's cools (it fights by no rules). Used, the dark part
-- fills in AR.MARK_FILL of a second; then it gives way WITHOUT STOPPING,
-- timed so that each share is gone just as the card's next turn comes
-- (the steps until then are counted from the fight's own list), and it
-- runs at the fight's speed. A number on the mark says the turns left.
-- The number and the faint mark are Claude's.
AR.MARK_D, AR.MARK_STEP, AR.MARK_MOST, AR.MARK_FILL, AR.MARK_FALL = 22, 27, 7, 0.25, 0.4
-- THE DISCS STAND IN THE BOX UNDER THE PICTURE (0.1.1083). The player, the
-- rules gone from a card's face to its tooltip: "now that we have the
-- space, can we move some of the icons down there? abilities for example,
-- would be easier to see cooldowns and etc if they were down in that space
-- and perhaps a smidge larger". They stood 18 across on the picture's
-- bottom left. Now: 22 across, in a row centred in the box (AR.MarkRow:
-- AR.MARK_STEP from one to the next, closer where seven would not fit),
-- the line the card says under them; with no line the row is in the box's
-- middle, with no disc (an enemy's card) the line has the whole box
-- (AR.FaceLay). The numbers are Claude's; only the abilities' discs moved.
AR.MARK_PAD, AR.MARK_TOP, AR.MARK_ICON, AR.BOX_W, AR.BOX_H = 4, 7, 16, CW - 18, 72
AR.QUOTE_UNDER = 3
-- A row of `n` discs in a box `wide`: where the first begins, and the step.
function AR.MarkRow(n, wide)
    n = max(1, n)
    local step = AR.MARK_STEP
    if n > 1 then step = min(step, floor((wide - 2 * AR.MARK_PAD - AR.MARK_D) / (n - 1))) end
    return floor((wide - ((n - 1) * step + AR.MARK_D)) / 2 + 0.5), step
end
-- THE STATS ARE A ROW OF CHIPS IN THE BOX (0.1.1088). The player, with a
-- picture of the character sheet's resistances (a row of pills, each an
-- emblem in its colour and a number): "can we mimic this resistances row
-- style for stats on the cards? in the same section as abilities, but
-- abilities row on top, stats row on bottom". So: five chips along the
-- box's bottom edge, one a stat in AR.STATS' order, each the stat's emblem
-- in its colour (AR.PAGE_STAT: the sheet's own) and its number
-- (AR.StatOf); the discs above them, the line it says between the two (two
-- rows of it; four with no disc). The row stands at one height on every
-- card. Claude's, unasked: the sizes, and a number in green where points
-- were spent on that stat (the sheet's green is a raised stat too).
-- `left`: the emblem's inset; `room`: clear over the row; `top`: the
-- discs' inset with a row under them; `under` / `rows`: the line's rows.
AR.STAT_CHIP = { h = 16, gap = 2, side = 2, bottom = 3, icon = 10, left = 3, font = 9, room = 2, top = 5, under = 2, rows = 4 }
-- The row in a box `wide`: the first chip's left edge, a chip's width, the
-- step from one to the next.
function AR.StatRowAt(wide)
    local H, n = AR.STAT_CHIP, #AR.STATS
    local w = floor((wide - 2 * H.side - (n - 1) * H.gap) / n)
    return floor((wide - (n * w + (n - 1) * H.gap)) / 2 + 0.5), w, w + H.gap
end
-- How much of the box's height the row takes, from the bottom.
function AR.StatRowFoot() return AR.STAT_CHIP.bottom + AR.STAT_CHIP.h + AR.STAT_CHIP.room end
function AR.StatRowMake(c, box)
    local H = AR.STAT_CHIP
    local host = CreateFrame("Frame", nil, box)
    host:SetPoint("BOTTOMLEFT", box, "BOTTOMLEFT", 0, H.bottom)
    host:SetPoint("BOTTOMRIGHT", box, "BOTTOMRIGHT", 0, H.bottom)
    host:SetHeight(H.h)
    host:Hide()
    local chips = {}
    local x, w, step = AR.StatRowAt(AR.BOX_W)
    for i, k in ipairs(AR.STATS) do
        local P = AR.PAGE_STAT[k]
        local chip = CreateFrame("Frame", nil, host)
        chip:SetSize(w, H.h)
        chip:SetPoint("LEFT", host, "LEFT", x + (i - 1) * step, 0)
        ns.RoundedRect(chip, -4, 0, H.h / 2, T.border[1], T.border[2], T.border[3], 1)
        ns.RoundedRect(chip, -3, 1, H.h / 2 - 1, 0.075, 0.075, 0.085, 1)
        chip.glyph = chip:CreateTexture(nil, "ARTWORK")
        chip.glyph:SetTexture(MEDIA .. P[3])
        chip.glyph:SetSize(H.icon, H.icon)
        chip.glyph:SetPoint("LEFT", chip, "LEFT", H.left, 0)
        chip.glyph:SetVertexColor(P[2][1], P[2][2], P[2][3], 1)
        -- (by its middle, in the middle of what the emblem leaves: a number
        -- of three figures is never cut)
        chip.fs = text(chip, H.font, true)
        chip.fs:SetPoint("CENTER", chip, "CENTER", floor((H.left + H.icon) / 2), 0)
        chip.k = k
        chips[i] = chip
    end
    c.statHost, c.statChips = host, chips
end
-- The row filled for a fighter; `card`: its card in the deck, or none.
-- Says whether there is a row to show.
function AR.StatRowFill(c, f, card)
    local host = c.statHost
    if not host then return false end
    local pts = card and AR.Points(card) or nil
    local any = false
    for _, chip in ipairs(c.statChips) do
        local v = AR.StatSaid(f, chip.k)
        chip.fs:SetText(v and tostring(v) or "")
        local col = ((pts and pts[chip.k] > 0) or (AR.STAT_BUFF and type(f) == "table" and type(f.sb) == "table" and plain(f.sb[chip.k]) and f.sb[chip.k] > 0)) and GREEN or T.text
        chip.fs:SetTextColor(col[1], col[2], col[3])
        any = any or v ~= nil
    end
    if any then host:Show() else host:Hide() end
    return any
end
-- The box laid out for `n` discs and a line it says, or not; `stats`: the
-- row of chips stands along its bottom.
function AR.FaceLay(c, n, says, stats)
    local host, q, H = c.markHost, c.quote, AR.STAT_CHIP
    local x, step = AR.MarkRow(n, AR.BOX_W)
    local foot = stats and AR.StatRowFoot() or 0
    local first = stats and H.top or AR.MARK_TOP
    local y = says and first or floor((AR.BOX_H - foot - AR.MARK_D) / 2)
    for i, m in ipairs(c.marks or {}) do
        m.disc:ClearAllPoints()
        m.disc:SetPoint("TOPLEFT", host, "TOPLEFT", x + (i - 1) * step, -y)
    end
    local top = n > 0 and (first + AR.MARK_D + (stats and 2 or 4)) or 6
    q:ClearAllPoints()
    q:SetPoint("TOPLEFT", c.sayBox, "TOPLEFT", 8, -top)
    q:SetPoint("BOTTOMRIGHT", c.sayBox, "BOTTOMRIGHT", -8, stats and foot or (n > 0 and 5 or 6))
    if type(q.SetMaxLines) == "function" then
        if stats then q:SetMaxLines(n > 0 and H.under or H.rows) else q:SetMaxLines(n > 0 and AR.QUOTE_UNDER or AR.QUOTE_ROWS) end
    end
    c.faceN, c.faceSays, c.faceStats = n, says and true or false, stats and true or false
end
-- What a card can do that takes turns to come back, and which of it no
-- rule of the card uses.
function AR.Marks(f)
    local out, seen, idle = {}, {}, {}
    if type(f) ~= "table" then return out, idle end
    local function add(d, unused)
        -- (AR.MARK has a line for what takes turns to come back, and for nothing else)
        if AR.MARK[d or ""] and not seen[d] and #out < AR.MARK_MOST then
            seen[d] = true
            out[#out + 1] = d
            idle[d] = unused or nil
        end
    end
    -- (what stands under a rule nothing gets past is as good as in no
    -- rule; so is what gets no turn, AR.STARVE)
    local dead = AR.RulesNever(f.rules, f.asIs)
    for i, r in ipairs(type(f.rules) == "table" and f.rules or {}) do add(r.d, dead[i] and true or nil) end
    if type(f.keys) == "table" then
        -- (what is always on is not "used by no rule": it has none to be in)
        for _, d in ipairs(AR.Abilities(f)) do add(d, not AR.ABIL[d].always or nil) end
    end
    return out, idle
end
-- How much of a mark is dark: 1 as it is used, nothing when it is back.
function AR.CoolShare(d, left)
    local ab = AR.ABIL[d or ""]
    if not (ab and ab.cd) or not plain(left) then return 0 end
    return max(0, min(1, left / ab.cd))
end
-- Where a mark's dark part should be: on its way from `from` to `to`,
-- `t` of `dur` steps gone.
function AR.CoolAt(from, to, t, dur)
    return from + (to - from) * max(0, min(1, t / max(0.001, dur)))
end
-- The dark part drawn, on its way to where it should be: it never jumps.
-- Growing (the ability was used) it is whole in AR.MARK_FILL of a second;
-- giving way it follows, and a sudden drop takes AR.MARK_FALL at most.
function AR.CoolMove(cur, want, dt)
    if want > cur then return min(want, cur + dt / AR.MARK_FILL) end
    return max(want, cur - dt / AR.MARK_FALL)
end
-- The steps of the fight shown from step `i` to the next turn of fighter
-- `a` (its turn's first step carries what is cooling); to the fight's end
-- where it has none.
function AR.TurnAfter(events, i, a)
    events = type(events) == "table" and events or {}
    for j = i + 1, #events do
        if events[j].a == a and events[j].cd then return j - i end
    end
    return max(1, #events - i + 1)
end
-- (`m.key`, `m.lvl`, `m.from`, `m.to`, `m.left`, `m.idle` are for the test
-- too. The dark part is a dark disc in a child of a frame that clips, hung
-- from the disc's top: a texture of the clipping frame itself would not
-- be cut.)
-- A DISC NAMES ITSELF, AND ITS NUMBER CAN BE READ (0.1.1045). The player,
-- of the discs on a card's picture: "the little ability icon has no tooltip
-- and the cooldown number is often illegible". The number stood 9 pt and
-- plain over the ability's own emblem. Now, while an ability cools, its
-- emblem is faint (AR.MARK_DIM) and the turns left stand over it larger
-- and outlined (AR.MARK_NUM); and a disc pointed at shows the ability's
-- tooltip as its small card does (AR.MarkTip), with "Ready in N turns"
-- under it while it cools. It takes no click from the card under it. The
-- numbers: Claude's.
AR.MARK_NUM, AR.MARK_DIM = 14, 0.25
function AR.MarkTip(owner, c, m)
    local d = type(m) == "table" and m.key or nil
    local ab = d and AR.ABIL[d]
    if not ab then return false end
    local f = type(c) == "table" and c.f or nil
    local lv = (type(f) == "table" and type(f.alv) == "table" and plain(f.alv[d])) and f.alv[d] or 1
    local rows = AR.AbilRows(d, lv > 1 and (ab.word .. " +" .. (lv - 1)) or nil, f, lv)
    if AR.State.state == "fight" and plain(m.left) and m.left > 0 then
        rows[#rows + 1] = { AR.Ico("micro_hearth", GOLD) .. " Ready in " .. m.left .. (m.left == 1 and " turn" or " turns"), GOLD[1], GOLD[2], GOLD[3] }
    end
    return AR.ShowTip(owner, rows)
end
local function makeMarks(c, box)
    local host = CreateFrame("Frame", nil, c)
    host:SetAllPoints(box)
    host:SetFrameLevel(c:GetFrameLevel() + 10)
    c.markHost = host
    -- (the numbers: over the dark parts)
    local top = CreateFrame("Frame", nil, host)
    top:SetAllPoints(host)
    top:SetFrameLevel(host:GetFrameLevel() + 3)
    local D = AR.MARK_D
    c.marks = {}
    for n = 1, AR.MARK_MOST do
        local m = {}
        m.disc = host:CreateTexture(nil, "ARTWORK")
        m.disc:SetTexture(MEDIA .. "circle.tga")
        m.disc:SetVertexColor(0.05, 0.05, 0.06, 0.82)
        m.disc:SetSize(D, D)
        m.disc:SetPoint("TOPLEFT", host, "TOPLEFT", AR.MARK_PAD + (n - 1) * AR.MARK_STEP, -AR.MARK_TOP)
        m.disc:Hide()
        m.icon = host:CreateTexture(nil, "OVERLAY")
        m.icon:SetSize(AR.MARK_ICON, AR.MARK_ICON)
        m.icon:SetPoint("CENTER", m.disc, "CENTER", 0, 0)
        m.icon:Hide()
        m.clip = CreateFrame("Frame", nil, host)
        m.clip:SetPoint("TOPLEFT", m.disc, "TOPLEFT", 0, 0)
        m.clip:SetPoint("TOPRIGHT", m.disc, "TOPRIGHT", 0, 0)
        m.clip:SetHeight(D)
        m.clip:SetClipsChildren(true)
        m.clip:Hide()
        local inner = CreateFrame("Frame", nil, m.clip)
        inner:SetSize(D, D)
        inner:SetPoint("TOP", m.clip, "TOP", 0, 0)
        m.veil = inner:CreateTexture(nil, "OVERLAY")
        m.veil:SetTexture(MEDIA .. "circle.tga")
        m.veil:SetVertexColor(0, 0, 0, 0.8)
        m.veil:SetAllPoints(inner)
        m.num = text(top, AR.MARK_NUM, true, { 1, 1, 1 })
        ns:SetFont(m.num, AR.MARK_NUM, "OUTLINE", true)
        m.num:SetPoint("CENTER", m.disc, "CENTER", 0, 0)
        m.num:SetText("")
        m.hit = CreateFrame("Frame", nil, top)
        m.hit:SetAllPoints(m.disc)
        if m.hit.EnableMouse then m.hit:EnableMouse(true) end
        if m.hit.SetMouseClickEnabled then pcall(m.hit.SetMouseClickEnabled, m.hit, false) end
        m.hit:SetScript("OnEnter", function(self) AR.MarkTip(self, c, m) end)
        m.hit:SetScript("OnLeave", function() GameTooltip:Hide() end)
        m.hit:Hide()
        m.lvl, m.from, m.to, m.t, m.dur, m.left = 0, 0, 0, 0, 1, 0
        c.marks[n] = m
    end
end
local function drawMark(m)
    local dark = m.key ~= nil and m.lvl > 0
    m.clip:SetShown(dark)
    if dark then m.clip:SetHeight(max(1, m.lvl * AR.MARK_D)) end
end
-- A card filled: its marks, each whole; `idle`: which of them no rule uses.
local function setMarks(c, keys, idle)
    for n, m in ipairs(c.marks) do
        local d = keys and keys[n]
        local mk = d and AR.MARK[d]
        m.key = mk and d or nil
        m.idle = (mk and idle and idle[d]) and true or nil
        m.disc:SetShown(mk ~= nil)
        m.icon:SetShown(mk ~= nil)
        m.icon:SetAlpha(1)
        m.hit:SetShown(mk ~= nil)
        if mk then
            m.icon:SetTexture(MEDIA .. mk[1] .. ".tga")
            m.icon:SetVertexColor(mk[2][1], mk[2][2], mk[2][3], m.idle and 0.35 or 1)
        end
        m.lvl, m.from, m.to, m.t, m.dur, m.left = 0, 0, 0, 0, 1, 0
        m.num:SetText("")
        drawMark(m)
    end
end
-- A turn of the card's in the fight shown: what is cooling (`cd`: turns
-- left by ability), and the steps until its next turn (`steps`), by when
-- each has given back a turn's share; `snap`: as it stands, nothing
-- moving (the fight skipped to its end).
local function coolMarks(c, cd, snap, steps)
    for _, m in ipairs(c.marks) do
        if m.key then
            local left = plain(cd[m.key]) and cd[m.key] or 0
            m.left = left
            m.from, m.t, m.dur = AR.CoolShare(m.key, left), 0, max(1, steps or 1)
            m.to = snap and m.from or AR.CoolShare(m.key, max(0, left - 1))
            if snap then m.lvl = m.from end
            m.num:SetText(left > 0 and tostring(left) or "")
            m.icon:SetAlpha(left > 0 and AR.MARK_DIM or 1)
            drawMark(m)
        end
    end
end
-- Every frame: each mark's dark part where it should be by now (`run`: the
-- fight is being shown, so the timers go on; `step`: the seconds a step
-- takes now).
local function runMarks(c, dt, run, step)
    for _, m in ipairs(c.marks) do
        if m.key then
            if run and m.t < m.dur then m.t = min(m.dur, m.t + dt / max(0.001, step)) end
            local want = AR.CoolAt(m.from, m.to, m.t, m.dur)
            if m.lvl ~= want then
                m.lvl = AR.CoolMove(m.lvl, want, dt)
                drawMark(m)
            end
        end
    end
end
-- What a card's stats say of it, one line a stat: { key, word, number,
-- points spent on it, what that comes to }. For the tooltip.
function AR.StatLines(f, card)
    local out = {}
    if type(f) ~= "table" or type(f.stats) ~= "table" then return out end
    local pts = AR.Points(card)
    local function line(k, words) out[#out + 1] = { k, AR.STAT[k].word, AR.StatSaid(f, k), pts[k], words } end
    -- (no dash before the number, 0.1.1045; the player, of "Attack Base -
    -- 12": "my dash is reading like a minus/negative. that's my bad")
    -- (a caster's weapon in its hand: its Attack is of Intellect, AR.ARCANE)
    local arc = AR.ArmArcane and AR.ArmArcane(f.arm) and plain(f.spell)
    line("str", "Attack Base " .. f.atk .. (arc and ", abilities only" or ""))
    -- (on the table: with what its side's always-on abilities give it, AR.STAT_BUFF)
    local upAgi = (AR.STAT_BUFF and type(f.sb) == "table" and plain(f.sb.agi)) and f.sb.agi or 0
    line("agi", "Dodge " .. floor(AR.MissAt(upAgi ~= 0 and { dodge = (f.dodge or 0) + upAgi * AR.DODGE_PT } or f) * 100 + 0.5) .. "%")
    line("sta", "Health " .. f.hp)
    local casts = false
    for _, ab in pairs(AR.ABIL) do
        if ab.key and type(f.keys) == "table" and f.keys[ab.key] and AR.AbilStat(ab) == "int" then casts = true end
    end
    line("int", arc and ("Attack Base " .. f.spell .. (casts and (", Spell Base " .. floor(f.spell * 1.6 + 0.5)) or ""))
        or (AR.StatUsed(f, "int") and ("Spell Base " .. floor(f.spell * 1.6 + 0.5)) or "No spell yet"))
    line("spi", AR.StatUsed(f, "spi") and ("Healing Base " .. f.heal) or "No healing yet")
    return out
end
-- THE PAGE'S STATS ARE TILES WITH TOOLTIPS (0.1.977). Under the five
-- tiles stood five lines, each stat's name and what it comes to ("Strength
-- ... a blow of 5"). The player, with that part ringed in red: "can we
-- consolidate this section into tooltipped stat cards instead of spelling
-- out the stat effects? also, let's add a Tier/Quality line somewhere that
-- has a tooltip about how that effects the card. we'll refine from there."
-- So the lines are gone and a tile's tooltip says it all; and under Vigor
-- stands a line "Tier" with the tier's word, whose tooltip is AR.TierTip.
-- A tooltip here is a list of { words, r, g, b }, the first its title.
local TIP_BODY, TIP_DIM = { 0.86, 0.89, 0.94 }, { 0.6, 0.6, 0.65 }
local function tipLine(out, words, col) out[#out + 1] = { words, col[1], col[2], col[3] } end
-- A stat's tile: `l` is one of AR.StatLines, `col` the stat's colour.
-- THE WORDS OF A STAT (0.1.1044). They were sentences: "Spirit 10 / How
-- much it heals. / Now: a healing of 31." The player, with that tooltip:
-- "let's change the language on this (attached) and similarly anywhere
-- else to which this would apply. Spirit 10 / Affects healing power /
-- Healing Base - 31". So every stat says what it AFFECTS, then the number
-- it comes to under that number's name: Attack Base, Dodge, Health, Spell
-- Base, Healing Base. Those of the other four stats, and "Points placed -
-- N" for the last line: Claude's, after the player's one.
function AR.StatTip(l, col)
    local out = {}
    local st = type(l) == "table" and AR.STAT[l[1] or ""] or nil
    if not st then return out end
    tipLine(out, st.word .. "  " .. tostring(l[3]), col or { 1, 1, 1 })
    tipLine(out, st.does, TIP_BODY)
    if l[5] then tipLine(out, l[5], TIP_BODY) end
    if plain(l[4]) and l[4] > 0 then tipLine(out, "Points placed " .. l[4], { 0.95, 0.76, 0.34 }) end
    return out
end
-- What a card's tier does for it, every number read from AR.TIERS.
local NTH = { [2] = "second", [3] = "third", [4] = "fourth", [5] = "fifth" }
function AR.TierTip(card)
    local out = {}
    if type(card) ~= "table" then return out end
    local q, tier = AR.TierOf(card)
    tipLine(out, tier.word, AR.TierColor(q))
    local more = floor((tier.mul - 1) * 100 + 0.5)
    tipLine(out, more > 0 and ("Health and attack " .. more .. "% over a Common card's.") or "Its creature's own health and attack, nothing added.", TIP_BODY)
    tipLine(out, "It can reach level " .. tier.cap .. ".", TIP_BODY)
    local up = tier.cap - 1
    local pts = up + (tier.every and floor(up / tier.every) or 0)
    tipLine(out, "A point to place at every level it rises"
        .. (tier.every == 1 and ", and a second with each" or (tier.every and (", and one more at every " .. (NTH[tier.every] or (tier.every .. "th")) .. " level") or ""))
        .. ": " .. pts .. " by level " .. tier.cap .. ".", TIP_BODY)
    local pay = AR.PAY[q] or 1
    if not AR.Kept(card) then
        tipLine(out, "Spent, it gives " .. pay .. (pay == 1 and " point" or " points") .. "; offered for luck, " .. tier.luck .. " lucky finds.", TIP_BODY)
    end
    -- (in a hundred where that is a whole number, else in a thousand)
    local share = tier.share * 100
    local whole = math.abs(share - floor(share + 0.5)) < 1e-6
    tipLine(out, "About " .. (whole and (floor(share + 0.5) .. " in 100") or (floor(share * 10 + 0.5) .. " in 1000")) .. " cards found are " .. tier.word .. ".", TIP_DIM)
    return out
end
-- (a tooltip of that kind shown on `owner`)
-- A TOOLTIP'S MARKS STAND HIGHER (0.1.1044). The player, of an ability's
-- tooltip: "we need to shift the icons up a pixel or 2". A mark in a line
-- of words is the game's own escape for a picture, and its fifth number
-- moves it up or down; AR.TIP_UP is written there for every mark of a
-- tooltip's lines (AR.TipUp). Which way a number above nought moves it is
-- not in the game's source nor its wiki; the game's own uses (a picture
-- larger than its line given -1 or -2) say up. UNSEEN: if they stand lower
-- still, the number's sign is wrong. Two: Claude's.
AR.TIP_UP = 2
function AR.TipUp(words)
    if not str(words) then return words end
    return (words:gsub("(|T[^|]-%.tga:%d+:%d+:%d+:)0(:64:64:)", function(a, b) return a .. AR.TIP_UP .. b end))
end
function AR.ShowTip(owner, lines)
    if type(lines) ~= "table" or not lines[1] then return false end
    GameTooltip:SetOwner(owner, "ANCHOR_TOP")
    GameTooltip:SetText(AR.TipUp(lines[1][1]), lines[1][2], lines[1][3], lines[1][4])
    for i = 2, #lines do GameTooltip:AddLine(AR.TipUp(lines[i][1]), lines[i][2], lines[i][3], lines[i][4], true) end
    GameTooltip:Show()
    return true
end
-- What a card can be given up for: { key, label, face (the short words of
-- its button) }. "pts": points that wait in the deck (AR.Spend); "luck"
-- (AR.Offer). Nothing for an earned card, nor for a card of a party locked
-- in.
function AR.NameOf(card, k)
    if type(card) ~= "table" then return "card" end
    if str(card.n) then return card.n end
    local ok, f = pcall(AR.OfCard, card, k or 1)
    return (ok and type(f) == "table" and str(f.name)) and f.name or "card"
end
function AR.SpendChoices(a, card, k)
    local out = {}
    if type(card) ~= "table" or AR.Kept(card) or held(a, card.u) then return out end
    local n = AR.SpendGives(card)
    -- ("its twin", until 0.1.1039; the player: "i don't understand what
    -- twins means". It is another card of the same creature, so it is
    -- called that, by its name.)
    local face = n .. (n == 1 and " point" or " points")
    out[1] = { key = "pts", face = face, label = face .. (AR.Twin(a, card) and (", xp to another " .. AR.NameOf(card, k)) or "") }
    out[2] = { key = "luck", label = (select(2, AR.TierOf(card))).luck .. " lucky finds" }
    return out
end

-- The creature's picture: asked for when the card is shown, and twice more
-- if nothing has come (the bestiary's page needed the same: 0.1.886).
-- THE PICTURE'S FRAMING (0.1.976). The player, with two pictures (a found
-- card's dwarf and a page's priestess, each with the head cut off by the
-- picture's top edge): "what can we do about this portrait problem?"
-- Until now nothing here told a picture's camera anything. MEASURED on the
-- two pictures: the priestess stood about 403 high in a box 382 high, her
-- middle 18 over the box's; the dwarf about 275 in 257, 11 over. So in a
-- box wider than it is high the game's own framing makes a standing figure
-- about 1.06 times the box and sets it 4 to 5 hundredths high: the head
-- goes. READ in the game's source: its own small pictures of someone
-- (the quest window's, the guild news', the tutorial's) all ask for
-- SetPortraitZoom(0.6), head and shoulders; and this addon's unit frames
-- set SetPortraitZoom and SetCamDistanceScale after every SetUnit, which
-- is seen to work here. So a picture is framed one of two ways:
--   bust   the game's portrait at 0.6 (a CARD's small picture; changed
--          since, see under)
--   whole  the whole figure, the camera 1.3 times as far (a PAGE's big
--          picture): by the measure above the figure is then 0.81 of the
--          box with its head 6 hundredths of the box under the top edge
-- Set as the frame is made and again after every asking for a creature.
-- Which way a card is framed is Claude's pick; /men arena portrait flips
-- it for a look (AR.db.portrait). `MinimalUIDB.arenalook` counts what was
-- done and what could not be.
-- THE NUMBERS ARE THE PLAYER'S PICK (0.1.990), after four tries of ours
-- (dist/ARENA.md has each with its screenshot). 0.6 with the camera not
-- drawn back (0.1.976, 0.1.986): everything in the picture, people from
-- head to knee with the head at the top edge. The portrait camera itself,
-- 1, drawn back 1.7 (0.1.977 to 0.1.985): people right; a murloc, a gnoll
-- and a snake thrown out, because the model is TURNED after that camera is
-- aimed at its head (seen on the sheet of 0.1.987: the same camera not
-- turned shows them whole, in profile). People one way and creatures
-- another, with a camera of our own on a creature's far side to turn its
-- head (0.1.989): the player, with all three side by side for a murloc, a
-- gnoll, three people and a wolf: "A actually looks ok for everything in
-- this shot". A is 0.6 drawn back 1.25, turned AR.HAND. One framing for
-- every card. Do not change these numbers on reasoning: show the player
-- their own cards in the framings side by side (git has the sheet:
-- tag stage/before-one-framing, AR.Sheet) and let them pick.
AR.LOOKS = { bust = { zoom = 0.6, back = 1.25 }, whole = { zoom = 0, back = 1.3 } }
AR.TURN = 0.45
-- A CARD IS HEAD AND SHOULDERS AGAIN (0.1.985). It was the whole figure
-- from 0.1.978 while three trials looked for what cut a found card's head
-- off ("it's worse than before ... as the card moved, she pivoted and the
-- camera panned down some"). FOUND, seen and on record (dist/ARENA.md): a
-- head-and-shoulders camera is worked out for the scale its frame has when
-- the creature is asked for, and kept; a frame scaled afterwards shows the
-- chest. A card of the board is at one size from its making; a found card
-- grew and shrank at every frame, and since this version stands at one
-- size (AR.FanPose). So: NEVER scale a card's frame, or a frame over it,
-- after its creature was asked for; where that can't be helped, the
-- game's own cure once afterwards: `m:RefreshCamera()`, then AR.Framing
-- (SEEN in the trial of 0.1.981; at every frame the picture is then not
-- drawn at all). The whole figure is not hurt by a change of size.
AR.LOOK_AT = { card = "bust", page = "whole" }
local function lookNote(what)
    if not MinimalUIDB then return end
    local t = MinimalUIDB.arenalook
    if type(t) ~= "table" then
        t = {}
        MinimalUIDB.arenalook = t
    end
    t[what] = (plain(t[what]) and t[what] or 0) + 1
end
-- Which way a picture is framed: by where it is, a card's as chosen.
function AR.LookOf(where)
    if where == "card" and AR.db and AR.LOOKS[AR.db.portrait or ""] then return AR.db.portrait end
    return AR.LOOK_AT[where] or "whole"
end
-- The picture `m` (a model's frame, `m.where` = "card" or "page") told how
-- to frame what it shows, and turned a little to one side. True when both
-- calls were there and were taken.
function AR.Framing(m)
    if type(m) ~= "table" then return false end
    local key = AR.LookOf(m.where)
    local look = AR.LOOKS[key]
    if type(m.SetPortraitZoom) ~= "function" or type(m.SetCamDistanceScale) ~= "function" then
        lookNote("not framed: a picture has no such call here")
        return false
    end
    if type(m.SetFacing) == "function" then pcall(m.SetFacing, m, AR.TURN) end
    local ok = pcall(m.SetPortraitZoom, m, look.zoom)
    ok = pcall(m.SetCamDistanceScale, m, look.back) and ok
    m.look = ok and key or nil
    m.framedAs = ok and (tostring(look.zoom) .. "/" .. tostring(look.back)) or nil
    lookNote(ok and ("framed: " .. tostring(m.where) .. " as " .. key) or "not framed: the game would not take it")
    return ok
end
-- (a picture's creature has arrived: framed once more)
function AR.Arrived(m)
    AR.Framing(m)
    pcall(AR.AnimCount, m, "arrived")
    -- (what it holds, now that it is there to hold it; not without end:
    -- see AR.ANIM_KIND)
    if m.arm and (m.holds or 0) < AR.ARMS.holds then pcall(AR.ArmHold, m) end
    -- (a picture that arrives stands: in a fight, into its ready stance)
    m.rest = nil
    local c = m.owner
    if type(c) == "table" then pcall(AR.Stance, c) end
end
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
    -- (after the asking, as the unit frames do: a frame cleared and asked
    -- anew is not trusted to have kept its framing)
    AR.Framing(m)
    -- (asked anew, what it held is gone with what was shown: held again)
    if m.arm then pcall(AR.ArmHold, m) end
    if (try or 1) < 3 and C_Timer and C_Timer.After then
        C_Timer.After((try or 1) == 1 and 0.4 or 1.2, function()
            if m.wants ~= id or not m:IsVisible() then return end
            local okF, file = pcall(m.GetModelFileID or function() return 1 end, m)
            if not (okF and plain(file) and file > 0) then askModel(m, id, (try or 1) + 1) end
        end)
    end
end

-- (`host`: a card that stands free of the window, as the one a find is
-- shown with: a child of that frame, at its own size, taking no mouse)
-- A CARD'S XP ON ITS FACE (0.1.1113; `AR.XPLINE = nil`: none). The player:
-- "can we add an xp bar to the card faces so i can see it on the board?"
-- Until 0.1.1082 the words "Level 2 · 10/60" stood under a card; since
-- then its xp was on its page alone. A thin line right under the health
-- gauge, as wide: how far the card is to its next level; a card at its
-- last level has none, and an enemy's card never. In a colour of its own
-- (the health gauge is green, gold and red by turns): Claude's.
AR.XPLINE = { h = 3, gap = 2, col = { 0.64, 0.5, 0.95 }, track = 0.08 }
-- (made on the card `c` under its health gauge `bar`, `w` wide)
function AR.XpLineMake(c, bar, w)
    local L = AR.XPLINE
    if not L or not c or not bar or c.xpLine then return end
    c.xpTrack = c:CreateTexture(nil, "BORDER")
    c.xpTrack:SetPoint("TOPLEFT", bar, "BOTTOMLEFT", 1, -L.gap)
    c.xpTrack:SetSize(w, L.h)
    c.xpTrack:SetColorTexture(1, 1, 1, L.track)
    c.xpLine = c:CreateTexture(nil, "ARTWORK")
    c.xpLine:SetPoint("TOPLEFT", bar, "BOTTOMLEFT", 1, -L.gap)
    c.xpLine:SetSize(1, L.h)
    c.xpLine:SetColorTexture(L.col[1], L.col[2], L.col[3], 1)
    c.xpW = w
    c.xpTrack:Hide()
    c.xpLine:Hide()
end
-- (what the card `c` shows of the fighter `f` it was filled with: the xp
-- of your own card of it, where it has a level still to come. Only the
-- party's cards on the board are ever asked: AR.XpLineAll; any other card
-- keeps the line hidden as it was made.)
function AR.XpLineSync(c, f)
    if not c or not c.xpLine then return end
    local a = (AR.XPLINE and type(f) == "table" and not f.boss and not f.foe and f.u) and AR.Bank() or nil
    local card = a and AR.Find(a, f.u) or nil
    local lv = (type(card) == "table" and plain(card.lv)) and floor(card.lv) or nil
    local need = (lv and lv < AR.CapOf(card)) and AR.Need(lv) or nil
    local have = need and max(0, min(need, plain(card.xp) and card.xp or 0)) or 0
    c.xpTrack:SetShown(need ~= nil)
    c.xpLine:SetShown(need ~= nil and have > 0)
    if need then c.xpLine:SetWidth(max(1, c.xpW * have / need)) end
end
-- (every card of the party on the board, at each redraw: a fight's end
-- redraws without filling the cards anew, and the xp has just moved)
function AR.XpLineAll()
    for i = 1, AR.PARTY do
        local c = AR.Cards and AR.Cards[i]
        if c and S.party and S.party[i] and c.f == S.party[i] then AR.XpLineSync(c, S.party[i]) end
    end
end
local function makeCard(i, host)
    local c = CreateFrame("Button", nil, host or win)
    c:SetSize(CW, CH)
    c:SetFrameLevel((host or win):GetFrameLevel() + 4) -- (over its side's frame and an empty seat)
    c.i = i
    c.k = host and 1 or select(3, cardAt(i))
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
        m:SetScript("OnAnimFinished", function(self) AR.AnimEnded(self) end)
        m.where, m.home = "card", clip
        AR.Framing(m)
        -- (and once more when what was asked for has arrived: whether a
        -- creature that comes late keeps the framing given before it is
        -- not known)
        pcall(m.SetScript, m, "OnModelLoaded", AR.Arrived)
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
    pcall(AR.XpLineMake, c, bar, c.hpW)
    -- (0.1.1031; the player: "we need a current HP value somewhere. in the
    -- middle of the HP gauge is fine". On a frame of its own over the
    -- gauge, outlined: the gauge is 5 high and the number stands over it.)
    local hpOver = CreateFrame("Frame", nil, c)
    hpOver:SetAllPoints(bar)
    hpOver:SetFrameLevel(c:GetFrameLevel() + 11)
    c.hpNum = hpOver:CreateFontString(nil, "OVERLAY")
    -- (one size on the screen whatever the card's scale: a party's card is
    -- drawn at 0.7 and a pack's smaller; a boss's larger card keeps its own)
    ns:SetFont(c.hpNum, floor(AR.FLOAT.hp / min(1, (plain(c.k) and c.k > 0) and c.k or 1) + 0.5), "OUTLINE", true)
    c.hpNum:SetTextColor(1, 1, 1)
    c.hpNum:SetPoint("CENTER", bar, "CENTER", 0, 0)
    -- the line of kind and level
    c.kind = text(c, 9, false, T.textDim)
    c.kind:SetPoint("TOPLEFT", bar, "BOTTOMLEFT", 2, -6)
    c.level = text(c, 9, true, T.textDim)
    c.level:SetPoint("TOPRIGHT", bar, "BOTTOMRIGHT", -2, -6)
    -- the box: a line it says (0.1.1082; its rules, and a boss's tricks,
    -- went to the tooltip: AR.CardLines)
    local box = CreateFrame("Frame", nil, c)
    box:SetPoint("TOPLEFT", bar, "BOTTOMLEFT", 0, -22)
    box:SetPoint("TOPRIGHT", bar, "BOTTOMRIGHT", 0, -22)
    box:SetHeight(72)
    ns.RoundedRect(box, -6, 0, 6, 0.115, 0.115, 0.13, 1)
    -- (kept by name HERE: further down this function a second local called
    -- `box`, the frame of the rising numbers laid on the PICTURE, hides
    -- this one. 0.1.1083 handed that one to the discs and the line it says,
    -- and both stood on the picture: seen in game)
    c.sayBox = box
    c.quote = text(box, 9, false, T.textDim)
    c.quote:SetPoint("TOPLEFT", 8, -6)
    c.quote:SetPoint("BOTTOMRIGHT", -8, 6)
    c.quote:SetJustifyH("CENTER")
    c.quote:SetJustifyV("MIDDLE")
    c.quote:SetSpacing(2)
    if type(c.quote.SetMaxLines) == "function" then c.quote:SetMaxLines(AR.QUOTE_ROWS) end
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
    -- (their own frame, which undoes the card's scale: see `float`)
    local okB, fbox = pcall(CreateFrame, "Frame", nil, over)
    if okB and fbox then
        fbox:SetAllPoints(over)
        fbox:SetFrameLevel(c:GetFrameLevel() + 14)
        c.floatBox = fbox
    end
    for n = 1, 5 do c.floats[n] = AR.FloatMake(c.floatBox or over, c:GetFrameLevel() + 14) end
    c.over = over
    -- stamina: pips on the picture's corner, over the figure (a card of
    -- the deck only)
    c.pips = makePips(over, 9, 12, "TOPLEFT", 6, -6)
    -- its suit, on the picture's other corner
    c.suit = makeSuit(over, 18, "TOPRIGHT", -5, -5, true)
    -- what it can do that takes turns to come back: in the box under the
    -- picture (c.sayBox)
    makeMarks(c, c.sayBox)
    -- its five stats: a row of chips along the box's bottom
    local okR, whyR = pcall(AR.StatRowMake, c, c.sayBox)
    if not okR and MinimalUIDB then MinimalUIDB.arenastatrow = tostring(whyR) end
    -- under the card: its level and xp; in a fight, its fate
    -- (a text of `win.words`, the frame over the sides: one of the window
    -- itself is drawn under a side's ground and never seen)
    c.under = text(host or win.words, i == AR.PARTY + 1 and 10 or 9, true, T.textDim)
    c.under:SetPoint("TOP", c, "BOTTOM", 0, i == AR.PARTY + 1 and -5 or -4)
    if i ~= AR.PARTY + 1 then
        -- (no wider than a card and the gap to the next column)
        c.under:SetWidth(i <= AR.PARTY and PW + COL_GAP - 4 or QW + QGAP - 2)
        c.under:SetJustifyH("CENTER")
        c.under:SetWordWrap(false)
    end
    -- (the right button on a card of the party takes it out; held and
    -- dragged, it goes to another seat, or back to the deck)
    c.dx, c.dy, c.lift = 0, 0, 0
    if host then
        c.free = true
        if c.EnableMouse then pcall(c.EnableMouse, c, false) end
        return c
    end
    if c.RegisterForClicks then pcall(c.RegisterForClicks, c, "LeftButtonUp", "RightButtonUp") end
    if c.RegisterForDrag then pcall(c.RegisterForDrag, c, "LeftButton") end
    c:SetScript("OnClick", function(self, button)
        if button == "RightButton" then
            if self.i <= AR.PARTY and S.state == "ready" and S.cards[self.i] then AR:Toggle(S.cards[self.i]) end
            return
        end
        -- (a turn asked: the one the chosen thing is for)
        if AR.TurnClick(self) then return end
        -- (turned over: Shift and a click; an enemy's card by a plain one)
        if self.i > AR.PARTY or (type(IsShiftKeyDown) == "function" and IsShiftKeyDown()) then
            AR.FlipAsk(self)
            return
        end
        AR:Pick(self.i)
    end)
    c:SetScript("OnDragStart", function(self) if self.i <= AR.PARTY and S.cards[self.i] then AR:DragStart(S.cards[self.i], self.i) end end)
    c:SetScript("OnDragStop", function() AR:DragEnd() end)
    c:SetScript("OnEnter", function(self) AR.CardTip(self) end)
    c:SetScript("OnLeave", function() GameTooltip:Hide() end)
    c.dx, c.dy, c.lift = 0, 0, 0
    return c
end

-- What a click on a card does now, a short line each (AR.TIP): a card of
-- the table, an enemy's, a tile of the deck.
AR.TIP = { page = "Click: page", out = "Right-click: out of the party", into = "Right-click: into the party", flip = "Shift-click: flip", foe = "Click: flip" }
function AR.CardActs(c)
    local f, card, out = c.f, c.card, {}
    if type(f) ~= "table" then return out end
    local ready, locked = S.state == "ready", AR.Locked(AR.Bank())
    local flips = false
    if not c.tile and S.state ~= "fight" then
        local okB, back = pcall(AR.BackOf, f, card)
        flips = okB and back ~= nil
    end
    if f.foe or f.boss then
        if flips then out[1] = AR.TIP.foe end
        return out
    end
    if c.tile then
        if not card then return out end
        out[1] = AR.TIP.page
        if ready and not locked then
            if c.seated then out[2] = AR.TIP.out
            elseif AR.Pips(card) > 0 then out[2] = AR.TIP.into end
        end
        return out
    end
    if ready or (card and (S.state == "fight" or S.state == "over")) then
        out[#out + 1] = AR.TIP.page
        if ready and card and not locked then out[#out + 1] = AR.TIP.out end
    end
    if flips then out[#out + 1] = AR.TIP.flip end
    return out
end
-- A card's tooltip (a card on the table, or a tile of the deck).
function AR.CardTip(c)
    local f, card = c.f, c.card
    if not f then
        if card then
            AR.TipBeside(c)
            GameTooltip:SetText(AR.Shown(card) or "A card", 1, 1, 1)
            GameTooltip:AddLine("Your bestiary no longer knows this one, so it can't fight.", 0.6, 0.6, 0.65, true)
            GameTooltip:Show()
        end
        return
    end
    -- A CARD'S TOOLTIP IS WHAT A CLICK DOES (0.1.1024). The player, with a
    -- picture of a party card's (its tier, how it was got, its suit's rule,
    -- level, vigor, attack, health, points to place, abilities, its row, and
    -- three sentences of clicks): "we need to make the "tooltip" far less
    -- busy. most of that needs to be on the card back, and some of it isn't
    -- necessary at all. the "guile beats sorcery loses to might" is a game
    -- rule, it doesn't need to be on every card. if anything, a tooltip
    -- should read something like "click to open card page, right-click to
    -- {toggle to/from board}, shift-click to flip" or similar, and that's
    -- it." So: the name, and a short line for each thing a click does NOW
    -- (AR.CardActs); with nothing to do, no tooltip. The rest is on the
    -- card's face already or went to its back (AR.BackOf).
    -- 0.1.1082: what the card does stands over those lines (AR.CardLines:
    -- they left its face), and the tooltip is beside the card itself.
    local okA, acts = pcall(AR.CardActs, c)
    local okL, lines = pcall(AR.CardLines, f)
    if not okA then acts = {} end
    if not okL then lines = {} end
    if #acts == 0 and #lines == 0 then
        GameTooltip:Hide()
        return
    end
    AR.TipBeside(c)
    GameTooltip:SetText(AR.Shown(f) or f.name, 1, 1, 1)
    -- (a card with a label: the creature it is, first)
    if f.label then GameTooltip:AddLine(f.name, 0.6, 0.6, 0.65) end
    for _, l in ipairs(lines) do GameTooltip:AddLine(l, 0.86, 0.89, 0.94) end
    if #lines > 0 and #acts > 0 then GameTooltip:AddLine(" ") end
    for _, l in ipairs(acts) do GameTooltip:AddLine(l, 0.6, 0.6, 0.65) end
    GameTooltip:Show()
end

-- The explorer's line in the window's foot, pointed at: every zone
-- explored, with its card or what the card waits for.
function AR.FeatTip(owner)
    local a = AR.Bank()
    if not a then return end
    ns.TipAnchor(owner)
    GameTooltip:SetText("Explorer cards", 1, 1, 1)
    GameTooltip:AddLine("Explore every part of a zone and its signature card is yours: a card that is never found, only earned.", 0.86, 0.89, 0.94, true)
    GameTooltip:AddLine(" ")
    local list = AR.FeatList(a)
    for _, z in ipairs(list) do
        if z.name then
            local tc = AR.TierColor(z.q)
            GameTooltip:AddDoubleLine(z.zone, z.name, 0.86, 0.89, 0.94, tc[1], tc[2], tc[3])
        else
            GameTooltip:AddDoubleLine(z.zone, "owed", 0.86, 0.89, 0.94, GOLD[1], GOLD[2], GOLD[3])
            GameTooltip:AddLine(z.owed, 0.6, 0.6, 0.65, true)
        end
    end
    if plain(AR.zones) and AR.zones > 0 then
        GameTooltip:AddLine(" ")
        GameTooltip:AddLine(#list .. " of " .. AR.zones .. " zones explored.", 0.6, 0.6, 0.65)
    end
    -- (a faction's heroes, 0.1.1014: each standing reached, its hero or
    -- who is waited for)
    local heroes = AR.HeroList(a)
    if #heroes > 0 then
        GameTooltip:AddLine(" ")
        GameTooltip:AddLine("Heroes", 1, 1, 1)
        for _, h in ipairs(heroes) do
            if h.name then
                local tc = AR.TierColor(h.q)
                GameTooltip:AddDoubleLine(h.fac .. " · " .. h.word, h.name, 0.86, 0.89, 0.94, tc[1], tc[2], tc[3])
            else
                GameTooltip:AddDoubleLine(h.fac .. " · " .. h.word, "owed", 0.86, 0.89, 0.94, GOLD[1], GOLD[2], GOLD[3])
                GameTooltip:AddLine("Meet " .. tostring(h.hero) .. ".", 0.6, 0.6, 0.65, true)
            end
        end
    end
    GameTooltip:Show()
end

local function place(c)
    c:ClearAllPoints()
    -- (a scaled frame's place is counted in its own units)
    local x, y, k = cardAt(c.i)
    c:SetPoint("TOPLEFT", win, "TOPLEFT", x / k + c.dx, -(y / k) + c.dy + c.lift + (c.rise or 0) + (c.lvUp or 0))
end
local function setHealth(c, hp)
    local share = c.f and c.f.hp > 0 and max(0, min(1, hp / c.f.hp)) or 0
    c.hpFill:SetWidth(max(0.5, c.hpW * share))
    local col = share > 0.5 and GREEN or (share > 0.25 and GOLD or RED)
    c.hpFill:SetVertexColor(col[1], col[2], col[3], 1)
    c.hpFill:SetShown(share > 0)
    if c.hpNum then c.hpNum:SetText(plain(hp) and tostring(max(0, floor(hp + 0.5))) or "") end
end
-- WHAT FLOATS OFF A CARD (0.1.1031). The player, on 0.1.1030: "the
-- scrolling combat text and "miss" and etc is difficult to see. let's make
-- that more obvious please". It was 15 pt in the CARD's own units (so 10 on
-- a card of the party and 9 on one of a pack), without an outline, gone in
-- 0.8 s, and a miss was grey. Now (Claude's numbers): outlined and
-- shadowed, on a frame that undoes the card's scale so that it is the same
-- size on every card, a number 26 pt and a word 20, there 1.6 s, a miss
-- white and in capitals. `big`: a number.
--
-- EACH IS A PILL (0.1.1036). The player, of the 26 and 20 pt outlined
-- words of 0.1.1031: "the FCT needs to be pills like in game i think. it's
-- still odd, and the fonts are large and still not super easy to read.
-- let's try pills instead please". "Like in game" is the addon's own
-- combat numbers (Nameplates.lua, "A critical sits on a pill: dark, with a
-- hairline ring in the number's own colour"), so that is what each is: a
-- dark round-ended plate, a hairline ring in the words' colour, the words
-- on it plain (no outline, no shadow: the plate is what they are read
-- against). As there, the plate is a frame of its own UNDER the words',
-- hung on the words' two ends, so it is as wide as they are with nothing
-- measured. The sizes (a number 14, a word 11, the plate 20 high) and
-- that every one has the plate, not the criticals alone: Claude's.
-- ONE FORMAT (0.1.1039). The player: "i'm seeing these: Stun, STUNNED,
-- -stunned. we need to pick a format and stick with it." There were three
-- for one thing: "Stun" rose off a card as the stun landed, "STUNNED" stood
-- on its picture while it waited, "stunned" rose as it lost its turn; and a
-- miss was "MISS", a soak "absorbed". THE RULE NOW, for every word a fight
-- puts on a card (what rises, what stands on the picture, what stands
-- under it): a capital first, the rest small ("Stunned", "Miss",
-- "Absorbed", "Beaten", "Fell · Level up"). And a stun is ONE word,
-- "Stunned": it stands on the picture from the moment it lands (nothing
-- rises beside it), and rises once as the turn is lost. Claude's.
-- ONE COLUMN, NEVER ONE OVER ANOTHER (0.1.1045). Each new one took a side
-- in turn, 30 to the right, 30 to the left, at the same height: the third
-- of three stood on the first, and two side by side overlapped wherever
-- one was wider than 60. The player, with a picture of a triple hit: "the
-- FCT stacks and looks bad ... the same thing is happening for [a card]
-- when he casts Oath ... part of it is Regen and something else stacked
-- behind the word Oath". Now all rise in ONE column over the picture's
-- middle, and a new one PUSHES those already up so that each stands
-- `gap` over the one under it (AR.FloatStack; they are raised there at
-- `catch` a second, not at a jump). With all five up the oldest gives
-- way. The numbers: Claude's.
-- PLAIN TEXT AGAIN, AND A HIT SAYS HOW IT STOOD (0.1.1050). The player:
-- "replace the pills with normal FCT again and let me tweak it from there",
-- and "the triangle weakness/strength thing needs to be more obvious by
-- effect, instead of having the same color and size font with an
-- exclamation point. maybe red for dmg vs weakness and gray for dmg vs
-- strength". So: no plate behind the words, an outline on them (`flags`),
-- still one column; a hit that had the better of its target's suit is RED
-- and larger (`hardCol`, `hard`), one that had the worse of it GRAY and
-- smaller (`softCol`, `soft`), with no mark after the number (AR.HitLook;
-- the strip's result takes the same colour). The sizes are Claude's, the
-- player's to change: `num` a number, `word` a word.
AR.FLOAT = { hp = 12, num = 18, word = 14, hard = 24, soft = 13, high = 20, flags = "OUTLINE", dur = 1.6, fade = 0.4, rise = 34, base = 6, gap = 20, catch = 160, miss = { 0.95, 0.95, 1 }, hit = { 1, 1, 1 }, spell = { 0.62, 0.78, 0.96 }, hardCol = { 0.96, 0.24, 0.2 }, softCol = { 0.6, 0.6, 0.64 } }
-- A LINGERING HURT'S NUMBER (0.1.1063). The player: "when burning, the mobs
-- take -1 dmg for example, but it's green font. this reads as heals". It
-- was green since poison was the only one. Now AR.FLOAT.tick, an orange
-- (Claude's pick: not a hit's white, not a spell's blue, not the red of a
-- hit on a weakness, not the gold of a status's name).
AR.FLOAT.tick = { 0.98, 0.58, 0.24 }
-- (a hit's colour and size: by how the striker's suit stood against the
-- target's, `e.s`)
function AR.HitLook(e)
    local FL = AR.FLOAT
    local s = (type(e) == "table" and plain(e.s)) and e.s or 0
    -- (with kinds: by what the suits and the kind came to together, `e.up`)
    if type(e) == "table" and plain(e.up) then s = e.up end
    if s > 0 then return FL.hardCol, FL.hard end
    if s < 0 then return FL.softCol, FL.soft end
    return (type(e) == "table" and e.k == "spell") and FL.spell or FL.hit, FL.num
end
-- A HIT'S WORDS (AR.KIND_VS). Offered red and larger for a harder hit, as
-- the suits do; the player: ""red and bigger" i think could be done like
-- this too: "9^" or "4v" or just "6" for a straight hit, a as an example.
-- if it's specific to school, then we could add the school icon beside the
-- damage as well." So after the number an arrow up or down for what the
-- suits and the kind came to together, and the school's emblem where the
-- kind had a part. The colour and the size stay (AR.HitLook), now by the
-- same sum: Claude's.
function AR.HitWords(e, size)
    if type(e) ~= "table" then return "" end
    if e.soak and e.dmg == 0 then return "Absorbed" end
    local words = "-" .. tostring(e.dmg)
    local V, FL = AR.KIND_VS, AR.FLOAT
    if not V then return words end
    size = plain(size) and size or V.mark
    local up = plain(e.up) and e.up or 0
    if up > 0 then words = words .. AR.Ico("micro_up", FL.hardCol, size)
    elseif up < 0 then words = words .. AR.Ico("micro_down", FL.softCol, size) end
    local sc = e.kv and AR.SCHOOL[e.sc or ""] or nil
    if sc then words = words .. AR.Ico(sc.emblem, sc.color, size) end
    return words
end
-- (where one stands: by its age and by what it has been pushed; `shown`:
-- as drawn now, its push still catching up)
function AR.FloatY(fs, shown)
    local FL = AR.FLOAT
    return FL.base + (fs.t or 0) * FL.rise + ((shown and fs.pushed) or (not shown and fs.lift) or 0)
end
function AR.FloatStack(c, new)
    local FL, up = AR.FLOAT, {}
    for _, f in ipairs(c.floats) do
        if f ~= new and f:IsShown() then up[#up + 1] = f end
    end
    table.sort(up, function(a, b) return AR.FloatY(a) < AR.FloatY(b) end)
    local prev = AR.FloatY(new)
    for _, f in ipairs(up) do
        local y = AR.FloatY(f)
        if y < prev + FL.gap then
            f.lift = (f.lift or 0) + prev + FL.gap - y
            y = prev + FL.gap
        end
        prev = y
    end
    return #up
end
function AR.FloatMake(parent, level)
    local FL = AR.FLOAT
    local p = CreateFrame("Frame", nil, parent)
    p:SetSize(10, FL.high)
    p:SetPoint("CENTER")
    p:SetFrameLevel(level + 1)
    p.fs = text(p, FL.word, true)
    ns:SetFont(p.fs, FL.word, FL.flags, true)
    p.fs.size = FL.word
    p.fs:SetPoint("CENTER", p, "CENTER", 0, 0)
    p:Hide()
    return p
end
local function float(c, words, col, big)
    local p
    for _, f in ipairs(c.floats) do if not f:IsShown() then p = f break end end
    if not p then
        -- (all up: the oldest gives way)
        p = c.floats[1]
        for _, f in ipairs(c.floats) do if (f.t or 0) > (p.t or 0) then p = f end end
    end
    if c.floatBox then c.floatBox:SetScale(1 / ((plain(c.k) and c.k > 0) and c.k or 1)) end
    -- (`big`: a number's size; or a size of its own, as a hit's)
    local size = plain(big) and big or (big and AR.FLOAT.num or AR.FLOAT.word)
    if p.fs.size ~= size then
        p.fs.size = size
        ns:SetFont(p.fs, size, AR.FLOAT.flags, true)
    end
    p.fs:SetText(words)
    p.fs:SetTextColor(col[1], col[2], col[3])
    p.t, p.x, p.lift, p.pushed = 0, 0, 0, 0
    AR.FloatStack(c, p)
    p:SetAlpha(1)
    p:Show()
end

-- WHAT A PICTURE WAS ASKED TO DO (0.1.1039). The player: "[a card of mine] is equipped
-- now with a Shadow Wand, but isn't "using it". she just stands there and
-- never actually slings the wand as if she's attacking. is this expected?"
-- NOT EXPECTED, and not to be told from the code: every attack asks the one
-- movement AR.ANIM_ATTACK of whichever picture shows (the one that holds a
-- weapon is another kind of frame, AR.ArmPicture), and whether that frame
-- has it, the source can't say (the numbers of the movements are not in
-- it). So it is MEASURED: the first time each kind of picture is asked,
-- `MinimalUIDB.arenaanim` gets a line under "plain|armed <creature's
-- number or pc> <weapon's kind>": the frame's kind, the movement asked,
-- whether the call went through, and which movements of 0..AR.ANIM_SPAN
-- the picture says it has (HasAnimation). `/men arena anim <n>` asks
-- movement n of every picture at the table, to be looked at.
--
-- READ 2026-12-16, after a fight with the wand's holder: "armed <n> wand" =
-- "DressUpModel, asked 16: went through, has 0 1 3 4 5 ... 16 17 18 ... 46
-- 48 49 ... 53 54 ...". So the picture HAS movement 16 and the asking went
-- through, and still the player saw none. Why is not known. TRIED NOW
-- (0.1.1045), a first go: a picture that holds a weapon is asked a
-- movement of its weapon's kind (AR.ANIM_KIND, the first of them it says
-- it has; 16 where it has none), since 16 is the bare-handed one and may
-- not be played by a picture with a weapon out. The numbers are from
-- memory of the game's list, not from its source: `/men arena anim <n>`
-- shows any. AND MEASURED FURTHER, so that a second failure says why:
-- `MinimalUIDB.arenaanimrun[key]` counts, for each kind of picture, how
-- often a movement was `asked`, how often one came to its end (`done`:
-- OnAnimFinished), how often the picture arrived anew (`arrived`) and was
-- handed its weapon (`held`). Movements asked and none done, with many
-- arrivals: the picture is being shown anew under the movement (handing it
-- the weapon may make it arrive again, which hands it the weapon again);
-- for that, a weapon is handed at most AR.ARMS.holds times a filling.
AR.ANIM_SPAN = 160
-- THE MOVEMENTS' NAMES, AND READY STANCES (0.1.1054). The player found the
-- list the game's files do not hold: wowdev.wiki/M2/AnimationList, and it
-- says of the five numbers they had picked out by eye what they saw (46
-- AttackBow, 48 ReadyRifle, 49 AttackRifle, 107 AttackThrown "Shoot
-- (Wand)", 108 ReadyThrown "Ready (Wand)"), so it is taken as right for
-- this game. From it: 0 Stand, 1 Death, 16 AttackUnarmed, 17 Attack1H, 18
-- Attack2H, 19 Attack2HL (a staff, a polearm), 25 ReadyUnarmed, 26 Ready1H,
-- 27 Ready2H, 28 Ready2HL, 29 ReadyBow, 46 AttackBow, 48 ReadyRifle, 49
-- AttackRifle, 53 SpellCastDirected, 54 SpellCastOmni, 85 Attack1HPierce,
-- 107 AttackThrown, 108 ReadyThrown. So a dagger stabs (85), a staff and a
-- polearm swing as the long ones do (19) and a thrown weapon is thrown
-- (107), each with what it had before as the next try: Claude's, from the
-- names, unseen. Asked whether a wand's and a gun's holder should stand in
-- their ready stance through a fight, the player: "yes, ready stance. i'll
-- get unarmed ready stance as well" (the list has it: 25). So WHILE A FIGHT
-- IS ON every picture at the table RESTS in its ready stance and goes back
-- to it after each movement (AR.ANIM_READY by what it holds, `none` with
-- nothing in hand, enemies too; the first of the kind's that the picture
-- says it has, else it stands as before), and stands again when the fight
-- is over. `m.rest` is the stance a picture is in (nothing: standing).
AR.ANIM_KIND = { sword = { 17 }, axe = { 17 }, mace = { 17 }, dagger = { 85, 17 }, thrown = { 107, 17 }, polearm = { 19, 18 }, staff = { 19, 18 }, wand = { 107, 53, 54 }, bow = { 46 }, gun = { 49 }, crossbow = { 49, 46 } }
AR.ANIM_READY = { none = { 25 }, sword = { 26 }, axe = { 26 }, mace = { 26 }, dagger = { 26 }, thrown = { 108 }, polearm = { 28, 27 }, staff = { 28, 27 }, wand = { 108 }, bow = { 29 }, gun = { 48 }, crossbow = { 48, 29 } }
-- The movement card `c`'s picture rests in: 0 is standing.
function AR.StanceFor(c)
    local m, f = c and c.model, c and c.f
    if type(m) ~= "table" or type(f) ~= "table" or AR.State.state ~= "fight" or type(m.HasAnimation) ~= "function" then return 0 end
    -- (A CARD THAT IS NOT AT THE TABLE STANDS, 0.1.1117: the report's card
    -- of one that rose is filled while the fight is still the state, and
    -- took its ready stance. The player, with a picture of it: "there's
    -- something odd going on with the portrait, so that one of her body
    -- (right side) is missing or something". She held a wand: a wand's
    -- ready stance turns the body side on, one arm behind it. READ, not
    -- seen: if the picture is still wrong, measure before another try.)
    if c.free then return 0 end
    local kind = (c.armModel and m == c.armModel and type(f.arm) == "table") and f.arm.k or "none"
    for _, id in ipairs(AR.ANIM_READY[kind] or AR.ANIM_READY.none) do
        local ok, yes = pcall(m.HasAnimation, m, id)
        if ok and yes == true then return id end
    end
    return 0
end
-- Card `c`'s picture put to rest as it should now (`anew`: asked of the
-- picture even where it is the stance it was in). One that is down or in
-- the middle of a movement is left to it, and rests so when that ends.
function AR.Stance(c, anew)
    local m = c and c.model
    if type(m) ~= "table" then return nil end
    local id = AR.StanceFor(c)
    local was = m.rest or 0
    m.rest = id ~= 0 and id or nil
    if m.down or m.acting then return id end
    if anew or id ~= was then pcall(m.SetAnimation, m, id) end
    return id
end
function AR.StanceAll()
    for _, c in ipairs(AR.Cards or {}) do
        if c.f and c.model then pcall(AR.Stance, c) end
    end
end
function AR.AnimKey(c)
    local m, f = c.model, c.f or {}
    return ((c.armModel and m == c.armModel) and "armed " or "plain ") .. tostring(f.pc and "pc" or f.id or "?") .. " " .. tostring(type(f.arm) == "table" and f.arm.k or "-")
end
-- The movement card `c`'s picture is asked for an attack.
function AR.AnimFor(c)
    local m, f = c and c.model, c and c.f
    if type(m) ~= "table" or type(f) ~= "table" then return AR.ANIM_ATTACK end
    local kind = (c.armModel and m == c.armModel and type(f.arm) == "table") and f.arm.k or nil
    if kind and type(m.HasAnimation) == "function" then
        -- (the one kept for this kind with `/men arena anim <kind> <n>`)
        local kept = AR.db and type(AR.db.animPick) == "table" and AR.db.animPick[kind] or nil
        if plain(kept) then
            local ok, yes = pcall(m.HasAnimation, m, kept)
            if ok and yes == true then return kept end
        end
        for _, id in ipairs(AR.ANIM_KIND[kind] or {}) do
            local ok, yes = pcall(m.HasAnimation, m, id)
            if ok and yes == true then return id end
        end
    end
    return AR.ANIM_ATTACK
end
-- A WAND THAT IS CAST LIKE A SPELL (0.1.1050). The player, once the wand's
-- holder moved at all: "the wand-wielding card is now acting, but behaving
-- as if she's casting a spell, not using a wand". It is: movement 53 is a
-- spell's cast, picked for a wand from memory of the game's list, and
-- which number is a wand's own shot is NOT KNOWN (the list is not in the
-- game's source; the record says which numbers her picture has, not what
-- they look like). So it is the player's eye that picks: `/men arena anim
-- <n>` shows movement n on the table's pictures, and `/men arena anim
-- <kind> <n>` shows it AND keeps it as that kind of weapon's attack
-- (`AR.db.animPick`; 0 lets it go). The number to keep then goes into
-- AR.ANIM_KIND.
function AR.AnimKeep(kind, n)
    if not AR.db then return "Curios is switched off." end
    if not AR.ANIM_KIND[kind or ""] then
        local kinds = {}
        for k in pairs(AR.ANIM_KIND) do kinds[#kinds + 1] = k end
        table.sort(kinds)
        return "A weapon's kind is one of: " .. table.concat(kinds, ", ") .. "."
    end
    if type(AR.db.animPick) ~= "table" then AR.db.animPick = {} end
    if not plain(n) or n <= 0 then
        AR.db.animPick[kind] = nil
        return "A " .. kind .. "'s attack is the usual movement again."
    end
    AR.db.animPick[kind] = n
    pcall(AR.AnimTry, n)
    return "A " .. kind .. "'s attack is movement " .. n .. " from now on (0 lets it go)."
end
function AR.AnimCount(m, what, key)
    if not MinimalUIDB or type(m) ~= "table" then return end
    if key then m.animKey = key end
    if not m.animKey then return end
    local t = MinimalUIDB.arenaanimrun
    if type(t) ~= "table" then
        t = {}
        MinimalUIDB.arenaanimrun = t
    end
    local row = t[m.animKey]
    if type(row) ~= "table" then
        row = {}
        t[m.animKey] = row
    end
    row[what] = (row[what] or 0) + 1
end
function AR.AnimNote(c, id, ok, err)
    if not MinimalUIDB or type(c) ~= "table" or not c.model then return end
    local m, f = c.model, c.f or {}
    local key = AR.AnimKey(c)
    AR.AnimCount(m, "asked", key)
    AR.animSeen = AR.animSeen or {}
    if AR.animSeen[key .. id] then return end
    AR.animSeen[key .. id] = true
    local has = {}
    if type(m.HasAnimation) == "function" then
        for n = 0, AR.ANIM_SPAN do
            local okH, yes = pcall(m.HasAnimation, m, n)
            if okH and yes == true then has[#has + 1] = n end
        end
    end
    local t = MinimalUIDB.arenaanim
    if type(t) ~= "table" then
        t = {}
        MinimalUIDB.arenaanim = t
    end
    local kind = type(m.GetObjectType) == "function" and select(2, pcall(m.GetObjectType, m)) or "?"
    t[key] = (t[key] and (t[key] .. " | ") or "") .. tostring(kind) .. ", asked " .. tostring(id) .. ": " .. (ok and "went through" or ("failed, " .. tostring(err)))
        .. ", has " .. (type(m.HasAnimation) == "function" and table.concat(has, " ") or "no HasAnimation")
end
-- FOUND (0.1.1047), read 2026-12-16 after a fight on 0.1.1046: "armed <n>
-- wand" = asked 7, done 23560, and its movements "asked 16: went through |
-- asked 53: went through"; the plain pictures: asked 12, done 197 and the
-- like. So on the picture that holds a weapon the game says "a movement
-- has ended" EVERY FRAME, and what was done at that word, for every
-- picture and whatever it was doing, was to set it standing again: the
-- cast was asked, and a frame later it was standing. (It did not arrive
-- anew and was not handed its weapon again: neither is counted once.)
-- Whether the game says it every frame of itself or only because it was
-- set standing every frame is NOT known, so both are met:
--  * a picture is set standing at that word only when it was ASKED a
--    movement (`m.acting`), and not in the first `guard` of a second of
--    it; standing, it is left alone;
--  * a picture told so `storm` times running, less than `near` apart,
--    while it stands, is one that is told every frame (`m.storm`): its
--    movements are not ended by that word but after `len` seconds;
--  * and a movement whose end is never told ends after `most`.
-- Counted beside the rest (`arenaanimrun`): `ended` (by the game's word),
-- `timed` (after `len`), `late` (after `most`), `storm` (found to be told
-- every frame). The numbers: Claude's.
AR.ANIM = { guard = 0.3, len = 1.1, most = 2.5, near = 0.1, storm = 20 }
-- (`len`: how long this movement is, for a picture whose movements are
-- ended by the clock)
function AR.AnimAsk(c, id, len)
    local m = c.model
    m.acting, m.actT, m.actLen = id, 0, len
    return pcall(m.SetAnimation, m, id)
end
function AR.AnimIdle(m, why)
    m.acting, m.actT, m.actLen = nil, nil, nil
    pcall(m.SetAnimation, m, m.rest or 0)
    pcall(AR.AnimCount, m, why)
end
-- The game's word that a picture's movement has ended.
function AR.AnimEnded(m)
    pcall(AR.AnimCount, m, "done")
    if m.down then return end
    if not m.acting then
        local now = AR.State.now or 0
        m.finRun = (m.finAt and now - m.finAt < AR.ANIM.near) and (m.finRun or 0) + 1 or 0
        m.finAt = now
        if m.finRun >= AR.ANIM.storm and not m.storm then
            m.storm = true
            pcall(AR.AnimCount, m, "storm")
        end
        return
    end
    if m.storm or (m.actT or 0) < AR.ANIM.guard then return end
    AR.AnimIdle(m, "ended")
end
-- Every frame, for a picture that was asked a movement.
function AR.AnimRun(m, dt)
    if m.down then
        m.acting, m.actT = nil, nil
        return
    end
    m.actT = (m.actT or 0) + dt
    if m.actT >= (m.storm and (m.actLen or AR.ANIM.len) or max(AR.ANIM.most, m.actLen or 0)) then AR.AnimIdle(m, m.storm and "timed" or "late") end
end
-- A SPELL IS CAST, AND A WIN IS CHEERED (0.1.1057). The player: "can we
-- also make sure that if someone is casting a spell, that they're doing
-- their "cast spell" animation, it looks like some may be off a bit". READ:
-- every hit, a spell's too, asked the picture for its weapon's attack or
-- the unarmed one, and an ability that hits nobody (a heal, a ward, a
-- curse) asked for nothing. From the movement list (wowdev.wiki/M2/
-- AnimationList): 53 SpellCastDirected, 54 SpellCastOmni. NOW:
--  * a spell's hit (the fight's `spell` event: Bolt, the hurtful spells, a
--    Sorcery creature's own) is cast AT someone: 53, else 54;
--  * an ability of a school of magic (AR.CAST_SCHOOL) that hits nobody is
--    cast at an enemy the same way, and for one's own side the other way
--    round (54, else 53); so is Mend;
--  * a hit that is no spell is the weapon's or the bare hand's, as before
--    (a wand's own shot too), and an ability of Fang, Venom or Iron that
--    hits nobody moves nothing, as before.
-- A picture with neither movement does what it did before. Which schools
-- count as magic, and which cast is for whom: Claude's, from the names.
-- "maybe we can do emote: cheer action at battle end and victory": a fight
-- WON, each card of yours still standing cheers (68 EmoteCheer; a picture
-- without it roars if it can, 74 or 55, else stands: Claude's), a moment
-- after the last blow so that blow is seen out. UNSEEN, all of it.
AR.ANIM_CAST = { at = { 53, 54 }, own = { 54, 53 } }
AR.CAST_SCHOOL = { ember = true, frost = true, storm = true, grave = true, grace = true, wild = true, hex = true }
AR.ANIM_CHEER = { 68, 74, 55 }
AR.CHEER = { after = 0.5, len = 2.2 }
-- How the fight's event `e` is cast: "at" (an enemy), "own" (one's own
-- side), or nothing (no spell).
function AR.CastHow(e)
    if type(e) ~= "table" then return nil end
    if e.k == "spell" then return "at" end
    if e.k == "mend" then return "own" end
    if e.k ~= "use" then return nil end
    local ab = AR.ABIL[e.d or ""]
    if not ab or not AR.CAST_SCHOOL[ab.school or ""] then return nil end
    local to = ab.to or "foe"
    return (to == "foe" or to == "foes") and "at" or "own"
end
-- The first of `ids` card `c`'s picture says it has; nothing with none.
function AR.MoveOf(c, ids)
    local m = c and c.model
    if type(m) ~= "table" or type(m.HasAnimation) ~= "function" then return nil end
    for _, id in ipairs(ids or {}) do
        local ok, yes = pcall(m.HasAnimation, m, id)
        if ok and yes == true then return id end
    end
    return nil
end
function AR.CastMove(c, e)
    local how = AR.CastHow(e)
    return how and AR.MoveOf(c, AR.ANIM_CAST[how]) or nil
end
-- Card `c`'s picture asked for movement `id` (nothing: left as it is).
function AR.MoveShow(c, id, len)
    if not id or type(c) ~= "table" or not c.model or c.model.down then return false end
    local ok, err = AR.AnimAsk(c, id, len)
    pcall(AR.AnimNote, c, id, ok, err)
    return true
end
-- The fight `res` is won and still the one on the table: who stands of
-- your cards cheers. Returns how many did.
function AR.Cheer(res)
    if type(res) ~= "table" or res.out ~= "win" or S.state ~= "over" or S.result ~= res then return 0 end
    local n = 0
    for i = 1, #(S.party or {}) do
        local c = cards[i]
        if c and c.f and not res.fell[i] and not res.left[i] and AR.MoveShow(c, AR.MoveOf(c, AR.ANIM_CHEER), AR.CHEER.len) then n = n + 1 end
    end
    return n
end
function AR.AnimTry(id)
    local n = 0
    for _, c in ipairs(cards) do
        if c.f and c.model and c:IsShown() then
            local ok, err = AR.AnimAsk(c, id)
            pcall(AR.AnimNote, c, id, ok, err)
            n = n + 1
        end
    end
    return n
end
-- A fighter onto a card of the table. The picture is asked for only when
-- the card shows someone else than before.
local function fillCard(c, f)
    local enemy = f.boss or f.foe
    local who = (f.boss and "b" or (f.foe and "f" or "c")) .. tostring(f.u or f.id)
    c.f, c.card = f, f.card
    c:Show()
    c:SetAlpha(1)
    c.dx, c.dy, c.downAt = 0, 0, nil
    if c.who ~= who then AR.FlipOff(c) end
    local col = AR.ColorOf(f)
    -- (a card of the deck is rimmed in its TIER's colour, its kind's colour
    -- staying in the banner and behind the figure; the two highest tiers
    -- shimmer, the highest faster. The boss keeps its kind's colour.)
    local q = not enemy and f.q or nil
    local rim = q and AR.TierColor(q) or col
    c.col, c.rim, c.q = col, rim, q
    c.foil = (f.boss or (q or 0) >= 4) and true or false
    c.foilK = q == #AR.TIERS and 4.4 or 2.2
    c.edge(rim[1], rim[2], rim[3], 1)
    c.plateEdge(rim[1], rim[2], rim[3], 1)
    c.banner(col[1] * 0.42, col[2] * 0.42, col[3] * 0.42, 1)
    c.artFill(col[1] * 0.16 + 0.03, col[2] * 0.16 + 0.03, col[3] * 0.16 + 0.03, 1)
    c.spot:SetVertexColor(col[1], col[2], col[3], 0.28)
    c.name:SetText(AR.Shown(f))
    -- (AN ENEMY'S CARD SAYS THE LEVEL IT FIGHTS AT, 0.1.1107. The player,
    -- with a picture of four owls marked Lv 6: "i selected Teldrassil level
    -- 2, and this is the outcome". Measured: the four were as strong as a
    -- pack of level 2 is made (AR.FoeMatch; their health and attack came to
    -- 5472, level 2's match is 4813 to 6126, level 3's begins at 8732), and
    -- only the badge said the creature's level in the world. Since a pack is
    -- a match for the level chosen whatever its creatures are, that level
    -- is the one to say: `mlv`. With no match made, the creature's own.)
    c.badge:SetText(f.boss and "BOSS" or ("Lv " .. (f.foe and (f.mlv or f.lvl) or f.clv or 1)))
    if f.pc then
        local word = f.cls and (f.cls:sub(1, 1) .. f.cls:sub(2):lower()) or "Adventurer"
        c.kind:SetText("Player · " .. word)
    elseif f.folk then
        -- (0.1.1088; the player: "let's remove the "Friendly" tag and just
        -- leave Humanoid (or other creature types) in place there")
        c.kind:SetText(f.t or "Friend")
    else
        c.kind:SetText((f.t or "Creature") .. (f.f and (" · " .. f.f) or ""))
    end
    local rw = AR.RANK_WORD[f.rank or ""]
    -- (a boss is its creature as it is in the world, and says that level;
    -- a card of yours has one level, its own, in the badge: 0.1.966)
    c.level:SetText(f.boss and ("Lv " .. (f.mlv or f.lvl) .. (rw and ("  " .. hex(GOLD) .. rw .. "|r") or "")) or (rw and (hex(GOLD) .. rw .. "|r") or ""))
    local quote = AR.Quote(f.id)
    c.quote:SetText(quote and ("\"" .. quote .. "\"") or "")
    -- (the foot: a card's tier, in its colour. A boss has nothing there: its
    -- place on the ladder is on the line under its card, and a second number
    -- beside it, its number in the book, read as a mistake.)
    local wk = (not enemy and f.arm) and AR.ARM[f.arm.k or ""] or nil
    c.num:SetText((q and (hex(rim) .. AR.TIERS[q].word .. "|r") or "") .. (wk and ("  " .. AR.Ico(wk.icon, AR.TierColor(AR.ArmPower(f.arm.p)), 11)) or ""))
    c.stats:SetText(f.atk .. " / " .. f.hp)
    setHealth(c, f.hp)
    setPips(c.pips, not enemy and f.card and AR.Pips(f.card) or nil)
    setSuit(c.suit, f.suit)
    -- (the party's alone: an enemy fights by no rules and nothing of its
    -- takes turns to come back, so a mark on its card would never move)
    local discs, idle
    if not enemy then discs, idle = AR.Marks(f) end
    setMarks(c, discs, idle)
    -- (its stats, in the box's bottom row; a card of the deck says which
    -- have points spent on them)
    local okS, stats = pcall(AR.StatRowFill, c, f, not enemy and f.card or nil)
    -- (a fault in the laying out leaves the box as it was made)
    pcall(AR.FaceLay, c, discs and #discs or 0, quote ~= nil, okS and stats or false)
    for _, fs in ipairs(c.floats) do fs:Hide() end
    -- (what it holds, in its hand on the picture: AR.ArmPicture)
    local wid = (not enemy and not f.pc and f.arm and plain(f.arm.id)) and f.arm.id or false
    local okW, swapped = pcall(AR.ArmPicture, c, wid)
    if not okW and MinimalUIDB then MinimalUIDB.arenaarmfail = tostring(swapped) end
    if c.model then c.model.owner = c end
    if c.who ~= who or c.armed ~= wid or (okW and swapped) then
        c.who, c.armed = who, wid
        c.emblem:Hide()
        if c.model then
            c.model.wants, c.model.down, c.model.rest = f.id, false, nil
            if f.pc then
                c.model:Hide()
            else
                c.model:Show()
                pcall(c.model.ClearModel, c.model)
                askModel(c.model, f.id, 1)
                pcall(AR.ArmHoldSoon, c.model, wid)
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
        -- (standing again: the table is filled only out of a fight)
        c.model.down, c.model.acting = false, nil
        AR.Stance(c, true)
    end
    if AR.FlipSide(c) then pcall(AR.BackFill, c, true) end
    if not c.free then place(c) end
end

-- THE FIND, SHOWN: the frame the numbers above are drawn with. One card of
-- the window's own make on a frame of the screen that takes no mouse, its
-- lights on a frame under it; made at the first find under pcall, so a
-- fault costs the show and never the card (`MinimalUIDB.arenafan` says).
-- Finds that come while one is shown wait their turn (AR.fanQueue).
local fan
AR.fanQueue = {}
local function fanNote(what)
    if not MinimalUIDB then return end
    local t = MinimalUIDB.arenafan
    if type(t) ~= "table" then
        t = {}
        MinimalUIDB.arenafan = t
    end
    t[what] = (plain(t[what]) and t[what] or 0) + 1
end
local function fanScreen()
    local okW, w = pcall(UIParent.GetWidth, UIParent)
    local okH, h = pcall(UIParent.GetHeight, UIParent)
    return (okW and plain(w) and w > 0) and w or 1366, (okH and plain(h) and h > 0) and h or 768
end
local function buildFan()
    local f = CreateFrame("Frame", "MeniscusArenaFind", UIParent)
    f:SetSize(2, 2)
    f:SetPoint("CENTER", UIParent, "CENTER", 0, 0)
    f:SetFrameStrata("HIGH")
    if f.EnableMouse then f:EnableMouse(false) end
    f:Hide()
    local lights = CreateFrame("Frame", nil, f)
    lights:SetSize(2, 2)
    lights:SetFrameLevel(f:GetFrameLevel() + 1)
    f.lights = lights
    local function light(file, layer)
        local t = lights:CreateTexture(nil, layer or "ARTWORK")
        t:SetTexture(MEDIA .. file)
        t:SetBlendMode("ADD")
        t:SetVertexColor(1, 1, 1, 0)
        return t
    end
    local beats, rays, sparks = 0, 0, 0
    for _, p in ipairs(AR.POMP) do beats, rays, sparks = max(beats, p.beats), max(rays, p.rays), max(sparks, p.sparks) end
    f.burst = light("spot.tga", "BACKGROUND")
    f.burst:SetPoint("CENTER")
    f.rings, f.rays, f.sparks = {}, {}, {}
    for i = 1, beats do
        f.rings[i] = light("halo.tga")
        f.rings[i]:SetPoint("CENTER")
    end
    for i = 1, rays do f.rays[i] = light("ray.tga") end
    for i = 1, sparks do f.sparks[i] = light("spot.tga", "OVERLAY") end
    f.card = makeCard(0, f)
    -- (under the card and moving with it: its tier, and what kind of find)
    f.tier = text(f.card, 14, true)
    f.tier:SetPoint("TOP", f.card, "BOTTOM", 0, -8)
    f.say = text(f.card, 10, false, T.textDim)
    f.say:SetPoint("TOP", f.tier, "BOTTOM", 0, -3)
    AR.FanWords(f.tier, f.say)
    f:SetScript("OnUpdate", function(_, dt) AR.FanStep(dt) end)
    return f
end
-- The show's card put at `x`, `y` (from the screen's middle) and size `k`:
-- only when one of them differs from where it was last put. A show's card
-- has one place and one size, so this acts once a show, BEFORE its
-- creature is asked for (AR.FanNext): SEEN in the trials, a picture asked
-- for in a frame that is then left at its scale is right, hidden or shown,
-- anywhere on the screen; one whose frame is scaled afterwards is not.
-- True when it was put.
local function fanPut(f, x, y, k)
    if f.kAt == k and f.xAt == x and f.yAt == y then return false end
    f.kAt, f.xAt, f.yAt = k, x, y
    local c = f.card
    -- (a scaled frame's place is counted in its own units)
    c:SetScale(k)
    c:ClearAllPoints()
    c:SetPoint("CENTER", UIParent, "CENTER", x / k, y / k)
    return true
end
-- The show's lights at `x`, `y`, shown `a` strongly, for a card `H` high,
-- in the colour `col`: the flash, the rings, the rays, the sparks.
function AR.FanLights(f, plan, t, x, y, a, H, col)
    local L = f.lights
    L:ClearAllPoints()
    L:SetPoint("CENTER", UIParent, "CENTER", x, y)
    L:SetAlpha(a)
    local flash = AR.FanFlash(plan, t)
    f.burst:SetSize(H * 2.2, H * 2.2)
    f.burst:SetVertexColor(col[1], col[2], col[3], flash)
    for i, tx in ipairs(f.rings) do
        local wide, strong = AR.FanRing(plan, t, i)
        if wide then tx:SetSize(H * wide, H * wide) end
        tx:SetVertexColor(col[1], col[2], col[3], wide and strong or 0)
    end
    local open = AR.FanRays(plan, t)
    for i, tx in ipairs(f.rays) do
        if i <= plan.rays and open > 0 then
            local part = (i * 0.618) % 1
            local th = (i - 1) / plan.rays * 2 * math.pi + AR.FAN.spin * t
            local len = H * (0.55 + 0.25 * part)
            local mid = H * 0.30 + len / 2
            tx:SetSize(len, 10 + 8 * part)
            tx:SetRotation(th)
            tx:ClearAllPoints()
            tx:SetPoint("CENTER", L, "CENTER", math.cos(th) * mid, math.sin(th) * mid)
            tx:SetVertexColor(col[1], col[2], col[3], 0.45 * open * plan.glow * (0.75 + 0.25 * math.sin(t * 4 + i * 1.7)))
        else
            tx:SetVertexColor(col[1], col[2], col[3], 0)
        end
    end
    for i, tx in ipairs(f.sparks) do
        local dx, dy, strong = AR.FanSpark(plan, t, i)
        if dx then
            tx:SetSize(9, 9)
            tx:ClearAllPoints()
            tx:SetPoint("CENTER", L, "CENTER", dx * H, dy * H)
            -- (a spark is the tier's colour half way to white)
            tx:SetVertexColor(0.5 + col[1] * 0.5, 0.5 + col[2] * 0.5, 0.5 + col[3] * 0.5, strong)
        else
            tx:SetVertexColor(1, 1, 1, 0)
        end
    end
end
-- One frame of the show: the card as strongly shown as the time says, the
-- lights as strong as the time says. Over: the next find, or the frame
-- put away.
function AR.FanStep(dt)
    local f = fan
    if not f or not f.plan then return end
    local plan = f.plan
    f.t = f.t + ((plain(dt) and dt > 0) and dt or 0)
    local t = f.t
    local sw, sh = fanScreen()
    -- (an ability's show goes its own way: AR.FanAbilStep)
    if plan.abil then
        if not AR.FanAbilStep(f, plan, t, sw, sh) then return AR.FanNext() end
        return
    end
    local x, y, k, a, phase = AR.FanPose(plan, t, sw, sh)
    if not x then return AR.FanNext() end
    f.phase = phase
    local c = f.card
    -- (nothing here unless the screen's size changed under the show)
    fanPut(f, x, y, k)
    c:SetAlpha(a)
    if f.flipAt and t >= f.flipAt then
        f.flipAt = nil
        if phase == "sit" then pcall(AR.FlipTo, c, true) end
    end
    if c.flipT ~= nil then pcall(AR.FlipStep, c, dt) end
    AR.FanLights(f, plan, t, x, y, a, CH * k, f.col)
    -- (the two highest tiers' rim shimmers, as on the table)
    if c.foil and c.rim then
        local s = 0.5 + 0.5 * math.sin(t * (c.foilK or 2.2))
        c.edge(c.rim[1] + (1 - c.rim[1]) * s * 0.75, c.rim[2] + (0.9 - c.rim[2]) * s * 0.75, c.rim[3] + (0.6 - c.rim[3]) * s * 0.75, 1)
    end
end
-- The next find that waits is put on; with none, the frame is put away.
function AR.FanNext()
    if fan then fan.plan = nil end
    local e = table.remove(AR.fanQueue, 1)
    while e do
        local fighter = not e.item and AR.OfCard(e.card, AR.BookScale())
        local abil = ((e.item ~= nil and AR.ABIL[e.item.d or ""] ~= nil) or (e.arm ~= nil and AR.ARM[e.arm.k or ""] ~= nil)) and not AR.fanAbilDead
        if fighter or abil then
            if not fan then
                local ok, got = pcall(buildFan)
                if not ok or not got then
                    AR.fanDead, AR.fanQueue = true, {}
                    if MinimalUIDB then MinimalUIDB.arenafanfail = tostring(got) end
                    return false
                end
                fan = got
                AR.FanFrame = got
            end
            local f = fan
            if abil then
                if AR.FanAbilShow(f, e) then return true end
                -- (its part of the frame could not be made: no ability is
                -- shown again this session, the cards still are)
                AR.fanAbilDead = true
            end
        end
        if fighter then
            local f = fan
            if f.abil then AR.FanAbilOff(f) end
            f.card:Show()
            local q, tier = AR.TierOf(e.card)
            f.plan, f.t, f.col, f.entry = AR.FanPlan(q), 0, AR.TierColor(q), e
            if #AR.fanQueue > 0 then AR.FanCut(f.plan, 0) end
            -- (its place and size first, its creature after: see fanPut)
            local sw, sh = fanScreen()
            local x, y, k = AR.FanPose(f.plan, 0, sw, sh)
            if x then fanPut(f, x, y, k) end
            AR.FlipOff(f.card)
            fillCard(f.card, fighter)
            f.tier:SetText(q >= 4 and tier.word:upper() or tier.word)
            f.tier:SetTextColor(f.col[1], f.col[2], f.col[3])
            -- (how it was got, where that is on file: 0.1.1017)
            f.say:SetText(e.lucky and "A lucky find" or AR.HowGot(e.card) or "New card")
            f.flipAt = nil
            if #AR.fanQueue == 0 then
                local okB, has = pcall(AR.BackOf, fighter, e.card)
                if okB and has then f.flipAt = AR.FlipPlan(f.plan) end
            end
            f:Show()
            fanNote("shown: " .. tier.word)
            AR.FanStep(0)
            return true
        end
        fanNote((e.item or e.arm) and "not shown: an ability" or "not shown: the bestiary does not know it")
        e = table.remove(AR.fanQueue, 1)
    end
    if fan then fan:Hide() end
    return false
end
-- Every card's picture on the board and in the show framed anew (the way
-- was changed). Returns how many.
function AR.Reframe()
    local n = 0
    for _, c in ipairs(cards) do
        if c.model and AR.Framing(c.model) then n = n + 1 end
    end
    if fan and fan.card and fan.card.model and AR.Framing(fan.card.model) then n = n + 1 end
    return n
end
-- A card found: shown now, or after the ones that wait. `sample`: only
-- looked at (the command), so it is shown though the switch is off.
function AR.Fanfare(card, lucky, sample)
    if type(card) ~= "table" or AR.fanDead or not (sample or AR.FanOn()) then return false end
    if #AR.fanQueue >= AR.FAN.most then
        fanNote("not shown: too many at once")
        return false
    end
    AR.fanQueue[#AR.fanQueue + 1] = { card = card, lucky = lucky and true or false }
    if fan and fan.plan then
        AR.FanCut(fan.plan, fan.t)
        return true
    end
    return AR.FanNext()
end
-- An ability found: shown now, or after what waits. What is shown is a copy
-- (the one in the tray may be slotted or grown meanwhile). `sample`: only
-- looked at.
function AR.AbilFanfare(item, sample)
    if type(item) ~= "table" or not AR.ABIL[item.d or ""] or AR.fanDead or AR.fanAbilDead or not (sample or AR.FanOn()) then return false end
    if #AR.fanQueue >= AR.FAN.most then
        fanNote("not shown: too many at once")
        return false
    end
    AR.fanQueue[#AR.fanQueue + 1] = { item = { d = item.d, lv = item.lv, xp = item.xp } }
    if fan and fan.plan then
        AR.FanCut(fan.plan, fan.t)
        return true
    end
    return AR.FanNext()
end
-- A weapon found, shown as an ability found is.
function AR.ArmFanfare(w, sample)
    if type(w) ~= "table" or not AR.ARM[w.k or ""] or AR.fanDead or AR.fanAbilDead or not (sample or AR.FanOn()) then return false end
    if #AR.fanQueue >= AR.FAN.most then return false end
    AR.fanQueue[#AR.fanQueue + 1] = { arm = { id = w.id, k = w.k, p = w.p, n = w.n } }
    if AR.FanFrame and AR.FanFrame.plan then
        AR.FanCut(AR.FanFrame.plan, AR.FanFrame.t)
        return true
    end
    return AR.FanNext()
end
-- The fighter number `i` of the fight on the table: the party's cards are
-- the first AR.PARTY, the boss's the one after them.
local function cardOf(i)
    local j = i - #S.party
    if j >= 1 then return cards[AR.PARTY + 1 + ((S.boss and S.boss.list) and j or 0)] end
    return cards[i]
end

-- An ability's small card: its emblem on a disc, its name under it, its
-- level in the corner; edged in the emblem's colour. With nothing on it, an
-- empty place: a plus.
-- AN ABILITY CARD'S LEVEL IN ITS HEADER (0.1.1115; `AR.ABIL_HEAD = nil`:
-- under the header's right end, as before). The player, with a picture of
-- a Bolt +1: "put the +1 in the header please; squish the font if needed".
-- Built at the header's right end, the name in the room left of it; the
-- player, with a picture of that: "so instead of having this read as:
-- Bolt         +1 let's have it read: Bolt+1 or Bolt +1 or Bolt 2".
-- SO ONE PIECE (0.1.1116), "Bolt +1": the level right after the name, in
-- gold, the two together in the header's middle ("Bolt +1" of the three:
-- CLAUDE'S, it is how a grown ability is named everywhere else,
-- AR.AbilWord). Both are a size smaller for each time they do not fit,
-- down to `least`; a name too long even then is cut. A weapon's number
-- stands there the same way, "Bow 5": it is the same card.
AR.ABIL_HEAD = { size = 8, least = 6, gap = 3 }
function AR.AbilHead(b, w)
    local H = AR.ABIL_HEAD
    if not H or type(b) ~= "table" or not b.lvl or not b.name or not b.head then return end
    local has = (b.lvl:GetText() or "") ~= ""
    -- (how wide the words are by themselves, not as cut to the room they
    -- have: GetStringWidth is the width as drawn)
    local wide = b.name.GetUnboundedStringWidth or b.name.GetStringWidth
    local function both() return (wide(b.name) or 0) + (has and (H.gap + (b.lvl:GetStringWidth() or 0)) or 0) end
    local room, size = w - 4, H.size
    ns:SetFont(b.name, size, "", true)
    ns:SetFont(b.lvl, size, "", true)
    while size > H.least and both() > room do
        size = size - 1
        ns:SetFont(b.name, size, "", true)
        ns:SetFont(b.lvl, size, "", true)
    end
    b.nameSize = size
    b.name:ClearAllPoints()
    if not has then
        b.name:SetWidth(0)
        b.name:SetPoint("LEFT", b.head, "LEFT", 2, 0)
        b.name:SetPoint("RIGHT", b.head, "RIGHT", -2, 0)
        return
    end
    local all = both()
    b.name:SetWidth(all > room and max(1, room - H.gap - (b.lvl:GetStringWidth() or 0)) or 0)
    b.name:SetPoint("LEFT", b.head, "LEFT", 2 + max(0, (room - all) / 2), 0)
    b.lvl:ClearAllPoints()
    b.lvl:SetPoint("LEFT", b.name, "RIGHT", H.gap, 0)
end
-- AN ABILITY CARD'S FOOT STANDS CLEAR OF ITS LINE (0.1.1144; `AR.ABIL_FOOT`:
-- how far over the card's lower edge the foot's icons stand; 5 until now,
-- one over the line of its level). The player, with a picture of two
-- cards of the loadout: "can we shift the icons up slightly on these
-- ability cards?" Read as the row at the foot (cooldown, what it does,
-- whom it goes to, its stat), which sat on the line; the emblem in the
-- middle is where it was. By two: Claude's.
AR.ABIL_FOOT = 7
local function makeAbilCard(parent)
    local b = CreateFrame("Button", nil, parent)
    b:SetSize(AC_W, AC_H)
    b.edge = ns.RoundedRect(b, -8, 0, 6, 0.2, 0.2, 0.22, 1)
    b.fill = ns.RoundedRect(b, -7, 1, 5, 0.06, 0.06, 0.07, 1)
    -- (the header: round above, straight below, with the grain of the
    -- addon's header bands)
    b.head = CreateFrame("Frame", nil, b)
    b.head:SetSize(AC_W - 2, AC_HEAD)
    b.head:SetPoint("TOPLEFT", b, "TOPLEFT", 1, -1)
    b.band = ns.RoundedRect(b.head, -6, 0, 5, 0.12, 0.12, 0.14, 1)
    b.flat = b.head:CreateTexture(nil, "BACKGROUND", nil, -6)
    b.flat:SetPoint("TOPLEFT", b.head, "TOPLEFT", 0, -AC_HEAD / 2)
    b.flat:SetPoint("BOTTOMRIGHT", b.head, "BOTTOMRIGHT", 0, 0)
    b.flat:SetColorTexture(0.12, 0.12, 0.14, 1)
    b.grain = b.head:CreateTexture(nil, "BACKGROUND", nil, -5)
    b.grain:SetTexture(MEDIA .. "noise.tga", "REPEAT", "REPEAT")
    b.grain:SetPoint("TOPLEFT", b.head, "TOPLEFT", 2, -2)
    b.grain:SetPoint("BOTTOMRIGHT", b.head, "BOTTOMRIGHT", -2, 0)
    if b.grain.SetHorizTile then b.grain:SetHorizTile(true) end
    if b.grain.SetVertTile then b.grain:SetVertTile(true) end
    b.grain:SetAlpha(0.07)
    b.name = text(b.head, 8, true)
    b.name:SetPoint("LEFT", b.head, "LEFT", 2, 0)
    b.name:SetPoint("RIGHT", b.head, "RIGHT", -2, 0)
    b.name:SetJustifyH("CENTER")
    b.name:SetWordWrap(false)
    b.disc = b:CreateTexture(nil, "ARTWORK")
    b.disc:SetTexture(MEDIA .. "circle.tga")
    b.disc:SetSize(24, 24)
    b.disc:SetPoint("TOP", b, "TOP", 0, -(AC_HEAD + 4))
    b.disc:SetVertexColor(0.13, 0.13, 0.15, 1)
    b.icon = b:CreateTexture(nil, "OVERLAY")
    b.icon:SetSize(15, 15)
    b.icon:SetPoint("CENTER", b.disc, "CENTER", 0, 0)
    if AR.ABIL_HEAD then
        b.lvl = text(b.head, 8, true, GOLD)
        b.lvl:SetPoint("LEFT", b.name, "RIGHT", AR.ABIL_HEAD.gap, 0)
    else
        b.lvl = text(b, 8, true, GOLD)
        b.lvl:SetPoint("TOPRIGHT", b, "TOPRIGHT", -4, -(AC_HEAD + 4))
    end
    b.lock = b:CreateTexture(nil, "OVERLAY")
    b.lock:SetTexture(MEDIA .. "micro_bound.tga")
    b.lock:SetSize(9, 9)
    b.lock:SetPoint("TOPLEFT", b, "TOPLEFT", 4, -(AC_HEAD + 4))
    b.lock:SetVertexColor(T.textDim[1], T.textDim[2], T.textDim[3], 1)
    -- (its foot)
    b.turn = b:CreateTexture(nil, "ARTWORK")
    b.turn:SetTexture(MEDIA .. "micro_hearth.tga")
    b.turn:SetSize(10, 10)
    local FY = AR.ABIL_FOOT or 5
    b.turn:SetPoint("BOTTOMLEFT", b, "BOTTOMLEFT", 4, FY)
    b.turn:SetVertexColor(T.textDim[1], T.textDim[2], T.textDim[3], 1)
    b.cd = text(b, 8, true, T.textDim)
    b.cd:SetPoint("LEFT", b.turn, "RIGHT", 1, 0)
    -- (what it does, then who it is cast on, as a pair in the side's
    -- colour; a second skull behind the first where it is every enemy)
    b.does = b:CreateTexture(nil, "ARTWORK")
    b.does:SetSize(9, 9)
    b.does:SetPoint("BOTTOM", b, "BOTTOM", -4, FY)
    b.to2 = b:CreateTexture(nil, "BORDER")
    b.to2:SetSize(9, 9)
    b.to2:SetPoint("BOTTOM", b, "BOTTOM", 10, FY)
    b.to = b:CreateTexture(nil, "ARTWORK")
    b.to:SetSize(9, 9)
    b.to:SetPoint("BOTTOM", b, "BOTTOM", 6, FY)
    b.stat = b:CreateTexture(nil, "ARTWORK")
    b.stat:SetSize(10, 10)
    b.stat:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", -4, FY)
    b.plus = text(b, 16, true, T.textDim)
    b.plus:SetPoint("CENTER", b, "CENTER", 0, 0)
    b.plus:SetText("+")
    -- (how far it is to its next level: a line along the foot, 0.1.1018)
    b.useBg = b:CreateTexture(nil, "BORDER")
    b.useBg:SetPoint("BOTTOMLEFT", b, "BOTTOMLEFT", 5, 2)
    b.useBg:SetSize(AC_W - 10, 2)
    b.useBg:SetColorTexture(1, 1, 1, 0.08)
    b.use = b:CreateTexture(nil, "ARTWORK")
    b.use:SetPoint("BOTTOMLEFT", b, "BOTTOMLEFT", 5, 2)
    b.use:SetSize(1, 2)
    b.use:SetColorTexture(GOLD[1], GOLD[2], GOLD[3], 0.9)
    return b
end
local function fillAbilCard(b, item, own)
    -- (no weapon's left on it: AR.ArmFill draws one after this)
    b.arm, b.armSlot = nil, nil
    local ab = item and AR.ABIL[item.d]
    if not ab then item = nil end
    local mk = item and AR.MARK[item.d]
    local sc = item and AR.SCHOOL[AR.SchoolOf(item.d) or ""]
    b.item, b.own = item, (item and own) and true or nil
    b.head:SetShown(item ~= nil)
    b.disc:SetShown(item ~= nil)
    b.icon:SetShown(mk ~= nil)
    local c = sc and sc.color or (mk and mk[2]) or T.textDim
    if mk then
        b.icon:SetTexture(MEDIA .. mk[1] .. ".tga")
        b.icon:SetVertexColor(mk[2][1], mk[2][2], mk[2][3], 1)
    end
    b.name:SetText(item and ab.word or "")
    b.lvl:SetText((item and AR.AbilLv(item) > 1) and ("+" .. (AR.AbilLv(item) - 1)) or "")
    pcall(AR.AbilHead, b, AC_W - 2)
    b.plus:SetShown(item == nil)
    local have, need = AR.AbilUses(item)
    b.useBg:SetShown(need ~= nil)
    b.use:SetShown(need ~= nil and have > 0)
    if need then b.use:SetWidth(max(1, (AC_W - 10) * have / need)) end
    -- (a card's own: a lock, a plain edge and a dim name; one found: its
    -- school's colour on the edge and in the header)
    b.lock:SetShown(b.own == true)
    if item and not own then b.edge(c[1] * 0.55, c[2] * 0.55, c[3] * 0.55, 1) else b.edge(0.2, 0.2, 0.22, item and 1 or 0.6) end
    local k = own and 0.16 or 0.30
    b.band(c[1] * k, c[2] * k, c[3] * k, 1)
    b.flat:SetColorTexture(c[1] * k, c[2] * k, c[3] * k, 1)
    local nc = own and T.textDim or T.text
    b.name:SetTextColor(nc[1], nc[2], nc[3])
    -- (the foot: turns, who, stat)
    -- (always on: a check where the rounds to come back stand, and no number)
    b.turn:SetShown(item ~= nil and (ab.cd ~= nil or ab.always ~= nil))
    b.turn:SetTexture(MEDIA .. ((item and ab.always) and "micro_check" or "micro_hearth") .. ".tga")
    b.cd:SetText((item and ab.cd) and tostring(ab.cd) or "")
    local _, tk = AR.AbilTo(ab)
    local tm = item and AR.TO_MARK[tk]
    local side = AR.SIDE[AR.AbilSide(ab)]
    b.to:SetShown(tm ~= nil)
    b.to2:SetShown(tm ~= nil and tk == "foes")
    if tm then
        b.to:SetTexture(MEDIA .. tm .. ".tga")
        b.to:SetVertexColor(side[1], side[2], side[3], 1)
        b.to2:SetTexture(MEDIA .. tm .. ".tga")
        b.to2:SetVertexColor(side[1], side[2], side[3], 0.55)
    end
    local dm = item and AR.AbilDoes(item.d) or nil
    b.does:SetShown(dm ~= nil)
    if dm then
        b.does:SetTexture(MEDIA .. dm .. ".tga")
        b.does:SetVertexColor(side[1], side[2], side[3], 1)
    end
    -- (the row it needs, in words, between its emblem and its foot: the
    -- player, "if the abilities have a row requirement, it should say so
    -- clearly on the card")
    local need = item and AR.RowNeed(item.d) or nil
    if need and not b.rowTag then
        b.rowTag = text(b, 7, true, GOLD)
        b.rowTag:SetPoint("TOP", b, "TOP", 0, -(AC_HEAD + 29))
    end
    if b.rowTag then
        b.rowTag:SetText(need == "front" and "FRONT ROW" or "")
        b.rowTag:SetShown(need ~= nil)
    end
    local st = item and PAGE_STAT[AR.AbilStat(ab) or ""]
    b.stat:SetShown(st and true or false)
    if st then
        b.stat:SetTexture(MEDIA .. st[3])
        b.stat:SetVertexColor(st[2][1], st[2][2], st[2][3], 1)
    end
end
-- THE ABILITY'S PART OF THE SHOW'S FRAME (see AR.ABFAN), made at the first
-- ability found: its small card as the tray draws one, taking no mouse; a
-- red and a cyan ghost of the card under it and of its emblem on it; a
-- white sheet over it; a red and a cyan ring for every ring of light; its
-- name and "New ability" under where it rests, on a frame that takes no
-- part in the blow.
-- THE LINES UNDER A FIND ARE READ AGAINST THE WORLD (0.1.1038). They
-- were plain words, the second small and in the dim grey of a window's
-- labels: fine on a dark panel, lost over grass. The player, with a
-- picture of a found wand: "the "New Weapon" gray font is not visible at
-- all underneath the card". So both are outlined, and the second is a
-- size up and in a light grey (AR.FAN_SAY). For a card's two lines too
-- ("New card", how it was got): the same words in the same place.
AR.FAN_SAY = { size = 11, color = { 0.86, 0.86, 0.9 } }
function AR.FanWords(name, say)
    ns:SetFont(name, 14, "OUTLINE", true)
    ns:SetFont(say, AR.FAN_SAY.size, "OUTLINE", false)
    say:SetTextColor(AR.FAN_SAY.color[1], AR.FAN_SAY.color[2], AR.FAN_SAY.color[3])
end
function AR.FanAbilMake(f)
    if f.abil then return f.abil end
    local lv = f.lights:GetFrameLevel()
    local ghosts = {}
    for i, c in ipairs(AR.CHROMA) do
        local g = CreateFrame("Frame", nil, f)
        g:SetSize(AC_W, AC_H)
        g:SetFrameLevel(lv + 1)
        ns.RoundedRect(g, -8, 0, 6, c[1], c[2], c[3], 1)
        g:SetAlpha(0)
        ghosts[i] = g
    end
    local b = makeAbilCard(f)
    b:SetFrameLevel(lv + 2)
    if b.EnableMouse then b:EnableMouse(false) end
    b.ghosts = {}
    for i, c in ipairs(AR.CHROMA) do
        local t = b:CreateTexture(nil, "OVERLAY", nil, 2)
        t:SetSize(15, 15)
        t:SetBlendMode("ADD")
        t:SetVertexColor(c[1], c[2], c[3], 0)
        b.ghosts[i] = t
    end
    b.white = CreateFrame("Frame", nil, b)
    b.white:SetPoint("TOPLEFT", b, "TOPLEFT", 0, 0)
    b.white:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", 0, 0)
    b.white:SetFrameLevel(lv + 3)
    ns.RoundedRect(b.white, 0, 0, 6, 1, 1, 1, 1)
    b.white:SetAlpha(0)
    local fringe = {}
    for i = 1, #f.rings do
        fringe[i] = {}
        for j, c in ipairs(AR.CHROMA) do
            local t = f.lights:CreateTexture(nil, "ARTWORK")
            t:SetTexture(MEDIA .. "halo.tga")
            t:SetBlendMode("ADD")
            t:SetPoint("CENTER")
            t:SetVertexColor(c[1], c[2], c[3], 0)
            fringe[i][j] = t
        end
    end
    local w = CreateFrame("Frame", nil, f)
    w:SetSize(2, 2)
    f.abilName = text(w, 14, true)
    f.abilName:SetPoint("TOP", w, "TOP", 0, 0)
    f.abilSay = text(w, 10, false, T.textDim)
    f.abilSay:SetPoint("TOP", f.abilName, "BOTTOM", 0, -3)
    AR.FanWords(f.abilName, f.abilSay)
    f.ghosts, f.fringe, f.abilWords, f.abil = ghosts, fringe, w, b
    return b
end
-- (a card's turn: the ability's part put away)
function AR.FanAbilOff(f)
    if not f.abil then return end
    f.abil:Hide()
    f.abilWords:Hide()
    for _, g in ipairs(f.ghosts) do g:Hide() end
    for _, pair in ipairs(f.fringe) do
        for j, tx in ipairs(pair) do tx:SetVertexColor(AR.CHROMA[j][1], AR.CHROMA[j][2], AR.CHROMA[j][3], 0) end
    end
end
-- The ability `e.item` put on the show's frame `f`. False when its part of
-- the frame could not be made (`MinimalUIDB.arenafanfail` says why).
function AR.FanAbilShow(f, e)
    local item = e.item
    local ok, b = pcall(AR.FanAbilMake, f)
    if not ok or not b then
        if MinimalUIDB then MinimalUIDB.arenafanfail = tostring(b) end
        return false
    end
    -- (a weapon found: the same show, its own small card: 0.1.1028)
    if e.arm then
        local w, kind = e.arm, AR.ARM[e.arm.k]
        f.plan, f.t, f.entry = AR.AbFanPlan(AR.ArmPower(w.p)), 0, e
        f.col = AR.TierColor(AR.ArmPower(w.p))
        if #AR.fanQueue > 0 then AR.FanCut(f.plan, 0) end
        f.card:Hide()
        AR.ArmFill(b, w)
        for _, tx in ipairs(b.ghosts) do
            tx:SetShown(true)
            tx:SetTexture(MEDIA .. kind.icon .. ".tga")
        end
        f.abilName:SetText(str(w.n) and w.n or kind.word)
        f.abilName:SetTextColor(f.col[1], f.col[2], f.col[3])
        f.abilSay:SetText("New weapon")
        b:Show()
        f.abilWords:Show()
        for _, g in ipairs(f.ghosts) do g:Show() end
        f:Show()
        fanNote("shown: weapon")
        AR.FanStep(0)
        return true
    end
    local sc, mk = AR.SCHOOL[AR.SchoolOf(item.d) or ""], AR.MARK[item.d]
    f.plan, f.t, f.entry = AR.AbFanPlan(AR.AbilLv(item)), 0, e
    f.col = (sc and sc.color) or (mk and mk[2]) or { 1, 1, 1 }
    if #AR.fanQueue > 0 then AR.FanCut(f.plan, 0) end
    f.card:Hide()
    fillAbilCard(b, item)
    for _, tx in ipairs(b.ghosts) do
        tx:SetShown(mk ~= nil)
        if mk then tx:SetTexture(MEDIA .. mk[1] .. ".tga") end
    end
    f.abilName:SetText(AR.AbilWord(item))
    f.abilName:SetTextColor(f.col[1], f.col[2], f.col[3])
    f.abilSay:SetText("New ability")
    b:Show()
    f.abilWords:Show()
    for _, g in ipairs(f.ghosts) do g:Show() end
    f:Show()
    fanNote("shown: ability")
    AR.FanStep(0)
    return true
end
-- One frame of an ability's show. False once it is over.
function AR.FanAbilStep(f, plan, t, sw, sh)
    local x, y, k, a, phase = AR.AbFanPose(plan, t, sw, sh)
    if not x then return false end
    f.phase = phase
    local b = f.abil
    -- (a scaled frame's place is counted in its own units)
    b:SetScale(k)
    b:ClearAllPoints()
    b:SetPoint("CENTER", UIParent, "CENTER", x / k, y / k)
    b:SetAlpha(a)
    local d = AR.AbFanSplit(plan, t)
    local seen = min(1, d / 3) * 0.9
    for i, g in ipairs(f.ghosts) do
        local side, c = i == 1 and -1 or 1, AR.CHROMA[i]
        g:SetScale(k)
        g:ClearAllPoints()
        g:SetPoint("CENTER", UIParent, "CENTER", (x + side * d) / k, y / k)
        g:SetAlpha(a * seen)
        local tx = b.ghosts[i]
        tx:ClearAllPoints()
        tx:SetPoint("CENTER", b.disc, "CENTER", side * d / 2 / k, 0)
        tx:SetVertexColor(c[1], c[2], c[3], seen)
    end
    local white = AR.AbFanWhite(plan, t)
    b.white:SetAlpha(white * 0.85)
    -- (the lights and the words stand where it rests: they do not shake)
    local x0, y0 = AR.AbFanRest(plan, sw, sh)
    local H, col = AR.ABFAN.h * plan.k, f.col
    f.abilWords:ClearAllPoints()
    f.abilWords:SetPoint("TOP", UIParent, "CENTER", x0, y0 - H / 2 - 8)
    f.abilWords:SetAlpha(a)
    -- (the light is white at the blow and the school's colour after)
    AR.FanLights(f, plan, t, x0, y0, a, H, { col[1] + (1 - col[1]) * white, col[2] + (1 - col[2]) * white, col[3] + (1 - col[3]) * white })
    for i, pair in ipairs(f.fringe) do
        local wide, strong = AR.FanRing(plan, t, i)
        for j, tx in ipairs(pair) do
            local c = AR.CHROMA[j]
            if wide then
                local w = H * wide * (j == 1 and 0.93 or 1.07)
                tx:SetSize(w, w)
            end
            tx:SetVertexColor(c[1], c[2], c[3], wide and strong * 0.8 or 0)
        end
    end
    return true
end
-- (its tooltip: its name and level; its school, who it is for, its stat
-- and how often; then a line for each thing it does)
-- THE ATTACK HAS A CARD (0.1.1146; `AR.ATTACK_CARD = nil`: none). The
-- player: "can we add a placeholder "attack" ability that's generic to
-- type, that explains its scaling, strength and weakness in the triangle
-- scheme, and locked, and that it's automatic?" So the first card of a
-- page's loadout is its Attack: the lock of what is the card's own, the
-- emblem and colour of the card's SUIT ("generic to type": read as the
-- three suits), nothing to drag or level. Its tooltip: the suit; whom it
-- goes to; Strength and the card's Attack Base; the share of it a hit is
-- (with a weapon's); what the suit is worth against the suit it beats and
-- the one that beats it (AR.EDGE, which is true of everything the card
-- does to an enemy: here is where it is said); and that it needs no rule.
-- It takes a place only where the card's own abilities leave one (they
-- come first). Nothing of a fight changes. The words: Claude's.
AR.ATTACK_CARD = { d = "strike", auto = "Automatic: used on any turn no ability is" }
function AR.AttackRows(f)
    local A, ab = AR.ATTACK_CARD, AR.ABIL.strike
    if not A or not ab then return nil end
    local body = { 0.86, 0.86, 0.9 }
    local rows = { { ab.word, 1, 1, 1 } }
    local function row(mark, words, c) rows[#rows + 1] = { mark .. " " .. words, c[1], c[2], c[3] } end
    local key = type(f) == "table" and (f.suit or AR.SuitOf(f)) or nil
    local suit = AR.SUIT[key or ""]
    if suit then row(AR.Ico(suit.icon, suit.color), suit.word, suit.color) end
    local side = AR.SIDE.foe
    local who, tk = AR.AbilTo(ab)
    row(AR.Ico(AR.TO_MARK[tk], side), who, side)
    local base, sk = AR.AttackBase(f)
    local stat = AR.PAGE_STAT[sk]
    row(AR.Ico(stat[3], stat[2]), AR.STAT[sk].word .. (plain(base) and (": Attack Base " .. base) or ""), body)
    for _, l in ipairs(AR.AbilLines(A.d, f, 1) or {}) do row(AR.Ico((AR.AbilDoes(A.d)), side), l, body) end
    if suit then
        local won, lost = AR.SUIT[suit.beats], AR.SUIT[AR.Bane(key)]
        row(AR.Ico(won.icon, won.color), pct(AR.EDGE) .. " more against " .. won.word, GREEN)
        row(AR.Ico(lost.icon, lost.color), pct(AR.EDGE) .. " less against " .. lost.word, AR.SIDE.foe)
    end
    row(AR.Ico("micro_check"), A.auto, body)
    rows[#rows + 1] = { "Innate", 0.5, 0.5, 0.54 }
    return rows
end
-- (its face: the suit's emblem and colour where an ability has its own)
function AR.AttackFace(b, f)
    b.isAttack = true
    local suit = AR.SUIT[type(f) == "table" and (f.suit or AR.SuitOf(f)) or ""]
    if not suit then return end
    local c = suit.color
    b.icon:SetTexture(MEDIA .. suit.icon .. ".tga")
    b.icon:SetVertexColor(c[1], c[2], c[3], 1)
    b.icon:Show()
    b.band(c[1] * 0.16, c[2] * 0.16, c[3] * 0.16, 1)
    b.flat:SetColorTexture(c[1] * 0.16, c[2] * 0.16, c[3] * 0.16, 1)
    -- (the stat at its foot: Intellect with a caster's weapon, AR.ARCANE)
    local _, sk = AR.AttackBase(f)
    local stat = AR.PAGE_STAT[sk]
    if stat and b.stat then
        b.stat:SetTexture(MEDIA .. stat[3])
        b.stat:SetVertexColor(stat[2][1], stat[2][2], stat[2][3], 1)
    end
end
function AR.AbilTip(b)
    if b and (b.arm or b.armSlot) then return AR.ArmTip(b) end
    if b and b.isAttack then return AR.ShowTip(b, AR.AttackRows((AR.TipCaster(b)))) end
    local item = b and b.item
    local ab = item and AR.ABIL[item.d]
    if not ab then return false end
    local f, lv = AR.TipCaster(b)
    local lines = AR.AbilRows(item.d, AR.AbilWord(item), f, lv)
    if b.own then lines[#lines + 1] = { "Innate", 0.5, 0.5, 0.54 } end
    -- (how far it is to its next level, in uses: its own too, 0.1.1037.
    -- "n / m uses" until 0.1.1044; the player: "all the "0 / 30 uses"
    -- labels i would like to instead say "to level"")
    local have, need = AR.AbilUses(item)
    if need then lines[#lines + 1] = { AR.Ico("micro_up", GOLD) .. " " .. have .. " / " .. need .. " to level", 0.86, 0.89, 0.94 } end
    return AR.ShowTip(b, lines)
end
local function makeTile(i)
    local b = CreateFrame("Button", nil, win.deck)
    b:SetSize(DECK_W - 8, RH)
    b:SetPoint("TOPLEFT", win.deck, "TOPLEFT", 0, -(i - 1) * (RH + RGAP))
    -- (a ring that shows only on a card of the party, in the accent; the
    -- row's own fill under it)
    b.edge = ns.RoundedRect(b, -8, 0, 6, T.accent[1], T.accent[2], T.accent[3], 0)
    b.fill = ns.RoundedRect(b, -7, 1, 5, 0.085, 0.085, 0.095, 1)
    -- (the grip: six dots, the mark of a thing that can be dragged, where
    -- a box to tick stood until 0.1.970; in the accent for a card of the
    -- party)
    local grip = CreateFrame("Frame", nil, b)
    grip:SetSize(8, 12)
    grip:SetPoint("LEFT", 8, 0)
    grip.dots = {}
    for n = 0, 5 do
        local d = grip:CreateTexture(nil, "OVERLAY")
        d:SetTexture(MEDIA .. "circle.tga")
        d:SetSize(2.5, 2.5)
        d:SetPoint("TOPLEFT", grip, "TOPLEFT", (n % 2) * 4.5 + 0.25, -floor(n / 2) * 4.5 - 0.25)
        grip.dots[n + 1] = d
    end
    b.grip = grip
    -- (its suit, with the arrow against the boss on the table: the deck is
    -- where the party is picked)
    b.suit = makeSuit(b, 11, "LEFT", 24, 0, false)
    b.name = text(b, 10, true)
    b.name:SetPoint("LEFT", 50, 0)
    b.name:SetPoint("RIGHT", b, "LEFT", 178, 0)
    b.name:SetJustifyH("LEFT")
    b.name:SetWordWrap(false)
    -- (an earned card: the addon's emblem for a feat, in gold, in a column
    -- of its own after the name)
    b.earned = b:CreateTexture(nil, "OVERLAY")
    b.earned:SetSize(10, 10)
    b.earned:SetPoint("LEFT", 182, 0)
    b.earned:SetTexture(MEDIA .. "micro_achievement.tga")
    b.earned:SetVertexColor(GOLD[1], GOLD[2], GOLD[3], 1)
    b.earned:Hide()
    b.lvl = text(b, 9, false, T.textDim)
    b.lvl:SetPoint("LEFT", 198, 0)
    -- (attack and health, ending in one column; then the stamina's pips)
    b.sub = text(b, 9, false, T.textDim)
    b.sub:SetPoint("RIGHT", b, "RIGHT", -36, 0)
    b.sub:SetJustifyH("RIGHT")
    b.pips = makePips(b, 5, 7, "RIGHT", -8 - (AR.STAMINA - 1) * 7, 0)
    pcall(AR.VigorHover, b)
    -- (a card not looked at yet: a gold bar at the row's left end, AR.UNSEEN)
    if AR.UNSEEN then
        b.newBar = b:CreateTexture(nil, "OVERLAY")
        b.newBar:SetColorTexture(GOLD[1], GOLD[2], GOLD[3], 1)
        b.newBar:SetSize(AR.UNSEEN.bar or 2, RH - 8)
        b.newBar:SetPoint("LEFT", 3, 0)
        b.newBar:Hide()
    end
    b.tile = true
    -- (the left button opens its page; the right one puts it in the party
    -- or takes it out; held and dragged, it is carried to a seat)
    if b.RegisterForClicks then pcall(b.RegisterForClicks, b, "LeftButtonUp", "RightButtonUp") end
    if b.RegisterForDrag then pcall(b.RegisterForDrag, b, "LeftButton") end
    b:SetScript("OnClick", function(self, button)
        if not self.card then return end
        if button == "RightButton" then AR:Toggle(self.card) else AR.SeenNow(self.card); AR:Pin(self.card) end
    end)
    b:SetScript("OnDragStart", function(self) AR:DragStart(self.card, nil) end)
    b:SetScript("OnDragStop", function() AR:DragEnd() end)
    b:SetScript("OnEnter", function(self)
        self.over = true
        AR.RowPaint(self)
        AR.CardTip(self)
    end)
    b:SetScript("OnLeave", function(self)
        self.over = false
        AR.RowPaint(self)
        GameTooltip:Hide()
    end)
    return b
end
-- A row's ground: lighter under the mouse and for a card of the party,
-- which is also ringed.
function AR.RowPaint(b)
    local v = (b.seated and 0.13 or 0.085) + (b.over and 0.035 or 0)
    -- (a card not looked at yet: the ground leans to gold, AR.UNSEEN)
    local fresh = AR.IsUnseen(b.card)
    local t = fresh and AR.UNSEEN.tint or nil
    b.fill(v + (t and t[1] or 0), v + (t and t[2] or 0), v + 0.01 + (t and t[3] or 0), 1)
    if b.newBar then b.newBar:SetShown(fresh) end
    b.edge(T.accent[1], T.accent[2], T.accent[3], b.seated and 0.9 or 0)
    local g = b.seated and T.accent or (b.over and T.text or T.textDim)
    for _, d in ipairs(b.grip.dots) do d:SetVertexColor(g[1], g[2], g[3], (b.seated or b.over) and 1 or 0.55) end
end
-- The wheel over the list: three rows a notch.
function AR:Scroll(delta)
    S.top = (S.top or 0) - (delta or 0) * 3
    self:Refresh()
end

-- THE RULES STAND ON THE CARD'S PAGE (0.1.991). The player, with a
-- picture of the board, the rules under the boss's side: "we need to move
-- the Rules section and have it be in the panel for the unit i've opened
-- the info panel for". So the rows are the page's, between its stats and
-- its abilities, and they are the rules of the card whose page is open:
-- one of the party or one still in the deck (a card's rules are its own,
-- `card.r`). There is no "seat picked" beside the page any more (`S.sel`
-- is gone): a card of the party whose page is open stands raised.
-- The card whose page is open, and its fighter.
local function picked()
    local p = win and win.page
    if not (p and p.card and p.o) then return nil end
    return p.card, p.o.f
end
-- Whose shares an ability's tooltip says (AR.HealUp), and at what level
-- of the ability: the card whose turn it is, for a choice of its hand;
-- else the card whose page is open. The level is the one the card has it
-- at; for one it has not (the tray's), the ability's own.
function AR.TipCaster(b)
    local f
    if b.opt then
        f = (S.state == "fight" and S.turn and S.party) and S.party[S.turn.a] or nil
    else
        local _, pf = picked()
        f = pf
    end
    local item = b.item
    -- (no card: the ability's own level still, 0.1.1044, so the tray's
    -- tooltip says the same share whether a page is open or not)
    if type(f) ~= "table" then return nil, (item and item.u and not b.own) and AR.AbilLv(item) or 1 end
    local lv = f.alv and item and f.alv[item.d or ""]
    if not lv then lv = (item and item.u and not b.own) and AR.AbilLv(item) or 1 end
    return f, lv
end
-- (a rule is set between fights only: while one is shown the rows say what
-- the rules are and a choice made changes nothing, which is heard)
local function mayRule()
    if S.state == "ready" then return true end
    AR.Sound("no")
    return false
end
-- THE RULES ON THE PAGE (0.1.1032; see THE RULES ARE A LIST). A list of any
-- length, `AR.RULE_ROWS` of it shown and the wheel for the rest (a thin
-- thumb at the card's right says where). In the card's heading: the menu of
-- the order they are tried in (AR.RULE_WAYS, a choice among ways, so a
-- dropdown) and a "+" that adds a rule at the end. A row: its number, which
-- is DRAGGED onto another row to move the rule there (a gold line says
-- where it will land), when, what, and an x that takes the rule out.
-- How high the card is for so many rules: its heading and a row for each
-- shown. (No hint under them since 0.1.992: "less text is better".)
local RULE_Y, RULE_STEP = 26, 26
-- THE RULES HAVE THE NOTES' ROOM (0.1.1077). The player, of the page: "let's
-- pull the Notes section from this panel and use that space to increase
-- the vertical space for the Rules section. Notes can go on the back of
-- the card." Until then the rules' card was as high as its rows, four
-- plain rows at most (two, with a second line each), the abilities moved
-- under it and the notes took what was left. Now the rules' card reaches
-- from the stats to the abilities, which stand over the page's foot, and
-- neither moves: AR.RULE_ROOM is how high its rows may be together, as
-- the page has it (AR.RuleRoom, at the page's making), AR.RULE_ROWS the
-- plain rows that is. (AR.RULE_FILL off: the room of four plain rows, in
-- which the older checks were written down.) The notes: AR.PageBackMake.
AR.RULE_FILL = true
AR.RULE_ROWS, AR.RULE_ROOM = 4, 4 * RULE_STEP
function AR.RulesHigh() return RULE_Y + AR.RULE_ROOM + 6 end
-- (`free`: how high the rules' card may be on the page. Returns how high
-- it is.)
function AR.RuleRoom(free)
    local least = 4 * RULE_STEP
    AR.RULE_ROOM = (AR.RULE_FILL and plain(free)) and max(least, floor(free - RULE_Y - 6)) or least
    AR.RULE_ROWS = floor(AR.RULE_ROOM / RULE_STEP)
    return AR.RulesHigh()
end
-- A ROW WITH CONDITIONS IS HIGHER, THE CARD IS NOT (0.1.1064; 0.1.1081: a
-- line for each condition). A condition has a line of its own under its
-- rule's, AR.RULE_AND high. The rules keep their room (AR.RULE_ROOM) and
-- show as many rows as fit in it, one at least; the wheel and the thumb
-- do the rest, as for a long list.
AR.RULE_AND = 22
function AR.RuleHigh(r) return RULE_STEP + ((type(r) == "table" and type(r.c) == "table") and #r.c or 0) * AR.RULE_AND end
-- From rule `top + 1`: how many rows are shown, and how high together.
function AR.RuleFit(list, top)
    local room, used, k = AR.RULE_ROOM, 0, 0
    for at = top + 1, #list do
        local h = AR.RuleHigh(list[at])
        if k > 0 and used + h > room then break end
        used, k = used + h, k + 1
    end
    return k, used
end
-- The furthest a list is scrolled: the first place it is shown to its end from.
function AR.RuleTopMost(list)
    for top = 0, #list - 1 do
        if top + AR.RuleFit(list, top) >= #list then return top end
    end
    return 0
end
-- The rule row `i` of the page shows.
function AR.RuleAt(i) return (S.rtop or 0) + i end
function AR.RuleCount()
    local card, f = picked()
    return card and #AR.RuleList(card, f) or 0
end
-- The wheel over the rules: a row up or down, stopping at the ends.
function AR.RuleScroll(delta)
    local card, f = picked()
    local top = max(0, min(card and AR.RuleTopMost(AR.RuleList(card, f)) or 0, (S.rtop or 0) + ((plain(delta) and delta > 0) and -1 or 1)))
    if top == (S.rtop or 0) then return false end
    S.rtop = top
    AR:Refresh()
    return true
end
function AR.RuleAddClick()
    local card, f = picked()
    if not card or not mayRule() then return end
    local at = AR.RuleAdd(card, f)
    if not at then
        AR.Sound("no")
        return
    end
    -- (the new rule is the last: the list is shown to its end; AR.RulesPaint
    -- holds it to the furthest it can be scrolled)
    S.rtop = at
    AR:Refresh()
end
function AR.RuleRemove(i)
    local card, f = picked()
    if not card or not mayRule() then return end
    if AR.RuleDrop(card, f, AR.RuleAt(i)) then AR:Refresh() end
end
-- The shown row the mouse is over.
function AR.RuleDragOver()
    for i, row in ipairs(rows) do
        if row.on then
            local ok, over = pcall(row.zone.IsMouseOver, row.zone)
            if ok and over then return i end
        end
    end
    return nil
end
-- While a rule is dragged: a gold line on the row it would land on, at the
-- edge it would land at (under a row further down, over one further up).
function AR.RuleDragLook()
    local over = S.rdrag and AR.RuleDragOver() or nil
    for i, row in ipairs(rows) do
        local to = AR.RuleAt(i)
        local show = (over == i and to ~= S.rdrag) and true or false
        if show then
            local edge = to > S.rdrag and "BOTTOM" or "TOP"
            row.line:ClearAllPoints()
            row.line:SetPoint(edge .. "LEFT", row.zone, edge .. "LEFT", 6, 0)
            row.line:SetPoint(edge .. "RIGHT", row.zone, edge .. "RIGHT", -6, 0)
            row.lineAt = edge
        end
        row.line:SetShown(show)
    end
    return over
end
function AR.RuleDragStart(i)
    local card, f = picked()
    if not card or not mayRule() then return end
    if not AR.RuleList(card, f)[AR.RuleAt(i)] then return end
    S.rdrag = AR.RuleAt(i)
    if rows[1] and rows[1].host then rows[1].host:SetScript("OnUpdate", AR.RuleDragLook) end
    AR.RuleDragLook()
    AR:Refresh()
end
function AR.RuleDragEnd()
    local from = S.rdrag
    local over = from and AR.RuleDragOver() or nil
    S.rdrag = nil
    if rows[1] and rows[1].host then rows[1].host:SetScript("OnUpdate", nil) end
    AR.RuleDragLook()
    local card, f = picked()
    local moved = false
    if from and over and card and S.state == "ready" then moved = AR.RuleMove(card, f, from, AR.RuleAt(over)) end
    AR:Refresh()
    return moved
end
-- A rule's row on the page, marked where the rule cannot be used (see A
-- RULE NOTHING GETS PAST): its number red and its menus dim where a rule
-- tried before it always fits, its number gold where what it does needs the
-- front row and the card stands in the back; the number of the rule being
-- dragged is light. Pointed at, the number says which, and that it is
-- dragged. (`i`: the rule's place in the list, not the row's on the page.)
function AR.RuleRowWarn(row, i, card, f)
    local why, by
    local r = AR.RuleList(card, f)[i]
    local d = r and r.d or "none"
    local stop = AR.RuleStops(card, f)[i]
    local a = AR.Bank()
    -- (the rules above it take every turn: AR.STARVE)
    local starved = (not stop and AR.STARVE) and AR.RulesStarved(AR.RuleList(card, f), AR.RuleAsIs(card))[i] or nil
    if stop then why, by = "dead", stop
    elseif starved then why, by = "starved", starved
    elseif d ~= "none" and AR.RowNeed(d) == "front" and a and a.back[card.u] then why = "row" end
    row.warnWhy, row.warnBy = why, by
    local never = why == "dead" or why == "starved"
    local col = never and RED or (why and GOLD or T.textDim)
    if S.rdrag == i then col = T.text end
    row.num:SetTextColor(col[1], col[2], col[3])
    row.act:SetAlpha(never and 0.4 or 1)
    row.to:SetAlpha(never and 0.4 or 1)
    return why, by
end
function AR.RuleGripTip(row)
    local t = {}
    if row.warnWhy == "dead" then
        t[#t + 1] = { "Never used", RED[1], RED[2], RED[3] }
        t[#t + 1] = { "Rule " .. tostring(row.warnBy) .. " always fits", 0.86, 0.86, 0.9 }
    elseif row.warnWhy == "starved" then
        t[#t + 1] = { "Never used", RED[1], RED[2], RED[3] }
        t[#t + 1] = { "Rules " .. AR.RuleNums(row.warnBy) .. " take every turn", 0.86, 0.86, 0.9 }
    elseif row.warnWhy == "row" then
        t[#t + 1] = { "Front row only", GOLD[1], GOLD[2], GOLD[3] }
    end
    t[#t + 1] = { "Drag to reorder", T.textDim[1], T.textDim[2], T.textDim[3] }
    AR.ShowTip(row.grip, t)
    return t
end
-- THE RULES' ROWS (0.1.1081; see A RULE IS "USE THIS, ON WHOM, WHEN"). A
-- rule's own line: its number (dragged to move it), WHAT it does, WHOM
-- that goes to (only for what goes to one: an enemy or one of the party),
-- an "&" that adds a condition, an x that takes the rule out. Under it a
-- line for each condition, set in: who, what is asked of them, the answer
-- wanted (where there is one to choose), and an x. Every part is a menu of
-- its own, so a new thing to ask is a line in a table (AR.TEST, AR.WHO,
-- AR.PICK) and no new row here. A menu is as wide as its words; each
-- stands after the one before it. The condition lines are a pool of the
-- card's (`host.conds`), given out from the top at every painting. The
-- heading's "&" of 0.1.1064 (a second line under every rule) is gone:
-- each rule has its own. The layout is Claude's.
function AR.RuleCondAdd(i)
    local card, f = picked()
    if not card or not mayRule() then return end
    local at = AR.RuleAt(i)
    if not AR.CondAdd(card, f, at) then
        AR.Sound("no")
        return
    end
    AR.Sound("pick")
    -- (the rule is still among those shown when it has grown)
    local list = AR.RuleList(card, f)
    while at > (S.rtop or 0) + AR.RuleFit(list, S.rtop or 0) and (S.rtop or 0) < at - 1 do S.rtop = (S.rtop or 0) + 1 end
    AR:Refresh()
end
function AR.RuleCondRemove(line)
    local card, f = picked()
    if not card or not mayRule() or not line.at then return end
    if AR.CondDrop(card, f, line.at, line.k) then AR:Refresh() end
end
-- (a small x, dim until pointed at)
function AR.RuleX(host, click)
    local x = CreateFrame("Button", nil, host)
    x:SetSize(16, 16)
    x:SetFrameLevel(host:GetFrameLevel() + 4)
    x.icon = x:CreateTexture(nil, "OVERLAY")
    x.icon:SetSize(8, 8)
    x.icon:SetPoint("CENTER")
    x.icon:SetTexture(MEDIA .. "micro_clear.tga")
    x.icon:SetVertexColor(T.textDim[1], T.textDim[2], T.textDim[3], 1)
    x:SetScript("OnEnter", function(self) self.icon:SetVertexColor(T.text[1], T.text[2], T.text[3], 1) end)
    x:SetScript("OnLeave", function(self) self.icon:SetVertexColor(T.textDim[1], T.textDim[2], T.textDim[3], 1) end)
    x:SetScript("OnClick", click)
    return x
end
-- One line of the pool: `line.at` the rule it is of (its place in the
-- list), `line.k` which of its conditions; nothing while it is not given out.
function AR.RuleCondMake(host, j)
    local line = { host = host, j = j, whoOpts = {}, testOpts = {}, valOpts = {} }
    local function cur()
        local card, f = picked()
        if not card or not line.at then return nil end
        local r = AR.RuleList(card, f)[line.at]
        return card, f, r, r and r.c[line.k] or nil
    end
    local function set(part)
        return function(v)
            local card, f = cur()
            if not card or not mayRule() then return end
            AR.CondSet(card, f, line.at, line.k, part, v)
            AR:Refresh()
        end
    end
    line.who = ns.Dropdown(host, {
        options = function()
            local o = line.whoOpts
            for n = #o, 1, -1 do o[n] = nil end
            local _, _, r = cur()
            for _, s in ipairs(r and AR.CondWhos(r.d) or {}) do o[#o + 1] = { key = s, label = AR.WHO[s][1], face = AR.WHO[s][2] } end
            return o
        end,
        get = function()
            local _, _, _, c = cur()
            return c and c.s or nil
        end,
        set = set("s"), h = 18, font = 9, minW = 50 })
    line.test = ns.Dropdown(host, {
        options = function()
            local o = line.testOpts
            for n = #o, 1, -1 do o[n] = nil end
            local _, _, r, c = cur()
            for _, t in ipairs((r and c) and AR.CondTests(r.d, c.s) or {}) do o[#o + 1] = { key = t, label = AR.TEST[t][1] } end
            return o
        end,
        get = function()
            local _, _, _, c = cur()
            return c and c.t or nil
        end,
        set = set("t"), h = 18, font = 9, minW = 50 })
    line.test:SetPoint("LEFT", line.who, "RIGHT", 3, 0)
    line.val = ns.Dropdown(host, {
        options = function()
            local o = line.valOpts
            for n = #o, 1, -1 do o[n] = nil end
            local _, _, _, c = cur()
            for _, v in ipairs(c and AR.CondVals(c.t) or {}) do o[#o + 1] = { key = v, label = AR.ValWord(v) } end
            return o
        end,
        get = function()
            local _, _, _, c = cur()
            return c and c.v or nil
        end,
        set = set("v"), h = 18, font = 9, minW = 50 })
    line.val:SetPoint("LEFT", line.test, "RIGHT", 3, 0)
    line.x = AR.RuleX(host, function() AR.RuleCondRemove(line) end)
    return line
end
-- A line of the pool given to condition `k` of rule `at`, `y` under the
-- box's top (`dim`: its rule is never reached); with no rule: put away.
function AR.RuleCondPlace(line, y, at, k, c, dim)
    line.at, line.k, line.y = at, at and k or nil, at and y or nil
    local on = at ~= nil
    line.on = on
    line.who:SetShown(on)
    line.test:SetShown(on)
    line.val:SetShown(on and c ~= nil and AR.CondVals(c.t) ~= nil)
    line.x:SetShown(on)
    if not on then return end
    line.who:ClearAllPoints()
    line.who:SetPoint("TOPLEFT", line.host, "TOPLEFT", 24, -y - 1)
    line.x:ClearAllPoints()
    line.x:SetPoint("TOPRIGHT", line.host, "TOPRIGHT", -9, -y - 2)
    for _, w in ipairs({ line.who, line.test, line.val }) do
        w:SetAlpha(dim and 0.4 or 1)
        if w.Refresh then w:Refresh() end
    end
end
-- The heading's two controls, the thumb, the wheel and the pool of lines.
function AR.RulesHead(host)
    host.way = ns.Dropdown(host, {
        options = function() return AR.RULE_WAYS end,
        get = function()
            local card = picked()
            return (card and AR.RuleAsIs(card)) and "listed" or "first"
        end,
        set = function(key)
            local card = picked()
            if not card or not mayRule() then return end
            card.ro = key == "listed" and 1 or nil
            AR:Refresh()
        end,
        h = 16, font = 9, minW = 104, menuW = 112 })
    host.way:SetPoint("TOPRIGHT", host, "TOPRIGHT", -35, -5)
    host.add = ns.Pill(host, "+", function() AR.RuleAddClick() end, { h = 16, pad = 6, minW = 22, font = 10 })
    host.add:SetPoint("TOPRIGHT", host, "TOPRIGHT", -9, -5)
    host.thumb = host:CreateTexture(nil, "OVERLAY")
    host.thumb:SetColorTexture(1, 1, 1, 0.22)
    host.thumb:SetWidth(3)
    host.thumb:Hide()
    if host.EnableMouseWheel then host:EnableMouseWheel(true) end
    host:SetScript("OnMouseWheel", function(_, delta) AR.RuleScroll(delta) end)
    host.conds = {}
    -- (as many lines as the room can show at once, and never more than
    -- every row's full count)
    for j = 1, min(AR.RULE_ROWS * AR.RULE_CONDS, max(AR.RULE_CONDS, floor(AR.RULE_ROOM / max(1, AR.RULE_AND)))) do
        host.conds[j] = AR.RuleCondMake(host, j)
        AR.RuleCondPlace(host.conds[j])
    end
end
-- A row put `y` under the box's top, with `nc` lines of conditions under it.
function AR.RuleRowPlace(row, y, nc)
    local host = row.host
    local function at(w, point, x, dy)
        w:ClearAllPoints()
        w:SetPoint(point, host, point, x, -y + dy)
    end
    row.zone:ClearAllPoints()
    row.zone:SetPoint("TOPLEFT", host, "TOPLEFT", 4, -y + 2)
    row.zone:SetPoint("TOPRIGHT", host, "TOPRIGHT", -4, -y + 2)
    row.zone:SetHeight(RULE_STEP + (nc or 0) * AR.RULE_AND)
    at(row.num, "TOPLEFT", 8, -5)
    at(row.grip, "TOPLEFT", 3, 0)
    at(row.act, "TOPLEFT", 22, 0)
    at(row.plus, "TOPRIGHT", -29, -3)
    at(row.x, "TOPRIGHT", -9, -3)
    row.y, row.nc = y, nc or 0
end
local function makeRow(i, host)
    local row = { doOpts = {}, toOpts = {}, host = host, i = i }
    local y = -(RULE_Y + (i - 1) * RULE_STEP)
    if i == 1 then AR.RulesHead(host) end
    local function cur()
        local card, f = picked()
        if not card then return nil end
        return card, f, AR.RuleList(card, f)[AR.RuleAt(i)]
    end
    -- (the row's whole height, its conditions too: where a dragged rule is dropped)
    row.zone = CreateFrame("Frame", nil, host)
    row.zone:SetHeight(RULE_STEP)
    row.line = row.zone:CreateTexture(nil, "OVERLAY")
    row.line:SetColorTexture(GOLD[1], GOLD[2], GOLD[3], 0.9)
    row.line:SetHeight(2)
    row.line:Hide()
    row.num = text(host, 10, true, T.textDim)
    row.num:SetText(i .. ".")
    row.grip = CreateFrame("Button", nil, host)
    row.grip:SetSize(18, 22)
    row.grip:SetFrameLevel(host:GetFrameLevel() + 4)
    if row.grip.RegisterForDrag then pcall(row.grip.RegisterForDrag, row.grip, "LeftButton") end
    row.grip:SetScript("OnDragStart", function() AR.RuleDragStart(i) end)
    row.grip:SetScript("OnDragStop", function() AR.RuleDragEnd() end)
    row.grip:SetScript("OnEnter", function() AR.RuleGripTip(row) end)
    row.grip:SetScript("OnLeave", function() GameTooltip:Hide() end)
    -- (what)
    row.act = ns.Dropdown(host, {
        options = function()
            for n = #row.doOpts, 1, -1 do row.doOpts[n] = nil end
            local _, f = picked()
            for _, d in ipairs(f and AR.Acts(f) or {}) do row.doOpts[#row.doOpts + 1] = { key = d, label = AR.ABIL[d].word } end
            row.doOpts[#row.doOpts + 1] = { key = "strike", label = AR.ABIL.strike.word }
            row.doOpts[#row.doOpts + 1] = { key = "withdraw", label = "Withdraw" }
            return row.doOpts
        end,
        get = function()
            local _, _, r = cur()
            return r and r.d or "none"
        end,
        set = function(v)
            local card, f = cur()
            if not card or not mayRule() then return end
            AR.RuleDo(card, f, AR.RuleAt(i), v)
            AR:Refresh()
        end,
        h = 22, font = 10, minW = 84 })
    -- (whom: only for what goes to one)
    row.to = ns.Dropdown(host, {
        options = function()
            for n = #row.toOpts, 1, -1 do row.toOpts[n] = nil end
            local _, _, r = cur()
            local kind = r and AR.Aims(r.d)
            for _, k in ipairs(kind and AR.TO_LIST[kind] or {}) do row.toOpts[#row.toOpts + 1] = { key = k, label = AR.PICK[k][1] } end
            return row.toOpts
        end,
        get = function()
            local _, _, r = cur()
            return r and AR.PickOf(r) or nil
        end,
        set = function(v)
            local card, f = cur()
            if not card or not mayRule() then return end
            AR.RuleOn(card, f, AR.RuleAt(i), v)
            AR:Refresh()
        end,
        h = 22, font = 10, minW = 92 })
    row.to:SetPoint("LEFT", row.act, "RIGHT", 4, 0)
    -- (one more condition)
    row.plus = ns.Pill(host, "&", function() AR.RuleCondAdd(i) end, { h = 16, pad = 5, minW = 20, font = 9 })
    -- (the x: the rule taken out; dim until pointed at, as the page's own)
    row.x = AR.RuleX(host, function() AR.RuleRemove(i) end)
    AR.RuleRowPlace(row, -y, 0)
    return row
end
-- The page's rules card filled for a card: the rows from where the list is
-- scrolled to, each marked, its conditions' lines under it; and the thumb.
function AR.RulesPaint(p, card, f, pageH)
    local list = AR.RuleList(card, f)
    local n = #list
    if S.rcard ~= card.u then S.rcard, S.rtop, S.rdrag = card.u, 0, nil end
    local topMost = AR.RuleTopMost(list)
    S.rtop = max(0, min(topMost, S.rtop or 0))
    local showN, high = AR.RuleFit(list, S.rtop)
    local host = p.rbox
    local used, j = 0, 0
    for i, row in ipairs(rows) do
        local at = S.rtop + i
        local shown = i <= showN
        local r = shown and list[at] or nil
        local nc = r and #r.c or 0
        AR.RuleRowPlace(row, RULE_Y + used, nc)
        row.on = shown
        row.num:SetShown(shown)
        row.act:SetShown(shown)
        row.to:SetShown(shown and AR.Aims(r.d) ~= nil)
        row.plus:SetShown(shown and nc < AR.RULE_CONDS)
        row.x:SetShown(shown)
        row.grip:SetShown(shown)
        row.zone:SetShown(shown)
        local why
        if shown then
            row.num:SetText(at .. ".")
            if row.act.Refresh then row.act:Refresh() end
            if row.to.Refresh then row.to:Refresh() end
            local okW, got = pcall(AR.RuleRowWarn, row, at, card, f)
            if okW then why = got elseif MinimalUIDB then MinimalUIDB.arenarulefail = tostring(got) end
        end
        for k = 1, nc do
            j = j + 1
            if host.conds and host.conds[j] then AR.RuleCondPlace(host.conds[j], RULE_Y + used + RULE_STEP + (k - 1) * AR.RULE_AND, at, k, r.c[k], why == "dead") end
        end
        -- (a row there is no rule for keeps its place under the others)
        used = used + RULE_STEP + nc * AR.RULE_AND
    end
    for k = j + 1, host.conds and #host.conds or 0 do AR.RuleCondPlace(host.conds[k]) end
    if host.way and host.way.Refresh then host.way:Refresh() end
    if host.thumb then
        local more = showN < n
        host.thumb:SetShown(more)
        if more then
            local track = AR.RULE_ROOM
            local h = max(8, track * showN / n)
            host.thumb:SetHeight(h)
            host.thumb:ClearAllPoints()
            host.thumb:SetPoint("TOPRIGHT", host, "TOPRIGHT", -3, -(RULE_Y + (track - h) * S.rtop / max(1, topMost)))
        end
    end
    -- (the card is as high as its room whatever it holds, and nothing
    -- under it moves: 0.1.1077)
    return n
end

local function count(t)
    local n = 0
    for _ in pairs(t) do n = n + 1 end
    return n
end
-- A fighter's row in words, for a card of the party.
-- What its row means for one of a pack.
function AR.FoeRowWords(f)
    if type(f) ~= "table" then return "" end
    if f.row ~= "back" then return AR.AIM == "weak" and "In front: your cards attack the one of the front row with the least health left." or "In front: your cards attack any of the front row unless a rule says which." end
    return "Behind: only a spell reaches it while one of its pack stands in front."
        .. (AR.Reach(f) and "" or " From there its attacks land three tenths softer.")
end
function AR.RowWords(f)
    if type(f) ~= "table" then return "" end
    if f.row ~= "back" then return "Front row: the enemy's attacks land here." end
    return "Back row: out of reach of the enemy's plain attacks while the front row stands."
        .. (AR.Reach(f) and "" or " It has no reach: from here its own attacks land three tenths softer.")
end
-- The setup as it stands: the party's fighters, the zone, and the foe once
-- it is revealed. WHO IS MET IS NOT KNOWN UNTIL REVEAL IS PRESSED (0.1.992:
-- "i'd rather have the random reveal"; 0.1.994: Reveal and Fight are two
-- presses, AR:Scout and AR:Fight). Until then no foe stands on the board.
-- Revealed, the meeting is kept with the deck (`a.meet`) and stands until
-- it is fought; one whose creatures or zone the book no longer has, or
-- with nobody left to fight it, is let go.
function AR.Setup(a)
    AR.scale = AR.scale or AR.BookScale()
    AR.ladder = AR.ladder or AR.Ladder()
    -- (once a session: which weapons are a caster's, AR.ARCANE)
    pcall(AR.ArmsLore, a)
    -- (once: the first talisman, AR.KIND_VS)
    pcall(AR.CharmGive, a)
    -- (once: the cards of before draw an ability of their own, AR.GIFT)
    do
        local okG, drew, back = pcall(AR.GiftOld, a)
        if okG and plain(drew) and drew > 0 then ns:Print(drew .. (drew == 1 and " card" or " cards") .. " in your deck drew an ability of " .. (drew == 1 and "its" or "their") .. " own.") end
        if okG and plain(back) and back > 0 then ns:Print(back .. (back == 1 and " card that had an ability of its own gave back the one it drew." or " cards that had an ability of their own gave back the one they drew.")) end
    end
    local given = AR.Starter(a, AR.ladder)
    if given > 0 then ns:Print("Your first " .. given .. (given == 1 and " card is" or " cards are") .. " in the deck" .. ((type(AR.START) == "table" and AR.START.random) and "." or ": the weakest creatures you have met.")) end
    pcall(AR.TeamBack, a)
    S.cards, S.party = AR.Party(a, AR.scale)
    if type(a.run) == "table" then
        local okR, errR = pcall(AR.RunParty, a, S.cards, S.party)
        if not okR and MinimalUIDB then MinimalUIDB.arenarunfail = tostring(errR) end
    end
    do
        local okK, rk = pcall(AR.RelicWorn, a)
        S.party.relic = okK and rk or nil
    end
    AR.spots = AR.Spots(S.party)
    AR.lands = AR.lands or AR.Lands(AR.ladder)
    if not AR.byId then
        AR.byId = {}
        for _, f in ipairs(AR.ladder) do AR.byId[f.id] = f end
    end
    S.land, S.boss, S.sig, S.cast = AR.LandOf(a, AR.lands), nil, nil, nil
    if a.meet ~= nil then
        if type(a.meet) == "table" and a.meet.run then
            -- (a mission's: by what is written, AR.RunFoe)
            local okF, foe = pcall(AR.RunFoe, a, a.meet)
            S.boss = (#S.party > 0 and type(a.run) == "table" and okF) and foe or nil
        else
            S.boss = (#S.party > 0 and S.land) and AR.MeetFoe(a.meet, S.land, AR.byId) or nil
        end
        if not S.boss then a.meet = nil end
    end
    AR.foeSpots = AR.Spots(S.boss and S.boss.list or nil)
    -- (what each side's always-on abilities give its cards' stats, as shown)
    pcall(AR.StatBuffs, S.party)
    if S.boss then pcall(function() AR.StatBuffs(AR.FoesOf(S.boss)) end) end
end

-- Everything on the window that follows the state.
function AR:Refresh()
    if not win then return end
    local a = AR.Bank()
    if not a then return end
    local ready, fighting = S.state == "ready", S.state == "fight"
    if ready then
        pcall(AR.ActEnd, true)
        AR.Setup(a)
        for i = 1, AR.PARTY do
            local c, f = cards[i], S.party[i]
            if f then
                -- (the card whose page is open stands raised)
                c.lift = (S.pin ~= nil and S.cards[i].u == S.pin) and 8 or 0
                fillCard(c, f)
                -- (nothing under it: its level is in its badge, its xp on its
                -- page; "Level 2 · 10/60" stood here until 0.1.1082)
                c.under:SetText("")
                c.under:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
            else
                c:Hide()
                c.f, c.card, c.who = nil, nil, nil
                c.under:SetText("")
                if c.model then c.model.wants = nil end
            end
        end
        -- (no place is drawn that nobody stands at: an outline shows only
        -- while a card is carried, AR.DragPaint)
        -- (the enemy's side: its cards put away, and a card face down
        -- there, until a foe is revealed; then the foe on its cards)
        for j = 0, AR.PACK_MAX do
            local c = cards[AR.PARTY + 1 + j]
            c:Hide()
            c.f, c.who = nil, nil
            if c.model then c.model.wants = nil end
            c.under:SetText("")
        end
        if S.boss then AR.Reveal() end
        if not S.land then
            win.line:SetText("")
        elseif #S.party == 0 then
            local fit = 0
            for _, card in ipairs(a.deck) do if AR.Pips(card) > 0 then fit = fit + 1 end end
            win.line:SetText((#a.deck > 0 and fit == 0) and "Your cards are exhausted. Their vigor comes back while you rest at an inn or in a city."
                or "Drag up to five cards from your deck onto the board: the front row takes the enemy's attacks, the back row is out of their reach. A fight costs each a pip of vigor.")
        else
            -- NOTHING OF THE TRIAL FIGHTS IS SHOWN (0.1.952). The player:
            -- "let's remove all the 'test battle results' data and text in
            -- the panel". Gone: this line's "beats it in N of 100 trial
            -- fights", the "N in 100 / trial fights won" right of the boss,
            -- and "falls N in 100" under each card. Asked whether "A win is
            -- worth N xp" should go as well: "Remove it too" (0.1.953), so
            -- with a party up this line says nothing. The trial fights are
            -- still fought (AR.Forecast): what a win is worth is counted
            -- from them, and said after the fight.
            win.line:SetText("")
        end
        win.line:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
        win.partySide.note:SetText(S.land and (#S.party .. " of " .. AR.PARTY) or "")
    end
    AR.PointPips()
    win.empty:SetShown(ready and not S.land)
    win.veil:SetShown(ready and S.land ~= nil and not S.boss)
    win.vs:SetShown((S.land ~= nil or S.boss ~= nil) and S.strip == nil)
    if AR.RoundControls then AR.RoundControls() end
    win.speed:SetShown(S.land ~= nil or S.boss ~= nil)
    if win.turns then
        win.turns:SetShown(S.land ~= nil or S.boss ~= nil)
        if win.turns.Refresh then win.turns:Refresh() end
    end
    -- (the fight is over: nothing is left to ask about)
    if win.leave and S.state ~= "fight" then win.leave:Hide() end
    pcall(AR.SeatsPaint)
    if win.speed.Refresh then win.speed:Refresh() end
    -- the deck: a list, the wheel moves it
    local list = AR.DeckList(a, AR.db and AR.db.deckSort or "found", AR.scale or 1)
    AR.PageFill()
    S.top = max(0, min(max(0, #list - LIST_ROWS), floor(S.top or 0)))
    local seated = {}
    for _, u in ipairs(a.party) do seated[u] = true end
    local short = 0
    for n, b in ipairs(tiles) do
        local card = list[S.top + n]
        b.card = card
        b:SetShown(card ~= nil)
        if card then
            local f = AR.OfCard(card, AR.scale or 1)
            b.f, b.seated = f, seated[card.u] and true or false
            local others = #AR.Copies(a, card)
            local won = AR.Kept(card)
            b.dup, b.dupOf = others > 0 and not won, others > 0 and won
            b.earned:SetShown(won)
            -- (a tier above the lowest names the card in its colour; a card
            -- of the party has its row ringed and its grip in the accent;
            -- a spent one is dim)
            local q = AR.TierOf(card)
            local tc = AR.TierColor(q)
            local pips = AR.Pips(card)
            b.name:SetText(AR.Shown(card) or (f and f.name) or "?")
            local nc = q > 1 and tc or T.text
            b.name:SetTextColor(nc[1], nc[2], nc[3])
            -- (points waiting to be placed: the level in gold with a plus)
            b.lvl:SetText(f and (AR.Owed(card) > 0 and (hex(GOLD) .. "Lv " .. (f.clv or 1) .. "+|r") or ("Lv " .. (f.clv or 1))) or "")
            b.sub:SetText(f and ((AR.AttackBase(f)) .. " / " .. f.hp) or "unknown")
            b:SetAlpha(pips <= 0 and 0.5 or 1)
            setPips(b.pips, pips)
            setSuit(b.suit, f and f.suit or nil)
            AR.RowPaint(b)
        else
            b.f, b.dup, b.dupOf, b.seated = nil, nil, nil, nil
        end
    end
    -- (a fight by hand: the tray's place is the hand of the card that is up)
    local turn = fighting and S.turn or nil
    local okHand, errHand = true, nil
    if turn then
        okHand, errHand = pcall(AR.TurnTray, turn)
        if not okHand and MinimalUIDB then MinimalUIDB.arenaturnfail = tostring(errHand) end
    end
    if not (turn and okHand) and not AR.ArmTray(a) then
        local abils = AR.AbilList(a, S.afilter)
        S.atop = AR.TrayTop(#abils, S.atop, TRAY_COLS, TRAY_ROWS)
        for n, b in ipairs(win.tray.cards) do
            local item = abils[S.atop * TRAY_COLS + n]
            b:SetShown(item ~= nil)
            fillAbilCard(b, item)
            b.opt, b.arm, b.armSlot = nil, nil, nil
            b:SetAlpha(1)
            if b.wait then b.wait:Hide() end
        end
        AR.InvHead(a)
    end
    local th, ty = AR.DeckThumb(#list, S.top, LIST_ROWS, LIST_H)
    win.deckThumb:SetShown(th ~= nil)
    if th then
        win.deckThumb:SetHeight(th)
        win.deckThumb:SetPoint("TOPRIGHT", win.deck, "TOPRIGHT", -1, -ty)
    end
    if win.sort.Refresh then win.sort:Refresh() end
    for _, card in ipairs(a.deck) do if AR.Pips(card) < AR.STAMINA then short = short + 1 end end
    -- (the player's own words for how stamina comes back, while some card
    -- is short of it; green while you are resting)
    win.deckLabel:SetText("YOUR DECK  " .. hex(T.text) .. #a.deck .. "|r"
        .. (short > 0 and ("   " .. (AR.resting == true and (hex(GREEN) .. "resting|r") or "rest to recover")) or ""))
    win.finds:SetText("Cards are found on kills, talks and in groups: " .. a.rolls .. (a.rolls == 1 and " chance" or " chances") .. " so far, " .. a.found .. " found."
        .. (a.luck > 0 and ("  " .. hex(GOLD) .. a.luck .. (a.luck == 1 and " lucky find" or " lucky finds") .. " left.|r") or "")
        .. (a.pts > 0 and ("  " .. hex(GOLD) .. AR.Ico(AR.POINT.icon, GOLD, 10) .. " " .. a.pts .. "|r") or ""))
    local explorer, heroes = AR.FeatLine(a), AR.HeroLine(a)
    if heroes ~= "" then explorer = explorer .. (explorer ~= "" and "   " or "") .. heroes end
    win.feats:SetText(explorer)
    win.featsHit:SetShown(explorer ~= "")
    local beaten = count(a.beaten)
    win.shell:SetSubtitle(a.fights == 0 and "Build a party from your deck and venture into a zone."
        or (a.won .. " of " .. a.fights .. (a.fights == 1 and " fight won" or " fights won") .. (beaten > 0 and (" · " .. beaten .. (beaten == 1 and " boss beaten" or " bosses beaten")) or "")))
    -- the footer
    -- (the explorer's words stand left of the Clear pill while that is there)
    -- (locked in, Flee stands where Clear board stood)
    local locked = AR.Locked(a)
    local canClear = ready and #(S.party or {}) > 0 and not locked
    local canFlee = ready and locked
    -- (in a fight one may leave between rounds, its Flee stands there too:
    -- AR.FleeMidOn)
    AR.FootLeft(canClear and win.clear or canFlee and win.flee or (AR.FleeMidOn() and win.fleeMid) or win.go, canClear, canFlee)
    win.lands:SetShown(ready and S.land ~= nil and not locked)
    if win.lands.Refresh then win.lands:Refresh() end
    if win.level then
        win.level:SetShown(ready and S.land ~= nil and not locked)
        if win.level.Refresh then win.level:Refresh() end
    end
    if win.teams then
        win.teams:SetShown(ready and not locked)
        if win.teams.Refresh then win.teams:Refresh() end
    end
    do
        local okK, errK = pcall(AR.AskSync)
        if not okK and MinimalUIDB then MinimalUIDB.arenaaskfail = tostring(errK) end
        local okD, errD = pcall(AR.DiscardSync)
        if not okD and MinimalUIDB then MinimalUIDB.arenadiscardfail = tostring(errD) end
        local okC, errC = pcall(AR.ClearSync)
        if not okC and MinimalUIDB then MinimalUIDB.arenaclearfail = tostring(errC) end
        local okM, errM = pcall(AR.MergeSync)
        if not okM and MinimalUIDB then MinimalUIDB.arenamergefail = tostring(errM) end
    end
    win.go:SetShown(S.land ~= nil or S.boss ~= nil)
    -- ("Set out" was "Reveal" until 0.1.1107. The player: "let's also change
    -- "Reveal" to something more adventurous. Set Out sounds fine for
    -- everything, really.")
    win.go:SetLabel(ready and (locked and "Fight!" or "Set out") or (fighting and "Skip" or "Continue"))
    win.go:SetEnabled(not ready or #(S.party or {}) > 0)
    win.go:Repaint()
    do
        local okR, errR = pcall(AR.RunSync)
        if not okR and MinimalUIDB then MinimalUIDB.arenarunfail = tostring(errR) end
        -- (and the party's relic: AR.RELICS)
        okR, errR = pcall(AR.RelicSync)
        if not okR and MinimalUIDB then MinimalUIDB.arenarelicfail = tostring(errR) end
        -- (and where the party is, with the menus away: AR.WhereSync)
        okR, errR = pcall(AR.WhereSync)
        if not okR and MinimalUIDB then MinimalUIDB.arenawherefail = tostring(errR) end
        -- (and the end of a fight, put away with it: AR.VICTORY)
        pcall(AR.EndSync)
        -- (and each card's xp on its face: AR.XPLINE)
        pcall(AR.XpLineAll)
    end
end

-- THE BOARD CLEARED (0.1.977). The player: "let's also add a "clear
-- board" option to quickly clear it all". Every card of the party back in
-- the deck, at once; a pill in the window's foot, left of Fight (Claude's
-- place for it: the foot is where the window's actions are), shown while
-- a party stands and no fight is on. True when something was cleared.
function AR:Clear()
    local a = AR.Bank()
    if not a or not win or S.state ~= "ready" or AR.Locked(a) then return false end
    local n = #a.party
    if n == 0 then return false end
    for i = n, 1, -1 do a.party[i] = nil end
    for u in pairs(a.back) do a.back[u] = nil end
    AR.TeamClear(a)
    self:Refresh()
    AR.Sound("unseat")
    win.line:SetText("The board is cleared: " .. n .. (n == 1 and " card is" or " cards are") .. " back in your deck.")
    win.line:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
    return true
end
-- Another party chosen in the menu on the party's side. True when the
-- board changed.
function AR:Team(i)
    local a = AR.Bank()
    if not a or not win or S.state ~= "ready" then return false end
    local n, away = AR.TeamPick(a, i)
    if not n or away == "same" then
        if away == "locked" then AR.Sound("no") end
        return false
    end
    self:Refresh()
    AR.Sound(n > 0 and "seat" or "unseat")
    win.line:SetText((n == 0 and away == 0) and ("Party " .. i .. " is empty: cards put on the board are kept in it.")
        or ("Party " .. i .. "." .. (away > 0 and (" " .. away .. (away == 1 and " card of it is exhausted." or " cards of it are exhausted.")) or "")))
    win.line:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
    return true
end
-- "Flee", the pill left of Fight while a foe is revealed (AR.Escape). True
-- when the party got away.
function AR:Flee(rng)
    local a = AR.Bank()
    if not a or not win then return false end
    local n = AR.Escape(a, rng or AR.Rng(AR.Seed()))
    if not n then return false end
    self:Refresh()
    AR.Sound(n > 0 and "no" or "unseat")
    win.line:SetText(n > 0 and "Fled. Vigor lost." or "Fled.")
    local c = n > 0 and RED or T.textDim
    win.line:SetTextColor(c[1], c[2], c[3])
    return true
end
-- A card right-clicked (in the deck, or on the table): into the party or
-- out of it.
function AR:Toggle(card)
    local a = AR.Bank()
    if not a or S.state ~= "ready" or not card then return end
    local how, why = AR.Seat(a, card.u)
    self:Refresh()
    AR.Sound(how == "in" and "seat" or (how == "out" and "unseat" or "no"))
    if how == "in" and win then
        win.line:SetText((AR.Shown(card) or "That card") .. " stands in the " .. AR.RowOf(a, card.u) .. " row. Drag it to change its place.")
        win.line:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
    end
    if not how and win then
        win.line:SetText(why == "locked" and "Locked in." or why == "spent" and ((AR.Shown(card) or "That card") .. " is exhausted. Its vigor comes back while you rest at an inn or in a city.")
            or "The party is full. Drag this card onto the one it should replace, or right-click one of the party to take it out.")
        win.line:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    end
end
-- DRAG AND DROP (0.1.970). The player: "we should probably add a "drag
-- card" graphic and enable drag and drop. let's do that instead of the
-- checkboxes, and on left-click, open the info panel for the card.
-- drag/drop or right-click adds the card to the board." A row of the deck
-- or a card of the party held and dragged is CARRIED: a small card of it
-- follows the mouse (win.ghost) and the board shows what letting go would
-- give (AR.DragPaint). Let go over a row it joins that row (AR.SeatAt; no
-- room: it goes onto a card of it); a card of
-- the party let go over the deck's side is out; let go anywhere else,
-- nothing. S.drag = { card, seat (it came from, of the party) }.
function AR:DragStart(card, seat)
    local a = AR.Bank()
    if not a or not win or S.state ~= "ready" or type(card) ~= "table" or AR.Find(a, card.u) ~= card then return end
    S.drag = { card = card, seat = seat }
    GameTooltip:Hide()
    if ns.CloseMenu then pcall(ns.CloseMenu) end
    AR.GhostFill(card)
    win.ghost:Show()
    AR.DragPaint()
    AR.Sound("pick")
end
-- How far under the window's top the mouse is, in the window's units;
-- nothing where that can't be read.
function AR.MouseDown()
    if not win or not GetCursorPosition then return nil end
    local ok, down = pcall(function()
        local _, y = GetCursorPosition()
        local k, top = win:GetEffectiveScale(), win:GetTop()
        if not (plain(y) and plain(k) and plain(top)) or k <= 0 then return nil end
        return top - y / k
    end)
    return ok and down or nil
end
-- Where the mouse is, of where a carried card can be let go: a row
-- ("front" or "back") and the turn in it the mouse is nearest to (of the
-- turns the row would have with the card: AR.DropKind), "deck", or nothing.
local ROWS = { "front", "back" }
function AR.DropAt()
    if not win then return nil end
    for _, row in ipairs(ROWS) do
        local z = win.cols[row]
        local ok, over = pcall(z.IsMouseOver, z)
        if ok and over then
            local a, d = AR.Bank(), S.drag
            local kind, count
            if a and d then kind, count = AR.DropKind(a, d.card.u, row) end
            return row, kind and AR.TurnAt(AR.MouseDown(), count) or 1
        end
    end
    -- (the deck's side: its panel, and the tray's under it)
    for _, z in ipairs({ win.deckSide, win.traySide }) do
        local ok, over = pcall(z.IsMouseOver, z)
        if ok and over then return "deck" end
    end
end
-- The board while a card is carried. Over a row, the board shows what
-- letting go there would give (AR.Peek): the row's cards make room, a card
-- of the party stands where it would, and for a card from the deck an
-- OUTLINE marks the place it would take ("Drop it here"), or a wash lies on
-- the card it would send away. A row with nobody in it that could take the
-- card shows a dim outline at its middle, so there is somewhere to aim
-- (Claude's, unasked). At rest the seats have outlines of their own
-- (AR.SeatsPaint), which follow what is shown here. Drawn anew only
-- when the row or the turn under the mouse changes.
function AR.DragPaint()
    if not win then return end
    local d = S.drag
    local at, n
    if d then at, n = AR.DropAt() end
    local key = d and ((at or "none") .. (n or "")) or "off"
    if win.dropKey == key then return end
    win.dropKey = key
    local a = d and AR.Bank() or nil
    AR.peek = (a and (at == "front" or at == "back")) and AR.Peek(a, d.card.u, at, n) or nil
    local peek = AR.peek
    local held = { front = 0, back = 0 }
    for i = 1, AR.PARTY do
        local c, card = cards[i], S.cards and S.cards[i]
        if c and c.f and card then
            place(c)
            local sp = (peek and peek.spots[card.u]) or (AR.spots and AR.spots[i])
            if sp then held[sp.row] = held[sp.row] + 1 end
        end
    end
    for _, row in ipairs(ROWS) do
        local seat = seats[row]
        local hole = peek and peek.hole and peek.hole.row == row and peek.hole or nil
        local open = not hole and a and held[row] == 0 and AR.DropKind(a, d.card.u, row) == "add"
        seat:SetShown((hole or open) and true or false)
        seat.n, seat.of = hole and hole.n or 1, hole and hole.of or 1
        if hole or open then
            local x, y = spotAt(row, hole and hole.n or 1, hole and hole.of or 1)
            seat:ClearAllPoints()
            seat:SetPoint("TOPLEFT", win, "TOPLEFT", x, -y)
            seat.words:SetText(hole and "Drop it here" or seat.idle)
            seat.wash(T.accent[1], T.accent[2], T.accent[3], hole and 0.30 or 0.08)
        end
    end
    -- (the card a carried one would send away)
    local aim
    if peek and peek.aim then
        for i = 1, AR.PARTY do
            if S.cards and S.cards[i] and S.cards[i].u == peek.aim then aim = AR.spots and AR.spots[i] end
        end
    end
    win.aim:SetShown(aim ~= nil)
    if aim then
        local x, y = spotAt(aim.row, aim.n, aim.of)
        win.aim:ClearAllPoints()
        win.aim:SetPoint("TOPLEFT", win, "TOPLEFT", x, -y)
    end
    pcall(AR.SeatsPaint)
end
-- The small card that follows the mouse.
function AR.GhostFill(card)
    local g = win and win.ghost
    if not g then return end
    local f = AR.OfCard(card, AR.scale or 1)
    local tc = AR.TierColor((AR.TierOf(card)))
    g.edge(tc[1], tc[2], tc[3], 0.9)
    g.name:SetText(AR.Shown(card) or (f and f.name) or "?")
    g.name:SetTextColor(tc[1], tc[2], tc[3])
    g.sub:SetText(f and ("Lv " .. (f.clv or 1) .. "  ·  " .. f.atk .. " / " .. f.hp) or "")
end
-- The carried card let go (the mouse's release, however it is heard).
function AR:DragEnd()
    local d = S.drag
    if not d then return end
    local at, n = AR.DropAt()
    S.drag = nil
    if win then
        win.ghost:Hide()
        AR.DragPaint()
    end
    self:Drop(d.card, d.seat, at, n)
end
-- A card let go at `at`, turn `n` (AR.DropAt); `seat` is the seat it was
-- carried from, for a card of the party.
function AR:Drop(card, seat, at, n)
    local a = AR.Bank()
    if not a or not win or S.state ~= "ready" or type(card) ~= "table" or AR.Find(a, card.u) ~= card then return end
    local name = AR.Shown(card) or "That card"
    local how, why, words
    if at == "deck" then
        if not seat then return end -- (from the list onto the list)
        how, why = AR.Unseat(a, card.u)
    elseif at == "front" or at == "back" then
        local r1, r2 = AR.SeatAt(a, card.u, at, n)
        how = r1
        if not r1 then why = r2 end
        if r1 == "in" and r2 then
            local was = AR.Find(a, r2)
            words = name .. " takes the place of " .. ((was and was.n) or "the card that was there") .. "."
        end
    else
        return
    end
    if how == "same" then return end
    self:Refresh()
    AR.Sound(how == "out" and "unseat" or (how and "seat" or "no"))
    if not how then
        words = why == "locked" and "Locked in." or why == "spent" and (name .. " is exhausted. Its vigor comes back while you rest at an inn or in a city.")
            or (why == "full" and "The party is full. Drop this card on the one it should replace.") or nil
    end
    if words then
        win.line:SetText(words)
        local col = how and GREEN or GOLD
        win.line:SetTextColor(col[1], col[2], col[3])
    end
end
-- Which side of the window a card's page hangs on: the left, unless it has
-- no room there (`need` wide) and the right has more. left = the window's
-- left edge from the screen's, right = its right edge, wide = the screen,
-- all in the window's own units; anything not known: the left.
function AR.PageSide(left, right, wide, need)
    if not (plain(left) and plain(right) and plain(wide) and plain(need)) then return "left" end
    if left >= need or left >= wide - right then return "left" end
    return "right"
end
-- The page put on its side (as it is shown, and when the window is let go
-- after a drag).
function AR.PagePlace()
    local p = win and win.page
    if not p then return end
    local side = "left"
    local ok, l, r, sw = pcall(function()
        local k = UIParent:GetEffectiveScale() / win:GetEffectiveScale()
        return win:GetLeft(), win:GetRight(), UIParent:GetWidth() * k
    end)
    if ok then side = AR.PageSide(l, r, sw, PAGE_W + PAGE_GAP) end
    if p.side == side then return end
    p.side = side
    p:ClearAllPoints()
    if side == "left" then p:SetPoint("TOPRIGHT", win, "TOPLEFT", -PAGE_GAP, 0)
    else p:SetPoint("TOPLEFT", win, "TOPRIGHT", PAGE_GAP, 0) end
end
-- WHAT THE BESTIARY KNOWS OF A CARD'S CREATURE, on its page (0.1.1057).
-- The player: "can we have the Notes section pull more from the bestiary?
-- location, occupation, etc?" From the creature's record (yours and what
-- ships with the addon, as the bestiary's own page reads it), a short line
-- each, only where the book has it: what it does for a living (the line
-- under its name, else its roles: Innkeeper, Vendor...), where it was
-- found (the newest places it was spoken to, then the zones it was met in,
-- AR.BOOK.places at most, "and N more"), its family, and how often you
-- killed it and it you. Nothing for a player's card or a creature the book
-- does not hold. Which facts, their order and their words: Claude's.
AR.BOOK = { places = 3 }
function AR.BookNotes(f)
    local out = {}
    local B = ns.Bestiary
    local r = (type(f) == "table" and not f.pc and f.id ~= nil and B and B.view) and B.view(f.id) or nil
    if type(r) ~= "table" then return out end
    local job = str(r.sub) and r.sub or nil
    if not job and type(B.NPC) == "table" and type(B.NPC.Roles) == "function" then
        local words = {}
        local ok, roles = pcall(B.NPC.Roles, r)
        for _, role in ipairs((ok and type(roles) == "table") and roles or {}) do
            if type(role) == "table" and role[1] ~= "talk" and str(role[2]) then words[#words + 1] = role[2] end
        end
        if #words > 0 then job = table.concat(words, ", ") end
    end
    if job then out[#out + 1] = "Occupation: " .. job .. "." end
    local seen, places, more = {}, {}, 0
    local function add(name)
        if not str(name) or seen[name] then return end
        seen[name] = true
        if #places < AR.BOOK.places then places[#places + 1] = name else more = more + 1 end
    end
    if type(r.at) == "table" then
        for i = #r.at, 1, -1 do
            if type(r.at[i]) == "table" then add(r.at[i].s) end
        end
    end
    local zones = {}
    for name in pairs(type(r.z) == "table" and r.z or {}) do
        if str(name) then zones[#zones + 1] = name end
    end
    table.sort(zones)
    for _, name in ipairs(zones) do add(name) end
    if #places > 0 then out[#out + 1] = "Found in: " .. table.concat(places, ", ") .. (more > 0 and (" and " .. more .. " more") or "") .. "." end
    if str(r.f) then out[#out + 1] = "Family: " .. r.f .. "." end
    local k, kd = plain(r.k) and r.k or 0, plain(r.kd) and r.kd or 0
    if k > 0 then out[#out + 1] = "Killed " .. k .. (k == 1 and " time." or " times.") end
    if kd > 0 then out[#out + 1] = "Killed you " .. kd .. (kd == 1 and " time." or " times.") end
    return out
end
-- Everything a card's page says, as plain values (the test reads these):
-- name, q, tier, kind (one dim line: tier, kind, rank, suit), level, xp,
-- share (of the xp to the next level), pips, notes ({ words, colour }),
-- stats (AR.StatLines), owed, abil ({ word, what it does }).
function AR.PageOf(card, k)
    local f = type(card) == "table" and AR.OfCard(card, k) or nil
    if not f then return nil end
    local q, tier = AR.TierOf(card)
    local lv = f.clv or 1
    local top = lv >= tier.cap
    local need = AR.Need(lv)
    local xp = plain(card.xp) and card.xp or 0
    local o = { f = f, card = card, name = AR.Shown(card) or f.name, real = AR.Label(card) and f.name or nil, canName = AR.CanName(card, f), q = q, tier = tier.word, lv = lv, pips = AR.Pips(card), owed = AR.ToPlace(AR.Bank(), card),
        level = top and ("Level " .. lv .. ", the highest for " .. tier.word) or ("Level " .. lv),
        xp = top and "" or (xp .. " of " .. need .. " xp"), share = top and 1 or max(0, min(1, xp / need)),
        stats = AR.StatLines(f, card), tierTip = AR.TierTip(card), abil = {}, notes = {} }
    local parts = { tier.word, f.pc and "Player" or (f.t or (f.folk and "Friend" or "Creature")) }
    -- (a card with a label: the creature it is leads the line, in the
    -- place of the tier's word, which the name's colour and the Tier row
    -- say already; with both the line ran out of the page. Claude's pick.)
    if o.real then parts[1] = o.real end
    if AR.RANK_WORD[f.rank or ""] then parts[#parts + 1] = AR.RANK_WORD[f.rank] end
    if AR.SUIT[f.suit or ""] then parts[#parts + 1] = AR.SUIT[f.suit].word end
    o.kind = table.concat(parts, " · ")
    local function note(words, col) o.notes[#o.notes + 1] = { words, col } end
    if plain(f.wild) then note("Natural " .. AR.ArmPower(f.wild) .. ": " .. AR.ArmWords(f.wild)[1] .. ".", T.textDim) end
    if str(card.z) then note("The signature card of " .. card.z .. ": earned by exploring all of it. Can't be given up.", GOLD) end
    if str(card.h) then note(AR.HeroWords(card), GOLD) end
    for _, words in ipairs(AR.BookNotes(f)) do note(words, T.textDim) end
    -- (NO "IT" OF A CARD HERE, 0.1.1125. The player, with a picture of a
    -- person's page that said "Reach: it attacks from the back row": "can
    -- we assign/know gender on these notes?" Offered: keep what the game
    -- says of a unit's sex as creatures are seen, or notes that need no
    -- pronoun. The player: "Drop the pronoun".)
    note(AR.Reaches(f) and "Reach: attacks from the back row at full strength." or "No reach: from the back row attacks land three tenths softer, spells do not.", T.textDim)
    if o.pips <= 0 then note("Exhausted. Can't fight until rested.", RED) end
    if o.pips < AR.STAMINA then note("Vigor comes back while you rest at an inn or in a city: the next after " .. AR.Span(AR.RestLeft(card)) .. " of rest.", T.textDim) end
    if plain(card.w) and card.w > 0 then note("Fights won: " .. card.w .. ".", T.textDim) end
    if not AR.Kept(card) then
        local n = AR.SpendGives(card)
        note("Spent: " .. n .. (n == 1 and " point" or " points") .. ".", T.textDim)
    end
    -- (`own`: what it knows by itself, apart from what is slotted on it)
    o.own = {}
    for _, d in ipairs(AR.Abilities(f)) do
        o.abil[#o.abil + 1] = { AR.AbilWord((f.slot and f.slot[d]) or AR.OwnShown(card, d)), AR.ABIL[d].long }
        if not (f.slot and f.slot[d]) then o.own[#o.own + 1] = d end
    end
    return o
end
-- The page drawn for the card pinned, or put away: with none pinned, or
-- when the card is gone from the deck or from the bestiary.
function AR.PageFill()
    local p = win and win.page
    if not p then return end
    local a = AR.Bank()
    local card = a and S.pin and AR.Find(a, S.pin) or nil
    local o = card and AR.PageOf(card, AR.scale or 1) or nil
    p.card, p.o = o and card or nil, o
    if p.nameFor and not (o and card.u == p.nameFor and o.canName) then
        if p.nameBox then p.nameBox:ClearFocus() end
        AR.NameShut(p)
    end
    if not o then
        S.pin = nil
        p.who = nil
        if p.model then p.model.wants = nil end
        p:Hide()
        return
    end
    local f = o.f
    local tc = AR.TierColor(o.q)
    p.name:SetText(o.name)
    p.name:SetTextColor(tc[1], tc[2], tc[3])
    p.edge(tc[1], tc[2], tc[3], 0.55)
    p.kind:SetText(o.kind)
    pcall(AR.VsPillsFill, p, f)
    p.level:SetText(o.level)
    p.xp:SetText(o.xp)
    p.xpFill:SetWidth(max(0.5, p.xpW * o.share))
    p.xpFill:SetShown(o.share > 0)
    setPips(p.pips, o.pips)
    p.tierWord:SetText(o.tier)
    p.tierWord:SetTextColor(tc[1], tc[2], tc[3])
    p.tierRow.tip = o.tierTip
    -- (its picture: the creature itself, as on its card; a player's card
    -- has the class's emblem. Asked for again only when the card changes.)
    local who = (f.pc and "p" or "c") .. tostring(f.pc and f.cls or f.id)
    if p.who ~= who then
        p.who = who
        -- (another card: its face)
        AR.FlipOff(p.art)
        p.emblem:Hide()
        if p.model then
            p.model.wants, p.model.down = f.id, false
            if f.pc then
                p.model:Hide()
            else
                p.model:Show()
                pcall(p.model.ClearModel, p.model)
                askModel(p.model, f.id, 1)
            end
        end
        if f.pc and ns.ClassEmblem then
            local ok, file, r, g, b = pcall(ns.ClassEmblem, f.cls)
            if ok and file then
                p.emblem:SetTexture(file)
                p.emblem:SetVertexColor(r or 1, g or 1, b or 1, 0.9)
                p.emblem:Show()
            end
        end
    end
    AR.PointSet(p.owed, o.owed)
    local can = o.owed > 0 and S.state == "ready"
    for i, r in ipairs(p.rows) do
        local l = o.stats[i]
        r:SetShown(l ~= nil)
        r.tip = nil
        if l then
            local st = PAGE_STAT[l[1]]
            r.key, r.comes, r.name = l[1], l[5], l[2]
            r.short:SetText(st and st[1] or l[2])
            if st then
                r.glyph:SetTexture(MEDIA .. st[3])
                r.glyph:SetVertexColor(st[2][1], st[2][2], st[2][3], 1)
            end
            r.num:SetText(tostring(l[3]))
            r.plus:SetText(l[4] > 0 and ("+" .. l[4]) or "")
            r.tip = AR.StatTip(l, st and st[2] or T.text)
            r.add:SetShown(can)
            -- (a question left on another card's point is taken back)
            if S.pointArmed and not (can and p.card and S.pointArmed:sub(1, #tostring(p.card.u) + 1) == tostring(p.card.u) .. ":") then AR.PointArm(nil) end
        end
    end
    -- (its rules: the list, see THE RULES ON THE PAGE; a fault in it is
    -- written down and the rest of the page drawn)
    local okR, errR = pcall(AR.RulesPaint, p, card, f, H)
    if not okR and MinimalUIDB then MinimalUIDB.arenarulefail = tostring(errR) end
    -- (its abilities, as small cards in rows of four: its own first, as
    -- many as there is room for beside its slots; then its slots, an empty
    -- one a plus)
    local held, slotsA = AR.Slotted(card, o.f), AR.AbilSlots(card, o.f)
    local at = 0
    local function place(b)
        b:ClearAllPoints()
        b:SetPoint("TOPLEFT", p.abox, "TOPLEFT", 8 + (at % p.acols) * (AC_W + AC_GAP), -(22 + floor(at / p.acols) * (AC_H + AC_GAP)))
        at = at + 1
    end
    local wsl = AR.ArmFits(o.f) and 1 or 0
    -- (the Attack's card first, where the card's own leave it a place: AR.ATTACK_CARD)
    local roomA = #p.aown - slotsA - wsl
    local atk = (AR.ATTACK_CARD and #o.own < roomA) and 1 or 0
    for i, b in ipairs(p.aown) do
        local d = i <= roomA and ((atk == 1 and i == 1) and AR.ATTACK_CARD.d or o.own[i - atk]) or nil
        local isAtk = d ~= nil and atk == 1 and i == 1
        b:SetShown(d ~= nil)
        b.isAttack = nil
        fillAbilCard(b, d and (isAtk and { d = d } or AR.OwnShown(p.card, d)) or nil, true)
        if isAtk then AR.AttackFace(b, o.f) end
        if d then place(b) end
    end
    for i, b in ipairs(p.aslots) do
        b:SetShown(i <= slotsA)
        fillAbilCard(b, i <= slotsA and held[i] or nil)
        b.arm, b.armSlot = nil, nil
        if i <= slotsA then place(b) end
    end
    AR.ArmSlotFill(p, card, o.f, place)
    AR.PageBackFill(p, o)
    -- (its foot: a card of the party is taken out there, another put in;
    -- an earned card is never spent)
    local seated = false
    for _, u in ipairs(a.party) do if u == card.u then seated = true end end
    p.seat:SetLabel(seated and "Take out of the party" or "Put in the party")
    p.seat:SetShown(not AR.Locked(a))
    p.spend:SetShown(not AR.Kept(card))
    AR.PagePlace()
    p:Show()
end
-- A card's page pinned, or let go: the same card again, or none.
function AR:Pin(card)
    if not win then return end
    local u = type(card) == "table" and card.u or nil
    S.pin = (u and S.pin ~= u) and u or nil
    self:Refresh()
    AR.Sound(S.pin and "seat" or "unseat")
end
-- "Spend this card" on a card's page: what the card can be spent on, as a
-- menu (the addon's one menu, opened upward from the page's foot): its
-- points, an ability it came with, or luck for a card there is another of
-- (AR.SpendChoices). The menu is also the asking twice: a card is gone for
-- good. (Until 0.1.970 a row's right click opened it; that click puts a
-- card in the party now.)
-- A slot of the open page's card clicked: what can go into it. As a rule
-- is, a slot is set between fights, a party locked in or not: it is the
-- FIGHT that locks them ("locked on battle start (not reveal)").
function AR:AbilMenu(i, owner)
    local a = AR.Bank()
    local card, f = picked()
    if not a or not card or not mayRule() then return end
    local opts = AR.AbilChoices(a, card, f, AR.Slotted(card, f)[i])
    if #opts == 0 or type(ns.OpenMenu) ~= "function" then
        win.line:SetText("No ability to slot.")
        win.line:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
        AR.Sound("no")
        return
    end
    ns.OpenMenu(owner, opts, nil, function(key) AR:AbilPick(card, i, key) end, 140, false, false)
end
-- AN ABILITY CARRIED. From the tray or from a slot of the open page, an
-- ability's card is dragged: onto a slot of the page (what is there goes
-- back to the tray; within one card the two change places), onto the page,
-- a card of the board or a row of the deck's list (its first free slot),
-- or back onto the deck's side (out of its slot). Anywhere else: nothing.
-- S.adrag = { item, card (it came from; none: the tray), i (its slot) }.
function AR:AbilDragStart(item, card, i)
    local a = AR.Bank()
    if not a or not win or type(item) ~= "table" then return end
    if S.state ~= "ready" then
        AR.Sound("no")
        return
    end
    S.adrag = { item = item, card = card, i = i }
    GameTooltip:Hide()
    if ns.CloseMenu then pcall(ns.CloseMenu) end
    fillAbilCard(win.aghost, item)
    win.aghost:Show()
    AR.Sound("pick")
end
local function mouseOn(z)
    if not z then return false end
    local ok, on = pcall(z.IsMouseOver, z)
    return ok and on and true or false
end
-- Where the mouse is, of where an ability can be let go: "card", the card
-- and the slot (none: its first free one); "tray"; or nothing.
function AR.AbilDropAt()
    if not win then return nil end
    local p = win.page
    if p and p.card and p:IsShown() then
        for i, b in ipairs(p.aslots) do
            if b:IsShown() and mouseOn(b) then return "card", p.card, i end
        end
        if mouseOn(p) then return "card", p.card end
    end
    for i = 1, AR.PARTY do
        if S.cards[i] and cards[i] and cards[i]:IsShown() and mouseOn(cards[i]) then return "card", S.cards[i] end
    end
    for _, b in ipairs(tiles) do
        if b.card and b:IsShown() and mouseOn(b) then return "card", b.card end
    end
    if mouseOn(win.deckSide) or mouseOn(win.traySide) then return "tray" end
end
function AR:AbilDragEnd()
    if S.wdrag then return AR:ArmDragEnd() end
    local d = S.adrag
    if not d then return end
    S.adrag = nil
    if win then win.aghost:Hide() end
    self:AbilDrop(d.item, d.card, d.i, AR.AbilDropAt())
end
-- An ability let go: `from`, `i` where it was (none: the tray); `kind`,
-- `card`, `at` as AR.AbilDropAt says.
function AR:AbilDrop(item, from, i, kind, card, at)
    local a = AR.Bank()
    if not a or not win or type(item) ~= "table" then return end
    if S.state ~= "ready" then
        AR.Sound("no")
        return
    end
    local got, why
    if kind == "tray" then
        if not from then return end
        if type(from.ab) ~= "table" or from.ab[i] ~= item then return end
        got = AR.AbilTake(a, from, i)
    elseif kind == "card" then
        got, why = AR.AbilGive(a, item, from, i, card, at)
    else
        return
    end
    if got == "same" then return end
    self:Refresh()
    AR.Sound(got and (kind == "tray" and "unseat" or "seat") or "no")
    if not got then
        local words = why == "has" and ((AR.Shown(card) or "That card") .. " knows " .. AR.ABIL[item.d].word .. " already.") or (why == "full" and "No free slot. Drop it on the one it should replace.") or nil
        if words then
            win.line:SetText(words)
            win.line:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
        end
    end
end
-- The filter's choices: all, then each school in its colour, each with
-- how many of it the bank holds. One kept table, written anew at each asking.
local FILTER = {}
function AR.FilterOpts(a)
    if S.inv == "arms" then return AR.ArmFilterOpts(a) end
    local by, n = {}, 0
    if a then by, n = AR.AbilCounts(a) end
    FILTER[1] = FILTER[1] or { key = "all" }
    FILTER[1].label = "All schools  " .. n
    for i, sk in ipairs(AR.SCHOOLS) do
        FILTER[i + 1] = FILTER[i + 1] or { key = sk }
        FILTER[i + 1].label = hex(AR.SCHOOL[sk].color) .. AR.SCHOOL[sk].word .. "|r  " .. (by[sk] or 0)
    end
    return FILTER
end
-- THE TRAY IS THE INVENTORY, ABILITIES AND WEAPONS ITS TABS (0.1.1036).
-- Until now the weapons were the LAST CHOICE of the abilities' filter
-- (0.1.1027), under the heading ABILITIES. The player: "let's do
-- INVENTORY at the bottom of the deck roster instead of ABILITIES, and put
-- ABILITIES and WEAPONS in there as tabs maybe, with filters for each".
-- So the heading is INVENTORY, with two tabs beside it, each with how
-- many it holds (`S.inv`: "arms" the weapons', else the abilities'); the
-- menu at the right is the filter of the tab that is up, and each tab
-- keeps its own (`S.afilter` a school, `S.wfilter` a kind of weapon). The
-- tabs are pills (as the Bestiary's and the Quests' are), the one that is
-- up lit. That the weapons' filter is by KIND (sword, axe...), and every
-- kind listed with its count as the schools are: Claude's.
AR.ARM_FILTER = {}
function AR.ArmFilterOpts(a)
    local F, by, n = AR.ARM_FILTER, {}, 0
    for _, w in ipairs(a and a.arms or {}) do
        if type(w) == "table" and AR.ARM[w.k or ""] then by[w.k], n = (by[w.k] or 0) + 1, n + 1 end
    end
    F[1] = F[1] or { key = "all" }
    F[1].label = "All kinds  " .. n
    for i, k in ipairs(AR.ARMS.order) do
        F[i + 1] = F[i + 1] or { key = k }
        F[i + 1].label = AR.ARM[k].word .. "  " .. (by[k] or 0)
    end
    return F
end
-- (what the menu shows as chosen: the filter of the tab that is up)
function AR.FilterNow()
    if S.inv == "arms" then return S.wfilter or "all" end
    return S.afilter or "all"
end
-- The filter set, of the tab that is up: a school (or a kind of weapon)
-- alone in the tray, from its top; "all": every one.
function AR:AbilFilter(key)
    if S.inv == "arms" then
        if key ~= "all" and not AR.ARM[key or ""] then return end
        S.wfilter = key ~= "all" and key or nil
    else
        if key ~= "all" and not AR.SCHOOL[key or ""] then return end
        S.afilter = key ~= "all" and key or nil
    end
    S.atop = 0
    self:Refresh()
end
-- A tab picked: "arms" the weapons, anything else the abilities.
function AR:InvTab(which)
    which = which == "arms" and "arms" or nil
    if S.inv == which then return end
    S.inv, S.atop = which, 0
    self:Refresh()
end
-- The tray's heading, between fights: the tabs with their counts, the one
-- that is up lit, and the filter.
function AR.InvHead(a)
    local TR = win.tray
    TR.label:SetText("INVENTORY")
    local _, na = AR.AbilCounts(a)
    local nw = #AR.ArmList(a)
    for _, t in ipairs(TR.tabs or {}) do
        local arms = t.key == "arms"
        t.selected = arms == (S.inv == "arms")
        t:SetLabel((arms and "Weapons  " or "Abilities  ") .. (arms and nw or na), 0)
        t:Repaint()
        t:Show()
    end
    TR.filter:SetShown(true)
    if TR.filter.Refresh then TR.filter:Refresh() end
end
-- A right click on an ability in the tray: into the card whose page is open.
function AR:AbilQuick(item)
    local card = picked()
    if not card then
        AR.Sound("no")
        return
    end
    self:AbilDrop(item, nil, nil, "card", card, nil)
end
function AR:AbilPick(card, i, key)
    local a = AR.Bank()
    if not a or not win or S.state ~= "ready" or type(card) ~= "table" or AR.Find(a, card.u) ~= card then return end
    local held = AR.Slotted(card, AR.OfCard(card, 1))[i]
    local got
    if key == "take" then
        got = held and AR.AbilTake(a, card, i)
    else
        local u = tonumber((tostring(key):match("^put:(%d+)$")))
        got = u and AR.AbilPut(a, card, u, held and i or nil)
    end
    if not got then
        AR.Sound("no")
        return
    end
    self:Refresh()
    AR.Sound(key == "take" and "unseat" or "pick")
end
-- THE CARD IS SHOWN AND ASKED ABOUT (0.1.1057). The player: "when
-- spending a card, we need a confirmation popup with the exact card we're
-- spending". Until now a small menu opened from the page's foot, and its
-- line, once clicked, was the giving up. NOW the window is veiled and a box
-- shows the card itself (its own face, as on the table) over three pills:
-- Keep on the left, and on the right what it can be given up for, luck and
-- points (the light one). A click beside the box keeps the card too. The
-- box goes when the fight's state or the page's card changes (AR.AskSync,
-- at every Refresh). Where the box can't be made (`arenaaskfail`) the menu
-- of before opens, so a card can still be spent. The look: Claude's.
-- "EXHAUSTED", AND THE BOX SAYS WHAT HAPPENS (0.1.1133). The player, of a
-- card out of vigor being called "spent" on the fight's line while Spend
-- is the giving up of a card: "rename "spent" in the fight line so it
-- isn't confused with Spend. use "exhausted" or whatever the standard card
-- game term is for it." So a card with no vigor is EXHAUSTED everywhere it
-- is said, and "spent" is left to a card given up. (A card that falls now
-- only "falls": whether it is exhausted is known at the fight's end.) And,
-- with a picture of this box: "let's put a short blurb description on this
-- panel that says specifically that the card will be destroyed permanently
-- and what you'll received (what Lucky Find means (it doesn't say Offer
-- anywhere) and what the 1 point is) and change "Keep" to "Cancel"". The
-- words (AR.AskSays) are Claude's; `note`: the room they have, nil: none.
AR.ASK = { w = 300, pad = 14, k = 0.8, veil = 0.72, head = 34, foot = 48, note = 74, noteGap = 8 }
-- What the box says under the card: that it is gone, and what each pill
-- gives.
function AR.AskSays(a, card)
    if type(card) ~= "table" then return "" end
    local n, luck = AR.SpendGives(card), (select(2, AR.TierOf(card))).luck
    local w, d = hex(T.text), hex(T.textDim)
    local s = hex(RED) .. "The card is destroyed permanently.|r"
    s = s .. "\n" .. w .. luck .. (luck == 1 and " lucky find" or " lucky finds") .. "|r" .. d .. ": the next " .. luck .. (luck == 1 and " card" or " cards") .. " you find roll quality twice and keep the better.|r"
    s = s .. "\n" .. w .. n .. (n == 1 and " point" or " points") .. "|r" .. d .. ": " .. (n == 1 and "a stat point" or "stat points") .. " to place on any card."
        .. ((type(a) == "table" and AR.Twin(a, card)) and (" Its xp goes to another " .. AR.NameOf(card, AR.scale or 1) .. ".") or "") .. "|r"
    return s
end
function AR.AskMake()
    local K = AR.ASK
    local k = CreateFrame("Button", nil, win)
    k:SetAllPoints(win)
    k:SetFrameStrata("DIALOG")
    k:SetFrameLevel(win:GetFrameLevel() + 60)
    k.veil = ns.RoundedRect(k, 0, 1, 11, 0, 0, 0, K.veil)
    k:SetScript("OnClick", function() AR.AskOff(true) end)
    k:SetScript("OnHide", function() k.of = nil end)
    local box = CreateFrame("Frame", nil, k)
    box:SetSize(K.w, K.head + CH * K.k + (K.note and (K.noteGap + K.note) or 0) + K.foot)
    box:SetPoint("CENTER", k, "CENTER", 0, 0)
    box:SetFrameLevel(k:GetFrameLevel() + 2)
    if box.EnableMouse then box:EnableMouse(true) end
    AR.PanelSkin(box)
    k.box = box
    k.title = text(box, 12, true)
    k.title:SetPoint("TOP", box, "TOP", 0, -K.pad)
    k.title:SetText("Spend this card?")
    -- (its place and size before its creature is asked for: see fanPut)
    k.card = makeCard(0, box)
    k.card:SetScale(K.k)
    k.card:SetPoint("TOP", box, "TOP", 0, -K.head / K.k)
    k.pills = {}
    if K.note then
        k.note = text(box, 10, false, T.textDim)
        k.note:SetPoint("TOPLEFT", box, "TOPLEFT", K.pad, -(K.head + CH * K.k + K.noteGap))
        k.note:SetWidth(K.w - K.pad * 2)
        k.note:SetJustifyH("LEFT")
        k.note:SetJustifyV("TOP")
        k.note:SetWordWrap(true)
        if k.note.SetSpacing then k.note:SetSpacing(3) end
    end
    k.keep = ns.Pill(box, "Cancel", function() AR.AskOff(true) end, { h = 22, pad = 12, font = 10 })
    k.keep:SetPoint("BOTTOMLEFT", box, "BOTTOMLEFT", K.pad, K.pad)
    k.pills.pts = ns.Pill(box, "", function() AR:AskPick("pts") end, { h = 22, pad = 12, font = 10, primary = true })
    k.pills.pts:SetPoint("BOTTOMRIGHT", box, "BOTTOMRIGHT", -K.pad, K.pad)
    k.pills.luck = ns.Pill(box, "", function() AR:AskPick("luck") end, { h = 22, pad = 12, font = 10 })
    k.pills.luck:SetPoint("RIGHT", k.pills.pts, "LEFT", -6, 0)
    k:Hide()
    return k
end
-- The pills say what the card gives now.
function AR.AskFill()
    local k = win and win.ask
    if not k or not k.of then return end
    local by = {}
    for _, o in ipairs(k.opts or {}) do by[o.key] = o end
    for key, b in pairs(k.pills) do
        if by[key] then b:SetLabel(by[key].face or by[key].label) end
    end
    if k.note then
        local ok, says = pcall(AR.AskSays, AR.Bank(), k.of)
        k.note:SetText(ok and says or "")
    end
end
-- The box shown for `card` with what it can be given up for; false where
-- it can't be.
function AR.AskShow(card, opts)
    if not win then return false end
    if win.ask == nil then
        local ok, got = pcall(AR.AskMake)
        win.ask = (ok and got) or false
        if not win.ask and MinimalUIDB then MinimalUIDB.arenaaskfail = tostring(got) end
    end
    local k = win.ask
    if not k then return false end
    local ok, f = pcall(AR.OfCard, card, AR.scale or 1)
    if not (ok and type(f) == "table") then return false end
    k:Show()
    local okF, err = pcall(fillCard, k.card, f)
    if not okF then
        k:Hide()
        if MinimalUIDB then MinimalUIDB.arenaaskfail = tostring(err) end
        return false
    end
    k.of, k.opts = card, opts
    AR.AskFill()
    return true
end
-- The box put away (`heard`: by the player's hand, the card kept).
function AR.AskOff(heard)
    local k = win and win.ask
    if not k then return end
    local was = k.of ~= nil
    k.of = nil
    k:Hide()
    if heard and was then AR.Sound("unseat") end
end
-- At every Refresh: the box stays only for the card whose page is open,
-- between fights, and says what that card gives now.
function AR.AskSync()
    local k = win and win.ask
    if not k then return end
    local card = k.of
    if not card then
        if k:IsShown() then k:Hide() end
        return
    end
    local a = AR.Bank()
    if not a or S.state ~= "ready" or S.pin ~= card.u then return AR.AskOff() end
    -- (a card no longer in the deck gives nothing, and so has no box)
    k.opts = AR.SpendChoices(a, card, AR.scale or 1)
    if #k.opts == 0 then return AR.AskOff() end
    AR.AskFill()
end
-- A pill of the box: the box goes, then the card is given up for that
-- (with no box up there is no card, and nothing is).
function AR:AskPick(key)
    local k = win and win.ask
    local card = k and k.of or nil
    AR.AskOff()
    AR:Spending(card, key)
end
function AR:SpendMenu(card, owner)
    local a = AR.Bank()
    if not a or not win or S.state ~= "ready" or type(card) ~= "table" or AR.Find(a, card.u) ~= card then return end
    local opts = AR.SpendChoices(a, card, AR.scale or 1)
    if #opts == 0 then
        win.line:SetText(AR.Kept(card) and "An earned card can't be given up." or "Locked in.")
        win.line:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
        AR.Sound("no")
        return
    end
    if AR.AskShow(card, opts) then
        AR.Sound("pick")
    elseif type(ns.OpenMenu) == "function" then
        ns.OpenMenu(owner, opts, nil, function(key) AR:Spending(card, key) end, 200, false, true)
    end
end
-- WHAT CAN'T BE TAKEN BACK IS ASKED TWICE (0.1.1117; `AR.SURE = nil`: at
-- once, as before). The player: "let's confirm adding a stat point since
-- we can't undo it and it's permanent (apply this to pretty much any
-- permanent action i'd say)". WHAT IS FOR GOOD HERE, and how each is
-- asked: a card spent or offered (a box with what it gives: was so), an
-- ability or a weapon discarded (a box: was so), a merge ("Click again":
-- was so), a mission left (twice: was so); and the two that were done at
-- a click: A POINT PLACED (the plus turns into "Sure?", a second click
-- places it, moving off it takes the question back) and A WEAPON WORN FOR
-- THE FIRST TIME, which makes it that card's (AR.BIND: the line says so,
-- and doing it again does it). CLAUDE'S: the way of each, after the merge's.
AR.SURE = { point = true, bind = true }
function AR.PointArm(id)
    S.pointArmed = id or nil
    local p = win and win.page
    for _, r in ipairs(p and p.rows or {}) do
        if r.add then
            local on = id ~= nil and p.card ~= nil and r.key ~= nil and id == tostring(p.card.u) .. ":" .. r.key
            r.add.primary = on or nil
            r.add:SetLabel(on and "Sure?" or "+")
            if r.add.Repaint then r.add:Repaint() end
        end
    end
end
function AR:PointAsk(card, key)
    local a = AR.Bank()
    if not (AR.SURE and AR.SURE.point) or not a or not win or S.state ~= "ready" or type(card) ~= "table" or not AR.STAT[key or ""] or AR.ToPlace(a, card) < 1 then
        return self:Spending(card, "put:" .. tostring(key))
    end
    local id = tostring(card.u) .. ":" .. key
    if S.pointArmed ~= id then
        AR.PointArm(id)
        win.line:SetText(AR.STAT[key].word .. " +1 can't be taken back.")
        win.line:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
        AR.Sound("pick")
        return
    end
    AR.PointArm(nil)
    return self:Spending(card, "put:" .. key)
end
-- A line of that menu picked: the card is given up, and it is said what
-- for.
function AR:Spending(card, key)
    local a = AR.Bank()
    if not a or not win or S.state ~= "ready" or type(card) ~= "table" or AR.Find(a, card.u) ~= card then return end
    local name = AR.Shown(card) or "The card"
    local words, sound
    local put = tostring(key):match("^put:(%a+)$")
    if put then
        -- (a point placed, with the plus under a stat's tile on the page)
        local got, left = AR.Place(a, card.u, put)
        if not got then return end
        self:Refresh()
        win.line:SetText(name .. ": a point of " .. AR.STAT[put].word .. "." .. (left > 0 and (" " .. left .. " more to place.") or ""))
        win.line:SetTextColor(GREEN[1], GREEN[2], GREEN[3])
        AR.Sound("fold")
        return
    end
    if key == "luck" then
        if not AR.Offer(a, card.u) then return end
        words = name .. " is offered. Your next " .. a.luck .. (a.luck == 1 and " find rolls" or " finds roll") .. " for a tier twice and keep the better."
        sound = "fold"
    elseif key == "pts" then
        local other = AR.Twin(a, card) and AR.NameOf(card, AR.scale or 1) or nil
        local got, twin, xp, rose = AR.Spend(a, card.u)
        if not got then return end
        words = name .. " is spent: " .. got .. (got == 1 and " point" or " points") .. " to place."
            .. (twin and (" Another " .. (other or "card") .. " gets " .. xp .. " xp" .. (rose > 0 and (" and rises " .. rose .. (rose == 1 and " level." or " levels.")) or ".")) or "")
        sound = rose > 0 and "level" or "fold"
    else
        return
    end
    self:Refresh()
    win.line:SetText(words)
    win.line:SetTextColor(GREEN[1], GREEN[2], GREEN[3])
    AR.Sound(sound)
end
-- A card on the table clicked: its page opens, with its rules (again: the
-- page is put away).
-- (in a fight and after it too, 0.1.1152; the player: "left-clicking a
-- card in combat right now doesn't do anything; let's make it so that the
-- card panel still opens, please". What the page can change is held by its
-- own rules: a rule, a slot and a point are set between fights.)
function AR:Pick(i)
    if i > AR.PARTY or not (S.party and S.party[i]) then return end
    local card = S.cards and S.cards[i]
    if not card then return end
    S.pin = S.pin ~= card.u and card.u or nil
    self:Refresh()
    AR.Sound("pick")
end
-- Another zone chosen in the menu over the boss's side, kept with the deck.
function AR:Land(name)
    local a = AR.Bank()
    if not a or S.state ~= "ready" then return end
    -- (a name that is no zone of the book, or the zone that is up: nothing
    -- changes, which is heard)
    local to
    for _, z in ipairs(AR.lands or {}) do
        if z.name == name then to = z end
    end
    local moved = to ~= nil and to ~= S.land and not AR.Locked(a)
    if moved then a.land, a.lvl = name, nil end
    self:Refresh()
    AR.Sound(moved and "boss" or "no")
end
-- THE LEVEL A ZONE IS FOUGHT AT IS A CHOICE (0.1.1072). The player, of a
-- built party winning nine fights in ten: "that seems iffy, but i guess we
-- can go up to a higher leveled zone". It could not: a zone held what is
-- met to the party's own level, the three zones of a party of level 2 all
-- reach down to it, and the next one began at 6, where nothing is won
-- (measured, dist/ARENA.md: one level up a built party wins three in four,
-- two up two in five, three up none). The player then: "i'm open to
-- adding a level choice if we can't make it more organic ... can we split
-- zones up a bit? do we have data enough in the bestiary to have subzones"
-- (the book keeps a creature's zone and nothing finer: none yet, they are
-- written down from this version on), and "Do both". So: a second menu
-- beside the zone's; kept with the deck (`a.lvl`; nil = the party's own,
-- which rises with it), forgotten when another zone is chosen.
-- EVERY LEVEL OF THE ZONE (0.1.1074). It began at the party's own level
-- (Claude's: "nobody asked for easier fights"). The player: "does this
-- mean it doesn't DEFAULT to lower than my level? or that i can never
-- select it at all? what if i get a new card i need to level up?", and
-- "extend the list down to the zone's lowest level". So the list is the
-- zone's levels, the party's own marked; a level chosen stands until
-- another is, also once the party has risen past it (it may have been
-- chosen for being lower). A win pays by how unlikely it was (AR.XpFor),
-- so an easy level pays little.
function AR.LevelNow(a, zone, party)
    if type(zone) ~= "table" then return nil end
    return AR.MeetLevel(zone, AR.PartyLevel(party), type(a) == "table" and a.lvl or nil)
end
function AR:Level(l)
    local a = AR.Bank()
    if not a or S.state ~= "ready" then return end
    local z, moved = S.land, false
    if z and plain(l) and not AR.Locked(a) then
        local own = AR.MeetLevel(z, AR.PartyLevel(S.party))
        if l >= z.lo and l <= z.hi and l ~= AR.LevelNow(a, z, S.party) then
            a.lvl, moved = l ~= own and l or nil, true
        end
    end
    self:Refresh()
    AR.Sound(moved and "boss" or "no")
end
-- A LEVEL'S LINE IN THE COLOUR OF HOW HARD IT IS (0.1.1111). The menu marked
-- the party's own level with the word "party"; the player, with a picture
-- of it: "what does "Level 2 party" mean? none of the other choices say
-- "party"", and then: "let's use font color instead. just like we use
-- quest level font, enemy level font, etc". The game's five colours, then
-- (its own table QuestDifficultyColors where it has one): red, orange,
-- yellow, green, grey. BY WHAT, though: the game's rule goes by levels
-- apart (red from 5 over, orange from 3, yellow down to 4 under), and
-- MEASURED HERE a level is far more than that: a plain party of level 5
-- won 0 fights in 120 one level up, 8 in 100 at its own and 99 in 100 one
-- under; and what a party can do is its tiers, abilities, weapons and
-- rules as much as its level (level 2: 7 in 100 plain, 83 in 100 a tier
-- better). So a line is coloured by THE FIGHTS THIS PARTY WINS THERE
-- (Claude's, against the letter of "just like"): `meets` meetings drawn
-- for that level as Set out draws them (the same each time: the dice are
-- seeded by the level), each fought `sims` times unseen; the share won
-- under `steps`' first number is that colour, the rest grey. Worked out
-- when the menu is OPENED, kept while the party is the same (AR.OddsKey);
-- from the party's level upward until `stop` levels running were never
-- won (the rest red), downward until `stop` were always won (the rest
-- grey), `most` levels at most. AR.ODDS = nil is the word "party" again.
AR.ODDS = { meets = 3, sims = 8, stop = 2, most = 9,
    steps = { { 0.10, "impossible", { 1, 0.1, 0.1 } }, { 0.40, "verydifficult", { 1, 0.5, 0.25 } }, { 0.80, "difficult", { 1, 0.82, 0 } }, { 0.97, "standard", { 0.25, 0.75, 0.25 } } },
    last = { "trivial", { 0.5, 0.5, 0.5 } } }
-- The colour for a share `p` of fights won, and the game's name for it.
function AR.OddsColor(p)
    local O = AR.ODDS
    if not O or not plain(p) then return nil end
    local key, c = O.last[1], O.last[2]
    for _, s in ipairs(O.steps) do
        if p < s[1] then
            key, c = s[2], s[3]
            break
        end
    end
    local g = type(QuestDifficultyColors) == "table" and QuestDifficultyColors[key] or nil
    if type(g) == "table" and plain(g.r) and plain(g.g) and plain(g.b) then return { g.r, g.g, g.b }, key end
    return c, key
end
-- The share of fights `party` wins against what zone `z` has at level `L`;
-- nothing where nothing can be met.
function AR.OddsAt(z, party, L)
    local O = AR.ODDS
    if not O or type(z) ~= "table" or type(party) ~= "table" or #party == 0 or not plain(L) then return nil end
    local rng, won, n = AR.Rng(977 + L * 131), 0, 0
    for k = 1, O.meets do
        local meet = AR.Meet(z, L, rng, AR.ladder, L)
        local foe = meet and AR.MeetFoe(meet, z, AR.byId) or nil
        if foe then
            local f = AR.Forecast(party, foe, 31 + L * 17 + k, O.sims)
            won, n = won + (type(f) == "table" and plain(f.win) and f.win or 0), n + 1
        end
    end
    return n > 0 and won / n or nil
end
-- What the shares are kept under: the zone and everything of the party
-- that a fight goes by.
function AR.OddsKey(z, party)
    local parts = { tostring(z.name), tostring(z.lo), tostring(z.hi), tostring(party.relic) }
    for _, f in ipairs(party) do
        parts[#parts + 1] = tostring(f.u) .. "/" .. tostring(f.hp) .. "/" .. tostring(f.atk) .. "/" .. tostring(f.spell) .. (f.row == "back" and "/b" or "")
        for _, d in ipairs(AR.Abilities(f) or {}) do parts[#parts + 1] = d .. tostring(type(f.alv) == "table" and f.alv[d] or "") end
        for _, r in ipairs(f.rules or {}) do parts[#parts + 1] = AR.RuleKey(r) end
        if type(f.arm) == "table" then parts[#parts + 1] = tostring(f.arm.u or f.arm.k) end
    end
    return table.concat(parts, ",")
end
-- The shares for every level of `z`, { [level] = share }: what is kept
-- for this party, or (`work`) worked out now. `own`: the party's level
-- there.
function AR.OddsFor(z, party, own, work)
    local O = AR.ODDS
    if not O or type(z) ~= "table" or not plain(z.lo) or not plain(z.hi) or type(party) ~= "table" or #party == 0 then return nil end
    local key = AR.OddsKey(z, party)
    if S.odds and S.odds.key == key then return S.odds.by end
    if not work then return nil end
    local by, did = {}, 0
    own = max(z.lo, min(z.hi, plain(own) and floor(own + 0.5) or z.lo))
    local lost = 0
    for L = own, z.hi do
        if lost >= O.stop then
            by[L] = 0
        elseif did < O.most then
            by[L], did = AR.OddsAt(z, party, L), did + 1
            lost = by[L] == 0 and lost + 1 or 0
        end
    end
    local sure = 0
    for L = own - 1, z.lo, -1 do
        if sure >= O.stop then
            by[L] = 1
        elseif did < O.most then
            by[L], did = AR.OddsAt(z, party, L), did + 1
            sure = by[L] == 1 and sure + 1 or 0
        end
    end
    S.odds = { key = key, by = by, did = did }
    return by
end
-- (the menu: after the zone's, whatever that one's width)
function AR.LevelMake(w)
    w.levelOpts = {}
    w.level = ns.Dropdown(w, {
        options = function()
            local o, z = w.levelOpts, S.land
            for n = #o, 1, -1 do o[n] = nil end
            if z then
                local own = AR.MeetLevel(z, AR.PartyLevel(S.party))
                -- (what this party wins at each level: worked out as the
                -- menu opens, AR.OddsFor)
                local okO, by = pcall(AR.OddsFor, z, S.party, own, w.levelAsk)
                if not okO then
                    if MinimalUIDB then MinimalUIDB.arenaoddsfail = tostring(by) end
                    by = nil
                end
                for l = z.lo, z.hi do
                    o[#o + 1] = { key = l, label = "Level " .. l .. ((not AR.ODDS and l == own) and "  party" or ""), face = "Lv " .. l, color = type(by) == "table" and AR.OddsColor(by[l]) or nil }
                end
            end
            return o
        end,
        get = function() return AR.LevelNow(AR.Bank(), S.land, S.party) end,
        set = function(key) AR:Level(key) end,
        h = 16, font = 9, minW = 40, menuW = 80,
    })
    w.level:SetPoint("LEFT", w.lands, "RIGHT", 6, 0)
    w.level:SetFrameLevel(w:GetFrameLevel() + 3)
    -- (only a click on it is worth the working out: the button's own
    -- redraw asks for the same lines)
    local click = w.level:GetScript("OnClick")
    if type(click) == "function" then
        w.level:SetScript("OnClick", function(self, ...)
            w.levelAsk = true
            local ok, err = pcall(click, self, ...)
            w.levelAsk = nil
            if not ok then error(err, 0) end
        end)
    end
    return w.level
end
-- The enemy's side turned up: the foe revealed stands where the card face
-- down was (a pack's cards in its two rows, or one alone on the boss's
-- card). The board's drawing puts the side's cards away first, so only
-- who is there is filled.
function AR.Reveal()
    local pack = S.boss and S.boss.list
    if pack then
        for j = 1, AR.PACK_MAX do
            local c = cards[AR.PARTY + 1 + j]
            if pack[j] then
                c.lift = 0
                fillCard(c, pack[j])
            end
        end
    elseif S.boss then
        local bc = cards[AR.PARTY + 1]
        bc.lift = 0
        fillCard(bc, S.boss)
    end
end
-- "Reveal": the dice, thrown once: who the party meets in the zone that is
-- up, at its own level. From here the party is locked in (AR.Locked) until
-- the fight is fought. True when someone was met.
function AR:Scout()
    local a = AR.Bank()
    if S.state ~= "ready" or not (a and S.land and S.party and #S.party > 0) or AR.Locked(a) then return false end
    local meet = AR.Meet(S.land, AR.PartyLevel(S.party), AR.Rng(AR.Seed()), AR.ladder, a.lvl)
    if not AR.MeetFoe(meet, S.land, AR.byId) then return false end
    a.meet = meet
    self:Refresh()
    AR.Sound("boss")
    return true
end
-- TURNS BY HAND, AT THE TABLE (0.1.1020; the engine's part is AR.Battle's
-- `choose`). The player: "can we make this turn-based instead of what it is
-- now? maybe that'll help with the "i have no idea what's happening" part."
-- Until now a fight was worked out whole the moment it began and then
-- shown. Now it is FOUGHT WHILE IT IS SHOWN: the engine runs in a coroutine
-- of its own and stops whenever a card of the party is up; the table shows
-- what has happened so far, then lays that card's choices out and waits.
--   THE HAND: in the tray's place under the deck, as the small ability
--     cards the tray shows: Strike, everything the card has (what can't be
--     used now dimmed, with the turns it still cools), Withdraw. The card
--     whose turn it is stands raised, and its name heads the tray.
--   WHAT ITS RULES WOULD DO is chosen from the start, edged gold, with its
--     target marked: the rules are the suggestion now, not the decision.
--   A CLICK on a choice takes it; where there are several it could be for,
--     they are rimmed on the board (red an enemy, green one of yours, the
--     marked one bright) and a click on one does it. A click on the choice
--     again does it for the marked one. Withdraw always asks twice.
--   THE MENU over the speed's: "By hand" or "By rules" (AR.TURN_WAYS, kept
--     in the settings; a choice among ways, so a dropdown). By rules the
--     fight is what it was. It takes at once in a fight: the rules finish
--     it. "Skip" does the same for the fight in hand.
-- A fight is settled (xp, vigor, the meeting let go) when its last blow is
-- worked out, which by hand is when you have made your last choice. Until
-- then the party stays locked in with its foe: closing the window lets the
-- rules finish it, and after a reload the same foe waits with the same
-- dice (`a.meet.seed`), so leaving is no way to throw them again.
-- All of how it looks, the clicks and the words are Claude's.
AR.TURNS = "rules"
AR.TURN_WAYS = { { key = "hand", label = "By hand" }, { key = "rules", label = "By rules" } }
AR.HAND = { dim = 0.32, rim = 4, faint = 0.4, marks = { strike = "micro_wpn_sword", withdraw = "micro_flight" } }
function AR.ByHand()
    return ((AR.db and AR.db.turns) or AR.TURNS) ~= "rules"
end
-- The fight goes on until it asks again (`S.live.ask`) or is over: then it
-- is settled. A fault in it is written down and the fight fought out by
-- the rules from the top, with the same dice.
function AR.LiveRun(d, t, al)
    local L = S.live
    if not L or L.done then return false end
    L.ask, L.wait = nil, nil
    local ok, got = coroutine.resume(L.co, d, t, al)
    if ok and coroutine.status(L.co) == "suspended" and type(got) == "table" and got.menu then
        L.ask = got
        return true
    end
    -- (a round is fought and the next waits: AR.FLEE_MID)
    if ok and coroutine.status(L.co) == "suspended" and type(got) == "table" and got.round then
        L.wait = got
        return true
    end
    if not ok or type(got) ~= "table" or type(got.events) ~= "table" then
        if MinimalUIDB then MinimalUIDB.arenaturnfail = tostring(got) end
        got = AR.Battle(S.party, S.boss, AR.Rng(L.seed), true)
        if L.shown then
            for _, e in ipairs(got.events) do pcall(AR.Step, e, true) end
            S.at = #got.events + 1
        end
    end
    L.done = true
    S.result = got
    -- (a mission's fights cost no vigor of their own: its toll is paid as
    -- each zone begins)
    local onRun = type(L.a.run) == "table"
    local pips = onRun and AR.RunPips(S.cards) or nil
    S.xp, S.rose, S.spent, S.grew = AR.Settle(L.a, S.cards, S.boss, got, S.cast and S.cast.win or 0.5)
    -- (and the fight is written down: AR.RECORD; a fault costs the record)
    if AR.RECORD then
        local okL, errL = pcall(function()
            local run = type(L.a.run) == "table" and L.a.run or nil
            AR.RecordKeep(AR.RecordOf(S.party, S.boss, got, { meet = L.a.meet, cast = S.cast and S.cast.win or nil, hand = AR.ByHand(),
                run = run and run.zi or nil, step = run and run.step or nil, relic = type(S.party) == "table" and S.party.relic or nil }))
        end)
        if not okL and MinimalUIDB then MinimalUIDB.arenalogfail = tostring(errL) end
    end
    if AR.TRACE then pcall(AR.TraceKeep, got) end
    if onRun then
        AR.RunPips(S.cards, pips)
        S.spent, S.found = {}, nil
        -- (what the mission makes of it; told when the fight is over on the
        -- table, AR:Finish. No ability is found on a mission.)
        local okR, told = pcall(AR.RunAfter, L.a, S.cards, S.party, got, AR.Rng((plain(L.seed) and L.seed or 0) + 7))
        S.ran = okR and told or nil
        if not okR and MinimalUIDB then MinimalUIDB.arenarunfail = tostring(told) end
    else
        -- (a win's own throw for an ability; told when the fight is over on
        -- the table, AR:Finish)
        local okW, item = pcall(AR.WinFind, L.a, got, S.cast and S.cast.win or 0.5)
        S.found = okW and item or nil
    end
    L.a.meet = nil
    return true
end
function AR.LiveStart(a, seed)
    local L = { ev = {}, a = a, seed = seed }
    S.live, S.turn = L, nil
    S.result = { events = L.ev, fell = {}, left = {}, live = true }
    S.xp, S.rose, S.spent, S.grew = 0, {}, {}, {}
    S.found = nil
    local party, boss, dice = S.party, S.boss, AR.Rng(seed)
    L.co = coroutine.create(function()
        return AR.Battle(party, boss, dice, L.ev, function(i, menu, def)
            if L.rest or not AR.ByHand() then return def.d, def.t, def.al end
            return coroutine.yield({ a = i, menu = menu, def = def })
        end, function(round)
            -- (by rules, off a mission: a round at a time, AR.FLEE_MID)
            if not AR.FLEE_MID or L.rest or AR.ByHand() or type(a.run) == "table" then return false end
            return coroutine.yield({ round = round }) == "flee"
        end)
    end)
    return AR.LiveRun()
end
-- The rules finish the fight in hand. True when there was one to finish.
function AR.LiveRest()
    local L = S.live
    if not L or L.done then return false end
    L.rest = true
    local q = L.ask
    if S.turn then S.turn.done = true end
    pcall(AR.TurnPaint)
    AR.LiveRun(q and q.def.d, q and q.def.t, q and q.def.al)
    return true
end
-- What the hand shows for a question, in order: Strike, what can be done
-- now, what cannot, Withdraw. { o = the engine's choice, item = what its
-- small card is drawn from (the ability slotted, where it is one: its
-- level and its line) }.
function AR.TurnList(q)
    local f = S.party and S.party[q.a]
    local list, late, last = {}, {}, nil
    for _, o in ipairs(q.menu) do
        local row = { o = o, item = (f and f.slot and f.slot[o.d]) or (f and AR.OwnItem(f.card, o.d)) or { d = o.d } }
        if o.d == "withdraw" then last = row
        elseif o.d == "strike" or o.ok then list[#list + 1] = row
        else late[#late + 1] = row end
    end
    for _, row in ipairs(late) do list[#list + 1] = row end
    list[#list + 1] = last
    return list
end
-- Who a choice is for when nobody has been clicked: the one the rules
-- found, where it can be for them; else the first it can be for.
function AR.TurnMark(turn, row)
    local o, def = row and row.o, turn.q.def
    if not o then return nil, nil end
    local t, al
    for _, i in ipairs(o.foes or {}) do
        if i == def.t then t = i end
    end
    for _, i in ipairs(o.allies or {}) do
        if i == def.al then al = i end
    end
    return t or (o.foes and o.foes[1]) or nil, al or (o.allies and o.allies[1]) or nil
end
-- The board while a turn is asked: a rim about every card the chosen thing
-- can be for, the marked one bright. With no turn asked, none.
function AR.TurnPaint()
    local turn = S.turn
    local o = turn and not turn.done and turn.sel and turn.sel.o
    local can, marked = {}, nil
    if o then
        for _, i in ipairs(o.foes or o.allies or {}) do
            local c = cardOf(i)
            if c then can[c] = o.foes and RED or GREEN end
        end
        local m = (o.foes and turn.t) or (o.allies and turn.al) or nil
        marked = m and cardOf(m) or nil
    end
    for i = 1, #cards do
        local c = cards[i]
        local col = can[c]
        if col and c.tfx == nil then
            c.tfx = false
            local R = CreateFrame("Frame", nil, c)
            R:SetSize(CW + 2 * AR.HAND.rim, CH + 2 * AR.HAND.rim)
            R:SetPoint("CENTER", c, "CENTER", 0, 0)
            R:SetFrameLevel(max(0, c:GetFrameLevel() - 1))
            R.paint = ns.RoundedRect(R, -8, 0, 11 + AR.HAND.rim, 1, 1, 1, 1)
            R:Hide()
            c.tfx = R
        end
        local R = c.tfx
        if R then
            R:SetShown(col ~= nil)
            R.col, R.marked = col, (col ~= nil and c == marked) or nil
            if col then
                R.paint(col[1], col[2], col[3], 1)
                R:SetAlpha(c == marked and 1 or AR.HAND.faint)
            end
        end
    end
end
-- The hand drawn in the tray's place (AR:Refresh, while a turn is on the
-- table): each choice its small card; what can't be done now dim, a
-- cooling one with its turns; the chosen one edged gold. Once the choice
-- is made the hand stays, dim, until the next card is up.
function AR.TurnTray(turn)
    local TR = win.tray
    turn.top = AR.TrayTop(#turn.list, turn.top, TRAY_COLS, TRAY_ROWS)
    for n, b in ipairs(TR.cards) do
        local row = turn.list[turn.top * TRAY_COLS + n]
        b:SetShown(row ~= nil)
        fillAbilCard(b, row and row.item or nil)
        b.opt, b.arm, b.armSlot = row, nil, nil
        if row then
            local o = row.o
            b:SetAlpha(((o.ok and not turn.done) or turn.sel == row) and 1 or AR.HAND.dim)
            if turn.sel == row then b.edge(GOLD[1], GOLD[2], GOLD[3], 1) end
            if not b.wait then
                b.wait = text(b, 15, true)
                b.wait:SetPoint("CENTER", b.disc, "CENTER", 0, 0)
            end
            b.wait:SetText(o.cd and tostring(o.cd) or "")
            b.wait:SetShown(o.cd ~= nil)
            -- (a strike and leaving have no emblem of their own in the tray)
            local hm = AR.HAND.marks[o.d]
            if hm then
                b.icon:SetTexture(MEDIA .. hm .. ".tga")
                b.icon:SetVertexColor(T.text[1], T.text[2], T.text[3], 1)
                b.icon:Show()
            end
            if o.cd then b.icon:Hide() end
        end
    end
    local f = S.party and S.party[turn.a]
    TR.label:SetText(hex(GOLD) .. string.upper(AR.Shown(f) or "") .. "|r")
    TR.filter:SetShown(false)
    for _, t in ipairs(TR.tabs or {}) do t:Hide() end
end
-- A card of the party is up: its choices are laid out, what its rules
-- would do chosen, and the table waits.
function AR.TurnAsk()
    local L = S.live
    local q = L and L.ask
    if not q or L.asked == q then return false end
    L.asked = q
    local turn = { a = q.a, q = q, list = AR.TurnList(q) }
    for _, row in ipairs(turn.list) do
        if row.o.d == q.def.d and row.o.ok then turn.sel = row end
    end
    for _, row in ipairs(turn.list) do
        if not turn.sel and row.o.ok then turn.sel = row end
    end
    turn.t, turn.al = AR.TurnMark(turn, turn.sel)
    S.turn = turn
    local me = cardOf(q.a)
    for i = 1, #cards do cards[i].riseTo = (me ~= nil and cards[i] == me) and AR.ACT.rise or 0 end
    pcall(AR.ActStreakOff)
    local okF, F = pcall(AR.ActMake)
    if okF and F and F.round and plain(q.def.r) then
        AR.RoundSay(F, q.def.r, q.def.ag)
        F.round:Show()
    end
    local okS, errS = pcall(AR.StripAsk, q)
    if not okS and MinimalUIDB then MinimalUIDB.arenaroundfail = tostring(errS) end
    AR.Sound("pick")
    AR:Refresh()
    pcall(AR.TurnPaint)
    return true
end
-- The chosen thing is done, for the one marked: the fight goes on.
function AR.TurnDo()
    local turn = S.turn
    if not (turn and not turn.done and turn.sel and turn.sel.o.ok) then return false end
    turn.done = true
    pcall(AR.TurnPaint)
    AR.LiveRun(turn.sel.o.d, turn.t, turn.al)
    -- (what it did is shown at once)
    S.clock = AR.StepNow()
    AR:Refresh()
    return true
end
-- A choice of the hand clicked. One that can be for several, and leaving,
-- is chosen by the first click and done by the second (or by a click on
-- who it is for); any other is done at once.
function AR.TurnPick(row)
    local turn = S.turn
    if not (S.state == "fight" and turn and not turn.done and row and row.o) then return false end
    local o = row.o
    if not o.ok then
        AR.Sound("no")
        return false
    end
    local twice = o.d == "withdraw" or #(o.foes or o.allies or {}) > 1
    if turn.sel ~= row then
        turn.sel = row
        turn.t, turn.al = AR.TurnMark(turn, row)
        if twice then
            AR.Sound("pick")
            AR:Refresh()
            pcall(AR.TurnPaint)
            return true
        end
    end
    return AR.TurnDo()
end
-- A card of the board clicked while a turn is asked: true when the chosen
-- thing can be for it, and then it is done.
function AR.TurnClick(c)
    local turn = S.turn
    local o = S.state == "fight" and turn and not turn.done and turn.sel and turn.sel.o
    if not o then return false end
    for _, i in ipairs(o.foes or o.allies or {}) do
        if cardOf(i) == c then
            if o.foes then turn.t = i else turn.al = i end
            return AR.TurnDo()
        end
    end
    return false
end
-- The way chosen in the menu takes at once: handed to the rules in a
-- fight, they finish it.
function AR.TurnWay()
    local L = S.live
    if S.state == "fight" and L and not L.done and L.ask and not AR.ByHand() then
        local q = L.ask
        if S.turn then S.turn.done = true end
        pcall(AR.TurnPaint)
        AR.LiveRun(q.def.d, q.def.t, q.def.al)
        S.clock = AR.StepNow()
    end
end
-- "Fight": against the foe revealed, with the rules and places as they
-- stand now. By rules the fight is fought a round at a time as it is
-- shown, so that the party may leave between rounds (AR.FLEE_MID; without
-- it, and on a mission, it is worked out and settled at once, and what
-- follows is the showing); by hand it is fought as it is shown (see TURNS
-- BY HAND). (The trial fights are fought here too: what a win is worth is
-- counted from them.)
function AR:Fight()
    local a = AR.Bank()
    if S.state ~= "ready" or not (AR.Locked(a) and S.boss and S.party and #S.party > 0) then return end
    local _, seed = AR.Signature(S.party, S.boss)
    S.cast = AR.Forecast(S.party, S.boss, seed)
    -- (this meeting's dice, thrown once and kept with it)
    if not plain(a.meet.seed) then a.meet.seed = AR.Seed() end
    AR.LiveStart(a, a.meet.seed)
    S.live.shown = true
    S.state, S.at, S.clock = "fight", 1, 0
    -- (it begins HELD, a turn a click, unless it is fought by hand:
    -- AR.START_HELD)
    S.paused = (AR.START_HELD and not AR.ByHand()) and true or nil
    -- (by rules the whole fight is there to count; by hand only what came
    -- before the first asking, so a step takes its longest)
    S.step = AR.StepTime(#S.result.events)
    -- (fought a round at a time, AR.FLEE_MID: its whole length is counted
    -- apart, with the same dice, so that the showing keeps its pace)
    if S.live.wait then
        local okC, all = pcall(AR.Battle, S.party, S.boss, AR.Rng(a.meet.seed), {}, function(i, menu, def) return def.d, def.t, def.al end)
        if okC and type(all) == "table" and type(all.events) == "table" then S.step = AR.StepTime(#all.events) end
    end
    S.all = {}
    for i, f in ipairs(S.party) do S.all[i] = f end
    for _, f in ipairs(AR.FoesOf(S.boss)) do S.all[#S.all + 1] = f end
    for i = 1, #cards do
        local c = cards[i]
        if c.f then
            c.lift = 0
            place(c)
            c.under:SetText("")
        end
    end
    self:Refresh()
    pcall(AR.StanceAll)
    AR.Sound("start")
end
-- One step of the fight shown on the cards (`quiet`: skipped through, unheard).
-- A LEVEL RISING, ON THE BOARD (0.1.1015). The player: "we need fanfare
-- around a card leveling up." Until now a level was the words "LEVEL UP"
-- under the card and one sound, and an ability that grew by use (AR.AbilGain,
-- S.grew) was shown NOWHERE. Now each card of the party that rose, or has an
-- ability that grew, plays a show on itself as the fight ends, one after
-- another (AR.LVUP.gap apart, the first with the level's sound): the card
-- goes white and hops, two coloured copies of it part to the sides and
-- close (AR.CHROMA, as an ability found), two gold rings widen behind it,
-- and "LEVEL n" stands on its picture, large then settling, with what grew
-- under it ("Gash +1"). A card with only an ability grown: the rings, a gold
-- veil and the ability's name, no white and no hop. Under the switch of the
-- shows (AR.FanOn). `/men arena levelup` plays it on the party at the table.
-- All of how it looks: Claude's.
-- MORE OF IT (0.1.1045). The player: "level ups for cards should have a bit
-- more pomp, maybe raise the card up off the board a bit and have it
-- chroma-flash like our celebrations do in meniscus". So the card RISES
-- off the table (`rise`, in `up` of a second) and stays up for the show,
-- coming down as it fades (the hop is gone); and as Extras.lua's flash
-- does, the white and the two coloured copies come in BEATS (`beats`, a
-- `beat` apart, each weaker by `ebb`), thrown wider than before (`apart`
-- 24, was 10), with a ring of light for each beat. The numbers: Claude's.
AR.LVUP = { gap = 0.22, pop = 0.12, flash = 0.5, wash = 1.1, split = 0.4, apart = 24, ring = 0.75, ring2 = 0.3, hold = 1.7, fade = 0.45, big = 1.7, beats = 3, beat = 0.3, ebb = 0.7, rise = 14, up = 0.18 }
-- What is seen `t` seconds into a card's show (`small`: only an ability
-- grew): { white, wash, apart, scale, seen }; nothing before it and after.
function AR.LvPose(t, small)
    local L = AR.LVUP
    if not plain(t) or t < 0 or t >= L.hold + L.fade then return nil end
    local white, apart = 0, 0
    if not small then
        for b = 0, L.beats - 1 do
            local u, k = t - b * L.beat, L.ebb ^ b
            if u >= 0 then
                white = max(white, k * (u < L.pop and u / L.pop or max(0, 1 - (u - L.pop) / (L.flash - L.pop))))
                apart = max(apart, k * L.apart * max(0, 1 - u / L.split))
            end
        end
    end
    local seen = t < L.hold and 1 or max(0, 1 - (t - L.hold) / L.fade)
    return {
        white = white,
        wash = max(0, 1 - t / L.wash) * (small and 0.3 or 0.5),
        apart = apart,
        scale = t < L.pop and (L.big - (L.big - 1) * t / L.pop) or 1,
        seen = seen,
        up = small and 0 or min(1, t / L.up) * seen,
    }
end
-- Ring `i` at `t`: how wide (in the card's heights) and how strong.
function AR.LvRing(t, i)
    local L = AR.LVUP
    local u = (t - (i - 1) * L.ring2) / L.ring
    if not plain(t) or u < 0 or u >= 1 then return nil end
    return 0.7 + 1.3 * u, (1 - u) * (1 - u)
end
function AR.LvMake(c)
    if c.lvfx ~= nil then return c.lvfx end
    c.lvfx = false
    local L = { rings = {}, ghosts = {} }
    local lv = c:GetFrameLevel()
    for i, col in ipairs(AR.CHROMA) do
        local g = CreateFrame("Frame", nil, c)
        g:SetSize(CW, CH)
        g:SetFrameLevel(max(0, lv - 1))
        ns.RoundedRect(g, -8, 0, 11, col[1], col[2], col[3], 1)
        g:Hide()
        L.ghosts[i] = g
    end
    L.lights = CreateFrame("Frame", nil, c)
    L.lights:SetPoint("TOPLEFT", c, "TOPLEFT", 0, 0)
    L.lights:SetPoint("BOTTOMRIGHT", c, "BOTTOMRIGHT", 0, 0)
    L.lights:SetFrameLevel(max(0, lv - 1))
    for i = 1, AR.LVUP.beats do
        local t = L.lights:CreateTexture(nil, "ARTWORK")
        t:SetTexture(MEDIA .. "halo.tga")
        t:SetBlendMode("ADD")
        t:SetPoint("CENTER", c, "CENTER", 0, 0)
        t:SetVertexColor(GOLD[1], GOLD[2], GOLD[3], 0)
        L.rings[i] = t
    end
    L.white = CreateFrame("Frame", nil, c)
    L.white:SetPoint("TOPLEFT", c, "TOPLEFT", 0, 0)
    L.white:SetPoint("BOTTOMRIGHT", c, "BOTTOMRIGHT", 0, 0)
    L.white:SetFrameLevel(lv + 14)
    L.paint = ns.RoundedRect(L.white, 0, 0, 11, 1, 1, 1, 1)
    L.words = CreateFrame("Frame", nil, c)
    L.words:SetSize(2, 2)
    L.words:SetPoint("CENTER", c.over, "CENTER", 0, 0)
    L.words:SetFrameLevel(lv + 15)
    L.title = text(L.words, 16, true)
    L.title:SetPoint("CENTER", L.words, "CENTER", 0, 6)
    L.title:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    L.sub = text(L.words, 10, true)
    L.sub:SetPoint("TOP", L.words, "CENTER", 0, -6)
    L.sub:SetWidth(CW - 16)
    L.sub:SetJustifyH("CENTER")
    L.sub:SetTextColor(1, 0.93, 0.72)
    L.lights:Hide()
    L.white:Hide()
    L.words:Hide()
    c.lvfx = L
    return L
end
function AR.LvOff(c)
    local L = c and c.lvfx
    if not L then return end
    L.on = false
    L.lights:Hide()
    L.white:Hide()
    L.words:Hide()
    for _, g in ipairs(L.ghosts) do g:Hide() end
    -- (back on the table)
    if c.lvUp then
        c.lvUp = nil
        if c.f and not c.free then pcall(place, c) end
    end
end
-- The show of card `c` begun, `delay` seconds from now. `lv`: the level it
-- reached (none: only an ability grew); `words`: what grew.
function AR.LvStart(c, lv, words, delay)
    if type(c) ~= "table" or not c.f then return false end
    local ok, L = pcall(AR.LvMake, c)
    if not ok or not L then
        if not ok and MinimalUIDB then MinimalUIDB.arenalvfail = tostring(L) end
        return false
    end
    AR.LvOff(c)
    L.t, L.who, L.small, L.begun = -((plain(delay) and delay > 0) and delay or 0), c.f, not plain(lv), false
    L.title:SetText(plain(lv) and ("LEVEL " .. lv) or "")
    L.sub:SetText(str(words) and words or "")
    L.on = true
    return true
end
-- Every frame, for a card whose show is on.
function AR.LvStep(c, dt)
    local L = c.lvfx
    if not L or not L.on then return end
    -- (somebody else on the card: the show was the other's)
    if not c.f or not L.who or (c.f.u or c.f.id) ~= (L.who.u or L.who.id) then return AR.LvOff(c) end
    L.t = L.t + ((plain(dt) and dt > 0) and dt or 0)
    if L.t < 0 then return end
    local p = AR.LvPose(L.t, L.small)
    if not p then return AR.LvOff(c) end
    if not L.begun then
        L.begun = true
        L.lights:Show()
        L.white:Show()
        L.words:Show()
    end
    -- (off the table for as long as it lasts)
    if not L.small then
        c.lvUp = p.up * AR.LVUP.rise
        if not c.free then place(c) end
    end
    for i, g in ipairs(L.ghosts) do
        g:SetShown(p.apart > 0)
        g:ClearAllPoints()
        g:SetPoint("CENTER", c, "CENTER", (i == 1 and -1 or 1) * p.apart, 0)
        g:SetAlpha(min(1, p.apart / 3) * 0.9)
    end
    -- (white at the blow, gold after)
    L.paint(GOLD[1] + (1 - GOLD[1]) * p.white, GOLD[2] + (1 - GOLD[2]) * p.white, GOLD[3] + (1 - GOLD[3]) * p.white, 1)
    L.white:SetAlpha(max(p.white * 0.85, p.wash) * p.seen)
    for i, t in ipairs(L.rings) do
        local wide, strong = AR.LvRing(L.t, i)
        if wide then t:SetSize(CH * wide, CH * wide) end
        t:SetVertexColor(GOLD[1], GOLD[2], GOLD[3], wide and strong * (L.small and 0.55 or 0.9) or 0)
    end
    L.words:SetScale(p.scale)
    L.words:SetAlpha(p.seen)
end
-- As a won fight ends: the shows of the cards that rose or have an ability
-- that grew, in the party's order. Returns how many. `sample`: only looked
-- at (the command): every card at the table, as if it had risen a level.
function AR.LvShow(sample)
    if not (sample or AR.FanOn()) then return 0 end
    local grown, n = {}, 0
    for _, g in ipairs((not sample and S.grew) or {}) do
        grown[g.i] = grown[g.i] or {}
        grown[g.i][#grown[g.i] + 1] = AR.AbilWord(g.item)
    end
    for i = 1, #S.party do
        local c, card = cards[i], S.cards and S.cards[i]
        local rose = sample and 1 or (S.rose and S.rose[i] or 0)
        if c and card and (rose > 0 or grown[i]) then
            local lv = rose > 0 and ((plain(card.lv) and card.lv or 1) + (sample and 1 or 0)) or nil
            if AR.LvStart(c, lv, grown[i] and table.concat(grown[i], "  ") or nil, (sample and 0 or AR.SND_LEVEL_AFTER) + n * AR.LVUP.gap) then n = n + 1 end
        end
    end
    return n
end
-- THE BACK OF A CARD (0.1.1017). The player, after a hero's card came at
-- a login with one line of chat to say why ("why did i just randomly get
-- a Senator Barin Redstone card"): "let's also have the card "flip" over
-- to show the power web graph like we have on character cards, the
-- acquisition method, a random quote from the target (if applicable),
-- without forced text placeholders or explanations for if something is
-- missing." So every card of the table and the card of a find has a BACK:
--   its five stats as a web (a pentagon, the outer edge its highest stat,
--     as on the character sheet: Character.lua's graph, whose way of
--     drawing a filled wedge is used here);
--   HOW IT WAS GOT (AR.HowGot): the standing reached, the zone explored,
--     or, for a card found from this version on, "Defeated" / "Spoken to"
--     / "Fought beside you" with the zone it happened in (`card.how`,
--     `card.at`, written where the card is made), or "Starting hand";
--   a line it SAYS, any one of those the bestiary has (AR.QuoteAny).
-- What is not there is left out, with no words in its place; a card with
-- none of the three does not turn. A card of a find turns by itself
-- AR.FLIP.wait after it has come to rest and is shown AR.FLIP.read longer
-- for it (not while another find waits). On the table: Shift-click (a
-- plain click on an enemy's card, which did nothing); never in a fight.
-- THE TURN is the game's own animation (the frame drawn narrower to
-- nothing and wide again, AR.FLIP.half each way), the faces changed by
-- our clock at the half; where the game has none, or draws none on a
-- frame, the faces change all the same. The picture is put away for the
-- turn (whether a creature's picture follows a frame drawn narrower is
-- NOT KNOWN). All the looks, times and gestures: Claude's.
AR.FLIP = { half = 0.13, wait = 1.2, read = 3.5, web = 46, out = 13, line = -31, webY = -110, under = -180, bare = -50, row = 12, foot = 14 }
AR.WEB = { "str", "agi", "sta", "int", "spi" }
AR.HOW = { kill = { "Defeated", "micro_skull" }, talk = { "Spoken to", "micro_chat" }, start = { "Starting hand", "micro_collection" },
    group = { "Fought beside you", "micro_group" }, hero = { nil, "micro_achievement" }, zone = { nil, "micro_achievement" } }
-- The zone you stand in, by its name; nothing where the game won't say.
function AR.Where()
    if type(GetRealZoneText) ~= "function" then return nil end
    local ok, z = pcall(GetRealZoneText)
    return (ok and str(z) and z ~= "") and z or nil
end
-- How a card was got, in words, and the key of it; nothing where that is
-- not on file (a card found before this version).
function AR.HowGot(card)
    if type(card) ~= "table" then return nil end
    if str(card.h) then return AR.StandingWord(card.hs) .. " with " .. card.h, "hero" end
    if str(card.z) then return "Explored " .. card.z, "zone" end
    local how = card.how
    if not (how and AR.HOW[how] and AR.HOW[how][1]) then how = type(card.pc) == "table" and "group" or nil end
    if not how then return nil end
    return AR.HOW[how][1] .. (str(card.at) and (" in " .. card.at) or ""), how
end
-- The five stats for the web: { key, value, its share of the highest };
-- nothing for a fighter without them.
function AR.WebOf(f)
    if type(f) ~= "table" or type(f.stats) ~= "table" then return nil end
    local out, top = {}, 0
    for i, k in ipairs(AR.WEB) do
        local v = AR.StatSaid(f, k)
        if not v then return nil end
        out[i], top = { k, v }, max(top, v)
    end
    if top <= 0 then return nil end
    for i = 1, #out do out[i][3] = out[i][2] / top end
    return out
end
-- What stands on a card's back; nothing where there is nothing to show.
function AR.BackOf(f, card, roll)
    if type(f) ~= "table" then return nil end
    local how, key = AR.HowGot(card)
    local mark = key and AR.HOW[key][2] or nil
    local enemy = f.boss or f.foe
    -- (0.1.1024, from the tooltip: a boss says how often it was beaten;
    -- what a card can do, by name; its points to place; level, attack and
    -- health in a line under the name)
    if f.boss and not how then
        local a = AR.Bank()
        local wins = a and f.id and type(a.beaten) == "table" and a.beaten[f.id]
        if plain(wins) and wins > 0 then how, mark = "Beaten " .. wins .. (wins == 1 and " time" or " times"), "micro_skull" end
    end
    local abils = {}
    if enemy then
        for _, k in ipairs(type(f.keys) == "table" and AR.Tricks(f) or {}) do abils[#abils + 1] = { k[1], k[2] } end
    elseif type(f.keys) == "table" then
        for _, d in ipairs(AR.Abilities(f)) do abils[#abils + 1] = { d, AR.ABIL[d].word } end
    end
    local owed = (not enemy and card) and AR.Owed(card) or 0
    local o = { name = AR.Shown(f) or f.name, web = AR.WebOf(f), how = how, mark = mark, quote = (not f.pc and f.id) and AR.QuoteAny(f.id, roll) or nil,
        abils = #abils > 0 and abils or nil, owed = owed > 0 and owed or nil, arm = (not enemy and f.arm) or nil,
        lv = (enemy and f.lvl) or (not enemy and f.clv) or nil, atk = f.atk, hp = f.hp }
    if not (o.web or o.how or o.quote or o.abils) then return nil end
    return o
end
-- (a card's back: a frame over all of its face)
function AR.BackMake(c)
    if c.back ~= nil then return c.back end
    c.back = false
    local P = AR.FLIP
    local B = CreateFrame("Frame", nil, c)
    B:SetAllPoints(c)
    B:SetFrameLevel(c:GetFrameLevel() + 14)
    B.edge = ns.RoundedRect(B, -8, 0, 11, 0.5, 0.5, 0.56, 1)
    ns.RoundedRect(B, -7, 3, 9, 0.075, 0.075, 0.085, 1)
    B.name = text(B, 11, true)
    B.name:SetPoint("TOP", B, "TOP", 0, -16)
    B.name:SetWidth(CW - 28)
    B.name:SetWordWrap(false)
    local web = CreateFrame("Frame", nil, B)
    web:SetSize(2, 2)
    web:SetPoint("CENTER", B, "TOP", 0, P.webY)
    B.line = text(B, 9, false, T.textDim)
    B.line:SetPoint("TOP", B, "TOP", 0, P.line)
    B.line:SetWidth(CW - 20)
    B.line:SetWordWrap(false)
    web.ux, web.uy, web.edge, web.tri, web.mark, web.num = {}, {}, {}, {}, {}, {}
    for i = 1, 5 do
        local ang = math.rad(90 - (i - 1) * 72)
        web.ux[i], web.uy[i] = math.cos(ang), math.sin(ang)
    end
    local function line(layer, thick, r, g, b, a)
        local l = web:CreateLine(nil, layer)
        l:SetThickness(thick)
        l:SetColorTexture(r, g, b, a)
        return l
    end
    local bd = T.border
    for ring = 1, 3 do
        local r = P.web * ring / 3
        for i = 1, 5 do
            local j = i % 5 + 1
            local l = line("BORDER", 1, bd[1], bd[2], bd[3], ring == 3 and 1 or 0.55)
            l:SetStartPoint("CENTER", web, r * web.ux[i], r * web.uy[i])
            l:SetEndPoint("CENTER", web, r * web.ux[j], r * web.uy[j])
        end
    end
    web.fill = true
    for i = 1, 5 do
        local l = line("BORDER", 1, bd[1], bd[2], bd[3], 0.55)
        l:SetStartPoint("CENTER", web, 0, 0)
        l:SetEndPoint("CENTER", web, P.web * web.ux[i], P.web * web.uy[i])
        -- (a filled wedge: a square with two corners on the middle and
        -- two on the shape's corners)
        local t = web:CreateTexture(nil, "BACKGROUND")
        t:SetColorTexture(1, 1, 1, 1)
        t:SetSize(4, 4)
        t:SetPoint("CENTER", web, "CENTER")
        if type(t.SetVertexOffset) ~= "function" then
            web.fill = false
            t:Hide()
        end
        web.tri[i] = t
        web.edge[i] = line("ARTWORK", 1.4, 1, 1, 1, 1)
        local m = web:CreateTexture(nil, "OVERLAY")
        m:SetSize(10, 10)
        local lx, ly = (P.web + P.out) * web.ux[i], (P.web + P.out) * web.uy[i]
        local side = web.ux[i] > 0.3 and 1 or (web.ux[i] < -0.3 and -1 or 0)
        m:SetPoint("CENTER", web, "CENTER", lx - (side == 0 and 8 or 0), ly)
        web.mark[i] = m
        local n = text(web, 9, true)
        if side < 0 then n:SetPoint("RIGHT", m, "LEFT", -2, 0) else n:SetPoint("LEFT", m, "RIGHT", 2, 0) end
        web.num[i] = n
    end
    B.web = web
    B.abils = text(B, 9, true, GOLD)
    B.abils:SetWidth(CW - 20)
    B.abils:SetJustifyH("CENTER")
    B.abils:SetSpacing(2)
    B.owed = text(B, 9, true, GOLD)
    B.owed:SetWidth(CW - 24)
    B.owed:SetJustifyH("CENTER")
    B.arm = text(B, 9, true)
    B.arm:SetWidth(CW - 20)
    B.arm:SetWordWrap(false)
    B.arm:SetJustifyH("CENTER")
    B.how = text(B, 9, true, GOLD)
    B.how:SetWidth(CW - 24)
    B.how:SetJustifyH("CENTER")
    B.quote = text(B, 9, false, T.textDim)
    B.quote:SetWidth(CW - 28)
    B.quote:SetJustifyH("CENTER")
    B.quote:SetSpacing(2)
    if B.EnableMouse then B:EnableMouse(false) end
    B:Hide()
    c.back = B
    return B
end
-- The back written for who the card shows. `keep`: the same card drawn
-- again keeps the line it says. False where there is nothing to show (or
-- the back can't be made: `MinimalUIDB.arenabackfail`).
function AR.BackFill(c, keep, roll)
    local ok, B = pcall(AR.BackMake, c)
    if not ok then
        c.back = false
        if MinimalUIDB then MinimalUIDB.arenabackfail = tostring(B) end
        return false
    end
    if not B then return false end
    local o = AR.BackOf(c.f, c.card, roll)
    if not o then return false end
    if keep and B.o and B.who == c.who then o.quote = B.o.quote end
    B.o, B.who = o, c.who
    local rim, P, web = c.rim or { 0.5, 0.5, 0.56 }, AR.FLIP, B.web
    B.edge(rim[1], rim[2], rim[3], 1)
    B.name:SetText(o.name or "")
    B.name:SetTextColor(rim[1], rim[2], rim[3])
    local dim, lit, parts = hex(T.textDim), hex(T.text), {}
    if plain(o.lv) then parts[#parts + 1] = dim .. "Lv|r " .. lit .. o.lv .. "|r" end
    if plain(o.atk) then parts[#parts + 1] = dim .. "Atk|r " .. lit .. o.atk .. "|r" end
    if plain(o.hp) then parts[#parts + 1] = dim .. "HP|r " .. lit .. o.hp .. "|r" end
    B.line:SetText(table.concat(parts, dim .. "  \194\183  |r"))
    -- (a block's height as the game measures it; counted where it won't say)
    local function tall(fs, guess)
        local h = type(fs.GetStringHeight) == "function" and fs:GetStringHeight()
        return (plain(h) and h > 0) and h or guess
    end
    local y = P.bare
    web:SetShown(o.web ~= nil)
    if o.web then
        local px, py = {}, {}
        for i = 1, 5 do
            local r = P.web * (0.12 + 0.88 * o.web[i][3])
            px[i], py[i] = r * web.ux[i], r * web.uy[i]
        end
        for i = 1, 5 do
            local j = i % 5 + 1
            web.edge[i]:SetStartPoint("CENTER", web, px[i], py[i])
            web.edge[i]:SetEndPoint("CENTER", web, px[j], py[j])
            web.edge[i]:SetColorTexture(rim[1], rim[2], rim[3], 0.95)
            if web.fill then
                local t = web.tri[i]
                t:SetVertexOffset(1, 2, -2)
                t:SetVertexOffset(3, -2, -2)
                t:SetVertexOffset(2, px[i] + 2, py[i] + 2)
                t:SetVertexOffset(4, px[j] - 2, py[j] + 2)
                t:SetVertexColor(rim[1], rim[2], rim[3], 0.30)
            end
            local st = AR.PAGE_STAT[o.web[i][1]]
            web.mark[i]:SetTexture(MEDIA .. st[3])
            web.mark[i]:SetVertexColor(st[2][1], st[2][2], st[2][3], 1)
            web.num[i]:SetText(tostring(o.web[i][2]))
        end
        y = P.under
    end
    -- (what it can do: each with its emblem, as on the small cards)
    B.abils:SetShown(o.abils ~= nil)
    if o.abils then
        local names = {}
        for i, ab in ipairs(o.abils) do
            local m = AR.MARK[ab[1]] or (ab[1] == "sorcery" and AR.MARK.bolt) or nil
            names[i] = (m and AR.Ico(m[1], m[2], 10) or "") .. ab[2]
        end
        B.abils:ClearAllPoints()
        B.abils:SetPoint("TOP", B, "TOP", 0, y)
        B.abils:SetText(table.concat(names, "   "))
        y = y - tall(B.abils, P.row * math.ceil(#names / 3)) - 8
    end
    -- (what it holds: its kind's mark and its name, in its power's colour)
    local wk = type(o.arm) == "table" and AR.ARM[o.arm.k or ""] or nil
    B.arm:SetShown(wk ~= nil)
    if wk then
        local wc = AR.TierColor(AR.ArmPower(o.arm.p))
        B.arm:ClearAllPoints()
        B.arm:SetPoint("TOP", B, "TOP", 0, y)
        B.arm:SetText(AR.Ico(wk.icon, wc, 10) .. " " .. (str(o.arm.n) and o.arm.n or wk.word))
        B.arm:SetTextColor(wc[1], wc[2], wc[3])
        y = y - P.row - 6
    end
    B.owed:SetShown(o.owed ~= nil)
    if o.owed then
        B.owed:ClearAllPoints()
        B.owed:SetPoint("TOP", B, "TOP", 0, y)
        B.owed:SetText(AR.Ico(AR.POINT.icon, GOLD, 10) .. " " .. o.owed)
        y = y - P.row - 6
    end
    B.how:SetShown(o.how ~= nil)
    if o.how then
        B.how:ClearAllPoints()
        B.how:SetPoint("TOP", B, "TOP", 0, y)
        B.how:SetText(AR.Ico(o.mark, GOLD, 10) .. " " .. o.how)
        y = y - tall(B.how, P.row) - 10
    end
    -- (a line it says: as many rows of it as there is room left for)
    local rows = floor((CH - P.foot + y) / P.row)
    B.quoteRows = o.quote and rows or nil
    B.quote:SetShown(o.quote ~= nil and rows >= 1)
    if o.quote and rows >= 1 then
        B.quote:ClearAllPoints()
        B.quote:SetPoint("TOP", B, "TOP", 0, y)
        if type(B.quote.SetMaxLines) == "function" then B.quote:SetMaxLines(rows) end
        B.quote:SetText("\"" .. o.quote .. "\"")
    end
    return true
end
-- (the game's animation of the turn: narrower to nothing, then wide again)
function AR.FlipAnim(c)
    if c.flipAnim ~= nil then return c.flipAnim end
    c.flipAnim = false
    if type(c.CreateAnimationGroup) ~= "function" then return false end
    local g = c:CreateAnimationGroup()
    for n = 1, 2 do
        local s = g:CreateAnimation("Scale")
        s:SetOrder(n)
        s:SetDuration(AR.FLIP.half)
        s:SetOrigin("CENTER", 0, 0)
        if n == 1 then
            s:SetScaleFrom(1, 1)
            s:SetScaleTo(0.03, 1)
            s:SetSmoothing("IN")
        else
            s:SetScaleFrom(0.03, 1)
            s:SetScaleTo(1, 1)
            s:SetSmoothing("OUT")
        end
    end
    c.flipAnim = g
    return g
end
-- Which face a card shows, or is turning to: true for its back.
function AR.FlipSide(c)
    if c.flipTo ~= nil then return c.flipTo end
    return c.backUp == true
end
-- A card set turning to its back (or its face). False where it shows
-- that side already, or has nothing on its back.
function AR.FlipTo(c, back, roll)
    back = back and true or false
    if AR.FlipSide(c) == back then return false end
    if back and not AR.BackFill(c, false, roll) then return false end
    c.flipTo, c.flipT = back, 0
    if c.model then pcall(c.model.SetAlpha, c.model, 0) end
    local ok, g = pcall(AR.FlipAnim, c)
    if ok and g then
        pcall(g.Stop, g)
        pcall(g.Play, g)
    end
    return true
end
-- Every frame of a turn: the faces change at the half, and it is over at
-- twice that.
function AR.FlipStep(c, dt)
    if c.flipT == nil then return end
    local h = AR.FLIP.half
    c.flipT = c.flipT + ((plain(dt) and dt > 0) and dt or 0)
    if c.flipT >= h and (c.backUp == true) ~= c.flipTo then
        c.backUp = c.flipTo
        if c.back then c.back:SetShown(c.backUp) end
    end
    if c.flipT >= 2 * h then
        c.flipT, c.flipTo = nil, nil
        if c.model and not c.backUp then pcall(c.model.SetAlpha, c.model, 1) end
    end
end
-- A card's face up at once (it shows someone else, or a fight begins).
function AR.FlipOff(c)
    if c.flipT == nil and not c.backUp then return end
    c.flipT, c.flipTo, c.backUp = nil, nil, false
    if c.back then c.back:Hide() end
    if c.flipAnim then pcall(c.flipAnim.Stop, c.flipAnim) end
    if c.model then pcall(c.model.SetAlpha, c.model, 1) end
end
-- A card of the table asked to turn over: not in a fight, and heard.
function AR.FlipAsk(c)
    if S.state == "fight" or not c.f then return false end
    local ok, did = pcall(AR.FlipTo, c, not AR.FlipSide(c))
    if not ok and MinimalUIDB then MinimalUIDB.arenabackfail = tostring(did) end
    AR.Sound((ok and did) and "pick" or "no")
    return (ok and did) and true or false
end
-- A CARD'S NOTES ARE ON THE BACK OF ITS PICTURE (0.1.1077; see THE RULES
-- HAVE THE NOTES' ROOM). "The back of the card" is read by Claude as the
-- page's own picture turned over, not the back of a card on the table
-- (AR.BackOf): that one is 130 wide, has its web, abilities and the line
-- it says on it already, and only a card seated in the party can be
-- turned, while the notes say of ANY card that it is spent, when it has
-- rested and what it gives. So: a click on the page's picture turns it
-- (the turn of a card on the table: AR.FlipAnim, AR.FlipStep), the notes
-- stand there as they stood in their box, and another card's page opens
-- face up.
AR.PAGE_TIP = { { AR.TIP.foe } }
function AR.PageBackMake(p)
    local art = p.art
    local B = CreateFrame("Frame", nil, art)
    B:SetAllPoints(art)
    B:SetFrameLevel(art:GetFrameLevel() + 6)
    ns.RoundedRect(B, -7, 1.5, 9, 0.075, 0.075, 0.085, 1)
    p.notes = text(B, 9, false, T.textDim)
    p.notes:SetPoint("TOPLEFT", B, "TOPLEFT", 12, -12)
    p.notes:SetPoint("BOTTOMRIGHT", B, "BOTTOMRIGHT", -12, 10)
    p.notes:SetJustifyH("LEFT")
    if p.notes.SetJustifyV then p.notes:SetJustifyV("TOP") end
    p.notes:SetWordWrap(true)
    if p.notes.SetSpacing then p.notes:SetSpacing(2) end
    if B.EnableMouse then B:EnableMouse(false) end
    B:Hide()
    art.back, art.model = B, p.model
    local t = CreateFrame("Button", nil, art)
    t:SetAllPoints(art)
    t:SetFrameLevel(art:GetFrameLevel() + 8)
    t:SetScript("OnClick", function() AR.PageTurn(p) end)
    t:SetScript("OnEnter", function(self) AR.ShowTip(self, AR.PAGE_TIP) end)
    t:SetScript("OnLeave", function() GameTooltip:Hide() end)
    t:SetScript("OnUpdate", function(_, dt) AR.FlipStep(art, dt) end)
    p.turn = t
    return B
end
function AR.PageBackFill(p, o)
    if not p.notes then return false end
    local notes = {}
    for i, n in ipairs(o.notes) do notes[i] = hex(n[2]) .. n[1] .. "|r" end
    p.notes:SetText(table.concat(notes, "\n"))
    return true
end
-- The page's picture asked to turn over, which is heard.
function AR.PageTurn(p)
    local c, did = type(p) == "table" and p.art or nil, false
    if c and c.back and p.card then
        c.flipTo, c.flipT = not AR.FlipSide(c), 0
        if c.model then pcall(c.model.SetAlpha, c.model, 0) end
        local ok, g = pcall(AR.FlipAnim, c)
        if ok and g then
            pcall(g.Stop, g)
            pcall(g.Play, g)
        end
        did = true
    end
    AR.Sound(did and "pick" or "no")
    return did
end
-- A find's show with a back to read: when it turns, the show made longer
-- for it. Returns when.
function AR.FlipPlan(plan)
    plan.sit = plan.sit + AR.FLIP.read
    plan.total = plan.fly + plan.hold + plan.slide + plan.sit + plan.fade
    return plan.fly + plan.hold + plan.slide + AR.FLIP.wait
end
-- WHO IS DOING WHAT (0.1.1016). The player: "we need to consider how we're
-- illustrating attack behavior; i'm finding it difficult to keep up with
-- who's doing what, and i'm also having a hard time figuring out why some
-- cards just kind of stop and don't do anything at all towards the end of
-- the battles." MEASURED first (264 fights replayed with the saved party):
-- no standing card ever passes its turn; what marked the one acting was a
-- hop of a few units, and nothing joined it to its target. Proposed, and
-- the player: "Build it". So, while a fight is watched step by step:
--   the card whose TURN it is stands raised with a light rim, for as long
--     as the turn's events are shown (every event carries `by`);
--   a STREAK runs from the one acting to the one acted on, tapered, in the
--     colour of what it is (AR.ACT.color: a blow red, a spell blue, a curse
--     violet, a healing or boon green, a miss grey), from card edge to card
--     edge, and as it arrives the target is washed in that colour a moment;
--   a card that is STUNNED says so on its picture until the turn it loses;
--   the ROUND's number stands over "VS".
-- Skipped to the end, none of it plays. All the looks and times: Claude's.
AR.ACT = { rise = 10, up = 0.1, down = 0.18, rim = 5, streak = 0.18, lead = 0.6, tail = 0.32, thick = 3.5, segs = 6, flash = 0.3,
    color = { blow = { 0.96, 0.36, 0.32 }, spell = { 0.45, 0.68, 1 }, curse = { 0.74, 0.52, 0.96 }, good = { 0.45, 0.85, 0.50 }, miss = { 0.6, 0.6, 0.65 } } }
-- What an event is, for the streak, and between whom: nothing where none
-- is drawn (nobody else is acted on).
function AR.ActKind(e)
    if type(e) ~= "table" or not plain(e.a) or not plain(e.t) or e.a == e.t then return nil end
    local k
    if e.k == "hit" then k = "blow"
    elseif e.k == "spell" then k = "spell"
    elseif e.k == "miss" then k = "miss"
    elseif e.k == "mend" then k = "good"
    elseif e.k == "fx" and AR.FX[e.fx or ""] then k = AR.FX[e.fx].bad and "curse" or "good" end
    if not k then return nil end
    return k, e.a, e.t
end
-- Where the streak begins and ends: on the edges of the two cards, along
-- the line between their middles. Nothing where they touch or overlap.
function AR.ActEnds(ax, ay, aw, ah, tx, ty, tw, th)
    local dx, dy = tx - ax, ty - ay
    if dx == 0 and dy == 0 then return nil end
    local function reach(w, h)
        local sx, sy = dx ~= 0 and (w / 2) / abs(dx) or math.huge, dy ~= 0 and (h / 2) / abs(dy) or math.huge
        return min(sx, sy)
    end
    local sa, sb = reach(aw, ah), reach(tw, th)
    if sa + sb >= 1 then return nil end
    return ax + dx * sa, ay + dy * sa, tx - dx * sb, ty - dy * sb
end
-- The streak `t` seconds on: how far its head has come and how far its
-- tail (0 at the one acting, 1 at the target); nothing once it is in.
function AR.ActPose(t)
    local P = AR.ACT
    if not plain(t) or t < 0 or t >= P.streak * P.lead + P.tail then return nil end
    return min(1, t / P.streak), max(0, (t - P.streak * P.lead) / P.tail)
end
-- THE NUMBER BESIDE THE ROUND SAYS WHAT IT IS (0.1.1122; `AR.ROUND_TIP =
-- nil`: not). The player, of "ROUND 1" and an 11 after the Agility's
-- emblem: "add a tooltip to the 11 so the player knows that that means
-- please". It is the round's Agility (AR.TurnsMore: the mean of everyone
-- standing; whoever is quicker saves up the difference toward a further
-- turn). A frame over the heading, which takes no click, says so while
-- the number is there. The words are this thread's.
AR.ROUND_TIP = { "Agility this round", "The average of everyone standing.", "A quicker card saves up the difference toward an extra turn." }
-- (the heading written: the round, and its Agility kept for the tooltip)
function AR.RoundSay(F, r, ag)
    F.round:SetText(AR.RoundWords(r, ag))
    F.ag = (plain(ag) and ag > 0) and ag or nil
end
function AR.RoundTip(h)
    local W, F = AR.ROUND_TIP, win and win.act
    if not (W and F and F.round and F.round:IsShown() and F.ag) then return false end
    return AR.ShowTip(h, { { W[1], GOLD[1], GOLD[2], GOLD[3] }, { W[2], 0.86, 0.86, 0.9 }, { W[3], 0.86, 0.86, 0.9 } })
end
function AR.RoundTipMake(F)
    if not AR.ROUND_TIP or F.roundTip then return F.roundTip end
    local h = CreateFrame("Frame", nil, F)
    h:SetAllPoints(F.round)
    h:SetFrameLevel(F:GetFrameLevel() + 1)
    if h.EnableMouse then h:EnableMouse(true) end
    if h.SetMouseClickEnabled then pcall(h.SetMouseClickEnabled, h, false) end
    h:SetScript("OnEnter", function(self) AR.RoundTip(self) end)
    h:SetScript("OnLeave", function() GameTooltip:Hide() end)
    F.roundTip = h
    return h
end
-- (the frame over the table: the streak's pieces, its head, the round)
function AR.ActMake()
    if win.act ~= nil then return win.act end
    win.act = false
    local F = CreateFrame("Frame", nil, win)
    F:SetPoint("TOPLEFT", win, "TOPLEFT", 0, 0)
    F:SetPoint("BOTTOMRIGHT", win, "BOTTOMRIGHT", 0, 0)
    F:SetFrameLevel(win:GetFrameLevel() + 30)
    F.segs = {}
    for j = 1, AR.ACT.segs do
        local l = F:CreateLine(nil, "ARTWORK")
        l:SetThickness(AR.ACT.thick * (0.35 + 0.65 * j / AR.ACT.segs))
        l:SetColorTexture(1, 1, 1, 1)
        l:Hide()
        F.segs[j] = l
    end
    F.head = F:CreateTexture(nil, "OVERLAY")
    F.head:SetTexture(MEDIA .. "circle.tga")
    F.head:SetSize(7, 7)
    F.head:Hide()
    -- (0.1.1029: at the head of the room between the sides, over the strip;
    -- it stood small over "VS")
    F.round = text(F, 15, true, GOLD)
    F.round:SetPoint("TOP", win, "TOPLEFT", (AR.Layout.partyX + AR.Layout.partyW + AR.Layout.bossX) / 2, -(AR.Layout.top + 8))
    F.round:Hide()
    pcall(AR.RoundTipMake, F)
    win.act = F
    return F
end
-- (a card's own parts: the rim behind it, the wash over it, the word)
function AR.ActCard(c)
    if c.afx ~= nil then return c.afx end
    c.afx = false
    local A, P = {}, AR.ACT
    A.rim = CreateFrame("Frame", nil, c)
    A.rim:SetSize(CW + 2 * P.rim, CH + 2 * P.rim)
    A.rim:SetPoint("CENTER", c, "CENTER", 0, 0)
    A.rim:SetFrameLevel(max(0, c:GetFrameLevel() - 1))
    ns.RoundedRect(A.rim, -8, 0, 11 + P.rim, 1, 0.95, 0.8, 1)
    A.rim:SetAlpha(0)
    A.rim:Hide()
    A.flash = CreateFrame("Frame", nil, c)
    A.flash:SetPoint("TOPLEFT", c, "TOPLEFT", 0, 0)
    A.flash:SetPoint("BOTTOMRIGHT", c, "BOTTOMRIGHT", 0, 0)
    A.flash:SetFrameLevel(c:GetFrameLevel() + 13)
    A.paint = ns.RoundedRect(A.flash, 0, 0, 11, 1, 1, 1, 1)
    A.flash:SetAlpha(0)
    A.flash:Hide()
    A.state = text(c.over, 10, true, GOLD)
    A.state:SetPoint("TOP", c.over, "TOP", 0, -24)
    A.state:SetText("Stunned")
    A.state:Hide()
    c.afx = A
    return A
end
-- A card washed in a colour for a moment.
function AR.ActFlash(c, col)
    local ok, A = pcall(AR.ActCard, c)
    if not ok or not A then return false end
    A.paint(col[1], col[2], col[3], 1)
    -- (so that its frames are run until the wash is gone)
    c.riseTo = c.riseTo or 0
    A.flashT = AR.ACT.flash
    A.flash:SetAlpha(0.5)
    A.flash:Show()
    return true
end
-- Every frame, for a card of a fight: its rise and rim, its wash, its word.
function AR.ActStep(c, dt)
    local P = AR.ACT
    dt = (plain(dt) and dt > 0) and dt or 0
    local to, at = c.riseTo or 0, c.rise or 0
    if at ~= to then
        local d = P.rise * dt / (to > at and P.up or P.down)
        at = to > at and min(to, at + d) or max(to, at - d)
        c.rise = at
        place(c)
    end
    local A = c.afx
    if A == nil and (at > 0 or c.stunOn) then
        local ok, got = pcall(AR.ActCard, c)
        A = ok and got or false
        if not ok then
            c.afx = false
            if MinimalUIDB then MinimalUIDB.arenaactfail = tostring(got) end
        end
    end
    if not A then
        if to == 0 and at == 0 then c.riseTo = nil end
        return
    end
    A.rim:SetShown(at > 0)
    A.rim:SetAlpha(at / P.rise * 0.95)
    if A.flashT then
        A.flashT = A.flashT - dt
        if A.flashT <= 0 then
            A.flashT = nil
            A.flash:Hide()
        else
            A.flash:SetAlpha(0.5 * A.flashT / P.flash)
        end
    end
    A.state:SetShown(c.stunOn == true)
    -- (at rest: no more frames of it until the next event)
    if to == 0 and at == 0 and not A.flashT and not c.stunOn then c.riseTo = nil end
end
-- The streak put away.
function AR.ActStreakOff()
    local F = win and win.act
    if not F then return end
    F.on = false
    for _, l in ipairs(F.segs) do l:Hide() end
    F.head:Hide()
end
-- A streak begun from card `A` to card `D`. Where they stand too near for
-- one, the target is washed at once.
function AR.ActStreak(kind, A, D)
    local F, col = win.act, AR.ACT.color[kind]
    if not F or not col or not A or not D then return false end
    local ax, ay, ak = cardAt(A.i)
    local tx, ty, tk = cardAt(D.i)
    local x1, y1, x2, y2 = AR.ActEnds(ax + CW * ak / 2, ay + CH * ak / 2, CW * ak, CH * ak, tx + CW * tk / 2, ty + CH * tk / 2, CW * tk, CH * tk)
    AR.ActStreakOff()
    if not x1 then
        if kind ~= "miss" then AR.ActFlash(D, col) end
        return false
    end
    F.x1, F.y1, F.x2, F.y2, F.t, F.col, F.kind, F.to, F.hit, F.on = x1, y1, x2, y2, 0, col, kind, D, false, true
    F.head:SetVertexColor(col[1], col[2], col[3], 1)
    return true
end
-- Every frame while a streak is on (as fast as the fight is shown).
function AR.ActRun(dt)
    local F = win and win.act
    if not F or not F.on then return end
    local P = AR.ACT
    F.t = F.t + ((plain(dt) and dt > 0) and dt or 0) * (AR.Speed())
    local head, tail = AR.ActPose(F.t)
    if head and head >= 1 and not F.hit then
        F.hit = true
        if F.kind ~= "miss" then AR.ActFlash(F.to, F.col) end
    end
    if not head then return AR.ActStreakOff() end
    local dx, dy = F.x2 - F.x1, F.y2 - F.y1
    for j, l in ipairs(F.segs) do
        local u0, u1 = tail + (head - tail) * (j - 1) / P.segs, tail + (head - tail) * j / P.segs
        l:SetStartPoint("TOPLEFT", win, F.x1 + dx * u0, -(F.y1 + dy * u0))
        l:SetEndPoint("TOPLEFT", win, F.x1 + dx * u1, -(F.y1 + dy * u1))
        l:SetVertexColor(F.col[1], F.col[2], F.col[3], 0.95 * (j / P.segs) ^ 1.5)
        l:Show()
    end
    F.head:ClearAllPoints()
    F.head:SetPoint("CENTER", win, "TOPLEFT", F.x1 + dx * head, -(F.y1 + dy * head))
    F.head:SetShown(head < 1)
end
-- An event of the fight, for all of the above. `quiet`: skipped to the
-- end, so only what must be right afterwards is kept.
function AR.ActShow(e, quiet)
    local ok, F = pcall(AR.ActMake)
    if not ok then
        if MinimalUIDB then MinimalUIDB.arenaactfail = tostring(F) end
        F = false
    end
    if F and plain(e.r) then
        AR.RoundSay(F, e.r, e.ag)
        F.round:Show()
    end
    local A, D = e.a and cardOf(e.a), e.t and cardOf(e.t)
    if e.k == "stun" and D then D.stunOn = true
    elseif e.k == "skip" and A then A.stunOn = (plain(e.left) and e.left > 0) or nil
    elseif (e.k == "cleanse" or e.k == "down") and D then D.stunOn = nil end
    if quiet then return end
    local by = e.by and cardOf(e.by)
    for i = 1, #cards do cards[i].riseTo = (by ~= nil and cards[i] == by) and AR.ACT.rise or 0 end
    local kind, a, t = AR.ActKind(e)
    if kind and F then AR.ActStreak(kind, cardOf(a), cardOf(t)) end
end
-- The fight is over, or the table is the deck's again: nobody acting,
-- nobody stunned, no streak. `ready`: the round's number goes too.
function AR.ActEnd(ready)
    for i = 1, #cards do
        local c = cards[i]
        if c.riseTo ~= nil then c.riseTo = 0 end
        c.stunOn = nil
    end
    AR.ActStreakOff()
    if ready and win and win.act then win.act.round:Hide() end
    local okR, errR = pcall(AR.RoundEnd, ready)
    if not okR and MinimalUIDB then MinimalUIDB.arenaroundfail = tostring(errR) end
end
-- THE FIGHT IN ROUNDS (0.1.1029). The player, after a match on 0.1.1024:
-- "i would really like to explore the concept of having octopath -type
-- battles, turn-based, but autobattler with rules, where it's played in
-- rounds. i think it'll make it easier to keep up with who's doing what.
-- there are noises happening that i have no idea what it means or what
-- it's doing. it's hard to keep up with stat ailments, heals, buffs,
-- special attacks, etc." And on the proposal: "build the rounds as
-- proposed." The fight itself always went by rounds, the quickest first;
-- what was wrong was the SHOWING: every event was a step of its own with a
-- sound of its own, the round's order stood nowhere, and a status was a
-- word that floated off. So (all of it Claude's):
--   THE STRIP, in the room between the sides: the round's number, then
--     everyone in the order they act (`e.order`, which the fight sets on
--     a round's first event); those done dim, the fallen struck out, the
--     one acting a larger row. (Until 0.1.1041 the round after stood under
--     it, faint; and only the acting row said what it did: see THE
--     ROUND'S PLAN.)
--   A BEAT A TURN (`e.tn`): the acting row says who, what (the ability's
--     mark and name) and to whom, and what came of it as it lands. The
--     turn's events follow each other quickly, with ONE sound (a fall is
--     always heard), and then the table waits (AR.StepNow).
--   A BREAK between rounds: a longer wait, the number lit.
--   STATUSES STAY on a card: a mark each with the turns left (`e.sts`),
--     named by its own tooltip (AR.Chips).
--   PAUSE and STEP (a turn a click) over the way's menu. The rules play
--     unless that menu says by hand (AR.TURNS, "rules" again).
-- `turn`, `sub`, `round`: of a step (the wait between two turns, between
-- two events of one turn, and what a new round adds).
AR.BEAT = { leaves = { venom = "poison", bane = "poison", plague = "weak", hex = "blind" }, turn = 2, sub = 0.3, round = 1.2, w = 128, rowH = 20, gap = 2, bigH = 58, top = 34, most = 20, done = 0.35, faint = 0.4, lit = 0.6, midH = 38, resY = 39, lineH = 12, lines = 7, pip = 15, cardPip = 20, pipAt = 6, pipDone = 0.4 }
AR.CHIP = { size = 22, gap = 2, most = 6, x = -5, y = -27, pop = 0.5, grow = 0.9, ring = 0.9, num = 12,
    -- (the fight's older events, and the mark each puts on a card as it is
    -- said: 0.1.1050; a guard is on the one who guards)
    lands = { stun = "stun", venom = "poison", bane = "poison", plague = "weak", hex = "blind", guard = "guard" },
    order = { "stun", "poison", "burn", "bleed", "rot", "weak", "blind", "mark", "seal", "guard", "ward", "shield", "might", "blur", "thorns", "regen" },
    mark = {
        stun = { "micro_star", { 0.95, 0.76, 0.34 }, "Stun", "Loses its turn" }, guard = { "micro_stat_defense", { 0.86, 0.89, 0.94 }, "Guard", "Takes the attacks, and less of them", "round" },
        poison = { "micro_dispel_poison", { 0.74, 0.86, 0.18 } }, burn = { "micro_stat_fire_dmg", { 0.98, 0.55, 0.22 } }, bleed = { "micro_school_fang", { 0.86, 0.08, 0.24 } },
        rot = { "micro_dispel_disease", { 0.7, 0.6, 0.35 } }, weak = { "micro_stat_str", { 0.75, 0.5, 0.85 } }, blind = { "micro_eye", { 0.75, 0.5, 0.85 } },
        mark = { "micro_focus", { 0.92, 0.3, 0.3 } }, seal = { "micro_dispel_magic", { 0.75, 0.5, 0.85 } }, ward = { "micro_stat_resist", { 0.45, 0.7, 0.98 } },
        shield = { "micro_stat_guard", { 0.86, 0.89, 0.94 } }, might = { "micro_stat_ap", { 0.95, 0.76, 0.34 } }, blur = { "micro_stat_agi", { 0.4, 0.85, 0.8 } },
        thorns = { "micro_stat_nature", { 0.45, 0.85, 0.35 } }, regen = { "micro_stat_heal", { 0.45, 0.85, 0.35 } },
    },
}
-- AN AFFLICTION'S OWN COLOUR (0.1.1065). The player, after a burn's number
-- went from a heal's green to orange: "let's go further with font color and
-- color the debuff fonts even further (bleed = crimson for example)". So
-- what an affliction takes (`e.fx` of a "tick") and its name as it lands
-- are written in the colour of its mark on the card (AR.CHIP.mark): a bleed
-- crimson (asked for), a burn orange, a poison a yellow green that is no
-- heal's green, a rot ochre; Weak, Blind and Seal violet, a Mark red, a
-- Stun gold. What thorns give back is a hit's white. The colours but the
-- crimson are Claude's. A boon's name stays green.
function AR.FxCol(k)
    local m = AR.CHIP.mark[k or ""]
    return m and m[2] or GOLD
end
function AR.HurtCol(k)
    if k == "thorns" then return AR.FLOAT.hit end
    local fx = AR.FX[k or ""]
    return (fx and fx.dot) and AR.FxCol(k) or AR.FLOAT.tick
end
-- A turn of a fight: the events from number `i` on that were said in one
-- fighter's turn, and what it came to:
--   { by, r, first, last, kind = "strike" | "spell" | "mend" | "guard" |
--     "skip" | "leave" | "use" | nil, d = the ability, t = the one it was
--     for, many = how many it was for where more than one }
function AR.TurnOf(ev, i)
    local e = type(ev) == "table" and ev[i] or nil
    if type(e) ~= "table" then return nil end
    local j = i
    while type(ev[j + 1]) == "table" and ev[j + 1].by == e.by and ev[j + 1].r == e.r and ev[j + 1].tn == e.tn and ev[j + 1].k ~= "time" do j = j + 1 end
    local o = { by = e.by, r = e.r, tn = e.tn, first = i, last = j }
    local KIND = { hit = "strike", miss = "strike", spell = "spell", mend = "mend", guard = "guard", skip = "skip", leave = "leave", use = "use" }
    local seen, n = {}, 0
    for x = i, j do
        local v = ev[x]
        if v.a ~= nil and v.a == o.by then
            local k = KIND[v.k]
            if k and (not o.kind or o.kind == "use") then o.kind = k end
            if str(v.d) and AR.ABIL[v.d] then o.d = o.d or v.d end
            if plain(v.t) and v.t ~= o.by and not seen[v.t] then
                seen[v.t] = true
                n = n + 1
                o.t = o.t or v.t
            end
        end
    end
    if n > 1 then o.many = n end
    return o
end
-- What a turn is called, its mark, and whom it was for.
function AR.TurnWords(o, all)
    if type(o) ~= "table" then return nil end
    local ab = o.d and AR.ABIL[o.d] or nil
    local foe = type(all) == "table" and all[o.by or 0] and (all[o.by].foe or all[o.by].boss) or false
    local word, mark
    if ab then word, mark = ab.word, AR.MARK[o.d]
    elseif o.kind == "strike" then word, mark = AR.ABIL.strike.word, { "micro_wpn_sword", { 0.86, 0.89, 0.94 } }
    elseif o.kind == "spell" then word, mark = (AR.ABIL.bolt and not foe) and AR.ABIL.bolt.word or "Spell", AR.MARK.bolt or { "micro_spell", { 0.62, 0.78, 0.96 } }
    elseif o.kind == "mend" then word, mark = "Mend", AR.MARK.mend or { "micro_stat_heal", GREEN }
    elseif o.kind == "guard" then word, mark = "Guard", { "micro_stat_defense", GOLD }
    elseif o.kind == "skip" then word, mark = "Stunned", { "micro_star", GOLD }
    elseif o.kind == "leave" then word, mark = "Withdraws", { "micro_flight", T.textDim } end
    local to
    if o.many then to = "all"
    elseif o.t and type(all) == "table" and all[o.t] then to = AR.Shown(all[o.t]) end
    return word, mark, to
end
-- What an event of a turn came to, in a few characters and a colour; none
-- for one that came to nothing worth a word.
function AR.TurnResult(e)
    if type(e) ~= "table" then return nil end
    -- (the same words, in the same format, as rise off the cards: AR.FLOAT)
    if e.k == "hit" or e.k == "spell" then return AR.HitWords(e, AR.KIND_VS and AR.KIND_VS.strip or nil), (AR.HitLook(e))
    elseif e.k == "miss" then return "Miss", T.textDim
    elseif e.k == "tick" or e.k == "pay" then return "-" .. tostring(e.dmg), e.k == "pay" and RED or AR.HurtCol(e.fx)
    elseif e.k == "mend" or e.k == "regen" then return "+" .. tostring(e.heal), GREEN
    elseif e.k == "fx" and AR.FX[e.fx or ""] then return AR.FX[e.fx].word, AR.FX[e.fx].bad and AR.FxCol(e.fx) or GREEN
    elseif e.k == "stun" then return "Stunned", GOLD
    elseif AR.BEAT.leaves[e.k or ""] then return AR.FX[AR.BEAT.leaves[e.k]].word, AR.FxCol(AR.BEAT.leaves[e.k])
    elseif e.k == "cleanse" then return "Cleansed", GREEN
    elseif e.k == "cool" then return AR.Ico("micro_hearth", GREEN) .. " -" .. tostring(e.n), GREEN
    elseif e.k == "down" then return AR.Ico("micro_skull", RED), RED end
    return nil
end
-- How long the table waits before the event that is next (`S.at`): a step
-- as it was where the fight has not begun; between two turns `turn` steps,
-- and `round` more where a round begins; within a turn `sub` of one.
function AR.StepNow()
    local st = AR.State
    local step = (st.step or AR.STEP) / AR.Speed()
    local ev = st.state == "fight" and type(st.result) == "table" and st.result.events or nil
    local p = ev and plain(st.at) and ev[st.at - 1] or nil
    if type(p) ~= "table" or p.tn == nil then return step end
    local e, B = ev[st.at], AR.BEAT
    if type(e) ~= "table" then return step * B.turn end
    if e.tn == p.tn and e.k ~= "time" then return step * B.sub end
    if e.r ~= p.r then return step * (B.turn + B.round) end
    return step * B.turn
end
-- THE ROUND'S PLAN AND THE ORDER'S PIPS (0.1.1041). The player: "for the
-- battle turns, i would like to have an order pip at the top left of each
-- card, and have each card expanded. this isn't as interactive as octopath
-- or other games would be, so i don't need to see the next round's order.
-- but i do think it's interesting to see what the round's plan is, to see
-- who will use which abilities." So:
--   EVERY ROW of the strip is open: its number in the round's order (a
--     pip at its top left), its name, and WHAT IT WILL DO: the ability's
--     mark and name and whom it is for. Until 0.1.1041 only the row acting
--     said so, and the others were a name. A row that has acted keeps what
--     it did and what came of it.
--   THE SAME PIP stands on the top left corner of each card at the table
--     (AR.OrderPips): which turn of the round is that card's.
--   THE ROUND AFTER is told no more (AR.NextOrder, the faint rows).
-- Whose reading is whose: "each card expanded" is read as each ROW of the
-- strip; the pips on both the rows and the table's cards, and the row's
-- suit giving way to the pip, are Claude's.
-- WHERE THE PLAN COMES FROM (AR.StripPlan): by the rules a fight is whole
-- when it begins, so a turn still to come is read out of what will happen
-- (AR.TurnOf), and is what that card DOES, not a guess. Two things are held
-- back so the strip does not tell a blow before it lands: a turn that will
-- be lost to a stun is blank until the card is stunned, and a card that
-- will fall before its turn is blank. By hand nothing ahead is known, and a
-- row says what it does when it has done it.
function AR.StripPlan(R, ev, at)
    if type(R) ~= "table" or type(ev) ~= "table" or not plain(at) then return 0 end
    local n, x = 0, at
    while type(ev[x]) == "table" and ev[x].r == R.r do
        local v = ev[x]
        if v.by ~= nil and v.k ~= "time" then
            local o = AR.TurnOf(ev, x)
            for _, row in ipairs(R.rows) do
                if row.i == o.by and row.st == "wait" and (row.plan == nil or row.plan.tn == o.tn) then
                    if not row.plan then n = n + 1 end
                    row.plan = o
                    break
                end
            end
            x = o.last + 1
        else
            x = x + 1
        end
    end
    return n
end
-- What a row that waits says it will do: nothing for a turn that will be
-- lost, unless the card is stunned already.
function AR.PlanShown(x)
    local o = type(x) == "table" and x.plan or nil
    if type(o) ~= "table" then return nil end
    if o.kind == "skip" then
        local st = type(S.sts) == "table" and S.sts[x.i] or nil
        if not (type(st) == "table" and st.stun) then return nil end
    end
    return o
end
-- A pip of the order: a disc with a number. `now`: the one acting, lit.
-- POINTS TO PLACE ARE A PIP (0.1.1044). They were words: "1 to place" at
-- the top right of a page's STATS, and "Level 2 · 2/60 · 1 to place" under
-- a card at the table. The player, with both: "this "one to place" text,
-- let's change that instead to the icon we use for the notification for
-- talent point available and pip it on the corner of the panels where
-- they read presently". That icon is Extras.lua's talent mark
-- (micro_talent). So: a pip with it, gold, on the top right corner of the
-- STATS box (how many wait is its tooltip) and of each card at the table
-- that has points waiting, between fights (AR.PointPips; the order's pip
-- has the top left in a fight). Where the words stood in a LINE (the deck's
-- own points beside its finds, the row on a card's back) the mark and the
-- number stand, no words. Claude's: the top right for a card (its words
-- stood under it, in the middle); icon alone, no number in the pip; the
-- sizes; and that the deck list's gold "Lv 2+" stays as it is.
AR.POINT = { icon = "micro_talent", pip = 18, glyph = 11, at = 4, cardAt = 3, empty = 0.8 }
function AR.PointPip(parent, size)
    local p = AR.PipMake(parent, size, 8)
    p.num:Hide()
    p.glyph = p:CreateTexture(nil, "OVERLAY")
    p.glyph:SetTexture(MEDIA .. AR.POINT.icon .. ".tga")
    p.glyph:SetSize(AR.POINT.glyph, AR.POINT.glyph)
    p.glyph:SetPoint("CENTER", p, "CENTER", 0, 0)
    p.glyph:SetVertexColor(GOLD[1], GOLD[2], GOLD[3], 1)
    p.edge:SetVertexColor(GOLD[1], GOLD[2], GOLD[3], 1)
    p.disc:SetVertexColor(0.05, 0.05, 0.06, 1)
    return p
end
function AR.PointSet(p, n)
    if not p then return false end
    n = (plain(n) and n > 0) and floor(n) or 0
    p.n = n
    p:SetShown(n > 0)
    return n > 0
end
-- (on the cards at the table: only between fights, only the party's)
function AR.PointPips()
    local shown = 0
    for _, c in ipairs(cards or {}) do
        if c.toPlace then c.toPlace:Hide() end
    end
    if S.state ~= "ready" then return 0 end
    for i = 1, AR.PARTY do
        local c, card = cards[i], S.cards and S.cards[i]
        local n = (c and card and S.party[i]) and AR.Owed(card) or 0
        if n > 0 then
            if not c.toPlace then
                c.toPlace = AR.PointPip(c, AR.POINT.pip)
                c.toPlace:SetFrameLevel(c:GetFrameLevel() + 13)
            end
            local k = (plain(c.k) and c.k > 0) and c.k or 1
            c.toPlace:SetScale(1 / k)
            c.toPlace:ClearAllPoints()
            c.toPlace:SetPoint("CENTER", c, "TOPRIGHT", -AR.POINT.cardAt * k, -AR.POINT.cardAt * k)
            AR.PointSet(c.toPlace, n)
            shown = shown + 1
        end
    end
    return shown
end
function AR.PipMake(parent, size, font)
    local p = CreateFrame("Frame", nil, parent)
    p:SetSize(size, size)
    p.edge = p:CreateTexture(nil, "ARTWORK", nil, 1)
    p.edge:SetTexture(MEDIA .. "circle.tga")
    p.edge:SetAllPoints(p)
    p.disc = p:CreateTexture(nil, "ARTWORK", nil, 2)
    p.disc:SetTexture(MEDIA .. "circle.tga")
    p.disc:SetPoint("TOPLEFT", p, "TOPLEFT", 1.5, -1.5)
    p.disc:SetPoint("BOTTOMRIGHT", p, "BOTTOMRIGHT", -1.5, 1.5)
    p.num = text(p, font, true)
    p.num:SetPoint("CENTER", p, "CENTER", 0, 0)
    p:Hide()
    return p
end
function AR.PipSet(p, n, st)
    if not p then return false end
    local now = st == "now"
    p.edge:SetVertexColor(GOLD[1], GOLD[2], GOLD[3], 1)
    if now then p.disc:SetVertexColor(GOLD[1], GOLD[2], GOLD[3], 1) else p.disc:SetVertexColor(0.05, 0.05, 0.06, 1) end
    p.num:SetText(tostring(n))
    if now then p.num:SetTextColor(0.05, 0.05, 0.06) else p.num:SetTextColor(GOLD[1], GOLD[2], GOLD[3]) end
    p.n, p.st = n, st
    p:Show()
    return true
end
-- The strip's state from the event shown (number `at` of the fight's, or
-- one made up): a round's first makes its rows; the one whose turn it is
-- is `now`, those before it `done`; one that fell this round is in `fell`
-- (drawn struck out, but while its own turn lasts).
function AR.StripStep(e, at)
    if type(e) ~= "table" or not plain(e.r) then return S.strip end
    local ev = S.result and S.result.events or nil
    local mine = ev and ev[at] == e
    local R = S.strip
    if type(e.order) == "table" or not R or R.r ~= e.r then
        R = { r = e.r, rows = {}, res = {}, subs = {}, fell = {} }
        for j, i in ipairs(type(e.order) == "table" and e.order or { e.by }) do R.rows[j] = { i = i, st = "wait" } end
        R.lit = AR.BEAT.lit
        S.strip = R
    end
    -- (what the rows still waiting will do, as far as the fight is told)
    if mine then AR.StripPlan(R, ev, at) end
    if e.by ~= nil and (R.tn ~= e.tn or R.by ~= e.by or not R.cur) then
        -- (a turn begins: its row, the next of that fighter's still waiting)
        local found
        for j = 1, #R.rows do
            if R.rows[j].i == e.by and R.rows[j].st == "wait" then found = j break end
        end
        if not found then
            R.rows[#R.rows + 1] = { i = e.by, st = "wait" }
            found = #R.rows
        end
        for j = 1, found - 1 do R.rows[j].st = "done" end
        R.rows[found].st = "now"
        R.cur, R.tn, R.by, R.res, R.subs = found, e.tn, e.by, {}, {}
        R.held = nil
        R.turn = mine and AR.TurnOf(ev, at) or AR.TurnOf({ e }, 1)
        -- (the row keeps what it did and what came of it, and to whom)
        R.rows[found].turn, R.rows[found].res, R.rows[found].subs = R.turn, R.res, R.subs
    elseif R.asked then
        -- (the turn the table asked about: now it is known what it was)
        R.turn = mine and AR.TurnOf(ev, at) or AR.TurnOf({ e }, 1)
        if R.cur and R.rows[R.cur] then R.rows[R.cur].turn = R.turn end
    end
    R.asked = nil
    if e.k == "down" and plain(e.t) then R.fell[e.t] = true end
    local word, col = AR.TurnResult(e)
    if word and e.by ~= nil then
        R.res[#R.res + 1] = hex(col) .. word .. "|r"
        AR.StripSub(R, e, R.res[#R.res])
    end
    return R
end
-- A LINE FOR EACH ONE A TURN WAS ABOUT (0.1.1118; `AR.TARGET_LINES = nil`:
-- one line, as before). The player, with pictures of two rows that read
-- "-9 Burn -5 Burn -8 B..." and five "-1" marks cut short: "is there a
-- better and more readable way to represent these multi-targets?", and of
-- the three ways drawn (each thing once; totals; a line per target):
-- "Build C". What came of a turn was one line, every event's word after
-- the last, cut where the row ended; whose "-9" it was stood nowhere. Now
-- the words are kept by the one each is about (`R.subs`: the one hit,
-- healed, marked or fallen; the one acting for what it does to itself),
-- in the order they were first said, and a turn that was about more than
-- one has a line for each: the name left, dim, what it got right. A turn
-- about one keeps its one line (the row's second line already names it).
-- `lines`: the most a row shows, the last then saying how many more.
AR.TARGET_LINES = true
function AR.StripSub(R, e, w)
    if type(R) ~= "table" or type(R.subs) ~= "table" or type(e) ~= "table" or w == nil then return nil end
    local who = plain(e.t) and e.t or (plain(e.a) and e.a or e.by)
    if who == nil then return nil end
    for _, s in ipairs(R.subs) do
        if s.i == who then
            s[#s + 1] = w
            return s
        end
    end
    R.subs[#R.subs + 1] = { i = who, w }
    return R.subs[#R.subs]
end
-- The lines of a turn, { name, what it got }; nil where it was about one.
function AR.StripLines(subs, all)
    if not AR.TARGET_LINES or type(subs) ~= "table" or #subs < 2 then return nil end
    local most, out = AR.BEAT.lines, {}
    for j, s in ipairs(subs) do
        if j > most then break end
        out[j] = { AR.Shown(type(all) == "table" and all[s.i] or nil) or "", table.concat(s, " ") }
    end
    if #subs > most then out[most] = { "+" .. (#subs - most + 1), "" } end
    return out
end
-- (a row's lines drawn: each by its two top corners, the name cut where
-- what it got begins)
function AR.StripRowLines(r, L)
    local B = AR.BEAT
    r.tl = r.tl or {}
    for k, ln in ipairs(L or {}) do
        local t = r.tl[k]
        if not t then
            t = { n = text(r, 9, false, T.textDim), v = text(r, 9, true) }
            t.n:SetJustifyH("LEFT")
            t.n:SetWordWrap(false)
            t.v:SetJustifyH("RIGHT")
            t.v:SetWordWrap(false)
            r.tl[k] = t
        end
        local y = -(B.resY + (k - 1) * B.lineH)
        t.v:ClearAllPoints()
        t.v:SetPoint("TOPRIGHT", r, "TOPRIGHT", -6, y)
        t.v:SetText(ln[2])
        t.n:ClearAllPoints()
        t.n:SetPoint("TOPLEFT", r, "TOPLEFT", 8, y)
        t.n:SetPoint("TOPRIGHT", t.v, "TOPLEFT", -4, 0)
        t.n:SetText(ln[1])
        t.n:Show()
        t.v:Show()
    end
    for k = #(L or {}) + 1, #r.tl do
        r.tl[k].n:Hide()
        r.tl[k].v:Hide()
    end
end
-- By hand, a card of yours is asked what it does (`q`, the fight's
-- question): the strip shows the round and that card's row as the one
-- acting, before anything of its turn is said.
-- A ROW OPENS ON A CLICK, AND THE LIST SCROLLS (0.1.1122; `AR.STRIP_OPEN =
-- nil`: neither). The player, with a picture of a round of eleven whose
-- ten rows that had acted were their names alone: "if we're not going to
-- keep these action cards open, let me click them to expand, and add a
-- scrollbar that functions as needed". The list still shuts rows of itself
-- to fit its room (`P.tight`); now a click on a row opens it (what it did,
-- to whom, what came of it; one that waits, what it will do) or shuts an
-- open one (`x.open`: true, false, nil for as the list has it; kept for
-- the round), whatever the list would do. Where the rows then need more
-- than the room, the list scrolls: by the wheel, with a thumb beside it
-- that is there only then (`R.scroll`, `R.over`, in the room's points).
-- The one acting is kept in sight as turns pass, until the list is moved
-- or a row clicked (`R.held`), and again from the next turn. The row
-- acting is always open; a row that has nothing to show (one that fell
-- before it acted, one whose plan is not known) takes no click. A row
-- partly out of the room takes none either: one cut off must not lie
-- unseen over the buttons above. `wheel`: points a notch; `bar`, `gap`,
-- `min`: the thumb; `lit`: an opened row's, where one done is dim. The
-- following, the lighter edge under the mouse and the numbers: this
-- thread's.
AR.STRIP_OPEN = { wheel = 30, bar = 3, gap = 3, min = 14, lit = 0.9, edge = { 0.42, 0.42, 0.46 } }
-- (the row of the round that the frame `r` shows, if a click can open or
-- shut it)
function AR.StripCan(r)
    local R, O = S.strip, AR.STRIP_OPEN
    local x = (O and R and type(r) == "table" and plain(r.n)) and R.rows[r.n] or nil
    if not x or r.st == "now" or r.inside == false then return nil end
    -- (nothing to open; one shut by a click opens again all the same)
    if not r.big and x.open ~= false then
        if r.st == "out" and not x.turn then return nil end
        if r.st == "wait" and not AR.PlanShown(x) then return nil end
    end
    return x
end
function AR.StripToggle(r)
    local x = AR.StripCan(r)
    if not x then return false end
    x.open = not r.big
    S.strip.held = true
    AR.StripPaint()
    return true
end
function AR.StripScroll(delta)
    local R, O = S.strip, AR.STRIP_OPEN
    if not O or not R or not plain(delta) or not plain(R.over) or R.over <= 0 then return false end
    local to = max(0, min(R.over, (R.scroll or 0) - delta * O.wheel))
    if to == R.scroll then return false end
    R.scroll, R.held = to, true
    AR.StripPaint()
    return true
end
function AR.StripAsk(q)
    local d = type(q) == "table" and q.def or nil
    if type(d) ~= "table" or not plain(d.r) or not plain(q.a) then return false end
    local e = { by = q.a, r = d.r, tn = d.tn }
    if not S.strip or S.strip.r ~= d.r then e.order = d.order end
    local R = AR.StripStep(e)
    R.asked = true
    return AR.StripPaint()
end
-- The strip's frames: the round's number over rows; made when a fight is
-- first shown.
function AR.StripMake()
    if win.strip ~= nil then return win.strip end
    win.strip = false
    local L, B = AR.Layout, AR.BEAT
    local top = B.top + (AR.CTL and AR.CTL.row or 0)
    local P = CreateFrame("Frame", nil, win)
    P:SetSize(B.w, L.panelH - top)
    P:SetPoint("TOP", win, "TOPLEFT", (L.partyX + L.partyW + L.bossX) / 2, -(L.top + top))
    P:SetFrameLevel(win:GetFrameLevel() + 3)
    P.rows = {}
    -- (AR.STRIP_OPEN: the rows in a frame that cuts them at the room's
    -- edges, the wheel, the thumb beside the room)
    local O = AR.STRIP_OPEN
    if O then
        P.clip = CreateFrame("Frame", nil, P)
        P.clip:SetAllPoints(P)
        if P.clip.SetClipsChildren then pcall(P.clip.SetClipsChildren, P.clip, true) end
        if P.EnableMouseWheel then P:EnableMouseWheel(true) end
        P:SetScript("OnMouseWheel", function(_, delta) AR.StripScroll(delta) end)
        P.thumb = P:CreateTexture(nil, "OVERLAY")
        P.thumb:SetColorTexture(1, 1, 1, 0.22)
        P.thumb:SetWidth(O.bar)
        P.thumb:Hide()
    end
    for j = 1, B.most do
        local r = CreateFrame("Frame", nil, P.clip or P)
        r:SetSize(B.w, B.rowH)
        if O then
            if r.EnableMouse then r:EnableMouse(true) end
            r:SetScript("OnMouseUp", function(self) AR.StripToggle(self) end)
            r:SetScript("OnEnter", function(self)
                if AR.StripCan(self) then self.edge(O.edge[1], O.edge[2], O.edge[3], 1) end
            end)
            r:SetScript("OnLeave", function(self)
                if self.st == "now" then self.edge(GOLD[1], GOLD[2], GOLD[3], 1) else self.edge(0.2, 0.2, 0.22, 1) end
            end)
        end
        r.edge = ns.RoundedRect(r, -8, 0, 5, 0.2, 0.2, 0.22, 1)
        r.fill = ns.RoundedRect(r, -7, 1, 4, 0.075, 0.075, 0.085, 1)
        r.bar = r:CreateTexture(nil, "ARTWORK")
        r.bar:SetColorTexture(1, 1, 1, 1)
        r.bar:SetWidth(2)
        -- (its turn's number; a skull in that place for one that fell)
        r.pip = AR.PipMake(r, B.pip, 9)
        r.pip:SetPoint("TOPLEFT", r, "TOPLEFT", 6, -2.5)
        r.icon = r:CreateTexture(nil, "ARTWORK")
        r.icon:SetSize(11, 11)
        r.icon:SetPoint("TOPLEFT", r, "TOPLEFT", 8, -4.5)
        r.name = text(r, 9, true)
        -- (each line by its two TOP corners: a second anchor at the row's
        -- middle would stretch a line down a taller row, over the next)
        r.name:SetPoint("TOPLEFT", r, "TOPLEFT", 26, -5)
        r.name:SetPoint("TOPRIGHT", r, "TOPRIGHT", -6, -5)
        r.name:SetJustifyH("LEFT")
        r.name:SetWordWrap(false)
        r.what = text(r, 9, true, GOLD)
        r.what:SetPoint("TOPLEFT", r, "TOPLEFT", 8, -22)
        r.what:SetPoint("TOPRIGHT", r, "TOPRIGHT", -6, -22)
        r.what:SetJustifyH("LEFT")
        r.what:SetWordWrap(false)
        r.res = text(r, 9, true)
        r.res:SetPoint("TOPLEFT", r, "TOPLEFT", 8, -39)
        r.res:SetPoint("TOPRIGHT", r, "TOPRIGHT", -6, -39)
        r.res:SetJustifyH("LEFT")
        r.res:SetWordWrap(false)
        r:Hide()
        P.rows[j] = r
    end
    P:Hide()
    win.strip = P
    return P
end
-- The strip drawn from its state. A row acting, and one that has acted,
-- is three lines (its name; what it does and to whom; what came of it); one
-- that waits is two (its name; what it will do); one that fell is its name.
-- Where a round is too long for the strip's room, the rows that have acted
-- fall back to their names (`P.tight` 1), and if that is not enough those
-- that wait do too (2).
function AR.StripPaint()
    local R = S.strip
    local P = AR.StripMake()
    if not P then return false end
    if not R then
        P:Hide()
        return false
    end
    local B, all = AR.BEAT, S.all or {}
    -- (a row acting or done is as high as its lines: AR.StripLines)
    -- (`own`: as the player has it, opened or shut by a click)
    local O = AR.STRIP_OPEN
    local function high(st, lv, x, own)
        local open
        if own and O and x and st ~= "now" then open = x.open end
        if open == false then return B.rowH end
        if st == "out" then
            if not (open and x.turn) then return B.rowH end
            st = "done"
        elseif open == nil and ((lv >= 1 and st == "done") or (lv >= 2 and st == "wait")) then
            return B.rowH
        end
        if st ~= "now" and st ~= "done" then return B.midH end
        local Ls = x and AR.StripLines((st == "now" and R.subs) or x.subs, all) or nil
        return B.bigH + (Ls and (#Ls - 1) * B.lineH or 0)
    end
    local function stOf(x) return (R.fell[x.i] and x.st ~= "now") and "out" or x.st end
    local room, tight = AR.Layout.panelH - B.top - (AR.CTL and AR.CTL.row or 0), 0
    for lv = 0, 2 do
        local need = 0
        for j, x in ipairs(R.rows) do
            if j <= B.most then need = need + high(stOf(x), lv, x) + B.gap end
        end
        tight = lv
        if need - B.gap <= room then break end
    end
    -- (each row's height and how far down the list it begins; what the
    -- list needs beyond its room, and how far it is moved: AR.STRIP_OPEN)
    local hs, ys, y, cur = {}, {}, 0, nil
    for j, x in ipairs(R.rows) do
        if j <= B.most then
            local st = stOf(x)
            hs[j], ys[j] = high(st, tight, x, true), y
            y = y + hs[j] + B.gap
            if st == "now" then cur = j end
        end
    end
    local need = max(0, y - B.gap)
    local over = O and max(0, need - room) or 0
    local at = min(over, max(0, plain(R.scroll) and R.scroll or 0))
    if O and cur and not R.held then
        if ys[cur] < at then at = ys[cur] elseif ys[cur] + hs[cur] > at + room then at = min(over, ys[cur] + hs[cur] - room) end
    end
    R.scroll, R.over = at, over
    local n = 0
    local function row(j, x, st)
        if n >= B.most then return end
        n = n + 1
        local i = x.i
        local r, f = P.rows[n], all[i]
        local foe = i > #(S.party or {})
        local side = foe and RED or T.accent
        local now = st == "now"
        local h = hs[j]
        r:ClearAllPoints()
        r:SetPoint("TOP", P, "TOP", 0, -(ys[j] - at))
        r:SetHeight(h)
        r.bar:ClearAllPoints()
        r.bar:SetPoint("TOP" .. (foe and "RIGHT" or "LEFT"), r, "TOP" .. (foe and "RIGHT" or "LEFT"), foe and -2 or 2, -4)
        r.bar:SetPoint("BOTTOM" .. (foe and "RIGHT" or "LEFT"), r, "BOTTOM" .. (foe and "RIGHT" or "LEFT"), foe and -2 or 2, 4)
        r.bar:SetVertexColor(side[1], side[2], side[3], 1)
        if st == "out" then
            r.icon:SetTexture(MEDIA .. "micro_skull.tga")
            r.icon:SetVertexColor(T.textDim[1], T.textDim[2], T.textDim[3], 1)
            r.pip:Hide()
        else
            AR.PipSet(r.pip, j, st)
        end
        r.icon:SetShown(st == "out")
        r.name:SetText(AR.Shown(f) or "")
        local nc = now and { 1, 1, 1 } or T.text
        r.name:SetTextColor(nc[1], nc[2], nc[3])
        if now then r.edge(GOLD[1], GOLD[2], GOLD[3], 1) else r.edge(0.2, 0.2, 0.22, 1) end
        -- (what it does: the turn itself once it has begun, the plan before)
        local o
        if now then o = R.turn elseif st == "done" or (st == "out" and h >= B.bigH) then o = x.turn else o = AR.PlanShown(x) end
        local says = ""
        if h >= B.midH and o then
            local word, mark, to = AR.TurnWords(o, all)
            says = (mark and (AR.Ico(mark[1], mark[2], 11) .. " ") or "") .. (word or "") .. (to and (hex(T.textDim) .. "  >  |r" .. hex(T.text) .. to .. "|r") or "")
        end
        r.what:SetText(says)
        local wc = now and GOLD or T.text
        r.what:SetTextColor(wc[1], wc[2], wc[3])
        r.what:SetShown(h >= B.midH)
        local Ls = h >= B.bigH and AR.StripLines((now and R.subs) or x.subs, all) or nil
        r.res:SetShown(h >= B.bigH and not Ls)
        if h >= B.bigH then r.res:SetText(table.concat((now and R.res) or x.res or {}, "  ")) end
        AR.StripRowLines(r, Ls)
        r.st, r.i, r.n, r.plan = st, i, j, (st == "wait") and o or nil
        r:SetAlpha((st == "done" or st == "out") and ((O and x.open == true) and O.lit or B.done) or 1)
        -- (one wholly out of the room is not there; one partly out takes
        -- no click)
        r.big = h > B.rowH
        r.inside = ys[j] - at >= 0 and ys[j] - at + h <= room + 0.5
        if O and r.EnableMouse then r:EnableMouse(r.inside) end
        r:SetShown(not O or (ys[j] - at + h > 0 and ys[j] - at < room))
    end
    for j, x in ipairs(R.rows) do row(j, x, stOf(x)) end
    for j = n + 1, #P.rows do P.rows[j]:Hide() end
    P.shownRows, P.tight = n, tight
    if P.thumb then
        P.thumb:SetShown(over > 0)
        if over > 0 then
            local th = max(O.min, room * room / need)
            P.thumb:SetHeight(th)
            P.thumb:ClearAllPoints()
            P.thumb:SetPoint("TOPLEFT", P, "TOPRIGHT", O.gap, -((room - th) * at / over))
        end
    end
    P:Show()
    win.vs:Hide()
    AR.OrderPips()
    return true
end
-- THE ORDER ON THE TABLE: on the top left corner of each card that has a
-- turn this round, the number of that turn (the next it has, where it has
-- two; its last when all are done, dim); lit while it acts; none for a card
-- that fell, and none outside a fight (the strip is painted as a fight
-- ends, and that takes them down). One size on the screen whatever the
-- card's (a party's card is drawn small, a pack's smaller, a boss's large).
function AR.OrderPips()
    local B = AR.BEAT
    local R = S.state == "fight" and S.strip or nil
    local of = {}
    if R then
        for j, x in ipairs(R.rows) do
            local was = of[x.i]
            if not R.fell[x.i] and (not was or was.st == "done") then of[x.i] = { n = j, st = x.st } end
        end
    end
    local shown = 0
    for _, c in ipairs(cards) do
        if c.order then c.order:Hide() end
    end
    for i, o in pairs(of) do
        local c = cardOf(i)
        if c then
            if not c.order then
                c.order = AR.PipMake(c, B.cardPip, 11)
                c.order:SetFrameLevel(c:GetFrameLevel() + 13)
            end
            local k = (plain(c.k) and c.k > 0) and c.k or 1
            c.order:SetScale(1 / k)
            c.order:ClearAllPoints()
            c.order:SetPoint("CENTER", c, "TOPLEFT", B.pipAt * k, -B.pipAt * k)
            AR.PipSet(c.order, o.n, o.st)
            c.order:SetAlpha(o.st == "done" and B.pipDone or 1)
            shown = shown + 1
        end
    end
    return shown
end
-- What is on a card, as marks down the right of its picture under its
-- suit: a disc, the status's mark in its colour, the turns left. `t`:
-- { status = turns } or nothing. Each names itself when pointed at, and
-- takes no click from the card under it.
-- WHAT IS PUT ON A CARD IS SEEN AS IT LANDS (0.1.1045). The player: "there's
-- no indication that a buff is placed on anyone from what i can tell
-- (regen, rally, quicken, etc)". There was one, late and quiet: the fight
-- tells what is on each card only as a turn ENDS, so a mark came a beat
-- after the thing, as a dark disc among the picture's others; the word
-- that rose with it was under two others (see AR.FLOAT); and an ability
-- that cuts cooldowns (Rally, Quicken) said nothing at all on those it was
-- for. Now: the status's event carries its turns (`e.n`) and its mark is
-- on the card AT that event (AR.StsAdd; the turn's end still sets all of
-- them right); a mark that is new on a card SWELLS as it comes (`pop`,
-- `grow`) and each has a ring in its own colour; and cooldowns cut are an
-- event of their own ("cool": the discs of the one it was for count down
-- at once, and a spiral with "-1" rises). The looks: Claude's.
function AR.StsAdd(i, k, n, v)
    if not (plain(i) and str(k) and plain(n) and n > 0) then return false end
    -- (what it is worth, beside it: AR.AMOUNTS; none where the event has none)
    local amt = {}
    for j, t in pairs(type(S.amt) == "table" and S.amt or {}) do amt[j] = t end
    local mine = {}
    for kk, x in pairs(type(amt[i]) == "table" and amt[i] or {}) do mine[kk] = x end
    mine[k] = plain(v) and v > 0 and v or nil
    amt[i] = mine
    S.amt = amt
    local now = {}
    for j, t in pairs(type(S.sts) == "table" and S.sts or {}) do now[j] = t end
    local row = {}
    for kk, v in pairs(type(now[i]) == "table" and now[i] or {}) do row[kk] = v end
    row[k] = n
    now[i] = row
    S.sts = now
    return true
end
-- EVERY STATUS LANDS, THE OLDER ONES TOO (0.1.1050). The player: "i want to
-- have debuffs also placed on cards please so for example i can see when
-- something is hexed or stunned, with tooltips and counters for how many
-- rounds it lasts". READ: the marks were there (AR.Chips: a disc down the
-- right of the picture, its turns in the corner, named when pointed at),
-- and since 0.1.1045 a status of the newer kind came AS it was put (an
-- "fx" event). But a Stun, a Hex, a Venom, a Plague, a Bane and a Guard
-- are the fight's older events: they carried no turns, so their mark came
-- only as the turn ENDED, without the swell, under a name the ability does
-- not have (a Hex leaves "Blind"). Now those events say their turns too
-- (`e.n`) and put their mark at once (AR.CHIP.lands); the corner's number
-- is outlined and a size up (`num`). WHAT THE PLAYER SAW IS NOT KNOWN
-- (whether no mark at all, or one not noticed): `MinimalUIDB.arenachips`
-- counts every mark that came onto a card, by its kind: READ IT if marks
-- are still said to be missing.
function AR.ChipNote(k)
    if not MinimalUIDB or not str(k) then return end
    local t = MinimalUIDB.arenachips
    if type(t) ~= "table" then
        t = {}
        MinimalUIDB.arenachips = t
    end
    t[k] = (t[k] or 0) + 1
end
function AR.ChipsRun(c, dt)
    local H, n = AR.CHIP, 0
    for _, b in ipairs(c.chips or {}) do
        if b.popT then
            b.popT = b.popT + dt
            local u = b.popT / H.pop
            if u >= 1 or not b:IsShown() then
                b.popT = nil
                b:SetScale(1)
            else
                b:SetScale(1 + H.grow * (1 - u) * (1 - u))
                n = n + 1
            end
        end
    end
    return n
end
function AR.Chips(c, t, amt)
    if type(c) ~= "table" then return 0 end
    local H = AR.CHIP
    local list = {}
    for _, k in ipairs(H.order) do
        if type(t) == "table" and plain(t[k]) and t[k] > 0 and H.mark[k] then list[#list + 1] = k end
    end
    if #list == 0 and not c.chips then return 0 end
    c.chips = c.chips or {}
    for j = 1, max(#list, #c.chips) do
        local k = j <= H.most and list[j] or nil
        local b = c.chips[j]
        if k and not b then
            b = CreateFrame("Frame", nil, c.over or c)
            b:SetSize(H.size, H.size)
            b:SetPoint("TOPRIGHT", c.over or c, "TOPRIGHT", H.x, H.y - (j - 1) * (H.size + H.gap))
            b:SetFrameLevel((c.over or c):GetFrameLevel() + 2)
            b.edge = b:CreateTexture(nil, "ARTWORK", nil, 1)
            b.edge:SetTexture(MEDIA .. "circle.tga")
            b.edge:SetAllPoints(b)
            b.disc = b:CreateTexture(nil, "ARTWORK", nil, 2)
            b.disc:SetTexture(MEDIA .. "circle.tga")
            b.disc:SetVertexColor(0.05, 0.05, 0.06, 1)
            b.disc:SetPoint("TOPLEFT", b, "TOPLEFT", 1.5, -1.5)
            b.disc:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", -1.5, 1.5)
            b.icon = b:CreateTexture(nil, "OVERLAY")
            b.icon:SetSize(H.size - 9, H.size - 9)
            b.icon:SetPoint("CENTER", b, "CENTER", 0, 0)
            b.num = text(b, H.num, true)
            ns:SetFont(b.num, H.num, "OUTLINE", true)
            b.num:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", 3, -3)
            if b.EnableMouse then b:EnableMouse(true) end
            if b.SetMouseClickEnabled then pcall(b.SetMouseClickEnabled, b, false) end
            b:SetScript("OnEnter", function(self) AR.ChipTip(self) end)
            b:SetScript("OnLeave", function() GameTooltip:Hide() end)
            c.chips[j] = b
        end
        if b then
            b.k, b.n = k, k and t[k] or nil
            b.v = k and type(amt) == "table" and amt[k] or nil
            b:SetShown(k ~= nil)
            if k then
                local m = H.mark[k]
                b.icon:SetTexture(MEDIA .. m[1] .. ".tga")
                b.icon:SetVertexColor(m[2][1], m[2][2], m[2][3], 1)
                b.edge:SetVertexColor(m[2][1], m[2][2], m[2][3], H.ring)
                -- (new on this card: it swells as it comes)
                if not (c.chipHad and c.chipHad[k]) then
                    b.popT = 0
                    AR.ChipNote(k)
                end
                -- (the last place says there are more, where there are)
                b.num:SetText((j == H.most and #list > H.most) and "+" or tostring(t[k]))
            end
        end
    end
    c.chipHad = {}
    for _, k in ipairs(list) do c.chipHad[k] = true end
    return min(#list, H.most)
end
-- WHAT A MARK DOES, WITH ITS NUMBER (0.1.1121; `AR.AMOUNTS = nil`: as it
-- was). The player, of a Bleed that said "Is bleeding" and a Regen that
-- said "Is recovering": "is there any way we can instead say "bleeding for
-- N damage per round" "recovery N health per round"". READ: the fight knew
-- the number (a hurt by the round: `fx.v`, a poison's `tickDmg`) and said
-- only how long each thing lasts (`e.sts`). So it says the number beside
-- it (`e.amt` on the same events, `v` on the event a thing lands with),
-- the table keeps it (`S.amt`, AR.StsAdd), a mark holds it (`b.v`) and its
-- tooltip's last line is written with it. "Per round" is true of both: a
-- hurt takes its number and a Regen gives its own once in each round, in
-- the holder's first turn of it. The others that have a number say it the
-- same way (a Shield what it still stops, the shares as an ability's own
-- line has them): this thread's. One without a number says what it said.
AR.AMOUNTS = true
function AR.MarkSays(k, v)
    local fx = AR.FX[k or ""]
    if not fx or not plain(v) or v <= 0 then return nil end
    local n = max(1, floor(v + 0.5))
    -- (AR.REGEN: what is recovered by the round is no whole number any
    -- more, and is said to one place: "1.4")
    if k == "regen" and AR.REGEN and AR.REGEN.frac then
        local t = floor(v * 10 + 0.5)
        return "Recovering " .. (t % 10 == 0 and tostring(t / 10) or (floor(t / 10) .. "." .. (t % 10))) .. " health per round"
    end
    if fx.dot then return fx.is:sub(4, 4):upper() .. fx.is:sub(5) .. " for " .. n .. " damage per round" end
    if k == "regen" then return "Recovering " .. n .. " health per round" end
    if k == "shield" then return "Stops the next " .. n .. " damage" end
    if k == "ward" then return "Takes " .. AR.Pct(v) .. " less" end
    if k == "mark" then return "Takes " .. AR.Pct(v) .. " more" end
    if k == "might" then return "Hits " .. AR.Pct(v) .. " harder" end
    if k == "blur" then return "Missed " .. AR.Pct(v) .. " more" end
    if k == "thorns" then return "Returns " .. AR.Pct(v) .. " of attacks" end
    return nil
end
function AR.ChipTip(b)
    local m = b and b.k and AR.CHIP.mark[b.k]
    if not m then return false end
    local fx = AR.FX[b.k]
    local is = (AR.AMOUNTS and AR.MarkSays(b.k, b.v)) or m[4] or (fx and fx.is and (fx.is:sub(1, 1):upper() .. fx.is:sub(2))) or nil
    -- (a guard and a boon last rounds, an affliction its holder's turns)
    local unit = m[5] or ((fx and not fx.bad) and "round") or "turn"
    local rows = { { (m[3] or (fx and fx.word) or b.k), m[2][1], m[2][2], m[2][3] }, { AR.Ico("micro_hearth") .. " " .. tostring(b.n) .. " " .. unit .. (b.n == 1 and "" or "s"), 0.86, 0.86, 0.9 } }
    if is then rows[#rows + 1] = { is, 0.86, 0.86, 0.9 } end
    return AR.ShowTip(b, rows)
end
-- Every card's marks from what the fight last said is on each.
function AR.ChipsPaint()
    local sts = S.sts
    for i = 1, #(S.all or {}) do
        local c = cardOf(i)
        if c then AR.Chips(c, type(sts) == "table" and sts[i] or nil, type(S.amt) == "table" and S.amt[i] or nil) end
    end
end
-- An event of the fight, for the strip and the marks. `quiet`: skipped to
-- the end, so the state alone is kept and nothing is drawn until the end.
function AR.RoundStep(e, quiet)
    if type(e) ~= "table" then return end
    AR.StripStep(e, S.at)
    local landed = false
    if type(e.sts) == "table" then S.sts, S.amt = e.sts, type(e.amt) == "table" and e.amt or nil
    elseif e.k == "fx" then landed = AR.StsAdd(e.t, e.fx, e.n, e.v)
    elseif AR.CHIP.lands[e.k or ""] then landed = AR.StsAdd(e.k == "guard" and e.a or e.t, AR.CHIP.lands[e.k], e.n, e.v) end
    if e.k == "down" and plain(e.t) and type(S.sts) == "table" then S.sts[e.t] = nil end
    if quiet then return end
    -- (a fault in the strip's drawing is written down; the marks are drawn)
    local ok, err = pcall(AR.StripPaint)
    if not ok and MinimalUIDB then MinimalUIDB.arenaroundfail = tostring(err) end
    if type(e.sts) == "table" or e.k == "down" or landed then AR.ChipsPaint() end
end
-- The fight is over (the strip stays, nobody acting, no marks), or the
-- table is the deck's again (`ready`: the strip goes too).
function AR.RoundEnd(ready)
    S.paused, S.sts, S.sndTurn, S.sndDown = nil, nil, nil, nil
    S.amt = nil
    for i = 1, #cards do
        if cards[i].chips then AR.Chips(cards[i], nil) end
    end
    AR.RoundControls()
    local R = S.strip
    if ready or not R then
        S.strip = nil
        if win and win.strip then win.strip:Hide() end
    else
        for _, row in ipairs(R.rows) do
            if row.st == "now" then row.st = "done" end
        end
        AR.StripPaint()
    end
end
-- PAUSE and STEP: the fight held, and one turn of it shown at a click.
-- A FIGHT BEGINS HELD (0.1.1045). The player: "i want the battle to start
-- as step-through and if we want it to progress automatically, click a
-- button to do so. so opposite of how it's working now". So a fight by the
-- rules begins held: Step shows a turn, and the pill beside it, "Play",
-- lets it run ("Pause" while it runs; "Resume" until now). A fight BY HAND
-- begins running as before, since it stops at each of your cards anyway:
-- Claude's.
-- IT RUNS AGAIN, AND IS HELD AT EACH ROUND'S END (0.1.1117). The player:
-- "auto-pause after each round and let's revert it back to Play being the
-- default instead of Step". So a fight begins running (AR.START_HELD =
-- nil), and one by the rules stops itself once a round's last turn is
-- shown and another round follows (AR.ROUND_HOLD; nil: it runs through):
-- "Play" lets the next round run, Step still shows a turn. A fight by
-- hand is not held: it stops at each of your cards anyway.
AR.START_HELD = nil
AR.ROUND_HOLD = true
-- (`e` was just shown, `n` is what comes next)
function AR.RoundHold(e, n)
    if not AR.ROUND_HOLD or AR.ByHand() or type(e) ~= "table" or type(n) ~= "table" then return false end
    return plain(e.r) and plain(n.r) and n.r > e.r or false
end
-- A round is shown to its end and the fight waits for the next (L.wait):
-- held there, as a round's end is.
function AR.WaitHold()
    local L = S.live
    if not L or L.done or not L.wait or not AR.ROUND_HOLD or AR.ByHand() then return false end
    return not (S.result and S.result.events[S.at])
end
-- Whether the party may leave now: a fight by rules, held between rounds
-- with all of it shown.
function AR.FleeMidCan()
    local L = S.live
    if not AR.FLEE_MID or S.state ~= "fight" or not S.paused or not L or L.done or not L.wait then return false end
    return not (S.result and S.result.events[S.at])
end
-- Whether this is a fight the party may leave between rounds: its Flee
-- stands in the footer for as long, dim while a round is being shown.
function AR.FleeMidOn()
    local L = S.live
    return (AR.FLEE_MID and S.state == "fight" and win and win.fleeMid and L and not L.done and L.wait) and true or false
end
-- What stands leftmost of the footer's pills (`left`), with the explorer's
-- words left of it.
function AR.FootLeft(left, canClear, canFlee)
    if not win or not left or win.footLeft == left then return false end
    win.footLeft = left
    win.clear:SetShown(canClear and true or false)
    win.flee:SetShown(canFlee and true or false)
    win.feats:ClearAllPoints()
    win.feats:SetPoint("RIGHT", left, "LEFT", -16, 0)
    return true
end
-- THE WAY OUT STANDS IN THE FOOTER (0.1.1132), where Flee stands before a
-- fight, in words. It stood as a fifth mark beside Step for one build: the
-- player, with a picture of the row reaching over both sides' edges: "the
-- buttons are bleeding into the adjacent frames a bit when Flee is added
-- in". The room between the sides is 156 wide, the row of five 160, and
-- with "Sure?" on it 176; so the row keeps its four (Claude's pick, over
-- narrowing them all). The first click asks, the second leaves. Returns
-- "ask", true (gone) or false.
function AR:FleeMid()
    if not AR.FleeMidCan() then return false end
    if AR.FLEE_MID.sure and not S.fleeArmed then
        S.fleeArmed = true
        AR.RoundControls()
        AR.Sound("pick")
        return "ask"
    end
    S.fleeArmed = nil
    AR.LiveRun("flee")
    local L = S.live
    if not L or not L.done then return false end
    self:Finish()
    return true
end
function AR.Pause(on)
    if S.state ~= "fight" then return false end
    if on == nil then on = not S.paused end
    S.paused = on and true or nil
    AR.RoundControls()
    AR.Sound("pick")
    return S.paused == true
end
function AR.StepOne()
    if S.state ~= "fight" then return 0 end
    S.paused = true
    -- (the round is shown to its end: the next is fought, AR.FLEE_MID)
    do
        local L = S.live
        if not S.result.events[S.at] and L and not L.done and L.wait then
            S.fleeArmed = nil
            AR.LiveRun()
        end
    end
    local ev, n = S.result.events, 0
    local first = ev[S.at]
    while ev[S.at] and (n == 0 or ev[S.at].tn == first.tn) do
        AR.Step(ev[S.at])
        S.at = S.at + 1
        n = n + 1
    end
    S.clock = 0
    -- (nothing left to show: the fight ends, or asks, as it would by itself)
    if n == 0 then
        local L = S.live
        if L and not L.done then
            -- (held between rounds, AR.FLEE_MID: the next is fought at the next step)
            if L.wait then elseif not L.ask then AR.LiveRest() elseif L.asked ~= L.ask then AR.TurnAsk() end
        else
            AR:Finish()
        end
    end
    AR.RoundControls()
    return n
end
-- THE FIGHT'S CONTROLS ARE ONE ROW OF MARKS (0.1.1118; `AR.CTL = nil`: the
-- two menus and the two pills in words, three rows at the foot of the room
-- between the sides, as before). The player, choosing the line for each
-- target: "let's also move the "By rules", "Speed x1", "Play", and "Step"
-- buttons to make room. also, we can probably icon those." So: one row
-- under the round's number, about the middle: the way's menu (a pointer:
-- by hand; a book: by rules), the speed's ("1x"), and in a fight Play or
-- Pause and Step as marks. Each says its name when pointed at. Play is the
-- light pill while the fight is held, since it now holds itself at every
-- round's end. The strip begins under the row and has the room's whole
-- foot. Where the row stands and the marks are this thread's.
AR.CTL = { row = 22, y = 30, h = 18, gap = 3, icon = 11, pill = 24, pad = 12, dark = { 0.08, 0.08, 0.09 },
    ways = { hand = "micro_pointer", rules = "micro_journal" } }
function AR.CtlFaces()
    local C = AR.CTL
    for _, o in ipairs(AR.SPEEDS) do o.face = C and (tostring(o.k) .. "x") or nil end
    for _, o in ipairs(AR.TURN_WAYS) do o.face = C and AR.Ico(C.ways[o.key], T.text, C.icon) or nil end
end
-- (what one of them is called: a pill's `tip`, a menu's choice as its list has it)
function AR.CtlTip(b)
    local tip = b.tip
    if not tip and type(b.opts) == "table" and type(b.opts.get) == "function" then
        local ok, cur = pcall(b.opts.get)
        for _, o in ipairs(b.opts.options()) do
            if ok and o.key == cur then tip = o.label end
        end
    end
    if not str(tip) then return false end
    return AR.ShowTip(b, { { tip, 1, 1, 1 } })
end
function AR.CtlHook(b)
    local enter, leave = b:GetScript("OnEnter"), b:GetScript("OnLeave")
    b:SetScript("OnEnter", function(self)
        if enter then enter(self) end
        AR.CtlTip(self)
    end)
    b:SetScript("OnLeave", function(self)
        if leave then leave(self) end
        GameTooltip:Hide()
    end)
end
-- (the row laid out by its pieces' widths: the two menus, and in a fight
-- the two pills after them)
function AR.CtlPlace()
    local C = AR.CTL
    if not C or not win or not win.speed or not win.turns then return false end
    local L = AR.Layout
    local fight = S.state == "fight" and win.pause ~= nil and win.stepOne ~= nil
    local all = (win.turns:GetWidth() or 0) + C.gap + (win.speed:GetWidth() or 0)
    if fight then all = all + C.gap + (win.pause:GetWidth() or 0) + C.gap + (win.stepOne:GetWidth() or 0) end
    win.turns:ClearAllPoints()
    win.turns:SetPoint("TOPLEFT", win, "TOPLEFT", (L.partyX + L.partyW + L.bossX) / 2 - all / 2, -(L.top + C.y))
    win.speed:ClearAllPoints()
    win.speed:SetPoint("LEFT", win.turns, "RIGHT", C.gap, 0)
    if win.pause and win.stepOne then
        win.pause:ClearAllPoints()
        win.pause:SetPoint("LEFT", win.speed, "RIGHT", C.gap, 0)
        win.stepOne:ClearAllPoints()
        win.stepOne:SetPoint("LEFT", win.pause, "RIGHT", C.gap, 0)
    end
    return all
end
function AR.RoundControls()
    if not win or not win.pause then return end
    local on = S.state == "fight"
    win.pause:SetShown(on)
    win.stepOne:SetShown(on)
    local C = AR.CTL
    if not C then
        win.pause:SetLabel(S.paused and "Play" or "Pause")
        return
    end
    -- (the way out between rounds: AR.FLEE_MID)
    if win.fleeMid then
        local there, can = AR.FleeMidOn(), AR.FleeMidCan()
        if not can then S.fleeArmed = nil end
        win.fleeMid:SetShown(there)
        win.fleeMid:SetEnabled(can)
        win.fleeMid.primary = (can and S.fleeArmed) or nil
        win.fleeMid:SetLabel(S.fleeArmed and "Sure?" or "Flee")
        if win.fleeMid.Repaint then win.fleeMid:Repaint() end
        if on then AR.FootLeft(there and win.fleeMid or win.go, false, false) end
    end
    local held = S.paused and true or false
    win.pause.primary = (on and held) or nil
    win.pause.tip = held and "Play" or "Pause"
    win.pause:SetLabel(AR.Ico(held and "micro_play" or "micro_pause", held and C.dark or T.text, C.icon), C.pill)
    if win.pause.Repaint then win.pause:Repaint() end
    local okP, errP = pcall(AR.CtlPlace)
    if not okP and MinimalUIDB then MinimalUIDB.arenactlfail = tostring(errP) end
end
-- (the two pills, over the way's menu; with AR.CTL beside the menus)
function AR.MakePause()
    local C = AR.CTL
    win.pause = ns.Pill(win, "Pause", function() AR.Pause() end, C and { h = C.h, pad = C.pad, minW = C.pill } or { h = 18, pad = 9, minW = 60 })
    win.pause:SetFrameLevel(win:GetFrameLevel() + 3)
    win.stepOne = ns.Pill(win, "Step", function() AR.StepOne() end, C and { h = C.h, pad = C.pad, minW = C.pill } or { h = 18, pad = 9, minW = 50 })
    win.stepOne:SetFrameLevel(win:GetFrameLevel() + 3)
    if not C then
        win.pause:SetPoint("BOTTOMRIGHT", win.turns, "TOP", -3, 8)
        win.stepOne:SetPoint("BOTTOMLEFT", win.turns, "TOP", 3, 8)
        return
    end
    win.stepOne.tip = "Step"
    win.stepOne:SetLabel(AR.Ico("micro_step", T.text, C.icon), C.pill)
    AR.CtlHook(win.pause)
    AR.CtlHook(win.stepOne)
end
function AR.Step(e, quiet)
    -- (one more of a pack: on its card before anything is said of it)
    if e.k == "join" then
        local okJ, errJ = pcall(AR.JoinShow, e, quiet)
        if not okJ and MinimalUIDB then MinimalUIDB.arenajoinfail = tostring(errJ) end
    end
    if e.k == "stand" then
        local okS, errS = pcall(AR.RelicShow, e, quiet)
        if not okS and MinimalUIDB then MinimalUIDB.arenarelicfail = tostring(errS) end
    end
    if e.k == "rage" and not quiet then
        local okG, errG = pcall(AR.RageShow, e)
        if not okG and MinimalUIDB then MinimalUIDB.arenaragefail = tostring(errG) end
    end
    local okAct, errAct = pcall(AR.ActShow, e, quiet)
    if not okAct and MinimalUIDB then MinimalUIDB.arenaactfail = tostring(errAct) end
    local okR, errR = pcall(AR.RoundStep, e, quiet)
    if not okR and MinimalUIDB then MinimalUIDB.arenaroundfail = tostring(errR) end
    local A, D = e.a and cardOf(e.a), e.t and cardOf(e.t)
    if e.cd and A and A.marks then coolMarks(A, e.cd, quiet, AR.TurnAfter(S.result and S.result.events, S.at or 1, e.a)) end
    if e.k == "hit" or e.k == "spell" then
        A.dy = 10
        D.dx = 7
        setHealth(D, e.hp)
        local hitCol, hitSize = AR.HitLook(e)
        float(D, (e.soak and e.dmg == 0) and "Absorbed" or AR.HitWords(e), hitCol, hitSize)
        if A.model then AR.MoveShow(A, AR.CastMove(A, e) or AR.AnimFor(A)) end
    elseif e.k == "miss" then
        A.dy = 6
        float(D, "Miss", AR.FLOAT.miss)
    elseif e.k == "tick" then
        setHealth(D, e.hp)
        float(D, "-" .. e.dmg, AR.HurtCol(e.fx), true)
    elseif e.k == "skip" then
        float(A, "Stunned", GOLD)
    elseif e.k == "mend" then
        A.dy = 6
        AR.MoveShow(A, AR.CastMove(A, e))
        setHealth(D, e.hp)
        float(D, "+" .. e.heal, GREEN, true)
    elseif e.k == "guard" then
        A.dy = 8
        float(A, "Guard", GOLD)
    elseif e.k == "use" then
        A.dy = 6
        AR.MoveShow(A, AR.CastMove(A, e))
        -- (the ability's emblem before its name: what a card does is the
        -- thing most easily missed)
        float(A, (AR.MARK[e.d] and (AR.Ico(AR.MARK[e.d][1], AR.MARK[e.d][2], AR.FLOAT.word) .. " ") or "") .. AR.ABIL[e.d].word, GOLD)
    elseif e.k == "fx" then
        float(D, AR.FX[e.fx].word, AR.FX[e.fx].bad and AR.FxCol(e.fx) or GREEN)
    elseif e.k == "regen" then
        setHealth(D, e.hp)
        float(D, "+" .. e.heal, GREEN, true)
    elseif e.k == "cleanse" then
        float(D, "Cleansed", GREEN)
    elseif e.k == "cool" then
        -- (its discs count down at once, and the spiral says by how much)
        if D.marks and type(e.cds) == "table" then coolMarks(D, e.cds, quiet, AR.TurnAfter(S.result and S.result.events, S.at or 1, e.t)) end
        float(D, AR.Ico("micro_hearth", GREEN, AR.FLOAT.word) .. " -" .. tostring(e.n), GREEN)
    elseif e.k == "pay" then
        setHealth(A, e.hp)
        float(A, "-" .. e.dmg, RED, true)
    elseif e.k == "leave" then
        A:SetAlpha(0.38)
        A.under:SetText("Withdrew")
        A.under:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
    elseif e.k == "stun" then
        -- (said by the word that stands on its picture until the turn it
        -- loses, AR.ActShow: no second word rises beside it)
    elseif e.k == "venom" or e.k == "plague" or e.k == "hex" or e.k == "bane" then
        local word = (e.k == "venom" and "Venom") or (e.k == "plague" and "Plague") or (e.k == "hex" and "Hex") or "Bane"
        float(D, word, AR.FxCol(AR.BEAT.leaves[e.k]))
    elseif e.k == "down" then
        setHealth(D, 0)
        D:SetAlpha(0.38)
        D.under:SetText(e.t > #S.party and "Beaten" or "Fallen")
        D.under:SetTextColor(RED[1], RED[2], RED[3])
        if D.model then
            D.model.down, D.model.acting = true, nil
            pcall(D.model.SetAnimation, D.model, AR.ANIM_DEATH)
        end
    end
    win.line:SetText(AR.Words(e, S.all))
    win.line:SetTextColor(T.text[1], T.text[2], T.text[3])
    -- (heard only while the fight is watched step by step; the boss going
    -- down is the win's sound, a moment later)
    if not quiet then
        local key = AR.SND_OF[e.k]
        -- (a hit sounds as what it was made with: 0.1.1051)
        if e.k == "hit" and A then key = AR.HitSound(A.f) end
        if e.k == "fx" then key = AR.FX[e.fx].bad and "curse" or "guard" end
        if e.k == "down" and e.t <= #S.party then key = "fall" end
        if e.k == "down" and e.t > #S.party then
            -- (an enemy down while another stands)
            S.sndDown = (S.sndDown or 0) + 1
            if S.sndDown < #(S.all or {}) - #S.party then key = "slain" end
        end
        -- (ONE SOUND A TURN, its first: 0.1.1029; a fall is always heard)
        if key and key ~= "fall" and key ~= "slain" and e.tn ~= nil then
            if S.sndTurn == e.tn then key = nil
            else
                S.sndTurn = e.tn
                if AR.StunIn(S.result and S.result.events, S.at, e) then key = "stun" end
            end
        end
        if key then AR.Sound(key) end
    end
end
-- The fight is over on the table: who stands, who is gone, what was earned.
function AR:Finish()
    local res = S.result
    S.state = "over"
    S.turn = nil
    pcall(AR.StanceAll)
    pcall(AR.TurnPaint)
    pcall(AR.ActEnd)
    local lost, tired = {}, {}
    local fellWon = false
    -- (`paid`: a fight won, or left between rounds, AR.FLEE_MID: the fallen
    -- earned with the rest and are not spent)
    local fled = AR.FLEE_MID and res.out == "fled" or false
    local paid = res.won or fled
    for i, f in ipairs(S.party) do
        local c = cards[i]
        -- (what the fight cost is on the card now)
        setPips(c.pips, S.cards[i] and AR.Pips(S.cards[i]) or nil)
        -- (a card that fell in a WON fight earned with the rest and paid
        -- AR.FALL pips; in a lost one it is spent)
        if not (res.fell[i] and not paid) and S.spent and S.spent[i] then tired[#tired + 1] = AR.Shown(f) end
        if res.fell[i] and not paid then
            lost[#lost + 1] = AR.Shown(f)
        elseif res.fell[i] then
            local rose = S.rose and S.rose[i] or 0
            c.under:SetText(rose > 0 and "Fell · Level up" or ((fled and S.xp <= 0) and "Fell" or ("Fell · +" .. AR.FellXp(S.xp) .. " xp")))
            fellWon = true
            c.under:SetTextColor((rose > 0 and GOLD or RED)[1], (rose > 0 and GOLD or RED)[2], (rose > 0 and GOLD or RED)[3])
        elseif res.left[i] then
            c.under:SetText("Withdrew")
        elseif paid then
            local rose = S.rose and S.rose[i] or 0
            c.under:SetText(rose > 0 and "Level up" or ((fled and S.xp <= 0) and "Fled" or ("+" .. S.xp .. " xp")))
            c.under:SetTextColor((rose > 0 and GOLD or GREEN)[1], (rose > 0 and GOLD or GREEN)[2], (rose > 0 and GOLD or GREEN)[3])
        else
            c.under:SetText("Still standing")
            c.under:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
        end
    end
    local who = S.boss.list and ("The " .. S.boss.name) or S.boss.name
    local gone = (#lost > 0 and (" Fallen and exhausted: " .. table.concat(lost, ", ") .. ".") or "")
        .. (#tired > 0 and (" Out of vigor: " .. table.concat(tired, ", ") .. ".") or "")
    if res.out == "win" then
        win.line:SetText(who .. " is beaten! " .. S.xp .. " xp to each card that stayed in the fight" .. ((fellWon and AR.FellXp(S.xp) ~= S.xp) and (", " .. AR.FellXp(S.xp) .. " to the fallen.") or ".") .. gone)
        win.line:SetTextColor(GREEN[1], GREEN[2], GREEN[3])
    elseif res.out == "loss" then
        win.line:SetText(who .. " wins." .. gone)
        win.line:SetTextColor(RED[1], RED[2], RED[3])
    elseif fled then
        win.line:SetText("Fled." .. (S.xp > 0 and (" " .. S.xp .. " xp to each card that stayed in the fight.") or "") .. gone)
        win.line:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    else
        win.line:SetText("Time is called with " .. (S.boss.list and ("the " .. S.boss.name) or S.boss.name) .. " still standing. Nothing earned." .. gone)
        win.line:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    end
    self:Refresh()
    -- (kept for the end's own show, AR.EndShow)
    S.endOf = { told = S.ran, found = S.found }
    -- (what the mission made of the fight, AR.RunAfter)
    if S.ran then
        local told = S.ran
        S.ran = nil
        pcall(AR.RunTell, told)
    end
    -- (what the win gave, AR.WinFind)
    if S.found then
        local item = S.found
        S.found = nil
        pcall(AR.TellAbil, item)
    end
    -- (a fight ended by closing the window ends unheard)
    if win:IsShown() then
        AR.Sound(res.out == "win" and "win" or (res.out == "loss" and "loss" or (fled and "unseat" or "time")))
        if res.out == "win" then
            if C_Timer and C_Timer.After then C_Timer.After(AR.CHEER.after, function() pcall(AR.Cheer, res) end) else pcall(AR.Cheer, res) end
        end
        -- (an ability grows by its uses in a fight lost too, 0.1.1018)
        local rose = #(S.grew or {}) > 0
        for i in ipairs(S.party) do
            if paid and S.rose and (S.rose[i] or 0) > 0 then rose = true end
        end
        if res.won or rose then
            local ok, err = pcall(AR.LvShow)
            if not ok and MinimalUIDB then MinimalUIDB.arenalvfail = tostring(err) end
        end
        if rose then
            if C_Timer and C_Timer.After then
                C_Timer.After(AR.SND_LEVEL_AFTER, function() AR.Sound("level") end)
            else
                AR.Sound("level")
            end
        end
    end
    -- (the word, the light and the report: AR.VICTORY)
    do
        local okE, errE = pcall(AR.EndShow, res)
        if not okE and MinimalUIDB then MinimalUIDB.arenaendfail = tostring(errE) end
    end
end
-- The button on the right: fight, skip to the end, or back to the deck.
function AR:Go()
    if S.state == "ready" then
        local a = AR.Bank()
        if a and type(a.meet) == "table" then return self:Fight() end
        -- (a mission chosen or under way: its own next step)
        if a and (type(a.run) == "table" or a.mission ~= nil) then return self:RunGo() end
        return self:Scout()
    end
    if S.state == "fight" then
        -- (a fight in hand: the rules finish it)
        AR.LiveRest()
        local ev = S.result.events
        while S.at <= #ev do
            AR.Step(ev[S.at], true)
            S.at = S.at + 1
        end
        return self:Finish()
    end
    S.state, S.result, S.sig, S.live, S.turn = "ready", nil, nil, nil, nil
    pcall(AR.EndOff)
    self:Refresh()
end
-- THE TABLE GLOWS WHILE A FIGHT IS ON (0.1.1045). The player: "when battle
-- commences, i think we should have a red glow or something happen
-- localized to the panel behind the cards, which resolves itself and fades
-- upon battle end". A soft red light on each side's panel, over its lanes
-- and under its cards, that comes up as the fight begins (`rise` seconds),
-- breathes while it lasts (`breath` of its strength, every `pace`), and
-- goes as it ends (`fall`). All its numbers: Claude's.
AR.HEAT = { rise = 0.6, fall = 1.5, top = 0.34, breath = 0.3, pace = 2.4, inset = 6, col = { 0.95, 0.12, 0.08 } }
-- WHAT A ROW DOES, ON ITS HEADER (0.1.1063). The player: "can we add
-- tooltips to the row headers to indicate what the row position does to
-- attack types and incoming damage types?" Said as the fight has it
-- (AR.Battle: `far`, `inFront`, `reach`, the enemy's targets): from the
-- back what a card does hand to hand lands AR.FAR as hard unless it has
-- reach (a Sorcery card, a hunter, a polearm, a wand, what shoots or is
-- thrown), its spells at full strength (since 0.1.1064: until then they
-- were softer too); the
-- enemy's attacks land in front while anyone stands there, its spells
-- anywhere; a Guard is the front row's. The header is a line of text, so a
-- frame lies over each for the pointer.
function AR.RowTip(row)
    local body, dim = { 0.86, 0.86, 0.9 }, T.textDim
    local foe, own = AR.SIDE.foe, AR.SIDE.own
    local function l(mark, col, words, c) return { AR.Ico(mark, col) .. " " .. words, (c or body)[1], (c or body)[2], (c or body)[3] } end
    if row == "front" then
        return { { "Front row", 1, 1, 1 },
            l("micro_stat_melee", own, "Attacks and spells at full strength"),
            l("micro_skull", foe, "Takes the enemy's attacks"),
            l("micro_stat_spell", foe, "Enemy spells reach either row"),
            l("micro_stat_guard", own, "Guard only from here") }
    end
    return { { "Back row", 1, 1, 1 },
        l("micro_stat_melee", own, "Melee attacks " .. floor((1 - AR.FAR) * 100 + 0.5) .. "% softer"),
        l("micro_stat_spell", own, "Spells at full strength"),
        l("micro_wpn_bow", own, "Attacks at full strength: Sorcery cards, hunters, wand, polearm, bow, gun, crossbow, thrown", dim),
        l("micro_skull", foe, "Not attacked while anyone stands in front"),
        l("micro_stat_spell", foe, "Enemy spells reach either row"),
        l("micro_up", own, "With the front row empty, this is the front row", dim) }
end
function AR.RowTipsMake()
    local p = win and win.partySide
    if not p or p.tips then return p and p.tips end
    p.tips = {}
    for row, fs in pairs({ back = p.label, front = p.front }) do
        local f = CreateFrame("Frame", nil, p)
        f:SetPoint("TOPLEFT", fs, "TOPLEFT", -4, 4)
        f:SetPoint("BOTTOMRIGHT", fs, "BOTTOMRIGHT", 4, -4)
        f:SetFrameLevel(p:GetFrameLevel() + 3)
        f:EnableMouse(true)
        f.row = row
        f:SetScript("OnEnter", function(self) AR.ShowTip(self, AR.RowTip(self.row)) end)
        f:SetScript("OnLeave", function() GameTooltip:Hide() end)
        p.tips[row] = f
    end
    return p.tips
end
function AR.HeatMake()
    if not win then return nil end
    if win.heat then return win.heat end
    local H, list = AR.HEAT, {}
    for _, p in ipairs({ win.partySide, win.bossSide }) do
        local f = CreateFrame("Frame", nil, win)
        f:SetPoint("TOPLEFT", p, "TOPLEFT", H.inset, -H.inset)
        f:SetPoint("BOTTOMRIGHT", p, "BOTTOMRIGHT", -H.inset, H.inset)
        f:SetFrameLevel(win:GetFrameLevel() + 3)
        f.light = f:CreateTexture(nil, "ARTWORK")
        -- (spot.tga: strongest in the panel's middle, nothing at its edge;
        -- halo.tga is a ring, and would be a red oval's outline)
        f.light:SetTexture(MEDIA .. "spot.tga")
        f.light:SetBlendMode("ADD")
        f.light:SetAllPoints(f)
        f.light:SetVertexColor(H.col[1], H.col[2], H.col[3], 0)
        f:Hide()
        list[#list + 1] = f
    end
    win.heat = list
    return list
end
-- Every frame: how strong it is now (0: gone).
function AR.HeatStep(dt)
    local H = AR.HEAT
    local want, cur = S.state == "fight" and 1 or 0, S.heat or 0
    -- (a fight won: the light goes out in gold, AR.VICTORY)
    if want == 1 then S.glow = nil end
    local V = S.glow == "win" and AR.VICTORY or nil
    if cur ~= want then
        cur = want > cur and min(1, cur + dt / H.rise) or max(0, cur - dt / H.fall)
        S.heat = cur
    end
    local a = cur * H.top * (1 - H.breath * (0.5 + 0.5 * math.sin((S.now or 0) * 2 * math.pi / H.pace)))
    local col = V and V.gold or H.col
    if V then a = min(1, cur * H.top * V.flare) end
    for _, f in ipairs(win and win.heat or {}) do
        f:SetShown(cur > 0)
        f.light:SetVertexColor(col[1], col[2], col[3], a)
    end
    return a
end
-- Every frame while the window is up: the fight's steps, the cards' moves,
-- the numbers rising, a foil's shimmer.
function AR.Tick(_, dt)
    if not win then return end
    S.now = (S.now or 0) + dt
    if win.heat then AR.HeatStep(dt) end
    if S.ending then
        local okE, errE = pcall(AR.EndStep, dt)
        if not okE then
            S.ending = nil
            if MinimalUIDB then MinimalUIDB.arenaendfail = tostring(errE) end
        end
    end
    -- (stamina coming back while the window is up: looked at every few
    -- seconds, and the table drawn again when a pip is back or your
    -- resting began or ended)
    S.restClock = (S.restClock or 0) + dt
    if S.restClock >= AR.REST_LOOK then
        S.restClock = 0
        if S.state == "ready" then
            local was = AR.resting
            local ok, got = pcall(AR.RestLook)
            if (ok and got > 0) or was ~= AR.resting then AR:Refresh() end
        end
    end
    -- (the round's number, lit a moment when it changes)
    if S.strip and S.strip.lit and win.act and win.act.round then
        local R = S.strip
        R.lit = R.lit - dt
        local k = max(0, R.lit) / AR.BEAT.lit
        win.act.round:SetTextColor(GOLD[1] + (1 - GOLD[1]) * k, GOLD[2] + (1 - GOLD[2]) * k, GOLD[3] + (1 - GOLD[3]) * k)
        if R.lit <= 0 then R.lit = nil end
    end
    if S.state == "fight" and not S.paused then
        S.clock = S.clock + dt
        if S.clock >= AR.StepNow() then
            local e, L = S.result.events[S.at], S.live
            if e then
                S.clock = 0
                AR.Step(e)
                S.at = S.at + 1
                if AR.RoundHold(e, S.result.events[S.at]) or AR.WaitHold() then
                    S.paused = true
                    AR.RoundControls()
                end
            elseif L and not L.done and L.wait then
                -- (a round shown to its end and not held, or let go on: the
                -- next is fought, AR.FLEE_MID)
                S.clock = 0
                S.fleeArmed = nil
                AR.LiveRun()
                AR.RoundControls()
            elseif L and not L.done then
                -- (all that has happened is shown: a card of yours is up,
                -- and the table waits for you)
                if not L.ask then AR.LiveRest() elseif L.asked ~= L.ask then AR.TurnAsk() end
            else
                S.clock = 0
                AR:Finish()
            end
        end
    end
    if win.act and win.act.on then
        local ok, err = pcall(AR.ActRun, dt)
        if not ok then
            win.act.on = false
            if MinimalUIDB then MinimalUIDB.arenaactfail = tostring(err) end
        end
    end
    for i = 1, #cards do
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
                    local FL = AR.FLOAT
                    if fs.t >= FL.dur then
                        fs:Hide()
                    else
                        if (fs.pushed or 0) < (fs.lift or 0) then fs.pushed = min(fs.lift, (fs.pushed or 0) + dt * FL.catch) end
                        fs:ClearAllPoints()
                        fs:SetPoint("CENTER", c.floatBox or c.over, "CENTER", fs.x, AR.FloatY(fs, true))
                        fs:SetAlpha(fs.t < FL.dur - FL.fade and 1 or max(0, (FL.dur - fs.t) / FL.fade))
                    end
                end
            end
            runMarks(c, dt, S.state == "fight", AR.StepNow())
            if c.model and c.model.acting then AR.AnimRun(c.model, dt) end
            if c.chips then AR.ChipsRun(c, dt) end
            if c.flipT ~= nil or c.backUp then
                if S.state == "fight" then AR.FlipOff(c) else pcall(AR.FlipStep, c, dt) end
            end
            if c.riseTo ~= nil then
                local ok, err = pcall(AR.ActStep, c, dt)
                if not ok then
                    c.riseTo = nil
                    if MinimalUIDB then MinimalUIDB.arenaactfail = tostring(err) end
                end
            end
            if c.lvfx and c.lvfx.on then
                -- (a fault in it ends that card's show, not the table)
                local ok, err = pcall(AR.LvStep, c, dt)
                if not ok then
                    c.lvfx.on = false
                    if MinimalUIDB then MinimalUIDB.arenalvfail = tostring(err) end
                end
            end
            if c.foil and c.rim then
                local k = 0.5 + 0.5 * math.sin(S.now * (c.foilK or 2.2) + i * 1.3)
                c.edge(c.rim[1] + (1 - c.rim[1]) * k * 0.75, c.rim[2] + (0.9 - c.rim[2]) * k * 0.75, c.rim[3] + (0.6 - c.rim[3]) * k * 0.75, 1)
            end
        end
    end
end

-- THE LANES (0.1.1006). The player: "card seat area - swimlanes for card
-- seats for front and back, always visible." A lane for each row, under
-- its heading, from the first seat's top to the side's foot, drawn
-- whether or not anybody stands in it. The cards in a lane stand as
-- before (a row is as long as its cards, at the lane's middle). That
-- version drew no place for a seat (Claude's reading, since corrected
-- by the player): see THE SEATS' OUTLINES below.
-- A DASHED OUTLINE (0.1.1012). The player: "let's make the positions dashed
-- outlines until a card rests there". An outline here is a rounded shape
-- in the rim's colour with a smaller one in the bed's colour over it
-- (ns.RoundedRect twice), so there is no line to dash. The dashes are CUT:
-- small patches in the lane's own colour laid over the rim along its four
-- straight runs, as thick as the rim, never over a corner (the corners'
-- arcs are the dashes there). Shown, the outline reads dashed; hidden, it
-- is whole. A run of `run` units holds n dashes of AR.DASH.len with n + 1
-- equal gaps, a gap at each end, next to the corner's arc.
AR.DASH = { len = 9, gap = 6 }
AR.LANE_FILL = { 0.06, 0.06, 0.07 }
function AR.DashRuns(run)
    local d = AR.DASH
    if not plain(run) or run < d.len + 2 * d.gap then return 0, plain(run) and max(0, run) or 0 end
    local n = floor((run - d.gap) / (d.len + d.gap))
    return n, (run - n * d.len) / (n + 1)
end
-- The cuts for an outline on frame `f`, `w` by `h`, its rim `thick`, its
-- corners `radius`, drawn at sublevel `sub` (over the rim and all that
-- lies on it). Returns the list of patches.
function AR.Dashes(f, w, h, thick, radius, sub)
    local list, col = {}, AR.LANE_FILL
    local function cut(point, x, y, pw, ph)
        local t = f:CreateTexture(nil, "BACKGROUND", nil, sub)
        t:SetColorTexture(col[1], col[2], col[3], 1)
        t:SetSize(pw, ph)
        t:SetPoint(point, f, point, x, y)
        t.side = point
        list[#list + 1] = t
    end
    local n, g = AR.DashRuns(w - 2 * radius)
    for i = 0, n do
        local x = radius + i * (AR.DASH.len + g)
        cut("TOPLEFT", x, 0, g, thick)
        cut("BOTTOMLEFT", x, 0, g, thick)
    end
    n, g = AR.DashRuns(h - 2 * radius)
    for i = 0, n do
        local y = radius + i * (AR.DASH.len + g)
        cut("TOPLEFT", 0, -y, thick, g)
        cut("TOPRIGHT", 0, -y, thick, g)
    end
    return list
end
function AR.DashShow(list, on)
    for _, t in ipairs(type(list) == "table" and list or {}) do t:SetShown(on and true or false) end
end
function AR.MakeLanes()
    win.lanes = {}
    for _, row in ipairs(ROWS) do
        local lane = CreateFrame("Frame", nil, win)
        local sx = spotAt(row, 1)
        lane.row = row
        lane:SetSize(PW + 2 * LANE_PAD, PANEL_H - HEAD + LANE_PAD - LANE_FOOT)
        lane:SetPoint("TOPLEFT", win, "TOPLEFT", sx - LANE_PAD, -(TOP + HEAD - LANE_PAD))
        lane:SetFrameLevel(win:GetFrameLevel() + 2)
        lane:EnableMouse(false)
        ns.RoundedRect(lane, -8, 0, 10, 0.14, 0.14, 0.16, 1)
        ns.RoundedRect(lane, -7, 1, 9, AR.LANE_FILL[1], AR.LANE_FILL[2], AR.LANE_FILL[3], 1)
        win.lanes[row] = lane
        -- (its seats' outlines, AR.SeatsPaint: a frame a little larger
        -- than a card, so its rim shows around one standing in it)
        lane.slots = {}
        for n = 1, AR.ROW do
            local s = CreateFrame("Frame", nil, win)
            s.row, s.n = row, n
            s:SetSize(PW + 2 * AR.SLOT_OUT, PH + 2 * AR.SLOT_OUT)
            s:SetFrameLevel(win:GetFrameLevel() + 3) -- (over its lane, under a card)
            s:EnableMouse(false)
            ns.RoundedRect(s, -8, 0, 10, 0.21, 0.21, 0.24, 1)
            ns.RoundedRect(s, -7, 1, 9, 0.035, 0.035, 0.042, 1)
            -- (dashed while nobody rests in it; a fault costs the dashes)
            local ok, list = pcall(AR.Dashes, s, PW + 2 * AR.SLOT_OUT, PH + 2 * AR.SLOT_OUT, 1, 10, -6)
            s.dashes = ok and list or nil
            AR.DashShow(s.dashes, false)
            s:Hide()
            lane.slots[n] = s
        end
    end
end
-- THE SEATS' OUTLINES (0.1.1011). The player: "fixed seat outlines in the
-- lanes, but they need to be dynamic to fit 1, 2, or 3", then, with a
-- drawing: "there should be 5 card positions ... the column on the left is
-- used for single card or 3 cards. the column on the right is used only
-- for 2 cards. but again, overlayed", and "so if no cards on in a lane,
-- only the vertically center single slot shows". The five places are the
-- ones the cards have stood at since the rows were centred (spotAt: one at
-- the lane's middle, two about it, three filling it); what is new is that
-- each is DRAWN: a lane shows an outline for every card standing in it, at
-- the places that many take, and an empty lane one at its middle. While a
-- card is carried over a row the outlines are those of the row as it would
-- be (AR.peek), the carried card's own place being the outline that says
-- "Drop it here" (AR.DragPaint), which is not drawn twice.
AR.SLOT_OUT = 2
-- How many seats each lane shows: { front =, back = }, 1 to AR.ROW; and
-- the lanes nobody stands in: { front = true / false, back = }.
function AR.LaneSeats(spots, list, peek)
    local of, none = { front = 0, back = 0 }, { front = true, back = true }
    for i, sp in ipairs(spots or {}) do
        local card = list and list[i]
        local p = (peek and card and peek.spots and peek.spots[card.u]) or sp
        if type(p) == "table" and of[p.row] then
            of[p.row] = max(of[p.row], plain(p.of) and p.of or 1)
            none[p.row] = false
        end
    end
    local hole = peek and peek.hole
    if type(hole) == "table" and of[hole.row] then of[hole.row] = max(of[hole.row], plain(hole.of) and hole.of or 1) end
    for row, n in pairs(of) do of[row] = max(1, min(AR.ROW, floor(n))) end
    return of, none
end
function AR.SeatsPaint()
    if not (win and win.lanes) then return end
    local of, none = AR.LaneSeats(AR.spots, S.cards, S.drag and AR.peek or nil)
    for _, row in ipairs(ROWS) do
        local lane, seat = win.lanes[row], seats[row]
        local taken = (seat and seat:IsShown() and seat.of == of[row]) and seat.n or nil
        for n, s in ipairs(lane and lane.slots or {}) do
            local on = n <= of[row] and n ~= taken
            s:SetShown(on)
            -- (dashed until a card rests there: the one seat of a lane
            -- with nobody in it)
            AR.DashShow(s.dashes, on and none[row])
            if on then
                local x, y = spotAt(row, n, of[row])
                s:ClearAllPoints()
                s:SetPoint("TOPLEFT", win, "TOPLEFT", x - AR.SLOT_OUT, -(y - AR.SLOT_OUT))
            end
        end
    end
end

-- THE SPEED'S MENU, under "VS" (see THE PACE). A choice among ways, so a
-- dropdown; kept in the settings; it takes at once, in a fight too.
function AR.MakeSpeed()
    AR.CtlFaces()
    win.speed = ns.Dropdown(win, {
        options = function() return AR.SPEEDS end,
        get = function() return (select(2, AR.Speed())) end,
        set = function(key)
            if AR.db then AR.db.speed = key end
            AR:Refresh()
        end,
        h = AR.CTL and AR.CTL.h or 16, font = 9, minW = AR.CTL and 0 or 78, menuW = 96,
    })
    -- (at the foot of the room between the sides, 0.1.1013; under VS until
    -- then; with AR.CTL in the row at its head: AR.CtlPlace)
    if not AR.CTL then win.speed:SetPoint("BOTTOM", win, "TOPLEFT", (PARTY_X + PARTY_W + BOSS_X) / 2, -(TOP + PANEL_H - PAD)) end
    win.speed:SetFrameLevel(win:GetFrameLevel() + 3)
end
-- THE WAY'S MENU, over the speed's: by hand or by rules (see TURNS BY HAND).
function AR.MakeTurns()
    win.turns = ns.Dropdown(win, {
        options = function() return AR.TURN_WAYS end,
        get = function() return AR.ByHand() and "hand" or "rules" end,
        set = function(key)
            if AR.db then AR.db.turns = key end
            AR.TurnWay()
            AR:Refresh()
        end,
        h = AR.CTL and AR.CTL.h or 16, font = 9, minW = AR.CTL and 0 or 78, menuW = 96,
    })
    if not AR.CTL then win.turns:SetPoint("BOTTOM", win.speed, "TOP", 0, 6) end
    win.turns:SetFrameLevel(win:GetFrameLevel() + 3)
    local okP, errP = pcall(AR.MakePause)
    if not okP then
        win.pause, win.stepOne = nil, nil
        if MinimalUIDB then MinimalUIDB.arenaroundfail = tostring(errP) end
    end
    if AR.CTL then
        local okC, errC = pcall(function()
            AR.CtlHook(win.turns)
            AR.CtlHook(win.speed)
            AR.CtlPlace()
        end)
        if not okC then
            -- (a fault costs the row, not the menus: they stand where they stood)
            if MinimalUIDB then MinimalUIDB.arenactlfail = tostring(errC) end
            win.speed:ClearAllPoints()
            win.speed:SetPoint("BOTTOM", win, "TOPLEFT", (PARTY_X + PARTY_W + BOSS_X) / 2, -(TOP + PANEL_H - PAD))
            win.turns:ClearAllPoints()
            win.turns:SetPoint("BOTTOM", win.speed, "TOP", 0, 6)
        end
    end
end
-- A panel's look: its edge and its fill.
function AR.PanelSkin(p)
    p.edge = ns.RoundedRect(p, -8, 0, 12, 0.15, 0.15, 0.17, 1)
    p.fill = ns.RoundedRect(p, -7, 1, 11, 0.042, 0.042, 0.05, 1)
end
-- THE TRAY'S OWN PANEL, under the deck's (see "TWO PANELS" above; 0.1.1007
-- had a rule here, in one panel).
-- (the inventory's two tabs, beside its heading: AR.InvHead)
function AR.MakeInvTabs()
    local TR = win.tray
    TR.tabs = {}
    for i, key in ipairs({ "abils", "arms" }) do
        local t = ns.Pill(TR, key == "arms" and "Weapons" or "Abilities", function() AR:InvTab(key) end, { h = 16, font = 9, pad = 14, minW = 0 })
        if i == 1 then t:SetPoint("LEFT", TR.label, "RIGHT", 8, 0) else t:SetPoint("LEFT", TR.tabs[i - 1], "RIGHT", 4, 0) end
        t:SetFrameLevel(win:GetFrameLevel() + 3)
        t.key = key
        TR.tabs[i] = t
    end
end
function AR.MakeTrayPanel()
    local p = CreateFrame("Frame", nil, win)
    p:SetSize(DECK_PW, TRAYP_H)
    p:SetPoint("TOPLEFT", win, "TOPLEFT", DECK_X, -(TOP + PANEL_H - TRAYP_H))
    p:SetFrameLevel(win:GetFrameLevel() + 1)
    AR.PanelSkin(p)
    win.traySide = p
end
-- ESCAPE CLOSES THE WINDOW (0.1.1010). The player: "i also need the Escape
-- key to close the window; it's currently not. i'm good with putting a
-- confirmation on there if a battle has commenced, but otherwise let's just
-- close it on Escape". WHY it did not, READ in Windows.lua: the window's
-- name stood in the game's list of windows that Escape hides
-- (UISpecialFrames), but the docks take a window of theirs OUT of that list
-- a frame after it is built (hook(), "building": dropSpecial) and close it
-- by their own stand-in instead, and that stand-in only knows windows named
-- "MinimalUI..." (isOurs): this one was left on neither. So the window's
-- name is not put in the list at all, and a frame of its own stands there
-- (MeniscusArenaEsc, which the docks do not know: the way their stand-in,
-- MeniscusEscProxy, works), shown exactly while the window is. The
-- game hiding it IS the key: then the window closes, or, while a fight is
-- being shown, a question comes up ("Leave the fight?": Stay, Leave), and
-- Escape again is Stay. A fight left is fought to its end unseen, as when
-- the window is closed any other way. What each press did is counted in
-- MinimalUIDB.arenaesc: READ IT FIRST if Escape still does nothing (no
-- count at all: the key never reached the frame).
function AR.EscNote(what)
    if not MinimalUIDB then return end
    local t = MinimalUIDB.arenaesc
    if type(t) ~= "table" then
        t = {}
        MinimalUIDB.arenaesc = t
    end
    t[what] = (plain(t[what]) and t[what] or 0) + 1
end
function AR.EscAsk(on)
    if win and win.leave then win.leave:SetShown(on and true or false) end
end
-- One press of Escape: "stay" (the question was up), "ask", "close".
function AR.OnEscape()
    if not (win and win:IsShown()) then return nil end
    if win.leave and win.leave:IsShown() then
        AR.EscAsk(false)
        AR.EscNote("escape: stayed")
        return "stay"
    end
    -- (a card to spend or a thing to discard being asked about: Escape
    -- keeps it, 0.1.1093)
    if AR.BoxesOff() then
        AR.EscNote("escape: a question put away")
        return "stay"
    end
    if S.state == "fight" and win.leave then
        AR.EscAsk(true)
        AR.EscNote("escape: asked, a fight is on")
        return "ask"
    end
    AR.EscNote("escape: closed")
    win:Hide()
    return "close"
end
-- (the frame is shown exactly while the window is; by us, so no key)
function AR.EscSync()
    local p = AR.esc
    if not p then return end
    p.byUs = true
    p:SetShown(win ~= nil and win:IsShown())
    p.byUs = false
end
function AR.MakeEsc()
    local p = CreateFrame("Frame", "MeniscusArenaEsc", UIParent)
    p:SetSize(1, 1)
    p:Hide()
    p:SetScript("OnHide", function(self)
        -- (put away by us, or unseen only because the whole interface is:
        -- hidden with its parent, a frame still reads as shown)
        if self.byUs or self:IsShown() then return end
        pcall(AR.OnEscape)
        -- (back up for the next press, once the game is done with its list)
        if C_Timer and C_Timer.After then C_Timer.After(0, AR.EscSync) else AR.EscSync() end
    end)
    -- the question
    local q = CreateFrame("Frame", nil, win)
    q:SetSize(250, 86)
    q:SetPoint("CENTER", win, "CENTER", 0, 0)
    q:SetFrameLevel(win:GetFrameLevel() + 60)
    q:EnableMouse(true)
    ns.RoundedRect(q, -8, 0, 10, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(q, -7, 1, 9, FILL[1], FILL[2], FILL[3], 1)
    q.title = text(q, 12, true)
    q.title:SetPoint("TOP", q, "TOP", 0, -18)
    q.title:SetText("Leave the fight?")
    q.stay = ns.Pill(q, "Stay", function()
        AR.EscAsk(false)
        AR.EscNote("stayed, by the pill")
    end, { h = 22, pad = 22, minW = 84 })
    q.stay:SetPoint("BOTTOMLEFT", q, "BOTTOMLEFT", 16, 14)
    q.go = ns.Pill(q, "Leave", function()
        AR.EscAsk(false)
        AR.EscNote("left the fight")
        win:Hide()
    end, { h = 22, pad = 22, minW = 84, primary = true })
    q.go:SetPoint("BOTTOMRIGHT", q, "BOTTOMRIGHT", -16, 14)
    q:Hide()
    win.leave = q
    table.insert(UISpecialFrames, "MeniscusArenaEsc")
    AR.esc = p
end
-- A card's label, given on its page (0.1.1092): a click on the name puts a
-- box in its place with the name in it, all of it marked; Enter keeps what
-- is typed (nothing typed: the creature's own name again), Escape or a
-- click elsewhere leaves it as it was. A card that can't have one (AR.CanName)
-- has a name that does nothing. Pointed at: the creature a labelled card
-- is, and the one word of what a click does.
function AR:Rename(card, s)
    local a = AR.Bank()
    if not a or type(card) ~= "table" or AR.Find(a, card.u) ~= card then return false end
    local ok, l = AR.SetLabel(card, s)
    if not ok then return false end
    -- (the ones standing on the table are that card as it was read)
    for _, f in pairs(type(S.party) == "table" and S.party or {}) do
        if type(f) == "table" and f.card == card then f.label = l end
    end
    self:Refresh()
    return true, l
end
function AR.NameShut(p)
    local box = p and p.nameBox
    if not box then return end
    p.nameFor = nil
    box:Hide()
    p.name:SetAlpha(1)
end
function AR.NameOpen(p)
    local o, box = p and p.o, p and p.nameBox
    if not (box and o and o.canName and p.card) then return false end
    p.nameFor = p.card.u
    box:SetText(o.name or "")
    p.name:SetAlpha(0)
    box:Show()
    box:SetFocus()
    box:HighlightText()
    GameTooltip:Hide()
    return true
end
function AR.NameBox(p, band, wide)
    local hit = CreateFrame("Button", nil, band)
    hit:SetPoint("TOPLEFT", p.name, "TOPLEFT", -4, 4)
    hit:SetPoint("BOTTOMRIGHT", p.name, "BOTTOMRIGHT", 0, -3)
    hit:SetFrameLevel(band:GetFrameLevel() + 3)
    hit:SetScript("OnClick", function() AR.NameOpen(p) end)
    hit:SetScript("OnEnter", function(self)
        local o = p.o
        if not (o and o.canName) then return end
        p.name:SetAlpha(0.8)
        AR.ShowTip(self, o.real and { { o.real, 1, 1, 1 }, { "Rename", 0.6, 0.6, 0.65 } } or { { "Rename", 1, 1, 1 } })
    end)
    hit:SetScript("OnLeave", function()
        if not p.nameFor then p.name:SetAlpha(1) end
        GameTooltip:Hide()
    end)
    local box = CreateFrame("EditBox", nil, band)
    box:SetAutoFocus(false)
    box:SetMaxLetters(AR.LABEL_MOST)
    box:SetSize(wide + 8, 24)
    box:SetPoint("LEFT", p.name, "LEFT", -7, 0)
    box:SetFrameLevel(band:GetFrameLevel() + 4)
    box:SetTextInsets(7, 7, 0, 0)
    ns:SetFont(box, 15, "", true)
    box:SetTextColor(T.text[1], T.text[2], T.text[3])
    ns.RoundedRect(box, -8, 0, 8, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(box, -7, 1, 7, 0.05, 0.05, 0.06, 1)
    box:SetScript("OnEscapePressed", function(self) self:ClearFocus(); AR.NameShut(p) end)
    box:SetScript("OnEnterPressed", function(self)
        local card, typed = p.card, self:GetText()
        local mine = card and p.nameFor == card.u
        self:ClearFocus()
        AR.NameShut(p)
        if mine then AR:Rename(card, typed) end
    end)
    box:SetScript("OnEditFocusLost", function() AR.NameShut(p) end)
    box:Hide()
    p.nameHit, p.nameBox = hit, box
end
local function build()
    win = CreateFrame("Frame", "MeniscusArena", UIParent)
    win:SetSize(W, H)
    local function fit()
        local ok, uh = pcall(UIParent.GetHeight, UIParent)
        local ok2, uw = pcall(UIParent.GetWidth, UIParent)
        win:SetScale(AR.Fit(ok and uh or nil, H, ok2 and uw or nil, W))
    end
    win:SetFrameStrata("HIGH")
    win:SetToplevel(true)
    win:SetClampedToScreen(true)
    win:EnableMouse(true)
    win:SetMovable(true)
    win:RegisterForDrag("LeftButton")
    win:SetScript("OnDragStart", win.StartMoving)
    win:SetScript("OnDragStop", function(self)
        self:StopMovingOrSizing()
        AR.PagePlace() -- (the page changes sides where its own has no room left)
    end)
    win:SetPoint("CENTER", 0, 20)
    win:Hide()
    -- (Escape: a frame of its own in the game's list, AR.MakeEsc; if that
    -- can't be made, the window's own name as before, which only holds
    -- where the docks are not running)
    if not pcall(AR.MakeEsc) then table.insert(UISpecialFrames, "MeniscusArena") end
    ns.RoundedRect(win, -8, 0, 14, T.border[1], T.border[2], T.border[3], 1)
    ns.RoundedRect(win, -7, 1, 13, unpack(FILL))
    win.shell = ns:CreateShell(win)
    win.shell:SetTitle("Curios")
    win.shell:SetIcon("Interface/Icons/INV_Misc_Book_09")
    local back = ns.Pill(win, "Bestiary", function()
        win:Hide()
        local B = ns.Bestiary
        if B and B.Open then pcall(B.Open, B) end
    end, { h = 22, pad = 22, minW = 0 })
    back:SetPoint("TOPRIGHT", win, "TOPRIGHT", -20, -((ns.SHELL_H or 92) - 32))
    win.shell:Lift(back)
    win.back = back
    -- the table: the party's side on the left, the boss's on the right
    local function side(x, w, h, label)
        local p = CreateFrame("Frame", nil, win)
        p:SetSize(w, h)
        p:SetPoint("TOPLEFT", win, "TOPLEFT", x, -TOP)
        p:SetFrameLevel(win:GetFrameLevel() + 1)
        AR.PanelSkin(p)
        p.label = text(p, 10, true, T.textDim)
        p.label:SetPoint("TOPLEFT", p, "TOPLEFT", PAD + 2, -8)
        p.label:SetText(label)
        p.note = text(p, 10, false, T.textDim)
        p.note:SetPoint("TOPRIGHT", p, "TOPRIGHT", -(PAD + 2), -8)
        return p
    end
    win.deckSide = side(DECK_X, DECK_PW, AR.Layout.deckH, "YOUR DECK")
    win.partySide = side(PARTY_X, PARTY_W, PANEL_H, "BACK ROW")
    win.partySide.front = text(win.partySide, 10, true, T.textDim)
    win.partySide.front:SetPoint("TOPLEFT", win.partySide, "TOPLEFT", PAD + PW + COL_GAP + 2, -8)
    win.partySide.front:SetText("FRONT ROW")
    win.bossSide = side(BOSS_X, BOSS_W, BOSS_H, "ZONE")
    -- (the red light of a fight, on both: a fault in it leaves the table)
    pcall(AR.HeatMake)
    -- (what each row does, on its header)
    pcall(AR.RowTipsMake)
    -- (VS in the room left of the boss, level with its card's middle)
    win.vs = text(win, 22, true, GOLD)
    win.vs:SetPoint("CENTER", win, "TOPLEFT", (PARTY_X + PARTY_W + BOSS_X) / 2, -AR.Layout.midY)
    win.vs:SetText("VS")
    AR.MakeSpeed()
    AR.MakeTurns()
    AR.MakeLanes()
    -- (an outline for each row, seen only while a card is carried: the
    -- place it would take; put where it is wanted by AR.DragPaint)
    for _, row in ipairs(ROWS) do
        local seat = CreateFrame("Frame", nil, win)
        local sx, sy = spotAt(row, 1, 1)
        seat.row, seat.idle = row, row == "back" and "Back row" or "Front row"
        seat:SetSize(PW, PH)
        seat:SetFrameLevel(win:GetFrameLevel() + 3) -- (over its lane)
        seat:SetPoint("TOPLEFT", win, "TOPLEFT", sx, -sy)
        ns.RoundedRect(seat, -8, 0, 11, 0.16, 0.16, 0.18, 1)
        ns.RoundedRect(seat, -7, 1.5, 10, 0.07, 0.07, 0.08, 1)
        seat.wash = ns.RoundedRect(seat, -6, 0, 11, T.accent[1], T.accent[2], T.accent[3], 0)
        -- (a place nobody rests at yet: always dashed, AR.Dashes)
        seat.dashes = select(2, pcall(AR.Dashes, seat, PW, PH, 1.5, 11, -5))
        local words = text(seat, 10, false, T.textDim)
        words:SetPoint("CENTER")
        words:SetText(seat.idle)
        seat.words = words
        seat:Hide()
        seats[row] = seat
    end
    -- (the words that stand on a side: over the sides, under the cards)
    win.words = CreateFrame("Frame", nil, win)
    win.words:SetAllPoints(win)
    win.words:SetFrameLevel(win:GetFrameLevel() + 3)
    for i = 1, AR.PARTY + 1 + AR.PACK_MAX do cards[i] = makeCard(i) end
    -- (which zone: a choice among ways, so a dropdown, in the heading of
    -- the boss's side, each zone with its levels; kept with the deck. It
    -- stands after the heading's word, so that its menu, which opens under
    -- its left end, stays inside the side.)
    win.landOpts = {}
    win.lands = ns.Dropdown(win, {
        options = function()
            local o = win.landOpts
            for n = #o, 1, -1 do o[n] = nil end
            -- (the missions that are open, first: 0.1.1099. In a section of
            -- their own, and free play in another, since 0.1.1105: the
            -- player, with a picture of the one list, "definitely want to
            -- split these out into sections, missions and free play in
            -- their own section". A heading is not a choice: `head`, which
            -- the shared menu passes by. With no mission, no headings.)
            local a = AR.Bank()
            local open = 0
            for i, z in ipairs(AR.ROAD or {}) do
                if a and AR.RoadOpen(a, i) then
                    if open == 0 then o[#o + 1] = { key = "#missions", label = "MISSIONS", head = true } end
                    open = open + 1
                    o[#o + 1] = { key = "run:" .. i, label = z.zone .. "  " .. AR.RoadSpan(z), face = "Mission: " .. z.zone }
                end
            end
            if open > 0 then o[#o + 1] = { key = "#free", label = "FREE PLAY", head = true } end
            for _, z in ipairs(AR.lands or {}) do o[#o + 1] = { key = z.name, label = z.name .. "  " .. AR.LevelSpan(z), face = z.name } end
            return o
        end,
        get = function()
            local a = AR.Bank()
            if a and plain(a.mission) and AR.ROAD[a.mission] then return "run:" .. a.mission end
            return S.land and S.land.name or nil
        end,
        set = function(key) AR:LandPick(key) end,
        h = 16, font = 9, minW = 120, menuW = 200,
    })
    win.lands:SetPoint("TOPLEFT", win, "TOPLEFT", BOSS_X + PAD + 40, -(TOP + 5))
    win.lands:SetFrameLevel(win:GetFrameLevel() + 3)
    -- (and at which level of it: AR.LevelMake; a fault costs the menu)
    if not pcall(AR.LevelMake, win) and MinimalUIDB then MinimalUIDB.arenalevelfail = true end
    -- (the parties: a menu after the back row's heading; a fault in it
    -- costs the menu, not the window)
    local okT, errT = pcall(AR.TeamsMake, win)
    if not okT and MinimalUIDB then MinimalUIDB.arenateamfail = tostring(errT) end
    -- (where a carried card can be let go: each row's whole column, from
    -- under the headings to the side's foot and half the gap between the
    -- two to either hand; they take no mouse and are never seen)
    win.cols = {}
    for _, row in ipairs(ROWS) do
        local z = CreateFrame("Frame", nil, win)
        local sx = spotAt(row, 1)
        z:SetSize(PW + COL_GAP, PANEL_H - HEAD)
        z:SetPoint("TOPLEFT", win, "TOPLEFT", sx - COL_GAP / 2, -(TOP + HEAD))
        z:SetFrameLevel(win:GetFrameLevel() + 8)
        z:EnableMouse(false)
        win.cols[row] = z
    end
    -- (the wash on a card that a carried one would send away)
    win.aim = CreateFrame("Frame", nil, win)
    win.aim:SetSize(PW, PH)
    win.aim:SetFrameLevel(win:GetFrameLevel() + 8)
    win.aim:EnableMouse(false)
    ns.RoundedRect(win.aim, 6, 0, 11, T.accent[1], T.accent[2], T.accent[3], 0.30)
    win.aim:Hide()
    -- (the card that follows the mouse: a small one, ringed in its tier,
    -- with the grip's dots; it takes no mouse either)
    do
        local g = CreateFrame("Frame", nil, win)
        g:SetSize(200, 38)
        g:SetFrameStrata("TOOLTIP")
        g:EnableMouse(false)
        g:SetAlpha(0.94)
        g.edge = ns.RoundedRect(g, -8, 0, 8, 0.5, 0.5, 0.56, 1)
        ns.RoundedRect(g, -7, 1.5, 7, 0.10, 0.10, 0.115, 1)
        for n = 0, 5 do
            local d = g:CreateTexture(nil, "OVERLAY")
            d:SetTexture(MEDIA .. "circle.tga")
            d:SetSize(2.5, 2.5)
            d:SetPoint("TOPLEFT", g, "TOPLEFT", 10 + (n % 2) * 4.5, -13 - floor(n / 2) * 4.5)
            d:SetVertexColor(T.text[1], T.text[2], T.text[3], 0.8)
        end
        g.name = text(g, 11, true)
        g.name:SetPoint("TOPLEFT", g, "TOPLEFT", 26, -7)
        g.name:SetWidth(164)
        g.name:SetJustifyH("LEFT")
        g.name:SetWordWrap(false)
        g.sub = text(g, 9, false, T.textDim)
        g.sub:SetPoint("TOPLEFT", g.name, "BOTTOMLEFT", 0, -3)
        g:SetPoint("CENTER", win, "CENTER", 0, 0)
        g:SetScript("OnUpdate", function(self)
            if not GetCursorPosition then return end
            local x, y = GetCursorPosition()
            local k = self:GetEffectiveScale()
            if not (plain(x) and plain(y) and plain(k)) or k <= 0 then return end
            self:ClearAllPoints()
            self:SetPoint("LEFT", UIParent, "BOTTOMLEFT", x / k + 12, y / k - 6)
            AR.DragPaint()
            -- (the release, should the row carried from have gone meanwhile)
            if IsMouseButtonDown and not IsMouseButtonDown("LeftButton") then AR:DragEnd() end
        end)
        g:Hide()
        win.ghost = g
    end
    -- (who the party will meet is not known: a card face down in the
    -- boss's place, with no words; Claude's picture of "not known yet")
    win.veil = CreateFrame("Frame", nil, win)
    win.veil:SetSize(BW, BH)
    win.veil:SetPoint("TOPLEFT", win, "TOPLEFT", BOSS_X + PAD, -(AR.Layout.midY - BH / 2))
    ns.RoundedRect(win.veil, -8, 0, 12, 0.15, 0.15, 0.17, 1)
    ns.RoundedRect(win.veil, -7, 1, 11, 0.042, 0.042, 0.05, 1)
    win.veil.mark = text(win.veil, 44, true, T.textDim)
    win.veil.mark:SetPoint("CENTER", win.veil, "CENTER", 0, 0)
    win.veil.mark:SetText("?")
    win.veil.mark:SetAlpha(0.5)
    win.veil:Hide()
    win.empty = text(win.words, 12, false, T.textDim)
    win.empty:SetPoint("CENTER", win, "TOPLEFT", RIGHT_X + RIGHT_W / 2, -AR.Layout.midY)
    win.empty:SetText("Curios needs creatures from your bestiary. Go and meet some.")
    win.line = text(win, 11, false, T.textDim)
    win.line:SetPoint("TOP", win, "TOP", 0, -LINE_Y)
    win.line:SetWidth(W - 40)
    win.line:SetWordWrap(false)
    -- the deck
    -- (its side's heading is the deck's: it says how many cards, and how
    -- stamina comes back)
    win.deckLabel = win.deckSide.label
    win.deck = CreateFrame("Frame", nil, win)
    win.deck:SetSize(DECK_W, LIST_H)
    win.deck:SetPoint("TOPLEFT", win, "TOPLEFT", DECK_X + PAD, -(TOP + HEAD))
    win.deck:SetFrameLevel(win:GetFrameLevel() + 2)
    win.deck:EnableMouseWheel(true)
    win.deck:SetScript("OnMouseWheel", function(_, delta) AR:Scroll(delta) end)
    for i = 1, LIST_ROWS do tiles[i] = makeTile(i) end
    -- THE TRAY of abilities, in a panel of its own under the deck's
    AR.MakeTrayPanel()
    win.tray = CreateFrame("Frame", nil, win)
    win.tray:SetSize(DECK_W, TRAY_H)
    win.tray:SetPoint("TOPLEFT", win, "TOPLEFT", DECK_X + PAD, -(TOP + PANEL_H - PAD - TRAY_H))
    win.tray:SetFrameLevel(win:GetFrameLevel() + 2)
    win.tray:EnableMouseWheel(true)
    win.tray:SetScript("OnMouseWheel", function(_, delta)
        if S.state == "fight" and S.turn then
            S.turn.top = (S.turn.top or 0) - (delta or 0)
        else
            S.atop = (S.atop or 0) - (delta or 0)
        end
        AR:Refresh()
    end)
    win.tray.label = text(win.tray, 10, true, T.textDim)
    win.tray.label:SetPoint("TOPLEFT", win.tray, "TOPLEFT", 2, -3)
    -- THE FILTER (0.1.1006; "filter for abilities sounds good"): which
    -- school the tray shows (or which kind of weapon, under the weapons'
    -- tab: AR.FilterOpts). A choice among ways, so a dropdown (the
    -- addon's rule), at the right of the tray's heading; each school with
    -- how many of it the bank holds. Not kept over a reload.
    win.tray.filter = ns.Dropdown(win.tray, {
        options = function() return AR.FilterOpts(AR.Bank()) end,
        get = function() return AR.FilterNow() end,
        set = function(key) AR:AbilFilter(key) end,
        h = 16, font = 9, minW = 104, menuW = 130,
    })
    win.tray.filter:SetPoint("TOPRIGHT", win.tray, "TOPRIGHT", 0, -1)
    win.tray.filter:SetFrameLevel(win:GetFrameLevel() + 3)
    AR.MakeInvTabs()
    win.tray.cards = {}
    for n = 1, TRAY_COLS * TRAY_ROWS do
        local b = makeAbilCard(win.tray)
        b:SetPoint("TOPLEFT", win.tray, "TOPLEFT", ((n - 1) % TRAY_COLS) * (AC_W + AC_GAP), -(TRAY_HEAD + floor((n - 1) / TRAY_COLS) * (AC_H + AC_GAP)))
        if b.RegisterForClicks then pcall(b.RegisterForClicks, b, "LeftButtonUp", "RightButtonUp") end
        if b.RegisterForDrag then pcall(b.RegisterForDrag, b, "LeftButton") end
        b:SetScript("OnClick", function(self, button)
            -- (a choice of the hand, in a fight by hand)
            if self.opt then
                if button ~= "RightButton" then AR.TurnPick(self.opt) end
                return
            end
            if button == "RightButton" and self.arm then AR:ArmQuick(self.arm) return end
            if button == "RightButton" and self.item then AR:AbilQuick(self.item) return end
            -- (the plain click: discard it? AR.DiscardAsk, 0.1.1093)
            if button ~= "RightButton" and (self.arm or self.item) then AR:DiscardAsk(self.arm and "arm" or "abil", self.arm or self.item, self) end
        end)
        b:SetScript("OnDragStart", function(self)
            if self.arm and not self.opt then AR:ArmDragStart(self.arm, nil) return end
            if self.item and not self.opt then AR:AbilDragStart(self.item, nil, nil) end
        end)
        b:SetScript("OnDragStop", function() AR:AbilDragEnd() end)
        b:SetScript("OnEnter", function(self) AR.AbilTip(self) end)
        b:SetScript("OnLeave", function() GameTooltip:Hide() end)
        win.tray.cards[n] = b
    end
    -- (an ability carried: its card at the mouse, taking no mouse itself)
    do
        local g = makeAbilCard(win)
        g:SetFrameStrata("TOOLTIP")
        g:EnableMouse(false)
        g:SetAlpha(0.94)
        g:SetPoint("CENTER", win, "CENTER", 0, 0)
        g:SetScript("OnUpdate", function(self)
            if not GetCursorPosition then return end
            local x, y = GetCursorPosition()
            local k = self:GetEffectiveScale()
            if not (plain(x) and plain(y) and plain(k)) or k <= 0 then return end
            self:ClearAllPoints()
            self:SetPoint("TOPLEFT", UIParent, "BOTTOMLEFT", x / k + 10, y / k - 4)
            if IsMouseButtonDown and not IsMouseButtonDown("LeftButton") then AR:AbilDragEnd() end
        end)
        g:Hide()
        win.aghost = g
    end
    -- THE CARD'S PAGE: a panel of its own beside the window, in the look
    -- of the addon's windows: the header's band with the name on it, then
    -- cards (the picture ringed in the tier's colour, the stats as the
    -- character sheet's tiles, abilities, notes). Every part has a place
    -- and a height of its own: nothing hangs on how words wrap.
    do
        local IW = PAGE_W - PAGE_PAD * 2
        -- (the stats' card was 196 high with a line for each stat under the
        -- tiles; without them it is its heading, the tiles and the room
        -- for a plus under each. What that frees goes to the notes.)
        -- (0.1.991: the rules card under the stats. Its room comes from the
        -- picture, 176 high until then, the abilities, 196, and the notes,
        -- which take what is left: 151 for a card of two rules, 111 for one
        -- of four.)
        -- (0.1.1001: the abilities card holds small cards: the card's slots, and
        -- its own ones too, in the place of the words: two rows of four)
        local PAGE_COLS = 4
        local BAND_H, ART_H, STATS_H, ABIL_H = 58, 150, 26 + 54 + 4 + 14 + 10, 22 + 2 * AC_H + AC_GAP + 8
        local TW, TH, TG = 44, 54, 6
        local p = CreateFrame("Frame", nil, win)
        p:SetSize(PAGE_W, H)
        p:SetFrameLevel(win:GetFrameLevel() + 1)
        p:EnableMouse(true)
        ns.RoundedRect(p, -8, 0, 14, T.border[1], T.border[2], T.border[3], 1)
        ns.RoundedRect(p, -7, 1, 13, unpack(FILL))
        local okB, band = pcall(function() return ns:CreateBand(p) end)
        if not (okB and band) then
            band = CreateFrame("Frame", nil, p)
            band:SetPoint("TOPLEFT", 1, -1)
            band:SetPoint("TOPRIGHT", -1, -1)
        end
        band:SetHeight(BAND_H)
        p.band = band
        -- (a card inside the page, as the window's sides are drawn)
        local function box(y, h, label)
            local c = CreateFrame("Frame", nil, p)
            c:SetSize(IW, h)
            c:SetPoint("TOPLEFT", p, "TOPLEFT", PAGE_PAD, -y)
            ns.RoundedRect(c, -8, 0, 10, 0.15, 0.15, 0.17, 1)
            ns.RoundedRect(c, -7, 1, 9, 0.042, 0.042, 0.05, 1)
            if label then
                c.label = text(c, 9, true, T.textDim)
                c.label:SetPoint("TOPLEFT", c, "TOPLEFT", 10, -8)
                c.label:SetText(label)
            end
            return c
        end
        -- (put away: the X, dim until pointed at)
        local x = CreateFrame("Button", nil, band)
        x:SetSize(22, 22)
        x:SetPoint("TOPRIGHT", band, "TOPRIGHT", -8, -8)
        x.icon = x:CreateTexture(nil, "OVERLAY")
        x.icon:SetSize(10, 10)
        x.icon:SetPoint("CENTER")
        x.icon:SetTexture(MEDIA .. "micro_clear.tga")
        x.icon:SetVertexColor(T.textDim[1], T.textDim[2], T.textDim[3], 1)
        x:SetScript("OnEnter", function(self) self.icon:SetVertexColor(T.text[1], T.text[2], T.text[3], 1) end)
        x:SetScript("OnLeave", function(self) self.icon:SetVertexColor(T.textDim[1], T.textDim[2], T.textDim[3], 1) end)
        x:SetScript("OnClick", function() if p.card then AR:Pin(p.card) end end)
        p.close = x
        p.name = text(band, 15, true)
        p.name:SetPoint("TOPLEFT", band, "TOPLEFT", PAGE_PAD + 2, -13)
        p.name:SetWidth(IW - 30)
        p.name:SetJustifyH("LEFT")
        p.name:SetWordWrap(false)
        -- (the name is where a card is given its label: AR.NameBox; a fault
        -- there costs the renaming and not the page)
        local okN, errN = pcall(AR.NameBox, p, band, IW - 30)
        if not okN then AR.db.namefail = tostring(errN) end
        p.kind = text(band, 10, false, T.textDim)
        p.kind:SetPoint("TOPLEFT", p.name, "BOTTOMLEFT", 0, -4)
        p.kind:SetWidth(IW - 4)
        p.kind:SetJustifyH("LEFT")
        p.kind:SetWordWrap(false)
        -- (its picture, ringed in its tier's colour)
        local y = BAND_H + 12
        local art = CreateFrame("Frame", nil, p)
        art:SetSize(IW, ART_H)
        art:SetPoint("TOPLEFT", p, "TOPLEFT", PAGE_PAD, -y)
        p.edge = ns.RoundedRect(art, -8, 0, 10, 0.2, 0.2, 0.22, 1)
        ns.RoundedRect(art, -7, 1.5, 9, 0.042, 0.042, 0.05, 1)
        p.emblem = art:CreateTexture(nil, "ARTWORK")
        p.emblem:SetSize(96, 96)
        p.emblem:SetPoint("CENTER", 0, 0)
        p.emblem:Hide()
        local clip = CreateFrame("Frame", nil, art)
        clip:SetPoint("TOPLEFT", 3, -3)
        clip:SetPoint("BOTTOMRIGHT", -3, 3)
        clip:SetClipsChildren(true)
        local okM, m = pcall(CreateFrame, "PlayerModel", nil, clip)
        if okM and m then
            m:SetAllPoints(clip)
            m:SetScript("OnAnimFinished", function(self) pcall(self.SetAnimation, self, 0) end)
            m.where = "page"
            AR.Framing(m)
            pcall(m.SetScript, m, "OnModelLoaded", AR.Framing)
            p.model = m
        end
        p.art = art
        -- (its level, the xp to the next as words and as a thin bar; its
        -- vigor, as the pips of its row)
        y = y + ART_H + 12
        local LVL_H = 56
        local lvl = CreateFrame("Frame", nil, p)
        lvl:SetSize(IW, LVL_H)
        lvl:SetPoint("TOPLEFT", p, "TOPLEFT", PAGE_PAD, -y)
        p.level = text(lvl, 11, true)
        p.level:SetPoint("TOPLEFT", lvl, "TOPLEFT", 2, 0)
        p.xp = text(lvl, 9, false, T.textDim)
        p.xp:SetPoint("TOPRIGHT", lvl, "TOPRIGHT", -2, -2)
        p.xp:SetJustifyH("RIGHT")
        p.xpW = IW - 4
        p.xpTrack = lvl:CreateTexture(nil, "ARTWORK")
        p.xpTrack:SetColorTexture(1, 1, 1, 0.08)
        p.xpTrack:SetSize(p.xpW, 3)
        p.xpTrack:SetPoint("TOPLEFT", lvl, "TOPLEFT", 2, -17)
        p.xpFill = lvl:CreateTexture(nil, "OVERLAY")
        p.xpFill:SetColorTexture(T.accent[1], T.accent[2], T.accent[3], 1)
        p.xpFill:SetHeight(3)
        p.xpFill:SetPoint("TOPLEFT", p.xpTrack, "TOPLEFT", 0, 0)
        local vig = CreateFrame("Frame", nil, lvl)
        vig:SetSize(IW - 4, 12)
        vig:SetPoint("TOPLEFT", lvl, "TOPLEFT", 2, -27)
        vig.label = text(vig, 9, false, T.textDim)
        vig.label:SetPoint("LEFT", vig, "LEFT", 0, 0)
        vig.label:SetText("Vigor")
        p.pips = makePips(vig, 6, 9, "RIGHT", -(AR.STAMINA - 1) * 9, 0)
        p.vig = vig
        pcall(AR.VigorTipMake, vig, p)
        -- (its tier, under its vigor: the word in the tier's colour, and
        -- what the tier does for the card when pointed at)
        local tr = CreateFrame("Button", nil, lvl)
        tr:SetSize(IW - 4, 14)
        tr:SetPoint("TOPLEFT", lvl, "TOPLEFT", 2, -42)
        tr.label = text(tr, 9, false, T.textDim)
        tr.label:SetPoint("LEFT", tr, "LEFT", 0, 0)
        tr.label:SetText("Tier")
        p.tierWord = text(tr, 10, true)
        p.tierWord:SetPoint("RIGHT", tr, "RIGHT", 0, 0)
        p.tierWord:SetJustifyH("RIGHT")
        tr:SetScript("OnEnter", function(self) AR.ShowTip(self, self.tip) end)
        tr:SetScript("OnLeave", function() GameTooltip:Hide() end)
        p.tierRow = tr
        -- (the stats: a tile each, as the character sheet's; under a tile a
        -- plus while a point waits to be placed; what a stat comes to is
        -- in its tile's tooltip)
        y = y + LVL_H + 10
        local sb = box(y, STATS_H + AR.VsRoom(), "STATS")
        -- (points that wait: a pip on its corner, AR.PointPip)
        p.owed = AR.PointPip(sb, AR.POINT.pip)
        p.owed:SetPoint("CENTER", sb, "TOPRIGHT", -AR.POINT.at, -AR.POINT.at)
        p.owed:EnableMouse(true)
        p.owed:SetScript("OnEnter", function(self) AR.ShowTip(self, { { (self.n or 0) .. " to place", GOLD[1], GOLD[2], GOLD[3] } }) end)
        p.owed:SetScript("OnLeave", function() GameTooltip:Hide() end)
        p.sbox, p.rows = sb, {}
        local n = #AR.STATS
        local x0 = (IW - (n * TW + (n - 1) * TG)) / 2
        for i in ipairs(AR.STATS) do
            local r = CreateFrame("Button", nil, sb)
            r:SetSize(TW, TH)
            r:SetPoint("TOPLEFT", sb, "TOPLEFT", x0 + (i - 1) * (TW + TG), -26)
            ns.RoundedRect(r, -4, 0, 7, T.border[1], T.border[2], T.border[3], 1)
            ns.RoundedRect(r, -3, 1, 6, unpack(FILL))
            r.glyph = r:CreateTexture(nil, "ARTWORK")
            r.glyph:SetSize(17, 17)
            r.glyph:SetPoint("TOP", 0, -6)
            r.num = text(r, 13, true)
            r.num:SetPoint("TOP", r.glyph, "BOTTOM", 0, -3)
            r.short = text(r, 9, false, T.textDim)
            r.short:SetPoint("BOTTOM", 0, 5)
            -- (the points placed on it, in the tile's corner)
            r.plus = text(r, 8, true, GOLD)
            r.plus:SetPoint("TOPRIGHT", r, "TOPRIGHT", -3, -3)
            r.add = ns.Pill(sb, "+", function() if p.card and r.key then AR:PointAsk(p.card, r.key) end end, { h = 14, pad = 5, minW = TW, font = 10 })
            r.add:SetPoint("TOP", r, "BOTTOM", 0, -4)
            r.add:Hide()
            -- (asked twice, AR.SURE: moving off it takes the question back)
            local addLeave, addEnter = r.add:GetScript("OnLeave"), r.add:GetScript("OnEnter")
            r.add:SetScript("OnLeave", function(self)
                if addLeave then addLeave(self) end
                if S.pointArmed then AR.PointArm(nil) end
                GameTooltip:Hide()
            end)
            -- (what the point would do: AR.POINT_SAYS)
            r.add:SetScript("OnEnter", function(self)
                if addEnter then addEnter(self) end
                if p.card and r.key then pcall(AR.PointTip, self, p.card, r.key) end
            end)
            r:SetScript("OnEnter", function(self) AR.ShowTip(self, self.tip) end)
            r:SetScript("OnLeave", function() GameTooltip:Hide() end)
            p.rows[i] = r
        end
        -- (what its kind is weak to and resists: a row of pills, AR.VsPills)
        pcall(AR.VsPillsMake, p, sb, x0, n * TW + (n - 1) * TG, 26 + TH + 4 + 14 + 6)
        -- (its rules: what it does, and when; all the room between the
        -- stats and the abilities, which stand over the page's foot:
        -- AR.RuleRoom, and a row for each plain rule that fits in it)
        y = y + STATS_H + AR.VsRoom() + 10
        local FOOT = 44
        p.footH = FOOT
        local rb = box(y, AR.RuleRoom(H - y - 10 - ABIL_H - 10 - FOOT), "RULES")
        for i = 1, AR.RULE_ROWS do rows[i] = makeRow(i, rb) end
        p.rbox, p.rulesY, p.abilH, p.pad = rb, y, ABIL_H, PAGE_PAD
        y = y + AR.RulesHigh() + 10
        -- ("ABILITIES" until 0.1.1044; the player: "ABILITIES is inaccurate
        -- now that we also have Weapons there". The word: Claude's.)
        local ab = box(y, ABIL_H, "LOADOUT")
        -- (what the card knows by itself: a small card each, that stays;
        -- what each does is its tooltip. No words stand here any more.)
        p.aown, p.acols = {}, PAGE_COLS
        for i = 1, 2 * PAGE_COLS do
            local b = makeAbilCard(ab)
            b:SetScript("OnEnter", function(self) AR.AbilTip(self) end)
            b:SetScript("OnLeave", function() GameTooltip:Hide() end)
            b:Hide()
            p.aown[i] = b
        end
        p.abox = ab
        -- (its slots: a small card each, in a row under the heading; one
        -- is dragged in from the tray and out to it, a click opens the
        -- menu, a right click takes it out)
        p.aslots = {}
        for i = 1, AR.ASLOTS do
            local b = makeAbilCard(ab)
            if b.RegisterForClicks then pcall(b.RegisterForClicks, b, "LeftButtonUp", "RightButtonUp") end
            if b.RegisterForDrag then pcall(b.RegisterForDrag, b, "LeftButton") end
            b:SetScript("OnClick", function(self, button)
                if button == "RightButton" then
                    if self.item and p.card then AR:AbilDrop(self.item, p.card, i, "tray") end
                else
                    AR:AbilMenu(i, self)
                end
            end)
            b:SetScript("OnDragStart", function(self) if self.item and p.card then AR:AbilDragStart(self.item, p.card, i) end end)
            b:SetScript("OnDragStop", function() AR:AbilDragEnd() end)
            b:SetScript("OnEnter", function(self) AR.AbilTip(self) end)
            b:SetScript("OnLeave", function() GameTooltip:Hide() end)
            p.aslots[i] = b
        end
        -- (and one for a weapon, for a card with hands: 0.1.1027)
        AR.ArmSlotMake(p, ab)
        -- (its notes: whose signature, reach, spent, rest, what it gives
        -- when spent. On the back of its picture since 0.1.1077:
        -- AR.PageBackMake; a fault costs the notes, not the page)
        if not pcall(AR.PageBackMake, p) and MinimalUIDB then MinimalUIDB.arenapagebackfail = true end
        -- (its foot, as a window's: into the party or out of it on the
        -- left; spending it on the right, a menu that opens upward)
        local okF, foot = pcall(function() return ns:CreateFooter(p, FOOT) end)
        if not (okF and foot) then
            foot = CreateFrame("Frame", nil, p)
            foot:SetPoint("BOTTOMLEFT", 1, 1)
            foot:SetPoint("BOTTOMRIGHT", -1, 1)
            foot:SetHeight(FOOT)
        end
        p.foot = foot
        p.seat = ns.Pill(foot, "Put in the party", function() if p.card then AR:Toggle(p.card) end end, { h = 22, pad = 12, font = 10 })
        p.seat:SetPoint("LEFT", foot, "LEFT", 12, 0)
        p.spend = ns.Pill(foot, "Spend this card", function() if p.card then AR:SpendMenu(p.card, p.spend) end end, { h = 22, pad = 12, font = 10 })
        p.spend:SetPoint("RIGHT", foot, "RIGHT", -12, 0)
        p:Hide()
        win.page = p
    end
    win.deckThumb = win.deck:CreateTexture(nil, "OVERLAY")
    win.deckThumb:SetColorTexture(1, 1, 1, 0.22)
    win.deckThumb:SetWidth(3)
    win.deckThumb:Hide()
    -- (how the list is sorted: a choice among ways, so a dropdown; kept in
    -- the settings)
    win.sort = ns.Dropdown(win, {
        options = function() return AR.SORTS end,
        get = function() return AR.db and AR.db.deckSort or "found" end,
        set = function(key)
            if AR.db then AR.db.deckSort = key end
            S.top = 0
            AR:Refresh()
        end,
        h = 16, font = 9, minW = 96, menuW = 120,
    })
    win.sort:SetPoint("TOPRIGHT", win, "TOPLEFT", DECK_X + DECK_PW - PAD, -(TOP + 5))
    win.sort:SetFrameLevel(win:GetFrameLevel() + 3)
    -- (the two clear pills, the deck's and the page's: AR.ClearMake; a
    -- fault costs the pills, not the window)
    do
        local okC, errC = pcall(AR.ClearMake)
        if not okC and MinimalUIDB then MinimalUIDB.arenaclearfail = tostring(errC) end
        local okM, errM = pcall(AR.MergeMake)
        if not okM and MinimalUIDB then MinimalUIDB.arenamergefail = tostring(errM) end
    end
    -- the footer: the finds, the explorer's cards, the buttons
    local foot = ns:CreateFooter(win, FOOT_H)
    win.foot = foot
    win.go = ns.Pill(foot, "Fight!", function() AR:Go() end, { h = 24, pad = 26, minW = 86, primary = true })
    win.go:SetPoint("RIGHT", foot, "RIGHT", -14, 0)
    -- (the board cleared: a dark pill left of Fight, while a party stands)
    win.clear = ns.Pill(foot, "Clear board", function() AR:Clear() end, { h = 24, pad = 14 })
    win.clear:SetPoint("RIGHT", win.go, "LEFT", -10, 0)
    win.clear:Hide()
    win.flee = ns.Pill(foot, "Flee", function() AR:Flee() end, { h = 24, pad = 14 })
    win.flee:SetPoint("RIGHT", win.go, "LEFT", -10, 0)
    win.flee:Hide()
    -- (and in a fight, between rounds: AR.FLEE_MID)
    if AR.FLEE_MID then
        win.fleeMid = ns.Pill(foot, "Flee", function() AR:FleeMid() end, { h = 24, pad = 14 })
        win.fleeMid:SetPoint("RIGHT", win.go, "LEFT", -10, 0)
        win.fleeMid:Hide()
    end
    -- (a mission's box and its Give up, which stands in Flee's place: 0.1.1099)
    do
        local okR, errR = pcall(AR.RunMake)
        if not okR and MinimalUIDB then MinimalUIDB.arenarunfail = tostring(errR) end
        okR, errR = pcall(AR.RelicMake)
        if not okR and MinimalUIDB then MinimalUIDB.arenarelicfail = tostring(errR) end
        okR, errR = pcall(AR.TestMake)
        if not okR and MinimalUIDB then MinimalUIDB.arenawherefail = tostring(errR) end
    end
    -- (the explorer's cards in a few words, left of the pills; pointed at,
    -- it lists the zones)
    win.feats = text(foot, 9, true, GOLD)
    win.feats:SetPoint("RIGHT", win.go, "LEFT", -16, 0)
    win.featsHit = CreateFrame("Frame", nil, foot)
    win.featsHit:SetPoint("TOPLEFT", win.feats, "TOPLEFT", -4, 6)
    win.featsHit:SetPoint("BOTTOMRIGHT", win.feats, "BOTTOMRIGHT", 4, -6)
    win.featsHit:EnableMouse(true)
    win.featsHit:SetScript("OnEnter", function(self) AR.FeatTip(self) end)
    win.featsHit:SetScript("OnLeave", function() GameTooltip:Hide() end)
    win.featsHit:Hide()
    win.finds = text(foot, 9, false, T.textDim)
    win.finds:SetPoint("LEFT", foot, "LEFT", SIDE, 0)
    win.finds:SetPoint("RIGHT", win.feats, "LEFT", -12, 0)
    win.finds:SetJustifyH("LEFT")
    win.finds:SetWordWrap(false)
    local tick = CreateFrame("Frame", nil, win)
    tick:SetScript("OnUpdate", function(self, dt)
        if ns.Timed then ns.Timed("curios", AR.Tick, self, dt) else AR.Tick(self, dt) end
    end)
    win:SetScript("OnShow", function()
        pcall(fit)
        pcall(AR.RestLook)
        AR.EscSync()
        AR:Refresh()
    end)
    win:SetScript("OnHide", function()
        AR.EscAsk(false)
        AR.EscSync()
        -- A FIGHT CLOSED WAITS (0.1.1039). Until now it was shown to its end
        -- unseen (AR:Go), every step of it at once: its numbers stood on
        -- the cards of a hidden window and all rose together when it was
        -- opened again. The player: "i just clicked the X on a paused
        -- battle, and when i re-entered the arena panel, it's as if the
        -- battle had resolved itself instantly (i saw a ton of FCT happen
        -- simultaneously and the enemy team was defeated)". Now it is held
        -- where it is, as by Pause, and Resume carries on with it. (The
        -- clock is the window's own and stands still while it is hidden;
        -- the pill is drawn again with the table, AR:Refresh.)
        -- (not while a card of yours waits for your choice, in a fight by
        -- hand: that holds it already, and a choice made on coming back is
        -- shown at once. Claude's.)
        if S.state == "fight" and not (S.turn and not S.turn.done) then S.paused = true end
        -- (a card being carried is let go of, nowhere)
        if S.drag then
            S.drag = nil
            win.ghost:Hide()
            AR.DragPaint()
        end
        for _, c in ipairs(cards) do
            if c.model then c.model.wants = nil end
            c.who = nil
        end
    end)
    return true
end

function AR:Open()
    if not self.db then return ns:Print("Curios is switched off.") end
    if not (ns.Bestiary and ns.Bestiary.view) then return ns:Print("Curios needs the bestiary.") end
    if not win then
        local ok, err = pcall(build)
        if not ok then
            if MinimalUIDB then MinimalUIDB.arenafail = tostring(err) end
            win = nil
            return ns:Print("Curios could not be set up (the fault is on record).")
        end
    end
    if win:IsShown() then
        win:Hide()
    else
        pcall(AR.FeatLook, "the window opened")
        pcall(AR.HeroLook, "the window opened")
        win:Show()
    end
end
-- WEAPON CARDS (0.1.1027). The player, 2026-12-16, on the proposal: "Build
-- it - and source = looted is good, humanoids only hold weapons is good
-- (but think on how to balance this), effects = this is fine, i may adjust
-- this a bit in the future, i haven't decided yet how to handled weapon
-- stat sprawl, but i know i want the stats to be small and manageable".
-- A WEAPON CARD is a real weapon of the game: its number, its name, its
-- KIND (one of ours, AR.ARM, from the game's own name for it, AR.ARMS.of)
-- and ONE number, its POWER, 1 to 5, from its quality. Nothing else of the
-- item is kept. A KILL NOW AND THEN GIVES ONE (0.1.1028; AR.ArmRoll), drawn
-- from the weapons that have been in your bags or hands (`a.armKnown`,
-- AR.ArmsScan; nothing of any list of items is in here). The player on
-- 0.1.1027, which made a card of every weapon you had: "i don't like the
-- idea of getting a weapon card for any weapon i receive. i understand the
-- limitation of only having weapon cards that match with weapons i've
-- seen/received, so i support that, but i think it should be random drops
-- just like everything else."
-- Free ones lie in `a.arms`; a held one on its card (`card.arm`), one to a
-- card, and only a card with hands holds one (AR.ArmFits). It is in the
-- creature's hand on the picture (AR.ArmPicture: a DressUpModel, made for
-- a card that holds one; every other card keeps the picture it had).
AR.ARMS = {
    of = { Axe1H = "axe", Axe2H = "axe", Bows = "bow", Guns = "gun", Mace1H = "mace", Mace2H = "mace", Polearm = "polearm", Sword1H = "sword", Sword2H = "sword", Warglaive = "sword",
        Staff = "staff", Bearclaw = "fist", Catclaw = "fist", Unarmed = "fist", Dagger = "dagger", Thrown = "thrown", Crossbow = "crossbow", Wand = "wand" },
    order = { "sword", "axe", "mace", "dagger", "fist", "polearm", "staff", "wand", "bow", "gun", "crossbow", "thrown" },
    hands = { "MAINHANDSLOT", "SECONDARYHANDSLOT", "RANGEDSLOT" },
    top = 5, after = 0.6, soon = 1.5, tries = 4, holds = 8,
    -- (which of the known ones a kill gives: a share by its power, the
    -- strongest the rarest. Claude's.)
    odds = { 16, 8, 4, 2, 1 },
    -- WHAT A WEAPON DOES (AR.ArmIn), all of it from its ONE number, its
    -- power P: every weapon `atk` more attack a point of P; a sword `edge`
    -- more again; an axe's Strike that lands causes Bleed (`bleed`: the
    -- chance at P = 0, more a point, turns, the share of its attack a
    -- turn); a mace's stuns (`stun` a point); a dagger or fist acts
    -- earlier (`quick` Agility a point, for the order alone) and is missed
    -- more (`dodge` a point); a polearm fights from the back row at full
    -- strength; what shoots or is thrown does too, and its Strike goes for
    -- any enemy; a staff or wand makes spells and heals `lore` stronger a
    -- point. A CARD WITHOUT HANDS has what it was born with (`f.wild`: its
    -- tier, 1 to 5): it fights as if it held a sword of that power. So a
    -- card with hands is the weaker one bare, the same with a sword of its
    -- own tier, and ahead only by a better weapon than its tier or by
    -- trading the sword's attack for another kind's trait.
    -- All the numbers: Claude's, small on purpose (the player: "i want the
    -- stats to be small and manageable").
    fx = { atk = 0.02, edge = 0.02, bleed = { 0.10, 0.05, 2, 0.2 }, stun = 0.03, quick = 1, dodge = 0.015, lore = 0.04 },
}
AR.ARM_DOES = { edge = "More attack", bleed = "Attacks can cause Bleed", stun = "Attacks can Stun", quick = "Acts earlier, harder to hit",
    reach = "Full strength from the back row", shot = "Reaches the enemy's back row", lore = "Stronger spells and heals" }
AR.ARM = {
    sword = { word = "Sword", icon = "micro_wpn_sword", does = "edge" }, axe = { word = "Axe", icon = "micro_wpn_axe", does = "bleed" },
    mace = { word = "Mace", icon = "micro_wpn_mace", does = "stun" }, dagger = { word = "Dagger", icon = "micro_wpn_dagger", does = "quick" },
    fist = { word = "Fist", icon = "micro_wpn_fist", does = "quick" }, polearm = { word = "Polearm", icon = "micro_wpn_polearm", does = "reach" },
    staff = { word = "Staff", icon = "micro_wpn_staff", does = "lore" }, wand = { word = "Wand", icon = "micro_wpn_wand", does = "lore", far = true },
    bow = { word = "Bow", icon = "micro_wpn_bow", does = "shot" }, gun = { word = "Gun", icon = "micro_wpn_gun", does = "shot" },
    crossbow = { word = "Crossbow", icon = "micro_wpn_crossbow", does = "shot" }, thrown = { word = "Thrown", icon = "micro_wpn_thrown", does = "shot" },
}
-- A CASTER'S WEAPON: THE ATTACK WITH IT RUNS ON INTELLECT (0.1.1149;
-- `AR.ARCANE = nil`: every Attack on Strength, as before). The player,
-- after a Sorcery card with no spell came last in the report fight after
-- fight (Strength 7: Attack 4; Intellect 12, used by nothing): "can we
-- make weapons like staves, wands, and some daggers/swords/maces
-- sorcery-scaling instead of STR? or would that wreck the balance we have
-- right now?" READ: Spell Base and Attack Base are made by the same sum
-- (a point of Intellect is a point of Strength), and a spell is 1.6 of its
-- base only because it waits out a cooldown. So an Attack of the Spell
-- Base, with NO 1.6, is exactly a fighter's Attack at that stat; and a
-- fighter with a bow or a polearm already attacks at full Strength from
-- the back row, so a caster doing the same there with a wand is nothing
-- new. It does not wreck it; it makes the back row's Sorcery cards worth
-- an Attack once they hold such a weapon (weapons come from missions).
--   WHICH: every staff and wand (`kinds`); and any other weapon whose ITEM
-- has Intellect or a spell stat on it, asked of the game itself
-- (GetItemStats; `keys`: what its name for the stat holds), so "some
-- daggers/swords/maces" are the game's own casters' ones and no list is in
-- here. That is kept with what is known of the weapon (`armKnown[id].i`)
-- and on its cards (`w.i`), looked up once a session for those not known
-- to have it (AR.ArmsLore).
--   INSTEAD OF, as asked, not the higher of the two: such a weapon on a
-- card of Strength is a worse Attack, and its tooltip says so (`says`).
-- Only the ATTACK: an ability that is a blow is of Strength still; a miss,
-- the weapon's own share, Might, a Mark, a Ward are as for any attack.
-- Claude's: the reading of "some", and "instead of" taken at its word.
AR.ARCANE = { kinds = { staff = true, wand = true }, keys = { "INTELLECT", "SPELL" }, says = "Attack uses Intellect" }
function AR.ArmArcane(w)
    local R = AR.ARCANE
    if not R or type(w) ~= "table" or not AR.ARM[w.k or ""] then return false end
    return (R.kinds[w.k] or w.i == true) and true or false
end
-- Whether the item itself has Intellect or a spell stat: true, false, or
-- nothing where the game does not say (now).
function AR.ArmLore(id)
    local R = AR.ARCANE
    if not R or not plain(id) then return nil end
    local C = type(C_Item) == "table" and C_Item or {}
    local stats, info = C.GetItemStats or _G.GetItemStats, C.GetItemInfo or _G.GetItemInfo
    if type(stats) ~= "function" then return nil end
    local link
    if type(info) == "function" then
        local okI, _, l = pcall(info, id)
        if okI and str(l) then link = l end
    end
    if not link then return nil end
    local ok, t = pcall(stats, link)
    if not ok or type(t) ~= "table" then return nil end
    for key, v in pairs(t) do
        if type(key) == "string" and plain(v) and v > 0 then
            for _, word in ipairs(R.keys) do
                if key:find(word, 1, true) then return true end
            end
        end
    end
    return false
end
-- (once a session: the known weapons not known to be a caster's are asked
-- again; every weapon card says what is known of its item. `again`: now.)
function AR.ArmsLore(a, again)
    if not AR.ARCANE or type(a) ~= "table" or type(a.armKnown) ~= "table" then return 0 end
    if AR.loreDone and not again then return 0 end
    AR.loreDone = true
    local n = 0
    for id, K in pairs(a.armKnown) do
        if type(K) == "table" and K.i ~= true and AR.ArmLore(id) == true then K.i, n = true, n + 1 end
    end
    local function tell(w)
        if type(w) == "table" and plain(w.id) then w.i = (type(a.armKnown[w.id]) == "table" and a.armKnown[w.id].i == true) or nil end
    end
    for _, w in ipairs(type(a.arms) == "table" and a.arms or {}) do tell(w) end
    for _, card in ipairs(type(a.deck) == "table" and a.deck or {}) do
        if type(card) == "table" then tell(card.arm) end
    end
    return n
end
-- What a card's Attack is made of: its number and the stat it is of.
function AR.AttackBase(f)
    if type(f) ~= "table" then return nil, "str" end
    if AR.ArmArcane(f.arm) and plain(f.spell) then return f.spell, "int" end
    return f.atk, "str"
end
-- What a fighter's weapon (or what it was born with) is worth in a fight:
-- { atk, spell (both a factor), quick, dodge, reach, shot, bleed, stun,
-- int (its Attack is of its Spell Base: AR.ARCANE) }; nothing for a
-- fighter with neither.
function AR.ArmIn(f)
    if type(f) ~= "table" then return nil end
    local X = AR.ARMS.fx
    local w = f.arm
    local kind = type(w) == "table" and AR.ARM[w.k or ""] or nil
    if not kind then
        if plain(f.wild) and f.wild > 0 then return { atk = 1 + (X.atk + X.edge) * AR.ArmPower(f.wild), spell = 1 } end
        return nil
    end
    local p = AR.ArmPower(w.p)
    local o = { atk = 1 + X.atk * p, spell = 1, does = kind.does }
    if kind.does == "edge" then o.atk = o.atk + X.edge * p
    elseif kind.does == "bleed" then o.bleed = X.bleed[1] + X.bleed[2] * p
    elseif kind.does == "stun" then o.stun = X.stun * p
    elseif kind.does == "quick" then o.quick, o.dodge = X.quick * p, X.dodge * p
    elseif kind.does == "reach" then o.reach = true
    elseif kind.does == "shot" then o.reach, o.shot = true, true
    elseif kind.does == "lore" then o.spell = 1 + X.lore * p end
    -- (a wand: its Attack is no swing; 0.1.1064, "ranged, spells and wands")
    if kind.far then o.reach = true end
    if AR.ArmArcane(w) then o.int = true end
    return o
end
-- The same in words, a line each: for a weapon, or for a power alone
-- (what a card without hands was born with).
function AR.ArmWords(w)
    local X, out = AR.ARMS.fx, {}
    local function pct(x) return floor(x * 100 + 0.5) .. "%" end
    local kind = type(w) == "table" and AR.ARM[w.k or ""] or nil
    local p = AR.ArmPower(type(w) == "table" and w.p or w)
    local does = kind and kind.does
    out[1] = "Attack +" .. pct(X.atk * p + ((does == "edge" or not kind) and X.edge * p or 0))
    if does == "bleed" then out[2] = "Attack: " .. pct(X.bleed[1] + X.bleed[2] * p) .. " to cause Bleed"
    elseif does == "stun" then out[2] = "Attack: " .. pct(X.stun * p) .. " to Stun"
    elseif does == "quick" then out[2] = "Acts earlier, missed " .. pct(X.dodge * p) .. " more"
    elseif does == "reach" then out[2] = "Full strength from the back row"
    elseif does == "shot" then out[2] = "Full strength from the back row"
        out[3] = "Attack reaches the enemy's back row"
    elseif does == "lore" then out[2] = "Spells and heals +" .. pct(X.lore * p) end
    if kind and kind.far then out[#out + 1] = "Full strength from the back row" end
    if AR.ARCANE and AR.ArmArcane(w) then out[#out + 1] = AR.ARCANE.says end
    return out
end
-- A weapon's power from the game's number for its quality: 1 to 5.
function AR.ArmPower(q)
    return max(1, min(AR.ARMS.top, plain(q) and floor(q) or 1))
end
-- Our kind for an item: nothing for what is no weapon, or a kind of
-- weapon that is none of ours (a fishing pole), or where the game has no
-- names for kinds.
function AR.ArmKind(id)
    local E = type(Enum) == "table" and Enum or nil
    local C = type(C_Item) == "table" and C_Item or nil
    if not (E and C and type(E.ItemWeaponSubclass) == "table" and type(E.ItemClass) == "table" and type(C.GetItemInfoInstant) == "function") then return nil end
    local ok, _, _, _, _, _, class, sub = pcall(C.GetItemInfoInstant, id)
    if not ok or not plain(class) or class ~= E.ItemClass.Weapon or not plain(sub) then return nil end
    for name, kind in pairs(AR.ARMS.of) do
        if E.ItemWeaponSubclass[name] == sub then return kind end
    end
    return nil
end
-- An item looked at: a weapon not seen before is KNOWN from now on (its
-- kind, power and name), and no more than that: no card. Returns what is
-- known of it; nothing for anything else; false while the game has not
-- fetched its name or quality (asked for, to be looked at again).
function AR.ArmsSee(a, id)
    if not plain(id) or id <= 0 or a.armKnown[id] then return nil end
    local kind = AR.ArmKind(id)
    if not kind then return nil end
    local C = C_Item
    local okQ, q = pcall(C.GetItemQualityByID or function() return nil end, id)
    local okN, name = pcall(C.GetItemNameByID or function() return nil end, id)
    if not (okQ and plain(q) and okN and str(name) and name ~= "") then
        if type(C.RequestLoadItemDataByID) == "function" then pcall(C.RequestLoadItemDataByID, id) end
        return false
    end
    a.armKnown[id] = { k = kind, p = AR.ArmPower(q), n = name, i = (AR.ArmLore(id) == true) or nil }
    return a.armKnown[id]
end
-- A card of a known weapon, among the free ones. Another of the same item
-- is another card.
function AR.ArmNew(a, id)
    local K = plain(id) and a.armKnown[id] or nil
    if type(K) ~= "table" or not AR.ARM[K.k or ""] then return nil end
    a.wuid = a.wuid + 1
    local w = { u = a.wuid, id = id, k = K.k, p = AR.ArmPower(K.p), n = K.n, i = (K.i == true) or nil }
    a.arms[#a.arms + 1] = w
    return w
end
-- The known weapons' numbers, in order.
function AR.ArmPool(a)
    local out = {}
    for id, K in pairs(a.armKnown) do
        if plain(id) and type(K) == "table" and AR.ARM[K.k or ""] then out[#out + 1] = id end
    end
    table.sort(out)
    return out
end
-- A KILL'S THIRD THROW, after the card's and the ability's: a weapon card,
-- one of the known ones. With none known there is no throw at all. How
-- often (Claude's): a little rarer than an ability.
AR.ARM_DROP = { kill = 1 / 40, elite = 1 / 12, rare = 1 / 4, rareelite = 1 / 4, worldboss = 1 / 2 }
function AR.ArmRoll(a, f, roll)
    local pool = AR.ArmPool(a)
    if #pool == 0 then return nil end
    if roll() >= (AR.ARM_DROP[f.rank or ""] or AR.ARM_DROP.kill) then return nil end
    local O, total = AR.ARMS.odds, 0
    for _, id in ipairs(pool) do total = total + O[AR.ArmPower(a.armKnown[id].p)] end
    local x, pick = roll() * total, pool[#pool]
    for _, id in ipairs(pool) do
        x = x - O[AR.ArmPower(a.armKnown[id].p)]
        if x < 0 then
            pick = id
            break
        end
    end
    local w = AR.ArmNew(a, pick)
    AR.TellArm(w)
    return w
end
function AR.TellArm(w)
    if not w then return end
    ns:Print("A weapon! " .. (str(w.n) and w.n or AR.ARM[w.k].word) .. ". (/men curios)")
    AR.Sound("find")
    if AR.ArmFanfare then pcall(AR.ArmFanfare, w) end
end
-- Every item of your bags and hands looked at. Returns what was learned
-- and how many are still to be fetched.
function AR.ArmsScan()
    local a = AR.Bank()
    local found, wait = {}, 0
    if not a then return found, wait end
    local function see(id)
        local w = AR.ArmsSee(a, id)
        if w then found[#found + 1] = w elseif w == false then wait = wait + 1 end
    end
    local CC = type(C_Container) == "table" and C_Container or nil
    if CC and type(CC.GetContainerNumSlots) == "function" and type(CC.GetContainerItemID) == "function" then
        for bag = 0, (plain(NUM_BAG_SLOTS) and NUM_BAG_SLOTS or 4) do
            local okS, slots = pcall(CC.GetContainerNumSlots, bag)
            for slot = 1, (okS and plain(slots)) and slots or 0 do
                local okI, id = pcall(CC.GetContainerItemID, bag, slot)
                if okI then see(id) end
            end
        end
    end
    if type(GetInventorySlotInfo) == "function" and type(GetInventoryItemID) == "function" then
        for _, name in ipairs(AR.ARMS.hands) do
            local okS, slot = pcall(GetInventorySlotInfo, name)
            if okS and plain(slot) then
                local okI, id = pcall(GetInventoryItemID, "player", slot)
                if okI then see(id) end
            end
        end
    end
    return found, wait
end
-- Looked at a moment after the bags changed (many changes, one look), and
-- again while something is still to be fetched. Nothing is said: a weapon
-- known is no find.
function AR.ArmsSoon(try)
    if AR.armsDue or not (C_Timer and C_Timer.After) then return false end
    AR.armsDue = true
    C_Timer.After(AR.ARMS.soon, function()
        AR.armsDue = nil
        local ok, found, wait = pcall(AR.ArmsScan)
        if not ok then
            if MinimalUIDB then MinimalUIDB.arenaarmfail = tostring(found) end
            return
        end
        if wait > 0 and (try or 1) < AR.ARMS.tries then AR.ArmsSoon((try or 1) + 1) end
    end)
    return true
end
-- Who holds a weapon: a card with hands. (Claude's rule, by the kind of
-- creature the book says; a player's card too.)
function AR.ArmFits(f)
    return type(f) == "table" and (f.pc ~= nil or f.t == "Humanoid") and not f.boss and not f.foe or false
end
-- The free weapons, the strongest first, then by kind, then by name.
function AR.ArmList(a, kind)
    local at, list = {}, {}
    for i, k in ipairs(AR.ARMS.order) do at[k] = i end
    for _, w in ipairs(a.arms) do
        if type(w) == "table" and AR.ARM[w.k or ""] and (not kind or w.k == kind) then list[#list + 1] = w end
    end
    table.sort(list, function(x, y)
        if x.p ~= y.p then return x.p > y.p end
        if x.k ~= y.k then return at[x.k] < at[y.k] end
        if x.n ~= y.n then return tostring(x.n) < tostring(y.n) end
        return x.u < y.u
    end)
    return list
end
-- A WEAPON IS THE CARD'S THAT WORE IT (0.1.1103; `AR.BIND`, nil: as it
-- was). The player, 2026-12-17: "tell me how you feel about making the
-- weapons and abilities bind on equip", then "bind on equip, for weapons?"
-- Claude's answer, accepted with the rest on 2026-12-19: weapons only, and
-- nothing is destroyed. Once a card wears a weapon it is that card's
-- (`w.b`, the card): it can come off and wait in the inventory, be merged
-- or discarded, but no other card wears it. One whose card is no longer in
-- the deck is anyone's again. An ability stays free to move.
AR.BIND = true
-- The card a weapon is bound to (`from`: the card holding it now), or nil.
function AR.ArmOwner(a, w, from)
    if not AR.BIND or type(a) ~= "table" or type(w) ~= "table" then return nil end
    local u = w.b
    if u == nil and type(from) == "table" and from.arm == w then u = from.u end
    if u == nil then return nil end
    return AR.Find(a, u)
end
-- A weapon given to a card: from the free ones, or from the card `from`
-- that holds it. What the card held goes back to the free ones. Nothing,
-- and why, where it can't be: "hands", "gone"; "same" where it holds it.
function AR.ArmGive(a, w, from, card)
    if type(w) ~= "table" or type(card) ~= "table" or AR.Find(a, card.u) ~= card then return nil, "gone" end
    if card.arm == w then return "same" end
    if not AR.ArmFits(AR.OfCard(card, AR.scale or 1)) then return nil, "hands" end
    if AR.ArmOwner(a, w, from) and AR.ArmOwner(a, w, from) ~= card then return nil, "bound" end
    if from then
        if AR.Find(a, from.u) ~= from or from.arm ~= w then return nil, "gone" end
        from.arm = nil
    else
        local at
        for i, x in ipairs(a.arms) do if x == w then at = i end end
        if not at then return nil, "gone" end
        table.remove(a.arms, at)
    end
    if type(card.arm) == "table" then
        if AR.BIND and card.arm.b == nil then card.arm.b = card.u end
        a.arms[#a.arms + 1] = card.arm
    end
    card.arm = w
    if AR.BIND then w.b = card.u end
    return w
end
-- A card's weapon back among the free ones.
function AR.ArmTake(a, card)
    if type(card) ~= "table" or AR.Find(a, card.u) ~= card or type(card.arm) ~= "table" then return nil end
    local w = card.arm
    card.arm = nil
    -- (one worn since before the rule is its wearer's as it comes off)
    if AR.BIND and w.b == nil then w.b = card.u end
    a.arms[#a.arms + 1] = w
    return w
end
-- A weapon's tooltip, as an ability's: rows.
function AR.ArmRows(w)
    local kind = type(w) == "table" and AR.ARM[w.k or ""]
    if not kind then return nil end
    local c, body = AR.TierColor(AR.ArmPower(w.p)), { 0.86, 0.86, 0.9 }
    local rows = {
        { str(w.n) and w.n or kind.word, c[1], c[2], c[3] },
        { AR.Ico(kind.icon, c) .. " " .. kind.word, c[1], c[2], c[3] },
        { AR.Ico("micro_up", GOLD) .. " Power " .. AR.ArmPower(w.p), body[1], body[2], body[3] },
    }
    for i, l in ipairs(AR.ArmWords(w)) do
        rows[#rows + 1] = { (i == 1 and AR.Ico("micro_stat_melee", { 0.96, 0.36, 0.32 }) or ("|T" .. MEDIA .. "blank.tga:12:12|t")) .. " " .. l, body[1], body[2], body[3] }
    end
    -- (won on a mission and not home yet: lost with the mission)
    if w.run then rows[#rows + 1] = { "At stake", RED[1], RED[2], RED[3] } end
    -- (whose it is: AR.BIND)
    local okO, own = pcall(AR.ArmOwner, AR.Bank(), w)
    if okO and own then
        local okF, f = pcall(AR.OfCard, own, 1)
        rows[#rows + 1] = { AR.Ico("micro_bound", GOLD) .. " " .. ((okF and f and AR.Shown(f)) or AR.Shown(own) or "Bound"), GOLD[1], GOLD[2], GOLD[3] }
    end
    return rows
end
function AR.ArmTip(b)
    local rows = AR.ArmRows(b and b.arm)
    if not rows then
        if b and b.armSlot then return AR.ShowTip(b, { { "Weapon", 0.6, 0.6, 0.65 } }) end
        return false
    end
    return AR.ShowTip(b, rows)
end
-- A small card (as an ability's) showing a weapon: its kind's emblem in
-- the colour of its power, and the power at the head's right. The head is
-- the colour alone. With none: as it was (`slot`: an empty slot for one).
-- WHAT STANDS IN ITS HEAD has gone back and forth: the kind's word; then
-- nothing, the weapon's own name under the emblem (0.1.1028, the player:
-- "i'd rather see the name of the weapon rather than just Axe, Wand, Wand,
-- etc."); then the name in a head made higher for two lines (0.1.1038:
-- "why is the name of this not in the header?"). Now (0.1.1044), the
-- player with the page's cards: "let's instead of Shadow Wand, have just
-- the weapon type "Wand" in the header, and shape the header to match the
-- ability header height", "leave everything else to the tooltip". So the
-- head is an ability's and says the KIND; the name is the tooltip's title
-- (AR.ArmRows), and under a weapon just found. The emblem and the power
-- stay on the card: Claude's reading of "everything else".
function AR.ArmFill(b, w, slot)
    local kind = type(w) == "table" and AR.ARM[w.k or ""] or nil
    if not kind then
        b.arm, b.armSlot = nil, slot and true or nil
        return false
    end
    fillAbilCard(b, nil)
    b.arm, b.armSlot = w, slot and true or nil
    local c = AR.TierColor(AR.ArmPower(w.p))
    b.head:Show()
    b.disc:Show()
    b.plus:Hide()
    b.icon:SetTexture(MEDIA .. kind.icon .. ".tga")
    b.icon:SetVertexColor(c[1], c[2], c[3], 1)
    b.icon:Show()
    b.name:SetText(kind.word)
    b.name:SetTextColor(T.text[1], T.text[2], T.text[3])
    b.lvl:SetText(tostring(AR.ArmPower(w.p)))
    pcall(AR.AbilHead, b, b.head:GetWidth())
    b.edge(c[1] * 0.55, c[2] * 0.55, c[3] * 0.55, 1)
    b.band(c[1] * 0.30, c[2] * 0.30, c[3] * 0.30, 1)
    b.flat:SetColorTexture(c[1] * 0.30, c[2] * 0.30, c[3] * 0.30, 1)
    return true
end
-- The tray as the weapons' (its second tab, 0.1.1036; the filter's last
-- choice before): true when it was drawn so.
function AR.ArmTray(a)
    if S.inv ~= "arms" or not win then return false end
    local list = AR.ArmList(a, S.wfilter)
    S.atop = AR.TrayTop(#list, S.atop, TRAY_COLS, TRAY_ROWS)
    for n, b in ipairs(win.tray.cards) do
        local w = list[S.atop * TRAY_COLS + n]
        b:SetShown(w ~= nil)
        fillAbilCard(b, nil)
        AR.ArmFill(b, w)
        b.opt = nil
        b:SetAlpha(1)
        if b.wait then b.wait:Hide() end
    end
    AR.InvHead(a)
    return true
end
-- A weapon carried (from the tray, or off the card `card`), and let go.
function AR:ArmDragStart(w, card)
    local a = AR.Bank()
    if not a or not win or type(w) ~= "table" then return end
    if S.state ~= "ready" then
        AR.Sound("no")
        return
    end
    S.wdrag = { w = w, card = card }
    GameTooltip:Hide()
    if ns.CloseMenu then pcall(ns.CloseMenu) end
    fillAbilCard(win.aghost, nil)
    AR.ArmFill(win.aghost, w)
    win.aghost:Show()
    AR.Sound("pick")
end
function AR:ArmDragEnd()
    local d = S.wdrag
    if not d then return end
    S.wdrag = nil
    if win then win.aghost:Hide() end
    local kind, card = AR.AbilDropAt()
    self:ArmDrop(d.w, d.card, kind, card)
end
-- `from`: the card that held it (none: the tray); `kind`, `card` as
-- AR.AbilDropAt says.
function AR:ArmDrop(w, from, kind, card)
    local a = AR.Bank()
    if not a or not win or type(w) ~= "table" then return end
    if S.state ~= "ready" then
        AR.Sound("no")
        return
    end
    local got, why
    -- (worn once it is that card's for good: asked twice, AR.SURE)
    local sure = S.bindArmed
    S.bindArmed = nil
    if kind == "tray" then
        if not from then return end
        got = AR.ArmTake(a, from)
    elseif kind == "card" then
        if AR.SURE and AR.SURE.bind and AR.BIND and not from and w.b == nil and type(card) == "table" and card.arm ~= w and AR.Find(a, card.u) == card
            and AR.ArmFits(AR.OfCard(card, AR.scale or 1)) then
            local id = tostring(w.u) .. ">" .. tostring(card.u)
            if sure ~= id then
                S.bindArmed = id
                win.line:SetText("Once worn it is " .. (AR.Shown(card) or "this card") .. "'s for good. Again to confirm.")
                win.line:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
                AR.Sound("pick")
                return
            end
        end
        got, why = AR.ArmGive(a, w, from, card)
    else
        return
    end
    if got == "same" then return end
    self:Refresh()
    AR.Sound(got and (kind == "tray" and "unseat" or "seat") or "no")
    if not got and why == "hands" then
        win.line:SetText("Only a humanoid holds a weapon.")
        win.line:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    elseif not got and why == "bound" then
        win.line:SetText("It is another card's.")
        win.line:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    end
end
-- A right click on a weapon in the tray: to the card whose page is open.
function AR:ArmQuick(w)
    local p = win and win.page
    if not (p and p.card and p:IsShown()) then
        AR.Sound("no")
        return
    end
    self:ArmDrop(w, nil, "card", p.card)
end
-- THE SLOTS CLEARED, AND WHAT IS NOT WANTED DISCARDED (0.1.1093). The
-- player: "let's make a button to clear all abilities and weapons from
-- equipped slots, and also we need a way to spend or get rid of ability and
-- weapon cards". Asked which slots, the open card's or every card's:
-- "Both". Asked what a discarded one should give (told that abilities and
-- weapons together drop about three times as often as cards, so luck or
-- points for each would outweigh the cards' own): "Nothing".
-- CLEAR: "Clear" on the page's LOADOUT heading empties that card's slots;
-- "Clear slots" in the deck's heading empties every card's. Everything
-- goes back to the inventory, nothing is lost, and a rule made for an
-- ability waits on its card for the ability to come back. What a card
-- came with is not in a slot and stays. Between fights only, a party
-- locked in or not (as a slot is set). The deck's pill asks twice: the
-- first click turns it into "Click again", and it is itself again once the
-- mouse leaves it (Claude's: a slip there would cost a whole party's
-- setting up; the page's pill does not ask). Each shows only while there
-- is something to clear.
-- DISCARD: a click on an ability or a weapon in the inventory veils the
-- window and shows that very one over Keep and Discard (as a card spent is
-- shown and asked about, 0.1.1057). Discarded, it is gone for good and
-- gives nothing. One in a slot is taken out first. That it is the plain
-- click, which did nothing until now: Claude's.
-- ESCAPE puts such a question away, the card's too (AR.BoxesOff), before
-- it closes the window: Claude's, unasked.
function AR.Unslot(a, card)
    if type(card) ~= "table" or AR.Find(a, card.u) ~= card then return 0 end
    local n = 0
    if type(card.ab) == "table" then
        for _, item in ipairs(card.ab) do
            if type(item) == "table" then
                a.abils[#a.abils + 1] = item
                n = n + 1
            end
        end
        card.ab = nil
    end
    if type(card.arm) == "table" then
        a.arms[#a.arms + 1] = card.arm
        card.arm = nil
        n = n + 1
    end
    return n
end
-- Every card of the deck: how many things came back, off how many cards.
function AR.UnslotAll(a)
    local n, cards = 0, 0
    for _, card in ipairs(a.deck) do
        local got = AR.Unslot(a, card)
        if got > 0 then n, cards = n + got, cards + 1 end
    end
    return n, cards
end
-- How many things a card holds in its slots; with no card, the whole deck.
function AR.SlotsHeld(a, card)
    if card == nil then
        local n = 0
        for _, c in ipairs(a.deck) do n = n + AR.SlotsHeld(a, c) end
        return n
    end
    if type(card) ~= "table" then return 0 end
    local n = type(card.arm) == "table" and 1 or 0
    if type(card.ab) == "table" then
        for _, item in ipairs(card.ab) do
            if type(item) == "table" then n = n + 1 end
        end
    end
    return n
end
-- Where a free ability ("abil") or weapon ("arm") lies in the inventory;
-- nothing for one that is in a slot, or gone.
function AR.Loose(a, kind, thing)
    local list = (kind == "arm" and a.arms) or (kind == "abil" and a.abils) or nil
    if type(list) ~= "table" or type(thing) ~= "table" then return nil end
    for i, x in ipairs(list) do
        if x == thing then return i, list end
    end
    return nil
end
-- A free one discarded: gone for good, for nothing. Returns it.
function AR.Discard(a, kind, thing)
    local i, list = AR.Loose(a, kind, thing)
    if not i then return nil end
    table.remove(list, i)
    return thing
end
-- (the deck's pill, asked a first time or not)
function AR.ClearArm(on)
    S.clearArmed = on and true or nil
    local b = win and win.clearAll
    if not b then return end
    b.primary = on and true or nil
    b:SetLabel(on and "Click again" or "Clear slots")
    b:Repaint()
end
-- A clear pill clicked: `all` the deck's, else the page's.
function AR:ClearSlots(all)
    local a = AR.Bank()
    if not a or not win then return end
    if S.state ~= "ready" then
        AR.Sound("no")
        return
    end
    local n
    if all then
        if AR.SlotsHeld(a) == 0 then return end
        if not S.clearArmed then
            AR.ClearArm(true)
            AR.Sound("pick")
            return
        end
        -- (it is itself again at the Refresh under: with nothing left in a
        -- slot the pill goes, and an asking with it, AR.ClearSync)
        n = AR.UnslotAll(a)
    else
        local card = picked()
        if not card then return end
        n = AR.Unslot(a, card)
    end
    if n == 0 then return end
    self:Refresh()
    AR.Sound("unseat")
end
-- At every Refresh: each pill is there only while it has something to
-- clear, between fights.
function AR.ClearSync()
    if not win then return end
    local a = AR.Bank()
    local ready = a ~= nil and S.state == "ready"
    local b = win.clearAll
    if b then
        local on = ready and AR.SlotsHeld(a) > 0
        if not on and S.clearArmed then AR.ClearArm(false) end
        b:SetShown(on)
    end
    local p = win.page
    local c = p and p.clearOne
    if c then c:SetShown(ready and p.card ~= nil and AR.SlotsHeld(a, p.card) > 0) end
end
function AR.ClearMake()
    local b = ns.Pill(win, "Clear slots", function() AR:ClearSlots(true) end, { h = 16, font = 9, pad = 14, minW = 0 })
    b:SetPoint("RIGHT", win.sort, "LEFT", -6, 0)
    b:SetFrameLevel(win:GetFrameLevel() + 3)
    local enter, leave = b:GetScript("OnEnter"), b:GetScript("OnLeave")
    b:SetScript("OnEnter", function(self)
        if enter then enter(self) end
        AR.ShowTip(self, { { "Every card's abilities and weapons return to the inventory.", 1, 1, 1 } })
    end)
    b:SetScript("OnLeave", function(self)
        if leave then leave(self) end
        GameTooltip:Hide()
        if S.clearArmed then AR.ClearArm(false) end
    end)
    b:Hide()
    win.clearAll = b
    local p = win.page
    if p and p.abox then
        local c = ns.Pill(p.abox, "Clear", function() AR:ClearSlots(false) end, { h = 14, font = 9, pad = 12, minW = 0 })
        c:SetPoint("TOPRIGHT", p.abox, "TOPRIGHT", -8, -5)
        c:SetFrameLevel(p.abox:GetFrameLevel() + 3)
        c:Hide()
        p.clearOne = c
    end
end
-- The box that asks about discarding: the very ability or weapon, as it
-- lies in the inventory, over Keep and Discard. A click beside the box
-- keeps it too. The look is the card's box's (AR.AskMake).
AR.DISCARD = { w = 220, pad = 14, k = 1.6, veil = 0.72, head = 34, foot = 48 }
function AR.DiscardMake()
    local K = AR.DISCARD
    local k = CreateFrame("Button", nil, win)
    k:SetAllPoints(win)
    k:SetFrameStrata("DIALOG")
    k:SetFrameLevel(win:GetFrameLevel() + 60)
    k.veil = ns.RoundedRect(k, 0, 1, 11, 0, 0, 0, K.veil)
    k:SetScript("OnClick", function() AR.DiscardOff(true) end)
    k:SetScript("OnHide", function() k.of, k.kind = nil, nil end)
    local box = CreateFrame("Frame", nil, k)
    box:SetSize(K.w, K.head + AC_H * K.k + K.foot)
    box:SetPoint("CENTER", k, "CENTER", 0, 0)
    box:SetFrameLevel(k:GetFrameLevel() + 2)
    if box.EnableMouse then box:EnableMouse(true) end
    AR.PanelSkin(box)
    k.box = box
    k.title = text(box, 12, true)
    k.title:SetPoint("TOP", box, "TOP", 0, -K.pad)
    k.title:SetText("Discard this?")
    k.card = makeAbilCard(box)
    k.card:SetScale(K.k)
    k.card:SetPoint("TOP", box, "TOP", 0, -K.head / K.k)
    k.card:SetScript("OnEnter", function(self) AR.AbilTip(self) end)
    k.card:SetScript("OnLeave", function() GameTooltip:Hide() end)
    k.keep = ns.Pill(box, "Keep", function() AR.DiscardOff(true) end, { h = 22, pad = 12, font = 10 })
    k.keep:SetPoint("BOTTOMLEFT", box, "BOTTOMLEFT", K.pad, K.pad)
    k.go = ns.Pill(box, "Discard", function() AR:DiscardPick() end, { h = 22, pad = 12, font = 10, primary = true })
    k.go:SetPoint("BOTTOMRIGHT", box, "BOTTOMRIGHT", -K.pad, K.pad)
    -- (0.1.1097: a weapon that two more can go into)
    k.merge = ns.Pill(box, "Merge", function() AR:MergeWeapon() end, { h = 22, pad = 12, font = 10 })
    k.merge:SetPoint("BOTTOM", box, "BOTTOM", 0, K.pad)
    do
        local enter, leave = k.merge:GetScript("OnEnter"), k.merge:GetScript("OnLeave")
        k.merge:SetScript("OnEnter", function(self)
            if enter then enter(self) end
            AR.ShowTip(self, { { "This weapon and two more of its kind and quality become one of the next quality.", 1, 1, 1 } })
        end)
        k.merge:SetScript("OnLeave", function(self)
            if leave then leave(self) end
            GameTooltip:Hide()
        end)
    end
    k.merge:Hide()
    k:Hide()
    return k
end
-- The box shown for a free ability or weapon; false where it can't be.
function AR.DiscardShow(kind, thing)
    if not win then return false end
    if win.toss == nil then
        local ok, got = pcall(AR.DiscardMake)
        win.toss = (ok and got) or false
        if not win.toss and MinimalUIDB then MinimalUIDB.arenadiscardfail = tostring(got) end
    end
    local k = win.toss
    if not k then return false end
    local ok, drawn = pcall(function()
        fillAbilCard(k.card, kind == "abil" and thing or nil)
        if kind == "arm" then return AR.ArmFill(k.card, thing) end
        return k.card.item ~= nil
    end)
    if not (ok and drawn) then
        k:Hide()
        if not ok and MinimalUIDB then MinimalUIDB.arenadiscardfail = tostring(drawn) end
        return false
    end
    k:Show()
    k.of, k.kind = thing, kind
    if k.merge then
        local a = AR.Bank()
        k.merge:SetShown(kind == "arm" and a ~= nil and #AR.ArmMates(a, thing) >= AR.MERGE - 1)
    end
    return true
end
-- The box put away (`heard`: by the player's hand, the thing kept).
function AR.DiscardOff(heard)
    local k = win and win.toss
    if not k then return end
    local was = k.of ~= nil
    k.of, k.kind = nil, nil
    k:Hide()
    if heard and was then AR.Sound("unseat") end
end
-- At every Refresh: the box stays only between fights, for a thing still
-- free in the inventory.
function AR.DiscardSync()
    local k = win and win.toss
    if not k then return end
    if not k.of then
        if k:IsShown() then k:Hide() end
        return
    end
    local a = AR.Bank()
    if not a or S.state ~= "ready" or not AR.Loose(a, k.kind, k.of) then return AR.DiscardOff() end
end
-- An ability or a weapon of the inventory clicked: it is shown and asked
-- about (where the box can't be made, a menu of one line asks).
function AR:DiscardAsk(kind, thing, owner)
    local a = AR.Bank()
    if not a or not win or type(thing) ~= "table" then return end
    if S.state ~= "ready" or not AR.Loose(a, kind, thing) then
        AR.Sound("no")
        return
    end
    GameTooltip:Hide()
    if AR.DiscardShow(kind, thing) then
        AR.Sound("pick")
    elseif type(ns.OpenMenu) == "function" then
        ns.OpenMenu(owner, { { key = "go", label = "Discard" } }, nil, function() AR:Discarding(kind, thing) end, 100, false, true)
    end
end
-- The box's Discard: the box goes, then the thing does.
function AR:DiscardPick()
    local k = win and win.toss
    local kind, thing = k and k.kind or nil, k and k.of or nil
    AR.DiscardOff()
    self:Discarding(kind, thing)
end
function AR:Discarding(kind, thing)
    local a = AR.Bank()
    if not a or not win or S.state ~= "ready" then return end
    if not AR.Discard(a, kind, thing) then return end
    self:Refresh()
    AR.Sound("fold")
end
-- A question that is up (a card to spend, a thing to discard) put away,
-- the thing kept: true when there was one. Escape asks this first.
function AR.BoxesOff()
    local up = false
    if win and win.ask and win.ask.of then
        AR.AskOff(true)
        up = true
    end
    if win and win.toss and win.toss.of then
        AR.DiscardOff(true)
        up = true
    end
    return up
end
-- MERGING (0.1.1097). A friend's idea, brought by the player 2026-12-19:
-- "one way to discard cards is to ... merge 3 or 5 (open for chat on that
-- number) of a card into an upgraded version". Told the find rates (three
-- Commons of one creature are about 250 kills of it), the player: "yes to
-- merging by threes, weapons too", and of weapons: "let's do any 3 of a
-- quality AND type (3 common daggers, e.g.)".
-- A CARD: it and two more of its creature and its tier become ONE card of
-- the next tier. The one merged INTO keeps all it has; of the others the
-- two given the least xp go (Claude's): their xp goes to it, what was
-- slotted on them back to the inventory, the points placed on them and
-- owed to them to the deck. Never an earned card, a card of a party locked
-- in, or the highest tier.
-- A WEAPON: a free one and two more free ones of its kind and its power
-- become that one, a power higher. It keeps its name.
AR.MERGE = 3
-- The cards that can go INTO `card`, the first to go first.
function AR.MergeMates(a, card)
    local out = {}
    if type(a) ~= "table" or type(card) ~= "table" or AR.Kept(card) or held(a, card.u) then return out end
    local q = AR.TierOf(card)
    if q >= #AR.TIERS then return out end
    local there = false
    for i, other in ipairs(a.deck) do
        if other == card then
            there = true
        elseif AR.Same(card, other) and not AR.Kept(other) and (AR.TierOf(other)) == q and not held(a, other.u) then
            out[#out + 1] = { card = other, xp = AR.XpOf(other), i = i }
        end
    end
    if not there then return {} end
    table.sort(out, function(x, y)
        if x.xp ~= y.xp then return x.xp < y.xp end
        return x.i > y.i
    end)
    for i, e in ipairs(out) do out[i] = e.card end
    return out
end
function AR.CanMerge(a, card) return #AR.MergeMates(a, card) >= AR.MERGE - 1 end
-- Returns the card's new tier, the levels it rose and the points that came
-- back to the deck; or nil (nothing is lost by the asking).
function AR.Merge(a, u)
    local card = type(a) == "table" and AR.Find(a, u) or nil
    if not card then return nil end
    local mates = AR.MergeMates(a, card)
    if #mates < AR.MERGE - 1 then return nil end
    local xp, pts = 0, 0
    for i = 1, AR.MERGE - 1 do
        local other = mates[i]
        local _, had = AR.Points(other)
        xp, pts = xp + AR.XpOf(other), pts + had + AR.Owed(other)
        takeOut(a, other)
    end
    card.q = (AR.TierOf(card)) + 1
    local rose = AR.Gain(card, xp)
    a.pts = a.pts + pts
    return card.q, rose, pts
end
-- The free weapons that can go into a free weapon.
function AR.ArmMates(a, w)
    local out = {}
    if type(a) ~= "table" or type(w) ~= "table" or not AR.Loose(a, "arm", w) then return out end
    local p = AR.ArmPower(w.p)
    if p >= AR.ARMS.top or not AR.ARM[w.k or ""] then return out end
    for _, x in ipairs(a.arms) do
        -- (one won on a mission still under way goes only with its like)
        if x ~= w and type(x) == "table" and x.k == w.k and AR.ArmPower(x.p) == p and (x.run and true or false) == (w.run and true or false) then out[#out + 1] = x end
    end
    return out
end
-- Returns the weapon's new power, or nil.
function AR.ArmMerge(a, w)
    local mates = AR.ArmMates(a, w)
    if #mates < AR.MERGE - 1 then return nil end
    for i = 1, AR.MERGE - 1 do AR.Discard(a, "arm", mates[i]) end
    w.p = AR.ArmPower(w.p) + 1
    return w.p
end
-- ON SCREEN. A card: "Merge" at the foot of its page, beside "Spend this
-- card", there only while it can be merged; it asks for a second click
-- (two cards go for good), and the asking is for THAT card: another page
-- opened, or the mouse gone, and it is itself again. A weapon: "Merge" in
-- the box a click on it opens (AR.DiscardMake), between Keep and Discard,
-- there only while two more of its kind and power lie free.
function AR.MergeArm(u)
    S.mergeArmed = u or nil
    local b = win and win.page and win.page.merge
    if not b then return end
    b.primary = u and true or nil
    b:SetLabel(u and "Click again" or "Merge")
    b:Repaint()
end
function AR:MergeCard()
    local a = AR.Bank()
    if not a or not win then return end
    local card = picked()
    if not card or S.state ~= "ready" or not AR.CanMerge(a, card) then
        AR.Sound("no")
        return
    end
    if S.mergeArmed ~= card.u then
        AR.MergeArm(card.u)
        AR.Sound("pick")
        return
    end
    AR.MergeArm(nil)
    if not AR.Merge(a, card.u) then return end
    self:Refresh()
    AR.Sound("level")
end
function AR:MergeWeapon()
    local k = win and win.toss
    local w = k and k.kind == "arm" and k.of or nil
    AR.DiscardOff()
    local a = AR.Bank()
    if not a or not w or S.state ~= "ready" then return end
    if not AR.ArmMerge(a, w) then
        AR.Sound("no")
        return
    end
    self:Refresh()
    AR.Sound("level")
end
function AR.MergeSync()
    if not win then return end
    local p = win.page
    local b = p and p.merge
    if not b then return end
    local a = AR.Bank()
    local on = a ~= nil and S.state == "ready" and p.card ~= nil and AR.CanMerge(a, p.card)
    if S.mergeArmed and not (on and p.card.u == S.mergeArmed) then AR.MergeArm(nil) end
    b:SetShown(on)
end
function AR.MergeMake()
    local p = win and win.page
    if not (p and p.foot and p.spend) then return end
    local b = ns.Pill(p.foot, "Merge", function() AR:MergeCard() end, { h = 22, pad = 12, font = 10 })
    b:SetPoint("RIGHT", p.spend, "LEFT", -8, 0)
    local enter, leave = b:GetScript("OnEnter"), b:GetScript("OnLeave")
    b:SetScript("OnEnter", function(self)
        if enter then enter(self) end
        AR.ShowTip(self, { { "This card and two more of its creature and tier become one of the next tier.", 1, 1, 1 } })
    end)
    b:SetScript("OnLeave", function(self)
        if leave then leave(self) end
        GameTooltip:Hide()
        if S.mergeArmed then AR.MergeArm(nil) end
    end)
    b:Hide()
    p.merge = b
end
-- One more of a pack joins, on the table (AR.AID): its card filled, in a
-- place of its own or in the place of the one that fell, and the pack's
-- cards moved to make room.
function AR.JoinShow(e, quiet)
    if type(e) ~= "table" or not plain(e.t) or type(S.all) ~= "table" or not S.party then return end
    if type(e.f) == "table" then S.all[e.t] = e.f end
    local f = S.all[e.t]
    if not f then return end
    local foes = {}
    for i = #S.party + 1, #S.all do foes[#foes + 1] = S.all[i] end
    AR.foeSpots = AR.Spots(foes)
    for j = 1, #foes do
        local c = cards[AR.PARTY + 1 + j]
        if c then
            if j == e.t - #S.party then
                c.lift = 0
                fillCard(c, f)
                setHealth(c, plain(e.hp) and e.hp or f.hp)
            end
            if c.f then place(c) end
        end
    end
    if not quiet then
        local c = cards[AR.PARTY + 1 + (e.t - #S.party)]
        if c and c.f then float(c, "Arrives", GOLD) end
        AR.Sound("boss")
    end
end
-- A boss enrages, on the table (AR.ENRAGE): the word over its card, heard.
function AR.RageShow(e)
    if type(e) ~= "table" or not plain(e.t) or not S.party then return end
    local c = cardOf(e.t)
    if c and c.f then float(c, "Enraged", RED) end
    AR.Sound("boss")
end
-- THE END OF A FIGHT: A WORD, A LIGHT, A REPORT (0.1.1108). The player:
-- "i'd like to do something about "victory" - it seems pretty boring right
-- now. they do a kind of /cheer thing which is great and all, but nothing
-- really does anything to indicate victory, and i'm not sure i need to do
-- the "Continue" button at all, not sure what waiting for anything is going
-- to do", and then: "maybe we could fix the "continue" problem by having an
-- after-battle report popup to show things like cards leveling up, spoils,
-- MVP, etc". So, as a fight ends on the table:
--   THE WORD ("VICTORY", "DEFEAT", "STALEMATE") is struck across the side
-- that lost (the enemy's for a fight nobody won), large, in gold or red,
-- for `into + hold + out` seconds;
--   THE LIGHT of the fight (AR.HEAT) goes out in gold where it was won;
--   THE REPORT opens over the table `report` seconds in (later where a
-- card's level show is still running): a row a card of the party with the
-- harm it did, what it healed, what it took and what it earned, a star on
-- the one that did most (harm and healing together) in a fight won, and
-- under them what was won. Its button is the old "Continue"; a click
-- beside the box puts it away to look at the table, where the old button
-- still stands. A CARD'S LEVEL IS A BAR THERE (0.1.1110; the player, with
-- a picture of the first report: "i need to maybe have the current level
-- and next level values at the left and right ends of what i assume is the
-- XP column, respectively"): the level it has now, a bar of its xp to the
-- next with what this fight gave brighter, the next level, and what it
-- earned after them; at its last level the bar is full and no level
-- follows. "Taken" is "Damage taken" ("i had to think on what "Taken"
-- meant"; "Damage dealt" beside it: Claude's), and the star stands right
-- before its card's name, on its line ("align the star icon a bit
-- better"). After a mission's fight won its three supplies stand in
-- Continue's place (0.1.1109; the player: "move the supply choice into the
-- report"): one click takes the supply and goes on. Put away without
-- choosing, the old way is still there: Continue, then the supplies' box.
--   WHO DID IT is read from the fight's events alone (AR.ReportOf): a hit
-- and a spell are their maker's; a poison's or another lingering hurt's
-- tick is whoever last put it on that enemy; a tick nobody of yours put
-- there is nobody's. All the looks, times, words and what counts for the
-- star: Claude's. AR.VICTORY = nil is the table as it was.
AR.VICTORY = { word = { win = "VICTORY", loss = "DEFEAT", time = "STALEMATE", fled = "FLED" }, size = 34, band = 72, into = 0.16, from = 1.5, hold = 1.3, out = 0.45,
    gold = { 1, 0.8, 0.32 }, flare = 1.7, report = 1.9, after = 0.15, across = true, part = true, w = 712, row = 22, bar = 80, pick = 170, xpBar = 60,
    top = 58, rule = 13, heads = 18, rows = 34,
    x = { name = 34, nameW = 150, bar = 192, dealt = 330, taken = 386, prevented = 456, healed = 512, lvl = 556, xp = 562, got = 698 } }
-- What is seen of the word `t` seconds in: how strong, and how large;
-- nothing before it and after.
function AR.WonPose(t)
    local V = AR.VICTORY
    if not V or not plain(t) or t < 0 or t >= V.into + V.hold + V.out then return nil end
    if t < V.into then return t / V.into, V.from - (V.from - 1) * t / V.into end
    if t < V.into + V.hold then return 1, 1 end
    return max(0, 1 - (t - V.into - V.hold) / V.out), 1
end
function AR.WonMake()
    if not win then return nil end
    if win.won then return win.won end
    local V = AR.VICTORY
    local F = CreateFrame("Frame", nil, win)
    F:SetFrameLevel(win:GetFrameLevel() + 40)
    F:SetHeight(V.band)
    F.shade = F:CreateTexture(nil, "BACKGROUND")
    F.shade:SetAllPoints(F)
    F.shade:SetColorTexture(0, 0, 0, 0.8)
    F.lines = {}
    for i, at in ipairs({ "TOP", "BOTTOM" }) do
        local l = F:CreateTexture(nil, "BORDER")
        l:SetHeight(1)
        l:SetPoint(at .. "LEFT", F, at .. "LEFT", 0, 0)
        l:SetPoint(at .. "RIGHT", F, at .. "RIGHT", 0, 0)
        F.lines[i] = l
    end
    F.stamp = CreateFrame("Frame", nil, F)
    F.stamp:SetSize(10, 10)
    F.stamp:SetPoint("CENTER", F, "CENTER", 0, 0)
    F.word = text(F.stamp, V.size, true)
    F.word:SetPoint("CENTER", F.stamp, "CENTER", 0, 0)
    F:Hide()
    win.won = F
    return F
end
-- The word for how a fight went (`out`), struck across the side that lost.
-- ACROSS THE WHOLE TABLE (0.1.1117; `AR.VICTORY.across = nil`: the side
-- that lost). The player, with a picture of it over the enemy's side: "the
-- VICTORY announcement on the mob side of things looks like we're giving
-- them the victory flag". It is the fight's word, not a side's: from the
-- party's left edge to the enemy's right. CLAUDE'S (over the party's side
-- alone a DEFEAT would read as the same mistake the other way round).
function AR.WonShow(out)
    local V = AR.VICTORY
    local F = V and V.word[out or ""] and AR.WonMake() or nil
    if not F then return false end
    local side = out == "loss" and win.partySide or win.bossSide
    local col = out == "win" and V.gold or (out == "loss" and RED or T.text)
    F:ClearAllPoints()
    F:SetPoint("LEFT", V.across and win.partySide or side, "LEFT", 6, 0)
    F:SetPoint("RIGHT", V.across and win.bossSide or side, "RIGHT", -6, 0)
    F.out = out
    F.word:SetText(V.word[out])
    F.word:SetTextColor(col[1], col[2], col[3])
    for _, l in ipairs(F.lines) do l:SetColorTexture(col[1], col[2], col[3], 0.55) end
    F:SetAlpha(0)
    F.stamp:SetScale(V.from)
    F:Show()
    return true
end
-- WHAT ROSE, AS ITS CARD, AND WHAT THE RISE CHANGED (0.1.1115; `AR.UPS =
-- nil`: a grown ability is a line among the spoils as before, a card's
-- rise only "Level 3" in its row). The player, with a picture of the
-- report: "put the actual card on here and show the level up please, for
-- any card type. anything that levels up. separate this into sections if
-- needed", and then: "in the victory report, add the changes that occur
-- as a result of levelup, if any. "from this value -> to this value"".
--   A section LEVEL UP over the table: every card of the party that rose,
-- as its card (the size of a pack's on the board), and under it its level
-- and each number the level changed; then every ability that grew, as its
-- small card, with whose it is and what of its text changed. `most` of
-- each; a grown ability past that is a line among the spoils.
--   WHAT A LEVEL CHANGES ON A CARD is its health, its attack, its spell
-- where it has one and its healing where it has one (AR.Build), and the
-- points it has to place (AR.Earned). ON AN ABILITY: whatever of its
-- lines reads differently (AR.AbilLines); one whose lines do not change
-- with its level shows none (some of those do grow in the fight: their
-- lines do not say it yet, noted before).
AR.UPS = { k = 0.62, slot = 125, aslot = 140, most = 5, words = 13, arrow = 8, agap = 3, tips = true, line = 12, head = 18, gap = 6, after = 12,
    stats = { { "Health", "hp" }, { "Attack", "atk" }, { "Spell", "spell", "int" }, { "Healing", "heal", "spi" } } }
-- A LINE UNDER A CARD IS PIECES IN A ROW (0.1.1117): "Health 16", the
-- arrow, "21" brighter; a level's in gold; a word alone in the middle.
-- Until now it was one piece of text with the arrow inside it, and the
-- arrow stood high (the player, with a picture: "the icons are off pretty
-- badly. (need to move those down)"). Which way such a picture is moved
-- inside text is not known for this game, so it is not inside text any
-- more: the arrow is a picture of its own between the two, on their
-- middle line, and the row is set in the middle by its pieces' widths.
function AR.UpRow(b, R, cx, y, l, w)
    local U = AR.UPS
    if not R.l then
        R.l, R.r = text(b.box, 9, false), text(b.box, 9, false)
        R.l:SetWordWrap(false)
        R.r:SetWordWrap(false)
        R.a = b.box:CreateTexture(nil, "ARTWORK")
        R.a:SetTexture(MEDIA .. "micro_right")
        R.a:SetSize(U.arrow, U.arrow)
    end
    local dim, lit = l.gold and GOLD or T.textDim, l.gold and GOLD or T.text
    R.l:ClearAllPoints()
    R.r:ClearAllPoints()
    R.a:ClearAllPoints()
    R.l:Show()
    if l[2] == nil then
        -- (a word alone: cut where it is wider than its place)
        local c = l.dim and T.textDim or lit
        R.l:SetText(tostring(l[1]))
        R.l:SetTextColor(c[1], c[2], c[3])
        R.l:SetWidth(w - 4)
        R.l:SetJustifyH("CENTER")
        R.l:SetPoint("TOP", b.box, "TOPLEFT", cx, -y)
        R.r:Hide()
        R.a:Hide()
        return R
    end
    R.l:SetWidth(0)
    R.l:SetText((l[1] ~= "" and (tostring(l[1]) .. " ") or "") .. tostring(l[2]))
    R.l:SetTextColor(dim[1], dim[2], dim[3])
    R.r:SetText(tostring(l[3]))
    R.r:SetTextColor(lit[1], lit[2], lit[3])
    R.a:SetVertexColor(dim[1], dim[2], dim[3], 1)
    local all = (R.l:GetStringWidth() or 0) + U.agap + U.arrow + U.agap + (R.r:GetStringWidth() or 0)
    R.l:SetPoint("TOPLEFT", b.box, "TOPLEFT", cx - all / 2, -y)
    R.a:SetPoint("LEFT", R.l, "RIGHT", U.agap, 0)
    R.r:SetPoint("LEFT", R.a, "RIGHT", U.agap, 0)
    R.r:Show()
    R.a:Show()
    return R
end
-- What rising from level `from` changed on `card`: lines { word, from,
-- to }, and the card as a fighter now.
function AR.UpCard(card, from)
    local now = AR.OfCard(card, AR.scale or 1)
    local old = {}
    for k, v in pairs(card) do old[k] = v end
    old.lv = from
    local was = AR.OfCard(old, AR.scale or 1)
    if not now or not was then return {}, now end
    local lines = { { "Level", was.clv, now.clv, gold = true } }
    for _, s in ipairs(AR.UPS.stats) do
        local a, b = was[s[2]], now[s[2]]
        if (not s[3] or AR.StatUsed(now, s[3])) and plain(a) and plain(b) and a ~= b then lines[#lines + 1] = { s[1], a, b } end
    end
    local pts = AR.Earned(card) - AR.Earned(old)
    if pts > 0 then lines[#lines + 1] = { "+" .. pts .. (pts == 1 and " point to place" or " points to place"), gold = true } end
    return lines, now
end
-- What its last level changed on the ability `item` of the fighter `f`:
-- of each of its lines that reads differently, the words before the first
-- number that changed, and that number then and now.
function AR.UpAbil(f, item)
    local lv, lines = AR.AbilLv(item), {}
    if lv <= 1 then return lines end
    -- (what it does from this level on: AR.LEVEL_FX)
    local ab0 = AR.ABIL[item.d or ""]
    if AR.LEVEL_FX and ab0 and type(ab0.grow) == "table" and ab0.grow.lv == lv then
        for _, l in ipairs(AR.GrowSays(item.d, f, lv, true)) do
            local num = l[1]:match("(%d[%d%.]*%%)")
            lines[#lines + 1] = { "New: " .. AR.FX[l[2]].word .. (num and (" " .. num) or ""), gold = true }
        end
    end
    local a, b = AR.AbilLines(item.d, f, lv - 1, true) or {}, AR.AbilLines(item.d, f, lv, true) or {}
    for i = 1, #b do
        if a[i] and a[i] ~= b[i] then
            local na, nb, at, to = {}, {}, {}, {}
            for s, n, e in a[i]:gmatch("()(%+?%d[%d%.]*%%?)()") do na[#na + 1], at[#at + 1], to[#to + 1] = n, s, e end
            for n in b[i]:gmatch("(%+?%d[%d%.]*%%?)") do nb[#nb + 1] = n end
            for j = 1, #na do
                if nb[j] and na[j] ~= nb[j] then
                    lines[#lines + 1] = AR.UpWords(a[i], at[j], to[j], na[j], nb[j])
                    -- (what a level added, by its name: "Self: missed 13%
                    -- more" is Blur; AR.LEVEL_FX)
                    for _, l in ipairs(AR.LEVEL_FX and AR.GrowOf(ab0, lv) and AR.GrowSays(item.d, f, lv, true) or {}) do
                        if l[1] == b[i] then lines[#lines] = { AR.FX[l[2]].word, na[j], nb[j] } end
                    end
                    break
                end
            end
        end
    end
    return lines
end
-- (what stands for a line there, in few words: the number at `s` to `e`
-- of the line `l` was `was` and is `now`. A status by its name alone
-- ("Ward: takes 30% less" is Ward); words too long for their place give
-- way to what follows the number ("8% > 8.8% harder"), or to their first.)
function AR.UpWords(l, s, e, was, now)
    local w = l:sub(1, s - 1):gsub("[%s,:]+$", "")
    local at, name
    for _, fx in pairs(AR.FX) do
        local p = w:find(fx.word, 1, true)
        if p and (not at or p > at) then at, name = p, fx.word end
    end
    if name then return { name, was, now } end
    local most = AR.UPS and AR.UPS.words or 13
    if #w <= most then return { w, was, now } end
    local tail = (l:sub(e):match("^%s*([^,]*)") or ""):gsub("%s+$", "")
    if tail ~= "" and #tail <= most then return { "", was, now .. " " .. tail } end
    return { (w:match("^(%S+)") or ""), was, now }
end
-- Everything that rose in the fight settled as `with` says (AR.ReportOf):
-- { card, f, i, lines } a card, { item, own, i, of, lines } an ability;
-- and which of `with.grew` are among them.
function AR.UpsOf(with, rows)
    local U = AR.UPS
    if not U or type(with) ~= "table" then return nil end
    local cards, ups, asCard = type(with.cards) == "table" and with.cards or {}, {}, {}
    local nc, na = 0, 0
    for i, card in ipairs(cards) do
        local r = type(with.rose) == "table" and with.rose[i] or 0
        if plain(r) and r > 0 and type(card) == "table" and plain(card.lv) and nc < U.most then
            local ok, lines, f = pcall(AR.UpCard, card, max(1, floor(card.lv) - r))
            if ok and f then
                nc = nc + 1
                ups[#ups + 1] = { card = card, f = f, i = i, lines = lines }
            end
        end
    end
    for _, g in ipairs(type(with.grew) == "table" and with.grew or {}) do
        if type(g) == "table" and type(g.item) == "table" and AR.ABIL[g.item.d or ""] and na < U.most then
            local okF, f = pcall(AR.OfCard, cards[g.i or 0], AR.scale or 1)
            local ok, lines = pcall(AR.UpAbil, okF and f or nil, g.item)
            na = na + 1
            ups[#ups + 1] = { item = g.item, own = g.own and true or nil, i = g.i, of = (rows and rows[g.i or 0]) and rows[g.i].name or "", lines = ok and lines or {},
                f = okF and type(f) == "table" and f or nil }
            asCard[g] = true
        end
    end
    return ups, asCard
end
-- WHAT ROSE CAN BE POINTED AT (0.1.1121; `AR.UPS.tips = nil`: not). The
-- player, of an ability's card on the report: "add a mouseover tooltip for
-- the cards please". The cards there take no mouse (a card of the table's
-- make would be picked, dragged and turned by it; an ability's would be
-- slotted), so a frame of its own lies over each, which takes no click and
-- shows what the same card shows elsewhere: an ability its tooltip at the
-- level it has reached, for the card that has it (AR.AbilRows); a card its
-- name and what it does (AR.CardLines), and nothing of clicks, there being
-- none. A fault shows no tooltip and is written down.
function AR.UpTip(h)
    local u = h and h.u
    if type(u) ~= "table" then return false end
    if type(u.item) == "table" then
        local lines = AR.AbilRows(u.item.d, AR.AbilWord(u.item), u.f, AR.AbilLv(u.item))
        if u.own then lines[#lines + 1] = { "Innate", 0.5, 0.5, 0.54 } end
        return AR.ShowTip(h, lines)
    end
    local f = u.f
    if type(f) ~= "table" then return false end
    local okL, lines = pcall(AR.CardLines, f)
    AR.TipBeside(h)
    GameTooltip:SetText(AR.Shown(f) or f.name, 1, 1, 1)
    if f.label then GameTooltip:AddLine(f.name, 0.6, 0.6, 0.65) end
    for _, l in ipairs(okL and lines or {}) do GameTooltip:AddLine(l, 0.86, 0.89, 0.94) end
    GameTooltip:Show()
    return true
end
-- (the frame over the `n`th of them: `w` by `h` at `x`, `y` of the box)
function AR.UpHover(b, P, n, u, x, y, w, h)
    P.tips = P.tips or {}
    local t = P.tips[n]
    if not t then
        t = CreateFrame("Frame", nil, b.box)
        t:SetFrameLevel(b.box:GetFrameLevel() + 20)
        if t.EnableMouse then t:EnableMouse(true) end
        if t.SetMouseClickEnabled then pcall(t.SetMouseClickEnabled, t, false) end
        t:SetScript("OnEnter", function(self)
            local ok, err = pcall(AR.UpTip, self)
            if not ok then
                GameTooltip:Hide()
                if MinimalUIDB then MinimalUIDB.arenaupsfail = tostring(err) end
            end
        end)
        t:SetScript("OnLeave", function() GameTooltip:Hide() end)
        P.tips[n] = t
    end
    t.u = u
    t:ClearAllPoints()
    t:SetPoint("TOPLEFT", b.box, "TOPLEFT", x, -y)
    t:SetSize(w, h)
    t:Show()
    return t
end
-- The section of it on the report `b`, from `top` down its box. Returns
-- where what follows begins. With nothing risen: nothing, and `top`.
function AR.UpsShow(b, rep, top)
    local U, V = AR.UPS, AR.VICTORY
    b.ups = b.ups or { cards = {}, abils = {}, rows = {} }
    local P = b.ups
    if not P.head then
        P.head = text(b.box, 9, true, T.textDim)
        -- (the words a card says as it rises, as a heading)
        P.head:SetText(string.upper("Level up"))
    end
    for _, c in ipairs(P.cards) do c:Hide() end
    for _, a in ipairs(P.abils) do a:Hide() end
    for _, t in ipairs(P.tips or {}) do t:Hide() end
    local nTip = 0
    for _, R in ipairs(P.rows) do
        R.l:Hide()
        R.r:Hide()
        R.a:Hide()
    end
    local cs, as = {}, {}
    for _, u in ipairs((U and type(rep.ups) == "table") and rep.ups or {}) do
        if u.card and u.f then cs[#cs + 1] = u elseif u.item then as[#as + 1] = u end
    end
    P.head:SetShown(#cs + #as > 0)
    if #cs + #as == 0 then return top end
    P.head:ClearAllPoints()
    P.head:SetPoint("TOP", b.box, "TOP", 0, -top)
    top = top + U.head
    local nRow = 0
    -- (the lines under one, their middle at `cx`, from `y` down, `w` wide:
    -- an ability's are wider than its card, "Spell damage 100% > 110%")
    local function cap(cx, y, lines, w)
        for i, l in ipairs(lines) do
            nRow = nRow + 1
            P.rows[nRow] = P.rows[nRow] or {}
            AR.UpRow(b, P.rows[nRow], cx, y + (i - 1) * U.line, l, w)
        end
        return #lines
    end
    if #cs > 0 then
        local k, most = U.k, 0
        local x0 = (V.w - #cs * U.slot) / 2
        for j, u in ipairs(cs) do
            -- (its size first and for good, its creature after: a picture
            -- asked for in a frame scaled afterwards is wrong, fanPut)
            local c = P.cards[j]
            if not c then
                c = makeCard(0, b.box)
                c:SetScale(k)
                P.cards[j] = c
            end
            local cx = x0 + (j - 0.5) * U.slot
            c:ClearAllPoints()
            c:SetPoint("TOPLEFT", b.box, "TOPLEFT", (cx - CW * k / 2) / k, -top / k)
            AR.FlipOff(c)
            fillCard(c, u.f)
            pcall(AR.XpLineSync, c, u.f)
            if U.tips then
                nTip = nTip + 1
                pcall(AR.UpHover, b, P, nTip, u, cx - CW * k / 2, top, CW * k, CH * k)
            end
            most = max(most, cap(cx, top + CH * k + U.gap, u.lines, U.slot))
        end
        top = top + CH * k + U.gap + most * U.line + U.after
    end
    if #as > 0 then
        local most, slot = 0, U.aslot or U.slot
        local x0 = (V.w - #as * slot) / 2
        for j, u in ipairs(as) do
            local a = P.abils[j]
            if not a then
                a = makeAbilCard(b.box)
                a:SetFrameLevel(b.box:GetFrameLevel() + 2)
                if a.EnableMouse then a:EnableMouse(false) end
                P.abils[j] = a
            end
            local cx = x0 + (j - 0.5) * slot
            a:ClearAllPoints()
            a:SetPoint("TOPLEFT", b.box, "TOPLEFT", cx - AC_W / 2, -top)
            fillAbilCard(a, u.item, u.own)
            a:Show()
            if U.tips then
                nTip = nTip + 1
                pcall(AR.UpHover, b, P, nTip, u, cx - AC_W / 2, top, AC_W, AC_H)
            end
            -- (whose it is, then what changed)
            local lines = { { u.of, dim = true } }
            for _, l in ipairs(u.lines) do lines[#lines + 1] = l end
            most = max(most, cap(cx, top + AC_H + U.gap, lines, slot))
        end
        top = top + AC_H + U.gap + most * U.line + U.after
    end
    return top
end
-- What the fight `res` was, for the report: { out, foe, rounds, rows, most,
-- spoils }. A row a card of `party`: { name, q, dealt, healed, taken, fell,
-- left, xp (earned), lv (risen to), mvp }. `with`: { xp, rose, cards, grew,
-- found, told, boss } as the table has them when the fight is settled.
--   WHAT A CARD DID (0.1.1112, AR.CREDIT; where the fight says everyone's
-- whole health, `res.max`): a row has `prevented` too (damage kept off the
-- party: what its Ward, Weak, Guard and Shield took off a hit, an attack
-- that missed for its dodging, its Blind or its Blur, a turn its stun
-- cost an enemy at that enemy's usual attack, the hurts its cleansing
-- ended), and `score`: damage that took health off the enemy as a part of
-- the enemy side's health, and healing, `prevented` and `taken` times
-- AR.CREDIT.taken as parts of the party's. What a Might or a Mark added
-- to another's hit is its giver's damage, not the hitter's. The star is
-- the highest score; `top` is that score, `share` a row's part of all.
function AR.ReportOf(res, party, with)
    if type(res) ~= "table" then return nil end
    with = type(with) == "table" and with or {}
    local n, rows = #(party or {}), {}
    for i = 1, n do
        local f = party[i]
        rows[i] = { name = AR.Shown(f) or "", q = f.q, dealt = 0, healed = 0, taken = 0,
            fell = (res.fell and res.fell[i]) and true or false, left = (res.left and res.left[i]) and true or false }
    end
    -- (who last put what on whom: by[victim][mark] = maker)
    local by = {}
    local function put(t, k, a)
        if plain(t) and plain(a) and k then
            by[t] = by[t] or {}
            by[t][k] = a
        end
    end
    local function add(i, key, v)
        if plain(i) and rows[i] and plain(v) and v > 0 then rows[i][key] = rows[i][key] + v end
    end
    -- (AR.CREDIT: everyone's health as the fight goes, each side's whole)
    local C = (AR.CREDIT and type(res.max) == "table") and AR.CREDIT or nil
    local cur, PH, EH = {}, 0, 0
    if C then
        for i, v in pairs(res.max) do
            if plain(i) and plain(v) and v > 0 then
                cur[i] = v
                if i <= n then PH = PH + v else EH = EH + v end
            end
        end
        for i = 1, n do rows[i].prevented, rows[i].did, rows[i].soaked = 0, 0, 0 end
    end
    -- (what of `dmg` on `t` took health off it; `hp`: what it has after)
    local function real(t, dmg, hp)
        local had = plain(t) and cur[t] or nil
        if plain(t) and plain(hp) and C then cur[t] = hp end
        if not plain(dmg) then return 0 end
        return had and min(dmg, had) or dmg
    end
    -- (whose a share named `k` is, on a hit of `a` on `t`: a fighter, or
    -- whoever put that on)
    local function whose(k, a, t)
        if plain(k) then return k end
        local A, B = by[a or 0] or {}, by[t or 0] or {}
        if k == "might" then return A.might or a end
        if k == "mark" then return B.mark end
        if k == "ward" then return B.ward or t end
        if k == "weak" then return A.weak end
        if k == "blind" then return A.blind end
        if k == "blur" then return B.blur or t end
        if k == "guard" then return t end
        return nil
    end
    -- (an enemy's attacks and what they did; who stunned it; turns lost)
    local foeOut, foeHits, stunBy, lost = {}, {}, {}, {}
    for _, e in ipairs(res.events or {}) do
        local k = e.k
        if k == "hit" or k == "spell" then
            local eff = real(e.t, e.dmg, e.hp)
            if plain(e.t) and e.t > n then
                local mine = plain(e.dmg) and e.dmg or 0
                local part = mine > 0 and eff / mine or 0
                if C and type(e.cr) == "table" then
                    for key, v in pairs(e.cr) do
                        local who = whose(key, e.a, e.t)
                        if who ~= e.a and plain(who) and rows[who] and plain(v) and v > 0 then
                            mine = mine - v
                            add(who, "dealt", v)
                            add(who, "did", v * part)
                        end
                    end
                end
                add(e.a, "dealt", mine)
                if C then add(e.a, "did", mine * part) end
            end
            add(e.t, "taken", e.dmg)
            if C and plain(e.t) and e.t <= n and plain(e.a) and e.a > n then
                add(e.t, "soaked", eff)
                foeOut[e.a] = (foeOut[e.a] or 0) + eff + (plain(e.soak) and e.soak or 0)
                foeHits[e.a] = (foeHits[e.a] or 0) + 1
                for key, v in pairs(type(e.cr) == "table" and e.cr or {}) do add(whose(key, e.a, e.t), "prevented", v) end
                add((by[e.t] and by[e.t].shield) or e.t, "prevented", e.soak)
            end
        elseif k == "miss" then
            if C and plain(e.a) and e.a > n and plain(e.t) and e.t <= n then
                foeHits[e.a] = (foeHits[e.a] or 0) + 1
                for key, v in pairs(type(e.cr) == "table" and e.cr or {}) do add(whose(key, e.a, e.t), "prevented", v) end
            end
        elseif k == "tick" then
            local eff = real(e.t, e.dmg, e.hp)
            add(e.t, "taken", e.dmg)
            if plain(e.t) and e.t > n then
                -- (what a card's Thorns gave back is whoever put them on;
                -- hurts ended and dealt at once are the ender's)
                local who
                if C and e.fx == "thorns" and plain(e.src) then who = (by[e.src] and by[e.src].thorns) or e.src
                elseif C and plain(e.src) then who = e.src
                elseif by[e.t] then who = by[e.t][e.fx or ""] end
                add(who, "dealt", e.dmg)
                if C then add(who, "did", eff) end
            elseif C then
                add(e.t, "soaked", eff)
            end
        elseif k == "venom" or k == "bane" then
            put(e.t, "poison", e.a)
        elseif k == "plague" then
            put(e.t, "weak", e.a)
        elseif k == "hex" then
            put(e.t, "blind", e.a)
        elseif k == "fx" then
            put(e.t, e.fx, e.a)
        elseif k == "stun" then
            if plain(e.t) and e.t > n then stunBy[e.t] = e.a end
        elseif k == "skip" then
            if C and plain(e.a) and e.a > n and stunBy[e.a] then lost[#lost + 1] = { stunBy[e.a], e.a } end
        elseif k == "cleanse" then
            if C then add(e.a, "prevented", e.saved) end
        elseif k == "pay" then
            add(e.a, "taken", e.dmg)
            real(e.a, e.dmg, e.hp)
        elseif k == "mend" then
            add(e.a, "healed", e.heal)
            real(e.t, 0, e.hp)
        elseif k == "regen" then
            add((by[e.t or 0] and by[e.t].regen) or e.t, "healed", e.heal)
            real(e.t, 0, e.hp)
        elseif k == "stand" or k == "join" then
            real(e.t, 0, e.hp)
        end
    end
    -- (a turn an enemy lost to a stun: what its attacks came to in this
    -- fight, one with another; of one that never attacked, the enemy's)
    if C then
        local allOut, allHits = 0, 0
        for f, c in pairs(foeHits) do allOut, allHits = allOut + (foeOut[f] or 0), allHits + c end
        for _, l in ipairs(lost) do
            local c = foeHits[l[2]] or 0
            add(l[1], "prevented", c > 0 and (foeOut[l[2]] or 0) / c or (allHits > 0 and allOut / allHits or 0))
        end
    end
    local top, best, most, all, high = 0, nil, 0, 0, 0
    for i = 1, n do
        local r = rows[i]
        if C then
            r.score = (EH > 0 and r.did / EH or 0) + (PH > 0 and (r.healed + r.prevented + C.taken * r.soaked) / PH or 0)
            r.prevented = floor(r.prevented + 0.5)
            all, high = all + r.score, max(high, r.score)
        end
        r.dealt, r.healed, r.taken = floor(r.dealt + 0.5), floor(r.healed + 0.5), floor(r.taken + 0.5)
        if (res.won or (AR.FLEE_MID and res.out == "fled")) and not r.left then r.xp = r.fell and AR.FellXp(with.xp) or (plain(with.xp) and with.xp or 0) end
        if type(with.rose) == "table" and (with.rose[i] or 0) > 0 then
            r.lv = (type(with.cards) == "table" and with.cards[i] and plain(with.cards[i].lv)) and with.cards[i].lv or true
        end
        -- (where it stands now: its level, its xp and what the next takes;
        -- no `need` at its last)
        local card = type(with.cards) == "table" and with.cards[i] or nil
        if type(card) == "table" and plain(card.lv) then
            r.lvl = floor(card.lv)
            if r.lvl < AR.CapOf(card) then
                r.need = AR.Need(r.lvl)
                r.have = max(0, min(r.need, plain(card.xp) and card.xp or 0))
                -- (what of it this fight gave: all of it after a rise)
                r.new = r.lv and r.have or max(0, min(r.have, r.xp or 0))
            end
        end
        most = max(most, r.dealt)
        local did = C and r.score or (r.dealt + r.healed)
        if did > top then top, best = did, i end
    end
    if C then
        for i = 1, n do rows[i].share = all > 0 and rows[i].score / all or 0 end
    end
    if res.won and best then rows[best].mvp = true end
    -- (what rose, as cards: AR.UPS)
    local ups, asCard
    if AR.UPS then
        local okU, got, set = pcall(AR.UpsOf, with, rows)
        if okU then ups, asCard = got, set elseif MinimalUIDB then MinimalUIDB.arenaupsfail = tostring(got) end
    end
    local spoils, told = {}, type(with.told) == "table" and with.told or {}
    if told.relic and AR.RELICS and AR.RELICS[told.relic] then spoils[#spoils + 1] = { "micro_achievement", GOLD, AR.RELICS[told.relic].name } end
    if type(told.arm) == "table" then
        local w, kind = told.arm, AR.ARM[told.arm.k or ""]
        spoils[#spoils + 1] = { kind and kind.icon or "micro_wpn_sword", T.text, str(w.n) and w.n or (kind and kind.word) or "Weapon" }
    end
    if type(with.found) == "table" and AR.ABIL[with.found.d or ""] then
        spoils[#spoils + 1] = { AR.ABIL[with.found.d].emblem or "micro_spell", T.text, AR.AbilWord(with.found) }
    end
    if plain(told.luck) and told.luck > 0 then spoils[#spoils + 1] = { "micro_star", GOLD, told.luck .. (told.luck == 1 and " lucky find" or " lucky finds") } end
    for _, g in ipairs(type(with.grew) == "table" and with.grew or {}) do
        if type(g) == "table" and rows[g.i or 0] and type(g.item) == "table" and not (asCard and asCard[g]) then
            spoils[#spoils + 1] = { "micro_up", GOLD, rows[g.i].name .. ": " .. AR.AbilWord(g.item) }
        end
    end
    local boss = type(with.boss) == "table" and with.boss or {}
    return { out = res.out, foe = str(boss.name) and boss.name or "", rounds = plain(res.rounds) and res.rounds or 0, rows = rows, most = most, spoils = spoils,
        top = C and high or nil, ups = ups }
end
function AR.ReportMake()
    if not win then return nil end
    if win.report then return win.report end
    local V = AR.VICTORY
    local X = V.x
    local b = CreateFrame("Button", nil, win)
    b:SetAllPoints(win)
    b:SetFrameStrata("DIALOG")
    b:SetFrameLevel(win:GetFrameLevel() + 50)
    b.veil = ns.RoundedRect(b, 0, 1, 11, 0, 0, 0, AR.DISCARD.veil)
    -- (a click beside the box: put away, the table to look at)
    b:SetScript("OnClick", function() AR.ReportOff() end)
    local box = CreateFrame("Frame", nil, b)
    box:SetSize(V.w, 200)
    box:SetPoint("CENTER", b, "CENTER", 0, 0)
    box:SetFrameLevel(b:GetFrameLevel() + 2)
    if box.EnableMouse then box:EnableMouse(true) end
    AR.PanelSkin(box)
    b.box = box
    b.title = text(box, 18, true)
    b.title:SetPoint("TOP", box, "TOP", 0, -14)
    b.sub = text(box, 10, false, T.textDim)
    b.sub:SetPoint("TOP", b.title, "BOTTOM", 0, -4)
    -- THE TABLE ON A FRAME OF ITS OWN (0.1.1115): it stands lower where
    -- what rose is shown over it (AR.UPS). ITS NUMBERS UNDER ONE HEADING:
    -- the player, with a picture of "Damage dealt, Healing, Prevented,
    -- Damage taken": "we're doing it again where we say "prevented" but
    -- it's confusing at first. let's just make a section for "Damage" and
    -- then have sub-columns under that with Taken, Prevented, Healed, etc".
    -- DAMAGE over a rule, and under it Dealt, Taken, Prevented, Healed.
    local tbl = CreateFrame("Frame", nil, box)
    tbl:SetSize(V.w, 10)
    tbl:SetPoint("TOPLEFT", box, "TOPLEFT", 0, -V.top)
    tbl:SetFrameLevel(box:GetFrameLevel() + 1)
    b.tbl = tbl
    b.group = text(tbl, 9, true, T.textDim)
    b.group:SetPoint("TOP", tbl, "TOPLEFT", (X.dealt - 30 + X.healed) / 2, 0)
    b.group:SetText("DAMAGE")
    b.rule = tbl:CreateTexture(nil, "BORDER")
    b.rule:SetPoint("TOPLEFT", tbl, "TOPLEFT", X.dealt - 30, -V.rule)
    b.rule:SetSize(X.healed - X.dealt + 30, 1)
    b.rule:SetColorTexture(1, 1, 1, 0.12)
    b.heads = {}
    for _, h in ipairs({ { "Dealt", X.dealt }, { "Taken", X.taken }, { "Prevented", X.prevented }, { "Healed", X.healed } }) do
        local fs = text(tbl, 9, false, T.textDim)
        fs:SetPoint("TOPRIGHT", tbl, "TOPLEFT", h[2], -V.heads)
        fs:SetText(h[1])
        b.heads[#b.heads + 1] = fs
        if h[1] == "Prevented" then b.prevHead = fs end
    end
    -- (over the bar, where it is a card's part in the fight: AR.CREDIT)
    b.barHead = text(tbl, 9, false, T.textDim)
    b.barHead:SetPoint("TOPLEFT", tbl, "TOPLEFT", X.bar, -V.heads)
    b.barHead:SetText("Contribution")
    b.lvHead = text(tbl, 9, false, T.textDim)
    b.lvHead:SetPoint("TOP", tbl, "TOPLEFT", X.xp + V.xpBar / 2, -V.heads)
    b.lvHead:SetText("Level")
    b.rows = {}
    for i = 1, AR.PARTY do
        local y = -(V.rows + (i - 1) * V.row)
        local r = {}
        r.star = tbl:CreateTexture(nil, "ARTWORK")
        r.star:SetSize(12, 12)
        r.star:SetTexture(MEDIA .. "micro_star.tga")
        r.star:SetVertexColor(V.gold[1], V.gold[2], V.gold[3], 1)
        r.name = text(tbl, 11, true)
        r.name:SetPoint("TOPLEFT", tbl, "TOPLEFT", X.name, y)
        r.name:SetWidth(X.nameW)
        r.name:SetJustifyH("LEFT")
        if r.name.SetWordWrap then r.name:SetWordWrap(false) end
        -- (right before the name, on its line)
        r.star:SetPoint("RIGHT", r.name, "LEFT", -5, 0)
        r.barBg = tbl:CreateTexture(nil, "BORDER")
        r.barBg:SetSize(V.bar, 4)
        r.barBg:SetPoint("TOPLEFT", tbl, "TOPLEFT", X.bar, y - 4)
        r.barBg:SetColorTexture(1, 1, 1, 0.07)
        r.bar = tbl:CreateTexture(nil, "ARTWORK")
        r.bar:SetSize(1, 4)
        r.bar:SetPoint("TOPLEFT", tbl, "TOPLEFT", X.bar, y - 4)
        -- (ITS PART AS A NUMBER, 0.1.1121; `AR.VICTORY.part = nil`: the
        -- line alone. The player: "can we write in a contribution score
        -- value?" Its share of the party's whole score, in percent, after
        -- its line: the five add up to a hundred, and the line (beside the
        -- best one's) says the same thing. That it is the share and not
        -- the score itself is this thread's.)
        r.part = text(tbl, 10, false, T.textDim)
        r.part:SetPoint("TOPLEFT", tbl, "TOPLEFT", X.bar + V.bar + 6, y)
        for _, k in ipairs({ "dealt", "healed", "prevented", "taken", "lvl", "got" }) do
            r[k] = text(tbl, 10, k == "dealt" or k == "got" or k == "lvl", k == "taken" and T.textDim or nil)
            r[k]:SetPoint("TOPRIGHT", tbl, "TOPLEFT", X[k], y)
        end
        -- (its xp to the next level: the whole of it, what is new of it
        -- brighter, and the level that follows)
        r.xpBg = tbl:CreateTexture(nil, "BORDER")
        r.xpBg:SetSize(V.xpBar, 4)
        r.xpBg:SetPoint("TOPLEFT", tbl, "TOPLEFT", X.xp, y - 4)
        r.xpBg:SetColorTexture(1, 1, 1, 0.07)
        r.xp = tbl:CreateTexture(nil, "ARTWORK")
        r.xp:SetSize(1, 4)
        r.xp:SetPoint("TOPLEFT", tbl, "TOPLEFT", X.xp, y - 4)
        -- (in the colour of the line on a card's face, 0.1.1114; the
        -- player: "make the report's xp bar violet to match". Green
        -- until then, and without AR.XPLINE.)
        local xc = AR.XPLINE and AR.XPLINE.col or GREEN
        r.xp:SetColorTexture(xc[1], xc[2], xc[3], 0.4)
        r.xpNew = tbl:CreateTexture(nil, "OVERLAY")
        r.xpNew:SetSize(1, 4)
        r.xpNew:SetColorTexture(xc[1], xc[2], xc[3], 1)
        r.xpNew.y = y - 4
        r.next = text(tbl, 10, false, T.textDim)
        r.next:SetPoint("TOPLEFT", tbl, "TOPLEFT", X.xp + V.xpBar + 6, y)
        b.rows[i] = r
    end
    b.spoils = {}
    for k = 1, 6 do b.spoils[k] = text(box, 10, false) end
    b.go = ns.Pill(box, "Continue", function() AR:Go() end, { h = 26, pad = 18 })
    b.go.primary = true
    b.go:SetPoint("BOTTOM", box, "BOTTOM", 0, 14)
    -- (after a mission's fight won: its supplies in place of Continue,
    -- AR:ReportPick; 0.1.1109)
    b.pickHead = text(box, 9, true, T.textDim)
    b.pickHead:SetPoint("BOTTOM", box, "BOTTOM", 0, 46)
    b.pickHead:SetText("SUPPLIES")
    b.picks = {}
    for n = 1, 3 do
        local p = ns.Pill(box, "Supply", function() AR:ReportPick(n) end, { h = 24, pad = 12, font = 10, minW = 104 })
        p:SetPoint("BOTTOM", box, "BOTTOM", (n - 2) * V.pick + 14, 14)
        p.pic = box:CreateTexture(nil, "ARTWORK")
        p.pic:SetSize(22, 22)
        p.pic:SetPoint("RIGHT", p, "LEFT", -6, 0)
        p.pic:SetTexCoord(0.08, 0.92, 0.08, 0.92)
        local enter, leave = p:GetScript("OnEnter"), p:GetScript("OnLeave")
        p:SetScript("OnEnter", function(self)
            if enter then enter(self) end
            if self.tip then AR.ShowTip(self, { { self.tip, 1, 1, 1 } }) end
        end)
        p:SetScript("OnLeave", function(self)
            if leave then leave(self) end
            GameTooltip:Hide()
        end)
        b.picks[n] = p
    end
    b:Hide()
    win.report = b
    return b
end
-- The report `rep` (AR.ReportOf), over the table.
function AR.ReportShow(rep)
    local V = AR.VICTORY
    local b = V and type(rep) == "table" and AR.ReportMake() or nil
    if not b then return false end
    local col = rep.out == "win" and V.gold or (rep.out == "loss" and RED or T.text)
    b.title:SetText(V.word[rep.out] or "")
    b.title:SetTextColor(col[1], col[2], col[3])
    b.sub:SetText(rep.foe .. ((rep.foe ~= "" and rep.rounds > 0) and "  ·  " or "") .. (rep.rounds > 0 and ("Round " .. rep.rounds) or ""))
    local n = 0
    for i, r in ipairs(b.rows) do
        local d = rep.rows[i]
        for _, w in pairs(r) do w:SetShown(d ~= nil) end
        if d then
            n = i
            local tc = AR.TierColor(d.q or 1)
            local dim = (d.fell or d.left) and 0.55 or 1
            r.star:SetShown(d.mvp == true)
            r.name:SetText(d.name)
            r.name:SetTextColor(tc[1] * dim, tc[2] * dim, tc[3] * dim)
            -- (its part in the fight beside the best one's, AR.CREDIT; its
            -- damage beside the most, without)
            local part = rep.most > 0 and d.dealt / rep.most or 0
            if rep.top then part = (rep.top > 0 and plain(d.score)) and d.score / rep.top or 0 end
            r.bar:SetShown(part > 0)
            r.bar:SetWidth(max(1, V.bar * part))
            if d.mvp then r.bar:SetColorTexture(V.gold[1], V.gold[2], V.gold[3], 1) else r.bar:SetColorTexture(0.78, 0.78, 0.84, 0.9) end
            local says = V.part and rep.top and plain(d.share)
            r.part:SetShown(says and true or false)
            r.part:SetText(says and (floor(d.share * 100 + 0.5) .. "%") or "")
            local pc = d.mvp and V.gold or T.textDim
            r.part:SetTextColor(pc[1], pc[2], pc[3])
            r.dealt:SetText(tostring(d.dealt))
            r.healed:SetText(d.healed > 0 and tostring(d.healed) or "")
            r.healed:SetTextColor(GREEN[1], GREEN[2], GREEN[3])
            r.taken:SetText(d.taken > 0 and tostring(d.taken) or "")
            r.prevented:SetText((plain(d.prevented) and d.prevented > 0) and tostring(d.prevented) or "")
            local got, gc = "", T.textDim
            if d.left then got = "Withdrew"
            elseif d.lv then got, gc = (plain(d.lv) and ("Level " .. d.lv) or "Level up"), GOLD
            elseif d.xp and d.xp > 0 then got, gc = "+" .. d.xp .. " xp", d.fell and RED or GREEN
            elseif d.fell then got, gc = "Fell", RED end
            r.got:SetText(got)
            r.got:SetTextColor(gc[1], gc[2], gc[3])
            -- (its level, its xp to the next, the next)
            local lc = d.lv and GOLD or T.text
            r.lvl:SetShown(d.lvl ~= nil)
            r.lvl:SetText(d.lvl and tostring(d.lvl) or "")
            r.lvl:SetTextColor(lc[1] * dim, lc[2] * dim, lc[3] * dim)
            r.xpBg:SetShown(d.lvl ~= nil)
            r.next:SetShown(d.need ~= nil)
            r.next:SetText(d.need and tostring(d.lvl + 1) or "")
            local whole = d.lvl and (d.need and V.xpBar * d.have / d.need or V.xpBar) or 0
            local fresh = d.need and V.xpBar * d.new / d.need or 0
            r.xp:SetShown(whole >= 1)
            r.xp:SetWidth(max(1, whole))
            r.xpNew:SetShown(fresh >= 1)
            r.xpNew:SetWidth(max(1, fresh))
            r.xpNew:ClearAllPoints()
            r.xpNew:SetPoint("TOPLEFT", b.tbl, "TOPLEFT", V.x.xp + max(0, whole - fresh), r.xpNew.y)
        end
    end
    b.prevHead:SetShown(rep.top ~= nil)
    b.barHead:SetShown(rep.top ~= nil)
    -- (what rose, as its card, and the table under it: AR.UPS)
    local top = V.top
    local okU, got = pcall(AR.UpsShow, b, rep, top)
    if okU and plain(got) then
        top = got
    else
        if MinimalUIDB then MinimalUIDB.arenaupsfail = tostring(got) end
        pcall(AR.UpsShow, b, {}, top)
    end
    b.tbl:ClearAllPoints()
    b.tbl:SetPoint("TOPLEFT", b.box, "TOPLEFT", 0, -top)
    local y = -(top + V.rows + n * V.row + 8)
    for k, fs in ipairs(b.spoils) do
        local sp = rep.spoils[k]
        fs:SetShown(sp ~= nil)
        if sp then
            fs:ClearAllPoints()
            fs:SetPoint("TOPLEFT", b.box, "TOPLEFT", V.x.name, y)
            fs:SetText(AR.Ico(sp[1], sp[2]) .. " " .. sp[3])
            fs:SetTextColor(sp[2][1], sp[2][2], sp[2][3])
            y = y - 16
        end
    end
    -- (the supplies offered, where there are any: in place of Continue)
    local offered = false
    for k, p in ipairs(b.picks) do
        local d = type(rep.picks) == "table" and AR.SUPPLY[rep.picks[k] or ""] or nil
        p:SetShown(d ~= nil)
        p.pic:SetShown(d ~= nil)
        if d then
            offered = true
            p.tip = d.tip
            p.pic:SetTexture("Interface\\Icons\\" .. d.icon)
            p:SetLabel(d.word)
            p:Repaint()
        end
    end
    b.pickHead:SetShown(offered)
    b.go:SetShown(not offered)
    b.box:SetHeight(-y + 54 + (offered and 18 or 0))
    b.go:Repaint()
    b:Show()
    return true
end
-- A supply taken on the report: the table again, and the supply with it.
function AR:ReportPick(n)
    local a = AR.Bank()
    local run = a and AR.OnRun(a) or nil
    if S.state ~= "over" or not run or run.gate or type(run.pick) ~= "table" or not AR.SUPPLY[run.pick[n] or ""] then
        AR.Sound("no")
        return false
    end
    self:Go()
    self:RunPick(n)
    return true
end
-- The report put away (the fight's end stays on the table).
function AR.ReportOff()
    if win and win.report then win.report:Hide() end
    if S.ending then S.ending.shown = true end
end
-- A fight has just ended on the table: the word, the light, and the report
-- to come.
function AR.EndShow(res)
    local V, with = AR.VICTORY, type(S.endOf) == "table" and S.endOf or {}
    S.endOf, S.ending = nil, nil
    if not V or type(res) ~= "table" or not win then return false end
    local rep = AR.ReportOf(res, S.party, { xp = S.xp, rose = S.rose, cards = S.cards, grew = S.grew, found = with.found, told = with.told, boss = S.boss })
    -- (not before a card's level show is done)
    local at = V.report
    for i = 1, #(S.party or {}) do
        local L = cards[i] and cards[i].lvfx
        if L and L.on and plain(L.t) then at = max(at, -L.t + AR.LVUP.hold + AR.LVUP.fade + V.after) end
    end
    -- (a mission's fight won: what it offers is chosen on the report)
    do
        local a = AR.Bank()
        local run = a and AR.OnRun(a) or nil
        if rep and res.out == "win" and run and not run.gate and type(run.pick) == "table" then rep.picks = { run.pick[1], run.pick[2], run.pick[3] } end
    end
    S.ending = { res = res, t = 0, rep = rep, at = at }
    if res.out == "win" then S.heat, S.glow = 1, "win" else S.glow = nil end
    AR.WonShow(res.out)
    return true
end
-- Every frame while a fight's end is on the table.
function AR.EndStep(dt)
    local E = S.ending
    if not E then return end
    if S.state ~= "over" or S.result ~= E.res then return AR.EndOff() end
    E.t = E.t + ((plain(dt) and dt > 0) and dt or 0)
    local F = win and win.won
    if F and F:IsShown() then
        local seen, big = AR.WonPose(E.t)
        if not seen then
            F:Hide()
        else
            F:SetAlpha(seen)
            F.stamp:SetScale(big)
        end
    end
    if not E.shown and E.t >= E.at then
        E.shown = true
        AR.ReportShow(E.rep)
    end
end
-- All of it away: the table goes on.
function AR.EndOff()
    S.ending, S.endOf = nil, nil
    if win and win.won then win.won:Hide() end
    if win and win.report then win.report:Hide() end
end
-- (at every redraw: away unless the fight it was for is still the one
-- ended on the table)
function AR.EndSync()
    if S.ending and (S.state ~= "over" or S.result ~= S.ending.res) then AR.EndOff() end
    if not S.ending and win and ((win.won and win.won:IsShown()) or (win.report and win.report:IsShown())) and S.state ~= "over" then AR.EndOff() end
end
-- A MISSION: A RUN THROUGH WRITTEN ZONES, BESIDE FREE PLAY (0.1.1099; the
-- whole of it in dist/ARENA.md). The player: "i'm starting to visualize
-- having both a roguelike "ok we're ready to face this mission with these 5
-- cards" mode and an adventure mode", and "what i don't want to do is
-- divorce this game from its symbiosis with the actual game".
--   THE ROAD is written by hand, a zone after a zone, each with what is
-- fought there and its boss, who is there whether or not you have met him
-- (a friend of the player's: it "shouldnt limit them"). A creature you HAVE
-- met is the book's own; one you have not is made from what is written
-- here (name, kind, level). EVERY NAME, KIND AND LEVEL BELOW IS A GUESS from
-- the world as it was, not measured in this one.
--   A ZONE is `lv` fights, each at its level, then the boss. A card keeps
-- its wounds from fight to fight and one that falls lies out until the
-- boss is beaten. After a fight won: one of three supplies (AR.SUPPLY), and
-- now and then a weapon, a real one, yours if you walk out. After the boss:
-- home with what was won, or on to the next zone with it still at stake. A
-- fight lost, or giving up, loses what was won; xp is kept, and nothing
-- brought in is ever lost. A mission's fights give no ability and cost no
-- vigor of their own: each zone costs every card one pip as it begins.
--   Every number, every supply and every boss's abilities: Claude's.
AR.ROAD = {
    { zone = "Elwynn Forest", lv = { 5, 6, 8, 9 },
        boss = { "Hogger", "Humanoid", 11, rank = "elite", keys = { stun = "Stun" } },
        foes = { { "Forest Spider", "Beast", 5, keys = { venom = true } }, { "Kobold Tunneler", "Humanoid", 6 }, { "Stonetusk Boar", "Beast", 6 }, { "Murloc", "Humanoid", 7 },
            { "Defias Bandit", "Humanoid", 8 }, { "Riverpaw Runt", "Humanoid", 9 }, { "Prowler", "Beast", 9 } } },
    { zone = "Westfall", lv = { 11, 13, 15, 17 },
        boss = { "Edwin VanCleef", "Humanoid", 20, rank = "elite", keys = { venom = true, hex = true } },
        foes = { { "Defias Trapper", "Humanoid", 12 }, { "Riverpaw Gnoll", "Humanoid", 13 }, { "Harvest Watcher", "Mechanical", 14 }, { "Goretusk", "Beast", 14 },
            { "Defias Pillager", "Humanoid", 15, keys = { sorcery = true } }, { "Murloc Coastrunner", "Humanoid", 15 }, { "Fleshripper", "Beast", 17 }, { "Dust Devil", "Elemental", 18, keys = { sorcery = true } } } },
    { zone = "Redridge Mountains", lv = { 17, 19, 21, 23 },
        boss = { "Gath'Ilzogg", "Humanoid", 26, rank = "elite", keys = { stun = "Stun", bane = true } },
        foes = { { "Redridge Mongrel", "Humanoid", 16 }, { "Tarantula", "Beast", 16, keys = { venom = true } }, { "Murloc Flesheater", "Humanoid", 18, keys = { plague = true } }, { "Dire Condor", "Beast", 19 },
            { "Blackrock Grunt", "Humanoid", 21 }, { "Blackrock Shadowcaster", "Humanoid", 21, keys = { sorcery = true, hex = true } }, { "Shadowhide Gnoll", "Humanoid", 23 } } },
}
-- `arm`: how often a fight won gives a weapon (a boss always does); `mend`:
-- a salve's share of health; `up`: the health one who fell stands up with;
-- what an elixir, a tonic and a whetstone add, each time; how many supplies
-- are offered; how near the fight's level its leader is.
AR.RUN = { arm = 1 / 4, mend = 0.25, up = 0.5, elixir = 0.10, tonic = 0.10, whet = 0.15, picks = 3, near = 2, again = true, luck = 1, under = 2 }
-- A MISSION FAR OVER THE PARTY WARNS (0.1.1106; `AR.RUN.under`, nil: no
-- warning). The player set out on the first mission (fights at 5 to 11)
-- with cards of level 1 and 2: "i just set out on my first mission and i'm
-- about to get clobbered. i guess we're supposed to free play to level up
-- some before we set out?", and of the fix offered, the levels shown
-- against the party's before setting out: "1 sounds good. it does say 5-11
-- so that's my mistake, but a warning would be good too". So with a
-- mission chosen and a party whose level (AR.PartyLevel, the mean) is
-- `under` or more below its first fight's, the line says the mission's
-- levels and the party's in red, and Set out asks a second click ("Set out
-- anyway"). The second click and the number are Claude's.
-- THREE MORE OF THE DRAFT, BUILT 0.1.1103 (each Claude's proposal, accepted
-- with the rest on 2026-12-19; each its own switch):
--   `AR.RUN.again`: a fight that reaches the round stop is not lost: the
-- same enemy again, the wounds as they are.
--   `AR.RUN.luck`: a boss beaten also pays lucky finds (a find's tier
-- thrown twice, the better kept), one for the first zone, two for the next
-- pressed on to, and so on; at stake like the weapons until home.
--   `AR.SCOUT`: what a written creature does is not shown (AR.CardLines)
-- until you have met it in the game or fought it once on a mission
-- (`a.roadSeen`). Its name is always shown, and nothing is held back by it.
AR.SCOUT = true
-- THE PARTY'S RELIC (0.1.1104; `AR.RELICS`, nil: none of it). The player
-- had asked for a third kind of thing beside abilities and weapons; Claude:
-- one for the whole party, from bosses only, one slot on the party and
-- none on a card ("i like this idea"). Proposed in full 2026-12-19 and
-- answered "Build it", with one doubt, left as it is: "the war banner is
-- useless against a boss ... if we can't swap that out during a RL run,
-- then it kind of sucks except for i guess an easier time making it TO the
-- boss. maybe i'm talking myself into it being ok after all."
-- A relic changes how a fight goes and is never used up. Each written
-- boss has one of its own and gives it the first time it is beaten, for
-- sure; it is at stake like the weapons (`run.relics`) and the deck's once
-- home (`a.relics`), never given twice. The party carries one (`a.relic`),
-- changed between fights and not on a mission (AR.Locked); in free play
-- too. Names, effects, numbers and pictures: Claude's.
--   collar: the first of the party to fall in a fight stands again at
-- `up` of its health, once (AR.Battle's `drop`).
--   compass: in round 1 the party acts before any enemy (the round's sort).
--   banner: each enemy down, the party's attacks `by` harder for the rest
-- of the fight, to `most` (`st.zeal`, read where a blow is worked out).
AR.RELICS = {
    collar = { name = "Chief's Collar", icon = "inv_jewelry_necklace_02", boss = "Hogger", up = 0.25, line = "Once a fight, your first card to fall stands again at a quarter health" },
    compass = { name = "Smuggler's Compass", icon = "inv_misc_pocketwatch_01", boss = "Edwin VanCleef", line = "In round 1 your cards act before any enemy" },
    banner = { name = "War Banner", icon = "inv_banner_03", boss = "Gath'Ilzogg", by = 0.10, most = 0.50, line = "Each enemy that falls: your attacks 10% harder, up to 50%" },
}
-- THE FIRST TALISMAN (0.1.1151; AR.KIND_VS). Told that kinds both ways
-- would make a school or two hurt nearly a whole deck, most cards being
-- people, the player: "we could start the game on installation with a
-- 5-card random pack and a starter talisman that gives resistance to
-- whatever we say humanoids are weak to. that way once we level up enough
-- we can diversify some by the time we add a new talisman to the
-- inventory." So every deck has it from the start (those of before too:
-- Claude's), carried unless another is; under it the party takes `by` less
-- from the schools of `resist` (so a Humanoid comes out about even and
-- another kind ahead: "gives resistance", read to the letter). Its name
-- and picture: Claude's.
AR.RELICS.charm = { name = "Wayfarer's Charm", icon = "inv_jewelry_talisman_01", by = 0.20, resist = { venom = true, grave = true }, line = "Your cards take 20% less from Venom and Grave" }
AR.RELIC_ORDER = { "collar", "compass", "banner", "charm" }
-- (once a deck: given, and carried where nothing is and no party is locked in)
function AR.CharmGive(a)
    if not AR.KIND_VS or not AR.RELICS or not AR.RELICS.charm or type(a) ~= "table" or a.charmed then return false end
    if type(a.relics) ~= "table" then a.relics = {} end
    a.relics.charm, a.charmed = true, true
    if not AR.RelicWorn(a) and not AR.Locked(a) then a.relic = "charm" end
    return true
end
function AR.RelicHas(a, k)
    return AR.RELICS ~= nil and type(a) == "table" and type(a.relics) == "table" and a.relics[k] == true and AR.RELICS[k] ~= nil
end
-- The one the party carries: its key, or nil.
function AR.RelicWorn(a)
    if type(a) ~= "table" or not str(a.relic) or not AR.RelicHas(a, a.relic) then return nil end
    return a.relic
end
-- Carried (`k` nil: none). Not with a party locked in or on a mission.
function AR.RelicWear(a, k)
    if type(a) ~= "table" or not AR.RELICS then return nil, "none" end
    if AR.Locked(a) then return nil, "locked" end
    if k ~= nil and not AR.RelicHas(a, k) then return nil, "none" end
    a.relic = k
    return true
end
-- Whether the party is well under the mission chosen, before setting out:
-- the party's level and the first fight's, or nil.
function AR.RunUnder(a, party)
    if type(a) ~= "table" or not plain(AR.RUN.under) or AR.OnRun(a) then return nil end
    local z = AR.ROAD and plain(a.mission) and AR.ROAD[a.mission] or nil
    if not z then return nil end
    local lv = AR.PartyLevel(party)
    if not plain(lv) or not plain(z.lv[1]) or z.lv[1] - lv < AR.RUN.under then return nil end
    return lv, z.lv[1]
end
-- A written zone's levels, as a free zone's stand in the menu: from its
-- first fight to its boss ("5-11").
function AR.RoadSpan(z)
    if type(z) ~= "table" or type(z.lv) ~= "table" or type(z.boss) ~= "table" then return "" end
    local lo, hi = z.lv[1], z.boss[3]
    if not plain(lo) or not plain(hi) then return "" end
    return lo == hi and tostring(lo) or (lo .. "-" .. hi)
end
-- The relic of a zone's boss: its key, or nil.
function AR.RelicOf(zi)
    local z = AR.RELICS and AR.ROAD and AR.ROAD[zi or 0]
    if not z then return nil end
    for _, k in ipairs(AR.RELIC_ORDER) do
        if AR.RELICS[k].boss == z.boss[1] then return k end
    end
    return nil
end
-- Those a mission has won, as words for the line (" Name." each), or "".
function AR.RelicNames(run)
    local s = ""
    if not AR.RELICS or type(run) ~= "table" or type(run.relics) ~= "table" then return s end
    for _, k in ipairs(AR.RELIC_ORDER) do
        if run.relics[k] then s = s .. " " .. AR.RELICS[k].name .. "." end
    end
    return s
end
-- The Collar on the table: the card's health again, a word over it.
function AR.RelicShow(e, quiet)
    if type(e) ~= "table" or not plain(e.t) or not S.party then return end
    local c = cardOf(e.t)
    if not (c and c.f) then return end
    if plain(e.hp) then setHealth(c, e.hp) end
    if quiet then return end
    float(c, "Stands", GOLD)
    AR.Sound("mend")
end
-- WHERE, WITH THE MENUS AWAY (0.1.1107). The zone's menu and the level's
-- are put away while a foe is turned up, and the heading said "ZONE" and
-- nothing else. The player, with a picture: "there's no ZONE info at the
-- top, just the word ZONE, after revealing the cards". So then the heading
-- says the zone and the level in plain words, where the menus stood.
function AR.WhereSync()
    local side = win and win.bossSide
    if not side then return end
    if not side.where then
        side.where = text(side, 10, false, T.text)
        side.where:SetPoint("TOPLEFT", side, "TOPLEFT", PAD + 44, -8)
    end
    local a = AR.Bank()
    local meet = a and type(a.meet) == "table" and a.meet or nil
    if not meet or (win.lands and win.lands:IsShown()) then
        side.where:Hide()
        return
    end
    local zone = str(meet.z) and meet.z or (S.land and S.land.name) or ""
    side.where:SetText((meet.run and "Mission: " or "") .. zone .. (plain(meet.lv) and ("  ·  Lv " .. meet.lv) or ""))
    side.where:Show()
end
-- FOR TESTING (0.1.1107; `AR.TESTING`, nil: none of it). The player: "for
-- now, give me a button to reset vigor pips while i test". A pill left of
-- "Bestiary" at the window's head: every card of the deck rested, at any
-- time. To go when the testing is done.
-- NOT FOR TESTERS (0.1.1145; `AR.TESTING.own = nil`: for everyone). The
-- player: "let's flip the switch to include Curios alongside the main
-- addon for testers". A pill that rests every card at any time is the
-- player's aid, not part of the game, so it stands only on a machine whose
-- saved file has the feature's own word (`features = { arena = true }`,
-- written by /men feature arena on: the player's has it since 0.1.927, a
-- tester's never did). Claude's (told).
AR.TESTING = { own = true }
function AR.TestOwn()
    local T2 = AR.TESTING
    if not T2 then return false end
    if type(T2) ~= "table" or not T2.own then return true end
    local db = MinimalUIDB
    return type(db) == "table" and type(db.features) == "table" and db.features.arena == true
end
function AR:VigorFill()
    local a = AR.Bank()
    if not a then return false end
    for _, card in ipairs(a.deck) do card.st, card.sr = nil, nil end
    self:Refresh()
    AR.Sound("mend")
    return true
end
function AR.TestMake()
    if not AR.TestOwn() or not win or win.vigorAll or not win.back then return end
    local p = ns.Pill(win, "Reset vigor", function() AR:VigorFill() end, { h = 22, pad = 22, minW = 0 })
    p:SetPoint("RIGHT", win.back, "LEFT", -8, 0)
    if win.shell and win.shell.Lift then win.shell:Lift(p) end
    win.vigorAll = p
end
-- THE SLOT: a small square after the front row's heading, shown once a
-- relic is owned: the picture of the one carried, dim with none. A click
-- lists those owned, the others by their boss's name, and "None".
AR.RELIC_AT = { x = 72, size = 16 }
function AR.RelicIcon(k)
    return "Interface\\Icons\\" .. AR.RELICS[k].icon
end
function AR.RelicMake()
    if not win or win.relic or not AR.RELICS then return end
    local b = CreateFrame("Button", nil, win)
    b:SetSize(AR.RELIC_AT.size, AR.RELIC_AT.size)
    b:SetPoint("TOPLEFT", win, "TOPLEFT", PARTY_X + PAD + PW + COL_GAP + AR.RELIC_AT.x, -(TOP + 5))
    b:SetFrameLevel(win:GetFrameLevel() + 3)
    ns.RoundedRect(b, -6, -1, 4, 0.20, 0.20, 0.23, 1)
    b.pic = b:CreateTexture(nil, "ARTWORK")
    b.pic:SetAllPoints(b)
    b:SetScript("OnClick", function() AR:RelicMenu() end)
    b:SetScript("OnEnter", function(self) AR.RelicTip(self) end)
    b:SetScript("OnLeave", function() GameTooltip:Hide() end)
    b:Hide()
    win.relic = b
end
function AR.RelicSync()
    local b = win and win.relic
    if not b then return end
    local a, any = AR.Bank(), false
    for _, k in ipairs(AR.RELICS and AR.RELIC_ORDER or {}) do
        if AR.RelicHas(a, k) then any = true end
    end
    b:SetShown(any)
    if not any then return end
    local k = AR.RelicWorn(a)
    if k then
        b.pic:SetTexCoord(0.08, 0.92, 0.08, 0.92)
        if b.pic:SetTexture(AR.RelicIcon(k)) == false then b.pic:SetTexture(MEDIA .. "micro_legacy.tga") end
        b.pic:SetAlpha(1)
    else
        b.pic:SetTexCoord(0, 1, 0, 1)
        b.pic:SetTexture(MEDIA .. "micro_legacy.tga")
        b.pic:SetAlpha(0.35)
    end
end
function AR.RelicTip(b)
    local a = AR.Bank()
    local k = a and AR.RelicWorn(a)
    local R = k and AR.RELICS[k]
    if not R then return AR.ShowTip(b, { { "Relic", 0.6, 0.6, 0.65 } }) end
    return AR.ShowTip(b, { { R.name, GOLD[1], GOLD[2], GOLD[3] }, { R.line, 0.86, 0.86, 0.9 } })
end
function AR:RelicMenu()
    local a = AR.Bank()
    if not a or not win or not win.relic or not AR.RELICS then return end
    if S.state ~= "ready" or AR.Locked(a) then
        AR.Sound("no")
        return
    end
    local o = {}
    for _, k in ipairs(AR.RELIC_ORDER) do
        local R = AR.RELICS[k]
        if AR.RelicHas(a, k) then
            o[#o + 1] = { key = k, label = R.name, icon = AR.RelicIcon(k), iconElse = MEDIA .. "micro_legacy.tga" }
        else
            if R.boss then o[#o + 1] = { key = "?" .. k, label = R.boss, icon = MEDIA .. "micro_help.tga", tint = { 0.5, 0.5, 0.55 } } end
        end
    end
    o[#o + 1] = { key = "none", label = "None" }
    ns.OpenMenu(win.relic, o, AR.RelicWorn(a) or "none", function(key) AR:RelicPick(key) end, 150, true)
end
function AR:RelicPick(key)
    local a = AR.Bank()
    if not a then return end
    local k = key ~= "none" and key or nil
    local ok = AR.RelicWear(a, k)
    AR.Sound(ok and (k and "seat" or "unseat") or "no")
    self:Refresh()
end
AR.SUPPLIES = { "bandage", "salve", "elixir", "tonic", "whetstone" }
-- (0.1.1100: each with a picture, one of the game's own item icons, by its
-- file's name. The player: "there's plenty of item icons here". The names
-- are from a list of the game's icons; the two potions' are also named in
-- this build's own source. That THIS client has the other three files is
-- not measured: one it has not shows no picture.)
AR.SUPPLY = {
    bandage = { word = "Bandage", icon = "inv_misc_bandage_01", tip = "The card hurt worst is whole again. One that fell stands up at half." },
    salve = { word = "Salve", icon = "inv_firstaid_healingsalve", tip = "Every card still standing gets a quarter of its health back." },
    elixir = { word = "Elixir", icon = "inv_potion_54", tip = "Every card hits a tenth harder until the mission ends." },
    tonic = { word = "Tonic", icon = "inv_potion_114", tip = "Every card has a tenth more health until the mission ends." },
    whetstone = { word = "Whetstone", icon = "inv_stone_sharpeningstone_01", tip = "Every card with a weapon hits 15% harder until the mission ends." },
}
-- The mission under way, kept with the deck: { zi = the zone, step = the
-- fight that is next (past the zone's `lv`: its boss), deep = zones pressed
-- on, hp = { [card] = the share of its health left; none: whole }, boon =
-- { [supply] = times }, won = weapons won, pick = the supplies offered,
-- gate = the boss is beaten and home or on is asked }.
function AR.OnRun(a) return type(a) == "table" and type(a.run) == "table" and a.run or nil end
-- A zone of the road is open once the one before it has been won.
function AR.RoadOpen(a, i)
    if type(a) ~= "table" or not plain(i) or not AR.ROAD[i] then return false end
    if i == 1 then return true end
    local won = type(a.roadWon) == "table" and a.roadWon[AR.ROAD[i - 1].zone] or nil
    return (plain(won) and won > 0) and true or false
end
-- A written creature as a fighter: the book's own of that name where you
-- have met it (the weakest such), with what is written of its abilities
-- added; else one made from what is written. `id`: the number a written one
-- goes by (under nothing, so no creature's).
function AR.RoadFoe(e, id, k)
    if type(e) ~= "table" or not str(e[1]) then return nil end
    local ladder = AR.ladder
    if AR.roadOf ~= ladder or not AR.roadBy then
        AR.roadBy, AR.roadOf = {}, ladder
        for _, f in ipairs(ladder or {}) do
            if str(f.name) and not f.folk and not AR.roadBy[f.name] then AR.roadBy[f.name] = f end
        end
    end
    local real, f = AR.roadBy[e[1]], {}
    local seen = type(MinimalUIDB) == "table" and type(MinimalUIDB.arena) == "table" and type(MinimalUIDB.arena.roadSeen) == "table" and MinimalUIDB.arena.roadSeen or {}
    if real then
        for key, v in pairs(real) do f[key] = v end
        f.keys = {}
        for key, v in pairs(type(real.keys) == "table" and real.keys or {}) do f.keys[key] = v end
        for key, v in pairs(type(e.keys) == "table" and e.keys or {}) do
            if f.keys[key] == nil then f.keys[key] = v end
        end
        return f
    end
    local lvl, rank = (plain(e[3]) and e[3] >= 1) and e[3] or 1, str(e.rank) and e.rank or nil
    local mul = AR.RANK[rank or ""] or PLAIN_RANK
    f = { id = id, name = e[1], lvl = lvl, rank = rank, t = str(e[2]) and e[2] or nil, keys = {}, written = true }
    for key, v in pairs(type(e.keys) == "table" and e.keys or {}) do f.keys[key] = v end
    if AR.TOUGH[rank or ""] then f.keys.guard = true end
    if f.keys.sorcery then f.mana = true end
    f.hp = max(1, floor((k or 1) * AR.BaseHealth(lvl) * mul.hp + 0.5))
    f.atk = max(1, floor(AR.BaseHit(lvl) * mul.atk + 0.5))
    f.suit = AR.SuitOf(f)
    if AR.SCOUT and not seen[e[1]] then f.veiled = true end
    return AR.Shape(f, lvl, k)
end
-- Who a mission meets next, by the dice: { run = true, z, zi, ids = which
-- of the zone's written creatures (the leader first), lv, lone = the boss }.
function AR.RunMeet(a, rng)
    local run = AR.OnRun(a)
    local z = run and AR.ROAD[run.zi or 0]
    if not z then return nil end
    -- (the same enemy again: a fight that reached the round stop)
    if type(run.again) == "table" then
        local m = run.again
        run.again = nil
        return m
    end
    local step = plain(run.step) and run.step or 1
    if step > #z.lv then return { run = true, z = z.zone, zi = run.zi, ids = { 0 }, lv = z.boss[3], lone = true } end
    local L, cands, best, nearest = z.lv[step], {}, nil, {}
    for n, e in ipairs(z.foes) do
        local d = abs(e[3] - L)
        if d <= AR.RUN.near then cands[#cands + 1] = n end
        if not best or d < best then best, nearest = d, { n }
        elseif d == best then nearest[#nearest + 1] = n end
    end
    if #cands == 0 then cands = nearest end
    local lead = cands[min(#cands, floor(rng() * #cands) + 1)]
    local top, any = z.foes[lead][3], {}
    for n, e in ipairs(z.foes) do
        if e[3] <= top and e[3] >= top - AR.PACK_NEAR then any[#any + 1] = n end
    end
    local meet = { run = true, z = z.zone, zi = run.zi, ids = { lead }, lv = L }
    for n = 2, AR.PackSize(rng) do meet.ids[n] = any[min(#any, floor(rng() * #any) + 1)] end
    return meet
end
-- What a mission met, as the foe of a fight (as AR.MeetFoe makes one of
-- free play).
function AR.RunFoe(a, meet)
    local z = (type(meet) == "table" and meet.run) and AR.ROAD[meet.zi or 0] or nil
    if not z or z.zone ~= meet.z or type(meet.ids) ~= "table" then return nil end
    local k, foe = AR.scale or 1, nil
    if meet.lone then
        local f = AR.RoadFoe(z.boss, -(meet.zi * 100), k)
        if not f then return nil end
        foe = AR.Boss(f)
    else
        local members = {}
        for _, n in ipairs(meet.ids) do
            local f = z.foes[n] and AR.RoadFoe(z.foes[n], -(meet.zi * 100 + n), k) or nil
            if f then members[#members + 1] = f end
        end
        if #members == 0 then return nil end
        foe = AR.Pack(nil, AR.MeetName(members), members)
    end
    AR.FoeMatch(foe, plain(meet.lv) and meet.lv or z.lv[1], meet.ids)
    foe.road = meet.zi
    return foe
end
-- A zone's toll: a pip of every card of the party.
function AR.RunToll(a)
    for _, u in ipairs(a.party) do
        local card = AR.Find(a, u)
        if card then AR.Tire(card) end
    end
end
-- A mission begun at zone `i` with the party as it stands. Nil where it
-- can't: locked in already, the zone not open, nobody in the party.
function AR.RunStart(a, i)
    if type(a) ~= "table" or AR.Locked(a) or not AR.RoadOpen(a, i) or #a.party == 0 then return nil end
    a.run = { zi = i, step = 1, deep = 0, hp = {}, boon = {}, won = 0 }
    AR.RunToll(a)
    return a.run
end
-- The party's fighters as the mission has them: what its supplies add, and
-- the health each begins the next fight with (`hpNow`).
function AR.RunParty(a, cards, party)
    local run = AR.OnRun(a)
    if not run then return end
    local B = type(run.boon) == "table" and run.boon or {}
    for i, f in ipairs(party) do
        local hit = 1 + (plain(B.elixir) and B.elixir or 0) * AR.RUN.elixir + ((f.arm and plain(B.whetstone)) and B.whetstone or 0) * AR.RUN.whet
        if hit ~= 1 then
            f.atk = max(1, floor(f.atk * hit + 0.5))
            if plain(f.spell) then f.spell = max(1, floor(f.spell * hit + 0.5)) end
        end
        if plain(B.tonic) and B.tonic > 0 then f.hp = max(1, floor(f.hp * (1 + B.tonic * AR.RUN.tonic) + 0.5)) end
        local share = cards[i] and type(run.hp) == "table" and run.hp[cards[i].u] or nil
        if plain(share) then f.hpNow = share <= 0 and 0 or max(1, floor(f.hp * min(1, share) + 0.5)) end
    end
end
-- The cards' vigor, taken down (`keep` nil) or put back as it was.
function AR.RunPips(cards, keep)
    if keep then
        for i, card in ipairs(cards) do card.st = keep[i] or nil end
        return keep
    end
    local out = {}
    for i, card in ipairs(cards) do out[i] = card.st == nil and false or card.st end
    return out
end
-- A weapon won: one of those the deck knows, as a kill used to give one,
-- one power better for every zone pressed on, and AT STAKE (`run`) until
-- the mission is walked out of. `sure`: no throw for whether.
function AR.RunArm(a, rng, sure)
    local run = AR.OnRun(a)
    local pool = AR.ArmPool(a)
    if not run or #pool == 0 then return nil end
    if not sure and rng() >= AR.RUN.arm then return nil end
    local O, total = AR.ARMS.odds, 0
    for _, id in ipairs(pool) do total = total + O[AR.ArmPower(a.armKnown[id].p)] end
    local x, pick = rng() * total, pool[#pool]
    for _, id in ipairs(pool) do
        x = x - O[AR.ArmPower(a.armKnown[id].p)]
        if x < 0 then
            pick = id
            break
        end
    end
    local w = AR.ArmNew(a, pick)
    if not w then return nil end
    w.p = min(AR.ARMS.top, w.p + (plain(run.deep) and run.deep or 0))
    w.run = true
    run.won = (plain(run.won) and run.won or 0) + 1
    return w
end
-- Supplies to choose from: AR.RUN.picks of them, each once.
function AR.RunDraw(rng)
    local left, out = {}, {}
    for i, key in ipairs(AR.SUPPLIES) do left[i] = key end
    for _ = 1, min(AR.RUN.picks, #left) do out[#out + 1] = table.remove(left, min(#left, floor(rng() * #left) + 1)) end
    return out
end
-- One of the supplies offered, taken (`cards`: the party's). Returns it.
function AR.RunTake(a, key, cards)
    local run = AR.OnRun(a)
    if not run or type(run.pick) ~= "table" or not AR.SUPPLY[key] then return nil end
    local offered = false
    for _, k in ipairs(run.pick) do
        if k == key then offered = true end
    end
    if not offered then return nil end
    if key == "bandage" then
        local worst, least
        for _, card in ipairs(cards or {}) do
            local share = plain(run.hp[card.u]) and run.hp[card.u] or 1
            if not least or share < least then worst, least = card, share end
        end
        if worst then run.hp[worst.u] = least <= 0 and AR.RUN.up or nil end
    elseif key == "salve" then
        for _, card in ipairs(cards or {}) do
            local share = run.hp[card.u]
            if plain(share) and share > 0 then
                share = share + AR.RUN.mend
                run.hp[card.u] = share < 1 and share or nil
            end
        end
    else
        run.boon[key] = (plain(run.boon[key]) and run.boon[key] or 0) + 1
    end
    run.pick = nil
    return key
end
-- The mission over: "home" keeps what was won, anything else loses it (a
-- weapon a card took off for one of them is in the inventory, untouched).
-- Returns how many weapons that was.
function AR.RunEnd(a, how)
    local run = AR.OnRun(a)
    if not run then return nil end
    local n = 0
    for i = #a.arms, 1, -1 do
        local w = a.arms[i]
        if type(w) == "table" and w.run then
            n = n + 1
            if how == "home" then w.run = nil else table.remove(a.arms, i) end
        end
    end
    for _, card in ipairs(a.deck) do
        if type(card.arm) == "table" and card.arm.run then
            n = n + 1
            if how == "home" then card.arm.run = nil else card.arm = nil end
        end
    end
    -- (and the lucky finds its bosses paid)
    if how == "home" and plain(run.luck) and run.luck > 0 then a.luck = (plain(a.luck) and a.luck or 0) + run.luck end
    -- (and their relics; the first is carried at once)
    if how == "home" and AR.RELICS and type(run.relics) == "table" then
        if type(a.relics) ~= "table" then a.relics = {} end
        for _, k in ipairs(AR.RELIC_ORDER) do
            if run.relics[k] then
                a.relics[k] = true
                if AR.RelicWorn(a) == nil then a.relic = k end
            end
        end
    end
    a.run = nil
    if type(a.meet) == "table" and a.meet.run then a.meet = nil end
    return n
end
-- On to the next zone, from a boss beaten.
function AR.RunOn(a)
    local run = AR.OnRun(a)
    if not run or not run.gate or not AR.ROAD[run.zi + 1] then return nil end
    run.zi, run.step, run.deep, run.gate = run.zi + 1, 1, (plain(run.deep) and run.deep or 0) + 1, nil
    AR.RunToll(a)
    return run
end
-- A mission's fight worked out (`party`: its fighters, `result`: AR.Battle's).
-- Returns what to tell: { boss, zone, arm = a weapon won, over = "lost" or
-- "home", n = weapons lost or brought home }.
function AR.RunAfter(a, cards, party, result, rng)
    local run, meet = AR.OnRun(a), type(a) == "table" and a.meet or nil
    if not run or type(meet) ~= "table" or not meet.run or type(result) ~= "table" then return nil end
    local told = { boss = meet.lone and true or nil, zone = meet.z }
    for i, card in ipairs(cards) do
        local f, h = party[i], type(result.hp) == "table" and result.hp[i] or nil
        if f and plain(h) and f.hp > 0 then run.hp[card.u] = max(0, min(1, h / f.hp)) end
    end
    local z = AR.ROAD[run.zi]
    -- (fought once, it is known from now on: AR.SCOUT)
    if AR.SCOUT and z then
        if type(a.roadSeen) ~= "table" then a.roadSeen = {} end
        if meet.lone then
            a.roadSeen[z.boss[1]] = true
        else
            for _, n in ipairs(type(meet.ids) == "table" and meet.ids or {}) do
                if z.foes[n] then a.roadSeen[z.foes[n][1]] = true end
            end
        end
    end
    if not result.won then
        if AR.RUN.again and result.out == "time" then
            run.again = { run = true, z = meet.z, zi = meet.zi, ids = meet.ids, lv = meet.lv, lone = meet.lone }
            told.again = true
            return told
        end
        told.over, told.n = "lost", AR.RunEnd(a, "lost")
        return told
    end
    if meet.lone then
        if type(a.roadWon) ~= "table" then a.roadWon = {} end
        a.roadWon[z.zone] = (plain(a.roadWon[z.zone]) and a.roadWon[z.zone] or 0) + 1
        told.arm = AR.RunArm(a, rng, true)
        -- (and the boss's relic, the first time: AR.RELICS)
        local rk = AR.RelicOf(run.zi)
        if rk and not AR.RelicHas(a, rk) and not (type(run.relics) == "table" and run.relics[rk]) then
            if type(run.relics) ~= "table" then run.relics = {} end
            run.relics[rk] = true
            told.relic = rk
        end
        if plain(AR.RUN.luck) and AR.RUN.luck > 0 then
            told.luck = AR.RUN.luck * ((plain(run.deep) and run.deep or 0) + 1)
            run.luck = (plain(run.luck) and run.luck or 0) + told.luck
        end
        -- (those who fell stand up)
        for u, share in pairs(run.hp) do
            if plain(share) and share <= 0 then run.hp[u] = AR.RUN.up end
        end
        if AR.ROAD[run.zi + 1] then
            run.gate = true
        else
            told.home = plain(run.luck) and run.luck or 0
            told.relics = AR.RelicNames(run)
            told.over, told.n = "home", AR.RunEnd(a, "home")
        end
    else
        run.step = (plain(run.step) and run.step or 1) + 1
        told.arm = AR.RunArm(a, rng)
        run.pick = AR.RunDraw(rng)
    end
    return told
end

-- THE MISSION ON THE TABLE. It is chosen in the zone's menu ("Mission:
-- Elwynn Forest", above the zones of free play); the main button then
-- sets out and turns up each fight in turn. A box asks after each fight
-- won which supply to take, and after a boss whether to go home or press
-- on; "Give up", in Flee's place, ends it (a second click).
function AR.RunLine(a)
    local run = AR.OnRun(a)
    local z = AR.ROAD[(run and run.zi) or (type(a) == "table" and a.mission) or 0]
    if not z then return "" end
    if not run then return z.zone .. "  ·  " .. (#z.lv + 1) .. " fights  ·  " .. z.boss[1] end
    local n = plain(run.won) and run.won or 0
    return z.zone .. "  ·  " .. (run.step > #z.lv and z.boss[1] or (run.step .. " of " .. (#z.lv + 1)))
        .. (n > 0 and ("  ·  " .. n .. (n == 1 and " weapon won" or " weapons won")) or "")
end
function AR:Mission(i)
    local a = AR.Bank()
    if not a or S.state ~= "ready" or AR.Locked(a) or (i ~= nil and not AR.RoadOpen(a, i)) then
        AR.Sound("no")
        return false
    end
    a.mission = i
    S.setArmed = nil
    self:Refresh()
    AR.Sound("boss")
    return true
end
-- The zone's menu: a mission, or a zone of free play.
function AR:LandPick(key)
    -- (a heading of the menu is not a choice)
    if type(key) == "string" and key:sub(1, 1) == "#" then return end
    local i = type(key) == "string" and tonumber(key:match("^run:(%d+)$")) or nil
    if i then return self:Mission(i) end
    local a = AR.Bank()
    if a and a.mission ~= nil and not AR.Locked(a) then
        a.mission = nil
        if S.land and S.land.name == key then
            self:Refresh()
            AR.Sound("boss")
            return
        end
    end
    return self:Land(key)
end
-- The main button with a mission chosen: it sets out, and turns up who is
-- met next.
function AR:RunGo()
    local a = AR.Bank()
    if not a or S.state ~= "ready" or type(a.meet) == "table" then return false end
    local run = AR.OnRun(a)
    -- (far over the party: the first click only warns, AR.RunUnder)
    if not run and not S.setArmed and AR.RunUnder(a, S.party) then
        S.setArmed = true
        self:Refresh()
        AR.Sound("no")
        return false
    end
    S.setArmed = nil
    if not run then run = AR.RunStart(a, a.mission) end
    if not run or run.gate or run.pick then
        AR.Sound("no")
        return false
    end
    local meet = AR.RunMeet(a, AR.Rng(AR.Seed()))
    if not meet or not AR.RunFoe(a, meet) then
        AR.Sound("no")
        return false
    end
    a.meet = meet
    self:Refresh()
    AR.Sound("boss")
    return true
end
-- The box's pill `n`: a supply, or home (1) or on (2).
function AR:RunPick(n)
    local a = AR.Bank()
    local run = a and AR.OnRun(a) or nil
    if not run or S.state ~= "ready" then return end
    if run.gate then
        if n == 1 then
            local luck = plain(run.luck) and run.luck or 0
            local relics = AR.RelicNames(run)
            local kept = AR.RunEnd(a, "home") or 0
            self:Refresh()
            AR.Sound("great")
            win.line:SetText((kept > 0 and (kept .. (kept == 1 and " weapon" or " weapons") .. " brought home.") or "Home.")
                .. (luck > 0 and (" " .. luck .. (luck == 1 and " lucky find." or " lucky finds.")) or "") .. relics)
        elseif n == 2 and AR.RunOn(a) then
            self:Refresh()
            AR.Sound("boss")
        end
        return
    end
    local key = type(run.pick) == "table" and run.pick[n] or nil
    if key and AR.RunTake(a, key, S.cards) then
        self:Refresh()
        AR.Sound("mend")
    else
        AR.Sound("no")
    end
end
function AR.RunQuitArm(on)
    S.quitArmed = on and true or nil
    local b = win and win.quit
    if not b then return end
    b.primary = on and true or nil
    b:SetLabel(on and "Click again" or "Give up")
    b:Repaint()
end
function AR:RunQuit()
    local a = AR.Bank()
    if not a or not AR.OnRun(a) or S.state ~= "ready" then
        AR.Sound("no")
        return
    end
    if not S.quitArmed then
        AR.RunQuitArm(true)
        AR.Sound("pick")
        return
    end
    AR.RunQuitArm(nil)
    local lost = AR.RunEnd(a, "quit") or 0
    self:Refresh()
    AR.Sound("loss")
    win.line:SetText(lost > 0 and ("Given up. " .. lost .. (lost == 1 and " weapon" or " weapons") .. " left behind.") or "Given up.")
end
-- What the mission made of a fight, said as the fight ends on the table.
function AR.RunTell(told)
    if type(told) ~= "table" or not win then return end
    for i, f in ipairs(S.party or {}) do
        if f.hpNow == 0 and cards[i] then cards[i].under:SetText("Down") end
    end
    if told.arm then pcall(AR.TellArm, told.arm) end
    local n = plain(told.n) and told.n or 0
    if told.over == "lost" then
        win.line:SetText("The mission is lost." .. (n > 0 and (" " .. n .. (n == 1 and " weapon" or " weapons") .. " lost with it.") or ""))
        win.line:SetTextColor(RED[1], RED[2], RED[3])
    elseif told.over == "home" then
        local luck = plain(told.home) and told.home or 0
        win.line:SetText("The road ends here." .. (n > 0 and (" " .. n .. (n == 1 and " weapon" or " weapons") .. " brought home.") or "")
            .. (luck > 0 and (" " .. luck .. (luck == 1 and " lucky find." or " lucky finds.")) or "") .. (str(told.relics) and told.relics or ""))
        win.line:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    elseif told.relic and AR.RELICS and AR.RELICS[told.relic] then
        -- (a boss's relic, won and at stake until home)
        win.line:SetText(AR.RELICS[told.relic].name .. ".")
        win.line:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    elseif told.again then
        win.line:SetText("Nobody won. The same enemy waits.")
        win.line:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
    end
end
-- The box: `want` "pick" (the supplies offered), "gate" (home or on), or
-- nothing (put away).
function AR.RunBox(want)
    local b = win and win.runBox
    if not b then return end
    local a = AR.Bank()
    local run = a and AR.OnRun(a) or nil
    if not want or not run then
        b:Hide()
        return
    end
    local function set(n, label, tip, primary, icon)
        local p = b.opt[n]
        p:SetShown(label ~= nil)
        p.pic:SetShown(label ~= nil and str(icon) and true or false)
        if not label then return end
        if str(icon) then p.pic:SetTexture("Interface\\Icons\\" .. icon) end
        p.tip, p.primary = tip, primary and true or nil
        p:SetLabel(label)
        p:Repaint()
    end
    if want == "gate" then
        local on = AR.ROAD[run.zi + 1]
        local n = plain(run.won) and run.won or 0
        b.title:SetText(on and on.zone or "")
        local luck = plain(run.luck) and run.luck or 0
        b.note:SetText(n .. (n == 1 and " weapon won" or " weapons won") .. (luck > 0 and ("  ·  " .. luck .. (luck == 1 and " lucky find" or " lucky finds")) or ""))
        set(1, "Go home", "What you won is yours.")
        set(2, "Press on", "What you won stays at stake.", true)
        set(3, nil)
    else
        b.title:SetText("Supplies")
        b.note:SetText("")
        for n = 1, 3 do
            local d = type(run.pick) == "table" and AR.SUPPLY[run.pick[n] or ""] or nil
            set(n, d and d.word or nil, d and d.tip or nil, nil, d and d.icon or nil)
        end
    end
    b:Show()
end
function AR.RunMake()
    local b = CreateFrame("Button", nil, win)
    b:SetAllPoints(win)
    b:SetFrameStrata("DIALOG")
    b:SetFrameLevel(win:GetFrameLevel() + 55)
    b.veil = ns.RoundedRect(b, 0, 1, 11, 0, 0, 0, AR.DISCARD.veil)
    local box = CreateFrame("Frame", nil, b)
    box:SetSize(250, 150)
    box:SetPoint("CENTER", b, "CENTER", 0, 0)
    box:SetFrameLevel(b:GetFrameLevel() + 2)
    if box.EnableMouse then box:EnableMouse(true) end
    AR.PanelSkin(box)
    b.box = box
    b.title = text(box, 12, true)
    b.title:SetPoint("TOP", box, "TOP", 0, -12)
    b.note = text(box, 10, false, T.textDim)
    b.note:SetPoint("TOP", b.title, "BOTTOM", 0, -4)
    b.opt = {}
    for n = 1, 3 do
        local p = ns.Pill(box, "Supply", function() AR:RunPick(n) end, { h = 24, pad = 14, font = 10, minW = 150 })
        p:SetPoint("TOP", box, "TOP", 0, -(48 + (n - 1) * 30))
        -- (its picture, left of it)
        p.pic = box:CreateTexture(nil, "ARTWORK")
        p.pic:SetSize(22, 22)
        p.pic:SetPoint("RIGHT", p, "LEFT", -6, 0)
        p.pic:SetTexCoord(0.08, 0.92, 0.08, 0.92)
        p.pic:Hide()
        local enter, leave = p:GetScript("OnEnter"), p:GetScript("OnLeave")
        p:SetScript("OnEnter", function(self)
            if enter then enter(self) end
            if self.tip then AR.ShowTip(self, { { self.tip, 1, 1, 1 } }) end
        end)
        p:SetScript("OnLeave", function(self)
            if leave then leave(self) end
            GameTooltip:Hide()
        end)
        b.opt[n] = p
    end
    b:Hide()
    win.runBox = b
    win.quit = ns.Pill(win, "Give up", function() AR:RunQuit() end, { h = 24, pad = 14 })
    win.quit:SetPoint("RIGHT", win.go, "LEFT", -10, 0)
    win.quit:SetFrameLevel(win.go:GetFrameLevel())
    do
        local leave = win.quit:GetScript("OnLeave")
        win.quit:SetScript("OnLeave", function(self)
            if leave then leave(self) end
            if S.quitArmed then AR.RunQuitArm(nil) end
        end)
    end
    win.quit:Hide()
    return b
end
-- Everything of the mission that follows the state: at the end of every
-- redraw (AR:Refresh).
function AR.RunSync()
    local a = AR.Bank()
    if not a or not win or not win.runBox then return end
    local run, ready, met = AR.OnRun(a), S.state == "ready", type(a.meet) == "table"
    local chosen = run ~= nil or (plain(a.mission) and AR.ROAD[a.mission] ~= nil)
    if ready and chosen then
        -- (a mission far over the party: AR.RunUnder)
        local lv = AR.RunUnder(a, S.party)
        if not lv then S.setArmed = nil end
        if not met then
            win.go:SetLabel(S.setArmed and "Set out anyway" or "Set out")
            win.go:Repaint()
        end
        if lv then
            local z = AR.ROAD[a.mission]
            win.line:SetText(z.zone .. "  ·  levels " .. AR.RoadSpan(z) .. "  ·  your party " .. lv)
            win.line:SetTextColor(RED[1], RED[2], RED[3])
        else
            win.line:SetText(AR.RunLine(a))
            win.line:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
        end
        if win.level then win.level:Hide() end
    else
        S.setArmed = nil
    end
    if run then win.flee:Hide() end
    win.quit:SetShown(ready and run ~= nil)
    if S.quitArmed and not (ready and run) then AR.RunQuitArm(nil) end
    AR.RunBox(ready and run and ((run.gate and "gate") or (run.pick and "pick")) or nil)
    -- (the wounds, on the cards)
    if ready and run then
        for i, f in ipairs(S.party or {}) do
            local c = cards[i]
            if c and plain(f.hpNow) then
                setHealth(c, f.hpNow)
                if f.hpNow <= 0 then c:SetAlpha(0.4) end
            end
        end
    end
end

-- The page's slot for a weapon: a small card among its abilities', made
-- with the page; shown for a card that holds one (AR.ArmSlotFill).
function AR.ArmSlotMake(p, parent)
    local b = makeAbilCard(parent)
    if b.RegisterForClicks then pcall(b.RegisterForClicks, b, "LeftButtonUp", "RightButtonUp") end
    if b.RegisterForDrag then pcall(b.RegisterForDrag, b, "LeftButton") end
    b:SetScript("OnClick", function(self, button)
        if button == "RightButton" then
            if self.arm and p.card then AR:ArmDrop(self.arm, p.card, "tray") end
        else
            -- (a click: the tray shows the weapons, to pick one from)
            AR:InvTab("arms")
        end
    end)
    b:SetScript("OnDragStart", function(self) if self.arm and p.card then AR:ArmDragStart(self.arm, p.card) end end)
    b:SetScript("OnDragStop", function() AR:AbilDragEnd() end)
    b:SetScript("OnEnter", function(self) AR.ArmTip(self) end)
    b:SetScript("OnLeave", function() GameTooltip:Hide() end)
    b:Hide()
    p.wslot = b
    return b
end
-- Returns true where the card has a slot (it was placed by `place`).
function AR.ArmSlotFill(p, card, f, place)
    local b = p and p.wslot
    if not b then return false end
    local fits = AR.ArmFits(f)
    b:SetShown(fits)
    if not fits then
        b.arm, b.armSlot = nil, nil
        return false
    end
    fillAbilCard(b, nil)
    if not AR.ArmFill(b, card.arm, true) then
        -- (empty: a sword alone, dim. Until 0.1.1044 the plus of an empty
        -- place stood over it, the sword faint behind; the player: "an
        -- empty weapons slot has a tiny sword icon behind the plus sign,
        -- making it difficult to distinguish what it is". No plus: that
        -- is an empty place for an ability. Claude's.)
        b.arm, b.armSlot = nil, true
        b.plus:Hide()
        b.icon:SetTexture(MEDIA .. "micro_wpn_sword.tga")
        b.icon:SetVertexColor(T.textDim[1], T.textDim[2], T.textDim[3], AR.POINT.empty)
        b.icon:Show()
    end
    place(b)
    return true
end
-- THE PICTURE OF A CARD THAT HOLDS A WEAPON. Seen in game 2026-12-16: a
-- PlayerModel has no call for an item; a DressUpModel shown a card's
-- creature takes `TryOn(item, hand)` and holds it. So such a card gets a
-- second frame of that kind, made at its first weapon, and `c.model` is
-- whichever of the two shows; a card with no weapon keeps its first frame
-- untouched. Returns true when the frame shown changed. Where the second
-- can't be made the first stays, and the weapon is on the card as its mark
-- alone (`c.armModel = false`).
function AR.ArmPicture(c, want)
    local first = c.plainModel or c.model
    if not first then return false end
    c.plainModel = first
    local m = first
    if want then
        if c.armModel == nil then
            c.armModel = false
            local parent = first.home
            local ok, d = pcall(CreateFrame, "DressUpModel", nil, parent)
            if ok and d and type(d.TryOn) == "function" then
                if parent then d:SetAllPoints(parent) end
                d:SetScript("OnAnimFinished", function(self) AR.AnimEnded(self) end)
                d.where = first.where
                AR.Framing(d)
                pcall(d.SetScript, d, "OnModelLoaded", AR.Arrived)
                d:Hide()
                c.armModel = d
            elseif MinimalUIDB then
                MinimalUIDB.arenaarmfail = "no picture that holds a weapon: " .. tostring(d)
            end
        end
        if c.armModel then m = c.armModel end
    end
    if c.model == m then return false end
    local old = c.model
    old.wants, old.arm = nil, nil
    pcall(old.ClearModel, old)
    old:Hide()
    m.wants, m.down = nil, false
    c.model = m
    return true
end
-- The weapon put in the hand of what a picture shows (`m.arm`: its
-- number): now, and again a moment later and when the creature arrives,
-- which may be after the asking.
function AR.ArmHold(m, id)
    if type(m) ~= "table" then return false end
    if id ~= nil then m.arm = id or nil end
    if not m.arm or type(m.TryOn) ~= "function" then return false end
    m.holds = (m.holds or 0) + 1
    pcall(AR.AnimCount, m, "held")
    local ok = pcall(m.TryOn, m, "item:" .. m.arm, "MAINHANDSLOT")
    if type(m.SetSheathed) == "function" then pcall(m.SetSheathed, m, false) end
    -- (whether being handed a weapon sets a picture standing is not known:
    -- its ready stance is asked again)
    if m.rest and not m.down and not m.acting then pcall(m.SetAnimation, m, m.rest) end
    return ok
end
function AR.ArmHoldSoon(m, id)
    if type(m) == "table" then m.holds = 0 end
    AR.ArmHold(m, id)
    if id and C_Timer and C_Timer.After then
        C_Timer.After(AR.ARMS.after, function() AR.ArmHold(m) end)
    end
end
-- WEAPONS IN HAND: A TRIAL (0.1.1019). The player: "are we able to have
-- paperdolls hold weapons, swapping them out, holding specific weapons,
-- etc?", and when told what the source says and what it cannot: "let's try
-- it, it'll open up some more depth if we can support weapon cards too". A
-- card's picture is a PlayerModel, which has no call for an item; a
-- DressUpModel has TryOn and a CinematicModel EquipItem, and whether either
-- arms a CREATURE on this game the source cannot say. So `/men arena weapon`
-- (with an item's link or number; without, what you hold in your main hand;
-- `off` takes it away again) shows a sheet: a row for a card of your party
-- (a humanoid, where there is one), a row for your target and a row for
-- yourself, each in the three kinds of frame, and under each what the game
-- answered. The same is kept in `MinimalUIDB.arenaweapon` (frame kinds,
-- calls and answers; no name). Nothing in the Arena uses any of it yet.
AR.WPN = { w = 150, h = 190, gap = 8, foot = 30, after = 0.6, kinds = { "PlayerModel", "DressUpModel", "CinematicModel" } }
-- The item meant: its number and what to hand a frame for it.
function AR.WeaponItem(arg)
    local id = str(arg) and tonumber(arg:match("item:(%d+)") or arg:match("^%s*(%d+)%s*$")) or nil
    local link = (id and str(arg) and arg:match("|H(item:[^|]+)|h")) or nil
    if not id and type(GetInventoryItemLink) == "function" then
        local ok, l = pcall(GetInventoryItemLink, "player", 16)
        if ok and str(l) then id, link = tonumber(l:match("item:(%d+)")), l:match("|H(item:[^|]+)|h") end
    end
    if not id then return nil end
    return id, link or ("item:" .. id)
end
-- Who is shown: { word, key, id, look } for a card of the party (a humanoid
-- before any other), { word, key, unit } for your target and for you.
function AR.WeaponSubjects()
    local out, pick = {}, nil
    local B = ns.Bestiary
    local function try(id)
        local r = plain(id) and B and B.view and B.view(id)
        if type(r) == "table" and (not pick or (r.t == "Humanoid" and not pick.human)) then
            local look
            for d in pairs(type(r.dsp) == "table" and r.dsp or {}) do
                if plain(d) and (not look or d < look) then look = d end
            end
            pick = { word = str(r.n) and r.n or "A card", key = "card " .. id, id = id, look = look, human = r.t == "Humanoid" }
        end
    end
    for _, f in ipairs(S.party or {}) do try(f.id) end
    -- (0.1.1023: the deck is looked through as well, for a humanoid the
    -- party has not, or for any card where it has none, so the sheet needs
    -- no party)
    local okA, a = pcall(AR.Bank)
    for _, card in ipairs((okA and type(a) == "table" and type(a.deck) == "table") and a.deck or {}) do
        if type(card) == "table" then try(card.id) end
    end
    if pick then out[#out + 1] = pick end
    local okT, has = pcall(UnitExists or function() return false end, "target")
    if okT and has then out[#out + 1] = { word = "Your target", key = "target", unit = "target" } end
    out[#out + 1] = { word = "You", key = "you", unit = "player" }
    return out
end
-- One picture of the sheet armed (or disarmed): what was called and what
-- the game answered, as words.
function AR.WeaponHold(m, id, link, off)
    local said = {}
    local function call(name, ...)
        if type(m[name]) ~= "function" then return false end
        local ok, res = pcall(m[name], m, ...)
        said[#said + 1] = name .. (ok and (res ~= nil and (" = " .. tostring(res)) or " ok") or " FAULT")
        return true
    end
    if off then
        call("UnequipItems")
        call("UndressSlot", 16)
    else
        call("TryOn", link, "MAINHANDSLOT")
        call("EquipItem", id)
        if #said > 0 then call("SetSheathed", false) end
    end
    if #said == 0 then said[1] = "no call for an item" end
    local okF, file = pcall(m.GetModelFileID or function() return nil end, m)
    said[#said + 1] = "model " .. ((okF and plain(file) and file > 0) and "there" or "not there")
    return table.concat(said, ", ")
end
function AR.WeaponTrial(arg)
    local off = arg == "off"
    local id, link = AR.WeaponItem(arg)
    if not id and not off then return false end
    local W, P = AR.WPN, AR.wpn
    if not P then
        P = CreateFrame("Button", "MeniscusArenaWeapons", UIParent)
        P:SetFrameStrata("DIALOG")
        P:SetPoint("CENTER", UIParent, "CENTER", 0, 0)
        P.bg = P:CreateTexture(nil, "BACKGROUND")
        P.bg:SetAllPoints()
        P.bg:SetColorTexture(0.04, 0.04, 0.05, 0.97)
        P.head = text(P, 11, true)
        P.head:SetPoint("TOP", P, "TOP", 0, -8)
        P:SetScript("OnClick", function(self) self:Hide() end)
        P.cells = {}
        AR.wpn = P
    end
    local subs = AR.WeaponSubjects()
    P:SetSize(3 * W.w + 4 * W.gap, 28 + #subs * (W.h + W.foot + W.gap))
    P.head:SetText(off and "Nothing in hand" or ("In hand: item " .. id))
    for _, c in pairs(P.cells) do c.host:Hide() end
    local rec = { item = id, off = off or nil, cells = {} }
    if MinimalUIDB then MinimalUIDB.arenaweapon = rec end
    P.run = (P.run or 0) + 1
    local run = P.run
    for r, sub in ipairs(subs) do
        for k, kind in ipairs(W.kinds) do
            local key = r * 10 + k
            local c = P.cells[key]
            if not c then
                c = { kind = kind }
                c.host = CreateFrame("Frame", nil, P)
                c.host:SetSize(W.w, W.h + W.foot)
                c.host:SetPoint("TOPLEFT", P, "TOPLEFT", W.gap + (k - 1) * (W.w + W.gap), -(28 + (r - 1) * (W.h + W.foot + W.gap)))
                c.say = text(c.host, 8, false)
                c.say:SetPoint("TOPLEFT", c.host, "TOPLEFT", 0, -W.h)
                c.say:SetWidth(W.w)
                c.say:SetJustifyH("LEFT")
                local ok, m = pcall(CreateFrame, kind, nil, c.host)
                if ok and m then
                    m:SetSize(W.w, W.h - 2)
                    m:SetPoint("TOP", c.host, "TOP", 0, 0)
                    if m.EnableMouse then m:EnableMouse(false) end
                    c.model = m
                end
                P.cells[key] = c
            end
            c.host:Show()
            local line = { cell = key, kind = kind, who = sub.key }
            rec.cells[#rec.cells + 1] = line
            local m = c.model
            if not m then
                line.said = "no such frame"
                c.say:SetText(kind .. "\n" .. line.said)
            else
                -- (who it shows; the item a moment later, the creature having to arrive first)
                local shown = false
                if sub.unit then shown = type(m.SetUnit) == "function" and pcall(m.SetUnit, m, sub.unit)
                elseif sub.look and type(m.SetDisplayInfo) == "function" then shown = pcall(m.SetDisplayInfo, m, sub.look)
                elseif type(m.SetCreature) == "function" then shown = pcall(m.SetCreature, m, sub.id) end
                line.shown = shown and true or false
                c.say:SetText(kind .. "\n" .. sub.word)
                local function hold()
                    if P.run ~= run then return end
                    line.said = AR.WeaponHold(m, id, link, off)
                    c.say:SetText(kind .. ": " .. sub.word .. "\n" .. line.said)
                end
                if C_Timer and C_Timer.After then C_Timer.After(W.after, hold) else hold() end
            end
        end
    end
    P:Show()
    return true, #rec.cells
end
local function command(rest)
    -- (unlisted, while weapon cards are tried out: one at once, as a kill
    -- gives one)
    if rest == "weapon card" then
        local a = AR.Bank()
        if not a then return ns:Print("Curios is switched off.") end
        pcall(AR.ArmsScan)
        local w = AR.ArmRoll(a, { rank = "worldboss" }, function() return math.random() * 0.49 end)
        if not w then return ns:Print("No weapon is known yet: one has to have been in your bags or hands.") end
        if win and win:IsShown() then AR:Refresh() end
        return
    end
    -- (weapons in hand, a trial: `weapon`, `weapon <item>`, `weapon off`)
    local wpn = type(rest) == "string" and rest:match("^weapon%s*(.-)%s*$")
    if wpn then
        if not AR.db then return ns:Print("Curios is switched off.") end
        local ok, did = pcall(AR.WeaponTrial, wpn)
        if not ok then
            if MinimalUIDB then MinimalUIDB.arenaweaponfail = tostring(did) end
            return ns:Print("The trial could not be shown.")
        end
        if not did then return ns:Print("Hold a weapon in your main hand, or name one: /men curios weapon <item link or number>.") end
        return
    end
    -- (a movement tried on the table's pictures: `anim <number>`)
    local animKind, animN = (type(rest) == "string" and rest or ""):match("^anim%s+(%a+)%s+(%d+)$")
    if animKind then return ns:Print(AR.AnimKeep(animKind, tonumber(animN))) end
    local an = type(rest) == "string" and rest:match("^anim%s+(%d+)$")
    if an then
        local ok, n = pcall(AR.AnimTry, tonumber(an))
        return ns:Print((ok and n > 0) and ("Movement " .. an .. " asked of " .. n .. (n == 1 and " picture." or " pictures.")) or "No card at the table to try it on.")
    end
    if rest == "sounds" then
        if not AR.db then return ns:Print("Curios is switched off.") end
        AR.db.sounds = AR.db.sounds == false
        ns:Print("Curios sounds: " .. (AR.db.sounds and "on." or "off."))
        if AR.db.sounds then AR.Sound("start") end
        return
    end
    -- (sounds by ear: `sound`, `sound <n>`, `sound <moment> [n]`)
    local sw = type(rest) == "string" and (rest == "sound" and "" or rest:match("^sound%s+(.-)%s*$")) or nil
    if sw then return ns:Print(AR.SoundTry(sw)) end
    -- (a card's picture as head and shoulders or as the whole figure: for
    -- a look at both; a page's picture is always the whole figure)
    local way = type(rest) == "string" and rest:match("^portrait%s*(.-)%s*$")
    if way then
        if not AR.db then return ns:Print("Curios is switched off.") end
        if way == "" then way = AR.LookOf("card") == "bust" and "whole" or "bust" end
        if not AR.LOOKS[way] then return ns:Print("A card's picture can be: bust (head and shoulders) or whole (the whole figure).") end
        AR.db.portrait = way
        pcall(AR.Reframe)
        return ns:Print("A card's picture: " .. (way == "bust" and "head and shoulders." or "the whole figure."))
    end
    if rest == "fanfare" then
        if not AR.db then return ns:Print("Curios is switched off.") end
        AR.db.fanfare = AR.db.fanfare == false
        return ns:Print("A card or an ability found is shown on the screen: " .. (AR.db.fanfare and "on." or "off."))
    end
    -- (a look at the show for a tier, with a card of yours: nothing is found)
    local tierWord = type(rest) == "string" and rest:match("^find%s*(.-)%s*$")
    if tierWord then
        -- ("find ability", "find ability 3": the show for an ability, at a
        -- level; nothing is found)
        local lvWord = tierWord:lower():match("^ability%s*(%d*)$")
        if lvWord then
            if not AR.AbilFanfare({ d = AR.ABILS[math.random(#AR.ABILS)], lv = tonumber(lvWord) or 1 }, true) then ns:Print("The show could not be made.") end
            return
        end
        local a = AR.Bank()
        if not a or #a.deck == 0 then return ns:Print("There is no card in your deck to show yet.") end
        local q = tonumber(tierWord)
        for i, tr in ipairs(AR.TIERS) do
            if tr.word:lower() == tierWord:lower() then q = i end
        end
        local sample = {}
        for k, v in pairs(a.deck[#a.deck]) do sample[k] = v end
        sample.q = max(1, min(#AR.TIERS, plain(q) and floor(q) or AR.TierOf(sample)))
        if not AR.Fanfare(sample, false, true) then ns:Print("The show could not be made.") end
        return
    end
    -- (unlisted, while ability slots are tried out: an ability at once, as
    -- a kill gives one)
    -- (and a named one, to try it: "/men arena ability packbond")
    if type(rest) == "string" and rest:match("^ability%s+%S+$") then
        local a = AR.Bank()
        if not a then return ns:Print("Curios is switched off.") end
        local d = rest:match("^ability%s+(%S+)$"):lower()
        if not AR.Slottable(d) then return ns:Print("No such ability.") end
        AR.TellAbil(AR.AbilNew(a, d))
        if win and win:IsShown() then AR:Refresh() end
        return
    end
    if rest == "ability" then
        local a = AR.Bank()
        if not a then return ns:Print("Curios is switched off.") end
        AR.TellAbil(AR.AbilNew(a, AR.ABILS[math.random(#AR.ABILS)]))
        if win and win:IsShown() then AR:Refresh() end
        return
    end
    -- (unlisted: what the game's own achievements say, for the cards to be
    -- earned; see AR.LegacyLook)
    -- (unlisted: how you stand with each faction that has heroes, and who
    -- its heroes are; see AR.HEROES)
    if rest == "heroes" then
        pcall(AR.HeroLook, "asked")
        local a = AR.Bank()
        local ok, lines = pcall(AR.HeroReport, a)
        if not (a and ok) then return ns:Print("The heroes could not be read.") end
        for _, l in ipairs(lines) do ns:Print(l) end
        return
    end
    if rest == "levelup" then
        AR:Open()
        local ok, n = pcall(AR.LvShow, true)
        if not ok or n == 0 then ns:Print("No card at the table to show it on.") end
        return
    end
    if rest == "legacy" then
        local ok, line = pcall(AR.LegacyLook)
        return ns:Print(ok and line or ("The game's achievements could not be read: " .. tostring(line)))
    end
    AR:Open()
end

-- THE PIP ON THE MAP (0.1.956). The player: "let's add a minimap pip for
-- now so i can get into this easier please, again, gated to only my
-- machine". A small disc that opens and closes the window. GATED the way
-- everything here is: only AR:OnInit's ear makes it, and a machine without
-- the switch never has that ear. WHERE (READ in Minimap.lua and Extras.lua,
-- the other thread's, neither touched): the rim's two lowest places are
-- taken on both sides (left food and flask, right hearthstone and
-- professions), a third place up lies under the cast bar on the dome's
-- top, and the queue's eye stands OUTSIDE the rim beside the left lowest
-- place. So this is the eye's mirror: outside the rim, beside the right
-- lowest place, a disc and the eye's gap further from the map's middle.
-- With no dome it stands low in the middle of the screen, right of where
-- the discs stand then. The sword was picked on a rendered sheet of six
-- emblems in the disc, at 15 and 17 across.
AR.PIP, AR.PIP_GAP, AR.PIP_ICON = 24, 4, 15
-- (from the rim's lowest place, as far right and up of the map's middle,
-- to the pip's)
function AR.PipSeat(rx, ry, size)
    if not (plain(rx) and plain(ry)) then return end
    local R = math.sqrt(rx * rx + ry * ry)
    if R <= 0 then return end
    local k = 1 + ((plain(size) and size or AR.PIP) + AR.PIP_GAP) / R
    return rx * k, ry * k
end
-- (put where it belongs: looked at again as the world is entered and a
-- little after, since the lowest place depends on where the console's
-- panel has come to stand)
function AR.PipPlace()
    local p = AR.pip
    if not p then return end
    local dome = _G.MinimalUI_MinimapDome
    local x, y
    if dome then
        local MMm = ns.modules and ns.modules.Minimap
        local ok, rx, ry = pcall(function() return MMm.RimOffset(AR.PIP) end)
        if not (ok and plain(rx) and plain(ry)) then
            local okW, w = pcall(dome.GetWidth, dome)
            rx = (okW and plain(w) and w > 0 and w or 130) / 2 * 0.7071
            ry = rx
        end
        x, y = AR.PipSeat(rx, ry, AR.PIP)
    end
    if p.home ~= (dome or UIParent) then
        p.home = dome or UIParent
        p:SetParent(p.home)
        p:SetFrameStrata("MEDIUM")
        p:SetFrameLevel(4)
    end
    p:ClearAllPoints()
    if x then
        p:SetPoint("CENTER", dome, "CENTER", x, y)
    else
        p:SetPoint("BOTTOM", UIParent, "BOTTOM", 180, 150)
    end
end
function AR.BuildPip()
    if AR.pip then return AR.pip end
    if not AR.db then return end -- (switched off: asked by hand, still nothing)
    local p = CreateFrame("Button", "MeniscusArenaPip", UIParent)
    p.home = UIParent
    p:SetSize(AR.PIP, AR.PIP)
    p:SetFrameStrata("MEDIUM")
    p:SetFrameLevel(4)
    p.ring = p:CreateTexture(nil, "BACKGROUND")
    p.ring:SetAllPoints()
    p.ring:SetTexture(MEDIA .. "circle.tga")
    p.fill = p:CreateTexture(nil, "BORDER")
    p.fill:SetPoint("TOPLEFT", 1.5, -1.5)
    p.fill:SetPoint("BOTTOMRIGHT", -1.5, 1.5)
    p.fill:SetTexture(MEDIA .. "circle.tga")
    p.fill:SetVertexColor(0.06, 0.06, 0.07, 1)
    p.icon = p:CreateTexture(nil, "ARTWORK")
    p.icon:SetSize(AR.PIP_ICON, AR.PIP_ICON)
    p.icon:SetPoint("CENTER")
    p.icon:SetTexture(MEDIA .. "micro_wpn_sword.tga")
    -- (the ring gold and the sword bright under the mouse)
    function p.Look(over)
        p.over = over and true or false
        local c = over and GOLD or T.border
        p.ring:SetVertexColor(c[1], c[2], c[3], 1)
        local t = over and T.text or T.textDim
        p.icon:SetVertexColor(t[1], t[2], t[3], 1)
    end
    p.Look(false)
    p:SetScript("OnEnter", function(self)
        self.Look(true)
        ns.TipAnchor(self)
        GameTooltip:SetText("Curios", 1, 1, 1)
        GameTooltip:AddLine("Click to open it, and again to close it.", 0.86, 0.89, 0.94, true)
        GameTooltip:Show()
    end)
    p:SetScript("OnLeave", function(self)
        self.Look(false)
        GameTooltip:Hide()
    end)
    p:SetScript("OnClick", function() AR:Open() end)
    AR.pip = p
    AR.PipPlace()
    return p
end

-- ON THE SHELF since 0.1.918 (Core.lua, `ns.FEATURES.arena`; since 0.1.927
-- a machine can have it on for itself: `/men feature arena on`). While it is
-- off nothing below runs: no `db` (so no pill on the bestiary, which asks
-- for it, and `AR:Open` and `AR.Sound` do nothing), no command, no ear on
-- kills and talks (so no card is ever found), no window, no pip on the
-- map. The deck in the
-- saved file is left as it is.
function AR:OnInit(db)
    if not (ns.Feature and ns.Feature("arena")) then return end
    self.db = db
    ns.commands = ns.commands or {}
    -- THE NAME IS CURIOS (0.1.1091). The player: "i've been feeling
    -- anti-"Arena" for a bit ... it's not really an arena anymore", asked
    -- which way a name should lean: "toward the collection", then of the
    -- names put to them: "i like Curios" and "yes, rename it to Curios".
    -- So everything a player reads says Curios and /men curios; one of them
    -- is still a card. /men arena goes on working, and the names in the
    -- code (this file, AR, the saved deck's key, the switch) are as they
    -- were: a deck on file is not touched.
    ns.commands.arena = command
    ns.commands.curios = command
    -- (what the picture trials and the framing sheet kept, 0.1.978 to
    -- 0.1.989: they are gone, and so is their record)
    if MinimalUIDB then MinimalUIDB.arenacam, MinimalUIDB.arenacamfail = nil, nil end
    if type(db) == "table" then db.mirror = nil end
    -- REST: this character's name in the saved file, an ear on its resting,
    -- and the rest it had while away.
    AR.me = "?"
    if ns.CharKey then
        local ok, key = pcall(ns.CharKey, ns)
        if ok and str(key) then AR.me = key end
    end
    local okE, ears = pcall(CreateFrame, "Frame")
    if okE and ears then
        AR.Ears = ears
        for _, e in ipairs({ "PLAYER_UPDATE_RESTING", "PLAYER_ENTERING_WORLD", "PLAYER_LOGOUT", "ACHIEVEMENT_EARNED", "UPDATE_FACTION", "BAG_UPDATE_DELAYED", "PLAYER_EQUIPMENT_CHANGED", "PLAYER_TARGET_CHANGED", "UPDATE_MOUSEOVER_UNIT" }) do pcall(ears.RegisterEvent, ears, e) end
        ears:SetScript("OnEvent", function(_, e, a1)
            if e == "PLAYER_LOGOUT" then
                pcall(AR.RestLeave)
                -- (a fight by hand left unfinished is finished by the rules
                -- and settled, as it was when its window closed, until
                -- 0.1.1039: it can't be walked away from for nothing. One by
                -- rules was settled when it began. Claude's.)
                pcall(AR.LiveRest)
                return
            end
            -- (weapons: what is in the bags and hands is looked at)
            if e == "BAG_UPDATE_DELAYED" or e == "PLAYER_EQUIPMENT_CHANGED" then
                pcall(AR.ArmsSoon)
                return
            end
            if e == "PLAYER_ENTERING_WORLD" then pcall(AR.ArmsSoon) end
            -- (a zone explored: the game says which achievement; and at
            -- every entering of the world what is done already is looked at)
            if e == "ACHIEVEMENT_EARNED" then
                pcall(AR.FeatLook, "an achievement earned", plain(a1) and a1 or nil)
                return
            end
            -- (a faction's heroes: a standing changed; someone targeted or
            -- pointed at may be one of them)
            if e == "UPDATE_FACTION" then
                pcall(AR.HeroSoon)
                return
            end
            if e == "PLAYER_TARGET_CHANGED" or e == "UPDATE_MOUSEOVER_UNIT" then
                pcall(AR.HeroSee, e == "PLAYER_TARGET_CHANGED" and "target" or "mouseover")
                return
            end
            if e == "PLAYER_ENTERING_WORLD" then
                pcall(AR.FeatLook, "entering the world")
                pcall(AR.HeroLook, "entering the world")
                -- (the pip on the map: made once, placed now and again when
                -- the bars have settled)
                pcall(AR.BuildPip)
                pcall(AR.PipPlace)
                if C_Timer and C_Timer.After then pcall(C_Timer.After, 2, function() pcall(AR.PipPlace) end) end
            end
            local was = AR.resting
            local ok, got = pcall(AR.RestLook)
            if win and win:IsShown() and S.state == "ready" and ((ok and got > 0) or was ~= AR.resting) then AR:Refresh() end
        end)
    end
    pcall(AR.RestLook, "login")
    local B = ns.Bestiary
    if not B then return end
    -- (something learned changes who stands where on the ladder and what a
    -- card is worth; the setup on the table is worked out anew when shown)
    if B.OnChange then pcall(B.OnChange, function() AR.ladder, AR.scale, AR.lands, AR.byId = nil, nil, nil, nil end) end
    if B.OnKill then pcall(B.OnKill, function(id)
        pcall(AR.KillRoll, id)
        pcall(AR.FeatKill)
    end) end
    if B.OnTalk then pcall(B.OnTalk, function(id) pcall(AR.TalkRoll, id) end) end
    AR.Found = function()
        if win and win:IsShown() and S.state ~= "fight" then AR:Refresh() end
    end
end
