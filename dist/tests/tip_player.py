"""Another player's tooltip, with pictures for words (Tooltip.lua `compactPlayer`).

Reported 2026-12-02 with a screenshot: "not all opposing players seem to be
generating our icon-based tooltip". The one in the picture read
    <name> / <guild> / Level ?? Orc (Player) / Hunter / Horde / PvP
untouched. The level line was looked for by the NUMBER the game's UnitLevel
gives; the tooltip's own text is written by the game's engine and says "??"
for a player far above you. Whether UnitLevel says a number below zero
there (as it does for a boss) or the real level is not known for this game,
so the line is now found either way and the level shown is what the game
wrote. `MinimalUIDB.playertip` counts which it was.

    PYTHONPATH=<pylib> python dist/tests/tip_player.py [addon folder]
"""
import io, os, sys
from lupa import lua51 as L

ADDON = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SRC = io.open(os.path.join(ADDON, 'Tooltip.lua'), encoding='utf-8').read()
BLOCK = SRC[SRC.index('local function atlasOK(name)'):SRC.index('local function onUnit(tip)')]

n, fails = [0], []
def check(what, ok, got=None):
    n[0] += 1
    if not ok:
        fails.append(what)
        print('FAIL ' + what + ('' if got is None else ' ' + str(got)))

HEAD = r'''
local function noop() end
function widget(parent)
  local w = { parent = parent, shown = false }
  function w:Show() self.shown = true end
  function w:Hide() self.shown = false end
  function w:SetText(t) self.text = t end
  function w:GetText() return self.text end
  function w:SetTextColor(r, g, b) self.color = { r, g, b } end
  function w:CreateTexture() return widget(self) end
  function w:CreateFontString() return widget(self) end
  function w:GetFrameLevel() return 1 end
  function w:HookScript() end
  function w:HasScript() return false end
  function w:GetUnboundedStringWidth() return 80 end
  function w:SetMinimumWidth(x) self.minW = x end
  return setmetatable(w, { __index = function(_, k) if type(k) == "string" and k:match("^%u") then return noop end end })
end
function CreateFrame(kind, name, parent) return widget(parent) end
T = { border = { 0.2, 0.2, 0.2 }, text = { 0.9, 0.9, 0.9 } }
TT = { db = {} }
ns = {}
function ns:SetFont() end
SECRET = {}
function issecretvalue(v) return v == SECRET end
RAID_CLASS_COLORS = { HUNTER = { r = 0.67, g = 0.83, b = 0.45 }, ROGUE = { r = 1, g = 0.96, b = 0.41 } }
MinimalUIDB = {}
U = {}
function UnitIsPlayer() return U.player end
function UnitLevel() return U.level end
function UnitClass() return U.class, U.classToken end
function UnitRace() return U.race, U.raceToken end
function UnitFactionGroup() return U.faction, U.faction end
function UnitSex() return 2 end
function GetCreatureDifficultyColor(l) return { r = 0.1, g = 0.9, b = 0.1 } end
tip = widget()
LINES = 0
function tip:NumLines() return LINES end
function set(u, lines)
  U = u
  for i = 1, 12 do
    local fs = _G["GameTooltipTextLeft" .. i]
    if not fs then fs = widget() _G["GameTooltipTextLeft" .. i] = fs end
    fs.text, fs.shown = lines[i], lines[i] ~= nil
  end
  LINES = #lines
  if tip.__muiLevel then tip.__muiLevel.text.text = nil end
end
function line(i) return _G["GameTooltipTextLeft" .. i].text end
function shown(i) return _G["GameTooltipTextLeft" .. i].shown end
function orb() local o = tip.__muiLevel return o and o.shown and o.text.text or nil end
function orbRed() local c = tip.__muiLevel.text.color return c[1] > 0.8 and c[2] < 0.4 end
function diag(k) return MinimalUIDB.playertip and MinimalUIDB.playertip[k] or 0 end
'''
lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(HEAD)
lua.execute(BLOCK + '\nfunction go() return pcall(compactPlayer, tip, "mouseover") end')

ROGUE = '{ player = true, level = %s, class = "Rogue", classToken = "ROGUE", race = "Dwarf", raceToken = "Dwarf", faction = "Alliance" }'
HUNTER = '{ player = true, level = %s, class = "Hunter", classToken = "HUNTER", race = "Orc", raceToken = "Orc", faction = "Horde" }'
def emblems(i):
    t = lua.eval('line(%d)' % i)
    return isinstance(t, str) and 'micro_race_' in t and 'micro_class_' in t

# 1. the usual case: a level the game says and writes
lua.execute('set(' + ROGUE % '22' + ', { "A Name", "A Guild", "Level 22 Dwarf (Player)", "Rogue", "Alliance" }) OK, ERR = go()')
check('usual: no error', lua.eval('OK') is True, lua.eval('tostring(ERR)'))
check('usual: the level line becomes the row of emblems', emblems(3), lua.eval('line(3)'))
check('usual: the level stands in the bubble', lua.eval('orb()') == '22', lua.eval('orb()'))
check('usual: the class and faction lines go', lua.eval('shown(4)') is False and lua.eval('shown(5)') is False)
check('usual: name and guild stay', lua.eval('line(1)') == 'A Name' and lua.eval('line(2)') == 'A Guild')
check('usual: with the faction emblem', 'micro_faction_alliance' in lua.eval('line(3)'))

# 2. the screenshot, should UnitLevel say "below zero" as it does for a boss
lua.execute('set(' + HUNTER % '-1' + ', { "A Name", "A Guild", "Level ?? Orc (Player)", "Hunter", "Horde", "PvP" }) OK, ERR = go()')
check('hidden level, UnitLevel below zero: the row of emblems', lua.eval('OK') is True and emblems(3), lua.eval('line(3)'))
check('hidden level, UnitLevel below zero: "??" in the bubble, in red', lua.eval('orb()') == '??' and lua.eval('orbRed()') is True, lua.eval('orb()'))
check('hidden level: "Hunter" and "Horde" go, "PvP" stays', lua.eval('shown(4)') is False and lua.eval('shown(5)') is False
      and lua.eval('line(6)') == 'PvP' and lua.eval('shown(6)') is True)

# 3. the screenshot, should UnitLevel say the real level while the game writes "??"
lua.execute('set(' + HUNTER % '48' + ', { "A Name", "A Guild", "Level ?? Orc (Player)", "Hunter", "Horde", "PvP" }) OK, ERR = go()')
check('hidden level, UnitLevel a number: the row of emblems all the same', lua.eval('OK') is True and emblems(3), lua.eval('line(3)'))
check('hidden level, UnitLevel a number: the bubble says what the game wrote, "??", in red',
      lua.eval('orb()') == '??' and lua.eval('orbRed()') is True, lua.eval('orb()'))
check('hidden level, UnitLevel a number: counted as such', lua.eval('diag("shown ?? (UnitLevel said a number)")') == 1
      and lua.eval('diag("shown ?? (UnitLevel below zero)")') == 1, lua.eval('diag("shown ?? (UnitLevel said a number)")'))

# 4. no guild line
lua.execute('set(' + ROGUE % '9' + ', { "A Name", "Level 9 Dwarf (Player)", "Rogue", "Alliance" }) OK, ERR = go()')
check('no guild: the row of emblems on the second line', emblems(2) and lua.eval('orb()') == '9', lua.eval('line(2)'))
check('a level the game says is not red', lua.eval('orbRed()') is False)

# 5. a level line that says neither: left as the game wrote it, and noted with what it said
lua.execute('set(' + ROGUE % '22' + ', { "A Name", "A Guild", "Rang 7 Zwerg (Spieler)", "Rogue", "Alliance" }) OK, ERR = go()')
check('a line with neither the number nor "??": nothing is touched', lua.eval('OK') is True and lua.eval('line(3)') == 'Rang 7 Zwerg (Spieler)'
      and lua.eval('shown(4)') is True and lua.eval('orb()') is None, lua.eval('line(3)'))
check('... and the record says what the line was', 'Rang 7 Zwerg (Spieler)' in str(lua.eval('MinimalUIDB.playertip.last')), lua.eval('MinimalUIDB.playertip.last'))
check('... without the name or the guild', 'A Name' not in str(lua.eval('MinimalUIDB.playertip.last')) and 'A Guild' not in str(lua.eval('MinimalUIDB.playertip.last')))

# 6. text that can't be read, a level that can't, and somebody who is no player
lua.execute('set(' + ROGUE % '22' + ', { "A Name", SECRET, "Level 22 Dwarf (Player)", "Rogue" }) OK, ERR = go()')
check('a hidden line: nothing is touched', lua.eval('OK') is True and lua.eval('line(3)') == 'Level 22 Dwarf (Player)' and lua.eval('orb()') is None)
lua.execute('set(' + ROGUE % 'SECRET' + ', { "A Name", "Level 22 Dwarf (Player)", "Rogue" }) OK, ERR = go()')
check('a hidden level: nothing is touched, and counted', lua.eval('OK') is True and lua.eval('line(2)') == 'Level 22 Dwarf (Player)'
      and lua.eval('diag("level hidden or no number")') == 1)
lua.execute('BEFORE = diag("done") set({ player = false, level = 12, class = "Warrior", classToken = "ROGUE", race = "Dwarf", raceToken = "Dwarf", faction = "Alliance" },'
            ' { "A Guard", "Level 12 Humanoid (Elite)", "Warrior" }) OK, ERR = go()')
check('a creature: nothing is touched or counted', lua.eval('OK') is True and lua.eval('line(2)') == 'Level 12 Humanoid (Elite)'
      and lua.eval('shown(3)') is True and lua.eval('diag("done")') == lua.eval('BEFORE'), lua.eval('line(2)'))

# 7. switched off in the settings
lua.execute('TT.db.tipIcons = "off" set(' + ROGUE % '22' + ', { "A Name", "Level 22 Dwarf (Player)", "Rogue" }) OK, ERR = go() TT.db.tipIcons = nil')
check('switched off: the game\'s words stay', lua.eval('line(2)') == 'Level 22 Dwarf (Player)' and lua.eval('orb()') is None)

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
