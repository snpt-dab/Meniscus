"""Unlearning a profession from our professions book, tried outside the game.

Reported on 0.1.828: "unlearning skills doesn't seem to work. i tried twice
and reloaded". The dialog called a global the game does not have, through a
helper that says nothing when there is nothing to call. The part of
ProfessionsBook.lua between "Unlearning a profession" and "end of
unlearning" is run against a stand-in of this game: skills are unlearned
with C_SkillInfo.AbandonSkill(skill line), and there is no global
AbandonSkill.

    PYTHONPATH=<folder with lupa> python dist/tests/prof_unlearn.py [-v] [addon folder]
"""
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
from lupa import lua51 as L

args = [a for a in sys.argv[1:] if a != '-v']
VERBOSE = '-v' in sys.argv[1:]
ADDON = args[0] if args else os.path.join(HERE, '..', '..')
SRC = io.open(os.path.join(ADDON, 'ProfessionsBook.lua'), encoding='utf-8').read()
A = SRC.index('-- ── Unlearning a profession')
B = SRC.index('-- ── end of unlearning')
CHUNK = SRC[A:B]
CLICK = SRC[SRC.index('c.unlearn:SetScript("OnClick"'):]
CLICK = CLICK[:CLICK.index('end)') + 4]

HEAD = r"""
function issecretvalue() return false end
MinimalUIDB = {}
PRINTS, CALLS, OLD, LATER, REFRESHED = {}, {}, {}, {}, 0
ns = {}
function ns:Print(s) PRINTS[#PRINTS + 1] = s end
function ns.Call(fn, ...)
  if type(fn) ~= "function" then return end
  local r = { pcall(fn, ...) }
  if r[1] then return unpack(r, 2) end
end
call = ns.Call
function num(v) return type(v) == "number" end
function str(v) return type(v) == "string" and v ~= "" and v or nil end
PB = {}
function PB:Refresh() REFRESHED = REFRESHED + 1 end
CANCEL = "Cancel"
C_Timer = { After = function(t, f) LATER[#LATER + 1] = { t, f } end }
function later() local l = LATER LATER = {} for _, x in ipairs(l) do x[2]() end end
-- the character's skills: place in GetProfessions -> name, skill line
SKILLS = { [1] = { "Mining", 186 }, [2] = { "Herbalism", 182 }, [4] = { "Fishing", 356 } }
function GetProfessions() return SKILLS[1] and 1, SKILLS[2] and 2, nil, SKILLS[4] and 4 end
function GetProfessionInfo(i) local s = SKILLS[i] if s then return s[1], "icon", 10, 75, 2, 0, s[2], 0 end end
TAKES = true  -- the game takes the unlearning
C_SkillInfo = {}
function C_SkillInfo.AbandonSkill(line)
  CALLS[#CALLS + 1] = line
  if REFUSES then error("refused") end
  if TAKES then for i, s in pairs(SKILLS) do if s[2] == line then SKILLS[i] = nil end end end
end
-- (this game has no global AbandonSkill; a game that has one unlearns the skill at that PLACE)
function StaticPopup_Show(which, a1, a2, data) SHOWN = { which, a1, data } end
"""

fails, n = [], [0]


def check(what, ok, extra=''):
    n[0] += 1
    if not ok:
        fails.append(what)
    if VERBOSE or not ok:
        print(('ok   ' if ok else 'FAIL ') + what + ((' (' + str(extra) + ')') if extra != '' and not ok else ''))


def game(extra=''):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(HEAD)
    lua.execute(extra)
    lua.execute(CHUNK)
    # the card's Unlearn word, as the book builds it
    lua.execute('c = { prof = { name = "Mining", skillLine = 186 }, unlearn = { SetScript = function(self, s, f) CLICKED = f end } }\n' + CLICK)
    return lua


def texts(lua, name):
    t = lua.eval(name)
    return list(t.values()) if t is not None else []


# 1. The report: click Unlearn, accept the dialog.
lua = game()
lua.execute('CLICKED(c.unlearn)')
shown = lua.eval('SHOWN')
check('the click asks first, naming the profession', shown is not None and shown[1] == 'MINIMALUI_UNLEARN_PROFESSION' and shown[2] == 'Mining')
lua.execute('PB.UNLEARN_DIALOG.OnAccept({}, SHOWN[3])')
check('accepted: the game is asked to unlearn that skill line, once', texts(lua, 'CALLS') == [186], texts(lua, 'CALLS'))
check('and the profession is gone', lua.eval('SKILLS[1]') is None and lua.eval('SKILLS[2]') is not None)
check('nothing is said while it works', texts(lua, 'PRINTS') == [], texts(lua, 'PRINTS'))
lua.execute('later()')
check('two seconds later: still nothing said, the book drawn again', texts(lua, 'PRINTS') == [] and lua.eval('REFRESHED') == 1, texts(lua, 'PRINTS'))
rec = texts(lua, 'MinimalUIDB.unlearn')
check('the record: asked, then gone', len(rec) == 2 and 'asked, skill line 186' in rec[0] and rec[1].endswith('Mining: gone'), rec)
check('the dialog still asks before anything is lost', lua.eval('PB.UNLEARN_DIALOG.button2') == 'Cancel' and bool(lua.eval('PB.UNLEARN_DIALOG.showAlert')))

# 2. A game with no such call: said, not swallowed.
lua = game('C_SkillInfo = nil')
lua.execute('OK = PB.Unlearn(186, "Mining") later()')
check('no call for it: said so', lua.eval('OK') is False and any('Could not unlearn Mining' in s for s in texts(lua, 'PRINTS')), texts(lua, 'PRINTS'))
check('and written down', any('no C_SkillInfo.AbandonSkill' in s for s in texts(lua, 'MinimalUIDB.unlearn')), texts(lua, 'MinimalUIDB.unlearn'))

# 3. A game that also has the old global, which takes a PLACE in the list
#    of skills: it is never handed a skill line.
lua = game('C_SkillInfo = nil function AbandonSkill(i) OLD[#OLD + 1] = i end')
lua.execute('PB.Unlearn(186, "Mining")')
check('the old global is never called with a skill line', texts(lua, 'OLD') == [], texts(lua, 'OLD'))
lua = game('function AbandonSkill(i) OLD[#OLD + 1] = i end')
lua.execute('PB.Unlearn(186, "Mining")')
check('nor beside the right call', texts(lua, 'OLD') == [] and texts(lua, 'CALLS') == [186], (texts(lua, 'OLD'), texts(lua, 'CALLS')))

# 4. The game refuses with an error: said, no error of ours.
lua = game('REFUSES = true')
lua.execute('OK, RES = pcall(PB.Unlearn, 186, "Mining") later()')
check('the game refuses: no error of ours, and said', lua.eval('OK') is True and lua.eval('RES') is False and any('the game refused' in s for s in texts(lua, 'PRINTS')), texts(lua, 'PRINTS'))
check('the error is written down', any('error:' in s and 'refused' in s for s in texts(lua, 'MinimalUIDB.unlearn')), texts(lua, 'MinimalUIDB.unlearn'))

# 5. The game takes the call and does nothing: said two seconds later.
lua = game('TAKES = false')
lua.execute('PB.Unlearn(186, "Mining")')
check('not taken: nothing said at once', texts(lua, 'PRINTS') == [])
lua.execute('later()')
check('not taken: said two seconds later', any('Mining is still learned' in s for s in texts(lua, 'PRINTS')), texts(lua, 'PRINTS'))
check('and written down', any('still learned two seconds later' in s for s in texts(lua, 'MinimalUIDB.unlearn')), texts(lua, 'MinimalUIDB.unlearn'))

# 6. Nothing to go by: no skill line.
lua = game()
lua.execute('OK = PB.Unlearn(nil, "Mining") PB.UNLEARN_DIALOG.OnAccept({}, nil) PB.UNLEARN_DIALOG.OnAccept({}, 186)')
check('no skill line: said, nothing unlearned', lua.eval('OK') is False and texts(lua, 'CALLS') == [] and len(texts(lua, 'PRINTS')) == 1, (texts(lua, 'CALLS'), texts(lua, 'PRINTS')))

# 7. A secondary skill found past a gap in the game's list.
lua = game()
lua.execute('PB.Unlearn(356, "Fishing") later()')
check('a skill in the fourth place: unlearned and seen gone', lua.eval('SKILLS[4]') is None and texts(lua, 'PRINTS') == [] and texts(lua, 'MinimalUIDB.unlearn')[-1].endswith('gone'), texts(lua, 'MinimalUIDB.unlearn'))
lua = game('TAKES = false')
lua.execute('PB.Unlearn(356, "Fishing") later()')
check('a skill in the fourth place, not taken: seen still there', any('Fishing is still learned' in s for s in texts(lua, 'PRINTS')), texts(lua, 'PRINTS'))

# 8. The record keeps the last six.
lua = game('TAKES = false')
lua.execute('for i = 1, 9 do PB.Unlearn(186, "Mining") later() end')
check('the record holds six lines at most', len(texts(lua, 'MinimalUIDB.unlearn')) == 6, len(texts(lua, 'MinimalUIDB.unlearn')))

print('%d checks, %d failed' % (n[0], len(fails)))
sys.exit(1 if fails else 0)
