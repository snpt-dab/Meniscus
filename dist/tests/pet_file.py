"""What is written to a pet's list on file, and what is not (Trainer.lua, "WHAT IS WRITTEN DOWN, AND WHAT IS NOT").

Seen on a tester's hunter: "the green mark shows up on login and shows a lot of abilities she's already learned".

The game, as on record (0.1.889) and kept by the stand-in: the first list of a login got by ONE cast of Beast
Training calls every skill one the pet can learn, the known ones too; a list got by a second cast, after a
purchase, or after a reload follows the filters ("can learn" shown, "can't yet" and "known" as set), and for a pet
with nothing left to learn it is empty.

The block from "Training points to spend" to the window's ticker is run as it stands in Trainer.lua.

    PYTHONPATH=<folder with lupa> python dist/tests/pet_file.py [-v] [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Trainer.lua'), encoding='utf-8').read()
a = SRC.index('-- ── Training points to spend')
b = SRC.index('local function petTicker(f)')
BLOCK = SRC[a:b] + '\nTR._cache = petCache\n'

WORLD = r'''
NOW = 100
function GetTime() return NOW end
C_Timer = { After = function() end }
MinimalUIDB = {}
TR = { pass = true, PetFilter = { openings = 0 } }
ns = { version = "0.1.0", CharKey = function() return "me" end }
call = function(f, ...) if type(f) ~= "function" then return nil end local ok, a, b, c = pcall(f, ...) if ok then return a, b, c end end
secret = function(v) return false end
num = function(v) return type(v) == "number" end
function hooksecurefunc() end
function BuyTrainerService() end
PET, LEVEL, TOTAL, USED = "Cat", 20, 30, 20
function UnitName(u) if u == "pet" then return PET end end
function UnitLevel(u) return LEVEL end
C_PetInfo = { GetPetTrainingPoints = function() return TOTAL, USED end }
-- THE GAME'S LIST. Every skill there is for the pet, and what it is: known ("used"), to learn, or not yet.
SKILLS, FILTERS, WRONG, FILTERS_READ = {}, { available = true, unavailable = false, used = false }, false, true
function skill(name, sub, cost, req, state) SKILLS[#SKILLS + 1] = { name = name, sub = sub, cost = cost, req = req, state = state } end
local function list()
    local out = {}
    for _, s in ipairs(SKILLS) do
        if WRONG then out[#out + 1] = { s = s, typ = "available" }      -- the first list of a login: all of it, as "can learn"
        elseif FILTERS[s.state] then out[#out + 1] = { s = s, typ = s.state } end
    end
    return out
end
function GetNumTrainerServices() return #list() end
function GetTrainerServiceInfo(i) local e = list()[i]; if not e then return nil end return e.s.name, e.typ, nil, e.s.req, e.s.sub end
function GetTrainerServiceCost(i) local e = list()[i]; return e and e.s.cost or 0 end
function GetTrainerServiceTypeFilter(k) if not FILTERS_READ then error("no") end return FILTERS[k] end
TOLD = 0
-- the window's look, once a second while it is up
function looks(n) for i = 1, n do TR._cache() NOW = NOW + 1 end end
function away(secs) NOW = NOW + secs end
-- the mark's own rule (Extras.lua, update)
function markOn() local points, l = ns.PetTrainable() return (points or 0) > 0 and l ~= nil and #l > 0 end
function names() local _, l = ns.PetTrainable() local out = {} for _, e in ipairs(l or {}) do out[#out + 1] = e.n end table.sort(out) return table.concat(out, ", ") end
function onfile() local t = MinimalUIDB.petTrain and MinimalUIDB.petTrain.me and MinimalUIDB.petTrain.me[PET] if not t then return "none" end local out = {} for _, e in ipairs(t) do out[#out + 1] = e.n end table.sort(out) return table.concat(out, ", ") end
function notes(k) return (MinimalUIDB.petfile or {})[k] or 0 end
-- a pet with nothing left to learn
function trained()
    skill("Bite", "Rank 2", 5, 8, "used") skill("Claw", "Rank 2", 5, 8, "used") skill("Growl", "Rank 2", 0, 10, "used")
    skill("Great Stamina", "Rank 1", 5, 10, "used") skill("Natural Armor", "Rank 1", 1, 10, "used")
end
function login(one) TR.PetFile.fresh = true; WRONG = one end      -- a login; `one`: the list is got by one cast
function stale() MinimalUIDB.petTrain = { me = { Cat = {
    { n = "Bite (Rank 2)", c = 5, l = 8, free = true, a = true }, { n = "Claw (Rank 2)", c = 5, l = 8, free = true, a = true },
    { n = "Great Stamina (Rank 1)", c = 5, l = 10, free = true, a = true }, { n = "Natural Armor (Rank 1)", c = 1, l = 10, free = true, a = true } } } } end
'''
RES = []


def check(what, ok, got=None):
    RES.append(bool(ok))
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ('' if ok else '   got: %r' % (got,)))


def world(setup=''):
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(WORLD)
    rt.execute(BLOCK)
    rt.execute('TR.PetFile = TR.PetFile or {}')   # (the code of before has none: it then fails by what it does)
    rt.execute('ns.OnPetTrainList(function() TOLD = TOLD + 1 end)')
    rt.execute(setup)
    return rt


DOUBT = 'not written: the first list of a login, every line called one to learn'
EMPTY = 'the window lists nothing: the skills to learn taken off the list on file'
ALL4 = 'Bite (Rank 2), Claw (Rank 2), Great Stamina (Rank 1), Natural Armor (Rank 1)'

# 1. how the wrong list got on file: a login, Beast Training cast once (the spellbook, a bar)
rt = world('trained() login(true)')
check('1a the stand-in: the first list of a login calls five known skills ones to learn', rt.eval('GetNumTrainerServices()') == 5 and rt.eval('(select(2, GetTrainerServiceInfo(1)))') == 'available')
rt.execute('looks(3)')
check('1b THAT LIST IS NOT WRITTEN DOWN', rt.eval('onfile()') == 'none', rt.eval('onfile()'))
check('1c so the mark does not come up for skills the pet knows', rt.eval('markOn()') is False and rt.eval('names()') == '', rt.eval('names()'))
check('1d said once, however long the window stays', rt.eval('notes(%r)' % DOUBT) == 1, dict(rt.eval('MinimalUIDB.petfile') or {}))
check('1e nobody told of a change', rt.eval('TOLD') == 0)

# 2. what such a list left on file under an older version: let go when the window lists nothing
rt = world('trained() stale() login(false)')
check('2a as reported: at login the mark is up, for skills already learned', rt.eval('markOn()') is True and rt.eval('names()') == ALL4, rt.eval('names()'))
rt.execute('ns.petTwiceAt = NOW TR.PetFilter.openings = 1')        # the mark clicked: two casts, a right list
check('2b the right list of a pet with nothing to learn is empty', rt.eval('GetNumTrainerServices()') == 0)
rt.execute('looks(1)')
check('2c at the first look nothing is done yet (a window still filling looks the same)', rt.eval('onfile()') == ALL4 and rt.eval('TOLD') == 0)
rt.execute('looks(1)')
check('2d A SECOND ON, STILL EMPTY: the skills are taken off the file', rt.eval('onfile()') == '', rt.eval('onfile()'))
check('2e the mark goes, and is told at once', rt.eval('markOn()') is False and rt.eval('TOLD') == 1)
check('2f on record', rt.eval('notes(%r)' % EMPTY) == 1)
rt.execute('looks(5)')
check('2g once: nothing more is done or said while it stays empty', rt.eval('TOLD') == 1 and rt.eval('notes(%r)' % EMPTY) == 1)

# 3. a right list with something in it is written as ever
rt = world('trained() skill("Dash", "Rank 1", 5, 20, "available") stale() login(false) ns.petTwiceAt = NOW')
rt.execute('looks(1)')
check('3a the one skill to learn replaces what was on file', rt.eval('onfile()') == 'Dash (Rank 1)' and rt.eval('names()') == 'Dash (Rank 1)' and rt.eval('markOn()') is True, rt.eval('onfile()'))
check('3b told', rt.eval('TOLD') == 1)

# 4. when the doubt is over
SEVERAL = 'skill("Dash", "Rank 1", 5, 20, "available") skill("Dive", "Rank 1", 5, 20, "available")'
rt = world(SEVERAL + ' login(false)')
rt.execute('looks(1)')
check('4a the stand-in can give a true list in which every line is one to learn; at the first list of a login it is held back', rt.eval('onfile()') == 'none' and rt.eval('notes(%r)' % DOUBT) == 1)
rt.execute('TR.PetFilter.openings = 2 looks(1)')
check('4b the second list of the session: written', rt.eval('onfile()') == 'Dash (Rank 1), Dive (Rank 1)', rt.eval('onfile()'))
rt = world(SEVERAL + ' login(false) ns.petTwiceAt = NOW')
rt.execute('looks(1)')
check('4c the mark cast twice: written at once', rt.eval('onfile()') == 'Dash (Rank 1), Dive (Rank 1)')
rt = world(SEVERAL + ' login(false) ns.petBoughtAt = NOW')
rt.execute('looks(1)')
check('4d something was bought: written', rt.eval('onfile()') == 'Dash (Rank 1), Dive (Rank 1)')
rt = world(SEVERAL + ' TR.PetFile.fresh = false')
rt.execute('looks(1)')
check('4e a session begun by a reload: written at its first list', rt.eval('onfile()') == 'Dash (Rank 1), Dive (Rank 1)')
rt = world(SEVERAL)
rt.execute('looks(1)')
check('4f where the session\'s beginning was not heard: written, as before', rt.eval('onfile()') == 'Dash (Rank 1), Dive (Rank 1)')

# 5. a first list of a login that does not bear the mark of the wrong one
rt = world('skill("Dash", "Rank 1", 5, 20, "available") login(false)')
rt.execute('looks(1)')
check('5a one line: written', rt.eval('onfile()') == 'Dash (Rank 1)' and rt.eval('notes(%r)' % DOUBT) == 0)
rt = world('skill("Dash", "Rank 1", 5, 20, "available") skill("Dive", "Rank 2", 5, 30, "unavailable") FILTERS.unavailable = true login(false)')
rt.execute('looks(1)')
check('5b a line for a later level among them: written', rt.eval('onfile()') == 'Dash (Rank 1), Dive (Rank 2)', rt.eval('onfile()'))
check('5c and the mark names only what can be had now', rt.eval('names()') == 'Dash (Rank 1)')

# 6. the empty window, with care
rt = world('trained() stale() TR.PetFile.fresh = false')
rt.execute('looks(1) away(30) looks(1)')
check('6a two looks half a minute apart (the window closed between): not a second of emptiness', rt.eval('onfile()') == ALL4)
rt.execute('looks(1)')
check('6b the next look, a second on: now', rt.eval('onfile()') == '')
rt = world('trained() stale() TR.PetFile.fresh = false FILTERS.available = false')
rt.execute('looks(4)')
check('6c "can learn" switched off in the game\'s menu: an empty window says nothing, the file stays', rt.eval('onfile()') == ALL4 and rt.eval('TOLD') == 0)
rt = world('trained() stale() TR.PetFile.fresh = false FILTERS_READ = false')
rt.execute('looks(4)')
check('6d the filters can\'t be read: the file stays', rt.eval('onfile()') == ALL4)
rt = world('trained() stale() TR.PetFile.fresh = false GetTrainerServiceTypeFilter = nil')
rt.execute('looks(4)')
check('6e a game without the filters\' call: the file stays', rt.eval('onfile()') == ALL4)
LATER = 'table.insert(MinimalUIDB.petTrain.me.Cat, { n = "Dive (Rank 2)", c = 5, l = 30, free = true, a = false })'
rt = world('trained() stale() ' + LATER + ' TR.PetFile.fresh = false')
rt.execute('looks(2)')
check('6f a skill for a later level stays on file while "can\'t yet" is left out of the window', rt.eval('onfile()') == 'Dive (Rank 2)', rt.eval('onfile()'))
rt.execute('LEVEL = 30')
check('6g and the mark comes up for it at that level', rt.eval('markOn()') is True and rt.eval('names()') == 'Dive (Rank 2)')
rt = world('trained() stale() ' + LATER + ' TR.PetFile.fresh = false FILTERS.unavailable = true')
rt.execute('looks(2)')
check('6h with "can\'t yet" shown and the window still empty: that one goes too', rt.eval('onfile()') == '')
rt = world('trained() TR.PetFile.fresh = false')
rt.execute('looks(3)')
check('6i nothing on file: nothing made, nothing said', rt.eval('onfile()') == 'none' and rt.eval('MinimalUIDB.petfile') is None and rt.eval('TOLD') == 0)
rt = world('trained() TR.PetFile.fresh = false MinimalUIDB.petTrain = { me = { Cat = { { n = "Dive (Rank 2)", c = 5, l = 30, free = true, a = false } } } }')
rt.execute('looks(3)')
check('6j only later-level skills on file: left as they are, nobody told', rt.eval('onfile()') == 'Dive (Rank 2)' and rt.eval('TOLD') == 0 and rt.eval('MinimalUIDB.petfile') is None)
rt = world('trained() stale() TR.PetFile.fresh = false')
rt.execute('looks(1) skill("Dash", "Rank 1", 5, 20, "available") looks(1) SKILLS[#SKILLS].state = "used" looks(1)')
check('6k empty, then a line, then empty: the second starts anew', rt.eval('onfile()') == 'Dash (Rank 1)', rt.eval('onfile()'))
rt.execute('looks(1)')
check('6l and a second later it is taken off', rt.eval('onfile()') == '')
rt = world('trained() stale() TR.PetFile.fresh = false TR.pass = false')
rt.execute('looks(4)')
check('6m an NPC\'s window (not the pet\'s): nothing', rt.eval('onfile()') == ALL4)
rt = world('trained() stale() TR.PetFile.fresh = false PET = nil')
rt.execute('looks(4) PET = "Cat"')
check('6n no pet: nothing', rt.eval('onfile()') == ALL4)

# 7. the session's beginning is heard, in the file
check('7a the module asks for the event and keeps its first word only', '"PLAYER_REGEN_ENABLED", "PLAYER_ENTERING_WORLD" }) do' in SRC
      and 'if TR.PetFile.fresh == nil then TR.PetFile.fresh = (arg == true) end' in SRC)

print('\n%d checks, %d failed' % (len(RES), len(RES) - sum(RES)))
sys.exit(0 if all(RES) else 1)
