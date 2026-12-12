"""The level-up card's first line: what a level opens up (XP.lua, LV_WHY and lvWhy).

Only what the player has said is true of this game is listed; a level with
nothing listed says nothing.
  2026-11-25: level 10 talents (hunters also the pet quest), level 13 the Dungeon Finder.
  2026-12-12: "level 40 is access to mounts and riding skill, level 60 is fast riding skill."

    PYTHONPATH=<folder with lupa> python dist/tests/level_reasons.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
XP = io.open(os.path.join(ADDON, 'XP.lua'), encoding='utf-8').read()
BLOCK = XP[XP.index('local LV_WHY = {'):XP.index('local LV_CENTER_MS')]

n, fails = [0], []


def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' | got %r' % (got,)))


lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute('ns = {} CLASS = "WARRIOR" function UnitClass() return "x", CLASS end')
lua.execute('local ns = ns\n' + BLOCK + '\nWHY = lvWhy')
why = lua.eval('WHY')
check('level 10: talents', why(10) == 'Talents unlocked', why(10))
check('level 13: the Dungeon Finder', why(13) == 'Dungeon Finder unlocked', why(13))
check('level 40: mounts and the riding skill', why(40) == 'Mounts and riding skill unlocked', why(40))
check('level 60: the fast riding skill', why(60) == 'Fast riding skill unlocked', why(60))
check('a level nobody has spoken for says nothing: 20, 30, 39, 41, 50, 59', all(why(l) is None for l in (1, 2, 20, 30, 39, 41, 50, 59, 61)))
lua.execute('CLASS = "HUNTER"')
check('a hunter at 10 is told of the pet quest too', 'Pet quest available' in why(10) and why(10).startswith('Talents unlocked'), why(10))
check('... and at 40 and 60 what everyone is told', why(40) == 'Mounts and riding skill unlocked' and why(60) == 'Fast riding skill unlocked')
lua.execute('function UnitClass() return nil end')
check('a class the game does not tell: what everyone is told', why(10) == 'Talents unlocked' and why(40) == 'Mounts and riding skill unlocked')
lua.execute('OK, N = true, 0 for lvl, w in pairs(ns.LevelWhyTable) do N = N + 1 '
            'if type(lvl) ~= "number" or lvl < 2 or lvl > 60 or lvl % 1 ~= 0 then OK = false end '
            'if type(w) == "table" then if type(w[1]) ~= "string" then OK = false end for k, v in pairs(w) do if type(v) ~= "string" or #v > 60 then OK = false end end '
            'elseif type(w) ~= "string" or #w > 40 then OK = false end end')
check('every entry is a level from 2 to 60 with a short line (a table of lines has one for everyone)', lua.eval('OK') is True and lua.eval('N') == 4, lua.eval('N'))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
