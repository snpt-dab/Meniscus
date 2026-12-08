"""Beast Training's filters at opening (Trainer.lua, "PF"), tried outside the game.

The block is read out of Trainer.lua as it is and run against three stand-in
games, since WHY the first list of a session comes unfiltered is not known:
  A. the filters all begin switched on (nothing in the game's Lua sets them);
  B. the filters read right, but the first list was made before they were
     applied, and the game makes its list again only when a filter CHANGES
     (set the other way and back in one moment, it does nothing: 0.1.872);
  C. a game where all is well.

    PYTHONPATH=<folder with lupa> python dist/tests/pet_filters.py
"""
import io, os, sys
from lupa import lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = io.open(os.path.join(HERE, '..', '..', 'Trainer.lua'), encoding='utf-8').read()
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

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
