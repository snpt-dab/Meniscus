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
SPELLS = { [100] = "Seal of Righteousness", [101] = "Seal of Command", [200] = "Slice and Dice", [300] = "Battle Shout" }
C_Spell = { GetSpellName = function(id) return SPELLS[id] end, GetSpellTexture = function() return 1 end }
AURA = {}
C_UnitAuras = { GetAuraDataBySpellName = function(unit, name) return AURA[name] end }
C_Timer = { After = function(d, f) QUEUE[#QUEUE + 1] = f end }
GameTooltip = widget()
function GetTime() return NOW end
FIGHT = true
function InCombatLockdown() return FIGHT end
function UnitIsDeadOrGhost() return false end
'''
def world(pre=''):
    w = L.LuaRuntime(unpack_returned_tuples=True)
    w.execute(HEAD)
    w.execute(pre)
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
-- (an event reaches the rings only if they asked to hear it)
function ev(e) if EVF.events[e] then EVF.scripts.OnEvent(EVF, e, "player") end end
function flush() local q = QUEUE QUEUE = {} for _, f in ipairs(q) do f() end end
function kept(name) local b = MinimalUIDB.keepBuff and MinimalUIDB.keepBuff.me return b and b[name] or nil end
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

# 6. Battle Shout: a ring that is kept (0.1.862)
# The player: "it's not so obvious that i need to cast it once i've been OOC
# for a while". A plain ring leaves six seconds after running out when no
# fight is on; this one stays until the shout is cast again.
SHOUT = 'Battle Shout'
w = world()
w.execute('cast(300) play(1)')
x, y, sc = w.eval('at("%s")' % SHOUT)
check('Battle Shout cast: a ring at home, and remembered for this character', near(x, HOME_X) and w.eval('ring("%s").cur.keep' % SHOUT) is True and w.eval('kept("%s")' % SHOUT) is True,
      (x, w.eval('kept("%s")' % SHOUT)))
w.execute('cast(100) play(1)')
check('a seal is not remembered', w.eval('kept("%s")' % SEAL) is None and w.eval('ring("%s").cur.keep' % SEAL) is None)
w.execute(CLEAR)
check('a right-click on a kept ring forgets it', w.eval('kept("%s")' % SHOUT) is None and w.eval('ring("%s") == nil' % SHOUT))

# in a fight it runs out: the middle, and it stays there flashing
w = world()
w.execute('cast(300) play(112)')
x, y, sc = w.eval('at("%s")' % SHOUT)
check('low in a fight (ten seconds left of two minutes): in the middle', near(x, MID) and near(sc, 1.9, 0.01), (x, sc))
w.execute('play(9.5) P0 = #PLAYS play(8.6)')
x, y, sc = w.eval('at("%s")' % SHOUT)
check('run out in a fight, ten seconds on: still in the middle', near(x, MID) and near(sc, 1.9, 0.01), (x, sc))
w.execute('P1 = #PLAYS play(12)')
check('... and still flashing every three seconds', w.eval('#PLAYS - P1') == 4, w.eval('#PLAYS - P1'))

# the fight ends: eight seconds more in the middle, then the corner, for good
w.execute('FIGHT = false ev("PLAYER_REGEN_ENABLED") play(7)')
x, y, sc = w.eval('at("%s")' % SHOUT)
check('the fight over: seven seconds on it still shows itself in the middle', near(x, MID), x)
w.execute('play(4)')
x, y, sc = w.eval('at("%s")' % SHOUT)
check('... then it goes to its corner', near(x, HOME_X) and near(y, HOME_Y) and sc == 1, (x, y, sc))
w.execute('P2 = #PLAYS play(120)')
x, y, sc = w.eval('at("%s")' % SHOUT)
check('two minutes out of a fight: the ring is still there, in its corner', w.eval('ring("%s") ~= nil' % SHOUT) and near(x, HOME_X) and sc == 1, (x, sc))
check('... red and grey, and quiet', w.eval('#PLAYS - P2') == 0 and w.eval('ring("%s").cur.gone ~= nil' % SHOUT), w.eval('#PLAYS - P2'))

# a fight begins: back to the middle, a flash as it lands, then every three seconds
w.execute('FIGHT = true ev("PLAYER_REGEN_DISABLED") P3 = #PLAYS play(0.9)')
check('a fight begins: the ring sets off, and does not flash on its way', w.eval('#PLAYS - P3') == 0 and w.eval('at("%s")' % SHOUT)[0] > HOME_X + 50,
      (w.eval('#PLAYS - P3'), w.eval('at("%s")' % SHOUT)[0]))
w.execute('play(0.4)')
x, y, sc = w.eval('at("%s")' % SHOUT)
check('... it lands in the middle with a flash', w.eval('#PLAYS - P3') == 1 and near(x, MID) and near(sc, 1.9, 0.01), (w.eval('#PLAYS - P3'), x, sc))
w.execute('play(6.2)')
check('... and flashes every three seconds until you cast', w.eval('#PLAYS - P3') == 3, w.eval('#PLAYS - P3'))
w.execute('STOPS = 0 cast(300) play(2)')
x, y, sc = w.eval('at("%s")' % SHOUT)
check('cast: the flash is put out and the ring goes home with its time', w.eval('STOPS') >= 1 and near(x, HOME_X) and sc == 1 and w.eval('ring("%s").cur.gone == nil' % SHOUT), (x, sc))

# out of a fight from the start: it runs out and is not dropped
w = world()
w.execute('FIGHT = false cast(300) cast(100) play(140)')
check('run out with no fight on: the shout\'s ring stays, a seal\'s leaves', w.eval('ring("%s") ~= nil' % SHOUT) and w.eval('ring("%s") == nil' % SEAL))
x, y, sc = w.eval('at("%s")' % SHOUT)
check('... in its corner', near(x, HOME_X) and sc == 1, (x, sc))

# taken off with time left: gone like any other, and asked for again
w = world()
w.execute('FIGHT = false cast(300) AURA["Battle Shout"] = { duration = 120, expirationTime = NOW + 120 } flush() play(5)')
check('seen on you out of a fight', w.eval('ring("%s").cur.seen' % SHOUT) is True)
w.execute('AURA["Battle Shout"] = nil ev("UNIT_AURA") flush() play(1)')
check('taken off with time to spare: the ring stays, run out', w.eval('ring("%s") ~= nil' % SHOUT) and w.eval('ring("%s").cur.gone ~= nil' % SHOUT))
check('... and it is still remembered', w.eval('kept("%s")' % SHOUT) is True)
w.execute('play(12)')
x, y, sc = w.eval('at("%s")' % SHOUT)
check('... in its corner after showing itself', near(x, HOME_X) and sc == 1, (x, sc))
w.execute('local f = ring("Battle Shout") f.scripts.OnMouseUp(f, "RightButton")')
check('a right-click: not now (gone, forgotten until the next cast)', w.eval('ring("%s") == nil' % SHOUT) and w.eval('kept("%s")' % SHOUT) is None)
w.execute('cast(300) play(1)')
check('... the next cast brings it back', w.eval('ring("%s") ~= nil' % SHOUT) and w.eval('kept("%s")' % SHOUT) is True)

# at login: remembered and not on you
w = world('MinimalUIDB.keepBuff = { me = { ["Battle Shout"] = true } } FIGHT = false')
w.execute('flush() play(20)')
x, y, sc = w.eval('at("%s")' % SHOUT)
check('at login without the shout: its ring waits in the corner', w.eval('ring("%s") ~= nil' % SHOUT) and near(x, HOME_X) and sc == 1, (x, sc))
check('... quietly', plays(w) == 0, plays(w))
w.execute('FIGHT = true ev("PLAYER_REGEN_DISABLED") play(1.4)')
x, y, sc = w.eval('at("%s")' % SHOUT)
check('... a fight begins: in the middle with a flash', near(x, MID) and plays(w) == 1, (x, plays(w)))
w.execute('play(6.2)')
check('... and every three seconds', plays(w) == 3, plays(w))
w = world('MinimalUIDB.keepBuff = { me = { ["Battle Shout"] = true } } FIGHT = false AURA["Battle Shout"] = { duration = 120, expirationTime = NOW + 80 }')
w.execute('flush() flush() play(1)')
check('at login with the shout on: a ring with the time it has left', w.eval('ring("%s") ~= nil' % SHOUT) and w.eval('ring("%s").cur.gone == nil' % SHOUT)
      and abs(w.eval('ring("%s").cur.start + ring("%s").cur.dur - NOW' % (SHOUT, SHOUT)) - 79) < 1.5, w.eval('ring("%s").cur.start + ring("%s").cur.dur - NOW' % (SHOUT, SHOUT)))
w = world('MinimalUIDB.keepBuff = { me = { ["Seal of Righteousness"] = true } } FIGHT = false')
w.execute('flush()')
check('at login a seal on file is not brought back', w.eval('ring("%s") == nil' % SEAL))

# 7. (0.1.880) the kept ring's record, and the three weak places
def notes(w):
    t = w.eval('MinimalUIDB.keepring')
    return [] if t is None else list(t.values())
def said(w, part):
    return any(part in x for x in notes(w))

# the whole of the report, with the record read afterwards
w = world()
w.execute('cast(300) play(1) FIGHT = false ev("PLAYER_REGEN_ENABLED") play(140)')
w.execute('FIGHT = true ev("PLAYER_REGEN_DISABLED") play(4.5)')
check('the report (run out with no fight on, then a fight): the record tells it',
      said(w, 'Battle Shout: a ring for 120 s') and said(w, 'run out, no fight on') and said(w, 'a fight begins, run out: called to the middle')
      and said(w, 'flashed in the middle (100% of the way'), notes(w))
check('... the flash in the middle is written once a fight', sum(1 for x in notes(w) if 'flashed' in x) == 1, notes(w))
w.execute('cast(300) play(2) FIGHT = false ev("PLAYER_REGEN_ENABLED") play(1) FIGHT = true ev("PLAYER_REGEN_DISABLED") play(1)')
check('a fight begins with time left: the record says how long the ring thinks', said(w, 'a fight begins, 11') and said(w, 's left by the ring'), notes(w))
check('a seal leaves nothing in that record', not any('Seal' in x for x in notes(w)))
w.execute('for i = 1, 30 do ev("PLAYER_REGEN_DISABLED") end')
check('the record keeps twenty lines', len(notes(w)) == 20, len(notes(w)))
w = world('QB.db.recastCentre = false')
w.execute('cast(300) play(1) FIGHT = false ev("PLAYER_REGEN_ENABLED") play(140) FIGHT = true ev("PLAYER_REGEN_DISABLED") play(4.5)')
check('with the middle switched off the record says where it flashed', said(w, 'flashed in its corner: the middle is switched off'), notes(w))

# a ring away from home lets clicks through, and is not dismissed by one
w = world()
w.execute('cast(300) play(1)')
check('at home a ring takes clicks', w.eval('ring("%s").clicks' % SHOUT) is True)
w.execute('play(125)')
check('in the middle it lets them through', w.eval('ring("%s").clicks' % SHOUT) is False and near(w.eval('at("%s")' % SHOUT)[0], MID))
w.execute('local f = ring("Battle Shout") f.scripts.OnMouseUp(f, "RightButton")')
check('a right-click in the middle does not forget the shout', w.eval('ring("%s") ~= nil' % SHOUT) and w.eval('kept("%s")' % SHOUT) is True)
w.execute('FIGHT = false ev("PLAYER_REGEN_ENABLED") play(12)')
check('home again: clicks taken again', w.eval('ring("%s").clicks' % SHOUT) is True and near(w.eval('at("%s")' % SHOUT)[0], HOME_X))
w.execute('local f = ring("Battle Shout") f.scripts.OnMouseUp(f, "RightButton")')
check('... and a right-click there forgets it, on record', w.eval('ring("%s") == nil' % SHOUT) and said(w, 'a right-click, forgotten until the next cast'), notes(w))

# at login the spell is not found at first: asked again, and the ring comes
w = world('MinimalUIDB.keepBuff = { me = { ["Battle Shout"] = true } } FIGHT = false KNOWN = false function known() return KNOWN end')
w.execute('flush() play(1)')
check('at login, the spell not found yet: no ring, and said', w.eval('ring("%s") == nil' % SHOUT) and said(w, 'on file at login: no spell of that name found (wait)'), notes(w))
w.execute('flush() play(1) flush() play(1)')
check('... asked again without filling the record', w.eval('ring("%s") == nil' % SHOUT) and len(notes(w)) == 1, notes(w))
w.execute('KNOWN = true flush() play(1)')
check('... found on a later try: the ring waits in its corner', w.eval('ring("%s") ~= nil' % SHOUT) and said(w, 'on file at login, try 4: not on you'), notes(w))
w.execute('N0 = #QUEUE flush() play(1)')
check('... and the asking stops', w.eval('#QUEUE') == 0, w.eval('#QUEUE'))
# the spell is found by name although the Quick Buff's check says no (a rank it does not hold)
w = world('MinimalUIDB.keepBuff = { me = { ["Battle Shout"] = true } } FIGHT = false function known() return nil end C_Spell.GetSpellInfo = function(name) return { spellID = 300, name = name } end')
w.execute('flush() play(1)')
check('a spell found by name is enough at login', w.eval('ring("%s") ~= nil' % SHOUT) and said(w, 'on file at login: not on you'), notes(w))
# buffs that can't be read at login
w = world('MinimalUIDB.keepBuff = { me = { ["Battle Shout"] = true } } FIGHT = false BLIND = true C_UnitAuras.GetAuraDataBySpellName = function(u, name) if BLIND then error("no") end return AURA[name] end')
w.execute('flush() play(1)')
check('buffs unreadable at login: no ring yet', w.eval('ring("%s") == nil' % SHOUT) and said(w, "your buffs can't be read (wait)"), notes(w))
w.execute('BLIND = false flush() play(1)')
check('... readable later: the ring', w.eval('ring("%s") ~= nil' % SHOUT))

# a fight begins with the shout on file and no ring at all
w = world('MinimalUIDB.keepBuff = { me = { ["Battle Shout"] = true } } FIGHT = false')
check('(no ring before the login look)', w.eval('ring("%s") == nil' % SHOUT))
w.execute('ev("PLAYER_REGEN_DISABLED") FIGHT = true play(1.4)')
x, y, sc = w.eval('at("%s")' % SHOUT)
check('a fight begins, on file, no ring, not on you: a ring, in the middle, with a flash', near(x, MID) and plays(w) == 1 and said(w, 'a fight begins with it on file and no ring: not on you'),
      (x, plays(w), notes(w)))
w = world('MinimalUIDB.keepBuff = { me = { ["Battle Shout"] = true } } FIGHT = false AURA["Battle Shout"] = { duration = 180, expirationTime = NOW + 50 }')
w.execute('ev("PLAYER_REGEN_DISABLED") FIGHT = true play(1.4)')
check('... on you: a ring at home with the time the buff itself says', w.eval('ring("%s") ~= nil' % SHOUT) and near(w.eval('at("%s")' % SHOUT)[0], HOME_X)
      and abs(w.eval('ring("%s").cur.start + ring("%s").cur.dur - NOW' % (SHOUT, SHOUT)) - 48.6) < 1 and w.eval('ring("%s").cur.dur' % SHOUT) == 180,
      w.eval('ring("%s").cur.start + ring("%s").cur.dur - NOW' % (SHOUT, SHOUT)))
w = world('MinimalUIDB.keepBuff = { me = { ["Battle Shout"] = true } } FIGHT = false QB.db.recast = false')
w.execute('ev("PLAYER_REGEN_DISABLED") FIGHT = true play(1.4)')
check('rings switched off: none made as a fight begins', w.eval('ring("%s") == nil' % SHOUT))
w = world('MinimalUIDB.keepBuff = { me = { ["Battle Shout"] = true } } FIGHT = false QB.db.ringSecs = { ["Battle Shout"] = 180 }')
w.execute('flush() play(1) cast(300) play(1)')
check('the length the buff last said is the ring\'s at a cast', w.eval('ring("%s").cur.dur' % SHOUT) == 180)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
