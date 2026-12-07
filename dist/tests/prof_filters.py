"""The professions window's filters last the session only (Professions.lua, `P.skillUps`, `P.haveMats`).

Asked for 2026-12-07: "i need 'skill ups' filter to reset after
reload/logoff/character change, in professions". It was kept in the saved
settings, so it came back on at the next login. Have materials the same,
a version later ("Yes, reset it too").

Professions.lua is loaded WHOLE on the stand-in read out of
bound_recipes.py; a "session before" is what `SAVED` holds as the module is
made. A recipe's skill-up odds are the game's `relativeDifficulty` (3 = none).

    PYTHONPATH=<pylib> python dist/tests/prof_filters.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Professions.lua'), encoding='utf-8').read()
STAND = io.open(os.path.join(HERE, 'bound_recipes.py'), encoding='utf-8').read()
env = {}
exec(STAND[STAND.index("HEAD = r'''"):STAND.index('def world(')], env)

n, fails = [0], []
def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' ' + str(got)))

MORE = r'''
DIFF = { [2] = 1, [6] = 0 } -- Plain Belt and Bolt of Cloth can still give a point
local info = C_TradeSkillUI.GetRecipeInfo
C_TradeSkillUI.GetRecipeInfo = function(id) local r = info(id) r.relativeDifficulty = DIFF[id] or 3 return r end
function shown()
  local t = {}
  for _, f in ipairs(FRAMES) do
    if f.lock and f.shown and f.entry and not f.entry.header then t[#t + 1] = f.entry.name end
  end
  table.sort(t)
  return table.concat(t, ", ")
end
'''
def world(pre=''):
    w = L.LuaRuntime(unpack_returned_tuples=True)
    w.execute(env['HEAD'])
    w.execute(MORE)
    w.execute(pre)
    w.execute('local f, err = loadstring(...) if not f then error(err) end f("Meniscus", ns)', SRC)
    w.execute(env['TAIL'])
    return w

ALL = 'Bolt of Cloth, Enchant Cloak, Figure Says, Late Hat, Odd Charm, Plain Belt, Quest Thing, Robe of Binding'
UPS = 'Bolt of Cloth, Plain Belt'

# 1. a first session: off, on by the pill, off again
lua = world()
check('the window opens with every recipe', lua.eval('shown()') == ALL, lua.eval('shown()'))
check('... and the Skill-ups pill off', lua.eval('WIN.skillUps.on') is False, lua.eval('WIN.skillUps.on'))
lua.execute('press(WIN.skillUps)')
check('the pill: only the recipes that can still give a point', lua.eval('shown()') == UPS, lua.eval('shown()'))
check('... and it reads as on', lua.eval('WIN.skillUps.on') is True)
check('... nothing of it goes into the saved settings', lua.eval('P.db.skillUps') is None, lua.eval('P.db.skillUps'))
lua.execute('WIN:Hide() fire("TRADE_SKILL_SHOW")')
check('within the session it stays, across closing the window', lua.eval('shown()') == UPS and lua.eval('WIN.skillUps.on') is True, lua.eval('shown()'))
lua.execute('fire("BAG_UPDATE_DELAYED")')
check('... and across a refresh', lua.eval('shown()') == UPS, lua.eval('shown()'))
lua.execute('press(WIN.skillUps)')
check('the pill again: every recipe', lua.eval('shown()') == ALL and lua.eval('WIN.skillUps.on') is False, lua.eval('shown()'))

# 2. a session after one that left the filter on in the saved settings (as every version before did)
lua = world('SAVED = { skillUps = true }')
check('left on by a session before: it starts off', lua.eval('shown()') == ALL and lua.eval('WIN.skillUps.on') is False, lua.eval('shown()'))
check('... and the saved word is cleared', lua.eval('P.db.skillUps') is None, lua.eval('P.db.skillUps'))
lua.execute('press(WIN.skillUps)')
check('... one press turns it on (not two)', lua.eval('shown()') == UPS and lua.eval('WIN.skillUps.on') is True, lua.eval('shown()'))

# 3. Have materials the same (0.1.868: "Yes, reset it too")
lua = world('CAN = 0')
check('Have materials starts off', lua.eval('WIN.haveMats.on') is False and lua.eval('shown()') == ALL, lua.eval('shown()'))
lua.execute('press(WIN.haveMats)')
check('its pill: only what can be made now (here, nothing)', lua.eval('WIN.haveMats.on') is True and lua.eval('shown()') == '', lua.eval('shown()'))
check('... nothing of it goes into the saved settings', lua.eval('P.db.haveMats') is None, lua.eval('P.db.haveMats'))
lua.execute('WIN:Hide() fire("TRADE_SKILL_SHOW")')
check('within the session it stays, across closing the window', lua.eval('WIN.haveMats.on') is True and lua.eval('shown()') == '', lua.eval('shown()'))
lua.execute('press(WIN.haveMats)')
check('its pill again: every recipe', lua.eval('WIN.haveMats.on') is False and lua.eval('shown()') == ALL, lua.eval('shown()'))
lua = world('SAVED = { haveMats = true } CAN = 0')
check('left on by a session before: it starts off', lua.eval('WIN.haveMats.on') is False and lua.eval('shown()') == ALL, lua.eval('shown()'))
check('... and the saved word is cleared', lua.eval('P.db.haveMats') is None, lua.eval('P.db.haveMats'))
lua.execute('press(WIN.haveMats)')
check('... one press turns it on (not two)', lua.eval('WIN.haveMats.on') is True and lua.eval('shown()') == '', lua.eval('shown()'))
lua = world('SAVED = { haveMats = true, skillUps = true }')
check('both left on by a session before: every recipe shown', lua.eval('shown()') == ALL, lua.eval('shown()'))
lua.execute('press(WIN.haveMats) press(WIN.skillUps)')
check('both on: each still narrows the list', lua.eval('shown()') == UPS, lua.eval('shown()'))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
