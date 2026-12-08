"""Beast Training's filters at opening (Trainer.lua, "PF"), tried outside the game.

The block is read out of Trainer.lua as it is and run against three stand-in
games, since WHY the first list of a session comes unfiltered is not known:
  A. the filters all begin switched on (nothing in the game's Lua sets them);
  B. the filters read right, but the first list was made before they were
     applied, and the game makes its list again only when a filter CHANGES
     (set the other way and back in one moment, it does nothing: 0.1.872);
  C. a game where all is well.

    PYTHONPATH=<folder with lupa> python dist/tests/pet_filters.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Trainer.lua'), encoding='utf-8').read()
a = SRC.index('local PET_FILTERS = { "available", "unavailable", "used" }')
b = SRC.index('TR.PetFilters = petFilters')
BLOCK = SRC[a:b] + 'TR.PetFilters = petFilters\n'

WORLD = r'''
NOW, TIMERS, SETS = 100, {}, {}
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
date = function() return "12:00:00" end
MinimalUIDB = {}
TR = { pass = true }
ClassTrainerFrame = { shown = true, IsShown = function(self) return self.shown end }
call = function(f, ...) if type(f) ~= "function" then return nil end local ok, a, b, c = pcall(f, ...) if ok then return a, b, c end end
secret = function() return false end
-- the game: what the pet could be taught, the three filters, and the list as it now stands
ALL = { { "Claw 2", "available" }, { "Bite 3", "unavailable" }, { "Growl 1", "used" }, { "Claw 1", "used" }, { "Bite 1", "used" } }
FLAG = { available = true, unavailable = true, used = false }
LIST = {}
function relist() LIST = {} for _, s in ipairs(ALL) do if FLAG[s[2]] then LIST[#LIST + 1] = s end end end
function unfiltered() LIST = {} for _, s in ipairs(ALL) do LIST[#LIST + 1] = s end end
function GetTrainerServiceTypeFilter(k) return FLAG[k] end
LAST_SET = -1
function SetTrainerServiceTypeFilter(k, on)
    SETS[#SETS + 1] = k .. (on and "+" or "-")
    on = on and true or false
    if FLAG[k] == on then return end
    FLAG[k] = on
    if LAZY then
        -- (the list is made again a moment after a change, from the filters as they then stand)
        C_Timer.After(0.05, function()
            local is = table.concat({ tostring(FLAG.available), tostring(FLAG.unavailable), tostring(FLAG.used) }, ",")
            if is ~= LAZY_SHOWN then LAZY_SHOWN = is; relist() end
        end)
    else
        relist()
    end
end
function GetNumTrainerServices() return #LIST end
function GetTrainerServiceInfo(i) local s = LIST[i] if s then return s[1], s[2] end end
function kinds() local c = { available = 0, unavailable = 0, used = 0 } for _, s in ipairs(LIST) do c[s[2]] = c[s[2]] + 1 end return c end
function record() return MinimalUIDB.petfilter end
function first() return MinimalUIDB.petfirst end
function open() NOW = NOW + 5 TR.PetFilters() end
'''

n, fails = [0], []


def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL', what, '' if got is None else '-> %r' % (got,))


def world(setup=''):
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(WORLD)
    rt.execute(setup)
    rt.execute(BLOCK)
    return rt


def last(w):
    t = w.eval('record()')
    return t[len(t)] if t is not None and len(t) else None


# A. every filter begins switched on
w = world('FLAG.used = true relist()')
check('A: the game begins with what is known in the list', w.eval('kinds().used') == 3)
w.execute('open() play(3)')
check('A: known ones are left out after the first opening', w.eval('kinds().used') == 0 and w.eval('FLAG.used') is False, w.eval('kinds().used'))
check('A: what can be learnt, and what can not yet, are still there', w.eval('kinds().available') == 1 and w.eval('kinds().unavailable') == 1)
check('A: one change of one filter, no more', list(w.eval('SETS').values()) == ['used-'], list(w.eval('SETS').values()))
check('A: the record says what was found and done', 'known shown (3)' in last(w) and 'switched off' in last(w) and 'then: ' in last(w) and 'known left out (0)' in last(w), last(w))
check('A: ... and that it was the first opening', 'opening 1 of the session' in last(w), last(w))
# the player then asks for the known ones in the game's menu: the next opening leaves that alone
w.execute('SETS = {} SetTrainerServiceTypeFilter("used", true) SETS = {} open() play(3)')
check('A: a choice made in the game\'s menu later stays (set once a session only)', w.eval('FLAG.used') is True and w.eval('kinds().used') == 3 and len(list(w.eval('SETS').values())) == 0,
      list(w.eval('SETS').values()))
check('A: the second opening has its own line', 'opening 2 of the session' in last(w) and len(w.eval('record()')) == 2, last(w))

# B. the filters read right, the first list does not follow them, and only a CHANGE makes a new list
w = world('LAZY = true LAZY_SHOWN = "true,true,false" unfiltered()')
check('B: the first list holds the known ones although their filter is off', w.eval('kinds().used') == 3 and w.eval('FLAG.used') is False)
w.execute('open() play(3)')
check('B: after the opening the list follows its filters', w.eval('kinds().used') == 0 and w.eval('kinds().available') == 1 and w.eval('kinds().unavailable') == 1, w.eval('kinds().used'))
check('B: the filter was switched on and off again, a moment apart', list(w.eval('SETS').values()) == ['used+', 'used-'], list(w.eval('SETS').values()))
check('B: ... and is as the player had it', w.eval('FLAG.used') is False and w.eval('FLAG.available') is True and w.eval('FLAG.unavailable') is True)
check('B: the record says so', 'the list held used lines its filter leaves out' in last(w) and 'STILL' not in last(w), last(w))
# the way of 0.1.872 (the other way and back in one moment) does nothing in this game: the stand-in is fair
w2 = world('LAZY = true LAZY_SHOWN = "true,true,false" unfiltered()')
w2.execute('for _, k in ipairs({ "available", "unavailable", "used" }) do local on = FLAG[k] SetTrainerServiceTypeFilter(k, not on) SetTrainerServiceTypeFilter(k, on) end play(1)')
check('B: (the stand-in) set the other way and back in one moment, the list stays as it was', w2.eval('kinds().used') == 3, w2.eval('kinds().used'))

# B2. a game whose list never follows: given up after two tries, and said
w = world('unfiltered() function relist() end')
w.execute('open() play(5)')
check('B2: a list that never follows is tried twice, then left', list(w.eval('SETS').values()) == ['used+', 'used-', 'used+', 'used-'], list(w.eval('SETS').values()))
check('B2: ... with the filter as it was', w.eval('FLAG.used') is False)
check('B2: ... and the record says it is still wrong', 'STILL NOT AS ITS FILTERS SAY' in last(w), last(w))

# C. all is well: nothing is touched
w = world('relist()')
w.execute('open() play(3)')
check('C: a list that follows its filters is left alone', len(list(w.eval('SETS').values())) == 0, list(w.eval('SETS').values()))
check('C: the record has the opening all the same', 'known left out (0)' in last(w) and '2 lines' in last(w), last(w))

# the window gone before the look: nothing set, and said
w = world('unfiltered()')
w.execute('open() play(0.2) ClassTrainerFrame.shown = false play(3)')
check('window closed before the look: nothing switched', len(list(w.eval('SETS').values())) == 0)
check('... and said', 'the window had gone' in last(w), last(w))
# an NPC's list (not the pet's): not touched at all
w = world('FLAG.used = true relist() TR.pass = false')
w.execute('open() play(3)')
check('a list that is not the pet\'s: nothing switched, nothing written', len(list(w.eval('SETS').values())) == 0 and w.eval('record()') is None)
# twice within a second (the game shows its window, then says so by an event): one opening
w = world('FLAG.used = true relist()')
w.execute('open() TR.PetFilters() play(3)')
check('asked twice in one moment: one opening', len(w.eval('record()')) == 1 and 'opening 1 ' in last(w), last(w))
# a game without the calls
w = world('SetTrainerServiceTypeFilter = nil')
w.execute('open() play(3)')
check('no call for filters in the game: said, nothing else', 'no call' in last(w), last(w))
# the record keeps eight
w = world('relist()')
w.execute('for i = 1, 11 do open() play(3) end')
check('the record keeps the last eight openings', len(w.eval('record()')) == 8 and 'opening 11 ' in last(w), last(w))
# a record of the old kind (one string) is replaced
w = world('relist() MinimalUIDB.petfilter = "at opening: ..."')
w.execute('open() play(3)')
check('an old one-line record gives way to the list', w.eval('type(record())') == 'table' and len(w.eval('record()')) == 1)

# ── D. the record of 2026-12-07: the first list of a login calls EVERY skill
# one to learn ("can learn shown (7), can't yet shown (0), known left out (0)"),
# so nothing is odd by its filters. The first list of a session is watched.
REPORT = r'''
TRUE = { { "Growl 1", "used" }, { "Natural Armor 1", "used" }, { "Great Stamina 1", "used" }, { "Claw 2", "used" },
         { "Growl 2", "used" }, { "Natural Armor 2", "available" }, { "Great Stamina 2", "used" } }
ALL = TRUE
function wrong() LIST = {} for _, s in ipairs(TRUE) do LIST[#LIST + 1] = { s[1], "available" } end end
wrong()
'''
def first(w):
    t = w.eval('first()')
    return t[len(t)] if t is not None and len(t) else None
sets = lambda w: list(w.eval('SETS').values())

# D1. a game that makes its list anew, and right, when a filter really changes
w = world(REPORT + 'local make = relist function relist() make() TR.PetFilter.updates = TR.PetFilter.updates + 1 end')
check('D1: (the stand-in) the first list is the record\'s: seven lines, every one to learn', w.eval('kinds().available') == 7 and w.eval('#LIST') == 7 and w.eval('FLAG.unavailable') is True)
w.execute('open() play(0.55)')
check('D1: for half a second nothing is touched (nothing is odd by the filters)', sets(w) == [] and w.eval('#LIST') == 7, sets(w))
w.execute('play(0.1)')
check('D1: then "can\'t yet" is switched off: a real change of a filter', sets(w) == ['unavailable-'], sets(w))
check('D1: ... and the list is the true one', w.eval('#LIST') == 1 and w.eval('LIST[1][1]') == 'Natural Armor 2', w.eval('#LIST'))
check('D1: the watch is not written before it ends', w.eval('first()') is None)
w.execute('play(10)')
check('D1: the list changed, so the filter is left off, and nothing else is set', sets(w) == ['unavailable-'] and w.eval('FLAG.unavailable') is False and w.eval('FLAG.used') is False, sets(w))
f = first(w)
check('D1: the watch is on record: what the first list read', f is not None and 'first list: 7 lines (7 can learn, 0 can\'t yet, 0 known), filters on/on/off' in f, f)
check('D1: ... the first look, before anything was done', 'at 0.5 s: 7 lines (7 can learn, 0 can\'t yet, 0 known), filters on/on/off, 0 list updates' in f, f)
check('D1: ... what was done', 'every line reads as one to learn: "can\'t yet" switched off' in f and 'the list changed: left off' in f and 'switched back on' not in f, f)
check('D1: ... and the three looks after, with the game\'s list updates counted',
      'at 1.5 s: 1 lines (1 can learn, 0 can\'t yet, 0 known), filters on/off/off, 1 list updates' in f and 'at 3 s: 1 lines' in f and 'at 6 s: 1 lines' in f, f)
check('D1: the opening has its usual line too, in its own record', len(w.eval('record()')) == 1 and 'can learn shown (7)' in last(w) and len(w.eval('first()')) == 1, last(w))
w.execute('SETS = {} open() play(10)')
check('D1: a later opening is not watched', sets(w) == [] and len(w.eval('first()')) == 1 and len(w.eval('record()')) == 2, sets(w))

# D2. a game whose list stays as it is whatever is set: put back as found, and said
w = world(REPORT + 'function relist() end')
# (list updates heard before this opening are not this list's)
w.execute('TR.PetFilter.updates = 5 open() play(10)')
check('D2: nothing changed: the filter is switched back on a second later', sets(w) == ['unavailable-', 'unavailable+'] and w.eval('FLAG.unavailable') is True, sets(w))
f = first(w)
check('D2: ... and the record says so, with the list still wrong at every look', 'nothing changed: switched back on' in f and 'left off' not in f
      and f.count('7 lines (7 can learn') == 5 and 'at 6 s: 7 lines (7 can learn, 0 can\'t yet, 0 known), filters on/on/off, 0 list updates' in f, f)

# D3. a game that puts its list right by itself a little later
w = world(REPORT + 'local make = relist function relist() make() TR.PetFilter.updates = TR.PetFilter.updates + 1 end C_Timer.After(5.3, function() relist() end)')
w.execute('open() play(10)')
f = first(w)
check('D3: right by itself before the first look: nothing switched, and the record shows when', sets(w) == [] and 'first list: 7 lines' in f
      and 'at 0.5 s: 2 lines (1 can learn, 1 can\'t yet, 0 known), filters on/on/off, 1 list updates' not in f and 'at 0.5 s: 1 lines (1 can learn, 0 can\'t yet, 0 known), filters on/on/off, 1 list updates' in f, (sets(w), f))

check('D: the list updates the game sends are counted where they are heard', 'if e == "TRAINER_UPDATE" then PF.updates = (PF.updates or 0) + 1 end' in SRC)

# E. what must not be nudged
w = world('relist()')
w.execute('open() play(10)')
check('E: a first list of mixed kinds: watched, nothing switched', sets(w) == [] and 'first list: 2 lines (1 can learn, 1 can\'t yet, 0 known), filters on/on/off' in first(w)
      and 'switched' not in first(w) and 'at 6 s: 2 lines' in first(w), first(w))
w = world(REPORT + 'FLAG.unavailable = false')
w.execute('open() play(10)')
check('E: every line to learn, but "can\'t yet" is off already: nothing to switch', sets(w) == [] and 'switched' not in first(w), (sets(w), first(w)))
w = world('ALL = { { "Claw 2", "available" } } relist()')
w.execute('open() play(10)')
check('E: one line, to learn (a true list looks so): nothing switched', sets(w) == [] and 'first list: 1 lines' in first(w) and 'switched' not in first(w), first(w))
check('E: pure', w.eval('TR.PetFilter.Suspect(7, { available = 7 })') is True and w.eval('TR.PetFilter.Suspect(1, { available = 1 })') is False
      and w.eval('TR.PetFilter.Suspect(7, { available = 6 })') is False and w.eval('TR.PetFilter.Suspect(nil, { available = 0 })') is False)
check('E: the looks', list(w.eval('TR.PetFilter.LOOKS').values()) == [0.5, 1.5, 3, 6])

# F. the window goes during the watch
w = world(REPORT)
w.execute('open() play(0.3) ClassTrainerFrame.shown = false play(10)')
check('F: closed before the first look: nothing switched, and said', sets(w) == [] and 'the window had gone by 0.5 s' in first(w), first(w))
w = world(REPORT + 'function relist() end')
w.execute('open() play(1) ClassTrainerFrame.shown = false play(10)')
check('F: closed after the switch: said, and no further look', 'the window had gone by 1.5 s' in first(w) and 'at 3 s' not in first(w), first(w))
# the record keeps six
w = world('relist()')
w.execute('for i = 1, 9 do TR.PetFilter.Watch() play(10) end')
check('the watch\'s record keeps the last six', len(w.eval('first()')) == 6)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
