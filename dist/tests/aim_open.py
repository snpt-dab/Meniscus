"""A spell that waits for an item: which window opens, and that it can be closed.

Reported on 0.1.830: Disenchant pressed on the professions disc by the map:
"i expected my bags to open, but instead, my character panel opened", and
the panel's X closed it "for a fraction of a second ... but then the panel
just opens again", until the spell was let go with a right click.

Run here, look by look: Bags.lua's "A spell that wants an item" and
Character.lua's "the sheet and a spell that wants an item", against a
stand-in game in which a spell waits for an item, the cursor changes (each
change makes both modules look again), and windows are opened and closed.

    PYTHONPATH=<folder with lupa> python dist/tests/aim_open.py [-v] [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')


def part(name, a, b):
    s = io.open(os.path.join(ADDON, name), encoding='utf-8').read()
    return s[s.index(a):s.index(b)]


BAGS = part('Bags.lua', '-- ── A spell that wants an item', '-- ── end of a spell that wants an item')
SHEET = part('Character.lua', '    -- ── the sheet and a spell that wants an item', '    -- ── end of the sheet and a spell that wants an item')

HEAD = r"""
NOW = 100
function GetTime() return NOW end
function date() return "12:00:00 " end
function num(v) return type(v) == "number" end
MinimalUIDB = {}
ns = {}
-- the game
WAITS, ITEM, FIGHT = false, true, false   -- a spell waits; it wants an item; in a fight
CURRENT = {}                              -- spells the game calls current
BLIND = false                             -- the game does not call a WAITING spell current
KNOWN = { Disenchant = 13262, ["Pick Lock"] = 1804 }
ENCHANT = 7418
function SpellIsTargeting() return WAITS end
function SpellCanTargetItem() return ITEM end
function InCombatLockdown() return FIGHT end
C_Spell = {}
function C_Spell.GetSpellInfo(name) ASKED = (ASKED or 0) + 1 local id = KNOWN[name] return id and { spellID = id, name = name } or nil end
function C_Spell.IsCurrentSpell(id) return (not BLIND) and CURRENT[id] == true end
LATER = {}
C_Timer = { After = function(t, f) LATER[#LATER + 1] = f end }
-- our windows
B = { opens = 0, shown = false }
function B:SetTargeting(on) self.targeting = on end
function B:Open() if FIGHT then return false end if not self.shown then self.opens = self.opens + 1 end self.shown = true return true end
win = { shown = false }
function win:IsShown() return self.shown end
C = { opens = 0, tab = "gear" }
function C:Open(tab) if not (win.shown and self.tab == tab) then self.opens = self.opens + 1 end win.shown = true self.tab = tab end
COVERS = false
function showCovers() COVERS = true end
function hideCovers() COVERS = false end
"""
TAIL = r"""
-- every change of the cursor, and every change of the spell, makes both look
function look()
  B.AimLook() C.AimLook()
  for round = 1, 3 do local l = LATER LATER = {} for _, f in ipairs(l) do f() end end
  NOW = NOW + 0.05
end
function looks(n) for i = 1, n do look() end end
-- a spell starts waiting for an item: from one of our buttons (told to us), or from anywhere else
function press(id) ns.AimHint(id) WAITS = true CURRENT = { [id] = true } look() end
function cast(id) WAITS = true CURRENT = { [id] = true } look() end
function letGo() WAITS = false CURRENT = {} look() end
function state() return B.opens .. " bags, " .. C.opens .. " sheet" end
"""

fails, n = [], [0]


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra != '' and not ok else ''))


def game(extra=''):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(HEAD)
    lua.execute(extra)
    lua.execute(BAGS)
    lua.execute(SHEET)
    lua.execute(TAIL)
    return lua


# 1. The report, first half: Disenchant on the disc.
lua = game()
lua.execute('press(13262)')
check('Disenchant on the disc: the bags open, the sheet does not', lua.eval('state()') == '1 bags, 0 sheet' and lua.eval('B.shown') and not lua.eval('win.shown'), lua.eval('state()'))
lua.execute('looks(6)')
check('the cursor moving about: nothing more opens', lua.eval('state()') == '1 bags, 0 sheet', lua.eval('state()'))
lua.execute('B.shown = false looks(6)')
check('the bags closed by hand while the spell waits: they stay closed', not lua.eval('B.shown') and lua.eval('state()') == '1 bags, 0 sheet', lua.eval('state()'))
lua.execute('letGo() NOW = NOW + 5 press(13262)')
check('let go, pressed again: the bags open again', lua.eval('B.shown') and lua.eval('state()') == '2 bags, 0 sheet', lua.eval('state()'))
lua.execute('letGo()')

# 2. The report, second half: a spell that wants gear; the sheet's X.
lua.execute('NOW = NOW + 5 cast(ENCHANT)')
check('an enchantment: the sheet opens on the gear, with its covers', lua.eval('win.shown') and lua.eval('C.tab') == 'gear' and lua.eval('COVERS') and lua.eval('state()') == '2 bags, 1 sheet', lua.eval('state()'))
lua.execute('win.shown = false looks(8)')
check('its X pressed while the spell waits: the sheet STAYS closed', not lua.eval('win.shown') and lua.eval('state()') == '2 bags, 1 sheet', lua.eval('state()'))
lua.execute('win.shown = true C.tab = "gear" COVERS = false look()')
check('opened again by hand: the covers come back', lua.eval('COVERS') is True)
lua.execute('letGo()')
check('let go: the covers are put away, the sheet is left as it is', lua.eval('COVERS') is False and lua.eval('win.shown'))
lua.execute('win.shown = false NOW = NOW + 5 cast(ENCHANT)')
check('the next enchantment opens the sheet again', lua.eval('win.shown') and lua.eval('state()') == '2 bags, 2 sheet', lua.eval('state()'))
lua.execute('letGo()')

# 3. The sheet on another page when the spell starts: turned to the gear once.
lua.execute('win.shown = true C.tab = "pet" NOW = NOW + 5 cast(ENCHANT)')
check('the sheet on another page: turned to the gear', lua.eval('C.tab') == 'gear')
lua.execute('C.tab = "pet" looks(5)')
check('turned back by hand: left there', lua.eval('C.tab') == 'pet', lua.eval('C.tab'))
lua.execute('letGo()')

# 4. Feed Pet, as before.
lua.execute('B.shown = false win.shown = false b0, s0 = B.opens, C.opens NOW = NOW + 5 cast(6991)')
check('Feed Pet: the bags, not the sheet', lua.eval('B.shown') and not lua.eval('win.shown') and lua.eval('B.opens - b0') == 1 and lua.eval('C.opens - s0') == 0)
lua.execute('B.shown = false looks(5)')
check('Feed Pet: the bags can be closed too', not lua.eval('B.shown'))
lua.execute('letGo()')

# 5. Disenchant from an action bar (no button of ours): by what the game calls current.
lua = game()
lua.execute('cast(13262)')
check('Disenchant from an action bar: the bags', lua.eval('state()') == '1 bags, 0 sheet', lua.eval('state()'))
lua.execute('letGo() NOW = NOW + 5 cast(1804)')
check('Pick Lock: the bags', lua.eval('state()') == '1 bags, 0 sheet' and lua.eval('B.shown'), lua.eval('state()'))
lua.execute('B.shown = false letGo() NOW = NOW + 5 cast(1804)')
check('and again after letting go', lua.eval('state()') == '2 bags, 0 sheet', lua.eval('state()'))

# 6. A game that does not call a waiting spell current: our own button's word is enough.
lua = game('BLIND = true')
lua.execute('press(13262) looks(5)')
check('a game that will not say which spell waits: the disc\'s press says it', lua.eval('state()') == '1 bags, 0 sheet', lua.eval('state()'))
lua.execute('NOW = NOW + 30 looks(3)')
check('half a minute of waiting: still the bags\' business, the sheet stays shut', lua.eval('state()') == '1 bags, 0 sheet', lua.eval('state()'))
lua.execute('letGo() NOW = NOW + 0.2 cast(ENCHANT)')
check('let go, and an enchantment right after: the press\'s word no longer holds, the sheet', lua.eval('state()') == '1 bags, 1 sheet', lua.eval('state()'))
lua.execute('letGo() win.shown = false NOW = NOW + 5 cast(13262)')
check('(and there,Disenchant from an action bar gets the sheet: the game gave nothing to go by)', lua.eval('state()') == '1 bags, 2 sheet', lua.eval('state()'))

# 7. A press of ours that starts no wait says nothing about a later spell.
lua = game()
lua.execute('ns.AimHint(13262) NOW = NOW + 10 cast(ENCHANT)')
check('an old press: the enchantment gets the sheet', lua.eval('state()') == '0 bags, 1 sheet', lua.eval('state()'))
lua = game()
lua.execute('press(2575)')
check('a press of a spell that is not one of the bags\' (and wants an item): the sheet', lua.eval('state()') == '0 bags, 1 sheet', lua.eval('state()'))

# 8. A game that knows Disenchant under another name: the sheet, as before, but once.
lua = game('KNOWN = {}')
lua.execute('cast(13262) win.shown = false looks(6)')
check('the name not known: the sheet once, and it can be closed', lua.eval('state()') == '0 bags, 1 sheet' and not lua.eval('win.shown'), lua.eval('state()'))

# 9. A spell that waits for something else than an item: nothing opens.
lua = game('ITEM = false')
lua.execute('cast(ENCHANT) looks(3)')
check('a spell waiting for a place or a creature: nothing opens', lua.eval('state()') == '0 bags, 0 sheet', lua.eval('state()'))

# 10. In a fight: no window is forced, no error.
lua = game('FIGHT = true')
lua.execute('OK = pcall(press, 13262)')
check('in a fight: no error, the bags are not opened', lua.eval('OK') is True and not lua.eval('B.shown'))

# 11. The record: what was decided, the last eight.
lua = game()
lua.execute('for i = 1, 12 do press(13262) letGo() NOW = NOW + 5 end cast(ENCHANT)')
rec = list(lua.eval('MinimalUIDB.aimdiag').values())
check('the record: the last eight decisions, in words', len(rec) == 8 and rec[-1].endswith('an item is wanted: the sheet') and rec[-2].endswith('an item is wanted: Disenchant, the bags'), rec)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
