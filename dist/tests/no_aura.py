"""A paladin with no aura on: the aura row warns (Bars.lua "No aura on", `Bars.NoAura`).

Asked for 2026-12-06: "i need a notification on paladin, if i'm not running
an aura at all. maybe the aura bar pulses or something?"

The block is run whole against a stand-in for the game: a stance bar whose
places say picture, active, castable and spell number (the game's own
`GetShapeshiftFormInfo`, as its stance bar reads it), a clock, a fight, a
flash that writes down when it was played, and stance buttons that write
down anything done TO them. Played at twenty frames a second.

    PYTHONPATH=<pylib> python dist/tests/no_aura.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SRC = io.open(os.path.join(ADDON, 'Bars.lua'), encoding='utf-8').read()
A, B = '-- ── No aura on (0.1.864)', '-- ── end of no aura on'
BLOCK = SRC[SRC.index(A):SRC.index(B)]

n, fails = [0], []
def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' ' + str(got)))

HEAD = r'''
NOW, FIGHT, DEAD, TAXI, HIDE, CLASS = 100, false, false, false, false, "PALADIN"
FRAMES, TOUCHED, MADE_IN_FIGHT, SAID = {}, {}, 0, {}
SECRET = setmetatable({}, { __tostring = function() return "<hidden>" end })
function issecretvalue(v) return v == SECRET end
local function noop() end
function widget(parent)
  local w = { parent = parent, shown = true, scripts = {}, level = 1, kids = {} }
  function w:Show() self.shown = true end
  function w:Hide() self.shown = false end
  function w:SetShown(s) self.shown = s and true or false end
  function w:IsShown() return self.shown end
  function w:IsVisible()
    local f = self
    while f do if not f.shown then return false end f = f.parent end
    return true
  end
  function w:SetScript(s, f) self.scripts[s] = f end
  function w:RegisterEvent(e) self.events = self.events or {} self.events[e] = true end
  function w:GetFrameLevel() return self.level end
  function w:SetFrameLevel(l) self.level = l end
  function w:GetWidth() return self.wide or (self.all and self.all.wide) or 0 end
  function w:GetParent() return self.parent end
  function w:SetAllPoints(to) self.all = to or self.parent end
  function w:SetTexture(t) self.tex = t end
  function w:SetBlendMode(m) self.blend = m end
  function w:SetVertexColor(r, g, b, a) self.r, self.g, self.b, self.a = r, g, b, a end
  function w:CreateTexture(_, layer) local t = widget(self) t.layer = layer self.kids[#self.kids + 1] = t return t end
  return w
end
function CreateFrame(kind, name, parent)
  if FIGHT and parent and parent.stance then MADE_IN_FIGHT = MADE_IN_FIGHT + 1 end
  local f = widget(parent)
  FRAMES[#FRAMES + 1] = f
  return f
end
-- The game's stance buttons: anything done TO one is written down.
for i = 1, 10 do
  local b = widget()
  b.stance, b.wide, b.level, b.__muiRound, b.checked = i, 24, 5, true, false
  for _, m in ipairs({ "Show", "Hide", "SetShown", "SetPoint", "ClearAllPoints", "SetSize", "SetScale", "SetAlpha",
                       "SetFrameLevel", "SetScript", "SetParent", "SetAttribute", "SetChecked", "RegisterEvent" }) do
    b[m] = function() TOUCHED[#TOUCHED + 1] = m .. " on StanceButton" .. i end
  end
  function b:GetChecked() return self.checked end
  _G["StanceButton" .. i] = b
end
-- The stance bar: { id, active }
FORMS = {}
SPELLS = { [11] = "Devotion Aura", [12] = "Retribution Aura", [13] = "Concentration Aura", [20] = "Some Stance",
           [31] = "Bear Form", [32] = "Cat Form" }
function GetNumShapeshiftForms() if NUMHIDE then return SECRET end return #FORMS end
function GetShapeshiftFormInfo(i)
  local f = FORMS[i]
  if not f then return nil end
  if HIDE then return 1, SECRET, SECRET, f.id end
  return 1, f.active, true, f.id
end
C_Spell = { GetSpellName = function(id) if NONAMES then return nil end return SPELLS[id] end }
function UnitClass() return "Class", CLASS end
function UnitIsDeadOrGhost() return DEAD end
function UnitOnTaxi() return TAXI end
function InCombatLockdown() return FIGHT end
function GetTime() return NOW end
MinimalUIDB = {}
PLAYS, MADE, STOPS = {}, 0, 0
ns = { commands = {}, modules = { Extras = { Flash = function(host, o)
  MADE = MADE + 1
  local fx = widget(host)
  fx.Play = function() PLAYS[#PLAYS + 1] = { at = NOW, host = host, o = o } end
  fx.Stop = function() STOPS = STOPS + 1 end
  return fx
end } } }
function ns.Timed(label, fn, ...) TIMED = label return fn(...) end
function ns:Print(s) SAID[#SAID + 1] = s end
Bars = { db = {} }
CIRCLE_TEX, ROUND = "circle", "rounded"
'''
TAIL = r'''
_G.NA = Bars.NoAura
function fire(e)
  for _, f in ipairs(FRAMES) do
    if f.events and f.events[e] and f.scripts.OnEvent then f.scripts.OnEvent(f, e) end
  end
end
function pass(secs)
  for _ = 1, math.floor(secs * 20 + 0.5) do
    NOW = NOW + 0.05
    for _, f in ipairs(FRAMES) do
      if f.shown and f.scripts.OnUpdate then f.scripts.OnUpdate(f, 0.05) end
    end
  end
end
function set(i, on) FORMS[i].active = on fire("UPDATE_SHAPESHIFT_FORM") end
-- a disc's warning: is it seen, and how strong its wash and its rim
function disc(i)
  local w = NA.frames[i]
  if not w then return false, 0, 0 end
  return w:IsVisible(), w.wash.a or 0, w.rim.a or 0
end
function lit()
  local s = ""
  for i = 1, 10 do if disc(i) then s = s .. i end end
  return s
end
function count(what) return MinimalUIDB.auradiag and MinimalUIDB.auradiag[what] or 0 end
function whys() local s = {} for k, v in pairs(MinimalUIDB.auradiag or {}) do s[#s + 1] = k .. " = " .. v end table.sort(s) return table.concat(s, "; ") end
-- the strongest and weakest a disc's wash and rim get over a stretch
function breathe(i, secs)
  local lo, hi, rlo, rhi = 9, -9, 9, -9
  for _ = 1, math.floor(secs * 20 + 0.5) do
    pass(0.05)
    local _, a, r = disc(i)
    lo, hi, rlo, rhi = math.min(lo, a), math.max(hi, a), math.min(rlo, r), math.max(rhi, r)
  end
  return lo, hi, rlo, rhi
end
fire("PLAYER_ENTERING_WORLD")
'''
PALADIN = 'FORMS = { { id = 11, active = true }, { id = 12, active = false }, { id = 13, active = false } }'
def world(pre=PALADIN):
    w = L.LuaRuntime(unpack_returned_tuples=True)
    w.execute(HEAD)
    w.execute(pre)
    w.execute(BLOCK + TAIL)
    return w
def plays(w): return int(w.eval('#PLAYS'))

# 1. an aura on: nothing
lua = world()
lua.execute('pass(5)')
check('an aura on: no disc warns', lua.eval('lit()') == '', lua.eval('lit()'))
check('... no flash', plays(lua) == 0)
check('... and nothing of ours runs meanwhile', lua.eval('NA.tick:IsShown()') is False)
check('the discs are dressed out of a fight, ready', all(lua.eval('NA.frames[%d] ~= nil and NA.frames[%d] ~= false' % (i, i)) for i in (1, 2, 3)))
check('the row as read is on record', lua.eval('count("read: 3 places on the stance bar, 3 counted as auras")') == 1, lua.eval('whys()'))

# 2. the aura goes: warned after the settling time, every aura's disc, breathing inside the disc
lua.execute('set(1, false) pass(1.0)')
check('the aura gone for a second: not yet (one swapped for another is not "none")', lua.eval('lit()') == '' and plays(lua) == 0, lua.eval('lit()'))
lua.execute('pass(0.7)')
check('gone for good: every aura disc warns', lua.eval('lit()') == '123', lua.eval('lit()'))
check('... with one flash as it begins', plays(lua) == 1, plays(lua))
check('... on the middle disc of the row', lua.eval('PLAYS[1].host == NA.frames[2]') is True)
check('... the calm kind: one beat, in the row\'s own size', lua.eval('PLAYS[1].o.beats') == 1 and lua.eval('PLAYS[1].o.size') == 24 and lua.eval('PLAYS[1].o.burst') <= 120, lua.eval('PLAYS[1].o.burst'))
lo, hi, rlo, rhi = lua.eval('breathe(2, 1.6)')
check('the wash breathes: faint to plain', lo < 0.14 and hi > 0.38 and lo >= 0.10 - 1e-6 and hi <= 0.42 + 1e-6, (lo, hi))
check('the rim breathes and never goes out', rlo >= 0.45 - 1e-6 and rlo < 0.5 and rhi > 0.95, (rlo, rhi))
check('the wash is light added, in the disc\'s own shape and size', lua.eval('NA.frames[2].wash.blend') == 'ADD' and lua.eval('NA.frames[2].wash.tex') == 'circle'
      and lua.eval('NA.frames[2].wash.all == NA.frames[2]') and lua.eval('NA.frames[2].all == StanceButton2'))
check('the rim is the ring picture, on the disc\'s edge', 'orb_rim' in lua.eval('NA.frames[2].rim.tex') and lua.eval('NA.frames[2].rim.all == NA.frames[2]'))
check('a warm red', lua.eval('NA.frames[2].wash.r') == 1 and lua.eval('NA.frames[2].wash.g') < 0.5 and lua.eval('NA.frames[2].wash.b') < 0.5)
check('drawn over the button\'s picture', lua.eval('NA.frames[2].level') > lua.eval('StanceButton2.level'))
check('it is counted in the cost readout', lua.eval('TIMED') == 'no aura')
# out of a fight: a flash every ten seconds
lua.execute('pass(7)')
check('out of a fight: no second flash within nine seconds', plays(lua) == 1, plays(lua))
lua.execute('pass(1.5)')
check('... one at ten', plays(lua) == 2, plays(lua))
lua.execute('pass(10)')
check('... and every ten after', plays(lua) == 3, plays(lua))
check('the flash is made once', lua.eval('MADE') == 1, lua.eval('MADE'))

# 3. a fight begins: a flash at once, then every three seconds
t0 = plays(lua)
lua.execute('fire("PLAYER_REGEN_DISABLED") FIGHT = true')
check('a fight begins: a flash at once', plays(lua) == t0 + 1, plays(lua) - t0)
lua.execute('pass(2.8)')
check('in a fight: none before three seconds', plays(lua) == t0 + 1, plays(lua) - t0)
lua.execute('pass(6.2)')
check('... then one every three', plays(lua) == t0 + 4, plays(lua) - t0)
check('still warning in the fight', lua.eval('lit()') == '123')
check('the row is read plainly in the fight, on record', lua.eval('count("read: plain, in a fight")') == 1, lua.eval('whys()'))

w2 = world()
w2.execute('set(1, false) NOW = NOW + 1.6 fire("PLAYER_REGEN_DISABLED")')
check('a warning that begins as the fight does: one flash, not two', w2.eval('lit()') == '123' and plays(w2) == 1, plays(w2))

# 4. an aura put on: gone at once
lua.execute('set(3, true)')
check('an aura put on: the warning goes at once', lua.eval('lit()') == '', lua.eval('lit()'))
check('... a flash in play is put out', lua.eval('STOPS') >= 1)
t1 = plays(lua)
lua.execute('pass(12)')
check('... no flash after', plays(lua) == t1)
check('... and nothing runs', lua.eval('NA.tick:IsShown()') is False)
check('on record: warned, cleared, flashes by reason', lua.eval('count("warned: no aura on")') == 1 and lua.eval('count("cleared: an aura came on")') == 1
      and lua.eval('count("flash: as the warning began")') == 1 and lua.eval('count("flash: as a fight began")') == 1
      and lua.eval('count("flash: still none")') == 2 and lua.eval('count("flash: still none, in a fight")') == 3, lua.eval('whys()'))
lua.execute('set(3, false) pass(1.0)')
check('the aura off once more: the count toward a warning begins afresh', lua.eval('lit()') == '', lua.eval('lit()'))
lua.execute('pass(0.7)')
check('... and it warns again', lua.eval('lit()') == '123' and lua.eval('count("warned: no aura on, in a fight")') == 1, lua.eval('lit()'))
check('nothing was done to the game\'s buttons', lua.eval('#TOUCHED') == 0, lua.eval('table.concat(TOUCHED, ", ")'))

# 5. one aura swapped for another, and a row still filling at login
lua = world()
lua.execute('set(1, false) pass(0.8) set(2, true) pass(5)')
check('one aura swapped for another: never warned', lua.eval('lit()') == '' and plays(lua) == 0 and lua.eval('count("warned: no aura on")') == 0)
lua = world('FORMS = { { id = 11, active = false }, { id = 12, active = false } }')
lua.execute('pass(1.0) set(2, true) pass(5)')
check('a login where the aura shows a second late: never warned', lua.eval('lit()') == '' and plays(lua) == 0 and lua.eval('count("warned: no aura on")') == 0)
lua = world('FORMS = { { id = 11, active = false }, { id = 12, active = false } }')
lua.execute('pass(2)')
check('a login with no aura on: warned', lua.eval('lit()') == '12', lua.eval('lit()'))
check('... two discs: the flash is on the first', lua.eval('PLAYS[1].host == NA.frames[1]') is True)

# 6. dead, a flight, another class
lua = world()
lua.execute('DEAD = true fire("PLAYER_DEAD") set(1, false) pass(4)')
check('dead: no warning', lua.eval('lit()') == '' and plays(lua) == 0)
lua.execute('DEAD = false fire("PLAYER_UNGHOST") pass(1.0)')
check('back alive with no aura: not in the first second', lua.eval('lit()') == '')
lua.execute('pass(0.8)')
check('... then warned', lua.eval('lit()') == '123' and plays(lua) == 1, lua.eval('lit()'))
lua.execute('DEAD = true fire("PLAYER_DEAD")')
check('dying with the warning up takes it down', lua.eval('lit()') == '')
lua = world()
lua.execute('TAXI = true set(1, false) pass(4)')
check('on a flight: no warning', lua.eval('lit()') == '' and plays(lua) == 0)
lua.execute('TAXI = false fire("PLAYER_CONTROL_GAINED") pass(2)')
check('landed with no aura: warned', lua.eval('lit()') == '123', lua.eval('lit()'))
lua = world('CLASS = "DRUID" FORMS = { { id = 31, active = false }, { id = 32, active = false } }')
lua.execute('pass(4)')
check('a druid in no form: nothing (a paladin\'s warning)', lua.eval('lit()') == '' and plays(lua) == 0)
check('... and nothing runs', lua.eval('NA.tick:IsShown()') is False)

# 7. the player's choice
lua = world()
lua.execute('ns.commands.aura("pulse") set(1, false) pass(14)')
check('"pulse": the discs warn', lua.eval('lit()') == '123')
check('... with no flash, and none made', plays(lua) == 0 and lua.eval('MADE') == 0)
check('... kept', lua.eval('Bars.db.noAura') == 'pulse')
lua.execute('ns.commands.aura("off")')
check('"off": the warning goes at once', lua.eval('lit()') == '' and lua.eval('Bars.db.noAura') == 'off')
lua.execute('pass(5)')
check('... and stays away', lua.eval('lit()') == '' and plays(lua) == 0)
lua.execute('ns.commands.aura("flash") pass(2)')
check('"flash" again: warned and flashed, kept as the default', lua.eval('lit()') == '123' and plays(lua) == 1 and lua.eval('Bars.db.noAura') is None, lua.eval('lit()'))
check('each choice is said', lua.eval('#SAID') == 3 and 'pulses and flashes' in lua.eval('SAID[3]') and 'No warning' in lua.eval('SAID[2]'), lua.eval('#SAID'))
lua.execute('SAID = {} ns.commands.aura("")')
check('asked plainly: what the row says', '3 places' in lua.eval('SAID[1]') and 'none is on' in lua.eval('SAID[1]') and 'flash' in lua.eval('SAID[1]'), lua.eval('SAID[1]'))
check('... and asking changes nothing', lua.eval('lit()') == '123')

# 8. which places are auras
lua = world('FORMS = { { id = 20, active = true }, { id = 11, active = false }, { id = 12, active = false } }')
lua.execute('pass(2)')
check('a place that is no aura is active, no aura on: warned', lua.eval('lit()') == '23', lua.eval('lit()'))
check('... on the auras\' discs only', lua.eval('(disc(1))') is False)
check('... the count on record', lua.eval('count("read: 3 places on the stance bar, 2 counted as auras")') == 1, lua.eval('whys()'))
lua.execute('set(2, true)')
check('... an aura on: gone', lua.eval('lit()') == '')
lua = world('NONAMES = true FORMS = { { id = 20, active = false }, { id = 11, active = false } }')
lua.execute('pass(2)')
check('names that can\'t be read: every place counts', lua.eval('lit()') == '12', lua.eval('lit()'))
lua.execute('set(1, true)')
check('... and any place active is an aura on', lua.eval('lit()') == '')
lua = world('NONAMES = true FORMS = { { id = 20, active = false }, { id = 11, active = false } }')
lua.execute('pass(2) NONAMES = false fire("UPDATE_SHAPESHIFT_FORMS")')
check('names that read after all: the place that is no aura stops warning, the aura goes on', lua.eval('lit()') == '2', lua.eval('lit()'))
lua = world('FORMS = {}')
lua.execute('pass(3)')
check('a paladin with no places on the bar: nothing, and said on record', lua.eval('lit()') == '' and lua.eval('count("read: no places on the stance bar")') >= 1
      and lua.eval('NA.tick:IsShown()') is False, lua.eval('whys()'))
lua.execute('FORMS = { { id = 11, active = false } } fire("UPDATE_SHAPESHIFT_FORMS") pass(2)')
check('... the first aura learned and not on: warned', lua.eval('lit()') == '1', lua.eval('lit()'))

# 9. a row the game hides in a fight
lua = world()
lua.execute('fire("PLAYER_REGEN_DISABLED") FIGHT = true HIDE = true set(1, false) pass(5)')
check('hidden in a fight, nothing known: no warning begun', lua.eval('lit()') == '' and plays(lua) == 0 and lua.eval('NA.tick:IsShown()') is False, lua.eval('lit()'))
check('... on record', lua.eval('count("read: hidden, in a fight")') == 1, lua.eval('whys()'))
lua.execute('HIDE = false FIGHT = false fire("PLAYER_REGEN_ENABLED") pass(2)')
check('the fight over, the row readable: warned', lua.eval('lit()') == '123')
lua.execute('fire("PLAYER_REGEN_DISABLED") FIGHT = true HIDE = true pass(4)')
check('a warning up, then hidden in a fight: it stays', lua.eval('lit()') == '123', lua.eval('lit()'))
lua.execute('StanceButton2.checked = true pass(0.6)')
check('... a button\'s own check mark takes it down', lua.eval('lit()') == '' and lua.eval('count("cleared: a button\'s check mark")') == 1, lua.eval('whys()'))
lua = world('FORMS = { { id = 20, active = false }, { id = 11, active = false }, { id = 12, active = false } }')
lua.execute('pass(2) fire("PLAYER_REGEN_DISABLED") FIGHT = true HIDE = true StanceButton1.checked = true pass(2)')
check('hidden in a fight: the check mark of a place that is no aura clears nothing', lua.eval('lit()') == '23', lua.eval('lit()'))
lua = world()
lua.execute('set(1, false) pass(2) NUMHIDE = true fire("UPDATE_SHAPESHIFT_FORM") pass(1)')
check('a count of places that is hidden: stood down, no error', lua.eval('lit()') == '' and 'error' not in lua.eval('whys()'), lua.eval('whys()'))

# 10. a fight on before the discs were dressed
lua = world('FIGHT = true ' + PALADIN)
lua.execute('set(1, false) pass(3)')
check('a fight on from the start: no frame is made on a game button in it', lua.eval('MADE_IN_FIGHT') == 0, lua.eval('MADE_IN_FIGHT'))
check('... said on record', lua.eval('count("warned with no disc dressed: nothing drawn")') == 1, lua.eval('whys()'))
lua.execute('FIGHT = false fire("PLAYER_REGEN_ENABLED")')
check('... dressed and warning as the fight ends', lua.eval('lit()') == '123', lua.eval('lit()'))

# 11. off the character panel the buttons are rounded squares
lua = world()
lua.execute('for i = 1, 3 do _G["StanceButton" .. i].__muiRound = false end set(1, false) pass(2)')
check('square buttons: the wash in their shape', lua.eval('lit()') == '123' and lua.eval('NA.frames[1].wash.tex') == 'rounded', lua.eval('NA.frames[1].wash.tex'))
check('... and no round rim on them', lua.eval('NA.frames[1].rim.a') == 0)
lua.execute('for i = 1, 3 do _G["StanceButton" .. i].__muiRound = true end pass(0.2)')
check('... round again: the round wash and the rim', lua.eval('NA.frames[1].wash.tex') == 'circle' and lua.eval('NA.frames[1].rim.a') >= 0.45)
lua = world()
lua.execute('for i = 1, 3 do _G["StanceButton" .. i].shown = false end set(1, false) pass(2)')
check('a row that is put away: said on record', lua.eval('lit()') == '' and lua.eval('count("warned while the row is not on screen")') == 1, lua.eval('whys()'))

# 12. the try-out
lua = world('CLASS = "DRUID" FORMS = { { id = 31, active = true }, { id = 32, active = false } }')
lua.execute('ns.commands.aura("test")')
check('the try-out shows it at once, on any class with a row', lua.eval('lit()') == '12' and plays(lua) == 1 and 'seconds' in lua.eval('SAID[1]'), lua.eval('lit()'))
lua.execute('pass(7)')
check('... still up at seven seconds', lua.eval('lit()') == '12')
lua.execute('pass(1.6)')
check('... gone after eight', lua.eval('lit()') == '' and lua.eval('NA.tick:IsShown()') is False, lua.eval('lit()'))
check('... not counted as a warning', lua.eval('count("warned: no aura on")') == 0 and lua.eval('count("shown as a try")') == 1, lua.eval('whys()'))
lua = world('FORMS = {}')
lua.execute('ns.commands.aura("test")')
check('the try-out with no row: said, nothing shown', lua.eval('lit()') == '' and 'Nothing to show' in lua.eval('SAID[1]') and lua.eval('NA.testUntil') is None, lua.eval('SAID[1]'))
lua = world()
lua.execute('ns.commands.aura("test") pass(9)')
check('the try-out on a paladin with an aura on: shown, then gone', lua.eval('lit()') == '' and lua.eval('count("shown as a try")') == 1 and plays(lua) == 1)

# 13. the source: nothing of the game's bar is shown, hidden, moved or sized
check('the block never touches the game\'s bar', 'StanceBar' not in BLOCK.replace('StanceBar.lua', '') and 'SetPoint(' not in BLOCK and 'SetSize(' not in BLOCK and 'SetScale(' not in BLOCK)
check('no list of auras from another game', all(w not in BLOCK for w in ('Devotion', 'Retribution', 'Concentration', 'Sanctity', 'Crusader')))
PANEL = io.open(os.path.join(ADDON, 'Panel.lua'), encoding='utf-8').read()
check('the setting is a dropdown with one kept list', 'options = function() return NO_AURA end' in PANEL and '["With no aura on (paladin)"]' in PANEL and '/men aura [flash | pulse | off | test]' in PANEL)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
