"""A self buff running low in a fight: the plate in the pill's place.

The "SELF BUFF IN A FIGHT" block of QuickBuff.lua, with the file's own
QB:Threshold, is run against the stand-in game of self_missing.py (read out
of that file), which is given what this part needs, as read in the game's
code (Blizzard_AuraContainer, build 1.60.1): a slot makes ONE button; a
status bar handed to an aura button with SetDurationBar must be under that
button, and the game then runs it over the buff's length; SetDurationText
takes a text under the button; nothing under an aura button may be touched
in a fight. The bar-and-clip road itself was seen working in game (the
trial of 0.1.784, 2026-12-23).

    PYTHONPATH=<folder with lupa> python dist/tests/self_low.py [-v]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'QuickBuff.lua'), encoding='utf-8').read()
PANEL = io.open(os.path.join(ADDON, 'Panel.lua'), encoding='utf-8').read()
CHUNK = SRC[SRC.index('do -- SELF BUFF IN A FIGHT'):SRC.index('-- /men quickbuff : what it would cast now')]
THRESH = SRC[SRC.index('-- Rebuff threshold for a buff of duration d'):SRC.index('local bounced, skipUntil')]
OTHER = io.open(os.path.join(HERE, 'self_missing.py'), encoding='utf-8').read()
HEAD = OTHER[OTHER.index("HEAD = r'''") + len("HEAD = r'''"):OTHER.index("'''\n\nlua = ")]

# The stand-in's methods live in a local table: these lines are put into HEAD
# itself, so they are methods like the others.
MORE = r'''
function M:SetStatusBarTexture(t) self.fill = widget("Texture", nil, self) self.fill.fillOf = self end
function M:GetStatusBarTexture() return self.fill end
function M:SetStatusBarColor(r, g, b, a) self.barAlpha = a end
function M:SetMinMaxValues(lo, hi) self.lo, self.hi = lo, hi end
function M:SetValue(v) self.value = v end
function M:GetFont() return "our.ttf", 11, "" end
function M:SetFont(file, size, flags) self.font = file end
function M:SetDurationBar(bar, opts)
  assert(self.kind == "AuraButton", "SetDurationBar: an aura button")
  assert(type(bar) == "table" and bar.kind == "StatusBar", "SetDurationBar: a status bar")
  assert(isUnder(bar, self), "SetDurationBar: the bar must be under the button")
  assert(not bar.secure, "SetDurationBar: not a guarded object")
  assert(type(opts) == "table" and opts.direction == 0, "SetDurationBar: elapsed time")
  if NO_BAR then error("no duration bar on this game") end
  self.durationBar = bar
end
function M:SetDurationText(fs, opts)
  assert(self.kind == "AuraButton" and type(fs) == "table" and fs.kind == "FontString" and isUnder(fs, self), "SetDurationText: a text under the button")
  self.durationText = fs
end
'''
HEAD = HEAD.replace('local function made(self, n, opts)', MORE + 'local function made(self, n, opts)')
assert 'function M:SetDurationBar' in HEAD
TAIL = r'''
-- A bar's fill: from the bar's left end, as wide as the share of its range.
local rect0 = rect
function rect(w)
  if w.fillOf then
    local b = w.fillOf
    local r = rect0(b)
    local lo, hi, v = b.lo or 0, b.hi or 1, b.value or 0
    local sh = math.max(0, math.min(1, (v - lo) / (hi - lo)))
    return { r[1], r[1] + (r[2] - r[1]) * sh, r[3], r[4] }
  end
  return rect0(w)
end
-- Only what is under an aura button may hang on that button's bar.
local mt = getmetatable(UIParent)
local index0 = mt.__index
mt.__index = function(t, k)
  local f = index0(t, k)
  if k == "SetPoint" and f then
    return function(self, point, rel, ...)
      if type(rel) == "table" and (rel.fillOf or rel.kind == "StatusBar") and auraButton(rel) and auraButton(self) ~= auraButton(rel) then
        error("a frame not under the aura button can't be anchored to its bar")
      end
      return f(self, point, rel, ...)
    end
  end
  return f
end
-- The game runs the bar of a slot whose buff is on; the time is its own.
local game0 = game
function game()
  game0()
  for _, w in ipairs(ALL) do
    if w.kind == "AuraContainer" then
      for _, sl in pairs(w.slots) do
        local b = sl.button
        if b.shown and b.durationBar then b.durationBar.lo, b.durationBar.hi, b.durationBar.value = 0, 1, GONE end
        if b.shown and b.durationText then b.durationText.text = tostring(math.floor(LEN * (1 - GONE))) .. " s" end
      end
    end
  end
end
function alphaOf(w) local a = 1 while w do a = a * (w.alpha or 1) w = w.parent end return a end
function plateOf(sfx)
  return find("FontString", function(w) return w.text == "Lightning Shield" and auraButton(w) ~= nil end)
end
function underButtons()
  local n = 0
  for _, w in ipairs(ALL) do if w.kind ~= "AuraButton" and auraButton(w) then n = n + 1 end end
  return n
end
function mouseUnderButtons()
  for _, w in ipairs(ALL) do if auraButton(w) and (w.mouse or w.secure) then return true end end
  return false
end
'''
EXT = r'''
Enum = { StatusBarTimerDirection = { ElapsedTime = 0, RemainingTime = 1 } }
LEN, GONE = 600, 0   -- the buff's length, and the share of it gone
C_UnitAuras.GetAuraDataBySpellName = function(_, name)
  if ON and KNOWN[name] and KNOWN[name].spellID == ON then return { spellId = ON, duration = LEN } end
end
KNOWN["Rockbiter Weapon"] = { spellID = 8017, iconID = 1 }
function auraButton(w)
  while w do if w.kind == "AuraButton" then return w end w = w.parent end
end
FONTED = {}
function ns:SetFont(fs) FONTED[#FONTED + 1] = fs end
''' + TAIL

fails, n = [], [0]
def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra != '' and not ok else ''))

class Game:
    def __init__(self, before='', seen=True):
        self.rt = L.LuaRuntime(unpack_returned_tuples=True)
        self.rt.execute(HEAD)
        self.rt.execute(EXT)
        self.rt.execute(THRESH)
        self.rt.execute(before)
        self.rt.execute(CHUNK)
        self.G = self.rt.globals()
        self.timers()
        if seen:
            self.aura()
    def timers(self):
        for f in list(self.G.TIMERS.values()):
            f()
        self.rt.execute('TIMERS = {}')
    def aura(self):          # your buffs changed, out of a fight
        self.rt.execute('EVENTS.UNIT_AURA.script()')
    def log(self):
        t = self.G.MinimalUIDB['selffight']
        return [t[i] for i in range(1, len(t) + 1)] if t else []
    def R(self, name):
        r = self.rt.eval('rect(%s)' % name)
        return [r[i] for i in range(1, 5)]
    def at(self, gone, on=324):
        self.rt.execute('ON = %s GONE = %r game()' % (on if on else 'nil', gone))
    def plate(self):         # how much of the plate is seen, and how strongly
        w, h = self.rt.eval('seen(plate)')
        return w, h, self.rt.eval('alphaOf(plate)')
    def arm(self, c=''):
        ok = self.rt.eval('QB.SelfArm(false%s)' % c)
        self.rt.execute('face = find("FontString", function(w) return w.text == "Lightning Shield" and not auraButton(w) end).parent '
                        'cast = MeniscusSelfBuffCast pl = plateOf() plate = pl and pl.parent')
        return ok

print('1. made once the buff has been seen on you')
g = Game(before='ON = nil', seen=False)
check('1a no length on file: the pill is made, the low part is not', g.G.MeniscusSelfBuff is not None
      and g.G.MeniscusSelfBuffLowGate is None and not any('low part' in s for s in g.log()), g.log())
g.rt.execute('ON = 324')
g.aura()
check('1b seen on you out of a fight: its length is kept', g.rt.eval('MinimalUIDB.selfLen["Water Shield"]') == 600)
check('1c and the low part is made, nothing refused', g.G.MeniscusSelfBuffLowGate is not None
      and any('the low part built for Water Shield: plate at 20% left of 600 s; the time left: written by the game' in s for s in g.log())
      and not any('REFUSED' in s for s in g.log()), g.log())
g.aura()
check('1d made once', sum('the low part built' in s for s in g.log()) == 1 and sum('lasts 600 s' in s for s in g.log()) == 1, g.log())
check('1e its holder is ours, always shown (a container follows buffs only then), unseen out of a fight',
      g.rt.eval('MeniscusSelfBuffLow.shown == true and MeniscusSelfBuffLow.parent == UIParent and MeniscusSelfBuffLow.alpha == 0') is True)
check('1f the container is its child, with one slot and no group',
      g.rt.eval('(function() local c = MeniscusSelfBuffLowGate local s, gr = 0, 0 for _ in pairs(c.slots) do s = s + 1 end for _ in pairs(c.groups) do gr = gr + 1 end '
                'return c.parent == MeniscusSelfBuffLow and s == 1 and gr == 0 and c.slots.low ~= nil and c.unit == "player" end)()') is True)
check('1g the slot goes by the buff\'s numbers', g.rt.eval('MeniscusSelfBuffLowGate.slots.low.opts.candidateFilters.includeSpellIDs[324]') is True)
check('1h nothing under the aura button takes the mouse; the button itself passes it on',
      g.rt.eval('mouseUnderButtons()') is False and g.rt.eval('MeniscusSelfBuffLowGate.slots.low.button.mouse') is False)
check('1i no text under an aura button is on the list of texts restyled later',
      g.rt.eval('(function() for _, f in ipairs(FONTED) do if auraButton(f) then return false end end return #FONTED > 0 end)()') is True)
check('1j the plate\'s texts are in our typeface', g.rt.eval('plateOf().font') == 'our.ttf')
check('1k the bar is unseen and handed to the game, the time\'s text too',
      g.rt.eval('(function() local b = MeniscusSelfBuffLowGate.slots.low.button return b.durationBar ~= nil and b.durationBar.barAlpha == 0 and b.durationText ~= nil end)()') is True)

print('2. in a fight: when the plate is seen')
check('2a armed', g.arm() is True)
g.rt.execute('combat = true')
W = g.G.face.w
g.at(0)
check('2b the plate lies exactly on the pill\'s spot', g.R('plate') == g.R('cast') and g.R('plate') == g.R('face'), (g.R('plate'), g.R('cast')))
check('2c in a fight its holder is at full strength', g.rt.eval('MeniscusSelfBuffLow.alpha') == 1)
for gone in (0, 0.3, 0.6, 0.77, 0.779):
    g.at(gone)
    w, h, a = g.plate()
    check('2d %.1f%% gone: nothing of the plate' % (gone * 100), w == 0 or h == 0, (w, h))
g.at(0.79)
w, h, a = g.plate()
check('2e half-way through the wipe: about half the plate, from its left', abs(w - W / 2) <= 6 and h == 25 and a == 1, (w, W))
cl, pr = g.R('plate.parent'), g.R('plate')
check('2f the wipe comes from the left', cl[1] > pr[0] and cl[1] < pr[1] and cl[0] < pr[0], (cl, pr))
for gone in (0.8, 0.85, 0.95, 0.999, 1):
    g.at(gone)
    w, h, a = g.plate()
    check('2g %.1f%% gone (a fifth or less left): the whole plate' % (gone * 100), w == W and h == 25 and a == 1, (w, h, a))
cl, pr = g.R('plate.parent'), g.R('plate')
check('2h and its rim is inside the clip on every side', cl[0] < pr[0] and cl[1] >= pr[1] + 4 and cl[2] >= pr[2] + 4 and cl[3] <= pr[3] - 4, (cl, pr))
check('2i the time left is the game\'s writing', g.rt.eval('MeniscusSelfBuffLowGate.slots.low.button.durationText.text') == '0 s')
g.at(0.9)
check('2j low, and the pill\'s own face stays put away', g.rt.eval('seen(face)')[0] == 0)
spot = ((g.R('cast')[0] + g.R('cast')[1]) / 2, g.R('cast')[3] + 12)
check('2k low: a click on the spot still casts nothing (a warning, not a button)', g.rt.eval('taker(%r, %r, cast)' % spot) == 'guard')
g.at(0.9, on=None)
w, h, a = g.plate()
check('2l the buff goes: the plate goes with it, the pill\'s face shows and a click casts',
      (w == 0 or h == 0) and g.rt.eval('seen(face)') == (W, 25) and g.rt.eval('taker(%r, %r, cast)' % spot) == 'cast', (w, h))
g.at(0.02)
w, h, a = g.plate()
check('2m cast again: nothing of the plate, the face put away', (w == 0 or h == 0) and g.rt.eval('seen(face)')[0] == 0, (w, h))
g.at(0.9, on=999)
w, h, a = g.plate()
check('2n another buff on you is not this one running low', w == 0 or h == 0, (w, h))

print('3. when it is not to be seen')
g.at(0.9)
g.rt.execute('MAP = true QB.SelfMapLook()')
check('3a the map up, in a fight: unseen', g.plate()[2] == 0)
g.rt.execute('MAP = false QB.SelfMapLook()')
check('3b the map closed: seen again', g.plate()[2] == 1 and g.plate()[0] == W)
g.rt.execute('combat = false QB.SelfDisarm()')
check('3c the fight over: unseen (the usual pill offers it early out of a fight)', g.plate()[2] == 0 and g.rt.eval('MeniscusSelfBuffLow.shown') is True)
check('3d the next fight: seen again', g.arm() is True and g.plate()[2] == 1)
g.rt.execute('combat = false QB.SelfDisarm()')

print('4. with the weapon enchant in the same place')
check('4a armed, the enchant carried', g.arm(', { spell = "Rockbiter Weapon", icon = 1 }') is True and g.G.QB.SelfCarried() is True)
g.rt.execute('combat = true')
g.at(0.9)
check('4b enchant not known missing: the low plate', g.plate()[2] == 1 and g.plate()[0] == W)
g.rt.execute('QB.SelfLook(true)')
check('4c enchant missing: its face has the place, the low plate is unseen',
      g.plate()[2] == 0 and g.rt.eval('(function() local e = find("FontString", function(w) return w.text == "Rockbiter Weapon" end).parent local w = seen(e) return w > 0 and alphaOf(e) == 1 end)()') is True)
g.rt.execute('QB.SelfLook(false)')
check('4d enchant back on: the low plate again', g.plate()[2] == 1)
g.rt.execute('QB.SelfLook(true) MAP = true QB.SelfMapLook() MAP = false QB.SelfMapLook()')
check('4e the map opened and closed with the enchant missing: still the enchant\'s place', g.plate()[2] == 0)
g.rt.execute('combat = false QB.SelfDisarm()')
check('4f the fight over: unseen', g.plate()[2] == 0)
check('4g nothing was refused in any of it', not any('REFUSED' in s or 'stopped' in s for s in g.log()), g.log())

print('5. the buff\'s other numbers, and other lengths')
g.rt.execute('KNOWN["Lightning Shield"].spellID = 324 '
             'C_UnitAuras.GetAuraDataBySpellName = function(_, name) if name == "Lightning Shield" then return { spellId = 4444, duration = 600 } end end')
g.aura()
check('5a a number the buff is seen to carry is told to the low part as well',
      g.rt.eval('MeniscusSelfBuffLowGate.slots.low.opts.candidateFilters.includeSpellIDs[4444]') is True
      and g.rt.eval('MeniscusSelfBuffGate.groups.selfbuff.opts.candidateFilters.includeSpellIDs[4444]') is True)
g2 = Game(before='LEN = 1800')
check('5b half an hour long: two minutes of it is the warning', any('plate at 7% left of 1800 s' in s for s in g2.log()), g2.log())
g2.arm()
g2.rt.execute('combat = true')
W2 = g2.G.face.w
g2.at(0.91)
w, h, a = g2.plate()
check('5c ... nothing with more than two minutes and the wipe left', w == 0 or h == 0, (w, h))
g2.at(1 - 120 / 1800.0)
w, h, a = g2.plate()
check('5d ... the whole plate at two minutes left', abs(w - W2) < 0.01 and h == 25, (w, W2))
g3 = Game(before='LEN = 300')
check('5e five minutes long: a quarter of it', any('plate at 25% left of 300 s' in s for s in g3.log()), g3.log())
g4 = Game(before='LEN = 30')
check('5f under a minute long: left out, and said so', g4.G.MeniscusSelfBuffLowGate is None and any('left out' in s for s in g4.log()), g4.log())
g5 = Game(before='MinimalUIDB.selfLen = { ["Water Shield"] = 600 } ON = nil', seen=False)
check('5g a length kept from an earlier session: made ahead of the first fight, the buff not on',
      g5.G.MeniscusSelfBuffLowGate is not None and any('the low part built' in s for s in g5.log()), g5.log())
g6 = Game(before='MinimalUIDB.selfLen = { ["Water Shield"] = "x" } ON = nil', seen=False)
check('5h what is not a length is not taken for one', g6.G.MeniscusSelfBuffLowGate is None)

g11 = Game(before='MinimalUIDB.lowShare = 0.9')
check('5i /men lowwarn 0.9, after a reload: the plate once a tenth has gone', any('plate at 90% left of 600 s' in s for s in g11.log()), g11.log())
g11.arm(); g11.rt.execute('combat = true'); g11.at(0.05)
w1 = g11.plate()[0]
g11.at(0.1)
check('5j ... not before, and whole from then', w1 == 0 and g11.plate()[0] == g11.G.face.w, (w1, g11.plate()))
g11.rt.execute('PRINTED = {} ns.commands.lowwarn("0.5")')
check('5k the command keeps the share and says a reload is needed', g11.rt.eval('MinimalUIDB.lowShare') == 0.5 and '/reload' in g11.rt.eval('PRINTED[1]'))
g11.rt.execute('ns.commands.lowwarn("off")')
check('5l off: the usual rule again', g11.rt.eval('MinimalUIDB.lowShare') is None)
g11.rt.execute('ns.commands.lowwarn("7")')
check('5m a share that is none is not kept', g11.rt.eval('MinimalUIDB.lowShare') is None)

print('6. a game that says no')
g7 = Game(before='local mt = getmetatable(UIParent) local i0 = mt.__index mt.__index = function(t, k) if k == "SetDurationText" then return nil end return i0(t, k) end')
check('6a no time text to be had: the plate is made all the same, and the record says so',
      g7.G.MeniscusSelfBuffLowGate is not None and any('the low part built' in s and 'the time left: REFUSED' in s for s in g7.log()), g7.log())
g7.arm(); g7.rt.execute('combat = true'); g7.at(0.9)
check('6b ... and seen when low', g7.plate()[0] == g7.G.face.w and g7.plate()[2] == 1)
g8 = Game(before='NO_BAR = true')
check('6c the bar refused: no low part, said with the step', not any('the low part built' in s for s in g8.log())
      and any('the low part: the plate REFUSED at handing the bar to the game' in s for s in g8.log()), g8.log())
g8.arm(); g8.rt.execute('combat = true'); g8.at(0.9)
check('6d ... its holder stays unseen in a fight, and the pill works as before',
      g8.rt.eval('MeniscusSelfBuffLow.alpha') == 0 and g8.rt.eval('seen(face)')[0] == 0)
g8.at(0.9, on=None)
check('6e ... the buff gone: the pill\'s face', g8.rt.eval('seen(face)')[0] == g8.G.face.w)
g9 = Game(before='local cf = CreateFrame function CreateFrame(kind, name, ...) local w = cf(kind, name, ...) if name == "MeniscusSelfBuffLowGate" then w.AddAuraSlot = nil end return w end')
check('6f a container without slots: no low part, and said so', any('no aura container with slots' in s for s in g9.log())
      and not any('the low part built' in s for s in g9.log()), g9.log())
check('6g ... and the pill itself stands', g9.arm() is True)
g10 = Game(before='ON = nil', seen=False)
g10.rt.execute('combat = true ON = 324')
g10.aura()
check('6h in a fight nothing is learned and nothing made', g10.rt.eval('MinimalUIDB.selfLen') is None and g10.G.MeniscusSelfBuffLowGate is None)

print('7. the trial is gone')
check('7a no /men lowtest, no rig', g.rt.eval('ns.commands.lowtest') is None and 'MeniscusLowTest' not in SRC and 'lowtestOn' not in SRC)
check('7b no help line for it, and one for the new command', 'lowtest' not in PANEL and '/men lowwarn [share | off]' in PANEL)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
