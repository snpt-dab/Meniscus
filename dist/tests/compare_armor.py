"""Armor in a comparison (Theme.lua `figures` / `armorLine`, 0.1.825).

Reported 2026-12-02 with a screenshot of the "An upgrade for" card on a pair
of mail boots: Strength +1, Stamina -1, and "it looks like there's no armor
comparison". Every comparison is made from the figures the game gives for an
item (GetItemStats); whether those hold armor on this client is not known.
Where they hold none, the armor is now read from the item's own tooltip
line ("74 Armor", the game's ARMOR_TEMPLATE). `MinimalUIDB.armorstat` counts
which it was.

The real code is run: Theme.lua from `itemStats` to the emblem names, and
`ns.CompareWith`.

    PYTHONPATH=<pylib> python dist/tests/compare_armor.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
ADDON = sys.argv[1] if len(sys.argv) > 1 else HERE
def source(name):
    p = os.path.join(ADDON, name)
    if not os.path.exists(p): p = os.path.join(HERE, name)
    return io.open(p, encoding='utf-8').read()
SRC = source('Theme.lua')
BLOCK = (SRC[SRC.index('local function itemStats(link)'):SRC.index('local markByName')]
         + SRC[SRC.index('local SHORT = { Agility'):SRC.index('function ns.CompareLine(link)')])

n, fails = [0], []
def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' | ' + str(got)))

HEAD = r'''
ns = {}
MinimalUIDB = {}
function wipe(t) for k in pairs(t) do t[k] = nil end return t end
function issecretvalue() return false end
ARMOR_TEMPLATE = "%s Armor"
RESISTANCE0_NAME = "Armor"
ITEM_MOD_STRENGTH_SHORT = "Strength"
ITEM_MOD_STAMINA_SHORT = "Stamina"
ITEM_MOD_AGILITY_SHORT = "Agility"
STATS, LINES, ASKED, READS = {}, {}, {}, 0
C_Item = { GetItemStats = function(link)
  local t = STATS[link]
  if not t then return nil end
  local out = {}
  for k, v in pairs(t) do out[k] = v end
  return out
end }
function ns.ItemLines(link, most)
  READS = READS + 1
  ASKED[link] = (ASKED[link] or 0) + 1
  local l = LINES[link]
  if l == "fetching" then return nil, true end
  if not l then return {} end
  local out = {}
  for i, s in ipairs(l) do
    if most and #out >= most then break end
    out[#out + 1] = { s, 1, 1, 1 }
  end
  return out
end
function item(link, stats, lines) STATS[link] = stats; LINES[link] = lines end
'''
def world(block=None):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(HEAD + (block or BLOCK))
    return lua, lua.globals()

ARMOR = 'micro_stat_defense'
def has(out, sign, amount):
    """Is there an armor change of this sign and size in the card's words?"""
    for part in out.split('   '):
        if ARMOR in part and (sign + str(amount) + '|r') in part: return True
    return False

# A. The report: the game's figures hold no armor, the tooltips do.
lua, g = world()
lua.execute('''
item("new", { ITEM_MOD_STRENGTH_SHORT = 3, ITEM_MOD_STAMINA_SHORT = 2 }, { "Feet    Mail", "74 Armor", "+3 Strength", "+2 Stamina" })
item("worn", { ITEM_MOD_STRENGTH_SHORT = 2, ITEM_MOD_STAMINA_SHORT = 3 }, { "Feet    Mail", "61 Armor", "+2 Strength", "+3 Stamina" })
''')
out = g.ns.CompareWith('new', 'worn')
check('A1 the armor change is on the card', has(out, '+', 13), out)
check('A2 with the armor emblem, not the word', ARMOR in out and 'Armor|r' not in out, out)
check('A3 the biggest change comes first', out.index(ARMOR) < out.index('micro_stat_str'), out)
check('A4 the other changes are still there', 'micro_stat_str' in out and 'micro_stat_sta' in out and '+1|r' in out and '-1|r' in out, out)
check('A5 counted as found on the tooltip', g.MinimalUIDB.armorstat["armor from the tooltip's line"] == 2, dict(g.MinimalUIDB.armorstat))
reads = g.READS
out2 = g.ns.CompareWith('new', 'worn')
check('A6 the same answer the second time', out2 == out, out2)
check('A7 and no tooltip read again', g.READS == reads, g.READS - reads)
check('A8 nor counted again', g.MinimalUIDB.armorstat["armor from the tooltip's line"] == 2)
out = g.ns.CompareWith('worn', 'new')
check('A9 the other way round it is a loss', has(out, '-', 13), out)

# B. The game's figures hold armor: they are used and no tooltip is read.
lua, g = world()
lua.execute('''
item("new", { ITEM_MOD_STRENGTH_SHORT = 3, RESISTANCE0_NAME = 74 }, { "999 Armor" })
item("worn", { ITEM_MOD_STRENGTH_SHORT = 3, RESISTANCE0_NAME = 61 }, { "999 Armor" })
''')
out = g.ns.CompareWith('new', 'worn')
check('B1 armor from the figures', has(out, '+', 13), out)
check('B2 no tooltip read', g.READS == 0, g.READS)
check('B3 counted as the game\'s own', g.MinimalUIDB.armorstat["armor in the game's own figures"] == 2, dict(g.MinimalUIDB.armorstat))
g.ns.CompareWith('new', 'worn')
check('B4 counted once a link', g.MinimalUIDB.armorstat["armor in the game's own figures"] == 2)

# C. Equal armor: nothing about armor on the card.
lua, g = world()
lua.execute('''
item("new", { ITEM_MOD_STRENGTH_SHORT = 3 }, { "61 Armor" })
item("worn", { ITEM_MOD_STRENGTH_SHORT = 2 }, { "61 Armor" })
item("twin", { ITEM_MOD_STRENGTH_SHORT = 3 }, { "61 Armor" })
''')
out = g.ns.CompareWith('new', 'worn')
check('C1 no armor change for equal armor', ARMOR not in out and '+1|r' in out, out)
out = g.ns.CompareWith('new', 'twin')
check('C2 same in everything: said so', 'Same stats' in out, out)

# D. Still being fetched: no answer kept, asked again.
lua, g = world()
lua.execute('''
item("new", { ITEM_MOD_STRENGTH_SHORT = 3 }, "fetching")
item("worn", { ITEM_MOD_STRENGTH_SHORT = 3 }, { "61 Armor" })
''')
out = g.ns.CompareWith('new', 'worn')
check('D1 no error while fetching', isinstance(out, str), out)
lua.execute('LINES.new = { "74 Armor" }')
out = g.ns.CompareWith('new', 'worn')
check('D2 the armor is there once the item has come', has(out, '+', 13), out)
check('D3 it was asked for twice', g.ASKED['new'] == 2, g.ASKED['new'])
check('D4 the fetch was not counted as "no armor"', g.MinimalUIDB.armorstat["no armor line (not armor)"] is None, dict(g.MinimalUIDB.armorstat))

# E. Which line is the armor line.
lua, g = world()
lua.execute('''
item("bonus", { ITEM_MOD_STRENGTH_SHORT = 3 }, { "Finger", "+10 Armor" })
item("plain", { ITEM_MOD_STRENGTH_SHORT = 2 }, { "Finger" })
item("both", { ITEM_MOD_STRENGTH_SHORT = 3 }, { "Feet    Mail", "74 Armor", "+10 Armor" })
item("big", { ITEM_MOD_STRENGTH_SHORT = 3 }, { "1,234 Armor" })
item("thousand", { ITEM_MOD_STRENGTH_SHORT = 3 }, { "1000 Armor" })
item("words", { ITEM_MOD_STRENGTH_SHORT = 3 }, { "Heavy Armor", "Requires 20 Armor", "Armor" })
item("coat", { ITEM_MOD_STRENGTH_SHORT = 3 }, { "20 Armor" })
''')
out = g.ns.CompareWith('bonus', 'plain')
check('E1 "+10 Armor" is not the armor line', ARMOR not in out, out)
out = g.ns.CompareWith('both', 'plain')
check('E2 the armor line is taken, the bonus line is not', has(out, '+', 74), out)
out = g.ns.CompareWith('big', 'thousand')
check('E3 "1,234 Armor" reads as 1234', has(out, '+', 234), out)
out = g.ns.CompareWith('words', 'plain')
check('E4 words about armor are not an amount', ARMOR not in out, out)
out = g.ns.CompareWith('plain', 'coat')
check('E5 armor only on the worn piece is a loss', has(out, '-', 20), out)
check('E6 pieces without the line are counted', g.MinimalUIDB.armorstat["no armor line (not armor)"] == 3, dict(g.MinimalUIDB.armorstat))

# F. The game's wording in another language.
lua, g = world()
lua.execute('''
ARMOR_TEMPLATE = "Armure : %s"
item("new", { ITEM_MOD_STRENGTH_SHORT = 3 }, { "Armure : 74" })
item("worn", { ITEM_MOD_STRENGTH_SHORT = 3 }, { "Armure : 61", "74 Armor" })
''')
out = g.ns.CompareWith('new', 'worn')
check('F1 the template\'s own wording is followed', has(out, '+', 13), out)
lua, g = world()
lua.execute('''
ARMOR_TEMPLATE = nil
item("new", { ITEM_MOD_STRENGTH_SHORT = 3 }, { "74 Armor" })
item("worn", { ITEM_MOD_STRENGTH_SHORT = 3 }, { "61 Armor" })
''')
out = g.ns.CompareWith('new', 'worn')
check('F2 without a template the English line is read', has(out, '+', 13), out)

# G. Nothing breaks where something is missing.
lua, g = world()
lua.execute('''
MinimalUIDB = nil
item("new", { ITEM_MOD_STRENGTH_SHORT = 3 }, { "74 Armor" })
item("worn", { ITEM_MOD_STRENGTH_SHORT = 3 }, { "61 Armor" })
''')
out = g.ns.CompareWith('new', 'worn')
check('G1 works before the saved table is there', has(out, '+', 13), out)
lua, g = world()
lua.execute('''
ns.ItemLines = nil
item("new", { ITEM_MOD_STRENGTH_SHORT = 3 }, { "74 Armor" })
item("worn", { ITEM_MOD_STRENGTH_SHORT = 2 }, { "61 Armor" })
''')
out = g.ns.CompareWith('new', 'worn')
check('G2 without a tooltip reader: the figures alone', ARMOR not in out and '+1|r' in out, out)
check('G3 a piece with no figures gives nothing', g.ns.CompareWith('nothing', 'worn') is None)
check('G4 nothing worn there', 'Nothing equipped' in g.ns.CompareWith('new', None))

# H. Many things looked at: the kept answers are thrown out and it goes on.
lua, g = world()
lua.execute('''
item("worn", { ITEM_MOD_STRENGTH_SHORT = 3 }, { "61 Armor" })
for i = 1, 900 do item("i" .. i, { ITEM_MOD_STRENGTH_SHORT = 3 }, { (61 + i) .. " Armor" }) end
BAD = 0
for i = 1, 900 do
  local out = ns.CompareWith("i" .. i, "worn")
  if not out:find("+" .. i .. "|r", 1, true) then BAD = BAD + 1 end
end
''')
check('H1 nine hundred pieces each read right', g.BAD == 0, g.BAD)
reads = g.READS
lua.execute('ns.CompareWith("i900", "worn")')
check('H2 the latest are still kept', g.READS - reads <= 1, g.READS - reads)

# I. Every comparison goes through the same figures.
check('I1 the plain figures are asked for in one place only', SRC.count('tidy(itemStats(') == 1, SRC.count('tidy(itemStats('))
check('I2 three comparisons use them for the new piece', SRC.count('figures(link)') == 4, SRC.count('figures(link)'))
check('I3 and for the worn one', SRC.count('figures(worn)') == 3, SRC.count('figures(worn)'))

# J. As it was before: the report's case shows no armor.
OLD = BLOCK.replace('    local a = armorLine(link)\n    if a then t.RESISTANCE0_NAME = a end\n', '')
check('J0 the old way could be put back', OLD != BLOCK)
lua, g = world(OLD)
lua.execute('''
item("new", { ITEM_MOD_STRENGTH_SHORT = 3, ITEM_MOD_STAMINA_SHORT = 2 }, { "74 Armor" })
item("worn", { ITEM_MOD_STRENGTH_SHORT = 2, ITEM_MOD_STAMINA_SHORT = 3 }, { "61 Armor" })
''')
out = g.ns.CompareWith('new', 'worn')
check('J1 the old way shows what the screenshot showed', ARMOR not in out and '+1|r' in out and '-1|r' in out, out)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
