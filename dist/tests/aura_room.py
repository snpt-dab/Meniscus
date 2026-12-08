"""Buffs and debuffs sharing the room beside the portrait (0.1.861).

Reported with a screenshot: twelve buffs in two rows in the character panel
and a debuff standing half over the second row.

The stand-in is the game's own layout of its buff and debuff frames, written
down from its source (Blizzard_BuffFrame/BuffFrame.lua, AuraContainerMixin:
UpdateGridLayout, and Blizzard_SharedXML/GridLayoutUtil.lua): at every layout
each button is given the container's scale and the size 30 by 40, the icon is
hung from the button's top (filling down) or bottom (filling up), and a row
is its tallest button plus the padding from the next, in the button's own
scale. The debuff frame lays out only buttons with an aura and its six
private places; the buff frame lays out every button. Against it run the real
plan (FIT), the real hooks the skin puts on a button, `applyWrap` and
`fitBuffs` out of Auras.lua. Each frame is then stood in the room the way
`alignNow` does it (the buffs' block by its top, the debuffs' by its bottom),
and the ICONS are compared point by point.

    PYTHONPATH=<folder with lupa> python dist/tests/aura_room.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SRC = io.open(os.path.join(ADDON, 'Auras.lua'), encoding='utf-8').read()


def cut(src, a, b, keep=False):
    i = src.index(a)
    j = src.index(b, i)
    return src[i:j + (len(b) if keep else 0)]


PLAN = cut(SRC, '-- ── Buffs and debuffs in one room', '-- ── end of buffs and debuffs in one room')
SKIN = cut(SRC, '        local w = b:GetWidth()\n', '            fix(b)\n        end\n', True)
WRAP = cut(SRC, 'local function applyWrap(fr, force)', '\nend\n', True)
PUT = cut(SRC, '-- ── The plan put on the game\'s two frames', '-- ── end of the plan put on the game\'s two frames')
SEAT = cut(SRC, 'function A:SeatBlizzard()', '\nend\n', True)
RUN = cut(SRC, 'local function skinBlizzardFrame(frame)', '\nend\n', True)
SEATS = cut(SRC, 'local seats, seating, hooked = {}, false, {}', '-- Which corner of its frame Blizzard fills')
ALIGN = cut(SRC, 'targets = {}\nlocal aligning = false', '-- \u2500\u2500 The plan put on the game\'s two frames')
CMD = cut(SRC, 'ns.commands.debuffs = function(rest)', '\nend\n', True)
PANEL = io.open(os.path.join(ADDON, 'Panel.lua'), encoding='utf-8').read()

n, fails = [0], []


def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' | got ' + str(got)))


HEAD = r'''
MinimalUIDB = {}
ns = { version = "0.1.test" }
combat = false
SECRET = 123456.789   -- (a hidden number is a number to type())
function InCombatLockdown() return combat end
function issecretvalue(v) return v == SECRET end
function hooksecurefunc(obj, name, fn)
  local old = obj[name]
  obj[name] = function(...) old(...) fn(...) end
end
local function newButton(anchor)
  local b = { shown = anchor or false, scale = 1, w = 30, h = 40, isAuraAnchor = anchor or nil, anchorID = anchor and 7 or nil }
  function b:IsShown() return self.shown end
  function b:SetScale(s) self.scale = s end
  function b:GetScale() return self.scale end
  function b:SetSize(w, h) self.w, self.h = w, h end
  function b:SetHeight(h) self.h = h; self.heights = (self.heights or 0) + 1 end
  function b:GetWidth() return self.w end
  function b:GetHeight() return self.h end
  return b
end
-- the game's frame: n buttons, its private places, which way it fills
function newFrame(nButtons, anchors, onlyEnabled, toTop, toRight)
  local fr = { auraFrames = {}, doNotAnchorDisabledFrames = onlyEnabled, layouts = 0, protected = false,
    AuraContainer = { iconStride = 12, iconPadding = 5, isHorizontal = true, addIconsToTop = toTop, addIconsToRight = toRight } }
  for i = 1, nButtons do fr.auraFrames[i] = newButton() end
  for i = 1, anchors do
    local a = newButton(true)
    fr.auraFrames[nButtons + i] = a
    fr["privateAuraAnchor" .. i] = a
  end
  function fr:IsProtected() return self.protected end
  function fr:UpdateAuraContainerAnchor() end
  -- BuffFrame.lua, AuraContainerMixin:UpdateGridLayout, and GridLayoutUtil's
  -- ApplyAnchoring for a standard grid
  function fr:UpdateGridLayout()
    self.layouts = self.layouts + 1
    local c = self.AuraContainer
    local list = {}
    for _, b in ipairs(self.auraFrames) do
      b.laid = nil
      if not self.doNotAnchorDisabledFrames or b.hasValidInfo or b.isAuraAnchor then list[#list + 1] = b end
    end
    for _, b in ipairs(list) do
      b:SetScale(c.iconScale or 1)
      if c.isHorizontal then b:SetSize(30, 40) else b:SetSize(60, 30) end
      b.iconAt = c.addIconsToTop and "BOTTOM" or "TOP"
    end
    local xm, ym = c.addIconsToRight and 1 or -1, c.addIconsToTop and 1 or -1
    local y, i = 0, 1
    while i <= #list do
      local x, tall = 0, 0
      for j = i, math.min(i + c.iconStride - 1, #list) do
        local b = list[j]
        if j ~= i then x = x + c.iconPadding * xm end
        b.x, b.y, b.xm, b.ym, b.laid = x, y, xm, ym, true
        x = x + b:GetWidth() * xm
        if b:GetHeight() > tall then tall = b:GetHeight() end
      end
      y = y + (tall + c.iconPadding) * ym
      i = i + c.iconStride
    end
  end
  return fr
end
-- a button's box and its icon's, from the container's corner, in the
-- screen's units
local function box(b)
  local s = b.scale
  local l, r, t, bt
  if b.xm > 0 then l = b.x * s; r = l + b.w * s else r = b.x * s; l = r - b.w * s end
  if b.ym > 0 then bt = b.y * s; t = bt + b.h * s else t = b.y * s; bt = t - b.h * s end
  local it, ib = t, bt
  if b.iconAt == "TOP" then ib = t - 30 * s else it = bt + 30 * s end
  return l, r, t, bt, it, ib
end
-- stood in the room as alignNow does it: the block of BUTTONS showing (the
-- private places left out), by its top or its bottom, and by the side it
-- fills from. Returns the icons as l, r, t, b, ... from the room's top left.
function stand(fr, byTop, wide, high)
  local L, R, T, B
  local out = {}
  for _, b in ipairs(fr.auraFrames) do
    if b.shown and b.laid and not b.isAuraAnchor then
      local l, r, t, bt = box(b)
      if not L or l < L then L = l end
      if not R or r > R then R = r end
      if not T or t > T then T = t end
      if not B or bt < B then B = bt end
    end
  end
  if not L then return out end
  local toRight = fr.AuraContainer.addIconsToRight ~= false
  local dx = toRight and (0 - L) or (wide - R)
  local dy = byTop and (0 - T) or (-high - B)
  for _, b in ipairs(fr.auraFrames) do
    if b.shown and b.laid and not b.isAuraAnchor then
      local l, r, _, _, it, ib = box(b)
      out[#out + 1] = l + dx; out[#out + 1] = r + dx
      out[#out + 1] = -(it + dy); out[#out + 1] = -(ib + dy)   -- down from the room's top
    end
  end
  return out
end
local A = {}
A_ = A
local BLIZZ_ICON = 22
local fitBuffs
local wraps, rooms, wrapping = {}, {}, false
'''

TAIL = r'''
local placeholder = FIT.Placeholder
function skin(b)
  if b.__mui or b.isAuraAnchor then return end
  b.__mui = true
''' + SKIN + r'''
end
''' + WRAP + PUT + r'''
FIT_ = FIT
function fit() fitBuffs() end
function skinAll(fr) for _, b in ipairs(fr.auraFrames) do skin(b) end end
-- the game changes what is on you: the first k buttons carry an aura, its
-- own layout runs, and then our refresh (the skin, then the plan)
function auras(fr, k)
  local i = 0
  for _, b in ipairs(fr.auraFrames) do
    if not b.isAuraAnchor then
      i = i + 1
      b.shown, b.hasValidInfo = i <= k, i <= k
    end
  end
  fr:UpdateGridLayout()
  skinAll(fr)
  fitBuffs()
end
function setWrap(fr, k) wraps[fr] = k end
'''

# (0.1.862) the real seat, reseat and alignNow, on frames that stand on a
# screen: a frame's pinned corner is where its icons start (the corner it
# fills from), a button's edges are asked the way the game is asked
SEATING = r'''
UIParent = { GetEffectiveScale = function() return 1 end }
QUEUE = {}
C_Timer = { After = function(t, fn) QUEUE[#QUEUE + 1] = fn end }
function date() return "12:00:00" end
ns.commands = {}
function ns:Print(s) SAID = s end
local targets, alignSoon, alignNow
''' + SEATS + ALIGN + r'''
function onScreen(fr, name)
  fr.name, fr.sets = name, 0
  function fr:GetName() return self.name end
  function fr:ClearAllPoints() self.pt = nil end
  function fr:SetPoint(p, rel, rp, x, y) self.pt = { p, x, y }; self.sets = self.sets + 1 end
  function fr:SetClampedToScreen() end
  for _, b in ipairs(fr.auraFrames) do
    function b:GetEffectiveScale() return self.scale end
    local function edge(i)
      return function(self)
        if not (self.laid and fr.pt) then return nil end
        local l, r, t, bt = box(self)
        local v = ({ l + fr.pt[2], r + fr.pt[2], t + fr.pt[3], bt + fr.pt[3] })[i]
        return v / self.scale
      end
    end
    b.GetLeft, b.GetRight, b.GetTop, b.GetBottom = edge(1), edge(2), edge(3), edge(4)
  end
  -- the hook wrapTo puts on the game's layout: stood again after each one
  local lay = fr.UpdateGridLayout
  function fr:UpdateGridLayout() lay(self); if targets[self] then pcall(alignNow, self) end end
end
local function corner(fr)
  local c = fr.AuraContainer
  return (c.addIconsToTop and "BOTTOM" or "TOP") .. (c.addIconsToRight and "LEFT" or "RIGHT")
end
function seatOver(fr, cx, y)
  seat(fr, corner(fr), UIParent, "BOTTOMLEFT", cx, y)
  targets[fr] = { cx = cx, bottom = y }
  alignNow(fr)
end
function seatRoom(fr, x0, x1, top, bottom)
  seat(fr, corner(fr), UIParent, "BOTTOMLEFT", x0, top or bottom)
  targets[fr] = { x0 = x0, x1 = x1, top = top, bottom = bottom }
  alignNow(fr)
end
-- the icons showing, on the screen: l, r, top, bottom, ...
function shownAt(fr)
  local out = {}
  for _, b in ipairs(fr.auraFrames) do
    if b.shown and b.laid and not b.isAuraAnchor then
      local l, r, _, _, it, ib = box(b)
      out[#out + 1] = l + fr.pt[2]; out[#out + 1] = r + fr.pt[2]
      out[#out + 1] = it + fr.pt[3]; out[#out + 1] = ib + fr.pt[3]
    end
  end
  return out
end
A.db = {}
ORB_OK, SEATED = true, 0
function A:SeatBlizzard()
  SEATED = SEATED + 1
  self.auraRoom = PANEL_UP and {} or nil
  self.debuffsOut = (PANEL_UP and ORB_OK and self.db.debuffPlace ~= "panel") and true or false
end
PANEL_UP = true
''' + CMD + r'''
function orb(l, r, t, sc, shown)
  local o = { l = l, r = r, t = t, sc = sc, shown = shown ~= false }
  function o:IsShown() return self.shown end
  function o:GetLeft() return self.l end
  function o:GetRight() return self.r end
  function o:GetTop() return self.t end
  function o:GetEffectiveScale() return self.sc end
  return o
end
'''


def game(room=True, bTop=False, bRight=True, dTop=True, dRight=False, pad=5):
    lua = L.LuaRuntime()
    lua.execute(HEAD.replace('\nlocal function box(b)', '\nfunction box(b)') + PLAN + TAIL + SEATING)
    g = lua.globals()
    g.BuffFrame = g.newFrame(32, 0, False, bTop, bRight)
    g.DebuffFrame = g.newFrame(16, 6, True, dTop, dRight)
    g.BuffFrame.AuraContainer.iconPadding = pad
    g.DebuffFrame.AuraContainer.iconPadding = pad
    if room:
        g.A_.auraRoom = lua.eval('{ w = 167, h = 72 }')
    return lua, g


W, H = 167.0, 72.0


def icons(g, fr, by_top):
    t = g.stand(fr, by_top, W, H)
    v = [t[i] for i in range(1, len(t) + 1)]
    return [tuple(v[i:i + 4]) for i in range(0, len(v), 4)]


def overlap(a, b):
    """how far two icons (l, r, top, bottom; down is positive) run into each other"""
    x = min(a[1], b[1]) - max(a[0], b[0])
    y = min(a[3], b[3]) - max(a[2], b[2])
    return min(x, y) if x > 0.01 and y > 0.01 else 0.0


def worst(g):
    bs, ds = icons(g, g.BuffFrame, True), icons(g, g.DebuffFrame, False)
    w = 0.0
    for a in bs:
        for b in ds:
            w = max(w, overlap(a, b))
    for group in (bs, ds):
        for i, a in enumerate(group):
            for b in group[i + 1:]:
                w = max(w, overlap(a, b))
    return w, bs, ds


def inside(group):
    return all(l >= -0.05 and r <= W + 0.05 and t >= -0.05 and b <= H + 0.05 for (l, r, t, b) in group)


# ── 1. the plan's numbers ─────────────────────────────────────────────────
lua, g = game()
F = g.FIT_
check('three rows: icons of 21.6', abs(F.Size(72, 3, 5) - 21.6) < 1e-6, F.Size(72, 3, 5))
check('four rows: icons of 16', abs(F.Size(72, 4, 5) - 16) < 1e-6, F.Size(72, 4, 5))
check('five rows: icons of 12.7', abs(F.Size(72, 5, 5) - 72 * 30 / 170.0) < 1e-6, F.Size(72, 5, 5))
check('an icon is never larger than 22', F.Size(200, 3, 5) == 22, F.Size(200, 3, 5))
check('six of 21.6 to a row of 167', F.Per(167, 21.6, 5) == 6, F.Per(167, 21.6, 5))
check('nine of 16 to a row', F.Per(167, 16, 5) == 9, F.Per(167, 16, 5))
check('eleven of 12.7 to a row', F.Per(167, 72 * 30 / 170.0, 5) == 11, F.Per(167, 72 * 30 / 170.0, 5))
check('a row that fits to the hair is taken (seven of 22 in 172.0)', F.Per(22 + 6 * 22 * 35 / 30.0, 22, 5) == 7)
check('never fewer than three to a row', F.Per(20, 22, 5) == 3, F.Per(20, 22, 5))
check('a row is kept for debuffs with none on you', F.Need(12, 0, 6) == 3, F.Need(12, 0, 6))
check('seven debuffs want two rows of six', F.Need(0, 7, 6) == 2, F.Need(0, 7, 6))
check('no buffs want no row', F.Need(0, 3, 6) == 1, F.Need(0, 3, 6))
check('twelve buffs and a debuff: three rows of six', tuple(F.Plan(12, 1, 167, 72, 5))[0:4:2] == (3, 6), tuple(F.Plan(12, 1, 167, 72, 5)))
check('thirteen buffs: four rows of nine', tuple(F.Plan(13, 0, 167, 72, 5))[0:4:2] == (4, 9), tuple(F.Plan(13, 0, 167, 72, 5)))
check('twelve buffs and seven debuffs: four rows', F.Plan(12, 7, 167, 72, 5)[0] == 4, F.Plan(12, 7, 167, 72, 5)[0])
check('twenty-eight buffs: five rows of eleven', tuple(F.Plan(28, 0, 167, 72, 5))[0:4:2] == (5, 11), tuple(F.Plan(28, 0, 167, 72, 5)))
check('the most the game shows has a place (32 and 16)', F.Plan(32, 16, 167, 72, 5)[3] is True, tuple(F.Plan(32, 16, 167, 72, 5)))
check('a room too small says so', F.Plan(32, 16, 60, 72, 5)[3] is False, tuple(F.Plan(32, 16, 60, 72, 5)))
check('... and still plans the most rows', F.Plan(32, 16, 60, 72, 5)[0] == 5)
# larger icons come back with room to spare only
check('from four rows, twelve buffs stay at four', F.Pick(4, 12, 0, 167, 72, 5)[0] == 4, F.Pick(4, 12, 0, 167, 72, 5)[0])
check('... eleven too', F.Pick(4, 11, 0, 167, 72, 5)[0] == 4)
check('... ten go back to three', F.Pick(4, 10, 0, 167, 72, 5)[0] == 3, F.Pick(4, 10, 0, 167, 72, 5)[0])
check('... and the size kept is the four rows\' own', abs(F.Pick(4, 12, 0, 167, 72, 5)[1] - 16) < 1e-6 and F.Pick(4, 12, 0, 167, 72, 5)[2] == 9)
check('from five rows, twenty-six stay, twenty-five go to four', F.Pick(5, 26, 0, 167, 72, 5)[0] == 5 and F.Pick(5, 25, 0, 167, 72, 5)[0] == 4,
      (F.Pick(5, 26, 0, 167, 72, 5)[0], F.Pick(5, 25, 0, 167, 72, 5)[0]))
check('from five rows straight to three', F.Pick(5, 4, 0, 167, 72, 5)[0] == 3)
check('more rows are taken at once', F.Pick(3, 13, 0, 167, 72, 5)[0] == 4)
check('with nothing planned yet: the plan', F.Pick(None, 12, 1, 167, 72, 5)[0] == 3)
check('a plan that fails says so through the pick too',F.Pick(4, 30, 16, 60, 72, 5)[3] is False)

# ── 2. the report: the game's own layout, nothing planned ─────────────────
lua, g = game(room=False)
g.BuffFrame.AuraContainer.iconStride = 6    # (what the measured wrap of before gave: six to a row)
g.DebuffFrame.AuraContainer.iconStride = 6
g.auras(g.BuffFrame, 12)
g.auras(g.DebuffFrame, 1)
w, bs, ds = worst(g)
check('as reported: twelve buffs and a debuff run into each other', w > 4, w)
check('... two rows of six buffs', len(bs) == 12 and len(set(round(i[2], 2) for i in bs)) == 2)
check('... 33 from row to row', abs(sorted(set(round(i[2], 3) for i in bs))[1] - 33) < 0.01, sorted(set(round(i[2], 3) for i in bs)))
check('... the debuff\'s icon starts 50 down', abs(ds[0][2] - 50) < 0.01, ds[0][2])
check('... buttons left as the game makes them', g.BuffFrame.auraFrames[1].h == 40 and abs(g.BuffFrame.auraFrames[1].scale - 22 / 30.0) < 1e-6)

# ── 3. the same, planned ──────────────────────────────────────────────────
lua, g = game()
g.auras(g.BuffFrame, 12)
g.auras(g.DebuffFrame, 1)
w, bs, ds = worst(g)
check('planned: nothing runs into anything', w == 0, w)
check('planned: the buffs are inside the room', inside(bs), bs)
check('planned: the debuff is inside the room', inside(ds), ds)
tops = sorted(set(round(i[2], 3) for i in bs))
check('planned: buff rows 25.2 apart from the top', len(tops) == 2 and abs(tops[0]) < 0.01 and abs(tops[1] - 25.2) < 0.01, tops)
check('planned: the debuff stands on the floor', abs(ds[0][3] - 72) < 0.01, ds[0])
check('planned: as far from the buffs as they are from each other',
      abs((ds[0][2] - max(i[3] for i in bs)) - (tops[1] - 21.6)) < 0.01, (ds[0][2], max(i[3] for i in bs)))
check('planned: icons of 21.6', abs((bs[0][1] - bs[0][0]) - 21.6) < 0.01 and abs((ds[0][3] - ds[0][2]) - 21.6) < 0.01)
check('planned: six to a row in both frames', g.BuffFrame.AuraContainer.iconStride == 6 and g.DebuffFrame.AuraContainer.iconStride == 6)
check('planned: the buffs start at the room\'s left', abs(min(i[0] for i in bs)) < 0.01)
check('planned: the debuff at its right', abs(ds[0][1] - W) < 0.01, ds[0])
check('planned: a button is square', g.BuffFrame.auraFrames[1].h == 30 and g.DebuffFrame.auraFrames[1].h == 30)
check('planned: a private place is left as it is', g.DebuffFrame.auraFrames[17].h == 40 and g.DebuffFrame.auraFrames[17].__muiSize is None)
check('planned: a private place is not counted', g.FIT_.Count(g.DebuffFrame) == 1, g.FIT_.Count(g.DebuffFrame))
rec = g.MinimalUIDB.auraroom
check('on record: one line for the plan', rec is not None and len(rec) == 1 and '3 rows of 6 at 21.6' in rec[1], rec and list(rec.values()))
check('on record: the room and what was on you', rec is not None and 'room 167 by 72' in rec[1] and 'with 12 buffs and 0 debuffs' in rec[1], rec and rec[1])
# nothing changes: nothing is laid out again, nothing written
lb, ld = g.BuffFrame.layouts, g.DebuffFrame.layouts
g.fit(); g.fit()
check('a look with nothing changed lays nothing out', (g.BuffFrame.layouts, g.DebuffFrame.layouts) == (lb, ld), (g.BuffFrame.layouts, lb, g.DebuffFrame.layouts, ld))
check('... and writes nothing', len(g.MinimalUIDB.auraroom) == 1)

# ── 4. every count the game can show ──────────────────────────────────────
bad, out, unfit = [], [], []
for nb in range(0, 33):
    lua, g = game()
    for nd in (0, 1, 2, 6, 7, 9, 10, 11, 12, 16):
        g.auras(g.BuffFrame, nb)
        g.auras(g.DebuffFrame, nd)
        g.auras(g.BuffFrame, nb)
        w, bs, ds = worst(g)
        if w > 0:
            bad.append((nb, nd, round(w, 2)))
        if not (inside(bs) and inside(ds)):
            out.append((nb, nd))
        if len(bs) != nb or len(ds) != nd:
            unfit.append((nb, nd, len(bs), len(ds)))
check('0 to 32 buffs with 0 to 16 debuffs: nothing runs into anything', not bad, bad[:6])
check('... everything inside the room', not out, out[:6])
check('... every aura drawn', not unfit, unfit[:6])
# falling: the same must hold while the larger icons are held back
bad = []
lua, g = game()
for nb in list(range(32, -1, -1)):
    g.auras(g.BuffFrame, nb)
    g.auras(g.DebuffFrame, 3)
    w, bs, ds = worst(g)
    if w > 0 or not (inside(bs) and inside(ds)):
        bad.append((nb, round(w, 2)))
check('buffs falling off one by one: never a clash, never outside', not bad, bad[:6])
check('... and three rows again at the end', g.A_.fitRows == 3, g.A_.fitRows)
for i in range(7):
    g.auras(g.BuffFrame, 13)
    g.auras(g.BuffFrame, 10)
rec = g.MinimalUIDB.auraroom
check('on record: eight lines at most, the newest kept', len(rec) == 8 and 'with 10 buffs' in rec[8] and 'with 13 buffs' in rec[7], (len(rec), rec[len(rec)]))

# ── 5. the steps, on the frames ───────────────────────────────────────────
lua, g = game()
g.auras(g.BuffFrame, 12); g.auras(g.DebuffFrame, 0)
check('twelve buffs: three rows', g.A_.fitRows == 3)
g.auras(g.BuffFrame, 13)
w, bs, ds = worst(g)
check('a thirteenth buff: four rows of nine at 16', g.A_.fitRows == 4 and g.BuffFrame.AuraContainer.iconStride == 9 and abs((bs[0][1] - bs[0][0]) - 16) < 0.01,
      (g.A_.fitRows, g.BuffFrame.AuraContainer.iconStride))
check('... the debuff frame follows with none on you', g.DebuffFrame.AuraContainer.iconStride == 9 and g.DebuffFrame.auraFrames[1].__muiSize == g.A_.fitSize)
g.auras(g.DebuffFrame, 1)
w, bs, ds = worst(g)
check('... a debuff landing is of that size and on the floor', abs((ds[0][1] - ds[0][0]) - 16) < 0.01 and abs(ds[0][3] - 72) < 0.01 and w == 0, ds)
g.auras(g.BuffFrame, 12)
check('back to twelve: still four rows', g.A_.fitRows == 4)
g.auras(g.BuffFrame, 10)
w, bs, ds = worst(g)
check('ten: three rows again, at 21.6', g.A_.fitRows == 3 and abs((bs[0][1] - bs[0][0]) - 21.6) < 0.01 and abs((ds[0][1] - ds[0][0]) - 21.6) < 0.01)
g.auras(g.DebuffFrame, 7)
w, bs, ds = worst(g)
check('a seventh debuff: four rows, the buffs made smaller with them', g.A_.fitRows == 4 and w == 0 and abs((bs[0][1] - bs[0][0]) - 16) < 0.01, (g.A_.fitRows, w))
g.auras(g.BuffFrame, 30); g.auras(g.DebuffFrame, 12)
w, bs, ds = worst(g)
check('thirty buffs and twelve debuffs: five rows, two of them the debuffs\'',
      g.A_.fitRows == 5 and w == 0 and len(set(round(i[2], 2) for i in ds)) == 2 and len(set(round(i[2], 2) for i in bs)) == 3, (g.A_.fitRows, w))
g.combat = True
g.auras(g.BuffFrame, 8); g.auras(g.DebuffFrame, 2)
w, bs, ds = worst(g)
check('in a fight: three rows, no clash', g.A_.fitRows == 3 and w == 0, (g.A_.fitRows, w))
check('in a fight: the record says so', 'in a fight' in g.MinimalUIDB.auraroom[len(g.MinimalUIDB.auraroom)], list(g.MinimalUIDB.auraroom.values())[-1])
g.combat = False

# ── 6. whichever way the two frames fill ──────────────────────────────────
bad = []
for bTop in (False, True):
    for bRight in (False, True):
        for dTop in (False, True):
            for dRight in (False, True):
                for nb, nd in ((12, 1), (12, 6), (7, 3), (27, 9), (32, 16), (5, 0)):
                    lua, g = game(bTop=bTop, bRight=bRight, dTop=dTop, dRight=dRight)
                    g.auras(g.BuffFrame, nb); g.auras(g.DebuffFrame, nd); g.auras(g.BuffFrame, nb)
                    w, bs, ds = worst(g)
                    # (buffs filling upward stand on their own block's top all the same: alignNow)
                    if w > 0 or not (inside(bs) and inside(ds)):
                        bad.append((bTop, bRight, dTop, dRight, nb, nd, round(w, 2)))
check('filling up or down, left or right: no clash, nothing outside', not bad, bad[:4])

# ── 7. the hooks on a button ──────────────────────────────────────────────
lua, g = game()
b = g.BuffFrame.auraFrames[1]
g.skin(b)
check('unplanned: the scale of a 22 icon', abs(b.scale - 22 / 30.0) < 1e-6, b.scale)
b.SetSize(b, 30, 40)
check('unplanned: the game\'s height is left', b.h == 40, b.h)
b.__muiSize, b.__muiSquare = 16, True
b.SetScale(b, 1)
check('planned: the game\'s scale is answered with ours', abs(b.scale - 16 / 30.0) < 1e-6, b.scale)
b.SetSize(b, 30, 40)
check('planned: the game\'s height is made the width', b.h == 30 and b.w == 30, (b.w, b.h))
b.SetSize(b, 60, 30)
check('planned: a button wider than tall is left (the upright layout)', (b.w, b.h) == (60, 30), (b.w, b.h))
b.heights = 0
F = g.FIT_
F.Square(b, g.SECRET, 40)
F.Square(b, 30, g.SECRET)
F.Square(b, None, 40)
check('a size that can\'t be read changes nothing', b.heights == 0, b.heights)
F.Square(b, 30, 30)
check('a square button is not set again', b.heights == 0, b.heights)

# a button skinned after the plan was made follows at the next look
lua, g = game()
fr = g.BuffFrame
for i, b in enumerate(fr.auraFrames.values()):
    if i < 4:
        b.shown = True; b.hasValidInfo = True
fr.UpdateGridLayout(fr)
g.fit()
check('before the skin: told the size, nothing to follow yet', fr.auraFrames[1].__muiSize is not None and fr.auraFrames[1].h == 40, fr.auraFrames[1].h)
lay = fr.layouts
g.skinAll(fr)
g.fit()
check('after the skin: laid out once more, square and to size',
      fr.layouts == lay + 1 and fr.auraFrames[1].h == 30 and abs(fr.auraFrames[1].scale - 21.6 / 30) < 1e-6, (fr.layouts, lay, fr.auraFrames[1].h))
g.fit()
check('... and only once', fr.layouts == lay + 1, fr.layouts - lay)

# a row length measured before the plan (wrapTo's) gives way to the plan's
g.setWrap(fr, 7)
fr.AuraContainer.iconStride = 7
lay = fr.layouts
g.fit()
check('a row length from elsewhere is put right, with a layout', fr.AuraContainer.iconStride == 6 and fr.layouts == lay + 1, (fr.AuraContainer.iconStride, fr.layouts - lay))

# a protected frame is left alone
lua, g = game()
g.DebuffFrame.protected = True
g.auras(g.BuffFrame, 13); g.auras(g.DebuffFrame, 2)
check('a protected frame: nothing of ours on it', g.DebuffFrame.AuraContainer.iconStride == 12 and g.DebuffFrame.auraFrames[1].__muiSize is None,
      (g.DebuffFrame.AuraContainer.iconStride, g.DebuffFrame.auraFrames[1].__muiSize))
check('... the other frame is planned', g.BuffFrame.AuraContainer.iconStride == 9)

# out of the room again: as the game has it
lua, g = game()
g.auras(g.BuffFrame, 14); g.auras(g.DebuffFrame, 1)
F = g.FIT_
ch = F.Dress(g.BuffFrame, None)
b = g.BuffFrame.auraFrames[1]
check('undressed: the scale is the plain one at once, before any layout', abs(b.scale - 22 / 30.0) < 1e-6, b.scale)
g.BuffFrame.UpdateGridLayout(g.BuffFrame)
check('undressed: a layout is asked for', ch is True)
check('undressed: 22 and 30 by 40 again', abs(b.scale - 22 / 30.0) < 1e-6 and b.h == 40 and b.__muiSize is None and b.__muiSquare is None, (b.scale, b.h))
check('undressed twice: nothing to do', F.Dress(g.BuffFrame, None) is False)
check('a frame with no buttons yet: nothing, no error', F.Dress(lua.eval('{}'), 16) is False and F.Count(lua.eval('{}')) == 0 and F.Count(None) == 0)

# another padding is the game's to give
lua, g = game(pad=3)
g.auras(g.BuffFrame, 12); g.auras(g.DebuffFrame, 2)
w, bs, ds = worst(g)
check('with the game\'s padding at 3: icons of 22, no clash, inside', w == 0 and inside(bs) and inside(ds) and abs((bs[0][1] - bs[0][0]) - 22) < 0.01, (w, bs[0]))

# ── 9. the debuffs out of the panel, over the health orb (0.1.862) ─────────
lua, g = game()
F = g.FIT_
check('out: no row is kept for debuffs', F.Need(12, 0, 6, 0) == 2 and F.Need(0, 0, 6, 0) == 0, (F.Need(12, 0, 6, 0), F.Need(0, 0, 6, 0)))
check('in: a row is still kept when none is said', F.Need(12, 0, 6) == 3 and F.Need(12, 0, 6, 1) == 3)
check('out: eighteen buffs in three rows of six', tuple(F.Plan(18, 0, 167, 72, 5, 0))[0:4:2] == (3, 6), tuple(F.Plan(18, 0, 167, 72, 5, 0)))
check('in: eighteen buffs want four', F.Plan(18, 0, 167, 72, 5)[0] == 4)
check('out: nineteen go to four rows of nine', tuple(F.Plan(19, 0, 167, 72, 5, 0))[0:4:2] == (4, 9), tuple(F.Plan(19, 0, 167, 72, 5, 0)))
check('out: the most the game shows fits in four rows', F.Plan(32, 0, 167, 72, 5, 0)[0] == 4 and F.Plan(32, 0, 167, 72, 5, 0)[3] is True)
check('out: from four rows, sixteen go back to three, seventeen stay', F.Pick(4, 16, 0, 167, 72, 5, 0)[0] == 3 and F.Pick(4, 17, 0, 167, 72, 5, 0)[0] == 4,
      (F.Pick(4, 16, 0, 167, 72, 5, 0)[0], F.Pick(4, 17, 0, 167, 72, 5, 0)[0]))
check('out: icons of 28, six to a row, ten over the orb', (F.OUT, F.OUT_PER, F.OUT_GAP) == (28, 6, 10), (F.OUT, F.OUT_PER, F.OUT_GAP))

# where: the orb's middle and a line over its top, in the screen's units
dome = lua.eval('{}')
o = g.orb(300, 420, 130, 1)
check('over the orb: its middle, ten over its top', tuple(F.Over(None, o, 1, dome)) == (360, 140), tuple(F.Over(None, o, 1, dome) or ()))
check('... said as "orb" too', tuple(F.Over('orb', o, 1, dome)) == (360, 140))
o2 = g.orb(300, 420, 130, 0.8)
r = F.Over(None, o2, 0.64, dome)
check('... an orb of another scale, in the screen\'s units', abs(r[0] - 450) < 1e-6 and abs(r[1] - 172.5) < 1e-6, tuple(r))
check('"panel" keeps them in the panel', F.Over('panel', o, 1, dome) is None)
check('no orb: the panel', F.Over(None, None, 1, dome) is None)
check('an orb not showing: the panel', F.Over(None, g.orb(300, 420, 130, 1, False), 1, dome) is None)
check('no dome (the cast bar stands over the orb then): the panel', F.Over(None, o, 1, None) is None)
check('an orb not yet placed: the panel', F.Over(None, g.orb(None, 420, 130, 1), 1, dome) is None and F.Over(None, g.orb(300, 420, None, 1), 1, dome) is None)
check('a place that can\'t be read: the panel', F.Over(None, g.orb(g.SECRET, 420, 130, 1), 1, dome) is None
      and F.Over(None, g.orb(300, g.SECRET, 130, 1), 1, dome) is None and F.Over(None, g.orb(300, 420, g.SECRET, 1), 1, dome) is None
      and F.Over(None, g.orb(300, 420, 130, g.SECRET), 1, dome) is None and F.Over(None, o, g.SECRET, dome) is None)
check('a screen with no scale: the panel', F.Over(None, o, 0, dome) is None and F.Over(None, o, None, dome) is None)
check('an orb that raises: the panel, no error', F.Over(None, lua.eval('{ IsShown = function() error("no") end }'), 1, dome) is None)

# the plan with the debuffs out
lua, g = game()
g.A_.debuffsOut = True
g.auras(g.BuffFrame, 18); g.auras(g.DebuffFrame, 5)
b1, d1 = g.BuffFrame.auraFrames[1], g.DebuffFrame.auraFrames[1]
check('out: eighteen buffs and five debuffs: three rows of six', g.A_.fitRows == 3 and g.BuffFrame.AuraContainer.iconStride == 6, (g.A_.fitRows, g.BuffFrame.AuraContainer.iconStride))
check('out: the buffs at 21.6', abs(b1.scale - 21.6 / 30) < 1e-6, b1.scale)
check('out: a debuff is 28 and square', d1.__muiSize == 28 and abs(d1.scale - 28 / 30.0) < 1e-6 and d1.h == 30, (d1.__muiSize, d1.scale, d1.h))
check('out: six debuffs to a row', g.DebuffFrame.AuraContainer.iconStride == 6)
check('out: a private place is still left as it is', g.DebuffFrame.auraFrames[17].h == 40 and g.DebuffFrame.auraFrames[17].__muiSize is None)
rec = g.MinimalUIDB.auraroom
check('out: the record says where the debuffs are', 'with 18 buffs and the debuffs over the health orb' in rec[len(rec)], rec[len(rec)])
bs = icons(g, g.BuffFrame, True)
check('out: the buffs use the whole room', inside(bs) and len(set(round(i[2], 2) for i in bs)) == 3 and abs(max(i[3] for i in bs) - 72) < 0.01, max(i[3] for i in bs))
nrec = len(rec)
g.auras(g.DebuffFrame, 13)
check('out: thirteen debuffs change nothing for the buffs', g.A_.fitRows == 3 and abs(b1.scale - 21.6 / 30) < 1e-6 and len(g.MinimalUIDB.auraroom) == nrec, g.A_.fitRows)
g.auras(g.BuffFrame, 19)
check('out: a nineteenth buff: four rows of nine, the debuffs as they were',
      g.A_.fitRows == 4 and g.BuffFrame.AuraContainer.iconStride == 9 and g.DebuffFrame.AuraContainer.iconStride == 6 and d1.__muiSize == 28,
      (g.A_.fitRows, g.DebuffFrame.AuraContainer.iconStride, d1.__muiSize))
g.auras(g.BuffFrame, 32)
bs = icons(g, g.BuffFrame, True)
check('out: thirty-two buffs: four rows, inside the room', g.A_.fitRows == 4 and inside(bs) and len(bs) == 32, g.A_.fitRows)
# back in the panel, and out again
g.auras(g.BuffFrame, 12); g.auras(g.BuffFrame, 9); g.auras(g.DebuffFrame, 2)
check('out: twelve then nine buffs: three rows again', g.A_.fitRows == 3)
nrec = len(g.MinimalUIDB.auraroom)
g.A_.debuffsOut = False
g.fit()
w, bs, ds = worst(g)
check('moved back in: the debuffs take the plan\'s size and a row', d1.__muiSize == g.A_.fitSize and abs(d1.scale - 21.6 / 30) < 1e-6 and w == 0 and inside(ds), (d1.__muiSize, w))
check('... and that is a line on record', len(g.MinimalUIDB.auraroom) == nrec + 1 and 'and 2 debuffs' in g.MinimalUIDB.auraroom[nrec + 1], list(g.MinimalUIDB.auraroom.values())[-1])
g.A_.debuffsOut = True
g.fit()
check('moved out again: 28, six to a row, and on record', d1.__muiSize == 28 and g.DebuffFrame.AuraContainer.iconStride == 6 and len(g.MinimalUIDB.auraroom) == nrec + 2)

# stood over the orb by the real seat and alignNow: 1 to 16 debuffs, each way of filling
CX, LINE = 360.0, 140.0
bad, sizes, rows, clash = [], [], [], []
for dTop in (False, True):
    for dRight in (False, True):
        lua, g = game(dTop=dTop, dRight=dRight)
        g.A_.debuffsOut = True
        g.onScreen(g.BuffFrame, 'BuffFrame'); g.onScreen(g.DebuffFrame, 'DebuffFrame')
        g.auras(g.BuffFrame, 12); g.auras(g.DebuffFrame, 1)
        g.seatRoom(g.BuffFrame, 100, 267, 172, None)
        g.seatOver(g.DebuffFrame, CX, LINE)
        for nd in list(range(1, 17)) + [3, 1]:
            g.auras(g.DebuffFrame, nd)
            t = g.shownAt(g.DebuffFrame)
            v = [t[i] for i in range(1, len(t) + 1)]
            ic = [tuple(v[i:i + 4]) for i in range(0, len(v), 4)]
            L_, R_ = min(i[0] for i in ic), max(i[1] for i in ic)
            if abs((L_ + R_) / 2 - CX) > 0.5 or abs(min(i[3] for i in ic) - LINE) > 0.5 or len(ic) != nd:
                bad.append((dTop, dRight, nd, round((L_ + R_) / 2, 2), round(min(i[3] for i in ic), 2)))
            if any(abs((i[1] - i[0]) - 28) > 0.01 or abs((i[2] - i[3]) - 28) > 0.01 for i in ic):
                sizes.append((dTop, dRight, nd))
            if len(set(round(i[2], 1) for i in ic)) != -(-nd // 6):
                rows.append((dTop, dRight, nd, len(set(round(i[2], 1) for i in ic))))
            for i, a in enumerate(ic):
                for b in ic[i + 1:]:
                    if min(a[1], b[1]) - max(a[0], b[0]) > 0.01 and min(a[2], b[2]) - max(a[3], b[3]) > 0.01:
                        clash.append((dTop, dRight, nd))
check('over the orb: the block\'s middle on the orb\'s and its foot on the line, 1 to 16 debuffs, every way of filling', not bad, bad[:5])
check('... every icon 28 by 28 on the screen', not sizes, sizes[:5])
check('... six to a row', not rows, rows[:5])
check('... none over another', not clash, clash[:5])
lua, g = game()
g.A_.debuffsOut = True
g.onScreen(g.BuffFrame, 'BuffFrame'); g.onScreen(g.DebuffFrame, 'DebuffFrame')
g.auras(g.BuffFrame, 12); g.auras(g.DebuffFrame, 2)
g.seatRoom(g.BuffFrame, 100, 267, 172, None)
g.seatOver(g.DebuffFrame, CX, LINE)
t = g.shownAt(g.BuffFrame)
v = [t[i] for i in range(1, len(t) + 1)]
check('the buffs still stand in their room by its left and top', abs(min(v[0::4]) - 100) < 0.5 and abs(max(v[2::4]) - 172) < 0.5 and max(v[1::4]) <= 267.5, (min(v[0::4]), max(v[2::4])))
sets = g.DebuffFrame.sets
g.auras(g.DebuffFrame, 2)
check('a look with nothing changed moves nothing', g.DebuffFrame.sets == sets, g.DebuffFrame.sets - sets)
g.auras(g.DebuffFrame, 3)
check('a third debuff: the frame is moved at that very layout', g.DebuffFrame.sets > sets and len(g.QUEUE) == 0 or g.DebuffFrame.sets > sets, g.DebuffFrame.sets - sets)
check('where the frames were moved is on record', g.MinimalUIDB.buffalign is not None and g.MinimalUIDB.buffalign['DebuffFrame'] is not None)

# ── 10. the cure pill stands where the debuffs would (0.1.899) ────────────
# Seen: one debuff over the orb with the pill lying across its right half.
PILL = r'''
function pill(l, r, t, b, sc)
  local p = { l = l, r = r, t = t, b = b, sc = sc or 1 }
  function p:GetEffectiveScale() return self.sc end
  function p:GetLeft() return self.l end
  function p:GetRight() return self.r end
  function p:GetTop() return self.t end
  function p:GetBottom() return self.b end
  return p
end
'''


def stood(g, nd=None):
    if nd is not None:
        g.auras(g.DebuffFrame, nd)
    t = g.shownAt(g.DebuffFrame)
    v = [t[i] for i in range(1, len(t) + 1)]
    ic = [tuple(v[i:i + 4]) for i in range(0, len(v), 4)]
    return ic, min(i[0] for i in ic), max(i[1] for i in ic), max(i[2] for i in ic), min(i[3] for i in ic)


def over(p=None, dTop=True, dRight=False, nd=1):
    lua, g2 = game(dTop=dTop, dRight=dRight)
    lua.execute(PILL)
    g2.A_.debuffsOut = True
    g2.onScreen(g2.BuffFrame, 'BuffFrame'); g2.onScreen(g2.DebuffFrame, 'DebuffFrame')
    g2.auras(g2.BuffFrame, 12); g2.auras(g2.DebuffFrame, nd)
    if p is not None:
        g2.MeniscusQuickCure = g2.pill(*p)
    g2.seatRoom(g2.BuffFrame, 100, 267, 172, None)
    g2.seatOver(g2.DebuffFrame, CX, LINE)
    return lua, g2


# the picture: the pill's left end 6.5 right of the orb's middle, level with the first row
SEEN = (CX + 6.5, CX + 176.5, LINE + 24, LINE + 2)   # left, right, top, bottom
lua, g = over(None)
ic, L_, R_, T_, B_ = stood(g)
check('pill: with no cure pill the debuffs stand on the orb\'s middle as before', abs((L_ + R_) / 2 - CX) < 0.5 and abs(B_ - LINE) < 0.5, (L_, R_))
check('... and the record says there is none', 'no cure pill' in str(g.MinimalUIDB.debuffpill), g.MinimalUIDB.debuffpill)
check('pill: the report, as 0.1.862 stood it: the one debuff\'s right half lies under the pill', R_ > SEEN[0] and L_ < SEEN[0], (L_, R_, SEEN[0]))
bad, lines, rows, under = [], [], [], []
for dTop in (False, True):
    for dRight in (False, True):
        lua, g = over(SEEN, dTop, dRight)
        for nd in list(range(1, 17)) + [3, 1]:
            ic, L_, R_, T_, B_ = stood(g, nd)
            if abs(R_ - (SEEN[0] - 4)) > 0.5 or len(ic) != nd:
                bad.append((dTop, dRight, nd, round(R_, 2)))
            if abs(B_ - LINE) > 0.5:
                lines.append((dTop, dRight, nd, round(B_, 2)))
            if len(set(round(i[2], 1) for i in ic)) != -(-nd // 6):
                rows.append((dTop, dRight, nd))
            for i in ic:
                if min(i[1], SEEN[1]) - max(i[0], SEEN[0]) > 0.01 and min(i[2], SEEN[2]) - max(i[3], SEEN[3]) > 0.01:
                    under.append((dTop, dRight, nd))
check('pill: the block ends four short of the pill\'s left end, 1 to 16 debuffs, every way of filling', not bad, bad[:5])
check('... its foot still on the line over the orb', not lines, lines[:5])
check('... still six to a row', not rows, rows[:5])
check('... and no icon under the pill', not under, under[:5])
check('... on record, with the version', str(g.MinimalUIDB.debuffpill) == '0.1.test: the debuffs end short of the cure pill, to its left', g.MinimalUIDB.debuffpill)

# a pill that is not in the way leaves the middle alone
for what, p, nd, want in (
        ('above the one row', (CX + 6.5, CX + 176.5, LINE + 60, LINE + 38), 1, 'mid'),
        ('above the one row, level with the second', (CX + 6.5, CX + 176.5, LINE + 60, LINE + 38), 7, 'left'),
        ('under the line', (CX + 6.5, CX + 176.5, LINE - 6, LINE - 28), 6, 'mid'),
        ('well to the right of one debuff', (CX + 60, CX + 230, LINE + 24, LINE + 2), 1, 'mid'),
        ('well to the right of one, reached by six', (CX + 60, CX + 230, LINE + 24, LINE + 2), 6, 'left'),
        ('just clear: its left end four past the icon\'s right', (CX + 18, CX + 188, LINE + 24, LINE + 2), 1, 'mid'),
        ('a hair nearer than that', (CX + 17, CX + 187, LINE + 24, LINE + 2), 1, 'left'),
        ('just clear above: its foot four over the icon\'s top', (CX + 6.5, CX + 176.5, LINE + 54, LINE + 32), 1, 'mid'),
        ('a hair lower than that', (CX + 6.5, CX + 176.5, LINE + 53, LINE + 31), 1, 'left'),
        ('on the orb\'s other side', (CX - 176.5, CX - 6.5, LINE + 24, LINE + 2), 1, 'right'),
        ('on the other side, reached by six', (CX - 230, CX - 60, LINE + 24, LINE + 2), 6, 'right'),
        ('on the other side, clear of one', (CX - 230, CX - 60, LINE + 24, LINE + 2), 1, 'mid')):
    lua, g = over(p, nd=nd)
    ic, L_, R_, T_, B_ = stood(g)
    got = 'mid' if abs((L_ + R_) / 2 - CX) < 0.5 else ('left' if abs(R_ - (p[0] - 4)) < 0.5 else ('right' if abs(L_ - (p[1] + 4)) < 0.5 else '?'))
    check('pill %s: %s' % (what, {'mid': 'the middle is kept', 'left': 'the block ends short of it', 'right': 'the block begins past it'}[want]),
          got == want and abs(B_ - LINE) < 0.5 and len(ic) == nd, (got, round(L_, 1), round(R_, 1)))
    rec = str(g.MinimalUIDB.debuffpill)
    check('... and the record says so', {'mid': 'stands clear', 'left': 'to its left', 'right': 'to its right'}[want] in rec, rec)
lua, g = over((CX + 60, CX + 230, LINE + 24, LINE + 2))
check('... a pill standing clear is on record as that', 'stands clear' in str(g.MinimalUIDB.debuffpill), g.MinimalUIDB.debuffpill)
lua, g = over((CX - 176.5, CX - 6.5, LINE + 24, LINE + 2))
check('... one on the other side too', 'begin past the cure pill, to its right' in str(g.MinimalUIDB.debuffpill), g.MinimalUIDB.debuffpill)

# a pill in units of its own
lua, g = over(((CX + 6.5) * 2, (CX + 176.5) * 2, (LINE + 24) * 2, (LINE + 2) * 2, 0.5))
ic, L_, R_, T_, B_ = stood(g)
check('pill: one drawn at half scale is read in the screen\'s units', abs(R_ - (SEEN[0] - 4)) < 0.5, R_)

# a pill whose place can't be read
for what, edit in (('its left edge is not told', 'MeniscusQuickCure.l = nil'), ('its top is hidden', 'MeniscusQuickCure.t = SECRET'),
                   ('its scale is hidden', 'MeniscusQuickCure.sc = SECRET'), ('asking it raises', 'MeniscusQuickCure.GetRight = function() error("no") end')):
    lua, g = over(SEEN)
    lua.execute(edit)
    g.auras(g.DebuffFrame, 2)
    ic, L_, R_, T_, B_ = stood(g)
    check('pill, %s: the debuffs go back to the orb\'s middle, nothing raised' % what, abs((L_ + R_) / 2 - CX) < 0.5 and len(ic) == 2, (L_, R_))
    check('... and the record says it could not be read', 'could not be read' in str(g.MinimalUIDB.debuffpill), g.MinimalUIDB.debuffpill)

# the pill seated after the debuffs, or moved: told, and stood again
lua, g = over(None)
ic, L_, R_, T_, B_ = stood(g)
g.MeniscusQuickCure = g.pill(*SEEN)
sets = g.DebuffFrame.sets
g.A_.AlignDebuffs()
ic, L_, R_, T_, B_ = stood(g)
check('pill seated after the debuffs: told, they give way at once', abs(R_ - (SEEN[0] - 4)) < 0.5 and g.DebuffFrame.sets > sets, R_)
sets = g.DebuffFrame.sets
rec = g.MinimalUIDB.debuffpill
g.MinimalUIDB.debuffpill = 'kept'
g.A_.AlignDebuffs()
check('... told again with nothing moved: nothing is moved or written', g.DebuffFrame.sets == sets and g.MinimalUIDB.debuffpill == 'kept', g.DebuffFrame.sets - sets)
lua.execute('MeniscusQuickCure.l, MeniscusQuickCure.r = MeniscusQuickCure.l + 52, MeniscusQuickCure.r + 52')
g.A_.AlignDebuffs()
ic, L_, R_, T_, B_ = stood(g)
check('pill moved off: the debuffs go back to the middle, and the record follows', abs((L_ + R_) / 2 - CX) < 0.5 and 'stands clear' in str(g.MinimalUIDB.debuffpill),
      (L_, R_, g.MinimalUIDB.debuffpill))
lua.execute('targets_gone = true DebuffFrame = nil')
check('told with no debuff frame: nothing raised', lua.eval('pcall(A_.AlignDebuffs)') is True)
lua, g = game()
lua.execute(PILL)
g.onScreen(g.BuffFrame, 'BuffFrame'); g.onScreen(g.DebuffFrame, 'DebuffFrame')
g.auras(g.BuffFrame, 12); g.auras(g.DebuffFrame, 2)
g.MeniscusQuickCure = g.pill(100, 270, 80, 58)
g.seatRoom(g.BuffFrame, 100, 267, 172, None)
g.seatRoom(g.DebuffFrame, 100, 267, None, 60)
ic, L_, R_, T_, B_ = stood(g)
sets = g.DebuffFrame.sets
g.A_.AlignDebuffs()
check('debuffs in the panel are never moved for the pill', g.DebuffFrame.sets == sets and (abs(L_ - 100) < 0.5 or abs(R_ - 267) < 0.5) and g.MinimalUIDB.debuffpill is None,
      (L_, R_, g.MinimalUIDB.debuffpill))
UFSRC = io.open(os.path.join(ADDON, 'UnitFrames.lua'), encoding='utf-8').read()
check('the pill\'s seating tells the debuffs, every time it is seated',
      '    local function seatPill()\n        seatPillAt()\n        local Am = ns.modules.Auras\n        if Am and Am.AlignDebuffs then pcall(Am.AlignDebuffs) end\n    end\n' in UFSRC
      and UFSRC.count('seatPillAt()') == 2 and UFSRC.count('seatPill()') >= 5, (UFSRC.count('seatPillAt()'), UFSRC.count('seatPill()')))
check('the debuffs ask for the pill by the name it is made under', 'FIT.Pill(_G.MeniscusQuickCure, ui)' in SRC
      and 'CreateFrame("Button", "MeniscusQuickCure", UIParent, "SecureActionButtonTemplate")' in UFSRC)

# the command
lua, g = game()
g.A_.debuffsOut = True   # (as the last seating left it)
g.ns.commands.debuffs('')
check('/men debuffs: says where they are and how to change it', 'over the health orb' in g.SAID and '/men debuffs orb | panel' in g.SAID and g.SEATED == 0, g.SAID)
g.ns.commands.debuffs('panel')
check('/men debuffs panel: kept, seated again, said', g.A_.db.debuffPlace == 'panel' and g.SEATED == 1 and 'in the character panel' in g.SAID, (g.A_.db.debuffPlace, g.SAID))
g.ns.commands.debuffs(' orb')
check('/men debuffs orb: the setting is cleared, seated again', g.A_.db.debuffPlace is None and g.SEATED == 2 and 'over the health orb' in g.SAID, g.SAID)
g.ORB_OK = False
g.ns.commands.debuffs('orb')
check('... where the orb place can\'t be had it says so', 'stay in the character panel' in g.SAID, g.SAID)
g.PANEL_UP = False
g.ns.commands.debuffs('orb')
check('... with no character panel it says that', 'no character panel' in g.SAID, g.SAID)
g.SEATED = 0
g.ns.commands.debuffs('elsewhere')
check('a word it does not know changes nothing', g.SEATED == 0 and g.A_.db.debuffPlace is None)

# ── 8. where it is called from ────────────────────────────────────────────
check('the seating asks where the debuffs go', 'local ocx, oy = FIT.Over(self.db.debuffPlace, O and O.health, UIParent:GetEffectiveScale(), _G.MinimalUI_MinimapDome)' in SEAT
      and 'self.debuffsOut = ocx and true or false' in SEAT)
check('... before the frames are wrapped and seated', SEAT.index('self.debuffsOut = ocx and true or false') < SEAT.index('pcall(wrapTo, fr, char.auraX1 - char.auraX0)'))
check('... and holds the debuffs by their middle on the line', '                if i == 2 and ocx then\n' in SEAT and '                    targets[fr] = { cx = ocx, bottom = oy }' in SEAT
      and '                    seat(fr, v .. h, UIParent, "BOTTOMLEFT", ocx, oy)' in SEAT)
check('... asks again while the orb has no place yet, three times at most', 'if not ocx and self.db.debuffPlace ~= "panel" and (self.overTries or 0) < 3 then' in SEAT)
check('the layout hook stands the block again at once', '            if targets[self] then pcall(alignNow, self); alignSoon(self) end' in SRC)
check('a measured row length gives way to the debuffs\' six', '        wraps[fr] = (fr == DebuffFrame and A.debuffsOut) and FIT.OUT_PER or A.fitPer' in SRC)
check('the settings have the choice as a dropdown', '{ "Your debuffs", kind = "dropdown"' in PANEL and 'options = function() return DEBUFF_PLACES end' in PANEL
      and 'set = function(k) cmd("debuffs", k) end' in PANEL and '["Your debuffs"] = "' in PANEL and '"/men debuffs [orb | panel]' in PANEL)
note = PANEL[PANEL.index('{ "Your debuffs", kind = "dropdown", note = "') + len('{ "Your debuffs", kind = "dropdown", note = "'):]
check('... its note is one short line', len(note[:note.index('"')]) <= 64, len(note[:note.index('"')]))
check('the seating gives the room its size', 'room.w, room.h = char.auraX1 - char.auraX0, char.auraTop - char.auraBottom' in SEAT and 'self.auraRoom = room' in SEAT)
check('the seating forgets the room first', SEAT.index('self.auraRoom, self.debuffsOut = nil, nil') < SEAT.index('self.auraRoom = room'))
check('the seating plans after both frames are seated', SEAT.index('pcall(fitBuffs)') > SEAT.index('alignSoon(fr)') and SEAT.index('pcall(fitBuffs)') < SEAT.index('elseif slots'))
check('out of the panel the buttons are undressed', 'if had and not self.auraRoom then' in SEAT
      and '            if fr and FIT.Dress(fr, nil) and fr.UpdateGridLayout then pcall(fr.UpdateGridLayout, fr) end' in SEAT)
check('the refresh plans for either frame', 'if fitBuffs then pcall(fitBuffs) end' in RUN and 'frame == BuffFrame and fitBuffs' not in SRC)
check('a measured row length gives way to the plan in the panel', 'if A.auraRoom and A.fitPer then' in SRC)
check('the skin squares by the plan', 'hooksecurefunc(b, "SetSize", FIT.Square)' in SRC)
check('one test of a private place', SRC.count('fr["privateAuraAnchor"') == 1 and 'local placeholder = FIT.Placeholder' in SRC, SRC.count('fr["privateAuraAnchor"'))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
