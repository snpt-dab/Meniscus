"""A hunter's aspect that is on is not asked for (QuickBuff.lua, "A BUFF THAT IS ON, HOWEVER THE GAME NAMES IT").

Reported by a tester on a hunter, 2026-12-05: "Aspect of the Hawk is popping
up a quickbuff while it's already active". No record came with it, so which
cause it was is not known. This runs the scan (everything from LONG_BUFF
down to the button, on the stand-in of bless_choice.py) against each way
reading found that an aspect could be on and still be asked for: an older
rank, a buff that is another spell than the one cast, an aspect the list
does not name, one the game shows on its stance bar only. And what must not
change: nothing on you is still asked for, a near name is not the family,
and a timed buff of a weaker rank (no family) is still asked for.

The in-fight half (the spell numbers given to the game) is in
self_missing.py, part 8.

    PYTHONPATH=<folder with lupa> python dist/tests/aspect_on.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'QuickBuff.lua'), encoding='utf-8').read()
CHUNK = SRC[SRC.index('local LONG_BUFF = 300'):SRC.index('-- ── Button ─')]
BLESS = io.open(os.path.join(HERE, 'bless_choice.py'), encoding='utf-8').read()
i = BLESS.index("HEAD = r'''") + len("HEAD = r'''")
HEAD = BLESS[i:BLESS.index("'''\n\nTAIL = r'''")]
i = BLESS.index("TAIL = r'''") + len("TAIL = r'''")
TAIL = BLESS[i:BLESS.index("'''", i)]

n, fails = [0], []
def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' | got ' + str(got)))

HUNTER = r'''
ns.version = "test"
UNITS.player.class = "HUNTER"
SPELLS["Aspect of the Hawk"] = { id = 5003, rank = 3 }
SPELLS["Aspect of the Monkey"] = { id = 5101, rank = 1 }
SPELLS["Aspect of the Cheetah"] = { id = 5201, rank = 1 }
SPELLS["Inner Fire"] = { id = 702, rank = 2 }
SPELLS["Frost Armor"] = { id = 801, rank = 1 }
RANKS[5001], RANKS[5003], RANKS[5101], RANKS[5201], RANKS[9002] = 1, 3, 1, 1, 1
RANKS[701], RANKS[702], RANKS[801] = 1, 2, 1
NAMES = { [5003] = "Aspect of the Hawk", [5101] = "Aspect of the Monkey", [7001] = "Battle Stance" }
C_Spell.GetSpellName = function(id) return NAMES[id] end
FORMS = {}
function GetNumShapeshiftForms() return #FORMS end
function GetShapeshiftFormInfo(i) local f = FORMS[i] return 1, f.active, true, f.id end
function lines()
  local t, out = MinimalUIDB.selfdiag, {}
  if type(t) == "table" then for _, s in ipairs(t) do out[#out + 1] = s end end
  return out
end
'''


def world(pre=''):
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(HEAD)
    rt.execute(HUNTER)
    if pre:
        rt.execute(pre)
    rt.execute(CHUNK + TAIL + ' BUFFS = CLASS_BUFFS ')
    return rt


def offered(rt):
    r = rt.eval('SCAN()')
    return (r[0], r[1]) if isinstance(r, tuple) else (r, None)


def lines(rt):
    return list(rt.eval('lines()').values())


HAWK = ('Aspect of the Hawk', 'player')
NONE = (None, None)

# ── 1. As before ───────────────────────────────────────────────────────────
rt = world()
check('1a no aspect on: Hawk is asked for', offered(rt) == HAWK, offered(rt))
rt.execute('put("player", "Aspect of the Hawk", "player", 0, 0)')
check('1b your best Hawk on: nothing', offered(rt) == NONE, offered(rt))
rt.execute('off("player") put("player", "Aspect of the Cheetah", "player", 0, 0)')
check('1c another aspect of the list on: nothing', offered(rt) == NONE, offered(rt))
rt.execute('off("player")')
check('1d taken off again: asked for', offered(rt) == HAWK, offered(rt))

# ── 2. The report: on, and it was asked for ────────────────────────────────
rt = world()
rt.execute('put("player", "Aspect of the Hawk", "player", 0, 0, 5001)')
check('2a an older rank of Hawk on (cast from a bar): nothing', offered(rt) == NONE, offered(rt))
rt = world()
rt.execute('put("player", "Aspect of the Hawk", "player", 0, 0, 9002)')
check('2b the buff is another spell than the one cast, with small print of its own: nothing', offered(rt) == NONE, offered(rt))
rt = world()
rt.execute('put("player", "Aspect of the Falcon", "player", 0, 0, 9100)')
check('2c an aspect the list does not name: nothing', offered(rt) == NONE, offered(rt))
rt = world()
rt.execute('put("player", "Aspect of the Hawk", "player", 500, 1800, 5001)')
check('2d an older rank, in a game where an aspect has an end: nothing', offered(rt) == NONE, offered(rt))
rt = world()
rt.execute('FORMS = { { id = 5101, active = false }, { id = 5003, active = true } }')
check('2e no buff to read, the stance bar says Hawk is the stance: nothing', offered(rt) == NONE, offered(rt))
rt.execute('FORMS = { { id = 5101, active = false }, { id = 5003, active = false } }')
check('2f on the stance bar but not the stance: asked for', offered(rt) == HAWK, offered(rt))
rt.execute('FORMS = { { id = 7001, active = true } }')
check('2g another kind of stance: asked for', offered(rt) == HAWK, offered(rt))
rt.execute('FORMS = { { id = HIDDEN, active = true }, { id = 5003, active = HIDDEN } }')
check('2h a stance bar that hides its answers: asked for, no error', offered(rt) == HAWK, offered(rt))
rt.execute('GetShapeshiftFormInfo = function() error("no") end FORMS = { {} }')
check('2i a stance bar that refuses: asked for, no error', offered(rt) == HAWK, offered(rt))
rt.execute('GetNumShapeshiftForms = nil')
check('2j a game with no stance bar: asked for, no error', offered(rt) == HAWK, offered(rt))

# ── 3. What is not the family ──────────────────────────────────────────────
rt = world()
rt.execute('put("player", "Hawk Eye", "player", 0, 0, 9200)')
check('3a a buff with Hawk in its name: still asked for', offered(rt) == HAWK, offered(rt))
rt.execute('off("player") put("player", "Aspect of Nature", "player", 0, 0, 9201)')
check('3b a name that only nearly begins the same: still asked for', offered(rt) == HAWK, offered(rt))
rt.execute('off("player") put("player", "Greater Aspect of the Hawk", "player", 0, 0, 9202)')
check('3c the family\'s name in the middle of another: still asked for', offered(rt) == HAWK, offered(rt))
rt.execute('''off("player")
local old = C_UnitAuras.GetAuraDataByIndex
C_UnitAuras.GetAuraDataByIndex = function(u, i) if i == 1 then return { name = HIDDEN, spellId = HIDDEN } end end''')
check('3d a buff whose name is hidden is not taken for an aspect', offered(rt) == HAWK, offered(rt))
rt = world()
rt.execute('RAISES = true')
check('3e a game that refuses to list your buffs: asked for, no error', offered(rt) == HAWK, offered(rt))
rt.execute('put("player", "Aspect of the Hawk", "player", 0, 0)')
check('3f and the best Hawk, found by its name, still counts', offered(rt) == NONE, offered(rt))
rt = world()
rt.execute('C_UnitAuras.GetAuraDataByIndex = nil')
check('3g a game without that call: asked for, no error', offered(rt) == HAWK, offered(rt))
rt = world()
rt.execute('put("player", "Aspect of the Hawk", "player", 0, 0, 5001) UNITS.party1 = { class = "HUNTER", guid = "G-2", auras = {} }')
rt.execute('off("player") put("party1", "Aspect of the Hawk", "someone", 0, 0)')
check('3h someone else\'s aspect is not yours', offered(rt) == HAWK, offered(rt))

# ── 4. Buffs with no family keep the rule of rank ──────────────────────────
rt = world('UNITS.player.class = "PRIEST" KNOWN["Power Word: Fortitude"] = false')
rt.execute('put("player", "Inner Fire", "player", 500, 600, 701)')
check('4a a priest\'s weaker Inner Fire: the better one is still asked for', offered(rt) == ('Inner Fire', 'player'), offered(rt))
rt.execute('put("player", "Inner Fire", "player", 500, 600, 702)')
check('4b the best one on: nothing', offered(rt) == NONE, offered(rt))
rt = world('UNITS.player.class = "MAGE"')
check('4c a mage with no armor: asked for', offered(rt) == ('Frost Armor', 'player'), offered(rt))
rt.execute('put("player", "Mage Armor", "player", 500, 1800, 9300)')
check('4d any armor of the list on: nothing', offered(rt) == NONE, offered(rt))
rt.execute('off("player") put("player", "Molten Armor", "player", 500, 1800, 9301)')
check('4e an armor the list does not name is no family: asked for (as before)', offered(rt) == ('Frost Armor', 'player'), offered(rt))

# ── 5. The walk itself ─────────────────────────────────────────────────────
rt = world()
rt.execute('''put("player", "Aspect of the Hawk", "player", 0, 0, 5001)
put("player", "Blessing of Might", "someone", 200, 300)
put("player", "Aspect of the Falcon", "player", 0, 0, 9100)
ASP = BUFFS.HUNTER[1]
OUT = {}
N = QB.Worn("player", ASP, OUT)''')
check('5a both of the family are counted, the blessing is not', rt.eval('N') == 2, rt.eval('N'))
check('5b and their numbers handed over', rt.eval('OUT[5001] == true and OUT[9100] == true and next(OUT, next(OUT, next(OUT))) == nil'))
check('5c asked without a table: the count alone, no error', rt.eval('QB.Worn("player", ASP)') == 2)
rt.execute('TS = { name = "Trueshot Aura", self = true } put("player", "Trueshot Aura", "player", 500, 1800, 9400) O2 = {}')
check('5d a buff with no family: by its name only', rt.eval('QB.Worn("player", TS, O2)') == 1 and rt.eval('O2[9400] == true'))
check('5e nobody there: none', rt.eval('QB.Worn("party4", ASP)') == 0)
check('5f the hunter\'s aspects are a family, and nothing else is', rt.eval('ASP.starts') == 'Aspect of the '
      and rt.eval('(function() local c = 0 for _, l in pairs(BUFFS) do for _, b in ipairs(l) do if b.starts then c = c + 1 end end end return c end)()') == 1)

# ── 6. The record ──────────────────────────────────────────────────────────
rt = world()
offered(rt); offered(rt)
ls = lines(rt)
check('6a asked for with nothing on: one line, however often it is looked at', len(ls) == 1, ls)
check('6b it says what was asked for, with your number and rank, and that nothing of its kind was on',
      ls and ls[0].startswith('asked for Aspect of the Hawk (yours: #5003 rank 3); on you of its kind: nothing; 0 buffs read'), ls)
rt = world()
rt.execute('put("player", "Hawk Eye", "player", 0, 0, 9200) put("player", "Blessing of Might", "someone", 200, 300)')
offered(rt)
ls = lines(rt)
check('6c a near name that was on is written down, with its number', ls and 'Hawk Eye #9200 rank nil, no end' in ls[0] and '2 buffs read' in ls[0] and 'Blessing' not in ls[0], ls)
rt = world()
rt.execute('put("player", "Aspect of the Hawk", "player", 0, 0, 5001)')
offered(rt); offered(rt)
ls = lines(rt)
check('6d kept quiet by the family rule: one line saying so, with what was on',
      len(ls) == 1 and ls[0].startswith('kept quiet by the family rule: Aspect of the Hawk (yours: #5003 rank 3)') and 'Aspect of the Hawk #5001 rank 1, no end' in ls[0], ls)
rt = world()
rt.execute('put("player", "Aspect of the Hawk", "player", 0, 0)')
offered(rt)
check('6e the best Hawk on, found by name: nothing to write down', lines(rt) == [], lines(rt))
rt = world()
rt.execute('FORMS = { { id = 5003, active = true } }')
offered(rt)
ls = lines(rt)
check('6f the stance bar\'s answer is in the line', ls and ls[0].endswith('stance bar says true'), ls)
rt = world('MinimalUIDB.selfdiag = { v = "older", "an old line" }')
offered(rt)
ls = lines(rt)
check('6g a record from another version is begun afresh', len(ls) == 1 and ls[0].startswith('asked for'), ls)
rt = world('MinimalUIDB.selfdiag = { v = "test" } for i = 1, 16 do MinimalUIDB.selfdiag[i] = "x" end')
offered(rt)
check('6h the record is never longer than sixteen lines', len(lines(rt)) == 16)
check('6i every line is short enough to keep', all(len(l) <= 400 for l in ls))
rt = world('MinimalUIDB = nil')
check('6j before the saved file is there: asked for, no error', offered(rt) == HAWK, offered(rt))
PROBE = io.open(os.path.join(ADDON, 'Probe.lua'), encoding='utf-8').read()
check('6k a bug report carries the record', 'c.selfbuff = { asked = db.selfdiag, fight = db.selffight, numbers = db.selfIDs }' in PROBE)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
