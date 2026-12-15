"""What you can't use is left off a quickslot's row (Extras.lua "What you
can't use is left off a row": FU = EX.FlyUse, and buildFlyout).

Asked for (0.1.979): "let's not place potions the character can't use, in
the potions quickpip".

Extras.lua from "Spells on the bag discs" to "Talent points waiting" (the
whole row builder) is run, with the REAL ns.ItemUnusable out of Theme.lua,
against a stand-in game that writes an item's tooltip as the game does:

  * a line for each thing the item needs (a class, a skill and its number,
    a level), RED where the character falls short of it, as on record in
    the saved file's `cantwhy` ("Requires Level 14", "Requires Alchemy
    (50)", "Classes: Rogue");
  * while an item is still being fetched: one red line, "Retrieving item
    information", and nothing from GetItemInfo;
  * the level an item needs is GetItemInfo's fifth value.

What is asked of it: which things have a place on the row, after each thing
that can change it (a level, a skill, a fight, the game still fetching).

    PYTHONPATH=<folder with lupa> python dist/tests/row_usable.py [-v] [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Extras.lua'), encoding='utf-8').read()
TSRC = io.open(os.path.join(ADDON, 'Theme.lua'), encoding='utf-8').read()
GUIDE = io.open(os.path.join(ADDON, 'Guide.lua'), encoding='utf-8').read()
BLOCK = SRC[SRC.index('-- ── Spells on the bag discs'):SRC.index('-- ── Talent points waiting')]
THEME = TSRC[TSRC.index('-- Can this character use the item?'):TSRC.index("-- (0.1.719) What an item's tooltip says")]
OTHER = io.open(os.path.join(HERE, 'disc_spells.py'), encoding='utf-8').read()
WORLD = OTHER[OTHER.index('WORLD = r"""\n') + len('WORLD = r"""\n'):]
WORLD = WORLD[:WORLD.index('\n"""\n')]

# the game, as far as this is about
GAME = r"""
HID = {}
function secret(v) return v == HID end
function issecretvalue(v) return v == HID end
ns.Call = call
LEVEL, CLASS, SKILL = 10, "Rogue", { ["First Aid"] = 1 }
function UnitLevel(u) assert(u == "player") return LEVEL end
-- what a thing needs: id -> { level =, skill = { name, n }, classes = "Mage, Priest" }
NEEDS = {
  [210] = { level = 12 }, [303] = { skill = { "First Aid", 20 } }, [301] = { skill = { "First Aid", 1 } },
  [220] = { classes = "Mage, Priest" }, [110] = { level = 25 }, [200] = { level = 1 },
}
ITEMS[210] = { "Healing Potion", 0, 1, "" }
ITEMS[303] = { "Heavy Linen Bandage", 0, 7, "" }
ITEMS[220] = { "Elixir of the Sages", 0, 2, "" }
ITEMS[110] = { "Roasted Quail", 0, 5, "Food" }
COLOURS, FETCHING, LEVEL_HIDDEN, TIPS, TIPPED = true, {}, false, 0, {}
RED, WHITE, GREEN = { r = 1, g = 0.125, b = 0.125 }, { r = 1, g = 1, b = 1 }, { r = 0, g = 1, b = 0 }
local function idOf(v) return type(v) == "number" and v or tonumber(tostring(v):match("item:(%d+)")) end
local function ln(text, color) return { leftText = text, leftColor = COLOURS and (color or WHITE) or nil } end
C_TooltipInfo = { GetHyperlink = function(link)
  local id = idOf(link)
  local it = id and ITEMS[id]
  if not it then return nil end
  TIPS = TIPS + 1
  TIPPED[id] = (TIPPED[id] or 0) + 1
  if FETCHING[id] then return { lines = { ln("Retrieving item information", RED) } } end
  local nd = NEEDS[id] or {}
  local lines = { ln(it[1]) }
  if nd.classes then lines[#lines + 1] = ln("Classes: " .. nd.classes, not nd.classes:find(CLASS, 1, true) and RED or nil) end
  if nd.skill then
    lines[#lines + 1] = ln(("Requires %s (%d)"):format(nd.skill[1], nd.skill[2]), (SKILL[nd.skill[1]] or 0) < nd.skill[2] and RED or nil)
  end
  if nd.level then lines[#lines + 1] = ln("Requires Level " .. nd.level, LEVEL < nd.level and RED or nil) end
  lines[#lines + 1] = ln("Use: Does what it does.", GREEN)
  return { lines = lines }
end }
C_Item.GetItemInfoInstant = function(v) local t = ITEMS[idOf(v)] if t then return idOf(v), "", "", "", 1, t[2], t[3] end end
C_Item.GetItemInfo = function(v)
  local id = idOf(v)
  if not ITEMS[id] or FETCHING[id] then return nil end
  local need = NEEDS[id] and NEEDS[id].level or 0
  return ITEMS[id][1], "item:" .. id, 1, 1, LEVEL_HIDDEN and HID or need
end
C_Item.GetItemNameByID = function(id) return ITEMS[id] and ITEMS[id][1] end
Enum.ItemClass = { Recipe = 9 }
NOW = 1000
TIMERS = {}
C_Timer = { After = function(d, fn) TIMERS[#TIMERS + 1] = { NOW + d, fn } end }
function runTimers()
  local again = true
  while again do
    again = false
    for i, t in ipairs(TIMERS) do
      if t[1] <= NOW + 1e-9 then table.remove(TIMERS, i); t[2](); again = true; break end
    end
  end
end
function pass(secs)
  for _ = 1, math.floor(secs * 10 + 0.5) do NOW = NOW + 0.1; runTimers() end
end
function send(e, ...)
  for _, f in ipairs(ALL) do
    if f.events[e] and f.scripts.OnEvent then f.scripts.OnEvent(f, e, ...) end
  end
  runTimers()
end
function skipped(name) return MinimalUIDB.flyskip and MinimalUIDB.flyskip[name] end
function skips() local n = 0 for _ in pairs(MinimalUIDB.flyskip or {}) do n = n + 1 end return n end
"""

n, fails = [0], []


def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ('' if got is None or ok else ' | got ' + str(got)))


BAGS = 'BAG = { [200] = 3, [210] = 2, [301] = 5, [303] = 4, [220] = 1, [101] = 6, [110] = 2, [100] = 9 }'


def world(setup='', usable='true', bag=BAGS, theme=True, rows=True):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(WORLD)
    lua.execute(GAME)
    if theme:
        lua.globals().TCODE = THEME
        lua.execute('assert(loadstring(TCODE, "Theme.lua"))()')
    lua.globals().CODE = BLOCK + '\nDISC_, isPotion_, potionRank_, isFood_, foodRank_, buildFlyout_ = DISC, isPotion, potionRank, isFood, foodRank, buildFlyout\n'
    lua.execute('assert(loadstring(CODE, "Extras.lua"))() DISC, isPotion, potionRank, isFood, foodRank, buildFlyout = DISC_, isPotion_, potionRank_, isFood_, foodRank_, buildFlyout_')
    lua.execute('FU = EX.FlyUse')
    lua.execute(bag)
    lua.execute(setup)
    if rows:
        lua.execute('buildFlyout({ name = "Potions", row = "PotionRow", btn = "P", glyph = "g", title = "Potions", is = isPotion, '
                    'rank = potionRank, extra = function(out) DISC.spells("potions", out) end, usable = %s, slot = 1, side = -1, label = "potion row" })' % usable)
        lua.execute('buildFlyout({ name = "Food", row = "FoodRow", btn = "F", glyph = "g", title = "Food and drink", is = isFood, '
                    'rank = foodRank, extra = function(out) DISC.spells("food", out) end, usable = %s, slot = 0, side = -1, label = "food row" })' % usable)
        lua.execute('pass(10)')
    return lua, lua.globals()


def row(lua, p='P'):
    return lua.eval('row("%s")' % p)


def has(lua, id, p='P'):
    return ('thing %d' % id) in row(lua, p).split(', ')


# ── 1. the report: a level 10 rogue with First Aid 1 ────────────────────────
lua, g = world()
check('1a the potions\' row: the potion and the bandage that can be used, strongest kind first', row(lua) == 'thing 200, thing 301', row(lua))
check('1b a potion of a level not reached is not on it', not has(lua, 210))
check('1c nor a bandage needing more First Aid', not has(lua, 303))
check('1d nor an elixir of other classes', not has(lua, 220))
check('1e the food\'s row: what can be eaten and drunk', row(lua, 'F') == 'thing 101, thing 100', row(lua, 'F'))
check('1f food of a level not reached is not on it', not has(lua, 110, 'F'))
check('1g on record, by name, with the red line that said so',
      'Requires Level 12' in str(g.skipped('Healing Potion')) and 'Requires First Aid (20)' in str(g.skipped('Heavy Linen Bandage'))
      and 'Classes: Mage, Priest' in str(g.skipped('Elixir of the Sages')) and 'Requires Level 25' in str(g.skipped('Roasted Quail')),
      (g.skipped('Healing Potion'), g.skipped('Heavy Linen Bandage'), g.skipped('Elixir of the Sages'), g.skipped('Roasted Quail')))
check('1h nothing usable is on record', g.skipped('Minor Healing Potion') is None and g.skipped('Linen Bandage') is None and g.skips() == 4, g.skips())
check('1i the disc is there', lua.eval('FRAMES.Potions.shown') is True and lua.eval('FRAMES.Food.shown') is True)
old, _ = world(usable='nil')
check('1j a row not asked to leave anything out holds everything, as before',
      sorted(row(old).split(', ')) == ['thing 200', 'thing 210', 'thing 220', 'thing 301', 'thing 303']
      and sorted(row(old, 'F').split(', ')) == ['thing 100', 'thing 101', 'thing 110'], (row(old), row(old, 'F')))
check('1k ... and asks no tooltip', old.eval('TIPS') == 0, old.eval('TIPS'))
only, _ = world(bag='BAG = { [210] = 2, [303] = 1 }')
check('1l nothing but what can\'t be used: no disc at all', only.eval('FRAMES.Potions.shown') is False and row(only) == '', row(only))

# ── 2. a level gained ───────────────────────────────────────────────────────
tips = lua.eval('TIPS')
g.send('BAG_UPDATE_DELAYED')
lua.execute('pass(1)')
check('2a a change in the bags asks no tooltip again: what was decided is kept', lua.eval('TIPS') == tips, (tips, lua.eval('TIPS')))
check('2a2 ... and the row is as it was', row(lua) == 'thing 200, thing 301', row(lua))
lua.execute('BAG[230] = 1; ITEMS[230] = { "Greater Mana Potion", 0, 1, "" }; NEEDS[230] = { level = 31 }')
g.send('BAG_UPDATE_DELAYED')
lua.execute('pass(1)')
check('2b a new thing is asked about once, and left off', lua.eval('TIPS') == tips + 1 and not has(lua, 230), (tips, lua.eval('TIPS')))
lua.execute('LEVEL = 12')
g.send('PLAYER_LEVEL_UP', 12)
lua.execute('pass(0.5)')
check('2c level 12: the level 12 potion is on the row, first', row(lua) == 'thing 210, thing 200, thing 301', row(lua))
check('2d the level 31 one is not', not has(lua, 230))
slow, gs = world()
gs.send('PLAYER_LEVEL_UP', 12)
slow.execute('pass(1)')
check('2e a game that does not know the new level in the event\'s moment: not yet', not has(slow, 210))
slow.execute('LEVEL = 12 pass(1.5)')
check('2f ... looked at once more two seconds on: there', has(slow, 210), row(slow))

# ── 3. a skill gained, a new place ──────────────────────────────────────────
lua.execute('SKILL["First Aid"] = 20')
g.send('SKILL_LINES_CHANGED')
lua.execute('pass(0.5)')
check('3a First Aid 20: the heavy bandage is on the row', row(lua) == 'thing 210, thing 200, thing 303, thing 301', row(lua))
tips = lua.eval('TIPS')
g.send('ZONE_CHANGED_NEW_AREA')
lua.execute('pass(0.5)')
check('3b a new zone: everything is asked about again', lua.eval('TIPS') > tips)
tips = lua.eval('TIPS')
g.send('PLAYER_ENTERING_WORLD')
lua.execute('pass(0.5)')
check('3c entering the world: likewise', lua.eval('TIPS') > tips)

# ── 4. in a fight nothing on the row may change ─────────────────────────────
lua, g = world()
lua.execute('FIGHT = true LEVEL = 12')
g.send('PLAYER_LEVEL_UP', 12)
lua.execute('pass(5)')
check('4a a level gained in a fight: the row as it was', row(lua) == 'thing 200, thing 301', row(lua))
lua.execute('FIGHT = false')
g.send('PLAYER_REGEN_ENABLED')
lua.execute('pass(0.5)')
check('4b the fight over: the potion is there', row(lua) == 'thing 210, thing 200, thing 301', row(lua))

# ── 5. the game still fetching a thing ──────────────────────────────────────
lua, g = world(setup='FETCHING[210] = true', rows=False)
lua.execute('buildFlyout({ name = "Potions", row = "PotionRow", btn = "P", glyph = "g", title = "Potions", is = isPotion, '
            'rank = potionRank, usable = true, slot = 1, side = -1, label = "potion row" })')
check('5a no verdict yet: it has its place', has(lua, 210), row(lua))
check('5b ... and is not on record as left off', g.skipped('Healing Potion') is None)
asked = lua.eval('TIPPED[210]')
lua.execute('pass(1.9)')
check('5c asked again a moment later', lua.eval('TIPPED[210]') > asked, (asked, lua.eval('TIPPED[210]')))
lua.execute('FETCHING[210] = nil pass(2)')
check('5d fetched, and of a level not reached: left off', not has(lua, 210) and 'Requires Level 12' in str(g.skipped('Healing Potion')), row(lua))
asked = lua.eval('TIPPED[210]')
lua.execute('pass(30)')
check('5e ... and not asked about any more', lua.eval('TIPPED[210]') == asked, (asked, lua.eval('TIPPED[210]')))
lua, g = world(setup='FETCHING[200] = true', rows=False)
lua.execute('buildFlyout({ name = "Potions", row = "PotionRow", btn = "P", glyph = "g", title = "Potions", is = isPotion, '
            'rank = potionRank, usable = true, slot = 1, side = -1, label = "potion row" })')
lua.execute('pass(1) FETCHING[200] = nil pass(3)')
asked = lua.eval('TIPPED[200]')
lua.execute('pass(30)')
check('5f fetched, and usable: it stays, and is not asked about any more', has(lua, 200) and lua.eval('TIPPED[200]') == asked, (row(lua), asked, lua.eval('TIPPED[200]')))
lua, g = world(setup='FETCHING[210] = true', rows=False)
lua.execute('buildFlyout({ name = "Potions", row = "PotionRow", btn = "P", glyph = "g", title = "Potions", is = isPotion, '
            'rank = potionRank, usable = true, slot = 1, side = -1, label = "potion row" })')
lua.execute('pass(120)')
asked = lua.eval('TIPPED[210]')
check('5g a thing the game never fetches: asked a few times, not for ever', 2 <= asked <= 8, asked)
lua.execute('pass(120)')
check('5h ... then left alone until something happens', lua.eval('TIPPED[210]') == asked and has(lua, 210), lua.eval('TIPPED[210]'))
g.send('BAG_UPDATE_DELAYED')
lua.execute('pass(60)')
check('5i ... a change in the bags asks once more, and only once', lua.eval('TIPPED[210]') == asked + 1, (asked, lua.eval('TIPPED[210]')))

# ── 6. what the game may not say ────────────────────────────────────────────
lua, g = world(setup='COLOURS = false')
check('6a tooltip lines with no colours: the level alone decides', not has(lua, 210) and has(lua, 303) and has(lua, 220), row(lua))
check('6b ... on record in the game\'s words for a level', 'Requires Level 12' in str(g.skipped('Healing Potion')), g.skipped('Healing Potion'))
lua, g = world(setup='ITEM_MIN_LEVEL = "Needs level %d"; COLOURS = false')
check('6c ... by the game\'s own wording where it has one', 'Needs level 12' in str(g.skipped('Healing Potion')), g.skipped('Healing Potion'))
lua, g = world(theme=False)
check('6d no reading of tooltips at all: the level alone', not has(lua, 210) and has(lua, 303), row(lua))
lua, g = world(setup='ns.ItemUnusable = function() error("no") end')
check('6e the reading raises: the level alone', not has(lua, 210) and has(lua, 303) and has(lua, 200), row(lua))
lua, g = world(setup='LEVEL_HIDDEN = true')
check('6f the needed level hidden: the tooltip still says', row(lua) == 'thing 200, thing 301', row(lua))
tips = lua.eval('TIPS')
g.send('BAG_UPDATE_DELAYED')
lua.execute('pass(1)')
check('6f2 ... and what it said is kept (a hidden number is never compared)', lua.eval('TIPS') == tips, (tips, lua.eval('TIPS')))
lua, g = world(setup='LEVEL_HIDDEN = true COLOURS = false')
check('6g neither says anything: everything stays', sorted(row(lua).split(', ')) == ['thing 200', 'thing 210', 'thing 220', 'thing 301', 'thing 303'], row(lua))
lua, g = world(setup='UnitLevel = nil C_Item.GetItemInfo = nil')
check('6h no level to ask and none to compare: the tooltip alone', row(lua) == 'thing 200, thing 301', row(lua))

# ── 7. the spells after the things are not asked about ──────────────────────
lua, g = world(setup='BOOKLINES = { { { "Create Healthstone", "", 50, 10 } } }')
check('7a a spell on the row keeps its place after the things', row(lua) == 'thing 200, thing 301, spell 50', row(lua))
lua, g = world(setup='BOOKLINES = { { { "Create Healthstone", "", 50, 10 } } }', bag='BAG = { [210] = 1 }')
check('7b nothing usable in the bags: the disc is there for the spell alone', row(lua) == 'spell 50' and lua.eval('FRAMES.Potions.shown') is True, row(lua))

# ── 8. the record ───────────────────────────────────────────────────────────
lua, g = world(setup='MinimalUIDB.flyskip = { ["An old thing"] = "0.1.1: Requires Level 60" }')
check('8a it is this session\'s: what was on file is gone', g.skipped('An old thing') is None and g.skips() == 4, g.skips())
many = 'BAG = {} for i = 1, 40 do ITEMS[600 + i] = { "Strong Potion " .. i, 0, 1, "" }; NEEDS[600 + i] = { level = 50 }; BAG[600 + i] = 1 end'
lua, g = world(bag=many)
check('8b no more names than it keeps', g.skips() == lua.eval('FU.KEEP') and row(lua) == '', (g.skips(), row(lua)))
lua, g = world(setup='MinimalUIDB = nil', rows=False)
lua.execute('buildFlyout({ name = "Potions", row = "PotionRow", btn = "P", glyph = "g", title = "Potions", is = isPotion, '
            'rank = potionRank, usable = true, slot = 1, side = -1, label = "potion row" })')
check('8c with nothing to write to it still works, at the first look', row(lua) == 'thing 200, thing 301', row(lua))

# ── 9. the parts, asked outright ────────────────────────────────────────────
lua, g = world(rows=False)
check('9a usable: yes, and not waiting', lua.eval('{ FU.Can(200) }')[1] is True and lua.eval('{ FU.Can(200) }')[2] is False)
check('9b not usable: no, and not waiting', lua.eval('{ FU.Can(210) }')[1] is False and lua.eval('{ FU.Can(210) }')[2] is False)
lua.execute('FETCHING[303] = true')
check('9c still fetched: yes for now, and waiting', lua.eval('{ FU.Can(303) }')[1] is True and lua.eval('{ FU.Can(303) }')[2] is True)
lua.execute('FETCHING[303] = nil')
check('9d ... a wait is never kept as a verdict', lua.eval('{ FU.Can(303) }')[1] is False)
lua.execute('LEVEL = 60 SKILL["First Aid"] = 300')
check('9e a verdict is kept until it is forgotten', lua.eval('{ FU.Can(210) }')[1] is False)
lua.execute('FU.Wipe()')
check('9f ... forgotten: asked anew', lua.eval('{ FU.Can(210) }')[1] is True and lua.eval('{ FU.Can(303) }')[1] is True)
lua.execute('ST = {} A = {} for i = 1, 6 do A[i] = tostring(FU.Again(ST, true)) end A[7] = tostring(FU.Again(ST, false)) A[8] = tostring(FU.Again(ST, true))')
check('9g looking again: FU.TRIES times in a row, anew after an answer',
      lua.eval('table.concat(A, " ")') == 'true true true true false false false true' and lua.eval('FU.TRIES') == 4, lua.eval('table.concat(A, " ")'))
lua.execute('LEVEL = 10 FU.Wipe() O = {} W = FU.Pick({ [200] = true, [210] = true, [302] = true }, isPotion, true, O)')
check('9h picking: only the kind asked for, only the usable', lua.eval('#O') == 1 and lua.eval('O[1]') == 200 and lua.eval('W') is False)
lua.execute('O = {} FU.Can = function() error("no") end W = FU.Pick({ [200] = true, [210] = true }, isPotion, true, O)')
check('9i a fault in the asking leaves a thing on the row', lua.eval('#O') == 2 and lua.eval('W') is False)

# ── 10. the rows as shipped, and the guide ──────────────────────────────────
init = SRC[SRC.index('function EX:OnInit(db)'):]
pot = init[init.index('name = "MeniscusPotions"'):init.index('label = "potion row"')]
food = init[init.index('name = "MeniscusFood"'):init.index('label = "food row"')]
check('10a the potions\' row is asked to leave them out', 'usable = true' in pot)
check('10b the food\'s row too', 'usable = true' in food)
profs = init[init.index('name = "MeniscusProfs"'):init.index('label = "profession row"')] if 'label = "profession row"' in init else ''
check('10c a row of spells is not', 'usable' not in profs)
card = GUIDE[GUIDE.index('{ "Potions",'):GUIDE.index('{ "Hearthstone",')]
fcard = GUIDE[GUIDE.index('{ "Food and drink",'):GUIDE.index('{ "Potions",')]
check('10d the guide says so on both cards', "can't use" in card and "can't use" in fcard)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
