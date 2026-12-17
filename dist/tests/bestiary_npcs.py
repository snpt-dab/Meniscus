"""Who you talk to, in the bestiary (Bestiary.lua, `B.NPC`: Talk, Title, Here, AddPlace, Pin, ReadStock, Stock, Sells;
the "Non-hostile" choice of `B.SHOWS` / `B.Passes`; the page's "Where" and "Sells" rows).

Asked for 2026-12-07: "can we also include NPCs in our bestiary?", then: "yes build it, but with "Non-hostile" or
something similar ... i'm good with vendor stock as long as we don't start to bloat too much, and as long as we have a
good location system for the NPC".

Bestiary.lua is loaded whole against the stand-in of bestiary_meter.py, with a game added that has people to talk to
(a unit "npc" and "questnpc", their tooltip lines, a place on a map, a merchant window, the map's one pin). Every
window is opened by the game's own event.

    PYTHONPATH=<folder with lupa> python dist/tests/bestiary_npcs.py [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L
ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
REAL = os.path.join(HERE, '..', '..')
MOCK = io.open(os.path.join(REAL, 'dist', 'tests', 'mock.lua'), encoding='utf-8').read()
METER = io.open(os.path.join(REAL, 'dist', 'tests', 'bestiary_meter.py'), encoding='utf-8').read()
i = METER.index("rt.execute(r'''") + len("rt.execute(r'''")
SETUP = METER[i:METER.index("''')\nload = rt.eval")]
SRC = io.open(os.path.join(ADDON, 'Bestiary.lua'), encoding='utf-8').read()

rt = L.LuaRuntime(unpack_returned_tuples=True)
rt.execute(MOCK)
rt.execute(SETUP)
rt.execute(r'''
local A = { ["Elwynn"] = true }
MinimalUIDB = { bestiaryRev = 10, bestiary = {
    [1] = { n = "Wolf", z = A, lo = 5, hi = 6, k = 3, ag = 1 },
    [2] = { n = "Goblin Trader", z = A, lo = 12, hi = 12, k = 1, ag = 0, cl = "elite" },
    [3] = { n = "Old Greypaw", cl = "rare", z = A, lo = 9, hi = 9 },
} }
ns.BestiaryShared = { r = { [60] = { n = "Shared Smith", lo = 20, hi = 20, t = "Humanoid", ag = 1, z = { ["Far Zone"] = true } } } }
-- the people of this game, by unit
NPCS = {}
PEOPLE = {
    inn    = { id = 50, name = "Innkeeper Anna", level = 30, kind = "Humanoid", react = 5, can = false, title = "Innkeeper" },
    smith  = { id = 51, name = "Smith Bo", level = 25, kind = "Humanoid", react = 5, can = false, title = "Weaponsmith" },
    wing   = { id = 52, name = "Gryphon Master Cy", level = 55, kind = "Humanoid", react = 6, can = false, cl = "elite" },
    bare   = { id = 53, name = "Dockhand", level = 10, kind = "Humanoid", react = 5, can = false },
    goblin = { id = 2, name = "Goblin Trader", level = 12, kind = "Humanoid", react = 4, can = true, cl = "elite", title = "Trade Goods" },
    turn   = { id = 54, name = "Turncoat", level = 14, kind = "Humanoid", react = 4, can = false },
    pet    = { id = 55, name = "Repair Thing", level = 1, kind = "Mechanical", react = 5, can = false, pc = true },
    grim   = { id = 56, name = "Grim One", level = 40, kind = "Undead", react = 3, can = false },
    quest  = { id = 57, name = "Farmer Dee", level = 8, kind = "Humanoid", react = 5, can = false },
    shared = { id = 60, name = "Shared Smith", level = 20, kind = "Humanoid", react = 5, can = false, title = "Blacksmith" },
    bandit = { id = 58, name = "Roadside Bandit", level = 9, kind = "Humanoid", react = 4, can = true },
    box    = { guid = "GameObject-0-1-2-3-900-0000AB", name = "Mailbox" },
    you    = { guid = "Player-1-0001", name = "Tester" },
    hid    = { guid = SECRET(1), name = "Hidden" },
}
local function who(u) return NPCS[u] end
function UnitGUID(u)
    local n = who(u)
    if n then return n.guid or ("Creature-0-1-2-3-" .. n.id .. "-0000AB") end
    if u == "player" then return "Player-1-0001" end
end
function UnitExists(u) return who(u) ~= nil end
function UnitName(u) local n = who(u); if n then return n.name end if u == "player" then return "Tester" end end
function UnitLevel(u) local n = who(u); if n then return n.level end if u == "player" then return 22 end end
function UnitCreatureType(u) local n = who(u); return n and n.kind end
function UnitCreatureFamily() return nil end
function UnitClassification(u) local n = who(u); return n and (n.cl or "normal") end
function UnitReaction(u) local n = who(u); return n and n.react end
function UnitCanAttack(_, u) local n = who(u); return n and n.can == true end
function UnitPlayerControlled(u) local n = who(u); return n and n.pc == true end
function UnitHealthMax() return nil end
function UnitPowerType() return nil end
function UnitPowerMax() return nil end
function UnitClass() return nil end
LEVEL = "Level"
TIPS = "title"   -- "title": name, title, level / "swapped": name, level, title / "odd": name, title, something else
C_TooltipInfo.GetUnit = function(u)
    local n = who(u)
    if not n then return nil end
    local lvl = "Level " .. tostring(n.level) .. " " .. tostring(n.kind)
    local lines = { { leftText = n.name } }
    if TIPS == "swapped" then lines[2] = { leftText = lvl }; lines[3] = { leftText = n.title or "x" }
    elseif TIPS == "odd" then lines[2] = { leftText = n.title or "x" }; lines[3] = { leftText = "Stormwind" }
    else
        if n.title then lines[#lines + 1] = { leftText = n.title } end
        lines[#lines + 1] = { leftText = lvl }
    end
    return { lines = lines }
end
-- where you stand
SPOT = { m = 84, x = 0.4321, y = 0.6543, sub = "Trade District" }
MAPS = { [84] = "Stormwind City", [37] = "Elwynn Forest", [99] = "Nowhere" }
NOPIN, PIN, TRACKED, MAPOPEN, FIGHT, PINFAIL = {}, nil, nil, nil, false, false
function GetSubZoneText() return SPOT.sub or "" end
function GetRealZoneText() return SPOT.zone or "Stormwind City" end
function GetZoneText() return SPOT.zone or "Stormwind City" end
C_Map = {
    GetBestMapForUnit = function() return SPOT.m end,
    GetPlayerMapPosition = function(m)
        if SPOT.none then return nil end
        return { GetXY = function() return SPOT.x, SPOT.y end }
    end,
    GetMapInfo = function(m) if NOMAP then return nil end return MAPS[m] and { name = MAPS[m] } or nil end,
    CanSetUserWaypointOnMap = function(m) return not NOPIN[m] end,
    SetUserWaypoint = function(pt) if PINFAIL then error("refused") end PIN = pt end,
    HasUserWaypoint = function() return PIN ~= nil end,
    ClearUserWaypoint = function() PIN = nil end,
}
UiMapPoint = { CreateFromCoordinates = function(m, x, y) return { uiMapID = m, x = x, y = y } end }
C_SuperTrack = { SetSuperTrackedUserWaypoint = function(on) TRACKED = on end }
function OpenWorldMap(m) MAPOPEN = m end
function InCombatLockdown() return FIGHT end
-- the merchant window
SHOP, REPAIRS = {}, false
function GetMerchantNumItems() return #SHOP end
function GetMerchantItemID(i) return SHOP[i] and SHOP[i].id end
function GetMerchantItemLink(i) return SHOP[i] and ("|cffffffff|Hitem:" .. SHOP[i].id .. "::::|h[x]|h|r") end
C_MerchantFrame = { GetItemInfo = function(i)
    local s = SHOP[i]
    return s and { name = "x", price = s.price, numAvailable = s.avail or -1, hasExtendedCost = s.ext == true }
end }
function CanMerchantRepair() return REPAIRS end
ITEMS = { [117] = "Tough Jerky", [159] = "Spring Water", [2512] = "Rough Arrow" }
C_Item = {
    GetItemInfo = function(id) if ITEMS[id] then return ITEMS[id], "[" .. ITEMS[id] .. "]" end end,
    GetItemNameByID = function(id) return ITEMS[id] end,
    GetItemIconByID = function(id) return 1000 + id end,
    GetItemInfoInstant = function(id) return id, "x", "x", "", 1, 0 end,
    RequestLoadItemDataByID = function(id) ASKEDFOR = (ASKEDFOR or 0) + 1 end,
}
Enum.PlayerInteractionType = { Gossip = 3, QuestGiver = 4, Merchant = 5, TaxiNode = 6, Trainer = 7, Banker = 8, Binder = 13,
    Auctioneer = 21, StableMaster = 22, MailInfo = 17 }
PRINTS = {}
function ns:Print(msg) PRINTS[#PRINTS + 1] = msg end
-- (as the addon's own: every value handed back, nothing when there is no function)
local function pass(ok, ...) if ok then return ... end end
ns.Call = function(fn, ...) if type(fn) ~= "function" then return end return pass(pcall(fn, ...)) end
function words(p, k) local a, b, c = N.PlaceWords(p); return ({ a, b, c })[k] end
''')
load = rt.eval('function(src, name) local f, e = loadstring(src, name); if not f then error(e) end; return f end')
rt.globals()['__chunk'] = load(SRC, 'Bestiary.lua')
rt.execute('__chunk("Meniscus", ns)')
rt.execute('B = ns.modules.Bestiary; B:OnInit({ enabled = true, collapsed = {} })')
rt.execute(r'''
N = B.NPC
CHANGES = 0
B.OnChange(function() CHANGES = CHANGES + 1 end)
function rec(id) return MinimalUIDB.bestiary[id] end
function zones(id) local t = {} for z in pairs(rec(id).z or {}) do t[#t + 1] = z end return table.concat(t, ";") end
function talk(who, event, a1, unit)
    NPCS = { [unit or "npc"] = PEOPLE[who] }
    run(2)   -- (past the "same opening said twice" second)
    fire(event, a1)
end
function tallied(what) return (MinimalUIDB.npctalk or {})[what] or 0 end
function roles(id)
    local out = {}
    for k in pairs(rec(id) and rec(id).ro or {}) do out[#out + 1] = k end
    table.sort(out)
    return table.concat(out, ",")
end
function places(id)
    local out = {}
    for _, p in ipairs(rec(id) and rec(id).at or {}) do out[#out + 1] = p.m .. ":" .. p.x .. ":" .. p.y .. ":" .. tostring(p.s) end
    return table.concat(out, " ")
end
setmetatable(B.db.collapsed, { __index = function() return false end })   -- (every zone's heading open)
function list()   -- the list's rows as "name=value", each once, sorted; then the counts
    local d, total, kills, found, folk = B.ListData()
    local out, has = {}, {}
    for _, row in ipairs(d) do
        if row.kind ~= "header" then
            local name = row.label:match("^(.-)%s%s") or row.label
            local line = name .. "=" .. tostring(row.value)
            if not has[line] then has[line] = true; out[#out + 1] = line end
        end
    end
    table.sort(out)
    return table.concat(out, ";"), total, found, folk
end
function traits(id)
    local out = {}
    for _, t in ipairs(B.Traits(id)) do out[#out + 1] = t.title .. "=" .. (t.tex:match("micro_([%w_]+)%.tga") or "?") end
    return table.concat(out, ",")
end
function tint(id, title)
    for _, t in ipairs(B.Traits(id)) do if t.title == title then return string.format("%.2f %.2f %.2f", t.c[1], t.c[2], t.c[3]) end end
end
function page(id)   -- the page's rows as "H:head" / "label=value"
    local out = {}
    for _, row in ipairs(B.Rows({}, id, true)) do
        if row.kind == "header" then out[#out + 1] = "H:" .. row.text
        else out[#out + 1] = tostring(row.label) .. "=" .. tostring(row.value) end
    end
    return table.concat(out, ";")
end
function row(id, label)
    for _, r in ipairs(B.Rows({}, id, true)) do if r.kind ~= "header" and tostring(r.label):find(label, 1, true) then return r end end
end
function tipOf(r)
    local out = {}
    local tip = { SetText = function(_, t) out[#out + 1] = t end, AddLine = function(_, t) out[#out + 1] = t end,
                  SetHyperlink = function(_, l) out[#out + 1] = l end, Show = function() end }
    r.tooltip(tip)
    return table.concat(out, "|")
end
function search(q, how)
    B.SetShow(how or "all")
    B.SetQuery(q)
    return list()
end
''')

n, fails = [0], []
def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' | got ' + repr(got)))
ev = rt.eval
ex = rt.execute

# ── 1. Kept when you talk ────────────────────────────────────────────────────
check('1a nobody is kept before a word is said', ev('rec(50)') is None and ev('N.frame ~= nil'))
ex('talk("inn", "GOSSIP_SHOW")')
r = 'rec(50)'
check('1b a talk makes the record: name, level, kind', ev(r) is not None and ev(r + '.n') == 'Innkeeper Anna' and ev(r + '.lo') == 30
      and ev(r + '.hi') == 30 and ev(r + '.t') == 'Humanoid', ev('rec(50) and rec(50).n'))
check('1c marked as one you only talk to, and friendly', ev(r + '.np') is True and ev(r + '.ag') == 2, (ev(r + '.np'), ev(r + '.ag')))
check('1d its role, its title', ev('roles(50)') == 'talk' and ev(r + '.sub') == 'Innkeeper', (ev('roles(50)'), ev(r + '.sub')))
check('1e its zone and its place: map, spot in ten-thousandths, subzone', ev(r + '.z["Stormwind City"]') is True
      and ev('places(50)') == '84:4321:6543:Trade District', ev('places(50)'))
ex('before = CHANGES; talk("inn", "CONFIRM_BINDER")')
check('1f0 a role learned is said as a change', ev('CHANGES - before') == 1, ev('CHANGES - before'))
check('1f a second window adds a role, not a place', ev('roles(50)') == 'inn,talk' and ev('#rec(50).at') == 1, (ev('roles(50)'), ev('places(50)')))
ex('talk("wing", "PLAYER_INTERACTION_MANAGER_FRAME_SHOW", 6)')
check('1g the interaction by its type alone', ev('roles(52)') == 'flight' and ev('rec(52).cl') == 'elite' and ev('rec(52).ag') == 2, ev('roles(52)'))
ex('talk("bare", "PLAYER_INTERACTION_MANAGER_FRAME_SHOW", 17)')
check('1h a type that is no role keeps nothing', ev('rec(53)') is None)
ex('talk("bare", "PLAYER_INTERACTION_MANAGER_FRAME_SHOW", SECRET(6))')
check('1i a hidden type keeps nothing', ev('rec(53)') is None)
ex('talk("box", "GOSSIP_SHOW")')
check('1j an object is not kept, and that is counted', ev('tallied("not kept: not a creature (an object, a player)")') == 1,
      ev('tallied("not kept: not a creature (an object, a player)")'))
ex('NPCS = {}; run(2); fire("GOSSIP_SHOW")')
check('1k nobody there: counted', ev('tallied("not kept: nobody there to read")') == 1)
ex('talk("hid", "GOSSIP_SHOW")')
check('1l which one it is, hidden: counted', ev('tallied("not kept: which one it is, hidden")') == 1)
ex('talk("pet", "MERCHANT_SHOW")')
check("1m a player's creature is not kept", ev('rec(55)') is None and ev('tallied("not kept: a player\'s creature")') == 1)
ex('talk("bare", "GOSSIP_SHOW")')
check('1n no title: none kept', ev('rec(53)') is not None and ev('rec(53).sub') is None and ev('tallied("title: none (the level\'s line comes second)")') >= 1)
ex('TIPS = "odd"; talk("smith", "TRAINER_SHOW"); TIPS = "title"')
check("1o a second line not followed by the level's is not taken for a title", ev('rec(51)') is not None and ev('rec(51).sub') is None, ev('rec(51) and rec(51).sub'))
ex('TIPS = "swapped"; talk("smith", "TRAINER_SHOW"); TIPS = "title"')
check('1p nor a line after the level', ev('rec(51).sub') is None)
ex('talk("smith", "TRAINER_SHOW")')
check('1q read at the next talk', ev('rec(51).sub') == 'Weaponsmith' and ev('roles(51)') == 'trainer')
ex('talk("turn", "GOSSIP_SHOW")')
check('1r neither friend nor foe, not attackable: neutral', ev('rec(54).ag') == 0 and ev('rec(54).np') is True, ev('rec(54).ag'))
ex('talk("grim", "GOSSIP_SHOW")')
check('1s unfriendly and not attackable: no disposition guessed', ev('rec(56)') is not None and ev('rec(56).ag') is None, ev('rec(56).ag'))
# a creature already in the book
ex('talk("goblin", "GOSSIP_SHOW")')
check('1t a creature on file gains the role and stays a creature', ev('roles(2)') == 'talk' and ev('rec(2).np') is None and ev('rec(2).ag') == 0
      and ev('rec(2).k') == 1 and ev('rec(2).sub') == 'Trade Goods', (ev('roles(2)'), ev('rec(2).np'), ev('rec(2).ag')))
# one first talked to, then seen attackable
ex('PEOPLE.turn.can = true; NPCS = { target = PEOPLE.turn }; fire("PLAYER_TARGET_CHANGED")')
check('1u seen to be attackable later: a creature from then on', ev('rec(54).np') is None and ev('roles(54)') == 'talk', ev('rec(54).np'))
# quests go by "questnpc"
ex('NPCS = { npc = PEOPLE.inn, questnpc = PEOPLE.you }; run(2); fire("QUEST_DETAIL")')
check('1v a quest from a thing of your own: nobody gains it', ev('roles(50)') == 'inn,talk', ev('roles(50)'))
ex('NPCS = { npc = PEOPLE.inn, questnpc = PEOPLE.quest }; run(2); fire("QUEST_DETAIL")')
check('1w a quest giver, read off the quest unit', ev('roles(57)') == 'quest' and ev('roles(50)') == 'inn,talk', ev('roles(57)'))
for e in ('QUEST_GREETING', 'QUEST_PROGRESS', 'QUEST_COMPLETE'):
    ex('rec(57).ro = {}; NPCS = { questnpc = PEOPLE.quest }; run(2); fire("%s")' % e)
    check('1x ' + e + ' is a quest', ev('roles(57)') == 'quest', ev('roles(57)'))
# said twice in one breath
ex('MinimalUIDB.npctalk = {}; NPCS = { npc = PEOPLE.inn }; run(2); fire("TAXIMAP_OPENED"); fire("PLAYER_INTERACTION_MANAGER_FRAME_SHOW", 6)')
check('1y the same opening said twice is kept once', ev('tallied("kept: flight")') == 1, ev('tallied("kept: flight")'))
ex('fire("GOSSIP_SHOW")')
check('1z another role in the same second is still kept', ev('tallied("kept: talk")') == 1)
for e, role in (('BANKFRAME_OPENED', 'bank'), ('PET_STABLE_SHOW', 'stable'), ('AUCTION_HOUSE_SHOW', 'auction')):
    ex('rec(53).ro = {}; talk("bare", "%s")' % e)
    check('1A ' + e, ev('roles(53)') == role, ev('roles(53)'))
for t, role in ((3, 'talk'), (4, None), (5, 'vendor'), (7, 'trainer'), (8, 'bank'), (13, 'inn'), (21, 'auction'), (22, 'stable')):
    ex('rec(53).ro = {}; talk("bare", "PLAYER_INTERACTION_MANAGER_FRAME_SHOW", %d)' % t)
    check('1B interaction %d' % t, ev('roles(53)') == (role or ''), ev('roles(53)'))

# ── 2. Places ────────────────────────────────────────────────────────────────
ex('SPOT.x, SPOT.y = 0.4421, 0.6443; talk("inn", "GOSSIP_SHOW")')
check('2a a step away is the same place', ev('#rec(50).at') == 1 and ev('places(50)') == '84:4321:6543:Trade District', ev('places(50)'))
ex('SPOT.x, SPOT.y = 0.4321, 0.6800; SPOT.sub = "Old Town"; talk("inn", "GOSSIP_SHOW")')
check('2b well apart is a second place', ev('places(50)') == '84:4321:6543:Trade District 84:4321:6800:Old Town', ev('places(50)'))
ex('SPOT.x = 0.4600; SPOT.y = 0.6543; talk("inn", "GOSSIP_SHOW")')
check('2c apart on one axis only is still apart', ev('#rec(50).at') == 3, ev('places(50)'))
ex('SPOT.m, SPOT.x, SPOT.y, SPOT.sub = 37, 0.4321, 0.6543, nil; talk("inn", "GOSSIP_SHOW")')
check('2d another map: a new place; past three the oldest goes', ev('#rec(50).at') == 3
      and ev('places(50)') == '84:4321:6800:Old Town 84:4600:6543:Old Town 37:4321:6543:nil', ev('places(50)'))
ex('SPOT.sub = "Goldshire"; talk("inn", "GOSSIP_SHOW")')
check('2e a subzone learned later is filled in', ev('rec(50).at[3].s') == 'Goldshire' and ev('#rec(50).at') == 3, ev('places(50)'))
ex('before = CHANGES; talk("inn", "GOSSIP_SHOW")')
check('2f nothing new: nothing is said to change', ev('CHANGES == before'), (ev('CHANGES'), ev('before')))
ex('SPOT.none = true; rec(53).at = nil; talk("bare", "GOSSIP_SHOW"); SPOT.none = nil')
check('2g no spot to read (a dungeon): kept without a place, and counted', ev('rec(53).at') is None and ev('roles(53)') != ''
      and ev('tallied("place: no spot on that map (a dungeon)")') == 1, ev('MinimalUIDB.npctalk'))
ex('SPOT.x, SPOT.y = 0, 0; talk("bare", "GOSSIP_SHOW")')
check('2h a spot of nothing is not a place', ev('rec(53).at') is None)
ex('SPOT.x, SPOT.y = SECRET(1), 0.5; talk("bare", "GOSSIP_SHOW")')
check('2i a hidden spot is not a place', ev('rec(53).at') is None)
ex('SPOT = { m = 84, x = 0.4321, y = 0.6543, sub = "Trade District" }')
check('2j a place in words', ev('words({ m = 84, x = 4321, y = 6543, s = "Trade District" }, 1)') == 'Trade District'
      and ev('words({ m = 84, x = 4321, y = 6543 }, 2)') == '43.2, 65.4'
      and ev('words({ m = 84, x = 4321, y = 6543 }, 1)') == 'Stormwind City'
      and ev('words({ m = 84, x = 4321, y = 6543, s = "Trade District" }, 3)') == 'Stormwind City'
      and ev('words({ m = 5, x = 1, y = 1 }, 1)') == 'On the map' and ev('words({ m = 5, x = 1, y = 1 }, 3)') is None)

# ── 3. A vendor's stock ──────────────────────────────────────────────────────
ex('SHOP = { { id = 117, price = 25 }, { id = 159, price = 25, avail = 3 }, { id = 2512, price = 0, ext = true }, { id = 4000, price = 900, avail = 0, ext = true } }')
ex('REPAIRS = true; talk("smith", "MERCHANT_SHOW")')
check('3a one string: item, price, marks', ev('rec(51).vs') == '117:25;159:25:l;2512:0:x;4000:900:lx', ev('rec(51).vs'))
check('3b vendor and repairs', ev('roles(51)') == 'repair,trainer,vendor', ev('roles(51)'))
check('3c read back as a list', ev('#N.Sells(rec(51))') == 4 and ev('N.Sells(rec(51))[2].id') == 159 and ev('N.Sells(rec(51))[2].price') == 25
      and ev('N.Sells(rec(51))[2].limited') is True and ev('N.Sells(rec(51))[2].other') is False
      and ev('N.Sells(rec(51))[1].limited') is False and ev('N.Sells(rec(51))[3].other') is True and ev('N.Sells(rec(51))[4].limited') is True)
check('3d not past the count, and when it was read', ev('rec(51).vn') is None and ev('type(rec(51).vt)') == 'number')
ex('REPAIRS = false; talk("bare", "MERCHANT_SHOW")')
check('3e no repairs where the window offers none', ev('roles(53)').find('repair') < 0 and 'vendor' in ev('roles(53)'), ev('roles(53)'))
ex('before = CHANGES; talk("smith", "MERCHANT_SHOW")')
check('3f the same stock again: no change said', ev('CHANGES == before'))
ex('SHOP[1].price = nil; SHOP[5] = { id = 5000, price = 1 }; talk("smith", "MERCHANT_SHOW")')
check('3g a reading with a price missing does not replace the one on file', ev('rec(51).vs') == '117:25;159:25:l;2512:0:x;4000:900:lx'
      and ev('tallied("stock: a reading with holes, the one on file kept")') >= 1, ev('rec(51).vs'))
ex('SHOP[1].price = 30; fire("MERCHANT_UPDATE")')
check('3h the window says its stock again: not read in the same breath', ev('rec(51).vs') == '117:25;159:25:l;2512:0:x;4000:900:lx')
ex('before = CHANGES; reads = tallied("stock: read whole"); fire("MERCHANT_UPDATE"); fire("MERCHANT_UPDATE"); run(0.5)')
check('3i read a moment later, whole, once', ev('rec(51).vs') == '117:30;159:25:l;2512:0:x;4000:900:lx;5000:1' and ev('CHANGES - before') == 1,
      (ev('rec(51).vs'), ev('CHANGES - before')))
check('3i1 three sayings in a breath are one reading', ev('tallied("stock: read whole") - reads') == 1, ev('tallied("stock: read whole") - reads'))
ex('SHOP[5].price = 2; fire("MERCHANT_UPDATE"); run(0.5)')
check('3i2 and a later saying is read again', ev('rec(51).vs') == '117:30;159:25:l;2512:0:x;4000:900:lx;5000:2', ev('rec(51).vs'))
ex('SHOP[1].price = 31; NPCS = { npc = PEOPLE.inn }; fire("MERCHANT_UPDATE"); run(0.5)')
check("3j not while another is the one talked to", ev('rec(51).vs').startswith('117:30;') and ev('rec(50).vs') is None, ev('rec(51).vs'))
ex('NPCS = { npc = PEOPLE.smith }; fire("MERCHANT_CLOSED"); fire("MERCHANT_UPDATE"); run(0.5)')
check('3k nor after the window has closed', ev('rec(51).vs').startswith('117:30;'), ev('rec(51).vs'))
ex('rec(53).vs = nil; SHOP = { { id = 117 }, { id = 159, price = 5 } }; talk("bare", "MERCHANT_SHOW")')
check('3l with nothing on file a reading with holes is better than none', ev('rec(53).vs') == '117:0;159:5', ev('rec(53).vs'))
ex('SHOP = {}; for i = 1, 100 do SHOP[i] = { id = 7000 + i, price = i } end; talk("bare", "MERCHANT_SHOW")')
check('3m eighty at most, and the count of all', ev('#N.Sells(rec(53))') == 80 and ev('rec(53).vn') == 100 and ev('N.Sells(rec(53))[80].id') == 7080,
      (ev('#N.Sells(rec(53))'), ev('rec(53).vn')))
check('3n the string stays small', ev('#rec(53).vs') < 1000, ev('#rec(53).vs'))
ex('SHOP = {}; before = rec(53).vs; talk("bare", "MERCHANT_SHOW")')
check('3o an empty window leaves the file', ev('rec(53).vs == before') and ev('tallied("stock: nothing could be read")') >= 1)
ex('local keep = GetMerchantItemID; GetMerchantItemID = nil; SHOP = { { id = 117, price = 25 } }; talk("bare", "MERCHANT_SHOW"); GetMerchantItemID = keep')
check("3p the thing's number from its link where the game has no call for it", ev('rec(53).vs') == '117:25', ev('rec(53).vs'))
ex('''local keep = C_MerchantFrame; C_MerchantFrame = nil
GetMerchantItemInfo = function(i) local s = SHOP[i]; return "x", 1, s.price, 1, s.avail or -1, true, true, s.ext == true end
SHOP = { { id = 117, price = 25, avail = 2 }, { id = 159, price = 7, ext = true } }; talk("bare", "MERCHANT_SHOW"); C_MerchantFrame = keep; GetMerchantItemInfo = nil''')
check('3q the older call, in its order', ev('rec(53).vs') == '117:25:l;159:7:x', ev('rec(53).vs'))
ex('SHOP = { { id = 117, price = SECRET(5) } }; rec(53).vs = nil; talk("bare", "MERCHANT_SHOW")')
check('3r a hidden price is no price', ev('rec(53).vs') == '117:0', ev('rec(53).vs'))
check('3s junk on file reads as nothing', ev('#N.Sells({ vs = "abc;12;:5;7:x" })') == 0 and ev('#N.Sells({})') == 0 and ev('#N.Sells(nil)') == 0)
check('3t how long ago, in words', ev('N.Ago(time())') == 'As it was when you looked today.'
      and ev('N.Ago(time() - 86400 * 1.5)') == 'As it was when you last looked, 1 day ago.'
      and ev('N.Ago(time() - 86400 * 3.2)') == 'As it was when you last looked, 3 days ago.' and ev('N.Ago(nil)') == 'As it was when you last looked.')

# ── 4. The list and its choice ───────────────────────────────────────────────
ex('SHOP = { { id = 117, price = 25 }, { id = 159, price = 25, avail = 3 }, { id = 2512, price = 3 } }; talk("bare", "MERCHANT_SHOW")')
ex('SHOP = { { id = 117, price = 25 } }; talk("goblin", "MERCHANT_SHOW")')
check('4a five choices, the last "Non-hostile"', ev('#B.SHOWS') == 5 and ev('B.SHOWS[5].key') == 'nonhostile' and ev('B.SHOWS[5].label') == 'Non-hostile'
      and ev('B.SHOWS[1].label') == 'All creatures')
ex('B.SetShow("all"); B.SetQuery("")')
names, total, found, folk = ev('list()')
check('4b all creatures: creatures only, one who also sells among them', names == 'Goblin Trader=12;Old Greypaw=9;Shared Smith=20;Turncoat=14;Wolf=5-6', names)
check('4c one you only talk to is not counted a kind of creature', total == 5 and found is None, (total, found))
check('4d the non-hostile are counted apart', folk == 8, folk)
ex('B.SetShow("nonhostile")')
names, total, found, folk = ev('list()')
check('4e non-hostile: whoever you have talked to, each with what it is', names ==
      'Dockhand=Vendor;Farmer Dee=Quests;Goblin Trader=Vendor;Grim One=40;Gryphon Master Cy=Flight master;Innkeeper Anna=Innkeeper;Smith Bo=Trainer;Turncoat=14',
      names)
check('4f and how many', found == 8 and folk == 8, (found, folk))
for how, want in (('rare', 'Old Greypaw=9'), ('elite', 'Goblin Trader=12'), ('boss', '')):
    ex('B.SetShow("%s")' % how)
    check('4g %s: none you only talk to, whatever their rank' % how, ev('(list())') == want, ev('(list())'))
check('4h Passes, asked by name', ev('B.Passes({ n = "X", np = true }, "nonhostile")') and ev('B.Passes({ n = "X", ro = { vendor = true } }, "nonhostile")')
      and not ev('B.Passes({ n = "X" }, "nonhostile")') and not ev('B.Passes({ n = "X", ro = {} }, "nonhostile")')
      and not ev('B.Passes({ n = "X", np = true }, "all")') and ev('B.Passes({ n = "X", np = true }, "all", true)')
      and not ev('B.Passes({ n = "X", np = true, cl = "elite" }, "elite", true)') and ev('B.Passes({ n = "X", ro = { vendor = true }, cl = "elite" }, "elite")'))
check('4i a search under all creatures finds who sells a thing', ev('(search("arrow"))') == 'Dockhand=Vendor;Smith Bo=Trainer', ev('(search("arrow"))'))
check('4j and by title, by subzone, by role', ev('(search("weaponsmith"))') == 'Smith Bo=Trainer' and ev('(search("old town"))') == 'Innkeeper Anna=Innkeeper'
      and ev('(search("flight"))') == 'Gryphon Master Cy=Flight master;Innkeeper Anna=Innkeeper', (ev('(search("weaponsmith"))'), ev('(search("old town"))'), ev('(search("flight"))')))
check('4k "friendly" and "npc" are words to search by', 'Innkeeper Anna' in ev('(search("friendly"))') and 'Wolf' not in ev('(search("friendly"))')
      and 'Dockhand' in ev('(search("npc"))') and 'Wolf' not in ev('(search("npc"))'), ev('(search("npc"))'))
check('4l a search under non-hostile stays among them', ev('(search("wolf", "nonhostile"))') == '' and ev('(search("jerky", "nonhostile"))') == 'Dockhand=Vendor;Goblin Trader=Vendor;Smith Bo=Trainer',
      ev('(search("jerky", "nonhostile"))'))
ex('ITEMS[2512] = nil')
ex('SHOP = { { id = 8000, price = 2 } }; talk("quest", "MERCHANT_SHOW")')
a = ev('(search("lantern"))')
ex('ITEMS[8000] = "Brass Lantern"')
check('4m a thing the game names later is found then, with no change said', a == '' and ev('(search("lantern"))') == 'Farmer Dee=Vendor', (a, ev('(search("lantern"))')))
ex('ITEMS[2512] = "Rough Arrow"')
# the words under the title
ex('B.SetShow("all"); B.SetQuery("")')
check('4n the line under the title, all creatures', ev('B.Subtitle(5, 4, nil, 9)') == '5 kinds of creature known   ·   4 killed by you'
      and ev('B.Subtitle(0, 0, nil, 0)') == 'Nothing met yet' and ev('B.Subtitle(5, 4, 2, 9)') == '2 of 5 kinds of creature shown')
ex('B.SetShow("nonhostile")')
check('4o and non-hostile', ev('B.Subtitle(5, 4, 9, 9)') == '9 non-hostile on file   ·   kept as you talk to them'
      and ev('B.Subtitle(5, 4, 0, 0)') == 'Nobody talked to yet', ev('B.Subtitle(5, 4, 9, 9)'))
check('4p an empty list says how they get there', 'Talk to a vendor' in ev('B.EmptyWords(0)'), ev('B.EmptyWords(0)'))
ex('B.SetQuery("zzz")')
check('4q with a search', ev('B.Subtitle(5, 4, 0, 9)') == '0 of 9 non-hostile match' and ev('B.EmptyWords(0)') == 'Nothing in the book matches that.')
ex('B.SetShow("all")')
check('4r all creatures, searched', ev('B.Subtitle(5, 4, 1, 9)') == '1 of 5 kinds of creature match')
ex('B.SetQuery("")')
check('4s all creatures, empty', ev('B.EmptyWords(nil)') == 'Nothing met yet. Target or point at a creature.')

# ── 5. The page ──────────────────────────────────────────────────────────────
check('5a marks: friendly, then what it is; "Talks" only where nothing else', ev('traits(50)') == 'Friendly=character,Innkeeper=hearth,Flight master=flight',
      ev('traits(50)'))
check('5b one who only talks', ev('traits(56)') == 'Talks=chat', ev('traits(56)'))
check('5c a creature that sells keeps its own marks', ev('traits(2)').startswith('Neutral=stat_melee,Vendor=store') and 'Elite' in ev('traits(2)'), ev('traits(2)'))
check('5d every role its own emblem, and each a file', ev('#N.ROLES') == 10 and all(
      os.path.exists(os.path.join(ADDON, 'Media', ev('N.ROLES[%d][3]' % k))) for k in range(1, 11))
      and len(set(ev('N.ROLES[%d][3]' % k) for k in range(1, 11))) == 10)
check("5e a quest giver's mark is gold, the others one pale blue", ev('tint(57, "Quests")') == '0.95 0.80 0.35' and ev('tint(50, "Innkeeper")') == '0.62 0.84 0.92'
      and ev('tint(50, "Friendly")') == '0.45 0.85 0.50', (ev('tint(57, "Quests")'), ev('tint(50, "Innkeeper")')))
check('5f neutral, of one that can not be attacked', ev('B.Traits(54)[1].text') == 'Leaves you alone unless you attack it.')
ex('rec(54).np = true; B.SetQuery("")')
check('5f1 and of one that can not be', ev('B.Traits(54)[1].text') == 'Neither friend nor foe to you.' and ev('B.Traits(54)[1].title') == 'Neutral')
ex('for id in pairs(MinimalUIDB.bestiary) do N.open[id] = nil end')
p = ev('page(50)')
check('5g no kills row for one you only talk to', 'Kills=' not in p and 'H:About' in p, p)
check('5h a creature that sells still has its kills', 'Kills=1' in ev('page(2)'), ev('page(2)'))
DIM = '   |cff9a9aa5%s|r'
check('5i where: newest first, subzone with its zone after it (dim), and the spot',
      'H:Where;Goldshire' + DIM % 'Elwynn Forest' + '=43.2, 65.4;Old Town' + DIM % 'Stormwind City' + '=46.0, 65.4;Old Town' + DIM % 'Stormwind City' + '=43.2, 68.0' in p, p)
# (0.1.883, the player: "Found In and Where seem redundant")
check('5j a zone a place has named is not listed again: no "Found in"', 'H:Found in' not in p and ev('zones(50)') == 'Stormwind City' and p.count('Stormwind City') == 2,
      (p, ev('zones(50)')))
ex('for _, z in ipairs({ "Far Away", "Zed", "Mid", "Able", "Quill", "Bay" }) do rec(50).z[z] = true end; rec(50).z["Deep Place"] = "d"')
p2 = ev('page(50)')
check('5j1 a zone with no place on file: a line at the end of "Where", a dungeon said so',
      p2.endswith('=43.2, 68.0;Able=;Bay=;Deep Place=dungeon;Far Away=;Mid=;Quill=;Zed=') and 'H:Found in' not in p2, p2)
ex('for _, z in ipairs({ "Far Away", "Zed", "Mid", "Able", "Quill", "Bay", "Deep Place" }) do rec(50).z[z] = nil end')
ex('KEEPAT = rec(50).at[1]; KEEPS = KEEPAT.s; KEEPAT.s = nil')
check('5j2 a place with no subzone: the zone alone, once', ('Elwynn Forest=43.2, 65.4' in ev('page(50)') or 'Stormwind City=4' in ev('page(50)'))
      and ev('page(50)').count('|cff9a9aa5') == 2, ev('page(50)'))
ex('KEEPAT.s = KEEPS')
ex('NOMAP = true')
p3 = ev('page(50)')
check('5j3 a map the game will not name: the subzone alone, and the zones listed under the places (nothing lost)',
      'H:Where;Goldshire=43.2, 65.4;' in p3 and p3.endswith(';Old Town=43.2, 68.0;Stormwind City=') and 'H:Found in' not in p3, p3)
ex('NOMAP = nil')
check('5j4 one with no place on file keeps "Found in"', 'H:Found in;Elwynn=' in ev('page(1)') and 'H:Where' not in ev('page(1)'), ev('page(1)'))
check('5j4b a creature with a place in one zone, met in another too: both under "Where", the other zone after the place',
      'H:Where;Trade District' + DIM % 'Stormwind City' + '=43.2, 65.4;Elwynn=;H:Sells' in ev('page(2)') and 'H:Found in' not in ev('page(2)'), ev('page(2)'))
# (0.1.883: "if Health is not discoverable, let's remove it from NPCs")
check('5j5 one you only talk to has no Health row', 'Health=' not in p, p)
check('5j6 one that can be attacked still has it, learned or not', 'Health=not learned yet' in ev('page(2)') or 'Health=~' in ev('page(2)') or 'Health=' in ev('page(2)'), ev('page(2)'))
ex('rec(50).he = { [30] = 1200 }; rec(50).hn = { [30] = 1 }')
check('5j7 a figure on file is shown whoever it is', 'Health=~1200' in ev('page(50)').replace(',', ''), ev('page(50)'))
ex('rec(50).he = nil; rec(50).hn = nil; rec(50).np = nil')
check('5j8 seen attackable since (no longer only talked to): the row is back', 'Health=not learned yet' in ev('page(50)'), ev('page(50)'))
ex('rec(50).np = true')
t = ev('tipOf(row(50, "Goldshire"))')
check("5k a place's tooltip: the map, the spot, what a click does", t.startswith('Goldshire|Elwynn Forest|43.2, 65.4|') and 'Click to pin this place' in t
      and 'takes the place of a map pin of your own' in t, t)
# the pin
ex('PRINTS = {}; row(50, "Goldshire").onClick()')
check('5l a click pins the place', ev('PIN ~= nil') and ev('PIN.uiMapID') == 37 and abs(ev('PIN.x') - 0.4321) < 1e-9 and abs(ev('PIN.y') - 0.6543) < 1e-9,
      ev('PIN and PIN.uiMapID'))
check('5m followed, and the map opened on that map', ev('TRACKED') is True and ev('MAPOPEN') == 37, (ev('TRACKED'), ev('MAPOPEN')))
check('5n said in words', ev('#PRINTS') == 1 and ev('PRINTS[1]') == 'Innkeeper Anna is pinned on the map: Goldshire, Elwynn Forest (43.2, 65.4).', ev('PRINTS[1]'))
check('5o the row says it is pinned, the others not', ev('row(50, "Goldshire").value') == '43.2, 65.4   pinned' and ev('page(50)').count('pinned') == 1, ev('page(50)'))
check('5p and its tooltip offers to take it away', 'Click to take the pin off the map.' in ev('tipOf(row(50, "Goldshire"))'))
ex('MAPOPEN = nil; row(50, "Goldshire").onClick()')
check('5q a second click takes the pin away, and opens nothing', ev('PIN') is None and ev('MAPOPEN') is None and ev('page(50)').count('pinned') == 0)
ex('row(50, "Goldshire").onClick(); PIN = nil')
check('5r a pin taken away on the map itself is no longer said to be there', ev('page(50)').count('pinned') == 0, ev('page(50)'))
ex('row(50, "Goldshire").onClick()')
check('5s and the next click sets it again', ev('PIN ~= nil') and ev('page(50)').count('pinned') == 1)
ex('local rows = B.Rows({}, 50, true); for _, r in ipairs(rows) do if tostring(r.label):find("Old Town", 1, true) and r.value == "46.0, 65.4" then r.onClick() end end')
check('5t a click on another place moves the pin there', ev('PIN.uiMapID') == 84 and abs(ev('PIN.x') - 0.46) < 1e-9 and ev('page(50)').count('pinned') == 1
      and ev('row(50, "Goldshire").value') == '43.2, 65.4', ev('page(50)'))
ex('PIN, MAPOPEN, FIGHT, PRINTS = nil, nil, true, {}; row(50, "Goldshire").onClick(); FIGHT = false')
check('5u in a fight: pinned, the map left shut, and said', ev('PIN ~= nil') and ev('MAPOPEN') is None and ev('PRINTS[1]').endswith('Open the map to see it.'), ev('PRINTS[1]'))
ex('PIN, MAPOPEN, PRINTS, NOPIN[37] = nil, nil, {}, true; N.pinned = nil; row(50, "Goldshire").onClick(); NOPIN[37] = nil')
check('5v a map that takes no pin: none set, the spot said', ev('PIN') is None and ev('MAPOPEN') is None and 'takes no pin on that map (Elwynn Forest)' in ev('PRINTS[1]')
      and '43.2, 65.4' in ev('PRINTS[1]'), ev('PRINTS[1]'))
ex('PRINTS, PINFAIL = {}, true; row(50, "Goldshire").onClick(); PINFAIL = false')
check('5w a pin the game refuses: said, nothing claimed', ev('PIN') is None and ev('N.pinned') is None and 'could not be set' in ev('PRINTS[1]')
      and ev('page(50)').count('pinned') == 0, ev('PRINTS[1]'))
ex('local keep = C_Map.SetUserWaypoint; C_Map.SetUserWaypoint = nil; PRINTS = {}; row(50, "Goldshire").onClick(); C_Map.SetUserWaypoint = keep')
check('5x a game with no pin: said', ev('PRINTS[1]') == 'This game has no map pin to set.')
ex('local keep = OpenWorldMap; OpenWorldMap = nil; PRINTS = {}; row(50, "Goldshire").onClick(); OpenWorldMap = keep')
check('5y no way to open the map: pinned, and told to open it', ev('PIN ~= nil') and ev('PRINTS[1]').endswith('Open the map to see it.'))
check('5z the last eight pins are on record, in words', ev('#MinimalUIDB.npcpin') == 8 and 'pin set on map 37 at 43.2, 65.4; followed; the map not opened' == ev('MinimalUIDB.npcpin[8]'),
      ev('MinimalUIDB.npcpin[8]'))
check('5A the record of a pin in a fight', any('in a fight, the map left shut' in ev('MinimalUIDB.npcpin[%d]' % k) for k in range(1, 9)))
# what it sells
p = ev('page(53)')
check('5B sells: a heading with the count, a row a thing with its price', 'H:Sells   (3);[Tough Jerky]=25c;[Spring Water]=|cff9a9aa5limited|r   25c;[Rough Arrow]=3c' in p, p)
check('5C sells comes after where', p.index('H:Where') < p.index('H:Sells'), p)
t = ev('tipOf(row(53, "Spring Water"))')
check("5D a thing's tooltip: the thing, limited supply, when it was read", t.startswith('item:159|') and 'In limited supply' in t and 'As it was when you looked today.' in t, t)
check('5E a thing not limited does not say so', 'limited' not in ev('tipOf(row(53, "Tough Jerky"))'))
ex('rec(53).vs = "117:25;2512:0:x"')
check('5F paid for with something else', '[Rough Arrow]=other cost' in ev('page(53)') and 'other than coin' in ev('tipOf(row(53, "Rough Arrow"))'), ev('page(53)'))
# (0.1.908) what such a thing costs, where it was read: kept in the string and shown
ex('C_CurrencyInfo = { GetCurrencyInfo = function(id) return FAVOR[id] end }; FAVOR = { [1901] = { name = "Merchant\'s Favor", iconFileID = 4000, quantity = 55 } }')
ex('ns.Theme.textDim = ns.Theme.textDim or { 0.6, 0.6, 0.65 }')
check('5F1 with no cost on file the words are dim', ev('row(53, "Rough Arrow").color ~= nil') is True)
ex('rec(53).vs = "117:25;2512:0:x:45c1901"')
check('5F2 a price in a currency on file: the amount and its picture, not dimmed', "[Rough Arrow]=45 |T4000:12:12:0:0|t" in ev('page(53)') and ev('row(53, "Rough Arrow").color') is None, ev('page(53)'))
check('5F3 its tooltip names the currency', "Paid for with 45 Merchant's Favor." in ev('tipOf(row(53, "Rough Arrow"))') and 'other than coin' not in ev('tipOf(row(53, "Rough Arrow"))'), ev('tipOf(row(53, "Rough Arrow"))'))
ex('rec(53).vs = "117:25;2512:300:lx:45c1901+2i117"')
check('5F4 coin, a currency and things together', "[Rough Arrow]=|cff9a9aa5limited|r   300c  45 |T4000:12:12:0:0|t  2 |T" in ev('page(53)') and "45 Merchant's Favor and 2 Tough Jerky" in ev('tipOf(row(53, "Rough Arrow"))'), (ev('page(53)'), ev('tipOf(row(53, "Rough Arrow"))')))
ex('FAVOR = {}')
check('5F5 a currency the game does not know now: the words of before', '[Rough Arrow]=|cff9a9aa5limited|r   other cost' in ev('page(53)') and 'other than coin' in ev('tipOf(row(53, "Rough Arrow"))'), ev('page(53)'))
check('5F6a a cost with one part unreadable is no cost at all', ev('N.Sells({ vs = "7:0:x:45c1901+9" })[1].cost') is None and ev('N.Cost("45c1901+")[1].n') == 45 and ev('N.Cost("+")') is None)
check('5F6 junk for a cost reads as no cost, the thing still listed', ev('#N.Sells({ vs = "7:0:x:45c" })') == 1 and ev('N.Sells({ vs = "7:0:x:45c" })[1].cost') is None and ev('N.Sells({ vs = "7:0:x:45c" })[1].other') is True and ev('N.Sells({ vs = "7:0:x" })[1].cost') is None and ev('N.Sells({ vs = "7:0:x:45c1901" })[1].cost[1].n') == 45
      and ev('N.Sells({ vs = "7:0:x:45c1901" })[1].cost[1].kind') == 'c' and ev('N.Sells({ vs = "7:0:x:3i20+1c5" })[1].cost[2].id') == 5)
ex('FAVOR = { [1901] = { name = "Merchant\'s Favor", iconFileID = 4000, quantity = 55 } }')
ex('ns.MerchantPay = { Parts = function(i, bare) return SHOP[i].costs or {} end }')
ex('SHOP = { { id = 117, price = 25 }, { id = 2512, price = 0, ext = true, costs = { { n = 45, kind = "c", id = 1901 } } }, { id = 159, price = 9, ext = true, avail = 1, costs = { { n = 3, kind = "i", id = 117 }, { n = 1, kind = "c", id = 1901 } } }, { id = 4000, price = 0, ext = true, costs = { { n = 45 } } }, { id = 4001, price = 0, ext = true } }')
check('5F7 read from the window: the cost after the marks, whole or not at all', ev('(N.ReadStock())') == '117:25;2512:0:x:45c1901;159:9:lx:3i117+1c1901;4000:0:x;4001:0:x', ev('(N.ReadStock())'))
ex('ns.MerchantPay = { Parts = function() error("no") end }')
check('5F8 a reader that fails: the stock is read as before', ev('(N.ReadStock())') == '117:25;2512:0:x;159:9:lx;4000:0:x;4001:0:x', ev('(N.ReadStock())'))
ex('ns.MerchantPay = nil; SHOP = {}; rec(53).vs = "117:25;2512:0:x"')
ex('ITEMS[2512] = nil; ASKEDFOR = 0')
check('5G a thing the game has not named yet: dots, and asked for', '|cff6e6e78...|r=other cost' in ev('page(53)') and ev('ASKEDFOR') == 1, (ev('page(53)'), ev('ASKEDFOR')))
ex('ITEMS[2512] = "Rough Arrow"')
ex('local t = {}; for i = 1, 14 do t[i] = (7000 + i) .. ":" .. i end; rec(53).vs = table.concat(t, ";")')
p = ev('page(53)')
check('5H fourteen things: all shown, nothing to open', p.count('c;') + p.count('c') >= 14 and ' more=' not in p and '=14c' in p, p)
ex('local t = {}; for i = 1, 20 do t[i] = (7000 + i) .. ":" .. i end; rec(53).vs = table.concat(t, ";")')
p = ev('page(53)')
check('5I twenty: the first twelve and a row that opens the rest', '=12c' in p and '=13c' not in p and '8 more=' in p and ev('row(53, "8 more").folded') is True, p)
ex('before = CHANGES; row(53, "8 more").onClick()')
p = ev('page(53)')
check('5J opened: all twenty, a row to shut it, the page drawn again', '=20c' in p and 'Show only the first 12=' in p and ev('CHANGES - before') == 1, p)
ex('row(53, "Show only the first 12").onClick()')
check('5K shut again', '=13c' not in ev('page(53)'))
ex('rec(53).vn = 100; N.open[53] = true')
check('5L more than are kept: said, with the heading counting all', 'H:Sells   (100)' in ev('page(53)') and 'The first 20 of 100 are kept=' in ev('page(53)'), ev('page(53)'))
ex('N.open[53] = nil')
check('5M not said while shut', 'are kept' not in ev('page(53)'))
ex('rec(53).vn = nil')
check('5N nothing sold, no heading', 'H:Sells' not in ev('page(50)') and 'H:Sells' not in ev('page(1)') and 'H:Where' not in ev('page(1)'))
check("5O the line under a page's name: title, level, kind", ev('B.PageLine(50, B.view(50))') == 'Innkeeper   ·   Level 30   ·   Humanoid', ev('B.PageLine(50, B.view(50))'))
check('5P with a rank', ev('B.PageLine(52, B.view(52))') == 'Level 55   ·   Elite   ·   Humanoid', ev('B.PageLine(52, B.view(52))'))
check('5Q one you only talk to is never "met in a dungeon"', ev('B.PageLine(9, { np = true, n = "X" })') == ''
      and ev('B.PageLine(9, { n = "X" })') == 'met in a dungeon' and ev('B.PageLine(-9, { n = "X" })') == 'known by name: loot one to learn more')

# ── 6. Yours alone ───────────────────────────────────────────────────────────
ex('SHOP = { { id = 117, price = 25 } }; talk("shared", "MERCHANT_SHOW")')
v = 'B.view(60)'
check("6a with other players' knowledge of it: yours is still there", ev(v + '.shared') is True and ev(v + '.sub') == 'Blacksmith' and ev(v + '.vs') == '117:25'
      and ev(v + '.ro.vendor') is True and ev('#' + v + '.at') == 1 and ev(v + '.np') is True and type(ev(v + '.vt')) in (int, float),
      (ev(v + '.sub'), ev(v + '.vs')))
check('6b and theirs', ev(v + '.z["Far Zone"]') is True and ev(v + '.ag') == 2)
ex('rec(2).ag = 2; ns.commands.bestiary("export")')
out = 'MinimalUIDB.bestiaryOut.r'
check('6c one you only talk to is not set down for sharing', ev(out + '[50]') is None and ev(out + '[53]') is None and ev(out + '[60]') is None and ev(out + '[1]') is not None)
check('6d a creature that sells goes out as a creature alone', ev(out + '[2]') is not None and ev(out + '[2].n') == 'Goblin Trader' and all(
      ev(out + '[2].' + k) is None for k in ('ro', 'sub', 'at', 'vs', 'vn', 'vt', 'np', 'k')), [k for k in ('ro', 'sub', 'at', 'vs', 'vn', 'vt', 'np', 'k') if ev(out + '[2].' + k) is not None])
check('6e "friendly to you" does not go out; hostile and neutral do', ev(out + '[2].ag') is None and ev(out + '[1].ag') == 1 and ev('rec(2).ag') == 2)
check('6f your record keeps everything', ev('rec(2).ro.vendor') is True and ev('rec(2).vs') == '117:25')
check('6g the counts are words with numbers, no names of anyone', all(isinstance(k, str) and isinstance(val, (int, float)) and not any(
      nm in k for nm in ('Anna', 'Smith Bo', 'Dee')) for k, val in ev('MinimalUIDB.npctalk').items()))
check('6h nothing failed at start-up', ev('MinimalUIDB.npcfail') is None)

# ── 7. One that can be attacked, talked to before it was ever looked at ──────
ex('SPOT = { m = 84, x = 0.43216, y = 0.65434, sub = "Trade District" }; talk("bandit", "GOSSIP_SHOW")')
check('7a a creature from the start: not marked as one you only talk to', ev('rec(58)') is not None and ev('rec(58).np') is None and ev('roles(58)') == 'talk', ev('rec(58) and rec(58).np'))
check('7b and its disposition left to what is read of a creature', ev('rec(58).ag') is None, ev('rec(58).ag'))
check('7c the spot is rounded to the nearest ten-thousandth', ev('places(58)') == '84:4322:6543:Trade District', ev('places(58)'))
ex('B.SetShow("all"); B.SetQuery("")')
check('7d it is in the list of creatures, and among the non-hostile too', 'Roadside Bandit=9' in ev('(list())') and 'Roadside Bandit=9' in ev('(search("", "nonhostile"))'))
ex('B.SetShow("all")')

# ── 8. Words of one thing are found in one thing (0.1.906) ───────────────────
# The report: "light hide" found a creature that drops Light Feather and Deviate Hide.
ex("""
ITEMS[9001] = "Deviate Hide"; ITEMS[9002] = "Light Feather"; ITEMS[9003] = "Deviate Scale"; ITEMS[9004] = "Light Hide"
ITEMS[9005] = "Bear Flank"
MinimalUIDB.bestiary[900] = { n = "Deviate Coiler", z = { ["The Wailing Caverns"] = "d" }, lo = 15, hi = 16, k = 2, ag = 1,
    t = "Beast", f = "Wind Serpent", cl = "elite", d = { [9001] = 1, [9002] = 1, [9003] = 1 },
    c = { ["Thunder Bolt"] = 1 }, at = { { m = 1, x = 100, y = 100, s = "Screaming Gully" } }, q = { { t = "The storm fades, little one." } },
    qs = { ["Deviate Hides"] = true } }  -- (as in the saved book of the second report: the quest it is wanted for)
MinimalUIDB.bestiary[901] = { n = "Grizzled Black Bear", z = { ["Loch Modan"] = true }, lo = 13, hi = 14, k = 4, ag = 1,
    t = "Beast", f = "Bear", d = { [9004] = 1, [9005] = 1 } }
B.SetShow("all")
function found(q) local s = search(q); return (s:gsub("=[^;]*", "")) end
""")
check('8a the report: "light hide" finds the bear that drops Light Hide, not the serpent', ev('found("light hide")') == 'Grizzled Black Bear', ev('found("light hide")'))
check('8b either word alone still finds both', ev('found("hide")') == 'Deviate Coiler;Grizzled Black Bear' and 'Deviate Coiler' in ev('found("light")'), (ev('found("hide")'), ev('found("light")')))
check('8c the words in the other order, and parts of words', ev('found("hide light")') == 'Grizzled Black Bear' and ev('found("lig hid")') == 'Grizzled Black Bear', ev('found("hide light")'))
check('8d two words of one drop', ev('found("deviate hide")') == 'Deviate Coiler' and ev('found("light feather")') == 'Deviate Coiler', ev('found("deviate hide")'))
check('8e words of different kinds still go together: rank and type', ev('found("elite beast")') == 'Deviate Coiler', ev('found("elite beast")'))
check('8f a place and a name', ev('found("wailing coiler")') == 'Deviate Coiler' and ev('found("loch bear")') == 'Grizzled Black Bear', ev('found("wailing coiler")'))
check('8g a family and a drop; a drop and a level', ev('found("serpent feather")') == 'Deviate Coiler' and ev('found("hide 13")') == 'Grizzled Black Bear' and ev('found("hide 15-16")') == 'Deviate Coiler', ev('found("hide 13")'))
check('8h a word that could be the name or a drop is tried as both', ev('found("deviate scale coiler")') == 'Deviate Coiler' and ev('found("bear flank black")') == 'Grizzled Black Bear', ev('found("deviate scale coiler")'))
check('8i a dungeon is found by the word with its name, in one piece', ev('found("wailing dungeon")') == 'Deviate Coiler' and ev('found("dungeon")') == 'Deviate Coiler', ev('found("wailing dungeon")'))
check('8j two drops of one creature named together are NOT one thing', ev('found("feather scale")') == '' and ev('found("flank hide")') == '', ev('found("feather scale")'))
check('8k a cast and a drop: different kinds, so together', ev('found("thunder hide")') == 'Deviate Coiler', ev('found("thunder hide")'))
check('8l a line it says is one piece: both words in it', ev('found("fades little")') == 'Deviate Coiler', ev('found("fades little")'))
check('8m who sells a thing is still found by two words of its name, not by words of two wares', ev('found("rough arrow")') == ev('found("arrow")') and ev('found("arrow")') != '' and ev('found("rough jerky")') == '', (ev('found("rough arrow")'), ev('found("arrow")'), ev('found("rough jerky")')))
check('8m2 its name and what it is; where it stands and what it drops', ev('found("coiler beast")') == 'Deviate Coiler' and ev('found("gully hide")') == 'Deviate Coiler' and ev('found("screaming gully")') == 'Deviate Coiler', (ev('found("coiler beast")'), ev('found("gully hide")')))
T2 = 'B.Search.Together'
ex("""PCS = { { c = "name", t = "deviate coiler" }, { c = "thing", t = "deviate hide" }, { c = "thing", t = "light feather" }, { c = "is", t = "beast" } }""")
check('8n the rule itself: no words; one word; a word nowhere', ev(T2 + '(PCS, {})') is True and ev(T2 + '(PCS, { "feather" })') is True and ev(T2 + '(PCS, { "wolf" })') is False)
check('8o two words of two things: no; of one thing: yes', ev(T2 + '(PCS, { "light", "hide" })') is False and ev(T2 + '(PCS, { "light", "feather" })') is True)
check('8p a word first given to the wrong kind is given again', ev(T2 + '(PCS, { "deviate", "hide", "coiler" })') is True and ev(T2 + '(PCS, { "coiler", "deviate", "feather" })') is True)
check('8q three words, the third in neither thing the first two share', ev(T2 + '(PCS, { "deviate", "hide", "feather" })') is False)
check('8r the same word twice', ev(T2 + '(PCS, { "light", "light" })') is True)
# (0.1.909, the second report: with the quest on the serpent's record, "hide" is in a quest and "light" in a drop)
G2 = 'B.Search.Grade'
ex("""PCS2 = { { c = "name", t = "deviate coiler" }, { c = "thing", t = "deviate hide" }, { c = "thing", t = "light feather" }, { c = "quest", t = "deviate hides" } }
BEAR = { { c = "name", t = "grizzled black bear" }, { c = "thing", t = "light hide" } }""")
check('8s the serpent as on file: the words are only spread over a drop and a quest', ev(T2 + '(PCS2, { "light", "hide" })') is True and ev(G2 + '(PCS2, { "light", "hide" })') == 1)
check('8t the bear: both words in one thing, a close find', ev(G2 + '(BEAR, { "light", "hide" })') == 2 and ev(G2 + '(BEAR, { "hide", "light" })') == 2)
check('8u one word, or none, is never "spread"; words nowhere are no find', ev(G2 + '(PCS2, { "hide" })') == 2 and ev(G2 + '(PCS2, {})') == 2 and ev(G2 + '(PCS2, { "light", "wolf" })') is None
      and ev(G2 + '(PCS2, { "feather", "scale" })') is None)
check('8v the best of what was found: the close finds alone when there is one, else all', ev('#B.Search.Best({ { id = 1, grade = 1 }, { id = 2, grade = 2 }, { id = 3, grade = 1 } })') == 1
      and ev('B.Search.Best({ { id = 1, grade = 1 }, { id = 2, grade = 2 } })[1].id') == 2 and ev('#B.Search.Best({ { id = 1, grade = 1 }, { id = 3, grade = 1 } })') == 2 and ev('#B.Search.Best({})') == 0)
check('8w in the list: with nothing close, what is spread is shown', ev('found("light hides")') == 'Deviate Coiler' and ev('found("thunder hide")') == 'Deviate Coiler', ev('found("light hides")'))
check('8x a level beside the words does not make a spread find close', ev('found("light hide 15-16")') == 'Deviate Coiler' and ev('found("light hide 13")') == 'Grizzled Black Bear', ev('found("light hide 15-16")'))
ex('B.SetQuery("")')

# ── 9. A name the game has not fetched yet (0.1.928) ──────────────────────
# The report: "light hide wasn't showing up as any results. i had to find the bear, expand the <20% list, and then the
# search results started working". The game names a thing only once it has fetched it this session; until now this
# stand-in named everything at once, which is why 8a passed while the game found nothing.
ex("""
NAMES, ASKED, ASKS = {}, {}, 0        -- (NAMES: what a thing will be called once the game has fetched it)
local nameOf = C_Item.GetItemNameByID
C_Item.GetItemNameByID = function(id) return nameOf(id) end
C_Item.RequestLoadItemDataByID = function(id) ASKED[id] = (ASKED[id] or 0) + 1; ASKS = ASKS + 1 end
function unfetch(id) NAMES[id] = ITEMS[id]; ITEMS[id] = nil end
function arrive(id, how, ok)             -- the game's answer, by either of its two events
    if ok ~= false then ITEMS[id] = NAMES[id] end
    fire(how or "ITEM_DATA_LOAD_RESULT", id, ok ~= false)
end
REFRESH = 0
local old = B.Refresh
B.Refresh = function(self) REFRESH = REFRESH + 1; return old(self) end
function noted(what) return (MinimalUIDB.bestsearch or {})[what] or 0 end
SR = B.Search
ITEMS[9010] = "Thick Spider Silk"; ITEMS[9011] = "Spider Ichor"; ITEMS[9012] = "Gooey Leg"
MinimalUIDB.bestiary[902] = { n = "Forest Lurker", z = { ["Loch Modan"] = true }, lo = 11, hi = 12, k = 2, ag = 1, t = "Beast", f = "Spider",
    d = { [9010] = 1, [9011] = 1 }, l = { [9012] = 1 } }
MinimalUIDB.bestiary[903] = { n = "Cliff Lurker", z = { ["Loch Modan"] = true }, lo = 14, hi = 15, k = 1, ag = 1, t = "Beast", f = "Spider",
    d = { [9010] = 1 } }
unfetch(9010); unfetch(9012)
""")
check('9a the report: a drop the game has not named yet is not found at the first asking', ev('found("spider silk")') == '', ev('found("spider silk")'))
check('9b what the creature is otherwise known by is still found meanwhile', ev('found("lurker")') == 'Cliff Lurker;Forest Lurker' and ev('found("ichor")') == 'Forest Lurker', ev('found("lurker")'))
ex('run(0.02)')
check('9c the game is asked for each such thing, once, though two creatures drop it and it was looked for three times', ev('ASKED[9010]') == 1 and ev('ASKED[9012]') == 1, (ev('ASKED[9010]'), ev('ASKED[9012]')))
check('9d a thing with a name is not asked for', ev('ASKED[9011]') is None and ev('ASKED[9004]') is None)
ex('REFRESH = 0; B.SetQuery("spider silk"); REFRESH = 0; arrive(9010); run(0.01)')
check('9e the name comes: the list is not drawn again in that very instant', ev('REFRESH') == 0, ev('REFRESH'))
ex('run(0.3)')
check('9f but a moment later, by itself, once', ev('REFRESH') == 1, ev('REFRESH'))
check('9g and both creatures that drop it are found now', ev('(list())').replace('=11-12', '').replace('=14-15', '') == 'Cliff Lurker;Forest Lurker', ev('(list())'))
check('9h the record says it was asked for and that it came', ev('noted("a name not fetched: asked for")') >= ev('ASKS') and ev('ASKS') >= 2 and ev('noted("a name came after the asking")') == 1, (ev('noted("a name not fetched: asked for")'), ev('noted("a name came after the asking")')))
ex('B.SetQuery(""); REFRESH = 0; arrive(9012, "GET_ITEM_INFO_RECEIVED"); run(0.5)')
check('9i a name that comes with no search on draws nothing again', ev('REFRESH') == 0, ev('REFRESH'))
check('9j and is found at the next search (the other event of the game answers as well)', ev('found("gooey leg")') == 'Forest Lurker', ev('found("gooey leg")'))
ex('C0 = noted("a name came after the asking"); arrive(9012); arrive(9012, "GET_ITEM_INFO_RECEIVED"); run(0.5)')
check('9j2 the game\'s two events for one thing count as one answer', ev('noted("a name came after the asking")') == ev('C0') and ev('C0') == 2, (ev('C0'), ev('noted("a name came after the asking")')))
ex('ASKS = 0; found("spider silk"); found("gooey"); run(1)')
check('9k nothing is asked for again once it has a name', ev('ASKS') == 0, ev('ASKS'))
ex('''ITEMS[9020] = "Early Bird"; unfetch(9020)
MinimalUIDB.bestiary[911] = { n = "Dawn Hawk", z = { ["Loch Modan"] = true }, lo = 9, hi = 9, k = 1, ag = 1, t = "Beast", d = { [9020] = 1 } }
ASKS = 0; found("dawn hawk"); arrive(9020); run(0.5)''')
check('9k2 a name that comes while the thing still waits its turn is not asked for after all', ev('ASKED[9020]') is None and ev('ASKS') == 0 and ev('found("early bird")') == 'Dawn Hawk', (ev('ASKED[9020]'), ev('ASKS')))
# a whole book of things at once: in batches
ex("""
local d = {}
for i = 1, 100 do ITEMS[9100 + i] = "Bulk Nr" .. i; unfetch(9100 + i); d[9100 + i] = 1 end
MinimalUIDB.bestiary[904] = { n = "Hoarder", z = { ["Loch Modan"] = true }, lo = 20, hi = 20, k = 1, ag = 1, t = "Humanoid", d = d }
ASKS = 0
""")
ex('B.SetQuery("bulk"); B.ListData()')
check('9l a hundred things with no name: none asked for inside the look itself', ev('ASKS') == 0, ev('ASKS'))
ex('run(0.02)')
check('9m then a batch', ev('ASKS') == ev('SR.BATCH') and ev('SR.BATCH') < 100, ev('ASKS'))
ex('run(0.05)')
check('9n and the next one a pace later', ev('ASKS') == 2 * ev('SR.BATCH'), ev('ASKS'))
ex('run(0.5)')
check('9o until every one has been asked for, each once', ev('ASKS') == 100 and ev('ASKED[9101]') == 1 and ev('ASKED[9200]') == 1, ev('ASKS'))
ex('REFRESH = 0; for i = 1, 50 do arrive(9100 + i) end; run(0.01)')
ex('run(0.4)')
check('9p fifty names in one instant draw the list again once', ev('REFRESH') == 1, ev('REFRESH'))
ex('for i = 51, 100 do arrive(9100 + i) end; B.SetQuery(""); REFRESH = 0; run(0.4)')
check('9p2 a search ended while names were coming in: nothing drawn again for them', ev('REFRESH') == 0, ev('REFRESH'))
check('9q and the creature is found by any of them', ev('found("bulk nr77")') == 'Hoarder' and ev('found("nr100")') == 'Hoarder' and ev('found("nr101")') == '', ev('found("bulk nr77")'))
# a name that never comes
ex("""
ITEMS[9300] = "Slow Pelt"; unfetch(9300); ITEMS[9301] = "Quick Claw"
MinimalUIDB.bestiary[905] = { n = "Marsh Cat", z = { ["Loch Modan"] = true }, lo = 21, hi = 21, k = 1, ag = 1, t = "Beast", d = { [9300] = 1, [9301] = 1 } }
CALLS, COUNTED = 0, 9301                -- (how often a creature's text is put together: its named drop is asked about each time)
local nm = C_Item.GetItemNameByID
C_Item.GetItemNameByID = function(id) if id == COUNTED then CALLS = CALLS + 1 end return nm(id) end
""")
ex('found("marsh cat"); CALLS = 0; found("marsh cat")')
check('9r0 a thing still waiting its turn to be asked for: the text is not kept either', ev('CALLS') == 1, ev('CALLS'))
ex('run(1); CALLS = 0; found("marsh cat"); found("marsh cat")')
check('9r while a name may still come, the creature\'s text is put together at every look', ev('CALLS') == 2, ev('CALLS'))
ex('ITEMS[9300] = NAMES[9300]')
check('9s so a name that turns up with no word from the game is found at the next look', ev('found("slow pelt")') == 'Marsh Cat', ev('found("slow pelt")'))
ex("""ITEMS[9302] = "Never Named"; unfetch(9302); ITEMS[9304] = "Sharp Fang"; COUNTED = 9304
MinimalUIDB.bestiary[910] = { n = "Fen Cat", z = { ["Loch Modan"] = true }, lo = 23, hi = 23, k = 1, ag = 1, t = "Beast", d = { [9302] = 1, [9304] = 1 } }""")
GAVE = 'noted("a name asked for and not answered in 10 s: no longer waited for")'
ex('found("fen cat"); run(SR.GIVEUP - 1); CALLS = 0; found("fen cat")')
check('9t a thing asked for is waited for nearly ten seconds', ev('CALLS') == 1 and ev('SR.gaveUp == nil or SR.gaveUp[9302] == nil') is True, (ev('CALLS'), ev('SR.GIVEUP')))
ex('run(1.5); found("fen cat"); G1 = ' + GAVE + '; CALLS = 0; found("fen cat"); found("fen cat"); found("fen cat")')
check('9u then no longer: the text is kept, and the record says so once for it', ev('CALLS') == 0 and ev('SR.gaveUp[9302]') is True and ev(GAVE) == ev('G1') and ev('G1') >= 1, (ev('CALLS'), ev(GAVE), ev('G1')))
check('9v what it is otherwise known by is found all the same', ev('found("sharp fang")') == 'Fen Cat' and ev('found("never named")') == '', ev('found("sharp fang")'))
ex('B.SetQuery("never named"); REFRESH = 0; arrive(9302); run(0.4); R2 = REFRESH')
check('9w a name that comes after the giving up still mends the text and draws the list again', ev('R2') == 1 and ev('found("never named")') == 'Fen Cat', (ev('R2'), ev('found("never named")')))
# the game answers, and has no name for it
ex("""ITEMS[9303] = "Ghost Thing"; unfetch(9303); MinimalUIDB.bestiary[905].d[9303] = 1""")
ex('MinimalUIDB.bestiary[906] = { n = "Bog Thing", z = { ["Loch Modan"] = true }, lo = 22, hi = 22, k = 1, ag = 1, t = "Elemental", d = { [9303] = 1, [9301] = 1 } }')
ex('MinimalUIDB.bestiary[912] = { n = "Bog Mite", z = { ["Loch Modan"] = true }, lo = 22, hi = 22, k = 1, ag = 1, t = "Beast", d = { [9303] = 1 } }')   # (a second creature with the same thing: still one line in the record)
ex('COUNTED = 9301; found("bog thing"); run(0.1); ASKS = 0; arrive(9303, nil, false); run(0.4); CALLS = 0; found("bog thing"); found("bog thing"); found("bog thing")')
check('9x a thing the game answers for without a name is not waited for, nor asked for again', ev('ASKS') == 0 and ev('CALLS') == 1 and ev('noted("a thing the game answered for and still does not name")') == 1, (ev('ASKS'), ev('CALLS'), ev('noted("a thing the game answered for and still does not name")')))
# a vendor's ware
ex("""ITEMS[9400] = "Fine Thread"; unfetch(9400)
MinimalUIDB.bestiary[907] = { n = "Tailor Supplies", np = true, ro = { vendor = true }, lo = 10, hi = 10, z = { ["Loch Modan"] = true }, vs = "9400:50" }
ASKS = 0""")
check('9y a ware with no name yet: not found, and asked for', ev('found("fine thread")') == '' and (ex('run(0.02)') or ev('ASKED[9400]')) == 1, (ev('found("fine thread")'), ev('ASKED[9400]')))
ex('B.SetQuery("fine thread"); arrive(9400); run(0.4)')
check('9z and found once it has one', ev('found("fine thread")') == 'Tailor Supplies', ev('found("fine thread")'))
# a hidden number, a game that says less
ex("""ITEMS[9500] = "Odd Bit"; unfetch(9500)
MinimalUIDB.bestiary[908] = { n = "Odd One", z = { ["Loch Modan"] = true }, lo = 5, hi = 5, k = 1, ag = 1, t = "Beast", d = { [9500] = 1, [9301] = 1 } }
KEPT = C_Item.RequestLoadItemDataByID; C_Item.RequestLoadItemDataByID = nil; ASKS = 0""")
ex('found("odd one"); run(0.1); CALLS = 0; found("odd one"); found("odd one")')
check('9A a game with no way to ask: the text is kept as it is and the record says why', ev('CALLS') == 0 and ev('noted("a name not fetched: no way to ask for it")') == 1 and ev('found("odd one")') == 'Odd One', (ev('CALLS'), ev('noted("a name not fetched: no way to ask for it")')))
ex('B.SetQuery("odd bit"); REFRESH = 0; arrive(9500); run(0.4); R3 = REFRESH')
check('9B its name coming by itself still mends it', ev('R3') == 1 and ev('found("odd bit")') == 'Odd One', (ev('found("odd bit")'), ev('R3')))
ex('C_Item.RequestLoadItemDataByID = KEPT')
check('9C an answer for a thing nobody waits for, or one that is no plain number, does nothing', ev('pcall(SR.Arrived, 424242)') is True and ev('pcall(SR.Arrived, nil)') is True and ev('pcall(SR.Arrived, SECRET(1))') is True and ev('SR.Want(SECRET(1), 1, 0)') is False and ev('SR.Want("x", 1, 0)') is False)
ex("""local t = C_Timer; C_Timer = nil
ITEMS[9600] = "Last Bit"; unfetch(9600)
MinimalUIDB.bestiary[909] = { n = "Last One", z = { ["Loch Modan"] = true }, lo = 5, hi = 5, k = 1, ag = 1, t = "Beast", d = { [9600] = 1 } }
ASKS = 0; found("last bit"); A1 = ASKS; B.SetQuery("last bit"); REFRESH = 0; arrive(9600); R1 = REFRESH; C_Timer = t""")
check('9D a game without timers: asked for at once, drawn again at once', ev('A1') == 1 and ev('R1') == 1 and ev('found("last bit")') == 'Last One', (ev('A1'), ev('R1')))
ex('B.SetQuery("")')

# ── 10. Where in its zone a creature was seen (0.1.1072; the Arena thread's) ─
# The player, of the Arena's zones: "can we split zones up a bit? do we have data enough in the bestiary to have subzones like Jasperlode Mine
# instead of elwynn forest spanning 14 levels". There was none: written down from here on, read by nothing yet.
ex("""
function one(id, n, sub, zone) SPOT.sub, SPOT.zone = sub, zone or "Elwynn Forest"; NPCS = { target = { id = id, guid = "Creature-0-1-2-3-" .. id .. "-0000" .. n, name = "Mine Kobold", level = 8, kind = "Humanoid", react = 2, can = true } }; fire("PLAYER_TARGET_CHANGED") end
function subs(id) local t = {}; for k, z in pairs(rec(id).sz or {}) do t[#t + 1] = k .. "=" .. z end; table.sort(t); return table.concat(t, " | ") end
before = CHANGES; one(70, "A1", "Jasperlode Mine"); firstSub, saidSub, zoneSub = subs(70), CHANGES - before, rec(70).z["Elwynn Forest"]
before = CHANGES; one(70, "A1", "Stone Cairn Lake"); sameOne = subs(70)
one(70, "A2", "Jasperlode Mine"); before = CHANGES; one(70, "A3", "Jasperlode Mine"); sameSub, saidSame = subs(70), CHANGES - before
one(70, "A4", ""); one(70, "A5", "Elwynn Forest"); one(70, "A6", nil); noSub = subs(70)
before = CHANGES; one(70, "A7", "Stone Cairn Lake"); saidNew = CHANGES - before; one(70, "A8", "Thelsamar", "Loch Modan"); two = subs(70)
for i = 1, 6 do one(70, "B" .. i, "Camp " .. i) end; most = 0; for _ in pairs(rec(70).sz) do most = most + 1 end
IsInInstance = function() return true, "party" end; GetInstanceInfo = function() return "Deep Hall" end
one(72, "C1", "The Long Room"); inside, insideZ = rec(72).sz, rec(72).z["Deep Hall"]
IsInInstance, GetInstanceInfo = nil, nil
odd = { B.AddSub(nil, "Z", "S"), B.AddSub({}, nil, "S"), B.AddSub({}, "Z", nil), B.AddSub({}, "Z", SECRET("S")), B.AddSub({ sz = "x" }, "Z", "S") }
one(60, "D1", "The Smithy", "Far Zone"); viewSub = B.view(60).sz and B.view(60).sz["The Smithy"]; viewShared = B.view(60).shared
ns.commands.bestiary("export"); outSz, outThere, keptSz = MinimalUIDB.bestiaryOut.r[70].sz, MinimalUIDB.bestiaryOut.r[70].n, subs(70) ~= ""
SPOT.sub, SPOT.zone = "Trade District", nil
""")
check('10a a creature first seen: the subzone you stand in is written down with its zone', ev('firstSub') == 'Jasperlode Mine=Elwynn Forest' and ev('saidSub') >= 1 and ev('zoneSub') is True, (ev('firstSub'), ev('saidSub')))
check('10b the same one seen again elsewhere adds nothing; another of its kind in the same subzone adds nothing and says nothing; no subzone, or one named as the zone, is none',
      ev('sameOne') == 'Jasperlode Mine=Elwynn Forest' and ev('sameSub') == 'Jasperlode Mine=Elwynn Forest' and ev('saidSame') == 0 and ev('noSub') == 'Jasperlode Mine=Elwynn Forest', (ev('sameOne'), ev('sameSub'), ev('saidSame'), ev('noSub')))
check('10c another of its kind elsewhere adds that place, which is said as a change, each with the zone it lies in; six at most',
      ev('saidNew') == 1 and ev('two') == 'Jasperlode Mine=Elwynn Forest | Stone Cairn Lake=Elwynn Forest | Thelsamar=Loch Modan' and ev('most') == 6 and ev('B.SUB_MOST') == 6, (ev('two'), ev('most')))
check('10d never inside an instance, whose zone is kept as before; nothing odd is written or breaks',
      ev('inside') is None and ev('insideZ') == 'party' and [ev('odd[%d]' % i) for i in range(1, 6)] == [False, False, False, False, True], (ev('inside'), ev('insideZ'), [ev('odd[%d]' % i) for i in range(1, 6)]))
check("10e yours alone: on what is shown of a creature others know too, and never set down for sharing", ev('viewSub') == 'Far Zone' and ev('viewShared') is True and ev('outSz') is None and ev('outThere') == 'Mine Kobold' and ev('keptSz') is True
      and ev('B.OWN_ONLY.sz') is True, (ev('viewSub'), ev('viewShared'), ev('outSz'), ev('outThere')))

# (0.1.1075, the main thread's: how many of a creature were first seen in each subzone, beside the subzone's zone, so that one seen once at a
# place's edge can be told from those that live there. r.sn, a list of its own: r.sz is as the Arena thread wrote it.)
# (0.1.1076: with six on file the least seen makes room for a new place, between equals the later by name. The Arena thread, of the six that
# never gave way: "a later real home can never enter". So of the six camps above, each seen once, the fourth put out Thelsamar, the fifth Stone
# Cairn Lake and the sixth the fifth; the mine, seen three times, stays.)
ex("""
function cnt(id, sub) local t = rec(id).sn; return type(t) == "table" and t[sub] or nil end
function lay(r) local t = {}; for k, z in pairs(r.sz or {}) do t[#t + 1] = k .. ":" .. tostring(type(r.sn) == "table" and r.sn[k] or nil) end; table.sort(t); return table.concat(t, " | ") end
function kept(r) local n = 0; for _ in pairs(r.sn or {}) do n = n + 1 end; return n end
p1, nKept = lay(rec(70)), kept(rec(70))
before = CHANGES; one(70, "E1", "Jasperlode Mine"); fullCount, saidCount = cnt(70, "Jasperlode Mine"), CHANGES - before
one(70, "E1", "Jasperlode Mine"); sameAgain = cnt(70, "Jasperlode Mine")
one(70, "E2b", ""); one(70, "E2c", "Elwynn Forest"); noPlace, p2 = cnt(70, "") or cnt(70, "Elwynn Forest"), lay(rec(70))
before = CHANGES; one(70, "E2", "Camp 5"); p3, saidRoom, zoneRoom = lay(rec(70)), CHANGES - before, rec(70).sz["Camp 5"]

f = {}; for _, k in ipairs({ "A", "B", "C", "D", "E", "F" }) do B.AddSub(f, "Z", k) end
for i = 1, 3 do B.AddSub(f, "Z", "A"); B.AddSub(f, "Z", "B"); B.AddSub(f, "Z", "F") end; B.AddSub(f, "Z", "D")
f0 = lay(f); madeRoom = B.AddSub(f, "Y", "Home"); f1, homeZone, goneE, goneEz, f1n = lay(f), f.sz["Home"], f.sn["E"], f.sz["E"], kept(f)
B.AddSub(f, "Y", "Home"); B.AddSub(f, "Y", "Home"); B.AddSub(f, "Z", "Stray"); f2 = lay(f)
B.AddSub(f, "Z", "Stray2"); f3 = lay(f)
B.AddSub(f, "Z", "E"); f4, f4n = lay(f), kept(f)

function six(sn) return { sz = { A = "Z", B = "Z", C = "Z", D = "Z", E = "Z", F = "Z" }, sn = sn } end
g = six({ A = 2, B = 2, C = 2, D = 2, F = 2 }); B.AddSub(g, "Z", "G"); g1 = lay(g)
g = six({ A = 2, B = 2, C = "many", D = 2, E = 2, F = 2 }); B.AddSub(g, "Z", "G"); g2 = lay(g)
g = six({ A = 2, B = 0, C = 2, D = 2, E = 2, F = 2 }); B.AddSub(g, "Z", "G"); g3 = lay(g)
g = six(nil); B.AddSub(g, "Z", "G"); g4 = lay(g)
g = six({ A = 2, B = 2, C = 2, D = 2, E = 2, F = 2 }); g.sz["H"], g.sz["I"] = "Z", "Z"; B.AddSub(g, "Z", "G"); g5 = lay(g)
was = B.SUB_MOST; B.SUB_MOST = 0; g = {}; none = B.AddSub(g, "Z", "G"); g6 = lay(g); B.SUB_MOST = was

rec(70).sn = nil; one(70, "E3", "Camp 1"); oldOne, oldOther, oldZone = cnt(70, "Camp 1"), cnt(70, "Jasperlode Mine"), rec(70).sz["Camp 1"]
rec(70).sn = "x"; one(70, "E4", "Camp 1"); spoilt = cnt(70, "Camp 1")
rec(70).sn["Camp 1"] = "many"; one(70, "E5", "Camp 1"); spoiltOne = cnt(70, "Camp 1")
one(70, "E5b", "Camp 1"); goesOn = cnt(70, "Camp 1")
rec(70).sn["Camp 2"] = 0; one(70, "E5c", "Camp 2"); underOne = cnt(70, "Camp 2")
IsInInstance = function() return true, "party" end; GetInstanceInfo = function() return "Deep Hall" end
one(70, "E6", "Camp 1"); insideCount = cnt(70, "Camp 1")
IsInInstance, GetInstanceInfo = nil, nil
fresh = {}; madeNew, madeN = B.AddSub(fresh, "Z", "S"), fresh.sn and fresh.sn["S"]; madeAgain, madeN2 = B.AddSub(fresh, "Z", "S"), fresh.sn["S"]
one(60, "E7", "The Smithy", "Far Zone"); viewN = B.view(60).sn and B.view(60).sn["The Smithy"]
ns.commands.bestiary("export"); outSn, outThere2 = MinimalUIDB.bestiaryOut.r[70].sn, MinimalUIDB.bestiaryOut.r[70].n
SPOT.sub, SPOT.zone = "Trade District", nil
""")
check('10f each one first seen in a subzone on file is counted there, and of the camps each later one took the place of the least seen, the later by name; the mine stays; a count for every place kept and no other',
      ev('p1') == 'Camp 1:1 | Camp 2:1 | Camp 3:1 | Camp 4:1 | Camp 6:1 | Jasperlode Mine:3' and ev('nKept') == 6, (ev('p1'), ev('nKept')))
check('10g with six places on file a known one still counts, puts nothing out and says nothing; the same one looked at again is not counted twice; no subzone is none and puts nothing out',
      ev('fullCount') == 4 and ev('saidCount') == 0 and ev('sameAgain') == 4 and ev('noPlace') is None and ev('p2') == 'Camp 1:1 | Camp 2:1 | Camp 3:1 | Camp 4:1 | Camp 6:1 | Jasperlode Mine:4', (ev('fullCount'), ev('saidCount'), ev('sameAgain'), ev('noPlace'), ev('p2')))
check('10h a new place with six on file comes in at one with its zone, said as a change, and the least seen goes',
      ev('p3') == 'Camp 1:1 | Camp 2:1 | Camp 3:1 | Camp 4:1 | Camp 5:1 | Jasperlode Mine:4' and ev('saidRoom') == 1 and ev('zoneRoom') == 'Elwynn Forest', (ev('p3'), ev('saidRoom'), ev('zoneRoom')))
check('10i a home found late comes in: the least seen makes room (of two seen once, the later by name) and its count goes with it',
      ev('f0') == 'A:4 | B:4 | C:1 | D:2 | E:1 | F:4' and ev('madeRoom') is True and ev('f1') == 'A:4 | B:4 | C:1 | D:2 | F:4 | Home:1' and ev('homeZone') == 'Y' and ev('goneE') is None and ev('goneEz') is None and ev('f1n') == 6,
      (ev('f0'), ev('madeRoom'), ev('f1'), ev('homeZone'), ev('goneE'), ev('f1n')))
check('10j the home then stays and strays come and go: a stray puts out the least seen, the next stray the first; a place put out comes back at one',
      ev('f2') == 'A:4 | B:4 | D:2 | F:4 | Home:3 | Stray:1' and ev('f3') == 'A:4 | B:4 | D:2 | F:4 | Home:3 | Stray2:1' and ev('f4') == 'A:4 | B:4 | D:2 | E:1 | F:4 | Home:3' and ev('f4n') == 6, (ev('f2'), ev('f3'), ev('f4'), ev('f4n')))
check('10k making room: a place with no number, a spoilt one or one under one stands for one seen; with no numbers at all the later by name goes and none is made up; more than six on file come down to six; a most of nothing keeps nothing',
      ev('g1') == 'A:2 | B:2 | C:2 | D:2 | F:2 | G:1' and ev('g2') == 'A:2 | B:2 | D:2 | E:2 | F:2 | G:1' and ev('g3') == 'A:2 | C:2 | D:2 | E:2 | F:2 | G:1' and ev('g4') == 'A:nil | B:nil | C:nil | D:nil | E:nil | G:1'
      and ev('g5') == 'A:2 | B:2 | C:2 | D:2 | E:2 | G:1' and ev('none') is False and ev('g6') == '', (ev('g1'), ev('g2'), ev('g3'), ev('g4'), ev('g5'), ev('none'), ev('g6')))
check('10l a place on file from before the counts stands for one seen: the next is the second, its zone as it was, the other places untouched; a spoilt list or number, or a number under one, is made anew and goes on',
      ev('oldOne') == 2 and ev('oldOther') is None and ev('oldZone') == 'Elwynn Forest' and ev('spoilt') == 2 and ev('spoiltOne') == 2 and ev('goesOn') == 3 and ev('underOne') == 2, (ev('underOne'), ev('oldOne'), ev('oldOther'), ev('oldZone'), ev('spoilt'), ev('spoiltOne'), ev('goesOn')))
check('10m never counted inside an instance; a new place begins at one and is the only thing said as a change',
      ev('insideCount') == 3 and ev('madeNew') is True and ev('madeN') == 1 and ev('madeAgain') is False and ev('madeN2') == 2, (ev('insideCount'), ev('madeNew'), ev('madeN'), ev('madeAgain'), ev('madeN2')))
check('10n the counts are yours alone too: on what is shown, never set down for sharing', ev('viewN') == 2 and ev('outSn') is None and ev('outThere2') == 'Mine Kobold' and ev('B.OWN_ONLY.sn') is True, (ev('viewN'), ev('outSn'), ev('outThere2')))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
