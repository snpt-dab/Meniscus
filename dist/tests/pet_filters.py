"""Beast Training's filters at opening (Trainer.lua, "PF"), tried outside the game.

The block is read out of Trainer.lua as it is and run against three stand-in
games, since WHY the first list of a session comes unfiltered is not known:
  A. the filters all begin switched on (nothing in the game's Lua sets them);
  B. the filters read right, but the first list was made before they were
     applied, and the game makes its list again only when a filter CHANGES
     (set the other way and back in one moment, it does nothing: 0.1.872);
  C. a game where all is well.
Then (0.1.889, 0.1.890) what the saved records showed: the first list of a login
calls every skill one to learn, whatever its filters, and stays so. Parts D to F:
the watch on a session's first list, and the "Refresh list" pill with its guarded
button (frames stand in for the game's; a guarded one refuses everything in a fight).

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
call = function(f, ...) if type(f) ~= "function" then return nil end local ok, a, b, c = pcall(f, ...) if ok then return a, b, c end end
secret = function() return false end
num = function(v) return type(v) == "number" end
-- frames: a guarded one refuses to be shown, hidden, moved, sized or given an attribute in a fight, and can't be made in one
FIGHT, BLOCKED, MADE, PILLS, CASTS, REFUSE, NOPILL = false, 0, 0, 0, {}, false, false
local W = {}
W.__index = function(t, k) if W[k] then return W[k] end return function() end end
local function guard(self, what) if self.guarded and FIGHT then BLOCKED = BLOCKED + 1 error("blocked in a fight: " .. what) end end
function W.SetAttribute(self, k, v) guard(self, "SetAttribute") self.attr[k] = v end
function W.SetScript(self, k, fn) self.scripts[k] = fn end
function W.HookScript(self, k, fn) self.hooks[k] = self.hooks[k] or {} table.insert(self.hooks[k], fn) end
function W.GetScript(self, k)
    local own, hooks = self.scripts[k], self.hooks[k]
    if not hooks then return own end
    return function(...) if own then own(...) end for _, fn in ipairs(hooks) do fn(...) end end
end
function W.RegisterForClicks(self, ...) self.clicks = table.concat({ ... }, ",") end
function W.Show(self) guard(self, "Show") self.shown = true end
function W.Hide(self) guard(self, "Hide") self.shown = false end
function W.IsShown(self) return rawget(self, "shown") and true or false end
function W.SetSize(self, w, h) guard(self, "SetSize") self.w, self.h = w, h end
function W.ClearAllPoints(self) guard(self, "ClearAllPoints") self.point = nil end
function W.SetPoint(self, a, rel, b, x, y) guard(self, "SetPoint") self.point = { a, rel, b, x, y } end
function W.SetFrameStrata(self, s) guard(self, "SetFrameStrata") self.strata = s end
function W.SetFrameLevel(self, n) self.level = n end
function W.GetFrameLevel(self) return rawget(self, "level") or 1 end
function W.GetEffectiveScale(self) return rawget(self, "scale") or 1 end
function W.GetWidth(self) return rawget(self, "w") end
function W.GetHeight(self) return rawget(self, "h") end
-- (where a frame stands: as given, or worked out from its one point, a LEFT on a window's TOPLEFT)
function W.GetLeft(self) if rawget(self, "left") then return self.left end local p = rawget(self, "point") if p and p[1] == "LEFT" and p[3] == "TOPLEFT" then return p[2].left + p[4] end end
function W.GetBottom(self) if rawget(self, "bottom") then return self.bottom end local p = rawget(self, "point") if p and p[1] == "LEFT" and p[3] == "TOPLEFT" then return p[2].top + p[5] - self.h / 2 end end
function W.GetTop(self) return rawget(self, "top") end
function W.SetText(self, t) self.lines = { t } end
function W.AddLine(self, t) self.lines[#self.lines + 1] = t end
function W.SetOwner(self, o) self.owner = o end
function CreateFrame(kind, name, parent, template)
    local guarded = template ~= nil and template:find("Secure", 1, true) ~= nil
    if guarded then
        if FIGHT then BLOCKED = BLOCKED + 1 error("a guarded frame can't be made in a fight") end
        if REFUSE then error("refused") end
        MADE = MADE + 1
    end
    local f = setmetatable({ kind = kind, name = name, parent = parent, guarded = guarded, shown = true, attr = {}, scripts = {}, hooks = {} }, W)
    if name then _G[name] = f end
    return f
end
function InCombatLockdown() return FIGHT end
UIParent = CreateFrame("Frame") UIParent.scale = 1
GameTooltip = CreateFrame("GameTooltip") GameTooltip.lines = {}
ClassTrainerFrame = CreateFrame("Frame") ClassTrainerFrame.left, ClassTrainerFrame.top, ClassTrainerFrame.bottom, ClassTrainerFrame.level = 100, 700, 250, 7
ClassTrainerFrame.FilterDropdown = CreateFrame("Button") ClassTrainerFrame.FilterDropdown.top, ClassTrainerFrame.FilterDropdown.bottom = 664, 640
SPELL = "Beast Training"                      -- what the pet training mark finds to cast (Extras.lua)
ns = {
    modules = { Extras = { PetTrain = { Spell = function() if SPELL then return SPELL end return nil, "not in your book" end } } },
    Pill = function(parent, label, onClick, opts)
        if NOPILL then error("no pill") end
        PILLS = PILLS + 1
        local b = CreateFrame("Button", nil, parent)
        b.label, b.h, b.w, b.opts, b.onClick = label, opts.h, 78, opts, onClick
        b.scripts.OnEnter = function(self) self.hover = true end
        b.scripts.OnLeave = function(self) self.hover = false end
        return b
    end,
    TipAnchor = function(owner) TIPFOR = owner end,
}
-- The game, at the release of a mouse button over a guarded button: where it is shown, its spell is cast.
function click(b)
    if not (b and b.shown) then return false end
    if b.attr.type == "spell" and b.clicks == "AnyUp" and b.attr.useOnKeyDown == false then
        CASTS[#CASTS + 1] = tostring(b.attr.spell)
        if ANSWER then ANSWER() end
    end
    if b.scripts.PostClick then b.scripts.PostClick(b) end
    return true
end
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

# ── D. the records of 2026-12-07 and 12-08: the first list of a login calls
# EVERY skill one to learn ("7 lines (7 can learn, 0 can't yet, 0 known),
# filters on/off/off"), stays so for the six seconds watched, and no filter
# rights it. The first list of a session is watched, and where it reads so
# half a second on, "Refresh list" is offered on the window (0.1.890).
REPORT = r'''
TRUE = { { "Growl 1", "used" }, { "Natural Armor 1", "used" }, { "Great Stamina 1", "used" }, { "Claw 2", "used" },
         { "Growl 2", "used" }, { "Natural Armor 2", "available" }, { "Great Stamina 2", "used" } }
ALL = TRUE
FLAG.unavailable = false
function wrong() LIST = {} for _, s in ipairs(TRUE) do LIST[#LIST + 1] = { s[1], "available" } end end
wrong()
local make = relist
function relist() make() TR.PetFilter.updates = TR.PetFilter.updates + 1 end
-- the game's answer to the spell cast again: a right list, announced
function again() NOW = NOW + 2 relist() TR.PetFilters() end
'''
AG = 'TR.PetFilter.Again'
def first(w):
    t = w.eval('first()')
    return t[len(t)] if t is not None and len(t) else None
sets = lambda w: list(w.eval('SETS').values())
count = lambda w, what: w.eval('(MinimalUIDB.petagain or {})[%r] or 0' % what)
tip = lambda w: list(w.eval('GameTooltip.lines').values())

# D1. the record replayed: a list that stays wrong until the spell is cast again
w = world(REPORT)
w.execute('TR.PetFilter.updates = 5')      # (list updates heard before this opening are not this list's)
check("D1: (the stand-in) the first list is the record's: seven lines, every one to learn", w.eval('kinds().available') == 7 and w.eval('#LIST') == 7 and w.eval('FLAG.unavailable') is False)
w.execute('open() play(0.55)')
check('D1: the first reading is on record at once', len(w.eval('first()')) == 1 and first(w).endswith('filters on/off/off'), first(w))
check('D1: for half a second nothing is offered', w.eval('PILLS') == 0 and w.eval(AG + '.on') is False and w.eval('MADE') == 0)
w.execute('play(0.1)')
check('D1: then the pill is on the window', w.eval(AG + '.on') is True and w.eval(AG + '.face ~= nil') and w.eval(AG + '.face.shown') is True
      and w.eval(AG + '.face.parent == ClassTrainerFrame') and w.eval(AG + '.face.label') == 'Refresh list' and w.eval('PILLS') == 1)
check('D1: ... ours, so the skin leaves it, and over the window', w.eval(AG + '.face.__muiOurs') is True and w.eval(AG + '.face.level') == 27)
p = AG + '.face.point'
check('D1: ... at the left, level with the middle of "Filters"', w.eval(p + '[1]') == 'LEFT' and w.eval(p + '[2] == ClassTrainerFrame') and w.eval(p + '[3]') == 'TOPLEFT'
      and w.eval(p + '[4]') == 14 and w.eval(p + '[5]') == -48, (w.eval(p + '[4]'), w.eval(p + '[5]')))
o = AG + '.over'
check('D1: a guarded button lies on it: one, named, a child of the screen', w.eval(o + ' ~= nil') and w.eval(o + '.guarded') is True and w.eval('MADE') == 1
      and w.eval('MeniscusPetListAgain == ' + o) and w.eval(o + '.parent == UIParent') and w.eval(o + '.shown') is True and w.eval(AG + '.up') is True)
check('D1: ... which casts Beast Training on the release', w.eval(o + '.attr.type') == 'spell' and w.eval(o + '.attr.spell') == 'Beast Training'
      and w.eval(o + '.clicks') == 'AnyUp' and w.eval(o + '.attr.useOnKeyDown') is False)
check("D1: ... at the pill's place and of its size, over the lifted window", w.eval(o + '.point[1]') == 'BOTTOMLEFT' and w.eval(o + '.point[2] == UIParent')
      and w.eval(o + '.point[4]') == 114 and w.eval(o + '.point[5]') == 642 and w.eval(o + '.w') == 78 and w.eval(o + '.h') == 20 and w.eval(o + '.strata') == 'DIALOG',
      (w.eval(o + '.point[4]'), w.eval(o + '.point[5]'), w.eval(o + '.w'), w.eval(o + '.h')))
check('D1: no filter is touched, now or later', sets(w) == [], sets(w))
w.execute(o + '.scripts.OnEnter(' + o + ')')
check('D1: the mouse over it: the pill lights and says what a click does', w.eval(AG + '.face.hover') is True and len(tip(w)) == 3
      and tip(w)[0] == 'The first list after logging in' and tip(w)[2] == 'Click to ask for the list again.' and w.eval('TIPFOR == ' + AG + '.face'), tip(w))
w.execute(o + '.scripts.OnLeave(' + o + ')')
check('D1: ... and leaving puts it out', w.eval(AG + '.face.hover') is False and w.eval('GameTooltip.shown') is False)
check('D1: the watch is on record as it goes (a reload before its end loses nothing): one line, so far', len(w.eval('first()')) == 1 and 'at 0.5 s: 7 lines' in first(w)
      and 'a refresh is offered' in first(w) and 'at 1.5 s' not in first(w), first(w))
w.execute('play(10)')
f = first(w)
check('D1: the watch is on record: what the first list read', f is not None and "first list: 7 lines (7 can learn, 0 can't yet, 0 known), filters on/off/off" in f and 'cast twice' not in f, f)
check('D1: ... the first look, with the list updates and announcements heard', "at 0.5 s: 7 lines (7 can learn, 0 can't yet, 0 known), filters on/off/off, 0 list updates, a list announced 0 times" in f, f)
check('D1: ... what was done, said once', f.count('every line reads as one to learn: a refresh is offered') == 1 and 'taken back' not in f and 'switched' not in f, f)
check('D1: ... and the three looks after', f.count('7 lines (7 can learn') == 5 and "at 6 s: 7 lines (7 can learn, 0 can't yet, 0 known), filters on/off/off, 0 list updates" in f
      and 'at 6 s' in f and f.count('announced') == 1, f)
check('D1: still offered when the watch has ended, and counted once', w.eval(AG + '.on') is True and w.eval(AG + '.face.shown') is True and count(w, 'offered') == 1, w.eval('MinimalUIDB.petagain'))
check('D1: the opening has its usual line too, in its own record', len(w.eval('record()')) == 1 and 'can learn shown (7)' in last(w) and len(w.eval('first()')) == 1, last(w))
# the window is moved, or shown at another scale: the button keeps to the pill (the window's own look, ten times a second)
w.execute('ClassTrainerFrame.left = 300 ' + AG + '.Seat()')
check('D1: the window moves: the button follows', w.eval(o + '.point[4]') == 314 and w.eval(o + '.shown') is True, w.eval(o + '.point[4]'))
w.execute(AG + '.face.scale = 0.8 UIParent.scale = 0.64 ' + AG + '.Seat()')
check("D1: in the screen's units where the scales differ", abs(w.eval(o + '.point[4]') - 314 * 1.25) < 1e-6 and abs(w.eval(o + '.point[5]') - 642 * 1.25) < 1e-6
      and abs(w.eval(o + '.w') - 97.5) < 1e-6 and abs(w.eval(o + '.h') - 25) < 1e-6, (w.eval(o + '.point[4]'), w.eval(o + '.w')))
w.execute(AG + '.face.scale = 1 UIParent.scale = 1 ' + AG + '.Seat()')
# the click
w.execute('ANSWER = again click(' + o + ') play(10)')
check('D1: a click casts Beast Training, once', list(w.eval('CASTS').values()) == ['Beast Training'] and count(w, 'clicked') == 1, list(w.eval('CASTS').values()))
check("D1: the game's new list is the true one", w.eval('#LIST') == 1 and w.eval('LIST[1][1]') == 'Natural Armor 2')
check('D1: ... and the pill and its button are gone', w.eval(AG + '.on') is False and w.eval(AG + '.face.shown') is False and w.eval(o + '.shown') is False and w.eval(AG + '.up') is False
      and count(w, 'taken back: the spell was cast again') == 1, w.eval('MinimalUIDB.petagain'))
check('D1: a click where the button was does nothing more', w.eval('click(' + o + ')') is False and len(list(w.eval('CASTS').values())) == 1)
check('D1: the second list has its own line, and no watch of its own', len(w.eval('record()')) == 2 and 'opening 2 of the session' in last(w) and len(w.eval('first()')) == 1, last(w))
w.execute('wrong() open() play(10)')
check('D1: a later list that reads so is not offered again (only the first of a session is)', w.eval(AG + '.on') is False and w.eval(AG + '.face.shown') is False and count(w, 'offered') == 1)
check('D1: how many lists have been seen, for the pet training mark', w.eval('ns.PetListsSeen()') == 3)

# D2. the mark cast twice and the list came right before the first look: nothing is offered
w = world(REPORT + 'C_Timer.After(5.3, function() relist() end)')
w.execute('ns.petTwiceAt = NOW + 4.9 TR.PetFilter.shows = 2 open() play(10)')
f = first(w)
check('D2: right before the first look: no pill, no button, nothing set', w.eval('PILLS') == 0 and w.eval('MADE') == 0 and w.eval(AG + '.on') is False and sets(w) == [] and count(w, 'offered') == 0)
check('D2: the record says the mark had cast twice, and what came of it', f is not None and 'first list, the mark having cast twice: 7 lines' in f
      and "at 0.5 s: 1 lines (1 can learn, 0 can't yet, 0 known), filters on/off/off, 1 list updates, a list announced 2 times" in f and 'offered' not in f, f)
w = world(REPORT)
w.execute('ns.petTwiceAt = NOW - 60 open() play(10)')
check('D2: a twice-cast of a minute ago is not this list', 'cast twice' not in first(w) and 'offered' in first(w), first(w))
w = world(REPORT)
w.execute('ns.petTwiceAt = "soon" open() play(10)')
check('D2: nor is a word that is no time', 'cast twice' not in first(w) and 'offered' in first(w), first(w))

# D3. the list is put right while the pill is up
w = world(REPORT)
w.execute('open() play(1)')
check('D3: (offered)', w.eval(AG + '.on') is True and w.eval(o + '.shown') is True)
w.execute('relist() ' + AG + '.Look()')      # a skill bought: the game makes its list anew and says so (TRAINER_UPDATE)
check('D3: at a list update that rights it the offer goes at once', w.eval(AG + '.on') is False and w.eval(AG + '.face.shown') is False and w.eval(o + '.shown') is False
      and count(w, 'taken back: the list was put right') == 1, w.eval('MinimalUIDB.petagain'))
w.execute('play(10)')
check('D3: ... and is not counted a second time by the watch', count(w, 'taken back: the list was put right') == 1 and 'no longer so' not in first(w), first(w))
w = world(REPORT)
w.execute('open() play(1) ' + AG + '.Look()')
check('D3: a list update that leaves it wrong: the offer stays', w.eval(AG + '.on') is True and w.eval(o + '.shown') is True and count(w, 'taken back: the list was put right') == 0)
w = world(REPORT + 'C_Timer.After(7, function() relist() end)')
w.execute('open() play(10)')
check('D3: put right with nobody saying so: the next look takes the offer back, and the record says when', w.eval(AG + '.on') is False and w.eval(o + '.shown') is False
      and 'a refresh is offered' in first(w) and 'at 3 s: 1 lines' in first(w) and 'no longer so: the offer is taken back' in first(w), first(w))
w = world(REPORT)
w.execute('open() play(1) ANSWER = again click(' + o + ') play(10)')
check('D3: cast again during the watch: the record says so, once', first(w).count('the spell had been cast again by then') == 1 and 'at 3 s: 1 lines' in first(w)
      and 'no longer so' not in first(w), first(w))

# D4. fights: nothing guarded is touched in one
w = world(REPORT)
w.execute('open() play(1) ' + AG + '.Fight(true)')       # heard before the lock
check('D4: a fight begins: the button is put away while it can be, the pill stays', w.eval(o + '.shown') is False and w.eval(AG + '.face.shown') is True and w.eval(AG + '.up') is False)
w.execute('FIGHT = true ClassTrainerFrame.left = 500 for i = 1, 5 do ' + AG + '.Seat() end')
check('D4: in the fight nothing is asked of it', w.eval('BLOCKED') == 0 and w.eval(o + '.shown') is False and w.eval(o + '.point[4]') == 114, w.eval('BLOCKED'))
w.execute(AG + '.face:GetScript("OnEnter")(' + AG + '.face)')
check('D4: the pill then says to cast it yourself', tip(w)[2] == 'Cast Beast Training once more to put it right.', tip(w))
check('D4: a click on the place does nothing', w.eval('click(' + o + ')') is False)
w.execute('FIGHT = false ' + AG + '.Fight(false)')
check("D4: at the fight's end the button is back, where the pill now is", w.eval(o + '.shown') is True and w.eval(o + '.point[4]') == 514 and w.eval(AG + '.up') is True and w.eval('BLOCKED') == 0)
w.execute(AG + '.Fight(true) FIGHT = true ClassTrainerFrame.shown = false ' + AG + '.Withdraw() play(10)')
check('D4: the window closed in a fight: the pill goes, nothing refused', w.eval(AG + '.on') is False and w.eval(AG + '.face.shown') is False and w.eval('BLOCKED') == 0 and w.eval(o + '.shown') is False)
w.execute('FIGHT = false ' + AG + '.Fight(false)')
check('D4: ... and nothing comes back after it', w.eval(o + '.shown') is False and w.eval(AG + '.up') is False)
w = world(REPORT)
w.execute('open() play(1) FIGHT = true ' + AG + '.Fight(true) ' + AG + '.Withdraw()')
check("D4: a fight whose lock is on already: the button can't be put away, and nothing is refused", w.eval('BLOCKED') == 0 and w.eval(o + '.shown') is True and w.eval(AG + '.face.shown') is False)
w.execute('FIGHT = false ' + AG + '.Fight(false)')
check("D4: ... it goes at the fight's end", w.eval(o + '.shown') is False and w.eval('BLOCKED') == 0)
w = world(REPORT)
w.execute('open() play(1) FIGHT = true ClassTrainerFrame.left = 400 ' + AG + '.Seat()')
check('D4: a lock nobody announced (a reload in a fight): the button is left where it is, nothing refused', w.eval('BLOCKED') == 0 and w.eval(o + '.point[4]') == 114 and w.eval(o + '.shown') is True)
w = world(REPORT + 'FIGHT = true')
w.execute('open() play(10)')
check('D4: first seen in a fight: the pill alone, no button made, nothing refused', w.eval(AG + '.face.shown') is True and w.eval('MADE') == 0 and w.eval('BLOCKED') == 0
      and w.eval(AG + '.up') is False and not w.eval(AG + '.failed'))
w.execute('FIGHT = false ' + AG + '.Fight(false)')
check("D4: ... made and put on it at the fight's end", w.eval('MADE') == 1 and w.eval(o + '.shown') is True and w.eval(AG + '.up') is True)

# D5. what can't be had
w = world(REPORT + 'REFUSE = true')
w.execute('open() play(10) for i = 1, 5 do ' + AG + '.Seat() end')
check('D5: the game will not make the button: the pill stays, as words', w.eval(AG + '.face.shown') is True and w.eval(o) is None and w.eval(AG + '.up') is False and w.eval(AG + '.failed') is True)
check('D5: ... said once, not tried at every look', count(w, 'the button could not be made') == 1, w.eval('MinimalUIDB.petagain'))
w.execute(AG + '.face:GetScript("OnEnter")(' + AG + '.face)')
check('D5: ... and the pill says to cast it yourself', tip(w)[2] == 'Cast Beast Training once more to put it right.', tip(w))
w = world(REPORT + 'NOPILL = true')
w.execute('open() play(10) for i = 1, 5 do ' + AG + '.Seat() end')
check('D5: no pill to be had: nothing on the window, no button, said once, the watch written all the same', w.eval(AG + '.face') is None and w.eval('MADE') == 0 and w.eval(AG + '.noFace') is True
      and count(w, 'the pill could not be made') == 1 and 'a refresh is offered' in first(w), w.eval('MinimalUIDB.petagain'))
w = world(REPORT + 'SPELL = nil')
w.execute('open() play(10)')
check('D5: the spell not in your book: the pill, no button', w.eval(AG + '.face.shown') is True and w.eval('MADE') == 0 and w.eval(AG + '.up') is False)
w.execute('SPELL = "Wildtierausbildung" ' + AG + '.Seat()')
check("D5: in the book again: the button, with the game's name for the spell", w.eval(o + '.shown') is True and w.eval(o + '.attr.spell') == 'Wildtierausbildung' and w.eval(AG + '.up') is True)
w = world(REPORT + 'ns.modules = nil')
w.execute('open() play(10)')
check('D5: the pet training mark not loaded: the pill, no button, no error', w.eval(AG + '.face.shown') is True and w.eval('MADE') == 0 and w.eval(AG + '.Spell()') is None)
w = world(REPORT + 'ClassTrainerFrame.FilterDropdown = nil')
w.execute('open() play(10)')
check('D5: a window with no "Filters": the pill at its usual height', w.eval(p + '[5]') == -46, w.eval(p + '[5]'))
w = world(REPORT + 'ClassTrainerFrame.FilterDropdown.top, ClassTrainerFrame.FilterDropdown.bottom = 20, 0')
w.execute('open() play(10)')
check('D5: "Filters" somewhere it can\'t be: the usual height', w.eval(p + '[5]') == -46, w.eval(p + '[5]'))

# the wiring outside the block (the window's look, its going, the events)
check('D: the list updates the game sends are counted where they are heard, and the offer looked at', 'PF.updates = (PF.updates or 0) + 1' in SRC and 'pcall(PF.Again.Look)' in SRC)
check('D: the announcements of a list are counted', 'PF.shows = (PF.shows or 0) + 1' in SRC)
check("D: a fight's start and end are heard", '"PLAYER_REGEN_DISABLED", "PLAYER_REGEN_ENABLED" }) do' in SRC and 'pcall(PF.Again.Fight, e == "PLAYER_REGEN_DISABLED")' in SRC)
check('D: the window gone, the offer goes', 'f:HookScript("OnHide", function() pcall(PF.Again.Withdraw) end)' in SRC)
check("D: the button keeps to the pill at the window's own look", 'if ag and (ag.on or ag.up) then pcall(ag.Seat) end' in SRC)
# (0.1.910: our own window for an NPC's list does set that filter, in the block before; the pet's code is what is meant)
check('D: no filter is switched for the first list any more', 'SetTrainerServiceTypeFilter, "unavailable"' not in SRC[SRC.index('local PF = {'):]
      and 'SetTrainerServiceTypeFilter, "unavailable"' in SRC[:SRC.index('local PF = {')])

# E. what must not be offered
w = world('relist()')
w.execute('open() play(10)')
check('E: a first list of mixed kinds: watched, nothing offered', w.eval('PILLS') == 0 and "first list: 2 lines (1 can learn, 1 can't yet, 0 known), filters on/on/off" in first(w)
      and 'offered' not in first(w) and 'at 6 s: 2 lines' in first(w), first(w))
w = world('ALL = { { "Claw 2", "available" } } relist()')
w.execute('open() play(10)')
check('E: one line, to learn (a true list looks so): nothing offered', w.eval('PILLS') == 0 and 'first list: 1 lines' in first(w) and 'offered' not in first(w), first(w))
w.execute('open() play(10)')
check('E: cast again with nothing offered: no taking back is counted', count(w, 'taken back: the spell was cast again') == 0 and w.eval('MinimalUIDB.petagain') is None, w.eval('MinimalUIDB.petagain'))
check('E: pure', w.eval('TR.PetFilter.Suspect(7, { available = 7 })') is True and w.eval('TR.PetFilter.Suspect(1, { available = 1 })') is False
      and w.eval('TR.PetFilter.Suspect(7, { available = 6 })') is False and w.eval('TR.PetFilter.Suspect(nil, { available = 0 })') is False)
check('E: the looks', list(w.eval('TR.PetFilter.LOOKS').values()) == [0.5, 1.5, 3, 6])
w = world(REPORT + 'TR.pass = false')
w.execute('open() play(10)')
check("E: an NPC's list that reads so: nothing offered, nothing written", w.eval('PILLS') == 0 and w.eval('first()') is None and w.eval('record()') is None)

# F. the window goes, or blinks
w = world(REPORT)
w.execute('open() play(0.3) ClassTrainerFrame.shown = false play(10)')
check('F: closed before the first look: nothing offered, and said', w.eval('PILLS') == 0 and 'the window had gone by 0.5 s' in first(w), first(w))
w = world(REPORT)
w.execute('open() play(1) ClassTrainerFrame.shown = false ' + AG + '.Withdraw() play(10)')     # (the window's OnHide)
check('F: closed after the offer: pill and button go, said, and no further look', w.eval(AG + '.face.shown') is False and w.eval(o + '.shown') is False
      and 'the window had gone by 1.5 s' in first(w) and 'at 3 s' not in first(w), first(w))
w = world(REPORT)
w.execute('open() play(1) ClassTrainerFrame.shown = false ' + AG + '.Seat()')
check('F: the window not up at a look: pill and button put away though the offer stands', w.eval(AG + '.face.shown') is False and w.eval(o + '.shown') is False and w.eval(AG + '.up') is False)
# two casts in one instant may put the window away and bring it back: it is looked for again
w = world(REPORT)
w.execute('ClassTrainerFrame.shown = false open() play(0.2) ClassTrainerFrame.shown = true play(10)')
check('F: the window away at the first look and back a moment later: the opening is still read and watched', w.eval('record()') is not None and len(w.eval('record()')) == 1
      and first(w) is not None and 'a refresh is offered' in first(w), first(w))
w = world(REPORT)
w.execute('ClassTrainerFrame.shown = false open() play(2) ClassTrainerFrame.shown = true play(10)')
check('F: away for good: three looks, then nothing', w.eval('record()') is None and w.eval('first()') is None and w.eval('#TIMERS') == 0)
# the record keeps six
w = world('relist()')
w.execute('for i = 1, 9 do TR.PetFilter.Watch() play(10) end')
check("the watch's record keeps the last six", len(w.eval('first()')) == 6)
w = world('relist() MinimalUIDB.petfirst = { "an old one" }')
w.execute('TR.PetFilter.Watch() play(2) TR.PetFilter.Watch() play(10)')
check('two watches at once: each its own line, the old one kept', len(w.eval('first()')) == 3 and w.eval('first()[1]') == 'an old one' and 'at 6 s' in w.eval('first()[2]') and 'at 6 s' in w.eval('first()[3]'), list(w.eval('first()').values()))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
