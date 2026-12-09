"""A recipe is judged by its own lines, tried outside the game.

Reported 2026-12-09: "if a craftable item is not usable by my level, it's
saying i can't learn the recipe when i mouse over the recipe in my bag and
it's washed red. i just learned it regardless". A recipe's tooltip holds the
tooltip of the thing it makes; that thing's red "Requires Level N" was taken
for a reason the recipe can't be used. The verdict's two homes are run here:
ns.ItemUnusable (Theme.lua: quest rewards, the upgrade marks) and the bags'
red wash (Bags.lua `unusable`), against tooltips written out line by line.
The lines' ORDER on this game is not known; both orders are tried.

    PYTHONPATH=<folder with lupa> python dist/tests/recipe_own.py [addon folder] [-v]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
TSRC = io.open(os.path.join(ADDON, 'Theme.lua'), encoding='utf-8').read()
BSRC = io.open(os.path.join(ADDON, 'Bags.lua'), encoding='utf-8').read()
A = TSRC.index('-- Can this character use the item?')
B = TSRC.index("-- (0.1.719) What an item's tooltip says")
THEME = TSRC[A:B]
A = BSRC.index("-- Something you can't use (0.1.648)")
B = BSRC.index('local function updateButton(b)')
BAGS = BSRC[A:B]

HEAD = r'''
MinimalUIDB = {}
ns = { Call = function(fn, ...) if type(fn) ~= "function" then return nil end local r = { pcall(fn, ...) } if r[1] then return unpack(r, 2) end end }
call = ns.Call
function issecretvalue() return false end
function secret() return false end
function num(v) return type(v) == "number" end
function wipe(t) for k in pairs(t) do t[k] = nil end end
function CreateFrame() return { RegisterEvent = function() end, SetScript = function() end } end
UIParent = {}
LEVEL = 13
function UnitLevel() return LEVEL end
Enum = { ItemClass = { Recipe = 9 }, TooltipDataLineType = { ItemSpellTriggerLearn = 38, Blank = 1 } }
RED, WHITE, GREEN = { r = 1, g = 0.125, b = 0.125 }, { r = 1, g = 1, b = 1 }, { r = 0, g = 1, b = 0 }
-- items by link: class (9 a recipe), the level the item itself needs, its tooltip's lines
ITEMS = {}
function item(link, class, need, lines) ITEMS[link] = { class = class, need = need or 0, lines = lines } end
function ln(text, color, kind, right, rcolor) return { leftText = text, leftColor = color or WHITE, type = kind, rightText = right, rightColor = rcolor } end
C_Item = {
  GetItemInfoInstant = function(link) local it = ITEMS[link] if it then return 1, "t", "s", "", 1, it.class, 0 end end,
  GetItemInfo = function(link) local it = ITEMS[link] if it then return "n", link, 1, 1, it.need end end,
}
C_TooltipInfo = {
  GetHyperlink = function(link) return ITEMS[link] and { lines = ITEMS[link].lines } end,
  GetBagItem = function(bag, slot) local link = BAG[slot] return link and ITEMS[link] and { lines = ITEMS[link].lines } end,
}
BAG = {}
B = { db = {} }
function tallied(what) local t = MinimalUIDB.recipecut or {} local n = 0 for k, v in pairs(t) do if k:find(what, 1, true) then n = n + v end end return n end
'''

rt = L.LuaRuntime(unpack_returned_tuples=True)
rt.execute(HEAD)
rt.execute(THEME)
rt.execute(BAGS + '\nfunction washed(link) BAG[1] = link; return unusable(0, 1, link) end\nfunction forget() wipe(cantUse) end')
ev, ex = rt.eval, rt.execute
fails = []
n = [0]


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' | got ' + str(extra)) if extra != '' and not ok else ''))


# The report: a recipe you can learn (skill enough, written white) whose made
# thing needs level 22 of a level 13 character.
ex('''
item("recipe", 9, 0, {
  ln("Recipe: Elixir of Fortitude"), ln("Requires Alchemy (60)"),
  ln("Use: Teaches you how to make an Elixir of Fortitude.", GREEN, 38), ln(" ", nil, 1),
  ln("Elixir of Fortitude"), ln("Requires Level 22", RED), ln("Use: Increases your health by 120 for 1 hour.", GREEN) })
''')
check('1a the report: not washed red in the bags', ev('washed("recipe")') is False)
check('1b nor called unusable elsewhere (quest rewards, upgrade marks)', ev('ns.ItemUnusable("recipe")') is None, ev('ns.ItemUnusable("recipe")'))
check('1c on record: cut at the teaching line, by the line\'s kind', ev('tallied("by the line\'s kind")') >= 2 and ev('tallied("not counted (the made thing\'s)")') >= 2)

# A recipe you can't learn yet: its own requirement is red.
ex('''
item("hard", 9, 0, {
  ln("Recipe: Greater Elixir"), ln("Requires Alchemy (125)", RED),
  ln("Use: Teaches you how to make a Greater Elixir.", GREEN, 38), ln(" ", nil, 1),
  ln("Greater Elixir"), ln("Requires Level 10") })
''')
check('2a its own skill requirement in red: washed', ev('washed("hard")') is True)
check('2b and the reason is that line', ev('ns.ItemUnusable("hard")') == 'Requires Alchemy (125)')
ex('''
item("both", 9, 0, {
  ln("Recipe: Greater Elixir"), ln("Requires Alchemy (125)", RED),
  ln("Use: Teaches you how to make a Greater Elixir.", GREEN, 38), ln(" ", nil, 1),
  ln("Greater Elixir"), ln("Requires Level 40", RED) })
''')
check('2c own requirement and the made thing\'s both red: washed, for the own one', ev('washed("both")') is True and ev('ns.ItemUnusable("both")') == 'Requires Alchemy (125)')

# The made thing: an armour kind you can't wear (right side red), a class.
ex('''
item("pattern", 9, 0, {
  ln("Pattern: Heavy Mail Gloves"), ln("Requires Leatherworking (40)"),
  ln("Use: Teaches you how to make Heavy Mail Gloves.", GREEN, 38), ln(" ", nil, 1),
  ln("Heavy Mail Gloves"), ln("Hands", WHITE, nil, "Mail", RED), ln("Classes: Warrior", RED), ln("Requires Level 30", RED) })
''')
check('3a the made thing\'s armour kind, class and level: none counts', ev('washed("pattern")') is False and ev('ns.ItemUnusable("pattern")') is None)

# The other order (not known which this game writes): the skill after the teaching line.
ex('''
item("late", 9, 0, {
  ln("Recipe: Greater Elixir"),
  ln("Use: Teaches you how to make a Greater Elixir.", GREEN, 38),
  ln("Requires Alchemy (125)", RED), ln(" ", nil, 1),
  ln("Greater Elixir"), ln("Requires Level 40", RED) })
''')
check('4a a skill needed, written after the teaching line: still counted', ev('washed("late")') is True and ev('ns.ItemUnusable("late")') == 'Requires Alchemy (125)')
check('4b on record', ev('tallied("it names a skill and a number")') >= 2)
ex('''
item("lateok", 9, 0, {
  ln("Recipe: Elixir of Fortitude"),
  ln("Use: Teaches you how to make an Elixir of Fortitude.", GREEN, 38),
  ln("Requires Alchemy (60)"), ln(" ", nil, 1),
  ln("Elixir of Fortitude"), ln("Requires Level 22", RED) })
''')
check('4c that order, learnable: the made thing\'s level does not count', ev('washed("lateok")') is False and ev('ns.ItemUnusable("lateok")') is None)

# How the teaching line is known.
ex('''
item("words", 9, 0, { ln("Recipe: X"), ln("Use: Teaches you how to make X.", GREEN), ln(" "), ln("X"), ln("Requires Level 22", RED) })
item("usew", 9, 0, { ln("Rezept: X"), ln("Use: Lehrt Euch, X herzustellen.", GREEN), ln(" "), ln("X"), ln("Requires Level 22", RED) })
item("kind", 9, 0, { ln("Rezept: X"), ln("Benutzen: Lehrt Euch, X herzustellen.", GREEN, 38), ln("X"), ln("Stufe 22", RED) })
item("blank", 9, 0, { ln("Rezept: X"), ln("Lehrt Euch, X herzustellen.", GREEN), ln(" "), ln("X"), ln("Stufe 22", RED) })
item("none", 9, 0, { ln("Rezept: X"), ln("Lehrt Euch, X herzustellen.", GREEN), ln("X"), ln("Stufe 22", RED) })
''')
check('5a by its words, where the line has no kind', ev('washed("words")') is False)
check('5b by the game\'s word for "Use:"', ev('washed("usew")') is False)
ex('ITEM_SPELL_TRIGGER_ONUSE = "Benutzen:"; item("usew2", 9, 0, { ln("Rezept: X"), ln("Benutzen: Lehrt Euch, X herzustellen.", GREEN), ln("X"), ln("Stufe 22", RED) })')
check('5b2 in another tongue, by the game\'s own word', ev('washed("usew2")') is False)
ex('ITEM_SPELL_TRIGGER_ONUSE = nil')
check('5c by the line\'s kind alone', ev('washed("kind")') is False)
check('5d neither: cut at the first empty line', ev('washed("blank")') is False and ev('tallied("cut at the first empty line")') >= 1)
ex('item("blank2", 9, 0, { ln("Rezept: X"), ln("Lehrt Euch, X herzustellen.", GREEN), ln(" "), ln("X"), ln("Stufe 22", RED), ln(" "), ln("Zutaten") })')
check('5d2 with several empty lines it is the first', ev('washed("blank2")') is False)
check('5e nothing to cut at: every line counts, as before', ev('washed("none")') is True and ev('tallied("nothing to cut at")') >= 1)

# Anything but a recipe is judged as ever.
ex('''
item("plate", 4, 0, { ln("Plate Helm"), ln("Head", WHITE, nil, "Plate", RED), ln("Requires Level 40", RED) })
item("potion", 0, 0, { ln("Strong Potion"), ln("Use: Restores 500 health.", GREEN), ln("Requires Level 30", RED) })
item("fine", 4, 0, { ln("Cloth Cap"), ln("Head", WHITE, nil, "Cloth"), ln("Requires Level 5") })
item("known", 9, 0, { ln("Recipe: X"), ln("Already known", RED), ln("Use: Teaches you how to make X.", GREEN, 38), ln("X"), ln("Requires Level 5") })
item("broken", 4, 0, { ln("Old Sword"), ln("Durability 0 / 40", RED) })
item("fetch", 9, 0, { ln("Retrieving item information", RED) })
''')
check('6a gear you can\'t wear: washed, the reason its first red line', ev('washed("plate")') is True and ev('ns.ItemUnusable("plate")') == 'Plate')
check('6b a potion with a red level after its "Use:" line: washed (it is no recipe)', ev('washed("potion")') is True and ev('ns.ItemUnusable("potion")') == 'Requires Level 30')
check('6c what you can use: not washed', ev('washed("fine")') is False and ev('ns.ItemUnusable("fine")') is None)
check('6d a recipe already known, a broken piece: not washed, as before', ev('washed("known")') is False and ev('washed("broken")') is False)
check('6e still being fetched: no verdict', ev('washed("fetch")') is False and ev('select(2, ns.ItemUnusable("fetch"))') is True)
check('6f nothing but recipes is ever cut', ev('tallied("a recipe")') == ev('(function() local n = 0 for _, v in pairs(MinimalUIDB.recipecut) do n = n + v end return n end)()'))

# A recipe that itself needs a level you have not reached (the item's own level).
ex('item("lvl", 9, 20, { ln("Recipe: X"), ln("Requires Level 20", RED), ln("Use: Teaches you how to make X.", GREEN, 38), ln("X"), ln("Requires Level 5") })')
check('7a the recipe\'s own level, before the teaching line: washed', ev('washed("lvl")') is True)
ex('item("lvl2", 9, 20, { ln("Recipe: X"), ln("Use: Teaches you how to make X.", GREEN, 38), ln("Requires Level 20", RED), ln("X") })')
check('7b written after it: the bags still wash it, by the level asked plainly', ev('washed("lvl2")') is True)
ex('LEVEL = 25; forget()')
check('7c at that level neither is washed', ev('washed("lvl")') is True and ev('washed("lvl2")') is False)

# The older road: a tooltip of our own, read line by line.
ex('''
C_TooltipInfo.GetHyperlink = nil
SCAN = {}
scan = { SetOwner = function() end, NumLines = function() return #SCAN end,
  SetHyperlink = function(_, link)
    SCAN = ITEMS[link].lines
    for i, l in ipairs(SCAN) do
      local c, rc = l.leftColor or WHITE, l.rightColor or WHITE
      _G["MeniscusItemScanTextLeft" .. i] = { GetText = function() return l.leftText end, GetTextColor = function() return c.r, c.g, c.b end }
      _G["MeniscusItemScanTextRight" .. i] = { GetText = function() return l.rightText end, GetTextColor = function() return rc.r, rc.g, rc.b end }
    end
    for i = #SCAN + 1, 30 do _G["MeniscusItemScanTextLeft" .. i] = nil; _G["MeniscusItemScanTextRight" .. i] = nil end
  end }
function CreateFrame() return scan end
''')
check('8a by a tooltip of our own: the report', ev('ns.ItemUnusable("recipe")') is None, ev('ns.ItemUnusable("recipe")'))
check('8b its own requirement', ev('ns.ItemUnusable("hard")') == 'Requires Alchemy (125)' and ev('ns.ItemUnusable("late")') == 'Requires Alchemy (125)')
check('8c the made thing\'s armour kind on the right side', ev('ns.ItemUnusable("pattern")') is None, ev('ns.ItemUnusable("pattern")'))
check('8d gear is judged as ever', ev('ns.ItemUnusable("plate")') == 'Plate' and ev('ns.ItemUnusable("fine")') is None)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
