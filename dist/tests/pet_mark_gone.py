"""The pet training mark goes as the last skill is bought (Trainer.lua, "BOUGHT").

Seen on 0.1.904: the mark stayed about six seconds after the last skill it stood
for was learned. Read: the list on file is written from the open window, and not
at all while that window lists nothing, so the skill just bought stayed on file.
The block from "Training points to spend" to the window's ticker is read out of
Trainer.lua as it is and run against a stand-in game whose window empties when
its last skill is bought, whose points may arrive late, and which may refuse.

    PYTHONPATH=<folder with lupa> python dist/tests/pet_mark_gone.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Trainer.lua'), encoding='utf-8').read()
a = SRC.index('-- ── Training points to spend')
b = SRC.index('local function petTicker(f)')
BLOCK = SRC[a:b] + '\nTR._cache = petCache\n'
EXT = io.open(os.path.join(ADDON, 'Extras.lua'), encoding='utf-8').read()
a = EXT.index("-- The mark's comings and goings, in words")
b = EXT.index('function PT.Hint(over)')
MARK = 'PT = {}\n' + EXT[a:b]

WORLD = r'''
NOW, TIMERS = 100, {}
function GetTime() return NOW end
C_Timer = { After = function(d, fn) TIMERS[#TIMERS + 1] = { at = NOW + d, fn = fn } end }
function play(secs)
    local stop = NOW + secs
    while true do
        local best
        for i, t in ipairs(TIMERS) do if t.at <= stop + 1e-9 and (not best or t.at < TIMERS[best].at) then best = i end end
        if not best then break end
        local t = table.remove(TIMERS, best)
        NOW = math.max(NOW, t.at)
        t.fn()
    end
    NOW = stop
end
MinimalUIDB = {}
TR = { pass = true }
ns = { version = "0.1.905", CharKey = function() return "me" end }
call = function(f, ...) if type(f) ~= "function" then return nil end local ok, a, b, c = pcall(f, ...) if ok then return a, b, c end end
HIDDEN = {}
secret = function(v) return HIDDEN[v] == true end
num = function(v) return type(v) == "number" end
-- the game: a pet, its points, and the window's list (only what can be learned is listed)
PET, LEVEL, TOTAL, USED, LATE, REFUSE = "Cat", 20, 30, 20, 0, false
LIST = {}
function UnitName(u) if u == "pet" then return PET end end
function UnitLevel(u) return LEVEL end
C_PetInfo = { GetPetTrainingPoints = function() return TOTAL, USED end }
function GetNumTrainerServices() return #LIST end
function GetTrainerServiceInfo(i) local e = LIST[i]; if not e then return nil end return e.name, e.typ or "available", nil, e.req or 0, e.sub end
function GetTrainerServiceCost(i) local e = LIST[i]; return e and e.cost or 0 end
BOUGHT_CALLS = 0
function BuyTrainerService(i)
    BOUGHT_CALLS = BOUGHT_CALLS + 1
    local e = LIST[i]
    if not e or REFUSE then return end
    local cost = e.cost
    -- the server answers a moment later: the list is made anew without the skill, the points spent
    C_Timer.After(0.3, function()
        for k = #LIST, 1, -1 do if LIST[k] == e then table.remove(LIST, k) end end
    end)
    C_Timer.After(0.3 + LATE, function() USED = USED + cost end)
end
HOOKS = 0
function hooksecurefunc(name, fn)
    HOOKS = HOOKS + 1
    local old = _G[name]
    _G[name] = function(...) local a, b = old(...); fn(...); return a, b end
end
TOLD = 0
-- the mark's own rule (Extras.lua, update)
function markOn()
    local points, list = ns.PetTrainable()
    return (points or 0) > 0 and list ~= nil and #list > 0
end
function names()
    local points, list = ns.PetTrainable()
    local out = {}
    for _, e in ipairs(list or {}) do out[#out + 1] = e.n end
    table.sort(out)
    return table.concat(out, ", ")
end
'''

RES = []


def check(what, ok, got=None):
    RES.append(bool(ok))
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok else '   got: %r' % (got,)))


def world(hook=True):
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(WORLD)
    if not hook:
        rt.execute('BuyTrainerService_real = BuyTrainerService; hooksecurefunc = function() end')
    rt.execute(BLOCK)
    rt.execute('ns.OnPetTrainList(function() TOLD = TOLD + 1 end)')
    return rt


def setlist(rt, rows):
    rt.execute('LIST = {}')
    for r in rows:
        rt.execute('LIST[#LIST + 1] = { name = %r, sub = %s, cost = %d }' % (r[0], ('%r' % r[1]) if r[1] else 'nil', r[2]))


# 1. the report: the last skill bought, points left over, the window then empty
rt = world()
setlist(rt, [('Growl', 'Rank 3', 5)])
rt.execute('TR._cache()')
check('1a the mark is up while a skill can be bought', rt.eval('markOn()') is True)
check('1b the buying is hooked once', rt.eval('HOOKS') == 1, rt.eval('HOOKS'))
rt.execute('TOLD = 0; BuyTrainerService(1)')
check('1c gone in the instant of the purchase', rt.eval('markOn()') is False)
check('1d the mark is told at once', rt.eval('TOLD') == 1, rt.eval('TOLD'))
check('1e the time of the purchase is kept for the record', rt.eval('ns.petBoughtAt') == 100, rt.eval('ns.petBoughtAt'))
rt.execute('play(0.5); TR._cache()')
check('1f still gone with the window empty', rt.eval('markOn()') is False and rt.eval('#LIST') == 0)
rt.execute('play(3)')
check('1g told again at one and at two and a half seconds', rt.eval('TOLD') == 3, rt.eval('TOLD'))
check('1h points left over, nothing to buy', rt.eval('TOTAL - USED') == 5 and rt.eval('names()') == '')

# 1x. as it was: without the hook the skill stays on file and the mark with it
old = world(hook=False)
setlist(old, [('Growl', 'Rank 3', 5)])
old.execute('TR._cache(); BuyTrainerService(1); play(0.5); TR._cache(); play(6); TR._cache()')
check('1x the code of before: the mark still up six seconds on (the report)', old.eval('markOn()') is True)

# 2. one of two bought: only that one goes
rt = world()
setlist(rt, [('Growl', 'Rank 3', 5), ('Growl', 'Rank 4', 5), ('Bite', 'Rank 2', 4), ('Dash', None, 3)])
rt.execute('TR._cache()')
check('2a four on file', rt.eval('names()') == 'Bite (Rank 2), Dash, Growl (Rank 3), Growl (Rank 4)', rt.eval('names()'))
rt.execute('BuyTrainerService(1)')
check('2b the rank bought is gone, its next rank stays', rt.eval('names()') == 'Bite (Rank 2), Dash, Growl (Rank 4)', rt.eval('names()'))
rt.execute('play(0.5)')
check('2c the points are spent a moment later', rt.eval('TOTAL - USED') == 5)
check('2d what the points still buy', rt.eval('names()') == 'Bite (Rank 2), Dash, Growl (Rank 4)', rt.eval('names()'))
rt.execute('TR._cache(); BuyTrainerService(3)')
check('2e a skill with no rank is found by its bare name', rt.eval('names()') == 'Bite (Rank 2), Growl (Rank 4)', rt.eval('names()'))

# 3. points that arrive late: a second skill the stale points would still buy
rt = world()
rt.execute('LATE = 1.5')
setlist(rt, [('Growl', 'Rank 3', 6), ('Bite', 'Rank 2', 6)])
rt.execute('TR._cache(); TOLD = 0; BuyTrainerService(1)')
check('3a at once: the other skill still reads as affordable', rt.eval('markOn()') is True and rt.eval('names()') == 'Bite (Rank 2)')
rt.execute('play(1.2)')
check('3b told at one second, the points not yet spent', rt.eval('TOLD') == 2 and rt.eval('markOn()') is True, rt.eval('TOLD'))
rt.execute('play(1.4)')
check('3c told again once they are: the mark goes', rt.eval('TOLD') == 3 and rt.eval('markOn()') is False, rt.eval('TOLD'))

# 4. a purchase the game refused comes back with the next writing of the list
rt = world()
rt.execute('REFUSE = true')
setlist(rt, [('Growl', 'Rank 3', 5)])
rt.execute('TR._cache(); BuyTrainerService(1)')
check('4a taken off at the click', rt.eval('markOn()') is False)
rt.execute('play(1); TR._cache()')
check('4b back at the next writing: the window still lists it', rt.eval('markOn()') is True)

# 5. an NPC's list is not a pet's
rt = world()
setlist(rt, [('Growl', 'Rank 3', 5)])
rt.execute('TR._cache(); TR.pass = false; TOLD = 0; BuyTrainerService(1)')
check('5a a purchase in an NPC\'s window leaves the pet\'s list alone', rt.eval('names()') == 'Growl (Rank 3)' and rt.eval('TOLD') == 0)
check('5b and no purchase time is kept', rt.eval('ns.petBoughtAt') is None)

# 6. what can't be read
rt = world()
setlist(rt, [('Growl', 'Rank 3', 5)])
rt.execute('TR._cache(); HIDDEN["Growl"] = true; BuyTrainerService(1)')
check('6a a hidden name: nothing taken off, no fault', rt.eval('names()') == 'Growl (Rank 3)')
rt.execute('HIDDEN = {}; BuyTrainerService(7)')
check('6b an index with no skill: nothing taken off', rt.eval('names()') == 'Growl (Rank 3)')
rt.execute('PET = nil')
check('6c no pet: nothing to drop from', rt.eval('TR.PetBought.Drop("Growl (Rank 3)")') == 0)
rt.execute('PET = "Cat"')
check('6d the count of lines taken off', rt.eval('TR.PetBought.Drop("Growl (Rank 3)")') == 1 and rt.eval('TR.PetBought.Drop("Growl (Rank 3)")') == 0)
check('6e the key: name and rank as the list writes them', rt.eval('TR.PetBought.Key("Growl", "Rank 3")') == 'Growl (Rank 3)' and rt.eval('TR.PetBought.Key("Dash", "")') == 'Dash' and rt.eval('TR.PetBought.Key(nil)') is None)

# 7. a game with no such call: the block still loads
rt = L.LuaRuntime(unpack_returned_tuples=True)
rt.execute(WORLD)
rt.execute('BuyTrainerService = nil')
rt.execute(BLOCK)
check('7 no BuyTrainerService: nothing hooked, the list still written', rt.eval('HOOKS') == 0 and rt.eval('type(ns.PetTrainable)') == 'function')

# 8. the mark's record
rt = L.LuaRuntime(unpack_returned_tuples=True)
rt.execute(WORLD)
rt.execute(MARK)
check('8a gone, after a purchase', rt.eval('PT.MarkWords(false, 5, 0, 0.21)') == 'gone: 5 points, 0 to buy, 0.2 s after a skill was bought', rt.eval('PT.MarkWords(false, 5, 0, 0.21)'))
check('8b shown, no purchase', rt.eval('PT.MarkWords(true, 12, 3, nil)') == 'shown: 12 points, 3 to buy')
check('8c no list on file', rt.eval('PT.MarkWords(false, 4, nil, nil)') == 'gone: 4 points, no list on file')
check('8d a purchase long ago is not named', rt.eval('PT.MarkWords(false, 4, 0, 300)') == 'gone: 4 points, 0 to buy')
rt.execute('ns.petBoughtAt = 94; for i = 1, 10 do PT.Mark(i % 2 == 0, i, 1) end')
check('8e the last eight are kept', rt.eval('#MinimalUIDB.petmark') == 8, rt.eval('#MinimalUIDB.petmark'))
check('8f a line carries the version and the time since', rt.eval('MinimalUIDB.petmark[8]') == '0.1.905 shown: 10 points, 1 to buy, 6.0 s after a skill was bought', rt.eval('MinimalUIDB.petmark[8]'))
check('8g the mark asks for the record when it changes', 'if on ~= was then pcall(PT.Mark, on, points, list and #list or nil) end' in EXT)

print('\npassed %d of %d' % (sum(RES), len(RES)))
sys.exit(0 if all(RES) else 1)
