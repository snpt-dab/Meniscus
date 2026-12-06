"""The character and professions keys in a fight (Character.lua "The character
key in a fight", ProfessionsBook.lua "The professions key in a fight").

Reported on 0.1.853 with two screenshots: "two issues while in combat ...
character hotkey opens both our panel and blizzard's - professions hotkey
opens only blizzard's and not ours."

The game's rule, read in Blizzard_UIParentPanelManager: an addon may not show
or hide a game panel in a fight (the call returns after raising the game's
"blocked" message). And a window of ours that holds guarded buttons (the
professions cards) may not be shown or hidden by ordinary code in a fight.

Run here: the two blocks as they stand in the files, against a stand-in that
keeps those two rules, a key at a time: which window is up after each press.

    PYTHONPATH=<folder with lupa> python dist/tests/fight_keys.py [-v] [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')


def src(name):
    return io.open(os.path.join(ADDON, name), encoding='utf-8').read()


def cut(s, a, b):
    i = s.index(a)
    return s[i:s.index(b, i)]


CH, PBS = src('Character.lua'), src('ProfessionsBook.lua')
CHAR = cut(CH, 'function C:Open(tab)', 'function C:OnInit(db)') + '\nATTACH = attach\n'
BOOK = cut(PBS, 'function PB:Open()', '-- ── Unlearning a profession') + '\nHOOKBLIZZ = hookBlizz\n'
if '-- ── The professions key in a fight' in PBS:
    BOOK += cut(PBS, '-- ── The professions key in a fight', 'function PB:OnInit(db)')
BOOKINIT = cut(PBS, 'function PB:OnInit(db)', 'local ev = CreateFrame("Frame")')

n, fails = [0], []


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra != '' and not ok else ''))


HEAD = r'''
FIGHT, SECURE, BLOCKED, REFUSED, NOW = false, false, 0, 0, 100
PRINTS, EVENTS, BIND, LATER = {}, {}, {}, {}
KEYS = { TOGGLECHARACTER0 = { "C" }, TOGGLECHARACTER2 = { "U" }, TOGGLEPROFESSIONBOOK = { "K" } }
function GetTime() return NOW end
function InCombatLockdown() return FIGHT end
function PlayerInCombat() return FIGHT end
MinimalUIDB = {}
ns = { commands = {} }
function ns:Print(m) PRINTS[#PRINTS + 1] = m end
function notes(k) return (MinimalUIDB.fightkeys or {})[k] or 0 end
function GetBindingKey(a) local k = KEYS[a] or {} return k[1], k[2] end
-- (the game takes no change of a key in a fight)
function SetOverrideBindingClick(owner, pri, key, name) if FIGHT then REFUSED = REFUSED + 1 error("blocked in a fight") end BIND[key] = { owner = owner, name = name } end
function ClearOverrideBindings(owner) if FIGHT then REFUSED = REFUSED + 1 error("blocked in a fight") end for k, b in pairs(BIND) do if b.owner == owner then BIND[k] = nil end end end
-- a frame. guarded: ordinary code may not show or hide it in a fight (the game refuses and says so)
function frame(name, guarded)
  local f = { shown = false, scripts = {}, attrs = {}, refs = {}, guarded = guarded, level = 1 }
  local function may(self) if self.guarded and FIGHT and not SECURE then REFUSED = REFUSED + 1 error("a guarded frame shown or hidden by an addon in a fight") end end
  function f:IsShown() return self.shown end
  function f:Show() may(self) if not self.shown then self.shown = true if self.scripts.OnShow then self.scripts.OnShow(self) end end end
  function f:Hide() may(self) if self.shown then self.shown = false if self.scripts.OnHide then self.scripts.OnHide(self) end end end
  function f:SetScript(s, fn) self.scripts[s] = fn end
  function f:GetScript(s) return self.scripts[s] end
  function f:HookScript(s, fn) local was = self.scripts[s] self.scripts[s] = function(...) if was then was(...) end fn(...) end end
  function f:SetAttribute(k, v) self.attrs[k] = v end
  function f:GetAttribute(k) return self.attrs[k] end
  function f:GetFrameRef(k) return self.refs[k] end
  function f:RegisterEvent(e) EVENTS[e] = EVENTS[e] or {} table.insert(EVENTS[e], self) end
  function f:RegisterForClicks() end
  function f:SetAllPoints() end
  function f:SetFrameLevel() end
  function f:GetFrameLevel() return 1 end
  if name then _G[name] = f end
  return f
end
function CreateFrame(kind, name, parent, template) local f = frame(name) f.kind, f.template, f.shown = kind, template, true return f end
function SecureHandlerSetFrameRef(f, k, ref) if FIGHT then REFUSED = REFUSED + 1 error("blocked in a fight") end f.refs[k] = ref end
function fire(e) for _, f in ipairs(EVENTS[e] or {}) do f.scripts.OnEvent(f, e) end end
-- (an addon's hook runs after the game's function, as the addon's code)
function hooksecurefunc(name, fn) local was = _G[name] _G[name] = function(...) was(...) local s = SECURE SECURE = false fn(...) SECURE = s end end
C_Timer = { After = function(t, fn) LATER[#LATER + 1] = fn end }
function later() local l = LATER LATER = {} for _, fn in ipairs(l) do fn() end end
UIParent = frame()
-- The game's panels: "We no longer allow addons to show or hide UI panels in combat."
function HideUIPanel(f) if not f.shown then return end if FIGHT and not SECURE then BLOCKED = BLOCKED + 1 return end f:Hide() end
function ShowUIPanel(f) if f.shown then return end if FIGHT and not SECURE then BLOCKED = BLOCKED + 1 return end f:Show() end
GAMEKEY = {}
-- a key: to a button of ours if we hold it, else to the game
function press(key)
  local b = BIND[key]
  if b then
    local btn = _G[b.name]
    local sn = btn.attrs._onclick
    if sn then SECURE = true local f = assert(loadstring("local self = ... " .. sn)) f(btn) SECURE = false end
    if btn.scripts.OnClick then btn.scripts.OnClick(btn, "LeftButton") end
  else
    SECURE = true GAMEKEY[key]() SECURE = false
  end
  later()
end
function click(btn)   -- a click of the mouse on a guarded button of ours
  local sn = btn.attrs._onclick
  if sn then SECURE = true local f = assert(loadstring("local self = ... " .. sn)) f(btn) SECURE = false end
  if btn.scripts.OnClick then btn.scripts.OnClick(btn, "LeftButton") end
end
function fight(on, late)   -- a fight begins (the word comes before the lock, or `late`: after it) or ends
  if on then
    if late then FIGHT = true fire("PLAYER_REGEN_DISABLED") else fire("PLAYER_REGEN_DISABLED") FIGHT = true end
  else
    FIGHT = false fire("PLAYER_REGEN_ENABLED")
  end
end
'''

CHARGAME = r'''
win = frame("MinimalUICharacter")
BUILT = 0
function build() BUILT = BUILT + 1 end
C = { tab = "gear" }
function C:SetTab(t) self.tab = t end
function tabAvailable(k) return k == "gear" or k == "rep" end
CharacterFrame = frame("CharacterFrame", true)
PaperDollFrame, ReputationFrame = frame(), frame()
local function sub(tab) PaperDollFrame.shown, ReputationFrame.shown = false, false _G[tab].shown = true end
function ToggleCharacter(tab)   -- as the game's own (Blizzard_UIPanels_Game/Camelot/CharacterFrame.lua)
  local s = _G[tab]
  if not s then return end
  if CharacterFrame.shown then
    if s.shown then HideUIPanel(CharacterFrame) else sub(tab) end
  else
    sub(tab)
    ShowUIPanel(CharacterFrame)
  end
end
GAMEKEY.C = function() ToggleCharacter("PaperDollFrame") end
GAMEKEY.U = function() ToggleCharacter("ReputationFrame") end
function ours() return win.shown end
function theirs() return CharacterFrame.shown end
'''


def chargame():
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(HEAD)
    lua.execute(CHARGAME)
    lua.execute(CHAR)
    lua.execute('ATTACH()')
    return lua


def state(lua):
    return (bool(lua.eval('ours()')), bool(lua.eval('theirs()')))


# ── 1. The character key ────────────────────────────────────────────────────
lua = chargame()
lua.execute('press("C")')
check('1a out of a fight: the key opens our window alone, as it did', state(lua) == (True, False), state(lua))
lua.execute('press("C")')
check('1b and closes it', state(lua) == (False, False), state(lua))
lua.execute('press("U")')
check('1c the reputation key opens ours on reputation', state(lua) == (True, False) and lua.eval('C.tab') == 'rep')
lua.execute('press("U")')

lua.execute('fight(true) press("C")')
check('1d IN A FIGHT: the key opens our window alone (the report: both were up)', state(lua) == (True, False), state(lua))
check('1e nothing was asked of the game that it refuses in a fight (no "blocked" message)', lua.eval('BLOCKED') == 0 and lua.eval('REFUSED') == 0, (lua.eval('BLOCKED'), lua.eval('REFUSED')))
check('1f on our gear tab', lua.eval('C.tab') == 'gear')
lua.execute('press("C")')
check('1g in a fight: pressed again, it closes', state(lua) == (False, False), state(lua))
lua.execute('press("U")')
check('1h in a fight: the reputation key opens ours on reputation', state(lua) == (True, False) and lua.eval('C.tab') == 'rep')
lua.execute('press("C")')
check('1i in a fight: from reputation the character key turns to gear, the window staying up', state(lua) == (True, False) and lua.eval('C.tab') == 'gear')
check('1j on record', lua.eval('notes("character: keys taken as a fight began")') == 1 and lua.eval('notes("character: key pressed in a fight, our window toggled")') == 4)
lua.execute('fight(false)')
check('1k the fight over: the keys are the game\'s again, our window as it was left', lua.eval('next(BIND)') is None and state(lua) == (True, False))
lua.execute('press("C")')
check('1l and the key closes ours, by the old road', state(lua) == (False, False), state(lua))
lua.execute('press("C")')
check('1m and opens it', state(lua) == (True, False) and lua.eval('BLOCKED') == 0)

# two keys for one action, none for the other
lua = chargame()
lua.execute('KEYS.TOGGLECHARACTER0 = { "C", "F9" } KEYS.TOGGLECHARACTER2 = nil fight(true) press("F9")')
check('1n a second key for the same thing is taken too; a thing with no key is no error', state(lua) == (True, False) and lua.eval('BIND.C ~= nil and BIND.F9 ~= nil and BIND.U == nil'))

# the lock has begun before the keys could be taken (a reload in a fight)
lua = chargame()
lua.execute('fight(true, true)')
check('1o the lock already on as the fight\'s word comes: no key taken, no error, on record', lua.eval('next(BIND)') is None and lua.eval('REFUSED') == 0
      and lua.eval('notes("character: the keys could not be taken (the fight\'s lock had begun)")') == 1)
lua.execute('press("C")')
check('1p the game\'s window then comes up, and ours stays shut: one window', state(lua) == (False, True), state(lua))
check('1q and nothing is asked that the game refuses', lua.eval('BLOCKED') == 0 and lua.eval('REFUSED') == 0, lua.eval('BLOCKED'))
lua.execute('press("C")')
check('1r pressed again: the game closes its own, and ours does not open in its place', state(lua) == (False, False), state(lua))
lua.execute('press("C") fight(false)')
check('1s the game\'s window up as the fight ends: left as it is', state(lua) == (False, True))
lua.execute('press("C")')
check('1t the key then closes it, and that is the whole press', state(lua) == (False, False), state(lua))
lua.execute('press("C")')
check('1u and the next opens ours alone', state(lua) == (True, False), state(lua))

# ours open, then the game's toggle runs in a fight by another road (the micro menu's button)
lua = chargame()
lua.execute('fight(true) press("C")')
lua.execute('SECURE = true ToggleCharacter("PaperDollFrame") SECURE = false later()')
check('1v the micro menu\'s button in a fight, ours open: the game\'s is up and ours goes: one window', state(lua) == (False, True) and lua.eval('BLOCKED') == 0, state(lua))
lua.execute('press("C") press("C")')
check('1w our key then opens nothing beside it, and says once why', state(lua) == (False, True) and lua.eval('#PRINTS') == 1, (state(lua), lua.eval('#PRINTS')))
lua.execute('SECURE = true CharacterFrame:Hide() SECURE = false press("C")')
check('1x the game\'s closed by its X: the key opens ours again', state(lua) == (True, False), state(lua))

# the game's window asked for by the player
lua = chargame()
lua.execute('C.bypass = true SECURE = true ToggleCharacter("PaperDollFrame") SECURE = false later()')
check('1y /men blizzchar: the game\'s window stays', state(lua) == (False, True))
lua.execute('fight(true)')
check('1z a fight begun with it up: the keys are left to the game', lua.eval('next(BIND)') is None)

# ── 2. The professions key ──────────────────────────────────────────────────
BOOKGAME = r'''
PB = {}
BUILT = 0
function build() BUILT = BUILT + 1 win = frame("MinimalUIProfessionsBook", true) end
ProfessionsFrame = frame("ProfessionsFrame", true)
function ToggleProfessionsBook() if ProfessionsFrame.shown then HideUIPanel(ProfessionsFrame) else ShowUIPanel(ProfessionsFrame) end end
GAMEKEY.K = function() ToggleProfessionsBook() end
StaticPopupDialogs = {}
function ours() return win ~= nil and win.shown end
function theirs() return ProfessionsFrame.shown end
'''


def bookgame(made=True):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(HEAD)
    lua.execute(BOOKGAME)
    lua.execute(BOOK)
    # the start, as PB:OnInit has it (up to its own events)
    lua.execute('FIGHT = %s' % ('false' if made else 'true'))
    lua.execute('hookBlizz = HOOKBLIZZ\n' + BOOKINIT + '\nend\nPB:OnInit({})')
    lua.execute('FIGHT = false')
    return lua


lua = bookgame()
check('2a the start: the toggle is the block\'s, the key\'s button is made', 'hooksecurefunc("ToggleProfessionsBook", function() PB.GameToggled() end)' in BOOKINIT
      and 'pcall(PB.FightKey)' in BOOKINIT and lua.eval('MeniscusProfessionsKey ~= nil and MeniscusProfessionsKey.template == "SecureHandlerClickTemplate"'))
lua.execute('press("K")')
check('2b out of a fight: the key opens our window alone, as it did', state(lua) == (True, False), state(lua))
lua.execute('press("K")')
check('2c and closes it', state(lua) == (False, False), state(lua))
lua.execute('fight(true) press("K")')
check('2d IN A FIGHT: the key opens OUR window, and the game\'s stays shut (the report: the game\'s alone came up)', state(lua) == (True, False), state(lua))
check('2e nothing was asked that the game refuses in a fight', lua.eval('BLOCKED') == 0 and lua.eval('REFUSED') == 0, (lua.eval('BLOCKED'), lua.eval('REFUSED')))
lua.execute('press("K")')
check('2f in a fight: pressed again, it closes', state(lua) == (False, False) and lua.eval('REFUSED') == 0, state(lua))
check('2g on record', lua.eval('notes("professions: key taken as a fight began")') == 1 and lua.eval('notes("professions: key pressed in a fight")') == 2)
lua.execute('press("K") fight(false)')
check('2h the fight over: the key is the game\'s again, our window as it was left', lua.eval('next(BIND)') is None and state(lua) == (True, False))
lua.execute('press("K")')
check('2i and the key closes ours, by the old road', state(lua) == (False, False) and lua.eval('BLOCKED') == 0, state(lua))

# from our own code in a fight: nothing the game refuses
lua = bookgame()
lua.execute('fight(true) R1 = PB:Open()')
check('2j asked to open from elsewhere in a fight (a command): not done, said, nothing refused', lua.eval('R1') is False and state(lua) == (False, False)
      and lua.eval('REFUSED') == 0 and lua.eval('#PRINTS') == 1)
lua.execute('press("K") PB:Toggle()')
check('2k asked to close from elsewhere in a fight: not done, said, nothing refused', state(lua) == (True, False) and lua.eval('REFUSED') == 0 and lua.eval('#PRINTS') == 2)

# the game's toggle by another road in a fight (the micro menu's button)
lua = bookgame()
lua.execute('fight(true) SECURE = true ToggleProfessionsBook() SECURE = false later()')
check('2l the micro menu\'s button in a fight: the game\'s window, and nothing asked that the game refuses', state(lua) == (False, True)
      and lua.eval('BLOCKED') == 0 and lua.eval('REFUSED') == 0, (state(lua), lua.eval('BLOCKED'), lua.eval('REFUSED')))
lua.execute('SECURE = true ToggleProfessionsBook() SECURE = false later() fight(false) press("K")')
check('2m after the fight the key opens ours', state(lua) == (True, False), state(lua))

# no window yet as the fight begins (a login in a fight)
lua = bookgame(made=False)
check('2n a start in a fight: no window is made', lua.eval('BUILT') == 0 and lua.eval('win') is None)
lua.execute('fight(true)')
check('2o a fight begun with no window: the key is left to the game, on record', lua.eval('next(BIND)') is None
      and lua.eval('notes("professions: no window yet as a fight began, the key left to the game")') == 1)
lua.execute('press("K")')
check('2p the game\'s window comes up then, nothing refused', state(lua) == (False, True) and lua.eval('BLOCKED') == 0 and lua.eval('REFUSED') == 0)
lua.execute('press("K") fight(false) press("K")')
check('2q after the fight the key makes and opens ours', state(lua) == (True, False) and lua.eval('BUILT') == 1, state(lua))
lua.execute('press("K") fight(true) press("K")')
check('2r and in the next fight the key is ours', state(lua) == (True, False) and lua.eval('REFUSED') == 0, state(lua))

# the lock already on
lua = bookgame()
lua.execute('fight(true, true)')
check('2s the lock already on as the fight\'s word comes: no key taken, no error, on record', lua.eval('next(BIND)') is None and lua.eval('REFUSED') == 0
      and lua.eval('notes("professions: the key could not be taken (the fight\'s lock had begun)")') == 1)

# Close and the X in a fight
BUILD = cut(PBS, 'local function build()', 'function PB:Open()')
check('2t Close and the X each get an unseen guarded button that hides the window in a fight',
      'for _, target in ipairs({ close, win.shell and win.shell.close or false }) do' in BUILD and 'o:SetAttribute("_onclick", PB.CLOSE_SNIPPET)' in BUILD
      and 'SecureHandlerSetFrameRef(o, "win", win)' in BUILD and 'o:HookScript("OnClick", function() if not InCombatLockdown() then win:Hide() end end)' in BUILD)
lua = bookgame()
lua.execute('fight(true) press("K") X = CreateFrame("Button") X:SetAttribute("_onclick", PB.CLOSE_SNIPPET) X.refs.win = win click(X)')
check('2u that button\'s snippet: the window goes, in a fight', state(lua) == (False, False) and lua.eval('REFUSED') == 0)
lua.execute('fight(false) press("K") click(X)')
check('2v and does nothing out of a fight (the plain click does it there)', state(lua) == (True, False))
lua.execute('click(MeniscusProfessionsKey)')
check('2w the button of the key clicked out of a fight (a key not yet given back): one toggle, not two', state(lua) == (False, False), state(lua))

# ── 3. The game's own professions frame, made unseen for a trade skill ──────
# (0.1.855, on record from a fight: its scale and mouse are refused there.)
PROF = src('Professions.lua')
GHOST = cut(PROF, "-- ── Blizzard's frame: open but invisible", 'local function open()')


def ghostgame():
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(HEAD)
    lua.execute(r'''
P = { db = {} }
ProfessionsFrame = frame("ProfessionsFrame", true)
local f = ProfessionsFrame
f.alpha, f.scale, f.mouse = 1, 1, true
function f:SetAlpha(a) self.alpha = a end
-- (a guarded frame: the game refuses these from an addon in a fight, and says so)
function f:SetScale(s) if FIGHT then REFUSED = REFUSED + 1 return end self.scale = s end
function f:EnableMouse(m) if FIGHT then REFUSED = REFUSED + 1 return end self.mouse = m end
function gshow() SECURE = true ProfessionsFrame:Show() SECURE = false later() end
function ghide() SECURE = true ProfessionsFrame:Hide() SECURE = false later() end
function look() return ProfessionsFrame.alpha, ProfessionsFrame.scale, ProfessionsFrame.mouse end
''')
    lua.execute(GHOST + '\nGHOSTALL = ghostAll\nfunction trade(on) tradeOpen = on end\nGHOSTALL()')
    return lua


lua = ghostgame()
lua.execute('gshow()')
check('3a out of a fight, no trade skill open: the game\'s frame is seen, as before', tuple(lua.eval('look()')) == (1, 1, True), tuple(lua.eval('look()')))
lua.execute('ghide() trade(true) gshow()')
check('3b a trade skill open: unseen, tiny, no mouse, as before', tuple(lua.eval('look()')) == (0, 0.001, False) and lua.eval('REFUSED') == 0, tuple(lua.eval('look()')))
lua.execute('ghide() trade(false) GHOSTALL() fight(true) gshow()')
check('3c IN A FIGHT the frame shown by the game: nothing asked that the game refuses (on record: sixteen in a session)', lua.eval('REFUSED') == 0, lua.eval('REFUSED'))
check('3d and it is seen', tuple(lua.eval('look()')) == (1, 1, True), tuple(lua.eval('look()')))
lua.execute('fight(false)')
check('3e the fight over: as it should be, nothing left waiting', tuple(lua.eval('look()')) == (1, 1, True) and lua.eval('P.ghostLater') is None and lua.eval('ProfessionsFrame.__muiHidden') is None)
lua.execute('ghide() trade(true) gshow() fight(true) trade(false) GHOSTALL()')
check('3f a trade skill closed in a fight: the frame can be seen again, its size waits, nothing refused',
      tuple(lua.eval('look()')) == (1, 0.001, False) and lua.eval('REFUSED') == 0, tuple(lua.eval('look()')))
lua.execute('fight(false)')
check('3g and comes back whole as the fight ends', tuple(lua.eval('look()')) == (1, 1, True) and lua.eval('REFUSED') == 0, tuple(lua.eval('look()')))
lua.execute('ghide() fight(true) trade(true) gshow()')
check('3h a trade skill opened in a fight: unseen at once, nothing refused', lua.eval('ProfessionsFrame.alpha') == 0 and lua.eval('REFUSED') == 0)
lua.execute('fight(false)')
check('3i and tiny with no mouse once the fight is over', tuple(lua.eval('look()')) == (0, 0.001, False), tuple(lua.eval('look()')))
lua = ghostgame()
lua.execute('gshow() fight(true) trade(true) GHOSTALL()')
check('3j the frame up already and a trade skill opened in a fight: unseen at once, nothing refused', lua.eval('ProfessionsFrame.alpha') == 0 and lua.eval('REFUSED') == 0)
lua.execute('fight(false)')
check('3k and tiny with no mouse once the fight is over', tuple(lua.eval('look()')) == (0, 0.001, False), tuple(lua.eval('look()')))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
