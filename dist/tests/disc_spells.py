"""Spells on the potion and the food rows, tried outside the game.

The player (0.1.813): "let's add the Conjure Water spell and related spells
(for mages) to the Food and Drink menu, and do the same for Healthstones
for the Potions menu, both create (for warlocks) and use (for any class)".

Extras.lua from "Spells on the bag discs" to "Talent points waiting" is run
against stand-ins:

  1. Which spells are picked from a spellbook: by name, the highest rank
     of one name, the highest level where each strength has its own name
     (all of them when the game gives no levels), nothing passive, not yet
     learnt or hidden; a mage's gems known by the spell that makes them.
  2. The row itself with stand-in frames: what is in the bags first, the
     spells after it and never crowded out, a place changing from a spell
     to a thing and back, the spellbook read again only when spells change,
     nothing changed in a fight, and the professions row as it was.

    PYTHONPATH=<folder with lupa> python dist/tests/disc_spells.py [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Extras.lua'), encoding='utf-8').read()
BLOCK = SRC[SRC.index('-- ── Spells on the bag discs'):SRC.index('-- ── Talent points waiting')]
fails, n = [], [0]
def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL', what, extra)

WORLD = r"""
HIDDEN = {}
function secret(v) return v == HIDDEN end
function num(v) return type(v) == "number" end
function wipe(t) for k in pairs(t) do t[k] = nil end return t end
function call(fn, ...)
  if type(fn) ~= "function" then return end
  local r = { pcall(fn, ...) }
  if r[1] then return unpack(r, 2) end
end
ns = { version = "test", commands = {} }
EX = {}
function secret(v) return false end
function num(v) return type(v) == "number" end
MinimalUIDB = {}
Enum = { SpellBookSpellBank = { Player = 0 }, SpellBookItemType = { Spell = 1, FutureSpell = 2 } }
-- the spellbook: lines of { name, sub, id, level, passive, kind, offspec }
BOOKLINES, ASKED = {}, 0
LEVELS = true
local function flat()
  local out = {}
  for _, line in ipairs(BOOKLINES) do for _, s in ipairs(line) do out[#out + 1] = s end end
  return out
end
C_SpellBook = {
  GetNumSpellBookSkillLines = function() return #BOOKLINES end,
  GetSpellBookSkillLineInfo = function(i)
    local off = 0
    for k = 1, i - 1 do off = off + #BOOKLINES[k] end
    return { itemIndexOffset = off, numSpellBookItems = #BOOKLINES[i] }
  end,
  GetSpellBookItemInfo = function(slot)
    ASKED = ASKED + 1
    local s = flat()[slot]
    if not s then return nil end
    return { name = s[1], subName = s[2] or "", spellID = s[3], actionID = s[3], isPassive = s[5] or false,
             itemType = s[6] or 1, isOffSpec = s[7] or false }
  end,
}
SUBTEXT = {}
C_Spell = {
  GetSpellSubtext = function(id) return SUBTEXT[id] end,
  GetSpellLevelLearned = function(id)
    if not LEVELS then return 0 end
    for _, s in ipairs(flat()) do if s[3] == id then return s[4] or 0 end end
  end,
  GetSpellTexture = function(id) return "spell" .. id end,
  GetSpellCooldown = function() return { startTime = 0, duration = 0 } end,
}
-- things: id -> { name, class, subclass, what using it is called }
ITEMS = {
  [100] = { "Conjured Fresh Water", 0, 5, "Drink" }, [101] = { "Tough Jerky", 0, 5, "Food" },
  [200] = { "Minor Healing Potion", 0, 1, "" }, [201] = { "Minor Healthstone", 0, 0, "" },
  [300] = { "Mana Jade", 0, 0, "" }, [301] = { "Linen Bandage", 0, 7, "" }, [302] = { "Copper Ore", 7, 0, "" },
}
for i = 1, 14 do ITEMS[400 + i] = { "Potion number " .. i, 0, 1, "" } end
C_Item = {
  GetItemInfoInstant = function(id) local t = ITEMS[id] return id, "", "", "", 1, t[2], t[3] end,
  GetItemSpell = function(id) return ITEMS[id][4] end,
  GetItemIconByID = function(id) return "thing" .. id end,
}
function itemName(id) return ITEMS[id] and ITEMS[id][1] or ("item " .. id) end
BAG = {}
function scanIDs(t, bag) if bag == 0 then for id in pairs(BAG) do t[id] = true end end end
function itemCount(id) return BAG[id] or 0 end
CC = {}
-- frames: anything in capitals is a method that does nothing, but for these
ALL, FRAMES = {}, {}
local DO = {
  SetAttribute = function(self, a, v) self.attrs[a] = v end,
  Show = function(self) self.shown = true end,
  Hide = function(self) self.shown = false end,
  SetShown = function(self, v) self.shown = v and true or false end,
  IsShown = function(self) return self.shown end,
  GetFrameLevel = function() return 1 end,
  GetWidth = function() return 100 end,
  SetScript = function(self, what, fn) self.scripts[what] = fn end,
  RegisterEvent = function(self, e) self.events[e] = true end,
  SetTexture = function(self, v) self.tex = v end,
}
function stub(name)
  local o = { attrs = {}, scripts = {}, events = {}, shown = true }
  setmetatable(o, { __index = function(_, k)
    if type(k) ~= "string" or not k:find("^%u") then return nil end
    if DO[k] then return DO[k] end
    if k:find("^Create") then return function() return stub() end end
    return function() end
  end })
  ALL[#ALL + 1] = o
  if name then FRAMES[name] = o end
  return o
end
function CreateFrame(kind, name) return stub(name) end
UIParent, GameTooltip = stub(), stub()
function SecureHandlerWrapScript() end
function RegisterStateDriver() end
FIGHT = false
function InCombatLockdown() return FIGHT end
T = { border = { 1, 1, 1 }, accent = { 1, 1, 1 }, text = { 1, 1, 1 } }
MEDIA = ""
function ns:CreateText() return stub() end
function ns.Timed(label, fn) fn() end
function ns.AfterInit(fn) fn() end
TIMERS = {}
C_Timer = { After = function(d, fn) TIMERS[#TIMERS + 1] = fn end }
function runTimers()
  for round = 1, 4 do
    local t = TIMERS
    TIMERS = {}
    for _, fn in ipairs(t) do fn() end
  end
end
function send(e)
  for _, f in ipairs(ALL) do
    if f.events[e] and f.scripts.OnEvent then f.scripts.OnEvent(f, e) end
  end
  runTimers()
end
function picked(kind)
  local out = {}
  DISC.spells(kind, out)
  return table.concat(out, " ")
end
function gems()
  local out = {}
  for k in pairs(DISC.gems) do out[#out + 1] = k end
  table.sort(out)
  return table.concat(out, ",")
end
-- a row's places, as "thing 100" / "spell 5" words
function row(prefix)
  local out = {}
  for i = 1, 12 do
    local b = FRAMES[prefix .. i]
    if b.shown then
      local kind = b.attrs.type
      local id = kind == "spell" and b.attrs.spell or (b.attrs.item or ""):gsub("item:", "")
      local agree = (kind == "spell" and b.spell == b.attrs.spell and b.item == nil)
        or (kind == "item" and b.item == tonumber(id) and b.spell == nil)
      out[#out + 1] = (kind == "spell" and "spell " or "thing ") .. id .. (agree and "" or " (the place disagrees with itself)")
    end
  end
  return table.concat(out, ", ")
end
"""
MAGE = r"""
BOOKLINES = {
  { { "Fireball", "Rank 3", 1, 12 }, { "Conjure Water", "Rank 1", 10, 4 }, { "Conjure Water", "Rank 2", 11, 10 },
    { "Conjure Food", "Rank 1", 20, 6 }, { "Conjure Water", "Rank 3", 12, 20 } },
  { { "Conjure Mana Agate", "", 30, 28 }, { "Conjure Mana Jade", "", 31, 38 }, { "Conjure Refreshment", "", 40, 60, false, 2 },
    { "Conjure Calm", "", 41, 5, true }, { "Conjure Elsewhere", "", 42, 5, false, 1, true }, { HIDDEN, "", 43, 5 } },
}
"""
WARLOCK = r"""
BOOKLINES = {
  { { "Shadow Bolt", "Rank 2", 1, 6 }, { "Create Healthstone (Minor)", "", 50, 10 }, { "Create Healthstone", "", 52, 34 },
    { "Create Healthstone (Lesser)", "", 51, 22 }, { "Ritual of Souls", "", 60, 68 } },
}
"""

def world():
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(WORLD)
    lua.globals().CODE = BLOCK + '\nDISC_, isPotion_, potionRank_, isFood_, buildFlyout_ = DISC, isPotion, potionRank, isFood, buildFlyout\n'
    lua.execute('assert(loadstring(CODE, "Extras.lua"))() DISC, isPotion, potionRank, isFood, buildFlyout = DISC_, isPotion_, potionRank_, isFood_, buildFlyout_')
    return lua

# ── 1. which spells ─────────────────────────────────────────────────────────
lua = world()
check('nobody\'s spellbook: nothing for either row', lua.eval('picked("food")') == '' and lua.eval('picked("potions")') == '')
lua.execute(MAGE)
check('a mage\'s food row: Conjure Water and Conjure Food, the highest rank of each, in the book\'s order',
      lua.eval('picked("food")') == '12 20', lua.eval('picked("food")'))
check('... not one still to be learnt, a passive one, one of another build, or one whose name is hidden',
      all(x not in lua.eval('picked("food")').split() for x in ('40', '41', '42', '43')))
check('a mage\'s potion row: the gem learnt at the highest level', lua.eval('picked("potions")') == '31', lua.eval('picked("potions")'))
check('... and every gem it can make is known by name', lua.eval('gems()') == 'Mana Agate,Mana Jade', lua.eval('gems()'))
check('a made gem counts as a potion, with the mana potions', lua.eval('isPotion(300)') is True and lua.eval('potionRank(300)') == 2)
check('what was found is written down', 'Conjure Water r3 L20' in str(lua.eval('MinimalUIDB.flydiag.food'))
      and 'on the row Conjure Water, Conjure Food' in str(lua.eval('MinimalUIDB.flydiag.food')), lua.eval('MinimalUIDB.flydiag.food'))
lua.execute('BOOKLINES[1][2][2], BOOKLINES[1][3][2], BOOKLINES[1][5][2] = "", "", "" SUBTEXT = { [10] = "Rank 1", [11] = "Rank 2", [12] = "Rank 3" }')
check('a rank the spellbook leaves out is asked of the spell', lua.eval('picked("food")') == '12 20', lua.eval('picked("food")'))
lua.execute('SUBTEXT = {}')
check('no ranks said at all: the one learnt latest', lua.eval('picked("food")') == '12 20', lua.eval('picked("food")'))
lua.execute('LEVELS = false')
check('no levels to be had: every gem spell stands', lua.eval('picked("potions")') == '30 31', lua.eval('picked("potions")'))
lua.execute('LEVELS = true BOOKLINES = {} picked("potions")')
check('with the spells gone the gems are forgotten: a thing called Mana Jade is no potion to anyone else',
      lua.eval('gems()') == '' and lua.eval('isPotion(300)') is False)
check('a healthstone is a potion for any class, and first', lua.eval('isPotion(201)') is True and lua.eval('potionRank(201)') == -1)
lua.execute(WARLOCK)
check('a warlock\'s potion row: the healthstone learnt at the highest level, and the ritual',
      lua.eval('picked("potions")') == '52 60', lua.eval('picked("potions")'))
check('... and nothing on the food row', lua.eval('picked("food")') == '')
lua.execute('LEVELS = false')
check('no levels to be had: every Create Healthstone stands', lua.eval('picked("potions")') == '50 52 51 60', lua.eval('picked("potions")'))
lua.execute('C_SpellBook = nil')
check('no spellbook to ask: nothing, and no error', lua.eval('picked("potions")') == '')
lua.execute("""
O, SP = { 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14 }, {}
DISC.merge(O, SP, { 91, 92 }, 12)
M1 = table.concat(O, " ") .. " | " .. tostring(SP[10]) .. tostring(SP[11]) .. tostring(SP[12])
O, SP = { 1, 2, 3 }, { [2] = true }
DISC.merge(O, SP, { 91 }, 12)
M2 = table.concat(O, " ") .. " | " .. tostring(SP[2]) .. tostring(SP[4])
O = {}
DISC.merge(O, SP, { 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14 }, 12)
M3 = #O
""")
check('more things than places: the last places are kept for the spells', lua.eval('M1') == '1 2 3 4 5 6 7 8 9 10 91 92 | niltruetrue', lua.eval('M1'))
check('few things: the spells straight after them', lua.eval('M2') == '1 2 3 91 | niltrue', lua.eval('M2'))
check('more spells than places: no more than the row holds', lua.eval('M3') == 12)

# ── 2. the row, wired ───────────────────────────────────────────────────────
def build(lua, kind):
    if kind == 'food':
        lua.execute('buildFlyout({ name = "Food", row = "FoodRow", btn = "F", glyph = "g", title = "Food and drink", is = isFood, '
                    'rank = function() return 0 end, extra = function(out) DISC.spells("food", out) end, slot = 0, side = -1, label = "food row" }) runTimers()')
    else:
        lua.execute('buildFlyout({ name = "Potions", row = "PotionRow", btn = "P", glyph = "g", title = "Potions", is = isPotion, '
                    'rank = potionRank, extra = function(out) DISC.spells("potions", out) end, slot = 1, side = -1, label = "potion row" }) runTimers()')

lua = world()
lua.execute(MAGE)
build(lua, 'food')
check('a mage with no water: the disc is there, with the two spells', lua.eval('FRAMES.Food.shown') is True and lua.eval('row("F")') == 'spell 12, spell 20',
      lua.eval('row("F")'))
lua.execute('ASKED = 0 BAG = { [100] = 20, [302] = 5 } send("BAG_UPDATE_DELAYED")')
check('water made: the water first, the spells after it; the first place is a thing now, through and through',
      lua.eval('row("F")') == 'thing 100, spell 12, spell 20', lua.eval('row("F")'))
check('... and the spellbook was not read again for a change in the bags', lua.eval('ASKED') == 0, lua.eval('ASKED'))
lua.execute('BAG = {} send("BAG_UPDATE_DELAYED")')
check('water drunk: the first place is a spell again', lua.eval('row("F")') == 'spell 12, spell 20', lua.eval('row("F")'))
lua.execute('table.insert(BOOKLINES[1], { "Conjure Water", "Rank 4", 13, 30 }) send("SPELLS_CHANGED")')
check('a new rank learnt: it takes the old one\'s place', lua.eval('row("F")') == 'spell 13, spell 20', lua.eval('row("F")'))
lua.execute('FIGHT = true BAG = { [101] = 2 } send("BAG_UPDATE_DELAYED")')
check('in a fight nothing on the row changes', lua.eval('row("F")') == 'spell 13, spell 20', lua.eval('row("F")'))
lua.execute('FIGHT = false send("PLAYER_REGEN_ENABLED")')
check('... and it does when the fight ends', lua.eval('row("F")') == 'thing 101, spell 13, spell 20', lua.eval('row("F")'))

lua = world()
lua.execute(WARLOCK)
lua.execute('BAG = { [200] = 3, [201] = 1, [301] = 4, [302] = 9 }')
build(lua, 'potions')
check('a warlock\'s potions: the healthstone first, the potion, the bandage, and making a healthstone at the end',
      lua.eval('row("P")') == 'thing 201, thing 200, thing 301, spell 52, spell 60', lua.eval('row("P")'))
lua.execute('for i = 1, 14 do BAG[400 + i] = 1 end send("BAG_UPDATE_DELAYED")')
r = lua.eval('row("P")').split(', ')
check('a bag full of potions does not crowd the spells out', len(r) == 12 and r[0] == 'thing 201' and r[-2:] == ['spell 52', 'spell 60'], r)

lua = world()
lua.execute('BAG = { [200] = 3, [201] = 1, [300] = 1 }')
build(lua, 'potions')
build(lua, 'food')
check('another class: its potions and a healthstone it was handed, no spells; a stray Mana Jade is left out',
      lua.eval('row("P")') == 'thing 201, thing 200', lua.eval('row("P")'))
check('... and no food disc with nothing to eat', lua.eval('FRAMES.Food.shown') is False)
lua.execute('for i = 1, 14 do BAG[400 + i] = 1 end send("BAG_UPDATE_DELAYED")')
check('... and all twelve places for things where there are no spells', len(lua.eval('row("P")').split(', ')) == 12)

lua = world()
lua.execute('buildFlyout({ name = "Profs", row = "ProfRow", btn = "R", glyph = "g", title = "Professions", '
            'spells = function(out) out[1] = 7 out[2] = 8 end, slot = 0, side = 1, label = "profession row" }) runTimers()')
check('the professions row is as it was: spells only', lua.eval('row("R")') == 'spell 7, spell 8', lua.eval('row("R")'))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
