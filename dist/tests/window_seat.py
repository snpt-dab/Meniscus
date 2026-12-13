"""A guarded window of ours shown in a fight: where it comes up (Windows.lua, ns.WindowSeat; ProfessionsBook.lua,
PB.BindFight).

The player, of the professions key: "during combat the panel opens high on the top left of the screen, but out of
combat it opens in the standard zone at the bottom left just above the console panel".

Windows.lua is run WHOLE against a stand-in game in which a guarded frame refuses every move, showing and hiding
by plain code while a fight is on, and can be shown by a guarded snippet (the key's way).

    PYTHONPATH=<folder with lupa> python dist/tests/window_seat.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')


def src(name):
    return io.open(os.path.join(ADDON, name), encoding='utf-8').read()


WINDOWS, BOOK = src('Windows.lua'), src('ProfessionsBook.lua')

WORLD = r'''
FIGHT, SECURE, REFUSED, LATER, EVENTS, PRINTS = false, false, 0, {}, {}, {}
MinimalUIDB = {}
UISpecialFrames = {}
function InCombatLockdown() return FIGHT end
function GetTime() return 100 end
function date() return "12:00:00" end
local function guard(self, what)
    if FIGHT and self.guarded and not SECURE then REFUSED = REFUSED + 1; error("refused in a fight: " .. what) end
end
local W = {}
W.__index = W
function W:GetName() return self.name end
function W:IsProtected() return self.guarded == true end
function W:IsForbidden() return false end
function W:IsShown() return self.shown end
function W:GetAlpha() return self.alpha end
function W:GetScale() return self.scale end
function W:GetHeight() return self.h end
function W:GetWidth() return self.w end
function W:Fire(s, ...)
    if self.scripts[s] then self.scripts[s](self, ...) end
    for _, fn in ipairs(self.hooks[s] or {}) do fn(self, ...) end
end
local function show(self) if not self.shown then self.shown = true; self:Fire("OnShow") end end
local function hide(self) if self.shown then self.shown = false; self:Fire("OnHide") end end
function W:Show() guard(self, "Show") show(self) end
function W:Hide() guard(self, "Hide") hide(self) end
function W:SetShown(v) guard(self, "SetShown") if v then show(self) else hide(self) end end
function W:ClearAllPoints() guard(self, "ClearAllPoints") self.points = {} end
function W:SetPoint(p, rel, rp, x, y) guard(self, "SetPoint") self.points[#self.points + 1] = { p, rp, x, y } end
function W:SetScript(s, fn) self.scripts[s] = fn end
function W:HookScript(s, fn) self.hooks[s] = self.hooks[s] or {}; table.insert(self.hooks[s], fn) end
function W:RegisterEvent(e) EVENTS[e] = EVENTS[e] or {}; table.insert(EVENTS[e], self) end
function W:StopMovingOrSizing() end
function W:GetCenter() return 200, 300 end
function frame(name, guarded)
    local f = setmetatable({ name = name, guarded = guarded, shown = false, alpha = 1, scale = 1, h = 400, w = 380, points = {}, scripts = {}, hooks = {} }, W)
    -- (a frame's methods are its own here, so that one can be hooked)
    for k, v in pairs(W) do if k ~= "__index" then f[k] = v end end
    if name then _G[name] = f end
    return f
end
function hooksecurefunc(t, name, fn)
    local old = t[name]
    if type(old) ~= "function" then error("hooksecurefunc: no " .. tostring(name)) end
    t[name] = function(...) local a = old(...) fn(...) return a end
end
UIParent = frame("UIParent")
UIParent.h, UIParent.w = 768, 1366
function HideUIPanel(f) f:Hide() end
C_Timer = { After = function(t, fn) LATER[#LATER + 1] = fn end, NewTicker = function() end }
function later() local l = LATER; LATER = {}; for _, fn in ipairs(l) do fn() end end
function event(e) for _, f in ipairs(EVENTS[e] or {}) do f.scripts.OnEvent(f, e) end end
ns = { modules = {}, commands = {}, CreateFrame = function() return frame() end }
function ns:NewModule(name, d) local m = { db = d }; self.modules[name] = m; return m end
function ns:Print(m) PRINTS[#PRINTS + 1] = m end
-- the key's way: a guarded snippet shows the frame; the frame's own scripts then run as plain code
function keyShow(f) if not f.shown then f.shown = true; f:Fire("OnShow") end end
function keyHide(f) if f.shown then f.shown = false; f:Fire("OnHide") end end
function fight(on) if on then event("PLAYER_REGEN_DISABLED"); FIGHT = true else FIGHT = false; event("PLAYER_REGEN_ENABLED") end end
function at(f) local p = f.points[#f.points]; if not p then return "nowhere" end return p[1] .. " " .. tostring(p[3]) .. " " .. tostring(p[4]) end
'''
START = r'''
PROF = frame("MinimalUIProfessionsBook", true)
PROF:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 40, -120)   -- its first-time place (ProfessionsBook.lua, build)
CHAR = frame("MinimalUICharacter")
BEST = frame("MinimalUIBestiary")
BAGS = frame("MinimalUIBags", true)
local Wm = ns.modules.Windows
Wm:OnInit(Wm.db)
later()
'''
RES = []


def check(what, ok, got=None):
    RES.append(bool(ok))
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok else '   got: %r' % (got,)))


def world():
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(WORLD)
    rt.execute('local _, ns = nil, ns\n' + WINDOWS.replace('local _, ns = ...', '', 1))
    rt.execute(START)
    return rt


LEFT, RIGHT, FIRST = 'BOTTOMLEFT 18 150', 'BOTTOMRIGHT -18 150', 'TOPLEFT 40 -120'

# 1. the report, as it was: a session in which the window has not been opened yet
rt = world()
check('1a made and not yet opened: it stands at its first-time place', rt.eval('at(PROF)') == FIRST, rt.eval('at(PROF)'))
rt.execute('fight(true) keyShow(PROF)')
check('1b WITHOUT the seat, its key in a fight shows it there: high on the left (the report)', rt.eval('at(PROF)') == FIRST and rt.eval('PROF.shown') is True, rt.eval('at(PROF)'))
check('1c nothing was asked that the game refuses', rt.eval('REFUSED') == 0, rt.eval('REFUSED'))
rt.execute('fight(false)')
check('1d and it went to its dock only as the fight ended', rt.eval('at(PROF)') == LEFT, rt.eval('at(PROF)'))

# 2. with the seat asked for as the fight begins (before the lock)
rt = world()
rt.execute('OK = ns.WindowSeat(PROF)')
check('2a asked for out of a fight, the window not up: put at its dock, still not shown', rt.eval('OK') is True and rt.eval('at(PROF)') == LEFT and rt.eval('PROF.shown') is False, rt.eval('at(PROF)'))
check('2b by one point', rt.eval('#PROF.points') == 1)
rt.execute('FIGHT = true; keyShow(PROF)')
check('2c ITS KEY IN A FIGHT: it comes up in the dock, above the console', rt.eval('at(PROF)') == LEFT and rt.eval('PROF.shown') is True and rt.eval('REFUSED') == 0, rt.eval('at(PROF)'))
rt.execute('keyHide(PROF) keyShow(PROF)')
check('2d closed and opened again in the fight: the same', rt.eval('at(PROF)') == LEFT and rt.eval('REFUSED') == 0)
rt.execute('fight(false)')
check('2e the fight over: there still', rt.eval('at(PROF)') == LEFT and rt.eval('#PROF.points') == 1, rt.eval('#PROF.points'))

# 3. the left dock taken as the fight begins: seated where it would open, and it stays there
rt = world()
rt.execute('CHAR:Show()')
check('3a the character window is in the left dock', rt.eval('at(CHAR)') == LEFT)
rt.execute('OK = ns.WindowSeat(PROF)')
check('3b the professions window is seated in the right one', rt.eval('OK') is True and rt.eval('at(PROF)') == RIGHT, rt.eval('at(PROF)'))
rt.execute('FIGHT = true; keyShow(PROF)')
check('3c shown in the fight: right, and the character window is left alone', rt.eval('at(PROF)') == RIGHT and rt.eval('CHAR.shown') is True and rt.eval('at(CHAR)') == LEFT)
rt.execute('fight(false)')
check('3d after the fight: both where they were', rt.eval('at(PROF)') == RIGHT and rt.eval('at(CHAR)') == LEFT)

# 4. seated left, then another window takes that dock during the fight: the one that can't move keeps its dock
rt = world()
rt.execute('ns.WindowSeat(PROF); FIGHT = true; CHAR:Show()')
check('4a in the fight the character window opens left', rt.eval('at(CHAR)') == LEFT)
rt.execute('keyShow(PROF)')
check('4b the professions window comes up where it stands, and the character window moves across', rt.eval('at(PROF)') == LEFT and rt.eval('at(CHAR)') == RIGHT and rt.eval('CHAR.shown') is True,
      (rt.eval('at(PROF)'), rt.eval('at(CHAR)')))
check('4c nothing refused', rt.eval('REFUSED') == 0)
rt.execute('fight(false)')
check('4d after the fight: it is not thrown across', rt.eval('at(PROF)') == LEFT and rt.eval('at(CHAR)') == RIGHT)
rt = world()
rt.execute('ns.WindowSeat(PROF); FIGHT = true; CHAR:Show(); BEST:Show()')
check('4e both docks taken in the fight', rt.eval('at(CHAR)') == LEFT and rt.eval('at(BEST)') == RIGHT)
rt.execute('keyShow(PROF)')
check('4f the one in its dock closes (no room across), the other stays', rt.eval('CHAR.shown') is False and rt.eval('BEST.shown') is True and rt.eval('at(PROF)') == LEFT)

# 5. when it must do nothing
rt = world()
rt.execute('PROF:Show(); N = #PROF.points; OK = ns.WindowSeat(PROF)')
check('5a a window that is up: no', rt.eval('OK') is False and rt.eval('#PROF.points == N'))
rt = world()
rt.execute('FIGHT = true; OK, R = pcall(ns.WindowSeat, PROF)')
check('5b a guarded window with the lock on: no, and nothing asked of the game', rt.eval('OK') is True and rt.eval('R') is False and rt.eval('REFUSED') == 0 and rt.eval('at(PROF)') == FIRST)
rt.execute('FIGHT = false; X = frame("SomethingElse", true)')
check('5c a frame that is no window of the docks, or none: no', rt.eval('ns.WindowSeat(X)') is False and rt.eval('ns.WindowSeat(nil)') is False)
check('5d what was last asked of a window can be read', rt.eval('ns.WindowSeatedAt(PROF)') is None and rt.eval('(function() ns.WindowSeat(PROF) return ns.WindowSeatedAt(PROF) end)()') == 'left')

# 6. out of a fight nothing is different
rt = world()
rt.execute('ns.WindowSeat(PROF); CHAR:Show(); PROF:Show()')
check('6a seated left, then the left dock taken, then opened out of a fight: it goes right as ever', rt.eval('at(PROF)') == RIGHT and rt.eval('at(CHAR)') == LEFT, (rt.eval('at(PROF)'), rt.eval('at(CHAR)')))
rt = world()
rt.execute('CHAR:Show(); BEST:Show(); PROF:Show()')
check('6b both docks taken out of a fight: the one open longest makes way', rt.eval('CHAR.shown') is False and rt.eval('at(PROF)') == LEFT)
rt = world()
rt.execute('BAGS:Show(); FIGHT = true; CHAR:Show()')
check('6c a plain window in a fight is docked as ever (the bags keep the right)', rt.eval('at(CHAR)') == LEFT and rt.eval('at(BAGS)') == RIGHT)

# 7. the professions module asks for it as a fight begins
i = BOOK.index('function PB.BindFight(on)')
fn = BOOK[i:BOOK.index('owner:RegisterEvent("PLAYER_REGEN_DISABLED")', i)]
check('7a as a fight begins, before the key is taken, the window not up', 'if win and not win:IsShown() and ns.WindowSeat then' in fn and 'pcall(ns.WindowSeat, win)' in fn
      and fn.index('if not on then return true end') < fn.index('pcall(ns.WindowSeat, win)'))
check('7b never with the lock on', fn.index('if InCombatLockdown() then') < fn.index('pcall(ns.WindowSeat, win)') and 'return false' in fn[fn.index('if InCombatLockdown() then'):fn.index('ClearOverrideBindings(owner)')])
check('7c on record either way', '"professions: window put at its dock as a fight began"' in fn and '"professions: window could not be put at its dock as a fight began"' in fn)

print('\n%d checks, %d failed' % (len(RES), len(RES) - sum(RES)))
sys.exit(0 if all(RES) else 1)
