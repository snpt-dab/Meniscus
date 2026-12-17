"""The bags' red wash, and the red lines a tooltip has for the moment only.

Reported on 0.1.1047: "all my items in my inventory were red-washed until i
reloaded". On record (`cantwhy`): the game writes "Cannot be disenchanted"
red on a bag slot's tooltip while Disenchant waits for its item, and "Cannot
change equip status while in combat" red in a fight. A tile's verdict is
kept by the item's link until a level, a skill or a reload; and Disenchant
pressed with the bags shut opens them, every tile judged under the waiting
spell.

Run here: Bags.lua's judging (`unusable`, `B.CantNow`, `B.CantSettle`), its
`B.Aiming` and its look at a waiting spell (`B.AimLook`), with the real
`ns.ItemUnusable` helpers out of Theme.lua, against a stand-in game that
writes those two lines as the record has them.

    PYTHONPATH=<folder with lupa> python dist/tests/bag_cant_now.py [-v] [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
TSRC = io.open(os.path.join(ADDON, 'Theme.lua'), encoding='utf-8').read()
BSRC = io.open(os.path.join(ADDON, 'Bags.lua'), encoding='utf-8').read()


def cut(s, a, b):
    i = s.index(a)
    return s[i:s.index(b, i)]


THEME = cut(TSRC, '-- Can this character use the item?', "-- (0.1.719) What an item's tooltip says")
AIMING = cut(BSRC, 'function B.Aiming()', 'function B.AimAttrs')
JUDGE = cut(BSRC, "-- Something you can't use (0.1.648)", 'local function updateButton(b)')
LOOK = cut(BSRC, '-- ── A spell that wants an item', '-- ── end of a spell that wants an item')

HEAD = r'''
MinimalUIDB = {}
ns = { Call = function(fn, ...) if type(fn) ~= "function" then return nil end local r = { pcall(fn, ...) } if r[1] then return unpack(r, 2) end end }
call = ns.Call
function issecretvalue() return false end
function secret() return false end
function num(v) return type(v) == "number" end
function wipe(t) for k in pairs(t) do t[k] = nil end end
NOW = 100
function GetTime() return NOW end
function date() return "12:00:00 " end
EVENTS = {}
function CreateFrame() return { RegisterEvent = function() end, SetScript = function(_, _, fn) EVENTS[#EVENTS + 1] = fn end } end
function fire() for _, fn in ipairs(EVENTS) do fn() end end   -- a level, a skill, a reload: what was judged is let go
UIParent = {}
LEVEL = 20
function UnitLevel() return LEVEL end
Enum = { ItemClass = { Recipe = 9 }, TooltipDataLineType = { ItemSpellTriggerLearn = 38, Blank = 1 } }
RED, WHITE = { r = 1, g = 0.125, b = 0.125 }, { r = 1, g = 1, b = 1 }

-- the game: a spell waits for an item; a fight
WAITS, FIGHT = false, false
function SpellIsTargeting() return WAITS end
function SpellCanTargetItem() return WAITS end
function InCombatLockdown() return FIGHT end
function ns.IsFeedingPet() return false end
C_Spell = {}
function C_Spell.GetSpellInfo(name) return name == "Disenchant" and { spellID = 13262, name = name } or nil end
function C_Spell.IsCurrentSpell(id) return WAITS and id == 13262 end

-- things by link: the level it needs, its own red line (or nil), can Disenchant take it, is it worn
ITEMS = {}
function item(link, need, red, takes, worn) ITEMS[link] = { need = need or 0, red = red, takes = takes, worn = worn } end
ASKED = 0
C_Item = {
  GetItemInfoInstant = function(link) local it = ITEMS[link] if it then return 1, "t", "s", "", 1, 0, 0 end end,
  GetItemInfo = function(link) local it = ITEMS[link] if it then return "n", link, 1, 1, it.need end end,
}
local function lines(link)
    local it = ITEMS[link]
    if not it then return nil end
    local t = { { leftText = link, leftColor = WHITE } }
    if it.red then t[#t + 1] = { leftText = it.red, leftColor = RED } end
    -- the two lines on record, each for its moment only
    if WAITS and not it.takes then t[#t + 1] = { leftText = "Cannot be disenchanted", leftColor = RED } end
    if FIGHT and it.worn then t[#t + 1] = { leftText = "Cannot change equip status while in combat", leftColor = RED } end
    return { lines = t }
end
C_TooltipInfo = {
  GetHyperlink = function(link) return lines(link) end,
  GetBagItem = function(bag, slot) ASKED = ASKED + 1 return BAG[slot] and lines(BAG[slot]) end,
}

-- our bags: a window, and a tile per slot whose wash is what the judging says
BAG = {}
B = { db = {}, shown = false, opens = 0, looks = 0 }
WASH = {}
function B:SetTargeting(on) self.targeting = on end
function B:Open() if not self.shown then self.opens = self.opens + 1 end self.shown = true self:Refresh() end
function B:Shut() self.shown = false end
function washed(link) for slot, l in pairs(BAG) do if l == link then return WASH[slot] == true end end end
function count() local n = 0 for slot in pairs(BAG) do if WASH[slot] then n = n + 1 end end return n end
function noted(what) local n = 0 for k, v in pairs(MinimalUIDB.cantnow or {}) do if k:find(what, 1, true) then n = n + v end end return n end
'''
TAIL = r'''
function B:Refresh()
    if not self.shown then return end
    self.looks = self.looks + 1
    for slot, link in pairs(BAG) do WASH[slot] = unusable(0, slot, link) and true or false end
end
function look() B.AimLook() end
function press() WAITS = true ns.AimHint(13262) look() end   -- Disenchant pressed: it waits for its item
function cast() WAITS = false look() end                     -- given its item, or let go
function fight(on) FIGHT = on if not on then look() end end  -- (the look hears a fight end)
'''
STOCK = r'''
item("linen", 0, nil, false)                    -- cloth: nothing Disenchant takes
item("potion", 5, nil, false)
item("greens", 10, nil, true)                   -- a green piece: Disenchant takes it
item("whites", 0, nil, false, true)             -- a white piece: worn, not taken
item("plate", 0, "Classes: Warrior", false, true)   -- another class's piece
item("later", 30, "Requires Level 30", true, true)  -- a piece for level 30
BAG = { "linen", "potion", "greens", "whites", "plate", "later" }
'''


def world(aiming=AIMING, judge=JUDGE, look=LOOK):
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(HEAD)
    rt.execute(THEME)
    rt.execute(aiming + '\n' + judge + '\n' + look + '\n' + TAIL)
    rt.execute(STOCK)
    return rt


fails = []
n = [0]


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (%s)' % (extra,)) if extra != '' and not ok else ''))


def washes(rt):
    return sorted(l for l in ('linen', 'potion', 'greens', 'whites', 'plate', 'later') if rt.eval('washed("%s")' % l))


RIGHT = ['later', 'plate']

# ── 1. the report: after a reload, Disenchant pressed with the bags shut ────
rt = world()
rt.execute('press()')
check('1a Disenchant pressed with the bags shut: they open', rt.eval('B.shown') and rt.eval('B.opens') == 1)
check('1b ... and nothing is washed for what Disenchant will not take', washes(rt) == ['later'], washes(rt))
check('1c ... the tooltips were not asked while the spell waits', rt.eval('ASKED') == 0, rt.eval('ASKED'))
check('1d ... a piece over your level is washed all the same (its level, asked plainly)', rt.eval('washed("later")'))
rt.execute('cast()')
check('1e the spell cast: the tiles are looked at again, each by its own red line', washes(rt) == RIGHT and rt.eval('B.looks') == 2, (washes(rt), rt.eval('B.looks')))
rt.execute('press() cast() B:Shut() B:Open()')
check('1f the next Disenchant, and the bags opened again: still right', washes(rt) == RIGHT, washes(rt))
check('1g the record says what was done', rt.eval('noted("a spell waits for an item")') == 6 and rt.eval('noted("a fight")') == 0, rt.eval('noted("a spell")'))

# ── 2. judged before the wait: it stands through it ─────────────────────────
rt = world()
rt.execute('B:Open()')
check('2a the bags opened first: washed by their own red lines', washes(rt) == RIGHT, washes(rt))
asked = rt.eval('ASKED')
rt.execute('press() B:Refresh()')
check('2b Disenchant then waits: what was judged stands, another class\'s piece stays washed', washes(rt) == RIGHT, washes(rt))
check('2c ... and no tooltip is asked again', rt.eval('ASKED') == asked, (asked, rt.eval('ASKED')))
looks = rt.eval('B.looks')
rt.execute('cast()')
check('2d nothing was owed: the spell cast brings no look of its own', rt.eval('B.looks') == looks and washes(rt) == RIGHT)

# ── 3. what was judged is let go while the spell waits (a skill gained) ─────
rt = world()
rt.execute('B:Open() press() fire() B:Refresh()')
check('3a let go during the wait and looked at: only the level speaks', washes(rt) == ['later'], washes(rt))
rt.execute('cast()')
check('3b the wait over: right again', washes(rt) == RIGHT, washes(rt))

# ── 4. a fight ──────────────────────────────────────────────────────────────
rt = world()
rt.execute('fight(true) B:Open()')
check('4a the bags first opened in a fight: nothing worn is washed for the fight\'s own line', washes(rt) == ['later'], washes(rt))
check('4b ... counted as a fight\'s', rt.eval('noted("a fight")') == 6 and rt.eval('noted("a spell waits")') == 0)
rt.execute('fight(false)')
check('4c the fight over: looked at again, right', washes(rt) == RIGHT and rt.eval('B.looks') == 2, (washes(rt), rt.eval('B.looks')))
rt.execute('fight(true) B:Refresh() fight(false)')
check('4d the next fight: what is on file stands, nothing owed', washes(rt) == RIGHT and rt.eval('B.looks') == 3, rt.eval('B.looks'))

# ── 5. one moment ends inside another ───────────────────────────────────────
rt = world()
rt.execute('B:Open() fire() fight(true) WAITS = true B:Refresh() cast()')
check('5a a spell cast in a fight: the fight is still on, nothing is settled yet', washes(rt) == ['later'] and rt.eval('B.cantOwed') is True, washes(rt))
rt.execute('fight(false)')
check('5b ... settled when the fight ends', washes(rt) == RIGHT and rt.eval('B.cantOwed') is None, washes(rt))

# ── 6. the bags shut when the moment ends ───────────────────────────────────
rt = world()
rt.execute('press() B:Shut() cast()')
check('6a shut before the spell was cast: nothing owed any more, no look', rt.eval('B.cantOwed') is None and rt.eval('B.looks') == 1)
rt.execute('B:Open()')
check('6b opened later: right', washes(rt) == RIGHT, washes(rt))

# ── 7. the way of before, as reported ───────────────────────────────────────
OLD = JUDGE.replace('local data = not now and TI', 'local data = TI')
if OLD != JUDGE:
    rt = world(judge=OLD)
    rt.execute('press()')
    check('7a (the tooltip asked during the wait) everything Disenchant will not take is washed', washes(rt) == ['later', 'linen', 'plate', 'potion', 'whites'], washes(rt))
    rt.execute('cast() B:Shut() B:Open()')
    check('7b ... and stays so after the spell, as reported', washes(rt) == ['later', 'linen', 'plate', 'potion', 'whites'], washes(rt))
else:
    check('7 the judging has the line this test puts back', False)

# ── 8. the switch and the code's own names ──────────────────────────────────
check('8a the look at a waiting spell settles what is owed', 'B.CantSettle()' in LOOK)
check('8b the moment is the game\'s own test for a waiting spell, and the fight\'s lock',
      'B.Aiming()' in JUDGE and 'InCombatLockdown' in JUDGE)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
