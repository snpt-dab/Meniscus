"""A click on the pet training mark opens Beast Training (Extras.lua, "Training points waiting": `EX.PetTrain`).

Asked for 2026-12-07: "can the icon for pet training, open the train pet panel?"

The block is run against a stand-in with a clock, a strip of marks that can move, a fight in which a guarded frame
refuses to be shown, hidden, moved, sized or given an attribute, and the game's own handling of a guarded button's
click: on the release, where the button is shown, its "spell" is cast by name; Beast Training cast with it in your
book shows the trainer window.

    PYTHONPATH=<folder with lupa> python dist/tests/pet_train_click.py [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'Extras.lua'), encoding='utf-8').read()
BLOCK = SRC[SRC.index('-- ── Training points waiting (0.1.757)'):SRC.index('-- ── Breath, fatigue and the like')]

WORLD = r"""
CLASS, FIGHT, CLOCK = "HUNTER", false, 0
NAMES = { [5149] = "Beast Training" }          -- what the game calls a spell number
BOOK = { ["Beast Training"] = 5149 }           -- what is in your book, by name
LEARNED = true
POINTS, LIST = 0, nil
REFUSE = false                                 -- the game will not make a guarded button
MinimalUIDB = {}
BLOCKED, CASTS, MADE, ATTRS = 0, {}, 0, 0
EVENTS, TIMERS, TICKS, LISTENERS = {}, {}, {}, {}
function issecretvalue(v) return type(v) == "table" and rawget(v, "__secret") == true end
local W = {}
W.__index = function(t, k)
  if W[k] then return W[k] end
  return function() end
end
local function guard(self, what)
  if self.guarded and FIGHT then BLOCKED = BLOCKED + 1; error("blocked in a fight: " .. what) end
end
function W.SetAttribute(self, k, v) guard(self, "SetAttribute"); self.attr[k] = v; if k == "spell" then ATTRS = ATTRS + 1 end end
function W.GetAttribute(self, k) return self.attr[k] end
function W.SetScript(self, k, fn) self.scripts[k] = fn; if k == "OnUpdate" then TICKS[#TICKS + 1] = self end end
function W.GetScript(self, k) return self.scripts[k] end
function W.HookScript(self, k, fn) self.hooks[k] = self.hooks[k] or {}; table.insert(self.hooks[k], fn) end
function W.RegisterEvent(self, e) EVENTS[e] = EVENTS[e] or {}; table.insert(EVENTS[e], self); return true end
function W.RegisterUnitEvent(self, e) EVENTS[e] = EVENTS[e] or {}; table.insert(EVENTS[e], self); return true end
function W.RegisterForClicks(self, ...) self.clicks = table.concat({ ... }, ",") end
function W.Show(self) guard(self, "Show"); self.shown = true end
function W.Hide(self)
  guard(self, "Hide")
  local was = self.shown
  self.shown = false
  if was then for _, fn in ipairs(self.hooks.OnHide or {}) do fn(self) end end
end
function W.IsShown(self) return rawget(self, "shown") end
function W.IsVisible(self) return rawget(self, "shown") end
function W.SetSize(self, w, h) guard(self, "SetSize"); self.w, self.h = w, h end
function W.ClearAllPoints(self) guard(self, "ClearAllPoints"); self.point = nil end
function W.SetPoint(self, a, rel, b, x, y) guard(self, "SetPoint"); self.point = { a, rel, b, x, y } end
function W.SetFrameStrata(self, s) guard(self, "SetFrameStrata"); self.strata = s end
function W.SetFrameLevel(self, n) guard(self, "SetFrameLevel"); self.level = n end
function W.GetLeft(self) return rawget(self, "left") end
function W.GetBottom(self) return rawget(self, "bottom") end
function W.GetEffectiveScale(self) return rawget(self, "scale") or 1 end
function W.SetText(self, t) self.lines = { t } end
function W.AddLine(self, t) self.lines[#self.lines + 1] = t end
function W.AddDoubleLine(self, a, b) self.lines[#self.lines + 1] = a .. " " .. b end
function CreateFrame(kind, name, parent, template)
  local guarded = template ~= nil and template:find("Secure", 1, true) ~= nil
  if guarded then
    if FIGHT then BLOCKED = BLOCKED + 1; error("a guarded frame can't be made in a fight") end
    if REFUSE then error("refused") end
    MADE = MADE + 1
  end
  local f = setmetatable({ kind = kind, name = name, parent = parent, guarded = guarded, shown = true, attr = {}, scripts = {}, hooks = {} }, W)
  if name then _G[name] = f end
  return f
end
UIParent = CreateFrame("Frame"); UIParent.scale = 1
GameTooltip = CreateFrame("GameTooltip"); GameTooltip.lines = {}
ClassTrainerFrame = CreateFrame("Frame"); ClassTrainerFrame.shown = false
SEEN = 0
function GetTime() return CLOCK end
function UnitClass() return "x", CLASS end
function InCombatLockdown() return FIGHT end
C_Spell = {
  GetSpellName = function(id) return NAMES[id] end,
  GetSpellInfo = function(name) return BOOK[name] and { spellID = BOOK[name] } or nil end,
}
C_SpellBook = { IsSpellKnown = function(id) return LEARNED end }
C_Timer = {
  After = function(d, fn) TIMERS[#TIMERS + 1] = { at = CLOCK + d, fn = fn } end,
  NewTicker = function() end,
}
function run(seconds)       -- the clock goes on, in tenths: timers due, then every frame's OnUpdate
  for _ = 1, math.floor(seconds * 10 + 0.5) do
    CLOCK = CLOCK + 0.1
    local due = {}
    for i = #TIMERS, 1, -1 do
      if TIMERS[i].at <= CLOCK + 1e-9 then table.insert(due, 1, table.remove(TIMERS, i)) end
    end
    for _, t in ipairs(due) do t.fn() end
    for _, f in ipairs(TICKS) do f.scripts.OnUpdate(f, 0.1) end
  end
end
function fire(e, ...)
  for _, f in ipairs(EVENTS[e] or {}) do if f.scripts.OnEvent then f.scripts.OnEvent(f, e, ...) end end
end
-- The game, at the release of a mouse button over a guarded button.
function click(b)
  if not (b and b.shown) then return false end
  if b.clicks == "AnyUp" and b.attr.useOnKeyDown == false then
    -- (a spell by its name; or a macro's text, a "/cast <name>" a line)
    local casts = {}
    if b.attr.type == "spell" then
      casts[1] = b.attr.spell
    elseif b.attr.type == "macro" and type(b.attr.macrotext) == "string" then
      for line in b.attr.macrotext:gmatch("[^\n]+") do
        local s = line:match("^/cast (.+)$")
        if s then casts[#casts + 1] = s end
      end
    end
    for _, spell in ipairs(casts) do
      CASTS[#CASTS + 1] = tostring(spell)
      -- (the window comes a moment after the cast, not with it)
      if type(spell) == "string" and BOOK[spell] and LEARNED and not FIGHT then
        C_Timer.After(0.4, function() ClassTrainerFrame.shown = true end)
      end
    end
  end
  if b.scripts.PostClick then b.scripts.PostClick(b) end
  return true
end
-- the addon around the block
CHIP = nil
EX = { db = {} }
function EX:Chip(icon)
  local c = CreateFrame("Button")
  c.icon, c.on, c.shown, c.left, c.bottom, c.scale = icon, false, false, 400, 60, 1
  function c:Set(on) self.on = on and true or false; if self.on then self.shown = true else W.Hide(self) end end
  c.scripts.OnEnter = function(self) GameTooltip.lines = {}; if self.tip then self.tip(GameTooltip) end end
  c.scripts.OnLeave = function() GameTooltip.lines = {} end
  CHIP = c
  return c
end
EX.Flash = function() return { Play = function() end } end
ns = {
  Call = function(fn, ...) if type(fn) ~= "function" then return end local function pass(ok, ...) if ok then return ... end end return pass(pcall(fn, ...)) end,
  PetTrainable = function() return POINTS, LIST end,
  PetListsSeen = function() return SEEN end,      -- (Trainer.lua: pet lists opened this session)
  OnPetTrainList = function(fn) LISTENERS[#LISTENERS + 1] = fn end,
}
function points(n)     -- the pet has n points and a skill they would buy (or none)
  POINTS, LIST = n, n > 0 and { { n = "Growl 2", c = 5 } } or nil
  fire("UNIT_PET_TRAINING_POINTS")
  run(1)
end
function said(what) return (MinimalUIDB.pettrainclick or {})[what] or 0 end
function tipEnd() CHIP.scripts.OnEnter(CHIP); return GameTooltip.lines[#GameTooltip.lines] end
"""

def world(extra=''):
    rt = L.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(WORLD)
    if extra:
        rt.execute(extra)
    rt.execute('local EX, call = EX, ns.Call\nlocal MEDIA = "Media/"\n'
               'local function secret(v) return issecretvalue and issecretvalue(v) end\n'
               'local function num(v) return type(v) == "number" and not secret(v) end\n'
               + BLOCK + '\nbuildPetTrainMark()\nPT_ = EX.PetTrain\n')
    return rt

n, fails = [0], []
def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' | got ' + repr(got)))

# ── 1. The mark comes up, and with it the button ─────────────────────────────
rt = world(); ev = rt.eval; ex = rt.execute
ex('run(2)')
check('1a no points: no button asked to do anything', ev('PT_.over == nil or not PT_.over.shown') and ev('#CASTS') == 0)
check('1b and the tooltip tells you to cast it yourself', ev('tipEnd()') == 'Cast Beast Training to teach your pet.', ev('tipEnd()'))
ex('points(10)')
o = 'PT_.over'
check('1c points to spend: the mark is up and a guarded button lies on it', ev('CHIP.on') and ev(o + ' ~= nil') and ev(o + '.shown') is True and ev(o + '.guarded') is True)
check('1d named, one made, child of the screen (not of the mark)', ev('MeniscusPetTrainMark == PT_.over') and ev('MADE') == 1 and ev(o + '.parent == UIParent'))
check('1e it casts a spell on the release, whatever the key-down setting', ev(o + '.attr.type') == 'spell' and ev(o + '.clicks') == 'AnyUp'
      and ev(o + '.attr.useOnKeyDown') is False, (ev(o + '.attr.type'), ev(o + '.clicks'), ev(o + '.attr.useOnKeyDown')))
check('1f the spell is Beast Training, by name', ev(o + '.attr.spell') == 'Beast Training', ev(o + '.attr.spell'))
check("1g at the mark's place and of its size", ev(o + '.point[1]') == 'BOTTOMLEFT' and ev(o + '.point[2] == UIParent') and ev(o + '.point[4]') == 400
      and ev(o + '.point[5]') == 60 and ev(o + '.w') == 22 and ev(o + '.h') == 22, (ev(o + '.point[4]'), ev(o + '.point[5]'), ev(o + '.w')))
check('1h under our windows, as the talent mark', ev(o + '.strata') == 'LOW' and ev(o + '.level') == 40)
check('1i the tooltip now says what a click does', ev('tipEnd()') == 'Click to open Beast Training.', ev('tipEnd()'))
check('1j the points and the skill are still in it', 'training points to spend' in ev('GameTooltip.lines[1]') and ev('GameTooltip.lines[2]') == 'Growl 2 5 TP')
ex('GameTooltip.lines = {}; PT_.over.scripts.OnEnter(PT_.over)')
check("1k the mouse over the button shows the mark's tooltip", ev('#GameTooltip.lines') == 3 and ev('GameTooltip.lines[3]') == 'Click to open Beast Training.')
ex('PT_.over.scripts.OnLeave(PT_.over)')
check('1l and leaving takes it away', ev('#GameTooltip.lines') == 0)

# ── 2. The click ─────────────────────────────────────────────────────────────
ex('click(PT_.over)')
check('2a0 the window is not there in the same breath', ev('ClassTrainerFrame.shown') is False)
ex('run(0.5)')
check('2a a click casts Beast Training and the training window comes up', ev('#CASTS') == 1 and ev('CASTS[1]') == 'Beast Training' and ev('ClassTrainerFrame.shown') is True)
check('2b counted', ev('said("clicked")') == 1)
ex('run(2)')
check('2c and what came of it, a moment later', ev('said("after a click: the training window was up")') == 1 and ev('said("after a click: no training window a moment later")') == 0,
      ev('MinimalUIDB.pettrainclick'))
ex('ClassTrainerFrame.shown = false; BOOK = {}; click(PT_.over); run(2); BOOK = { ["Beast Training"] = 5149 }')
check('2d a click that opened nothing is on record as that', ev('said("after a click: no training window a moment later")') == 1 and ev('said("clicked")') == 2)
check('2e the spell was handed over once, not at every look', ev('ATTRS') == 1, ev('ATTRS'))

# ── 3. It follows the mark ───────────────────────────────────────────────────
ex('run(1); CHIP.left = 426; run(1)')
check('3a the mark moves along the strip: the button follows', ev(o + '.point[4]') == 426 and ev(o + '.shown') is True, ev(o + '.point[4]'))
ex('CHIP.scale = 0.8; UIParent.scale = 0.64; run(1)')
check("3b in the screen's units where the scales differ", abs(ev(o + '.point[4]') - 426 * 1.25) < 1e-6 and abs(ev(o + '.point[5]') - 75) < 1e-6
      and abs(ev(o + '.w') - 27.5) < 1e-6, (ev(o + '.point[4]'), ev(o + '.w')))
ex('CHIP.scale = 1; UIParent.scale = 1; points(0)')
check('3c the points spent: the mark goes and the button with it, at once', ev('CHIP.on') is False and ev(o + '.shown') is False)
check('3d a click there does nothing', ev('click(PT_.over)') is False and ev('#CASTS') == 2)
ex('points(4)')
check('3e points again: back', ev(o + '.shown') is True and ev('MADE') == 1)
ex('CHIP:Set(false)')
check('3e1 the mark put away: the button goes in the same breath, before any look', ev(o + '.shown') is False)
ex('CHIP:Set(true); run(1)')
check('3e2 and comes back with it', ev(o + '.shown') is True)
ex('CHIP.left, CHIP.bottom = nil, nil; run(1)')
check('3f a mark with no place: put away', ev(o + '.shown') is False)
ex('CHIP.left, CHIP.bottom = 400, 60; run(1)')
check('3g placed again', ev(o + '.shown') is True and ev(o + '.point[4]') == 400)

# ── 4. In a fight ────────────────────────────────────────────────────────────
ex('FIGHT = true; CHIP.left = 452; run(2)')
check('4a the mark moves in a fight: the button is left alone, nothing refused', ev('BLOCKED') == 0 and ev(o + '.point[4]') == 400 and ev(o + '.shown') is True, ev('BLOCKED'))
ex('POINTS, LIST = 0, nil; CHIP:Set(false); run(2)')
check('4b the mark goes in a fight: still nothing refused', ev('BLOCKED') == 0 and ev(o + '.shown') is True, ev('BLOCKED'))
ex('FIGHT = false; fire("PLAYER_REGEN_ENABLED")')
check("4c put right at the fight's end, at once", ev(o + '.shown') is False and ev('BLOCKED') == 0)
ex('points(3); FIGHT = true; BOOK = {}; run(2)')
check('4d nothing is looked up or changed in a fight', ev(o + '.shown') is True and ev(o + '.attr.spell') == 'Beast Training' and ev('BLOCKED') == 0)
ex('CHIP.left = 470')
check('4e asked directly in a fight: it answers that the button is up, and touches nothing', ev('PT_.Seat(CHIP, PT_.over)') is True and ev(o + '.point[4]') == 452 and ev('BLOCKED') == 0,
      (ev(o + '.point[4]'), ev('BLOCKED')))
check('4f and no button is made in a fight', ev('PT_.Clicker(UIParent)') is None and ev('BLOCKED') == 0 and ev('MADE') == 1, (ev('BLOCKED'), ev('MADE')))
ex('CHIP.left = 400; FIGHT = false; BOOK = { ["Beast Training"] = 5149 }; run(1)')

# ── 5. What there is to cast ─────────────────────────────────────────────────
ex('before = said("no click: no spell named Beast Training in your book"); BOOK = {}; run(3)')
check('5a not in your book: no button, and said once for the three seconds it lasted', ev(o + '.shown') is False
      and ev('said("no click: no spell named Beast Training in your book") - before') == 1,
      ev('MinimalUIDB.pettrainclick'))
check('5b the tooltip is the old one then', ev('tipEnd()') == 'Cast Beast Training to teach your pet.')
ex('BOOK = { ["Beast Training"] = 5149 }; LEARNED = false; run(3)')
check('5c in the book but not learned: no button, said once', ev(o + '.shown') is False and ev('said("no click: Beast Training is not learned")') == 1)
ex('LEARNED = true; run(1)')
check('5d learned: the button is back', ev(o + '.shown') is True)
ex('NAMES[5149] = "Wildtierausbildung"; BOOK = { ["Wildtierausbildung"] = 5149 }; run(1)')
check("5e the game's own name for it is what is cast", ev(o + '.attr.spell') == 'Wildtierausbildung' and ev(o + '.shown') is True and ev('ATTRS') == 2, ev(o + '.attr.spell'))
ex('ClassTrainerFrame.shown = false; click(PT_.over); run(0.5)')
check('5f and a click casts that', ev('CASTS[#CASTS]') == 'Wildtierausbildung' and ev('ClassTrainerFrame.shown') is True)
ex('NAMES[5149] = nil; BOOK = { ["Beast Training"] = 77 }; run(1)')
check('5g no name from the game: the English one, whatever its number in your book', ev(o + '.attr.spell') == 'Beast Training' and ev(o + '.shown') is True)
ex('NAMES[5149] = { __secret = true }; run(1)')
check('5h a hidden name is no name', ev(o + '.attr.spell') == 'Beast Training' and ev(o + '.shown') is True)
ex('NAMES[5149] = ""; run(1)')
check('5i nor an empty one', ev(o + '.attr.spell') == 'Beast Training' and ev(o + '.shown') is True)
check('5j the spell to cast, asked directly', ev('(PT_.Spell())') == 'Beast Training')
ex('C_SpellBook = nil; IsSpellKnown = function() return false end')
check('5k the older way of asking what is learned', ev('(PT_.Spell())') is None and ev('select(2, PT_.Spell())') == 'Beast Training is not learned')
ex('IsSpellKnown = nil')
check('5l no way to ask: taken as learned', ev('(PT_.Spell())') == 'Beast Training')

# ── 6. Begun in a fight, refused, another class ──────────────────────────────
rt = world('FIGHT = true'); ev = rt.eval; ex = rt.execute
ex('POINTS, LIST = 5, { { n = "Growl 2", c = 5 } }; CHIP:Set(true); run(3)')
check('6a begun in a fight: no button made, nothing refused, not given up', ev('PT_.over') is None and ev('MADE') == 0 and ev('BLOCKED') == 0 and not ev('PT_.failed'))
check('6b the tooltip does not promise a click', ev('tipEnd()') == 'Cast Beast Training to teach your pet.')
ex('FIGHT = false; fire("PLAYER_REGEN_ENABLED")')
check("6c made and put on the mark at the fight's end", ev('PT_.over ~= nil') and ev('PT_.over.shown') is True and ev('MADE') == 1 and ev('PT_.over.attr.spell') == 'Beast Training')

rt = world('REFUSE = true'); ev = rt.eval; ex = rt.execute
ex('points(5); run(5)')
check('6d the game will not make the button: the mark still shows', ev('CHIP.on') is True and ev('PT_.over') is None)
check('6e said once, and not tried again at every look', ev('said("no click: the button could not be made")') == 1 and ev('PT_.failed') is True, ev('MinimalUIDB.pettrainclick'))
check('6f the tooltip does not promise a click', ev('tipEnd()') == 'Cast Beast Training to teach your pet.')

rt = world('CLASS = "MAGE"'); ev = rt.eval; ex = rt.execute
ex('run(3)')
check('6g another class: no mark, no button', ev('CHIP') is None and ev('PT_.over') is None and ev('MADE') == 0)

# ── 7. The first click of a login casts twice (0.1.890) ──────────────────────
# On record: the first list of a login is wrong and only the spell cast again rights it.
TWO = '/cast Beast Training\n/cast Beast Training'
rt = world(); ev = rt.eval; ex = rt.execute
ex('fire("PLAYER_ENTERING_WORLD", true, false); run(6); points(10)')
check('7a a session begun with a login, no list seen yet: the button is a macro of two casts', ev('PT_.Twice()') is True and ev(o + '.attr.type') == 'macro'
      and ev(o + '.attr.macrotext') == TWO, (ev(o + '.attr.type'), ev(o + '.attr.macrotext')))
check('7b on the release still, and shown', ev(o + '.clicks') == 'AnyUp' and ev(o + '.attr.useOnKeyDown') is False and ev(o + '.shown') is True)
ex('run(3)')
check('7c it stays so until clicked', ev(o + '.attr.type') == 'macro')
ex('click(PT_.over)')
check('7d the click casts Beast Training twice', ev('#CASTS') == 2 and ev('CASTS[1]') == 'Beast Training' and ev('CASTS[2]') == 'Beast Training', ev('#CASTS'))
check('7e counted, and the time kept for the list\'s watch', ev('said("the first click of a login: cast twice")') == 1 and ev('said("clicked")') == 1 and ev('ns.petTwiceAt == CLOCK'))
check('7f from that click on it is one cast again, at once', ev('PT_.Twice()') is False and ev(o + '.attr.type') == 'spell' and ev(o + '.attr.spell') == 'Beast Training')
ex('run(1); click(PT_.over); run(1)')
check('7g the next click casts once', ev('#CASTS') == 3 and ev('said("the first click of a login: cast twice")') == 1)
ex('run(2)')
check('7h the window came up', ev('ClassTrainerFrame.shown') is True and ev('said("after a click: the training window was up")') == 2, ev('MinimalUIDB.pettrainclick'))

rt = world(); ev = rt.eval; ex = rt.execute
ex('fire("PLAYER_ENTERING_WORLD", false, true); run(6); points(10)')
check('7i a session begun with a reload: one cast', ev('PT_.Twice()') is False and ev(o + '.attr.type') == 'spell')
ex('fire("PLAYER_ENTERING_WORLD", true, false); run(6)')
check('7j whatever a later entering of the world says', ev('PT_.Twice()') is False and ev(o + '.attr.type') == 'spell')

rt = world(); ev = rt.eval; ex = rt.execute
ex('points(10)')
check('7k no word about how the session began: one cast', ev('PT_.Twice()') is False and ev(o + '.attr.type') == 'spell')

rt = world(); ev = rt.eval; ex = rt.execute
ex('fire("PLAYER_ENTERING_WORLD", true, false); run(6); points(10); fire("PLAYER_ENTERING_WORLD", false, false); run(6)')
check('7l a login, then a change of zone: still two casts', ev('PT_.Twice()') is True and ev(o + '.attr.type') == 'macro')
ex('SEEN = 1; run(1)')
check("7m a pet's list seen meanwhile (cast from the book): one cast from the next look", ev('PT_.Twice()') is False and ev(o + '.attr.type') == 'spell')
ex('click(PT_.over)')
check('7n and a click casts once, with no word of twice', ev('#CASTS') == 1 and ev('said("the first click of a login: cast twice")') == 0 and ev('ns.petTwiceAt') is None)

rt = world(); ev = rt.eval; ex = rt.execute
ex('fire("PLAYER_ENTERING_WORLD", true, false); run(6); points(10); FIGHT = true; click(PT_.over); run(2)')
check('7o clicked in a fight: two casts, and the button is left as it is, nothing refused', ev('#CASTS') == 2 and ev(o + '.attr.type') == 'macro' and ev('BLOCKED') == 0 and ev('PT_.twiced') is True)
ex('FIGHT = false; fire("PLAYER_REGEN_ENABLED")')
check("7p one cast again at the fight's end", ev(o + '.attr.type') == 'spell' and ev('BLOCKED') == 0)

rt = world('NAMES[5149] = "Wildtierausbildung"; BOOK = { ["Wildtierausbildung"] = 5149 }'); ev = rt.eval; ex = rt.execute
ex('fire("PLAYER_ENTERING_WORLD", true, false); run(6); points(10)')
check("7q the two casts are by the game's own name for the spell", ev(o + '.attr.macrotext') == '/cast Wildtierausbildung\n/cast Wildtierausbildung', ev(o + '.attr.macrotext'))
ex('ns.PetListsSeen = function() error("x") end')
check('7r the count of lists can\'t be asked: taken as none seen', ev('PT_.Twice()') is True)
ex('ns.PetListsSeen = nil')
check('7s nor is there anyone to ask (the trainer module off): the same', ev('PT_.Twice()') is True)
check('7t the macro, asked directly', ev('PT_.Macro("Bite")') == '/cast Bite\n/cast Bite')

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
