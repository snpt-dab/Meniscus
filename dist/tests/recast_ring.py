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
function ns:CharKey() return "me" end
function ns:CreateText(parent) return widget(parent) end
SPELLS = { [100] = "Seal of Righteousness", [101] = "Seal of Command", [200] = "Slice and Dice" }
C_Spell = { GetSpellName = function(id) return SPELLS[id] end, GetSpellTexture = function() return 1 end }
C_UnitAuras = { GetAuraDataBySpellName = function() return nil end }
C_Timer = { After = function(d, f) QUEUE[#QUEUE + 1] = f end }
GameTooltip = widget()
function GetTime() return NOW end
function InCombatLockdown() return true end
function UnitIsDeadOrGhost() return false end
'''
lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(HEAD)
lua.execute(BLOCK + r'''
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
''')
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

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
