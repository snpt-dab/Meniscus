"""The game's trainer filters under our trainer window, tried outside the game.

Reported 2026-12-09 with a picture: "this 'Show Unavailable' button doesn't
seem to do anything. i had to disable the addon, turn on 'Available' in the
filters, and then turn Meniscus back on to see any of my abilities". Our
window lists what the game's list gives, and the game's list holds only the
kinds its own filters let through. The block "THE GAME'S FILTERS UNDER OUR
WINDOW" of Trainer.lua is run against a stand-in trainer whose list is cut by
its filters, as the game's is, and which announces the list again whenever a
filter changes.

    PYTHONPATH=<folder with lupa> python dist/tests/trainer_filters.py [addon folder] [-v]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Trainer.lua'), encoding='utf-8').read()
A = SRC.index("-- THE GAME'S FILTERS UNDER OUR WINDOW")
B = SRC.index('function TR:Refresh()')
BLOCK = SRC[A:B]

HEAD = r'''
MinimalUIDB = {}
TR = { pass = false, db = { showUnavailable = true } }
function secret() return false end
function num(v) return type(v) == "number" end
-- the trainer: every skill has a kind; the list is what the filters let through
FILTERS = { available = true, unavailable = true, used = false }
SKILLS = { { "Hamstring", "available" }, { "Rend", "available" }, { "Cleave", "unavailable" }, { "Slam", "unavailable" }, { "Charge", "used" } }
SETS, UPDATES, STUCK = 0, 0, {}
function GetTrainerServiceTypeFilter(k) return FILTERS[k] end
function SetTrainerServiceTypeFilter(k, on)
  SETS = SETS + 1
  if STUCK[k] ~= nil then return end      -- (a game that will not change it)
  if FILTERS[k] ~= on then FILTERS[k] = on; UPDATES = UPDATES + 1; if ONUPDATE then ONUPDATE() end end
end
function list()
  local out = {}
  for _, s in ipairs(SKILLS) do if FILTERS[s[2]] then out[#out + 1] = s end end
  return out
end
-- what our window shows of it (as Trainer.lua's services() chooses: never what is known; what can't be learned yet only if asked for)
function shown()
  local names = {}
  for _, s in ipairs(list()) do
    if s[2] ~= "used" and (s[2] == "available" or TR.db.showUnavailable) then names[#names + 1] = s[1] end
  end
  return table.concat(names, ",")
end
function tallied(what) local t = MinimalUIDB.trainfilter or {} local n = 0 for k, v in pairs(t) do if k:find(what, 1, true) then n = n + v end end return n end
'''


def fresh(before=''):
    r = L.LuaRuntime(unpack_returned_tuples=True)
    r.execute(HEAD)
    r.execute(before)
    r.execute(BLOCK + '\nNF = TR.NpcFilter')
    return r


fails = []
n = [0]


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' | got ' + str(extra)) if extra != '' and not ok else ''))


# 1. The report's two states.
rt = fresh('FILTERS.unavailable = false')
ev, ex = rt.eval, rt.execute
check('1a as reported: with the game\'s "unavailable" off, our switch shows nothing more', ev('shown()') == 'Hamstring,Rend')
ex('set = TR.NpcFilter.Begin()')
check('1b our window opens: that filter is switched on, once', ev('set') == 1 and ev('SETS') == 1 and ev('FILTERS.unavailable') is True)
check('1c and what can\'t be learned yet is listed', ev('shown()') == 'Hamstring,Rend,Cleave,Slam', ev('shown()'))
ex('TR.db.showUnavailable = false')
check('1d our own switch still hides it', ev('shown()') == 'Hamstring,Rend')
check('1e what you know is never listed, and its filter is left alone', ev('FILTERS.used') is False and 'Charge' not in ev('shown()'))
check('1f on record', ev('tallied("can\'t yet: off in the game\'s filters, switched on")') == 1)
ex('SETS = 0; a = TR.NpcFilter.Ensure(); b = TR.NpcFilter.Ensure()')
check('1g a later look changes nothing more', ev('a') == 0 and ev('b') == 0 and ev('SETS') == 0)
ex('TR.NpcFilter.End()')
check('1h the window goes: "unavailable" as it was found (off), "available" left', ev('FILTERS.unavailable') is False and ev('FILTERS.available') is True and ev('tallied("put back off")') == 1)

rt = fresh('FILTERS.available = false; TR.db.showUnavailable = false')
ev, ex = rt.eval, rt.execute
check('2a as reported: with "available" off nothing at all is listed', ev('shown()') == '')
ex('TR.NpcFilter.Begin()')
check('2b our window opens: what can be learned is there', ev('shown()') == 'Hamstring,Rend' and ev('FILTERS.available') is True)
ex('TR.NpcFilter.End()')
check('2c "available" is left on when the window goes', ev('FILTERS.available') is True and ev('FILTERS.unavailable') is True)

# 3. Both on already: nothing is touched, then or at closing.
rt = fresh()
ev, ex = rt.eval, rt.execute
ex('set = TR.NpcFilter.Begin(); TR.NpcFilter.End()')
check('3a filters that are on: no call to change one', ev('set') == 0 and ev('SETS') == 0 and ev('MinimalUIDB.trainfilter') is None)

# 4. A second announcement of the same visit does not forget what was found.
rt = fresh('FILTERS.unavailable = false')
ev, ex = rt.eval, rt.execute
ex('TR.NpcFilter.Begin(); TR.NpcFilter.Begin(); TR.NpcFilter.End()')
check('4a opened twice in one visit: still put back as first found', ev('FILTERS.unavailable') is False)
ex('SETS = 0; TR.NpcFilter.End()')
check('4b an end with no visit does nothing', ev('SETS') == 0)
ex('SETS = 0; x = TR.NpcFilter.Ensure()')
check('4c nor does a look with no visit', ev('x') == 0 and ev('SETS') == 0)

# 5. Switched off again while our window is up (something else's doing).
rt = fresh('FILTERS.unavailable = false')
ev, ex = rt.eval, rt.execute
ex('TR.NpcFilter.Begin(); FILTERS.unavailable = false; x = TR.NpcFilter.Ensure()')
check('5a found off at a later look: on again', ev('x') == 1 and ev('FILTERS.unavailable') is True and ev('tallied("off again")') == 1)

# 6. A game that will not change a filter: a few tries an opening, no more.
rt = fresh('FILTERS.available = false; STUCK.available = true')
ev, ex = rt.eval, rt.execute
ex('TR.NpcFilter.Begin(); for i = 1, 20 do TR.NpcFilter.Ensure() end')
check('6a tried three times, then left', ev('SETS') == 3, ev('SETS'))
check('6b and said once', ev('tallied("would not stay on")') == 1)
ex('SETS = 0; TR.NpcFilter.Begin()')
check('6c the next opening tries again', ev('SETS') == 1)

# 7. Every change makes the game announce the list, and each announcement looks again: no run-away.
rt = fresh('FILTERS.available = false; FILTERS.unavailable = false')
ev, ex = rt.eval, rt.execute
ex('LOOKS = 0; ONUPDATE = function() LOOKS = LOOKS + 1; if LOOKS < 50 then TR.NpcFilter.Ensure() end end; TR.NpcFilter.Begin()')
check('7a two filters off: two changes, two announcements, an end', ev('SETS') == 2 and ev('UPDATES') == 2 and ev('LOOKS') == 2, (ev('SETS'), ev('LOOKS')))

# 8. The pet's list is the game's own window: never touched.
rt = fresh('FILTERS.unavailable = false; TR.pass = true')
ev, ex = rt.eval, rt.execute
ex('x = TR.NpcFilter.Ensure()')
check('8a a list a spell of yours opened: nothing', ev('x') == 0 and ev('SETS') == 0)
ex('TR.NpcFilter.was = { unavailable = false }; y = TR.NpcFilter.Ensure()')
check('8b even with a visit on record', ev('y') == 0 and ev('SETS') == 0)

# 9. A game without the calls, or one that hides what a filter reads.
rt = fresh('GetTrainerServiceTypeFilter = nil')
ev, ex = rt.eval, rt.execute
ex('x = TR.NpcFilter.Begin(); TR.NpcFilter.End()')
check('9a no call to read a filter: nothing changed', ev('x') == 0 and ev('SETS') == 0)
rt = fresh('FILTERS.unavailable = false; SetTrainerServiceTypeFilter = nil')
ev, ex = rt.eval, rt.execute
ex('x = TR.NpcFilter.Begin(); TR.NpcFilter.End()')
check('9b no call to set one: no error, nothing', ev('x') == 0)
rt = fresh('FILTERS.unavailable = false; function secret(v) return v == false end')
ev, ex = rt.eval, rt.execute
ex('x = TR.NpcFilter.Begin()')
check('9c a filter whose reading is hidden is not taken for off', ev('x') == 0 and ev('SETS') == 0)
rt = fresh('FILTERS.unavailable = false; function GetTrainerServiceTypeFilter() error("no") end')
ev, ex = rt.eval, rt.execute
ex('x = TR.NpcFilter.Begin()')
check('9d a reading that raises: nothing', ev('x') == 0 and ev('SETS') == 0)

# 10. A filter the game will not put back at closing is said, not hidden.
rt = fresh('FILTERS.unavailable = false')
ev, ex = rt.eval, rt.execute
ex('TR.NpcFilter.Begin(); STUCK.unavailable = true; TR.NpcFilter.End()')
check('10a could not be put back: on record', ev('tallied("could not be put back")') == 1 and ev('tallied("put back off, as it was found")') == 0)

# 11. How the window uses it (read off the source).
check('11a made sure of as our window opens on an NPC\'s list', 'pcall(TR.NpcFilter.Begin)\n    TR:Refresh()' in SRC)
r = SRC[SRC.index('function TR:Refresh()'):]
check('11b and at every look, with one more look a moment after a change', 'local okF, set = pcall(NF.Ensure)' in r[:400] and 'C_Timer.After(0.2, function() TR:Refresh() end)' in r[:500])
check('11c put back as the window goes, before the visit is ended', SRC.index('pcall(TR.NpcFilter.End)') < SRC.index('if not closing then call(_G.CloseTrainer) end'))
check('11d the pill names what a click will do and is not lit', 'self.db.showUnavailable and "Hide unavailable" or "Show unavailable"' in SRC and 'win.unavail.on = false' in SRC
      and 'win.unavail.on = self.db.showUnavailable' not in SRC)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
