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
GUILD, FRIENDS = {}, {}
ASKED = 0
ML = {}
ns = { Alts = { SideOf = function(ch) return ch.fa end, MySide = function() return MYSIDE end } }
MinimalUIDB = {
    -- (the mail's own list of names: no longer read; Old is on it alone)
    chars = { TwinPeaks = { Me = true, Ann = true, Bea = true, Zed = true, Odd = true, Old = true } },
    roster = {
        ["Twin Peaks"] = { Me = { fa = "Alliance" }, Ann = { fa = "Alliance" }, Abe = { fa = "Alliance" }, Bea = { fa = "Horde" }, Zed = { fa = "Horde" }, Odd = {} },
        ["Far Realm"] = { Bob = { fa = "Horde" }, Cat = { fa = "Alliance" } },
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
function IsInGuild() return #GUILD > 0 end
function GetNumGuildMembers() return #GUILD end
function GetGuildRosterInfo(i) return GUILD[i] end
C_FriendList = { GetNumFriends = function() return #FRIENDS end, GetFriendInfoByIndex = function(i) return { name = FRIENDS[i] } end }
local function secret() return false end
local function num(v) return type(v) == "number" end
local function call(fn, ...) if type(fn) == "function" then return fn(...) end end
local function myRealm() return "TwinPeaks" end
"""
lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.globals().SRC = HEAD + BLOCK + '\nSUGGEST, SIDES, GAMENAMES = suggestName, ML.Sides, gameNames\n'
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

# the Roster
check('a a character of yours of your side: suggested', sug('an') == 'Ann', sug('an'))
check('b one of the other side: not suggested', sug('be') is None and sug('z') is None, (sug('be'), sug('z')))
check('c and counted in the record', note().get('the Roster: one of the other side passed over', 0) >= 2, note())
check('d one whose side is not on file: suggested', sug('od') == 'Odd', sug('od'))
check('e on another realm: your side, its realm written without spaces; the other side not at all', sug('ca') == 'Cat-FarRealm' and sug('bo') is None, (sug('ca'), sug('bo')))
check('f the realm spelt another way in the two lists is one realm', ev('SIDES.Of("Bea", "TwinPeaks")') == 'Horde' and ev('SIDES.Of("Bea", "Twin Peaks")') == 'Horde' and ev('SIDES.Of("Bea", "Far Realm")') is None)
check('g a name with its second name is known by its first', ev('SIDES.Other("Bea Smith")') is True and ev('SIDES.Other("Ann Smith")') is False and ev('SIDES.Other("Bob-FarRealm")') is True)
check('h a name on the mail\'s old list alone (never on the Roster, or taken off it): not suggested', sug('ol') is None, sug('ol'))
check('i yourself: never', sug('m') is None, sug('m'))
check('j of several that fit, the first by the alphabet, every time', all(sug('a') == 'Abe' for _ in range(5)), sug('a'))
lua.execute('MinimalUIDB.roster["Twin Peaks"].Abe = nil')
check('k one taken off the Roster is gone from the To box', sug('ab') is None and sug('a') == 'Ann', (sug('ab'), sug('a')))
# guild, then friends
lua.execute('GUILD = { "Gil Mate", "Anna Mate" }; FRIENDS = { "Gilbert Friend", "Fay Friend" }')
check('l the Roster before the guild', sug('an') == 'Ann', sug('an'))
check('m the guild before friends', sug('gi') == 'Gil Mate', sug('gi'))
check('n a friend', sug('fa') == 'Fay Friend', sug('fa'))
# the game's own list
lua.execute('GAME = { "Stranger", "Zed" }')
check('o the game\'s own list of everyone it knows is no source of suggestions', sug('st') is None and sug('ze') is None, (sug('st'), sug('ze')))
lua.execute('GAME = { "Bea Smith", "Bea Jones", "Bert" }')
check('p asked for a second name, it never gives a character of yours of the other side: the next name', ev('GAMENAMES("be")') == 'Bert' and ev('ASKED') == ev('SIDES.ASK'), ev('GAMENAMES("be")'))
check('q and that is counted', note().get("the game's list: a character of yours of the other side passed over", 0) >= 2, note())
lua.execute('GAME = { "Ann Smith" }')
check('r a second name for one of your side: given', ev('GAMENAMES("ann ")') == 'Ann Smith', ev('GAMENAMES("ann ")'))
# what is not known
lua.execute('GAME = {}; MYSIDE = nil')
check('s your own side not known: nobody on the Roster is left out', sug('be') == 'Bea' and sug('z') == 'Zed', (sug('be'), sug('z')))
lua.execute('MYSIDE = "Horde"')
check('t played from the other side: the other half is left out', sug('be') == 'Bea' and sug('ca') is None and sug('bo') == 'Bob-FarRealm' and sug('od') == 'Odd', (sug('be'), sug('ca')))
lua.execute('MYSIDE = "Alliance"; MinimalUIDB.roster = nil')
check('u no Roster on file: guild and friends still, no fault', sug('be') is None and sug('gi') == 'Gil Mate', (sug('be'), sug('gi')))
lua.execute('ns.Alts = nil; MinimalUIDB.roster = { ["Twin Peaks"] = { Bea = { fa = "Horde" } } }')
check('v the Roster\'s code not there: nobody is left out', sug('be') == 'Bea', sug('be'))

print('%d checks, %d failed' % (checks, len(fails)))
sys.exit(1 if fails else 0)
