"""The recast ring's way to the middle of the screen and home (QuickBuff.lua `buildRecast`).

Reported 2026-12-02: "for the reminder circle for seals for example, when it
moves to the center of the screen at low timer, when i recast, it shifts to
the right slightly before then moving back in an arc to the bottom left of
the screen. can we align those two anchors?"

The ring's place in the middle was worked out at every look from how many
rings WANT the middle; a recast takes the ring out of that count at once, so
its place moved half a step to the right and it left for home from there.

`buildRecast` is run whole against a stand-in for the game and played frame
by frame at sixty a second; where the ring's centre is on the SCREEN (its
anchor times its scale) is read after every frame. The old code fails.

    PYTHONPATH=<pylib> python dist/tests/recast_ring.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SRC = io.open(os.path.join(ADDON, 'QuickBuff.lua'), encoding='utf-8').read()
BLOCK = SRC[SRC.index('local RECAST = {'):SRC.index('function QB:OnInit(db)')]

n, fails = [0], []
def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' ' + str(got)))

HEAD = r'''
NOW, QUEUE, FRAMES, EVF = 100, {}, {}, nil
W, H = 1600, 900
local function noop() end
function widget(parent)
  local w = { parent = parent, shown = true, scripts = {}, scale = 1 }
  function w:Show() self.shown = true end
  function w:Hide() self.shown = false end
  function w:IsShown() return self.shown end
  function w:SetScript(s, f) self.scripts[s] = f end
  function w:SetScale(s) self.scale = s end
  function w:SetPoint(p, rel, rp, x, y) self.px, self.py = x, y end
  function w:SetAlpha(a) self.alpha = a end
  function w:GetFrameLevel() return 1 end
  function w:SetFrameLevel(n) self.level = n end
  function w:CreateTexture() return widget(self) end
  function w:CreateMaskTexture() return widget(self) end
  function w:RegisterUnitEvent(e) self.events = self.events or {} self.events[e] = true EVF = self end
  function w:RegisterEvent(e) self.events = self.events or {} self.events[e] = true EVF = self end
  return setmetatable(w, { __index = function(_, k) if type(k) == "string" and k:match("^%u") then return noop end end })
end
function CreateFrame(kind, name, parent) local f = widget(parent) FRAMES[#FRAMES + 1] = f return f end
UIParent = widget()
function UIParent:GetWidth() return W end
function UIParent:GetHeight() return H end
MEDIA, LONG_BUFF = "M/", 300
function secret() return false end
function known() return true end
QB = { db = {} }
MinimalUIDB = {}
PLATE = widget()
function PLATE:GetLeft() return 300 end
function PLATE:GetTop() return 120 end
ns = { modules = { Bars = { plate = PLATE } } }
-- the flash of Extras.lua, stood in for: what was asked of it, and when
PLAYS, MADE, STOPS = {}, 0, 0
ns.modules.Extras = { Flash = function(host, o)
  MADE = MADE + 1
  local fx = widget(host)
  fx.Play = function() PLAYS[#PLAYS + 1] = { at = NOW, host = host, o = o } end
  fx.Stop = function() STOPS = STOPS + 1 end
  host.madeFx = fx
  return fx
end }
function ns:CharKey() return "me" end
function ns:CreateText(parent) return widget(parent) end
SPELLS = { [100] = "Seal of Righteousness", [101] = "Seal of Command", [200] = "Slice and Dice" }
C_Spell = { GetSpellName = function(id) return SPELLS[id] end, GetSpellTexture = function() return 1 end }
C_UnitAuras = { GetAuraDataBySpellName = function() return nil end }
C_Timer = { After = function(d, f) QUEUE[#QUEUE + 1] = f end }
GameTooltip = widget()
function GetTime() return NOW end
FIGHT = true
function InCombatLockdown() return FIGHT end
function UnitIsDeadOrGhost() return false end
'''
def world():
    w = L.LuaRuntime(unpack_returned_tuples=True)
    w.execute(HEAD)
    w.execute(BLOCK + TAIL)
    return w


TAIL = r'''
OKB, ERRB = pcall(buildRecast)
ROW = FRAMES[1]
function cast(id) EVF.scripts.OnEvent(EVF, "UNIT_SPELLCAST_SUCCEEDED", "player", "guid", id) end
-- the rings showing, by the spell they stand for
function ring(name)
  for _, f in ipairs(FRAMES) do
    if f.cur and f.cur.name == name and f.shown then return f end
  end
end
function at(name) local f = ring(name) if not f then return nil end return f.px * f.scale, f.py * f.scale, f.scale end
-- Play `secs` at sixty frames a second; of each ring named, the largest move in one frame and the
-- furthest right it got.
function play(secs, a, b)
  local out = { stepA = 0, rightA = -1, stepB = 0, rightB = -1 }
  local ax, bx = a and at(a), b and at(b)
  for _ = 1, math.floor(secs * 60 + 0.5) do
    NOW = NOW + 1 / 60
    if ROW.shown and ROW.scripts.OnUpdate then ROW.scripts.OnUpdate(ROW, 1 / 60) end
    if a then
      local x = at(a)
      if x and ax then out.stepA = math.max(out.stepA, math.abs(x - ax)) end
      if x then out.rightA = math.max(out.rightA, x) end
      ax = x
    end
    if b then
      local x = at(b)
      if x and bx then out.stepB = math.max(out.stepB, math.abs(x - bx)) end
      if x then out.rightB = math.max(out.rightB, x) end
      bx = x
    end
  end
  return out
end
'''
lua = world()
check('the rings are built', lua.eval('OKB') is True, lua.eval('tostring(ERRB)'))
SEAL, SND = 'Seal of Righteousness', 'Slice and Dice'
HOME_X, HOME_Y, MID = 300 + 8 + 13, 120 + 8 + 13, 800
def near(a, b, by=0.6): return a is not None and abs(a - b) <= by

# 1. one ring: out to the middle as it runs low, and home on a recast
lua.execute('cast(100) R = play(1)')
x, y, sc = lua.eval('at("%s")' % SEAL)
check('a seal cast: its ring at home in the corner', near(x, HOME_X) and near(y, HOME_Y) and sc == 1, (x, y, sc))
lua.execute('R = play(26.5, "%s")' % SEAL)       # 30 s seal: low from 4.5 s left
x, y, sc = lua.eval('at("%s")' % SEAL)
check('running low: the ring stands in the middle of the screen, larger', near(x, MID) and near(y, H := 900 / 2 - 190) and near(sc, 1.9, 0.01), (x, y, sc))
check('... and got there smoothly', lua.eval('R.stepA') < 20, lua.eval('R.stepA'))
lua.execute('cast(100) R1 = play(0.12, "%s")' % SEAL)
check('cast again: the ring sets off from where it stands (no hop in its first frames)', lua.eval('R1.stepA') < 2.5, lua.eval('R1.stepA'))
check('... and never goes right of where it stood', lua.eval('R1.rightA') <= MID + 0.6, lua.eval('R1.rightA'))
lua.execute('R2 = play(1.2, "%s")' % SEAL)
x, y, sc = lua.eval('at("%s")' % SEAL)
check('... the whole way home without a jump', lua.eval('R2.stepA') < 20 and lua.eval('R2.rightA') <= MID + 0.6, (lua.eval('R2.stepA'), lua.eval('R2.rightA')))
check('... and is home again at its own size', near(x, HOME_X) and near(y, HOME_Y) and sc == 1, (x, y, sc))

# 2. two rings in the middle; one is cast again, the other stays
lua.execute('play(21) cast(200) play(4.4)')     # the seal has 4.4 s left of 30: low. Slice and Dice (9 s) low from 4 s left
lua.execute('R = play(2.5, "%s", "%s")' % (SEAL, SND))
sx = lua.eval('at("%s")' % SEAL)[0]
dx = lua.eval('at("%s")' % SND)[0]
STEP = 26 * 1.9 + 14
check('two running low: side by side about the middle', near(sx, MID - STEP / 2) and near(dx, MID + STEP / 2), (sx, dx))
check('... the first made room by sliding, not by a jump', lua.eval('R.stepA') < 4, lua.eval('R.stepA'))
lua.execute('cast(100) R1 = play(0.12, "%s", "%s")' % (SEAL, SND))
check('the seal cast again: it sets off from its own place', lua.eval('R1.stepA') < 2.5 and lua.eval('R1.rightA') <= sx + 0.6, (lua.eval('R1.stepA'), lua.eval('R1.rightA')))
check('... and the one that stays does not jump', lua.eval('R1.stepB') < 4, lua.eval('R1.stepB'))
lua.execute('R2 = play(1.5, "%s", "%s")' % (SEAL, SND))
x, y, sc = lua.eval('at("%s")' % SEAL)
dx = lua.eval('at("%s")' % SND)[0]
check('... the seal is home', near(x, HOME_X) and sc == 1, (x, sc))
check('... the other has slid to the middle', near(dx, MID) and lua.eval('R2.stepB') < 4, (dx, lua.eval('R2.stepB')))

# 3. out again later: it sets out for the middle of the screen, not for an old place
# (the other ring is sent away by its right-click, as the player can)
lua.execute('local f = ring("%s") f.dismiss(f) R = play(26.5, "%s")' % (SND, SEAL))
x = lua.eval('at("%s")' % SEAL)
check('the seal running low again, alone: straight to the middle', x is not None and near(x[0], MID) and lua.eval('R.rightA') <= MID + 0.6
      and lua.eval('R.stepA') < 20, (x and x[0], lua.eval('R.rightA'), lua.eval('R.stepA')))
# the one left in the middle when the other is sent away while both stand there
lua.execute('cast(200) play(5.2) R = play(2, "%s", "%s")' % (SEAL, SND))
sx = lua.eval('at("%s")' % SEAL)[0]
check('two in the middle again', near(sx, MID - STEP / 2), sx)
lua.execute('local f = ring("%s") f.dismiss(f) R = play(1, "%s")' % (SND, SEAL))
sx = lua.eval('at("%s")' % SEAL)[0]
check('one sent away: the one left slides to the middle', near(sx, MID) and lua.eval('R.stepA') < 4, (sx, lua.eval('R.stepA')))

# 4. the flash (0.1.845, asked for: "i need the seal reminder ring to be more remind-y, maybe similar to
# the talent point reminder flash, but maybe not quite so obnoxious")
CLEAR = 'for _, f in ipairs(FRAMES) do if f.cur and f.shown and f.dismiss then f.dismiss(f) end end PLAYS, STOPS = {}, 0 '
def plays(w=None): return int((w or lua).eval('#PLAYS'))
def diag(key, w=None): return (w or lua).eval('MinimalUIDB.ringdiag and MinimalUIDB.ringdiag[...]', key)
lua.execute(CLEAR + 'MinimalUIDB.ringdiag = nil play(1) cast(100) play(25)')        # 5 s left of 30: low from 4.5
check('the flash: none while the seal has time', plays() == 0, plays())
lua.execute('play(0.8)')                                                            # low, and on its way (0.9 s)
check('... none on its way to the middle', plays() == 0, plays())
lua.execute('play(1.0)')
check('... one as it lands in the middle', plays() == 1, plays())
check('... the soft one, by default: one beat', lua.eval('PLAYS[1].o.beats') == 1, lua.eval('PLAYS[1].o.beats'))
check('... on the ring itself, above its picture', lua.eval('PLAYS[1].host == ring("%s")' % SEAL) and lua.eval('PLAYS[1].host.madeFx.level') == 7,
      lua.eval('PLAYS[1].host.madeFx.level'))
lua.execute('play(3.0)')                                                            # 0.2 s left
check('... no more while it runs down', plays() == 1, plays())
lua.execute('play(0.5)')
check('... one the moment it runs out', plays() == 2, plays())
lua.execute('play(2.5)')
check('... not again for three seconds', plays() == 2, plays())
lua.execute('play(0.7)')
check('... then again', plays() == 3, plays())
lua.execute('play(3.0)')
check('... and every three seconds while it stands there run out', plays() == 4, plays())
w1 = world()
w1.execute('cast(100) play(37)')
check('... one flash made for a ring, played again and again', plays(w1) == 4 and w1.eval('MADE') == 1, (plays(w1), w1.eval('MADE')))
check('... on record: landed 1, run out 1, still out 2',
      (diag('flash (soft): landed in the middle'), diag('flash (soft): run out'), diag('flash (soft): still out')) == (1, 1, 2),
      (diag('flash (soft): landed in the middle'), diag('flash (soft): run out'), diag('flash (soft): still out')))
lua.execute('STOPS = 0 cast(100) play(10)')
check('cast again: a flash in play is put out, and no more come', lua.eval('STOPS') >= 1 and plays() == 4, (lua.eval('STOPS'), plays()))
lua.execute('play(30)')
check('... until that one runs low and out in its turn', plays() > 4, plays())

# the three strengths
lua.execute(CLEAR + 'QB.db.recastFlash = "off" cast(100) play(40)')
check('set to none: the ring as it was, no flash', plays() == 0, plays())
lua.execute(CLEAR + 'QB.db.recastFlash = "strong" cast(100) play(31)')
check('set to strong: it flashes', plays() == 2, plays())
strong = dict(lua.eval('PLAYS[1].o'))
lua.execute(CLEAR + 'QB.db.recastFlash = "soft" cast(100) play(27)')
soft = dict(lua.eval('PLAYS[1].o'))
check('... strong is three beats', strong['beats'] == 3, strong['beats'])
check('... soft is the lesser in every measure',
      all(soft[k] < strong[k] for k in ('beats', 'spread', 'burst', 'wave', 'gain')), (soft, strong))
# (in the middle a ring is drawn 1.9 times larger, and its flash with it)
check('... strong reaches as far on the screen as the talent mark (26 thrown, 240 of light, 140 of ring)',
      abs(strong['spread'] * 1.9 - 26) < 1.5 and abs(strong['burst'] * 1.9 - 240) < 8 and abs(strong['wave'] * 1.9 - 140) < 6 and strong['gain'] == 1,
      strong)
check('... soft reaches about half as far', all(0.4 <= soft[k] / strong[k] <= 0.7 for k in ('spread', 'burst', 'wave')), soft)
check('... a flash is the ring\'s own size and shape', soft['size'] == 26 and soft['shape'] == 'M/circle.tga', (soft['size'], soft['shape']))

# kept in the corner (the setting off): it flashes as it turns red, without waiting to land
lua.execute(CLEAR + 'QB.db.recastCentre = false MinimalUIDB.ringdiag = nil cast(100) play(25.8)')
x, y, sc = lua.eval('at("%s")' % SEAL)
check('a ring kept in the corner: flashes there as it turns red', plays() == 1 and near(x, HOME_X) and sc == 1
      and diag('flash (soft): running low') == 1, (plays(), x, sc))
lua.execute('play(5)')
check('... and as it runs out', plays() == 2, plays())
lua.execute('QB.db.recastCentre = nil')

# out of a fight: run out, once more, then the ring leaves and nothing flashes
lua.execute(CLEAR + 'FIGHT = false cast(100) play(30.3)')
a = plays()
lua.execute('play(4)')
b = plays()
lua.execute('play(12)')
check('out of a fight: as it runs out, once more, then the ring leaves and it is quiet', (b - a, plays() - b) == (1, 0)
      and lua.eval('ring("%s") == nil' % SEAL), (a, b, plays()))
lua.execute('FIGHT = true')

# with no flash to be had (the module away, or its making refused) the rings run all the same
for what, how in (('the flash module away', 'ns.modules.Extras = nil'),
                  ('the flash refusing to be made', 'ns.modules.Extras.Flash = function() error("no") end')):
    w2 = world()
    w2.execute(how + ' cast(100) play(40)')
    check(what + ': the ring still runs, and stands run out in the middle', plays(w2) == 0 and w2.eval('ring("%s") ~= nil' % SEAL)
          and near(w2.eval('at("%s")' % SEAL)[0], MID), plays(w2))

# 5. the flash itself (Extras.lua `EX.Flash`): as it always was with nothing asked, calmer when asked
XSRC = io.open(os.path.join(ADDON, 'Extras.lua'), encoding='utf-8').read()
XBLOCK = XSRC[XSRC.index('function EX.Flash(host, o)'):XSRC.index('-- ── Reactive spells')]
fl = world()
fl.execute(r'''
local base = widget
TEX = {}
function widget(parent)
  local w = base(parent)
  function w:SetSize(a, b) self.w = a self.maxw = math.max(self.maxw or 0, a) end
  function w:SetPoint(p, x, y)
    if type(x) == "number" then self.far = math.max(self.far or 0, math.sqrt(x * x + y * y)) end
  end
  function w:SetVertexColor(r, g, b, a) self.a = a self.maxa = math.max(self.maxa or 0, a) end
  function w:Hide() local was = self.shown self.shown = false if was and self.scripts.OnHide then self.scripts.OnHide(self) end end
  function w:CreateTexture() local t = widget(self) TEX[#TEX + 1] = t return t end
  return w
end
EX = {}
''' + XBLOCK + r'''
-- Make one, play it to its end at sixty frames a second: how long it showed, and what its parts did.
function run(o, stopAt)
  TEX = {}
  local host = widget()
  local fx = EX.Flash(host, o)
  local out = { hiddenAtFirst = not fx.shown }
  fx.Play()
  local t = 0
  while fx.shown and t < 10 do
    t = t + 1 / 60
    fx.scripts.OnUpdate(fx, 1 / 60)
    if stopAt and t >= stopAt and fx.shown then fx.Stop() end
  end
  out.secs = t
  -- (with no emblem: the two ghosts, the white, the burst, the ring of light, in the order they are made)
  out.thrown, out.white, out.burst, out.burstA = TEX[1].far, TEX[3].maxa, TEX[4].w, TEX[4].maxa
  out.wave, out.waveA = TEX[5].maxw, TEX[5].maxa
  out.dark = true
  for _, x in ipairs(TEX) do if (x.a or 0) ~= 0 then out.dark = false end end
  out.fx = fx
  return out
end
A = run({ size = 22, shape = "c" })
B = run({ size = 26, shape = "c", beats = 1, spread = 8, burst = 70, wave = 48, gain = 0.7 })
C = run({ size = 22, shape = "c" }, 0.3)
-- (stopped, then played again: from the beginning, its whole length)
C.fx.Play()
C.again = 0
while C.fx.shown and C.again < 10 do C.again = C.again + 1 / 60 C.fx.scripts.OnUpdate(C.fx, 1 / 60) end
''')
g = lambda k: fl.eval(k)
check('the flash with nothing asked is the one it always was: three beats of 0.6 s', abs(g('A.secs') - 1.8) < 0.04 and g('A.hiddenAtFirst'), g('A.secs'))
check('... ghosts thrown 26, light 240 wide, the ring of light 140 past the host',
      24 < g('A.thrown') <= 26 and g('A.burst') == 240 and 22 + 130 < g('A.wave') <= 22 + 140, (g('A.thrown'), g('A.burst'), g('A.wave')))
check('... at full strength', 0.8 < g('A.white') <= 0.9 and 0.75 < g('A.burstA') <= 0.85 and 0.25 < g('A.waveA') <= 0.32,
      (g('A.white'), g('A.burstA'), g('A.waveA')))
check('... and dark again at its end', g('A.dark'))
check('the calmer one: a single beat', abs(g('B.secs') - 0.6) < 0.04, g('B.secs'))
check('... thrown no further than asked, the light and its ring no wider',
      6 < g('B.thrown') <= 8 and g('B.burst') == 70 and 26 + 40 < g('B.wave') <= 26 + 48, (g('B.thrown'), g('B.burst'), g('B.wave')))
check('... and every strength times what was asked (0.7)',
      g('B.white') <= 0.9 * 0.7 + 1e-6 and g('B.burstA') <= 0.85 * 0.7 + 1e-6 and g('B.waveA') <= 0.32 * 0.7 + 1e-6 and g('B.white') > 0.5,
      (g('B.white'), g('B.burstA'), g('B.waveA')))
check('... dark at its end', g('B.dark'))
check('put out half way: gone at once, nothing left lit', abs(g('C.secs') - 0.3) < 0.04 and g('C.dark'), g('C.secs'))
check('... and played again it runs its whole length', abs(g('C.again') - 1.8) < 0.04, g('C.again'))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
