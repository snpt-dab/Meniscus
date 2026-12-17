"""The game's own spells window is never shown or hidden by the addon (0.1.824).

Reported 2026-12-02: "interface action failed because of an addon error":
StanceBar:SetPointBase() refused in a fight, eleven times in a session.
The game's spells window (talents, and its own spellbook) places the action
bars again as it opens and closes; shown or hidden by addon code, that
placing runs as the addon and marks the bars for the rest of the session
(Spellbook.lua, "left to the game").

The spellbook's hooks, its key, the micro menu's button, the Talents
buttons and the talent mark are run against a stand-in that writes down
every showing or hiding of the game's window and WHO did it (the game, or
addon code: anything run from a hook or a script of ours). In the new way
the addon's count must be nothing, whatever is clicked; in the old way
(/men spellswin old) the same steps do show and hide it, which is the bug.

    PYTHONPATH=<pylib> python dist/tests/spells_window.py [addon folder]
"""
import io, os, re, sys
from lupa import lua51 as L

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
ADDON = sys.argv[1] if len(sys.argv) > 1 else HERE
def src(name):
    p = os.path.join(ADDON, name)
    if not os.path.exists(p): p = os.path.join(HERE, name)
    return io.open(p, encoding='utf-8').read()
BOOK, EXTRAS, CORE, WINDOWS = src('Spellbook.lua'), src('Extras.lua'), src('Core.lua'), src('Windows.lua')
def cut(s, a, b, after=0):
    i = s.index(a)
    return s[i:s.index(b, i + after)]
HELP = cut(BOOK, "-- ── The game's own spells window is left to the game (0.1.824)", '\nend\n', BOOK.index('function ns.TalentsClicker') - BOOK.index("-- ── The game's own spells window is left to the game (0.1.824)")) + '\nend\n'
FLOW = cut(BOOK, 'local function binding()', '-- ── Click casting: a binding follows the rank you train')
PILL = cut(BOOK, '        local over = ns.TalentsClicker("MeniscusTalentsPill", tal, "the pill")', '        anchor = tal')
MARK = cut(EXTRAS, 'local function buildTalentMark()', '-- ── Training points waiting')
CMD = cut(BOOK, 'ns.commands.spellswin = function(rest)', '\nend\n') + '\nend\n'
SNAP = cut(CORE, '-- WHO PLACES THE BARS AS OURS (0.1.824', "-- WHAT OF THE GAME'S CARRIES OUR MARK (0.1.788")

n, fails = [0], []
def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' ' + str(got)))

HEAD = r'''
BY, FIGHT, CALLS, PRINTED, TIMERS, FRAMES, ERRORS = "addon", false, {}, {}, {}, {}, {}
local function noop() end
local function asAddon(f) return function(...) local was = BY BY = "addon" f(...) BY = was end end
function widget(parent, kind, name)
  local w = { parent = parent, kind = kind, name = name, shown = true, scripts = {}, attr = {}, w = 0, h = 0, points = {}, scale = 1 }
  local function fire(self, s) if self.scripts[s] then self.scripts[s](self) end end
  function w:Show() local was = self.shown self.shown = true if not was then fire(self, "OnShow") end end
  function w:Hide() local was = self.shown self.shown = false if was then fire(self, "OnHide") end end
  function w:SetShown(s) if s then self:Show() else self:Hide() end end
  function w:IsShown() return self.shown end
  function w:IsVisible() local f = self while f do if not f.shown then return false end f = f.parent end return true end
  function w:SetScript(s, f) self.scripts[s] = f end
  function w:GetScript(s) return self.scripts[s] end
  -- (a hook of ours on a frame runs as addon code, whoever called the script)
  function w:HookScript(s, f)
    local old, hook = self.scripts[s], asAddon(f)
    self.scripts[s] = old and function(...) old(...) hook(...) end or hook
  end
  function w:SetAttribute(k, v) self.attr[k] = v end
  function w:GetAttribute(k) return self.attr[k] end
  function w:RegisterForClicks(...) self.clicks = { ... } end
  function w:SetSize(a, b) self.w, self.h = a, b end
  function w:ClearAllPoints() self.points = {} end
  function w:SetPoint(p, a, b, c, d) self.points[#self.points + 1] = { p = p, rel = a, rp = b, x = c, y = d } end
  function w:SetAllPoints(o) self.over = o or self.parent end
  function w:GetLeft() return self.left end
  function w:GetBottom() return self.bottom end
  function w:GetEffectiveScale() return self.scale end
  function w:GetFrameLevel() return self.level or 1 end
  function w:SetFrameLevel(l) self.level = l end
  function w:GetFrameStrata() return self.strata or "MEDIUM" end
  function w:SetFrameStrata(s) self.strata = s end
  function w:Click() if self.scripts.OnClick then self.scripts.OnClick(self, "LeftButton", false) end end
  return setmetatable(w, { __index = function(_, k) if type(k) == "string" and k:match("^%u") then return noop end end })
end
function RawCreateFrame(kind, name, parent, template)
  local w = widget(parent, kind, name)
  w.template = template
  FRAMES[#FRAMES + 1] = w
  if name then _G[name] = w end
  return w
end
CreateFrame = RawCreateFrame
UIParent = widget()
function InCombatLockdown() return FIGHT end
function UnitAffectingCombat() return FIGHT end
function UnitLevel() return 20 end
function GetTime() return 100 end
function date() return "12:00:00" end
function debugstack() return "the calls that led here" end
function hooksecurefunc(t, name, f)
  local orig, hook = t[name], asAddon(f)
  t[name] = function(...) orig(...) hook(...) end
end
C_Timer = { After = function(_, f) TIMERS[#TIMERS + 1] = f end, NewTicker = function() end }
function runTimers() local q = TIMERS TIMERS = {} for _, f in ipairs(q) do f() end end
function GetBindingKey() return "P" end
function ClearOverrideBindings() end
function SetOverrideBindingClick() end
function SecureHandlerSetFrameRef() end
UIErrorsFrame = widget()
GameTooltip = widget()

-- The game's spells window, and everything that shows or hides it: each
-- such call is written down with who made it.
PlayerSpellsFrame = widget(UIParent, "Frame", "PlayerSpellsFrame")
PlayerSpellsFrame.shown = false
PlayerSpellsFrame.SpellBookFrame = widget(PlayerSpellsFrame)
local function said(what) CALLS[#CALLS + 1] = BY .. ":" .. what end
function HideUIPanel(f) if f == PlayerSpellsFrame then said("hide") end f:Hide() end
function ShowUIPanel(f) if f == PlayerSpellsFrame then said("show") end f:Show() end
local function toggle(what) return function()
  said(PlayerSpellsFrame.shown and "hide" or "show")
  PlayerSpellsFrame:SetShown(not PlayerSpellsFrame.shown)
end end
PlayerSpellsUtil = { ToggleSpellBookFrame = toggle(), ToggleClassTalentFrame = toggle(),
  OpenToSpellBookTab = function() said("show") PlayerSpellsFrame:Show() end,
  OpenToSpellBookTabAtSpell = function() said("show") PlayerSpellsFrame:Show() end }
ToggleTalentFrame = PlayerSpellsUtil.ToggleClassTalentFrame
SpellbookMicroButton = widget(UIParent, "Button", "SpellbookMicroButton")
SpellbookMicroButton.scripts.OnClick = function() PlayerSpellsUtil.ToggleSpellBookFrame() end
TalentMicroButton = widget(UIParent, "Button", "TalentMicroButton")
TalentMicroButton.scripts.OnClick = function() PlayerSpellsUtil.ToggleClassTalentFrame() end
ClickBindingFrame = widget(UIParent, "Frame", "ClickBindingFrame")
ClickBindingFrame.shown = false
-- (what the game does runs as the game; hooks of ours inside it as addon code)
function game(f, ...) local was = BY BY = "game" f(...) BY = was end
-- A real click on a secure button of ours: its PreClick and PostClick are
-- ours, the click it passes on is the game's.
function secureClick(b)
  if b.scripts.PreClick then b.scripts.PreClick(b) end
  if b.attr.type == "click" and b.attr.clickbutton then game(function() b.attr.clickbutton:Click() end) end
  if b.scripts.PostClick then b.scripts.PostClick(b) end
end
function byAddon() local out = {} for _, c in ipairs(CALLS) do if c:sub(1, 6) == "addon:" then out[#out + 1] = c end end return out end

MinimalUIDB = {}
OPENS, CLOSES, TOGGLES = 0, 0, 0
win = widget(UIParent)
win.shown = false
S = { db = {} }
function S:Open() OPENS = OPENS + 1 win.shown = true return true end
function S:Close() CLOSES = CLOSES + 1 win.shown = false end
function S:Toggle() TOGGLES = TOGGLES + 1 win.shown = not win.shown end
ns = { modules = { Spellbook = S }, commands = {}, CreateFrame = RawCreateFrame, version = "test" }
function ns:Print(s) PRINTED[#PRINTED + 1] = s end
function num(v) return type(v) == "number" end
call = function(f, ...) return f(...) end
'''

def world(saved=''):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(HEAD)
    if saved: lua.execute(saved)
    lua.execute(HELP + FLOW + CMD + r'''
    hookUtil() hookFrame() hookMicro() hookBinding() buildToggle()
    KEY = MinimalUISpellbookToggle
    function pressKey() KEY.scripts.OnClick(KEY, "LeftButton", false) end
    -- the Talents pill of our own window, as build() makes it
    tal = widget(win, "Button")
    tal.scripts.OnClick = function() S.bypass = true S:Close() PlayerSpellsUtil.ToggleClassTalentFrame() end
    do
    ''' + PILL + r'''
    end
    PILLOVER = S.talentsOver
    ''')
    return lua

# ── the new way: nothing of ours shows or hides the game's window ─────────
lua = world()
ours = lambda: list(lua.eval('byAddon()').values())
check('the hooks and the key are set up', lua.eval('KEY ~= nil and S.microOver ~= nil and PILLOVER ~= nil') is True)

# the Talents pill
check('the Talents pill is covered by a secure button that clicks the game\'s talents button',
      lua.eval('PILLOVER.template') == 'SecureActionButtonTemplate' and lua.eval('PILLOVER.attr.type') == 'click'
      and lua.eval('PILLOVER.attr.clickbutton == TalentMicroButton') and lua.eval('PILLOVER.over == tal') and lua.eval('PILLOVER.parent == tal')
      and lua.eval('PILLOVER.shown') is True)
check('... on release, whatever the game\'s own setting says', lua.eval('PILLOVER.attr.useOnKeyDown') is False and list(lua.eval('PILLOVER.clicks').values()) == ['AnyUp'],
      lua.eval('PILLOVER.attr.useOnKeyDown'))
lua.execute('win.shown = true secureClick(PILLOVER)')
check('a click on Talents: the game opens its window itself', lua.eval('PlayerSpellsFrame.shown') is True and list(lua.eval('CALLS').values()) == ['game:show'], list(lua.eval('CALLS').values()))
check('... and our book steps aside', lua.eval('win.shown') is False and lua.eval('CLOSES') == 1)
lua.execute('runTimers()')
check('... the game\'s window stays up afterwards', lua.eval('PlayerSpellsFrame.shown') is True and ours() == [], ours())

# the key, with the game's window up
lua.execute('pressKey()')
check('the spellbook key with the game\'s window up: our book, the game\'s window untouched',
      lua.eval('TOGGLES') == 1 and lua.eval('PlayerSpellsFrame.shown') is True and ours() == [], ours())
lua.execute('pressKey() secureClick(PILLOVER) runTimers()')
check('Talents again closes it, by the game', lua.eval('PlayerSpellsFrame.shown') is False and ours() == [], list(lua.eval('CALLS').values()))

# the micro menu's spellbook button
check('a frame of ours lies over the micro menu\'s spellbook button', lua.eval('S.microOver.over == SpellbookMicroButton') and lua.eval('S.microOver.shown') is True
      and lua.eval('S.microOver.template') is None and lua.eval('S.microOver.level') > lua.eval('SpellbookMicroButton:GetFrameLevel()'))
lua.execute('T0 = TOGGLES S.microOver.scripts.OnClick(S.microOver)')
check('a click there toggles OUR book; the game\'s is not opened', lua.eval('TOGGLES - T0') == 1 and lua.eval('PlayerSpellsFrame.shown') is False and ours() == [])
lua.execute('FIGHT = true T0 = TOGGLES PRINTED = {} S.microOver.scripts.OnClick(S.microOver) FIGHT = false')
check('... in a fight it says the key does it, and toggles nothing', lua.eval('TOGGLES - T0') == 0 and lua.eval('#PRINTED') == 1)
lua.execute('SpellbookMicroButton:Hide()')
check('the micro menu hidden: our frame goes with it', lua.eval('S.microOver.shown') is False)
lua.execute('SpellbookMicroButton:Show()')
check('... and comes back with it', lua.eval('S.microOver.shown') is True)

# the game opening its own book (a path of its own: the button under ours, a link, an alert)
lua.execute('CALLS = {} O0, C0 = OPENS, CLOSES win.shown = false game(function() SpellbookMicroButton:Click() end) runTimers()')
check('the game opens its own book: it stays open and ours stays shut',
      lua.eval('PlayerSpellsFrame.shown') is True and lua.eval('OPENS - O0') == 0 and ours() == [], (ours(), lua.eval('OPENS - O0')))
lua.execute('game(function() SpellbookMicroButton:Click() end) runTimers()')
check('the game closes it again: ours does not pop up in its place', lua.eval('PlayerSpellsFrame.shown') is False and lua.eval('OPENS - O0') == 0 and lua.eval('win.shown') is False and ours() == [])
lua.execute('game(PlayerSpellsUtil.OpenToSpellBookTab) runTimers()')
check('the game opens its book at a spell: left to the game', lua.eval('PlayerSpellsFrame.shown') is True and lua.eval('OPENS - O0') == 0 and ours() == [])
lua.execute('game(function() HideUIPanel(PlayerSpellsFrame) end)')

# setting up Click Casting
lua.execute('CALLS = {} PRINTED = {} win.shown = true game(function() ClickBindingFrame:Show() end) runTimers()')
check('the Click Casting window opens: the game\'s book is not opened from here, a line says how', ours() == [] and lua.eval('#PRINTED') >= 1, (ours(), lua.eval('#PRINTED')))
check('... our frame over the micro menu\'s button steps aside', lua.eval('S.microOver.shown') is False)
lua.execute('T0 = TOGGLES PRINTED = {} pressKey()')
check('... the key says where the game\'s book is, and opens nothing', lua.eval('TOGGLES - T0') == 0 and ours() == [] and lua.eval('#PRINTED') == 1)
lua.execute('game(function() ClickBindingFrame:Hide() end)')
check('the Click Casting window closes: our frame is back over the button', lua.eval('S.microOver.shown') is True)

# the talent mark
lua.execute(r'''
EX, MEDIA, CHIP = {}, "M/", nil
function EX:Chip() CHIP = widget(UIParent, "Button") CHIP.on = false CHIP.shown = false
  function CHIP:Set(on) self.on = on self:SetShown(on) end
  CHIP.scripts.OnEnter = function() ENTERED = (ENTERED or 0) + 1 end
  return CHIP end
function EX.Flash() return { Play = function() end } end
function unspentTalents() return 1, "test" end
''' + MARK + r'''
buildTalentMark()
OVER = MeniscusTalentsMark
function tick() for _, f in ipairs(FRAMES) do if f.parent == CHIP and f.scripts.OnUpdate then f.scripts.OnUpdate(f, 0.6) end end end
''')
check('the talent mark has its secure button', lua.eval('OVER ~= nil and OVER.attr.type') == 'click' and lua.eval('OVER.attr.clickbutton == TalentMicroButton')
      and lua.eval('OVER.parent == UIParent') and lua.eval('OVER.shown') is False)
lua.execute('CHIP.left, CHIP.bottom, CHIP.scale = 400, 120, 0.8 UIParent.scale = 0.64 CHIP:Set(true) tick()')
p = lua.eval('OVER.points[1]')
check('with a point waiting it lies on the mark', lua.eval('OVER.shown') is True and p is not None and abs(p.x - 400 * 1.25) < 0.01 and abs(p.y - 120 * 1.25) < 0.01
      and abs(lua.eval('OVER.w') - 22 * 1.25) < 0.01, (p and p.x, p and p.y, lua.eval('OVER.w')))
lua.execute('CHIP.left = 426 tick()')
check('the mark moves along its row: so does the button', abs(lua.eval('OVER.points[1].x') - 426 * 1.25) < 0.01 and lua.eval('#OVER.points') == 1)
lua.execute('FIGHT = true CHIP.left = 452 tick()')
check('in a fight it is left where it is', abs(lua.eval('OVER.points[1].x') - 426 * 1.25) < 0.01)
lua.execute('FIGHT = false CALLS = {} secureClick(OVER)')
check('a click on the mark: the game opens its talents itself', lua.eval('PlayerSpellsFrame.shown') is True and list(lua.eval('CALLS').values()) == ['game:show'], list(lua.eval('CALLS').values()))
lua.execute('CHIP.scripts.OnClick = function(self) if self.click then self.click() end end CHIP.scripts.OnClick(CHIP)')
check('the mark\'s own click does nothing in the new way', ours() == [], ours())
lua.execute('OVER.scripts.OnEnter(OVER)')
check('the mark\'s tooltip still shows under the button', lua.eval('ENTERED') == 1)
lua.execute('CHIP:Set(false)')
check('the point spent: the button goes with the mark', lua.eval('OVER.shown') is False)
lua.execute('game(function() HideUIPanel(PlayerSpellsFrame) end)')

# the count kept
notes = dict(lua.eval('MinimalUIDB.spellswin').items())
check('what happened is counted', notes.get("talents: the game's own button (pill)") == 2 and notes.get("talents: the game's own button (mark)") == 1
      and notes.get("the micro menu's button: our book") == 1 and notes.get("the game's own book: left to the game", 0) >= 3, notes)
check('over everything above, the addon never showed or hid the game\'s window', not any(c.startswith('addon:') for c in lua.eval('CALLS').values()))

# /men spellswin
lua.execute('PRINTED = {} ns.commands.spellswin("old")')
check('/men spellswin old: the secure buttons and our frame step aside, and it says so', lua.eval('MinimalUIDB.spellswinOld') is True and lua.eval('PILLOVER.shown') is False
      and lua.eval('S.microOver.shown') is False and 'as before 0.1.824' in lua.eval('PRINTED[1]'), lua.eval('PRINTED[1]'))
lua.execute('PRINTED = {} ns.commands.spellswin("new")')
check('/men spellswin new: back', lua.eval('MinimalUIDB.spellswinOld') is None and lua.eval('PILLOVER.shown') is True and lua.eval('S.microOver.shown') is True
      and 'left to the game' in lua.eval('PRINTED[1]'))

# ── the old way does what the new one must not (so the test can tell) ─────
lua = world(saved='MinimalUIDB.spellswinOld = true')
ours = lambda: list(lua.eval('byAddon()').values())
check('old way: no cover on the pill, none on the micro button', lua.eval('PILLOVER.shown') is False and lua.eval('S.microOver.shown') is False)
lua.execute('tal.scripts.OnClick(tal)')
check('old way: Talents is opened by addon code', ours() == ['addon:show'], ours())
lua.execute('CALLS = {} pressKey()')
check('old way: the key hides the game\'s window from addon code', 'addon:hide' in ours(), ours())
lua.execute('CALLS = {} game(function() SpellbookMicroButton:Click() end) runTimers()')
check('old way: the game\'s book, opened by the game, is hidden by addon code', 'addon:hide' in ours() and lua.eval('PlayerSpellsFrame.shown') is False, ours())

# ── without the game's talents button there is no secure button ───────────
lua = world(saved='TalentMicroButton = nil')
check('no talents button in the game: no cover, the pill\'s own click is what is left', lua.eval('PILLOVER == nil') is True)
lua = world(saved='FIGHT = true')
check('made in a fight: no secure button (it can\'t be)', lua.eval('PILLOVER == nil') is True)

# ── the docks ─────────────────────────────────────────────────────────────
m = re.search(r'local function close\(f\)\n    local name = hooked\[f\]\n    if KEEP\[name\] and not \(MinimalUIDB and MinimalUIDB\.spellswinOld == true\) then return false end', WINDOWS)
check('the window docks never close the game\'s spells window', m is not None and re.search(r'local KEEP = \{ PlayerSpellsFrame = true \}', WINDOWS) is not None)

# ── who places the bars as ours (the record) ──────────────────────────────
lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(HEAD)
lua.execute(r'''
MARKED = {}
function issecurevariable(t, k) return not MARKED[(t.name or "?") .. "." .. k], "Meniscus" end
for _, nm in ipairs({ "MainActionBar", "MultiBarBottomLeft", "MultiBarBottomRight", "StanceBar", "PetActionBar" }) do widget(nil, "Frame", nm) _G[nm] = FRAMES[#FRAMES] or widget(nil, "Frame", nm) _G[nm].name = nm end
StanceBar = widget(nil, "Frame", "StanceBar") MultiBarBottomLeft = widget(nil, "Frame", "MultiBarBottomLeft")
EditModeManagerFrame = { UpdateBottomActionBarPositions = function() PLACED = (PLACED or 0) + 1 end }
MinimalUIDB.barsnap = { passes = 7, marked = 2, prev = { passes = 1 } }
''' + SNAP + r'''
for _, f in ipairs(FRAMES) do if f.scripts.OnEvent then f.scripts.OnEvent(f, "PLAYER_LOGIN") end end
function place(n) for _ = 1, n or 1 do EditModeManagerFrame.UpdateBottomActionBarPositions(EditModeManagerFrame) end end
R = MinimalUIDB.barsnap
''')
check('a fresh record each session, the one before kept once', lua.eval('R.passes') == 0 and lua.eval('R.prev.passes') == 7 and lua.eval('R.prev.prev') is None)
lua.execute('place(3)')
check('clean placings are counted and nothing more', lua.eval('R.passes') == 3 and lua.eval('R.marked') == 0 and lua.eval('next(R.seen)') is None and lua.eval('PLACED') == 3)
lua.execute('MARKED["StanceBar.snappedToFrame"] = true FIGHT = true place(2) FIGHT = false')
seen = lua.eval('R.seen["StanceBar.snappedToFrame"]')
check('a bar carrying an addon\'s mark after a placing is written down once, with the calls that led there',
      lua.eval('R.marked') == 2 and seen is not None and seen['pass'] == 4 and seen.fight is True and seen.stack == 'the calls that led here', lua.eval('R.marked'))
lua.execute('MARKED["MultiBarBottomLeft.showAllButtons"] = true place(1)')
check('another finding gets its own line', lua.eval('R.seen["MultiBarBottomLeft.showAllButtons, StanceBar.snappedToFrame"]') is not None, [k for k in lua.eval('R.seen').keys()])
lua.execute('place(400)')
check('it stops making words after two hundred', lua.eval('R.marked') == 200 and lua.eval('R.passes') == 406, (lua.eval('R.marked'), lua.eval('R.passes')))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
