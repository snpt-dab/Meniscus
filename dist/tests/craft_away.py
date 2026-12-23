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
FIGHT, BUSY, OPENED, HIDES, CLOCK, TIMERS = false, true, 0, {}, 100, {}
MinimalUIDB = {}
function InCombatLockdown() return FIGHT end
function GetTime() return CLOCK end
ATTRIBUTE_NOOP = ""
C_Timer = { After = function(t, fn) TIMERS[#TIMERS + 1] = fn end }
function timers() local l = TIMERS; TIMERS = {}; for _, fn in ipairs(l) do fn() end end
ns = {}
-- a button of ours: it casts its spell at the release unless its "type1" says "none here" (the game's lookup:
-- the button's own number first, then the plain word); a cast of the open profession's spell closes it, of
-- another opens that one
function button(spell, type1)
    local b = { attrs = { spell = spell, type = (not type1) and "spell" or nil, type1 = type1 }, hooks = {} }
    function b:GetAttribute(k) return self.attrs[k] end
    function b:SetAttribute(k, v) if FIGHT then error("refused in a fight") end self.attrs[k] = v end
    function b:HookScript(s, fn) self.hooks[s] = self.hooks[s] or {}; table.insert(self.hooks[s], fn) end
    return b
end
CASTS = {}
function click(b, which)
    which = which or "LeftButton"
    for _, down in ipairs({ true, false }) do
        for _, fn in ipairs(b.hooks.PreClick or {}) do fn(b, which, down) end
        if not down then
            local t = nil
            if which == "LeftButton" then t = b.attrs.type1 end
            if t == nil then t = b.attrs.type end
            if t == "spell" then CASTS[#CASTS + 1] = b.attrs.spell; cast(b.attrs.spell) end
        end
        for _, fn in ipairs(b.hooks.PostClick or {}) do fn(b, which, down) end
    end
end
P = {}
local closing, tradeOpen = false, true
local win = { shown = true }
function win:IsShown() return self.shown end
function win:Hide() self.shown = false; HIDES[#HIDES + 1] = closing and "the profession left open" or "the profession closed" end
local function crafting() return BUSY, BUSY and 40 or 0 end
local function open() OPENED = OPENED + 1; win.shown = true end
function trade(v) tradeOpen = v end
OPEN_SPELL = nil
function cast(spell)   -- the game's own rule
    if tradeOpen and OPEN_SPELL == spell then tradeOpen = false; OPEN_SPELL = nil; P.Away.Closed()
    else tradeOpen = true; OPEN_SPELL = spell; P.Away.Shown(); win.shown = true end
end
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

# ── C. The profession's own button while the window is away ─────────────
lua.execute("""
TAILOR, COOK = button(3908), button(2550, "spell")     -- the profession row's kind, and the book's (its own "type1")
ns.ProfButton(TAILOR); ns.ProfButton(COOK)
function fresh()
    FIGHT, BUSY, OPENED, CASTS, TIMERS = false, true, 0, {}, {}
    CLOCK = CLOCK + 100
    trade(false); OPEN_SPELL = nil; shown(false)
    AWAY.on, AWAY.later, AWAY.opener, AWAY.pressed, AWAY.pressedAt = false, nil, nil, nil, nil
    MinimalUIDB.profaway = nil
end
function away() CASTS = {}; return AWAY.Away(WIN) end
""")
def casts(): return list(ev('CASTS').values())

lua.execute('fresh(); click(TAILOR)')
check('C1 a press of ours opens the profession: that spell is learned as its opener', casts() == [3908] and ev('AWAY.opener') == 3908 and ev('WIN.shown') is True, casts())
check('C2 put away while making', ev('away()') is True and ev('WIN.shown') is False and ev('AWAY.on') is True)
lua.execute('click(TAILOR)')
check('C3 THE REPORT: one press of its button while away shows the window, casts nothing, and the profession stays open (what is being made goes on)',
      casts() == [] and ev('WIN.shown') is True and ev('OPENED') == 1 and ev('OPEN_SPELL') == 3908, (casts(), ev('WIN.shown')))
check('C4 said in the record', note().get('its button pressed while away: shown, still making') == 1, note())
check('C5 the button casts again after that click', ev('TAILOR.attrs.type1') is None and ev('TAILOR.__awHeld') is None and ev('next(AWAY.held)') is None, ev('TAILOR.attrs.type1'))
lua.execute('CASTS = {}; click(TAILOR)')
check('C6 a press with the window up is the game\'s own again (it closes the profession)', casts() == [3908] and ev('OPEN_SPELL') is None, casts())
lua.execute('fresh(); click(TAILOR); away(); BUSY = false; click(TAILOR)')
check('C6b the making over by then: shown all the same, and said so', casts() == [] and ev('WIN.shown') is True and note().get('its button pressed while away: shown, the making over') == 1, note())
# the book's card: its own "type1" is put back as it was
lua.execute('fresh(); click(COOK); away(); click(COOK)')
check('C7 a button with a "type1" of its own: nothing cast, and its own word back after', casts() == [] and ev('COOK.attrs.type1') == 'spell' and ev('WIN.shown') is True and ev('OPEN_SPELL') == 2550, (casts(), ev('COOK.attrs.type1')))
# another profession's button while away
lua.execute('fresh(); click(COOK); away(); click(TAILOR)')
check('C8 another profession\'s button while away: cast as ever (that profession opens, and its opener is learned)',
      casts() == [3908] and ev('OPEN_SPELL') == 3908 and ev('AWAY.opener') == 3908 and ev('AWAY.on') is False, casts())
lua.execute('CASTS = {}; click(TAILOR)')
check('C8b and with its window up a press is never held back, though the window had been away before', casts() == [3908], casts())
lua.execute('fresh(); click(TAILOR); away(); shown(true); CASTS = {}; click(TAILOR)')
check('C8c the window brought up by something else while marked away: a press is the game\'s own', casts() == [3908] and ev('OPENED') == 0, casts())
# a right press
lua.execute('fresh(); click(TAILOR); away(); click(TAILOR, "RightButton")')
check('C9 a right press is not held back, and shows nothing', casts() == [3908] and ev('OPENED') == 0 and ev('TAILOR.__awHeld') is None, (casts(), ev('OPENED')))
# opened another way: no opener known
lua.execute('fresh(); cast(3908)')
check('C10 the profession opened by something else: no opener is known', ev('AWAY.opener') is None and ev('OPEN_SPELL') == 3908)
lua.execute('away(); click(TAILOR)')
check('C11 a press then closes it, as before, and the record says which way it closed',
      casts() == [3908] and ev('OPEN_SPELL') is None
      and note().get('the profession closed while put away, by a press on a button of ours not known as its opener') == 1, note())
lua.execute('fresh(); click(TAILOR); CLOCK = CLOCK + 60; cast(2550); CLOCK = CLOCK + 60; away(); click(TAILOR)')
check('C11b an old press is not the opener of a profession that came up a minute later', casts() == [3908] and ev('OPEN_SPELL') == 3908, casts())
# a fight
lua.execute('fresh(); click(TAILOR); away(); FIGHT = true; click(TAILOR)')
check('C12 in a fight nothing is held back (a guarded button can\'t be changed there) and nothing raises', casts() == [3908] and ev('TAILOR.attrs.type1') is None and ev('TAILOR.__awHeld') is None and ev('OPENED') == 0, casts())
# a release never heard
lua.execute("""
fresh(); click(TAILOR); away()
for _, fn in ipairs(TAILOR.hooks.PreClick) do fn(TAILOR, "LeftButton", true) end
for _, fn in ipairs(TAILOR.hooks.PostClick) do fn(TAILOR, "LeftButton", true) end
""")
held = ev('TAILOR.attrs.type1')
lua.execute('timers()')
check('C13 held from the press, through the press\'s own end; a release never heard: given back a moment later', held == '' and ev('TAILOR.attrs.type1') is None and ev('TAILOR.__awHeld') is None, (held, ev('TAILOR.attrs.type1')))
lua.execute("""
fresh(); click(TAILOR); away()
for _, fn in ipairs(TAILOR.hooks.PreClick) do fn(TAILOR, "LeftButton", true) end
FIGHT = true; timers()
""")
stuck = ev('TAILOR.attrs.type1')
lua.execute('FIGHT = false; AWAY.Fought()')
check('C14 that moment falling in a fight: given back as the fight ends', stuck == '' and ev('TAILOR.attrs.type1') is None and ev('next(AWAY.held)') is None, (stuck, ev('TAILOR.attrs.type1')))
check('C15 a button with no spell: nothing', ev('(function() fresh(); local b = button(nil); ns.ProfButton(b); click(b); return true end)()') is True)
BOOK, EXTRAS = src('ProfessionsBook.lua'), src('Extras.lua')
check('C16 the book\'s cards and pills and the profession row are told; the profession\'s coming up is heard',
      BOOK.count('if ns.ProfButton then ns.ProfButton(') == 2 and 'if spec.btn == "MeniscusProfBtn" and ns.ProfButton then ns.ProfButton(b) end' in EXTRAS
      and 'ns.profTradeShownAt = GetTime()\n            AW.Shown()' in PROF)

print('%d checks, %d failed' % (checks, len(fails)))
sys.exit(1 if fails else 0)
