"""The figure trial (/men figtrial), tried outside the game.

The player (0.1.813): "ok, but we're sure that there's no gender
identifier?" The sex is on file; what was never found is a way to draw a
dressed figure of it. The trial window draws one of your other characters
four ways and writes down what the game answered. What the game really
answers can only be seen in the game; this runs Inspect.lua's block
"Figure trial" against stand-in figures to see that it gets through every
answer the game could give without an error, picks the right character,
and that its record says plainly which way brought the right body.

    PYTHONPATH=<folder with lupa> python dist/tests/figure_trial.py [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Inspect.lua'), encoding='utf-8').read()
BLOCK = SRC[SRC.index('-- ── Figure trial (0.1.814)'):SRC.index('local function close()')]
fails, n = [], [0]
def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL', what, extra)

WORLD = r"""
HIDDEN = {}
function secret(v) return v == HIDDEN end
function plain(v) return type(v) == "number" end
function has(o, m) return o ~= nil and type(o[m]) == "function" end
HELD = { [18] = 101, [16] = 102, [17] = 103 }
HAND = { [16] = "MAINHANDSLOT", [17] = "SECONDARYHANDSLOT" }
TAKEN = 0
RACE_BODY = { [1] = { 49, 50 }, [3] = { 53, 54 } }
DIM, MEDIA, T = { 1, 1, 1 }, "", { border = { 1, 1, 1 } }
MinimalUIDB = {}
UISpecialFrames = {}
PRINTED = {}
-- what the game is set to answer
MISSING = {}                       -- calls this game has not
BODYFILE = { [54] = 950080, [53] = 878772, [900] = 950080 }   -- body number -> model file
RACEFILE = { [3] = 878772 }        -- your figure handed a race: that race in YOUR sex
GLUE = "error"                     -- "error", "no", or a list of model files by place
WORN = {}
local ACT = {
  ClearModel = function(self) self.file = nil end,
  SetModelByFileID = function(self, f) self.file = f return true end,
  SetModelByCreatureDisplayID = function(self, id, custom) self.file = BODYFILE[id] self.custom = custom return BODYFILE[id] ~= nil end,
  SetModelByUnit = function(self, unit, a, b, c, d, e, race) self.file = RACEFILE[race] return true end,
  SetPlayerModelFromGlues = function(self, idx)
    if GLUE == "error" then error("not on the login screens") end
    if GLUE == "no" then return false end
    local f = GLUE[(idx or 0) + 1]
    if not f then return false end
    self.file = f
    return true
  end,
  GetModelFileID = function(self) return self.file end,
  IsLoaded = function(self) return self.file ~= nil and self.file > 0 end,
  TryOn = function(self, link) WORN[#WORN + 1] = link return 0 end,
}
local DO = {
  Show = function(self) self.shown = true end,
  Hide = function(self) self.shown = false end,
  SetShown = function(self, v) self.shown = v and true or false end,
  IsShown = function(self) return self.shown end,
  SetText = function(self, v) self.text = v end,
  SetSubtitle = function(self, v) self.sub = v end,
  GetPlayerActor = function(self) self.actor = self.actor or stub(true) return self.actor end,
}
function stub(actor)
  local o = { shown = false }
  setmetatable(o, { __index = function(_, k)
    if type(k) ~= "string" or not k:find("^%u") or MISSING[k] then return nil end
    if actor and ACT[k] then return ACT[k] end
    if DO[k] then return DO[k] end
    if k:find("^Create") then return function() return stub() end end
    return function() end
  end })
  return o
end
SCENES = {}
function CreateFrame(kind) local f = stub() if kind == "ModelScene" then SCENES[#SCENES + 1] = f end return f end
UIParent = stub()
TEXTS = {}
function text() local t = stub() TEXTS[#TEXTS + 1] = t return t end
ME = { c = "MAGE", l = 12, ri = 1, sx = 2, mf = 1011653, g = { [5] = "robe" } }
ROSTER = {
  { who = "Me", me = true, ch = ME },
  { who = "Bea", ch = { c = "PALADIN", l = 13, ri = 1, sx = 2, mf = 1011653, r = "Human", g = { [5] = "plate" } } },
  { who = "Dot", ch = { c = "WARLOCK", l = 9, ri = 3, sx = 3, mf = 950080, r = "Dwarf",
                        g = { [16] = "staff", [5] = "robe", [1] = "hat", [18] = "wand" } } },
  { who = "New", ch = { c = "ROGUE", l = 1, ri = 3, sx = 3 } },
}
SHELL = stub()
ns = { version = "test", SHELL_H = 92, commands = {}, Alts = { Roster = function() return ROSTER end },
       RoundedRect = function() end, Pill = function(parent, label, fn) local p = stub() p.click = fn PILL = p return p end }
function ns:CreateShell() return SHELL end
function ns:Print(s) PRINTED[#PRINTED + 1] = s end
I = {}
TIMERS = {}
C_Timer = { After = function(d, fn) TIMERS[#TIMERS + 1] = fn end }
function runTimers()
  for round = 1, 40 do
    local t = TIMERS
    TIMERS = {}
    for _, fn in ipairs(t) do fn() end
  end
end
C_Item = { RequestLoadItemDataByID = function() end }
function UnitClass() return "Mage", "MAGE" end
function UnitRace() return "Human", "Human", 1 end
function UnitSex() return 2 end
function UnitLevel() return 12 end
function date() return "12-02 15:00" end
function line() local l = MinimalUIDB.figtrial return l and l[#l] or "" end
function part(key)
  for p in (line() .. " | "):gmatch("(.-) | ") do
    if p:find("^" .. key .. ": ") then return p end
  end
  return ""
end
function go(step) I.FigureTrial(step) runTimers() end
"""

def world(setup=''):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(WORLD)
    lua.execute(setup)
    lua.globals().CODE = BLOCK
    lua.execute('assert(loadstring(CODE, "Inspect.lua"))()')
    return lua

# the game as it is thought most likely to be: the login-list call refuses
lua = world()
lua.execute('ns.commands.figtrial() runTimers()')
check('it runs to the end with no error', lua.eval('MinimalUIDB.figtrialerr') is None, lua.eval('MinimalUIDB.figtrialerr'))
check('one of the other sex is shown first, whatever its level', 'Dot' in str(lua.eval('SHELL.sub')), lua.eval('SHELL.sub'))
check('the record tells whose it is by class and level, never by name',
      'theirs: WARLOCK 9, race 3 sex 3, body file 950080, 4 pieces' in lua.eval('line()') and 'Dot' not in lua.eval('line()'), lua.eval('line()'))
check('... and yours', 'yours: MAGE 12, race 1 sex 2, body file 1011653' in lua.eval('line()'), lua.eval('line()'))
check('the body file given to the scene\'s figure: its own body, said so', 'file 950080 = its own' in lua.eval('part("file")'), lua.eval('part("file")'))
check('... and the gear was put on it', 'try-on 0 x4' in lua.eval('part("file")'), lua.eval('part("file")'))
check('the body number is the classic table\'s where nothing better is had, and the record says it is a guess',
      'body number 54 (the classic table, a guess; race table: not in this game)' in lua.eval('line()'), lua.eval('line()'))
check('... given with the player\'s looks switched ON', lua.eval('SCENES[2].actor.custom') is True)
check('the way in use is told to bring another body (the race in your sex)', 'file 878772, not its own' in lua.eval('part("race")'), lua.eval('part("race")'))
check('a refusal of the login-list call is written down as one', 'refused' in lua.eval('part("glue")') and 'not on the login screens' in lua.eval('part("glue")'),
      lua.eval('part("glue")'))
check('held things go on last, the hands after the wand', lua.eval('table.concat(WORN, " ", #WORN - 3)') == 'hat robe wand staff',
      lua.eval('table.concat(WORN, " ", #WORN - 3)'))
lua.execute('PILL.click() runTimers()')
check('"Next character" goes on to the next with gear on record', 'Bea' in str(lua.eval('SHELL.sub')), lua.eval('SHELL.sub'))
check('... where your own body is told as yours', 'file 1011653 = its own' in lua.eval('part("file")'))
lua.execute('PILL.click() runTimers()')
check('... and round again; one with no gear on record is never shown', 'Dot' in str(lua.eval('SHELL.sub')), lua.eval('SHELL.sub'))
check('each run is a line of its own', lua.eval('#MinimalUIDB.figtrial') == 3)
lua.execute('for i = 1, 9 do go(false) end')
check('... the last eight are kept', lua.eval('#MinimalUIDB.figtrial') == 8)

# the login list answers: the place with the character's own body is found
lua = world('GLUE = { 1011653, 878772, 950080, 1011653 }')
lua.execute('go()')
check('the login list answering: places are walked to the one with its own body',
      'place 2 yes, file 950080 = its own' in lua.eval('part("glue")') and 'place 3' not in lua.eval('part("glue")'), lua.eval('part("glue")'))
lua = world('GLUE = { 1011653, 1011653 }')
lua.execute('go()')
check('... none of them its own: said so, and the walk ends where the list does',
      'place 1 yes' in lua.eval('part("glue")') and 'place 2 no' in lua.eval('part("glue")') and 'place 5' not in lua.eval('part("glue")'), lua.eval('part("glue")'))
lua = world('GLUE = "no"')
lua.execute('go()')
check('... the game saying no: three askings and no more', lua.eval('part("glue")').split('; ')[-1].count(' no') == 3, lua.eval('part("glue")'))

# the game's own race table has the numbers
lua = world('C_AlliedRaces = { GetRaceInfoByID = function(r) return { maleModelID = 899, femaleModelID = 900 } end }')
lua.execute('go()')
check('the game\'s own race table is asked before the classic one, by the character\'s sex',
      'body number 900 (the game\'s race table; race table: male 899, female 900)' in lua.eval('line()'), lua.eval('line()'))
check('... and its body told right', 'number 900: the game said yes; file 950080 = its own' in lua.eval('part("custom")'), lua.eval('part("custom")'))
lua = world('ROSTER[3].ch.di = 53')
lua.execute('go()')
check('a measured body number goes before both', 'body number 53 (measured' in lua.eval('line()'), lua.eval('line()'))

# calls this game has not, and nothing to show
lua = world('MISSING = { SetModelByFileID = true, SetPlayerModelFromGlues = true, GetModelFileID = true, TryOn = true }')
lua.execute('go()')
check('calls the game has not are named as that, with no error',
      lua.eval('MinimalUIDB.figtrialerr') is None and 'no such call' in lua.eval('part("file")') and 'no such call' in lua.eval('part("glue")').lower(),
      (lua.eval('MinimalUIDB.figtrialerr'), lua.eval('part("file")'), lua.eval('part("glue")')))
check('... a model whose file can\'t be read is told as a model all the same', 'a model, file unread' in lua.eval('part("custom")'), lua.eval('part("custom")'))
check('... and a figure that takes no gear', 'the figure takes no gear' in lua.eval('part("custom")'), lua.eval('part("custom")'))
lua = world('ROSTER = { ROSTER[1], ROSTER[4] }')
lua.execute('go()')
check('nobody else with gear on record: a line in chat, no window', lua.eval('#PRINTED') == 1 and lua.eval('MinimalUIDB.figtrial') is None)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
