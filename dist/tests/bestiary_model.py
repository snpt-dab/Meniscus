"""The bestiary page's picture (Bestiary.lua, `MD` = `B.Model`), tried outside the game.

Reported 2026-12-07: "pages in the bestiary only load the unit model after i
click it a second time. after that it seems to stay forever".

No creature's look is on file, so a page asks the game by the creature's
number. WHY the first asking came to nothing is not known, so the block is
read out of Bestiary.lua as it is and run against stand-in games:
  A. a game where all is well;
  B. a model frame that takes no asking while it is not shown (the game's own
     code shows the frame first);
  C. a creature the client learns of only some time after it is first asked;
  D. a creature that never comes;
  and games whose model frame says less about itself.

    PYTHONPATH=<folder with lupa> python dist/tests/bestiary_model.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Bestiary.lua'), encoding='utf-8').read()
a = SRC.index('local MD = { WAITS')
b = SRC.index('    m:SetShown(shown)\n', a) + len('    m:SetShown(shown)\n')
BLOCK = SRC[a:b] + 'end\nSHOW, MDX = showModel, MD\nfunction formNow() return formAt end\n'

WORLD = r'''
NOW, TIMERS, KNOWN, WINDOW_UP = 100, {}, {}, true
function GetTime() return NOW end
function later(d, fn) TIMERS[#TIMERS + 1] = { at = NOW + d, fn = fn } end
C_Timer = { After = later }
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
GAME = {}
function model()
    local m = { up = false, asks = {}, scripts = {}, facing = 0.52 }
    function m:Show() self.up = true end
    function m:Hide() self.up = false end
    function m:SetShown(on) self.up = on and true or false end
    function m:IsShown() return self.up end
    function m:IsVisible() return self.up and WINDOW_UP end
    function m:SetScript(k, f) self.scripts[k] = f end
    function m:ClearModel() self.drawn = nil; if not GAME.clearKeeps then self.file = nil end end
    function m:SetFacing(f) self.faced = f end
    if not GAME.nofile then function m:GetModelFileID() if GAME.hiddenFile then return SECRET end return self.file or 0 end end
    local function ask(self, kind, what)
        local key = kind .. ":" .. tostring(what)
        self.asks[#self.asks + 1] = key .. (self.up and "" or " (hidden)")
        if GAME.needsShown and not self.up then return end
        if GAME.learn then
            KNOWN[key] = KNOWN[key] or (NOW + GAME.learn)
            if NOW < KNOWN[key] - 1e-9 then return end
        end
        if GAME.never then return end
        self.drawn = key
        self.file = 5000 + #self.asks
        if not GAME.silent and self.scripts.OnModelLoaded then
            later(0.02, function() if self.drawn == key then self.scripts.OnModelLoaded(self) end end)
        end
    end
    if not GAME.noCreature then function m:SetCreature(id) ask(self, "creature", id) end end
    function m:SetDisplayInfo(d) ask(self, "display", d) end
    function m:SetUnit(u) ask(self, "unit", u) end
    return m
end
SECRET = setmetatable({}, { __lt = function() error("a hidden number was compared") end, __le = function() error("a hidden number was compared") end })
function notes()
    local out = {}
    for k, v in pairs(MinimalUIDB.bestmodel or {}) do out[#out + 1] = k .. " x" .. v end
    table.sort(out)
    return table.concat(out, "; ")
end
function asks() return table.concat(WIN.model.asks, ", ") end
'''

PRE = r'''
local B = {}
WIN = { model = model() }
local win = WIN
LOOKS, TARGET = {}, nil
local formAt = 1
local function looksOf(id) return LOOKS[id] or {} end
local function npcID() return TARGET end
'''


def world(game='', after=''):
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(WORLD)
    rt.execute('GAME = { ' + game + ' }')
    rt.execute(PRE + BLOCK + after)
    rt.execute('WIN.model:SetScript("OnModelLoaded", MDX.Loaded)')
    return rt


n, fails = [0], []
def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' | got ' + repr(got)))

# ── 0. the page ────────────────────────────────────────────────────────────
check('0 the page\'s model frame says when a model has arrived, and a game without that word leaves the window standing',
      'pcall(m.SetScript, m, "OnModelLoaded", MD.Loaded)' in SRC)
check('0 the page asks through the one way', SRC.count('pcall(m.SetCreature, m, id)') == 0 and SRC.count('shown = MD.Show(m, how, arg)') == 1)

# ── A. all is well ─────────────────────────────────────────────────────────
rt = world()
ev = rt.eval
check('A before anything: the frame is not shown', ev('WIN.model.up') is False)
rt.execute('SHOW(7) play(10)')
check('A one asking, by the creature\'s number, of a frame ALREADY shown', ev('asks()') == 'creature:7', ev('asks()'))
check('A ... drawn, shown, turned as the page turns it', ev('WIN.model.drawn') == 'creature:7' and ev('WIN.model.up') is True and ev('WIN.model.faced') == 0.52)
check('A ... and on record', ev('notes()') == 'drawn at the first asking, by creature (known by its own word) x1', ev('notes()'))
rt.execute('WIN.model.facing = 1.2 SHOW(8) play(10)')
check('A another creature: one asking more, the turn you gave it kept', ev('asks()') == 'creature:7, creature:8' and ev('WIN.model.faced') == 1.2, ev('asks()'))
rt.execute('SHOW(nil) play(10)')
check('A nothing picked: no frame, nothing asked', ev('WIN.model.up') is False and ev('asks()') == 'creature:7, creature:8')
rt.execute('SHOW(-3)')
check('A a number that is no creature\'s: no frame', ev('WIN.model.up') is False and ev('#WIN.model.asks') == 2)

# ── A2. which way it is asked ──────────────────────────────────────────────
rt = world()
ev = rt.eval
rt.execute('LOOKS[7] = { 301, 302 } SHOW(7) play(5)')
check('A2 a look on file: by the look, the first form', ev('asks()') == 'display:301' and ev('formNow()') == 1, ev('asks()'))
rt.execute('SHOW(7, 2) play(5)')
check('A2 a form picked: that look', ev('WIN.model.asks[2]') == 'display:302' and ev('formNow()') == 2)
rt.execute('TARGET = 7 SHOW(7) play(5)')
check('A2 the one you have targeted: the unit itself', ev('WIN.model.asks[3]') == 'unit:target' and ev('formNow()') == 0)
rt.execute('SHOW(7, 1) play(5)')
check('A2 ... but a form picked wins', ev('WIN.model.asks[4]') == 'display:301' and ev('formNow()') == 1)
rt.execute('TARGET = 9 SHOW(8) play(5)')
check('A2 no look, another one targeted: by the number, the form left as it was', ev('WIN.model.asks[5]') == 'creature:8' and ev('formNow()') == 1)
check('A2 pure', ev('MDX.Which(nil, nil, {}, nil, WIN.model)') is None and ev('(MDX.Which(5, 3, { 1, 2 }, nil, WIN.model))') == 'display'
      and ev('(select(2, MDX.Which(5, 3, { 1, 2 }, nil, WIN.model)))') == 1 and ev('MDX.Which(0, nil, {}, nil, WIN.model)') is None)

# ── B. a frame that takes no asking while it is not shown ──────────────────
rt = world('needsShown = true')
ev = rt.eval
rt.execute('SHOW(7) play(0.01)')
check('B the first click draws it (the frame is shown before it is asked)', ev('WIN.model.drawn') == 'creature:7' and ev('asks()') == 'creature:7', ev('asks()'))
rt.execute('play(10)')
check('B ... with one asking in all', ev('#WIN.model.asks') == 1 and ev('notes()').startswith('drawn at the first asking'), ev('notes()'))

# ── C. a creature the client learns of only after it is asked ──────────────
rt = world('learn = 0.3')
ev = rt.eval
rt.execute('SHOW(7) play(0.1)')
check('C at first nothing (the report\'s first click)', ev('WIN.model.drawn') is None and ev('#WIN.model.asks') == 1)
rt.execute('play(0.1)')
check('C asked again a moment later, still too soon', ev('WIN.model.drawn') is None and ev('#WIN.model.asks') == 2)
rt.execute('play(0.4)')
check('C ... and again: drawn, with no second click', ev('WIN.model.drawn') == 'creature:7' and ev('#WIN.model.asks') == 3, ev('asks()'))
rt.execute('play(10)')
check('C then left alone', ev('#WIN.model.asks') == 3 and ev('notes()') == 'drawn at asking 3, by creature (known by its own word) x1', ev('notes()'))
rt.execute('SHOW(7) play(10)')
check('C the same page later: at once, one asking', ev('#WIN.model.asks') == 4 and ev('WIN.model.drawn') == 'creature:7')
rt = world('learn = 0.05')
ev = rt.eval
rt.execute('SHOW(7) play(10)')
check('C a quicker answer: the second asking has it', ev('#WIN.model.asks') == 2 and ev('notes()').startswith('drawn at asking 2'), ev('notes()'))
rt = world('learn = 1.2')
ev = rt.eval
rt.execute('SHOW(7) play(10)')
check('C a slow one: the fourth and last asking has it', ev('#WIN.model.asks') == 4 and ev('WIN.model.drawn') == 'creature:7' and ev('notes()').startswith('drawn at asking 4'), (ev('asks()'), ev('notes()')))

# ── D. one that never comes ────────────────────────────────────────────────
rt = world('never = true')
ev = rt.eval
rt.execute('SHOW(7) play(60)')
check('D four askings and no more', ev('#WIN.model.asks') == 4, ev('asks()'))
check('D ... said on record', ev('notes()') == 'not drawn after 4 askings, by creature x1', ev('notes()'))
check('D ... over three and a half seconds', ev('MDX.WAITS[1] + MDX.WAITS[2] + MDX.WAITS[3] + MDX.WAITS[4]') == 3.55)

# ── E. the page changes, or goes, while it waits ───────────────────────────
rt = world('never = true')
ev = rt.eval
rt.execute('SHOW(7) play(0.1) SHOW(8) play(60)')
check('E another creature picked: the first is asked no more', ev('asks()') == 'creature:7, creature:8, creature:8, creature:8, creature:8', ev('asks()'))
rt = world('never = true')
ev = rt.eval
rt.execute('SHOW(7) play(0.1) SHOW(nil) play(60)')
check('E nothing picked: asked no more', ev('asks()') == 'creature:7' and ev('WIN.model.up') is False, ev('asks()'))
rt = world('never = true')
ev = rt.eval
rt.execute('SHOW(7) play(0.1) WINDOW_UP = false play(60)')
check('E the window closed: asked no more', ev('asks()') == 'creature:7', ev('asks()'))
rt = world('never = true, noCreature = true')
ev = rt.eval
rt.execute('LOOKS[7] = { 301 } SHOW(7) play(0.1) SHOW(8) play(60)')
check('E a creature the frame can\'t be asked for: no frame, and the one before is asked no more',
      ev('asks()') == 'display:301' and ev('WIN.model.up') is False, ev('asks()'))

# ── F. a frame that says less about itself ─────────────────────────────────
rt = world('silent = true')
ev = rt.eval
rt.execute('SHOW(7) play(10)')
check('F no word of its own: known by the file it names', ev('#WIN.model.asks') == 1 and ev('notes()') == 'drawn at the first asking, by creature (known by its file) x1', ev('notes()'))
rt = world('silent = true, learn = 0.3')
ev = rt.eval
rt.execute('SHOW(7) play(10)')
check('F ... and a late creature is still asked for until it names one', ev('#WIN.model.asks') == 3 and ev('WIN.model.drawn') == 'creature:7', ev('asks()'))
rt = world('silent = true, nofile = true')
ev = rt.eval
rt.execute('SHOW(7) play(60)')
check('F neither word nor file: asked four times, never more, and drawn', ev('#WIN.model.asks') == 4 and ev('WIN.model.drawn') == 'creature:7', ev('asks()'))
rt = world('silent = true, hiddenFile = true', 'issecretvalue = function(v) return v == SECRET end local t = type type = function(v) if v == SECRET then return "number" end return t(v) end')
ev = rt.eval
rt.execute('SHOW(7) play(60)')
# (as in the game, a hidden number says it is a number and raises when compared)
check('F a hidden file number is not compared', ev('#WIN.model.asks') == 4 and ev('WIN.model.drawn') == 'creature:7', ev('asks()'))
rt = world('clearKeeps = true, learn = 0.3')
ev = rt.eval
rt.execute('SHOW(7) play(10) SHOW(8) play(0.2)')
check('F a cleared frame that still names the last file: that file is not taken for the new creature', ev('WIN.model.drawn') is None and ev('#WIN.model.asks') == 5, ev('asks()'))
rt.execute('play(10)')
check('F ... which is asked for until it comes, and it is said on record', ev('WIN.model.drawn') == 'creature:8' and 'a cleared frame still names a file x1' in ev('notes()'), ev('notes()'))
rt = world()
ev = rt.eval
rt.execute('SHOW(7) play(10) GAME.never = true SHOW(8) play(60)')
check('F the creature before is taken down while the next is awaited', ev('WIN.model.drawn') is None, ev('WIN.model.drawn'))
check('F an earlier creature\'s word does not count for the next', ev('#WIN.model.asks') == 5 and 'not drawn after 4 askings, by creature x1' in ev('notes()'), (ev('asks()'), ev('notes()')))
rt = world('', 'C_Timer = nil')
ev = rt.eval
rt.execute('SHOW(7)')
check('F a game without timers: asked once, shown', ev('asks()') == 'creature:7' and ev('WIN.model.up') is True)
rt = world('', 'MinimalUIDB = nil')
ev = rt.eval
rt.execute('SHOW(7) play(10)')
check('F nothing to write the record in: no fault', ev('WIN.model.drawn') == 'creature:7')

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
