"""Tracking back on after a death, tried outside the game.

The "Tracking back on after you die" block of Extras.lua is run against a
stand-in for the minimap's tracking list. Reported (0.1.797): with Find
Treasure and Find Herbs both on, after a death the chat said the herbs were
back on and they were not.

WHY the game let the asking go by is NOT known. The stand-in offers the two
likely reasons, as assumptions and nothing more: a tracking spell is a cast,
and a cast made within GCD seconds of another is dropped without a word;
and the game may put one tracking back itself as you come alive. The code
must end right under both, under neither, and say so truthfully when the
game never gives way.

    PYTHONPATH=<folder with lupa> python dist/tests/retrack.py [-v] [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Extras.lua'), encoding='utf-8').read()
A = SRC.index('local function buildRetrack()')
B = SRC.index("-- ── Hearthstone on the map's rim")
CHUNK = SRC[A:B] + '\nbuildRetrack()\n'

HEAD = r'''
NOW, QUEUE, PRINTED, FRAMES, ASKED = 0, {}, {}, {}, {}
MinimalUIDB = {}
EX = { db = {} }
ns = { version = "test" }
function ns:Print(str) PRINTED[#PRINTED + 1] = str end
function secret() return false end
function num(v) return type(v) == "number" end
function call(f, ...) local r = { pcall(f, ...) } if r[1] then return r[2] end end
function wipe(t) for k in pairs(t) do t[k] = nil end end
function date() return "12:00:00" end
function GetTime() return NOW end
C_Timer = { After = function(d, f) QUEUE[#QUEUE + 1] = { at = NOW + d, f = f } end }
DEAD = false
function UnitIsDeadOrGhost() return DEAD end
function CreateFrame()
  local f = { events = {} }
  function f:RegisterEvent(e) self.events[e] = true end
  function f:UnregisterEvent(e) self.events[e] = nil end
  function f:SetScript(_, fn) self.script = fn end
  FRAMES[#FRAMES + 1] = f
  return f
end
function fire(e, ...)
  for _, f in ipairs(FRAMES) do if f.events[e] and f.script then f.script(f, e, ...) end end
end
-- The game's list: two filters that are not spells, three that are.
LIST = { { name = "Repair", type = "other", active = true },
         { name = "Find Herbs", type = "spell", active = false },
         { name = "Find Minerals", type = "spell", active = false },
         { name = "Find Treasure", type = "spell", active = false },
         { name = "Mailbox", type = "other", active = true } }
GCD = 1.5       -- a cast within this long of the last one is dropped (an ASSUMPTION; 0 = no such rule)
NEVER = {}      -- names the game will not switch on at all
lastCast = -100
local function cast(i)
  if NOW - lastCast < GCD - 0.001 then fire("UI_ERROR_MESSAGE", 50, "Spell is not ready yet.") return end
  if NEVER[LIST[i].name] then fire("UI_ERROR_MESSAGE", 51, "You can't do that yet.") return end
  lastCast = NOW
  LIST[i].active = true
  fire("MINIMAP_UPDATE_TRACKING")
end
C_Minimap = {
  GetNumTrackingTypes = function() return #LIST end,
  GetTrackingInfo = function(i) local e = LIST[i] return e and { name = e.name, active = e.active, type = e.type } end,
  SetTracking = function(i, on)
    assert(type(i) == "number" and type(on) == "boolean")
    ASKED[#ASKED + 1] = LIST[i].name
    if on then cast(i) else LIST[i].active = false fire("MINIMAP_UPDATE_TRACKING") end
  end,
}
function gameCast(name) for i, e in ipairs(LIST) do if e.name == name then cast(i) end end end
function isOn(name) for _, e in ipairs(LIST) do if e.name == name then return e.active end end end
-- Time passes: every timer due is run, in order.
function pass(secs)
  local stop = NOW + secs
  while true do
    local k
    for i, q in ipairs(QUEUE) do if q.at <= stop and (not k or q.at < QUEUE[k].at) then k = i end end
    if not k then break end
    local q = table.remove(QUEUE, k)
    NOW = math.max(NOW, q.at)
    q.f()
  end
  NOW = stop
end
function die()
  DEAD = true
  for _, e in ipairs(LIST) do if e.type == "spell" then e.active = false end end
  fire("PLAYER_DEAD") fire("MINIMAP_UPDATE_TRACKING")
end
function rise(both)
  fire("PLAYER_ALIVE")           -- released: a ghost
  pass(5)
  DEAD = false
  fire("PLAYER_UNGHOST")
  if both then fire("PLAYER_ALIVE") end
end
function reset()
  PRINTED, ASKED = {}, {}
end
'''

lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(HEAD)
lua.execute(CHUNK)
G = lua.globals()
fails, n = [], [0]

def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra and not ok else ''))

def printed():
    return [G.PRINTED[i] for i in range(1, len(G.PRINTED) + 1)]
def asked():
    return [G.ASKED[i] for i in range(1, len(G.ASKED) + 1)]
def on(name):
    return bool(lua.eval('isOn(%r)' % name))
def claims(name):
    return any('back on' in p and 'would not' not in p and name in p for p in printed())

def alive_with(*names):
    lua.execute('reset()')
    for nm in ('Find Herbs', 'Find Minerals', 'Find Treasure'):
        lua.execute('for _, e in ipairs(LIST) do if e.name == %r then e.active = %s end end' % (nm, 'true' if nm in names else 'false'))
    lua.execute('lastCast = -100 fire("MINIMAP_UPDATE_TRACKING") pass(1)')

# 1. One tracking, a game with no surprises.
lua.execute('fire("PLAYER_ENTERING_WORLD") pass(1)')
alive_with('Find Herbs')
lua.execute('die() pass(3) rise() pass(20)')
check('one tracking: back on', on('Find Herbs'))
check('one tracking: asked for once', asked() == ['Find Herbs'], asked())
check('one tracking: the chat says so, once', sum(claims('Find Herbs') for _ in [0]) == 1 and len(printed()) == 1, printed())

# 2. Two trackings, both off after the death, casts share a wait.
alive_with('Find Herbs', 'Find Treasure')
lua.execute('die() pass(3) rise() pass(30)')
check('two, shared wait: both back on', on('Find Herbs') and on('Find Treasure'), asked())
check('two, shared wait: the chat names both, in one line', len(printed()) == 1 and claims('Find Herbs') and claims('Find Treasure'), printed())
check('two, shared wait: never two askings at one moment', len(asked()) == 2, asked())

# 3. THE REPORT: the game puts Find Treasure back itself as you come alive,
#    and that cast is still cooling when the herbs are asked for.
alive_with('Find Herbs', 'Find Treasure')
lua.execute('die() pass(3) fire("PLAYER_ALIVE") pass(5) DEAD = false fire("PLAYER_UNGHOST") pass(1.4) gameCast("Find Treasure")')
lua.execute('pass(0.2)')
said_early = claims('Find Herbs')
lua.execute('pass(30)')
check('the report: nothing claimed before the herbs are really on', not said_early, printed())
check('the report: the herbs are on in the end', on('Find Herbs') and on('Find Treasure'), asked())
check('the report: the chat names the herbs only (the game did the other)', claims('Find Herbs') and not claims('Find Treasure'), printed())
log = G.MinimalUIDB['trackdiag']
log = [log[i] for i in range(1, len(log) + 1)]
check('the report: the record holds what the game said', any('not ready' in x for x in log), log)

# 4. What was on is not forgotten in between: the next death puts both back.
lua.execute('reset() die() pass(3) rise() pass(30)')
check('next death: both again', on('Find Herbs') and on('Find Treasure'), (asked(), printed()))

# 5. A game that never gives way for one of them.
alive_with('Find Herbs', 'Find Treasure')
lua.execute('NEVER["Find Herbs"] = true die() pass(3) rise() pass(60)')
check('never: the other one is on', on('Find Treasure') and not on('Find Herbs'))
check('never: the chat does not claim the herbs', not claims('Find Herbs'), printed())
check('never: it says it could not', any('would not' in p and 'Find Herbs' in p for p in printed()), printed())
check('never: it stops asking', 2 <= asked().count('Find Herbs') <= 6, asked())
lua.execute('NEVER = {} reset() pass(60)')
check('never: nothing asked for afterwards', asked() == [], asked())

# 6. No shared wait at all (the assumption wrong): still right, still two askings.
alive_with('Find Herbs', 'Find Treasure')
lua.execute('GCD = 0 die() pass(3) rise() pass(30) GCD = 1.5')
check('no shared wait: both on, each asked for once', on('Find Herbs') and on('Find Treasure') and len(asked()) == 2, asked())

# 7. Both events as you come alive: one putting back, not two.
alive_with('Find Minerals')
lua.execute('die() pass(3) rise(true) pass(20)')
check('both events: asked for once', asked() == ['Find Minerals'] and len(printed()) == 1, (asked(), printed()))

# 8. Dead again before it is done: no claim, and done after the next rising.
alive_with('Find Herbs', 'Find Treasure')
lua.execute('die() pass(3) rise() pass(1.6) die() pass(10)')
check('dead again: nothing claimed for what is off', not (claims('Find Herbs') and claims('Find Treasure')), printed())
lua.execute('rise() pass(30)')
check('dead again: both on after the next rising', on('Find Herbs') and on('Find Treasure'), (asked(), printed()))

# 9. Switched off in the settings: nothing asked for.
alive_with('Find Herbs')
lua.execute('EX.db.retrack = false die() pass(3) rise() pass(20) EX.db.retrack = nil')
check('setting off: nothing asked for, nothing said', asked() == [] and printed() == [], (asked(), printed()))

# 10. Tracking you switched off yourself stays off.
alive_with('Find Treasure')
lua.execute('die() pass(3) rise() pass(20)')
check('only what was on: the herbs stay off', on('Find Treasure') and not on('Find Herbs'), asked())

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
