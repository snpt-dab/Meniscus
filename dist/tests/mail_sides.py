"""The mailbox's To box: no character of yours of the other side, tried outside the game.

Reported: "mailbox autocomplete should not include matches on opposing
faction alts - i can't send mail to them". Run here: the part of Mail.lua
from "Your characters of the other side" to the end of suggestName, as it
stands, against a saved file whose mail list spells the realm without its
space and whose Roster spells it with one (as the real one does).

    PYTHONPATH=<folder with lupa> python dist/tests/mail_sides.py [-v] [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Mail.lua'), encoding='utf-8').read()
BLOCK = SRC[SRC.index('-- ── Your characters of the other side'):SRC.index('-- (0.1.724) Forever names have a second name')]

HEAD = r"""
MYSIDE = "Alliance"
GAME = {}      -- what the game's own list answers, in order
ASKED = 0
ML = {}
ns = { Alts = { SideOf = function(ch) return ch.fa end, MySide = function() return MYSIDE end } }
MinimalUIDB = {
    chars = { TwinPeaks = { Me = true, Ann = true, Bea = true, Zed = true, Odd = true }, Elsewhere = { Bob = true, Cat = true } },
    roster = {
        ["Twin Peaks"] = { Me = { fa = "Alliance" }, Ann = { fa = "Alliance" }, Bea = { fa = "Horde" }, Zed = { fa = "Horde" }, Odd = {} },
        Elsewhere = { Bob = { fa = "Horde" }, Cat = { fa = "Alliance" } },
    },
}
function UnitName() return "Me" end
AUTOCOMPLETE_LIST = { MAIL = { include = 1, exclude = 0 } }
C_AutoComplete = { GetAutoCompleteResults = function(typed, many)
    ASKED = many
    local out = {}
    for _, n in ipairs(GAME) do
        if #out < many and n:lower():sub(1, #typed) == typed:lower() then out[#out + 1] = { name = n } end
    end
    return out
end }
local function secret() return false end
local function num(v) return type(v) == "number" end
local function call(fn, ...) if type(fn) == "function" then return fn(...) end end
local function myRealm() return "TwinPeaks" end
"""
lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.globals().SRC = HEAD + BLOCK + '\nSUGGEST, SIDES = suggestName, ML.Sides\n'
lua.execute('assert(loadstring(SRC, "Mail.lua (the other side)"))()')
ev = lua.eval

checks, fails = 0, []
def check(what, ok, got=None):
    global checks
    checks += 1
    if not ok: fails.append(what); print('FAIL', what, '| got:', got)
    elif VERBOSE: print('ok  ', what)
def sug(typed):
    lua.globals().TYPED = typed
    return ev('SUGGEST(TYPED)')
def note(): return dict(ev('MinimalUIDB.mailside or {}').items())

check('a a character of yours of your side: suggested, as before', sug('an') == 'Ann', sug('an'))
check('b one of the other side: not suggested', sug('be') is None and sug('z') is None, (sug('be'), sug('z')))
check('c and counted in the record', note().get('your own names: one of the other side passed over', 0) >= 2, note())
check('d one whose side is not on file: suggested, as before', sug('od') == 'Odd', sug('od'))
check('e on another realm: your side with its realm, the other side not at all', sug('ca') == 'Cat-Elsewhere' and sug('bo') is None, (sug('ca'), sug('bo')))
check('f the realm spelt another way in the two lists is one realm', ev('SIDES.Of("Bea", "TwinPeaks")') == 'Horde' and ev('SIDES.Of("Bea", "Twin Peaks")') == 'Horde' and ev('SIDES.Of("Bea", "Elsewhere")') is None)
check('g a name with its second name is known by its first', ev('SIDES.Other("Bea Smith")') is True and ev('SIDES.Other("Ann Smith")') is False and ev('SIDES.Other("Bob-Elsewhere")') is True)
lua.execute('GAME = { "Bea", "Beatrix", "Bert" }')
check('h the game\'s own list hands yours of the other side first: the next name is taken', sug('be') == 'Beatrix' and ev('ASKED') == ev('SIDES.ASK'), sug('be'))
check('i and that is counted', note().get("the game's list: a character of yours of the other side passed over", 0) >= 1, note())
lua.execute('GAME = { "Zed" }')
check('j the game\'s list with nothing else: nothing', sug('ze') is None, sug('ze'))
lua.execute('GAME = { "Stranger" }')
check('k anyone else from the game\'s list: as before', sug('st') == 'Stranger', sug('st'))
lua.execute('GAME = {}; MYSIDE = nil')
check('l your own side not known: nothing is left out', sug('be') == 'Bea' and sug('z') == 'Zed', (sug('be'), sug('z')))
lua.execute('MYSIDE = "Horde"')
check('m played from the other side: the other half is left out', sug('be') == 'Bea' and sug('an') is None and sug('ca') is None and sug('bo') == 'Bob-Elsewhere', (sug('be'), sug('an')))
lua.execute('MYSIDE = "Alliance"; MinimalUIDB.roster = nil')
check('n no Roster on file: nothing is left out, no fault', sug('be') == 'Bea', sug('be'))
lua.execute('ns.Alts = nil')
check('o the Roster\'s code not there: the same', sug('z') == 'Zed', sug('z'))

print('%d checks, %d failed' % (checks, len(fails)))
sys.exit(1 if fails else 0)
