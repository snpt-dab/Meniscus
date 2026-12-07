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


def game(room=True, bTop=False, bRight=True, dTop=True, dRight=False, pad=5):
    lua = L.LuaRuntime()
    lua.execute(HEAD + PLAN + TAIL)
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

# ── 8. where it is called from ────────────────────────────────────────────
check('the seating gives the room its size', 'room.w, room.h = char.auraX1 - char.auraX0, char.auraTop - char.auraBottom' in SEAT and 'self.auraRoom = room' in SEAT)
check('the seating forgets the room first', SEAT.index('self.auraRoom = nil') < SEAT.index('self.auraRoom = room'))
check('the seating plans after both frames are seated', SEAT.index('pcall(fitBuffs)') > SEAT.index('alignSoon(fr)') and SEAT.index('pcall(fitBuffs)') < SEAT.index('elseif slots'))
check('out of the panel the buttons are undressed', 'if had and not self.auraRoom then' in SEAT
      and '            if fr and FIT.Dress(fr, nil) and fr.UpdateGridLayout then pcall(fr.UpdateGridLayout, fr) end' in SEAT)
check('the refresh plans for either frame', 'if fitBuffs then pcall(fitBuffs) end' in RUN and 'frame == BuffFrame and fitBuffs' not in SRC)
check('a measured row length gives way to the plan in the panel', 'if A.auraRoom and A.fitPer then' in SRC)
check('the skin squares by the plan', 'hooksecurefunc(b, "SetSize", FIT.Square)' in SRC)
check('one test of a private place', SRC.count('fr["privateAuraAnchor"') == 1 and 'local placeholder = FIT.Placeholder' in SRC, SRC.count('fr["privateAuraAnchor"'))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
