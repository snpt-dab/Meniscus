""""Can be crafted by" on an item's tooltip, tried outside the game.

Asked for 2026-12-10 with a picture of a reagent's tooltip: "can we add a
note on Minor Mana Potion that says something like 'can be crafted by'?"
The block of Extras.lua from "Used in" to the next section is run against a
saved file with several characters' recipes, some written before 0.1.911
(no item made on file: found by the recipe's name) and some since.

    PYTHONPATH=<folder with lupa> python dist/tests/crafted_by.py [addon folder] [-v]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Extras.lua'), encoding='utf-8').read()
PSRC = io.open(os.path.join(ADDON, 'Professions.lua'), encoding='utf-8').read()
A = SRC.index('-- (0.1.911) Also kept: o = the item the recipe makes')
B = SRC.index('-- ── Nearly at a profession')
BLOCK = SRC[A:B]

HEAD = r'''
ME, REALM = "Tailor", "Home"
ns = { Alts = {} }
function ns:CharKey() return ME .. "-" .. REALM end
function ns:RealmName() return REALM end
EX = {}
function secret() return false end
function num(v) return type(v) == "number" end
function wipe(t) for k in pairs(t) do t[k] = nil end end
BAGS = {}
function itemCount(id) return BAGS[id] or 0 end
NAMES = { [2455] = "Minor Mana Potion", [100] = "Linen Belt", [200] = "Copper Bar", [300] = "Odd Thing", [400] = "Shared Name" }
C_Item = { GetItemNameByID = function(id) return NAMES[id] end }
ROSTER = { { who = "Tailor", me = true, ch = { c = "MAGE" } }, { who = "Brewer", ch = { c = "SHAMAN" } }, { who = "Zed", ch = { c = "HUNTER" } } }
function ns.Alts.Roster() return ROSTER end
function ns.Alts.ClassHex(c) return "<" .. tostring(c) .. ">" end
MinimalUIDB = { recipes = {
  ["Brewer-Home"] = { [1] = { n = "Minor Mana Potion", r = { [10] = 1, [11] = 1 } },          -- (before 0.1.911)
                      [2] = { n = "Enchant Bracer", r = { [10] = 1 } } },
  ["Zed-Home"]    = { [1] = { n = "Minor Mana Potion", r = { [10] = 1, [11] = 1 }, o = 2455, p = "Alchemy" },
                      [9] = { n = "Shared Name", r = { [10] = 1 }, o = false } },              -- (since: makes no item)
  ["Far-Away"]    = { [5] = { n = "Smelt Copper", r = { [20] = 1 }, o = 200, p = "Mining" } },
} }
-- a tooltip that writes down its lines
function newTip()
  local t = { lines = {} }
  function t:AddLine(a) self.lines[#self.lines + 1] = tostring(a) end
  function t:AddDoubleLine(a, b) self.lines[#self.lines + 1] = tostring(a) .. " | " .. tostring(b) end
  return t
end
local madeLines
'''


def fresh(extra=''):
    r = L.LuaRuntime(unpack_returned_tuples=True)
    r.execute(HEAD.replace('local madeLines\n', '') + extra + '\nlocal madeLines\n' + BLOCK
              + '\nfunction tipOf(id) local t = newTip(); madeLines(t, id); return table.concat(t.lines, "@@") end'
              + '\nfunction tallied(what) local t = MinimalUIDB.craftedby or {} local n = 0 for k, v in pairs(t) do if k:find(what, 1, true) then n = n + v end end return n end')
    r.execute('CB = EX.CraftedBy')   # (apart: `CB` is a local inside the block)
    return r


fails = []
n = [0]


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' | got ' + str(extra)) if extra != '' and not ok else ''))


# 1. The request: a potion another character of yours can make.
rt = fresh()
ev, ex = rt.eval, rt.execute
tip = ev('tipOf(2455)')
check('1a the note is there, headed "Can be crafted by"', '@@Can be crafted by@@' in tip, tip)
check('1b a blank line before it', tip.startswith(' @@Can be crafted by'), tip)
check('1c both makers, by name, in their class colours', '<SHAMAN>Brewer|r | ' in tip and '<HUNTER>Zed|r | Alchemy' in tip, tip)
check('1d in the order of their names', tip.index('Brewer') < tip.index('Zed'))
check('1e the profession where it is on file, nothing where it is not', '<SHAMAN>Brewer|r |  @@' in tip + '@@', tip)
check('1f found both ways: a record of before by the recipe\'s name, one since by the item made',
      ev('#CB.Who(2455)') == 2 and ev('CB.Who(2455)[1].guessed') is True and ev('CB.Who(2455)[2].guessed') is False)
check('1g on record, once for the item however often it is shown', ev('tallied("shown")') == 1 and ev('tipOf(2455)') == tip and ev('tallied("shown")') == 1)
check('1h no "Used in" from this alone (you have no recipe that needs it)', 'Used in' not in tip)

# 2. Nothing where nobody makes it.
check('2a an item no recipe makes: no note', ev('tipOf(300)') == '')
check('2b a recipe that makes no item, written since 0.1.911, is not matched by its name', ev('tipOf(400)') == '', ev('tipOf(400)'))
check('2c an enchant\'s recipe names no item', ev('#CB.Who(100)') == 0)
check('2d a name the game has not fetched yet: found by the item made only', ev('(function() NAMES[2455] = nil; local n = #CB.Who(2455); NAMES[2455] = "Minor Mana Potion"; return n end)()') == 1)

# 3. A character on another realm is listed (as the "has N" lines do), uncoloured.
tip = ev('tipOf(200)')
check('3a by the item made, whatever the recipe is called', 'Far|r | Mining' in tip, tip)
check('3b a character the Roster does not know: the plain colour', '<nil>Far|r' in tip, tip)

# 4. You make it yourself.
rt = fresh('ME = "Zed"')
ev, ex = rt.eval, rt.execute
tip = ev('tipOf(2455)')
check('4a you are first and called "You"', tip.startswith(' @@Can be crafted by@@You | Alchemy@@'), tip)
ex('BAGS[10] = 5; BAGS[11] = 3')
check('4b with the reagents in your bags: how many you could make', 'You | can make 3@@' in ev('tipOf(2455)') + '@@', ev('tipOf(2455)'))
ex('BAGS[11] = 0')
check('4c one reagent missing: none, the profession again', 'You | Alchemy' in ev('tipOf(2455)'))
ex('MinimalUIDB.recipes["Zed-Home"][7] = { n = "Minor Mana Potion", r = { [10] = 2 }, o = 2455 }; ns.RecordRecipe(8, "x", { { itemID = 1 } })')
check('4d two recipes of yours for it: one line, the better count', ev('tipOf(2455)').count('You | ') == 1 and 'You | can make 2' in ev('tipOf(2455)'), ev('tipOf(2455)'))

ex('MinimalUIDB.recipes["Zed-Home"] = { { n = "a", r = { [11] = 1 }, o = 2455 }, { n = "b", r = { [10] = 2 }, o = 2455 }, { n = "c", r = { [11] = 1 }, o = 2455 } }; ns.RecordRecipe(8, "x", { { itemID = 1 } })')
check('4e the best of three, whichever comes last', 'You | can make 2' in ev('tipOf(2455)'), ev('tipOf(2455)'))

# 5. "Used in" still follows, after it.
rt = fresh('MinimalUIDB.recipes["Tailor-Home"] = { [3] = { n = "Novice Sash", r = { [2455] = 2 }, o = 100, p = "Tailoring" } }')
ev, ex = rt.eval, rt.execute
tip = ev('tipOf(2455)')
check('5a both notes, crafted by first', 'Can be crafted by' in tip and 'Used in' in tip and tip.index('Can be crafted by') < tip.index('Used in'), tip)
check('5b "Used in" as before', '@@Used in@@Novice Sash |  ' in tip, tip)
tip = ev('tipOf(100)')
check('5c what you make yourself: You, with the profession', 'You | Tailoring' in tip, tip)

# 6. More than four.
rt = fresh('for i = 1, 6 do MinimalUIDB.recipes["Alt" .. i .. "-Home"] = { [1] = { n = "Linen Belt", r = { [10] = 1 }, o = 100 } } end')
ev, ex = rt.eval, rt.execute
tip = ev('tipOf(100)')
check('6a four are named, the rest counted', tip.count('|r | ') == 4 and tip.endswith('@@and 2 more'), tip)

# 7. What goes on file from the profession window.
rt = fresh()
ev, ex = rt.eval, rt.execute
ex('ns.RecordRecipe(50, "Linen Belt", { { itemID = 10, need = 2 } }, 100, "Tailoring")')
check('7a your own recipe: the item made and the profession', ev('MinimalUIDB.recipes["Tailor-Home"][50].o') == 100 and ev('MinimalUIDB.recipes["Tailor-Home"][50].p') == 'Tailoring')
check('7b and the note follows at once', 'You | Tailoring' in ev('tipOf(100)'))
ex('ns.RecordRecipe(51, "Enchant Cloak", { { itemID = 10 } }, false, "Enchanting")')
check('7c one that makes no item says so', ev('MinimalUIDB.recipes["Tailor-Home"][51].o') is False)
ex('ns.RecordRecipe(50, "Linen Belt", { { itemID = 10, need = 2 } }, false)')
check('7d a list someone linked you does not undo your own', ev('MinimalUIDB.recipes["Tailor-Home"][50].o') == 100 and ev('MinimalUIDB.recipes["Tailor-Home"][50].p') == 'Tailoring')
ex('ns.RecordRecipe(52, "Copper Bar", { { itemID = 20 } }, false)')
check('7e nor is its recipe taken for yours by its name', ev('#CB.Who(200)') == 1 and ev('CB.Who(200)[1].who') == 'Far')
ex('ns.RecordRecipe(53, "Odd Thing", { { itemID = 20 } })')
check('7f a record with nothing said of what it makes is as before (and found by name)', ev('MinimalUIDB.recipes["Tailor-Home"][53].o') is None and ev('#CB.Who(300)') == 1)
ex('ns.RecordRecipe(54, "No Reagents", {}, 300, "X")')
check('7g a recipe with no reagents is not kept, as before', ev('MinimalUIDB.recipes["Tailor-Home"][54]') is None)
check('7h Professions.lua hands over the item made and the profession for your own lists only',
      'pcall(ns.RecordRecipe, e.id, e.name, c.list, outItem(e) or false, prof)' in PSRC and 'pcall(ns.RecordRecipe, e.id, e.name, c.list, false)' in PSRC)

# 8. A game or file that says less.
rt = fresh('C_Item = nil')
ev, ex = rt.eval, rt.execute
check('8a no call for an item\'s name: those on file by the item made still show', ev('#CB.Who(2455)') == 1 and 'Zed' in ev('tipOf(2455)'))
rt = fresh('ns.Alts = nil')
ev, ex = rt.eval, rt.execute
check('8b no roster: names in the plain colour', '|cffdbdbe3Brewer|r' in ev('tipOf(2455)'), ev('tipOf(2455)'))
rt = fresh('MinimalUIDB.recipes = nil')
ev, ex = rt.eval, rt.execute
check('8c no recipes on file at all: nothing, no error', ev('#CB.Who(2455)') == 0 and ev('tipOf(2455)') == '')
rt = fresh('MinimalUIDB.recipes["Bad"] = 7; MinimalUIDB.recipes["Brewer-Home"][3] = "x"; MinimalUIDB.recipes["Brewer-Home"][4] = { n = 5 }; MinimalUIDB.recipes["Brewer-Home"][5] = 7')
ev, ex = rt.eval, rt.execute
check('8d odd things in the file are stepped over', ev('#CB.Who(2455)') == 2)
rt = fresh('function ns.Alts.Roster() error("no") end')
ev, ex = rt.eval, rt.execute
check('8e a roster that raises: the note still shows', 'Brewer|r' in ev('tipOf(2455)'))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
