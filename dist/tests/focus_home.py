"""Where the focus frame stands when the totems have the pet area.

Reported 2026-12-05: "our totem zone is already occupied with our focus
frame, so we'll need to find another home for focus".

A class with no standing pet had its focus frame in the console's right
slot, the place the totems took in 0.1.840. The real `TZ.Zone` and
`TZ.FocusOver` (Bars.lua) and the real `UF:PlaceFocus` (UnitFrames.lua) are
run against a stand-in: where the frame's box ends up is compared with the
totems' well and its two rim discs. The old code fails.

    PYTHONPATH=<folder with lupa> python dist/tests/focus_home.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
BARS = io.open(os.path.join(ADDON, 'Bars.lua'), encoding='utf-8').read()
UFS = io.open(os.path.join(ADDON, 'UnitFrames.lua'), encoding='utf-8').read()

def cut(src, a, b):
    i = src.index(a)
    return src[i:src.index(b, i)]

TZ_HEAD = cut(BARS, 'local TZ = {', 'Bars.TZ = TZ')
ZONE = cut(BARS, 'function TZ.Zone(', '-- The time left in words')
if 'function TZ.FocusOver' not in ZONE:
    ZONE += '\nfunction TZ.FocusOver() return nil end -- (the old code: no such thing)\n'
FOCUS = cut(UFS, 'local PET_CLASSES = {', '-- Console layout (minimap dome')

n, fails = [0], []
def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' | got ' + str(got)))

HEAD = r'''
combat, CLASS = false, "SHAMAN"
function InCombatLockdown() return combat end
function UnitClass() return CLASS, CLASS end
MinimalUIDB = {}
UIParent = {}
SETS, PLACED, CASTBAR = 0, 0, 0
-- the focus frame: 180 by 22, its box worked out from its one point
FO = { w = 180, h = 22, avatar = { D = 40 } }
function FO:ClearAllPoints() self.point = nil end
function FO:SetPoint(p, rel, rp, x, y) SETS = SETS + 1 self.point = { p = p, x = x, y = y } end
function box()
  local q = FO.point
  if not q then return nil end
  local l, b = q.x - FO.w / 2, q.y
  if q.p == "CENTER" then b = q.y - FO.h / 2 end
  return l, b, l + FO.w, b + FO.h
end
function place(f) PLACED = PLACED + 1 f.point = { p = "CENTER", x = 400, y = 400 } end
SLOTS = { y0 = 10, y1 = 98, left = { x0 = 20, x1 = 300 }, right = { x0 = 1300, x1 = 1580 } }
B = { Slots = function() return SLOTS end }
ns = { modules = { Bars = B, CastBars = { focus = { place = function() CASTBAR = CASTBAR + 1 end } } } }
UF = { orbStyleOn = true, db = { focus = {} }, focus = FO }
Bars = {}
'''

def world():
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(HEAD)
    rt.execute(TZ_HEAD + '\n_G.TZ = TZ\n' + ZONE + '\n' + FOCUS)
    # what Arrange does with a zone: the real lines, cut out of it
    rt.execute('''
function arrange(pet, where, orbs)
  local slots = B.Slots()
  local z = slots and TZ.Zone(slots.right, slots.y0, slots.y1, 252, 88, 36, 180, pet, where, orbs) or nil
  B.totemZone = z
  local over = TZ.FocusOver(z, B.focusOver, where, slots)
  if over ~= B.focusOver then
    B.focusOver = over
    UF:PlaceFocus()
  end
  return z
end
function tops(z)   -- how high the totems' things reach: the well, and the rim discs
  local top = z.well.y + z.well.h
  if z.rimY then top = math.max(top, z.rimY + z.rimD / 2) end
  return top
end
''')
    return rt

def box(rt):
    r = rt.eval('box()')
    return tuple(r) if isinstance(r, tuple) else None

# ── 1. As before, where there are no totems ────────────────────────────────
rt = world()
rt.execute('CLASS = "MAGE"; UF:PlaceFocus()')
l, b, r, t = box(rt)
mid = (10 + 98) / 2 + 6
check('1a a class with neither pet nor totems: in the slot, as before', abs((b + t) / 2 - (mid + 8)) < 0.01 and rt.eval('FO.point.p') == 'CENTER', (b, t))
check('1b written down', rt.eval('MinimalUIDB.focusplace') == 'in the right slot', rt.eval('MinimalUIDB.focusplace'))
rt.execute('CLASS = "HUNTER"; UF:PlaceFocus()')
l, b, r, t = box(rt)
check('1c a pet class: over the pet\'s panel, as before', abs(b - (mid + 60)) < 0.01, b)
check('1d the cast bar follows each placing', rt.eval('CASTBAR') == 2, rt.eval('CASTBAR'))
rt.execute('UF.orbStyleOn = false; UF:PlaceFocus()')
check('1e without the console: where the settings put it', rt.eval('PLACED') == 1 and rt.eval('MinimalUIDB.focusplace') == 'where the settings put it')

# ── 2. THE REPORT: totems in the area ──────────────────────────────────────
for orbs in (True, False):
    tag = ' (orbs)' if orbs else ' (plain discs)'
    rt = world()
    rt.execute('UF:PlaceFocus()')
    l0, b0, r0, t0 = box(rt)
    z = rt.eval('arrange(false, nil, %s)' % ('true' if orbs else 'false'))
    check('2a there is a totem zone' + tag, z is not None)
    top = rt.eval('tops(B.totemZone)')
    wl, wr = rt.eval('B.totemZone.well.x'), rt.eval('B.totemZone.well.x + B.totemZone.well.w')
    l, b, r, t = box(rt)
    check('2b the focus frame is not in the totems\' well' + tag, b >= top, (b, top))
    check('2c it clears well and rim discs by a few pixels' + tag, b - top >= 6, b - top)
    check('2d and is not far off either' + tag, b - top <= 30, b - top)
    check('2e it stands over the well, not beside it' + tag, l < wr and r > wl and abs(l - l0) < 0.01, (l, r, wl, wr))
    check('2f no lower than over a pet\'s panel' + tag, b >= mid + 60 - 0.01, b)
    check('2g written down' + tag, rt.eval('MinimalUIDB.focusplace') == 'over the totems', rt.eval('MinimalUIDB.focusplace'))
    # the old place, for the record of what was wrong
    check('2h (where it stood before was inside the well)' + tag, b0 < top and t0 > rt.eval('B.totemZone.well.y'))

# ── 3. It does not hop about ───────────────────────────────────────────────
rt = world()
rt.execute('arrange(false, nil, true)')
home = box(rt)
sets = rt.eval('SETS')
rt.execute('arrange(false, nil, true); arrange(false, nil, true)')
check('3a the same layout again: not placed again', rt.eval('SETS') == sets, rt.eval('SETS'))
z = rt.eval('arrange(true, nil, true)')
check('3b a pet out: no zone', z is None)
check('3c and the frame stays where it was', box(rt) == home and rt.eval('SETS') == sets, box(rt))
rt.execute('UF:PlaceFocus()')
check('3d placed anew with the pet still out: the same place', box(rt) == home, box(rt))
rt.execute('arrange(false, nil, true)')
check('3e the pet gone again: the same place', box(rt) == home, box(rt))

# ── 4. Totems sent back to the character panel ─────────────────────────────
rt.execute('arrange(false, "panel", true)')
l, b, r, t = box(rt)
check('4a totems on the panel: the frame goes back into the slot', abs((b + t) / 2 - (mid + 8)) < 0.01, (b, t))
check('4b written down', rt.eval('MinimalUIDB.focusplace') == 'in the right slot')
rt.execute('arrange(false, "area", true)')
check('4c and into the area again: over them again', box(rt) == home, box(rt))

# ── 5. In a fight ──────────────────────────────────────────────────────────
rt = world()
rt.execute('UF:PlaceFocus()')
slot = box(rt)
sets = rt.eval('SETS')
rt.execute('combat = true; arrange(false, nil, true)')
check('5a asked for in a fight: the frame is not touched', box(rt) == slot and rt.eval('SETS') == sets, box(rt))
check('5b and the move is owed', rt.eval('UF.focusPending') is True)
rt.execute('combat = false; if UF.focusPending then UF:PlaceFocus() end')
l, b, r, t = box(rt)
check('5c after the fight it is made', b >= rt.eval('tops(B.totemZone)') + 6, b)
check('5d and nothing is owed any more', rt.eval('UF.focusPending') is None)

# ── 6. Edges ───────────────────────────────────────────────────────────────
rt = world()
check('6a no console: nothing to make way for', rt.eval('TZ.FocusOver({ well = { y = 0, h = 88 } }, 77, nil, nil)') is None)
check('6b no zone and none before: nothing', rt.eval('TZ.FocusOver(nil, nil, nil, SLOTS)') is None)
check('6c set to the panel with a height kept: nothing', rt.eval('TZ.FocusOver(nil, 123, "panel", SLOTS)') is None)
rt.execute('UF.focus = nil; UF:PlaceFocus()')
check('6d no focus frame at all: no error, nothing owed', rt.eval('UF.focusPending') is None)
rt = world()
rt.execute('B.focusOver = "high"; UF:PlaceFocus()')
check('6e a height that is no number: the slot', rt.eval('MinimalUIDB.focusplace') == 'in the right slot')

# 7. The tooltip's corner (0.1.852, seen: with the focus frame over the totems, a tooltip lay across its right end).
TIPS = io.open(os.path.join(ADDON, 'Tooltip.lua'), encoding='utf-8').read()
if 'function ns.TipOverFocus' in TIPS:
    OVER = cut(TIPS, 'local TIP_REACH, TIP_OVER', '-- Default tooltip position')
else:
    OVER = 'function ns.TipOverFocus() return nil end -- (the old code: no such thing)\n'
CORNER = cut(TIPS, 'local function consoleCorner(tip)', '-- ── Cards inside a tooltip').replace('local function consoleCorner', 'function consoleCorner')
TIPHEAD = r"""
SECRET = {}
function issecretvalue(v) return v == SECRET end
UIParent = { GetEffectiveScale = function() return 1 end }
function frame(l, b, r, t, scale)
  local f = { l = l, b = b, r = r, t = t, s = scale or 1, shown = true }
  function f:IsShown() return self.shown end
  function f:GetLeft() return self.l end
  function f:GetRight() return self.r end
  function f:GetTop() return self.t end
  function f:GetBottom() return self.b end
  function f:GetEffectiveScale() return self.s end
  return f
end
-- the console: the plate's top edge at 100, the right wing's left edge at 1580
PLATE = frame(300, 0, 1600, 100)
PLATE.meterWell = frame(1580, 0, 1900, 210)
FO = frame(1350, 106, 1530, 128)
ns = { modules = { Bars = { plate = PLATE }, UnitFrames = { focus = FO } } }
GameTooltip = { scale = 1 }
function GameTooltip:GetAnchorType() return "ANCHOR_NONE" end
function GameTooltip:GetEffectiveScale() return self.scale end
function GameTooltip:ClearAllPoints() self.point = nil end
function GameTooltip:SetPoint(p, rel, rp, x, y) self.point = { p = p, rp = rp, x = x, y = y } end
function corner() GameTooltip.point = nil consoleCorner(GameTooltip) return GameTooltip.point end
"""
def tips():
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(TIPHEAD)
    rt.execute(OVER)
    rt.execute(CORNER)
    return rt
rt = tips()
rt.execute('FO.shown = false')
pt = rt.eval('corner()')
check('7a no focus frame up: the tooltip sits in the corner, as it did', pt.p == 'BOTTOMRIGHT' and pt.rp == 'BOTTOMLEFT' and pt.x == 1578 and pt.y == 102, (pt.x, pt.y))
rt = tips()
pt = rt.eval('corner()')
check('7b the focus frame standing in the corner: the tooltip sits just over it', pt.x == 1578 and pt.y == 128 + 6, (pt.x, pt.y))
check('7c so nothing of the tooltip is on the frame', pt.y > rt.eval('FO.t'))
rt = tips()
rt.execute('FO.avatar = frame(1510, 100, 1550, 140)')
check('7d its portrait stands higher than its bar: over the portrait', rt.eval('corner()').y == 140 + 6)
rt.execute('FO.avatar.shown = false')
check('7e a portrait that is not up does not count', rt.eval('corner()').y == 128 + 6)
rt = tips()
rt.execute('FO = frame(675, 53, 765, 64, 2) ns.modules.UnitFrames.focus = FO')
check('7f a frame drawn at another scale: by where it is on the screen', rt.eval('corner()').y == 128 + 6, rt.eval('corner()').y)
rt = tips()
rt.execute('GameTooltip.scale = 0.8')
pt = rt.eval('corner()')
check('7g a tooltip drawn at another scale: its point in its own units', abs(pt.y - 134 / 0.8) < 1e-6 and abs(pt.x - 1578 / 0.8) < 1e-6, (pt.x, pt.y))
for what, mv in (('far to the left of the corner (in the left slot)', 'FO.l, FO.r = 20, 200'),
                 ('right of the corner', 'FO.l, FO.r = 1590, 1770'),
                 ('under the corner (in the slot itself)', 'FO.b, FO.t = 40, 62'),
                 ('far above it (where the settings put it)', 'FO.b, FO.t = 700, 722')):
    rt = tips()
    rt.execute(mv)
    check('7h the focus frame %s: the tooltip stays in the corner' % what, rt.eval('corner()').y == 102, rt.eval('corner()').y)
rt = tips()
rt.execute('FO.t = SECRET')
check('7i a place that can\'t be read: the corner, no error', rt.eval('corner()').y == 102)
rt = tips()
rt.execute('FO.t = nil')
check('7j a frame with no place yet: the corner, no error', rt.eval('corner()').y == 102)
rt = tips()
rt.execute('ns.modules.UnitFrames = nil')
check('7k no unit frames at all: the corner, no error', rt.eval('corner()').y == 102)
rt = tips()
rt.execute('PLATE.shown = false')
check('7l no console: the tooltip is left where the game put it', rt.eval('corner()') is None)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
