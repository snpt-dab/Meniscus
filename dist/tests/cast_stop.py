"""Whose end is it: the cast bar and a second key press, tried outside the game.

Reported (0.1.807): "i have a macro set up on my Wrath spell, and it
sometimes fires without triggering the cast bar". CastBars.lua put the bar
away on ANY stop, failure or interruption heard for its unit; a key pressed
again during a cast is an attempt of its own, which the game answers with
UNIT_SPELLCAST_FAILED, and the bar of the cast still running went with it.

The whole of CastBars.lua is run against a stand-in that keeps the game's
order of events (as its own bar's code, CastingBarFrame.lua, expects them)
and checks that the bar goes only for the cast it is showing, by cast id,
by bar number where the id is hidden, and sensibly where neither can be
read. The old code fails the first check.

    PYTHONPATH=<folder with lupa> python dist/tests/cast_stop.py [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'CastBars.lua'), encoding='utf-8').read()

HEAD = r'''
NOW, FRAMES, QUEUE = 0, {}, {}
MinimalUIDB = {}
HIDDEN = setmetatable({}, { __tostring = function() return "hidden" end })
function issecretvalue(v) return v == HIDDEN end
local function noop() end
local function widget(parent)
  local w = { parent = parent, shown = true, scripts = {}, events = {} }
  function w:Show() self.shown = true end
  function w:Hide() self.shown = false end
  function w:IsShown() return self.shown end
  function w:IsVisible() return self.shown and not (self.parent and self.parent.shown == false) end
  function w:SetAlpha(a) self.alpha = a end
  function w:SetScript(s, f) self.scripts[s] = f end
  function w:GetScript(s) return self.scripts[s] end
  function w:HookScript() end
  function w:RegisterUnitEvent(e, unit) self.events[e] = unit end
  function w:RegisterEvent(e) self.events[e] = true end
  function w:GetWidth() return 224 end
  function w:GetHeight() return 14 end
  function w:GetFrameLevel() return 1 end
  function w:GetStatusBarTexture() self.tex = self.tex or widget(self) return self.tex end
  function w:CreateFontString() local f = widget(self) function f:SetText(t) self.text = t end return f end
  -- anything else the bar's dressing asks for does nothing
  return setmetatable(w, { __index = function(_, k) if type(k) == "string" and k:match("^%u") then return noop end end })
end
function hooksecurefunc(t, name, f) local old = t[name] t[name] = function(...) old(...) f(...) end end
function CreateColor(r, g, b, a) return { r = r, g = g, b = b, a = a } end
function GetTime() return NOW end
function UnitExists() return true end
function UnitCanAttack() return false end
C_Timer = { After = function(d, f) QUEUE[#QUEUE + 1] = f end }
Enum = { StatusBarInterpolation = { Immediate = 0 }, StatusBarTimerDirection = { RemainingTime = 0, ElapsedTime = 1 } }

-- What each unit is doing now: { name, id, bar, hidden } or nil.
CAST, CHAN = {}, {}
DURATIONS = true   -- false: the game gives no duration object (the path by start and end times)
function UnitCastingInfo(unit)
  local c = CAST[unit]
  if not c then return nil end
  if c.hidden then return HIDDEN, HIDDEN, HIDDEN, HIDDEN, HIDDEN, false, HIDDEN, HIDDEN, HIDDEN, c.bar, 0 end
  return c.name, c.name, 1, 1000, 3000, false, c.id, false, 5176, c.bar, 0
end
function UnitChannelInfo(unit)
  local c = CHAN[unit]
  if not c then return nil end
  return c.name, c.name, 1, 1000, 3000, false, false, 740, false, 0, c.bar
end
function UnitCastingDuration(unit) return DURATIONS and CAST[unit] and {} or nil end
function UnitChannelDuration(unit) return DURATIONS and CHAN[unit] and {} or nil end

ns = { modules = {}, commands = {}, Theme = { accent = { 1, 1, 1 }, text = { 1, 1, 1 } }, version = "test" }
function ns.CreateFrame() local f = widget() FRAMES[#FRAMES + 1] = f return f end
function ns:NewModule(name) local m = {} self.modules[name] = m return m end
function ns:SetFont() end
function ns:Print() end
function ns:CreatePillBar(parent)
  local h = widget(parent)
  h.bar = widget(h)
  function h.bar:SetTimerDuration() end
  return h
end
function fire(event, unit, ...)
  for _, f in ipairs(FRAMES) do
    if f.events[event] == unit and f.scripts.OnEvent then f.scripts.OnEvent(f, event, unit, ...) end
  end
end
-- The game's own order (CastingBarFrame.lua reads the cast's facts in its
-- handler for the start event, so they are there by then; a stop comes with
-- the facts gone).
function begin(unit, name, id, bar, hidden)
  CAST[unit] = { name = name, id = id, bar = bar, hidden = hidden }
  fire("UNIT_SPELLCAST_START", unit, hidden and HIDDEN or id, 5176, bar)
end
function finish(unit)
  local c = CAST[unit]
  CAST[unit] = nil
  fire("UNIT_SPELLCAST_STOP", unit, c.hidden and HIDDEN or c.id, 5176, c.bar)
end
function tick(h, dt) NOW = NOW + dt if h.scripts.OnUpdate then h.scripts.OnUpdate(h, dt) end end
'''

lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(HEAD)
# the file's own "local _, ns = ..." takes the stand-in's ns
lua.execute('local chunk = assert(loadstring(...)) chunk("Meniscus", ns)', SRC)
lua.execute('''
local UF = { player = ns.CreateFrame(), target = ns.CreateFrame() }
ns.modules.UnitFrames = UF
CB = ns.modules.CastBars
CB:OnInit()
P, TG = CB.player, CB.target
''')
G = lua.globals()
fails, n = [], [0]
def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL', what, extra)
# (since 0.1.821 a bar that has ended fades for a moment: "shows" is up and not on its way out)
def shown(expr): return bool(lua.eval(expr + '.shown and not ' + expr + '.fading'))
def up(expr): return bool(lua.eval(expr + '.shown'))
def alpha(expr): return lua.eval(expr + '.alpha')
def counts(): return dict(G.MinimalUIDB['caststop'] or {}) if G.MinimalUIDB['caststop'] else {}

check('the bars were made', lua.eval('P ~= nil and TG ~= nil') and not shown('P'), lua.eval('tostring(P and P.path)'))

# A. the report: a second key press while the cast runs
lua.execute('begin("player", "Wrath", "cast-1", nil)')
check('A. a cast starts: the bar shows', shown('P') and lua.eval('P.name.text') == 'Wrath', lua.eval('tostring(P.path)'))
lua.execute('fire("UNIT_SPELLCAST_FAILED", "player", "cast-2", 5176, nil)')
check('A. a second key press fails while the cast runs: the bar stays', shown('P'))
lua.execute('fire("UNIT_SPELLCAST_FAILED", "player", "cast-3", 5176, nil) fire("UNIT_SPELLCAST_INTERRUPTED", "player", "cast-3", 5176, nil, nil)')
check('A. and a third, with its interruption: the bar stays', shown('P'))
lua.execute('finish("player")')
check('A. the cast ends: the bar goes', not shown('P'))
check('A. counted', counts().get("you: another attempt's, by cast id: kept") == 3 and counts().get('you: its own, by cast id') == 1, counts())

# B. its own failure and its own interruption end it
lua.execute('begin("player", "Wrath", "cast-4", nil) CAST.player = nil fire("UNIT_SPELLCAST_FAILED", "player", "cast-4", 5176, nil)')
check('B. the cast itself fails: the bar goes', not shown('P'))
lua.execute('begin("player", "Wrath", "cast-5", nil) CAST.player = nil fire("UNIT_SPELLCAST_INTERRUPTED", "player", "cast-5", 5176, "who", nil)')
check('B. the cast is interrupted: the bar goes', not shown('P'))

# C. one cast straight after another, the first one's end heard late
lua.execute('begin("player", "Wrath", "cast-6", nil) begin("player", "Wrath", "cast-7", nil) fire("UNIT_SPELLCAST_STOP", "player", "cast-6", 5176, nil)')
check('C. the earlier cast\'s end heard after the next has begun: the bar stays', shown('P'))
lua.execute('finish("player")')
check('C. the second cast ends: the bar goes', not shown('P'))

# D. a channel: only its own stop ends it
lua.execute('CHAN.player = { name = "Hurricane", bar = nil } fire("UNIT_SPELLCAST_CHANNEL_START", "player", "chan-1", 740, nil)')
check('D. a channel starts: the bar shows', shown('P') and lua.eval('P.channel') is True)
lua.execute('fire("UNIT_SPELLCAST_FAILED", "player", "cast-8", 5176, nil) fire("UNIT_SPELLCAST_STOP", "player", "cast-8", 5176, nil)')
check('D. a key pressed during the channel: the bar stays', shown('P'))
lua.execute('CHAN.player = nil fire("UNIT_SPELLCAST_CHANNEL_STOP", "player", "chan-1", 740, nil, nil)')
check('D. the channel stops: the bar goes', not shown('P'))
lua.execute('begin("player", "Wrath", "cast-9", nil) fire("UNIT_SPELLCAST_CHANNEL_STOP", "player", "chan-0", 740, nil, nil)')
check('D. a channel\'s stop while a cast shows: the bar stays', shown('P'))
lua.execute('finish("player")')

# E. ids hidden, bar numbers given
lua.execute('begin("target", "Shadow Bolt", nil, 7, true)')
check('E. hidden cast, bar number 7: the bar shows', shown('TG') and lua.eval('TG.castID == nil and TG.barID == 7'))
lua.execute('fire("UNIT_SPELLCAST_FAILED", "target", HIDDEN, HIDDEN, 8)')
check('E. a failure with another bar number: the bar stays', shown('TG'))
lua.execute('fire("UNIT_SPELLCAST_INTERRUPTED", "target", HIDDEN, HIDDEN, HIDDEN, 8)')
check('E. an interruption with another bar number (after who interrupted): the bar stays', shown('TG'))
lua.execute('CAST.target = nil fire("UNIT_SPELLCAST_INTERRUPTED", "target", HIDDEN, HIDDEN, HIDDEN, 7)')
check('E. its own interruption, by bar number: the bar goes', not shown('TG'))

# F. nothing to compare at all
lua.execute('begin("target", "Shadow Bolt", nil, nil, true)')
lua.execute('fire("UNIT_SPELLCAST_FAILED", "target", HIDDEN, HIDDEN, nil)')
check('F. nothing readable, a failure while still casting: the bar stays', shown('TG'))
lua.execute('CAST.target = nil for _ = 1, 3 do tick(TG, 0.3) end')
check('F. the cast is over and nobody said so: the look twice a second puts the bar away', not shown('TG'))
lua.execute('begin("target", "Shadow Bolt", nil, nil, true) CAST.target = nil fire("UNIT_SPELLCAST_FAILED", "target", HIDDEN, HIDDEN, nil)')
check('F. nothing readable, a failure with the cast gone: the bar goes', not shown('TG'))
lua.execute('begin("target", "Shadow Bolt", nil, nil, true) finish("target")')
check('F. nothing readable, a stop: the bar goes', not shown('TG'))

# G. the path by start and end times (no duration object)
lua.execute('DURATIONS = false begin("player", "Wrath", "cast-10", nil)')
check('G. by times: the bar shows', shown('P') and lua.eval('P.path') == 'times', lua.eval('tostring(P.path)'))
lua.execute('fire("UNIT_SPELLCAST_FAILED", "player", "cast-11", 5176, nil)')
check('G. by times: a second key press, the bar stays', shown('P'))
lua.execute('finish("player") DURATIONS = true')
check('G. by times: the cast ends, the bar goes', not shown('P'))

# H. a stop heard with no bar showing changes nothing and counts nothing
before = sum(counts().values())
lua.execute('fire("UNIT_SPELLCAST_STOP", "player", "cast-12", 5176, nil) fire("UNIT_SPELLCAST_FAILED", "player", "cast-12", 5176, nil)')
check('H. no bar showing: nothing counted', sum(counts().values()) == before and not shown('P'))
check('no error in a handler', not str(lua.eval('tostring(P.path)')).startswith('error') and not str(lua.eval('tostring(TG.path)')).startswith('error'),
      (lua.eval('tostring(P.path)'), lua.eval('tostring(TG.path)')))

# I. the bar fades out at its end (0.1.821)
lua.execute('for _ = 1, 3 do tick(P, 0.1) end tick(TG, 0.3) begin("player", "Wrath", "cast-20", nil)')
check('I. a cast showing: at full strength', shown('P') and alpha('P') in (None, 1), alpha('P'))
lua.execute('finish("player")')
check('I. the cast ends: the bar is still up, on its way out', up('P') and not shown('P'))
lua.execute('tick(P, 0.05)')
A1 = alpha('P')
lua.execute('tick(P, 0.05)')
A2 = alpha('P')
check('I. ... fainter by the frame', up('P') and A1 is not None and A2 is not None and 1 > A1 > A2 > 0, (A1, A2))
lua.execute('fire("UNIT_SPELLCAST_STOP", "player", "cast-20", 5176, nil) fire("UNIT_SPELLCAST_FAILED", "player", "cast-21", 5176, nil)')
check('I. another end heard meanwhile does not start the fade over', alpha('P') == A2 and up('P'), alpha('P'))
lua.execute('tick(P, 0.06)')
check('I. gone within a fifth of a second, and at full strength for the next cast', not up('P') and alpha('P') == 1
      and lua.eval('P.scripts.OnUpdate') is None, (up('P'), alpha('P')))
lua.execute('begin("player", "Wrath", "cast-22", nil) finish("player") tick(P, 0.05) begin("player", "Wrath", "cast-23", nil)')
check('I. a cast beginning while the last one fades: the bar is back whole', shown('P') and alpha('P') == 1, alpha('P'))
lua.execute('for _ = 1, 4 do tick(P, 0.1) end')
check('I. ... and stays for its cast (the fade does not carry on)', shown('P') and alpha('P') == 1, (up('P'), alpha('P')))
lua.execute('finish("player") tick(P, 1)')
check('I. a long frame: gone at once', not up('P') and alpha('P') == 1)
lua.execute('begin("target", "Shadow Bolt", "cast-30", nil) CAST.target = nil fire("PLAYER_TARGET_CHANGED", true)')
check('I. another target chosen: the bar goes at once, no fade', not up('TG') and lua.eval('TG.fading') is None)
lua.execute('begin("target", "Shadow Bolt", "cast-31", nil) TG.parent.shown = false finish("target")')
check('I. a bar nobody can see (its frame hidden) is put away at once', not up('TG') and lua.eval('TG.fading') is None and alpha('TG') == 1)
lua.execute('TG.parent.shown = true')
check('no error in a handler, after the fades', not str(lua.eval('tostring(P.path)')).startswith('error') and not str(lua.eval('tostring(TG.path)')).startswith('error'),
      (lua.eval('tostring(P.path)'), lua.eval('tostring(TG.path)')))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
