"""The bright flash on a pill (Extras.lua `EX.Flash`, `pill = true`).

Asked for by Curios for its Merge pill: the flash drew one picture at one
size, so on a pill it could only be a circle or a rounded square. With
`pill = true` the white shape, the two ghosts and the running light are the
pill's own outline, and the width is read off the host at every Play (the
Merge pill is relabelled "Click again", and is then wider).

`EX.Flash` is cut out of Extras.lua as it stands and run against frames and
textures that keep their anchors; where each part LIES on the screen is
worked out from those anchors, so "is it a pill" is asked of the rectangles:
four square corners of half the height and the band between, filling the
pill's box with no gap and nothing doubled.

    PYTHONPATH=<pylib> python dist/tests/flash_pill.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SRC = io.open(os.path.join(ADDON, 'Extras.lua'), encoding='utf-8').read()
BLOCK = SRC[SRC.index('function EX.Flash(host, o)'):SRC.index('-- ── Reactive spells')]

n, fails = [0], []
def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' | got: ' + str(got)))

lua = L.LuaRuntime()
lua.execute(r'''
MEDIA = "M/"
EX = {}
TEX, FRAMES = {}, {}
local FX = { TOPLEFT = { 0, 1 }, TOP = { 0.5, 1 }, TOPRIGHT = { 1, 1 }, LEFT = { 0, 0.5 }, CENTER = { 0.5, 0.5 },
             RIGHT = { 1, 0.5 }, BOTTOMLEFT = { 0, 0 }, BOTTOM = { 0.5, 0 }, BOTTOMRIGHT = { 1, 0 } }
function region(parent)
  local w = { parent = parent, pts = {}, shown = true, scripts = {}, a = 0, maxa = 0 }
  function w:SetSize(a, b) self.w, self.h = a, b end
  function w:GetWidth() return self.w end
  function w:GetHeight() return self.h end
  function w:SetPoint(p, a, b, c, d)
    if type(a) == "table" then self.pts[p] = { rel = a, rp = b, x = c or 0, y = d or 0 }
    else self.pts[p] = { rel = self.parent, rp = p, x = a or 0, y = b or 0 } end
  end
  function w:SetAllPoints(f)
    f = f or self.parent
    self.pts = { TOPLEFT = { rel = f, rp = "TOPLEFT", x = 0, y = 0 }, BOTTOMRIGHT = { rel = f, rp = "BOTTOMRIGHT", x = 0, y = 0 } }
  end
  function w:SetVertexColor(r, g, b, a) self.r, self.g, self.b, self.a = r, g, b, a; self.maxa = math.max(self.maxa, a) end
  function w:SetTexture(t) self.tex = t end
  function w:SetTexCoord(...) self.tc = { ... } end
  function w:SetBlendMode(m) self.blend = m end
  function w:SetScript(s, f) self.scripts[s] = f end
  function w:Show() self.shown = true end
  function w:Hide() local was = self.shown; self.shown = false; if was and self.scripts.OnHide then self.scripts.OnHide(self) end end
  function w:GetFrameLevel() return 1 end
  function w:SetFrameLevel() end
  function w:CreateTexture() local t = region(self); TEX[#TEX + 1] = t; return t end
  return w
end
function CreateFrame(kind, name, parent) local f = region(parent); FRAMES[#FRAMES + 1] = f; return f end
-- where a thing lies, worked out from its anchors: left, bottom, right, top
function rect(w)
  if w.fixed then return w.fixed[1], w.fixed[2], w.fixed[3], w.fixed[4] end
  local xs, ys = {}, {}
  for p, a in pairs(w.pts) do
    local l, b, r, t = rect(a.rel)
    local f, g = FX[a.rp], FX[p]
    xs[g[1]] = l + (r - l) * f[1] + a.x
    ys[g[2]] = b + (t - b) * f[2] + a.y
  end
  local l, r, b, t
  if xs[0] and xs[1] then l, r = xs[0], xs[1]
  elseif xs[0] then l, r = xs[0], xs[0] + w.w
  elseif xs[1] then l, r = xs[1] - w.w, xs[1]
  else l, r = xs[0.5] - w.w / 2, xs[0.5] + w.w / 2 end
  if ys[0] and ys[1] then b, t = ys[0], ys[1]
  elseif ys[0] then b, t = ys[0], ys[0] + w.h
  elseif ys[1] then b, t = ys[1] - w.h, ys[1]
  else b, t = ys[0.5] - w.h / 2, ys[0.5] + w.h / 2 end
  return l, b, r, t
end
ROOT = region(); ROOT.fixed = { 0, 0, 1000, 1000 }
function newHost(w, h)
  local host = region(ROOT)
  host:SetSize(w, h)
  host:SetPoint("CENTER", ROOT, "CENTER", 0, 0)
  return host
end
''' + BLOCK + r'''
local function near(a, b) return math.abs(a - b) < 1e-6 end
-- Five parts (four corners, then the band): do they make a pill w by h whose middle is at (cx, cy)?
-- Answers nil when they do, else what is wrong.
function pillOf(first, w, h, cx, cy)
  local L0, B0, R0, T0 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
  local area = 0
  for i = 0, 4 do
    local l, b, r, t = rect(TEX[first + i])
    if l < L0 - 1e-6 or r > R0 + 1e-6 or b < B0 - 1e-6 or t > T0 + 1e-6 then return "part " .. i .. " lies outside the pill's box" end
    if r - l < -1e-6 or t - b < -1e-6 then return "part " .. i .. " is inside out" end
    area = area + (r - l) * (t - b)
    if i < 4 and not (near(r - l, h / 2) and near(t - b, h / 2)) then
      return "corner " .. i .. " is " .. (r - l) .. " by " .. (t - b) .. ", not half the height square"
    end
  end
  if not near(area, w * h) then return "the parts cover " .. area .. " of " .. (w * h) end
  local l1, b1, r1, t1 = rect(TEX[first]); local l2, b2, r2, t2 = rect(TEX[first + 3])
  if not (near(l1, L0) and near(t1, T0) and near(r2, R0) and near(b2, B0)) then return "the corners are not at the box's corners" end
  local lm, bm, rm, tm = rect(TEX[first + 4])
  if not (near(lm, L0 + h / 2) and near(rm, R0 - h / 2) and near(bm, B0) and near(tm, T0)) then return "the band is not between the round ends" end
  return nil
end
function middle(first)
  local l1, _, _, t1 = rect(TEX[first]); local _, b2, r2 = rect(TEX[first + 3])
  return (l1 + r2) / 2, (b2 + t1) / 2, r2 - l1, t1 - b2
end
-- one whole playing at sixty frames a second; what was seen on the way
function play(fx, stopAt)
  local out = { thrown = 0, bad = nil, waveW = 0, opposite = true, whiteStill = true, squareWave = true }
  fx.Play()
  out.atPlay = { pillOf(WARM, W, H, 500, 500) or false, pillOf(COOL, W, H, 500, 500) or false,
                 pillOf(WHITE, W, H, 500, 500) or false, pillOf(WAVE, W, H, 500, 500) or false }
  out.burstW, out.burstH = TEX[BURST].w, TEX[BURST].h
  local t = 0
  while fx.shown and t < 10 do
    t = t + 1 / 60
    fx.scripts.OnUpdate(fx, 1 / 60)
    if fx.shown then
      local wx, wy, ww, wh = middle(WARM); local cx, cy = middle(COOL); local hx, hy = middle(WHITE)
      out.thrown = math.max(out.thrown, math.sqrt((wx - 500) ^ 2 + (wy - 500) ^ 2))
      if not (near(wx - 500, 500 - cx) and near(wy - 500, 500 - cy)) then out.opposite = false end
      if not (near(hx, 500) and near(hy, 500)) then out.whiteStill = false end
      out.bad = out.bad or pillOf(WARM, W, H, wx, wy) or pillOf(COOL, W, H, cx, cy) or pillOf(WHITE, W, H, 500, 500)
      local vx, vy, vw, vh = middle(WAVE)
      out.bad = out.bad or pillOf(WAVE, vw, vh, 500, 500)
      if not near(vw - W, vh - H) then out.bad = out.bad or "the running light does not grow alike both ways" end
      out.waveW = math.max(out.waveW, vw)
    end
    if stopAt and t >= stopAt and fx.shown then fx.Stop() end
  end
  out.secs = t
  out.dark = true
  for _, x in ipairs(TEX) do if (x.a or 0) ~= 0 then out.dark = false end end
  return out
end
function make(w, h, o)
  TEX, FRAMES = {}, {}
  HOST = newHost(w, h)
  W, H = w, h
  local fx = EX.Flash(HOST, o)
  -- (no emblem: the warm ghost's five parts, the cool one's, the white's, the burst, the running light's five)
  WARM, COOL, WHITE, BURST, WAVE = 1, 6, 11, 16, 17
  return fx
end
''')
g = lua.eval
def ex(s): lua.execute(s)

# 1. the Merge pill: 58 by 22
ex('FX1 = make(58, 22, { pill = true })')
check('1a made unseen and dark, of twenty-one pieces', g('not FX1.shown') and g('#TEX') == 21 and all(g('TEX[%d].a' % i) == 0 for i in range(1, 22)), g('#TEX'))
check('1b every piece is added light; the corners are rounded.tga\'s four, the band plain white',
      all(g('TEX[%d].blend' % i) == 'ADD' for i in range(1, 22))
      and [list(g('TEX[%d].tc' % i).values()) for i in (1, 2, 3, 4)] == [[0, 14 / 64, 0, 14 / 64], [1 - 14 / 64, 1, 0, 14 / 64], [0, 14 / 64, 1 - 14 / 64, 1], [1 - 14 / 64, 1, 1 - 14 / 64, 1]]
      and g('TEX[1].tex') == 'M/rounded.tga' and g('TEX[5].tex') == 'Interface/Buttons/WHITE8x8' and g('TEX[5].tc') is None)
ex('A = play(FX1)')
check('1c at the Play each shape IS the pill: square round ends of half its height, the band between, no gap, nothing doubled',
      list(g('A.atPlay').values()) == [False] * 4, list(g('A.atPlay').values()))
check('1d and stays one through every frame, the ghosts moved whole, the running light grown alike both ways', g('A.bad') is None, g('A.bad'))
check('1e the ghosts are thrown 26 apart, opposite each other; the white stays on the pill', 24 < g('A.thrown') <= 26 and g('A.opposite') and g('A.whiteStill'), g('A.thrown'))
check('1f the running light reaches 140 past the pill', 58 + 130 < g('A.waveW') <= 58 + 140, g('A.waveW'))
check('1g the burst is stretched by what the pill is wider than high', g('A.burstW') == 240 + 36 and g('A.burstH') == 240, (g('A.burstW'), g('A.burstH')))
check('1h three beats of 0.6 s, dark and unseen at the end', abs(g('A.secs') - 1.8) < 0.04 and g('A.dark') and not g('FX1.shown'), g('A.secs'))
check('1i every part of the white was lit alike (the band too)', len(set(round(g('TEX[%d].maxa' % i), 6) for i in range(11, 16))) == 1 and g('TEX[15].maxa') > 0.8,
      [g('TEX[%d].maxa' % i) for i in range(11, 16)])

# 2. relabelled: wider, then narrower, then taller
ex('HOST:SetSize(86, 22); W = 86; B = play(FX1)')
check('2a the pill relabelled wider ("Click again"): the next Play is that wide', list(g('B.atPlay').values()) == [False] * 4 and g('B.bad') is None and g('B.burstW') == 240 + 64,
      (list(g('B.atPlay').values()), g('B.bad'), g('B.burstW')))
ex('HOST:SetSize(44, 22); W = 44; C = play(FX1)')
check('2b and narrower again', list(g('C.atPlay').values()) == [False] * 4 and g('C.bad') is None and g('C.burstW') == 240 + 22, (list(g('C.atPlay').values()), g('C.bad')))
ex('HOST:SetSize(60, 28); W, H = 60, 28; D = play(FX1)')
check('2c a taller pill: the round ends follow its height', list(g('D.atPlay').values()) == [False] * 4 and g('D.bad') is None, (list(g('D.atPlay').values()), g('D.bad')))

# 3. held to figures, and a host narrower than high
ex('FX3 = make(58, 22, { pill = true, w = 70, size = 20 }); HOST:SetSize(90, 30); W, H = 70, 20; E = play(FX3)')
check('3a `w` and `size` given: held to them whatever the host is', list(g('E.atPlay').values()) == [False] * 4 and g('E.bad') is None and g('E.burstW') == 240 + 50,
      (list(g('E.atPlay').values()), g('E.bad'), g('E.burstW')))
ex('FX4 = make(14, 22, { pill = true }); W = 22; F = play(FX4)')
check('3b a host narrower than high: a round shape of its height, and the burst no narrower than it is', list(g('F.atPlay').values()) == [False] * 4 and g('F.bad') is None and g('F.burstW') == 240,
      (list(g('F.atPlay').values()), g('F.bad'), g('F.burstW')))

# 4. the calmer one, put out half way, and an emblem
ex('FX5 = make(58, 22, { pill = true, beats = 1, spread = 8, burst = 70, wave = 48, gain = 0.7 }); G = play(FX5)')
check('4a the calmer one on a pill: one beat, thrown no further than asked, weaker',
      abs(g('G.secs') - 0.6) < 0.04 and 6 < g('G.thrown') <= 8 and g('G.burstW') == 70 + 36 and 58 + 40 < g('G.waveW') <= 58 + 48
      and 0.5 < g('TEX[11].maxa') <= 0.63 + 1e-6 and g('G.bad') is None, (g('G.secs'), g('G.thrown'), g('G.waveW'), g('TEX[11].maxa')))
ex('FX6 = make(58, 22, { pill = true }); I = play(FX6, 0.3)')
check('4b put out half way: gone at once, nothing left lit', abs(g('I.secs') - 0.3) < 0.04 and g('I.dark'), g('I.secs'))
ex('FX7 = make(58, 22, { pill = true, emblem = "e", emblemSize = 12 })')
check('4c with an emblem its three ghosts are made as ever, before the shapes', g('#TEX') == 24 and all(g('TEX[%d].tex' % i) == 'e' for i in (1, 2, 3)), g('#TEX'))

# 5. not asked for: the flash it always was
ex('FX8 = make(22, 22, { size = 22, shape = "c" })')
check('5a no pill asked for: five pieces and no frame but its own, the shape the picture given', g('#TEX') == 5 and g('#FRAMES') == 1 and g('TEX[1].tex') == 'c' and g('TEX[5].tex') == 'M/circle.tga',
      (g('#TEX'), g('#FRAMES')))
ex('''
FX8.Play()
SQ, T = true, 0
while FX8.shown and T < 10 do
  T = T + 1 / 60
  FX8.scripts.OnUpdate(FX8, 1 / 60)
  if TEX[5].w ~= TEX[5].h then SQ = false end
  WMAX = math.max(WMAX or 0, TEX[5].w)
end
''')
check('5b its ring of light as wide as high, 140 past the host, the burst as it was', g('SQ') and 22 + 130 < g('WMAX') <= 22 + 140 and g('TEX[4].w') == 240 and g('TEX[4].h') == 240, (g('WMAX'), g('TEX[4].w')))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
