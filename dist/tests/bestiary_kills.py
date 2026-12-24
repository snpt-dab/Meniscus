"""What counts as a kill: a corpse skinned, a pocket picked, a corpse found lying.

Bestiary.lua WHOLE against the stand-in game of mock.lua, with creatures
that have plain numbers. Read in the game's code (build 1.60.1): LOOT_OPENED
says only "auto loot" and "from an item"; nothing says a window came by
skinning or gathering. So the bestiary goes by the cast of yours that ended
just before the window. That skinning IS a cast with a bar on this game,
and that its end comes before the window, is NOT seen: the record
MinimalUIDB.lootcame says, and section 6 checks that it does.

    PYTHONPATH=<folder with lupa> python dist/tests/bestiary_kills.py [-v]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L
args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
MOCK = io.open(os.path.join(HERE, 'mock.lua'), encoding='utf-8').read()
SRC = io.open(os.environ.get('BESTIARY') or os.path.join(ADDON, 'Bestiary.lua'), encoding='utf-8').read()

STUBS = r'''
function GetRealZoneText() return "Twin Peaks" end
function GetZoneText() return "Twin Peaks" end
function IsInInstance() return false, "none" end
function GetInstanceInfo() return nil, nil end
function strsplit(sep, text)
    local out = {}
    for part in (text .. sep):gmatch("(.-)%" .. sep) do out[#out + 1] = part end
    return unpack(out)
end
time = os.time
WORLD.combat = false
U = {}   -- unit -> { guid =, dead =, tap = }
function G(id, n) return string.format("Creature-0-1-2-3-%d-%010d", id, n) end
function UnitExists(u) return U[u] ~= nil end
function UnitIsPlayer() return false end
function UnitPlayerControlled() return false end
function UnitReaction(u) return U[u] and 2 or nil end
function UnitLevel(u) if u == "player" then return 22 end return U[u] and 20 or nil end
function UnitCreatureType() return SECRET(1) end
function UnitCreatureFamily() return nil end
function UnitClassification() return "normal" end
function UnitIsDead(u) if HIDDEN_DEAD then return SECRET(1) end return U[u] and U[u].dead or false end
function UnitIsTapDenied(u) return U[u] and U[u].tap or false end
function UnitName(u) if u == "player" then return "Tester" end return SECRET(1) end
function UnitGUID(u) if u == "player" then return "Player-1-0001" end return U[u] and U[u].guid or nil end
function UnitCanAttack() return true end
TIP = { [100] = "Boar", [200] = "Wolf", [300] = "Bandit" }
C_TooltipInfo = { GetHyperlink = function(link)
    local id = tonumber(link:match("Creature%-%d+%-%d+%-%d+%-%d+%-(%d+)%-"))
    return { lines = { { leftText = TIP[id] or "Unknown" } } }
end }
SPELLS = { [8613] = "Skinning", [133] = "Fireball", [8042] = "Earth Shock", [921] = "Pick Pocket" }
C_Spell.GetSpellName = function(id) return SPELLS[id] end
LOOTS = {}
function GetNumLootItems() return #LOOTS end
function GetLootSlotLink(i) return "|Hitem:" .. LOOTS[i].item .. "::|h[x]|h" end
function GetLootSourceInfo(i) return LOOTS[i].guid, 1 end
function GetLootSlotInfo(i) return nil, "x" end
ns.Call = function(fn, ...)
    if type(fn) ~= "function" then return end
    local ok, a, b, c, d, e, f = pcall(fn, ...)
    if ok then return a, b, c, d, e, f end
end
ns.Money = function(c) return tostring(c) .. "c" end
KILLS = {}
-- the game's order, as taken for granted: the cast's end, then the window
function open(guid, item) LOOTS = { { item = item or 2589, guid = guid } } fire("LOOT_OPENED", true, false) end
function bar(spell, secs, unit, cg, hide)
    cg = cg or ("cast-" .. clock)
    fire("UNIT_SPELLCAST_START", unit or "player", hide and SECRET(1) or cg, spell)
    run(secs or 2)
    fire("UNIT_SPELLCAST_SUCCEEDED", unit or "player", hide and SECRET(1) or cg, spell)
end
function instant(spell, unit) fire("UNIT_SPELLCAST_SUCCEEDED", unit or "player", "cast-i-" .. clock, spell) end
function rec(id) return MinimalUIDB.bestiary and MinimalUIDB.bestiary[id] end
function k(id) local r = rec(id) return r and r.k or 0 end
function kd(what) return (MinimalUIDB.killdiag or {})[what] or 0 end
function kills() return #KILLS end
function last() local t = MinimalUIDB.lootcame return t and t[#t] or "" end
'''

fails, n = [], [0]
def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra != '' and not ok else ''))

def game():
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(MOCK)
    rt.execute(STUBS)
    load = rt.eval('function(src, name) local f, e = loadstring(src, name); if not f then error(e) end; return f end')
    rt.globals()['__chunk'] = load(SRC, 'Bestiary.lua')
    rt.execute('__chunk("Meniscus", ns)')
    rt.execute('B = ns.modules.Bestiary; B:OnInit({ enabled = true, collapsed = {} }); B.OnKill(function(id) KILLS[#KILLS + 1] = id end); run(1)')
    return rt

SKIN_NONE = 'a window by a cast of yours, on a corpse that was no kill of yours: nothing kept'
SKIN_OWN = 'a window by a cast of yours, on a kill of yours: what it holds kept, no kill counted'

print('1. a corpse skinned that was never fought (the report)')
g = game()
g.execute('bar(8613, 2) open(G(100, 1), 2318)')
check('1a no kill counted, and nobody told of one', g.eval('k(100)') == 0 and g.eval('kills()') == 0, (g.eval('k(100)'), g.eval('kills()')))
check('1b nothing of it kept: no corpse opened, no leather among its loot',
      g.eval('rec(100) == nil or (rec(100).ln == nil and rec(100).l == nil and rec(100).lk == nil)') is True)
check('1c the record says so, with the cast', g.eval('kd(%r)' % SKIN_NONE) == 1 and g.eval('kd("counted when looted")') == 0
      and 'nothing kept' in g.eval('last()') and 'Skinning, with a bar, 0.00 s before' in g.eval('last()')
      and 'still going' not in g.eval('last()'), g.eval('last()'))
g.execute('run(5) bar(8613, 2) open(G(100, 1), 2318)')
check('1d skinned a second time (another piece): still nothing', g.eval('k(100)') == 0 and g.eval('kills()') == 0)
g.execute('run(5) open(G(100, 2), 2589)')
check('1e another corpse of the kind, opened as a corpse: a kill, as before',
      g.eval('k(100)') == 1 and g.eval('kills()') == 1 and g.eval('rec(100).ln') == 1 and g.eval('kd("counted when looted")') == 1)

print('2. a kill of your own, looted and then skinned')
g = game()
g.execute('U.nameplate1 = { guid = G(200, 1) } fire("NAME_PLATE_UNIT_ADDED", "nameplate1") run(1) '
          'U.nameplate1.dead = true fire("UNIT_HEALTH", "nameplate1") run(1)')
check('2a seen to die: counted', g.eval('k(200)') == 1 and g.eval('kills()') == 1 and g.eval('kd("counted when seen dead")') == 1)
g.execute('open(G(200, 1), 2589) run(1)')
check('2b looted: its corpse and what it held, no second kill', g.eval('k(200)') == 1 and g.eval('rec(200).ln') == 1 and g.eval('rec(200).l[2589]') == 1)
g.execute('bar(8613, 2) open(G(200, 1), 2318) run(1)')
check('2c skinned: the leather is kept, as before; no kill, no second corpse',
      g.eval('k(200)') == 1 and g.eval('kills()') == 1 and g.eval('rec(200).ln') == 1 and g.eval('rec(200).l[2318]') == 1 and g.eval('kd(%r)' % SKIN_OWN) == 1)
g.execute('U.nameplate2 = { guid = G(200, 2) } fire("NAME_PLATE_UNIT_ADDED", "nameplate2") run(1) '
          'U.nameplate2.dead = true fire("UNIT_HEALTH", "nameplate2") run(1) bar(8613, 2) open(G(200, 2), 2318)')
check('2d seen to die, nothing on it, skinned: one kill, the leather kept (as before)',
      g.eval('k(200)') == 2 and g.eval('kills()') == 2 and g.eval('rec(200).l[2318]') == 2 and g.eval('rec(200).ln') == 2)

print('3. a kill not seen to die, opened as a corpse')
g = game()
g.execute('open(G(100, 1))')
check('3a counted when looted, as before', g.eval('k(100)') == 1 and g.eval('kills()') == 1 and g.eval('kd("counted when looted")') == 1 and 'a corpse opened' in g.eval('last()'))
g.execute('run(3) bar(8613, 2) open(G(100, 1), 2318)')
check('3b then skinned: the leather kept, no second kill', g.eval('k(100)') == 1 and g.eval('rec(100).l[2318]') == 1)
g = game()
g.execute('instant(8042) run(0.3) open(G(100, 1))')
check('3c a spell with no bar a moment before the window is no gathering', g.eval('k(100)') == 1 and 'Earth Shock, no bar, 0.30 s before' in g.eval('last()'), g.eval('last()'))
g = game()
g.execute('bar(133, 2) run(3) open(G(100, 1))')
check('3d a cast with a bar that ended three seconds before is none either', g.eval('k(100)') == 1)
g = game()
g.execute('bar(133, 2) run(0.9) open(G(100, 1))')
check('3e ... inside the second it is taken for one (said, so the record can show a wrong guess)', g.eval('k(100)') == 0 and 'Fireball, with a bar, 0.90 s before' in g.eval('last()'), g.eval('last()'))
g = game()
g.execute('fire("UNIT_SPELLCAST_START", "player", "c1", 133) run(1) instant(8042) run(0.2) open(G(100, 1))')
check('3f a cast broken off, then a quick spell: no gathering', g.eval('k(100)') == 1)
g = game()
g.execute('fire("UNIT_SPELLCAST_START", "player", "c1", 8613) run(1) open(G(100, 1))')
check('3g a window while a cast is still going: as a corpse, and the record says a cast was going',
      g.eval('k(100)') == 1 and 'a cast with a bar was still going' in g.eval('last()'), g.eval('last()'))
g = game()
g.execute('bar(8613, 2, "target") bar(8613, 2, "nameplate1") bar(8613, 2, "pet") open(G(100, 1))')
check('3h another\'s cast is not yours', g.eval('k(100)') == 1 and 'none this session' in g.eval('last()'), g.eval('last()'))
g = game()
g.execute('fire("UNIT_SPELLCAST_START", "player", "c1", 8613) run(2) fire("UNIT_SPELLCAST_SUCCEEDED", SECRET(1), "c1", 8613) open(G(100, 1))')
check('3i a hidden unit is nobody\'s cast', g.eval('k(100)') == 1)

print('4. hidden values, and a cast known by one sign only')
g = game()
g.execute('bar(8613, 2, "player", nil, true) open(G(100, 1), 2318)')
check('4a the cast\'s own number hidden, the spell plain: known by the spell', g.eval('k(100)') == 0)
g = game()
g.execute('fire("UNIT_SPELLCAST_START", "player", "c1", SECRET(1)) run(2) fire("UNIT_SPELLCAST_SUCCEEDED", "player", "c1", SECRET(1)) open(G(100, 1), 2318)')
check('4b the spell hidden, the cast\'s number plain: known by the number, and the record names no spell',
      g.eval('k(100)') == 0 and 'a hidden spell, with a bar' in g.eval('last()'), g.eval('last()'))
g = game()
g.execute('fire("UNIT_SPELLCAST_START", "player", SECRET(1), SECRET(1)) run(2) fire("UNIT_SPELLCAST_SUCCEEDED", "player", SECRET(1), SECRET(1)) open(G(100, 1), 2318)')
check('4c both hidden: not known for a cast with a bar, counted as before (a known gap)', g.eval('k(100)') == 1)
g = game()
g.execute('fire("UNIT_SPELLCAST_START", "player", "c1", 133) run(20) fire("UNIT_SPELLCAST_SUCCEEDED", "player", "c2", 133) open(G(100, 1))')
check('4d a start long gone is not this cast\'s', g.eval('k(100)') == 1)

print('5. a pocket picked')
g = game()
g.execute('U.target = { guid = G(300, 1) } fire("PLAYER_TARGET_CHANGED") run(1) instant(921) open(G(300, 1), 4537) run(1)')
check('5a a window on a living creature: no kill, nothing kept', g.eval('k(300)') == 0 and g.eval('kills()') == 0
      and g.eval('rec(300) == nil or (rec(300).ln == nil and rec(300).l == nil)') is True
      and g.eval('kd("a window on a living creature: nothing kept")') == 1 and 'living' in g.eval('last()'))
g.execute('U.target.dead = true fire("UNIT_HEALTH", "target") run(1)')
check('5b then killed: one kill', g.eval('k(300)') == 1 and g.eval('kills()') == 1)
g.execute('open(G(300, 1), 2589)')
check('5c and its corpse opened: kept, no second kill', g.eval('k(300)') == 1 and g.eval('rec(300).ln') == 1 and g.eval('rec(300).l[2589]') == 1)
g = game()
g.execute('U.mouseover = { guid = G(300, 2) } instant(921) open(G(300, 2), 4537)')
check('5d the living creature under the mouse', g.eval('k(300)') == 0)
g = game()
g.execute('U.target = { guid = G(300, 1), dead = true } open(G(300, 1), 2589)')
check('5e a dead target opened: a corpse', g.eval('k(300)') == 1)
g = game()
g.execute('HIDDEN_DEAD = true U.target = { guid = G(300, 1) } open(G(300, 1), 2589)')
check('5f whether it lives is hidden: a corpse, as before', g.eval('k(300)') == 1)
g = game()
g.execute('U.target = { guid = G(300, 7) } open(G(300, 1), 2589)')
check('5g another creature is your target, alive: the corpse opened is a corpse', g.eval('k(300)') == 1)

print('6. a corpse found lying, your target as a fight ends')
g = game()
g.execute('U.target = { guid = G(100, 1), dead = true } fire("PLAYER_TARGET_CHANGED") run(1) '
          'WORLD.combat = true fire("PLAYER_REGEN_DISABLED") run(2) WORLD.combat = false fire("PLAYER_REGEN_ENABLED") run(2)')
check('6a not counted, and said once', g.eval('k(100)') == 0 and g.eval('kills()') == 0 and g.eval('kd("seen dead, never seen alive: not counted")') == 1)
g.execute('fire("UNIT_HEALTH", "target") run(1) fire("UNIT_HEALTH", "target")')
check('6b asked again: still not, still said once', g.eval('k(100)') == 0 and g.eval('kd("seen dead, never seen alive: not counted")') == 1)
g.execute('bar(8613, 2) open(G(100, 1), 2318)')
check('6c skinned: nothing', g.eval('k(100)') == 0 and g.eval('kills()') == 0)
g.execute('run(5) open(G(100, 1))')
check('6d opened as a corpse after all: a kill (the loot window\'s road is not shut by the sighting)', g.eval('k(100)') == 1)
g = game()
g.execute('U.target = { guid = G(100, 1) } fire("PLAYER_TARGET_CHANGED") run(1) WORLD.combat = true fire("PLAYER_REGEN_DISABLED") run(2) '
          'U.target.dead = true WORLD.combat = false fire("PLAYER_REGEN_ENABLED") run(2)')
check('6e a target seen alive, dead as the fight ends: counted, as before', g.eval('k(100)') == 1 and g.eval('kd("counted when seen dead")') == 1)
g = game()
g.execute('U.target = { guid = G(100, 1) } fire("PLAYER_ENTERING_WORLD") run(1) U.target.dead = true fire("UNIT_HEALTH", "target")')
check('6f a target kept across a /reload counts as seen alive', g.eval('k(100)') == 1)
g = game()
g.execute('U.nameplate1 = { guid = G(100, 1), tap = true } fire("NAME_PLATE_UNIT_ADDED", "nameplate1") U.nameplate1.dead = true fire("UNIT_HEALTH", "nameplate1")')
check('6g another\'s kill, seen alive: not counted, as before', g.eval('k(100)') == 0)
g = game()
g.execute('HIDDEN_DEAD = true U.target = { guid = G(100, 1) } fire("PLAYER_TARGET_CHANGED") HIDDEN_DEAD = false U.target.dead = true fire("UNIT_HEALTH", "target")')
check('6h whether it lived was hidden when it was first seen: taken as alive (counted, as before)', g.eval('k(100)') == 1)
g = game()
g.execute('for i = 1, 1300 do U.nameplate1 = { guid = G(100, i) } fire("NAME_PLATE_UNIT_ADDED", "nameplate1") end '
          'U.nameplate1 = { guid = G(100, 900), dead = true } fire("UNIT_HEALTH", "nameplate1") '
          'U.nameplate2 = { guid = G(100, 1300), dead = true } fire("UNIT_HEALTH", "nameplate2")')
check('6i many creatures seen: the later ones are still known as seen alive', g.eval('k(100)') == 2, g.eval('k(100)'))

print('7. the record, and a window of several corpses')
g = game()
g.execute('for i = 1, 20 do run(5) open(G(100, i)) end')
check('7a the last twelve windows are kept', g.eval('#MinimalUIDB.lootcame') == 12 and g.eval('k(100)') == 20)
check('7b a line names the creature once its name is known', g.eval('last()').startswith('Boar: a corpse opened'), g.eval('last()'))
g = game()
g.execute('U.nameplate1 = { guid = G(200, 1) } fire("NAME_PLATE_UNIT_ADDED", "nameplate1") U.nameplate1.dead = true fire("UNIT_HEALTH", "nameplate1") run(1) '
          'bar(8613, 2) LOOTS = { { item = 2318, guid = G(200, 1) }, { item = 2318, guid = G(100, 1) }, { item = 783, guid = G(100, 1) } } fire("LOOT_OPENED", true, false)')
check('7c one window by a cast, a kill of yours and a stranger\'s corpse in it: each by its own',
      g.eval('k(200)') == 1 and g.eval('rec(200).l[2318]') == 1 and g.eval('k(100)') == 0 and g.eval('kd(%r)' % SKIN_NONE) == 1 and g.eval('kd(%r)' % SKIN_OWN) == 1)
check('7d a known kill writes no line', g.eval('#MinimalUIDB.lootcame') == 1)
g.execute('run(5) LOOTS = { { item = 1, guid = "GameObject-0-1-2-3-555-0000000001" }, { item = 2, guid = "Item-1-0-4000000012345678" } } fire("LOOT_OPENED", true, true)')
check('7e a chest and an item opened are no creature\'s: nothing', g.eval('kills()') == 1 and g.eval('#MinimalUIDB.lootcame') == 1)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
