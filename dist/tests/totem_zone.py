"""A shaman's totems in the pet area (Bars.lua, "Totems in the pet area").

Asked for on 0.1.839: "a clever and stylish way to do the shaman totems in
the pet zone so we're using that space". The game's own totem buttons sit
in a well where a pet's would; each element's disc is lit and washed in its
colour from the bottom up to the share of the totem's time that is left,
under a veil above that, with the time under it.

Run here: the block itself, against a stand-in that works out where every
frame and texture lies from its anchors (a status bar's fill from its
value), and then says, for points on a disc, what is DRAWN there: veil or
not, wash or not. The game is played three ways: a totem's times readable;
hidden, with the game able to run the bar by itself; hidden, without that.
A hidden value raises an error (counted) when anything compares or counts
with it.

    PYTHONPATH=<folder with lupa> python dist/tests/totem_zone.py [-v] [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
# the look parts 1 to 9 are played in; the file runs itself once more for the other (part 11)
LOOK = os.environ.get('TOTEM_LOOK', 'plain')
ADDON = args[0] if args else os.path.join(HERE, '..', '..')


def src(name):
    return io.open(os.path.join(ADDON, name), encoding='utf-8').read()


def part(s, a, b):
    i = s.index(a)
    return s[i:s.index(b, i)]


BARS = src('Bars.lua')
BLOCK = part(BARS, '-- ── Totems in the pet area', '-- ── end of totems in the pet area')
BLOCK = BLOCK.replace('local TZ = {', 'TZ = {', 1)

HEAD = r"""
NOW, ERR, MOUSE = 1000, 0, 0
function GetTime() return NOW end
FR = { LEFT = {0, .5}, RIGHT = {1, .5}, CENTER = {.5, .5}, TOP = {.5, 1}, BOTTOM = {.5, 0},
       TOPLEFT = {0, 1}, TOPRIGHT = {1, 1}, BOTTOMLEFT = {0, 0}, BOTTOMRIGHT = {1, 0} }
-- a hidden value: nothing may count or compare with it
local SM = {}
local function bad() ERR = ERR + 1 error("a hidden value was counted or compared with", 2) end
for _, k in ipairs({ "__add", "__sub", "__mul", "__div", "__unm", "__lt", "__le", "__concat", "__eq" }) do SM[k] = bad end
function secret(v) return setmetatable({ v = v }, SM) end
function issecretvalue(v) return getmetatable(v) == SM end
local function plain(v) if issecretvalue(v) then return v.v end return v end
local function must(v) if issecretvalue(v) then ERR = ERR + 1 error("a hidden value where the game takes none", 3) end return v end

function rect(w)
  if w.fixed then return w.fixed end
  if w.fillOf then
    local b, r = w.fillOf, rect(w.fillOf)
    local v, lo, hi = b.value or 0, b.lo or 0, b.hi or 1
    if b.timer then v = math.max(0, b.timer.start + b.timer.dur - NOW) lo, hi = 0, b.timer.dur end
    local k = hi > lo and math.max(0, math.min(1, (v - lo) / (hi - lo))) or 0
    if b.orient ~= "VERTICAL" then return { x0 = r.x0, x1 = r.x0 + (r.x1 - r.x0) * k, y0 = r.y0, y1 = r.y1 } end
    return { x0 = r.x0, x1 = r.x1, y0 = r.y0, y1 = r.y0 + (r.y1 - r.y0) * k }
  end
  if w.all then return rect(w.all) end
  if next(w.points) == nil then return { x0 = -1e6, x1 = -1e6, y0 = 0, y1 = 0 } end
  local x0, x1, y0, y1, cx, cy
  for p, a in pairs(w.points) do
    local r, f, g = rect(a.rel), FR[a.rp], FR[p]
    local ax, ay = r.x0 + (r.x1 - r.x0) * f[1] + a.x, r.y0 + (r.y1 - r.y0) * f[2] + a.y
    if g[1] == 0 then x0 = ax elseif g[1] == 1 then x1 = ax else cx = ax end
    if g[2] == 0 then y0 = ay elseif g[2] == 1 then y1 = ay else cy = ay end
  end
  local sw, sh = w.w or 0, w.h or 0
  if not x0 and not x1 then x0 = cx - sw / 2 x1 = x0 + sw elseif not x1 then x1 = x0 + sw elseif not x0 then x0 = x1 - sw end
  if not y0 and not y1 then y0 = cy - sh / 2 y1 = y0 + sh elseif not y1 then y1 = y0 + sh elseif not y0 then y0 = y1 - sh end
  return { x0 = x0, x1 = x1, y0 = y0, y1 = y1 }
end
HAS_ALPHA_BOOL, HAS_TIMER = true, true
function widget(kind, parent)
  local w = { kind = kind, parent = parent, points = {}, alpha = 1, masks = {}, shown = true, scripts = {}, level = 0 }
  function w:SetSize(a, b) self.w, self.h = must(a), must(b) end
  function w:SetHeight(b) self.h = must(b) end
  function w:SetWidth(a) self.w = must(a) end
  function w:SetPoint(p, rel, rp, x, y)
    if type(rel) == "number" or rel == nil then x, y, rel, rp = rel, rp, nil, nil end
    self.points[p] = { rel = rel or self.parent, rp = rp or p, x = must(x) or 0, y = must(y) or 0 }
  end
  function w:ClearAllPoints() self.points = {} self.all = nil end
  function w:SetAllPoints(rel) self.all = rel or self.parent end
  function w:SetFrameLevel(l) self.level = must(l) end
  function w:GetFrameLevel() return self.level end
  function w:SetFrameStrata(s) self.strata = s end
  function w:SetClipsChildren(on) self.clips = on end
  -- (the game takes a hidden number as a strength, and holds it between none and whole)
  function w:SetAlpha(a) if issecretvalue(a) and not HAS_ALPHA_NUM then error("refused") end a = plain(a) self.alpha = a < 0 and 0 or (a > 1 and 1 or a) end
  function w:GetAlpha() return self.alpha end
  if HAS_ALPHA_BOOL then
    function w:SetAlphaFromBoolean(v, a, b) if plain(v) then self.alpha = a else self.alpha = b end end
  end
  function w:SetShown(on) self.shown = must(on) and true or false end
  function w:Show() self.shown = true end
  function w:Hide() self.shown = false end
  function w:IsShown() return self.shown end
  function w:IsVisible() local p = self while p do if not p.shown then return false end p = p.parent end return true end
  function w:EnableMouse(on) if on then MOUSE = MOUSE + 1 end end
  function w:SetTexture(t) self.tex = t end
  function w:SetColorTexture(r, g, b, a) self.tex = "colour" self.color = { r, g, b, a } end
  function w:SetVertexColor(r, g, b, a) self.color = { must(r), must(g), must(b), must(a) } end
  function w:SetBlendMode(m) self.blend = m end
  function w:SetRotation(r) self.rot = must(r) end
  function w:SetTexCoord(a, b, c, d) self.tc = { must(a), must(b), must(c), must(d) } TEXCOORDS = (TEXCOORDS or 0) + 1 end
  function w:SetGradient(way, lo, hi) if type(lo) ~= 'table' or type(hi) ~= 'table' then error('not colours') end self.grad = { way = way, lo = lo, hi = hi } end
  function w:SetScale(s) self.scale = must(s) end
  function w:GetScale() return self.scale or 1 end
  function w:GetWidth() local r = rect(self) return r.x1 - r.x0 end
  function w:AddMaskTexture(m) self.masks[#self.masks + 1] = m end
  function w:CreateTexture() return widget("Texture", self) end
  function w:CreateMaskTexture() return widget("Mask", self) end
  function w:SetScript(s, f) self.scripts[s] = f end
  if not NO_ANIM then
    function w:CreateAnimationGroup()
      local g = { host = self, playing = false, anims = {} }
      function g:SetLooping(l) self.loop = l end
      function g:Play() self.playing = true PLAYED = (PLAYED or 0) + 1 end
      function g:Stop() self.playing = false end
      function g:CreateAnimation(kind)
        local a = { kind = kind, set = {} }
        setmetatable(a, { __index = function(t, k) return function(self, ...) t.set[k] = { ... } end end })
        self.anims[#self.anims + 1] = a
        return a
      end
      GROUPS = GROUPS or {}
      GROUPS[#GROUPS + 1] = g
      return g
    end
  end
  function w:RegisterEvent(e) self.events = self.events or {} self.events[e] = true EVENTS[#EVENTS + 1] = self end
  function w:RegisterUnitEvent(e) self:RegisterEvent(e) end
  function w:GetID() return self.id or 0 end
  function w:SetText(t) self.text = must(t) end
  function w:SetFormattedText(f, ...)
    local a = { ... }
    for i = 1, select("#", ...) do a[i] = plain(a[i]) end
    self.text = string.format(f, unpack(a, 1, select("#", ...)))   -- (a nil for a number raises, as in the game)
    self.byGame = true
  end
  function w:SetTextColor(r, g, b) self.color = { must(r), must(g), must(b) } end
  function w:SetShadowOffset() end
  function w:SetShadowColor() end
  if kind == "StatusBar" then
    function w:SetOrientation(o) self.orient = o end
    function w:SetStatusBarTexture(t) self.filltex = widget("Texture", self) self.filltex.fillOf = self self.filltex.tex = t end
    function w:GetStatusBarTexture() return self.filltex end
    function w:SetMinMaxValues(a, b) self.lo, self.hi = plain(a), plain(b) self.timer = nil if a == nil or b == nil then error("no limits") end end
    function w:SetValue(v) if v == nil then error("no value") end self.value = plain(v) self.timer = nil self.fedHidden = issecretvalue(v) end
    function w:SetStatusBarColor(r, g, b, a) self.filltex.color = { r, g, b, a } end
    if HAS_TIMER then
      function w:SetTimerDuration(d, interp, dir)
        if type(d) ~= "table" or not d.isDuration then error("not a duration") end
        if dir ~= Enum.StatusBarTimerDirection.RemainingTime then error("the bar would fill, not drain") end
        self.timer = { start = d.start, dur = d.dur }
      end
    end
  end
  return w
end
EVENTS = {}
function fire(e, ...) for _, f in ipairs(EVENTS) do if f.events[e] and f.scripts.OnEvent then f.scripts.OnEvent(f, e, ...) end end end
TICKERS = {}
HAS_PASS, PASS_REFUSED = true, false
HAS_ALPHA_NUM = true
function CreateColor(r, g, b, a) return { r = r, g = g, b = b, a = a } end
function hooksecurefunc(name, fn) local was = _G[name] _G[name] = function(...) was(...) fn(...) end HOOKED = (HOOKED or 0) + 1 end
function CreateFrame(kind, name, parent, template)
  local f = widget(kind, parent)
  f.level = parent and (parent.level + 1) or 0
  if name then _G[name] = f end
  local set = f.SetScript
  function f:SetScript(s, fn) set(self, s, fn) if s == "OnUpdate" then TICKERS[#TICKERS + 1] = self end end
  if kind == "Button" then AWAY = AWAY or {} AWAY[#AWAY + 1] = f end
  if template == "SecureActionButtonTemplate" then
    -- a button the game guards: nothing about it may be changed in a fight
    f.secure, f.attrs = true, {}
    local function guarded(name)
      local was = f[name]
      f[name] = function(self, ...) if FIGHT then ERR = ERR + 1 error("a guarded button was touched in a fight") end return was(self, ...) end
    end
    function f:SetAttribute(k, v) self.attrs[k] = v end
    function f:RegisterForClicks(...) self.clicks = { ... } end
    function f:SetMouseMotionEnabled(on) self.motion = on end
    function f:SetPropagateMouseMotion(on) self.propagate = on end
    if HAS_PASS then
      function f:SetPassThroughButtons(...) if PASS_REFUSED then error("refused") end self.pass = { ... } end
      guarded("SetPassThroughButtons")
    end
    for _, n in ipairs({ "SetAttribute", "SetMouseMotionEnabled", "SetShown", "Show", "Hide", "SetAllPoints", "SetFrameLevel", "EnableMouse" }) do guarded(n) end
  end
  return f
end
-- time goes by, a frame at a time
function pass(seconds, step)
  step = step or 0.05
  local n = math.floor(seconds / step + 0.5)
  for i = 1, n do
    NOW = NOW + step
    for _, f in ipairs(TICKERS) do if f.shown and f.scripts.OnUpdate then f.scripts.OnUpdate(f, step) end end
  end
end
UIParent = widget("Frame") UIParent.fixed = { x0 = 0, x1 = 1920, y0 = 0, y1 = 1080 }
Enum = { StatusBarInterpolation = { Immediate = 0 }, StatusBarTimerDirection = { ElapsedTime = 0, RemainingTime = 1 } }
T = { border = { 0.2, 0.2, 0.2 }, textDim = { 0.6, 0.6, 0.6 }, text = { 0.9, 0.9, 0.9 } }
ns = { commands = {} }
function ns.RoundedRect() return function() end end
function ns:CreateText(parent, size, color) local fs = widget("FontString", parent) fs.size = size return fs end
TIMEDL = {}
function ns.Timed(label, fn, ...) TIMED = (TIMED or 0) + 1 TIMEDL[label] = (TIMEDL[label] or 0) + 1 return fn(...) end
function ns:Print() end
MinimalUIDB = {}
FIGHT = false
function InCombatLockdown() return FIGHT end
Bars = { db = {} }
function Bars:Arrange() ARRANGED = (ARRANGED or 0) + 1 end
-- the game's totems: by element (1 fire, 2 earth, 3 water, 4 air)
-- AS THE GAME ANSWERS (seen 0.1.843): `have` is yes for an element whose slot can be used, with a
-- totem down or none; a totem that is down has a length. (NO_SLOT[slot]: an element not learned.)
TOTEM, HIDDEN, ASKED, NO_SLOT = {}, false, 0, {}
function GetTotemInfo(slot)
  ASKED = ASKED + 1
  local t = TOTEM[must(slot)]
  if t and NOW >= t.start + t.dur and not t.lingers then TOTEM[slot] = nil t = nil end
  local have, name, start, dur, icon = not NO_SLOT[slot], t and "Totem" or "", t and t.start or 0, t and t.dur or 0, 136
  if HIDDEN then return secret(have), secret(name), secret(start), secret(dur), secret(icon) end
  return have, name, start, dur, icon
end
function GetTotemTimeLeft(slot)
  local t = TOTEM[slot]
  local left = t and math.max(0, t.start + t.dur - NOW) or 0
  if HIDDEN then return secret(left) end
  return left
end
function GetTotemDuration(slot)
  local t = TOTEM[slot]
  return { isDuration = true, start = t and t.start or NOW, dur = t and t.dur or 0 }
end
-- the game's four slot buttons, on the seat SeatTotems makes: 32 wide, 41 apart
SEAT = widget("Frame", UIParent) SEAT.fixed = { x0 = 1500, x1 = 1750, y0 = 30, y1 = 70 }
Bars.totemHolder = SEAT
for i = 1, 4 do
  local b = widget("Frame", SEAT)
  b.fixed = { x0 = 1540 + (i - 1) * 41, x1 = 1540 + (i - 1) * 41 + 32, y0 = 40, y1 = 72 }
  b.level = 5
  _G["MultiCastSlotButton" .. i] = b
end
function slots(a, b, c, d)   -- which element each button is, in the game's order; 0 = not there
  for i, id in ipairs({ a, b, c, d }) do
    local sb = _G["MultiCastSlotButton" .. i]
    sb.id = id
    sb.shown = id > 0
  end
end
-- the game's two other buttons, on the seat; guarded: an addon may not move them in a fight (the game may)
MultiCastActionBarFrame = { numActiveSlots = 4 }
for _, name in ipairs({ 'MultiCastSummonSpellButton', 'MultiCastRecallSpellButton' }) do
  local b = widget('Frame', SEAT)
  b.level = 5
  for _, m in ipairs({ 'SetScale', 'SetPoint', 'ClearAllPoints' }) do
    local was = b[m]
    b[m] = function(self, ...) if FIGHT and not GAME then ERR = ERR + 1 error('a guarded button was moved in a fight') end return was(self, ...) end
  end
  _G[name] = b
end
MultiCastSummonSpellButton:SetPoint('BOTTOMLEFT', SEAT, 'BOTTOMLEFT', 3, 3)
function MultiCastRecallSpellButton_Update()   -- as the game does at every update of its bar: no clearing first
  GAME = true
  MultiCastRecallSpellButton:SetPoint('LEFT', _G['MultiCastSlotButton' .. MultiCastActionBarFrame.numActiveSlots], 'RIGHT', 8, 0)
  GAME = false
end
MultiCastRecallSpellButton_Update()
function drop(slot, dur) TOTEM[slot] = { start = NOW, dur = dur } fire("PLAYER_TOTEM_UPDATE", slot) end
function gone(slot) TOTEM[slot] = nil fire("PLAYER_TOTEM_UPDATE", slot) end

-- what is drawn at a point of disc i: is it seen at all, the veil's strength, the wash's
local function seen(w)   -- its strength through everything above it, 0 when something is hidden
  local a, p = 1, w
  while p do
    if p.shown == false then return 0 end
    a = a * (p.alpha or 1)
    p = p.parent
  end
  return a
end
local function inside(r, x, y) return x >= r.x0 - 1e-6 and x <= r.x1 + 1e-6 and y >= r.y0 - 1e-6 and y <= r.y1 + 1e-6 end
local function shaped(w, x, y)   -- inside its place, and inside the circle where its picture is the circle
  local r = rect(w)
  if not inside(r, x, y) then return false end
  if type(w.tex) == "string" and w.tex:find("circle") then
    local cx, cy, rx, ry = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2, (r.x1 - r.x0) / 2, (r.y1 - r.y0) / 2
    if rx <= 0 or ry <= 0 then return false end
    local dx, dy = (x - cx) / rx, (y - cy) / ry
    return dx * dx + dy * dy <= 1 + 1e-6
  end
  return true
end
local function through(w, x, y)   -- inside its own shape, every clipping frame above it, every mask on it
  if not shaped(w, x, y) then return false end
  local p = w.parent
  while p do if p.clips and not inside(rect(p), x, y) then return false end p = p.parent end
  for _, m in ipairs(w.masks) do if not shaped(m, x, y) then return false end end
  return true
end
function lineAt(i, fx)   -- is the line seen at this share of the disc's width, at its own height
  local o = WELL.fills[i]
  local r, l = rect(o), rect(o.line)
  return through(o.line, r.x0 + (r.x1 - r.x0) * fx, (l.y0 + l.y1) / 2) and seen(o.line) > 0.5
end
function at(i, fx, fy)
  local o = WELL.fills[i]
  local r = rect(o)
  local x, y = r.x0 + (r.x1 - r.x0) * fx, r.y0 + (r.y1 - r.y0) * fy
  local veil, wash = 0, 0
  local iv = o.idle
  for _, t in ipairs({ o.veil }) do if through(t, x, y) then veil = veil + seen(t) * (t.color and t.color[4] or 1) end end
  -- the idle veil is the idle frame's only texture
  if IDLE_TEX[i] and through(IDLE_TEX[i], x, y) then veil = veil + seen(IDLE_TEX[i]) * IDLE_TEX[i].color[4] end
  if through(o.fill, x, y) then wash = seen(o.fill) * (o.fill.color and o.fill.color[4] or 1) end
  return veil, wash
end
function lateAt(i, fx, fy, what)   -- the last-seconds warning drawn by the game: its strength at this point of disc i
  local o = WELL.fills[i]
  local L = o.late
  if not L then return 0 end
  local t = L[what or "wash"]
  local r = rect(o)
  local x, y = r.x0 + (r.x1 - r.x0) * fx, r.y0 + (r.y1 - r.y0) * fy
  if not through(t, x, y) then return 0 end
  return seen(t) * (t.color and t.color[4] or 1)
end
function motes(i)   -- each mote of disc i: where (shares of the disc), how bright, whether it is SEEN there
  local o, out = WELL.fills[i], {}
  local r = rect(o)
  for j, m in ipairs(o.motes) do
    local t = rect(m.tex)
    local x, y = (t.x0 + t.x1) / 2, (t.y0 + t.y1) / 2
    local a = (m.tex.color and m.tex.color[4] or 0) * seen(m.tex)
    out[j] = { fx = (x - r.x0) / (r.x1 - r.x0), fy = (y - r.y0) / (r.y1 - r.y0), a = a, seen = a > 0.01 and through(m.tex, x, y) }
  end
  return out
end
function level(i)   -- where the line is, as a share of the disc's height from its bottom; and its strength
  local o = WELL.fills[i]
  local r, l = rect(o), rect(o.line)
  return ((l.y0 + l.y1) / 2 - r.y0) / (r.y1 - r.y0), seen(o.line), l.y1 - l.y0, l.x0 - r.x0, l.x1 - r.x1
end
"""

AFTER = r"""
-- the idle veil: found as the idle frame's texture (the block keeps no name for it)
IDLE_TEX = {}
local mk = widget
function start(zone)
  Bars.totemZone = zone or { well = { x = 1490, y = 20, w = 256, h = 88 }, scale = 1.07, mid = 1618, x = 1500, y = 37 }
  Bars:ApplyTotemWell()
  WELL = Bars.totemWell
end
"""

fails, n = [], [0]


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra != '' and not ok else ''))


def game(alpha_bool=True, timer=True, duration=True, fx=False, can_pass=True, look=None, anim=True):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute('NO_ANIM = %s' % ('false' if anim else 'true'))
    lua.execute(HEAD)
    lua.execute('HAS_ALPHA_BOOL, HAS_TIMER, HAS_PASS = %s, %s, %s' % (str(alpha_bool).lower(), str(timer).lower(), str(can_pass).lower()))
    # (parts 1 to 6 look at the level alone: the flourishes are switched off there, and have part 7)
    lua.execute('Bars.db.totemFx = %s' % ('nil' if fx else 'false'))
    lua.execute('Bars.db.totemLook = "%s"' % (look or LOOK))
    if not duration:
        lua.execute('GetTotemDuration = nil')
    # the idle veil is the first texture made on a frame named `idle`: catch it as the block makes it
    lua.execute(r'''
local made = CreateFrame
local count = 0
function CreateFrame(kind, name, parent, template)
  local f = made(kind, name, parent, template)
  local tex = f.CreateTexture
  function f:CreateTexture(...) local t = tex(self, ...) self.firstTex = self.firstTex or t return t end
  return f
end''')
    lua.execute(BLOCK)
    lua.execute(AFTER)
    return lua


def begin(lua, ids=(2, 1, 3, 4)):
    lua.execute('slots(%d, %d, %d, %d) start()' % ids)
    lua.execute('for i = 1, 4 do IDLE_TEX[i] = WELL.fills[i].idle.firstTex end')


def at(lua, i, fx, fy):
    v, w = lua.eval('at(%d, %r, %r)' % (i, fx, fy))
    return v, w


def picture(lua, i, share, what):
    """Disc i shows a totem with `share` of its time left: clear and washed below the level, veiled above."""
    ok, why = True, ''
    for fx in (0.5, 0.3, 0.7):
        for k in range(1, 20):
            fy = k / 20.0
            if abs(fy - share) < 0.03:
                continue
            v, w = at(lua, i, fx, fy)
            below = fy < share
            good = (v < 0.01 and w > 0.1) if below else (v > 0.4 and w < 0.01)
            if not good:
                ok, why = False, 'at %.2f,%.2f veil %.2f wash %.2f (level %.2f)' % (fx, fy, v, w, share)
    if ok and not corners(lua, i):
        ok, why = False, 'something of ours shows in the corners outside the disc'
    check(what, ok, why)


def corners(lua, i):
    return all(tuple(at(lua, i, fx, fy)) == (0, 0) for fx in (0.04, 0.96) for fy in (0.04, 0.96))


def idle(lua, i, what):
    ok, why = True, ''
    for fx in (0.5, 0.3, 0.7):
        for k in range(1, 20):
            v, w = at(lua, i, fx, k / 20.0)
            if not (0.4 < v < 0.7 and w < 0.01):
                ok, why = False, 'at %.2f,%.2f veil %.2f wash %.2f' % (fx, k / 20.0, v, w)
    if ok and not corners(lua, i):
        ok, why = False, 'something of ours shows in the corners outside the disc'
    check(what, ok, why)


def text(lua, i):
    o = lua.eval('WELL.fills[%d]' % i)
    vis = lua.eval('(function() local t = WELL.fills[%d].time local a, p = 1, t while p do if p.shown == false then return 0 end a = a * (p.alpha or 1) p = p.parent end return a end)()' % i)
    return (o.time.text or '') if vis > 0.01 else ''


# ── 1. Where it sits ────────────────────────────────────────────────────────
lua = game()
Z = lua.eval('TZ.Zone')
right = lua.eval('{ x0 = 1490, x1 = 1750 }')
z = Z(right, 10, 110, 256, 88, 3, 218, False, None)
check('this game\'s six buttons: a place in the pet area', z is not None)
w = z.well
check('the well is the pet well\'s size, in the slot, on its middle', abs(w.w - 256) < 1e-6 and abs(w.h - 88) < 1e-6 and w.x >= 1490 and w.x + w.w <= 1750 and abs(w.x + w.w / 2 - 1620) < 1e-6)
k = z.scale
check('the buttons are larger than on the panel (24) and no larger than the most', 24 < 30 * k <= 30 * lua.eval('TZ.MAXK') + 1e-6, 30 * k)
left, rightx = z.x + 3 * k, z.x + 218 * k
check('the row of buttons is inside the well with room either side', left >= w.x + 11.9 and rightx <= w.x + w.w - 11.9, (left, rightx))
check('and on its middle', abs((left + rightx) / 2 - (w.x + w.w / 2)) < 1e-6 and abs(z.mid - (w.x + w.w / 2)) < 1e-6)
disc0 = z.y + 3 * k
disc1 = disc0 + 30 * k
text0 = disc0 - lua.eval('TZ.TEXT_GAP + TZ.TEXT_H')
check('disc and time are inside the well, top to bottom, with even room', text0 >= w.y + 4 and disc1 <= w.y + w.h - 4 and abs((text0 - w.y) - (w.y + w.h - disc1)) < 1e-6, (text0, disc1, w.y, w.h))
z2 = Z(right, 10, 110, 256, 88, 36, 142, False, None)
check('fewer buttons (a young shaman): as large as allowed, still on the middle', z2 is not None and abs(z2.scale - lua.eval('TZ.MAXK')) < 1e-6 and abs(z2.x + (36 + 142) / 2 * z2.scale - 1620) < 1e-6)
check('a pet out: the pet keeps its place', Z(right, 10, 110, 256, 88, 3, 218, True, None) is None)
check('asked for on the panel: on the panel', Z(right, 10, 110, 256, 88, 3, 218, False, 'panel') is None)
check('asked for in the area: in the area', Z(right, 10, 110, 256, 88, 3, 218, False, 'area') is not None)
check('no console slot: on the panel', Z(None, 10, 110, 256, 88, 3, 218, False, None) is None)
check('a slot too narrow for them: on the panel', Z(lua.eval('{ x0 = 1490, x1 = 1640 }'), 10, 110, 256, 88, 3, 218, False, None) is None)
zn = Z(lua.eval('{ x0 = 1490, x1 = 1720 }'), 10, 110, 256, 88, 3, 218, False, None)
check('a slot a little narrower: a narrower well, the row still inside it', zn is not None and abs(zn.well.w - 230) < 1e-6 and zn.x + 3 * zn.scale >= zn.well.x + 11.9 and zn.x + 218 * zn.scale <= zn.well.x + zn.well.w - 11.9)
check('nothing to seat: no place', Z(right, 10, 110, 256, 88, 0, 0, False, None) is None)

# ── 2. The time in words ────────────────────────────────────────────────────
W = lua.eval('TZ.Words')
for left_, want in ((0, ''), (-1, ''), (0.2, '1'), (9.01, '10'), (59, '59'), (59.2, '1:00'), (61, '1:01'), (120, '2:00'), (299.5, '5:00'), (600, '10:00')):
    check('%s seconds left reads "%s"' % (left_, want), W(left_) == want, W(left_))

# ── 3. Times that can be read ───────────────────────────────────────────────
lua = game()
begin(lua)
check('nothing of ours takes the mouse (clicks go to the game\'s buttons)', lua.eval('MOUSE') == 0)
check('each glass lies on its slot button, over it', all(lua.eval('(function() local a, b = rect(WELL.fills[%d]), rect(MultiCastSlotButton%d) return a.x0 == b.x0 and a.x1 == b.x1 and a.y0 == b.y0 and a.y1 == b.y1 and WELL.fills[%d].level > MultiCastSlotButton%d.level + 10 and WELL.fills[%d].strata == "MEDIUM" end)()' % (i, i, i, i, i)) for i in range(1, 5)))
check('the well is where it was sent, behind everything', lua.eval('(function() local r = rect(WELL) return r.x0 == 1490 and r.y0 == 20 and r.x1 == 1746 and r.y1 == 108 and WELL.strata == "BACKGROUND" end)()'))
for i in range(1, 5):
    idle(lua, i, 'no totem down: disc %d is under the veil, no wash' % i)
check('and no time is written', all(text(lua, i) == '' for i in range(1, 5)))
lua.execute('drop(1, 120) pass(0.1)')
picture(lua, 2, 1.0, 'a fire totem just dropped (the second button is fire): its disc is clear and washed, whole')
idle(lua, 1, 'the earth disc beside it stays as it was')
check('the time under it: 2:00', text(lua, 2) == '2:00', text(lua, 2))
fill = lua.eval('WELL.fills[2].fill')
check('the wash is fire\'s colour, added light, faint', fill.color[1] > fill.color[2] > fill.color[3] and fill.blend == 'ADD' and 0.15 <= fill.color[4] <= 0.4)
lua.execute('pass(30.4)')
picture(lua, 2, 89.5 / 120, 'thirty seconds on: lit up to three quarters, veiled above')
lv = lua.eval('level(2)')
check('the line is at that level, a line\'s thickness, across the disc', abs(lv[0] - 89.5 / 120) < 0.01 and lv[1] > 0.8 and 1 <= lv[2] <= 2 and abs(lv[3]) < 1e-6 and abs(lv[4]) < 1e-6, tuple(lv))
check('the line is seen across the disc and not in the square\'s corners beside it', lua.eval('lineAt(2, 0.5)') is True and lua.eval('lineAt(2, 0.3)') is True and lua.eval('lineAt(2, 0.03)') is False and lua.eval('lineAt(2, 0.97)') is False)
check('the time under it: 1:30', text(lua, 2) == '1:30', text(lua, 2))
tc = lua.eval('WELL.fills[2].time.color')
check('written in a soft tone of the element', tc[1] > tc[3] and min(tc[1], tc[2], tc[3]) >= 0.5, tuple(tc.values()))
lua.execute('pass(60)')
picture(lua, 2, 29.5 / 120, 'ninety seconds on: a quarter')
check('the time under it: 30', text(lua, 2) == '30', text(lua, 2))
lua.execute('pass(22)')
tc = lua.eval('WELL.fills[2].time.color')
check('eight seconds left: the time in the warning red', text(lua, 2) == '8' and tc[1] > 0.9 and tc[2] < 0.5, (text(lua, 2), tuple(tc.values())))
lua.execute('drop(3, 60) pass(0.1)')
picture(lua, 3, 1.0, 'a water totem dropped meanwhile: the third disc, whole')
f3 = lua.eval('WELL.fills[3].fill')
check('in water\'s colour', f3.color[3] > f3.color[2] > f3.color[1])
lua.execute('pass(8.5)')
idle(lua, 2, 'the fire totem\'s time is up with no word from the game: asked once, the disc is under the veil again')
check('its time is gone', text(lua, 2) == '')
asked = lua.eval('ASKED')
lua.execute('pass(5)')
check('a totem down is not asked about at every look', lua.eval('ASKED') - asked <= 2, lua.eval('ASKED') - asked)
picture(lua, 3, (60 - 13.6) / 60, 'the water totem goes on draining')
check('its time: 47', text(lua, 3) == '47', text(lua, 3))
lua.execute('gone(3) pass(0.1)')
idle(lua, 3, 'recalled: the disc is under the veil at once')
lua.execute('drop(2, 120) pass(10) drop(2, 120) pass(0.1)')
picture(lua, 1, 1.0, 'dropped again while still down: full again')
lua.execute('TOTEM[4] = { start = NOW, dur = 0, lingers = true } fire("PLAYER_TOTEM_UPDATE", 4) pass(0.2)')
idle(lua, 4, 'a yes from the game with a start and no length is not a totem: under the veil')
check('and no time under it', text(lua, 4) == '')
check('the record says what that yes was, once', (lua.eval('MinimalUIDB.totemdiag["read: a yes with nothing down (the slot is there, no totem)"]') or 0) == 1)
lua.execute('NO_SLOT[3] = true gone(3) pass(0.2)')
idle(lua, 3, 'and a no is nothing down, as before')
check('nothing raised an error on the way', lua.eval('ERR') == 0, lua.eval('ERR'))
check('the looks are counted for /men perf', (lua.eval('TIMED') or 0) > 100)
check('the record says they were read plain', (lua.eval('MinimalUIDB.totemdiag["plain: read and drawn by us"]') or 0) >= 1)

# a totem that lingers past its time (the game says it is still there): asked once, not at every look
lua = game()
begin(lua)
lua.execute('TOTEM[1] = { start = NOW, dur = 5, lingers = true } fire("PLAYER_TOTEM_UPDATE", 1) pass(6)')
a0 = lua.eval('ASKED')
lua.execute('pass(5)')
check('time up but still reported down: asked once more, not ten times a second', lua.eval('ASKED') - a0 <= 1, lua.eval('ASKED') - a0)
check('and it reads empty, with no time', text(lua, 2) == '' and lua.eval('level(2)')[0] < 0.01)

# ── 4. Hidden times ─────────────────────────────────────────────────────────
for label, kw in (('the game runs the bar', dict()),
                  ('no duration to hand over', dict(duration=False)),
                  ('a bar that takes no duration', dict(timer=False))):
    lua = game(**kw)
    begin(lua)
    lua.execute('HIDDEN = true drop(1, 120) pass(0.1)')
    picture(lua, 2, 1.0, 'hidden, %s: a fire totem dropped, its disc whole' % label)
    idle(lua, 1, 'hidden, %s: the earth disc with no totem is under the veil' % label)
    lua.execute('pass(30.4)')
    picture(lua, 2, 89.5 / 120, 'hidden, %s: thirty seconds on, three quarters' % label)
    check('hidden, %s: the seconds are written by the game' % label, text(lua, 2) in ('89', '90') and lua.eval('WELL.fills[2].time.byGame') is True, text(lua, 2))
    check('hidden, %s: the earth disc has no time under it' % label, text(lua, 1) == '')
    bar = lua.eval('WELL.fills[2].bar')
    if kw:
        check('hidden, %s: the hidden numbers go straight into the bar' % label, bar.fedHidden is True and bar.timer is None)
    else:
        check('hidden, %s: by its own clock, nothing fed by us' % label, bar.timer is not None)
    lua.execute('gone(1) pass(0.1)')
    idle(lua, 2, 'hidden, %s: recalled, under the veil' % label)
    check('hidden, %s: no time under it' % label, text(lua, 2) == '')
    check('hidden, %s: nothing counted or compared a hidden value' % label, lua.eval('ERR') == 0, lua.eval('ERR'))
    check('hidden, %s: the record says so' % label, (lua.eval('MinimalUIDB.totemdiag["hidden: left to the game"]') or 0) >= 1)
    lua.execute('HIDDEN = false drop(1, 60) pass(15.5)')
    picture(lua, 2, 44.5 / 60, 'hidden, %s: readable again (the fight over), drawn by us' % label)
    check('hidden, %s: and the time in words again' % label, text(lua, 2) == '45', text(lua, 2))

# no lighting by a yes-or-no on this client: the level alone carries it
lua = game(alpha_bool=False)
begin(lua)
lua.execute('HIDDEN = true fire("PLAYER_TOTEM_UPDATE", 1) pass(0.2)')
idle(lua, 2, 'hidden, no yes-or-no lighting: no totem, the veil covers the whole disc all the same')
lua.execute('drop(1, 100) pass(50)')
picture(lua, 2, 0.5, 'hidden, no yes-or-no lighting: half its time left, half lit')
check('hidden, no yes-or-no lighting: nothing raised', lua.eval('ERR') == 0)

# ── 5. Following the game's buttons ─────────────────────────────────────────
lua = game()
begin(lua, (2, 1, 0, 0))
check('two elements learned: two glasses, the other two unseen', lua.eval('WELL.fills[1].shown and WELL.fills[2].shown and not WELL.fills[3].shown and not WELL.fills[4].shown'))
lua.execute('slots(2, 1, 3, 0) pass(0.2)')
check('a third learned (the game\'s buttons changed, no word to us): its glass is there at the next look', lua.eval('WELL.fills[3].shown == true and WELL.fills[3].slot == 3'))
lua.execute('drop(3, 60) pass(0.1)')
picture(lua, 3, 1.0, 'and shows its totem')
lua.execute('slots(2, 1, 3, 4) fire("UPDATE_MULTI_CAST_ACTIONBAR") ')
check('a fourth, with the game\'s word: there at once', lua.eval('WELL.fills[4].shown == true and WELL.fills[4].slot == 4'))
lua.execute('SEAT.shown = false pass(0.2)')
check('the game\'s buttons away (a vehicle): the well goes with them', lua.eval('WELL.shown') is False)
lua.execute('SEAT.shown = true pass(0.2)')
check('and comes back with them', lua.eval('WELL.shown') is True)
lua.execute('FIGHT = true SEAT.shown = false pass(0.2)')
check('in a fight too (the well is a plain frame)', lua.eval('WELL.shown') is False)
lua.execute('FIGHT = false SEAT.shown = true pass(0.2) Bars.totemZone = nil Bars:ApplyTotemWell()')
a0 = lua.eval('ASKED')
lua.execute('drop(1, 60) pass(2)')
check('sent back to the panel: the well is put away and nothing is looked at any more', lua.eval('WELL.shown') is False and lua.eval('ASKED') == a0, lua.eval('ASKED') - a0)
lua.execute('start() pass(0.2)')
picture(lua, 2, (60 - 2.2) / 60, 'back in the area: the totem that was dropped meanwhile is shown')

# the command
lua.execute('Bars.db.totemPlace = nil ns.commands.totems("panel")')
check('/men totems panel: kept, and laid out again', lua.eval('Bars.db.totemPlace') == 'panel' and lua.eval('ARRANGED') == 1)
lua.execute('FIGHT = true ns.commands.totems("area")')
check('not in a fight', lua.eval('Bars.db.totemPlace') == 'panel' and lua.eval('ARRANGED') == 1)
lua.execute('FIGHT = false ns.commands.totems("area") ns.commands.totems("") ns.commands.totems("nonsense")')
check('/men totems area: kept; a bare /men totems changes nothing', lua.eval('Bars.db.totemPlace') == 'area' and lua.eval('ARRANGED') == 2)

# a glass that cannot be built leaves the buttons working
lua = game()
raised = False
try:
    lua.execute('slots(2, 1, 3, 4) local r = ns.RoundedRect ns.RoundedRect = function() error("no art") end Bars.totemZone = { well = { x = 0, y = 0, w = 10, h = 10 } } Bars:ApplyTotemWell()')
except Exception:
    raised = True
check('the well failing to build is kept as a record and raises nothing', not raised and lua.eval('Bars.totemWell') is None and 'no art' in (lua.eval('MinimalUIDB.totemfail') or ''))

# ── 6. Where the layout uses it ─────────────────────────────────────────────
ARR = part(BARS, 'function Bars:Arrange()', '-- ── Pet area')
check('the layout asks for a place in the pet area, with the pet and the setting', 'totemZone = slots and TZ.Zone(slots.right, slots.y0, slots.y1, orbUnitW + 20, orbD + 16,' in ARR and 'pet and true or false, db.totemPlace)' in ARR)
check('in the area they take no room beside the stances', 'if cs and not totemZone then totemW = (totemR - totemL) * totemK + 6 end' in ARR)
check('nor lift the Quick Buff pill and the party', ARR.index('if totemZone and shown then') < ARR.index('elseif cs and shown then') < ARR.index('self.stanceLift = math.max(self.stanceLift, STANCE + 8)'))
check('the well is laid out with the others', 'self:ApplyTotemWell()' in ARR)
SEATSRC = part(BARS, 'function Bars:SeatTotems()', '-- ── Totems in the pet area')
check('a pet coming or going lays it out again', 'pcall(ev.RegisterUnitEvent, ev, "UNIT_PET", "player")' in SEATSRC)
line = [l for l in SEATSRC.splitlines() if l.strip().startswith('local hx = ')]
check('the seat is put by its middle in the area', len(line) == 1)
if line:
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    f = lua.eval('function(seat, span, k) ' + line[0] + ' return hx end')
    try:
        hx = f(lua.eval('{ mid = 1618 }'), lua.eval('{ l = 3, r = 218 }'), 1.07)
    except Exception:
        hx = 1e9
    check('so the buttons\' middle is the well\'s middle', abs(hx + (3 + 218) / 2 * 1.07 - 1618) < 1e-6, hx)
    hx = f(lua.eval('{ right = 600 }'), lua.eval('{ l = 3, r = 218 }'), 0.8)
    check('and on the panel by its right end, as before', abs(hx + 218 * 0.8 - 600) < 1e-6, hx)
PANEL = src('Panel.lua')
check('a choice in the settings (a dropdown), found by the search, with a help line', '{ "Totems", kind = "dropdown"' in PANEL and '["Totems"] = "' in PANEL and '"/men totems [area | panel' in PANEL and 'cmd("totems", k)' in PANEL)
check('the guide has a card for it', '{ "Totems",' in src('Guide.lua') and 'cmd = "/men totems"' in src('Guide.lua'))

# ── 7. The flourishes ───────────────────────────────────────────────────────
def lvl(lua, i):
    return lua.eval('level(%d)' % i)[0]


def fxgame(**kw):
    lua = game(fx=True, **kw)
    begin(lua)
    return lua


# a totem pours in
lua = fxgame()
check('nothing down: the effects\' own frame is asleep', lua.eval('WELL.fx.shown') is False)
lua.execute('drop(1, 120)')
check('a totem dropped: it wakes at once', lua.eval('WELL.fx.shown') is True)
check('and the glass starts empty, under the veil', lvl(lua, 2) < 0.01 and at(lua, 2, 0.5, 0.5)[0] > 0.4, (lvl(lua, 2), tuple(at(lua, 2, 0.5, 0.5))))
check('with its time already under it', text(lua, 2) == '2:00', text(lua, 2))
seq = []
for _ in range(12):
    lua.execute('pass(0.05)')
    seq.append(lvl(lua, 2))
check('the level rises, never falls back on the way, and is full within six tenths of a second', all(b >= a - 1e-9 for a, b in zip(seq[:8], seq[1:8])) and seq[1] < 0.6 and 0.05 < seq[3] < 0.98 and all(v > 0.98 for v in seq[8:]), [round(v, 3) for v in seq])
picture(lua, 2, (120 - 0.6) / 120, 'poured: the picture is as without the effects')

# four at once, one after another
lua = fxgame()
lua.execute('drop(2, 120) drop(1, 120) drop(3, 120) drop(4, 120) pass(0.25)')
four = [lvl(lua, i) for i in (1, 2, 3, 4)]
check('four dropped together pour one after another, left to right', four[0] > four[1] > four[2] > four[3] and four[3] < 0.5, [round(v, 2) for v in four])
lua.execute('pass(0.6)')
check('and all are full a moment later', all(lvl(lua, i) > 0.98 for i in (1, 2, 3, 4)))

# the flash and the rocking line
lua = fxgame()
lua.execute('drop(1, 120) pass(0.15)')
fl = lua.eval('WELL.fills[2].flash')
same = lua.eval('(function() local a, b = rect(WELL.fills[2].flash), rect(WELL.fills[2]) return a.x0 == b.x0 and a.x1 == b.x1 and a.y0 == b.y0 and a.y1 == b.y1 end)()')
check('the disc flashes its colour: added light, the disc\'s own shape, not past it', fl.color[4] > 0.15 and fl.color[1] > fl.color[3] and fl.blend == 'ADD' and 'circle' in fl.tex and same, tuple(fl.color.values()))
check('the earth disc beside it does not flash', lua.eval('WELL.fills[1].flash.color[4]') == 0)
rots = []
for _ in range(10):
    lua.execute('pass(0.05)')
    rots.append(lua.eval('WELL.fills[2].line.rot') or 0)
check('the line rocks, a little', max(rots) > 0.005 and min(rots) < -0.005 and max(abs(r) for r in rots) <= lua.eval('TZ.ROCK') + 1e-9, [round(r, 3) for r in rots])
check('the flash is over in half a second', lua.eval('WELL.fills[2].flash.color[4]') == 0)
lua.execute('pass(1.2)')
check('then the line lies flat again, the flash still gone', (lua.eval('WELL.fills[2].line.rot') or 0) == 0 and lua.eval('WELL.fills[2].flash.color[4]') == 0)

# what moves in the liquid: each element its own way (the sums alone)
MA, K = lua.eval('TZ.MoteAt'), lua.eval('TZ.MOTE')
m = lua.eval('{ life = 2, ph = 0.4, x0 = 0.5, y0 = 0.5, dir = 1, t0 = 0 }')
p1 = {e: MA(K[e], m, 0.4) for e in (1, 2, 3, 4)}
p2 = {e: MA(K[e], m, 1.2) for e in (1, 2, 3, 4)}
check('fire: embers rise', p2[1][1] - p1[1][1] > 0.3)
check('water: bubbles rise, slower than embers', 0.1 < p2[3][1] - p1[3][1] < p2[1][1] - p1[1][1])
check('earth: grains sink', p2[2][1] - p1[2][1] < -0.08)
check('air: wisps go across', abs(p2[4][0] - p1[4][0]) > 0.3 and abs(p2[4][1] - p1[4][1]) < 0.1)
check('none pops in or out: nothing at its first and last moment, something between', all(MA(K[e], m, 0)[2] == 0 and MA(K[e], m, 2)[2] == 0 and MA(K[e], m, 2.5)[2] == 0 and MA(K[e], m, 1)[2] > (0.15 if e == 1 else 0.9) for e in (1, 2, 3, 4)))
check('each comes and goes softly: next to nothing just after its first and just before its last moment', all(MA(K[e], m, 0.02)[2] < 0.1 and MA(K[e], m, 1.98)[2] < 0.1 for e in (1, 2, 3, 4)))
check('an ember flickers, the others do not', len({round(MA(K[1], m, 1 + t / 50.0)[2], 2) for t in range(8)}) > 4 and all(abs(MA(K[e], m, 1.02)[2] - MA(K[e], m, 1)[2]) < 0.01 for e in (2, 3, 4)))
check('none is brighter than its measure', all(0 <= MA(K[e], m, t / 10.0)[2] <= 1 for e in (1, 2, 3, 4) for t in range(0, 21)))

# and in a glass: seen only in the liquid, only in the disc
for el, btn in ((3, 3), (1, 2), (2, 1), (4, 4)):
    lua = fxgame()
    lua.execute('drop(%d, 12) pass(0.6)' % el)
    seen_n = above = out = hidden_above = 0
    for _ in range(190):
        lua.execute('pass(0.05)')
        lv = lvl(lua, btn)
        for mt in lua.eval('motes(%d)' % btn).values():
            d2 = (mt.fx - 0.5) ** 2 + (mt.fy - 0.5) ** 2
            if mt.seen:
                seen_n += 1
                if mt.fy > lv + 0.02:
                    above += 1
                if d2 > 0.25 + 1e-6:
                    out += 1
            elif mt.a > 0.01 and mt.fy > lv + 0.02:
                hidden_above += 1
    name = {1: 'fire', 2: 'earth', 3: 'water', 4: 'air'}[el]
    check('%s: its motes are seen, and only in the liquid, only in the disc' % name, seen_n > 20 and above == 0 and out == 0, (seen_n, above, out))
    if el in (1, 3):
        check('%s: those that rise past the level are not seen there' % name, hidden_above > 0, hidden_above)
sz = lua.eval('(function() local t = rect(WELL.fills[4].motes[1].tex) return (t.x1 - t.x0) / (t.y1 - t.y0) end)()')
check('air\'s wisps are long, the others round', sz > 2 and abs(lua.eval('(function() fxw = nil local t = rect(WELL.fills[1].motes[1].tex) return (t.x1 - t.x0) - (t.y1 - t.y0) end)()')) < 1e-6, sz)

# the last seconds
lua = fxgame()
lua.execute('drop(1, 30) pass(15)')
tops = []
for _ in range(20):
    lua.execute('pass(0.05)')
    tops.append(lua.eval('WELL.fills[2].top.alpha'))
check('fifteen seconds left: the line and the time are steady', min(tops) == 1 and max(tops) == 1)
lua.execute('pass(6)')
tops = []
for _ in range(30):
    lua.execute('pass(0.05)')
    tops.append(lua.eval('WELL.fills[2].top.alpha'))
check('under ten: they pulse, never wholly out', min(tops) < 0.75 and max(tops) > 0.9 and min(tops) >= 0.55, (min(tops), max(tops)))
check('and the time is still written', text(lua, 2) != '')

# taken away: the glass runs dry
lua = fxgame()
lua.execute('drop(1, 120) pass(30) gone(1)')
check('a totem taken away: its time goes at once', text(lua, 2) == '')
l0 = lvl(lua, 2)
seq = []
for _ in range(2):
    lua.execute('pass(0.05)')
    seq.append(lvl(lua, 2))
veil = at(lua, 2, 0.5, 0.05)[0]
check('and the veil comes back over the liquid as it goes: some of it, not yet all', 0.05 < veil < lua.eval('TZ.VEIL') - 0.05, veil)
lua.execute('drop(3, 60)')
mid = lvl(lua, 2)
check('word of another element meanwhile neither cuts it short nor starts it again', lua.eval('WELL.fills[2].mode') == 'drain' and abs(mid - seq[-1]) < 1e-9 and mid > 0.05, (lua.eval('WELL.fills[2].mode'), mid))
for _ in range(3):
    lua.execute('pass(0.05)')
    seq.append(lvl(lua, 2))
check('the level falls away, quickly, never back up', 0.6 < l0 < 0.8 and all(b <= a + 1e-9 for a, b in zip([l0] + seq, seq)) and 0 < seq[1] < l0 - 0.1 and seq[-1] < 0.15, (round(l0, 2), [round(v, 2) for v in seq]))
lua.execute('pass(0.3)')
idle(lua, 2, 'then the disc is under the veil, as any without a totem')
check('and at rest', lua.eval('WELL.fills[2].mode') is None and (lua.eval('WELL.fills[2].line.rot') or 0) == 0)
lua.execute('pass(5) drop(1, 120) pass(0.02)')
before = lvl(lua, 3)
lua.execute('pass(1)')
check('a totem standing is not poured again when another is dropped', before > 0.85 and lvl(lua, 3) > 0.85, before)
lua.execute('gone(1) pass(0.1) drop(1, 120) pass(0.7)')
picture(lua, 2, (120 - 0.7) / 120, 'dropped again while running dry: poured again, whole')
lua.execute('gone(1) gone(3) pass(0.6)')
ran = lua.eval('TIMEDL["totem effects"]')
lua.execute('pass(2)')
check('nothing down any more: the effects\' frame sleeps and nothing runs each frame', lua.eval('WELL.fx.shown') is False and lua.eval('TIMEDL["totem effects"]') == ran)
lua = fxgame()
lua.execute('drop(1, 5) pass(5.6)')
check('a totem whose time ran out is simply gone (nothing left to run dry)', lua.eval('WELL.fills[2].mode') is None, lua.eval('WELL.fills[2].mode'))
lua.execute('pass(0.4)')
idle(lua, 2, 'a totem whose time ran out: under the veil, no show made of it')

# switched off while it runs
lua = fxgame()
lua.execute('drop(1, 120) pass(1) ns.commands.totems("fx") pass(0.2)')
check('/men totems fx: off, kept', lua.eval('Bars.db.totemFx') is False)
check('everything comes to rest: no motes, the line flat and steady, the frame asleep', lua.eval('WELL.fx.shown') is False and all(mt.a == 0 for mt in lua.eval('motes(2)').values()) and (lua.eval('WELL.fills[2].line.rot') or 0) == 0 and lua.eval('WELL.fills[2].top.alpha') == 1 and lua.eval('WELL.fills[2].flash.color[4]') == 0)
picture(lua, 2, (120 - 1.2) / 120, 'the level itself goes on as before')
lua.execute('drop(3, 60) pass(0.1)')
picture(lua, 3, (60 - 0.1) / 60, 'off: a totem dropped is whole at once, no pour')
lua.execute('gone(3) pass(0.1)')
idle(lua, 3, 'off: taken away, under the veil at once')
lua.execute('ns.commands.totems("fx") drop(3, 60)')
check('and on again: the next one pours', lua.eval('Bars.db.totemFx') is True and lvl(lua, 3) < 0.01)
lua = fxgame()
lua.execute('drop(1, 120) pass(30) gone(1) pass(0.1) ns.commands.totems("fx") pass(0.15)')
idle(lua, 2, 'switched off while a glass runs dry: it is under the veil, not stuck half way')

# hidden times: the flourishes that need no reading
lua = fxgame()
lua.execute('HIDDEN = true drop(1, 120) pass(0.15)')
picture(lua, 2, 1.0, 'hidden: a totem dropped is whole (the game runs the level; no pour of ours)')
check('hidden: the word names the element, so its disc flashes; no other does', lua.eval('WELL.fills[2].flash.color[4]') > 0.1 and lua.eval('WELL.fills[1].flash.color[4]') == 0)
seen_n = 0
for _ in range(80):
    lua.execute('pass(0.05)')
    seen_n += sum(1 for mt in lua.eval('motes(2)').values() if mt.seen)
check('hidden: embers move in it', seen_n > 10, seen_n)
check('hidden: nothing moves in the earth disc, which has no totem', all(not mt.seen for mt in lua.eval('motes(1)').values()))
lua.execute('fire("PLAYER_TOTEM_UPDATE", secret(1)) pass(0.2) gone(1) pass(0.5)')
idle(lua, 2, 'hidden: taken away, under the veil')
check('hidden: nothing was counted or compared on the way, a hidden element number included', lua.eval('ERR') == 0, lua.eval('ERR'))

# ── 8. One totem away by a right-click ──────────────────────────────────────
lua = game()
begin(lua, (2, 1, 3, 0))
lua.execute('TZ.Dismiss()')
ok = True
for i, el in ((1, 2), (2, 1), (3, 3)):
    b = lua.eval('MeniscusTotemAway%d' % i)
    good = (b is not None and b.secure and b.shown is True and lua.eval('MeniscusTotemAway%d.parent == SEAT' % i)
            and lua.eval('(function() local a, c = rect(MeniscusTotemAway%d), rect(MultiCastSlotButton%d) return a.x0 == c.x0 and a.x1 == c.x1 and a.y0 == c.y0 and a.y1 == c.y1 end)()' % (i, i))
            and b.level > lua.eval('MultiCastSlotButton%d.level' % i)
            and list(b.clicks.values()) == ['RightButtonUp'] and b.attrs['useOnKeyDown'] is False
            and b.attrs['type2'] == 'destroytotem' and b.attrs['totem-slot'] == el and b.attrs['type'] is None and b.attrs['type1'] is None
            and list(lua.eval('MeniscusTotemAway%d.pass' % i).values()) == ['LeftButton']
            and b.motion is False)
    ok = ok and good
check('a guarded button over each learned element: the right button only, on release, takes that element\'s totem away; the left button and the mouse\'s presence pass through', ok)
check('none over an element not learned', lua.eval('MeniscusTotemAway4.shown') is False)
lua.execute('slots(2, 1, 3, 4) TZ.Dismiss()')
check('learned later: its button is there, for its element', lua.eval('MeniscusTotemAway4.shown') is True and lua.eval('MeniscusTotemAway4.attrs["totem-slot"]') == 4)
check('made once', lua.eval('#AWAY') == 4)
lua.execute('FIGHT = true slots(2, 1, 0, 0) pcall(TZ.Dismiss) pcall(TZ.Dismiss)')
check('in a fight nothing guarded is touched', lua.eval('ERR') == 0 and lua.eval('MeniscusTotemAway3.shown') is True)
lua.execute('FIGHT = false TZ.Dismiss()')
check('and it is put right after', lua.eval('MeniscusTotemAway3.shown') is False and lua.eval('MeniscusTotemAway4.shown') is False and lua.eval('MeniscusTotemAway1.shown') is True)
lua = game()
begin(lua)
lua.execute('FIGHT = true pcall(TZ.Dismiss)')
check('first asked for in a fight: nothing is made', lua.eval('MeniscusTotemAway1') is None and lua.eval('ERR') == 0)
for label, setup in (('a game with no passing on of clicks', dict(can_pass=False)), ('a game that refuses it', dict())):
    lua = game(**setup)
    begin(lua)
    if not setup:
        lua.execute('PASS_REFUSED = true')
    lua.execute('TZ.Dismiss() TZ.Dismiss()')
    taking = [b for b in (lua.eval('AWAY') or {}).values() if b.shown]
    check('%s: no button of ours lies over the totems (a left click must reach them)' % label, len(taking) == 0 and lua.eval('TZ.noDismiss') is True and lua.eval('#AWAY') == 1, len(taking))
    check('%s: the record says so' % label, any('left out' in str(k) for k in (lua.eval('MinimalUIDB.totemdiag') or {}).keys()))
check('the layout makes them with the seat', 'safe(function() Bars:SeatTotems() end)\n        safe(TZ.Dismiss)' in ARR)
check('the effects have a switch, found by the search; the help line and the guide speak of both', '{ "Totem effects", kind = "switch"' in PANEL and '["Totem effects"] = "' in PANEL and 'cmd("totems", "fx")' in PANEL and '/men totems [area | panel | orbs | plain | fx]' in PANEL and 'Right-click an orb to take its totem away' in src('Guide.lua'))

# ── 9. The record ───────────────────────────────────────────────────────────
# (seen 2026-12-03: seven lines an old version kept under the same name were printed with today's counts)
OLD = 'MinimalUIDB.totemdiag = { "v0.1.764 19:49:12", "shown true slots 1 page 1 panel true", "seat 477 119 err nil", ["plain: read and drawn by us"] = 2 }'
lua = game()
lua.execute(OLD)
begin(lua)
lua.execute('ns.commands.totems("")')
check('asked for: an old version\'s lines under the same name are gone, the counts kept', lua.eval('MinimalUIDB.totemdiag[1]') is None and lua.eval('MinimalUIDB.totemdiag[3]') is None and lua.eval('MinimalUIDB.totemdiag["plain: read and drawn by us"]') == 2)
lua = game()
lua.execute(OLD)
begin(lua)
lua.execute('drop(1, 120)')
check('and at the first thing noted, the same', lua.eval('MinimalUIDB.totemdiag[1]') is None and lua.eval('MinimalUIDB.totemdiag["plain: read and drawn by us"]') == 3)
lua.execute('FIGHT = true gone(1) pass(0.2) drop(1, 120) drop(3, 60)')
check('a totem read plain in a fight is counted as that', lua.eval('MinimalUIDB.totemdiag["plain: read and drawn by us, in a fight"]') == 2 and lua.eval('MinimalUIDB.totemdiag["plain: read and drawn by us"]') == 3, dict(lua.eval('MinimalUIDB.totemdiag')))
lua.execute('FIGHT = false gone(3) pass(0.2) HIDDEN = true FIGHT = true fire("PLAYER_TOTEM_UPDATE", 1)')
check('and one hidden in a fight as that', lua.eval('MinimalUIDB.totemdiag["hidden: left to the game, in a fight"]') == 4 and lua.eval('MinimalUIDB.totemdiag["hidden: left to the game"]') is None, dict(lua.eval('MinimalUIDB.totemdiag')))

# ── 10. The orbs ────────────────────────────────────────────────────────────
# where they sit: the four elements alone decide the size
lua = game(look='orbs')
Z = lua.eval('TZ.Zone')
slot = lua.eval('{ x0 = 1000, x1 = 1252 }')
z = Z(slot, 100, 188, 252, 88, 36, 180, False, None, True)
plain = Z(slot, 100, 188, 252, 88, 3, 218, False, None)
D = 30 * z.scale
check('as orbs the elements are half as large again as the plain discs in the same well', z is not None and z.orbs is True and D > 45 and D > 1.4 * 30 * plain.scale and z.scale <= lua.eval('TZ.ORB_MAXK') + 1e-9, (D, 30 * plain.scale))
left, rightx = z.x + 36 * z.scale, z.x + 180 * z.scale
check('the four are inside the well with room either side, on its middle', left >= z.well.x + 11.9 and rightx <= z.well.x + z.well.w - 11.9 and abs((left + rightx) / 2 - 1126) < 1e-6 and z.mid == 1126, (left, rightx))
bottom = z.y + 3 * z.scale
chip0 = bottom + 1 - lua.eval('TZ.CHIP_H') / 2
rim0 = z.rimY - z.rimD / 2
check('room below for the time chips and above for the two rim discs, the orbs centred between', chip0 >= z.well.y + 4 and bottom + D <= rim0 - 4 and abs((bottom - (z.well.y + 11)) - (rim0 - 4 - (bottom + D))) < 1e-6, (chip0, bottom, bottom + D, rim0))
check('the rim is the well\'s top edge', z.rimY == z.well.y + z.well.h and z.rimD == lua.eval('TZ.RIM_D'))
z2 = Z(slot, 100, 188, 252, 88, 36, 104, False, None, True)
check('two elements (a young shaman): as large as orbs may be, on the middle', abs(z2.scale - lua.eval('TZ.ORB_MAXK')) < 1e-9 and abs(z2.x + 70 * z2.scale - 1126) < 1e-6)
zl = Z(slot, 100, 150, 252, 50, 36, 180, False, None, True)
check('a low well: the orbs are no taller than the room between rim and chips', zl is not None and 30 * zl.scale <= 50 - 26 + 1e-6, zl and zl.scale)
check('too low for them at all, a pet out, or asked for on the panel: no place', Z(slot, 100, 145, 252, 45, 36, 180, False, None, True) is None and Z(slot, 100, 188, 252, 88, 36, 180, True, None, True) is None and Z(slot, 100, 188, 252, 88, 36, 180, False, 'panel', True) is None)

# the glass itself
begin(lua)
check('the glasses are orbs', all(lua.eval('WELL.fills[%d].orb' % i) is True for i in range(1, 5)) and lua.eval('WELL.fills == WELL.orbSet'))
check('nothing of them takes the mouse', lua.eval('MOUSE') == 0)
for i, el in ((1, 2), (2, 1), (3, 3), (4, 4)):
    c = lua.eval('TZ.COLOR[%d]' % el)
    ring = lua.eval('WELL.fills[%d].ring' % i)
    ok = (ring.color[4] > 0.8 and all(abs(ring.color[j] - c[j] * 0.85) < 1e-6 for j in (1, 2, 3)) and 'orb_rim' in ring.tex
          and lua.eval('(function() local a, b = rect(WELL.fills[%d].ring), rect(WELL.fills[%d]) return a.x0 == b.x0 - 1 and a.x1 == b.x1 + 1 and a.y0 == b.y0 - 1 and a.y1 == b.y1 + 1 end)()' % (i, i)))
    check('orb %d: its ring is its element\'s colour with no totem down, on the orb\'s edge' % i, ok, tuple(ring.color.values()))
SEEN = '(function(t) local a, p = 1, t while p do if p.shown == false then return 0 end a = a * (p.alpha or 1) p = p.parent end return a end)'
gl = lua.eval('WELL.fills[2].gloss')
check('the glare of glass lies over an empty orb, round, above everything but the chip', 'orb_glare' in gl.tex and lua.eval('#WELL.fills[2].gloss.masks') == 1 and lua.eval(SEEN + '(WELL.fills[2].gloss)') == 1 and lua.eval('WELL.fills[2].glass.level > WELL.fills[2].top.level and WELL.fills[2].chip.level > WELL.fills[2].glass.level'))
gh = lua.eval('WELL.fills[2].ghost')
check('an empty orb carries a faint ghost of its element, round', 'swirl' in gh.tex and gh.blend == 'ADD' and 0.05 < gh.color[4] < 0.2 and gh.color[1] > gh.color[3] and lua.eval('#WELL.fills[2].ghost.masks') == 1 and lua.eval(SEEN + '(WELL.fills[2].ghost)') == 1)
check('no chip without a totem', text(lua, 2) == '' and lua.eval(SEEN + '(WELL.fills[2].chip)') == 0)
lua.execute('drop(1, 120) pass(0.1)')
picture(lua, 2, 1.0, 'a fire totem dropped: the orb is clear and washed, whole')
check('its time is on a chip', text(lua, 2) == '2:00' and lua.eval(SEEN + '(WELL.fills[2].chip)') == 1)
check('the chip sits on the orb\'s bottom edge, at its middle, no wider than the orb', lua.eval('(function() local c, o = rect(WELL.fills[2].chip), rect(WELL.fills[2]) return math.abs((c.x0 + c.x1) / 2 - (o.x0 + o.x1) / 2) < 1e-6 and math.abs((c.y0 + c.y1) / 2 - (o.y0 + 1)) < 1e-6 and c.x1 - c.x0 == TZ.CHIP_W and c.y1 - c.y0 == TZ.CHIP_H and c.x1 - c.x0 <= o.x1 - o.x0 end)()'))
check('the time is written in the chip', lua.eval('WELL.fills[2].time.parent == WELL.fills[2].chip'))
check('the glare stays over a full orb too', lua.eval(SEEN + '(WELL.fills[2].gloss)') == 1)
fill = lua.eval('WELL.fills[2].fill')
check('the liquid is richer than the plain wash, still faint enough to see the picture', lua.eval('TZ.TINT') < fill.color[4] <= 0.45 and fill.blend == 'ADD')
st, dp, gw = lua.eval('WELL.fills[2].streak'), lua.eval('WELL.fills[2].depth'), lua.eval('WELL.fills[2].glow')
check('the liquid has a body: streaks, darker toward the bottom, light hanging from its surface', 'swirl' in st.tex and st.blend == 'ADD' and dp.grad is not None and dp.grad.lo.a > 0.2 and dp.grad.hi.a == 0 and gw.grad is not None and gw.grad.lo.a == 0 and gw.grad.hi.a > 0.2 and gw.blend == 'ADD' and gw.grad.hi.r > gw.grad.hi.b)
lua.execute('pass(60.3)')
inliquid = lua.eval('(function() local o = WELL.fills[2] local r, g, f = rect(o), rect(o.glow), rect(o.fill) local win = o.streak.parent.parent return o.streak.parent.parent == o.wet and o.depth.parent.parent == o.wet and o.glow.parent.parent == o.wet and o.wet.clips == true and math.abs(g.y1 - f.y1) < 1e-6 and g.y1 - g.y0 == TZ.ORB_GLOW and #o.streak.masks == 1 and #o.depth.masks == 1 and #o.glow.masks == 1 end)()')
check('all of it inside the liquid\'s window and the disc, the light at the surface wherever that is', inliquid)
picture(lua, 2, 59.6 / 120, 'a minute on: lit to the middle, veiled above')
check('1:00 on the chip', text(lua, 2) == '1:00', text(lua, 2))
lua.execute('TOTEM[3] = { start = NOW, dur = 0, lingers = true } fire("PLAYER_TOTEM_UPDATE", 3) pass(0.1)')
check('a yes with no length: empty, and no chip', lua.eval(SEEN + '(WELL.fills[3].chip)') == 0 and lua.eval(SEEN + '(WELL.fills[3].lit)') == 0 and lua.eval(SEEN + '(WELL.fills[3].idle)') == 1)

# the body drifts, the ring warns
lua = game(look='orbs', fx=True)
begin(lua)
lua.execute('drop(1, 30) pass(1)')
tc1 = tuple(lua.eval('WELL.fills[2].streak.tc').values())
lua.execute('pass(1)')
tc2 = tuple(lua.eval('WELL.fills[2].streak.tc').values())
check('the liquid\'s body drifts while a totem is down', tc1 != tc2 and abs((tc2[1] - tc2[0]) - 0.7) < 1e-9 and all(0 <= v <= 1.7 + 1e-9 for v in tc2), (tc1, tc2))
check('not in an orb with no totem', lua.eval('WELL.fills[1].streak.tc[1]') == 0 and lua.eval('WELL.fills[1].streak.tc[2]') == 0.7)
check('fifteen seconds left: the ring\'s warning light is out', lua.eval('WELL.fills[2].rim.color[4]') == 0)
lua.execute('pass(19)')
rims, tops = [], []
for _ in range(30):
    lua.execute('pass(0.05)')
    rims.append(lua.eval('WELL.fills[2].rim.color[4]'))
    tops.append(lua.eval('WELL.fills[2].top.alpha'))
rc = lua.eval('WELL.fills[2].rim.color')
check('the last ten seconds: the ring glows red as the chip dims, and back', max(rims) > 0.6 and min(rims) < 0.1 and max(rims) <= 0.81 and rc[1] > rc[2] and lua.eval('WELL.fills[2].rim.blend') == 'ADD' and all(abs(r - (1 - t) * 2) < 1e-6 for r, t in zip(rims, tops)), (min(rims), max(rims)))
lua.execute('gone(1) pass(0.05)')
check('taken away: the chip goes at once as the orb runs dry', lua.eval(SEEN + '(WELL.fills[2].chip)') == 0 and lua.eval('WELL.fills[2].mode') == 'drain')
lua.execute('pass(0.5)')
check('and the warning light is out', lua.eval('WELL.fills[2].rim.color[4]') == 0)
idle(lua, 2, 'then the orb is empty glass again')
lua.execute('drop(1, 120) pass(0.7)')
check('dropped again: the chip is back', lua.eval(SEEN + '(WELL.fills[2].chip)') == 1 and text(lua, 2) == '2:00', text(lua, 2))
lua.execute('ns.commands.totems("fx") pass(0.2)')
t0 = lua.eval('TEXCOORDS')
lua.execute('pass(1)')
check('effects off: nothing drifts', lua.eval('TEXCOORDS') == t0)

# hidden times
lua = game(look='orbs')
begin(lua)
lua.execute('TOTEM[1] = { start = NOW, dur = 0, lingers = true } fire("PLAYER_TOTEM_UPDATE", 1) pass(0.1)')
check('(a yes with no length: no chip)', lua.eval(SEEN + '(WELL.fills[2].chip)') == 0)
lua.execute('HIDDEN = true drop(1, 120) pass(0.2)')
picture(lua, 2, 1.0, 'hidden times: the orb is lit and whole by the game\'s own doing')
check('hidden: the chip is there with whole seconds, written by the game', lua.eval(SEEN + '(WELL.fills[2].chip)') == 1 and lua.eval('WELL.fills[2].time.byGame') is True and text(lua, 2) in ('119', '120'), text(lua, 2))
check('hidden: nothing counted or compared', lua.eval('ERR') == 0)

# one look for the other
lua = game(look='orbs')
begin(lua)
lua.execute('drop(1, 120) pass(0.1) ORB2 = WELL.fills[2] ns.commands.totems("plain")')
check('/men totems plain: kept, and laid out again', lua.eval('Bars.db.totemLook') == 'plain' and lua.eval('ARRANGED') == 1 and lua.eval('TZ.Orbs()') is False)
lua.execute('Bars:ApplyTotemWell() for i = 1, 4 do IDLE_TEX[i] = WELL.fills[i].idle.firstTex end pass(0.1)')
check('the plain discs are in use, the orbs put away and at rest', lua.eval('WELL.fills == WELL.plainSet and WELL.fills[2].orb == nil and ORB2.shown == false and ORB2.mode == nil'))
picture(lua, 2, (120 - 0.2) / 120, 'and show the totem that is down')
lua.execute('FIGHT = true ns.commands.totems("orbs")')
check('not in a fight', lua.eval('Bars.db.totemLook') == 'plain' and lua.eval('ARRANGED') == 1)
lua.execute('FIGHT = false ns.commands.totems("orbs") Bars:ApplyTotemWell() for i = 1, 4 do IDLE_TEX[i] = WELL.fills[i].idle.firstTex end pass(0.1)')
check('/men totems orbs: the same orbs again, none made anew', lua.eval('WELL.fills[2] == ORB2 and ORB2.shown == true and WELL.plainSet[2].shown == false'))
picture(lua, 2, (120 - 0.4) / 120, 'showing the totem')

# orbs that cannot be built: the plain discs, not nothing
lua = game(look='orbs')
lua.execute('TZ.Orb = function() error("no orb art") end')
raised = False
try:
    begin(lua)
    lua.execute('drop(1, 120) pass(0.1)')
except Exception:
    raised = True
check('orbs that can\'t be built: the plain discs stand in, and the record says why', not raised and lua.eval('WELL.fills[2].orb') is None and lua.eval('TZ.Orbs()') is False and 'no orb art' in (lua.eval('MinimalUIDB.totemfail') or ''))
if not raised:
    picture(lua, 2, (120 - 0.1) / 120, 'and they work')
lua.execute('ns.commands.totems("orbs")')
check('asked for again by hand: tried again', lua.eval('TZ.orbFail') is None)
lua = game(look='orbs')
lua.execute('TZ.Orb = function() error("no orb art") end TZ.Fill = function() error("no art at all") end')
raised = False
try:
    lua.execute('slots(2, 1, 3, 4) start() drop(1, 120) pass(0.3) start() Bars.totemZone = nil Bars:ApplyTotemWell()')
except Exception:
    raised = True
check('no glass of either kind: nothing raised, now or at later layouts and events', not raised and lua.eval('Bars.totemWell.dead') is True and lua.eval('Bars.totemWell.shown') is False)

# call-all and recall on the rim
RIM = '''(function(name) local b = _G[name] local p = b.points.LEFT local e = (b.scale or 1) * SEATK
  return { left = p.x * e, mid = p.y * e, d = 30 * e, onScreen = p.rel == UIParent and p.rp == "BOTTOMLEFT", n = (function() local c = 0 for _ in pairs(b.points) do c = c + 1 end return c end)() } end)'''
lua = game(look='orbs')
begin(lua)
lua.execute('SEATK = 1.58 SEATT = { orbs = true, scale = SEATK, mid = 1126, rimY = 188, rimD = 22 } TZ.Rim(SEATT, SEAT)')
s, r = lua.eval(RIM + '("MultiCastSummonSpellButton")'), lua.eval(RIM + '("MultiCastRecallSpellButton")')
check('as orbs call-all and recall are small discs', abs(s.d - 22) < 1e-6 and abs(r.d - 22) < 1e-6, (s.d, r.d))
check('on the well\'s top edge, half in and half out', s.onScreen and r.onScreen and abs(s.mid - 188) < 1e-6 and abs(r.mid - 188) < 1e-6 and s.n == 1 and r.n == 1, (s.mid, r.mid, s.n, r.n))
check('side by side at its middle, call-all first', abs((s.left + r.left + r.d) / 2 - 1126) < 1e-6 and abs(r.left - (s.left + s.d) - lua.eval('TZ.RIM_GAP')) < 1e-6, (s.left, r.left))
lua.execute('MultiCastRecallSpellButton_Update()')
r2 = lua.eval(RIM + '("MultiCastRecallSpellButton")')
check('the game puts recall back in its row at an update of its bar: it is on the rim again at once, held by one point', r2.onScreen and abs(r2.left - r.left) < 1e-6 and abs(r2.mid - 188) < 1e-6 and r2.n == 1 and lua.eval('HOOKED') == 1, (r2.left, r2.n))
lua.execute('FIGHT = true Bars.pending = nil MultiCastRecallSpellButton_Update()')
check('in a fight it is left where the game put it (nothing guarded is touched), and the layout is owed', lua.eval('ERR') == 0 and lua.eval('Bars.pending') is True and lua.eval('MultiCastRecallSpellButton.points.LEFT.rel == MultiCastSlotButton4'))
check('there it has one point, the game\'s (ours gave way to it)', lua.eval('(function() local c = 0 for _ in pairs(MultiCastRecallSpellButton.points) do c = c + 1 end return c end)()') == 1)
lua.execute('pcall(TZ.Rim, SEATT, SEAT)')
check('asked to place them in a fight: nothing touched', lua.eval('ERR') == 0)
lua.execute('FIGHT = false TZ.Rim(SEATT, SEAT)')
r3 = lua.eval(RIM + '("MultiCastRecallSpellButton")')
check('after the fight it is back on the rim', r3.onScreen and abs(r3.left - r.left) < 1e-6)
lua.execute('TZ.Rim(SEATT, SEAT) TZ.Rim(SEATT, SEAT)')
check('hooked once, however often they are placed', lua.eval('HOOKED') == 1)
lua.execute('MultiCastRecallSpellButton.shown = false TZ.Rim(SEATT, SEAT)')
s1 = lua.eval(RIM + '("MultiCastSummonSpellButton")')
check('call-all alone (no recall yet): at the middle', abs(s1.left + s1.d / 2 - 1126) < 1e-6, s1.left)
lua.execute('MultiCastRecallSpellButton.shown = true MultiCastActionBarFrame.numActiveSlots = 3 TZ.Rim({ scale = 0.8, right = 600 }, SEAT)')
back = lua.eval('MultiCastSummonSpellButton.scale == 1 and MultiCastRecallSpellButton.scale == 1 and MultiCastSummonSpellButton.points.BOTTOMLEFT.rel == SEAT and MultiCastSummonSpellButton.points.BOTTOMLEFT.x == 3 and MultiCastSummonSpellButton.points.LEFT == nil and MultiCastRecallSpellButton.points.LEFT.rel == MultiCastSlotButton3 and MultiCastRecallSpellButton.points.LEFT.x == 8 and TZ.rimSeat == nil')
check('on the panel (or as plain discs): both back in the row at full size, recall beside the last element', back)
lua.execute('MultiCastRecallSpellButton_Update()')
check('and left there at the game\'s updates', lua.eval('MultiCastRecallSpellButton.points.LEFT.rel == MultiCastSlotButton3') and lua.eval('ERR') == 0)
check('the record says which', lua.eval('MinimalUIDB.totemdiag["rim: call-all and recall on the well\'s edge"]') == 1 and lua.eval('MinimalUIDB.totemdiag["rim: call-all and recall back in the row"]') == 1)

# where the layout uses them
check('as orbs the layout sizes the place by the elements alone', 'if TZ.Orbs() then' in ARR and 'sL, sR, pet and true or false, db.totemPlace, true) or nil' in ARR and 'if span and span.slots then sL, sR = span.l, span.r end' in ARR and 'if span and not span.slots then totemL, totemR = span.l, span.r end' in ARR)
check('and hands the seat the rim', 'orbs = totemZone.orbs, rimY = totemZone.rimY, rimD = totemZone.rimD }' in ARR)
check('the seat puts the two on the rim before measuring, and measures the elements alone', 0 <= SEATSRC.find('if Z and Z.Rim then Z.Rim(seat, h) end') < SEATSRC.find('local hl, lo, hi = h:GetLeft(), nil, nil') and '(not onlySlots or n:find("Slot", 1, true))' in SEATSRC and 'slots = onlySlots }' in SEATSRC and '(was.slots or false) ~= span.slots' in SEATSRC)
check('the guide says what is on screen', 'orb' in part(src('Guide.lua'), '{ "Totems",', 'cmd = "/men totems"') and 'top edge' in part(src('Guide.lua'), '{ "Totems",', 'cmd = "/men totems"'))

# ── 10b. Seen in game on 0.1.843 ────────────────────────────────────────────
# (1) every orb lit and full with nothing down: the stand-in's GetTotemInfo answered "no" for an element with
# no totem, the game answers "yes" for any element whose slot can be used. The stand-in answers as the game
# does now, and parts 3, 4 and 10 fail with the old reading put back. (2) the picture and the glass were two
# circles: the game's action button stood 3 to the right of the slot button the glass lay on.
lua = game()
begin(lua)
lua.execute(r'''
ACT = {}
for i = 1, 4 do
  local sb = _G["MultiCastSlotButton" .. i]
  local ab = widget("Frame", SEAT)
  ab.fixed = { x0 = sb.fixed.x0 + 3, x1 = sb.fixed.x1 + 3, y0 = sb.fixed.y0, y1 = sb.fixed.y1 }
  ACT[i] = ab
  sb.actionButton = ab
end
function same(a, b) local p, q = rect(a), rect(b) return p.x0 == q.x0 and p.x1 == q.x1 and p.y0 == q.y0 and p.y1 == q.y1 end
pass(0.2)''')
check("the game's action button stands beside its slot: each glass lies on the button that is seen", all(lua.eval('same(WELL.fills[%d], ACT[%d])' % (i, i)) for i in range(1, 5)))
for i in range(1, 5):
    idle(lua, i, 'nothing down, the game saying yes for the slot: glass %d is under the veil there' % i)
check('nothing down: the lit side of every glass is off and its empty side on (not a lit glass at no level)',
      all(lua.eval(SEEN + '(WELL.fills[%d].lit)' % i) == 0 and lua.eval(SEEN + '(WELL.fills[%d].idle)' % i) == 1 for i in range(1, 5)))
lua.execute('drop(1, 120) pass(0.1)')
picture(lua, 2, 1.0, 'and a totem is drawn there, whole')
lua.execute('ACT[2].shown = false pass(0.2)')
check('an element with no spell chosen (no action button up): its glass is on the slot button', lua.eval('same(WELL.fills[2], MultiCastSlotButton2)') and lua.eval('same(WELL.fills[1], ACT[1])'))
lua.execute('ACT[2].shown = true fire("UPDATE_MULTI_CAST_ACTIONBAR")')
check("back on the action button at the game's word, at once", lua.eval('same(WELL.fills[2], ACT[2])'))
lua.execute('TZ.Dismiss()')
check('the right-click button lies on it too', all(lua.eval('same(MeniscusTotemAway%d, ACT[%d])' % (i, i)) for i in range(1, 5)))
lua.execute('ACT[3].shown = false FIGHT = true pcall(TZ.Dismiss)')
check('but is not moved in a fight', lua.eval('same(MeniscusTotemAway3, ACT[3])') and lua.eval('ERR') == 0, lua.eval('ERR'))
lua.execute('FIGHT = false TZ.Dismiss()')
check('and is after it', lua.eval('same(MeniscusTotemAway3, MultiCastSlotButton3)'))

# hidden times: the time is hidden by its own number where nothing is down
lua = game()
begin(lua)
lua.execute('HIDDEN = true fire("PLAYER_TOTEM_UPDATE", 1) pass(0.3)')
check('hidden, nothing down: no "0" under any glass', all(text(lua, i) == '' for i in range(1, 5)), [text(lua, i) for i in range(1, 5)])
lua.execute('drop(1, 120) pass(0.2)')
check('hidden, a totem down: its seconds are seen', text(lua, 2) in ('119', '120'), text(lua, 2))
lua = game()
lua.execute('HAS_ALPHA_NUM = false')
begin(lua)
lua.execute('HIDDEN = true drop(1, 120) pass(0.3)')
check('hidden, a game that takes no hidden number as a strength: nothing raised, the seconds stay, and it is on record once',
      lua.eval('ERR') == 0 and text(lua, 2) in ('119', '120') and (lua.eval('MinimalUIDB.totemdiag["hidden: the time can\'t be hidden by its own number"]') or 0) == 1)

lua = game(fx=True, look='orbs')
begin(lua)
lua.execute('drop(1, 120) pass(30) gone(1) pass(0.1) HIDDEN = true drop(1, 120) pass(0.3)')
check('hidden times right after an orb began to run dry: its chip is back, with the seconds', lua.eval(SEEN + '(WELL.fills[2].chip)') == 1 and text(lua, 2) in ('119', '120'), text(lua, 2))

# where the game's buttons really are, in words
lua = game()
lua.execute(r'''
local function fk(l, b, w, name)
  return { GetLeft = function() return l end, GetBottom = function() return b end, GetWidth = function() return w end,
    GetEffectiveScale = function() return 1.6 end, IsShown = function() return true end, GetNumPoints = function() return 1 end,
    GetName = function() return name end,
    GetPoint = function() return "BOTTOMLEFT", { GetName = function() return "MeniscusTotemSeat" end }, "BOTTOMLEFT", l - 100, b - 50 end }
end
local seat = fk(100, 50, 230, "MeniscusTotemSeat")
for i = 1, 4 do
  local sb = fk(103 + (i - 1) * 38, 53, 30, "MultiCastSlotButton" .. i)
  sb.actionButton = fk(106 + (i - 1) * 38, 53, 30, "MultiCastActionButton" .. i)
  _G["MultiCastSlotButton" .. i] = sb
end
MultiCastSlotButton1.actionButton.GetParent = function() return fk(106, 53, 144, "MultiCastActionPage1") end
MultiCastSummonSpellButton, MultiCastRecallSpellButton = nil, nil
TZ.Geo(seat)
GEO = table.concat(MinimalUIDB.totemgeo or {}, "\n")
MinimalUIDB.totemgeo = nil
OKGEO = pcall(TZ.Geo, { GetLeft = function() return nil end, GetBottom = function() return 1 end, GetEffectiveScale = function() return 1 end })
NOGEO = MinimalUIDB.totemgeo == nil''')
geo = lua.eval('GEO')
check('where each of the game\'s buttons really is, is kept in words (from the seat\'s corner, in its units)',
      'slot 1: left 3.0 bottom 3.0 wide 30.0 scale 1.00 shown, 1 point(s), first BOTTOMLEFT on MeniscusTotemSeat BOTTOMLEFT 3.0 3.0' in geo
      and 'action of slot 1: left 6.0 bottom 3.0' in geo and 'its page: left 6.0' in geo and 'slot 4: left 117.0' in geo and geo.startswith('seat: wide 230.0'), geo)
check('a seat with no place yet: nothing written, nothing raised', lua.eval('OKGEO') is True and lua.eval('NOGEO') is True)
TILE = part(SEATSRC, 'local bg = b.background', 'b.__muiTileMask = m')
check('the seat: the slot\'s square tile is cut round (by a path known at that line), the elements are measured by what is seen, the places written down',
      'bg:AddMaskTexture(m)' in TILE and 'Media/circle.tga' in TILE and 'CIRCLE_TEX' not in TILE and 'm:SetAllPoints(b)' in TILE
      and 'if Z and Z.Face and n:find("Slot", 1, true) then f = Z.Face(f) end' in SEATSRC and 'pcall(Z.Geo, h)\n' in SEATSRC and 'pcall(Z.Geo, h, true)' in SEATSRC)

# ── 10c. Seen in game on 0.1.851 ────────────────────────────────────────────
# (1) "the flash towards the end of countdown will never get my attention though, it's pretty subtle":
# the glass washes red with the ring, and the orb flashes at ten, seven, four and one.
FLASHGAME = r"""
PLAYS, STOPS, MADE = {}, 0, {}
ns.modules = ns.modules or {}
ns.modules.Extras = { Flash = function(host, o)
  local fx = { host = host, o = o }
  MADE[#MADE + 1] = fx
  function fx.Play() PLAYS[#PLAYS + 1] = GetTime() end
  function fx.Stop() STOPS = STOPS + 1 end
  return fx
end }"""
lua = game(look='orbs', fx=True)
begin(lua)
lua.execute(FLASHGAME)
lua.execute('drop(1, 30) T0 = GetTime() pass(19.5)')
check('low: over ten seconds left there is no flash and the glass is not washed', lua.eval('#PLAYS') == 0 and lua.eval('WELL.fills[2].alarm.color[4]') == 0)
lua.execute('pass(1)')
check('low: as the last ten seconds begin the orb flashes once', lua.eval('#PLAYS') == 1, lua.eval('#PLAYS'))
alarms, tops = [], []
for _ in range(180):
    lua.execute('pass(0.05)')
    alarms.append(lua.eval('WELL.fills[2].alarm.color[4]'))
    tops.append(lua.eval('WELL.fills[2].top.alpha'))
plays = [t - lua.eval('T0') for t in lua.eval('PLAYS').values()]
check('low: four flashes in all, at ten, seven, four and one', len(plays) == 4 and all(abs(p - w) < 0.06 for p, w in zip(plays[1:], (23, 26, 29))), plays)
ac = lua.eval('WELL.fills[2].alarm.color')
check('low: the whole glass washes red as the chip dims, and back', max(alarms) > 0.3 and min(alarms) < 0.05 and ac[1] > ac[2] * 3 and ac[1] > ac[3] * 3
      and all(abs(a - (1 - t) * lua.eval('TZ.ALARM')) < 1e-6 for a, t in zip(alarms, tops)), (min(alarms), max(alarms)))
check('low: the wash is added light on the glass, the orb\'s own shape', lua.eval('WELL.fills[2].alarm.blend') == 'ADD' and lua.eval('WELL.fills[2].alarm.parent == WELL.fills[2].glass')
      and lua.eval('WELL.fills[2].alarm.tex == TZ.CIRCLE'))
check('low: one flash is made for the orb, of its size and shape, over its glass', lua.eval('#MADE') == 1 and lua.eval('MADE[1].host == WELL.fills[2]')
      and lua.eval('MADE[1].o.size == WELL.fills[2]:GetWidth()') and lua.eval('MADE[1].o.shape == TZ.CIRCLE') and lua.eval('MADE[1].o.beats') == 1
      and lua.eval('MADE[1].o.level == WELL.fills[2]:GetFrameLevel() + 9'))
check('low: each flash is on record', lua.eval('MinimalUIDB.totemdiag["low: flashed"]') == 4)
lua.execute('gone(1) pass(0.05)')
check('low: taken away, the wash is out and the flash is put out', lua.eval('WELL.fills[2].alarm.color[4]') == 0 and lua.eval('STOPS') >= 1)
lua.execute('pass(1) drop(1, 30) pass(1)')
check('low: a new totem starts quiet', lua.eval('#PLAYS') == 4 and lua.eval('WELL.fills[2].alarm.color[4]') == 0)
lua.execute('pass(20)')
check('low: and flashes anew when its own last seconds begin', lua.eval('#PLAYS') == 5 and lua.eval('#MADE') == 1)

lua = game(look='orbs', fx=True)
begin(lua)
lua.execute(FLASHGAME)
lua.execute('drop(1, 30) pass(21)')
check('low: one flash, eight seconds from the end', lua.eval('#PLAYS') == 1)
lua.execute('drop(1, 30) pass(1) pass(1)')
check('low: the same totem cast anew in its last seconds: quiet again', lua.eval('#PLAYS') == 1 and lua.eval('WELL.fills[2].alarm.color[4]') == 0, lua.eval('#PLAYS'))
lua.execute('pass(18.5)')
check('low: and its own first flash comes at ten seconds, not skipped', lua.eval('#PLAYS') == 2, lua.eval('#PLAYS'))

lua = game(look='orbs', fx=True)
begin(lua)
lua.execute(FLASHGAME)
lua.execute('drop(1, 12)')
tops = []
for _ in range(230):
    lua.execute('pass(0.05)')
    tops.append(lua.eval('WELL.fills[2].top.alpha'))
check('low: a totem that lasts twelve seconds pulses but never flashes', lua.eval('#PLAYS') == 0 and min(tops) < 0.75)

lua = game(look='orbs', fx=True)
begin(lua)
lua.execute('drop(1, 30) pass(20.5)')
al = []
for _ in range(60):
    lua.execute('pass(0.05)')
    al.append(lua.eval('WELL.fills[2].alarm.color[4]'))
check('low: with no flash to be had (the file that makes it not read) nothing is raised, and the wash still runs', lua.eval('ERR') == 0 and max(al) > 0.3 and lua.eval('WELL.fills[2].ping') is False)

lua = game(look='orbs')
begin(lua)
lua.execute(FLASHGAME)
lua.execute('drop(1, 30) pass(20.5)')
for _ in range(40):
    lua.execute('pass(0.05)')
check('low: with the effects off there is no flash and no wash', lua.eval('#PLAYS') == 0 and lua.eval('WELL.fills[2].alarm.color[4]') == 0)

lua = game(look='plain', fx=True)
begin(lua)
lua.execute(FLASHGAME)
lua.execute('drop(1, 30) pass(20.5) pass(0.05)')
check('low: the plain discs flash too (they have no glass to wash)', lua.eval('#PLAYS') == 1 and lua.eval('ERR') == 0 and lua.eval('WELL.fills[2].alarm') is None)

# (2) a dark crescent left of every orb: the game's tile for the slot, which stands 3 left of the action button.
lua = game(look='orbs')
begin(lua)
lua.execute(r"""
ACT = {}
for i = 1, 4 do
  local sb = _G["MultiCastSlotButton" .. i]
  sb.background = { alpha = 1, sets = 0 }
  function sb.background:SetAlpha(a) self.alpha = a self.sets = self.sets + 1 end
  local ab = widget("Frame", SEAT)
  ab.fixed = { x0 = sb.fixed.x0 + 3, x1 = sb.fixed.x1 + 3, y0 = sb.fixed.y0, y1 = sb.fixed.y1 }
  ACT[i] = ab
  sb.actionButton = ab
end
pass(0.2)""")
check('tile: under an action button the slot\'s tile is unseen', all(lua.eval('MultiCastSlotButton%d.background.alpha' % i) == 0 for i in range(1, 5)))
lua.execute('pass(0.5) pass(0.5) pass(0.5)')
check('tile: said once, not at every look', all(lua.eval('MultiCastSlotButton%d.background.sets' % i) == 1 for i in range(1, 5)))
lua.execute('ACT[2].shown = false pass(0.2)')
check('tile: an element with no spell chosen (no action button up) shows its tile again, the others not',
      lua.eval('MultiCastSlotButton2.background.alpha') == 1 and all(lua.eval('MultiCastSlotButton%d.background.alpha' % i) == 0 for i in (1, 3, 4)))
lua.execute('ACT[2].shown = true fire("UPDATE_MULTI_CAST_ACTIONBAR")')
check('tile: unseen again at the game\'s word that the button is back', lua.eval('MultiCastSlotButton2.background.alpha') == 0)
lua.execute('MultiCastSlotButton3.background = nil ACT[3].shown = false pass(0.2) OKT = pcall(TZ.Tile, nil) and pcall(TZ.Tile, {})')
check('tile: a slot with no tile, or no slot at all: no error', lua.eval('ERR') == 0 and lua.eval('OKT') is True)
check('tile: the seat says so too, where no glass lies over the buttons', 'for i = 1, 4 do Z.Tile(_G["MultiCastSlotButton" .. i]) end' in SEATSRC)

# where the glasses, pictures and tiles are, in words, and once more later
lua = game()
lua.execute(r"""
local function fk(l, b, w, name)
  return { GetLeft = function() return l end, GetBottom = function() return b end, GetWidth = function() return w end,
    GetEffectiveScale = function() return 1.6 end, IsShown = function() return true end, GetNumPoints = function() return 1 end,
    GetName = function() return name end,
    GetPoint = function() return "BOTTOMLEFT", { GetName = function() return "MeniscusTotemSeat" end }, "BOTTOMLEFT", l - 100, b - 50 end }
end
local seat = fk(100, 50, 230, "MeniscusTotemSeat")
Bars.totemWell = { fills = {} }
for i = 1, 4 do
  local sb = fk(103 + (i - 1) * 38, 53, 30, "MultiCastSlotButton" .. i)
  sb.actionButton = fk(106 + (i - 1) * 38, 53, 30, "MultiCastActionButton" .. i)
  sb.actionButton.icon = fk(107 + (i - 1) * 38, 54, 28)
  sb.background = fk(103 + (i - 1) * 38, 53, 30)
  Bars.totemWell.fills[i] = fk(106 + (i - 1) * 38, 53, 30)
  _G["MultiCastSlotButton" .. i] = sb
end
MultiCastSlotButton2.background.GetLeft = function() error("not to be asked") end
MultiCastSummonSpellButton, MultiCastRecallSpellButton = nil, nil
TZ.Geo(seat)
GEO = table.concat(MinimalUIDB.totemgeo or {}, "\n")
NOLATER = MinimalUIDB.totemgeoLater == nil
MinimalUIDB.totemgeo = nil
TZ.Geo(seat, true)
LATER = table.concat(MinimalUIDB.totemgeoLater or {}, "\n")
KEPT = MinimalUIDB.totemgeo == nil""")
geo = lua.eval('GEO')
check('geo: where each glass, picture and tile is, is written too', 'glass 1: left 6.0' in geo and 'picture of action 1: left 7.0 bottom 4.0 wide 28.0' in geo
      and 'tile of slot 1: left 3.0' in geo and 'glass 4: left 120.0' in geo, geo)
check('geo: one that can\'t be asked costs only its own line', 'tile of slot 2' not in geo and 'tile of slot 3: left 79.0' in geo and 'glass 2: left 44.0' in geo)
check('geo: the later reading is kept beside the first, not over it', lua.eval('NOLATER') is True and lua.eval('KEPT') is True and lua.eval('LATER') == geo)

# ── 10d. The last seconds where the time is hidden (0.1.853) ────────────────
# On record from the player's fights: a totem's times are hidden there. The
# warning is then SHOWN by the game: gates of unseen bars fed the hidden
# numbers, a holder as strong as the time left. Asked here: what is drawn at
# points of the disc, second by second, and that nothing of ours counts.
PTS = ((0.5, 0.5), (0.5, 0.12), (0.5, 0.88), (0.15, 0.5), (0.85, 0.5))


def late(lua, i=1, what='wash'):
    return [lua.eval('lateAt(%d, %r, %r, "%s")' % (i, x, y, what)) for x, y in PTS]


for look in ('orbs', 'plain'):
    for timer in (True, False):
        tag = 'late (%s, %s)' % (look, 'the game runs the level' if timer else 'the level fed by us')
        lua = game(look=look, fx=True, timer=timer)
        begin(lua)
        lua.execute('HIDDEN = true FIGHT = true drop(1, 30) pass(0.3)')
        check('%s: the warning is made at the first look with hidden times, and its light is in play' % tag,
              lua.eval('WELL.fills[2].late ~= nil and WELL.fills[2].late.on == true') and all(g.playing for g in lua.eval('WELL.fills[2].late.groups').values()))
        check('%s: with twenty-nine seconds left nothing of it is seen' % tag, max(late(lua, 2)) == 0, late(lua, 2))
        lua.execute('pass(19.2)')
        check('%s: with over ten seconds left, still nothing' % tag, max(late(lua, 2)) == 0, late(lua, 2))
        lua.execute('WELL.fills[2].late.pop.parent.alpha = 1 WELL.fills[2].late.halo.parent.alpha = 1')
        check('%s: nor of the pop and the ring, though they play' % tag, max(late(lua, 2, 'pop')) == 0 and max(lua.eval('lateAt(2, 0.5, %r, "halo")' % y) for y in (0.985, 0.5, 0.015)) == 0)
        lua.execute('WELL.fills[2].late.pop.parent.alpha = 0 WELL.fills[2].late.halo.parent.alpha = 0')
        lua.execute('pass(1.0)')   # 9.5 left: the gate half open, from the top
        up, down = lua.eval('lateAt(2, 0.5, 0.8)'), lua.eval('lateAt(2, 0.5, 0.2)')
        check('%s: as the last ten seconds begin it wipes in from the top' % tag, up > 0.9 and down == 0, (up, down))
        lua.execute('pass(1.5)')   # 8 left
        check('%s: from nine seconds the whole disc is washed red' % tag, min(late(lua, 2)) > 0.9, late(lua, 2))
        col = lua.eval('WELL.fills[2].late.wash.color')
        check('%s: red, added, the orb\'s own shape, nothing in the corners' % tag, col[1] > col[2] * 3 and col[1] > col[3] * 3
              and lua.eval('WELL.fills[2].late.wash.blend') == 'ADD' and lua.eval('lateAt(2, 0.03, 0.03)') == 0 and lua.eval('lateAt(2, 0.97, 0.97)') == 0)
        # (the pop and the ring rest unseen and are lit by the game's animation: lit here by hand, as at a pop's first instant)
        lua.execute('LIT = function(a) WELL.fills[2].late.pop.parent.alpha = a WELL.fills[2].late.halo.parent.alpha = a end LIT(1)')
        check('%s: the pop of light and the ring are seen through the same gates' % tag, min(late(lua, 2, 'pop')) > 0.5 and lua.eval('lateAt(2, 0.5, 0.985, "halo")') > 0.5)
        lua.execute('LIT(0)')
        check('%s: the other elements show nothing' % tag, max(late(lua, 1) + late(lua, 3) + late(lua, 4)) == 0)
        lua.execute('pass(7.5)')   # 0.5 left
        half = late(lua, 2)
        check('%s: in the last second it fades with the time left' % tag, all(0.3 < v < 0.7 for v in half), half)
        lua.execute('pass(1.0)')
        check('%s: run out: nothing' % tag, max(late(lua, 2)) == 0, late(lua, 2))
        check('%s: nothing hidden was counted or compared with' % tag, lua.eval('ERR') == 0, lua.eval('ERR'))
        lua.execute('drop(1, 30) pass(22)')
        check('%s: the next totem\'s last seconds are shown again' % tag, min(late(lua, 2)) > 0.9, late(lua, 2))
        lua.execute('gone(1) pass(0.2)')
        check('%s: taken away in its last seconds: nothing at once' % tag, max(late(lua, 2)) == 0, late(lua, 2))

lua = game(look='orbs', fx=True)
begin(lua)
lua.execute('HIDDEN = true FIGHT = true drop(1, 12) pass(0.3)')
seen_any = 0
for _ in range(125):
    lua.execute('pass(0.1)')
    seen_any = max(seen_any, max(late(lua, 2)))
check('late: a totem that lasts twelve seconds is never washed (its whole life would be a warning)', seen_any == 0 and lua.eval('ERR') == 0, seen_any)
lua.execute('drop(1, 20) pass(12)')
check('late: one that lasts twenty is', min(late(lua, 2)) > 0.9, late(lua, 2))
lua.execute('pass(10) pass(60)')
check('late: with nothing down for a minute nothing is seen, and the four are made once each',
      max(late(lua, 1) + late(lua, 2) + late(lua, 3) + late(lua, 4)) == 0 and lua.eval('MinimalUIDB.totemdiag["low, in a fight: made"]') == 4
      and lua.eval('MinimalUIDB.totemdiag["low, in a fight: armed"]') == 4, dict(lua.eval('MinimalUIDB.totemdiag')))
o = 'WELL.fills[2]'
check('late: it lies over the glass and under the time\'s chip, every part of it',
      lua.eval('%s.late.level == %s.level + 9 and %s.late.win.level == %s.level + 9 and %s.late.wide.level == %s.level + 9 and %s.late.wash.parent.level == %s.level + 9 and %s.late.halo.parent.level == %s.level + 9' % ((o,) * 10))
      and lua.eval('%s.chip.level == %s.level + 10' % (o, o)))
check('late: the gates\' bars are not seen themselves', lua.eval('%s.late.gauge.filltex.color[4]' % o) == 0 and lua.eval('%s.late.long.filltex.color[4]' % o) == 0)
check('late: a shut gate is out of the ring\'s reach (the ring grows to 1.45 of the orb)',
      lua.eval('(function() local r, g = rect(%s), rect(%s.late.gauge) return (g.y1 - r.y1) >= 0.225 * (r.y1 - r.y0) and (r.y0 - g.y0) >= 0.225 * (r.y1 - r.y0) end)()' % (o, o)))
groups = list(lua.eval('%s.late.groups' % o).values())
check('late: three lights: the wash breathing, the pop and the ring every three seconds',
      len(groups) == 3 and groups[0].loop == 'BOUNCE' and groups[1].loop == 'REPEAT' and groups[2].loop == 'REPEAT'
      and abs(groups[1].anims[1].set.SetDuration[1] + groups[1].anims[1].set.SetEndDelay[1] - lua.eval('TZ.PING')) < 1e-9
      and all(abs(a.set.SetDuration[1] + a.set.SetEndDelay[1] - lua.eval('TZ.PING')) < 1e-9 for a in groups[2].anims.values()))
check('late: each light ends at its strength at rest', groups[0].anims[1].set.SetFromAlpha[1] == lua.eval('%s.late.wash.parent.alpha' % o)
      and groups[1].anims[1].set.SetToAlpha[1] == lua.eval('%s.late.pop.parent.alpha' % o) == 0 and groups[2].anims[1].set.SetToAlpha[1] == lua.eval('%s.late.halo.parent.alpha' % o) == 0)

# the effects' switch, and plain times again
lua = game(look='orbs', fx=True)
begin(lua)
lua.execute('HIDDEN = true FIGHT = true drop(1, 30) pass(22)')
check('late: shown', min(late(lua, 2)) > 0.9)
lua.execute('Bars.db.totemFx = false pass(0.2)')
check('late: with the effects switched off it goes, and its lights stop', max(late(lua, 2)) == 0 and not any(g.playing for g in lua.eval('WELL.fills[2].late.groups').values())
      and lua.eval('WELL.fills[2].late.shown') is False)
lua.execute('Bars.db.totemFx = nil pass(0.2)')
check('late: and comes back with them', min(late(lua, 2)) > 0.9 and all(g.playing for g in lua.eval('WELL.fills[2].late.groups').values()))
lua.execute('HIDDEN = false FIGHT = false fire("PLAYER_TOTEM_UPDATE", 1) pass(0.2)')
check('late: the times plain again: the game\'s warning is put away', max(late(lua, 2)) == 0 and lua.eval('WELL.fills[2].late.shown') is False
      and not any(g.playing for g in lua.eval('WELL.fills[2].late.groups').values()))
check('late: and ours, which counts the seconds, has taken over', lua.eval('WELL.fills[2].mode') == 'plain' and lua.eval('WELL.fills[2].topA ~= nil and WELL.fills[2].topA < 1'))
lua = game(look='orbs', fx=True)
begin(lua)
lua.execute('drop(1, 30) pass(22)')
check('late: with plain times nothing of it is ever made', lua.eval('WELL.fills[2].late') is None)

lua = game(look='orbs', fx=True)
begin(lua)
lua.execute('HIDDEN = true FIGHT = true drop(1, 30) pass(22)')
lua.execute('slots(0, 1, 3, 4) pass(0.2)')
check('late: the element itself goes (its button is put away by the game): the warning is put away and its lights stop',
      lua.eval('WELL.fills[1].late.on') is None and lua.eval('WELL.fills[1].late.shown') is False and not any(g.playing for g in lua.eval('WELL.fills[1].late.groups').values()))

# what the game may refuse
lua = game(look='orbs', fx=True)
begin(lua)
lua.execute('HAS_ALPHA_NUM = false HIDDEN = true FIGHT = true drop(1, 30) pass(22)')
check('late: a game that takes no hidden number as a strength: no warning, no error, on record, asked once',
      max(late(lua, 2)) == 0 and lua.eval('WELL.fills[2].late.on') is None and lua.eval('WELL.fills[2].late.shown') is False
      and lua.eval('MinimalUIDB.totemdiag["low, in a fight: the game would not take the hidden time"]') == 4, dict(lua.eval('MinimalUIDB.totemdiag')))
lua = game(look='orbs', fx=True, anim=False)
begin(lua)
lua.execute('HIDDEN = true FIGHT = true drop(1, 30) pass(22)')
check('late: a game with no animation groups: no warning, on record, the orb as it was', lua.eval('WELL.fills[2].late') is False
      and lua.eval('MinimalUIDB.totemdiag["low, in a fight: could not be made"]') == 4 and str(lua.eval('MinimalUIDB.totemfail')).startswith('late: ')
      and lua.eval('WELL.fills[2].lit.alpha') == 1)
lua = game(look='orbs', fx=True)
begin(lua)
lua.execute('HIDDEN = true FIGHT = true drop(1, 30) pass(22)')
lua.execute('local was = GetTotemTimeLeft GetTotemTimeLeft = function() error("no") end pass(0.2) GetTotemTimeLeft = was')
check('late: the game will not say the time left: nothing shown meanwhile', max(late(lua, 2)) == 0)
lua.execute('pass(0.2)')
check('late: and shown again when it does', min(late(lua, 2)) > 0.9)

# ── 11. Everything above, in the other look ─────────────────────────────────
if LOOK == 'plain' and 'TOTEM_LOOK' not in os.environ:
    import subprocess
    env = dict(os.environ, TOTEM_LOOK='orbs')
    r = subprocess.run([sys.executable, os.path.abspath(__file__)] + args, capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
    bad = [l for l in r.stdout.splitlines() if l.startswith('FAIL')]
    last = (r.stdout.strip().splitlines() or [''])[-1]
    check('parts 1 to 10 hold with the orbs as the look too', r.returncode == 0 and not bad and last.endswith(' 0 failed'), (bad[:3], last, r.stderr[-300:]))
    for l in bad:
        print('  (orbs) ' + l)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
