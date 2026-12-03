"""The light that crosses the Quick Buff pill keeps to the pill's shape.

Reported on 0.1.831, with a screenshot: "there's some clipping happening on
the left and right when the 'shine' sweep happens across this quickbuff
pill". The light was seen through one rectangular window, so it was cut off
straight a little way inside each round end, and the window's corners stood
outside the round ends.

QuickBuff.lua's "The light that crosses the pill" is run here against a
stand-in that works out where every frame, texture and mask lies from its
anchors. Where the light CAN be seen (inside every clipping frame above it
and inside every mask on it) is then compared, point by point, with the
pill's shape.

    PYTHONPATH=<folder with lupa> python dist/tests/pill_shine.py [-v] [addon folder]
"""
import io, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'QuickBuff.lua'), encoding='utf-8').read()
BLOCK = SRC[SRC.index('-- ── The light that crosses the pill'):SRC.index('-- ── end of the light that crosses the pill')]
BLOCK = BLOCK.replace('local function pillShine', 'function pillShine')

H = 25.0
HEAD = r"""
H, MEDIA, CIRCLE = 25, "M/", "circle"
FR = { LEFT = {0, .5}, RIGHT = {1, .5}, CENTER = {.5, .5}, TOP = {.5, 1}, BOTTOM = {.5, 0},
       TOPLEFT = {0, 1}, TOPRIGHT = {1, 1}, BOTTOMLEFT = {0, 0}, BOTTOMRIGHT = {1, 0} }
ALL = {}
function rect(w)
  if w.fixed then return w.fixed end
  if w.all then return rect(w.all) end
  if next(w.points) == nil then return { x0 = -1e6, x1 = -1e6, y0 = 0, y1 = 0 } end   -- not placed: nowhere
  local x0, x1, y0, y1
  for p, a in pairs(w.points) do
    local r, f, g = rect(a.rel), FR[a.rp], FR[p]
    local ax, ay = r.x0 + (r.x1 - r.x0) * f[1] + a.x, r.y0 + (r.y1 - r.y0) * f[2] + a.y
    if g[1] == 0 then x0 = ax elseif g[1] == 1 then x1 = ax else w.cx = ax end
    if g[2] == 0 then y0 = ay elseif g[2] == 1 then y1 = ay else w.cy = ay end
  end
  local sw, sh = w.w, w.h
  if not x0 and not x1 then x0 = w.cx - sw / 2 x1 = x0 + sw elseif not x1 then x1 = x0 + sw elseif not x0 then x0 = x1 - sw end
  if not y0 and not y1 then y0 = w.cy - sh / 2 y1 = y0 + sh elseif not y1 then y1 = y0 + sh elseif not y0 then y0 = y1 - sh end
  return { x0 = x0, x1 = x1, y0 = y0, y1 = y1 }
end
function widget(kind, parent)
  local w = { kind = kind, parent = parent, points = {}, alpha = 1, masks = {} }
  ALL[#ALL + 1] = w
  function w:SetSize(a, b) self.w, self.h = a, b end
  function w:GetWidth() local r = rect(self) return r.x1 - r.x0 end
  function w:SetPoint(p, rel, rp, x, y)
    if type(rel) == "number" or rel == nil then x, y, rel, rp = rel, rp, nil, nil end
    self.points[p] = { rel = rel or self.parent, rp = rp or p, x = x or 0, y = y or 0 }
  end
  function w:ClearAllPoints() self.points = {} self.cx, self.cy = nil, nil end
  function w:SetAllPoints(rel) self.all = rel or self.parent end
  function w:SetFrameLevel(l) self.level = l end
  function w:SetClipsChildren(on) self.clips = on end
  function w:SetAlpha(a) self.alpha = a end
  function w:SetTexture(t) self.tex = t end
  function w:SetBlendMode(m) self.blend = m end
  function w:AddMaskTexture(m) self.masks[#self.masks + 1] = m end
  function w:CreateTexture() return widget("Texture", self) end
  function w:CreateMaskTexture() return widget("Mask", self) end
  return w
end
function CreateFrame(kind, name, parent) local f = widget("Frame", parent) f.level = parent and parent.level and parent.level + 1 or nil return f end
function button(width)
  local b = widget("Frame") b.level = 1
  b.fixed = { x0 = 0, x1 = width, y0 = -H / 2, y1 = H / 2 }
  function b:SetWidth(v) self.fixed.x1 = v end
  return b
end
-- for each texture of the light: where it lies, how bright, its windows and masks
function lights()
  local out = {}
  for _, w in ipairs(ALL) do
    if w.kind == "Texture" then
      local t = { r = rect(w), alpha = w.alpha, clips = {}, masks = {}, onClip = w.parent.clips == true, level = w.parent.level, tex = w.tex, blend = w.blend }
      local p = w.parent
      while p do if p.clips then t.clips[#t.clips + 1] = rect(p) end p = p.parent end
      for _, m in ipairs(w.masks) do t.masks[#t.masks + 1] = rect(m) end
      out[#out + 1] = t
    end
  end
  return out
end
"""

fails, n = [], [0]


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra != '' and not ok else ''))


def game(width):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(HEAD)
    lua.execute(BLOCK)
    lua.execute('btn = button(%r) sweep = pillShine(btn, 4)' % width)
    return lua


def read(lua):
    out = []
    for t in lua.eval('lights()').values():
        rc = lambda r: (r['x0'], r['x1'], r['y0'], r['y1'])
        out.append(dict(r=rc(t['r']), alpha=t['alpha'], clips=[rc(c) for c in t['clips'].values()],
                        masks=[rc(m) for m in t['masks'].values()], onClip=t['onClip'], level=t['level'],
                        tex=t['tex'], blend=t['blend']))
    return out


def inRect(x, y, r):
    return r[0] <= x <= r[1] and r[2] <= y <= r[3]


def window(t, x, y):
    """Can this texture be seen at this point, wherever it happens to lie?"""
    for c in t['clips']:
        if not inRect(x, y, c):
            return False
    for m in t['masks']:   # a round mask: the circle that fills its square
        cx, cy, r = (m[0] + m[1]) / 2, (m[2] + m[3]) / 2, (m[1] - m[0]) / 2
        if (x - cx) ** 2 + (y - cy) ** 2 > r * r:
            return False
    return True


def inPill(x, y, w, inset):
    r = H / 2 - inset
    cx = min(max(x, H / 2), w - H / 2)
    return (x - cx) ** 2 + y * y <= r * r


def shape(lua, w):
    """Compare the windows with the pill, point by point. Returns (outside, doubled, gaps)."""
    ts = read(lua)
    outside = doubled = gaps = 0
    step = 0.25
    y = -H / 2 - 3 + step / 2
    while y < H / 2 + 3:
        x = -6 + step / 2
        while x < w + 6:
            seen = sum(1 for t in ts if window(t, x, y))
            if seen and not inPill(x, y, w, 2 - 0.02): outside += 1
            if seen > 1: doubled += 1
            if not seen and inPill(x, y, w, 2 + 0.02): gaps += 1
            x += step
        y += step
    return outside, doubled, gaps


# 1. The windows are the pill's shape, at every width the pill takes.
for w in (25.0, 60.0, 143.5, 200.0, 320.0):
    lua = game(w)
    ts = read(lua)
    if w == 200.0:
        check('the light is drawn three times: the two caps and the band', len(ts) == 3, len(ts))
        check('each is the soft spot, added as light', all(t['tex'] == 'M/spot.tga' and t['blend'] == 'ADD' for t in ts))
        check('none is on a clipping frame itself (those are not clipped): each on a child of one', all(not t['onClip'] and len(t['clips']) == 1 for t in ts))
        check('all at the level asked for (the text is one level up)', all(t['level'] == 4 for t in ts), [t['level'] for t in ts])
        check('nothing is lit before the first sweep', all(t['alpha'] == 0 for t in ts))
    o, d, g = shape(lua, w)
    check('width %g: no light outside the pill (the report: square corners at the round ends)' % w, o == 0, o)
    check('width %g: no place lit twice' % w, d == 0, d)
    check('width %g: no place left out (the report: cut off straight inside the round ends)' % w, g == 0, g)

# 2. The pill's width changes after it is built: the windows follow.
lua = game(200.0)
lua.execute('btn:SetWidth(90)')
check('the pill made narrower: still its shape', shape(lua, 90.0) == (0, 0, 0), shape(lua, 90.0))
lua.execute('btn:SetWidth(260)')
check('and wider: still its shape', shape(lua, 260.0) == (0, 0, 0), shape(lua, 260.0))

# 3. The sweep: one light in three windows, from off one end to off the other.
for w in (60.0, 200.0, 320.0):
    lua = game(w)
    lua.execute('sweep(0)')
    ts = read(lua)
    check('width %g: the sweep begins wholly off the left end, and dark' % w, all(t['r'][1] <= 0 and t['alpha'] == 0 for t in ts), [t['r'] for t in ts])
    same, bright, xs = True, 0, []
    for i in range(1, 40):
        lua.execute('sweep(%r)' % (1.9 * i / 40))
        ts = read(lua)
        same = same and all(t['r'] == ts[0]['r'] and t['alpha'] == ts[0]['alpha'] for t in ts)
        bright = max(bright, ts[0]['alpha'])
        xs.append((ts[0]['r'][0] + ts[0]['r'][1]) / 2)
    check('width %g: the three are one light: same place, same brightness, at every step' % w, same)
    check('width %g: it moves to the right all the way' % w, all(b > a for a, b in zip(xs, xs[1:])), xs[:4])
    check('width %g: brightest in the middle of its way (0.85)' % w, abs(bright - 0.85) < 0.01, bright)
    lua.execute('sweep(1.9 - 1e-6)')
    ts = read(lua)
    check('width %g: it ends wholly off the right end' % w, all(t['r'][0] >= w - 0.01 for t in ts), [t['r'] for t in ts])
    lua.execute('sweep(1.9 * 0.9) sweep(1.95)')
    check('width %g: between sweeps all three are dark' % w, all(t['alpha'] == 0 for t in read(lua)), [t['alpha'] for t in read(lua)])
    lua.execute('sweep(4.2 + 0.95)')
    check('width %g: and it comes again' % w, all(t['alpha'] > 0.8 for t in read(lua)))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
