"""A "make all" under Curios or the map: the professions window put away, not closed.

Asked for: "if i want to craft 80 Bolt of Linen Cloth, that the Curios game
is available without interrupting the crafting". Part A runs Windows.lua
WHOLE in the stand-in game of window_seat.py (its WORLD, read out of that
file); part B the block "Put away, not closed" cut out of Professions.lua.

    PYTHONPATH=<folder with lupa> python dist/tests/craft_away.py [-v] [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
def src(name): return io.open(os.path.join(ADDON, name), encoding='utf-8').read()
WINDOWS, PROF = src('Windows.lua'), src('Professions.lua')
SEAT = io.open(os.path.join(HERE, 'window_seat.py'), encoding='utf-8').read()
Q = "'" * 3
WORLD = SEAT[SEAT.index('WORLD = r' + Q) + len('WORLD = r' + Q):]
WORLD = WORLD[:WORLD.index(Q)]

checks, fails = 0, []
def check(what, ok, got=None):
    global checks
    checks += 1
    if not ok: fails.append(what); print('FAIL', what, '| got:', got)
    elif VERBOSE: print('ok  ', what)

# ── A. The docks ────────────────────────────────────────────────────────
START = r"""
CRAFT = frame("MinimalUIProfessions", true)
CHAR = frame("MinimalUICharacter")
MAP = frame("WorldMapFrame")
CURIOS = frame("MeniscusArena")
local Wm = ns.modules.Windows
Wm:OnInit(Wm.db)
later()
SAY, LOG = true, {}
ns.WindowAway("MinimalUIProfessions",
    function(f) LOG[#LOG + 1] = "away"; if SAY == "raise" then error("x") end if SAY then f:Hide() end return SAY end,
    function(f) LOG[#LOG + 1] = "back"; if BACKRAISES then error("y") end f:Show() end)
function log() return table.concat(LOG, " ") end
"""
def world():
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(WORLD)
    rt.execute('local _, ns = nil, ns\n' + WINDOWS.replace('local _, ns = ...', '', 1))
    rt.execute(START)
    return rt

rt = world(); ev = rt.eval
rt.execute('CRAFT:Show() CHAR:Show() later()')
check('A1 the professions window and the character window, docked', ev('CRAFT.shown') and ev('CHAR.shown'))
rt.execute('CURIOS:Show() later()')
check('A2 Curios opens: the professions window is asked to put itself away, and does; the other is closed as ever',
      ev('log()') == 'away' and ev('CRAFT.shown') is False and ev('CHAR.shown') is False and ev('CURIOS.shown') is True, ev('log()'))
rt.execute('CURIOS:Hide()')
check('A3 Curios closes: nothing yet in that same moment', ev('log()') == 'away' and ev('CRAFT.shown') is False, ev('log()'))
rt.execute('later()')
check('A4 a frame later the professions window is back, in a dock; the other is not', ev('log()') == 'away back' and ev('CRAFT.shown') is True and ev('CHAR.shown') is False
      and ev('at(CRAFT)').startswith('BOTTOMLEFT'), (ev('log()'), ev('at(CRAFT)')))
rt.execute('CURIOS:Show() later() CURIOS:Hide() later()')
check('A5 and again, each time', ev('log()') == 'away back away back' and ev('CRAFT.shown') is True, ev('log()'))
# the map over Curios
rt.execute('LOG = {}; CURIOS:Show() later() MAP:Show() later() later() later()')
check('A6 the map opens over Curios (Curios closes): the window stays away while the map is up', ev('CURIOS.shown') is False and ev('MAP.shown') is True and ev('log()') == 'away' and ev('CRAFT.shown') is False, ev('log()'))
rt.execute('MAP:Hide() later()')
check('A7 and comes back when the map goes', ev('log()') == 'away back' and ev('CRAFT.shown') is True, ev('log()'))
# the window says no
rt.execute('LOG = {}; SAY = false; MAP:Show() later()')
check('A8 the window does not ask to stay (nothing being made): closed as before', ev('log()') == 'away' and ev('CRAFT.shown') is False)
rt.execute('MAP:Hide() later()')
check('A9 and not brought back', ev('log()') == 'away' and ev('CRAFT.shown') is False, ev('log()'))
rt.execute('LOG = {}; SAY = "raise"; CRAFT:Show() later() MAP:Show() later() MAP:Hide() later()')
check('A10 its asking raises: closed as before, no fault', ev('log()') == 'away' and ev('CRAFT.shown') is False, ev('log()'))
# opened by hand meanwhile
rt.execute('LOG = {}; SAY = true; CRAFT:Show() later() CURIOS:Show() later() CRAFT:Show() later()')
check('A11 away, then opened by hand: Curios makes way (a docked window closes it), and it is not shown twice',
      ev('CRAFT.shown') is True and ev('CURIOS.shown') is False and ev('log()') == 'away', ev('log()'))
rt.execute('later() CURIOS:Show() later() CURIOS:Hide() later()')
check('A12 and the next time is as the first', ev('log()') == 'away away back' and ev('CRAFT.shown') is True, ev('log()'))
# a docked window opening does not put it away
rt.execute('LOG = {}; CHAR:Show() later()')
check('A13 a docked window beside it asks nothing', ev('log()') == '' and ev('CRAFT.shown') and ev('CHAR.shown'))
# a fight
rt.execute('LOG = {}; fight(true) CURIOS:Show() later()')
check('A14 in a fight the guarded window is not asked (it can\'t be hidden there) and nothing is refused', ev('log()') == '' and ev('CRAFT.shown') is True and ev('REFUSED') == 0, (ev('log()'), ev('REFUSED')))
# its coming back raises
rt = world(); ev = rt.eval
rt.execute('BACKRAISES = true; CRAFT:Show() later() MAP:Show() later() MAP:Hide() later() MAP:Show() later() MAP:Hide() later()')
check('A15 its coming back raises: no fault, and it is not owed for ever', ev('log()') == 'away back' and ev('#PRINTS') == 0, (ev('log()'), ev('#PRINTS')))

# ── B. The professions window ───────────────────────────────────────────
BLOCK = PROF[PROF.index('-- ── Put away, not closed'):PROF.index('-- ── end of put away, not closed')]
HEAD = r"""
FIGHT, BUSY, OPENED, HIDES = false, true, 0, {}
MinimalUIDB = {}
function InCombatLockdown() return FIGHT end
P = {}
local closing, tradeOpen = false, true
local win = { shown = true }
function win:IsShown() return self.shown end
function win:Hide() self.shown = false; HIDES[#HIDES + 1] = closing and "the profession left open" or "the profession closed" end
local function crafting() return BUSY, BUSY and 40 or 0 end
local function open() OPENED = OPENED + 1; win.shown = true end
function trade(v) tradeOpen = v end
function shown(v) win.shown = v end
WIN = win
"""
lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.globals().SRC = HEAD + BLOCK + '\nAWAY = P.Away\n'
lua.execute('assert(loadstring(SRC, "Professions.lua (put away)"))()')
ev = lua.eval
def note(): return dict(ev('MinimalUIDB.profaway or {}').items())
def hides(): return list(ev('HIDES').values())

check('B1 while making: put away, hidden WITHOUT closing the profession, and it says it wants to come back',
      ev('AWAY.Away(WIN)') is True and hides() == ['the profession left open'] and ev('WIN.shown') is False, hides())
check('B2 counted', note().get('a window over the middle opened while making: put away, the profession left open') == 1, note())
lua.execute('AWAY.Back()')
check('B3 back: the window opened again, and said whether it is still making', ev('OPENED') == 1 and note().get('back, still making') == 1, note())
lua.execute('AWAY.Back()')
check('B4 asked back twice: once', ev('OPENED') == 1)
lua.execute('BUSY = false; HIDES = {}')
check('B5 nothing being made: it does not ask to stay, and hides nothing itself', ev('AWAY.Away(WIN)') is False and hides() == [] and ev('WIN.shown') is True
      and note().get('a window over the middle opened, nothing being made: closed, as before') == 1, note())
lua.execute('BUSY = true; shown(false)')
check('B6 not up: no', ev('AWAY.Away(WIN)') is False and hides() == [])
lua.execute('shown(true); trade(false)')
check('B7 no profession open: no', ev('AWAY.Away(WIN)') is False and hides() == [])
lua.execute('trade(true); FIGHT = true')
check('B8 in a fight: no', ev('AWAY.Away(WIN)') is False and hides() == [])
check('B9 another frame: no', ev('(function() FIGHT = false; return AWAY.Away({}) end)()') is False and hides() == [])
# the profession closed while away
lua.execute('OPENED = 0; AWAY.Away(WIN); trade(false); AWAY.Closed(); AWAY.Back()')
check('B10 the profession closed while it was away: said, and the window is not opened on nothing',
      ev('OPENED') == 0 and note().get('the profession closed while put away (Escape does)') == 1, note())
lua.execute('trade(true); shown(true); AWAY.Away(WIN); shown(true); AWAY.Closed(); HIDES = {}')
check('B11 a closing with the window up is not counted as that', note().get('the profession closed while put away (Escape does)') == 1, note())
lua.execute('OPENED = 0; AWAY.Away(WIN); trade(false); AWAY.Back(); trade(true); shown(true); HIDES = {}')
check('B11b asked back with no profession open, its closing unheard: nothing opened', ev('OPENED') == 0, ev('OPENED'))
# the making over meanwhile
lua.execute('OPENED = 0; AWAY.Away(WIN); BUSY = false; AWAY.Back()')
check('B12 the making over by the time it is back: said so', ev('OPENED') == 1 and note().get('back, the making over') == 1, note())
# back in a fight
lua.execute('OPENED = 0; BUSY = true; AWAY.Away(WIN); FIGHT = true; AWAY.Back()')
check('B13 back asked in a fight: not shown there (a guarded window)', ev('OPENED') == 0 and ev('WIN.shown') is False)
lua.execute('FIGHT = false; AWAY.Fought()')
check('B14 shown as the fight ends, once', ev('OPENED') == 1 and ev('(function() AWAY.Fought() return OPENED end)()') == 1, ev('OPENED'))
lua.execute('shown(false); AWAY.Fought()')
check('B14b and never again for that fight', ev('OPENED') == 1, ev('OPENED'))
lua.execute('shown(true); OPENED = 0; AWAY.Away(WIN); FIGHT = true; AWAY.Back(); trade(false); AWAY.Closed(); FIGHT = false; AWAY.Fought()')
check('B15 the profession closed in that fight: nothing shown after it', ev('OPENED') == 0, ev('OPENED'))
# the wiring, in the source
r0 = PROF.index('elseif e == "TRADE_SKILL_CLOSE" then'); body = PROF[r0:r0 + 400]
check('B16 the profession\'s closing is told before the window is closed', 'AW.Closed()' in body and body.index('AW.Closed()') < body.index('close()'))
check('B17 the docks are told at login, and the fight\'s end is heard',
      'ns.WindowAway("MinimalUIProfessions", AW.Away, AW.Back)' in PROF and 'pcall(ev.RegisterEvent, ev, "PLAYER_REGEN_ENABLED")' in PROF
      and 'if e == "PLAYER_REGEN_ENABLED" then\n            AW.Fought()' in PROF)
check('B18 the window\'s own hiding still closes the profession when nobody says otherwise', 'if not closing then call(TU.CloseTradeSkill) end' in PROF)

print('%d checks, %d failed' % (checks, len(fails)))
sys.exit(1 if fails else 0)
