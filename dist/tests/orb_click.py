"""Where an orb takes a click (0.1.922).

Reported: "it seems like there might be a bit of dead space in the hp orb for
registering click cast, it SEEMS like it might be the small swathe of it above
the console panel". An orb's button took the mouse only in the square inscribed
in its circle; the rest of the disc now belongs to small unit buttons round it.

Runs the block out of Orbs.lua against frames that keep their place, with a
pointer that is somewhere: who takes a click is worked out from the boxes.

    python dist/tests/orb_click.py [addon folder]
"""
import io
import math
import os
import sys

from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SRC = io.open(os.path.join(ADDON, 'Orbs.lua'), encoding='utf-8').read()
A, B = '-- ── Where an orb takes a click', '-- ── end of where an orb takes a click'
BLOCK = SRC[SRC.index(A):SRC.index(B)]
CREATE = SRC[SRC.index('local function createOrb(name, size)'):SRC.index('    -- Pill language: hairline neutral ring')]

fails, n = [], [0]


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra != '' and not ok else ''))


STAND_IN = r'''
PX, PY = 9999, 9999          -- where the pointer is
LATER = {}                   -- what was asked for a frame later
C_Timer = { After = function(t, fn) LATER[#LATER + 1] = fn end }
function tick() local q = LATER LATER = {} for i = 1, #q do q[i]() end end
MinimalUIDB = {}
PINGS = {}
ns = { MakePingable = function(f, unit) PINGS[#PINGS + 1] = { f, unit } f.pingable = unit end }
Orbs = {}
MADE = {}
REFUSE = false               -- a game that will not make a unit button
local function box(f)        -- left, bottom, right, top on the screen
  if f.cx then return f.cx - f.w / 2, f.cy - f.h / 2, f.cx + f.w / 2, f.cy + f.h / 2 end
  local l, b = box(f.rel)
  local rl, rb, rr, rt = box(f.rel)
  local mx, my = (rl + rr) / 2, (rb + rt) / 2
  assert(f.point == "BOTTOMLEFT" and f.relPoint == "CENTER", "a piece is placed by its lower left corner from the orb's middle")
  return mx + f.x, my + f.y, mx + f.x + f.w, my + f.y + f.h
end
BOX = box
function CreateFrame(kind, name, parent, template)
  if REFUSE and parent ~= nil and parent ~= UIParent then error("no such template here") end
  local f = { kind = kind, name = name, parent = parent, template = template, attrs = {}, scripts = {}, shown = true }
  function f:SetSize(w, h) self.w, self.h = w, h end
  function f:SetPoint(p, rel, rp, x, y) self.point, self.rel, self.relPoint, self.x, self.y = p, rel, rp, x, y end
  function f:SetAttribute(k, v) self.attrs[k] = v end
  function f:GetAttribute(k) return self.attrs[k] end
  function f:RegisterForClicks(...) self.clicks = { ... } end
  function f:SetHitRectInsets(l, r, t, b) self.inset = { l, r, t, b } end
  function f:SetScript(what, fn) self.scripts[what] = fn end
  function f:GetScript(what) return self.scripts[what] end
  function f:HookScript(what, fn)
    local was = self.scripts[what]
    self.scripts[what] = function(...) if was then was(...) end fn(...) end
  end
  function f:IsMouseOver(t, b, l, r)
    local L0, B0, R0, T0 = box(self)
    return PX >= L0 + (l or 0) and PX <= R0 + (r or 0) and PY >= B0 + (b or 0) and PY <= T0 + (t or 0)
  end
  MADE[#MADE + 1] = f
  return f
end
UIParent = {}
-- an orb as createOrb makes it, as far as clicks go
function orb(name, size, unit, cx, cy)
  local f = CreateFrame("Button", name, UIParent, "SecureUnitButtonTemplate")
  f.cx, f.cy, f.w, f.h = cx or 0, cy or 0, size, size
  f.unit = unit
  f:SetAttribute("unit", unit)
  local hit = Orbs.ClickInset(size)
  f:SetHitRectInsets(hit, hit, hit, hit)
  f.rimName = name
  return f
end
-- the frame that takes the mouse at a place: a child lies over its parent
function taker(f, x, y)
  for i = 1, #(f.rim or {}) do
    local l, b, r, t = box(f.rim[i])
    if x >= l and x <= r and y >= b and y <= t then return f.rim[i] end
  end
  local l, b, r, t = box(f)
  local i = f.inset
  if x >= l + i[1] and x <= r - i[2] and y >= b + i[4] and y <= t - i[3] then return f end
  return nil
end
function click(f, x, y)
  local who = taker(f, x, y)
  if who and who.scripts.PostClick then who.scripts.PostClick(who, "LeftButton", true) end
  return who
end
-- the pointer goes to a place; the game says who was left and who entered, in one order or the other
FOCUS = nil
function move(f, x, y, enterFirst)
  PX, PY = x, y
  local who = taker(f, x, y)
  if who == FOCUS then return end
  local old = FOCUS
  FOCUS = who
  local function leave() if old and old.scripts.OnLeave then old.scripts.OnLeave(old) end end
  local function enter() if who and who.scripts.OnEnter then who.scripts.OnEnter(who) end end
  if enterFirst then enter() leave() else leave() enter() end
  tick()
end
'''


def world():
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(STAND_IN)
    lua.execute(BLOCK)
    return lua


lua = world()
R = 60.0
rects = [list(r.values()) for r in lua.eval('Orbs.ClickRects(60)').values()]

# 1. The shapes.
h = R * lua.eval('Orbs.SQ')
check('1a the first shape is the square inscribed in the circle', all(abs(a - b) < 1e-9 for a, b in zip(rects[0], [-h, -h, h, h])) and abs(h - R * math.sqrt(0.5)) < 0.01)
check("1b the square is what the orb's own inset leaves", abs((R - lua.eval('Orbs.ClickInset(120)')) - h) < 1e-9)
check('1c two rings of four pieces round it', len(rects) == 9 and len(list(lua.eval('Orbs.RIM').values())) == 2)
far = lambda r: max(math.hypot(x, y) for x in (r[0], r[2]) for y in (r[1], r[3]))
check('1d no shape reaches outside the circle', all(far(r) <= R + 1e-6 for r in rects), [round(far(r), 3) for r in rects])
check('1e every piece of the rim has its outer corners ON the circle', all(abs(far(r) - R) < 1e-6 for r in rects[1:]), [round(far(r), 3) for r in rects])
check('1f every shape has a size', all(r[2] - r[0] > 1 and r[3] - r[1] > 1 for r in rects))


def overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > 1e-9 and min(a[3], b[3]) - max(a[1], b[1]) > 1e-9


check('1g no two shapes overlap (a piece never takes the mouse from the square)', not any(overlap(a, b) for i, a in enumerate(rects) for b in rects[i + 1:]))
turned = sorted(tuple(round(v, 6) for v in (-r[3], r[0], -r[1], r[2])) for r in rects)
check('1h the same turned a quarter: top, bottom and both sides alike', turned == sorted(tuple(round(v, 6) for v in r) for r in rects))


def inside(rs, x, y):
    return any(r[0] <= x <= r[2] and r[1] <= y <= r[3] for r in rs)


def share(rs):
    got = tot = 0
    for i in range(-240, 241):
        for j in range(-240, 241):
            x, y = i * 0.25, j * 0.25
            if math.hypot(x, y) <= R:
                tot += 1
                got += inside(rs, x, y)
    return got / tot


check('1i the square alone is under two thirds of the disc (what was reported)', 0.62 < share(rects[:1]) < 0.66, share(rects[:1]))
check('1j with the rim: nine parts in ten of the disc', share(rects) >= 0.90, share(rects))
ring = [(R * k * math.cos(math.radians(a)), R * k * math.sin(math.radians(a))) for a in range(0, 360) for k in (0.3, 0.6, 0.8, 0.88)]
check('1k every place within 0.88 of the radius takes a click, whatever the direction', all(inside(rects, x, y) for x, y in ring))
check('1l straight up, down, left and right: to 0.95 of the radius', all(inside(rects, x, y) for x, y in ((0, 0.95 * R), (0, -0.95 * R), (0.95 * R, 0), (-0.95 * R, 0))))
check('1m ... where the square alone stopped at 0.71 (the swathe at the top)', not inside(rects[:1], 0, 0.75 * R) and inside(rects, 0, 0.75 * R))
check("1n the orb's empty corners take nothing", not any(inside(rects, sx * R * 0.8, sy * R * 0.8) for sx in (-1, 1) for sy in (-1, 1)))
small = [list(r.values()) for r in lua.eval('Orbs.ClickRects(14.5)').values()]
check('1o a small orb: the same shapes to scale', all(abs(a * 14.5 / 60 - b) < 1e-9 for ra, rb in zip(rects, small) for a, b in zip(ra, rb)))

# 2. The pieces as made on an orb.
lua.execute('H = orb("HealthOrb", 120, "player", 400, 90) RIM = Orbs.Rim(H, 120, "AnyDown")')
P = lambda i, k: lua.eval('H.rim[%d].%s' % (i, k))
check('2a eight pieces, kept on the orb', lua.eval('#H.rim') == 8 and lua.eval('RIM == H.rim'))
check('2b each a unit button and the orb\'s child (it goes where the orb goes, hides when it hides)', all(P(i, 'kind') == 'Button' and P(i, 'template') == 'SecureUnitButtonTemplate' and lua.eval('H.rim[%d].parent == H' % i) for i in range(1, 9)))
check("2c each of the orb's unit, a left click targets, a right click opens the menu, with any modifier",
      all(lua.eval('H.rim[%d].attrs.unit' % i) == 'player' and lua.eval('H.rim[%d].attrs["*type1"]' % i) == 'target' and lua.eval('H.rim[%d].attrs["*type2"]' % i) == 'togglemenu' for i in range(1, 9)))
check("2d each hears the orb's one click edge, and no other", all(list(lua.eval('H.rim[%d].clicks' % i).values()) == ['AnyDown'] for i in range(1, 9)))
check('2e each takes a ping as the unit', all(P(i, 'pingable') == 'player' and P(i, 'unit') == 'player' for i in range(1, 9)) and lua.eval('#PINGS') == 8)
boxes = [list(lua.eval('{ BOX(H.rim[%d]) }' % i).values()) for i in range(1, 9)]
check("2f each lies where its shape says, from the orb's middle", all(abs(b[k] - (r[k] + (400 if k % 2 == 0 else 90))) < 1e-9 for b, r in zip(boxes, rects[1:]) for k in range(4)))
check('2g the inset is kept for the hover', abs(lua.eval('H.rimInset') - lua.eval('Orbs.ClickInset(120)')) < 1e-12)
check('2h asked for again: the same pieces, none made anew', lua.eval('Orbs.Rim(H, 120, "AnyDown") == RIM') and lua.eval('#H.rim') == 8 and lua.eval('#MADE') == 9)
lua.execute('U = orb("PowerOrb", 120, "player", 800, 90) Orbs.Rim(U, 120, "AnyUp")')
check('2i a game that acts on the release: so do the pieces', all(list(lua.eval('U.rim[%d].clicks' % i).values()) == ['AnyUp'] for i in range(1, 9)))
lua.execute('PET = orb("PetHealthOrb", 72, "pet", 100, 300) Orbs.Rim(PET, 72, "AnyDown")')
check("2j the pet's orb: the pet's unit on every piece, pinged as the pet", all(lua.eval('PET.rim[%d].attrs.unit' % i) == 'pet' and lua.eval('PET.rim[%d].pingable' % i) == 'pet' for i in range(1, 9)))
lua.execute('N = orb("x", 60, nil, 0, 0) N.unit = nil Orbs.Rim(N, 60, "AnyDown")')
check('2k an orb with no unit named: yours', lua.eval('N.rim[1].attrs.unit') == 'player')

# 3. Who takes a click, by the frames as they lie.
T = lambda x, y: lua.eval('taker(H, %r, %r)' % (400 + x, 90 + y))
is_rim = lambda x, y: lua.eval('(function() local w = taker(H, %r, %r) return w ~= nil and w ~= H end)()' % (400 + x, 90 + y))
is_mid = lambda x, y: lua.eval('taker(H, %r, %r) == H' % (400 + x, 90 + y))
check('3a the middle is the orb\'s own', is_mid(0, 0) and is_mid(40, 40) and is_mid(-42, 42))
check('3b the top of the disc, dead before, is taken by a piece', is_rim(0, 50) and is_rim(0, 57) and is_rim(10, 52))
check('3c so are the bottom and both sides', is_rim(0, -55) and is_rim(55, 0) and is_rim(-55, 0))
check('3d just outside the circle: nobody', T(0, 60.5) is None and T(61, 0) is None and T(48, 48) is None and T(-50, 50) is None)
grid = [(i * 0.5, j * 0.5) for i in range(-130, 131) for j in range(-130, 131)]
check('3e nowhere outside the circle is a click taken', not any(T(x, y) is not None for x, y in grid if math.hypot(x, y) > 60 + 1e-6))
check('3f within 0.88 of the radius every click is taken', all(T(x, y) is not None for x, y in grid if math.hypot(x, y) <= 0.88 * 60))
lua.execute('click(H, 400, 90) click(H, 400, 90 + 52) click(H, 400 + 54, 90) click(H, 400, 90 + 70)')
rec = dict(lua.eval('MinimalUIDB.orbclick').items())
check('3g the record says which part took a click', rec == {'HealthOrb: the middle': 1, 'HealthOrb: the rim': 2}, rec)
lua.execute('click(PET, 100, 300 + 31)')
check("3h ... by each orb's own name", lua.eval('MinimalUIDB.orbclick["PetHealthOrb: the rim"]') == 1)
lua.execute('local keep = MinimalUIDB MinimalUIDB = nil OK = pcall(click, H, 400, 90 + 52) MinimalUIDB = keep')
check('3i no saved table yet: a click is no fault', lua.eval('OK') is True)
lua.execute('MinimalUIDB.orbclick = "x" click(H, 400, 90 + 52)')
check('3j a record that is no table is begun anew', lua.eval('MinimalUIDB.orbclick["HealthOrb: the rim"]') == 1)

# 4. The orb's hover goes for the rim too, whichever way round the game says it.
for first in (False, True):
    w = world()
    w.execute('H = orb("PetHealthOrb", 72, "pet", 0, 0) TIP = false SAID = {} '
              'H:HookScript("OnEnter", function(o) TIP = true SAID[#SAID + 1] = "enter" end) '
              'H:HookScript("OnLeave", function() TIP = false SAID[#SAID + 1] = "leave" end) Orbs.Rim(H, 72, "AnyDown")')
    way = 'entered first' if first else 'left first'
    go = lambda x, y: w.execute('move(H, %r, %r, %s)' % (x, y, 'true' if first else 'false'))
    go(0, 0)
    check('4a (%s) on the middle: the pill is up' % way, w.eval('TIP') is True)
    go(0, 30)
    check('4b (%s) on to the rim: still up' % way, w.eval('TIP') is True and w.eval('taker(H, 0, 30) ~= H'))
    go(0, 33)
    check('4c (%s) along the rim: still up' % way, w.eval('TIP') is True)
    go(0, 0)
    check('4d (%s) back to the middle: still up' % way, w.eval('TIP') is True)
    go(0, 30)
    go(0, 60)
    check('4e (%s) off the orb from the rim: down' % way, w.eval('TIP') is False)
    go(0, 30)
    check('4f (%s) on to the rim from outside: up' % way, w.eval('TIP') is True)
    go(34, 34)
    check('4g (%s) into the orb\'s empty corner: down' % way, w.eval('taker(H, 34, 34) == nil') and w.eval('TIP') is False)
    go(0, 0)
    go(200, 200)
    check('4h (%s) off the orb from the middle: down' % way, w.eval('TIP') is False)
w = world()
w.execute('H = orb("HealthOrb", 120, "player", 0, 0) Orbs.Rim(H, 120, "AnyDown") OK = pcall(move, H, 0, 52, false) OK2 = pcall(move, H, 0, 90, false)')
check('4i an orb with no hover of its own: the rim says nothing, and is no fault', w.eval('OK') is True and w.eval('OK2') is True)
w.execute('H:SetScript("OnEnter", function() error("x") end) OK = pcall(move, H, 0, 52, false)')
check('4j a hover that raises does not stop the rim', w.eval('OK') is True)
w.execute('over, rim = Orbs.Over({ IsMouseOver = function() return false end })')
check('4k an orb with no rim made: asked where the pointer is, no fault', w.eval('over') is False and w.eval('rim') is False)

# 5. A game that will not make the pieces leaves the orb as it was.
w = world()
w.execute('H = orb("HealthOrb", 120, "player", 0, 0) REFUSE = true OK, WHY = pcall(Orbs.Rim, H, 120, "AnyDown")')
check('5a the making raises, and nothing half made is kept', w.eval('OK') is False and w.eval('H.rim == nil') and w.eval('H.rimInset == nil'))
check('5b the square still takes its clicks', w.eval('taker(H, 0, 0) == H') and w.eval('taker(H, 0, 52) == nil'))

# 6. The orb's own making.
check('6a every orb is made through it: the inset is the square\'s', "local hit = Orbs.ClickInset(size)\n    f:SetHitRectInsets(hit, hit, hit, hit)\n" in CREATE and 'size * (1 - 0.7071) / 2' not in SRC.replace(BLOCK, ''))
check('6b the rim is made with the orb, under a guard, and a refusal is written down',
      'local made, why = pcall(Orbs.Rim, f, size, edge)\n' in CREATE and '_G.MinimalUIDB.orbrimfail = tostring(why)' in CREATE)
check('6c ... after the unit is known and with the edge the orb itself hears',
      CREATE.index('f.unit = f.unit or') < CREATE.index('pcall(Orbs.Rim') and 'local edge = onPress and "AnyDown" or "AnyUp"\n    f:RegisterForClicks(edge)\n' in CREATE)
check('6d the record goes by the orb\'s name', 'f.rimName = type(name) == "string" and name:gsub("^MinimalUI_", "") or "an orb"\n' in CREATE
      and CREATE.index('f.rimName = ') < CREATE.index('pcall(Orbs.Rim'))
check('6e the pet\'s orbs are named for the pet before the rim is made', "f.unit = f.unit or ((type(name) == \"string\" and name:find(\"Pet\")) and \"pet\" or \"player\")" in CREATE)
check('6f the block stands before the orbs are made', SRC.index(A) < SRC.index('local function createOrb(name, size)') and SRC.index('local Orbs = ns:NewModule("Orbs"') < SRC.index(A))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
