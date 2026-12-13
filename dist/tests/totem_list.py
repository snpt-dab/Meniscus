"""The totem list's look (Bars.lua, "LIST" and the block after it).

From the player's picture of the list open (0.1.904), measured: a square plate,
icons nearly as large as the orbs (the list took the scale of the totems' seat),
and the list standing on the slot button's middle, left of the orb. The block is
read out of Bars.lua as it is and run against stand-in frames that keep their
scale, size and points.

    PYTHONPATH=<folder with lupa> python dist/tests/totem_list.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Bars.lua'), encoding='utf-8').read()
a = SRC.index('local LIST = { K = 1.2, X = 3 }')
b = SRC.index('function Bars:SeatTotems()')
BLOCK = SRC[a:b]

WORLD = r'''
FIGHT, ROUND, LINES, REFUSED = false, {}, 0, 0
function InCombatLockdown() return FIGHT end
local R = {}
R.__index = function(t, k) return function() end end
local function region(kind)
    local r = setmetatable({ kind = kind }, { __index = function(t, k)
        if k == "SetColorTexture" then return function(self, r_, g, b_, a) self.color = { r_, g, b_, a } end end
        if k == "SetAlpha" then return function(self, a) self.alpha = a end end
        if k == "SetStartPoint" then return function(self, p, rel, x, y) self.from = { x, y } end end
        if k == "SetEndPoint" then return function(self, p, rel, x, y) self.to = { x, y } end end
        return function() end
    end })
    return r
end
local W = {}
W.__index = W
function frame(name, parent, guarded)
    local f = setmetatable({ name = name, parent = parent, scale = 1, w = 0, h = 0, shown = true, points = {},
                             guarded = guarded, hooks = {}, made = {} }, W)
    if name then _G[name] = f end
    return f
end
local function guard(self, what)
    if self.guarded == "scale" and what ~= "SetScale" then return end -- (a game that guards the scale alone)
    if self.guarded and FIGHT then REFUSED = REFUSED + 1 error("blocked in a fight: " .. what) end
end
function W:GetParent() return self.parent end
function W:GetScale() return self.scale end
function W:SetScale(s) guard(self, "SetScale") self.scale = s; self.scaled = (self.scaled or 0) + 1 end
function W:GetEffectiveScale() return self.scale * (self.parent and self.parent:GetEffectiveScale() or 1) end
function W:SetSize(w, h) guard(self, "SetSize") self.w, self.h = w, h end
function W:GetSize() return self.w, self.h end
function W:ClearAllPoints() guard(self, "ClearAllPoints") self.points = {} end
function W:SetPoint(p, rel, rp, x, y)
    guard(self, "SetPoint")
    if type(rel) == "number" then rel, rp, x, y = self.parent, p, rel, rp end
    self.points[#self.points + 1] = { p, rel, rp, x or 0, y or 0 }
end
function W:IsShown() return self.shown end
function W:IsProtected() return self.guarded and true or false end
function W:SetAlpha(a) self.alpha = a end
function W:SetClampedToScreen(v) self.clamped = v end
function W:SetFrameStrata(s) self.strata = s end
function W:SetParent(p) guard(self, "SetParent") self.parent = p; self.level = (p and p.level or 0) + 1 end
function W:SetFrameLevel(n) guard(self, "SetFrameLevel") self.level = n end
function W:IsMouseOver() return MOUSE == self end
function W:HookScript(k, fn) self.hooks[k] = fn end
function W:CreateTexture() local r = region("texture"); self.made[#self.made + 1] = r; return r end
function W:CreateMaskTexture() return region("mask") end
function W:CreateFontString() local r = region("text"); self.made[#self.made + 1] = r; return r end
function W:CreateLine() LINES = LINES + 1; local r = region("line"); self.made[#self.made + 1] = r; return r end
function W:GetNormalTexture() self.normal = self.normal or region("texture"); return self.normal end
function W:GetHighlightTexture() self.high = self.high or region("texture"); return self.high end
UIParent = frame("UIParent", nil)
UIParent.scale = 0.64
T = { border = { 0.2, 0.2, 0.23 }, textDim = { 0.6, 0.6, 0.6 }, accent = { 0.3, 0.6, 1 } }
ns = { SetFont = function() end,
       RoundedRect = function(f, sub, inset, radius, r, g, b, a) ROUND[#ROUND + 1] = { f = f, sub = sub, inset = inset, radius = radius, a = a } end }
Bars = { db = {} }
-- the game's side: a seat with the orbs' scale, a slot with its action button, the list and its cross
function game(seatScale, guarded)
    SEAT = frame("Seat", UIParent); SEAT.scale = seatScale
    SLOT = frame("MultiCastSlotButton2", SEAT)
    ACTION = frame("MultiCastActionButton2", SEAT)
    SLOT.actionButton = ACTION
    LISTF = frame("MultiCastFlyoutFrame", SEAT, guarded)
    LISTF.top, LISTF.middle = W.CreateTexture(LISTF), W.CreateTexture(LISTF)
    LISTF.buttons = {}
    for i = 1, 5 do
        local b = frame(nil, LISTF); b.icon = W.CreateTexture(b); b.shown = false
        LISTF.buttons[i] = b
    end
    CROSS = frame("MultiCastFlyoutFrameCloseButton", LISTF)
    -- the arrow: one button for every element, 28 by 18, hidden until something is pointed at
    SUMMON = frame("MultiCastSummonSpellButton", SEAT)
    OPENB = frame("MultiCastFlyoutFrameOpenButton", SEAT, guarded)
    OPENB.w, OPENB.h, OPENB.shown = 28, 18, false
end
-- as the game does (MultiCastActionBarFrame.lua): its art's piece chosen, the pointed-at thing its parent,
-- on that thing's top edge, shown; nothing at all for a kind it does not know
function MultiCastFlyoutFrameOpenButton_Show(self, kind, parent)
    if kind ~= "slot" and kind ~= "page" then return end
    self.kind = kind
    self.parent = parent; self.level = (parent.level or 0) + 1
    self.points = { { "BOTTOM", parent, "TOP", 0, 0 } }
    self.shown = true
end
function point(what) MultiCastFlyoutFrameOpenButton_Show(OPENB, what == SUMMON and "page" or "slot", what) end
function aeff() return OPENB:GetEffectiveScale() / UIParent:GetEffectiveScale() end
function MultiCastFlyoutFrame_ToggleFlyout(fr, kind, parent)
    fr.points = { { "BOTTOM", parent, "TOP", 0, 0 } }
    fr.shown = true
end
function hooksecurefunc(name, fn)
    local old = _G[name]
    if type(old) ~= "function" then error("hooksecurefunc: " .. tostring(name) .. " is not a function") end -- (as the game does)
    _G[name] = function(...) old(...); fn(...) end
end
function open(n)
    for i, b in ipairs(LISTF.buttons) do b.shown = i <= n end
    MultiCastFlyoutFrame_ToggleFlyout(LISTF, "slot", SLOT)
end
function eff() return LISTF:GetEffectiveScale() / UIParent:GetEffectiveScale() end
'''

RES = []


def check(what, ok, got=None):
    RES.append(bool(ok))
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok else '   got: %r' % (got,)))


def near(a, b, tol=0.001):
    return a is not None and abs(a - b) <= tol


def world(seat=1.54, guarded=False, tz=True, rounded=True, arrow=True):
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(WORLD)
    if not arrow:
        rt.execute('GAMES_SHOW = MultiCastFlyoutFrameOpenButton_Show; MultiCastFlyoutFrameOpenButton_Show = nil')
    rt.execute('game(%s, %s)' % (seat, '"scale"' if guarded == 'scale' else ('true' if guarded else 'false')))
    if not rounded:
        rt.execute('ns.RoundedRect = nil')
    rt.execute(BLOCK)
    if tz:
        rt.execute('''Bars.TZ = { Face = function(sb)
            local ab = sb and sb.actionButton
            if type(ab) == "table" and ab:IsShown() then return ab end
            return sb end }''')
    return rt


# 1. the picture's case: orbs at 1.54, two totems and the cross
rt = world()
rt.execute('open(2)')
K = rt.eval('Bars.TotemList.K')
check('1a one unit of the list is K of the screen\'s, not the seat\'s 1.54', near(rt.eval('eff()'), K), rt.eval('eff()'))
check('1b K keeps the icons under the orbs\' size (24 units against 47)', 1.0 <= K <= 1.4 and 24 * K < 40, K)
check('1c the plate is a pill: hairline at the edge, fill a unit inside', rt.eval('#ROUND') == 2 and rt.eval('ROUND[1].inset') == 0 and rt.eval('ROUND[1].radius') == 17 and rt.eval('ROUND[2].inset') == 1 and rt.eval('ROUND[2].radius') == 16, rt.eval('#ROUND'))
check('1d both on the list\'s own frame, the hairline under the fill', rt.eval('ROUND[1].f == LISTF and ROUND[2].f == LISTF') and rt.eval('ROUND[1].sub') < rt.eval('ROUND[2].sub'))
check('1e the fill nearly solid', near(rt.eval('ROUND[2].a'), 0.96))
check('1f the game\'s green art unseen', rt.eval('LISTF.top.alpha') == 0 and rt.eval('LISTF.middle.alpha') == 0)
check('1g it stands over the ORB (the action button), not the slot button', rt.eval('LISTF.points[1][2] == ACTION') and rt.eval('#LISTF.points') == 1, rt.eval('LISTF.points[1][2].name'))
check('1h by its bottom, on the face\'s top, a little clear of it', rt.eval('LISTF.points[1][1]') == 'BOTTOM' and rt.eval('LISTF.points[1][3]') == 'TOP' and rt.eval('LISTF.points[1][4]') == 0 and 3 <= rt.eval('LISTF.points[1][5]') <= 8)
w, h = rt.eval('LISTF.w'), rt.eval('LISTF.h')
check('1i as high as before, as wide as its two icons and the cross need', h == 34 and w == 9 * 2 + 2 * 24 + 5 + 16 + 5 + 2, (w, h))
check('1j icons in a row from the left, evenly', rt.eval('LISTF.buttons[1].points[1][4]') == 9 and rt.eval('LISTF.buttons[2].points[1][4]') == 9 + 29 and rt.eval('LISTF.buttons[1].points[1][1]') == 'LEFT')
check('1k even ends: the first icon as far in at the left as the cross at the right', rt.eval('LISTF.buttons[1].points[1][4]') == -rt.eval('CROSS.points[1][4]') and rt.eval('LISTF.buttons[1].points[1][4]') - 2 >= 6)
check('1l the cross: a 16 disc at the right end, inside the round end', rt.eval('CROSS.w') == 16 and rt.eval('CROSS.points[1][1]') == 'RIGHT' and rt.eval('CROSS.points[1][4]') == -9)
check('1m drawn as two lines, as the windows\' is', rt.eval('LINES') == 2 and rt.eval('#Bars.TotemList.lines') == 2)
check('1n the lines cross at the disc\'s middle, inside it', rt.eval('Bars.TotemList.lines[1].from[1]') == -3 and rt.eval('Bars.TotemList.lines[1].to[1]') == 3 and rt.eval('Bars.TotemList.lines[2].from[2]') == -3 and rt.eval('Bars.TotemList.lines[2].to[2]') == 3)
check('1o the game\'s own cross art unseen', rt.eval('CROSS.normal.alpha') == 0 and rt.eval('CROSS.high.alpha') == 0)
check('1p no letter stands in for the cross any more', rt.eval('(function() for _, r in ipairs(CROSS.made) do if r.kind == "text" then return false end end return true end)()'))
check('1q over the pills and the frames beside it', rt.eval('LISTF.strata') == 'DIALOG' and rt.eval('LISTF.clamped') is True)
rt.execute('CROSS.hooks.OnEnter()')
check('1r pointed at: the disc lights, the lines go dark', near(rt.eval('Bars.TotemList.disc.color[3]'), 1) and near(rt.eval('Bars.TotemList.lines[1].color[1]'), 0.06))
rt.execute('CROSS.hooks.OnLeave()')
check('1s left: as it was', near(rt.eval('Bars.TotemList.disc.color[1]'), 0.16) and near(rt.eval('Bars.TotemList.lines[2].color[1]'), 0.6))

# 2. opened again: nothing made twice, the scale not set again
rt.execute('open(4)')
check('2a the plate and cross are made once', rt.eval('#ROUND') == 2 and rt.eval('LINES') == 2)
check('2b the scale is set once', rt.eval('LISTF.scaled') == 1, rt.eval('LISTF.scaled'))
check('2c four icons: wider, same height', rt.eval('LISTF.w') == 9 * 2 + 4 * 24 + 3 * 5 + 16 + 5 + 2 and rt.eval('LISTF.h') == 34, rt.eval('LISTF.w'))
check('2d the fourth icon in its place', rt.eval('LISTF.buttons[4].points[1][4]') == 9 + 3 * 29)

# 3. other seats: the list is the same size on screen
for s in (1.0, 0.8, 1.15, 1.6):
    r2 = world(seat=s)
    r2.execute('open(3)')
    check('3 seat at %s: the list still K of the screen\'s units' % s, near(r2.eval('eff()'), K), r2.eval('eff()'))
r2 = world(seat=1.6)
r2.execute('open(3); SEAT.scale = 1.0; open(3)')
check('3b the seat\'s scale changed (plain discs): the list follows', near(r2.eval('eff()'), K) and r2.eval('LISTF.scaled') == 2, r2.eval('eff()'))

# 4. where it stands when there is no action button, or no zone code
r2 = world()
r2.execute('ACTION.shown = false; open(2)')
check('4a an element with no spell: over its slot button', r2.eval('LISTF.points[1][2] == SLOT'))
r2 = world(tz=False)
r2.execute('open(2)')
check('4b without the zone\'s code: over what the game named', r2.eval('LISTF.points[1][2] == SLOT'))
r2 = world()
r2.execute('Bars.TZ.Face = function() error("no") end; open(2)')
check('4c a face that can\'t be asked: the slot button, no fault', r2.eval('LISTF.points[1][2] == SLOT') and r2.eval('MinimalUIDB') is None)

# 5. the helpers
check('5a the scale for a seat', near(rt.eval('Bars.TotemList.Scale(0.9856, 0.64, 1.2)'), 1.2 * 0.64 / 0.9856))
check('5b nothing to go by: no scale', rt.eval('Bars.TotemList.Scale(0, 0.64)') is None and rt.eval('Bars.TotemList.Scale(nil, 1)') is None and rt.eval('Bars.TotemList.Scale(1, "x")') is None)

# 6. a game whose list is a guarded frame: left as it is in a fight, no scale asked for
r2 = world(guarded='scale')
r2.execute('MinimalUIDB = {}; FIGHT = true; open(2)')
check('6a in a fight a guarded list is not scaled by us: nothing refused', r2.eval('LISTF.scaled') is None and r2.eval('REFUSED') == 0, r2.eval('REFUSED'))
check('6a2 and it is still laid out and put over the orb', r2.eval('LISTF.w') > 60 and r2.eval('LISTF.points[1][2] == ACTION') and r2.eval('MinimalUIDB.totemListErr') is None)
r2 = world(guarded=True)
r2.execute('MinimalUIDB = {}; open(2)')
check('6b out of a fight it is', near(r2.eval('eff()'), K))

# 7. the setting that leaves the game's list alone, and a game without rounded plates
r2 = world()
r2.execute('Bars.db.totemListRow = false; open(2)')
check('7a switched off: nothing of ours', r2.eval('#ROUND') == 0 and r2.eval('LISTF.scaled') is None and r2.eval('LISTF.points[1][2] == SLOT'))
r2 = world(rounded=False)
r2.execute('open(2)')
check('7b no rounded plate to be had: the square one, the list still laid out', r2.eval('#ROUND') == 0 and r2.eval('LISTF.w') > 60 and r2.eval('Bars.TotemList.round') is None and near(r2.eval('eff()'), K))

# 8. THE LIST'S ARROW (from the player's picture: the game's own arrow, enlarged with the orbs, left of the orb)
rt = world()
A = 'Bars.TotemList.Arrow'
check('8a before anything is pointed at: nothing of ours on the arrow', rt.eval('#OPENB.made') == 0 and rt.eval('OPENB.scaled') is None and rt.eval(A + '.made') is None)
rt.execute('point(SLOT)')
D = rt.eval(A + '.D')
check('8b the game\'s art unseen, both pieces', rt.eval('OPENB.normal.alpha') == 0 and rt.eval('OPENB.high.alpha') == 0)
check('8c a round button, not the game\'s 28 by 18', rt.eval('OPENB.w') == D and rt.eval('OPENB.h') == D and 12 <= D <= 16, (rt.eval('OPENB.w'), rt.eval('OPENB.h')))
check('8d one unit of it is the list\'s K of the screen\'s, not the seat\'s 1.54', near(rt.eval('aeff()'), K), rt.eval('aeff()'))
check('8e so under half as wide on screen as the game\'s was (28 at 1.54)', D * K < 0.5 * 28 * 1.54, D * K)
check('8f it stands over the ORB (the action button), not the slot button', rt.eval('OPENB.points[1][2] == ACTION') and rt.eval('#OPENB.points') == 1, rt.eval('OPENB.points[1][2].name'))
y = rt.eval('OPENB.points[1][5]')
check('8g by its bottom on the face\'s top, at the middle', rt.eval('OPENB.points[1][1]') == 'BOTTOM' and rt.eval('OPENB.points[1][3]') == 'TOP' and rt.eval('OPENB.points[1][4]') == 0)
check('8h reaching a little INTO the face: no gap for the mouse to fall in, and most of the orb left to click', y is not None and -5 <= y <= -1, y)
check('8i over the orb\'s glass (level 40 to 50), whatever level its new parent gave it', rt.eval('OPENB.level') >= 55, rt.eval('OPENB.level'))
check('8j a disc and its dark rim, and two lines', rt.eval('LINES') == 2 and rt.eval('#' + A + '.lines') == 2 and rt.eval(A + '.disc ~= nil'))
l1f, l1t = rt.eval(A + '.lines[1].from'), rt.eval(A + '.lines[1].to')
l2f, l2t = rt.eval(A + '.lines[2].from'), rt.eval(A + '.lines[2].to')
check('8k the two lines meet at one tip', l1t[1] == l2f[1] and l1t[2] == l2f[2], (l1t[1], l1t[2], l2f[1], l2f[2]))
check('8l the tip at the middle and ABOVE both feet: it points up', l1t[1] == 0 and l1t[2] > l1f[2] and l2f[2] > l2t[2], (l1f[2], l1t[2], l2t[2]))
check('8m the feet level, as far left as right', l1f[2] == l2t[2] and l1f[1] == -l2t[1] and l1f[1] < 0)
check('8n all of it well inside the disc', all(abs(v) <= D / 2 - 2.5 for v in (l1f[1], l1f[2], l1t[2], l2t[1], l2t[2])), (l1f[1], l1f[2], l1t[2]))
check('8o at rest: a grey disc, dim lines', near(rt.eval(A + '.disc.color[1]'), 0.16) and near(rt.eval(A + '.lines[1].color[1]'), 0.6))
rt.execute('OPENB.hooks.OnEnter()')
check('8p pointed at: the disc lights, the lines go dark', near(rt.eval(A + '.disc.color[3]'), 1) and near(rt.eval(A + '.lines[2].color[1]'), 0.06))
rt.execute('OPENB.hooks.OnLeave()')
check('8q left: as it was', near(rt.eval(A + '.disc.color[1]'), 0.16) and near(rt.eval(A + '.lines[2].color[1]'), 0.6))
made = rt.eval('#OPENB.made')
rt.execute('OPENB.hooks.OnEnter(); OPENB.shown = false; point(SLOT)')
check('8r shown again by the game: at rest again, nothing made twice, the scale not set again',
      near(rt.eval(A + '.disc.color[1]'), 0.16) and rt.eval('#OPENB.made') == made and rt.eval('LINES') == 2 and rt.eval('OPENB.scaled') == 1, (rt.eval('#OPENB.made'), rt.eval('OPENB.scaled')))
check('8r2 and the game\'s art, which it chooses anew each time, still unseen', rt.eval('OPENB.normal.alpha') == 0)
rt.execute('MOUSE = OPENB; point(SLOT)')
check('8s shown with the mouse already on it: lit', near(rt.eval(A + '.disc.color[3]'), 1))
rt.execute('MOUSE = nil')
# call-all: the same arrow, over the button itself; that button may be at another scale (a rim disc)
rt.execute('SUMMON.scale = 0.73; point(SUMMON)')
check('8t for call-all: over that button, still K of the screen\'s units', rt.eval('OPENB.points[1][2] == SUMMON') and near(rt.eval('aeff()'), K) and rt.eval('OPENB.scaled') == 2, rt.eval('aeff()'))
check('8u the list itself is untouched by all of this', rt.eval('#ROUND') == 0 and rt.eval('LISTF.scaled') is None)
rt.execute('open(2)')
check('8v and the list, opened, makes its cross of its own two lines', rt.eval('LINES') == 4 and rt.eval('#Bars.TotemList.lines') == 2 and rt.eval('#' + A + '.lines') == 2)
for sc in (1.0, 0.8, 1.6):
    r2 = world(seat=sc)
    r2.execute('point(SLOT)')
    check('8w seat at %s: the arrow the same size on screen' % sc, near(r2.eval('aeff()'), K), r2.eval('aeff()'))
r2 = world()
r2.execute('ACTION.shown = false; point(SLOT)')
check('8x an element with no spell: over its slot button', r2.eval('OPENB.points[1][2] == SLOT') and r2.eval('OPENB.points[1][5]') == y)
r2 = world(tz=False)
r2.execute('point(SLOT)')
check('8y without the zone\'s code: over what the game named', r2.eval('OPENB.points[1][2] == SLOT') and r2.eval('OPENB.w') == D)
r2 = world()
r2.execute('MultiCastFlyoutFrameOpenButton_Show(OPENB, "other", SLOT)')
check('8z a kind the game shows nothing for: nothing of ours either', r2.eval('#OPENB.made') == 0 and r2.eval('OPENB.w') == 28 and r2.eval('#OPENB.points') == 0)
r2 = world()
r2.execute('Bars.db.totemListRow = false; point(SLOT)')
check('8A the list switched off: the game\'s arrow as the game has it', r2.eval('OPENB.w') == 28 and r2.eval('OPENB.points[1][2] == SLOT') and r2.eval('OPENB.points[1][5]') == 0 and r2.eval('OPENB.normal') is None and r2.eval('OPENB.scaled') is None)
r2 = world(guarded=True)
r2.execute('MinimalUIDB = {}; FIGHT = true; point(SLOT)')
check('8B a game whose arrow is guarded, in a fight: left alone, nothing refused, no fault', r2.eval('REFUSED') == 0 and r2.eval('OPENB.w') == 28 and r2.eval('MinimalUIDB.totemListErr') is None, r2.eval('REFUSED'))
r2.execute('FIGHT = false; point(SLOT)')
check('8C the fight over: dressed', r2.eval('OPENB.w') == D and near(r2.eval('aeff()'), K) and r2.eval('OPENB.points[1][2] == ACTION'))
r2 = world()
r2.execute('point(SLOT); FIGHT = true; OPENB.shown = false; point(SLOT)')
check('8D a plain arrow is dressed in a fight too', r2.eval('OPENB.w') == D and r2.eval('OPENB.level') >= 55)
r2 = world(arrow=False)
r2.execute('MinimalUIDB = {}; GAMES_SHOW(OPENB, "slot", SLOT); open(2)')
check('8E a game with no such arrow: nothing asked of it, the list as ever', r2.eval('#OPENB.made') == 0 and near(r2.eval('eff()'), K) and r2.eval('MinimalUIDB.totemListErr') is None)
r2 = world()
r2.execute('MinimalUIDB = {}; OPENB.SetSize = function() error("no") end; point(SLOT); open(2)')
check('8G the arrow refusing its size: said in the record, the list still laid out', 'arrow' in (r2.eval('MinimalUIDB.totemListErr') or '') and near(r2.eval('eff()'), K), r2.eval('MinimalUIDB.totemListErr'))

print('\npassed %d of %d' % (sum(RES), len(RES)))
sys.exit(0 if all(RES) else 1)
