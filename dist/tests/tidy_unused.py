"""Unused buttons (/men tidy): from when a spell counts as idle (Extras.lua, "What you actually press").

The player, with a picture of the list on a character played many days: "i just learned some of these
yesterday". A spell never cast counted from play-day 0, so it was listed the day it reached the bars. The block
is read out of Extras.lua as it is and run against a stand-in's bars and saved table.

    PYTHONPATH=<folder with lupa> python dist/tests/tidy_unused.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Extras.lua'), encoding='utf-8').read()
a = SRC.index('-- ── What you actually press')
b = SRC.index('local tidyWin\n')
BLOCK = SRC[a:b] + '\nTD.List, TD.Usage = idleButtons, usageTable\n'

WORLD = r'''
MinimalUIDB = {}
EX = {}
ns = { CharKey = function() return "Someone-Somewhere" end }
function issecretvalue(v) return false end
function secret(v) return issecretvalue(v) end
function num(v) return type(v) == "number" and not secret(v) end
function call(fn, ...) if type(fn) ~= "function" then return nil end local ok, a, b_ = pcall(fn, ...) if ok then return a, b_ end end
NAMES, PASSIVE, BAR, AUTO = {}, {}, {}, {}
C_Spell = {
    GetSpellName = function(id) return NAMES[id] end,
    IsSpellPassive = function(id) return PASSIVE[id] == true end,
    GetSpellTexture = function(id) return 1000 + id end,
    IsAutoAttackSpell = function(id) return AUTO[id] == true end,
}
function GetActionInfo(slot) local id = BAR[slot] if id then return "spell", id end end
function spell(id, name) NAMES[id] = name end
function day(n) U.days = n end
function cast(name) U.n[name] = (U.n[name] or 0) + 1; U.last[name] = U.days end
function listed()
    local out, u, ign = EX.Tidy.List()
    local t = {}
    for _, e in ipairs(out) do t[#t + 1] = e.name .. ":" .. (e.never and "never" or tostring(e.ago)) .. ":" .. #e.slots end
    for _, e in ipairs(ign) do t[#t + 1] = "(" .. e.name .. ")" end
    return table.concat(t, " ")
end
'''
RES = []


def check(what, ok, got=None):
    RES.append(bool(ok))
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok else '   got: %r' % (got,)))


def world(days=9):
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(WORLD)
    rt.execute(BLOCK)
    rt.execute('U = EX.Tidy.Usage(); U.days = %d' % days)
    rt.execute('spell(1, "Funnel"); spell(2, "Drain"); spell(3, "Weakness"); spell(4, "Stone"); spell(5, "Bolt"); spell(6, "Fresh")')
    return rt


# 1. the report: a character on its ninth day of play. Weakness and Stone were last cast on day 5; Bolt is cast
#    daily; Funnel and Drain were learned YESTERDAY and never cast. The saved table is the one of before: no
#    word on when anything reached the bars.
rt = world()
rt.execute('BAR = { [1] = 1, [2] = 2, [3] = 3, [4] = 4, [5] = 5 }; U.last = { Weakness = 5, Stone = 5, Bolt = 9 }')
got = rt.eval('listed()')
check('1a what was cast four play days ago is listed, as before', 'Weakness:4:1' in got and 'Stone:4:1' in got, got)
check('1b a spell never cast, with nothing on file to say how long it has been there, is NOT listed', 'Funnel' not in got and 'Drain' not in got, got)
check('1c what is cast daily is not listed', 'Bolt' not in got, got)
check('1d each is written down: the never-cast from today, the others from their last cast', rt.eval('U.seen.Funnel') == 9 and rt.eval('U.seen.Drain') == 9 and rt.eval('U.seen.Weakness') == 5 and rt.eval('U.seen.Bolt') == 9)
rt.execute('day(12)')
got = rt.eval('listed()')
check('1e three play days on: still not', 'Funnel' not in got and 'Drain' not in got and 'Weakness:7:1' in got, got)
rt.execute('day(13)')
got = rt.eval('listed()')
check('1f four play days on with no cast: listed, as never cast', 'Funnel:never:1' in got and 'Drain:never:1' in got, got)
check('1g the day it was first seen is not moved by later looks', rt.eval('U.seen.Funnel') == 9)

# 2. a spell learned and put on a bar later
rt.execute('BAR[6] = 6')
got = rt.eval('listed()')
check('2a new on the bars today: not listed, written down from today', 'Fresh' not in got and rt.eval('U.seen.Fresh') == 13, got)
rt.execute('day(16)')
check('2b three days on: not yet', 'Fresh' not in rt.eval('listed()'))
rt.execute('day(17)')
check('2c four days on: listed', 'Fresh:never:1' in rt.eval('listed()'), rt.eval('listed()'))

# 3. a cast moves the count on
rt.execute('cast("Fresh")')
check('3a cast today: gone from the list', 'Fresh' not in rt.eval('listed()'))
rt.execute('day(21)')
got = rt.eval('listed()')
check('3b four days after that cast: back, with the days since the cast', 'Fresh:4:1' in got, got)

# 4. the day it was seen does not hide a later cast, and a cast does not hide a later sighting
rt = world(days=20)
rt.execute('BAR = { [1] = 1 }; U.seen = { Funnel = 18 }; U.last = { Funnel = 3 }')
check('4a cast long ago, on the bars for two days: not listed', rt.eval('listed()') == '', rt.eval('listed()'))
check('4b the helper: counts from the later of the two', rt.eval('EX.Tidy.From(U, "Funnel")') == 18)
rt.execute('U.seen.Funnel = 2; U.last.Funnel = 19')
check('4c seen long ago, cast yesterday: from the cast', rt.eval('EX.Tidy.From(U, "Funnel")') == 19 and rt.eval('listed()') == '')
rt.execute('day(22)')
got = rt.eval('listed()')
check('4d on the bars four days, last cast nineteen days ago: listed, and the words say when it was cast', rt.eval('(function() U.seen.Funnel = 18; U.last.Funnel = 3 return listed() end)()') == 'Funnel:19:1', got)

# 5. the first days of a character: nothing is listed, but the bars are written down
rt = world(days=2)
rt.execute('BAR = { [1] = 1, [2] = 2 }')
check('5a still learning: nothing listed', rt.eval('listed()') == '')
check('5b written down all the same', rt.eval('U.seen.Funnel') == 2 and rt.eval('U.seen.Drain') == 2)
rt.execute('day(5)')
check('5c day five: three days on the bars, not listed', rt.eval('listed()') == '', rt.eval('listed()'))
rt.execute('day(6)')
check('5d day six: four days there and never cast: listed', rt.eval('listed()') == 'Funnel:never:1 Drain:never:1', rt.eval('listed()'))
rt = world(days=4)
rt.execute('BAR = { [1] = 1 }; U.seen = { Funnel = 0 }')
check('5e still learning on day four, whatever is on file: nothing listed', rt.eval('listed()') == '', rt.eval('listed()'))

# 6. what was so before stays so
rt = world(days=30)
rt.execute('BAR = { [1] = 1, [13] = 1, [2] = 2, [3] = 3 }; U.seen = { Funnel = 1, Drain = 1, Weakness = 1 }; U.last = { Drain = 10 }; U.ignore = { Weakness = true }; PASSIVE[2] = true')
got = rt.eval('listed()')
check('6a one row for a spell on two buttons', 'Funnel:never:2' in got, got)
check('6b a passive is never listed', 'Drain' not in got, got)
check('6c an ignored one is kept apart', '(Weakness)' in got and 'Weakness:' not in got, got)
rt.execute('AUTO[1] = true')
check('6d an attack that is switched on, not cast, is never listed', 'Funnel' not in rt.eval('listed()'))
rt = world(days=30)
rt.execute('BAR = { [1] = 1, [2] = 2 }; U.seen = { Funnel = 20, Drain = 10 }; U.last = { Drain = 12 }')
got = rt.eval('listed()')
check('6e the longest idle first', got == 'Drain:18:1 Funnel:never:1', got)
rt = world(days=30)
rt.execute('BAR = { [1] = 1, [2] = 2, [3] = 3 }; U.last = { Weakness = 29 }; U.ignore = { Funnel = true, Weakness = true }')
got = rt.eval('listed()')
check('6f a never-cast spell you chose to ignore stays in its section at this version\'s first look (it must not vanish for four days)', got == '(Funnel)', got)
check('6g an ignored one cast yesterday is not shown, as before; a never-cast one not ignored waits its four days', 'Weakness' not in got and 'Drain' not in got, got)

# 7. odd things on file
rt = world(days=30)
rt.execute('BAR = { [1] = 1, [2] = 2 }; U.seen = "x"; U.last = { Funnel = "y" }')
got = rt.eval('listed()')
check('7a a table of sightings that is no table, a cast day that is no number: begun anew, no fault', got == '' and rt.eval('U.seen.Funnel') == 30 and rt.eval('U.seen.Drain') == 30, got)
rt.execute('U.seen.Funnel = "z"; day(40)')
check('7b a sighting that is no number: from today', rt.eval('EX.Tidy.From(U, "Funnel")') == 40)

# 8. where it is looked at
check('8a the bars are written down a while after login, before the daily word is decided',
      'local ok, list = pcall(idleButtons)\n        if u.toldDay == u.days or InCombatLockdown() then return end' in SRC)
check('8b and whenever a button changes, once per burst', '"ACTIONBAR_SLOT_CHANGED"' in SRC and 'C_Timer.After(TD.SOON, function() due = false; pcall(idleButtons) end)' in SRC)
check('8c the list and the saved table are handed out for this test', 'TD.List, TD.Usage = idleButtons, usageTable' in SRC)

print('\n%d checks, %d failed' % (len(RES), len(RES) - sum(RES)))
sys.exit(0 if all(RES) else 1)
