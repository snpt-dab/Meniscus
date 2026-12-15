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
-- own rules. Up to AR.PARTY cards sit in the party, in two rows. A BOSS is any creature
-- of your bestiary made stronger (AR.BOSS); they stand in a ladder from the
-- weakest to the strongest. The fight is worked out by the rules below and
-- played back on the cards. A card that falls was gone for good until the
-- rework below: now it is spent, and rests. Nothing
-- here touches the game world. What a card can do is made up from the book:
--   level, health, attack   as before (0.1.912), times its own card level
--   Stun, Venom, Plague, Hex, Bolt, Bane   what the creature does to you
--   Mend     someone you talk to; a healing class
--   Guard    an elite or a boss; a class that carries a shield
--   Withdraw every card: leave alive, earn nothing
-- A RULE is "when <this holds>, do <that>"; a card has as many as its tier
-- gives (AR.SLOTS at most) and uses the first that fits each turn, else it
-- strikes.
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
--     card can be SPENT on another for points (AR.Pay), which takes the
--     place of folding in a duplicate. The pips a fight costs are "vigor"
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
AR.ROUNDS, AR.HITS = 30, 6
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
-- (AR.SLOTS is the most rules any card has: a card's tier says how many)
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
AR.PACK = { hp = 2.0, atk = 0.5 }
AR.PACK_MIN, AR.PACK_MAX, AR.PACK_ROW, AR.PACK_NEAR = 3, 4, 2, 3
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
    elite = { chance = 1 / 50, floor = 2 }, rare = { chance = 1 / 4, floor = 3 },
    rareelite = { chance = 1 / 4, floor = 3 }, worldboss = { chance = 1 / 6, floor = 4 },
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
    str = { word = "Strength", does = "How hard its blows land." },
    agi = { word = "Agility", does = "How early in a round it acts, and how often a blow aimed at it misses." },
    sta = { word = "Stamina", does = "Its health." },
    int = { word = "Intellect", does = "How hard its Bolt lands.", key = "sorcery", lack = "it knows no spell" },
    spi = { word = "Spirit", does = "How much its Mend heals.", key = "mend", lack = "it can't mend" },
}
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
AR.MEND_PT, AR.DODGE_PT, AR.DODGE_MIN, AR.DODGE_MAX = 0.06, 0.015, 0.02, 0.6
-- A card SPENT on another: the points it gives, by its tier (in a stat it
-- is itself ordinary or better at), and, where the two are one creature,
-- the xp it is worth beside its own, for each tier of it. No card has a
-- most it can hold (before 0.1.965: ten, a twentieth each, of attack or
-- health, and only from another of its own creature).
AR.PAY = { 1, 2, 3, 5, 8 }
-- What a card gives when it is spent: its tier's points, and the points it
-- had earned by levelling and not placed (they are not lost with it).
function AR.Worth(card) return (AR.PAY[(AR.TierOf(card))] or 1) + AR.Owed(card) end
AR.FOLD_XP = 15
AR.MEND, AR.GUARD, AR.WARY, AR.NEAR_DEATH = 0.30, 0.40, 3, 0.25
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
-- How a card of suit `mine` fares against `who` of suit `theirs`, in words;
-- nil where suits decide nothing between them.
function AR.EdgeWords(mine, theirs, who)
    local s = AR.Stands(mine, theirs)
    if s == 0 then return nil end
    local pct = floor(AR.EDGE * 100 + 0.5) .. "%"
    local m, t = AR.SUIT[mine].word, AR.SUIT[theirs].word
    if s > 0 then return m .. " beats " .. t .. ": against " .. who .. " its blows land " .. pct .. " harder, and it is hit " .. pct .. " softer." end
    return t .. " beats " .. m .. ": against " .. who .. " its blows land " .. pct .. " softer, and it is hit " .. pct .. " harder."
end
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
    if k.sorcery or k.hex or k.mend or f.mana then return "sorcery" end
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
-- One of the points a card is owed, placed on a stat: any of the five, the
-- player's pick, and for good. Returns the card and how many are left.
function AR.Place(a, u, stat)
    local card = AR.Find(a, u)
    if not card or not AR.STAT[stat or ""] or AR.Owed(card) < 1 then return nil end
    local p = AR.Points(card)
    p[stat] = p[stat] + 1
    setPoints(card, p)
    card.lp = (plain(card.lp) and card.lp > 0 and floor(card.lp) or 0) + 1
    return card, AR.Owed(card)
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
    for _, k in ipairs(AR.STATS) do s[k] = (lv and AR.Tempered(k, b[k]) or b[k]) + (pts and pts[k] or 0) end
    f.stats = s
    f.dodge = (s.agi - AR.ORDINARY) * AR.DODGE_PT
    if lv then
        local hp, atk = AR.Ordinary(lv, f.k)
        local function at(stat, ord) return max(1, floor(stat / AR.ORDINARY * ord * mul + 0.5)) end
        f.hp, f.atk, f.spell = at(s.sta, hp), at(s.str, atk), at(s.int, atk)
        f.heal = max(1, floor(s.spi * AR.MEND_PT * hp * mul + 0.5))
        return f
    end
    -- as it is in the world: the numbers it was made with (points are a
    -- card's, and a card always has a level)
    local function of(base) return max(1, floor(base * mul + 0.5)) end
    f.hp, f.atk = of(f.hp0), of(f.atk0)
    f.spell = of(b.int == b.str and f.atk0 or b.int * o.atk / AR.ORDINARY)
    f.heal = max(1, floor(b.spi * AR.MEND_PT * o.hp * mul + 0.5))
    return f
end
-- A fighter just made is given the stats it is born with. `lvl`: its level
-- in the world; `k`: the book's scale of health.
function AR.Shape(f, lvl, k)
    local ordHp, ordAtk = AR.Ordinary(lvl, k)
    f.k = k or 1
    f.ord = { hp = ordHp, atk = ordAtk }
    f.hp0, f.atk0 = f.hp, f.atk
    local strength = AR.ORDINARY * f.atk / f.ord.atk
    f.born = {
        str = strength, sta = AR.ORDINARY * f.hp / f.ord.hp,
        int = f.keys.sorcery and max(AR.ORDINARY, strength) or AR.UNSCHOOLED,
        spi = f.keys.mend and AR.ORDINARY or AR.UNSCHOOLED,
        agi = f.suit == "guile" and AR.NIMBLE or AR.ORDINARY,
    }
    return AR.Build(f, nil, 1)
end
-- A stat as it is shown: a whole number, 1 at least.
function AR.StatOf(f, k)
    local v = type(f) == "table" and type(f.stats) == "table" and f.stats[k] or nil
    return v and max(1, floor(v + 0.5)) or nil
end
-- How often a blow at `f` misses (a spell never does).
function AR.MissAt(f, hexed)
    return min(AR.DODGE_MAX, max(AR.DODGE_MIN, AR.MISS + (hexed and 0.35 or 0) + (type(f) == "table" and f.dodge or 0)))
end
-- The stats a card gives when it is spent on another: those it is ordinary
-- or better at, in the order of AR.STATS; with none, its best one.
function AR.Gives(f)
    local out, best = {}, nil
    if type(f) ~= "table" or type(f.stats) ~= "table" then return out end
    for _, k in ipairs(AR.STATS) do
        if AR.StatOf(f, k) >= AR.ORDINARY then out[#out + 1] = k end
        if not best or f.stats[k] > f.stats[best] then best = k end
    end
    if #out == 0 and best then out[1] = best end
    return out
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
    -- (for its suit: the game's own word for a creature that has mana. On
    -- file the book has three such words, WARRIOR, PALADIN and MAGE; that
    -- the middle one means "fights and has mana" is taken from the game's
    -- family, not measured here.)
    if r.mana or r.uc == "MAGE" or r.uc == "PALADIN" then f.mana = true end
    if isFolk then f.keys.mend = true end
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
    return { pack = true, key = key, name = name, list = list, suit = suit, might = hp * atk, lvl = members[1] and members[1].lvl }
end
-- The packs your book can field, from the weakest to the strongest: one
-- for every plain creature, which leads it, with others of its kind near
-- its level (weaker ones, the nearest in strength first), and more of the
-- same where there are not enough. Its size goes by its leader's number,
-- so a pack is the same pack every time.
function AR.Packs(pool)
    local groups, keys = {}, {}
    for _, f in ipairs(pool or AR.Pool()) do
        local key, word, sort, named = AR.KindOf(f)
        if key and plain(f.lvl) then
            if not groups[key] then
                groups[key] = { word = word, sort = sort, named = named, list = {} }
                keys[#keys + 1] = key
            end
            local g = groups[key]
            g.list[#g.list + 1] = f
        end
    end
    local out = {}
    for _, key in ipairs(keys) do
        local g = groups[key]
        table.sort(g.list, weakerFirst)
        -- (a word out of ONE creature's name is no kind: "Captain", "Old")
        for gi, lead in ipairs((g.named and #g.list < 2) and {} or g.list) do
            local size = AR.PACK_MIN + (plain(lead.id) and lead.id or 0) % (AR.PACK_MAX - AR.PACK_MIN + 1)
            local picked = { lead }
            for j = gi - 1, 1, -1 do
                if #picked >= size then break end
                if g.list[j].lvl >= lead.lvl - AR.PACK_NEAR then picked[#picked + 1] = g.list[j] end
            end
            local have = #picked
            for j = 1, size - have do picked[#picked + 1] = picked[(j - 1) % have + 1] end
            out[#out + 1] = AR.Pack(key .. "#" .. tostring(lead.id), g.word .. " " .. g.sort, picked)
        end
    end
    table.sort(out, function(x, y)
        if x.might ~= y.might then return x.might < y.might end
        return x.key < y.key
    end)
    for i, p in ipairs(out) do p.rung = i end
    return out
end

-- What a card can be told to do. `key` is what the fighter must have;
-- `cd` = it can be done once every so many of its turns; `when` is the
-- rule it starts out with.
AR.ABILS = { "mend", "guard", "stun", "bolt", "venom", "plague", "hex", "bane" }
AR.ABIL = {
    strike = { word = "Strike", short = "a plain blow", long = "A plain blow at the boss." },
    mend = { key = "mend", word = "Mend", cd = 3, when = "any50", short = "heals the worst off", long = "Heals whoever in the party is worst off: more, the higher this card's Spirit. Once every three turns." },
    guard = { key = "guard", word = "Guard", cd = 4, when = "ally25", short = "takes the boss's blows", long = "From the front row: the boss's next four blows must land on this card, which takes two fifths less from them. Once every four turns." },
    stun = { key = "stun", word = "Stun", cd = 4, short = "the boss loses two blows", long = "A blow that, if it lands, costs the boss its next two blows. A boss just stunned shrugs off the next ones for a while. Once every four turns." },
    bolt = { key = "sorcery", word = "Bolt", cd = 2, short = "a spell that never misses", long = "A spell that can't miss, as hard as this card's Intellect makes it. Every other turn." },
    venom = { key = "venom", word = "Venom", cd = 3, short = "poisons the boss", long = "A blow that, if it lands, poisons the boss: a quarter of this card's attack, three rounds running. Once every three turns." },
    plague = { key = "plague", word = "Plague", cd = 4, short = "the boss hits softer", long = "A blow that, if it lands, makes the boss hit a third softer for three rounds. Once every four turns." },
    hex = { key = "hex", word = "Hex", cd = 4, short = "the boss misses more", long = "A blow that, if it lands, makes the boss miss far more often for three rounds. Once every four turns." },
    bane = { key = "bane", word = "Bane", cd = 2, short = "a lingering hurt", long = "A blow that, if it lands, leaves a hurt that bites for two more rounds. Every other turn." },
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
-- The rules a card starts out with: each thing it can do, when it is of
-- use, as many as it has slots (`n`; the most where none is said).
function AR.DefaultRules(f, n)
    local out = {}
    for _, d in ipairs(AR.Abilities(f)) do
        if #out < (n or AR.SLOTS) then out[#out + 1] = { w = AR.ABIL[d].when or "always", d = d } end
    end
    return out
end
-- The rules a card fights by: its own where it has been given some (those
-- that say something it can do), else the ones it starts out with. Never
-- more than its tier has slots.
function AR.RulesOf(card, f)
    local slots = AR.SlotsOf(card)
    if type(card.r) ~= "table" then return AR.DefaultRules(f, slots) end
    local out = {}
    for i = 1, slots do
        local r = card.r[i]
        if type(r) == "table" and AR.WHEN[r.w] and AR.ABIL[r.d] and AR.Has(f, r.d) then out[#out + 1] = { w = r.w, d = r.d } end
    end
    return out
end
-- Slot `i` as the editor shows it: when, do ("none" for an empty one, and
-- for one this card's tier does not have).
function AR.Slot(card, f, i)
    local r
    if i > AR.SlotsOf(card) then return "always", "none" end
    if type(card.r) == "table" then r = card.r[i] else r = AR.DefaultRules(f, AR.SlotsOf(card))[i] end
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
    if i < 1 or i > AR.SlotsOf(card) then return end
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
    local q, tier = AR.TierOf(card)
    local lv = max(1, min(tier.cap, plain(card.lv) and floor(card.lv) or 1))
    AR.Build(f, (AR.Points(card)), tier.mul, lv)
    f.card, f.clv, f.u, f.q, f.pips = card, lv, card.u, q, AR.Pips(card)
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
--   { k = "skip", a }   { k = "tick", t, dmg, hp }   { k = "down", t, round }
--   { k = "stun" | "venom" | "plague" | "hex" | "bane", a, t }
--   { k = "mend", a, t, heal, hp }   { k = "guard", a }   { k = "leave", a }
--   { k = "time" }      the last round ran out with the boss standing
-- Returns { out = "win" | "loss" | "time", won, events, rounds,
--           fell = { [i] = true }, left = { [i] = true } }.
function AR.FoesOf(foe)
    if type(foe) == "table" and type(foe.list) == "table" then return foe.list end
    return { foe }
end
function AR.Battle(party, boss, rng, tell)
    local n = #party
    local foes = AR.FoesOf(boss)
    local all = {}
    for i = 1, n do all[i] = party[i] end
    for j, f in ipairs(foes) do all[n + j] = f end
    local N = #all
    local pace = AR.PaceOf(all)
    local st, ev = {}, tell and {} or nil
    for i, f in ipairs(all) do st[i] = { hp = f.hp, max = f.hp, tick = 0, tickDmg = 0, weak = 0, hexed = 0, guard = 0, wary = 0, cd = {} } end
    -- (an enemy's `stunned` is a count of the blows it loses, a card's a
    -- yes or no; a boss strikes AR.BLOWS times a round, one of a pack once)
    for i = n + 1, N do st[i].stunned, st[i].blows = 0, all[i].boss and AR.BLOWS or 1 end
    local standing, alive, fell, left, round = n, N - n, {}, {}, 0
    local function say(e) if ev then ev[#ev + 1] = e end end
    local function out(i) return st[i].dead or st[i].gone end
    -- (rows: who stands behind, who has reach, how quick each is)
    local back, reach, quick = {}, {}, {}
    for i = 1, N do back[i], reach[i] = all[i].row == "back", AR.Reach(all[i]) end
    for i = 1, N do quick[i] = AR.StatOf(all[i], "agi") or AR.ORDINARY end
    -- (`foe`: of the enemy's side, else of the party's)
    local function frontUp(foe)
        for i = foe and n + 1 or 1, foe and N or n do
            if not out(i) and not back[i] then return true end
        end
        return false
    end
    -- (in the front row, or in the back with nobody of its side left before it)
    local function inFront(i) return not back[i] or not frontUp(i > n) end
    local function far(a) return (not inFront(a) and not reach[a]) and AR.FAR or 1 end
    local function share(i) return st[i].hp / st[i].max end
    -- (what is left of the enemy's side as a whole: the boss's own share
    -- when there is one of it)
    local function foeShare()
        local hp, full = 0, 0
        for i = n + 1, N do hp, full = hp + max(0, st[i].hp), full + st[i].max end
        return hp / full
    end
    -- (who a card strikes: of the enemies it can reach, in front, or anywhere
    -- with a spell, the one with the least health left, so that the party
    -- finishes what it began; between equals the first)
    local function aim(spell)
        local t
        for i = n + 1, N do
            if not out(i) and (spell or inFront(i)) and (not t or st[i].hp < st[t].hp) then t = i end
        end
        return t
    end
    -- (suits: how a's stands against t's, and what its blows are worth)
    local function stands(a, t) return AR.Stands(all[a].suit, all[t].suit) end
    local function edge(a, t) return 1 + AR.EDGE * stands(a, t) end
    local function drop(i)
        st[i].hp, st[i].dead = 0, true
        if i <= n then
            standing = standing - 1
            fell[i] = true
        else
            alive = alive - 1
        end
        say({ k = "down", t = i, round = round })
    end
    local function holds(w, a)
        if w == "always" then return true end
        if w == "boss50" then return foeShare() < 0.5 end
        if w == "bosshigh" then return foeShare() >= 0.5 end
        local line = (w == "any25" or w == "ally25" or w == "me25") and AR.NEAR_DEATH or 0.5
        if w == "me50" or w == "me25" then return share(a) < line end
        local others = w == "ally50" or w == "ally25"
        for i = 1, n do
            if not out(i) and not (others and i == a) and share(i) < line then return true end
        end
        return false
    end
    -- (`t`: the enemy a plain blow of a's would land on)
    local function usable(a, d, t)
        if d == "strike" or d == "withdraw" then return true end
        if not AR.ABIL[d] or not AR.Has(all[a], d) or (st[a].cd[d] or 0) > 0 then return false end
        local him = st[t]
        if d == "mend" then
            for i = 1, n do
                if not out(i) and st[i].hp < st[i].max then return true end
            end
            return false
        elseif d == "guard" then return st[a].guard == 0 and inFront(a)
        elseif d == "stun" then return him.wary == 0 and him.stunned == 0
        elseif d == "venom" or d == "bane" then return him.tick == 0
        elseif d == "plague" then return him.weak == 0
        elseif d == "hex" then return him.hexed == 0 end
        return true
    end
    -- a blow of a's on t: true when it landed and t still stands
    local function blow(a, t, spell, soft)
        local A, me, him = all[a], st[a], st[t]
        if not spell and rng() < AR.MissAt(all[t], me.hexed > 0) then
            say({ k = "miss", a = a, t = t })
            return false
        end
        local dmg = max(1, floor((spell and A.spell or A.atk) * (0.55 + 0.45 * rng()) * pace * (spell and 1.6 or 1) * (me.weak > 0 and 0.7 or 1) * (soft or 1) * edge(a, t)))
        him.hp = him.hp - dmg
        local s = stands(a, t)
        say({ k = spell and "spell" or "hit", a = a, t = t, dmg = dmg, hp = max(0, him.hp), s = s ~= 0 and s or nil })
        if him.hp <= 0 then
            drop(t)
            return false
        end
        return true
    end
    while standing > 0 and alive > 0 and round < AR.ROUNDS do
        round = round + 1
        -- (the round's order: by Agility, the dice between equals; a
        -- boss's further blows come when all have acted)
        local order, dice, acted = {}, {}, {}
        for i = 1, N do
            if not out(i) then order[#order + 1], dice[i] = i, rng() end
        end
        table.sort(order, function(x, y)
            if quick[x] ~= quick[y] then return quick[x] > quick[y] end
            return dice[x] < dice[y]
        end)
        for i = n + 1, N do
            if not out(i) then
                for _ = 2, st[i].blows do order[#order + 1] = i end
            end
        end
        for _, a in ipairs(order) do
            if standing <= 0 or alive <= 0 then break end
            local A, me = all[a], st[a]
            local foe = a > n
            -- (what wears off an enemy does so once a round: a poison bites
            -- at its first blow of the round, the rest goes after its last)
            local again = foe and (acted[a] or 0) > 0
            if foe then acted[a] = (acted[a] or 0) + 1 end
            local last = foe and acted[a] >= me.blows
            if not out(a) and me.tick > 0 and not again then
                me.tick = me.tick - 1
                me.hp = me.hp - me.tickDmg
                say({ k = "tick", t = a, dmg = me.tickDmg, hp = max(0, me.hp) })
                if me.hp <= 0 then drop(a) end
            end
            if not out(a) and standing > 0 and alive > 0 then
                if foe and me.wary > 0 and not again then me.wary = me.wary - 1 end
                if foe and me.stunned > 0 then
                    me.stunned = me.stunned - 1
                    say({ k = "skip", a = a })
                elseif not foe and me.stunned then
                    me.stunned = false
                    say({ k = "skip", a = a })
                elseif foe then
                    local spell = A.keys.sorcery and rng() < AR.CAST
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
                    if blow(a, t, spell, (him.guard > 0 and (1 - AR.GUARD) or 1) * far(a)) then
                        if A.keys.stun and not him.stunned and rng() < AR.STUN / me.blows then
                            him.stunned = true
                            say({ k = "stun", a = a, t = t })
                        end
                        if (A.keys.venom or A.keys.bane) and him.tick == 0 and rng() < AR.TAINT / me.blows then
                            him.tick = A.keys.venom and 3 or 2
                            him.tickDmg = max(1, floor(A.atk * pace * (A.keys.venom and 0.25 or 0.2) * edge(a, t)))
                            say({ k = A.keys.venom and "venom" or "bane", a = a, t = t })
                        end
                        if A.keys.plague and him.weak == 0 and rng() < AR.TAINT / me.blows then
                            him.weak = 3
                            say({ k = "plague", a = a, t = t })
                        end
                        if A.keys.hex and him.hexed == 0 and rng() < AR.TAINT / me.blows then
                            him.hexed = 3
                            say({ k = "hex", a = a, t = t })
                        end
                    end
                    for i = 1, n do
                        if st[i].guard > 0 then st[i].guard = st[i].guard - 1 end
                    end
                    if last then
                        if me.weak > 0 then me.weak = me.weak - 1 end
                        if me.hexed > 0 then me.hexed = me.hexed - 1 end
                    end
                else
                    for d, v in pairs(me.cd) do
                        if v > 0 then me.cd[d] = v - 1 end
                    end
                    local act = "strike"
                    local near = aim(false)
                    for _, r in ipairs(A.rules or {}) do
                        if holds(r.w, a) and usable(a, r.d, near) then act = r.d break end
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
                        local heal = min(st[t].max - st[t].hp, max(1, A.heal or floor(st[t].max * AR.MEND)))
                        st[t].hp = st[t].hp + heal
                        say({ k = "mend", a = a, t = t, heal = heal, hp = st[t].hp })
                    elseif act == "guard" then
                        me.guard = 2 * AR.BLOWS
                        say({ k = "guard", a = a })
                    else
                        local t = act == "bolt" and aim(true) or near
                        local him = st[t]
                        if blow(a, t, act == "bolt", far(a)) then
                            if act == "stun" then
                                him.stunned, him.wary = him.blows, AR.WARY
                                say({ k = "stun", a = a, t = t })
                            elseif act == "venom" or act == "bane" then
                                him.tick = act == "venom" and 3 or 2
                                him.tickDmg = max(1, floor(A.atk * pace * (act == "venom" and 0.25 or 0.2) * edge(a, t) * far(a)))
                                say({ k = act, a = a, t = t })
                            elseif act == "plague" then
                                him.weak = 3
                                say({ k = "plague", a = a, t = t })
                            elseif act == "hex" then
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
    local how = alive <= 0 and "win" or (standing <= 0 and "loss" or "time")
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
function AR.Bank()
    local db = MinimalUIDB
    if type(db) ~= "table" then return nil end
    if type(db.arena) ~= "table" then db.arena = {} end
    local a = db.arena
    for _, key in ipairs({ "deck", "party", "back", "beaten", "packs", "talked", "earned" }) do
        if type(a[key]) ~= "table" then a[key] = {} end
    end
    for _, key in ipairs({ "fights", "won", "fallen", "rolls", "found", "uid", "luck", "folded", "offered", "feats" }) do
        if not plain(a[key]) then a[key] = 0 end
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
    a.deck[#a.deck + 1] = card
    if not given then a.found = a.found + 1 end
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
-- A card into the party (in the row AR.Home gives it) or out of it: "in",
-- "out", or nil and why ("full", "spent"); nil alone for no such card.
function AR.Seat(a, u)
    for i, v in ipairs(a.party) do
        if v == u then
            table.remove(a.party, i)
            a.back[u] = nil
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
            return "moved"
        end
        a.party[its] = u
        a.back[there] = nil
        setRow(a, u, row)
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
    if not at then return "in" end
    return (table.concat(a.party, ",") .. row) == was and "same" or "moved"
end
-- What the board would show were card `u` dropped on `row` at turn `n`,
-- with nothing changed: { spots = { [u of a card of the party] = { row, n,
-- of } }, hole = the place a card from the deck would take, aim = the u of
-- the card it would send away }; nil where the drop would be refused.
function AR.Peek(a, u, row, n)
    if type(a) ~= "table" then return nil end
    local b = { deck = a.deck, party = {}, back = {} }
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
    for i, v in ipairs(a.party) do
        if v == u then
            table.remove(a.party, i)
            a.back[u] = nil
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
    for _, u in ipairs(a.party) do
        local card = AR.Find(a, u)
        local f = card and AR.Pips(card) > 0 and #cards < AR.PARTY and AR.OfCard(card, k) or nil
        if f then
            cards[#cards + 1], fighters[#fighters + 1], keep[#keep + 1] = card, f, u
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
function AR.Starter(a, pool)
    if a.starter then return 0 end
    -- (an earned card is no deck to play with: one who explored a zone
    -- before ever opening the arena still gets the first three)
    for _, card in ipairs(a.deck) do
        if not (type(card) == "table" and card.z) then return 0 end
    end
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
-- mid-fight changes nothing): it costs every card in it a pip of vigor; a
-- card that fell pays AR.FALL of them in a won fight and all it had in a
-- lost one. Every card of a win that did not withdraw gains `xp`, the
-- fallen too (the front row falls in most fights it wins: a card that
-- takes the blows must be able to grow). Who has no vigor left leaves its
-- seat. Returns the xp, { [i] = levels risen }, and
-- { [i] = true } for each card now spent.
function AR.Settle(a, cards, boss, result, p)
    a.fights = a.fights + 1
    local xp, rose, spent = result.won and AR.XpFor(p) or 0, {}, {}
    for i, card in ipairs(cards) do
        if result.fell[i] then
            if result.won then
                for _ = 1, AR.FALL do AR.Tire(card) end
            else
                AR.Tire(card, true)
            end
            a.fallen = a.fallen + 1
        else
            AR.Tire(card)
        end
        if result.won and not result.left[i] then
            rose[i] = AR.Gain(card, xp)
            card.w = (plain(card.w) and card.w or 0) + 1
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
    local keep = {}
    for _, u in ipairs(a.party) do
        local card = AR.Find(a, u)
        if card and AR.Pips(card) > 0 then keep[#keep + 1] = u end
    end
    a.party = keep
    AR.Tidy(a)
    return xp, rose, spent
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
    for i = #a.deck, 1, -1 do
        if a.deck[i] == card then table.remove(a.deck, i) end
    end
    for i = #a.party, 1, -1 do
        if a.party[i] == card.u then table.remove(a.party, i) end
    end
    AR.Tidy(a)
end
-- Card `fromU` SPENT on card `intoU`: any two cards of the deck. The one
-- kept gets AR.PAY points for the other's tier on `stat`, which must be one
-- the other gives (AR.Gives); every point that had been spent on the other,
-- each on its own stat; and, where the two are one creature, xp: all the
-- other was ever given, and AR.FOLD_XP for each tier of it. An earned card
-- is never given up. Returns the card kept, the levels it rose, the points
-- it got, the xp; or nil (nothing is lost by the asking).
function AR.Pay(a, fromU, intoU, stat, k)
    local from, into = AR.Find(a, fromU), AR.Find(a, intoU)
    if not (from and into) or from == into or from.z or not AR.STAT[stat or ""] then return nil end
    local ff = AR.OfCard(from, k)
    local gives = false
    for _, s in ipairs(AR.Gives(ff)) do gives = gives or s == stat end
    if not gives then return nil end
    local q = AR.TierOf(from)
    local p, fp = AR.Points(into), AR.Points(from)
    local got = AR.Worth(from)
    p[stat] = p[stat] + got
    for _, s in ipairs(AR.STATS) do p[s], got = p[s] + fp[s], got + fp[s] end
    setPoints(into, p)
    local xp, rose = 0, 0
    if AR.Same(from, into) then
        xp = AR.XpOf(from) + AR.FOLD_XP * q
        rose = AR.Gain(into, xp)
    end
    takeOut(a, from)
    a.folded = a.folded + 1
    return into, rose, got, xp
end
-- A card given up for luck: only one there is another of. Returns the lucky
-- finds it gave, or nil.
function AR.Offer(a, u)
    local card = AR.Find(a, u)
    if not card or card.z or #AR.Copies(a, card) == 0 then return nil end
    local luck = (select(2, AR.TierOf(card))).luck
    takeOut(a, card)
    a.luck, a.offered = a.luck + luck, a.offered + 1
    return luck
end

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
    ns:Print("A card! " .. (card.n or "Someone") .. " (" .. word .. ") joins your deck." .. (lucky and " A lucky find." or "") .. " (/men arena)")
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
function AR.KillRoll(id, roll)
    local a = AR.Bank()
    if not a or not plain(id) or id <= 0 then return nil end
    roll = roll or dice
    local f = AR.Fighter(id, 1)
    if not f then return nil end
    a.rolls = a.rolls + 1
    local how = AR.FIND[f.rank or ""]
    if roll() >= (how and how.chance or AR.DROP.kill) then return nil end
    local pal = AR.GroupCard(roll)
    local q, lucky = AR.FindTier(a, roll, how and how.floor or 1)
    local card = AR.Add(a, pal and { pc = pal, q = q } or { id = id, q = q })
    AR.Tell(card, lucky)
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
    local q, lucky = AR.FindTier(a, roll, 1)
    local card = AR.Add(a, { id = id, l = f.lvl, q = q })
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
        if plain(id) and id > 0 and type(r) == "table" and str(r.n) and type(r.z) == "table" and r.z[zone] ~= nil and plain(r.k) and r.k > 0 then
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
        .. string.format("|cff%02x%02x%02x%s|r", c[1] * 255, c[2] * 255, c[3] * 255, tier.word:upper()) .. ") joins your deck as its signature card. (/men arena)" }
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
            .. (owed > 0 and (", " .. owed .. (owed == 1 and " is" or " are") .. " owed") or "") .. ". (/men arena)")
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

-- What happened, in words (the line under the cards). `all` = the party's
-- fighters and then the boss.
function AR.Words(e, all)
    local A, D = e.a and all[e.a].name, e.t and all[e.t].name
    if e.k == "hit" or e.k == "spell" then
        -- (a blow that suits made harder or softer says so)
        local sa, sd = AR.SUIT[all[e.a].suit or ""], AR.SUIT[all[e.t].suit or ""]
        local why = (e.s and sa and sd) and (e.s > 0 and (" " .. sa.word .. " beats " .. sd.word .. ".") or (" " .. sd.word .. " blunts " .. sa.word .. ".")) or ""
        return A .. (e.k == "hit" and " hits " or " casts at ") .. D .. " for " .. e.dmg .. "." .. why
    elseif e.k == "miss" then return A .. " misses " .. D .. "."
    elseif e.k == "skip" then return A .. " is stunned and loses its turn."
    elseif e.k == "tick" then return D .. " suffers " .. e.dmg .. " more."
    elseif e.k == "down" then return D .. ((e.t == #all or all[e.t].foe) and " is beaten!" or " falls, spent.")
    elseif e.k == "stun" then return D .. " is stunned!"
    elseif e.k == "venom" then return D .. " is poisoned."
    elseif e.k == "bane" then return D .. " is hurt and keeps hurting."
    elseif e.k == "plague" then return D .. " is sickened and hits softer."
    elseif e.k == "hex" then return D .. " is cursed and will miss more."
    elseif e.k == "mend" then return A .. " mends " .. (e.a == e.t and "itself" or D) .. " for " .. e.heal .. "."
    elseif e.k == "guard" then return A .. " steps in front of the others."
    elseif e.k == "leave" then return A .. " withdraws from the fight."
    elseif e.k == "time" then return (type(all) == "table" and all[#all] and all[#all].foe) and "Time! The pack still stands." or "Time! The boss still stands." end
    return ""
end
-- A boss's tricks, in the order they are written on its card:
-- { key, word, short, long }. It uses them by chance.
AR.KEYS = {
    { "stun", "Stun", "its target loses a turn", "About one round in five a blow of its costs its target its next turn." },
    { "venom", "Venom", "poison, three turns", "About one round in three a blow of its poisons: a quarter of its attack, three turns running." },
    { "plague", "Plague", "its target hits softer", "About one round in three a blow of its makes its target hit a third softer for three turns." },
    { "hex", "Hex", "its target misses more", "About one round in three a blow of its makes its target miss far more often for three turns." },
    { "sorcery", "Sorcery", "a spell that never misses", "One blow in four it casts: a much harder blow that can't miss, and that reaches your back row." },
    { "bane", "Bane", "a lingering hurt", "About one round in three a blow of its leaves a hurt that bites for two more turns." },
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
            else key[card] = { tostring(card.n or (f and f.name) or "~"):lower() } end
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
-- Where on the ladder the boss stands: the one chosen last, else the first
-- not yet beaten, else the first.
-- The pack that is up: the one chosen, else the first not beaten yet.
function AR.PackRungOf(a, packs)
    for i, p in ipairs(packs) do
        if p.key == a.pack then return i end
    end
    for i, p in ipairs(packs) do
        if not a.packs[p.key] then return i end
    end
    return #packs > 0 and 1 or nil
end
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
    if boss.list then
        parts = { "pack" }
        for _, m in ipairs(boss.list) do parts[#parts + 1] = tostring(m.id) .. "/" .. m.hp .. "/" .. m.atk .. (m.row == "back" and "/b" or "") end
    end
    for _, f in ipairs(party) do
        parts[#parts + 1] = tostring(f.u) .. "/" .. f.hp .. "/" .. f.atk .. (f.row == "back" and "/b" or "")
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
    -- (a find of one of the two highest tiers; a card folded or offered)
    great  = { "UI_LEGENDARY_LOOT_TOAST", 63971, "UI_EPICLOOT_TOAST", 31578, "UI_BNET_TOAST", 18019 },
    fold   = { "UI_REFORGING_REFORGE", 23291, "IG_ABILITY_ICON_DROP", 838 },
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
-- deck as a list, and the rules of the seat picked.
local MEDIA = "Interface/AddOns/Meniscus/Media/"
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
-- since "increase the top-left card award preview by 25% please"); edge:
-- how far the sitting card's left and top edges stand from the screen's;
-- (up and rise, how high it was held and from how low it came, went with
-- the throw in 0.1.985); hurry: how long one sits while
-- another waits; most: how many may wait; spin: the rays' turn. The slide
-- was 0.55 s to the left's middle; to the top left it is a longer way and
-- "drift" was the word, so 0.9.)
-- (w, h: a card as made, the same numbers as CW and CH further down)
AR.FAN = { fly = 0.32, slide = 0.9, fade = 0.6, beat = 0.3, flash = 0.55, rest = 1.2, edge = 40, hurry = 0.8, most = 6, spin = 0.25, spark = 0.9, w = 186, h = 286 }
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
local PANEL_H = HEAD + PH * AR.ROW + GAP * (AR.ROW - 1) + UNDER_H + PAD
local DECK_X, DECK_PW = SIDE, PAD + DECK_W + PAD
local LIST_ROWS = floor((PANEL_H - HEAD - PAD + RGAP) / (RH + RGAP))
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
local PARTY_X = DECK_X + DECK_PW + 16
local RIGHT_X = PARTY_X + PARTY_W + 16
local ROOM = 140
local BOSS_W = BW + PAD * 2
-- (the rules: as wide as the boss's side and edge to edge with it, 0.1.941.
-- MEASURED on the player's screenshot of 0.1.939, 1.531 px a unit: the
-- rules, 290 wide and centred, stood 12 units out past the side on either
-- hand; the two dropdowns of a rule, 130 and 86 at their least, and the
-- number before them need 232.)
local RULES_W = BOSS_W
-- (NO ROOM RIGHT OF THE BOSS, 0.1.954. It held what to expect of the
-- trial fights; that taken out, the player, on a strip 140 wide and as
-- high as the window with nothing in it: "we have some real estate we're
-- not utilizing". The boss's side now ends where the window's margin
-- begins; VS keeps its room on the left.)
local RIGHT_W = ROOM + BOSS_W
local BOSS_X = RIGHT_X + ROOM
local STEP_Y = TOP + HEAD + BH + UNDER_H + 8 -- (Weaker and Stronger, under the boss)
local BOSS_H = STEP_Y - TOP + 22 + PAD
-- (A PACK on the boss's side, 0.1.972: two columns of AR.PACK_ROW cards
-- where the boss's one card stands, the FRONT row on the left, nearer
-- your party; small enough that two fill the boss's width and height.)
local QK = 0.62
local QW, QH = CW * QK, CH * QK
local QGAP = BW - 2 * QW
local QSTEP = QH + (BH - AR.PACK_ROW * QH) / max(1, AR.PACK_ROW - 1)
local W = floor(RIGHT_X + RIGHT_W + SIDE + 0.5)
local LOW_Y = TOP + BOSS_H + 14
local LINE_Y = TOP + PANEL_H + 9
local H = floor(TOP + PANEL_H + LINE_H + 12 + FOOT_H + 0.5)
local RULES_X = BOSS_X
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
local function foeAt(row, n)
    return BOSS_X + PAD + (row == "back" and QW + QGAP or 0), TOP + HEAD + (n - 1) * QSTEP
end
local function cardAt(i)
    if i > AR.PARTY + 1 then
        -- (one of a pack: the place AR.foeSpots gives it)
        local sp = AR.foeSpots and AR.foeSpots[i - AR.PARTY - 1]
        local x, y = foeAt(sp and sp.row or "front", sp and sp.n or 1)
        return x, y, QK
    end
    if i > AR.PARTY then return BOSS_X + PAD, TOP + HEAD, BK end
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
AR.Layout = { w = W, h = H, deckX = DECK_X, deckPW = DECK_PW, partyX = PARTY_X, partyW = PARTY_W, room = ROOM, rulesW = RULES_W, panelH = PANEL_H, bossX = BOSS_X, bossW = BOSS_W, bossH = BOSS_H, top = TOP, rightX = RIGHT_X, rightW = RIGHT_W,
    lowY = LOW_Y, deckW = DECK_W, rowH = RH, rowGap = RGAP, listRows = LIST_ROWS, listH = LIST_H, pageW = PAGE_W, pageGap = PAGE_GAP, rulesX = RULES_X, pk = PK, bk = BK, cardW = CW, cardH = CH, CardAt = cardAt, colGap = COL_GAP, SpotAt = spotAt, qk = QK, FoeAt = foeAt }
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
AR.STEP, AR.STEP_MIN, AR.SHOW, AR.ANIM_ATTACK, AR.ANIM_DEATH = 0.42, 0.2, 14, 16, 1
-- A long fight is shown faster: AR.SHOW seconds in all, a step never
-- quicker than AR.STEP_MIN nor slower than AR.STEP.
function AR.StepTime(steps) return max(AR.STEP_MIN, min(AR.STEP, AR.SHOW / max(1, steps))) end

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
-- A fighter's rules as the lines of its card.
function AR.RuleLines(f)
    local lines = {}
    for _, r in ipairs(f.rules or {}) do
        local ab = AR.ABIL[r.d]
        lines[#lines + 1] = hex(GOLD) .. ab.word .. "|r  " .. (r.w == "always" and ab.short or ("when " .. AR.WHEN[r.w][2]))
    end
    return lines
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
local function makeSuit(parent, size, point, x, y, disc, arrowLeft)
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
    s.arrow = parent:CreateTexture(nil, "OVERLAY")
    s.arrow:SetTexture(MEDIA .. "micro_up.tga")
    local aw = floor(size * 0.62 + 0.5)
    s.arrow:SetSize(aw, aw)
    local by = s.disc or s.icon
    if arrowLeft then s.arrow:SetPoint("RIGHT", by, "LEFT", -2, 0) else s.arrow:SetPoint("LEFT", by, "RIGHT", 2, 0) end
    s.arrow:Hide()
    return s
end
local function setSuit(s, key, sign)
    local suit = AR.SUIT[key or ""]
    sign = suit and sign or 0
    s.key, s.sign = suit and key or nil, sign
    if s.disc then s.disc:SetShown(suit ~= nil) end
    s.icon:SetShown(suit ~= nil)
    if suit then
        s.icon:SetTexture(MEDIA .. suit.icon .. ".tga")
        s.icon:SetVertexColor(suit.color[1], suit.color[2], suit.color[3], 1)
    end
    s.arrow:SetShown(sign ~= 0)
    if sign > 0 then
        s.arrow:SetTexCoord(0, 1, 0, 1)
        s.arrow:SetVertexColor(GREEN[1], GREEN[2], GREEN[3], 1)
    elseif sign < 0 then
        s.arrow:SetTexCoord(0, 1, 1, 0)
        s.arrow:SetVertexColor(RED[1], RED[2], RED[3], 1)
    end
end
-- How a fighter's suit stands against the boss on the table (nothing for
-- the boss itself, or with no boss).
local function suitSign(f)
    if not f or f.boss or f.foe or not S.boss then return 0 end
    return AR.Stands(f.suit, S.boss.suit)
end
-- What a card's stats say of it, one line a stat: { key, word, number,
-- points spent on it, what that comes to }. For the tooltip.
function AR.StatLines(f, card)
    local out = {}
    if type(f) ~= "table" or type(f.stats) ~= "table" then return out end
    local pts = AR.Points(card)
    local function line(k, words) out[#out + 1] = { k, AR.STAT[k].word, AR.StatOf(f, k), pts[k], words } end
    line("str", "a blow of " .. f.atk)
    line("agi", "blows miss it " .. floor(AR.MissAt(f) * 100 + 0.5) .. " in 100")
    line("sta", f.hp .. " health")
    line("int", f.keys.sorcery and ("a Bolt of " .. floor(f.spell * 1.6 + 0.5)) or "no spell yet")
    line("spi", f.keys.mend and ("a Mend of " .. f.heal) or "no Mend yet")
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
function AR.StatTip(l, col)
    local out = {}
    local st = type(l) == "table" and AR.STAT[l[1] or ""] or nil
    if not st then return out end
    tipLine(out, st.word .. "  " .. tostring(l[3]), col or { 1, 1, 1 })
    tipLine(out, st.does, TIP_BODY)
    if l[5] then tipLine(out, "Now: " .. l[5] .. ".", TIP_BODY) end
    if plain(l[4]) and l[4] > 0 then tipLine(out, l[4] .. " of it from points placed on this card.", { 0.95, 0.76, 0.34 }) end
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
    tipLine(out, "It can reach level " .. tier.cap .. " and hold " .. tier.slots .. " rules.", TIP_BODY)
    local up = tier.cap - 1
    local pts = up + (tier.every and floor(up / tier.every) or 0)
    tipLine(out, "A point to place at every level it rises"
        .. (tier.every == 1 and ", and a second with each" or (tier.every and (", and one more at every " .. (NTH[tier.every] or (tier.every .. "th")) .. " level") or ""))
        .. ": " .. pts .. " by level " .. tier.cap .. ".", TIP_BODY)
    local pay = AR.PAY[q] or 1
    if not card.z then
        tipLine(out, "Spent on another card it gives " .. pay .. (pay == 1 and " point" or " points") .. "; offered for luck, " .. tier.luck .. " lucky finds.", TIP_BODY)
    end
    -- (in a hundred where that is a whole number, else in a thousand)
    local share = tier.share * 100
    local whole = math.abs(share - floor(share + 0.5)) < 1e-6
    tipLine(out, "About " .. (whole and (floor(share + 0.5) .. " in 100") or (floor(share * 10 + 0.5) .. " in 1000")) .. " cards found are " .. tier.word .. ".", TIP_DIM)
    return out
end
-- (a tooltip of that kind shown on `owner`)
function AR.ShowTip(owner, lines)
    if type(lines) ~= "table" or not lines[1] then return false end
    GameTooltip:SetOwner(owner, "ANCHOR_TOP")
    GameTooltip:SetText(lines[1][1], lines[1][2], lines[1][3], lines[1][4])
    for i = 2, #lines do GameTooltip:AddLine(lines[i][1], lines[i][2], lines[i][3], lines[i][4], true) end
    GameTooltip:Show()
    return true
end
-- What a card can be spent on, as the lines of a menu: { key, label }.
-- "<stat>:<u>" spends it on card <u> of the party for points of that stat
-- (each stat it gives, each card seated; `only`: that card of the party
-- alone); "luck" offers it, where there is another of its kind. Nothing for
-- an earned card, and none of the first kind with nobody else seated.
function AR.SpendChoices(a, card, only, k)
    local out = {}
    if type(card) ~= "table" or card.z then return out end
    local f = AR.OfCard(card, k)
    local n = AR.Worth(card)
    for _, u in ipairs(f and a.party or {}) do
        local o = AR.Find(a, u)
        local of = o and o ~= card and (not only or only == u) and AR.OfCard(o, k) or nil
        if of then
            for _, key in ipairs(AR.Gives(f)) do
                local st = AR.STAT[key]
                out[#out + 1] = { key = key .. ":" .. u, label = "Spend on " .. (o.n or of.name) .. ": " .. n .. " " .. st.word
                    .. (AR.Same(card, o) and ", and its xp" or "") .. ((st.key and not of.keys[st.key]) and ("  (no use yet: " .. st.lack .. ")") or "") }
            end
        end
    end
    if #AR.Copies(a, card) > 0 then
        local luck = (select(2, AR.TierOf(card))).luck
        out[#out + 1] = { key = "luck", label = "Offer for luck: " .. luck .. " lucky finds" }
    end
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
-- THE BUST AIMS AT THE FACE (0.1.977). The player on 0.1.976, with a
-- found card showing a woman from the neck to the hips: "did we go the
-- wrong direction with the zoom?" For her, yes. 0.6 is a camera PART of
-- the way from the whole figure to the face: where that lands differs by
-- figure, and the game uses it in pictures taller than wide. In that same
-- build's window a dwarf and a wolf came out head and shoulders and a
-- night elf's head touched the top edge; this woman's was over it. So the
-- bust is now what this addon's unit frames do for theirs, seen right in
-- game for every race: the portrait camera itself (1: it looks AT the
-- face, whatever the figure) drawn back for the shoulders. 1.7 times is
-- Claude's number (the unit frames' round bust is 1.5; a card's picture
-- is wider and wants a little chest). NOT KNOWN: whether a found card,
-- shown larger, frames differently from a card of the board.
-- BACK TO 0.6 (0.1.986). That reasoning was wrong twice over. The woman's
-- head was cut by her card being RESIZED after its creature was asked for
-- (the trials; AR.LOOK_AT under this), never by 0.6. And the portrait
-- camera itself suits people only: the player on 0.1.985, the first board
-- seen with it, "these portraits look wrong now": three people right, a
-- murloc and a gnoll at the right edge with their faces cut, and the boss,
-- a snake, a tail's end in one corner of an empty picture. 0.6 / 1 is the
-- framing SEEN RIGHT on a board (0.1.976: a dwarf, a murloc, a night elf,
-- a wolf, a gnoll) and on a card that stands still (trial of 0.1.978,
-- picture 7: a woman from the head to the belt). Do not change these two
-- numbers again without a screenshot of a board with people AND beasts.
-- PEOPLE ONE WAY, EVERY OTHER CREATURE ANOTHER (0.1.989). The player,
-- with the framing sheet of 0.1.987 in front of them (their party, a wolf
-- and a murloc in six framings): "column B looks good for humanoids, for
-- the others like the wolf, murloc, and hogger, column F would look good
-- mirrored". B is 0.6 drawn back 1.25, turned 0.45; F is the portrait
-- camera (1) drawn back 2.2, NOT turned. SEEN on that sheet: turned, the
-- portrait camera loses a beast (columns D against E), so the turn was the
-- fault of 1 / 1.7, not the camera. `face`: how far the model is turned.
-- WHO IS "PEOPLE" is Claude's pick: a friendly card (`folk`) the game
-- calls a Humanoid, or calls nothing. A murloc and a gnoll are Humanoids
-- to the game and creatures to the player; nothing on a card tells a
-- bandit from a kobold, so a hostile Humanoid is framed as a creature
-- (which suits a person too: column F's people).
AR.LOOKS = { bust = { zoom = 0.6, back = 1.25, face = 0.45 }, whole = { zoom = 0, back = 1.3, face = 0.45 } }
AR.LOOK_BEAST = { zoom = 1, back = 2.2, face = 0 }
-- A CARD IS HEAD AND SHOULDERS AGAIN (0.1.985). It was the whole figure
-- from 0.1.978 while three trials looked for what cut a found card's head
-- off ("it's worse than before ... as the card moved, she pivoted and the
-- camera panned down some"). FOUND, seen and on record (dist/ARENA.md): a
-- head-and-shoulders camera is worked out for the scale its frame has when
-- the creature is asked for, and kept; a frame scaled afterwards shows the
-- chest. A card of the board is at one size from its making; a found card
-- grew and shrank at every frame, and since this version stands at one
-- size (AR.FanPose). So: NEVER scale a card's frame, or a frame over it,
-- after its creature was asked for; where that can't be helped, one
-- AR.Resized afterwards (never at every frame: the picture is then not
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
-- (how `m` is to be framed, and that way's name: a picture of the sheet by
-- its own numbers; a card that shows no person as a creature)
function AR.LookFor(m)
    local key = AR.LookOf(m.where)
    if type(m.raw) == "table" then return m.raw, key end
    if key == "bust" and not m.people then return AR.LOOK_BEAST, "beast" end
    return AR.LOOKS[key], key
end
-- A CREATURE SEEN FROM ITS OTHER SIDE ("mirrored", 0.1.989; on the sheet
-- and behind /men arena mirror until it is SEEN). The portrait camera
-- stands to one side of a head (read in the trials, a woman: camera 0.90,
-- -0.61, 1.52, aimed at -0.03, 0.05, 1.45: the model looks along x, z is
-- up), so every creature looks left. The same camera on the other side of
-- the model's middle (y the other way, for camera and aim) shows it
-- looking right. The game's own way to place a camera
-- (Blizzard_SharedXML ModelFrames.lua, Model_ApplyUICamera):
-- MakeCurrentCameraCustom, SetCameraPosition, SetCameraTarget. NOT KNOWN
-- whether a camera of our own is still drawn back by SetCamDistanceScale,
-- so that is put at 1 and the camera is drawn back HERE (`back`), which
-- is right either way. True of a model not turned only. `m.mir`: where we
-- last put it; a camera still there is ours and is left alone (asked
-- twice, it would be put back where it came from).
function AR.Mirror(m, back)
    if type(m) ~= "table" or type(m.GetCameraPosition) ~= "function" or type(m.GetCameraTarget) ~= "function"
        or type(m.MakeCurrentCameraCustom) ~= "function" or type(m.SetCameraPosition) ~= "function" or type(m.SetCameraTarget) ~= "function" then
        lookNote("mirror: a picture has no such calls here")
        return false
    end
    local ok1, px, py, pz = pcall(m.GetCameraPosition, m)
    local ok2, tx, ty, tz = pcall(m.GetCameraTarget, m)
    if not (ok1 and ok2 and plain(px) and plain(py) and plain(pz) and plain(tx) and plain(ty) and plain(tz)) then
        lookNote("mirror: the camera's place can't be read")
        return false
    end
    local w = m.mir
    if w and abs(px - w[1]) < 1e-3 and abs(py - w[2]) < 1e-3 and abs(pz - w[3]) < 1e-3 and abs(tx - w[4]) < 1e-3 and abs(ty - w[5]) < 1e-3 and abs(tz - w[6]) < 1e-3 then return true end
    back = plain(back) and back or 1
    local nx, ny, nz = tx + (px - tx) * back, -(ty + (py - ty) * back), tz + (pz - tz) * back
    if not (pcall(m.MakeCurrentCameraCustom, m) and pcall(m.SetCameraPosition, m, nx, ny, nz) and pcall(m.SetCameraTarget, m, tx, -ty, tz)) then
        m.mir = nil
        lookNote("mirror: the game would not take a camera of ours")
        return false
    end
    m.mir = { nx, ny, nz, tx, -ty, tz }
    lookNote("mirror: the camera put on the other side")
    AR.CamNote(m, "mirrored")
    return true
end
-- The picture `m` (a model's frame, `m.where` = "card" or "page") told how
-- to frame what it shows. True when both calls were there and were taken.
function AR.Framing(m, quiet)
    if type(m) ~= "table" then return false end
    local look, key = AR.LookFor(m)
    local raw = type(m.raw) == "table"
    if type(m.SetPortraitZoom) ~= "function" or type(m.SetCamDistanceScale) ~= "function" then
        lookNote("not framed: a picture has no such call here")
        return false
    end
    local mirror = (look.mirror or (key == "beast" and AR.db and AR.db.mirror)) and true or false
    if type(m.SetFacing) == "function" then pcall(m.SetFacing, m, plain(look.face) and look.face or AR.TURN) end
    local ok = pcall(m.SetPortraitZoom, m, look.zoom)
    ok = pcall(m.SetCamDistanceScale, m, mirror and 1 or look.back) and ok
    local flipped = false
    if ok and mirror then
        flipped = AR.Mirror(m, look.back)
        -- (not to be had: the same picture, looking the way it looks)
        if not flipped then pcall(m.SetCamDistanceScale, m, look.back) end
    end
    m.look = ok and key or nil
    m.framedAs = ok and (tostring(look.zoom) .. "/" .. tostring(look.back) .. (flipped and " mirrored" or "")) or nil
    if not raw and not quiet then lookNote(ok and ("framed: " .. tostring(m.where) .. " as " .. key) or "not framed: the game would not take it") end
    return ok
end
-- A PICTURE WHOSE FRAME CHANGED SIZE: ITS CAMERA MADE ANEW (0.1.981).
-- SEEN in the trial of 0.1.978 (one creature, ten pictures, one
-- screenshot): asked while shown or hidden, moved after, in the screen's
-- corners: head and shoulders, right. The two whose frame was SCALED after
-- the creature had arrived (larger once; changing at every frame, as a
-- found card's does): an arm and a belt. So the game keeps a picture's
-- camera as worked out for the frame's size at the asking. READ in the
-- game's own code (Blizzard_SharedXML/Mainline/ModelFrames.lua and
-- ModelFrameMixin.lua, TalkingHeadUI.lua): every model frame of the game's
-- calls `self:RefreshCamera()` when the screen's scale or size changes,
-- and the talking head then applies its camera again. So: RefreshCamera,
-- then the framing again. SEEN in the trial of 0.1.981: done ONCE after a
-- change of size it cures it (and the refresh alone does; the framing
-- alone does not); done at EVERY frame the picture is not drawn at all,
-- though its camera reads right. The whole figure needs none of it.
-- ON RECORD (arenacam, that trial): the bust's camera stands at 0.70,
-- -0.47, 1.17 looking at -0.02, 0.04, 1.11 in a frame of scale 0.78, and
-- at 0.90, -0.61, 1.52 looking at -0.03, 0.05, 1.45 once refreshed at
-- 1.01: every number 1.3 times, as the scale. Without the refresh the
-- numbers stay and the picture is the chest. The whole figure's camera
-- reads the same at both and is right at both.
-- Returns whether the game took the refresh.
function AR.Resized(m)
    if type(m) ~= "table" then return false end
    local ok = type(m.RefreshCamera) == "function" and pcall(m.RefreshCamera, m) or false
    if AR.reframeSaid ~= ok then
        AR.reframeSaid = ok
        lookNote(ok and "resized: the camera was made anew" or "resized: the game has no way to make a camera anew, or would not")
    end
    AR.Framing(m, true)
    return ok
end
-- THE PICTURE'S CAMERA WRITTEN DOWN (0.1.978; to go once the bust is
-- settled). What a picture's frame says of itself, in one line: the model's
-- file, its facing, place and size, the camera (where it is, what it looks
-- at, how far), the frame's box on the screen. "none": no such call here;
-- "refused": the call raised. Only a picture marked `rec` is written down
-- (the found card's and the trial's), the last AR.CAM_KEEP lines, in
-- MinimalUIDB.arenacam. READ IT FIRST.
AR.CAM_KEEP, AR.CAM_STEP = 260, 0.3
local function camGet(m, name)
    local fn = m[name]
    if type(fn) ~= "function" then return "none" end
    local function pack(ok, ...)
        if not ok then return "refused" end
        local out = {}
        for i = 1, select("#", ...) do
            local v = select(i, ...)
            out[#out + 1] = plain(v) and string.format("%.2f", v) or tostring(v)
        end
        return #out > 0 and table.concat(out, ",") or "nothing"
    end
    return pack(pcall(fn, m))
end
function AR.CamLine(m, what)
    if type(m) ~= "table" then return nil end
    return table.concat({
        string.format("%.2f", GetTime and GetTime() or 0), tostring(m.tag or m.where), tostring(what),
        "framed " .. tostring(m.framedAs),
        "file " .. camGet(m, "GetModelFileID"), "facing " .. camGet(m, "GetFacing"), "at " .. camGet(m, "GetPosition"),
        "size " .. camGet(m, "GetModelScale"), "custom " .. camGet(m, "HasCustomCamera"),
        "cam " .. camGet(m, "GetCameraPosition"), "aim " .. camGet(m, "GetCameraTarget"), "far " .. camGet(m, "GetCameraDistance"),
        "box " .. camGet(m, "GetWidth") .. "x" .. camGet(m, "GetHeight"), "left " .. camGet(m, "GetLeft"), "bottom " .. camGet(m, "GetBottom"),
        "scale " .. camGet(m, "GetEffectiveScale"), "seen " .. camGet(m, "IsVisible"),
    }, " ")
end
function AR.CamNote(m, what)
    if not MinimalUIDB or type(m) ~= "table" or not m.rec then return false end
    local t = MinimalUIDB.arenacam
    if type(t) ~= "table" then
        t = {}
        MinimalUIDB.arenacam = t
    end
    t[#t + 1] = AR.CamLine(m, what)
    while #t > AR.CAM_KEEP do table.remove(t, 1) end
    return true
end
-- (a picture's creature has arrived: framed once more, and written down)
function AR.Arrived(m)
    AR.Framing(m)
    AR.CamNote(m, "arrived")
end
AR.TURN = 0.45
-- (a card that shows a person: AR.LOOKS' note)
function AR.People(f)
    return type(f) == "table" and f.folk and (f.t == nil or f.t == "Humanoid") and true or false
end
local function askModel(m, id, try)
    local B = ns.Bestiary
    local r = B and B.view and B.view(id)
    local look
    for d in pairs(type(r) == "table" and type(r.dsp) == "table" and r.dsp or {}) do
        if plain(d) and (not look or d < look) then look = d end
    end
    local ok = false
    -- (a new creature has the game's own camera again. Forgotten BEFORE the
    -- asking: a creature the game has ready arrives inside the call, and
    -- is framed there)
    m.mir = nil
    if look and m.SetDisplayInfo then ok = pcall(m.SetDisplayInfo, m, look)
    elseif m.SetCreature then ok = pcall(m.SetCreature, m, id) end
    -- (after the asking, as the unit frames do: a frame cleared and asked
    -- anew is not trusted to have kept its framing)
    AR.Framing(m)
    AR.CamNote(m, "asked, try " .. (try or 1) .. (ok and "" or ", not taken"))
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
        m:SetScript("OnAnimFinished", function(self) if not self.down then pcall(self.SetAnimation, self, 0) end end)
        m.where = "card"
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
    -- stamina: pips on the picture's corner, over the figure (a card of
    -- the deck only)
    c.pips = makePips(over, 9, 12, "TOPLEFT", 6, -6)
    -- its suit, on the picture's other corner
    c.suit = makeSuit(over, 18, "TOPRIGHT", -5, -5, true, true)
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
        AR:Pick(self.i)
    end)
    c:SetScript("OnDragStart", function(self) if self.i <= AR.PARTY and S.cards[self.i] then AR:DragStart(S.cards[self.i], self.i) end end)
    c:SetScript("OnDragStop", function() AR:DragEnd() end)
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
    -- (its suit; for a card of yours, how that stands against the boss)
    local suit = AR.SUIT[f.suit or ""]
    local function suitLines()
        if not suit then return end
        GameTooltip:AddLine(AR.SuitWords(f.suit), suit.color[1], suit.color[2], suit.color[3], true)
        if not f.boss and not f.foe and S.boss then
            local sign, words = AR.Stands(f.suit, S.boss.suit), AR.EdgeWords(f.suit, S.boss.suit, S.boss.name)
            if words then GameTooltip:AddLine(words, sign > 0 and GREEN[1] or RED[1], sign > 0 and GREEN[2] or RED[2], sign > 0 and GREEN[3] or RED[3], true) end
        end
    end
    if f.foe then
        GameTooltip:AddLine("One of a pack: tougher than its card in your set, and it strikes once a round. Its tricks come by chance.", 0.86, 0.89, 0.94, true)
        suitLines()
        GameTooltip:AddDoubleLine("Attack", tostring(f.atk), 0.6, 0.6, 0.65, 0.86, 0.89, 0.94)
        GameTooltip:AddDoubleLine("Health", tostring(f.hp), 0.6, 0.6, 0.65, 0.86, 0.89, 0.94)
        GameTooltip:AddLine(AR.FoeRowWords(f), 0.6, 0.6, 0.65, true)
        for _, k in ipairs(AR.Tricks(f)) do
            GameTooltip:AddLine(" ")
            GameTooltip:AddLine(k[2], GOLD[1], GOLD[2], GOLD[3])
            GameTooltip:AddLine(k[4], 0.86, 0.89, 0.94, true)
        end
        GameTooltip:Show()
        return
    end
    if f.boss then
        GameTooltip:AddLine("A boss: far tougher than its card in your set, and it fights your whole party alone. Its tricks come by chance.", 0.86, 0.89, 0.94, true)
        suitLines()
        local a = AR.Bank()
        local wins = a and f.id and a.beaten[f.id]
        if wins then GameTooltip:AddLine("Beaten " .. wins .. (wins == 1 and " time." or " times."), GREEN[1], GREEN[2], GREEN[3]) end
    elseif card then
        local q, tier = AR.TierOf(card)
        local tc = AR.TierColor(q)
        GameTooltip:AddLine(tier.word, tc[1], tc[2], tc[3])
        if str(card.z) then GameTooltip:AddLine("The signature card of " .. card.z .. ": earned by exploring all of it. It can't be given up.", GOLD[1], GOLD[2], GOLD[3], true) end
        -- (A CARD OF YOURS SAYS LITTLE HERE SINCE 0.1.968: its page has the
        -- rest, see PAGE_W. Kept: what you pick a party by.)
        suitLines()
        local lv = f.clv or 1
        GameTooltip:AddDoubleLine("Card level", tostring(lv), 0.6, 0.6, 0.65, 0.86, 0.89, 0.94)
        local pips = AR.Pips(card)
        GameTooltip:AddDoubleLine("Vigor", pips .. " of " .. AR.STAMINA, 0.6, 0.6, 0.65, 0.86, 0.89, 0.94)
        if pips <= 0 then
            GameTooltip:AddLine("Spent. It can't fight until it has rested.", RED[1], RED[2], RED[3], true)
        end
    end
    GameTooltip:AddDoubleLine("Attack", tostring(f.atk), 0.6, 0.6, 0.65, 0.86, 0.89, 0.94)
    GameTooltip:AddDoubleLine("Health", tostring(f.hp), 0.6, 0.6, 0.65, 0.86, 0.89, 0.94)
    local owed = (not f.boss and card) and AR.Owed(card) or 0
    if owed > 0 then
        GameTooltip:AddLine(owed .. (owed == 1 and " point" or " points") .. " to place, earned by levelling.", GOLD[1], GOLD[2], GOLD[3], true)
    end
    if f.boss then
        GameTooltip:AddLine("In a fight every blow lands harder than on the card, so it is over in a few rounds.", 0.6, 0.6, 0.65, true)
        GameTooltip:AddLine("It strikes twice a round. Its plain blows land on your front row.", 0.6, 0.6, 0.65, true)
        for _, k in ipairs(AR.Tricks(f)) do
            GameTooltip:AddLine(" ")
            GameTooltip:AddLine(k[2], GOLD[1], GOLD[2], GOLD[3])
            GameTooltip:AddLine(k[4], 0.86, 0.89, 0.94, true)
        end
    else
        local names = {}
        for _, d in ipairs(AR.Abilities(f)) do names[#names + 1] = AR.ABIL[d].word end
        if #names > 0 then GameTooltip:AddLine(table.concat(names, ", "), GOLD[1], GOLD[2], GOLD[3], true) end
        if AR.Reach(f) then GameTooltip:AddLine("Reach: it fights from the back row at full strength.", 0.6, 0.6, 0.65, true) end
        if not c.tile then GameTooltip:AddLine(AR.RowWords(f), 0.86, 0.89, 0.94, true) end
        if c.tile and card then
            GameTooltip:AddLine(" ")
            GameTooltip:AddLine(card.z and "Click for its page." or "Click for its page, where it can be spent on a card of your party.", 0.6, 0.6, 0.65, true)
            if c.seated then GameTooltip:AddLine("Right-click to take it out of the party.", 0.6, 0.6, 0.65, true)
            elseif AR.Pips(card) > 0 then GameTooltip:AddLine("Right-click, or drag it onto the board, to put it in the party.", 0.6, 0.6, 0.65, true) end
            if c.dup then GameTooltip:AddLine("You have another of these: spent on that one it gives its xp too, or it can be offered for luck.", GOLD[1], GOLD[2], GOLD[3], true) end
        elseif not c.tile then
            GameTooltip:AddLine(" ")
            GameTooltip:AddLine("Click for its rules and its page. Right-click to take it out of the party, or drag it to another place.", 0.6, 0.6, 0.65, true)
        end
    end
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
    local enemy = f.boss or f.foe
    local who = (f.boss and "b" or (f.foe and "f" or "c")) .. tostring(f.u or f.id)
    c.f, c.card = f, f.card
    c:Show()
    c:SetAlpha(1)
    c.dx, c.dy, c.downAt = 0, 0, nil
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
    c.name:SetText(f.name)
    c.badge:SetText(f.boss and "BOSS" or ("Lv " .. (f.foe and f.lvl or f.clv or 1)))
    if f.pc then
        local word = f.cls and (f.cls:sub(1, 1) .. f.cls:sub(2):lower()) or "Adventurer"
        c.kind:SetText("Player · " .. word)
    elseif f.folk then
        c.kind:SetText((f.t or "Friend") .. " · Friendly")
    else
        c.kind:SetText((f.t or "Creature") .. (f.f and (" · " .. f.f) or ""))
    end
    local rw = AR.RANK_WORD[f.rank or ""]
    -- (a boss is its creature as it is in the world, and says that level;
    -- a card of yours has one level, its own, in the badge: 0.1.966)
    c.level:SetText(f.boss and ("Lv " .. f.lvl .. (rw and ("  " .. hex(GOLD) .. rw .. "|r") or "")) or (rw and (hex(GOLD) .. rw .. "|r") or ""))
    local lines
    if enemy then
        lines = {}
        for n, k in ipairs(AR.Tricks(f)) do
            if n <= 3 then lines[#lines + 1] = hex(GOLD) .. k[2] .. "|r  " .. k[3] end
        end
    else
        lines = AR.RuleLines(f)
    end
    local quote = AR.Quote(f.id)
    if #lines == 0 and not quote then lines[1] = hex(T.textDim) .. (enemy and "No tricks. It just hits." or "No rules. It just strikes.") .. "|r" end
    c.rules:SetText(table.concat(lines, "\n"))
    c.quote:SetText(quote and #lines <= 2 and ("\"" .. quote .. "\"") or "")
    -- (the foot: a card's tier, in its colour. A boss has nothing there: its
    -- place on the ladder is on the line under its card, and a second number
    -- beside it, its number in the book, read as a mistake.)
    c.num:SetText(q and (hex(rim) .. AR.TIERS[q].word .. "|r") or "")
    c.stats:SetText(f.atk .. " / " .. f.hp)
    setHealth(c, f.hp)
    setPips(c.pips, not enemy and f.card and AR.Pips(f.card) or nil)
    setSuit(c.suit, f.suit, c.free and 0 or suitSign(f))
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
                c.model.people = AR.People(f)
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
    -- (its picture's camera is written down while it is shown: AR.CamNote)
    if f.card.model then f.card.model.rec, f.card.model.tag = true, "find" end
    -- (under the card and moving with it: its tier, and what kind of find)
    f.tier = text(f.card, 14, true)
    f.tier:SetPoint("TOP", f.card, "BOTTOM", 0, -8)
    f.say = text(f.card, 10, false, T.textDim)
    f.say:SetPoint("TOP", f.tier, "BOTTOM", 0, -3)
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
    local x, y, k, a, phase = AR.FanPose(plan, t, sw, sh)
    if not x then return AR.FanNext() end
    f.phase = phase
    local c = f.card
    -- (nothing here unless the screen's size changed under the show)
    fanPut(f, x, y, k)
    c:SetAlpha(a)
    if c.model and (f.camPhase ~= phase or t - (f.camAt or 0) >= AR.CAM_STEP) then
        f.camPhase, f.camAt = phase, t
        AR.CamNote(c.model, phase .. string.format(" t %.2f k %.2f", t, k))
    end
    local L = f.lights
    L:ClearAllPoints()
    L:SetPoint("CENTER", UIParent, "CENTER", x, y)
    L:SetAlpha(a)
    local col, H = f.col, CH * k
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
        local fighter = AR.OfCard(e.card, AR.BookScale())
        if fighter then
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
            local q, tier = AR.TierOf(e.card)
            f.plan, f.t, f.col, f.entry = AR.FanPlan(q), 0, AR.TierColor(q), e
            if #AR.fanQueue > 0 then AR.FanCut(f.plan, 0) end
            f.camPhase, f.camAt = nil, 0
            -- (its place and size first, its creature after: see fanPut)
            local sw, sh = fanScreen()
            local x, y, k = AR.FanPose(f.plan, 0, sw, sh)
            if x then fanPut(f, x, y, k) end
            fillCard(f.card, fighter)
            f.tier:SetText(q >= 4 and tier.word:upper() or tier.word)
            f.tier:SetTextColor(f.col[1], f.col[2], f.col[3])
            f.say:SetText(e.lucky and "A lucky find" or (str(e.card.z) and "Signature card" or "New card"))
            f:Show()
            fanNote("shown: " .. tier.word)
            AR.FanStep(0)
            return true
        end
        fanNote("not shown: the bestiary does not know it")
        e = table.remove(AR.fanQueue, 1)
    end
    if fan then fan:Hide() end
    return false
end
-- Every card's picture on the board and in the show framed anew (the way
-- was changed). Returns how many.
-- (`anew`: every card's creature asked for again, which is what gives a
-- picture the game's own camera back; one whose camera is ours always is)
function AR.Reframe(anew)
    local n = 0
    local function one(m)
        if not m then return end
        if (anew or m.mir) and plain(m.wants) then
            pcall(m.ClearModel, m)
            askModel(m, m.wants, 1)
            n = n + 1
        elseif AR.Framing(m) then n = n + 1 end
    end
    for _, c in ipairs(cards) do one(c.model) end
    if fan and fan.card then one(fan.card.model) end
    return n
end
-- THE FRAMING SHEET (0.1.987; /men arena camtest; to go once a framing
-- is chosen). The three picture trials (dist/ARENA.md) settled what cut a
-- found card's head: its frame scaled after the asking. What is left is
-- taste, and two tries at it missed: the portrait camera drawn back 1.7
-- times (0.1.977 to 0.1.985) is right for people and throws a murloc, a
-- gnoll and a snake out of the picture; 0.6 (0.1.976, 0.1.986) shows them
-- all, people from the head to the knee with the head at the top edge:
-- "still a bit off i think". So the player picks from a sheet: their own
-- cards down the side (the party's first, then the deck's newest, one of
-- each creature), AR.SHEET.ways across, every picture the size of a
-- card's and standing still. `face`: how far the model is turned.
AR.SHEET = { w = 168, h = 116, gapX = 14, gapY = 22, top = 78, foot = 24, rows = 8,
    ways = {
        { key = "A", say = "people on cards now", zoom = 0.6, back = 1.25, face = 0.45 },
        { key = "B", say = "creatures on cards now", zoom = 1, back = 2.2, face = 0 },
        { key = "C", say = "creatures, mirrored", zoom = 1, back = 2.2, face = 0, mirror = true },
    } }
-- The cards the sheet shows, in order: { card, fighter } each, AR.SHEET.rows
-- at most, no creature twice, no player's card (it has no figure). First
-- the cards with `who` in their name (a word typed after the command), then
-- the party's, then the deck's newest of a KIND of creature not yet shown
-- (so a beast stands beside the people: a framing has to suit both), then
-- the deck's newest.
function AR.SheetCards(a, most, who)
    local out, had, kinds = {}, {}, {}
    if type(a) ~= "table" then return out end
    local deck = type(a.deck) == "table" and a.deck or {}
    local function take(card, want)
        if #out >= (most or AR.SHEET.rows) or type(card) ~= "table" or not plain(card.id) or had[card.id] then return end
        local f = AR.OfCard(card, AR.BookScale())
        if not f or f.pc then return end
        if want == "name" and not tostring(f.name):lower():find(who, 1, true) then return end
        if want == "kind" and kinds[f.t or "?"] then return end
        had[card.id], kinds[f.t or "?"] = true, true
        out[#out + 1] = { card = card, fighter = f }
    end
    who = type(who) == "string" and who ~= "" and who:lower() or nil
    if who then for i = #deck, 1, -1 do take(deck[i], "name") end end
    for _, u in ipairs(type(a.party) == "table" and a.party or {}) do take(AR.Find(a, u)) end
    for i = #deck, 1, -1 do take(deck[i], "kind") end
    for i = #deck, 1, -1 do take(deck[i]) end
    return out
end
local trial
local function buildSheet()
    local Sh = AR.SHEET
    local root = CreateFrame("Frame", "MeniscusArenaTrial", UIParent)
    root:SetAllPoints(UIParent)
    root:SetFrameStrata("FULLSCREEN_DIALOG")
    root:Hide()
    local dark = root:CreateTexture(nil, "BACKGROUND")
    dark:SetAllPoints(root)
    dark:SetColorTexture(0, 0, 0, 0.88)
    root.title = text(root, 13, true)
    root.title:SetPoint("TOP", root, "TOP", 0, -20)
    root.title:SetText("A and B are how cards are framed now. If C shows creatures looking right, /men arena mirror puts it on your cards. Click anywhere to close.")
    local n = #Sh.ways
    local wide = n * Sh.w + (n - 1) * Sh.gapX
    root.heads, root.names, root.cells = {}, {}, {}
    for col, way in ipairs(Sh.ways) do
        local h = text(root, 11, true)
        h:SetPoint("BOTTOM", root, "TOP", -wide / 2 + Sh.w / 2 + (col - 1) * (Sh.w + Sh.gapX), -(Sh.top - 6))
        h:SetText(way.key .. "   " .. way.say)
        root.heads[col] = h
    end
    for row = 1, Sh.rows do
        root.cells[row] = {}
        local y = -(Sh.top + (row - 1) * (Sh.h + Sh.gapY))
        for col, way in ipairs(Sh.ways) do
            local cell = CreateFrame("Frame", nil, root)
            cell:SetSize(Sh.w, Sh.h)
            cell:SetPoint("TOP", root, "TOP", -wide / 2 + Sh.w / 2 + (col - 1) * (Sh.w + Sh.gapX), y)
            ns.RoundedRect(cell, -6, 0, 6, 0.1, 0.1, 0.12, 1)
            local clip = CreateFrame("Frame", nil, cell)
            clip:SetPoint("TOPLEFT", 2, -2)
            clip:SetPoint("BOTTOMRIGHT", -2, 2)
            clip:SetClipsChildren(true)
            local m = CreateFrame("PlayerModel", nil, clip)
            m:SetAllPoints(clip)
            m.where, m.tag = "trial", way.key .. row
            m.raw = { zoom = way.zoom, back = way.back, face = way.face, mirror = way.mirror }
            m.rec = true
            pcall(m.SetScript, m, "OnModelLoaded", AR.Arrived)
            cell.model, cell.way = m, way
            root.cells[row][col] = cell
        end
        local name = text(root, 10, false, T.textDim)
        name:SetPoint("TOPLEFT", root.cells[row][1], "BOTTOMLEFT", 2, -4)
        root.names[row] = name
    end
    root:EnableMouse(true)
    root:SetScript("OnMouseDown", function(self) self:Hide() end)
    root:SetScript("OnHide", function(self)
        for _, line in ipairs(self.cells) do
            for _, cell in ipairs(line) do
                cell.model.wants = nil
                pcall(cell.model.ClearModel, cell.model)
            end
        end
    end)
    return root
end
-- The sheet shown for `list` (AR.SheetCards). True when it is up.
function AR.Sheet(list)
    if type(list) ~= "table" or #list == 0 or AR.trialDead then return false end
    if not trial then
        local ok, got = pcall(buildSheet)
        if not ok or not got then
            AR.trialDead = true
            if MinimalUIDB then MinimalUIDB.arenacamfail = tostring(got) end
            return false
        end
        trial = got
        AR.TrialFrame = got
    end
    local Sh, root = AR.SHEET, trial
    -- (as many lines as the screen is high)
    local _, sh = fanScreen()
    local fit = max(1, min(Sh.rows, floor((sh - Sh.top - Sh.foot) / (Sh.h + Sh.gapY))))
    root:Show()
    for row, line in ipairs(root.cells) do
        local e = row <= fit and list[row] or nil
        root.names[row]:SetText(e and tostring(e.fighter.name) or "")
        for _, cell in ipairs(line) do
            local m = cell.model
            if e then
                cell:Show()
                m.wants = e.card.id
                m.tag = cell.way.key .. row .. " " .. tostring(e.card.id)
                pcall(m.ClearModel, m)
                askModel(m, e.card.id, 1)
            else
                m.wants = nil
                cell:Hide()
            end
        end
    end
    return true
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
-- The fighter number `i` of the fight on the table: the party's cards are
-- the first AR.PARTY, the boss's the one after them.
local function cardOf(i)
    local j = i - #S.party
    if j >= 1 then return cards[AR.PARTY + 1 + ((S.boss and S.boss.list) and j or 0)] end
    return cards[i]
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
    b.suit = makeSuit(b, 11, "LEFT", 24, 0, false, false)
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
    b.tile = true
    -- (the left button opens its page; the right one puts it in the party
    -- or takes it out; held and dragged, it is carried to a seat)
    if b.RegisterForClicks then pcall(b.RegisterForClicks, b, "LeftButtonUp", "RightButtonUp") end
    if b.RegisterForDrag then pcall(b.RegisterForDrag, b, "LeftButton") end
    b:SetScript("OnClick", function(self, button)
        if not self.card then return end
        if button == "RightButton" then AR:Toggle(self.card) else AR:Pin(self.card) end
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
    b.fill(v, v, v + 0.01, 1)
    b.edge(T.accent[1], T.accent[2], T.accent[3], b.seated and 0.9 or 0)
    local g = b.seated and T.accent or (b.over and T.text or T.textDim)
    for _, d in ipairs(b.grip.dots) do d:SetVertexColor(g[1], g[2], g[3], (b.seated or b.over) and 1 or 0.55) end
end
-- The wheel over the list: three rows a notch.
function AR:Scroll(delta)
    S.top = (S.top or 0) - (delta or 0) * 3
    self:Refresh()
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
    row.act:SetPoint("TOPRIGHT", win, "TOPLEFT", RULES_X + RULES_W, y)
    return row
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
    if f.row ~= "back" then return "In front: your cards strike the one of the front row with the least health left." end
    return "Behind: only a spell reaches it while one of its pack stands in front."
        .. (AR.Reach(f) and "" or " From there its blows land three tenths softer.")
end
function AR.RowWords(f)
    if type(f) ~= "table" then return "" end
    if f.row ~= "back" then return "Front row: the boss's blows land here." end
    return "Back row: out of reach of the boss's plain blows while the front row stands."
        .. (AR.Reach(f) and "" or " It has no reach: from here its own blows land three tenths softer.")
end
-- The setup as it stands: the party's fighters, the boss, the forecast.
function AR.Setup(a)
    AR.scale = AR.scale or AR.BookScale()
    AR.ladder = AR.ladder or AR.Ladder()
    local given = AR.Starter(a, AR.ladder)
    if given > 0 then ns:Print("Your first " .. given .. (given == 1 and " card is" or " cards are") .. " in the deck: the weakest creatures you have met.") end
    S.cards, S.party = AR.Party(a, AR.scale)
    AR.spots = AR.Spots(S.party)
    AR.packs = AR.packs or AR.Packs(AR.ladder)
    -- (bosses, or packs where those are chosen and the book can field one)
    S.mode = (a.foe == "pack" and #AR.packs > 0) and "pack" or "boss"
    if S.mode == "pack" then
        S.rung = AR.PackRungOf(a, AR.packs)
        S.boss = AR.packs[S.rung]
    else
        S.rung = AR.RungOf(a, AR.ladder)
        S.boss = S.rung and AR.Boss(AR.ladder[S.rung]) or nil
    end
    AR.foeSpots = AR.Spots(S.boss and S.boss.list or nil)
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
    local words = lv >= AR.CapOf(card) and ("Level " .. lv) or ("Level " .. lv .. " · " .. (card.xp or 0) .. "/" .. AR.Need(lv))
    local owed = AR.Owed(card)
    if owed > 0 then words = words .. " · " .. hex(GOLD) .. owed .. " to place|r" end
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
                if c.model then c.model.wants = nil end
            end
        end
        -- (no place is drawn that nobody stands at: an outline shows only
        -- while a card is carried, AR.DragPaint)
        local bc = cards[AR.PARTY + 1]
        local pack = S.boss and S.boss.list
        -- (a pack: its cards in the boss's place, its name in the side's
        -- heading and its place among the packs under its cards)
        for j = 1, AR.PACK_MAX do
            local c, f = cards[AR.PARTY + 1 + j], pack and pack[j]
            if f then
                c.lift = 0
                fillCard(c, f)
            else
                c:Hide()
                c.f, c.who = nil, nil
                if c.model then c.model.wants = nil end
            end
            c.under:SetText("")
        end
        win.bossSide.label:SetText(pack and S.boss.name:upper() or "THE BOSS")
        local packWins = pack and a.packs[S.boss.key]
        win.packLine:SetText(pack and ("Pack " .. S.rung .. " of " .. #AR.packs .. (packWins and (" · beaten " .. packWins) or "")) or "")
        if S.boss and not pack then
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
            local fit = 0
            for _, card in ipairs(a.deck) do if AR.Pips(card) > 0 then fit = fit + 1 end end
            win.line:SetText((#a.deck > 0 and fit == 0) and "Your cards are spent. Their vigor comes back while you rest at an inn or in a city."
                or "Drag up to five cards from your deck onto the board: the front row takes the boss's blows, the back row is out of their reach. A fight costs each a pip of vigor.")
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
        win.partySide.note:SetText(S.boss and (#S.party .. " of " .. AR.PARTY) or "")
    end
    win.empty:SetShown(ready and not S.boss)
    win.vs:SetShown(S.boss ~= nil)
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
            local won = str(card.z) and true or false
            b.dup, b.dupOf = others > 0 and not won, others > 0 and won
            b.earned:SetShown(won)
            -- (a tier above the lowest names the card in its colour; a card
            -- of the party has its row ringed and its grip in the accent;
            -- a spent one is dim)
            local q = AR.TierOf(card)
            local tc = AR.TierColor(q)
            local pips = AR.Pips(card)
            b.name:SetText(card.n or (f and f.name) or "?")
            local nc = q > 1 and tc or T.text
            b.name:SetTextColor(nc[1], nc[2], nc[3])
            -- (points waiting to be placed: the level in gold with a plus)
            b.lvl:SetText(f and (AR.Owed(card) > 0 and (hex(GOLD) .. "Lv " .. (f.clv or 1) .. "+|r") or ("Lv " .. (f.clv or 1))) or "")
            b.sub:SetText(f and (f.atk .. " / " .. f.hp) or "unknown")
            b:SetAlpha(pips <= 0 and 0.5 or 1)
            setPips(b.pips, pips)
            setSuit(b.suit, f and f.suit or nil, suitSign(f))
            AR.RowPaint(b)
        else
            b.f, b.dup, b.dupOf, b.seated = nil, nil, nil, nil
        end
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
        .. (a.luck > 0 and ("  " .. hex(GOLD) .. a.luck .. (a.luck == 1 and " lucky find" or " lucky finds") .. " left.|r") or ""))
    local explorer = AR.FeatLine(a)
    win.feats:SetText(explorer)
    win.featsHit:SetShown(explorer ~= "")
    win.shell:SetSubtitle(a.fights == 0 and "Build a party from your deck and take on a boss."
        or (a.won .. " of " .. a.fights .. (a.fights == 1 and " fight won · " or " fights won · ") .. count(a.beaten) .. " of " .. #(AR.ladder or {}) .. " bosses beaten"))
    -- the rules of the seat picked
    local card, f = picked()
    win.rulesLabel:SetText(card and ("RULES  " .. hex(T.text) .. f.name .. "|r") or "RULES")
    local slots = card and AR.SlotsOf(card) or 0
    win.rulesHint:SetText(card and ("The first rule that fits is used each turn. Else it strikes." .. (slots < AR.SLOTS and " A higher tier has more rules." or ""))
        or (ready and #(S.party or {}) > 0 and "Click a card of your party to set what it does, and when." or ""))
    for i, row in ipairs(rows) do
        -- (as many rows as the card's tier has rules)
        local shown = card ~= nil and i <= slots
        row.num:SetShown(shown)
        row.when:SetShown(shown)
        row.act:SetShown(shown)
        if shown then
            if row.when.Refresh then row.when:Refresh() end
            if row.act.Refresh then row.act:Refresh() end
        end
    end
    -- the footer
    local canStep = ready and S.boss ~= nil
    -- (the hint stands left of the Clear pill while that is there)
    local canClear = ready and #(S.party or {}) > 0
    if win.clearUp ~= canClear then
        win.clearUp = canClear
        win.clear:SetShown(canClear)
        win.bossLabel:ClearAllPoints()
        win.bossLabel:SetPoint("RIGHT", canClear and win.clear or win.go, "LEFT", -14, 0)
    end
    win.weaker:SetShown(canStep)
    win.stronger:SetShown(canStep)
    win.bossLabel:SetShown(canStep)
    win.foes:SetShown(canStep)
    if win.foes.Refresh then win.foes:Refresh() end
    win.go:SetShown(S.boss ~= nil)
    win.go:SetLabel(ready and "Fight!" or (fighting and "Skip" or "Continue"))
    win.go:SetEnabled(not ready or #(S.party or {}) > 0)
    win.go:Repaint()
end

-- THE BOARD CLEARED (0.1.977). The player: "let's also add a "clear
-- board" option to quickly clear it all". Every card of the party back in
-- the deck, at once; a pill in the window's foot, left of Fight (Claude's
-- place for it: the foot is where the window's actions are), shown while
-- a party stands and no fight is on. True when something was cleared.
function AR:Clear()
    local a = AR.Bank()
    if not a or not win or S.state ~= "ready" then return false end
    local n = #a.party
    if n == 0 then return false end
    for i = n, 1, -1 do a.party[i] = nil end
    for u in pairs(a.back) do a.back[u] = nil end
    S.sel = nil
    self:Refresh()
    AR.Sound("unseat")
    win.line:SetText("The board is cleared: " .. n .. (n == 1 and " card is" or " cards are") .. " back in your deck.")
    win.line:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
    return true
end
-- A card right-clicked (in the deck, or on the table): into the party or
-- out of it.
function AR:Toggle(card)
    local a = AR.Bank()
    if not a or S.state ~= "ready" or not card then return end
    local how, why = AR.Seat(a, card.u)
    S.sel = nil
    self:Refresh()
    AR.Sound(how == "in" and "seat" or (how == "out" and "unseat" or "no"))
    if how == "in" and win then
        win.line:SetText((card.n or "That card") .. " stands in the " .. AR.RowOf(a, card.u) .. " row. Drag it to change its place.")
        win.line:SetTextColor(T.textDim[1], T.textDim[2], T.textDim[3])
    end
    if not how and win then
        win.line:SetText(why == "spent" and ((card.n or "That card") .. " is spent. Its vigor comes back while you rest at an inn or in a city.")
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
    local ok, over = pcall(win.deckSide.IsMouseOver, win.deckSide)
    if ok and over then return "deck" end
end
-- The board while a card is carried. Over a row, the board shows what
-- letting go there would give (AR.Peek): the row's cards make room, a card
-- of the party stands where it would, and for a card from the deck an
-- OUTLINE marks the place it would take ("Drop it here"), or a wash lies on
-- the card it would send away. A row with nobody in it that could take the
-- card shows a dim outline at its middle, so there is somewhere to aim
-- (Claude's, unasked; at rest no empty place is ever drawn). Drawn anew
-- only when the row or the turn under the mouse changes.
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
end
-- The small card that follows the mouse.
function AR.GhostFill(card)
    local g = win and win.ghost
    if not g then return end
    local f = AR.OfCard(card, AR.scale or 1)
    local tc = AR.TierColor((AR.TierOf(card)))
    g.edge(tc[1], tc[2], tc[3], 0.9)
    g.name:SetText(card.n or (f and f.name) or "?")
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
    local name = card.n or "That card"
    local how, why, words
    if at == "deck" then
        if not seat then return end -- (from the list onto the list)
        how = AR.Unseat(a, card.u)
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
    S.sel = nil
    self:Refresh()
    AR.Sound(how == "out" and "unseat" or (how and "seat" or "no"))
    if not how then
        words = why == "spent" and (name .. " is spent. Its vigor comes back while you rest at an inn or in a city.")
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
    local o = { f = f, card = card, name = card.n or f.name, q = q, tier = tier.word, lv = lv, pips = AR.Pips(card), owed = AR.Owed(card),
        level = top and ("Level " .. lv .. ", the highest for " .. tier.word) or ("Level " .. lv),
        xp = top and "" or (xp .. " of " .. need .. " xp"), share = top and 1 or max(0, min(1, xp / need)),
        stats = AR.StatLines(f, card), tierTip = AR.TierTip(card), abil = {}, notes = {} }
    local parts = { tier.word, f.pc and "Player" or (f.folk and ((f.t or "Friend") .. ", friendly") or (f.t or "Creature")) }
    if AR.RANK_WORD[f.rank or ""] then parts[#parts + 1] = AR.RANK_WORD[f.rank] end
    if AR.SUIT[f.suit or ""] then parts[#parts + 1] = AR.SUIT[f.suit].word end
    o.kind = table.concat(parts, " · ")
    local function note(words, col) o.notes[#o.notes + 1] = { words, col } end
    if str(card.z) then note("The signature card of " .. card.z .. ": earned by exploring all of it. It can't be given up.", GOLD) end
    if S.boss then
        local sign, words = AR.Stands(f.suit, S.boss.suit), AR.EdgeWords(f.suit, S.boss.suit, S.boss.name)
        if words then note(words, sign > 0 and GREEN or RED) end
    end
    note(AR.Reach(f) and "Reach: it fights from the back row at full strength." or "No reach: from the back row its blows land three tenths softer.", T.textDim)
    if o.pips <= 0 then note("Spent. It can't fight until it has rested.", RED) end
    if o.pips < AR.STAMINA then note("Vigor comes back while you rest at an inn or in a city: the next after " .. AR.Span(AR.RestLeft(card)) .. " of rest.", T.textDim) end
    if card.w then note("Bosses beaten: " .. card.w .. ".", T.textDim) end
    if not card.z then
        local gives = {}
        for _, key in ipairs(AR.Gives(f)) do gives[#gives + 1] = AR.STAT[key].word end
        local n = AR.Worth(card)
        note("Spent on a card of your party it gives " .. n .. (n == 1 and " point of " or " points of ") .. table.concat(gives, " or ") .. ".", T.textDim)
    end
    for _, d in ipairs(AR.Abilities(f)) do o.abil[#o.abil + 1] = { AR.ABIL[d].word, AR.ABIL[d].long } end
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
    p.owed:SetText(o.owed > 0 and (o.owed .. " to place") or "")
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
        end
    end
    local ab = {}
    for i, x in ipairs(o.abil) do ab[i] = hex(GOLD) .. x[1] .. "|r  " .. x[2] end
    p.abil:SetText(#ab > 0 and table.concat(ab, "\n\n") or "No abilities. It just strikes.")
    local notes = {}
    for i, n in ipairs(o.notes) do notes[i] = hex(n[2]) .. n[1] .. "|r" end
    p.notes:SetText(table.concat(notes, "\n"))
    -- (its foot: a card of the party is taken out there, another put in;
    -- an earned card is never spent)
    local seated = false
    for _, u in ipairs(a.party) do if u == card.u then seated = true end end
    p.seat:SetLabel(seated and "Take out of the party" or "Put in the party")
    p.spend:SetShown(not card.z)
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
-- menu (the addon's one menu, opened upward from the page's foot): each
-- card of the party, or the one whose rules are shown alone; luck, for a
-- card there is another of. (Until 0.1.970 a row's right click opened
-- it; that click puts a card in the party now.)
function AR:SpendMenu(card, owner)
    local a = AR.Bank()
    if not a or not win or S.state ~= "ready" or type(card) ~= "table" or AR.Find(a, card.u) ~= card then return end
    local only = S.sel and a.party[S.sel] or nil
    if only == card.u then only = nil end
    local opts = AR.SpendChoices(a, card, only, AR.scale or 1)
    if #opts == 0 or type(ns.OpenMenu) ~= "function" then
        win.line:SetText(card.z and "An earned card can't be given up. Other cards can be spent on it."
            or "A card is spent on a card of your party. Put the one you want to grow in the party first, then spend this one from its page.")
        win.line:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
        AR.Sound("no")
        return
    end
    ns.OpenMenu(owner, opts, nil, function(key) AR:Spending(card, key) end, 300, false, true)
end
-- A line of that menu picked: the card is given up, and it is said what
-- for.
function AR:Spending(card, key)
    local a = AR.Bank()
    if not a or not win or S.state ~= "ready" or type(card) ~= "table" or AR.Find(a, card.u) ~= card then return end
    local name = card.n or "The card"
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
        words = name .. " is offered up. Your next " .. a.luck .. (a.luck == 1 and " find rolls" or " finds roll") .. " for a tier twice and keep the better."
        sound = "fold"
    else
        local stat, u = tostring(key):match("^(%a+):(%d+)$")
        local into, rose, got, xp = AR.Pay(a, card.u, tonumber(u), stat, AR.scale or 1)
        if not into then return end
        words = name .. " is spent on " .. (into.n or "that card") .. ": " .. got .. (got == 1 and " point" or " points")
            .. (got == AR.Worth(card) and (" of " .. AR.STAT[stat].word) or (", " .. AR.STAT[stat].word .. " and what had been spent on it"))
            .. (xp > 0 and (", and " .. xp .. " xp") or "") .. (rose > 0 and (". It rose " .. rose .. (rose == 1 and " level." or " levels.")) or ".")
        sound = rose > 0 and "level" or "fold"
    end
    S.sel = nil
    self:Refresh()
    win.line:SetText(words)
    win.line:SetTextColor(GREEN[1], GREEN[2], GREEN[3])
    AR.Sound(sound)
end
-- A card on the table clicked: its rules are shown (again: put away).
function AR:Pick(i)
    if S.state ~= "ready" or i > AR.PARTY or not (S.party and S.party[i]) then return end
    S.sel = S.sel ~= i and i or nil
    -- (its page comes with its rules; put away, the page stays)
    local card = S.sel and S.cards and S.cards[i]
    if card then S.pin = card.u end
    self:Refresh()
    AR.Sound("pick")
end
-- Another boss: `d` rungs up or down the ladder.
function AR:Rung(d)
    local a = AR.Bank()
    if not a or S.state ~= "ready" or not (AR.ladder and S.rung) then return end
    local pack = S.mode == "pack" and AR.packs
    local at = max(1, min(#(pack or AR.ladder), S.rung + d))
    local moved = at ~= S.rung
    if pack then a.pack = pack[at].key else a.boss = AR.ladder[at].id end
    self:Refresh()
    AR.Sound(moved and "boss" or "no")
end
-- Bosses or packs (`what`: "pack", else bosses). Nothing changes where the
-- book can field no pack, which is said.
AR.FOES = { { key = "boss", label = "Bosses" }, { key = "pack", label = "Packs" } }
function AR:Foe(what)
    local a = AR.Bank()
    if not a or S.state ~= "ready" then return end
    if what == "pack" and #(AR.packs or {}) == 0 then
        if win then
            win.line:SetText("Your bestiary has no creatures yet that roam in a pack.")
            win.line:SetTextColor(GOLD[1], GOLD[2], GOLD[3])
        end
        AR.Sound("no")
        return
    end
    local was = S.mode
    a.foe = what == "pack" and "pack" or nil
    self:Refresh()
    AR.Sound(was ~= S.mode and "boss" or "no")
end
-- The fight is worked out and settled at once; what follows is the showing.
function AR:Fight()
    local a = AR.Bank()
    if S.state ~= "ready" or not (a and S.boss and S.party and #S.party > 0) then return end
    S.result = AR.Battle(S.party, S.boss, AR.Rng(AR.Seed()), true)
    S.xp, S.rose, S.spent = AR.Settle(a, S.cards, S.boss, S.result, S.cast and S.cast.win or 0.5)
    S.state, S.at, S.clock, S.sel = "fight", 1, 0, nil
    S.step = AR.StepTime(#S.result.events)
    S.all = {}
    for i, f in ipairs(S.party) do S.all[i] = f end
    for _, f in ipairs(AR.FoesOf(S.boss)) do S.all[#S.all + 1] = f end
    win.packLine:SetText("")
    for i = 1, #cards do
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
        float(D, "-" .. e.dmg .. ((e.s or 0) > 0 and "!" or ""), e.k == "spell" and { 0.62, 0.78, 0.96 } or { 1, 1, 1 })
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
        D.under:SetText(e.t > #S.party and "BEATEN" or "FALLEN")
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
        if e.k == "down" and e.t <= #S.party then key = "fall" end
        if key then AR.Sound(key) end
    end
end
-- The fight is over on the table: who stands, who is gone, what was earned.
function AR:Finish()
    local res = S.result
    S.state = "over"
    local lost, tired = {}, {}
    for i, f in ipairs(S.party) do
        local c = cards[i]
        -- (what the fight cost is on the card now)
        setPips(c.pips, S.cards[i] and AR.Pips(S.cards[i]) or nil)
        -- (a card that fell in a WON fight earned with the rest and paid
        -- AR.FALL pips; in a lost one it is spent)
        if not (res.fell[i] and not res.won) and S.spent and S.spent[i] then tired[#tired + 1] = f.name end
        if res.fell[i] and not res.won then
            lost[#lost + 1] = f.name
        elseif res.fell[i] then
            local rose = S.rose and S.rose[i] or 0
            c.under:SetText(rose > 0 and "FELL · LEVEL UP" or ("FELL · +" .. S.xp .. " xp"))
            c.under:SetTextColor((rose > 0 and GOLD or RED)[1], (rose > 0 and GOLD or RED)[2], (rose > 0 and GOLD or RED)[3])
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
    local who = S.boss.list and ("The " .. S.boss.name) or S.boss.name
    local gone = (#lost > 0 and (" Fallen and spent: " .. table.concat(lost, ", ") .. ".") or "")
        .. (#tired > 0 and (" Out of vigor: " .. table.concat(tired, ", ") .. ".") or "")
    if res.out == "win" then
        win.line:SetText(who .. " is beaten! " .. S.xp .. " xp to each card that stayed in the fight." .. gone)
        win.line:SetTextColor(GREEN[1], GREEN[2], GREEN[3])
    elseif res.out == "loss" then
        win.line:SetText(who .. " wins." .. gone)
        win.line:SetTextColor(RED[1], RED[2], RED[3])
    else
        win.line:SetText("Time is called with " .. (S.boss.list and ("the " .. S.boss.name) or S.boss.name) .. " still standing. Nothing earned." .. gone)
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
                    if fs.t >= 0.8 then
                        fs:Hide()
                    else
                        fs:ClearAllPoints()
                        fs:SetPoint("CENTER", c.over, "CENTER", fs.x, 6 + fs.t * 44)
                        fs:SetAlpha(fs.t < 0.5 and 1 or max(0, 1 - (fs.t - 0.5) / 0.3))
                    end
                end
            end
            if c.foil and c.rim then
                local k = 0.5 + 0.5 * math.sin(S.now * (c.foilK or 2.2) + i * 1.3)
                c.edge(c.rim[1] + (1 - c.rim[1]) * k * 0.75, c.rim[2] + (0.9 - c.rim[2]) * k * 0.75, c.rim[3] + (0.6 - c.rim[3]) * k * 0.75, 1)
            end
        end
    end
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
    win.deckSide = side(DECK_X, DECK_PW, PANEL_H, "YOUR DECK")
    win.partySide = side(PARTY_X, PARTY_W, PANEL_H, "BACK ROW")
    win.partySide.front = text(win.partySide, 10, true, T.textDim)
    win.partySide.front:SetPoint("TOPLEFT", win.partySide, "TOPLEFT", PAD + PW + COL_GAP + 2, -8)
    win.partySide.front:SetText("FRONT ROW")
    win.bossSide = side(BOSS_X, BOSS_W, BOSS_H, "THE BOSS")
    -- (VS in the room left of the boss, level with its card's middle)
    win.vs = text(win, 22, true, GOLD)
    win.vs:SetPoint("CENTER", win, "TOPLEFT", (PARTY_X + PARTY_W + BOSS_X) / 2, -(TOP + HEAD + BH / 2))
    win.vs:SetText("VS")
    -- (an outline for each row, seen only while a card is carried: the
    -- place it would take; put where it is wanted by AR.DragPaint)
    for _, row in ipairs(ROWS) do
        local seat = CreateFrame("Frame", nil, win)
        local sx, sy = spotAt(row, 1, 1)
        seat.row, seat.idle = row, row == "back" and "Back row" or "Front row"
        seat:SetSize(PW, PH)
        seat:SetFrameLevel(win:GetFrameLevel() + 2)
        seat:SetPoint("TOPLEFT", win, "TOPLEFT", sx, -sy)
        ns.RoundedRect(seat, -8, 0, 11, 0.16, 0.16, 0.18, 1)
        ns.RoundedRect(seat, -7, 1.5, 10, 0.07, 0.07, 0.08, 1)
        seat.wash = ns.RoundedRect(seat, -6, 0, 11, T.accent[1], T.accent[2], T.accent[3], 0)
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
    -- (where a pack stands among the packs: under its cards, where a boss's
    -- place on the ladder is under its card)
    win.packLine = text(win.words, 10, true, T.textDim)
    win.packLine:SetPoint("TOP", win, "TOPLEFT", BOSS_X + PAD + BW / 2, -(TOP + HEAD + BH + 5))
    -- (bosses or packs: a choice among ways, so a dropdown, in the heading
    -- of the boss's side; kept with the deck)
    win.foes = ns.Dropdown(win, {
        options = function() return AR.FOES end,
        get = function() return S.mode == "pack" and "pack" or "boss" end,
        set = function(key) AR:Foe(key) end,
        h = 16, font = 9, minW = 70, menuW = 100,
    })
    win.foes:SetPoint("TOPRIGHT", win, "TOPLEFT", BOSS_X + BOSS_W - PAD, -(TOP + 5))
    win.foes:SetFrameLevel(win:GetFrameLevel() + 3)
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
    win.empty = text(win.words, 12, false, T.textDim)
    win.empty:SetPoint("CENTER", win, "TOPLEFT", RIGHT_X + RIGHT_W / 2, -(TOP + HEAD + BH / 2))
    win.empty:SetText("The arena needs creatures from your bestiary. Go and meet some.")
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
        local BAND_H, ART_H, STATS_H, ABIL_H = 58, 176, 26 + 54 + 4 + 14 + 10, 196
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
        local sb = box(y, STATS_H, "STATS")
        p.owed = text(sb, 9, true, GOLD)
        p.owed:SetPoint("TOPRIGHT", sb, "TOPRIGHT", -10, -8)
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
            r.add = ns.Pill(sb, "+", function() if p.card and r.key then AR:Spending(p.card, "put:" .. r.key) end end, { h = 14, pad = 5, minW = TW, font = 10 })
            r.add:SetPoint("TOP", r, "BOTTOM", 0, -4)
            r.add:Hide()
            r:SetScript("OnEnter", function(self) AR.ShowTip(self, self.tip) end)
            r:SetScript("OnLeave", function() GameTooltip:Hide() end)
            p.rows[i] = r
        end
        -- (what its abilities do, in words)
        y = y + STATS_H + 10
        local ab = box(y, ABIL_H, "ABILITIES")
        p.abil = text(ab, 9, false, { 0.86, 0.89, 0.94 })
        p.abil:SetPoint("TOPLEFT", ab, "TOPLEFT", 10, -26)
        p.abil:SetPoint("BOTTOMRIGHT", ab, "BOTTOMRIGHT", -10, 8)
        p.abil:SetJustifyH("LEFT")
        if p.abil.SetJustifyV then p.abil:SetJustifyV("TOP") end
        p.abil:SetWordWrap(true)
        if p.abil.SetSpacing then p.abil:SetSpacing(2) end
        p.abox = ab
        -- (the rest, to the page's foot: whose signature, how its suit
        -- stands against the boss, spent, rest, what it gives when spent)
        y = y + ABIL_H + 10
        local FOOT = 44
        local nb = box(y, max(60, H - y - 10 - FOOT), "NOTES")
        p.notes = text(nb, 9, false, T.textDim)
        p.notes:SetPoint("TOPLEFT", nb, "TOPLEFT", 10, -26)
        p.notes:SetPoint("BOTTOMRIGHT", nb, "BOTTOMRIGHT", -10, 8)
        p.notes:SetJustifyH("LEFT")
        if p.notes.SetJustifyV then p.notes:SetJustifyV("TOP") end
        p.notes:SetWordWrap(true)
        if p.notes.SetSpacing then p.notes:SetSpacing(2) end
        p.nbox = nb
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
    -- (the board cleared: a dark pill left of Fight, while a party stands)
    win.clear = ns.Pill(foot, "Clear board", function() AR:Clear() end, { h = 24, pad = 14 })
    win.clear:SetPoint("RIGHT", win.go, "LEFT", -10, 0)
    win.clear:Hide()
    win.bossLabel = text(foot, 10, false, T.textDim)
    win.bossLabel:SetPoint("RIGHT", win.go, "LEFT", -14, 0)
    win.bossLabel:SetText("Hold shift on Weaker or Stronger: ten rungs")
    -- (the explorer's cards in a few words, left of that; pointed at, it
    -- lists the zones)
    win.feats = text(foot, 9, true, GOLD)
    win.feats:SetPoint("RIGHT", win.bossLabel, "LEFT", -16, 0)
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
        if ns.Timed then ns.Timed("arena", AR.Tick, self, dt) else AR.Tick(self, dt) end
    end)
    win:SetScript("OnShow", function()
        pcall(fit)
        pcall(AR.RestLook)
        AR:Refresh()
    end)
    win:SetScript("OnHide", function()
        -- (a fight being shown is shown to its end unseen: it was settled when it began)
        if S.state == "fight" then pcall(AR.Go, AR) end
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
    if win:IsShown() then
        win:Hide()
    else
        pcall(AR.FeatLook, "the window opened")
        win:Show()
    end
end
local function command(rest)
    if rest == "sounds" then
        if not AR.db then return ns:Print("The arena is switched off.") end
        AR.db.sounds = AR.db.sounds == false
        ns:Print("Arena sounds: " .. (AR.db.sounds and "on." or "off."))
        if AR.db.sounds then AR.Sound("start") end
        return
    end
    -- (a card's picture as head and shoulders or as the whole figure: for
    -- a look at both; a page's picture is always the whole figure)
    local way = type(rest) == "string" and rest:match("^portrait%s*(.-)%s*$")
    if way then
        if not AR.db then return ns:Print("The arena is switched off.") end
        if way == "" then way = AR.LookOf("card") == "bust" and "whole" or "bust" end
        if not AR.LOOKS[way] then return ns:Print("A card's picture can be: bust (head and shoulders) or whole (the whole figure).") end
        AR.db.portrait = way
        pcall(AR.Reframe)
        return ns:Print("A card's picture: " .. (way == "bust" and "head and shoulders." or "the whole figure."))
    end
    -- (unlisted: the framing sheet, AR.Sheet; again, or a click, closes it)
    local who = type(rest) == "string" and rest:match("^camtest%s*(.-)%s*$")
    if who then
        if not AR.db then return ns:Print("The arena is switched off.") end
        if AR.TrialFrame and AR.TrialFrame:IsShown() then return AR.TrialFrame:Hide() end
        local list = AR.SheetCards(AR.Bank(), nil, who)
        if #list == 0 then return ns:Print("There is no card in your deck to try a picture with.") end
        if not AR.Sheet(list) then return ns:Print("The framing sheet could not be shown.") end
        return ns:Print("Framing sheet: columns A and B are your cards as they are; C is creatures mirrored. Click anywhere to close it.")
    end
    -- (unlisted until it is seen: creatures on cards looking the other way)
    if rest == "mirror" then
        if not AR.db then return ns:Print("The arena is switched off.") end
        AR.db.mirror = not AR.db.mirror or nil
        pcall(AR.Reframe, true)
        return ns:Print("Creatures on cards are mirrored: " .. (AR.db.mirror and "on." or "off."))
    end
    if rest == "fanfare" then
        if not AR.db then return ns:Print("The arena is switched off.") end
        AR.db.fanfare = AR.db.fanfare == false
        return ns:Print("A card found is shown on the screen: " .. (AR.db.fanfare and "on." or "off."))
    end
    -- (a look at the show for a tier, with a card of yours: nothing is found)
    local tierWord = type(rest) == "string" and rest:match("^find%s*(.-)%s*$")
    if tierWord then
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
    -- (unlisted: what the game's own achievements say, for the cards to be
    -- earned; see AR.LegacyLook)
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
        GameTooltip:SetText("The Arena", 1, 1, 1)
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
    ns.commands.arena = command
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
        for _, e in ipairs({ "PLAYER_UPDATE_RESTING", "PLAYER_ENTERING_WORLD", "PLAYER_LOGOUT", "ACHIEVEMENT_EARNED" }) do pcall(ears.RegisterEvent, ears, e) end
        ears:SetScript("OnEvent", function(_, e, a1)
            if e == "PLAYER_LOGOUT" then
                pcall(AR.RestLeave)
                return
            end
            -- (a zone explored: the game says which achievement; and at
            -- every entering of the world what is done already is looked at)
            if e == "ACHIEVEMENT_EARNED" then
                pcall(AR.FeatLook, "an achievement earned", plain(a1) and a1 or nil)
                return
            end
            if e == "PLAYER_ENTERING_WORLD" then
                pcall(AR.FeatLook, "entering the world")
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
    if B.OnChange then pcall(B.OnChange, function() AR.ladder, AR.scale, AR.packs = nil, nil, nil end) end
    if B.OnKill then pcall(B.OnKill, function(id)
        pcall(AR.KillRoll, id)
        pcall(AR.FeatKill)
    end) end
    if B.OnTalk then pcall(B.OnTalk, function(id) pcall(AR.TalkRoll, id) end) end
    AR.Found = function()
        if win and win:IsShown() and S.state ~= "fight" then AR:Refresh() end
    end
end
